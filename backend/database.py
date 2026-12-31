import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path



DEFAULT_DB_PATH = Path(__file__).with_name("chat_history.db")

DB_PATH = Path(
    os.getenv("CHAT_DB_PATH", str(DEFAULT_DB_PATH))
)

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

@contextmanager
def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10)

    # Enable foreign-key constraints
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def init_db():
    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
            )
        """)


def create_conversation(conversation_id):
    with get_connection() as connection:
        connection.execute("""
            INSERT OR IGNORE INTO conversations (id)
            VALUES (?)
        """, (conversation_id,))


def get_messages(conversation_id):
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (conversation_id,)).fetchall()

    return [
        {
            "role": row[0],
            "content": row[1]
        }
        for row in rows
    ]


def save_exchange(conversation_id, question, answer):
    with get_connection() as connection:

        connection.execute("""
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
        """, (conversation_id, "user", question))

        connection.execute("""
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
        """, (conversation_id, "assistant", answer))

        connection.execute("""
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (conversation_id,))


def list_conversations():
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                c.id,
                (
                    SELECT content
                    FROM messages
                    WHERE conversation_id = c.id
                    AND role = 'user'
                    ORDER BY id ASC
                    LIMIT 1
                ) AS title,
                c.created_at,
                c.updated_at

            FROM conversations c

            WHERE EXISTS (
                SELECT 1
                FROM messages m
                WHERE m.conversation_id = c.id
                AND m.role = 'user'
            )

            ORDER BY c.updated_at DESC
        """).fetchall()

    conversations = []

    for row in rows:
        title = row[1] or "New conversation"

        if len(title) > 45:
            title = title[:45] + "..."

        conversations.append({
            "id": row[0],
            "title": title,
            "created_at": row[2],
            "updated_at": row[3]
        })

    return conversations


def conversation_exists(conversation_id):
    with get_connection() as connection:
        row = connection.execute("""
            SELECT 1
            FROM conversations
            WHERE id = ?
        """, (conversation_id,)).fetchone()

    return row is not None