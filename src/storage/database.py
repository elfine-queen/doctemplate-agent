"""SQLite 数据库初始化与管理。"""

import sqlite3
from pathlib import Path
from src.config import SQLITE_PATH


def get_connection() -> sqlite3.Connection:
    """获取 SQLite 数据库连接，自动创建目录和表。"""
    Path(SQLITE_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    _init_tables(conn)
    return conn


def _init_tables(conn: sqlite3.Connection) -> None:
    """创建必要的数据库表。"""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS style_library (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            spec_json TEXT NOT NULL,
            source_type TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS checkpoints (
            thread_id TEXT NOT NULL,
            checkpoint_ns TEXT NOT NULL DEFAULT '',
            checkpoint_id TEXT NOT NULL,
            parent_checkpoint_id TEXT,
            type TEXT,
            checkpoint BLOB NOT NULL,
            metadata BLOB,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
        );

        CREATE TABLE IF NOT EXISTS checkpoint_writes (
            thread_id TEXT NOT NULL,
            checkpoint_ns TEXT NOT NULL DEFAULT '',
            checkpoint_id TEXT NOT NULL,
            task_id TEXT NOT NULL,
            idx INTEGER NOT NULL,
            channel TEXT NOT NULL,
            type TEXT,
            value BLOB,
            PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
        );
    """)
    conn.commit()
