"""自然语言解析节点 — LLM 从文本中提取原始规格 dict。

职责边界：本节点只产出 raw_spec_dict，Pydantic 校验由 validate_spec 节点执行。
校验失败时图会路由回本节点重试，此时将 validation_errors 和上次输出
注入纠错 Prompt，实现真正的自修正循环。
"""

import json
import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage
from src.graph.state import AgentState
from src.llm.extractor import extract_raw_from_text_async
from src.rag.retriever import retrieve_as_context

logger = logging.getLogger(__name__)


async def parse_nl_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """使用 LLM 从自然语言文本中提取排版规格（原始 dict），附 RAG 规范参考。"""
    text = state.get("user_input_text", "") or state.get("extracted_text", "")

    if not text.strip():
        return {"error_message": "未提供排版要求文本", "next_action": "cancel"}

    # RAG 检索结果在重试轮次间复用，避免重复检索
    rag_context = state.get("rag_context")
    if rag_context is None:
        try:
            rag_context = retrieve_as_context(text)
        except Exception as e:
            logger.warning("RAG 检索失败（非致命）: %s", e)

    # 校验失败重试时，将错误与上次输出注入纠错 Prompt
    previous_errors = state.get("validation_errors") or None
    previous_raw = state.get("raw_spec_dict")
    previous_response = (
        json.dumps(previous_raw, ensure_ascii=False) if previous_raw else None
    )

    try:
        raw = await extract_raw_from_text_async(
            text,
            previous_errors=previous_errors,
            previous_response=previous_response,
            rag_context=rag_context,
        )
        return {
            "raw_spec_dict": raw,
            "rag_context": rag_context,
            "error_message": None,
            "messages": [HumanMessage(content="已提取排版规格，正在校验...")],
        }
    except Exception as e:
        logger.warning(f"LLM 解析失败: {e}")
        return {
            "error_message": str(e),
            "retry_count": state.get("retry_count", 0) + 1,
        }
