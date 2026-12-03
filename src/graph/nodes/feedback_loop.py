"""反馈处理节点 — 解析用户修改要求并增量更新 Spec。

修改应用的安全性设计：
1. target_style_id 先路由到 spec 中对应的样式容器（全局/某级标题/题注等）
2. property_path 相对于该容器解析，支持 list 索引
3. 新值不手工转型，写回 dict 后由 Pydantic 重新校验统一强转
   （避免 bool("False")=True、type(None)() 崩溃这类脏转换）
"""

import logging
import re
from typing import Any, Dict, List
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage
from pydantic import ValidationError
from src.graph.state import AgentState
from src.llm.extractor import parse_user_modifications_async
from src.schemas import DocumentTemplateSpec

logger = logging.getLogger(__name__)


async def feedback_loop_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """解析用户自然语言修改要求，增量更新 validated_spec。"""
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

    try:
        modifications = await parse_user_modifications_async(feedback_text, spec)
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

    # 先抓修改前后对照（在应用前读取旧值）
    diff_lines = describe_modifications(spec, modifications)

    try:
        updated_spec = apply_modifications(spec, modifications)
    except (ValueError, ValidationError, KeyError) as e:
        logger.error(f"应用修改失败: {e}")
        return {
            "error_message": f"应用修改时出错: {e}",
            "feedback_round": state.get("feedback_round", 0) + 1,
            "next_action": "deliver",
        }

    summary = "\n".join(diff_lines)

    return {
        "validated_spec": updated_spec,
        "raw_spec_dict": updated_spec.model_dump(mode="json"),
        "validation_errors": [],
        "feedback_round": state.get("feedback_round", 0) + 1,
        "output_docx_path": None,   # 清除旧路径以重新生成
        "output_latex_path": None,
        "preview_path": None,
        "preview_pdf_path": None,
        "messages": [
            HumanMessage(content=f"已应用以下修改：\n{summary}\n\n正在重新生成模板...")
        ],
        "next_action": "modify",
    }


# ── 修改应用 ──────────────────────────────────────────────

def apply_modifications(
    spec: DocumentTemplateSpec,
    modifications,
) -> DocumentTemplateSpec:
    """将 StyleModification 列表应用到 spec，返回校验后的新 spec。

    Raises:
        ValueError: 目标样式不存在或属性路径无效
        ValidationError: 新值无法通过 Pydantic 校验
    """
    spec_data = spec.model_dump(mode="json")

    for mod in modifications:
        target = _resolve_target(spec_data, mod.target_style_id)
        _set_nested_value(target, mod.property_path, mod.new_value)

    # Pydantic 统一负责类型强转与范围校验
    return DocumentTemplateSpec(**spec_data)


def describe_modifications(
    spec: DocumentTemplateSpec,
    modifications,
) -> List[str]:
    """生成修改前后对照描述（旧值 → 新值），用于向用户展示 diff。"""
    spec_data = spec.model_dump(mode="json")
    lines = []
    for mod in modifications:
        try:
            target = _resolve_target(spec_data, mod.target_style_id)
            old_value = _get_nested_value(target, mod.property_path)
            lines.append(
                f"- {mod.target_style_id}: {mod.property_path} "
                f"{old_value} → {mod.new_value}（{mod.reason or ''}）"
            )
        except ValueError:
            lines.append(
                f"- {mod.target_style_id}: {mod.property_path} → {mod.new_value}"
                f"（{mod.reason or ''}）"
            )
    return lines


def _get_nested_value(data: dict, path: str) -> Any:
    """按相对路径读取嵌套值（与 _set_nested_value 同规则）。"""
    current: Any = data
    for part in path.split("."):
        current = _descend(current, part, path)
    return current


# target_style_id 别名 → spec 顶层字段
_TARGET_ALIASES = {
    "normal": "global_style",
    "global_style": "global_style",
    "正文": "global_style",
    "caption": "caption_style",
    "caption_style": "caption_style",
    "题注": "caption_style",
    "reference": "reference_style",
    "reference_style": "reference_style",
    "references": "reference_style",
    "参考文献": "reference_style",
    "tablestyle": "table_style",
    "table_style": "table_style",
    "三线表": "table_style",
    "headerfooter": "header_footer",
    "header_footer": "header_footer",
    "页眉页脚": "header_footer",
    "页眉": "header_footer",
    "页脚": "header_footer",
    "pagesetup": "page_setup",
    "page_setup": "page_setup",
    "页面设置": "page_setup",
    "页边距": "page_setup",
}

_HEADING_RE = re.compile(r"^heading\s*([1-9])$", re.IGNORECASE)
_CN_HEADING_RE = re.compile(r"^([一二三四五六七八九])级标题$")
_CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def _resolve_target(spec_data: dict, target_style_id: str) -> dict:
    """按 target_style_id 路由到 spec dict 中对应的样式容器。"""
    tid = (target_style_id or "").strip()
    low = tid.lower()

    # Heading1-9（英文形式）
    m = _HEADING_RE.match(low)
    if m:
        return _find_heading(spec_data, int(m.group(1)), tid)

    # 中文"N级标题"
    m = _CN_HEADING_RE.match(tid)
    if m:
        return _find_heading(spec_data, _CN_NUM[m.group(1)], tid)

    # 别名表
    field = _TARGET_ALIASES.get(low) or _TARGET_ALIASES.get(tid)
    if field:
        container = spec_data.get(field)
        if container is None:
            raise ValueError(f"当前模板未配置「{tid}」对应的样式，无法修改")
        return container

    # 最后尝试：按 display_name 匹配标题
    for h in spec_data.get("heading_styles", []):
        if h.get("display_name") == tid:
            return h

    raise ValueError(
        f"无法识别的修改目标「{tid}」，支持：Normal/正文、Heading1-3、"
        f"Caption/题注、Reference/参考文献、TableStyle/三线表、HeaderFooter、PageSetup"
    )


def _find_heading(spec_data: dict, level: int, original: str) -> dict:
    sid = f"Heading{level}"
    for h in spec_data.get("heading_styles", []):
        if h.get("style_id") == sid:
            return h
    raise ValueError(f"当前模板中不存在标题样式 {sid}（「{original}」），无法修改")


def _set_nested_value(data: dict, path: str, new_value: Any) -> None:
    """按相对路径设置嵌套值，支持 list 索引。新值保持字符串，交给 Pydantic 强转。"""
    parts = path.split(".")
    if not parts or not parts[0]:
        raise ValueError(f"无效的属性路径: {path!r}")

    current: Any = data
    for part in parts[:-1]:
        current = _descend(current, part, path)

    last = parts[-1]
    if isinstance(current, list):
        idx = _parse_index(last, path)
        if idx >= len(current):
            raise ValueError(f"属性路径 {path!r} 的索引 {idx} 超出范围")
        current[idx] = _normalize_value(current[idx], new_value)
    elif isinstance(current, dict):
        if last not in current:
            raise ValueError(f"属性路径 {path!r} 不存在（缺少字段 {last!r}）")
        current[last] = _normalize_value(current[last], new_value)
    else:
        raise ValueError(f"属性路径 {path!r} 无法继续向下解析")


def _descend(current: Any, part: str, full_path: str) -> Any:
    if isinstance(current, dict):
        if part not in current:
            raise ValueError(f"属性路径 {full_path!r} 不存在（缺少字段 {part!r}）")
        nxt = current[part]
    elif isinstance(current, list):
        idx = _parse_index(part, full_path)
        if idx >= len(current):
            raise ValueError(f"属性路径 {full_path!r} 的索引 {idx} 超出范围")
        nxt = current[idx]
    else:
        raise ValueError(f"属性路径 {full_path!r} 在 {part!r} 处无法向下解析")

    if nxt is None:
        raise ValueError(f"属性路径 {full_path!r} 指向未配置的可选字段（None）")
    return nxt


def _parse_index(part: str, full_path: str) -> int:
    try:
        return int(part)
    except ValueError:
        raise ValueError(f"属性路径 {full_path!r} 中 {part!r} 应为数字索引")


def _normalize_value(existing: Any, new_value: Any) -> Any:
    """轻度归一化：只处理 Pydantic 无法安全强转的两类值，其余交给校验层。

    - bool：Python bool("False") == True，必须显式解析
    - 枚举值（大写字符串）：大小写归一
    """
    if isinstance(existing, bool):
        return str(new_value).strip().lower() in ("1", "true", "yes", "on", "是", "加粗")
    if isinstance(existing, str) and existing.isupper() and isinstance(new_value, str):
        return new_value.upper()
    return new_value
