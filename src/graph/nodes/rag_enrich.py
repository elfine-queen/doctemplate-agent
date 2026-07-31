"""RAG 知识增强节点 — 检索排版规范以增强当前规格。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig

from src.graph.state import AgentState
from src.rag.retriever import retrieve_as_context

logger = logging.getLogger(__name__)


def rag_enrich_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """从排版规范知识库检索相关内容，增强当前规格。

    将用户输入作为查询，在知识库中搜索相关排版规范（GB/T 7714、学位论文格式等），
    检索结果作为 rag_context 注入后续的 generate_docx 和 validate_spec 节点。
    """
    query = state.get("user_input_text", "")
    if not query:
        query = state.get("extracted_text", "")

    if not query:
        logger.info("RAG 节点：无可查询文本，跳过检索")
        return {"rag_context": None}

    try:
        rag_context = retrieve_as_context(query)
    except Exception as e:
        logger.warning("RAG 检索失败: %s，跳过增强", e)
        return {"rag_context": None}

    if rag_context:
        logger.info("RAG 检索成功，上下文长度: %d 字符", len(rag_context))
    else:
        logger.info("RAG 检索未找到相关内容")

    return {"rag_context": rag_context}
