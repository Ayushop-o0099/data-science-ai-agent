from rag.retriever import RAGRetriever


class RAGService:
    """
    Service layer for Retrieval-Augmented Generation (RAG).
    """

    def __init__(self):

        self.retriever = RAGRetriever()

    def ingest_document(
        self,
        file_path: str
    ):
        """
        Index a document into the vector database.
        """

        self.retriever.ingest(file_path)

    def search(
        self,
        query: str
    ):
        """
        Search the vector database.
        """

        return self.retriever.search(query)