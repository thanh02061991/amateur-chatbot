import streamlit as st
import backend.services.file_service as file_service

# ==== RENDER ====
def render():    
    st.title("📂 Document Management")

    if "upload_key" not in st.session_state:
        st.session_state.upload_key = 0

    with st.sidebar.container():
        uploaded_files = st.file_uploader(
            "Select a document",
            type=["pdf", "docx", "txt"],
            accept_multiple_files=True,
            key=f"uploader_{st.session_state.upload_key}"
        )

        if uploaded_files:
            if st.button("Confirm Upload"):
                for file in uploaded_files:
                    file_service.save_document_file(file)
                st.session_state.upload_key += 1
                st.rerun()

    st.subheader("📜 Document List")
    files = file_service.get_documents()
    if files:
        for f in files:
            col1, col2 = st.columns([3, 1])
            col1.write(f)
            if col2.button("❌ Delete", key=f"del_{f}"):
                file_service.delete_document(f)
                st.rerun()
    else:
        st.info("No documents uploaded yet.")
