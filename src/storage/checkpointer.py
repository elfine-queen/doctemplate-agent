"""LangGraph Checkpointer 适配器 — 支持同步和异步模式。"""

import logging
from pathlib import Path
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.checkpoint.memory import MemorySaver
from src.config import SQLITE_PATH
from src.storage.database import get_connection

logger = logging.getLogger(__name__)


def create_checkpointer() -> SqliteSaver:
    """创建同步 SQLite Checkpointer（同步调用场景使用）。"""
    conn = get_connection()
    checkpointer = SqliteSaver(conn)
    logger.info("SqliteSaver 已初始化")
    return checkpointer


def create_async_checkpointer() -> AsyncSqliteSaver:
    """创建异步 SQLite Checkpointer（Chainlit / CLI 异步场景使用）。

    使用 aiosqlite 连接，不阻塞事件循环。
    注意：首次使用前需 await checkpointer.setup() 建表。
    """
    import aiosqlite

    Path(SQLITE_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = aiosqlite.connect(SQLITE_PATH)
    checkpointer = AsyncSqliteSaver(conn)
    logger.info("AsyncSqliteSaver 已初始化: %s", SQLITE_PATH)
    return checkpointer


def create_memory_checkpointer() -> MemorySaver:
    """创建内存 Checkpointer（测试/开发模式使用）。"""
    return MemorySaver()
