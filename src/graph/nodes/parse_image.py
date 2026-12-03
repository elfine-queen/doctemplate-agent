"""图片多模态解析节点 — Vision 模型分析截图排版特征。

职责边界同 parse_nl：只产出 raw_spec_dict，校验由 validate_spec 节点执行。
"""

import json
import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage
from src.graph.state import AgentState
from src.llm.extractor import extract_raw_from_image_async
from src.rag.retriever import retrieve_as_context

logger = logging.getLogger(__name__)


async def parse_image_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """使用 Vision 模型分析图片中的排版特征，产出原始规格 dict。"""
    file_paths = state.get("uploaded_file_paths", [])
    if not file_paths:
        return {"error_message": "未找到图片文件", "next_action": "cancel"}

    # RAG 检索以用户的补充文字为查询（如有）
    rag_context = state.get("rag_context")
    if rag_context is None:
        query = state.get("user_input_text", "")
        if query.strip():
            try:
                rag_context = retrieve_as_context(query)
            except Exception as e:
                logger.warning("RAG 检索失败（非致命）: %s", e)

    previous_errors = state.get("validation_errors") or None
    previous_raw = state.get("raw_spec_dict")
    previous_response = (
        json.dumps(previous_raw, ensure_ascii=False) if previous_raw else None
    )

    try:
        raw = await extract_raw_from_image_async(
            file_paths[0],
            previous_errors=previous_errors,
            previous_response=previous_response,
            rag_context=rag_context,
        )
        return {
            "raw_spec_dict": raw,
            "rag_context": rag_context,
            "error_message": None,
            "messages": [HumanMessage(content="已识别图片中的排版规格，正在校验...")],
        }
    except Exception as e:
        logger.warning(f"图片解析失败: {e}")
        return {
            "error_message": f"图片解析失败: {e}",
            "retry_count": state.get("retry_count", 0) + 1,
        }
