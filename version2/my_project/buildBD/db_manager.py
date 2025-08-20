import os
import json
import uuid
from typing import List, Dict, Any
from my_project.buildBD.llm_process import generate_case_summary_and_extract_key, generate_summary, embedding,merge_keys
from my_project.model.openai_core import OpenAI_Core 
from my_project.buildBD.utils import get_pinecone_index
from my_project.buildBD.chunk_data import update_chunk_data,chunk_legal_live_document_stream
import unicodedata
import hashlib
SIMILARITY_THRESHOLD = 0.90

def process_and_upsert_cases(json_file_path: str, json_file_path2: str = None) -> None:
    """
    Processes judicial cases from a JSON file, and upserts them to a Pinecone index.
    """
    # Initialize the OpenAI_Core client once
    try:
        if not os.path.exists(json_file_path):
            raise FileNotFoundError(f"File not found: {json_file_path}")

        with open(json_file_path, 'r', encoding='utf-8') as f:
            cases = json.load(f)

        if not cases:
            print("No cases found in the JSON file. Exiting.")
            return

        index = get_pinecone_index()
        upsert_vectors = []
        skipped_cases_count = 0
        consecutive_existing_cases = 0

        print(f"Starting to process {len(cases)} judicial cases for Pinecone upsert from last to first...")

        for i, case in enumerate(reversed(cases)):
            original_index = len(cases) - 1 - i
            print(f"\n--- Processing case {original_index + 1}/{len(cases)} ---")
            
            judgment_number = case.get("judgment_number", "")
            judgment_date = case.get("judgment_date", "")
            case_content = case.get("case_content", "")
            court_decision = case.get("court_decision", "")
            court_opinion = case.get("court_opinion", "")
            case_type = case.get("case_type", "")
            legal_relationship = case.get("legal_relationship", "")
            if not (judgment_number or judgment_date or case_content):
                print(f"Skipping case {original_index + 1} due to missing judgment_number, judgment_date, and case_content.")
                skipped_cases_count += 1
                consecutive_existing_cases = 0
                continue

            if judgment_number and judgment_date:
                sanitized_date = judgment_date.replace('/', '_').replace(' ', '_').replace(':', '_')
                case_id = f"{judgment_number}_{sanitized_date}"
            elif judgment_number:
                case_id = judgment_number
            elif judgment_date:
                sanitized_date = judgment_date.replace('/', '_').replace(' ', '_').replace(':', '_')
                case_id = sanitized_date
            else:
                case_id = str(uuid.uuid4())
            
            try:
                existing = index.fetch(ids=[case_id])
                if existing and existing.vectors and case_id in existing.vectors:
                    print(f"Case ID '{case_id}' already exists in index. Skipping to avoid duplicate ID.")
                    skipped_cases_count += 1
                    consecutive_existing_cases += 1
                    
                    if consecutive_existing_cases >= 3:
                        print(f"Encountered {consecutive_existing_cases} consecutive existing cases. Ending the processing.")
                        break
                    continue
                else:
                    consecutive_existing_cases = 0
            except Exception as e:
                print(f"Error fetching case ID '{case_id}': {e}. Proceeding without this check.")
                consecutive_existing_cases = 0

            embedding_vector = []
            key_list = []
            content_data = {"case_content": "", "keys": []}
            if case_content:
                print("Generating embedding and get for case content...")
                content_data = generate_case_summary_and_extract_key(case_content)
                embedding_vector = embedding(content_data.get("case_content",""))
                # update data into dropdown_options.
                key_list = content_data.get("keys","")
                if json_file_path2 and os.path.exists(json_file_path2) and case_type and key_list:
                    try:
                        update_keys_for_options(json_file_path2,legal_relationship, key_list)
                    except Exception as e:
                        print(f"Error updating dropdown options: {e}")
                else:
                    print(f"Warning: 'json_file_path2' is not provided or does not exist, or 'case_type' or 'key_list' is missing for case {case_id}. Skipping update.")
                
            else:
                print(f"Warning: 'case_content' is missing for case {case_id}. Skipping embedding and this case.")
                skipped_cases_count += 1
                consecutive_existing_cases = 0
                continue

            try:
                query_results = index.query(
                    vector=embedding_vector,
                    top_k=1,
                    include_metadata=False
                )
                if query_results and query_results.matches:
                    most_similar_match = query_results.matches[0]
                    if most_similar_match.score >= SIMILARITY_THRESHOLD:
                        print(f"Case '{case_id}' (score: {most_similar_match.score:.4f}) is highly similar to existing vector '{most_similar_match.id}'. Skipping upsert to avoid overlap.")
                        skipped_cases_count += 1
                        consecutive_existing_cases = 0
                        continue
            except Exception as e:
                print(f"Error during similarity check for case '{case_id}': {e}. Proceeding without similarity check.")
                consecutive_existing_cases = 0

            #if court_decision:
            #     print("Generating summary for court_decision...")
            #     court_decision = generate_summary(court_decision)
            # if court_opinion:
            #     print("Generating summary for court_opinion...")
            #     court_opinion = generate_summary(court_opinion)
            
            metadata = {
                "case_content_summary": content_data.get("case_content", ""),
                "keys": content_data.get("keys", []),
                "judgment_number": judgment_number,
                "judgment_date": judgment_date,
                "legal_relationship": legal_relationship,
                "case_type": case_type,
                "case_content": case_content,
                "court_decision": court_decision,
                "court_opinion": court_opinion
            }

            upsert_vectors.append({
                "id": f"{case_id}",
                "values": embedding_vector,
                "metadata": metadata
            })

            print(f"Prepared upsert data for case-{case_id}") 

            if upsert_vectors and len(upsert_vectors) >= 20:
                print(f"Upserting {len(upsert_vectors)} vectors to Pinecone...")
                batch_size = 10
                for i in range(0, len(upsert_vectors), batch_size):
                    batch = upsert_vectors[i:i + batch_size]
                    try:
                        index.upsert(vectors=batch)
                        print(f"Upserted batch {int(i/batch_size) + 1} ({len(batch)} vectors) to Pinecone.")
                    except Exception as e:
                        print(f"Error upserting batch starting with '{batch[0]['id']}': {e}")
                upsert_vectors = []
        
        # Upsert any remaining vectors
        if upsert_vectors:
            print(f"Upserting final {len(upsert_vectors)} vectors to Pinecone...")
            batch_size = 10
            for i in range(0, len(upsert_vectors), batch_size):
                batch = upsert_vectors[i:i + batch_size]
                try:
                    index.upsert(vectors=batch)
                    print(f"Upserted final batch {int(i/batch_size) + 1} ({len(batch)} vectors) to Pinecone.")
                except Exception as e:
                    print(f"Error upserting final batch starting with '{batch[0]['id']}': {e}")
        else:
            print("\nNo unique cases to upsert after checks.")

        if skipped_cases_count > 0:
            print(f"Skipped {skipped_cases_count} cases due to missing content, high similarity, or existing IDs.")

    except FileNotFoundError as e:
        print(f"Error: {e}")
    except json.JSONDecodeError:
        print(f"Error: Cannot read the JSON file '{json_file_path}'. Please check the file format.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


def delete_all_elements_in_index(index_id=0):
    try:
        index = get_pinecone_index(index_id)
        stats = index.describe_index_stats()
        
        if not stats["namespaces"]:
            print("No namespaces found in the index.")
            return
        
        for ns in stats["namespaces"].keys():
            index.delete(delete_all=True, namespace=ns)
            print(f"Deleted all vectors from namespace: {ns}")
            
    except Exception as e:
        print(f"An error occurred while deleting elements from the index: {e}")


def update_keys_for_options(json_file_path2, option_case, key_list):
    if not os.path.exists(json_file_path2):
        raise FileNotFoundError(f"File not found: {json_file_path2}")

    with open(json_file_path2, 'r', encoding='utf-8') as f:
        dropdown_options = json.load(f)
    print(f"Loaded dropdown options: {option_case}")
    for option in dropdown_options:
        #print(f"Checking option: {option['text']}")
        if option["text"] == option_case:
            print(f"Updating keys for option: {option['text']}")
            exited_keys = option.get("keys", [])
            if not exited_keys:
                option["keys"] = key_list
            else:
                merged_keys = merge_keys(key_list,exited_keys)
                option["keys"] = merged_keys
            break
        else:
            print(f"No update needed for option: {option['text']}")

    with open(json_file_path2, 'w', encoding='utf-8') as f:
        json.dump(dropdown_options, f, ensure_ascii=False, indent=4)
    print("Dropdown options updated successfully.")



def normalize_id(text: str) -> str:
    """Remove accents and convert text to ASCII for Pinecone vector IDs."""
    ascii_text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    ascii_text = ascii_text.replace(" ", "_")  # replace spaces with underscores
    return ascii_text

def make_vector_id(law_name: str, article: str, content: str) -> str:
    """Generate a Pinecone-safe vector ID using ASCII text + hash for uniqueness."""
    base_id = f"{law_name}_{article}"
    base_id = normalize_id(base_id)
    hash_val = hashlib.md5(content.encode('utf-8')).hexdigest()[:16]  # 16-char hash
    return f"{base_id}_{hash_val}"

def process_and_upsert_law(link_file: str, law_name: str, namespace="datacamp-index", batch_size=50):
    """
    Process a law PDF, split into chunks, and upsert into Pinecone.
    Supports metadata that has either 'article' or ('article_number', 'article_title').
    
    Args:
        link_file (str): Path to the law file (PDF or supported format).
        law_name (str): The law name for metadata tagging.
        namespace (str): Pinecone namespace.
        batch_size (int): Number of vectors to upsert per batch.
    """
    print(f"Processing and upserting law definitions from {link_file} for law '{law_name}' into namespace '{namespace}'...")
    
    # Get Pinecone index instance
    index = get_pinecone_index(1)

    # Stream or load chunks from the document
    chunks = chunk_legal_live_document_stream(link_file, law_name)

    upsert_batch = []
    total_upserted = 0

    for ch in chunks:
        # Get embedding vector for the chunk content
        vec = embedding(ch["content"])
        if not vec:
            continue

        # Choose correct article field depending on metadata format
        article_field = ch["metadata"].get("article") \
            or ch["metadata"].get("article_number", "")

        # Generate a Pinecone-safe vector ID
        vector_id = make_vector_id(
            ch["metadata"]["law_name"],
            article_field,
            ch["content"]
        )

        # Build metadata for Pinecone
        meta = {
            "law_name": ch["metadata"]["law_name"],
            "chapter": ch["metadata"].get("chapter", ""),
            "content": ch["content"]
        }
        # Preserve different possible article formats
        if "article" in ch["metadata"]:
            meta["article"] = ch["metadata"]["article"]
        if "article_number" in ch["metadata"]:
            meta["article_number"] = ch["metadata"]["article_number"]
            meta["article_title"] = ch["metadata"].get("article_title", "")

        # Add to the current batch
        upsert_batch.append({
            "id": vector_id,
            "values": vec,
            "metadata": meta
        })

        # Send batch to Pinecone if batch size is reached
        if len(upsert_batch) >= batch_size:
            index.upsert(vectors=upsert_batch, namespace=namespace)
            total_upserted += len(upsert_batch)
            upsert_batch.clear()

    # Upsert any remaining vectors
    if upsert_batch:
        index.upsert(vectors=upsert_batch, namespace=namespace)
        total_upserted += len(upsert_batch)

    print(f"Upserted {total_upserted} law definitions into namespace '{namespace}'")