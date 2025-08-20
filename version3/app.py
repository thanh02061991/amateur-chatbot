from fastapi import FastAPI
from chatbot.langgraph_orchestrator import LangGraphOrchestrator
import uvicorn

app = FastAPI()
orc = LangGraphOrchestrator()

from pydantic import BaseModel

class ChatRequest(BaseModel):
    message: str
    session_id: str

@app.post("/chat")
def chat(request: ChatRequest):
    message = request.message
    session_id = request.session_id
    print(f"Received message: {message} with session_id: {session_id}")
    return {"reply": orc.run(message, session_id).get("state", "")}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)

