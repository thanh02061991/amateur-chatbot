from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
import json

def update_with_pdf_links(input_file: str, output_file: str = None):
    """
    Reads a JSON file containing judicial case data, navigates to each case's detail page,
    extracts the PDF download URL, and updates the data.

    Args:
        input_file (str): The path to the input JSON file (e.g., 'data/judicial_cases.json').
        output_file (str, optional): The path to the output JSON file. If not provided,
                                     the input file will be overwritten.
    """
    print(f"Reading data from {input_file}...")
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            cases_data = json.load(f)
    except FileNotFoundError:
        print(f"Error: The file '{input_file}' was not found.")
        return
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from the file '{input_file}'.")
        return

    base_url = "https://congbobanan.toaan.gov.vn"

    # Use the same persistent user data directory as the previous script
    user_data_dir = os.path.join(os.getcwd(), 'selenium_user_data')
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir)
        print(f"Created user data directory: {user_data_dir}")
    else:
        print(f"Using existing user data directory: {user_data_dir}")

    chrome_options = webdriver.ChromeOptions()
    chrome_options.add_argument(f"user-data-dir={user_data_dir}")
    
    driver = webdriver.Chrome(options=chrome_options)

    updated_cases = []
    
    try:
        for i, case in enumerate(cases_data):
            detail_url_path = case.get('detail_url')
            if not detail_url_path:
                print(f"Case {i+1}: No detail_url found. Skipping.")
                case['pdf_file_url'] = None
                updated_cases.append(case)
                continue

            # Construct the full detail page URL
            # Ensure base_url is only prepended if detail_url_path is relative
            if detail_url_path.startswith('http://') or detail_url_path.startswith('https://'):
                full_detail_url = detail_url_path
            else:
                # Handle cases where detail_url_path might not start with '/'
                full_detail_url = base_url + (detail_url_path if detail_url_path.startswith('/') else '/' + detail_url_path)

            print(f"Case {i+1}: Navigating to {full_detail_url} to find PDF link...")
            driver.get(full_detail_url)

            pdf_url = None
            try:
                # Wait for the download tab content to be present
                pdf_tab_pane = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, '2b'))
                )
                
                # Find the anchor tag with the download attribute inside the tab pane
                pdf_link_element = pdf_tab_pane.find_element(By.CSS_SELECTOR, 'a[download]')
                
                # Get the href attribute (which might be relative or absolute)
                extracted_pdf_href = pdf_link_element.get_attribute('href')
                
                # Construct the full PDF URL
                # Check if the extracted href is already an absolute URL
                if extracted_pdf_href.startswith('http://') or extracted_pdf_href.startswith('https://'):
                    pdf_url = extracted_pdf_href
                else:
                    # If it's relative, combine with base_url
                    # Ensure leading '/' for relative paths if missing
                    pdf_url = base_url + (extracted_pdf_href if extracted_pdf_href.startswith('/') else '/' + extracted_pdf_href)
                    
                print(f"Case {i+1}: Found PDF link: {pdf_url}")

            except Exception as e:
                print(f"Case {i+1}: Could not find PDF download link on the detail page. Error: {e}")
            
            case['pdf_file_url'] = pdf_url
            updated_cases.append(case)
            time.sleep(1) # Small delay to be polite to the server

    except Exception as e:
        print(f"An error occurred during the update process: {e}")

    finally:
        driver.quit()
        print("Browser closed.")

    # Determine the output file path
    output_path = output_file if output_file else input_file
    
    print(f"Saving updated data to {output_path}...")
    try:
        # Ensure the directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        # Save the updated data back to the JSON file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(updated_cases, f, indent=4, ensure_ascii=False)
        print(f"Successfully saved {len(updated_cases)} cases with updated PDF links.")
    except Exception as e:
        print(f"Error saving updated data to JSON file: {e}")
