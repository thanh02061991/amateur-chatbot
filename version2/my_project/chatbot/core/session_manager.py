import json
import os
import uuid
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Directory to store session files
SESSIONS_DIR = "data/chat_sessions"
os.makedirs(SESSIONS_DIR, exist_ok=True)


class Session:
    """
    Represents a single chat session, storing the conversation state.
    """

    def __init__(self, session_id: str):
        self.session_id: str = session_id
        self.timestamp: str = datetime.now().isoformat()
        self.chat_history: List[Dict[str, str]] = []
        self.intent: Optional[str] = None
        self.case_content: Optional[str] = None
        self.case_types: List[str] = []

    def add_message(self, role: str, content: str) -> None:
        """Add a message to the chat history."""
        self.chat_history.append({"role": role, "content": content})

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the session object into a dictionary."""
        return {
            "session_id": self.session_id,
            "timestamp": self.timestamp,
            "chat_history": self.chat_history,
            "intent": self.intent,
            "case_content": self.case_content,
            "case_types": self.case_types,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        """Create a Session object from a dictionary."""
        session_id = data.get("session_id")
        if not session_id:
            raise ValueError("Cannot create session without 'session_id'.")

        session = cls(session_id)
        session.timestamp = data.get("timestamp", datetime.now().isoformat())
        session.chat_history = data.get("chat_history", [])
        session.intent = data.get("intent")
        session.case_content = data.get("case_content")
        session.case_types = data.get("case_types", [])
        return session


class SessionManager:
    """
    Manages chat sessions: creation, loading, and saving.
    """

    def get_session(self, session_id: Optional[str] = None) -> Session:
        """
        Retrieve an existing session or create a new one.
        """
        if not session_id:
            new_id = str(uuid.uuid4())
            logger.info(f"No session ID provided. Creating new session: {new_id}")
            return Session(new_id)

        file_path = os.path.join(SESSIONS_DIR, f"chat_session_{session_id}.json")
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                logger.info(f"Successfully loaded session: {session_id}")
                return Session.from_dict(data)
        except (FileNotFoundError, json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Failed to load session '{session_id}': {e}. Creating a new session with this ID.")
            return Session(session_id)

    def save_session(self, session: Session) -> None:
        """
        Save the session state to a JSON file.
        """
        if not session or not session.session_id:
            logger.error("Attempted to save an invalid session.")
            return

        session.timestamp = datetime.now().isoformat()
        file_path = os.path.join(SESSIONS_DIR, f"chat_session_{session.session_id}.json")

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(session.to_dict(), f, ensure_ascii=False, indent=4)
            logger.info(f"Session saved: {session.session_id}")
        except IOError as e:
            logger.error(f"Could not save session '{session.session_id}': {e}")
