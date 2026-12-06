
import streamlit as st

st.set_page_config(
    page_title="Echo Memory AI",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 ECHO MEMORY AI")
st.caption("Your organization's knowledge never gets lost.")

st.sidebar.title("TECH TITANS")
st.sidebar.write("TRIVORA 2026")

upload, chat, discovery, about = st.tabs([
    "📁 Upload Knowledge",
    "💬 Ask Memory",
    "🔍 Forgotten Knowledge",
    "ℹ️ About"
])

with upload:
    st.header("Upload Organizational Documents")

    uploaded_files = st.file_uploader(
        "Upload PDF, DOCX or TXT files",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True
    )

    if uploaded_files:
        for file in uploaded_files:
            st.success(f"Ready to process: {file.name}")

with chat:
    st.header("Ask Your Organizational Memory")

    question = st.text_input(
        "What would you like to know?"
    )

    if st.button("Ask Echo"):
        if question:
            st.info("Knowledge retrieval will be connected in Phase 2.")

with discovery:
    st.header("Forgotten Knowledge Discovery")

    problem = st.text_area(
        "Describe your current organizational problem"
    )

    if st.button("Discover Knowledge"):
        if problem:
            st.info("Historical knowledge discovery will be connected in Phase 3.")

with about:
    st.header("About Echo Memory AI")

    st.write("""
    Echo Memory AI is an intelligent organizational
    knowledge management system.

    It helps organizations:
    - Preserve historical knowledge.
    - Retrieve previous decisions.
    - Discover forgotten solutions.
    - Connect information across documents.
    """)
