# chatbot/agents/analysis_agent.py
from typing import Generator, List, Dict, Any, Optional, Tuple
from collections import Counter
import json
import math

from chatbot.core.prompt_manager import PromptManager
from model.utils import get_llm_client
from buildBD.utils import get_pinecone_index
from chatbot.core.session_manager import Session
from chatbot.agents.legal_agent import LegalAdvisorAgent
from chatbot.core.prompt_manager import PromptManager
# -----------------------
# Helpers: streaming + chunking
# -----------------------
def tool_stream_words(text: str, chunk_word_size: int = 10) -> Generator[str, None, None]:
    print("--tool_stream_words called--")
    words = text.split()
    total = len(words)
    print(f"[INFO] Total words: {total}, chunk_word_size: {chunk_word_size}")
    for i in range(0, total, chunk_word_size):
        yield " ".join(words[i:i + chunk_word_size])

def chunk_text_by_words(text: str, chunk_size_words: int = 500, overlap_words: int = 50) -> List[str]:
    print("--chunk_text_by_words called--")
    words = text.split()
    n = len(words)
    if n == 0:
        return []

    if chunk_size_words <= 0:
        raise ValueError("chunk_size_words must be > 0")

    step = max(1, chunk_size_words - overlap_words)
    chunks = []
    for start in range(0, n, step):
        chunk_words = words[start:start + chunk_size_words]
        if not chunk_words:
            break
        chunks.append(" ".join(chunk_words).strip())
    print(f"[INFO] Created {len(chunks)} chunks (chunk_size={chunk_size_words}, overlap={overlap_words})")
    return chunks

# -----------------------
# Helpers: LLM extract per-chunk and merge
# -----------------------
def _extract_from_chunk_with_prompt(model_client, chunk: str) -> Dict[str, Any]:
    prompt = PromptManager().get_data_extraction_prompt(
        user_message=chunk,
        chat_history=[], 
        case_options=[],
        key_list=[]
    )
    raw = model_client.invoke(prompt)
    text_output = raw.content if hasattr(raw, "content") else str(raw)
    try:
        out = json.loads(text_output)
        return {
            "case_content": out.get("case_content", "").strip(),
        }
    except Exception:
        return {
            "case_content": chunk.strip()[:5000],
        }

# --- merged utilities: incremental 2-input merge ---
def tool_merge_case_content_pairwise(model_client, base_case_content: str, new_chunk_content: str) -> str:
    print("--tool_merge_case_content_pairwise called--")
    # defensive
    base = (base_case_content or "").strip()
    new = (new_chunk_content or "").strip()
    if not base:
        return new
    if not new:
        return base

    prompt = PromptManager().merge_case_content_pairwise_prompt(base_case_content,new_chunk_content)
    raw = model_client.invoke(prompt)
    text_output = raw.content if hasattr(raw, "content") else str(raw)

    try:
        obj = json.loads(text_output)
        merged = obj.get("case_content", "").strip()
        if merged:
            return merged
    except Exception:
        pass

    combined = base + "\n" + new
    sentences = [s.strip() for s in combined.split(".") if s.strip()]
    seen = set()
    out_sents = []
    for s in sentences:
        key = s.lower()
        if key not in seen:
            seen.add(key)
            out_sents.append(s)
    fallback_merged = ". ".join(out_sents).strip()
    if fallback_merged and not fallback_merged.endswith("."):
        fallback_merged += "."
    return fallback_merged

def tool_merge_incremental(model_client, initial_case_content: str, new_snippets: List[str]) -> str:
    """
    Merge a list of new_snippets into initial_case_content incrementally using pairwise merge function.
    Returns final merged_case_content.
    """
    print("--tool_merge_incremental called--")
    acc = (initial_case_content or "").strip()
    for i, snip in enumerate(new_snippets):
        print(f"[DEBUG] Merging snippet {i+1}/{len(new_snippets)} (len ~ {len(snip.split())} words)")
        try:
            acc = tool_merge_case_content_pairwise(model_client, acc, snip)
        except Exception as e:
            print(f"[WARN] Lỗi khi merge snippet {i}: {e}")
            # fallback: nối
            acc = (acc + "\n" + snip).strip()
    return acc

# --- Update DocAnalysisAgent.handle (excerpt) to use incremental merge ---
class DocAnalysisAgent:
    def __init__(self, model_client: Any):
        self.model_client = model_client
    def handle(
        self,
        file_text: str,
        session: Session,
        chunk_size_words: int = 500,
        overlap_words: int = 50,
        save_to_pinecone: bool = False,
        pinecone_namespace: str = "pinecone-datacamp"
    ) -> Dict[str, Any]:
        print("--DocAnalysisAgent.handle called (incremental merge mode)--")
        chunks = chunk_text_by_words(file_text, chunk_size_words, overlap_words)
        if not chunks:
            return {"status": "error", "reason": "Empty document"}

        extracted_snippets = []

        for i, chunk in enumerate(chunks):
            print(f"[INFO] Extracting from chunk {i+1}/{len(chunks)}")
            extracted = _extract_from_chunk_with_prompt(self.model_client, chunk)
            snippet = extracted.get("case_content", "").strip()
            if snippet:
                extracted_snippets.append(snippet)

            if save_to_pinecone:
                try:
                    idx = get_pinecone_index(2)
                    emb_model = get_llm_client("openai")
                    emb = emb_model.embedding(chunk)
                    vec = {
                        "id": f"{session.session_id}-chunk-{i}",
                        "values": emb,
                        "metadata": {
                            "session_id": session.session_id,
                            "chunk_index": i,
                            "content": chunk[:2000],
                            "source": "uploaded_doc"
                        }
                    }
                    idx.upsert(vectors=[vec], namespace=pinecone_namespace)
                except Exception as e:
                    print(f"[WARN] pinecone upsert error for chunk {i}: {e}")
        starting_base = getattr(session, "case_content", "") or ""
        merged_case_content = tool_merge_incremental(self.model_client, starting_base, extracted_snippets)

        return {
            "case_content": merged_case_content
        }
