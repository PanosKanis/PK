import sqlite3
from datetime import datetime

DB_PATH = "memory.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT NOT NULL DEFAULT 'default',
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def save_message(user, role, content):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO messages (user, role, content, timestamp) VALUES (?, ?, ?, ?)",
        (user, role, content, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def get_history(user, limit=50):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "SELECT role, content FROM messages WHERE user = ? ORDER BY id DESC LIMIT ?",
        (user, limit)
    )
    rows = cur.fetchall()
    conn.close()
    rows.reverse()
    return [{"role": r, "content": c} for r, c in rows]


def list_users():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute("""
        SELECT user, COUNT(*) as msg_count, MAX(timestamp) as last_message
        FROM messages
        GROUP BY user
        ORDER BY last_message DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return [{"user": u, "count": c, "last_message": t} for u, c, t in rows]


def get_full_history(user):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "SELECT role, content, timestamp FROM messages WHERE user = ? ORDER BY id ASC",
        (user,)
    )
    rows = cur.fetchall()
    conn.close()
    return [{"role": r, "content": c, "timestamp": t} for r, c, t in rows]


def clear_history(user):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM messages WHERE user = ?", (user,))
    conn.commit()
    conn.close()
