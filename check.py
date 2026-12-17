import httpx
from time import perf_counter
from rules analysis import evaluate
import asyncio
import storage
from urllib.parse import parse_qsl, urlsplit
from analysis_rules import valid_json
def options(api, confirm, token): # options and agree to POST
    method = api["method"]
    if method not in ("GET", "POST"):
        raise ValueError("Choose GET or POST.")
    if method == "POST" and not confirm:
        raise ValueError("Confirm the POST request")
    params = {"method": method, "url": api["url"]}
    if method == "POST" and api.get("body"):
        params["content"] = api["body"].encode("utf-8")  # save json body
        params["headers"] = {"Content-Type": "application/json"}
    params["timeout"] = api["timeout"]
    params["follow_redirects"] = False # no redirection to other pages
    if token:
        if not api["url"].lower().startswith("https://") or not token.isascii() or not token.isprintable() or " " in token:
            raise ValueError("Use HTTPS and a valid bearer token.")
        headers = params.setdefault("headers", {})
        headers["Authorization"] = "Bearer " + token
    return params
def fetch(client, api, confirm=False, token=None):  # get response from api
    params = options(api, confirm, token)
    start = perf_counter()
    try:
        response = client.request(**params)
        error = None
    except httpx.TimeoutException:
        response, error = None, "Timeout"
    except (httpx.RequestError, httpx.InvalidURL):
        response, error = None, "Connection Error"
    ms = (perf_counter() - start) * 1000  # miliseconds
    return response, ms, error

def use_environment(url):  # check if it local
    host = httpx.URL(url).host
    return host not in ("127.0.0.1", "localhost", "::1")
def interpret(api, response, ms, error):  # evaluate response
    if response is None:  
        return evaluate(api, None, b"", ms, error)  
    return evaluate(api, response.status_code, response.content, ms)  


def check_sync(api, confirmed=False, token=""):  
    with httpx.Client(trust_env=use_environment(api["url"])) as client:  
        observation = fetch(client, api, confirmed, token)  #check time and responsme
    return interpret(api, *observation)
async def check_one(api, confirmed=False, token="", transport=None):  # asynchronous check for api
    params = options(api, confirmed, token)
    start = perf_counter()  # time
    try: 
        env = use_environment(api["url"])
        async with httpx.AsyncClient(trust_env=env, transport=transport) as client:  # isolated client for each api
            start = perf_counter()
            async with asyncio.timeout(api["timeout"]):
                response = await client.request(**params)  # async request
            ms = (perf_counter() - start) * 1000
    except (TimeoutError, httpx.TimeoutException):
        return interpret(api, None, (perf_counter() - start) * 1000, "Timeout")
    except (httpx.RequestError, httpx.InvalidURL, UnicodeError):
        return interpret(api, None, (perf_counter() - start) * 1000, "Connection Error")
    return interpret(api, response, ms, None)
async def batch(apis, tokens=None, confirmed=False, transport=None): # async check of 5 api
    if not confirmed and any(api["method"] == "POST" for api in apis):
        raise ValueError("Confirm  POST requests.")
    tokens = tokens or {}
    slots = asyncio.Semaphore(5) #semaphore control 5 slots

    async def run(api):
        async with slots:
            token = tokens.get((api["id"], api["url"]), "")
            result = await check_one(api, confirmed, token, transport)
            return storage.snapshot(api, result)

    tasks = [run(api) for api in apis]
    return await asyncio.gather(*tasks)  # gather all results with asyncio


def run_and_save(apis, tokens, confirmed=False):
    results = asyncio.run(batch(apis, tokens, confirmed)) # event loop wait till all requestes collected
    storage.record(results)
    return results
def validate(api, token):  # check data before writing on disk
    try: 
        address = urlsplit(api["url"])
        parsed = httpx.URL(api["url"]) 
        port = address.port
    except (ValueError, httpx.InvalidURL):
        raise ValueError("Check the URL and port.") from None 
    if not api["name"] or not parsed.host or parsed.scheme not in ("http", "https") or port == 0:
        raise ValueError("Enter a name and a valid HTTP(S) URL.")
    if address.username is not None or address.fragment or "\\" in api["url"]: 
        raise ValueError("Remove embedded credentials, backslashes and fragments.")
    for key, value in parse_qsl(address.query):
        if key.lower().replace("-", "_") in ("key", "api_key", "apikey", "token", "access_token", "password", "signature"):
            raise ValueError("Remove secrets from the URL.") 
    if token and any(token in api[field] for field in ("name", "url", "body")):
        raise ValueError("Use the access token field only.")
    if api["body"] and not valid_json(api["body"]):
        raise ValueError("Check the JSON body.")
    options(api, True, token)