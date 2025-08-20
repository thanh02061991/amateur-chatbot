# openai_core.py

import os
import time
from openai import AzureOpenAI, APIError
from config import (
    AZURE_OPENAI_VERSION,
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_MODEL,
    AZURE_OPENAI_EMB_MODEL,
    OPENAI_API_KEYS,
    AZURE_OPENAI_EMB_API_KEY,
    AZURE_OPENAI_EMB_MODEL,
    USE_AZURE_OPENAI
)
import tiktoken
from typing import List, Dict, Any

class OpenAIAPIError(Exception):
    """Custom exception for OpenAI API errors."""
    def __init__(self, message, request=None):
        super().__init__(message)
        self.request = request

class OpenAI_Core:
    """
    Manages interactions with OpenAI's API, either directly or via Azure.
    Handles embedding and text generation.
    """
    def __init__(self):
        self.api_keys = OPENAI_API_KEYS
        self.key_index = 0
        self.use_azure = USE_AZURE_OPENAI

        if self.use_azure:
            if not all([AZURE_OPENAI_API_KEY, AZURE_OPENAI_VERSION, AZURE_OPENAI_ENDPOINT]):
                raise ValueError("Missing one or more required Azure configuration variables.")
            self.client = AzureOpenAI(
                api_version=AZURE_OPENAI_VERSION,
                azure_endpoint=AZURE_OPENAI_ENDPOINT,
                api_key=AZURE_OPENAI_API_KEY,
            )
            self.clientEB = AzureOpenAI(
                api_version=AZURE_OPENAI_VERSION,
                azure_endpoint=AZURE_OPENAI_ENDPOINT,
                api_key=AZURE_OPENAI_EMB_API_KEY,
            )
            self.chat_model_name = AZURE_OPENAI_MODEL
            self.embedding_model_name = AZURE_OPENAI_EMB_MODEL
            print("Initialized Azure OpenAI client.")

    def _set_api_key(self):
        if not self.use_azure:
            os.environ["OPENAI_API_KEY"] = self.api_keys[self.key_index]
            print(f"Switched to OpenAI API key #{self.key_index}")

    def _rotate_key(self):
        if not self.use_azure:
            self.key_index = (self.key_index + 1) % len(self.api_keys)
            self._set_api_key()
            time.sleep(1) # Wait to avoid hitting rate limits immediately

    def _count_tokens(self, text: str, model_name: str) -> int:
        try:
            encoding = tiktoken.encoding_for_model(model_name)
            return len(encoding.encode(text))
        except KeyError:
            print(f"Warning: Tokenizer not found for model '{model_name}'. Estimating tokens.")
            return len(text.split())

    def embedding(self, text: str) -> List[float]:
        self._set_api_key()
        try:
            for _ in range(len(self.api_keys) if not self.use_azure else 1):
                response = self.clientEB.embeddings.create(
                    input=text,
                    model=self.embedding_model_name
                )
                return response.data[0].embedding
        except APIError as e:
            if "rate limit" in str(e).lower() and not self.use_azure:
                self._rotate_key()
                print(f"Rate limit hit. Retrying with new key...")
            raise OpenAIAPIError(f"Embedding failed: {e}")
        except Exception as e:
            raise OpenAIAPIError(f"Embedding failed with an unexpected error: {e}")
        
        raise OpenAIAPIError("All API keys are rate-limited or invalid for embedding.")

    def generate(self, prompt: str, max_new_tokens: int = 1000, temperature: float = 0.7) -> str:
        self._set_api_key()
        messages = [{"role": "user", "content": prompt}]
        
        try:
            for _ in range(len(self.api_keys) if not self.use_azure else 1):
                response = self.client.chat.completions.create(
                    model=self.chat_model_name,
                    messages=messages,
                    max_tokens=max_new_tokens,
                    temperature=temperature
                )
                return response.choices[0].message.content.strip()
        except APIError as e:
            if "rate limit" in str(e).lower() and not self.use_azure:
                self._rotate_key()
                print(f"Rate limit hit. Retrying with new key...")
            raise OpenAIAPIError(f"Text generation failed: {e}")
        except Exception as e:
            raise OpenAIAPIError(f"Text generation failed with an unexpected error: {e}")
        
        raise OpenAIAPIError("All API keys are rate-limited or invalid for text generation.")
    
    def return_llm_client(self,type = 0) -> AzureOpenAI:
        if type == 0:
            return self.client
        elif type == 1:
            return self.clientEB
        else:  
            raise ValueError("Invalid type specified. Use 0 for chat client or 1 for embedding client.")

