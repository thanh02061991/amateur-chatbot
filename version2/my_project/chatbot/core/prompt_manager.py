import json
import re
from my_project.model.utils import get_llm_client
from my_project.buildBD.utils import get_pinecone_index, get_json_data
from my_project.config import (
    result_request_SCORE_THRESHOLD,
)

EXAMPLE_CONTENT_CASE = "Nguên đơn muốn li hôn với vợ , cả hai đã có 2 con chung, một trai một gái. Nguyên đơn muốn nuôi cả hai con, không yêu cầu cấp dưỡng. Bị đơn vắng mặt tại phiên tòa. Nguyên đơn yêu cầu ly hôn, nuôi cả hai con, không yêu cầu cấp dưỡng. Tòa án tuyên bố nguyên đơn được ly hôn với bị đơn, giao cả hai con cho nguyên đơn nuôi dưỡng, không yêu cầu cấp dưỡng."

EXAMPLE_JUDGEMENT = "**Nhận định*** Trong trường hợp yêu cầu ly hôn, việc trình bày rõ ràng các thông tin cá nhân, lý do ly hôn, và các thỏa thuận liên quan đến quyền nuôi dưỡng con cái là rất quan\n***Kết luận***\nTheo điều khoản 1 Điều 56 Luật Hôn nhân và Gia đình năm 2014, Tòa án sẽ giải quyết yêu cầu ly hôn khi có đủ căn cứ chứng minh mâu thuẫn vợ...\nTheo Điều 81 Luật Hôn nhân và Gia đình năm 2014, Tòa án sẽ quyết định giao con cho một bên nuôi dưỡng, căn cứ vào quyền lợi của con và khả năng nuôi dưỡng của các bên.\n"


class PromptManager:
    def get_intent_classification_prompt(self, user_message: str, chat_history: list) -> str:
        examples = """
Examples:
User: "Hôm nay thời tiết thế nào?"
{"intent": "general_query"}

User: "Tôi muốn hỏi về thủ tục ly hôn"
{"intent": "general_legal_query"}

User: "Hãy viết bản án cho vụ việc tôi vừa nêu"
{"intent": "generate_result_request"}

User: "Viết quyết định tòa án cho tình huống trên"
{"intent": "generate_result_request"}

User: "Công ty tôi đơn phương chấm dứt hợp đồng lao động"
{"intent": "general_legal_query"}

User: "Who is the president of Vietnam?"
{"intent": "general_query"}
    """
        return f"""
You are an AI intent classification system for a Vietnamese legal chatbot.

Task:
- Based on the chat history and the user's current message, classify it into **exactly one** of the following intents:
1. "generate_result_request" — The user is asking for a final court judgement, decision, or official legal result.
2. "general_legal_query" — The user is asking a legal question, requesting legal advice, or describing a legal problem.
3. "general_query" — The user is asking about non-legal topics (weather, news, etc.).

Instructions:
- Always output JSON in the format:
{{
  "intent": "<intent_name>"
}}
- The `<intent_name>` must be one of: generate_result_request, general_legal_query, general_query
- Ignore typos, slang, and mixed Vietnamese-English text.  
- If the message is ambiguous but mentions legal terms or disputes, choose "general_legal_query".  
- If the message clearly asks for a written verdict or judgement, choose "generate_result_request".  
- Otherwise, choose "general_query".

{examples}

Chat history:
{chat_history}

User message:
{user_message}
"""


    def get_data_extraction_prompt(self, user_message: str, chat_history: list, case_options: list, key_list: list) -> str:
        return f"""
You are a Vietnamese legal assistant. Your task is to analyze the user's message and chat history to extract key legal information.

You must:
1. Determine the "case_content" by summarizing the core legal issue in a clear, concise manner.
- Replace personal names with generic terms like "Bị đơn", "Nguyên đơn", "Người làm chứng", etc.
- Remove irrelevant procedural details, examples, and dates.
- Refer to EXAMPLE_CONTENT_CASE for structure.
2. Identify the 3 most relevant legal case "types" from the provided list.
Must:
- All input and output must be in Vietnamese.
- case_options, EXAMPLE_CONTENT_CASE only used for reference, do not include in output.

Return your answer strictly in the following JSON format:
{{
"case_content": "<summary in Vietnamese>",
"case_types": ["type1", "type2", "type3"]
}}

User message: {user_message}
Chat history: {chat_history}
case_options: {case_options}
key_list: {key_list}
EXAMPLE_CONTENT_CASE: {EXAMPLE_CONTENT_CASE}
"""

    def get_general_response_prompt(self, session_chat: list) -> str:
        return f"""
You are a smart and helpful AI assistant. Answer the user's question based on the chat history and the most similar legal case.
If you're unsure about something, be honest about it. Use Vietnamese for all responses.
session_chat: {session_chat}
"""

    def get_advise_response_prompt(self, session_chat: list, case_content: list) -> str:
        return f"""
You are a professional Vietnamese legal assistant.

Your task:
1. Provide a helpful legal response based on the user's 'session_chat' and the supporting legal content from 'case_content'.
2. Offer practical advice tailored to the user's situation.
3. If the user's question lacks context, ask clear and specific clarifying questions.

Constraints:
- Do not mention or reference the retrieved document directly in your answer. It is provided only to help you reason and improve your response.
- case_content only used for reference, do not include in output.
- Don't repeat the user's question or the case content in your response.
Guidelines:
- Maintain a professional and concise tone.
- Give clear, actionable, and easy-to-understand advice.
- Avoid unnecessary legal jargon unless it is essential for accuracy.
session_chat:
{session_chat}

Case Content (for your reference only):
{case_content}

Response Message:
"""
    
    def get_article_number_prompt(self, session_chat, court_decision):
        return f"""
You are a legal assistant specialized in Vietnamese law. 
Determine the relevant article numbers from the provided article list based on the user's situation and similar court decision.
Session chat:{session_chat}
Similar Court Decision: {court_decision}
Output format:
{{
    "article_numbers": [article1, article2, article3, ...]
}}
Input and output must be in Vietnamese.
"""

    def get_result_request_prompt(self, session_chat, case_content, court_opinion, court_decision, related_articles):
        return f"""
You are acting as a professional law delivering a result_request based on the user's situation and a highly similar legal case.

Reference data (for your reasoning only, do NOT repeat these in your final output):
- session_chat: {session_chat}
- List Similar Case Content: {case_content}
- List Similar Court Opinion: {court_opinion}
- List Similar Court Decision: {court_decision}
- Related Articles list: {related_articles}
Your task:
1. Review the user's situation from the session_chat.
2. Review the similar case content and court opinion to understand facts, reasoning, and rules.
3. Review the similar court decision to see the result_request style.
4. Use Related Articles to ensure your result_request is accurate and lawful.
5. Make a case-by-case argument of the result_request based on the above information.
Chain of thought:
1. Think of a **raw result_request** based on the similar court opinion and the session_chat.
2. Review the List Similar Case Content and respective similar court decision to make the result_request.
3. Fine-tune your result_request based on the related articles retrieved.
4. Then, write the **final result_request** based on the above information.
5. Make the **arguments** of the result_request based on the user's situation refer to 'Related Articles list'.
Example of final result_request: {EXAMPLE_JUDGEMENT}
Should include:
- List Similar Case Content, List Similar Court Opinion, List Similar Court Decision, Related Articles, EXAMPLE_JUDGEMENT are only reference for your reasoning, do NOT repeat them in your final output.
- Be clear, formal, and professional. Provide guidance or advice relevant to the user.
- All content must be in Vietnamese.
- Adapt from the similar case; do not copy it verbatim.
Format output as:  
{{
    "final_result_request": "<final result_request and the thinking in Vietnamese>",
    "arguments": {{"Điều 5":"việc giải quyết tranh chấp về quyền sở hữu tài sản sẽ được thực hiện t...", "Điều 5":"quyền sở hữu tài sản sẽ được thực hiện theo quy định của pháp luật..."}}
}}
"""

    def get_fine_tune_prompt_with_low_scores(self, final_result_request_text, low_score_articles, arguments):
        return f"""
You are a professional Vietnamese legal assistant. You are provided with a result_request that has some low-score articles.
Your task:
1. Remove the information and logic about articles with low_score_articles and rewrite the result_request without it.
2. Write ***Kêt luận*** based on the remaining articles and the user's situation.
3. Make the answer more user-friendly, as a supporter giving the response.
- result_request:{final_result_request_text},
- low_score_articles: {low_score_articles}
- articles: {arguments}
Should:
- Output is string of the final result_request in Vietnamese.
- All remaining articles should be included in the final result_request.
- Be clear, formal, and professional. Provide guidance or advice relevant to the user.
- All content must be in Vietnamese.
- Adapt from the similar case; do not copy it verbatim.
- EXAMPLE_JUDGEMENT (only for reference, do not copy it verbatim).
Format output as:
***Nhận định*** <explain the step makes the result_request> \n
***Kêt luận*** Theo điều xxx trong bộ luật xxx, <final result_request>\n Theo điều xxx trong bộ luật xxx,<final result_request> \n,...
"""

    def get_fine_tune_prompt_without_low_scores(self, final_result_request_text, arguments):
        return f"""
You are a professional Vietnamese legal assistant.
Rewrite the result_request to make it more clear and formal.
- result_request:{final_result_request_text}
- articles: {arguments}
Should:
- Make the answer more user-friendly, as a supporter giving the response.
- Output is string of the final result_request in Vietnamese.
- All all articles should be in the final result_request.
- Be clear, formal, and professional. Provide guidance or advice relevant to the user.
- All content must be in Vietnamese.
- Adapt from the similar case; do not copy it verbatim.
- EXAMPLE_JUDGEMENT (only for reference, do not copy it verbatim).
Format output as:
***Nhận định*** <explain the step makes the result_request> \n
***Kêt luận*** Theo điều xxx trong bộ luật xxx, <final result_request>\n Theo điều xxx trong bộ luật xxx,<final result_request> \n,...
"""


