"""模板预览节点 — 填充示例文本生成预览，并尝试转换为 PDF。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from src.graph.state import AgentState
from src.engine.preview_filler import fill_preview_sample
from src.engine.pdf_preview import convert_docx_to_pdf
from src.config import OUTPUT_DIR

logger = logging.getLogger(__name__)


def generate_preview_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """在生成的模板中填入示例文本，生成预览文件（可选 PDF）。"""
    docx_path = state.get("output_docx_path")
    if not docx_path:
        return {}

    try:
        preview_path = fill_preview_sample(docx_path, output_dir=OUTPUT_DIR)
        logger.info(f"预览文件已生成: {preview_path}")
    except Exception as e:
        logger.error(f"预览生成失败: {e}")
        return {}

    # 尝试转换 PDF 预览（LibreOffice 不可用时静默跳过）
    pdf_path = convert_docx_to_pdf(preview_path, OUTPUT_DIR)

    return {
        "preview_path": preview_path,
        "preview_pdf_path": pdf_path,
    }
