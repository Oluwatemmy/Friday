"""Project state in SQLite: one row per project."""
import sqlite3
from pathlib import Path

from config import DB_PATH

# The bot used to be called Buildbot: carry its saved projects over on the first start.
_old = Path(DB_PATH).with_name("buildbot.db")
if DB_PATH != ":memory:" and not Path(DB_PATH).exists() and _old.exists():
    _old.rename(DB_PATH)

_conn = sqlite3.connect(DB_PATH)
_conn.row_factory = sqlite3.Row
_conn.execute(
    """CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        stage TEXT NOT NULL,          -- research | plan | build: what a follow-up message runs.
                                      -- chat: the hidden row that holds the general conversation
        session_id TEXT,              -- Claude session to resume
        workdir TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )"""
)
_conn.execute(
    "CREATE TABLE IF NOT EXISTS active (chat_id INTEGER PRIMARY KEY, project_id INTEGER)"
)
# Every conversation the user has had, so that /resume can go back to one. /new starts another.
_conn.execute(
    """CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER NOT NULL,
        session_id TEXT NOT NULL UNIQUE,  -- the Claude session that holds it
        title TEXT NOT NULL,              -- its first message
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    )"""
)
# Columns added after the first version: add them to databases that already exist.
_existing = {row["name"] for row in _conn.execute("PRAGMA table_info(projects)")}
for _column in ("last_action", "last_summary", "prs", "updated_at", "status", "pr_seen"):
    if _column not in _existing:
        _conn.execute(f"ALTER TABLE projects ADD COLUMN {_column} TEXT")
_conn.commit()


def create(chat_id: int, title: str, stage: str, activate: bool = True) -> int:
    cur = _conn.execute(
        "INSERT INTO projects (chat_id, title, stage) VALUES (?, ?, ?)",
        (chat_id, title, stage),
    )
    _conn.commit()
    if activate:
        set_active(chat_id, cur.lastrowid)
    return cur.lastrowid


def get(project_id: int):
    return _conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()


def update(project_id: int, touch: bool = True, **fields) -> None:
    """touch=False leaves "last activity" alone, for bookkeeping the user did not cause."""
    sets = ", ".join(f"{k} = ?" for k in fields) + (", updated_at = CURRENT_TIMESTAMP" if touch else "")
    _conn.execute(f"UPDATE projects SET {sets} WHERE id = ?", (*fields.values(), project_id))
    _conn.commit()


def delete(project_id: int) -> None:
    _conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    _conn.execute("DELETE FROM active WHERE project_id = ?", (project_id,))
    _conn.commit()


def list_for(chat_id: int):
    return _conn.execute(
        "SELECT * FROM projects WHERE chat_id = ? AND stage != 'chat' ORDER BY id DESC LIMIT 20", (chat_id,)
    ).fetchall()


def with_prs():
    """Built projects that have pull requests, for every chat."""
    return _conn.execute("SELECT * FROM projects WHERE stage = 'build' AND prs IS NOT NULL AND prs != ''").fetchall()


def get_chat(chat_id: int):
    """The row holding the general conversation, if there is one yet."""
    return _conn.execute("SELECT * FROM projects WHERE chat_id = ? AND stage = 'chat'", (chat_id,)).fetchone()


def keep_conversation(chat_id: int, session_id: str, title: str, was: str | None = None) -> None:
    """List a conversation under its Claude session, or mark it as just used.

    Continuing one can come back under a new session id: its row follows, and keeps its title.
    """
    if was and was != session_id:
        _conn.execute("UPDATE OR REPLACE conversations SET session_id = ? WHERE session_id = ?", (session_id, was))
    _conn.execute(
        "INSERT INTO conversations (chat_id, session_id, title) VALUES (?, ?, ?) "
        "ON CONFLICT(session_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP",
        (chat_id, session_id, title),
    )
    _conn.commit()


def conversations(chat_id: int):
    return _conn.execute(
        "SELECT * FROM conversations WHERE chat_id = ? ORDER BY updated_at DESC, id DESC LIMIT 10", (chat_id,)
    ).fetchall()


def conversation(conversation_id: int):
    return _conn.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)).fetchone()


def set_active(chat_id: int, project_id: int) -> None:
    _conn.execute(
        "INSERT INTO active (chat_id, project_id) VALUES (?, ?) "
        "ON CONFLICT(chat_id) DO UPDATE SET project_id = excluded.project_id",
        (chat_id, project_id),
    )
    _conn.commit()


def clear_active(chat_id: int) -> None:
    """No project is open: plain messages go to the conversation."""
    _conn.execute("DELETE FROM active WHERE chat_id = ?", (chat_id,))
    _conn.commit()


def get_active(chat_id: int):
    row = _conn.execute("SELECT project_id FROM active WHERE chat_id = ?", (chat_id,)).fetchone()
    return get(row["project_id"]) if row else None


def mark_interrupted():
    """Projects still marked running were cut off by a restart. Flag and return them."""
    rows = _conn.execute("SELECT * FROM projects WHERE status = 'running'").fetchall()
    _conn.execute("UPDATE projects SET status = 'interrupted' WHERE status = 'running'")
    _conn.commit()
    return rows
