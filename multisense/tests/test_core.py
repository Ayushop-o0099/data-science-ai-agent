import tempfile
import unittest
from pathlib import Path

from multisense.core import DIMENSIONS, MultimodalRAG, chunk_text, cosine
from multisense.database import HistoryDatabase


class FakeRAG(MultimodalRAG):
    def __init__(self):
        super().__init__(api_key="")

    def _embed_text(self, text, task):
        vector = [0.0] * DIMENSIONS
        for index, character in enumerate(text.lower().encode("utf-8")):
            vector[(character + index) % DIMENSIONS] += 1.0
        return vector


class CoreTests(unittest.TestCase):
    def test_chunking_uses_overlap(self):
        text = " ".join(f"word{i}" for i in range(400))
        chunks = chunk_text(text)
        self.assertGreaterEqual(len(chunks), 3)
        self.assertIn("word135", chunks[0])
        self.assertIn("word135", chunks[1])

    def test_cosine_identity(self):
        self.assertAlmostEqual(cosine([1, 2, 3], [1, 2, 3]), 1.0)

    def test_text_ingestion_and_search(self):
        rag = FakeRAG()
        source = rag.add_text("Python notes", "Python supports data science and machine learning workflows.")
        matches = rag.search("machine learning", top_k=1)
        self.assertEqual(matches[0]["source_id"], source.id)

    def test_sql_history_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            database = HistoryDatabase(Path(directory) / "history.db")
            database.save("Question?", "Answer.", [{"citation": "source-1"}])
            rows = database.recent()
            self.assertEqual(rows[0]["question"], "Question?")
            self.assertEqual(rows[0]["citations"][0]["citation"], "source-1")


if __name__ == "__main__":
    unittest.main()
