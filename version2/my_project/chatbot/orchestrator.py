# orchestrator.py
from typing import Optional, Dict, Any
from .core.chatbot_core import ChatbotCore
from .core.session_manager import SessionManager
from .agents import GeneralAgent, LegalAdvisorAgent, CourtAgent


class MultiAgentOrchestrator:
    def __init__(self, core: Optional[ChatbotCore] = None, session_manager: Optional[SessionManager] = None, verbose: bool = False):
        self.core = core or ChatbotCore()
        self.session_manager = session_manager or SessionManager()
        self.general_agent = GeneralAgent(self.core)
        self.legal_agent = LegalAdvisorAgent(self.core)
        self.court_agent = CourtAgent(self.core)
        self.verbose = verbose

    def run(self, user_message: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        1) Load/create session
        2) Classify intent via core.classify_user_intent
        3) Route to corresponding agent
        4) If LegalAdvisorAgent requests judgement -> call CourtAgent
        5) Save session and return response + session_id + debug
        """
        session = self.session_manager.get_session(session_id)

        # Classify intent with existing core method
        intent = self.core.classify_user_intent(user_message, session.chat_history)
        if self.verbose:
            print(f"[Orchestrator] Intent: {intent}")

        result = {"response": None, "session_id": session.session_id, "intent": intent, "debug": {}}

        if intent == "general_query":
            out = self.general_agent.handle(user_message, session)
            result["response"] = out.get("response") if out.get("status") == "ok" else out.get("response")

        elif intent == "general_legal_query":
            out = self.legal_agent.handle(user_message, session)
            if out.get("status") != "ok":
                result["response"] = out.get("advice") or "Lỗi khi xử lý yêu cầu tư vấn."
            else:
                if out.get("request_judgement"):
                    # call CourtAgent
                    court_out = self.court_agent.handle(out.get("case_package", {}))
                    if court_out.get("status") == "ok":
                        result["response"] = court_out.get("result")
                    else:
                        result["response"] = f"Error when generating judgement: {court_out.get('result')}"
                else:
                    result["response"] = out.get("advice")

            result["debug"]["case_package"] = out.get("case_package", {})

        elif intent == "generate_result_request":
            # direct request for judgement: run legal extraction first then court
            out = self.legal_agent.handle(user_message, session)
            if out.get("status") != "ok":
                result["response"] = out.get("advice") or "Lỗi khi chuẩn bị dữ liệu cho bản án."
            else:
                court_out = self.court_agent.handle(out.get("case_package", {}))
                if court_out.get("status") == "ok":
                    result["response"] = court_out.get("result")
                else:
                    result["response"] = f"Error when generating judgement: {court_out.get('result')}"
                result["debug"]["case_package"] = out.get("case_package", {})

        else:
            # fallback to general
            out = self.general_agent.handle(user_message, session)
            result["response"] = out.get("response")

        # Save session state
        self.session_manager.save_session(session)
        return result
