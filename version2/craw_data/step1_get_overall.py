from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from bs4 import BeautifulSoup
import time
import os
import re
import json

def extract_judicial_data_from_page(driver) -> list:
    """
    Extracts judicial data from the current page's HTML and returns it as a list of dictionaries.
    """
    page_source = driver.page_source
    soup = BeautifulSoup(page_source, 'html.parser')
    
    judicial_cases = []
    
    # Find all individual judicial case listings
    # Each case is typically within a div with class 'list-group-item'
    case_elements = soup.find_all('div', class_='list-group-item')
    
    for case_elem in case_elements:
        case_data = {}
        
        # 1. Link (URL)
        link_tag = case_elem.find('a', class_='echo_id_pub')
        if link_tag:
            case_data['detail_url'] = link_tag.get('href')
            # The URL provided in HTML snippet is relative, make it absolute if needed
            # For example: if base_url is "https://congbobanan.toaan.gov.vn", then full_url = base_url + link_tag.get('href')
        else:
            case_data['detail_url'] = None

        # 2. Bản án (Judgment Number, Date, Court, Province, Publish Date)
        judgment_heading = case_elem.find('h4', class_='list-group-item-heading')
        if judgment_heading and judgment_heading.span:
            full_text = judgment_heading.span.get_text(strip=True)
            case_data['judgment_full_text'] = full_text

            # Extract specific parts using regex or splitting
            judgment_match = re.search(r'số (\d+) ngày (\d{2}/\d{2}/\d{4}) của\s+(.+?),?\s+(tỉnh|thành phố)\s+(.+?)\s*\((\d{2}\.\d{2}\.\d{4})\)', full_text)
            if judgment_match:
                case_data['judgment_number'] = judgment_match.group(1)
                case_data['judgment_date'] = judgment_match.group(2)
                case_data['court'] = judgment_match.group(3).strip() + ", " + judgment_match.group(4).strip() + " " + judgment_match.group(5).strip()
                case_data['publish_date'] = judgment_match.group(6)
            else:
                # Fallback if regex doesn't match perfectly, try simple split
                parts = full_text.split(' của ')
                if len(parts) > 1:
                    case_data['judgment_number_date'] = parts[0].replace('Bản án: ', '').strip()
                    case_data['court_info'] = parts[1].strip()

        # Helper to extract text from label-span pair
        def get_labeled_text(parent_elem, label_text):
            label_tag = parent_elem.find('label', string=lambda text: text and label_text in text)
            if label_tag and label_tag.next_sibling and label_tag.next_sibling.name is None:
                return label_tag.next_sibling.strip()
            # If the span is a direct sibling of label
            if label_tag and label_tag.find_next_sibling('span'):
                return label_tag.find_next_sibling('span').get_text(strip=True)
            return None

        # 3. Quan hệ pháp luật (Legal Relationship)
        case_data['legal_relationship'] = get_labeled_text(case_elem, 'Quan hệ pháp luật:')

        # 4. Cấp xét xử (Trial Level)
        case_data['trial_level'] = get_labeled_text(case_elem, 'Cấp xét xử:')

        # 5. Áp dụng án lệ (Application of Precedent)
        case_data['apply_precedent'] = get_labeled_text(case_elem, 'Áp dụng án lệ:')
        
        # 6. Loại vụ/việc (Case Type)
        case_data['case_type'] = get_labeled_text(case_elem, 'Loại vụ/việc:')

        # 7. Đính chính (Correction)
        case_data['correction'] = get_labeled_text(case_elem, 'Đính chính:')

        # 8. Thông tin về vụ/việc (Case Information)
        description_para = case_elem.find('p', class_='Description_pub')
        if description_para and description_para.span:
            case_data['case_information'] = description_para.span.get_text(strip=True)
        else:
            case_data['case_information'] = None

        # 9. Tổng số lượt được bình chọn làm nguồn phát triển án lệ (Votes for Precedent Development)
        votes_label = case_elem.find('label', string=lambda text: text and 'Tổng số lượt được bình chọn làm nguồn phát triển án lệ' in text)
        if votes_label:
            votes_match = re.search(r'\d+', votes_label.get_text())
            case_data['precedent_votes'] = int(votes_match.group(0)) if votes_match else 0
        else:
            case_data['precedent_votes'] = 0

        # 10. Views and Downloads
        list_count_pub = case_elem.find('ul', class_='list_count_pub')
        if list_count_pub:
            list_items = list_count_pub.find_all('li')
            views = 0
            downloads = 0
            if len(list_items) > 0:
                try:
                    views = int(list_items[0].get_text(strip=True).replace(' ', ''))
                except ValueError:
                    pass # Keep as 0 if conversion fails
            if len(list_items) > 1:
                try:
                    downloads = int(list_items[1].get_text(strip=True).replace(' ', ''))
                except ValueError:
                    pass # Keep as 0 if conversion fails
            case_data['views'] = views
            case_data['downloads'] = downloads
        else:
            case_data['views'] = 0
            case_data['downloads'] = 0
            
        judicial_cases.append(case_data)
        
    return judicial_cases


def automate_judicial_search(num_next_pages: int = 0) -> list:
    """
    Automates the search process on the judicial website, including modal handling,
    dropdown selections, text search, and pagination, and extracts data from each page.

    Args:
        num_next_pages (int): The number of times to click the 'next page' button.
                              Defaults to 0 (meaning only the first page is processed).
    Returns:
        list: A list of dictionaries, where each dictionary represents a judicial case.
    """
    # Define a path for the user data directory
    user_data_dir = os.path.join(os.getcwd(), 'selenium_user_data')
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir)
        print(f"Created user data directory: {user_data_dir}")
    else:
        print(f"Using existing user data directory: {user_data_dir}")

    # Configure ChromeOptions to use a persistent user data directory
    chrome_options = webdriver.ChromeOptions()
    chrome_options.add_argument(f"user-data-dir={user_data_dir}")
    
    driver = webdriver.Chrome(options=chrome_options)
    all_extracted_data = [] # List to store data from all pages
    seen_detail_urls = set() # Set to keep track of seen URLs for deduplication

    try:
        # Step 1: Navigate to the initial page
        initial_url = "https://congbobanan.toaan.gov.vn/0t15at1cvn/Tra-cu-ban-an"
        driver.get(initial_url)
        print(f"Navigated to: {initial_url}")

        time.sleep(5)

        # Handle initial pop-ups (reused from previous code)
        try:
            radio_button_id = "ctl00_Feedback_Home_Radio_STYLE_11"
            radio_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, radio_button_id))
            )
            radio_button.click()
            print(f"Selected radio button: {radio_button_id} (Người dân).")
            time.sleep(1)

            modal_confirm_button_id = "ctl00_Feedback_Home_cmdSave_Regis"
            modal_confirm_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, modal_confirm_button_id))
            )
            modal_confirm_button.click()
            print("Clicked 'Xác nhận' button on the modal.")
            
            WebDriverWait(driver, 10).until(
                EC.invisibility_of_element_located((By.ID, modal_confirm_button_id))
            )
            print("Modal has disappeared after 'Xác nhận' click.")
            
        except Exception as e:
            print(f"No initial modal pop-up or initial modal interaction failed: {e}. Proceeding without interaction.")
            pass

        try:
            print("Attempting to dismiss notification pop-up by pressing ESC...")
            driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
            print("Sent ESC key to the body.")
            time.sleep(1)

            notify_no_button = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Không') or contains(text(), 'Hủy') or contains(text(), 'No') or contains(text(), 'Cancel')]"))
            )
            notify_no_button.click()
            print("Clicked 'Không'/'Hủy' button on the notification pop-up as a fallback.")
            time.sleep(2)
        except Exception as e:
            print(f"No secondary notification pop-up or 'No' button not found after ESC: {e}. Proceeding without interaction.")
            pass

        # Step 4: Select an option from the "Bản án/quyết định" dropdown
        dropdown_judgment_id = "ctl00_Content_home_Public_ctl00_Drop_STATUS_JUDGMENT_SEARCH_top"
        try:
            select_element_judgment = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, dropdown_judgment_id))
            )
            select_judgment = Select(select_element_judgment)
            select_judgment.select_by_value("0") # "Bản án"
            print("Selected 'Bản án' from the 'Bản án/quyết định' dropdown.")
            time.sleep(2)
        except Exception as e:
            print(f"Could not interact with 'Bản án/quyết định' dropdown: {e}. Proceeding without selection.")
            pass

        # Step 5: Select 'Hôn nhân và gia đình' from the "Loại vụ/việc" dropdown
        dropdown_case_type_id = "ctl00_Content_home_Public_ctl00_Drop_CASES_STYLES_SEARCH_top"
        try:
            select_element_case_type = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, dropdown_case_type_id))
            )
            select_case_type = Select(select_element_case_type)
            select_case_type.select_by_value("1") 
            print("Selected 'Hôn nhân và gia đình' from the 'Loại vụ/việc' dropdown.")
            time.sleep(2)
        except Exception as e:
            print(f"Could not interact with 'Loại vụ/việc' dropdown: {e}. Proceeding without selection.")
            pass

        # Step 6: Find the search input field and enter a search query
        # search_input_id = "ctl00_Content_home_Public_ctl00_txtKeyword_top"
        # search_query = "bản án"
        
        # search_input = WebDriverWait(driver, 10).until(
        #     EC.presence_of_element_located((By.ID, search_input_id))
        # )
        # search_input.clear()
        # search_input.send_keys(search_query)
        # print(f"Entered '{search_query}' into the search field.")
        # time.sleep(1)

        # Step 7: Find and click the specific search submit button
        search_submit_button_id = "ctl00_Content_home_Public_ctl00_cmd_search_banner"
        try:
            search_submit_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, search_submit_button_id))
            )
            search_submit_button.click()
            print("Clicked the specific 'Tìm kiếm' submit button.")
            time.sleep(5) # Wait for search results to load
        except Exception as e:
            print(f"Could not click the specific search submit button: {e}. Search might not have been performed.")
            pass

        # Extract data from the first page of search results and handle duplicates
        print("Extracting data from current page (Page 1)...")
        current_page_data = extract_judicial_data_from_page(driver)
        for case in current_page_data:
            if case['detail_url'] and case['detail_url'] not in seen_detail_urls:
                all_extracted_data.append(case)
                seen_detail_urls.add(case['detail_url'])
            elif not case['detail_url']:
                # Optionally, add cases without a detail_url if they are still considered unique
                # For now, we'll skip adding if no URL, or if URL is duplicate
                print(f"Skipping case due to missing or duplicate detail_url: {case.get('judgment_full_text', 'N/A')}")
        print(f"Extracted {len(current_page_data)} cases from Page 1. Unique cases added: {len(all_extracted_data)}.")


        # Step 8: Loop to click the next page button for pagination and extract data
        next_page_button_id = "ctl00_Content_home_Public_ctl00_cmdnext"
        for i in range(num_next_pages):
            try:
                print(f"Attempting to click next page (Page {i+2})...")
                # RELOCATE THE BUTTON INSIDE THE LOOP
                next_page_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, next_page_button_id))
                )
                next_page_button.click()
                print(f"Clicked next page button. (Page {i+2})")
                time.sleep(5) # Wait for the next page to load

                # Extract data from the newly loaded page and handle duplicates
                print(f"Extracting data from current page (Page {i+2})...")
                current_page_data = extract_judicial_data_from_page(driver)
                initial_unique_count = len(all_extracted_data)
                for case in current_page_data:
                    if case['detail_url'] and case['detail_url'] not in seen_detail_urls:
                        all_extracted_data.append(case)
                        seen_detail_urls.add(case['detail_url'])
                    elif not case['detail_url']:
                        print(f"Skipping case due to missing or duplicate detail_url: {case.get('judgment_full_text', 'N/A')}")
                print(f"Extracted {len(current_page_data)} cases from Page {i+2}. New unique cases added: {len(all_extracted_data) - initial_unique_count}.")

            except Exception as e:
                print(f"No more next page button found or it was not clickable after {i+1} clicks: {e}. Stopping pagination.")
                break # Exit the loop if the next page button is not found or clickable

        print("Automation and data extraction complete.")

    except Exception as e:
        print(f"An error occurred during automation: {e}")

    finally:
        driver.quit()
        print("Browser closed.")
    
    return all_extracted_data


def create_overall_directory(num_pages=3, link_file="judicial_cases.json"):
    extracted_cases = automate_judicial_search(num_next_pages=num_pages)

    # Save the extracted data to a JSON file
    output_filename = link_file
    if extracted_cases:
        try:
            # Ensure the directory exists
            os.makedirs(os.path.dirname(output_filename), exist_ok=True)
            with open(output_filename, 'w', encoding='utf-8') as f:
                json.dump(extracted_cases, f, indent=4, ensure_ascii=False)
            print(f"\nSuccessfully saved {len(extracted_cases)} unique cases to '{output_filename}'")
        except Exception as e:
            print(f"Error saving data to JSON file: {e}")
    else:
        print("\nNo cases extracted. No JSON file will be created.")


def extract_dropdown_options(output_file="data/legal_relationships.json"):
    """
    Extracts options from the 'Tội danh/quan hệ pháp luật/biện pháp xử lý hành chính' dropdown
    and saves them to a JSON file.
    """
    print("Starting extraction of dropdown options...")
    user_data_dir = os.path.join(os.getcwd(), 'selenium_user_data')
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir)
        print(f"Created user data directory: {user_data_dir}")
    else:
        print(f"Using existing user data directory: {user_data_dir}")

    chrome_options = webdriver.ChromeOptions()
    chrome_options.add_argument(f"user-data-dir={user_data_dir}")
    
    driver = webdriver.Chrome(options=chrome_options)
    options_list = []

    try:
        initial_url = "https://congbobanan.toaan.gov.vn/0t15at1cvn/Tra-cu-ban-an"
        driver.get(initial_url)
        print(f"Navigated to: {initial_url}")
        time.sleep(5)

        # Handle initial pop-ups (reused from automate_judicial_search)
        try:
            radio_button_id = "ctl00_Feedback_Home_Radio_STYLE_11"
            radio_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, radio_button_id))
            )
            radio_button.click()
            print(f"Selected radio button: {radio_button_id} (Người dân).")
            time.sleep(1)

            modal_confirm_button_id = "ctl00_Feedback_Home_cmdSave_Regis"
            modal_confirm_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, modal_confirm_button_id))
            )
            modal_confirm_button.click()
            print("Clicked 'Xác nhận' button on the modal.")
            
            WebDriverWait(driver, 10).until(
                EC.invisibility_of_element_located((By.ID, modal_confirm_button_id))
            )
            print("Modal has disappeared after 'Xác nhận' click.")
            
        except Exception as e:
            print(f"No initial modal pop-up or initial modal interaction failed: {e}. Proceeding without interaction.")
            pass

        try:
            print("Attempting to dismiss notification pop-up by pressing ESC...")
            driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
            print("Sent ESC key to the body.")
            time.sleep(1)

            notify_no_button = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Không') or contains(text(), 'Hủy') or contains(text(), 'No') or contains(text(), 'Cancel')]"))
            )
            notify_no_button.click()
            print("Clicked 'Không'/'Hủy' button on the notification pop-up as a fallback.")
            time.sleep(2)
        except Exception as e:
            print(f"No secondary notification pop-up or 'No' button not found after ESC: {e}. Proceeding without interaction.")
            pass

        # Step: Select 'Dân sự' from the "Loại vụ/việc" dropdown
        # This is crucial for the target dropdown to populate correctly
        dropdown_case_type_id = "ctl00_Content_home_Public_ctl00_Drop_CASES_STYLES_SEARCH_top"
        try:
            select_element_case_type = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, dropdown_case_type_id))
            )
            select_case_type = Select(select_element_case_type)
            select_case_type.select_by_value("1") # "Hôn nhân và gia đình"
            print("Selected 'Dân sự' from the 'Loại vụ/việc' dropdown.")
            time.sleep(2) # Give time for the next dropdown to populate
            # Crucially, wait for the target dropdown to be visible or updated after this selection
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "ctl00_Content_home_Public_ctl00_Ra_Case_shows_search_top"))
            )
            time.sleep(1) # Additional small sleep for rendering safety
        except Exception as e:
            print(f"Could not interact with 'Loại vụ/việc' dropdown in dropdown extraction: {e}. Proceeding without selection, which might affect results.")
            pass


        # Locate the specific dropdown for 'Tội danh/quan hệ pháp luật/biện pháp xử lý hành chính'
        # Re-parse page source to get the updated HTML with correct option texts
        page_source_after_selection = driver.page_source
        soup_after_selection = BeautifulSoup(page_source_after_selection, 'html.parser')

        dropdown_id = "ctl00_Content_home_Public_ctl00_Ra_Case_shows_search_top"
        try:
            # Find the select element using BeautifulSoup
            select_elem_bs = soup_after_selection.find('select', id=dropdown_id)
            
            if select_elem_bs:
                # Extract all options using BeautifulSoup
                for option_bs in select_elem_bs.find_all('option'):
                    value = option_bs.get('value')
                    text = option_bs.get_text(strip=True)
                    if value: # Only save options with a value (skip the "chọn" default)
                        options_list.append({"value": value, "text": text})
                print(f"Successfully extracted {len(options_list)} options from the dropdown using BeautifulSoup.")
            else:
                print(f"Could not find the select element with ID '{dropdown_id}' in the page source.")

        except Exception as e:
            print(f"Could not extract options from the dropdown with ID '{dropdown_id}' using BeautifulSoup: {e}")

    except Exception as e:
        print(f"An error occurred during dropdown extraction: {e}")

    finally:
        driver.quit()
        print("Browser closed.")
    
    # Save the extracted options to a JSON file
    if options_list:
        try:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(options_list, f, indent=4, ensure_ascii=False)
            print(f"Successfully saved dropdown options to '{output_file}'")
        except Exception as e:
            print(f"Error saving dropdown options to JSON file: {e}")
    else:
        print("No dropdown options extracted. No JSON file will be created.")

# # Example of how to use these functions (assuming this is step1_get_overall.py)
# if __name__ == "__main__":
#     # Ensure the 'data' directory exists
#     if not os.path.exists("data"):
#         os.makedirs("data")

#     # Uncomment the following line to run the overall data extraction
#     # create_overall_directory(num_pages=1, link_file="data/judicial_cases.json")

#     # New call to extract dropdown options
#     print("\n--- Running Step 1.5: Extracting dropdown options ---")
      #extract_dropdown_options(output_file="data/legal_relationships_dropdown.json")