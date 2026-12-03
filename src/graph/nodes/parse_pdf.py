"""PDF 解析节点 — 提取 PDF 文本，再经 LLM 提取原始规格 dict。

职责边界同 parse_nl：只产出 raw_spec_dict，校验由 validate_spec 节点执行。
PDF 文本提取结果在重试轮次间复用，避免重复解析文件。
"""

import asyncio
import json
import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage
from src.graph.state import AgentState
from src.engine.pdf_extractor import extract_text_from_pdf
from src.llm.extractor import extract_raw_from_text_async
from src.rag.retriever import retrieve_as_context

logger = logging.getLogger(__name__)


async def parse_pdf_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """从 PDF 中提取文本，再通过 LLM 解析排版规格（原始 dict）。"""
    file_paths = state.get("uploaded_file_paths", [])
    if not file_paths:
        return {"error_message": "未找到 PDF 文件", "next_action": "cancel"}

    # PDF 文本在重试轮次间复用
    pdf_text = state.get("extracted_text")
    if not pdf_text:
        try:
            pdf_text = await asyncio.to_thread(extract_text_from_pdf, file_paths[0])
        except Exception as e:
            logger.error(f"PDF 文本提取失败: {e}")
            return {
                "error_message": f"PDF 解析失败: {e}",
                "retry_count": state.get("retry_count", 0) + 1,
            }

        if not pdf_text.strip():
            return {"error_message": "PDF 中未提取到文本内容", "next_action": "cancel"}

    # RAG 检索结果在重试轮次间复用
    rag_context = state.get("rag_context")
    if rag_context is None:
        try:
            rag_context = retrieve_as_context(pdf_text)
        except Exception as e:
            logger.warning("RAG 检索失败（非致命）: %s", e)

    previous_errors = state.get("validation_errors") or None
    previous_raw = state.get("raw_spec_dict")
    previous_response = (
        json.dumps(previous_raw, ensure_ascii=False) if previous_raw else None
    )

    try:
        raw = await extract_raw_from_text_async(
            pdf_text,
            previous_errors=previous_errors,
            previous_response=previous_response,
            rag_context=rag_context,
        )
        return {
            "extracted_text": pdf_text,
            "raw_spec_dict": raw,
            "rag_context": rag_context,
            "error_message": None,
            "messages": [HumanMessage(content="已从 PDF 提取排版规格，正在校验...")],
        }
    except Exception as e:
        logger.warning(f"LLM 解析 PDF 文本失败: {e}")
        return {
            "extracted_text": pdf_text,
            "error_message": str(e),
            "retry_count": state.get("retry_count", 0) + 1,
        }
