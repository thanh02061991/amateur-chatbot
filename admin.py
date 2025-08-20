from frontend.views import admin_view
import streamlit as st

# ==== CONFIG VIEW ====
st.set_page_config(page_title="Amateur - Admin", page_icon="💬", layout="wide")

admin_view.render()