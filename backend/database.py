"""
Structured memory — SQLite database for vocabulary state and session logs.
Fixed schema, never bloats. The harness writes, the prompt reads.
"""

import sqlite3
import json
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent.parent / "data" / "huginn.db"


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    _ensure_tables(conn)
    return conn


@contextmanager
def _db():
    """Context manager for database connections — auto-commits and closes."""
    conn = get_db()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _ensure_tables(conn: sqlite3.Connection):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS vocabulary_state (
            word TEXT PRIMARY KEY,
            status TEXT DEFAULT 'passive',
            first_seen_date TEXT,
            first_produced_date TEXT,
            times_modeled INTEGER DEFAULT 0,
            times_produced INTEGER DEFAULT 0,
            last_seen_date TEXT,
            last_produced_date TEXT
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            started_at TEXT NOT NULL,
            ended_at TEXT,
            target_words TEXT,
            words_produced TEXT,
            topics TEXT,
            mood TEXT,
            message_count INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS game_sessions (
            id TEXT PRIMARY KEY,
            chat_session_id TEXT,
            game_type TEXT NOT NULL,
            started_at TEXT NOT NULL,
            ended_at TEXT,
            score INTEGER DEFAULT 0,
            words_tested TEXT,
            words_correct TEXT,
            words_wrong TEXT,
            rounds_total INTEGER DEFAULT 0,
            rounds_correct INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS game_progress (
            game_type TEXT PRIMARY KEY,
            high_score INTEGER DEFAULT 0,
            total_plays INTEGER DEFAULT 0,
            total_words_correct INTEGER DEFAULT 0,
            total_words_tested INTEGER DEFAULT 0,
            last_played TEXT
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
    """)
    _add_column_if_missing(conn, "vocabulary", "example_sentence", "TEXT")
    _add_column_if_missing(conn, "vocabulary", "difficulty", "INTEGER DEFAULT 0")
    _add_column_if_missing(conn, "vocabulary", "semantic_group", "TEXT")
    _add_column_if_missing(conn, "vocabulary", "distractors", "TEXT")
    conn.commit()


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, col_type: str):
    cursor = conn.execute(f"PRAGMA table_info({table})")
    columns = {row[1] for row in cursor.fetchall()}
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def init_vocabulary(words: list[str]):
    """Sync vocabulary_state with curriculum. Adds new words, removes stale ones."""
    with _db() as conn:
        now = datetime.now().isoformat()
        word_set = {w.lower() for w in words}

        conn.executemany(
            "INSERT OR IGNORE INTO vocabulary_state (word, status, first_seen_date) VALUES (?, 'passive', ?)",
            [(w, now) for w in word_set],
        )

        existing = {r[0] for r in conn.execute("SELECT word FROM vocabulary_state").fetchall()}
        stale = existing - word_set
        if stale:
            conn.executemany(
                "DELETE FROM vocabulary_state WHERE word = ? AND times_produced = 0",
                [(w,) for w in stale],
            )


def record_words_produced(words: list[str]):
    """Mark words the student actually typed in English."""
    with _db() as conn:
        now = datetime.now().isoformat()
        for word in words:
            conn.execute(
                """UPDATE vocabulary_state
                   SET status = 'active',
                       first_produced_date = COALESCE(first_produced_date, ?),
                       times_produced = times_produced + 1,
                       last_produced_date = ?
                   WHERE word = ?""",
                (now, now, word.lower()),
            )


def save_session(
    session_id: str,
    started_at: str,
    ended_at: str,
    target_words: list[str],
    words_produced: list[str],
    topics: list[str],
    mood: str,
    message_count: int,
):
    with _db() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO sessions
               (id, started_at, ended_at, target_words, words_produced, topics, mood, message_count)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                session_id, started_at, ended_at,
                json.dumps(target_words), json.dumps(words_produced),
                json.dumps(topics), mood, message_count,
            ),
        )


def get_session_count() -> int:
    """Return the number of completed sessions."""
    with _db() as conn:
        return conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]


def get_vocab_stats() -> dict:
    with _db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM vocabulary_state").fetchone()[0]
        active = conn.execute("SELECT COUNT(*) FROM vocabulary_state WHERE status = 'active'").fetchone()[0]
        recent = conn.execute(
            "SELECT word FROM vocabulary_state WHERE status = 'active' ORDER BY last_produced_date DESC LIMIT 10"
        ).fetchall()
        return {
            "total": total,
            "active": active,
            "passive": total - active,
            "recent_active": [r[0] for r in recent],
        }


# --- Game functions ---

def save_game_session(
    game_id: str,
    game_type: str,
    started_at: str,
    ended_at: str,
    score: int,
    words_tested: list[str],
    words_correct: list[str],
    words_wrong: list[str],
    rounds_total: int,
    rounds_correct: int,
    chat_session_id: str | None = None,
):
    with _db() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO game_sessions
               (id, chat_session_id, game_type, started_at, ended_at, score,
                words_tested, words_correct, words_wrong, rounds_total, rounds_correct)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                game_id, chat_session_id, game_type, started_at, ended_at, score,
                json.dumps(words_tested), json.dumps(words_correct),
                json.dumps(words_wrong), rounds_total, rounds_correct,
            ),
        )


def update_game_progress(game_type: str, score: int, words_correct: int, words_tested: int):
    with _db() as conn:
        now = datetime.now().isoformat()
        row = conn.execute(
            "SELECT high_score FROM game_progress WHERE game_type = ?", (game_type,)
        ).fetchone()

        if row:
            new_high = max(row[0], score)
            conn.execute(
                """UPDATE game_progress
                   SET high_score = ?,
                       total_plays = total_plays + 1,
                       total_words_correct = total_words_correct + ?,
                       total_words_tested = total_words_tested + ?,
                       last_played = ?
                   WHERE game_type = ?""",
                (new_high, words_correct, words_tested, now, game_type),
            )
        else:
            conn.execute(
                """INSERT INTO game_progress
                   (game_type, high_score, total_plays, total_words_correct, total_words_tested, last_played)
                   VALUES (?, ?, 1, ?, ?, ?)""",
                (game_type, score, words_correct, words_tested, now),
            )

        return score >= (row[0] if row else 0)


def get_game_progress(game_type: str | None = None) -> dict | list[dict]:
    with _db() as conn:
        if game_type:
            row = conn.execute(
                "SELECT * FROM game_progress WHERE game_type = ?", (game_type,)
            ).fetchone()
            if not row:
                return {"game_type": game_type, "high_score": 0, "total_plays": 0,
                        "total_words_correct": 0, "total_words_tested": 0, "last_played": None}
            return dict(row)
        else:
            rows = conn.execute("SELECT * FROM game_progress").fetchall()
            return [dict(r) for r in rows]


def get_game_history(game_type: str | None = None, limit: int = 20) -> list[dict]:
    with _db() as conn:
        if game_type:
            rows = conn.execute(
                "SELECT * FROM game_sessions WHERE game_type = ? ORDER BY started_at DESC LIMIT ?",
                (game_type, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM game_sessions ORDER BY started_at DESC LIMIT ?", (limit,)
            ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            for field in ("words_tested", "words_correct", "words_wrong"):
                if d[field]:
                    d[field] = json.loads(d[field])
            result.append(d)
        return result


# --- Settings ---

def get_setting(key: str) -> str | None:
    with _db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None


def set_setting(key: str, value: str):
    with _db() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = ?",
            (key, value, value),
        )


def get_all_settings() -> dict[str, str]:
    with _db() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        return {r[0]: r[1] for r in rows}


def delete_setting(key: str):
    with _db() as conn:
        conn.execute("DELETE FROM settings WHERE key = ?", (key,))
