from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

from services import DocumentAnalysis


class Storage:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    valid_pdf_signature INTEGER NOT NULL,
                    readable INTEGER NOT NULL,
                    pages INTEGER NOT NULL,
                    year TEXT NOT NULL,
                    doc_type TEXT NOT NULL,
                    source TEXT NOT NULL,
                    has_amount INTEGER NOT NULL,
                    notes_json TEXT NOT NULL,
                    organized_path TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def insert_document(self, batch_id: str, analysis: DocumentAnalysis, organized_path: str) -> None:
        payload = asdict(analysis)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    batch_id, filename, sha256, valid_pdf_signature, readable, pages,
                    year, doc_type, source, has_amount, notes_json, organized_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    batch_id,
                    payload["filename"],
                    payload["sha256"],
                    int(payload["valid_pdf_signature"]),
                    int(payload["readable"]),
                    payload["pages"],
                    payload["year"],
                    payload["doc_type"],
                    payload["source"],
                    int(payload["has_amount"]),
                    json.dumps(payload["notes"], ensure_ascii=False),
                    organized_path,
                ),
            )

    def list_documents(self, limit: int = 100):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM documents
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [self._row_to_dict(row) for row in rows]

    def list_documents_filtered(self, year: str | None, doc_type: str | None):
        query = "SELECT * FROM documents WHERE 1=1"
        params: list[str] = []

        if year:
            query += " AND year = ?"
            params.append(year)
        if doc_type:
            query += " AND doc_type = ?"
            params.append(doc_type)

        query += " ORDER BY id DESC"

        with self._connect() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()

        return [self._row_to_dict(row) for row in rows]

    def summary(self):
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            by_year = conn.execute(
                "SELECT year, COUNT(*) as total FROM documents GROUP BY year ORDER BY year DESC"
            ).fetchall()
            by_type = conn.execute(
                "SELECT doc_type, COUNT(*) as total FROM documents GROUP BY doc_type ORDER BY total DESC"
            ).fetchall()

        return {
            "total": total,
            "by_year": [dict(r) for r in by_year],
            "by_type": [dict(r) for r in by_type],
        }

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        obj = dict(row)
        obj["notes"] = json.loads(obj.pop("notes_json"))
        obj["valid_pdf_signature"] = bool(obj["valid_pdf_signature"])
        obj["readable"] = bool(obj["readable"])
        obj["has_amount"] = bool(obj["has_amount"])
        return obj
