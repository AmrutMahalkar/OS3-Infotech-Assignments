import streamlit as st
from utils import check_backend_health

st.set_page_config(
    page_title="Intelligent Email Assistant",
    page_icon="📨",
    layout="wide",
)

st.title("Intelligent Email Assistant")
st.markdown(
    """
    Welcome to **Intelligent Email Assistant (IEA)**, an end-to-end AI email productivity
    platform built with **FastAPI**, **Streamlit**, **SQLite**, and **Google Gemini**.

    ### Core Capabilities
    - **Inbox Management**: Load mock emails, filter by category, and run batch AI categorization.
    - **Email Viewer**: Inspect full email headers/bodies, AI categories, reasoning, and extracted action items.
    - **AI Agent Assistant**: Summarize emails, extract tasks, draft tone-aware replies, or query the entire inbox.
    - **Prompt Brain**: View, customize, and create prompt templates persisted in SQLite.
    - **Draft Manager**: Create, edit, save, and delete generated or custom email drafts.
    """
)

healthy, status_msg = check_backend_health()
if healthy:
    st.success(status_msg)
else:
    st.error(status_msg)
    st.info(
        "Start the FastAPI backend from the project root with: "
        "`uvicorn backend.app.main:app --reload --port 8000`"
    )

st.markdown("Use the sidebar pages to navigate through the application.")









