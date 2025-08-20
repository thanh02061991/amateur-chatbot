# constants.py
ADMIN_DOCUMENT_FOLDER = "document/admin"
USER_DOCUMENT_FOLDER = "document/user"
AUDIO_FOLDER= "audio"
SYSTEM_PROMPT = (
    "You are a legal assistant chatbot. "
    "Only answer questions related to legal topics. "
    "If a question is unrelated to law, politely inform the user that you cannot provide support for that topic."
)
DEFAULT_SESSION_NAME = "New chat session"
GET_TITLE_PROMPT = """When you have enough context, you need to generate a concise title for this conversation and append it to your response at the end, in the format:

[[TITLE: Your generated title here]]

The "title" should be at most 30 characters.
If you don’t have enough info yet, just answer normally without adding the title."""


GET_SUGGESTION_PROMPT = """Base on the current conversation give me some suggestions for the questions the user can ask using user's perspective
and append it to your response at the end, in the format:

[[SUGGESTION: Your generated suggestion here]] and the suggestions delimited by the comma mark with the first letter always capital.
You need to use Vietnamese for suggestions and title"""
# GET_TITLE_PROMPT = """If you have sufficient context about this conversation, optionally generate a concise title (max 30 characters) and append it at the end in format: [[TITLE: Your title here]]. Otherwise, respond normally without a title."""
# GET_SUGGESTION_PROMPT = """You must provide 3-5 relevant follow-up questions based on the current conversation. Append them at the end in format: [[SUGGESTION: Question 1, Question 2, Question 3]]"""