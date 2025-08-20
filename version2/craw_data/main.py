from step1_get_overall import create_overall_directory,extract_dropdown_options
from step2_update_pdf import update_with_pdf_links

link_file = "data/judicial_cases.json"
create_overall_directory(50,"data/judicial_cases.json")
#extract_dropdown_options("data/dropdown_options.json")
update_with_pdf_links(link_file)