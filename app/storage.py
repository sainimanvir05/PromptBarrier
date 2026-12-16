from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "promptbarrier.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    text TEXT NOT NULL,
    rule_score INTEGER NOT NULL,
    rule_matches TEXT NOT NULL,
    llm_available INTEGER NOT NULL,
    llm_confidence INTEGER NOT NULL,
    llm_reasoning TEXT NOT NULL,
    final_score INTEGER NOT NULL,
    verdict TEXT NOT NULL,
    categories TEXT NOT NULL
);
"""


@contextmanager
def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with _connect() as conn:
        conn.execute(SCHEMA)


def save_scan(analysis) -> int:
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO scans
               (created_at, text, rule_score, rule_matches, llm_available,
                llm_confidence, llm_reasoning, final_score, verdict, categories)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                time.time(),
                analysis.text,
                analysis.rule_score,
                json.dumps(analysis.rule_matches),
                int(analysis.llm_available),
                analysis.llm_confidence,
                analysis.llm_reasoning,
                analysis.final_score,
                analysis.verdict,
                json.dumps(analysis.categories),
            ),
        )
        return cur.lastrowid


def recent_scans(limit: int = 50) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM scans ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    out = []
    for r in rows:
        snippet = r["text"][:140] + ("…" if len(r["text"]) > 140 else "")
        out.append(
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "snippet": snippet,
                "final_score": r["final_score"],
                "verdict": r["verdict"],
                "categories": json.loads(r["categories"]),
                "llm_available": bool(r["llm_available"]),
            }
        )
    return out


def stats() -> dict:
    with _connect() as conn:
        total = conn.execute("SELECT COUNT(*) AS c FROM scans").fetchone()["c"]
        by_verdict = {
            row["verdict"]: row["c"]
            for row in conn.execute(
                "SELECT verdict, COUNT(*) AS c FROM scans GROUP BY verdict"
            ).fetchall()
        }
        avg_score_row = conn.execute("SELECT AVG(final_score) AS a FROM scans").fetchone()
        avg_score = round(avg_score_row["a"], 1) if avg_score_row["a"] is not None else 0.0
        category_rows = conn.execute("SELECT categories FROM scans").fetchall()

    category_counts: dict[str, int] = {}
    for row in category_rows:
        for cat in json.loads(row["categories"]):
            category_counts[cat] = category_counts.get(cat, 0) + 1

    blocked = by_verdict.get("blocked", 0)
    return {
        "total": total,
        "safe": by_verdict.get("safe", 0),
        "suspicious": by_verdict.get("suspicious", 0),
        "blocked": blocked,
        "block_rate": round(100 * blocked / total, 1) if total else 0.0,
        "avg_score": avg_score,
        "category_counts": dict(
            sorted(category_counts.items(), key=lambda kv: kv[1], reverse=True)
        ),
    }
