"""Word 模板生成节点 — 调用文档引擎生成 .docx 文件。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from src.graph.state import AgentState
from src.engine.docx_builder import build_document
from src.config import OUTPUT_DIR

logger = logging.getLogger(__name__)


def generate_docx_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """根据校验通过的规格书生成 Word 模板。"""
    spec = state.get("validated_spec")
    if spec is None:
        return {"error_message": "没有有效的排版规格，无法生成模板"}

    try:
        output_path = build_document(spec, output_dir=OUTPUT_DIR)
        logger.info(f"Word 模板已生成: {output_path}")
        return {"output_docx_path": output_path}
    except Exception as e:
        logger.error(f"Word 模板生成失败: {e}")
        return {"error_message": f"生成 Word 模板时出错: {e}"}
