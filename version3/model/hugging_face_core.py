
import requests
import time
from typing import List, Dict, Any
from transformers import AutoTokenizer

class HuggingFaceAPIError(Exception):
    """Custom exception for Hugging Face API errors."""
    def __init__(self, message, request=None):
        super().__init__(message)
        self.request = request

class HuggingFaceHAL:
    """
    Hugging Face API utility with token rotation and batch processing.
    """
    def __init__(self, api_tokens: List[str]):
        if not api_tokens:
            raise ValueError("No Hugging Face API tokens provided. Please check config.py or .env.")
        self.api_tokens = api_tokens
        self.token_index = 0
        self._tokenizer_cache = {}

    def _get_headers(self):
        return {"Authorization": f"Bearer {self.api_tokens[self.token_index]}"}

    def _rotate_token(self):
        self.token_index = (self.token_index + 1) % len(self.api_tokens)
        print(f"[HuggingFaceHAL] Switched to API token #{self.token_index}")

    def _count_tokens(self, text: str, model_name: str) -> int:
        if model_name not in self._tokenizer_cache:
            try:
                self._tokenizer_cache[model_name] = AutoTokenizer.from_pretrained(model_name)
            except Exception as e:
                raise HuggingFaceAPIError(f"Tokenizer load failed for {model_name}: {e}")
        tokenizer = self._tokenizer_cache[model_name]
        tokens = tokenizer.encode(text)
        token_count = len(tokens)
        print(f"[HuggingFaceHAL] Token count for model '{model_name}': {token_count}")
        return token_count

    def _send_request(self, api_url, payload):
        for attempt in range(len(self.api_tokens)):
            headers = self._get_headers()
            response = requests.post(api_url, headers=headers, json=payload)
            if response.status_code == 429: # Rate limit
                self._rotate_token()
                print("[HuggingFaceHAL] Rate limit hit, trying next token...")
                time.sleep(1) # Wait a bit before retrying
                continue
            if response.status_code != 200:
                raise HuggingFaceAPIError(f"API call failed: {response.text}")
            return response.json()
        raise HuggingFaceAPIError("All tokens are rate-limited or invalid.")

    def classify_intent(self, text: str, candidate_intents: List[str], model: str) -> Dict[str, Any]:
        self._count_tokens(text, model)
        api_url = f"https://api-inference.huggingface.co/models/{model}"
        payload = {"inputs": text, "parameters": {"candidate_labels": candidate_intents}}
        result = self._send_request(api_url, payload)
        if 'labels' in result:
            return {"intent": result['labels'][0], "scores": dict(zip(result['labels'], result['scores']))}
        else:
            raise HuggingFaceAPIError(f"Unexpected response: {result}")

    def summarize_text(self, text: str, model: str, max_length: int = 130, min_length: int = 30) -> str:
        self._count_tokens(text, model)
        api_url = f"https://api-inference.huggingface.co/models/{model}"
        payload = {"inputs": text, "parameters": {"max_length": max_length, "min_length": min_length}}
        result = self._send_request(api_url, payload)
        if isinstance(result, list) and 'summary_text' in result[0]:
            return result[0]['summary_text']
        else:
            raise HuggingFaceAPIError(f"Unexpected response: {result}")

    def generate_text(self, prompt: str, model: str, max_new_tokens: int = 50) -> str:
        self._count_tokens(prompt, model)
        api_url = f"https://api-inference.huggingface.co/models/{model}"
        payload = {"inputs": prompt, "parameters": {"max_new_tokens": max_new_tokens}}
        result = self._send_request(api_url, payload)
        if isinstance(result, list) and 'generated_text' in result[0]:
            return result[0]['generated_text']
        else:
            raise HuggingFaceAPIError(f"Unexpected response: {result}")

