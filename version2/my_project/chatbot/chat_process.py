from .orchestrator import MultiAgentOrchestrator
from .core.session_manager import SessionManager
# instantiate orchestrator once
_ORCH = MultiAgentOrchestrator(verbose=False)

def process_chat_message_orchestrated(user_message: str, session_id: str = None) -> dict:
    out = _ORCH.run(user_message, session_id)
    return {"response_message": out.get("response"), "session_id": out.get("session_id"), "intent": out.get("intent"), "debug": out.get("debug")}



