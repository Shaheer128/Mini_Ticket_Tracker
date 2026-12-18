"""SQLite persistence layer for the Mini Ticket Tracker starter repo.

All SQL queries live in this file so `app/main.py` (FastAPI) and `ui/streamlit_app.py`
(Streamlit) stay clean and never write raw SQL directly.
"""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _connect(db_path: Path) -> sqlite3.Connection:
    """Open a connection to the SQLite `.db` file (creates it if it does not exist yet)."""
    conn = sqlite3.connect(db_path)
    # `sqlite3.Row` lets us read columns by name (`row["title"]`) and convert rows with `dict(row)`.
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    """Create the `tickets` table if it does not exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def create_ticket(
    db_path: Path,
    title: str,
    description: str = "",
    priority: str = "medium",
) -> dict[str, Any]:
    """Insert a ticket using parameterized `?` SQL and return the created row."""
    created_at = datetime.now(UTC).isoformat()
    with _connect(db_path) as conn:
        # `cursor` is the handle returned by `conn.execute(...)` that tracks the SQL statement.
        cursor = conn.execute(
            """
            INSERT INTO tickets (title, description, priority, status, created_at)
            VALUES (?, ?, ?, 'open', ?)
            """,
            (title.strip(), description.strip(), priority, created_at),
        )
        conn.commit()
        # `cursor.lastrowid` holds the auto-incremented `id` SQLite just assigned.
        ticket_id = cursor.lastrowid
        # `(ticket_id,)` has a trailing comma to make a 1-item tuple.
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row)


def list_tickets(db_path: Path) -> list[dict[str, Any]]:
    """Return all tickets ordered newest first."""
    with _connect(db_path) as conn:
        # `.fetchall()` reads all matching rows from the cursor into a list.
        rows = conn.execute("SELECT * FROM tickets ORDER BY id DESC").fetchall()
    return [dict(row) for row in rows]


def get_ticket(db_path: Path, ticket_id: int) -> dict[str, Any] | None:
    """Return a single ticket by ID, or None if not found."""
    with _connect(db_path) as conn:
        # `.fetchone()` returns one sqlite3.Row, or None if no row matched.
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row) if row is not None else None


def update_ticket(
    db_path: Path,
    ticket_id: int,
    status: str | None = None,
    priority: str | None = None,
) -> dict[str, Any] | None:
    """Update status and/or priority for a ticket. Return None if the ID does not exist."""

    # 1) Pehle check karo ticket exists karta hai ya nahi.
    #    First check whether the ticket exists.
    existing = get_ticket(db_path, ticket_id)
    if existing is None:
        return None  # ID nahi mili -> main.py isko 404 mein badal dega

    # 2) Agar naya value nahi aaya (None) to purana value rakho.
    #    Keep the old value when the new one is None (partial update).
    #    Misal: sirf status aaya to priority purani hi rahegi.
    new_status = status if status is not None else existing["status"]
    new_priority = priority if priority is not None else existing["priority"]

    # 3) Parameterized SQL: `?` placeholders SQL injection se bachate hain.
    #    Never put user input directly into the SQL string with f-strings.
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE tickets SET status = ?, priority = ? WHERE id = ?",
            (new_status, new_priority, ticket_id),
        )
        conn.commit()  # changes ko file mein permanently save karo

    # 4) Updated row dobara parh kar wapas bhejo.
    #    Re-read and return the fresh row.
    return get_ticket(db_path, ticket_id)

def list_tickets(
    db_path: Path, status: str | None = None, priority: str | None = None
) -> list[dict[str, Any]]:
    """Return tickets newest first, optionally filtered."""
    query = "SELECT * FROM tickets WHERE 1=1"   # 1=1 trick: aage AND lagana asaan
    params: list[str] = []
    if status:
        query += " AND status = ?"              # sirf tab filter lagao jab value aaye
        params.append(status)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY id DESC"
    with _connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]

def list_tickets(
    db_path: Path, status: str | None = None, priority: str | None = None
) -> list[dict[str, Any]]:
    """Return tickets newest first, optionally filtered by status and/or priority."""
    query = "SELECT * FROM tickets WHERE 1=1"   # 1=1: aage "AND ..." lagana asaan
    params: list[str] = []
    if status:                                   # filter sirf tab jab value aaye
        query += " AND status = ?"
        params.append(status)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY id DESC"
    with _connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()   # `?` = SQL injection se hifazat
    return [dict(row) for row in rows]

def delete_ticket(db_path: Path, ticket_id: int) -> bool:
    """Delete a ticket. Return True if a row was deleted, False if the ID was not found."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        conn.commit()
    return cursor.rowcount > 0   # rowcount = kitni rows delete hui (0 matlab ID thi hi nahi)