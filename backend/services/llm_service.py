import copy
import os
import re
import backend.constants as constants
from backend.services import chat_service
from backend.wrapper.chatbot_process_wrapper import chatbot_process_wrapper
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

def retrieve_response(reply):
    title_match = re.search(r"\[\[TITLE:(.*?)\]\]", reply)
    suggestion_match = re.search(r"\[\[SUGGESTION:(.*?)\]\]", reply)
    title = None
    suggestion  = []
    
    if title_match:
        title = title_match.group(1).strip()
        answer = reply[:title_match.start()].strip()        
    else:
        answer = reply

    if suggestion_match:
        suggestion = suggestion_match.group(1).strip().split(",")
        
    return {
        "title": title,
        "answer": answer,
        "suggestion": suggestion
    }

def send(messages, current_session):       
    # Send the get title prompt if current session is unnamed
    title = None
    messages = copy.deepcopy(messages)

    messages.insert(1, {"role": "system", "content": constants.GET_SUGGESTION_PROMPT})

    if current_session["title"] == constants.DEFAULT_SESSION_NAME:
        messages.insert(1, {"role": "system", "content": constants.GET_TITLE_PROMPT})

    print(f"Messages: {messages}")

    client = OpenAI(api_key=os.getenv("AZURE_OPENAI_API_KEY"),base_url=os.getenv("OPENAI_ENDPOINT"))
    response = client.chat.completions.create(model=os.getenv("AZURE_OPENAI_MODEL"),messages=messages)

    answer = response.choices[0].message.content

    # Retrieve information from the AI response
    retrieved_info = retrieve_response(answer)

    title = retrieved_info["title"]

    user_message = messages[-1]["content"]
    
    print(f"My current session: {current_session}")
    
    reply = chatbot_process_wrapper(current_session, user_message)
    
    session_id = current_session["id"]
    
    chat_service.create_messages([
        {
            "role": "user",
            "content": user_message,
        },
        {
            "role": "assistant",
            "content": reply,
        }
    ], session_id)
    
    # Update the chat session title
    chat_service.update_chat_session({
        "id": session_id,
        "title": (title if current_session["title"] == constants.DEFAULT_SESSION_NAME else current_session["title"]) or constants.DEFAULT_SESSION_NAME,
        "suggestion": ",".join(retrieved_info["suggestion"])
    }) 
    
    return {"title": title, "answer": reply, "suggestion": retrieved_info["suggestion"]}
