import streamlit as st
from frontend.views import user_view
import backend.services.sqlite_service as sqlite_service

# ==== SETUP DATABASE ====
sqlite_service.setup()

# ==== CONFIG VIEW ====
st.set_page_config(page_title="Amateur - Legal Chatbot", page_icon="💬", layout="wide")
st.markdown("""
    <style>
    body { background-color: #1a1a1a; color: white; }
    .stChatMessage { background-color: #262626; border-radius: 10px; padding: 10px; }
    </style>
""", unsafe_allow_html=True)

# ==== LOAD STYLE ===
with open("./frontend/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

user_view.render()