import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from pydantic import BaseModel

from .models import CodeAnalysis, ExplanationResponse, SyntaxErrorExplanation, TraceResponse

DB_PATH = Path(os.getenv("CODE_EXPLAINER_DB", str(Path(__file__).resolve().parents[1] / "data" / "explainer.sqlite3")))


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize() -> None:
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS code_snippets (
          id INTEGER PRIMARY KEY, title TEXT NOT NULL, source_code TEXT NOT NULL,
          analysis_json TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS explanations (
          id INTEGER PRIMARY KEY, snippet_id INTEGER NOT NULL REFERENCES code_snippets(id) ON DELETE CASCADE,
          response_type TEXT NOT NULL, explanation_json TEXT NOT NULL, time_complexity TEXT,
          space_complexity TEXT, complexity_metadata_json TEXT, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS interactions (
          id INTEGER PRIMARY KEY, explanation_id INTEGER NOT NULL REFERENCES explanations(id) ON DELETE CASCADE,
          interaction_type TEXT NOT NULL, input_json TEXT, response_json TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_snippets_created ON code_snippets(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_interactions_explanation ON interactions(explanation_id, created_at);
        """)


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def encode(value: Any) -> str:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def create_record(source: str, title: str, analysis: Any, result: Any, response_type: str, complexity: Any = None) -> dict:
    stamp = now()
    with connect() as db:
        cursor = db.execute("INSERT INTO code_snippets(title, source_code, analysis_json, created_at, updated_at) VALUES(?,?,?,?,?)", (title, source, encode(analysis), stamp, stamp))
        snippet_id = cursor.lastrowid
        complexity = complexity.model_dump() if complexity else None
        cursor = db.execute("INSERT INTO explanations(snippet_id,response_type,explanation_json,time_complexity,space_complexity,complexity_metadata_json,created_at) VALUES(?,?,?,?,?,?,?)", (snippet_id, response_type, encode(result), complexity["time"] if complexity else None, complexity["space"] if complexity else None, encode(complexity) if complexity else None, stamp))
        return {"id": snippet_id, "explanation_id": cursor.lastrowid}


def add_interaction(explanation_id: int, kind: str, input_data: Any, response: Any) -> int:
    with connect() as db:
        cursor = db.execute("INSERT INTO interactions(explanation_id,interaction_type,input_json,response_json,created_at) VALUES(?,?,?,?,?)", (explanation_id, kind, encode(input_data) if input_data is not None else None, encode(response), now()))
        return cursor.lastrowid


def list_records() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT id,title,source_code,created_at,updated_at FROM code_snippets ORDER BY created_at DESC,id DESC").fetchall()
        return [dict(row) for row in rows]


def get_record(snippet_id: int) -> dict | None:
    with connect() as db:
        snippet = db.execute("SELECT * FROM code_snippets WHERE id=?", (snippet_id,)).fetchone()
        if not snippet:
            return None
        explanation = db.execute("SELECT * FROM explanations WHERE snippet_id=? ORDER BY id LIMIT 1", (snippet_id,)).fetchone()
        if not explanation:
            return {"snippet": dict(snippet), "explanation": None, "interactions": []}
        interactions = db.execute("SELECT * FROM interactions WHERE explanation_id=? ORDER BY created_at,id", (explanation["id"],)).fetchall()
        exp = dict(explanation)
        analysis_json = json.loads(snippet["analysis_json"]) if snippet["analysis_json"] else None
        if analysis_json is not None:
            CodeAnalysis.model_validate(analysis_json)
        exp["explanation_json"] = json.loads(exp["explanation_json"])
        if exp["response_type"] == "syntax_error":
            SyntaxErrorExplanation.model_validate(exp["explanation_json"])
        else:
            ExplanationResponse.model_validate(exp["explanation_json"])
        loaded_interactions = []
        for row in interactions:
            value = {**dict(row), "input_json": json.loads(row["input_json"]) if row["input_json"] else None, "response_json": json.loads(row["response_json"])}
            if value["interaction_type"] == "trace":
                TraceResponse.model_validate(value["response_json"])
            elif value["interaction_type"] == "simpler_explanation":
                ExplanationResponse.model_validate(value["response_json"])
            loaded_interactions.append(value)
        return {"snippet": dict(snippet), "explanation": exp, "interactions": loaded_interactions}


def delete_record(snippet_id: int) -> bool:
    with connect() as db:
        cursor = db.execute("DELETE FROM code_snippets WHERE id=?", (snippet_id,))
        return cursor.rowcount > 0


def delete_all() -> None:
    with connect() as db:
        db.execute("DELETE FROM code_snippets")

