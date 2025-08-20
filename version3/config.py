# config.py

import os
from dotenv import load_dotenv

# Load environment variables from a .env file
load_dotenv()

# Hugging Face API Configuration
# HF_API_KEYS should be a comma-separated string of tokens in your .env file
HF_API_KEYS = [token.strip() for token in os.getenv("HF_API_KEYS", "").split(',') if token.strip()]
HF_INTENT_MODEL = "facebook/bart-large-mnli"
HF_SUMMARY_MODEL = "facebook/bart-large-cnn"
HF_GENERATE_MODEL = "gpt2" # Default generate model for Hugging Face

# OpenAI API Configuration (General, non-Azure)
# OPENAI_API_KEYS should be a comma-separated string of keys in your .env file
OPENAI_API_KEYS = [key.strip() for key in os.getenv("OPENAI_API_KEYS", "").split(',') if key.strip()]

# Azure OpenAI Configuration (Your existing setup)
AZURE_OPENAI_VERSION = os.getenv("AZURE_OPENAI_VERSION")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_EMB_API_KEY = os.getenv("AZURE_OPENAI_EMB_API_KEY")
AZURE_OPENAI_MODEL = os.getenv("AZURE_OPENAI_MODEL") # For chat completions
AZURE_OPENAI_EMB_MODEL = os.getenv("AZURE_OPENAI_EMB_MODEL") # For embeddings

USE_AZURE_OPENAI = os.getenv("USE_AZURE_OPENAI", "True").lower() == "true"

# Chatbot Logic Constants
EXAMPLE_SCORE_THRESHOLD = 0.8
RESULT_REQUEST_SCORE_THRESHOLD =0.5
TOP_K_RETRIEVAL = 3
DROPDOWN_OPTIONS_FILE = 'data/law_data/dropdown_options.json'

# Session Management
SESSION_FOLDER = "data/chat_sessions"

# Intent Classification
VALID_INTENTS = {'generate_result_request', 'general_legal_query',  'general_query', 'doc_analysis'}

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "legal-assistant-index")
PINECONE_INDEX_1 = os.getenv("PINECONE_INDEX_1", "legal-assistant-dropdown-index")
PINECONE_INDEX_2 = os.getenv("PINECONE_INDEX_2", "pinecone-datacamp")


