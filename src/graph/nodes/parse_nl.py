"""自然语言解析节点 — LLM 从文本中提取文档模板规格。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage
from src.graph.state import AgentState
from src.llm.extractor import extract_spec_from_text
from src.rag.retriever import retrieve_as_context

logger = logging.getLogger(__name__)


def parse_nl_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """使用 LLM 从自然语言文本中提取排版规格，附 RAG 规范参考。"""
    text = state.get("user_input_text", "") or state.get("extracted_text", "")

    if not text.strip():
        return {"error_message": "未提供排版要求文本", "next_action": "cancel"}

    # 尝试从知识库检索相关排版规范
    rag_context = None
    try:
        rag_context = retrieve_as_context(text)
    except Exception as e:
        logger.warning("RAG 检索失败（非致命）: %s", e)

    try:
        spec = extract_spec_from_text(text, rag_context=rag_context)
        return {
            "validated_spec": spec,
            "raw_spec_dict": spec.model_dump(mode="json"),
            "rag_context": rag_context,
            "retry_count": 0,
            "validation_errors": [],
            "messages": [HumanMessage(content=f"已解析排版规格：{spec.source_description}")],
        }
    except Exception as e:
        logger.warning(f"LLM 解析失败: {e}")
        return {
            "error_message": str(e),
            "retry_count": state.get("retry_count", 0) + 1,
        }
