from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI()

TODOS = {}
NEXT_ID = 1


@app.post("/todos")
async def create(body: dict):
    global NEXT_ID
    if "title" not in body or not body["title"]:
        return JSONResponse({"error": "title required"}, status_code=400)
    tid = NEXT_ID
    NEXT_ID += 1
    TODOS[tid] = {"id": tid, "title": body["title"], "done": False}
    return TODOS[tid]


@app.get("/todos")
async def list_all():
    return list(TODOS.values())


@app.get("/todos/{tid}")
async def get_one(tid: int):
    if tid not in TODOS:
        raise HTTPException(status_code=404, detail="not found")
    return TODOS[tid]


@app.patch("/todos/{tid}")
async def update(tid: int, body: dict):
    if tid not in TODOS:
        raise HTTPException(status_code=404, detail="not found")
    if "title" in body:
        TODOS[tid]["title"] = body["title"]
    if "done" in body:
        TODOS[tid]["done"] = bool(body["done"])
    return TODOS[tid]


@app.delete("/todos/{tid}")
async def delete(tid: int):
    if tid not in TODOS:
        raise HTTPException(status_code=404, detail="not found")
    del TODOS[tid]
    return {"ok": True}
