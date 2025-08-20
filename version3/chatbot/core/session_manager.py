import json
import os
import uuid
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from langchain.memory import ConversationBufferMemory

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger().setLevel(logging.WARNING)
# Directory to store session files
SESSIONS_DIR = "data/chat_sessions"
os.makedirs(SESSIONS_DIR, exist_ok=True)


class Session:
    """
    Represents a single chat session with LangChain memory + JSON persistence.
    """

    def __init__(self, session_id: str, memory_window: Optional[int] = None):
        self.session_id: str = session_id
        self.timestamp: str = datetime.now().isoformat()
        self.intent: Optional[str] = None
        self.case_content: Optional[str] = None
        self.case_types: List[str] = []

        # LangChain memory for multi-turn context
        self.memory = ConversationBufferMemory(return_messages=True)

        # Load existing session data if available
        self._file_path = os.path.join(SESSIONS_DIR, f"chat_session_{session_id}.json")
        if os.path.exists(self._file_path):
            self._load_from_file()

    @property
    def chat_history(self) -> List[Dict[str, str]]:
        """
        Return chat history as list[dict] for backward compatibility.
        """
        history = []
        for msg in self.memory.chat_memory.messages:
            role = "user" if msg.type == "human" else "assistant"
            history.append({"role": role, "content": msg.content})
        return history

    def add_message(self, role: str, content: str) -> None:
        """
        Add message to LangChain memory and save to file.
        """
        if role == "user":
            self.memory.chat_memory.add_user_message(content)
        elif role == "assistant":
            self.memory.chat_memory.add_ai_message(content)
        self.save()

    def to_dict(self) -> Dict[str, Any]:
        """
        Serialize session to dict for JSON storage.
        """
        return {
            "session_id": self.session_id,
            "timestamp": self.timestamp,
            "chat_history": self.chat_history,
            "intent": self.intent,
            "case_content": self.case_content,
            "case_types": self.case_types,
        }

    def _load_from_file(self):
        """
        Load messages from JSON into LangChain memory.
        """
        try:
            with open(self._file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.timestamp = data.get("timestamp", datetime.now().isoformat())
            self.intent = data.get("intent")
            self.case_content = data.get("case_content")
            self.case_types = data.get("case_types", [])

            # Load chat history into memory
            for msg in data.get("chat_history", []):
                if msg["role"] == "user":
                    self.memory.chat_memory.add_user_message(msg["content"])
                elif msg["role"] == "assistant":
                    self.memory.chat_memory.add_ai_message(msg["content"])

            logger.info(f"Loaded existing session: {self.session_id}")

        except (IOError, json.JSONDecodeError) as e:
            logger.warning(f"Could not load session {self.session_id}: {e}")

    def save(self):
        """
        Save session to JSON file.
        """
        self.timestamp = datetime.now().isoformat()
        try:
            with open(self._file_path, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, ensure_ascii=False, indent=4)
            logger.info(f"Session saved: {self.session_id}")
        except IOError as e:
            logger.error(f"Could not save session {self.session_id}: {e}")


class SessionManager:
    """
    Manage chat sessions: creation, retrieval, saving.
    """

    def get_session(self, session_id: Optional[str] = None) -> Session:
        """
        Retrieve existing session or create new one.
        """
        if not session_id:
            new_id = str(uuid.uuid4())
            logger.info(f"No session ID provided. Creating new session: {new_id}")
            return Session(new_id)

        return Session(session_id)
