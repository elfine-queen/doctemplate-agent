"""模板预览节点 — 填充示例文本生成可预览文件。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from src.graph.state import AgentState
from src.engine.preview_filler import fill_preview_sample
from src.config import OUTPUT_DIR

logger = logging.getLogger(__name__)


def generate_preview_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """在生成的模板中填入示例文本，生成预览文件。"""
    docx_path = state.get("output_docx_path")
    if not docx_path:
        return {}

    try:
        preview_path = fill_preview_sample(docx_path, output_dir=OUTPUT_DIR)
        logger.info(f"预览文件已生成: {preview_path}")
        return {"preview_path": preview_path}
    except Exception as e:
        logger.error(f"预览生成失败: {e}")
        return {}
