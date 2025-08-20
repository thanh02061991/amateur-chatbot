import requests

def get_chat_response(message, session_id):
    url = "http://127.0.0.1:8000/chat"

    # Sending the parameters in the body of the request
    data = {
        "message": message,
        "session_id": session_id
    }
    print(f"Sending request to {url} with data: {data}")

    response = requests.post(url, json=data)

    if response.status_code == 200:
        return response.json().get("reply", "")
    else:
        return "Failed to get response from API with status {response.status_code}"
