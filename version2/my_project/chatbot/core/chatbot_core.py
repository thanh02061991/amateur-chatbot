import json
import re
from my_project.model.hugging_face_core import HuggingFaceHAL, HuggingFaceAPIError
from my_project.model.utils import get_llm_client
from my_project.model.openai_core import OpenAIAPIError
from my_project.buildBD.utils import get_pinecone_index, get_json_data
from my_project.config import (
    EXAMPLE_SCORE_THRESHOLD, TOP_K_RETRIEVAL, VALID_INTENTS,
    HF_API_KEYS, HF_INTENT_MODEL, HF_GENERATE_MODEL,
    OPENAI_API_KEYS,
    result_request_SCORE_THRESHOLD
)
from my_project.chatbot.core.prompt_manager import PromptManager

class ChatbotCore:
    def __init__(self):
        self.pinecone_index = get_pinecone_index()
        self.total_reward = 0
        self.prompt_manager = PromptManager()

        self.hf_core = None
        self.openai_core = None

        try:
            #self.hf_core = HuggingFaceHAL(api_tokens=HF_API_KEYS)
            self.hf_core = None
            print("Initialized Hugging Face Core.")
        except ValueError as e:
            print(f"Hugging Face Core initialization failed: {e}. Intent classification might be limited.")

        try:
            self.openai_core = get_llm_client()
            print("Initialized OpenAI Core.")
        except ValueError as e:
            print(f"OpenAI Core initialization failed: {e}. Falling back where possible.")

        if not self.hf_core and not self.openai_core:
            raise RuntimeError("No functional LLM or Embedding models could be initialized. Please check your API keys and configuration.")

    def classify_user_intent(self, user_message: str, chat_history: list) -> str:
        print(f"Step 1: Classified intent for message: '{user_message}'")
        if self.openai_core:
            try:
                prompt = self.prompt_manager.get_intent_classification_prompt(user_message, chat_history)
                intent = self.openai_core.generate(prompt, max_new_tokens=16, temperature=0).strip().lower().strip("'").strip('"')
                if intent in VALID_INTENTS:
                    print(f"Intent classified by OpenAI: {intent}")
                    return intent
            except OpenAIAPIError as e:
                print(f"OpenAI intent classification failed: {e}. Trying Hugging Face...")

        # Default fallback
        return 'general_legal_query'

    def extract_data_from_user(self, user_message: str, chat_history: list) -> dict:
        print(f"Step 2: Extracting case details from user message: '{user_message}'")
        dropdown_options = get_json_data()
        case_options = [item['text'] for item in dropdown_options.get('options', [])]
        key_list = []
        for item in dropdown_options.get('options', []):
            key_list.extend(item.get('keys', []))

        prompt = self.prompt_manager.get_data_extraction_prompt(user_message, chat_history, case_options, key_list)

        try:
            if not self.openai_core:
                raise RuntimeError("No OpenAI Core available for case detail extraction.")

            llm_output = self.openai_core.generate(prompt, max_new_tokens=2000, temperature=0.0)
            json_match = re.search(r'\{.*\}', llm_output, re.DOTALL)
            if json_match:
                response_dict = json.loads(json_match.group(0))
                if 'case_types' in response_dict and not isinstance(response_dict['case_types'], list):
                    response_dict['case_types'] = [response_dict.get('case_types')]
                return response_dict
            else:
                raise ValueError("LLM response could not be parsed as JSON.")
        except (OpenAIAPIError, Exception) as e:
            print(f"Error getting case details: {e}")
            return {'case_content': user_message, 'case_types': []}

    def retrieving_similar_cases(self, case_content: str, case_types: list) -> dict:
        print(f"Step 3: Retrieving similar cases for content: '{case_content}' with types: {case_types}")
        out = {
            'list_scores': [], 'list_case_contents': [], 'list_court_opinions': [],
            'list_court_decisions': [], 'matches': []
        }
        print(f"Case content length: {len(case_content)} characters")
        if not self.openai_core:
            print("No OpenAI Core available for embedding.")
            return out
        try:
            query_emb = self.openai_core.embedding(case_content)
        except OpenAIAPIError as e:
            print(f"Error getting embedding: {e}")
            return out

        filter_criteria = {"legal_relationship": {"$in": case_types}} if case_types else None
        try:
            results = self.pinecone_index.query(
                vector=query_emb, top_k=TOP_K_RETRIEVAL,
                include_metadata=True, filter=filter_criteria
            )
            if not results.get("matches"):
                print("No similar cases found in Pinecone.")
                return out

            out['matches'] = results['matches']
            print(f"Found {len(out['matches'])} similar cases in Pinecone.")
            for match in results["matches"]:
                out['list_scores'].append(match['score'])
                out['list_case_contents'].append(match['metadata'].get('case_content_summary', ''))
                out['list_court_opinions'].append(match['metadata'].get('court_opinion', ''))
                out['list_court_decisions'].append(match['metadata'].get('court_decision', ''))
            return out
        except Exception as e:
            print(f"Error retrieving or processing similar cases from Pinecone: {e}")
            return out

    def get_response_message(self, similar_case: dict, session_chat: list, response_type: int) -> str:
        print("Step 4: Generating response message response_type:", response_type)

        data_similar_case = {"list_case_contents": [],"list_court_opinions": [], "list_court_decisions": []}

        if not similar_case or not similar_case.get('list_case_contents'):
            print("No similar case found or missing case content.")
        else:
            data_similar_case['list_case_contents'] = similar_case.get('list_case_contents', ['N/A'])
            data_similar_case['list_court_opinions'] = similar_case.get('list_court_opinions', ['N/A'])
            data_similar_case['list_court_decisions'] = similar_case.get('list_court_decisions', ['N/A'])
        
        if response_type == 0:
            prompt = self.prompt_manager.get_general_response_prompt(session_chat)
        elif response_type == 1:
            prompt = self.prompt_manager.get_advise_response_prompt(session_chat, data_similar_case.get('list_case_contents', ['N/A']))
        elif response_type == 2:
            print("Step 4.2: Generating result_request based on similar case")
            judgemt_ob = Generateresult_request(
                session_chat,
                data_similar_case.get('list_case_contents', ['N/A'])[0],
                data_similar_case.get('list_court_opinions', ['N/A'])[0],
                data_similar_case.get('list_court_decisions', ['N/A'])[0]
            )
            result_request_response = judgemt_ob.generate_result_request()
            
            return result_request_response
        else:
            raise ValueError("Invalid response type specified. Must be 0, 1, or 2.")
            
        try:
            if self.openai_core:
                return self.openai_core.generate(prompt=prompt, max_new_tokens=1024, temperature=0.7)
            elif self.hf_core:
                return self.hf_core.generate_text(prompt, model=HF_GENERATE_MODEL, max_new_tokens=1024)
            else:
                raise RuntimeError("No LLM available for response generation.")
        except (OpenAIAPIError, HuggingFaceAPIError, Exception) as e:
            print(f"Error generating response message: {e}")
            return "I'm sorry, I encountered an error while generating a response."
        
class Generateresult_request:
    def __init__(self, session_chat: str, case_content, court_opinion, court_decision):
        self.llm_core = get_llm_client()
        self.prompt_manager = PromptManager()
        self.session_chat = session_chat
        self.case_content = case_content
        self.court_opinion = court_opinion
        self.court_decision = court_decision

    def _get_number_article(self) -> list:
        article_list = []
        for article in get_json_data(1):
            metadata = article.get('metadata', {})
            article_list.append(metadata)
        print(f"Step 1: Retrieved article list")
        if not article_list:
            return []

        prompt = self.prompt_manager.get_article_number_prompt(self.session_chat, self.court_decision)

        try:
            response = self.llm_core.generate(prompt=prompt, max_new_tokens=1000, temperature=0.7)
            if not response:
                print("No response from LLM.")
                return []
            response = response.strip()
            if response.startswith("```json"):
                response = response.lstrip("```json").rstrip("```").strip()
            article_data = json.loads(response)
            return article_data.get('article_numbers', [])
        except json.JSONDecodeError as e:
            print(f"JSON decode error in get_number_article: {e}")
            return []
        except Exception as e:
            print(f"Exception in get_number_article: {e}")
            return []

    def _get_content_article(self, article_numbers: list) -> dict:
        """
        Retrieve content and metadata for each related article number.
        """
        if not article_numbers:
            return {"articles": []}
        
        articles = get_json_data(1)  

        related_articles = []
        for num in article_numbers:
            pattern = rf"\bĐiều\s*{num}\b"
            found = False
            for article in articles:
                article_number_str = article.get('metadata', {}).get('article_number', '')
                if re.search(pattern, article_number_str):
                    related_articles.append({
                        "article_number": article_number_str,
                        "metadata": article.get('metadata', {}),
                        "content": article.get('content', "")
                    })
                    found = True
                    break  
            if not found:
                print(f"Error retrieving article for {num}: Not found.")
        return {"articles": related_articles}

    def _make_the_result_request(self) -> dict:
        related_articles = self._get_content_article(self._get_number_article())
        print(f"Related articles retrieved: {related_articles}")
        prompt = self.prompt_manager.get_result_request_prompt(
            self.session_chat,
            self.case_content,
            self.court_opinion,
            self.court_decision,
            related_articles
        )
        try:
            response = self.llm_core.generate(prompt=prompt, max_new_tokens=3000, temperature=0.3)
            response = response.strip()
            if response.startswith("```json"):
                response = response.lstrip("```json").rstrip("```").strip()
            response_dict = json.loads(response)
            print(f"LLM response: {response_dict}")
            return response_dict
        except json.JSONDecodeError as e:
            print(f"JSON decode error in make_the_result_request: {e}")
            return {"final_result_request": "", "related_article": {}}
        except Exception as e:
            print(f"Exception in make_the_result_request: {e}")
            return {"final_result_request": "", "related_article": {}}

    def _evaluate_result_request(self, result_request) -> list:
        print("Evaluating result_request and related articles")
        if not result_request or not result_request.get('final_result_request'):
            print("Error: result_request is empty or does not contain a final result_request.")
            return []

        arguments = result_request.get('arguments', {})
        if len(arguments) == 0:
            print("No related articles found in the result_request.")
            return []
        low_score_found = []
        for article_number, content in arguments.items():
            if not isinstance(article_number, str) or not isinstance(content, str):
                print(f"Error: Invalid article format in arguments: {article_number}: {content}")
                return []
            score = self._evaluate_each_article(article_number, content)
            if score < result_request_SCORE_THRESHOLD:
                low_score_found.append(article_number)

        return low_score_found

    def _evaluate_each_article(self, article_number: str, content) -> float:
        if not article_number or not content:
            print("Error: No article numbers or content provided.")
            return 0.0
        print(f"Evaluating article {article_number} with content: {content}")
        idx = get_pinecone_index(1)
        query_emb = self.llm_core.embedding(content)
        filter_criteria = {"article_number": {"$in": [article_number]}}
        try:
            results = idx.query(
                vector=query_emb, top_k=1,
                include_metadata=True, filter=filter_criteria, namespace="datacamp-index"
            )
            if not results.get("matches"):
                print("No related articles found in Pinecone.")
                return 0.0

            total_score = sum(match['score'] for match in results["matches"])
            print(f"Total score for article {article_number}: {total_score}")
            return total_score / len(results["matches"]) if results["matches"] else 0.0
        except Exception as e:
            print(f"Error retrieving or processing related articles from Pinecone: {e}")
            return 0.0

    def generate_result_request(self) -> dict:
        result_request = self._make_the_result_request()
        if not result_request or not result_request.get('final_result_request'):
            print("Error: Failed to generate a valid result_request.", result_request)
            return {"final_result_request": "", "related_article": {}}
        low_score_articles = self._evaluate_result_request(result_request)
        final_result_request_text = result_request.get('final_result_request', '')
        arguments = result_request.get('arguments', {})
        print(f"Initial result_request generated: {final_result_request_text}")
        print(f"Low score articles found: {low_score_articles}")
        response = None
        print(len(low_score_articles), "low score articles found")

        if len(low_score_articles) > 0:
            prompt = self.prompt_manager.get_fine_tune_prompt_with_low_scores(
                final_result_request_text,
                low_score_articles,
                arguments
            )
        else:
            prompt = self.prompt_manager.get_fine_tune_prompt_without_low_scores(
                final_result_request_text,
                arguments
            )
        try:
            response = self.llm_core.generate(prompt=prompt, max_new_tokens=1500, temperature=0.3)
            print("LLM response:", response)
            if response:
                response = response.strip()
                if response.startswith("```json"):
                    response = response.lstrip("```json").rstrip("```").strip()
            else:
                print("Error: LLM response is empty.")
                return "Error: LLM response is empty."
        except Exception as e:
            print(f"Error generating final result_request without low-score articles: {e}")
            return {"final_result_request": "", "related_article": {}}
        return response