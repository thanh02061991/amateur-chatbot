# utils.py

from model.openai_core import OpenAI_Core
from model.hugging_face_core import HuggingFaceHAL
from model.langchain_client import LangChainCore

_llm_clients = {}

def get_llm_client(type: str = "openai"):
    type = type.lower()

    if type not in _llm_clients:
        print(f"[INIT] Creating new client for: {type}")
        if type == "openai":
            _llm_clients[type] = OpenAI_Core()
        elif type == "huggingface":
            _llm_clients[type] = HuggingFaceHAL()
        elif type == "langchain":
            _llm_clients[type] = LangChainCore()
        else:
            raise ValueError("Chỉ hỗ trợ: openai, huggingface, langchain")
    else:
        print(f"[CACHE] Returning existing client for: {type}")

    return _llm_clients[type]


# -------------------------
# TEST FUNCTION
# -------------------------
def test_llm_client():
    print("\n=== TEST START ===")

    # Test OpenAI
    o1 = get_llm_client("openai")
    o2 = get_llm_client("openai")
    print("OpenAI same object?", o1 is o2)

    # Test HuggingFace
    #h1 = get_llm_client("huggingface")
    #h2 = get_llm_client("huggingface")
    #print("HuggingFace same object?", h1 is h2)

    # Test LangChain
    l1 = get_llm_client("langchain")
    l2 = get_llm_client("langchain")
    print("LangChain same object?", l1 is l2)

    # Test cả 3 cùng tồn tại
    print("\nAll 3 clients exist?")
    print(_llm_clients)

    print("=== TEST END ===\n")


if __name__ == "__main__":
    test_llm_client()
