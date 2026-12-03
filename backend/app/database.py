import sqlite3
from pathlib import Path
from typing import List, Optional
import json
import uuid


class Database:
    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    citations TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );
                """
            )

    def create_conversation(self, title: str) -> str:
        conversation_id = str(uuid.uuid4())
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO conversations(id, title, created_at) VALUES (?, ?, datetime('now'))",
                (conversation_id, title[:80]),
            )
        return conversation_id

    def add_message(self, conversation_id: str, role: str, content: str, citations: list) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO messages(id, conversation_id, role, content, citations, created_at) "
                "VALUES (?, ?, ?, ?, ?, datetime('now'))",
                (str(uuid.uuid4()), conversation_id, role, content, json.dumps(citations)),
            )

    def list_conversations(self) -> List[dict]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id, title, created_at FROM conversations ORDER BY created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_conversation(self, conversation_id: str) -> Optional[dict]:
        with self.connect() as connection:
            conversation = connection.execute(
                "SELECT id, title, created_at FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            if not conversation:
                return None
            rows = connection.execute(
                "SELECT role, content, citations FROM messages "
                "WHERE conversation_id = ? ORDER BY created_at, rowid",
                (conversation_id,),
            ).fetchall()
        return {
            **dict(conversation),
            "messages": [
                {**dict(row), "citations": json.loads(row["citations"])}
                for row in rows
            ],
        }

    def delete_conversation(self, conversation_id: str) -> bool:
        with self.connect() as connection:
            existed = connection.execute(
                "SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            if not existed:
                return False
            connection.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
            connection.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        return True
