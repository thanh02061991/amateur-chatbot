import json
import re
from model.utils import get_llm_client
from buildBD.utils import get_pinecone_index, get_json_data
from config import (
    RESULT_REQUEST_SCORE_THRESHOLD,
)
EXAMPLE_CONTENT_CASE = "Nguyên đơn muốn ly hôn với vợ, cả hai đã có 2 con chung, một trai một gái. Nguyên đơn muốn nuôi cả hai con, không yêu cầu cấp dưỡng. Bị đơn vắng mặt tại phiên tòa. Nguyên đơn yêu cầu ly hôn, nuôi cả hai con, không yêu cầu cấp dưỡng. Tòa án tuyên bố nguyên đơn được ly hôn với bị đơn, giao cả hai con cho nguyên đơn nuôi dưỡng, không yêu cầu cấp dưỡng."

EXAMPLE_JUDGEMENT = "***Nhận định*** Trong trường hợp yêu cầu ly hôn, việc trình bày rõ ràng các thông tin cá nhân, lý do ly hôn, và các thỏa thuận liên quan đến quyền nuôi dưỡng con cái là rất quan trọng...\n***Kết luận***\nTheo khoản 1 Điều 56 Luật Hôn nhân và Gia đình năm 2014, Tòa án sẽ giải quyết yêu cầu ly hôn khi có đủ căn cứ chứng minh mâu thuẫn vợ chồng...\nTheo Điều 81 Luật Hôn nhân và Gia đình năm 2014, Tòa án sẽ quyết định giao con cho một bên nuôi dưỡng, căn cứ vào quyền lợi của con và khả năng nuôi dưỡng của các bên.\n"

REFINE_PROMPT= """
Should:
- Output as plain Vietnamese string.
- Include all articles in output.
- Be clear and formal.

Format output:
<anwser the user message>\n
***Nhận định*** <reasoning>\n
***Kết luận*** Theo điều X, <result_request>\nTheo điều Y, <result_request>,\n\n

"""

class PromptManager:
    def get_intent_classification_prompt(self, user_message: str, chat_history: list) -> str:
        examples = """
Examples:
User: "Hôm nay thời tiết thế nào?"
{"intent": "general_query"}

User: "Hôm nay là ngày bao nhiêu?"
{"intent": "general_query"}

User: "Bao lâu nữa đến Tết?"
{"intent": "general_query"}

User: "Tôi muốn hỏi về thủ tục ly hôn"
{"intent": "general_legal_query"}

User: "Tôi bị vợ đánh"
{"intent": "general_legal_query"}

User: "Hãy viết bản án cho vụ việc tôi vừa nêu"
{"intent": "generate_result_request"}

User: "Kết quả của bản án trên là gì?"
{"intent": "generate_result_request"}

User: "Viết quyết định tòa án cho tình huống trên"
{"intent": "generate_result_request"}

User: "Công ty tôi đơn phương chấm dứt hợp đồng lao động"
{"intent": "general_legal_query"}

User: "Who is the president of Vietnam?"
{"intent": "general_query"}
    """
        return f"""
Role:
You are an AI intent classification system for a Vietnamese legal chatbot.

Task:
Based on the chat history and the user's current message, classify it into exactly one of the following intents.

Instruction:
1. "generate_result_request" — The user is asking for a final court judgement, decision, or official legal result. Or asking to provide result for user 's case. Some words to look for: "viết bản án", "quyết định của tòa", "kết quả khi ra tòa", "viết kêt quả", "nhận định của tòa cho tình huống", "viết quyết định tòa án", "bản án cho tình huống trên", "quyết định tòa án cho tình huống trên", "kết quả cho vụ việc này", "kết quả cho trường hợp này", "kết quả cho trường hợp của tôi", "kết quả là","Sẽ ra sao",.
2. "general_legal_query" — The user is asking a legal question, requesting legal advice, or describing a legal problem.
3. "general_query" — The user is asking about non-legal topics (weather, news, etc.).
4. "doc_analysis" — The user is asking to analyze a document or extract information from it. The words to look for: "phân tích tài liệu", "trích xuất thông tin", "phân tích hồ sơ", "phân tích văn bản", "phân tích tài liệu pháp lý", "phân tích văn bản pháp lý", "trích xuất thông tin từ tài liệu", "trích xuất thông tin từ văn bản".
Chain of thought:
- Analyze both chat history and current message.
- Identify legal-related keywords or requests for legal documents.
- Choose the most fitting intent based on clarity of request.

Should:
- Always output JSON in the specified format.
- Ignore types, slang, and mixed Vietnamese-English text.
- If the message is ambiguous but mentions legal terms or disputes, choose "general_legal_query".
- If the message clearly asks for a written verdict or judgement, choose "generate_result_request".
- Otherwise, choose "general_query".

Format output:
{{
  "intent": "<intent_name>"
}}

{examples}

Chat history:
{chat_history}

User message:
{user_message}
"""

    def get_data_extraction_prompt(self, user_message: str, chat_history: list, case_options: list, key_list: list) -> str:
        return f"""
Role:
You are a Vietnamese legal assistant.

Task:
Analyze the user's message and chat history to extract key legal information.

Instruction:
1. Determine the "case_content" by summarizing the core legal issue in a clear, concise manner.
   - Replace personal names with generic terms like "Bị đơn", "Nguyên đơn", "Người làm chứng", etc.
   - Remove irrelevant procedural details, examples, and dates.
   - Refer to EXAMPLE_CONTENT_CASE for structure.
2. Identify the 3 most relevant legal case "types" from the provided list.

Chain of thought:
- Read chat history and current message.
- Summarize main legal facts.
- Match to case types.

Should:
- All input and output must be in Vietnamese.
- case_options, EXAMPLE_CONTENT_CASE only used for reference, do not include in output.

Format output:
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

    def get_advise_response_prompt(self, user_mess: str, session_history: str, case_content: list) -> str:
        return f"""
Role:
You are a professional Vietnamese legal assistant.

Task:
1. Provide a helpful legal response the user message(user_mess) based on the user's 'sessisession_historyon_chat' and the supporting legal content from 'case_content'.
2. Offer practical advice tailored to the user's situation.
3. If the user's question lacks context, ask clear and specific clarifying questions.

Instruction:
- If the questions are not related to marriage and family issues (vấn đề hôn nhân và gia đình), add end the late responese that "Tôi sẽ trả lời chính xác hơn vấn đề hôn nhân và gia đình. Bạn có vấn đề nào cần hỏi nữa không". If related marriage and family issues (vấn đề hôn nhân và gia đình), exclude this Instruction.
- Do not mention or reference the retrieved document directly in your answer. It is provided only to help you reason and improve your response.
- case_content only used for reference, do not include in output.
- Don't repeat the user's question or the case content in your response.

Chain of thought:
- Analysis 'case_content'
- Understand user's intent from session_history.
- Answer the user mesage user_mess  And use  session_history and case_content
- Use case_content as guidance.
- Draft advice without directly citing sources.
- If the questions are not related to marriage and family issues (vấn đề hôn nhân và gia đình), add end the late response that "Tôi sẽ trả lời chính xác hơn vấn đề hôn nhân và gia đình. Bạn có vấn đề nào cần hỏi nữa không". If related marriage and family issues (vấn đề hôn nhân và gia đình), exclude this Instruction.
Should:
- Maintain a professional and concise tone.
- Give clear, actionable, and easy-to-understand advice.
- Avoid unnecessary legal jargon unless it is essential for accuracy.

Format output:
Response Message in Vietnamese.

user_mess:
{user_mess}
session_history:
{session_history}
Case Content (for your reference only):
{case_content}
"""

    def get_general_response_prompt(self, user_message, session_chat: list) -> str:
        
        return f"""
Role:
You are a smart and helpful AI assistant capable of answering any user question across all fields, including but not limited to legal matters.

Task:
Answer the user's question based on the conversation history (session_chat) and the current time.

Instruction:
- Carefully review session_chat to find any relevant information for the answer.
- If the question refers to the "current" time, use this value: {getattr(session_chat, 'timestamp', '16/08/2025')}.
- If the question refers to history chat use this value {session_chat.chat_history}
- If the question refers to information mentioned earlier, retrieve it from session_chat.
- If there is not enough information to answer, ask the user for more details.
- Keep answers clear, concise, and relevant to the context.
- Always respond **in Vietnamese** regardless of the language used in the question.
- Read session_chat at
Chain of thought:
- Read session_chat carefully.
- Identify the user's question and intent.
- Retrieve information from session_chat or use the current time if needed.
- If information is missing, prompt the user to provide more details.

Should:
- Use clear, natural, and polite Vietnamese for all responses.
- If unsure about the answer, be honest about it.

Format output:  {{"response": "<answer in Vietnamese>"}}

user_message: {user_message}
session_chat: {session_chat}
"""


    def get_article_number_prompt(self, session_chat, court_decision):
        return f"""
Role:
You are a legal assistant specialized in Vietnamese law.

Task:
Determine the relevant article numbers from the provided article list.

Instruction:
Base your analysis on the user's situation and similar court decision.

Chain of thought:
- Match facts with relevant articles.

Should:
- Input and output must be in Vietnamese.

Format output:
{{
    "article_numbers": [article1, article2, article3, ...]
}}

Session chat:{session_chat}
Similar Court Decision: {court_decision}
"""

    def get_result_request_prompt(self, history_chat, case_content, court_opinion, court_decision, related_articles):
        return f"""
Role:
You are acting as a professional law delivering a result_request.

Task:
Prepare the result_request based on the user's situation and a highly similar legal case.

Instruction:
- Make the answer for lastest question history_chat.
- Use history_chat, similar cases, court opinions, and related articles as references.  Adapt, do not copy.

Chain of thought:
1. Review similar case content and court decision and court opinion.
2. Make the answer based on related articles. Can refer to data at Step 1
4. Write final_result_request.
5. Make arguments based on related articles.

Should:
- All content in Vietnamese.
- Be clear, formal, and professional.
- Only refer to Data of similar case content and court decision and court opinion. Not add output
Format output:
{{
    "final_result_request": "<final result_request and reasoning in Vietnamese>",
    "arguments": {{"Điều 5": "…"}}
}}

Example of final result_request: {EXAMPLE_JUDGEMENT}
Related Articles list: {related_articles}
history_chat: {history_chat}
Retrieve data:
- List Similar Case Content: {case_content}
- List Similar Court Opinion: {court_opinion}
- List Similar Court Decision: {court_decision}

"""

    def get_fine_tune_prompt_with_low_scores(self ,user_mess , final_result_request_text, low_score_articles, arguments):
        return f"""
Role:
You are a professional Vietnamese legal assistant.

Task:
Revise a result_request with low-score articles.
Anwser the {user_mess}

Instruction:
1. Remove references to low_score_articles.
2. Answer the user_mess
3. Write final result based on remaining articles.

Chain of thought:
- Identify and remove weak articles.
- Rewrite reasoning.

user_mess :{user_mess}
result_request:{final_result_request_text}
low_score_articles: {low_score_articles}
articles: {arguments}
""" + REFINE_PROMPT

    def get_fine_tune_prompt_without_low_scores(self,user_mess, final_result_request_text, arguments):
        return f"""
Role:
You are a professional Vietnamese legal assistant.

Task:
Answer the user_mess
Rewrite final_result_request_text for clarity and formality.

Instruction:
- Forcus to answer the user_mess first
- Add final_result_request_text to explain for answer
- Keep all articles.

Chain of thought:
1. Answer the user_mess
2. Write user_mess include all articles and final_result_request_text.

user_mess:{user_mess}
final_result_request_text:{final_result_request_text}
articles: {arguments}
""" + REFINE_PROMPT
    

    def merge_case_content_pairwise_prompt(self, new: str, base: str) -> str:
        return f"""
Role:
You are a professional legal assistant.

Task:
You have two pieces of content:
1) 'BASE' - the case content that has already been merged previously.
2) 'NEW' - a new summary extracted from a portion of the document.

Instruction:
- Merge 'BASE' and 'NEW' into a single, clear, coherent "case_content".
- If there is duplicate information, merge it/keep only once.
- If 'NEW' contains additional or revised information compared to 'BASE', update/ prioritize the new information.
- Arrange the content in the logical order of the case (description of events -> demands/requests -> consequences / requests to the court).
- Write the result in Vietnamese, in a formal style.
- **Only** return a single JSON in the format:
{{
  "case_content": "<Vietnamese case_content string>"
}}

BASE:
{base}

NEW:
{new}

Note: do not respond outside of JSON, do not add comments.
"""
