

from langchain_openai import ChatOpenAI, AzureChatOpenAI
from model.openai_core import OpenAI_Core
import config
class LangChainCore:
    def __init__(self):
        self.core_client = OpenAI_Core()

    def get_langchain_llm(
        self,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        streaming: bool = False,
        model_override: str = None
    ):
        """
        Return LangChain ChatOpenAI (or AzureChatOpenAI) instance.
        """
        if config.USE_AZURE_OPENAI:
            return AzureChatOpenAI(
                deployment_name=model_override or config.AZURE_OPENAI_MODEL,
                api_version=config.AZURE_OPENAI_VERSION,  
                azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
                api_key=config.AZURE_OPENAI_API_KEY,
                temperature=temperature,
                max_tokens=max_tokens,
                streaming=streaming
            )
        else:
            return ChatOpenAI(
                model=model_override or self.core_client.chat_model_name,
                openai_api_key=self.core_client.api_keys[self.core_client.key_index],
                temperature=temperature,
                max_tokens=max_tokens,
                streaming=streaming
            )