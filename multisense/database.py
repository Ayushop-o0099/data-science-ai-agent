"""SQLite persistence for MultiSense query history."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path


class HistoryDatabase:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS queries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    citations_json TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.commit()

    def _connect(self):
        return sqlite3.connect(self.path)

    def save(self, question: str, answer: str, citations: list[dict]):
        with closing(self._connect()) as connection:
            connection.execute(
                "INSERT INTO queries(question, answer, citations_json) VALUES (?, ?, ?)",
                (question, answer, json.dumps(citations)),
            )
            connection.commit()

    def recent(self, limit: int = 10):
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT question, answer, citations_json, created_at FROM queries ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {"question": row[0], "answer": row[1], "citations": json.loads(row[2]), "created_at": row[3]}
            for row in rows
        ]
