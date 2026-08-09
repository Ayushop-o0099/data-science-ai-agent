from langchain_huggingface import HuggingFaceEmbeddings


class EmbeddingModel:
    """
    Singleton embedding model.
    Loads only once for the entire application.
    """

    _model = None

    @classmethod
    def get_embeddings(cls):

        if cls._model is None:

            print("Loading embedding model...")

            cls._model = HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2"
            )

        return cls._model