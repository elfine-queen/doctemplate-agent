"""PDF 解析节点 — 提取 PDF 文本，再经 LLM 提取排版规格。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage
from src.graph.state import AgentState
from src.engine.pdf_extractor import extract_text_from_pdf
from src.llm.extractor import extract_spec_from_text
from src.rag.retriever import retrieve_as_context

logger = logging.getLogger(__name__)


def parse_pdf_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """从 PDF 中提取文本，再通过 LLM 解析排版规格，附 RAG 规范参考。"""
    file_paths = state.get("uploaded_file_paths", [])
    if not file_paths:
        return {"error_message": "未找到 PDF 文件", "next_action": "cancel"}

    file_path = file_paths[0]

    try:
        pdf_text = extract_text_from_pdf(file_path)
    except Exception as e:
        logger.error(f"PDF 文本提取失败: {e}")
        return {
            "error_message": f"PDF 解析失败: {e}",
            "retry_count": state.get("retry_count", 0) + 1,
        }

    if not pdf_text.strip():
        return {"error_message": "PDF 中未提取到文本内容", "next_action": "cancel"}

    # 尝试从知识库检索相关排版规范
    rag_context = None
    try:
        rag_context = retrieve_as_context(pdf_text)
    except Exception as e:
        logger.warning("RAG 检索失败（非致命）: %s", e)

    try:
        spec = extract_spec_from_text(pdf_text, rag_context=rag_context)
        return {
            "extracted_text": pdf_text,
            "validated_spec": spec,
            "raw_spec_dict": spec.model_dump(mode="json"),
            "rag_context": rag_context,
            "retry_count": 0,
            "validation_errors": [],
            "messages": [HumanMessage(content=f"已从 PDF 解析排版规格：{spec.source_description}")],
        }
    except Exception as e:
        logger.warning(f"LLM 解析 PDF 文本失败: {e}")
        return {
            "extracted_text": pdf_text,
            "error_message": str(e),
            "retry_count": state.get("retry_count", 0) + 1,
        }
