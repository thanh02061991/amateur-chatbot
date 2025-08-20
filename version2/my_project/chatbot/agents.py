from typing import Dict, Any
from .core.chatbot_core import ChatbotCore
from .core.prompt_manager import PromptManager
from .core.session_manager import Session
from .core.chatbot_core import Generateresult_request

class GeneralAgent:
    """Agent 1: xử lý general_query (non-legal)."""
    def __init__(self, core: ChatbotCore):
        self.core = core

    def handle(self, user_message: str, session: Session) -> Dict[str, Any]:
        """
        Return dict: {"status": "ok", "response": str}
        """
        session.add_message("user", user_message)
        session.intent = "general_query"
        # Use existing core method (response_type=0)
        try:
            similar_case = {"list_scores": [-1.0]}
            response = self.core.get_response_message(similar_case, session.chat_history, 0)
            session.add_message("assistant", response)
            return {"status": "ok", "response": response}
        except Exception as e:
            return {"status": "error", "response": f"GeneralAgent error: {e}"}


class LegalAdvisorAgent:
    """Agent 2: tư vấn pháp luật (general_legal_query)."""
    def __init__(self, core: ChatbotCore):
        self.core = core

    def handle(self, user_message: str, session: Session) -> Dict[str, Any]:
        session.add_message("user", user_message)
        session.intent = "general_legal_query"

        try:
            # 1. Extract structured data
            detail = self.core.extract_data_from_user(user_message, session.chat_history)
            case_content = detail.get("case_content") or user_message
            case_types = detail.get("case_types", [])
            session.case_content = case_content
            session.case_types = case_types

            # 2. Retrieve similar cases
            similar = self.core.retrieving_similar_cases(session.case_content, session.case_types)

            # 3. Produce legal advice (response_type = 1)
            advice = self.core.get_response_message(similar, session.chat_history, 1)
            session.add_message("assistant", advice)

            # 4. Re-classify intent using core.classify_user_intent to decide whether user wants a judgement
            # Use the original user_message and updated chat_history
            follow_intent = self.core.classify_user_intent(user_message, session.chat_history)
            request_judgement = (follow_intent == "generate_result_request")

            case_package = {
                "case_content": case_content,
                "case_types": case_types,
                "similar_case": similar,
                "session_chat": session.chat_history
            }

            return {
                "status": "ok",
                "advice": advice,
                "case_package": case_package,
                "request_judgement": request_judgement
            }

        except Exception as e:
            return {"status": "error", "advice": f"LegalAdvisorAgent error: {e}", "case_package": {}, "request_judgement": False}


class CourtAgent:
    def __init__(self, core: ChatbotCore):
        self.core = core

    def handle(self, case_package: Dict[str, Any]) -> Dict[str, Any]:
        try:
            session_chat = case_package.get("session_chat", [])
            similar = case_package.get("similar_case", {}) or {}
            case_content = case_package.get("case_content") or (similar.get("list_case_contents") or [""])[0]
            court_opinion = (similar.get("list_court_opinions") or [""])[0]
            court_decision = (similar.get("list_court_decisions") or [""])[0]

            gen = Generateresult_request(session_chat, case_content, court_opinion, court_decision)
            result = gen.generate_result_request()
            # result may be dict or string depending on prompt flow; normalize to string when needed
            return {"status": "ok", "result": result}
        except Exception as e:
            return {"status": "error", "result": f"CourtAgent error: {e}"}
