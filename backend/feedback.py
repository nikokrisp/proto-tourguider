"""Riwayat konsultasi dan feedback pascakunjungan (Revise & Retain) di SQLite lokal."""
import os
import sqlite3
import uuid
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASPECTS = {"access": "Akses", "group_fit": "Kecocokan dengan rombongan", "expectation": "Sesuai harapan"}
LOW = 2  # Aspek bernilai 1 atau 2 dicatat sebagai sinyal Revise.

SCHEMA = """
CREATE TABLE IF NOT EXISTS consultations (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    region TEXT NOT NULL, mode TEXT NOT NULL, category TEXT NOT NULL,
    place_id INTEGER NOT NULL, place_name TEXT NOT NULL,
    score REAL NOT NULL, rank_size INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
    consultation_id TEXT PRIMARY KEY REFERENCES consultations(id),
    created_at TEXT NOT NULL,
    place_id INTEGER NOT NULL, mode TEXT NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    access INTEGER NOT NULL CHECK (access BETWEEN 1 AND 5),
    group_fit INTEGER NOT NULL CHECK (group_fit BETWEEN 1 AND 5),
    expectation INTEGER NOT NULL CHECK (expectation BETWEEN 1 AND 5),
    note TEXT,
    score_before REAL, score_after REAL,
    rank_before INTEGER, rank_after INTEGER,
    reviewers_before INTEGER, reviewers_after INTEGER,
    winner_after TEXT
);
"""


def db_path():
    return Path(os.environ.get("TOURGUIDER_DB", ROOT / "data/feedback.db"))


@contextmanager
def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_consultation(preferences, result, trace):
    consultation_id = str(uuid.uuid4())
    with connect() as conn:
        conn.execute(
            "INSERT INTO consultations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (consultation_id, now(), preferences["region"], preferences["mode"], preferences["category"],
             result["id"], result["name"], trace["score"], len(trace.get("ranking", []))),
        )
    return consultation_id


def get_consultation(consultation_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM consultations WHERE id = ?", (consultation_id,)).fetchone()
        done = conn.execute("SELECT 1 FROM feedback WHERE consultation_id = ?", (consultation_id,)).fetchone()
    return (dict(row) if row else None), bool(done)


def save_feedback(consultation, values, impact):
    with connect() as conn:
        conn.execute(
            """INSERT INTO feedback VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (consultation["id"], now(), consultation["place_id"], consultation["mode"],
             values["rating"], values["access"], values["group_fit"], values["expectation"],
             values.get("note") or None,
             impact["score_before"], impact["score_after"], impact["rank_before"], impact["rank_after"],
             impact["reviewers_before"], impact["reviewers_after"], impact["winner_after"]),
        )


def extra_ratings():
    """Feedback tersimpan per tempat/rombongan, dengan ID konsultasi stabil."""
    extra = defaultdict(list)
    with connect() as conn:
        for row in conn.execute(
            "SELECT consultation_id, place_id, mode, rating FROM feedback ORDER BY created_at, consultation_id"
        ):
            extra[(row["place_id"], row["mode"])].append(
                {"consultation_id": row["consultation_id"], "rating": row["rating"]}
            )
    return dict(extra)


def retained_count():
    with connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]


def revise_notes(place_id, mode):
    """Ringkasan aspek rendah untuk tempat dan rombongan yang sama."""
    with connect() as conn:
        rows = [dict(row) for row in conn.execute(
            "SELECT * FROM feedback WHERE place_id = ? AND mode = ? ORDER BY created_at DESC", (place_id, mode),
        )]
    if not rows:
        return None
    low = {key: sum(row[key] <= LOW for row in rows) for key in ASPECTS}
    notes = [row["note"] for row in rows if row["note"]][:2]
    return {
        "count": len(rows),
        "mean_rating": sum(row["rating"] for row in rows) / len(rows),
        "low_aspects": [{"id": key, "label": ASPECTS[key], "count": count} for key, count in low.items() if count],
        "notes": notes,
    }


def list_history():
    with connect() as conn:
        rows = conn.execute(
            """SELECT c.*, f.created_at AS feedback_at, f.rating, f.access, f.group_fit, f.expectation, f.note,
                      f.score_before, f.score_after, f.rank_before, f.rank_after,
                      f.reviewers_before, f.reviewers_after, f.winner_after
               FROM consultations c LEFT JOIN feedback f ON f.consultation_id = c.id
               ORDER BY c.created_at DESC, c.rowid DESC"""
        ).fetchall()
    history = []
    for row in rows:
        item = dict(row)
        keys = ("feedback_at", "rating", "access", "group_fit", "expectation", "note", "score_before",
                "score_after", "rank_before", "rank_after", "reviewers_before", "reviewers_after", "winner_after")
        values = {key: item.pop(key) for key in keys}
        item["feedback"] = values if values["rating"] is not None else None
        history.append(item)
    return history


def reset():
    with connect() as conn:
        conn.execute("DELETE FROM feedback")
        conn.execute("DELETE FROM consultations")
