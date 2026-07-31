"""校验节点 — Pydantic Schema 校验 + 重试计数。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from pydantic import ValidationError
from src.graph.state import AgentState
from src.schemas import DocumentTemplateSpec

logger = logging.getLogger(__name__)


def validate_spec_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """对 LLM 输出的原始 dict 执行 Pydantic 校验。"""
    raw_dict = state.get("raw_spec_dict")

    # 如果已经有 validated_spec（如纯代码解析直接设置），跳过校验
    if state.get("validated_spec") is not None:
        return {}

    if raw_dict is None:
        return {
            "validation_errors": ["没有可校验的排版数据"],
            "retry_count": state.get("retry_count", 0) + 1,
        }

    try:
        spec = DocumentTemplateSpec(**raw_dict)
        return {
            "validated_spec": spec,
            "validation_errors": [],
            "retry_count": 0,
        }
    except ValidationError as e:
        errors = [f"{err['loc']}: {err['msg']}" for err in e.errors()]
        logger.warning(f"校验失败: {errors}")
        return {
            "validation_errors": errors,
            "retry_count": state.get("retry_count", 0) + 1,
        }
