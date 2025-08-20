import os
from pinecone import Pinecone
from config import PINECONE_API_KEY, PINECONE_INDEX, PINECONE_INDEX_1,DROPDOWN_OPTIONS_FILE,PINECONE_INDEX_2
import json

# Initialize Pinecone client
PC = Pinecone(api_key=PINECONE_API_KEY)
info = PC.describe_index(PINECONE_INDEX)
print("Tên index:", PINECONE_INDEX)
print("Dimension:", info.dimension)
print("Metric:", info.metric)
def get_pinecone_index(index=0):
    if index == 0:
        return PC.Index(PINECONE_INDEX)
    elif index == 1:
        return PC.Index(PINECONE_INDEX_1)
    elif index == 2:
        return PC.Index(PINECONE_INDEX_2)
    else:
        raise ValueError("Invalid index selector.")

# For Json serialization
DROPDOWN_OPTIONS = {"options": []}
try:
    with open(DROPDOWN_OPTIONS_FILE, 'r', encoding='utf-8') as f:
        dropdown_list = json.load(f)
        DROPDOWN_OPTIONS = {"options": dropdown_list}
        if not isinstance(DROPDOWN_OPTIONS.get('options'), list):
            print(f"Warning: Format of {DROPDOWN_OPTIONS_FILE} is unexpected. Expected a dict with an 'options' list.")
except FileNotFoundError:
    print(f"Warning: Dropdown options file not found at {DROPDOWN_OPTIONS_FILE}. Features may be limited.")
except json.JSONDecodeError:
    print(f"Warning: Could not decode JSON from {DROPDOWN_OPTIONS_FILE}. Please check file format.")

ARTICLE_LIST = []
try:
    with open(os.getenv("ARTICLE_FILE_PATH", 'data/law_data/articles.json'), 'r', encoding='utf-8') as f:
        ARTICLE_LIST = json.load(f)
        if not isinstance(ARTICLE_LIST, list):
            print(f"Warning: Format of article file is unexpected. Expected a list of articles.")
except FileNotFoundError:
    print(f"Warning: Article file not found at {os.getenv('ARTICLE_FILE_PATH', 'data/law_data/articles.json')}. Features may be limited.")
except json.JSONDecodeError:
    print(f"Warning: Could not decode JSON from article file. Please check file format.")

def get_json_data(index = 0):
    if index == 0:
        return DROPDOWN_OPTIONS
    elif index == 1:
        return ARTICLE_LIST
    else:
        raise ValueError("Invalid index selector. Use 0 for dropdown options or 1 for article list.")

def update_to_json(data, index=0):
    if index == 0:
        with open(DROPDOWN_OPTIONS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"Updated dropdown options in {DROPDOWN_OPTIONS_FILE}")
    elif index == 1:
        with open(os.getenv("ARTICLE_FILE_PATH", 'data/law_data/articles.json'), 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"Updated article list in {os.getenv('ARTICLE_FILE_PATH', 'data/law_data/articles.json')}")
    else:
        raise ValueError("Invalid index selector. Use 0 for dropdown options or 1 for article list.")
