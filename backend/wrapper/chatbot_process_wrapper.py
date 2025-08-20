from backend.utils.session_lookup import session_lookup_table as sessionManager
from backend.services.api_service import get_chat_response

def chatbot_process_wrapper(session_info, user_message) -> dict:
    '''
    Process the chat message and handle session linkage
    '''
    session_id = str(session_info.get("id"))
    print(f"Processing message: {user_message} for session_id: {session_id}")
    if not session_id:
        # If session_id is not provided, create a new session with a unique ID
        session_id = sessionManager.create_session()
        session_info["session_id"] = session_id

    response = get_chat_response(user_message, session_id)
    print(f"Chatbot response: {response}")
    return response


def update_DB_wrapper() -> bool:
    # The VectorDB is currently loading offline
    # Might go back later to develop that feature. 
    pass
