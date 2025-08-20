from my_project.model.openai_core import OpenAI_Core
from my_project.model.hugging_face_core import HuggingFaceHAL


def get_llm_client(type = "openai") -> OpenAI_Core:
    if type == "openai":
        return OpenAI_Core()
    elif type == "huggingface":
        return HuggingFaceHAL()
    else:
        raise ValueError("Unsupported LLM client type. Use 'openai' or 'huggingface'.")

