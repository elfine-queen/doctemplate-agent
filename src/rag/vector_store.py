"""ChromaDB 向量存储 — 初始化、文档入库、collection 管理。"""

import logging
import os
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils import embedding_functions

from src.config import CHROMA_PERSIST_DIR
from src.rag.loader import load_knowledge_base, get_chunk_texts, get_chunk_metadatas, get_chunk_ids
from src.rag.embedding import CharNGramEmbeddingFunction

logger = logging.getLogger(__name__)

COLLECTION_NAME = "typesetting_standards"

# 全局单例
_client: Optional[chromadb.PersistentClient] = None
_collection: Optional[chromadb.Collection] = None
_embedding_fn = None


def _get_embedding_function():
    """获取嵌入函数。

    默认使用纯 Python 字符 N-gram 嵌入（离线、零下载、对中文排版术语区分度好）。
    设置 RAG_EMBEDDING=sentence-transformers 可切换为多语言神经嵌入模型
    （首次使用需下载模型，需要 sentence-transformers + PyTorch）。
    """
    global _embedding_fn
    if _embedding_fn is not None:
        return _embedding_fn

    if os.getenv("RAG_EMBEDDING", "").lower() == "sentence-transformers":
        try:
            _embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="paraphrase-multilingual-MiniLM-L12-v2",
            )
            _embedding_fn(["测试"])
            logger.info("使用多语言嵌入模型: paraphrase-multilingual-MiniLM-L12-v2")
            return _embedding_fn
        except Exception as e:
            logger.warning("多语言嵌入模型不可用 (%s)，降级到字符 N-gram 嵌入", e)

    _embedding_fn = CharNGramEmbeddingFunction()
    logger.info("使用纯 Python 字符 N-gram 嵌入（维度: %d）", _embedding_fn._dim)
    return _embedding_fn


def get_client() -> chromadb.PersistentClient:
    """获取或创建 ChromaDB 持久化客户端（单例）。"""
    global _client
    if _client is not None:
        return _client

    Path(CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
    _client = chromadb.PersistentClient(
        path=CHROMA_PERSIST_DIR,
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    logger.info("ChromaDB 客户端已初始化，数据目录: %s", CHROMA_PERSIST_DIR)
    return _client


def get_collection() -> chromadb.Collection:
    """获取或创建 ChromaDB collection（单例）。"""
    global _collection
    if _collection is not None:
        return _collection

    client = get_client()
    embedding_fn = _get_embedding_function()

    # 如果 collection 已存在则直接获取，否则创建
    try:
        _collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_fn,
        )
        logger.info("已加载现有 collection: %s (%d 条记录)", COLLECTION_NAME, _collection.count())
    except Exception:
        _collection = client.create_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_fn,
            metadata={"description": "排版规范知识库 — 学位论文/公文格式/参考文献标准"},
        )
        logger.info("已创建新 collection: %s", COLLECTION_NAME)

    return _collection


def reset_collection() -> None:
    """删除并重建 collection（用于强制刷新知识库）。"""
    global _collection
    client = get_client()
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    _collection = None
    get_collection()
    logger.info("Collection 已重置")


def ingest_knowledge_base(knowledge_dir: Optional[str] = None, force: bool = False) -> int:
    """加载知识库文档并写入向量存储。

    Args:
        knowledge_dir: 知识库目录路径
        force: 强制重新入库（清空已有数据）

    Returns:
        入库的文档块数量
    """
    chunks = load_knowledge_base(knowledge_dir)
    if not chunks:
        logger.warning("知识库无文档可入库")
        return 0

    collection = get_collection()

    if force and collection.count() > 0:
        reset_collection()
        collection = get_collection()

    # 跳过已入库的文档
    existing_count = collection.count()
    if existing_count > 0 and not force:
        logger.info("知识库已有 %d 条记录，跳过入库（使用 force=True 强制刷新）", existing_count)
        return existing_count

    texts = get_chunk_texts(chunks)
    metadatas = get_chunk_metadatas(chunks)
    ids = get_chunk_ids(chunks)

    collection.add(
        documents=texts,
        metadatas=metadatas,
        ids=ids,
    )

    logger.info("知识库入库完成，共 %d 个文本块", len(texts))
    return len(texts)


def ensure_knowledge_ingested() -> int:
    """确保知识库已入库：collection 为空时自动执行首次入库。

    Returns:
        collection 中的记录数
    """
    collection = get_collection()
    count = collection.count()
    if count == 0:
        count = ingest_knowledge_base()
    return count


def get_collection_stats() -> dict:
    """获取 collection 统计信息。"""
    collection = get_collection()
    return {
        "name": COLLECTION_NAME,
        "count": collection.count(),
    }
