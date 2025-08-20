import json
from typing import Dict, Any
from chatbot.core.session_manager import Session
from chatbot.core.prompt_manager import PromptManager
from buildBD.utils import get_pinecone_index
from model.utils import get_llm_client


def tool_extract_case_data(model_client, session: Session) -> dict:
    """Use PromptManager.get_data_extraction_prompt to get case_content and case_types."""
    print("--tool_extract_case_data called--")
    prompt = PromptManager().get_data_extraction_prompt(
        user_message=(session.chat_history[-1]["content"] if session.chat_history else ""),
        chat_history=session.chat_history,
        case_options=[],
        key_list=[]
    )
    raw = model_client.invoke(prompt)
    text_output = raw.content if hasattr(raw, "content") else str(raw)
    try:
        return json.loads(text_output)
    except Exception:
        return {
            "case_content": session.chat_history[-1]["content"] if session.chat_history else "",
            "case_types": []
        }


def tool_retrieve_similar_cases(model_client, case_content: str, case_types: list) -> dict:
    print("--tool_retrieve_similar_cases called--")
    idx = get_pinecone_index()
    emb_modelel = get_llm_client("openai")
    emb = emb_modelel.embedding(case_content)
    results = idx.query(vector=emb, top_k=3, include_metadata=True)
    out = {
        "list_scores": [],
        "list_case_contents": [],
        "list_court_opinions": [],
        "list_court_decisions": []
    }
    for m in results.get("matches", []):
        out["list_scores"].append(m.get("score"))
        md = m.get("metadata", {})
        out["list_case_contents"].append(
            md.get("case_content_summary", md.get("case_content", ""))
        )
        out["list_court_opinions"].append(md.get("court_opinion", ""))
        out["list_court_decisions"].append(md.get("court_decision", ""))
    return out


def tool_advise(model_client, similar_case: dict, session: Session) -> str:
    print("--tool_advise called--")
    history_chat = session.chat_history

    if history_chat and history_chat[-1].get("content"):
        user_mess = history_chat[-1]["content"]
    else:
        print("---Warning: Error data to advise---")

    prompt = PromptManager().get_advise_response_prompt(
        user_mess,
        history_chat,
        similar_case.get("list_case_contents", [])
    )
    raw = model_client.invoke(prompt)
    return raw.content if hasattr(raw, "content") else str(raw)


class LegalAdvisorAgent:
    """Agent 2: Handles legal queries and may prepare data for CourtAgent."""

    def __init__(self, model_client):
        self.model_client = model_client

    def handle(self, user_message: str, session: Session, request_judgement: bool) -> Dict[str, Any]:
        print("--LegalAdvisorAgent.handle called--")
        session.add_message("user", user_message)
        session.intent = "general_legal_query"

        extracted = tool_extract_case_data(self.model_client, session)
        case_content = extracted.get("case_content") or user_message
        case_types = extracted.get("case_types", [])

        session.case_content = case_content
        session.case_types = case_types

        similar_case = tool_retrieve_similar_cases(self.model_client, case_content, case_types)
        advice = tool_advise(self.model_client, similar_case, session)
        session.add_message("assistant", advice)

        return {
            "status": "success",
            "advice": advice,
            "case_package": {
                "case_content": case_content,
                "case_types": case_types,
                "similar_case": similar_case,
                "session_chat": session.chat_history
            }
        }


