import json
from chatbot.core.prompt_manager import PromptManager
from model.utils import get_llm_client
from chatbot.core.session_manager import Session


def tool_classify_intent(model_client, session: Session) -> dict:
    """Use PromptManager + LLM to classify intent."""
    print("--tool_classify_intent called--")

    user_message = session.chat_history[-1]["content"] if session.chat_history else ""
    prompt = PromptManager().get_intent_classification_prompt(user_message, session.chat_history)

    output = model_client.invoke(prompt)

    try:
        result = json.loads(
            output.content if hasattr(output, "content") else str(output)
        )
    except Exception:
        result = {"intent": "general_query"}

    result["request_judgement"] = (result.get("intent") == "generate_result_request")
    print(f"Intent classified as: {result['intent']}")
    return result


class IntentAgent:
    """Agent để phân loại intent người dùng."""

    def __init__(self):
        self.model_client = get_llm_client("langchain").get_langchain_llm()

    def handle(self, user_message: str, session: Session) -> dict:
        print("--IntentAgent.handle called--")
        session.add_message("user", user_message)
        return tool_classify_intent(self.model_client, session)
