"""Streamlit interface for MultiSense."""

from pathlib import Path
import sys

import streamlit as st
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from multisense.core import EMBED_MODEL, GENERATION_MODEL, MultimodalRAG
from multisense.database import HistoryDatabase


st.set_page_config(page_title="MultiSense", page_icon="🧠", layout="wide")

st.markdown(
    """
    <style>
    .stApp { background: #070b14; color: #e5e7eb; }
    [data-testid="stSidebar"] { background: #0d1424; }
    .source-card { padding: .8rem; border: 1px solid #26334d; border-radius: .7rem; margin-bottom: .5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "rag" not in st.session_state:
    st.session_state.rag = MultimodalRAG()
if "messages" not in st.session_state:
    st.session_state.messages = []

rag: MultimodalRAG = st.session_state.rag
database = HistoryDatabase(PROJECT_ROOT / "storage" / "multisense" / "history.db")

st.title("MultiSense")
st.caption("Multimodal agentic RAG for text, PDFs, images, audio, and video—with grounded citations.")

with st.sidebar:
    st.header("Workspace")
    st.caption(f"Embedding: `{EMBED_MODEL}`")
    st.caption(f"Generation: `{GENERATION_MODEL}`")
    if not rag.api_key:
        st.warning("Add GOOGLE_API_KEY to the project .env file, then restart the app.")

    source_type = st.radio("Add source", ["Text", "File"], horizontal=True)
    if source_type == "Text":
        title = st.text_input("Title", placeholder="Research notes")
        text = st.text_area("Content", height=140)
        if st.button("Index text", use_container_width=True, disabled=not rag.api_key):
            try:
                with st.spinner("Creating embeddings..."):
                    rag.add_text(title, text)
                st.success("Text indexed.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
    else:
        uploaded = st.file_uploader(
            "Upload source",
            type=["pdf", "txt", "md", "png", "jpg", "jpeg", "webp", "mp3", "wav", "m4a", "mp4", "mov", "webm"],
        )
        notes = st.text_input("Optional description", placeholder="What this source contains")
        if st.button("Index file", use_container_width=True, disabled=not uploaded or not rag.api_key):
            try:
                with st.spinner("Uploading and embedding source..."):
                    rag.add_file(uploaded.name, uploaded.getvalue(), uploaded.type or "application/octet-stream", notes)
                st.success("File indexed.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    st.subheader(f"Sources ({len(rag.sources)})")
    for source in rag.sources:
        st.markdown(
            f"<div class='source-card'><b>{source.title}</b><br><small>{source.modality} · {source.chunks} chunk(s)</small></div>",
            unsafe_allow_html=True,
        )
        if st.button("Remove", key=f"remove-{source.id}"):
            rag.remove(source.id)
            st.rerun()

    with st.expander("Recent SQL history"):
        for item in database.recent(5):
            st.caption(item["created_at"])
            st.write(item["question"])

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("citations"):
            with st.expander("Retrieved evidence"):
                for citation in message["citations"]:
                    st.write(f"**[{citation['citation']}] {citation['source']}** · score {citation['score']}")
                    st.caption(citation["evidence"])

question = st.chat_input("Ask across your indexed sources", disabled=not rag.api_key)
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Retrieving evidence and generating a grounded answer..."):
                answer, citations = rag.answer(question)
            st.markdown(answer)
            with st.expander("Retrieved evidence"):
                for citation in citations:
                    st.write(f"**[{citation['citation']}] {citation['source']}** · score {citation['score']}")
                    st.caption(citation["evidence"])
            database.save(question, answer, citations)
            st.session_state.messages.append({"role": "assistant", "content": answer, "citations": citations})
        except Exception as exc:
            st.error(str(exc))
