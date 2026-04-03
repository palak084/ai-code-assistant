import json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from agents.main_agent import main_agent, main_agent_stream
from utils.sandbox import execute_code

app = FastAPI()


class Request(BaseModel):
    query: str
    history: list = []


class ExecuteRequest(BaseModel):
    code: str


@app.post("/generate")
def generate(req: Request):
    return main_agent(req.query, req.history)


@app.post("/generate/stream")
def generate_stream(req: Request):
    def stream():
        for update in main_agent_stream(req.query, req.history):
            yield json.dumps(update) + "\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.post("/execute")
def execute(req: ExecuteRequest):
    return execute_code(req.code, timeout=10)
