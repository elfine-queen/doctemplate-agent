"""LaTeX 模板生成节点 — 可选的 LaTeX 输出通道。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from src.graph.state import AgentState
from src.engine.latex_builder import build_latex_template
from src.config import OUTPUT_DIR

logger = logging.getLogger(__name__)


def generate_latex_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """根据规格书生成 LaTeX 模板。"""
    spec = state.get("validated_spec")
    if spec is None:
        return {}

    try:
        tex_path = build_latex_template(spec, output_dir=OUTPUT_DIR)
        logger.info(f"LaTeX 模板已生成: {tex_path}")
        return {"output_latex_path": tex_path}
    except Exception as e:
        logger.error(f"LaTeX 模板生成失败: {e}")
        return {}
