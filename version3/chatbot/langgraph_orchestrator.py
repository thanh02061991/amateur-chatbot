from chatbot.edges import build_graph
from chatbot.core.session_manager import SessionManager
from model.utils import get_llm_client
from chatbot.agents.general_agent import GeneralAgent
from chatbot.agents.legal_agent import LegalAdvisorAgent
from chatbot.agents.court_agent import CourtAgent
from chatbot.agents.intent_agent import IntentAgent
from chatbot.agents.doc_analysis_agent import DocAnalysisAgent

class LangGraphOrchestrator:
    def __init__(self):
        #self.llm_client = get_llm_client("langchain").get_langchain_llm()

        self.intent_agent = IntentAgent()
        self.general_agent = GeneralAgent(get_llm_client("langchain").get_langchain_llm(max_tokens = 300))
        self.court_agent = CourtAgent(get_llm_client("langchain").get_langchain_llm(temperature =0.4, max_tokens = 500))
        self.legal_agent = LegalAdvisorAgent(get_llm_client("langchain").get_langchain_llm(temperature =0.2, max_tokens = 800))
        self.doc_analysis_agent = DocAnalysisAgent(get_llm_client("langchain").get_langchain_llm( max_tokens = 1000))
        self.app = build_graph(
            general_agent=self.general_agent,
            legal_agent=self.legal_agent,
            court_agent=self.court_agent
        ).compile()

        self.session_manager = SessionManager()

    def run(self, user_message: str, session_id: str = None) -> dict:
        session = self.session_manager.get_session(session_id)

        state = {
            "session": session,
            "user_message": user_message,
            "general_agent": self.general_agent,
            "legal_agent": self.legal_agent,
            "court_agent": self.court_agent,
            "doc_analysis_agent": self.doc_analysis_agent,
        }

        final_state = self.app.invoke(state)

        session.save()

        out = {
            "session_id": session.session_id,
            "state": ""
        }
        # print(f"Final state: {final_state.get("intent")}")
        if final_state.get("intent") == "generate_result_request" or final_state.get("intent") =="doc_analysis":
            print("--Requesting court judgement--")
            out["state"] = final_state.get("court_judgement", "")
        elif final_state.get("intent") == "general_legal_query":
            print("--Returning general response--")
            out["state"] = final_state.get("advice", "")
        else:
            print("--Returning --" +  final_state.get("response", ""))
            out["state"] =  final_state.get("response", "")
        return out
