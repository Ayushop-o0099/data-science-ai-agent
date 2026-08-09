import os

from langchain_community.vectorstores import Chroma
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader
)

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter
)

from rag.embeddings import EmbeddingModel


class RAGRetriever:
    """
    Singleton RAG Retriever.
    Keeps one embedding model and one Chroma DB in memory.
    """

    _instance = None

    def __new__(cls):

        if cls._instance is None:

            cls._instance = super().__new__(cls)

        return cls._instance

    def __init__(self):

        if hasattr(self, "_initialized"):
            return

        self._initialized = True

        self.vector_path = "storage/vector_store"

        os.makedirs(
            self.vector_path,
            exist_ok=True
        )

        self.embedding = EmbeddingModel.get_embeddings()

        self.db = Chroma(
            persist_directory=self.vector_path,
            embedding_function=self.embedding
        )

    def ingest(self, file_path):

        if file_path.endswith(".pdf"):

            loader = PyPDFLoader(file_path)

        else:

            loader = TextLoader(file_path)

        documents = loader.load()

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50
        )

        chunks = splitter.split_documents(documents)

        self.db.add_documents(chunks)

        self.db.persist()

    def search(self, query):

        return self.db.similarity_search(
            query,
            k=3
        )