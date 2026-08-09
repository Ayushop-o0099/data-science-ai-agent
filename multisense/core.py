"""Core ingestion, embedding, retrieval, and grounded generation for MultiSense.

Adapted from the Apache-2.0 awesome-llm-apps multimodal_agentic_rag example.
"""

from __future__ import annotations

import math
import mimetypes
import os
import re
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types


EMBED_MODEL = os.getenv("MULTISENSE_EMBED_MODEL", "gemini-embedding-2")
GENERATION_MODEL = os.getenv("MULTISENSE_GENERATION_MODEL", "gemini-3-flash-preview")
DIMENSIONS = int(os.getenv("MULTISENSE_EMBED_DIMENSIONS", "768"))
CHUNK_WORDS = 170
CHUNK_OVERLAP = 35


@dataclass
class Source:
    id: str
    title: str
    modality: str
    summary: str
    chunks: int
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Chunk:
    id: str
    source_id: str
    title: str
    modality: str
    text: str
    vector: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def chunk_text(text: str) -> list[str]:
    words = clean_text(text).split()
    if not words:
        return []
    if len(words) <= CHUNK_WORDS:
        return [" ".join(words)]
    step = CHUNK_WORDS - CHUNK_OVERLAP
    return [
        " ".join(words[start : start + CHUNK_WORDS])
        for start in range(0, len(words), step)
        if len(words[start : start + CHUNK_WORDS]) >= 25
    ]


def cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    norm_left = math.sqrt(sum(value * value for value in left))
    norm_right = math.sqrt(sum(value * value for value in right))
    return dot / (norm_left * norm_right) if norm_left and norm_right else 0.0


class MultimodalRAG:
    """In-memory multimodal vector index backed by Gemini embeddings."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY", "")
        self.client = genai.Client(api_key=self.api_key) if self.api_key else None
        self.sources: list[Source] = []
        self.chunks: list[Chunk] = []

    def _require_client(self):
        if not self.client:
            raise RuntimeError("Set GOOGLE_API_KEY in .env before using MultiSense.")
        return self.client

    def _embed_text(self, text: str, task: str) -> list[float]:
        response = self._require_client().models.embed_content(
            model=EMBED_MODEL,
            contents=[f"{task}: {text}"],
            config=types.EmbedContentConfig(output_dimensionality=DIMENSIONS),
        )
        return list(response.embeddings[0].values)

    def _embed_file(self, data: bytes, mime_type: str, filename: str) -> list[float]:
        client = self._require_client()
        if len(data) <= 18 * 1024 * 1024 and not mime_type.startswith(("audio/", "video/")):
            part = types.Part.from_bytes(data=data, mime_type=mime_type)
            response = client.models.embed_content(
                model=EMBED_MODEL,
                contents=[part],
                config=types.EmbedContentConfig(output_dimensionality=DIMENSIONS),
            )
            return list(response.embeddings[0].values)

        suffix = Path(filename).suffix or mimetypes.guess_extension(mime_type) or ".bin"
        uploaded = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp:
                temp.write(data)
                temp_path = temp.name
            uploaded = client.files.upload(
                file=temp_path,
                config=types.UploadFileConfig(mime_type=mime_type, display_name=filename),
            )
            deadline = time.time() + 120
            while getattr(getattr(uploaded, "state", None), "name", "") == "PROCESSING":
                if time.time() > deadline:
                    raise TimeoutError("Gemini did not finish processing the media file within 120 seconds.")
                time.sleep(2)
                uploaded = client.files.get(name=uploaded.name)
            part = types.Part.from_uri(file_uri=uploaded.uri, mime_type=mime_type)
            response = client.models.embed_content(
                model=EMBED_MODEL,
                contents=[part],
                config=types.EmbedContentConfig(output_dimensionality=DIMENSIONS),
            )
            return list(response.embeddings[0].values)
        finally:
            if "temp_path" in locals():
                Path(temp_path).unlink(missing_ok=True)
            if uploaded and getattr(uploaded, "name", None):
                try:
                    client.files.delete(name=uploaded.name)
                except Exception:
                    pass

    def add_text(self, title: str, text: str, modality: str = "text") -> Source:
        pieces = chunk_text(text)
        if not pieces:
            raise ValueError("The source contains no readable text.")
        source_id = uuid.uuid4().hex[:10]
        source = Source(source_id, title.strip() or "Text source", modality, clean_text(text)[:220], len(pieces))
        for index, piece in enumerate(pieces, start=1):
            self.chunks.append(
                Chunk(
                    id=f"{source_id}-{index}",
                    source_id=source_id,
                    title=source.title,
                    modality=modality,
                    text=piece,
                    vector=self._embed_text(piece, "retrieval document"),
                    metadata={"chunk": index},
                )
            )
        self.sources.append(source)
        return source

    def add_file(self, filename: str, data: bytes, mime_type: str, notes: str = "") -> Source:
        if not data:
            raise ValueError("The uploaded file is empty.")
        if len(data) > 120 * 1024 * 1024:
            raise ValueError("Keep uploads under 120 MB.")
        modality = "pdf" if mime_type == "application/pdf" else mime_type.split("/", 1)[0]
        source_id = uuid.uuid4().hex[:10]
        summary = clean_text(notes) or f"{filename} embedded natively as {mime_type}."
        vector = self._embed_file(data, mime_type, filename)
        source = Source(source_id, filename, modality, summary, 1, {"mime_type": mime_type, "bytes": len(data)})
        self.sources.append(source)
        self.chunks.append(Chunk(f"{source_id}-1", source_id, filename, modality, summary, vector, source.metadata))
        return source

    def remove(self, source_id: str) -> None:
        self.sources = [source for source in self.sources if source.id != source_id]
        self.chunks = [chunk for chunk in self.chunks if chunk.source_id != source_id]

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if not clean_text(query):
            raise ValueError("Enter a question.")
        query_vector = self._embed_text(query, "question answering query")
        scored = sorted(
            ((cosine(query_vector, chunk.vector), chunk) for chunk in self.chunks),
            key=lambda item: item[0],
            reverse=True,
        )[:top_k]
        return [
            {
                "citation": chunk.id,
                "source_id": chunk.source_id,
                "source": chunk.title,
                "modality": chunk.modality,
                "score": round(score, 4),
                "evidence": chunk.text,
            }
            for score, chunk in scored
        ]

    def answer(self, question: str, top_k: int = 5) -> tuple[str, list[dict[str, Any]]]:
        matches = self.search(question, top_k)
        if not matches:
            return "Add at least one source before asking a question.", []
        evidence = "\n\n".join(
            f"[{item['citation']}] {item['source']} ({item['modality']}, similarity={item['score']}):\n{item['evidence']}"
            for item in matches
        )
        prompt = f"""You are MultiSense, a careful multimodal research assistant.
Answer only from the retrieved evidence. Cite factual claims using the exact citation ids in square brackets.
If evidence is insufficient, say so. Give a direct answer followed by short key points when useful.

Question: {question}

Retrieved evidence:
{evidence}
"""
        response = self._require_client().models.generate_content(model=GENERATION_MODEL, contents=prompt)
        return response.text or "No answer was generated.", matches

    def snapshot(self) -> list[dict[str, Any]]:
        return [asdict(source) for source in self.sources]
