# MultiSense — Multimodal Agentic RAG Assistant

MultiSense indexes text, PDFs, images, audio, and video in one semantic workspace. It retrieves the most relevant evidence for a natural-language question and generates a grounded answer with visible citations.

## Features

- Native multimodal embeddings using Gemini Embedding 2
- Text chunking with overlap for document retrieval
- PDF, image, audio, and video ingestion (up to 120 MB per file)
- Cosine-similarity retrieval with ranked evidence
- Grounded Gemini answers with exact citation IDs
- SQLite query and citation history
- Dark Streamlit interface
- API keys remain local in `.env`

## Architecture

```mermaid
flowchart LR
    SOURCE[Text / PDF / Image / Audio / Video] --> EMBED[Gemini Embedding 2]
    EMBED --> INDEX[In-memory vector index]
    QUESTION[User question] --> QUERY[Query embedding]
    QUERY --> RETRIEVE[Cosine retrieval]
    INDEX --> RETRIEVE
    RETRIEVE --> LLM[Grounded Gemini generation]
    LLM --> ANSWER[Answer + citations]
    ANSWER --> SQL[(SQLite history)]
```

## Setup on Windows

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\multisense\requirements.txt
Copy-Item .\.env.example .\.env  # only if .env does not already exist
```

Add your Google AI Studio key to `.env`:

```text
GOOGLE_API_KEY=your_key_here
```

Run the app:

```powershell
.\.venv\Scripts\python.exe -m streamlit run .\multisense\app.py
```

Open the local URL shown by Streamlit, normally `http://localhost:8501`.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s .\multisense\tests -v
```

The tests use deterministic fake embeddings and do not consume API credits.

## Attribution

The multimodal embedding and retrieval design is adapted from Shubham Saboo's `awesome-llm-apps/rag_tutorials/multimodal_agentic_rag`, licensed under Apache-2.0. MultiSense adds a Python-only Streamlit experience, SQLite history, local tests, and project-specific documentation.
