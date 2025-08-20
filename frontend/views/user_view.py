import streamlit as st
import frontend.constants as constants
from frontend.utils import streamlit_util
from backend.services import llm_service, chat_service, file_service, speech_service

# ==== FUNCTIONS ====
def init_states():
    if "upload_key" not in st.session_state:
        st.session_state.upload_key = 0
    if "chat_sessions" not in st.session_state:
        st.session_state.chat_sessions = {}
    if "current_session_id" not in st.session_state:
        st.session_state.current_session_id = None
    if "rename_session" not in st.session_state:
        st.session_state.rename_session = None
    if "active_menu" not in st.session_state:
        st.session_state.active_menu = None

# ==== RENDER ====
def sendMessage(chat_history, current_session, prompt, is_voice=False):
    chat_history.append({"role": "user", "content": prompt})
    
    # Add user input to chatbox
    with st.chat_message("user"):
        st.markdown(prompt)

    # Send message to AI
    with st.chat_message("assistant"):
        with st.spinner("AI is responding ..."):
            response = llm_service.send(chat_history, current_session)

            if is_voice:
                speech_service.text_to_speech(None, response["answer"])

            st.session_state.upload_key += 1
            st.rerun()

def render():
    st.title("💬 Ask everything about the law 📚")
    
    init_states()
    
    # Load chat sessions
    chat_sessions = chat_service.get_chat_sessions()
    
    # Set default current session
    if st.session_state.current_session_id is None and len(chat_sessions) > 0:
        st.session_state.current_session_id = chat_sessions[0]["id"]
    
    # Sidebar: session controls
    st.sidebar.subheader("💬 Chat Sessions")

    # Create new chat session
    if st.sidebar.button("➕ New Chat"): 
        chat_service.create_chat_session()
        
        st.session_state.current_session_id = None
        st.rerun()

    # Render chat sessions
    if chat_sessions:
        chat_container = st.sidebar.container(key="chat-sessions")
        with chat_container:
            for session in chat_sessions:
                session_id = session["id"]
                session_title = session["title"]
                
                is_active = (st.session_state.current_session_id == session_id)
                
                key = f"active" if is_active else session_id
                
                with chat_container.container(key=f"chat-session-{key}"):
                    col1, col2, col3 = st.columns([10, 1, 1])
                    
                    # Handle rename
                    if st.session_state.rename_session == session_id:
                        new_title = col1.text_input(
                            "Rename Session",
                            value=session_title,
                            label_visibility="collapsed",
                            key=f"rename_input_{session_id}"
                        )
                        if col2.button("💾", key=f"save_name_{session_id}"):
                            session["title"] = new_title.strip() or session_title
                            
                            chat_service.update_chat_session(session)
                            st.rerun()
                        if col3.button("❌", key=f"cancel_rename_{session_id}"):
                            st.session_state.rename_session = None
                            st.rerun()
                    else:
                        if col1.button(session_title, key=f"chat-section-select_{session_id}", use_container_width=True, type="secondary"):
                            st.session_state.current_session_id = session_id
                            st.rerun()

                        # Rename button
                        if col2.button("✏️", key=f"rename_btn_{session_id}"):
                            st.session_state.rename_session = session_id
                            st.rerun()

                        # Delete button
                        if col3.button("🗑️", key=f"delete_btn_{session_id}"):
                            chat_service.delete_chat_session(session_id)
                            
                            if st.session_state.current_session_id == session_id:
                                st.session_state.current_session_id = None
                                
                            st.rerun()
    else:
        st.sidebar.info("No chat sessions. Click 'New Chat' to start.")

    # Chat UI
    current_session_id = st.session_state.current_session_id
    if current_session_id:
        # Get current chat history
        chat_history = chat_service.get_chat_history(current_session_id)
        
        current_session = next((session for session in chat_sessions if session["id"] == current_session_id), None)
        
        prompt = None
                    
        # Display chat history
        for msg in chat_history[1:]:
            with st.container():
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

        print(current_session)
        
        # Load suggestion 
        suggestions = constants.LIST_SUGGESTION

        if "suggestion" in current_session and current_session["suggestion"]:
            suggestions = current_session["suggestion"].split(",")

        # Suggestion container
        suggestion_container = st.container(key=constants.SUGGESTION_CONTAINER_KEY)

        with suggestion_container:
            for suggestion in suggestions:
                if st.button(suggestion):
                    sendMessage(chat_history, current_session, suggestion)

        # Stop speech 
        if st.button("🟥", key="stop-speech"):
            speech_service.stop_speech()

        # Handle user input
        prompt = st.chat_input("Enter your question ...", key="input-chat")
        
        # Voice chat
        audio_value = st.audio_input(label="Record your question",label_visibility="hidden",key=f"audio-chat-{st.session_state.upload_key}")

        if audio_value:
            speech_service.stop_speech()
            streamlit_util.disableComponent(f"audio-chat-{st.session_state.upload_key}")
            streamlit_util.disableComponent("input-chat")
            
            file_path = file_service.save_audio_file(audio_value)
            text = speech_service.speech_to_text(file_path)
            
            sendMessage(chat_history, current_session, text, True)
            
            
        if prompt:
            speech_service.stop_speech()

            sendMessage(chat_history, current_session, prompt)