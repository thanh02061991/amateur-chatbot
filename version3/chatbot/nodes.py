from typing import Dict, Any, TypedDict
from chatbot.agents.intent_agent import IntentAgent
import json
class GraphState(TypedDict, total=False):
    session: Any
    user_message: str
    intent: str
    request_judgement: bool
    general_agent: Any
    legal_agent: Any
    court_agent: Any
    case_package: Dict[str, Any]
    advice: str
    court_judgement: str
    response: str

intent_agent = IntentAgent()


def classify_intent_node(state: GraphState) -> GraphState:
    """Run the IntentAgent to classify user intent."""
    session = state.get("session")
    user_message = state.get("user_message", "")

    result = intent_agent.handle(user_message, session)
    state["intent"] = result["intent"]
    state["request_judgement"] = result.get("request_judgement", False)
    return state


def general_agent_node(state: GraphState) -> GraphState:
    agent = state.get("general_agent")
    session = state.get("session")
    user_message = state.get("user_message", "")

    result = agent.handle(user_message, session)
    state["response"] = result.get("response", "")
    return state

def legal_agent_node(state: GraphState) -> GraphState:
    agent = state.get("legal_agent")
    session = state.get("session")
    user_message = state.get("user_message", "")
    request_judgement = bool(state.get("request_judgement", False))

    # Call the legal agent — it should NOT call CourtAgent itself.
    result = agent.handle(user_message, session, request_judgement)
    state["advice"] = result.get("advice", "")
    if not state["advice"]:
        print("--Warning: Legal agent did not return advice, falling back to session data--")
        state["advice"] = session.get("advice", "")

    if result.get("case_package"):
        state["case_package"] = result["case_package"]
    else:
        print("--Warning: Legal agent did not return case_package, falling back to session data--")

    return state


def court_agent_node(state: GraphState) -> GraphState:
    # Guard: only run once per state (prevents accidental double-execution)

    agent = state.get("court_agent")
    session = state.get("session")

    # Build case_package if the legal agent prepared it, otherwise fall back
    case_package = state.get("case_package", {})
    if not case_package:
        state["court_judgement"] = "Bạn cần cung cấp thông tin về vụ án để tôi có thể xử lý."
    else:
        result = agent.handle(
            case_package.get("case_content", ""),
            case_package.get("similar_case", {}),
            session
        )
        state["court_judgement"] = result.get("final_result_request", {})
    return state

def doc_analysis_node(state: GraphState) -> GraphState:
    print("--doc_analysis_node called--")
    agent = state.get("doc_analysis_agent")  # make sure this matches orchestrator
    session = state.get("session")
    user_message = state.get("user_message", "")
    if not agent or not session or not user_message:
        print("--Warning: doc_analysis_agent/session/message missing--")
        return state  # do not reference undefined variables

    # Run analysis (expects a big doc in user_message)
    result = agent.handle(user_message, session)
    case_content = result.get("case_content") or result.get("content_case") or ""
    if case_content:
        state["case_content"] = case_content
        try:
            session.case_content = case_content
        except Exception:
            pass
    return state
