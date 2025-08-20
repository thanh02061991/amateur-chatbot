from my_project.model.utils import get_llm_client
from typing import List, Dict, Any
import json
llm = get_llm_client("openai")
def generate_summary(text: str) -> str:
    prompt = """"
        You are a legal expert. Your tasks are:
        1. Summarize the following Vietnamese legal text.
        2. Replace all personal information with generic terms like "Bị đơn", "Nguyên đơn", "Người làm chứng", etc.
        3. Remove all examples, personal information, and unnecessary details and date.
        "Keep all information điều khoản, legal type, legal name metioned. "
        "Input and output are in Vietnamese.\n"
        f"Legal text:\n{text}\nSummary:"
    """
    try:
        summary = llm.generate(prompt=prompt)
        return summary
    except Exception as e:
        print(f"Summary error: {e}")
        return "Error to create summary."

def generate_case_summary_and_extract_key(case_content: str) -> dict:
    prompt = (
        "You are a Vietnamese legal assistant specialized in summarizing court cases for semantic search. "
        "- Exclude personal identifiers or redundant procedural details.\n\n"
        "Given the full text of a Vietnamese civil or criminal case, perform the following tasks:\n\n"
        "1. Write a concise and coherent summary of the case under the key 'case_content'. This summary should:\n"
        "- Clearly describe the parties involved, legal relationship, key facts, legal issues, and outcome.\n"
        "- Replace all personal information with generic terms like 'Bị đơn', 'Nguyên đơn', 'Người làm chứng', etc.\n"
        "- Remove all examples, personal information, unnecessary details, and dates.\n"
        "- Follow the structure and tone shown in {EXAMPLE_CONTENT_CASE}, but do not copy or reuse any actual content from it.\n"
        "- Be written in neutral, formal Vietnamese suitable for case comparison.\n\n"
        "2. Extract a list of important legal and contextual keywords under the key 'keys'. The list should:\n"
        "- Include legal terms (e.g., ly hôn, nuôi con, không đăng ký kết hôn, án phí...)\n"
        "- Include relevant behaviors, roles, legal articles (if mentioned), and context keywords (e.g., mâu thuẫn, không cấp dưỡng, bị đơn vắng mặt...)\n"
        "- Be in lowercase Vietnamese.\n\n"
        "Respond in JSON format as:\n"
        "{\n"
        "  \"case_content\": \"<summary in Vietnamese>\",\n"
        "  \"keys\": [\"<keyword1>\", \"<keyword2>\", ...]\n"
        "}\n\n"
        "Input case text:\n"
        f"{case_content}\n"
    )

    out = {"case_content": "", "keys": []}
    try:
        response = llm.generate(prompt=prompt,max_new_tokens=5000)
        response = response.strip()
        # Remove markdown code fences if they exist
        if response.startswith("```json"):
            response = response.lstrip("```json").rstrip("```").strip()
            
        if not response:
            print("No response from LLM.")
            return out
        print(f"LLM response: {response}")
        summary_dict = json.loads(response) 
        return summary_dict
    except json.JSONDecodeError as e:
        print(f"JSON decode error in generate_case_summary: {e}")
        return {"case_content": "", "keys": []}
    except Exception as e:
        print(f"generate_case_summary: {e}")
        return {"case_content": "", "keys": []}


def embedding(text: str) :
    try:
        embedding_vector = llm.embedding(text)
        return embedding_vector
    except Exception as e:
        print(f"Embedding error: {e}")
        return []

from typing import List
import json

def merge_keys(new_list: List[str], existing_list: List[str]) -> List[str]:
    print(f"Merging new list: {new_list} with existing list: {existing_list}")
    prompt = (
        "You are a professional assistant specialized in semantic text deduplication.\n "
        "Given two lists of VietNamese phrases, merge them into a single list.\n "
        "Remove any phrases that have the same or similar meaning, even if they are worded differently.\n "
        "Only keep one representative phrase for each meaning.\n "
        "Keep the output list don't over 50 phrases\\n"
        f"List 1:\n{new_list}\n"
        f"List 2:\n{existing_list}\n"
        "Respond in JSON format as:\n"
        "{\n"
        "  \"merged_phrases\": [\"<phrase1>\", \"<phrase2>\", ...]\n"
        "}\n\n"
    )
    try:
        response = llm.generate(prompt=prompt, max_new_tokens=1000).strip()
        print(f"merge_keys: {response}")
        if response.startswith("```json"):
            response = response.replace("```json", "").replace("```", "").strip()
        data = json.loads(response)
        merged = data.get("merged_phrases", [])
        print(f"merge_keys result: {merged}")
        return merged
    except json.JSONDecodeError as e:
        print(f"JSON decode error in merge_keys: {e}")
        return []
    except Exception as e:
        print(f"Exception in merge_keys: {e}")
        return []