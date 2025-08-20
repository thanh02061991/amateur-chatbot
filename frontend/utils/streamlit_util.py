import streamlit as st

def hideComponent(key):
    st.markdown(f"<style>.st-key-{key} {{display: none;}}</style>", unsafe_allow_html=True)
    
def showComponent(key):
    st.markdown(f"<style>.st-key-{key} {{display: block;}}</style>", unsafe_allow_html=True)

def disableComponent(key):
    st.markdown(f"<style>.st-key-{key} {{pointer-events: none; opacity: 0.5;}}</style>", unsafe_allow_html=True)