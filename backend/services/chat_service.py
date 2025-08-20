import backend.services.sqlite_service as sqlite_service
import backend.constants as constants
from datetime import datetime

CHAT_SESSION_TABLE = "chat_session"
CHAT_HISTORY_TABLE = "chat_history"

def get_chat_sessions():
    chat_sessions = sqlite_service.retrieve(CHAT_SESSION_TABLE, sortField="created_at")
    print(chat_sessions)
    
    return chat_sessions
    
def create_chat_session():
    sqlite_service.create(CHAT_SESSION_TABLE, {
        "created_at": datetime.now(),
        "title": constants.DEFAULT_SESSION_NAME
    })
    
def update_chat_session(data):
    sqlite_service.update(CHAT_SESSION_TABLE, {
        "title": data["title"],
        "suggestion": data["suggestion"]
    }, data["id"])

def delete_chat_session(id):
    sqlite_service.delete(CHAT_SESSION_TABLE, id)
    
def get_chat_history(session_id):
    chat_history = sqlite_service.retrieve(CHAT_HISTORY_TABLE, f"session_id = {session_id}", sortField="created_at", desc=False)

    # Append a system message to the beginning of the list
    chat_history.insert(0, {
        "id": 0,
        "role": "system",
        "content": constants.SYSTEM_PROMPT
    })
    
    return chat_history

def create_messages(messages, session_id):
    for message in messages:
        message["created_at"] = datetime.now()
        message["session_id"] = session_id
        sqlite_service.create(CHAT_HISTORY_TABLE, message)