import sqlite3
from datetime import datetime

DB_PATH = "memory.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT 'Νέα συνομιλία',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def create_conversation(user, title="Νέα συνομιλία"):
    now = datetime.now().isoformat()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "INSERT INTO conversations (user, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (user, title, now, now)
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def list_conversations(user):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "SELECT id, title, updated_at FROM conversations WHERE user = ? ORDER BY updated_at DESC",
        (user,)
    )
    rows = cur.fetchall()
    conn.close()
    return [{"id": i, "title": t, "updated_at": u} for i, t, u in rows]


def delete_conversation(conversation_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
    conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    conn.commit()
    conn.close()


def save_message(conversation_id, role, content):
    now = datetime.now().isoformat()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO messages (conversation_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
        (conversation_id, role, content, now)
    )
    conn.execute(
        "UPDATE conversations SET updated_at = ? WHERE id = ?",
        (now, conversation_id)
    )
    # Auto-title the conversation from the first user message
    if role == "user":
        row = conn.execute(
            "SELECT title FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if row and row[0] == "Νέα συνομιλία":
            title = content.strip()[:40] + ("…" if len(content.strip()) > 40 else "")
            conn.execute(
                "UPDATE conversations SET title = ? WHERE id = ?",
                (title, conversation_id)
            )
    conn.commit()
    conn.close()


def get_messages(conversation_id, limit=100):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id ASC LIMIT ?",
        (conversation_id, limit)
    )
    rows = cur.fetchall()
    conn.close()
    return [{"role": r, "content": c} for r, c in rows]


# --- Used by the /admin page ---

def list_all_conversations():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute("""
        SELECT c.id, c.user, c.title, c.updated_at, COUNT(m.id) as msg_count
        FROM conversations c
        LEFT JOIN messages m ON m.conversation_id = c.id
        GROUP BY c.id
        ORDER BY c.updated_at DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return [
        {"id": i, "user": u, "title": t, "updated_at": up, "count": c}
        for i, u, t, up, c in rows
    ]


def get_full_history(conversation_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "SELECT role, content, timestamp FROM messages WHERE conversation_id = ? ORDER BY id ASC",
        (conversation_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return [{"role": r, "content": c, "timestamp": t} for r, c, t in rows]
