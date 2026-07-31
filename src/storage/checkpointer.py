"""LangGraph Checkpointer 适配器 — 支持同步和异步模式。"""

import logging
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.checkpoint.memory import MemorySaver
from src.storage.database import get_connection

logger = logging.getLogger(__name__)


def create_checkpointer() -> SqliteSaver:
    """创建同步 SQLite Checkpointer（CLI 模式使用）。"""
    conn = get_connection()
    checkpointer = SqliteSaver(conn)
    logger.info("SqliteSaver 已初始化")
    return checkpointer


def create_async_checkpointer() -> AsyncSqliteSaver:
    """创建异步 SQLite Checkpointer（Chainlit 模式使用）。"""
    conn = get_connection()
    checkpointer = AsyncSqliteSaver(conn)
    logger.info("AsyncSqliteSaver 已初始化")
    return checkpointer


def create_memory_checkpointer() -> MemorySaver:
    """创建内存 Checkpointer（测试/开发模式使用）。"""
    return MemorySaver()
