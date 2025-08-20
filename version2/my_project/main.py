import sys
import os
from dotenv import load_dotenv
load_dotenv()
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(project_root)

from chatbot.chat_process import process_chat_message_orchestrated
from buildBD.db_manager import process_and_upsert_cases,delete_all_elements_in_index

def run_chatbot():
    current_session_id = None
    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Exiting chatbot.")
            break
        try:
            res = process_chat_message_orchestrated(user_input, current_session_id)
            current_session_id = res["session_id"]  # store session id
            print(f"Bot: {res['response_message']}")
        except Exception as e:
            print(f"Error: {e}")


def run_buidDB():
    delete_all_elements_in_index()
    process_and_upsert_cases('data/law_data/judicial_cases.json','data/law_data/dropdown_options.json')
if __name__ == "__main__":
    run_chatbot()
    #run_buidDB()
