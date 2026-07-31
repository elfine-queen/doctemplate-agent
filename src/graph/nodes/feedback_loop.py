"""反馈处理节点 — 解析用户修改要求并更新 Spec。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage
from src.graph.state import AgentState
from src.llm.extractor import parse_user_modifications

logger = logging.getLogger(__name__)


def feedback_loop_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """
    解析用户自然语言修改要求，增量更新 validated_spec。

    流程：
    1. 从 user_feedback_text 获取用户修改文本
    2. 调用 LLM 解析为 StyleModification 列表
    3. 在 validated_spec 上应用增量修改
    4. 返回更新后的 spec 用于重新生成
    """
    feedback_text = state.get("user_feedback_text", "")
    spec = state.get("validated_spec")

    if not feedback_text.strip():
        return {
            "error_message": "未收到修改反馈",
            "feedback_round": state.get("feedback_round", 0) + 1,
            "next_action": "confirm",
        }

    if spec is None:
        return {"error_message": "没有可修改的模板规格"}

    # 使用 LLM 解析用户修改
    try:
        modifications = parse_user_modifications(feedback_text, spec)
    except Exception as e:
        logger.warning(f"修改解析失败: {e}")
        return {
            "error_message": f"无法理解您的修改要求: {e}",
            "feedback_round": state.get("feedback_round", 0) + 1,
            "next_action": "deliver",
        }

    if not modifications:
        return {
            "messages": [HumanMessage(content="未检测到明确的修改项")],
            "feedback_round": state.get("feedback_round", 0) + 1,
            "next_action": "deliver",
        }

    # 应用修改到 spec
    try:
        updated_spec = _apply_modifications(spec, modifications)
    except Exception as e:
        logger.error(f"应用修改失败: {e}")
        return {
            "error_message": f"应用修改时出错: {e}",
            "feedback_round": state.get("feedback_round", 0) + 1,
            "next_action": "deliver",
        }

    summary = "\n".join(
        f"- {m.target_style_id}: {m.property_path} → {m.new_value}（{m.reason or ''}）"
        for m in modifications
    )

    return {
        "validated_spec": updated_spec,
        "raw_spec_dict": updated_spec.model_dump(mode="json"),
        "validation_errors": [],
        "feedback_round": state.get("feedback_round", 0) + 1,
        "output_docx_path": None,   # 清除旧路径以重新生成
        "output_latex_path": None,
        "preview_path": None,
        "messages": [
            HumanMessage(content=f"已应用以下修改：\n{summary}\n\n正在重新生成模板...")
        ],
        "next_action": "modify",
    }


def _apply_modifications(spec, modifications):
    """将 StyleModification 列表应用到 DocumentTemplateSpec 上。"""
    spec_data = spec.model_dump()

    for mod in modifications:
        _set_nested_value(spec_data, mod.property_path, mod.new_value)

    return spec.__class__(**spec_data)


def _set_nested_value(data: dict, path: str, new_value: str) -> None:
    """按路径设置嵌套字典的值，自动推断类型。"""
    parts = path.split(".")
    current = data
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    last = parts[-1]

    # 类型推断
    existing = current.get(last)
    if existing is not None:
        new_value = type(existing)(new_value)
    current[last] = new_value
