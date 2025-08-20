import os
import backend.constants as constants

admin_document_folder_path = f"backend/{constants.ADMIN_DOCUMENT_FOLDER}"
user_document_folder_path = f"backend/{constants.USER_DOCUMENT_FOLDER}"
audio_folder_path = f"backend/{constants.AUDIO_FOLDER}"

def init():
    os.makedirs(admin_document_folder_path, exist_ok=True) 
    os.makedirs(user_document_folder_path, exist_ok=True) 
    os.makedirs(audio_folder_path, exist_ok=True) 
    
def save_document_file(uploaded_file, is_user=False):
    document_folder_path = is_user and user_document_folder_path or admin_document_folder_path
    return save_file(uploaded_file, document_folder_path)

def save_audio_file(uploaded_file):
    return save_file(uploaded_file, audio_folder_path)

def save_file(uploaded_file, folder_path):
    init()
    
    file_name, file_ext = os.path.splitext(uploaded_file.name)
    file_path = os.path.join(folder_path, file_name + file_ext)

    counter = 1
    while os.path.exists(file_path):
        file_path = os.path.join(folder_path, f"{file_name}_{counter}{file_ext}")
        counter += 1

    with open(file_path, "wb") as f:
        f.write(uploaded_file.read())

    return file_path

def get_documents():
    init()
    
    return os.listdir(admin_document_folder_path)

def delete_document(filename):
    init()
    
    path = os.path.join(admin_document_folder_path, filename)
    if os.path.exists(path):
        os.remove(path)