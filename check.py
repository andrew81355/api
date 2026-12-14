import httpx
from time import perf_counter
from rules analysis import evaluate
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
