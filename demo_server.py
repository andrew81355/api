import asyncio  
from fastapi import FastAPI, Request, Response 
from analysis_rules import valid_json
app = FastAPI(title="Local API test server")  # dedicated fastapi local server for checking


@app.get("/success")
async def get_success(): 
    return {"ok": True} 


@app.post("/success")
async def post_success(request: Request, response: Response):
    content = await request.body()
    if content and not valid_json(content):
        response.status_code = 400
        return {"error": "Invalid JSON"}
    return {"accepted": True, "bytes": len(content)}


@app.get("/server-error", status_code=500) 
async def server_error():
    return {"error": "Internal error"}


@app.get("/not-found", status_code=404)
async def missing(): 
    return {"error": "Resource missing"}


@app.get("/unauthorized", status_code=401)
async def unauthorized(): 
    return {"error": "Authentication required"}


@app.get("/unavailable", status_code=503)
async def unavailable(): 
    return {"error": "Unavailable"}


@app.get("/slow") 
async def slow():
    await asyncio.sleep(0.5) 
    return {"ok": True}


@app.get("/timeout") 
async def long_wait():
    await asyncio.sleep(3)
    return {"ok": True}

@app.get("/invalid-json")
async def truncated():  
    return Response('{"value":', media_type="application/json")  