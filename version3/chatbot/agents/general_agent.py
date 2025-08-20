from chatbot.core.prompt_manager import PromptManager
import json

def tool_general_response(model_client, user_message, session):
    """Tool to build prompt and call model.invoke."""
    print("--tool_general_response called--")
    prompt = PromptManager().get_general_response_prompt(user_message, session)
    raw = model_client.invoke(prompt)

    if hasattr(raw, "content"):
        try:
            data = json.loads(raw.content)
            return data.get("response", raw.content)  # Lấy 'response' nếu có
        except json.JSONDecodeError:
            return raw.content
    else:
        return str(raw)

class GeneralAgent:
    """Agent 1: Handles non-legal (general) queries."""
    def __init__(self, model_client):
        self.model_client = model_client

    def handle(self, user_message, session):
        print("--GeneralAgent.handle called--")
        session.add_message("user", user_message)
        response_text = tool_general_response(self.model_client, user_message, session)
        session.add_message("assistant", response_text)
        return {"status": "success", "response": response_text}
