"""RAG 模块 — 排版规范知识库检索。"""

from src.rag.loader import load_knowledge_base
from src.rag.retriever import retrieve_relevant_standards, retrieve_as_context, refresh_cache
