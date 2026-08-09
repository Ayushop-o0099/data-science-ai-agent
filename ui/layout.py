import streamlit as st

from ui.sidebar import render_sidebar
from ui.chat import render_chat


def render_layout():

    st.set_page_config(
        page_title="Data Science AI Agent",
        page_icon="🤖",
        layout="wide"
    )

    st.title("🤖 Data Science AI Agent")

    render_sidebar()

    render_chat()