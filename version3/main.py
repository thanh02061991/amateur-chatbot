import chainlit as cl
from chatbot.langgraph_orchestrator import LangGraphOrchestrator
import uuid
orc = LangGraphOrchestrator()
session_id = str(uuid.uuid4())
@cl.on_chat_start
async def start():
    await cl.Message(content="Xin chào! Tôi là chatbot hỗ trợ pháp lý. Bạn cần giúp gì?").send()

@cl.on_message
async def main(message: cl.Message):

    user_message = message.content
    result = orc.run(user_message, session_id)
    reply_text = result.get("state", "")
    await cl.Message(content=reply_text).send()
