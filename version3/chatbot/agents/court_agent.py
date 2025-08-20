from typing import Dict, Any, List
import json
from chatbot.core.prompt_manager import PromptManager
from buildBD.utils import get_pinecone_index
from config import RESULT_REQUEST_SCORE_THRESHOLD
from model.utils import get_llm_client
def tool_get_number_article(model_client, session_chat: List[dict], court_decision: str) -> List[str]:
    print("--tool_get_number_article called--")
    prompt = PromptManager().get_article_number_prompt(session_chat, court_decision)
    raw = model_client.invoke(prompt)
    text_output = raw.content if hasattr(raw, "content") else str(raw)
    try:
        return json.loads(text_output).get("article_numbers", [])
    except Exception:
        return [x.strip() for x in text_output.replace("\n", ",").split(",") if x.strip()]

def tool_get_content_article(article_numbers: List[int | str]) -> Dict[str, Any]:
    print("--tool_get_content_article called--")
    if not article_numbers:
        return {"articles": []}

    idx = get_pinecone_index(1)
    related_articles = []
    vector_dim = 1536  # đổi nếu index có dimension khác

    for num in article_numbers:
        try:
            # Convert int -> "Điều xxx"
            num_str = str(num).strip()
            if not num_str.lower().startswith("điều "):
                num_with_prefix = f"Điều {num_str}"
            else:
                num_with_prefix = num_str

            results = idx.query(
                vector=[0.0] * vector_dim,
                filter={"article_number": {"$in": [num_with_prefix]}},
                top_k=1,
                include_metadata=True,
                namespace="datacamp-index"
            )

            matches = results.get("matches", [])
            if matches:
                m = matches[0]
                md = m.get("metadata", {})
                related_articles.append({
                    "article_number": md.get("article_number", num_with_prefix),
                    "title": md.get("article_title", ""),
                    "content": md.get("content", ""),
                    "law_name": md.get("law_name", "")
                })
            else:
                print(f"[WARN] Không tìm thấy điều luật {num_with_prefix}")

        except Exception as e:
            print(f"[ERROR] Lỗi khi query điều luật {num}: {e}")
            continue

    return {"articles": related_articles}

def tool_make_result_request(model_client, history_chat: List[dict], case_content: str,
                             court_opinion: str, court_decision: str,
                             related_articles: Dict[str, Any]) -> Dict[str, Any]:
    print("--tool_make_result_request called--")
    prompt = PromptManager().get_result_request_prompt(history_chat, case_content, court_opinion, court_decision, related_articles)
    raw = model_client.invoke(prompt)
    text_output = raw.content if hasattr(raw, "content") else str(raw)
    try:
        return json.loads(text_output)
    except Exception:
        return {"final_result_request": text_output, "arguments": {}}

def tool_evaluate_result_request(model_client, result_request: Dict[str, Any]) -> List[str]:
    print("--tool_evaluate_result_request called--")
    low_score_articles = []
    if not result_request or not result_request.get("arguments"):
        print("[WARN] Không có arguments trong result_request")
        return low_score_articles
    idx = get_pinecone_index(1)
    for art_num, art_text in result_request.get("arguments", {}).items():
        print(f"[DEBUG] Evaluating article {art_num} with text: {art_text[:50]}...")  # Log first 50 chars
        try:
            emb = get_llm_client().embedding(art_text)
            res = idx.query(vector=emb, filter={"article_number": {"$in": [art_num]}}, top_k=1, include_metadata=True, namespace="datacamp-index")
            matches = res.get("matches", [])
            print(f"[DEBUG] Article {art_num} - Matches found: {len(matches)}")
            if not matches or (sum(m.get("score", 0) for m in matches) / len(matches)) < RESULT_REQUEST_SCORE_THRESHOLD:
                low_score_articles.append(art_num)
        except Exception:
            low_score_articles.append(art_num)
    return low_score_articles


def tool_refine_result_request(model_client, original_result: Dict[str, Any], low_score_articles: List[str],
                               similar_case: Dict[str, Any], session_chat: List[dict]) -> Dict[str, Any]:
    print("--tool_refine_result_request called--")
    refined_args = {k: v for k, v in original_result.get("arguments", {}).items() if k not in low_score_articles}
    if low_score_articles:
        prompt = PromptManager().get_fine_tune_prompt_with_low_scores(
            session_chat[-1].get("content",""),
            original_result.get("final_result_request", ""),
            low_score_articles,
            original_result.get("arguments", {})
        )
    else:
        prompt = PromptManager().get_fine_tune_prompt_without_low_scores(
            session_chat[-1].get("content",""),
            original_result.get("final_result_request", ""),
            original_result.get("arguments", {})
        )

    raw = model_client.invoke(prompt)
    text_output = raw.content if hasattr(raw, "content") else str(raw)
    try:
        return json.loads(text_output)
    except Exception:
        return {"final_result_request": text_output, "arguments": refined_args}

class CourtAgent:
    def __init__(self, model_client):
        self.model_client = model_client

    def handle(self, case_content: str, similar_case: Dict[str, Any], session) -> Dict[str, Any]:
        print("--CourtAgent handle called--")
        court_decision = (similar_case.get("list_court_decisions") or [""])[0]
        #print(f"Processing court decision: {court_decision}")
        article_numbers = tool_get_number_article(self.model_client, session.chat_history, court_decision)
        print(f"Extracted article numbers: {article_numbers}")
        related_articles = tool_get_content_article(article_numbers)
        #print(f"Retrieved related articles: {related_articles}")
        result_request = tool_make_result_request(
            self.model_client,
            session.chat_history,
            case_content,
            (similar_case.get("list_court_opinions") or [""])[0],
            court_decision,
            related_articles
        )
        #print(f"Generated result request: {result_request}")
        low = tool_evaluate_result_request(self.model_client, result_request)
        print(f"Low score articles: {low}")
        result_request = tool_refine_result_request(self.model_client, result_request, low, similar_case, session.chat_history)
        session.add_message("assistant", result_request.get("final_result_request", ""))
        return {"status": "success", "final_result_request": result_request.get("final_result_request", "")}
    

def test_pinecone_article_by_number(article_number: str, index_id: int = 1, namespace: str = "datacamp-index"):
    """
    Test Pinecone index để tìm điều luật theo filter article_number.
    """
    print(f"[TEST] Tìm điều luật '{article_number}' trong index id={index_id}, namespace='{namespace}'")

    try:
        idx = get_pinecone_index(index_id)
    except Exception as e:
        print(f"[ERROR] Không thể kết nối Pinecone index: {e}")
        return

    try:
        results = idx.query(
            vector=[0.0] * 1536,  # vector dummy
            top_k=5,
            include_metadata=True,
            namespace=namespace,
            filter={"article_number": {"$in": [article_number]}}
        )
    except Exception as e:
        print(f"[ERROR] Lỗi khi query Pinecone: {e}")
        return

    matches = results.get("matches", [])
    if not matches:
        print(f"[INFO] Không tìm thấy điều luật '{article_number}' trong namespace này.")
        return

    print(f"[INFO] Tìm thấy {len(matches)} kết quả:")
    for i, m in enumerate(matches, 1):
        md = m.get("metadata", {})
        print(f"  #{i} --- Score: {m.get('score')}")
        for k, v in md.items():
            print(f"    {k}: {v}")
