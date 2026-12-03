"""LaTeX 模板生成节点 — 交付通道，同时把最终样式存入样式库。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from src.graph.state import AgentState
from src.engine.latex_builder import build_latex_template
from src.storage.style_repo import save_style
from src.config import OUTPUT_DIR

logger = logging.getLogger(__name__)


def generate_latex_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """根据规格书生成 LaTeX 模板，并将最终样式持久化到样式库。"""
    spec = state.get("validated_spec")
    if spec is None:
        return {}

    try:
        tex_path = build_latex_template(spec, output_dir=OUTPUT_DIR)
        logger.info(f"LaTeX 模板已生成: {tex_path}")
    except Exception as e:
        logger.error(f"LaTeX 模板生成失败: {e}")
        return {}

    # 交付时把最终样式存入样式库，供以后一键复用
    try:
        style_id = save_style(
            spec,
            name=spec.source_description or "未命名模板",
            description=f"会话 {state.get('session_id', '')} 生成",
            source_type="agent",
        )
        logger.info(f"样式已入库: {style_id}")
    except Exception as e:
        logger.warning(f"样式入库失败（非致命）: {e}")

    return {"output_latex_path": tex_path}
