import pdfplumber
import requests
import json
import re
import os
import urllib3
import shutil
import re
from typing import List, Dict
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextContainer
from my_project.buildBD.utils import update_to_json
# Disable insecure request warnings for SSL verification bypass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def download_pdf(pdf_url, save_path):
    """
    Downloads a PDF file from a URL and saves it to a specified path.
    """
    try:
        # Bypass SSL certificate verification for the request
        response = requests.get(pdf_url, stream=True, verify=False)
        response.raise_for_status()  # Check for HTTP errors

        with open(save_path, 'wb') as pdf_file:
            for chunk in response.iter_content(chunk_size=8192):
                pdf_file.write(chunk)
        print(f"Successfully downloaded PDF: {save_path}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"Error downloading PDF from {pdf_url}: {e}")
        return False

def extract_text_from_pdf(pdf_path):
    """
    Extracts raw text from a PDF file.
    Uses pdfplumber to try and preserve the layout (including line breaks).
    """
    text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                # extract_text() attempts to preserve the layout, including line breaks
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n\n"  # Add 2 line breaks between pages
                print(f"Extracted page {i+1}")
        return text
    except Exception as e:
        print(f"Error extracting text from PDF {pdf_path}: {e}")
        return None

def preprocess_text(text):
    """
    **REVISED:** Preprocesses text by standardizing whitespace and removing unwanted characters,
    but it now preserves important line breaks to maintain document structure.
    """
    print("Preprocessing text...")
    if not text:
        return ""
        
    # Split the text into lines to process them individually
    lines = text.split('\n')
    cleaned_lines = []

    for line in lines:
        # Remove control characters, non-breaking spaces, and non-printable characters
        line = re.sub(r'[\x00-\x1F\x7F-\x9F]', '', line)
        
        # Replace multiple spaces with a single space within each line
        line = re.sub(r' +', ' ', line)
        
        # Remove leading/trailing whitespace from the line
        line = line.strip()
        
        if line: # Only keep lines that are not empty after stripping
            cleaned_lines.append(line)

    # Join the lines back together with newlines
    cleaned_text = "\n".join(cleaned_lines)
    
    # Optional: Consolidate multiple blank lines into a single blank line
    cleaned_text = re.sub(r'\n\s*\n', '\n\n', cleaned_text)
    
    return cleaned_text.strip()

def simple_text_to_markdown(text):
    """
    Converts raw text to simple Markdown.
    This is a heuristic process and not perfect, only adds basic formatting.
    """
    print("Converting text to simple Markdown...")
    lines = text.split('\n')
    markdown_lines = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Try to identify main headings (uppercase, short)
        if len(line) < 80 and line.isupper() and not line.startswith(('1.', '2.', '3.')):
            markdown_lines.append(f"# {line}\n")
        # Identify subheadings with numbers or letters followed by a period
        elif re.match(r'^\d+\.\s', line) or re.match(r'^[a-zA-Z]\.\s', line):
            markdown_lines.append(f"## {line}\n")
        # Identify bulleted lists
        elif line.startswith(('-', '*')):
            markdown_lines.append(f"* {line.lstrip('-* ').strip()}\n")
        else:
            markdown_lines.append(line + "\n")
            
    return "".join(markdown_lines)

def chunk_by_keywords(text):
    """
    **REVISED:** Splits text into sections based on specific Vietnamese headings
    using a more robust regular expression approach.
    """
    headings = [
        "NỘI DUNG VỤ ÁN",
        "NHẬN ĐỊNH CỦA TÒA ÁN",
        "QUYẾT ĐỊNH"
    ]
    
    chunks = {h: "" for h in headings}
    
    # Create a regex pattern to find all headings at once, with optional numbers
    pattern = r'(' + '|'.join(headings) + r')\s*(?:[0-9]+\.)?'
    
    # Find all matches and their starting positions
    matches = list(re.finditer(pattern, text))
    
    if not matches:
        print("No headings found.")
        return chunks
        
    last_pos = 0
    for i, match in enumerate(matches):
        heading_text = match.group(1).strip()
        start_pos = match.start()
        
        # The content of the previous chunk ends at the current match's start position
        if i > 0:
            prev_match = matches[i-1]
            prev_heading_text = prev_match.group(1).strip()
            chunks[prev_heading_text] = text[last_pos:start_pos].strip()

        # Update the start position for the next content chunk
        last_pos = match.end()

    # The last chunk goes from the end of the last matched heading to the end of the text
    last_match = matches[-1]
    last_heading_text = last_match.group(1).strip()
    chunks[last_heading_text] = text[last_pos:].strip()
            
    print("\n--- Chunked Sections ---")
    
    return chunks


def process_judicial_case(pdf_url, output_dir="processed_cases"):
    """
    Processes the entire pipeline for a judicial case from a PDF URL.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    processed_results = []
    
    file_name = pdf_url.split('/')[-1]
    pdf_local_path = os.path.join(output_dir, file_name)
    markdown_output_path = os.path.join(output_dir, file_name.replace(".pdf", ".md"))
    chunks_output_path = os.path.join(output_dir, file_name.replace(".pdf", "_chunks.json"))

    print(f"\n--- Processing file: {file_name} ---")

    # 1. Download PDF
    if not download_pdf(pdf_url, pdf_local_path):
        return

    # 2. Extract text from PDF
    raw_text = extract_text_from_pdf(pdf_local_path)
    print(f"Raw text extracted from PDF ({len(raw_text)} characters):")
    if not raw_text:
        return

    # 3. Preprocess text
    preprocessed_text = preprocess_text(raw_text)
    print("Part of the preprocessed text:")
    print(preprocessed_text[:500] + "..." if len(preprocessed_text) > 500 else preprocessed_text)

    # 4. Convert to simple Markdown
    markdown_content = simple_text_to_markdown(preprocessed_text)
    with open(markdown_output_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    print(f"Markdown file created at: {markdown_output_path}")

    # 5. Chunk the text based on keywords
    chunks = chunk_by_keywords(preprocessed_text) # Use preprocessed text for chunking
    
    # Print and save the chunks
    print("\n--- Processed chunks ---")
    for key, value in chunks.items():
        print(f"\n### {key}:\n{value[:500]}..." if len(value) > 500 else f"\n### {key}:\n{value}")
    
    with open(chunks_output_path, 'w', encoding='utf-8') as f:
        json.dump(chunks, f, ensure_ascii=False, indent=3)
    print(f"\nSaved chunks to JSON file at: {chunks_output_path}")

    processed_results.append({
        "chunks_data": chunks 
    })
    
    return processed_results


def extract_pdf_urls_from_json(json_file_path):
    """
    Extracts all PDF file URLs from a JSON file.
    
    Args:
        json_file_path (str): Path to the JSON file containing the list of cases.
        
    Returns:
        list: A list containing the PDF file URL strings.
              Returns None if the file does not exist or an error occurs while reading.
    """
    pdf_urls = []
    try:
        # Open and read the content of the JSON file
        with open(json_file_path, 'r', encoding='utf-8') as f:
            cases = json.load(f)
        
        # Iterate through the list of cases
        for case in cases:
            # Check if the 'pdf_file_url' field exists and append it to the list
            if 'pdf_file_url' in case:
                pdf_urls.append(case['pdf_file_url'])
    except FileNotFoundError:
        print(f"Error: File not found at path '{json_file_path}'")
        return None
    except json.JSONDecodeError:
        print(f"Error: Cannot read the JSON file '{json_file_path}'. Please check the file format.")
        return None
        
    return pdf_urls

def update_chunk_data(json_file_path):
    """
    Processes all cases from a JSON file and updates the JSON object with the
    extracted content chunks. It saves the results to the original JSON file.
    It also cleans up the temporary files and folders created during the process.
    """
    try:
        # Open and read the content of the JSON file
        with open(json_file_path, 'r', encoding='utf-8') as f:
            cases = json.load(f)
        
        # Iterate through the list of cases
        for case in cases:
            # Check if the 'pdf_file_url' field exists and process the PDF
            if 'pdf_file_url' in case:
                pdf_url = case['pdf_file_url']
                results = process_judicial_case(pdf_url)
                if results and "chunks_data" in results[0]:
                    print(f"\nProcessing completed for URL: {pdf_url}")
                    # Add chunk data into the case dictionary
                    case["case_content"] = results[0]["chunks_data"].get("NỘI DUNG VỤ ÁN", "")
                    case["court_decision"] = results[0]["chunks_data"].get("QUYẾT ĐỊNH", "")
                    case["court_opinion"] = results[0]["chunks_data"].get("NHẬN ĐỊNH CỦA TÒA ÁN", "")
        
        # Save the updated cases to the original JSON file
        with open(json_file_path, 'w', encoding='utf-8') as f:
            json.dump(cases, f, ensure_ascii=False, indent=3)
        print(f"\nSuccessfully updated JSON data and saved to: {json_file_path}")
        
        # Cleanup temporary files
        print("\nCleaning up temporary files...")
        output_dir = "processed_cases"
        if os.path.exists(output_dir):
            try:
                shutil.rmtree(output_dir)
                print(f"Removed directory and all its contents: {output_dir}")
            except OSError as e:
                print(f"Error removing directory {output_dir}: {e}")

    except FileNotFoundError:
        print(f"Error: File not found at path '{json_file_path}'")
        return None
    except json.JSONDecodeError:
        print(f"Error: Cannot read the JSON file '{json_file_path}'. Please check the file format.")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None



# for live doc
def clean_text(text: str) -> str:
    # Xóa khoảng trắng thừa, xuống dòng lỗi
    text = re.sub(r'\r', '', text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n+', '\n', text)
    return text.strip()

def split_article_title(article_str: str):

    m = re.match(r'(Điều\s+\d+)\.\s*(.*)', article_str.strip())
    if m:
        return m.group(1), m.group(2)
    return article_str, ""  # nếu không khớp

def chunk_legal_live_document_stream(pdf_path: str, law_name: str):
    chunks = []
    current_chapter = ""
    buffer_text = ""

    # Loop through each page
    for page_layout in extract_pages(pdf_path):
        page_text = ""
        for element in page_layout:
            if isinstance(element, LTTextContainer):
                page_text += element.get_text()

        # Detect chapter headers
        chapter_match = re.search(r'(Chương\s+\d+.*)', page_text, re.IGNORECASE)
        if chapter_match:
            current_chapter = chapter_match.group(1).strip()

        # Append this page's cleaned text to the buffer
        buffer_text += "\n" + page_text.strip()

        # Split into articles — more flexible regex for "Điều X"
        parts = re.split(r'(Điều\s+\d+\s*\.?\s+.*?)(?=\n)', buffer_text)

        # Process found articles
        for i in range(1, len(parts) - 1, 2):  
            article_title = parts[i].strip()
            article_body = parts[i + 1].strip()

            # Try to split into numbered definitions inside an article
            defs = re.findall(r'(\d+\.\s.*?)(?=\n\d+\.|\Z)', article_body, flags=re.S)
            if defs:
                for defi in defs:
                    article_number, content_article = split_article_title(article_title)
                    chunks.append({
                        "metadata": {
                            "law_name": law_name,
                            "chapter": current_chapter,
                            "article_number": article_number,
                            "article_title": content_article
                        },
                        "content": defi.strip()
                    })
            else:
                chunks.append({
                    "metadata": {
                        "law_name": law_name,
                        "chapter": current_chapter,
                        "article": article_title
                    },
                    "content": article_body
                })

        # Keep only leftover text in the buffer (incomplete last article)
        buffer_text = parts[-1]

    # Update JSON file once at the end
    update_to_json(chunks, index=1)

    return chunks