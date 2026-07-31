"""用户交互节点 — 展示预览并通过 interrupt() 等待用户反馈。"""

import logging
from typing import Any, Dict
from pathlib import Path
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import AIMessage
from langgraph.types import interrupt
from src.graph.state import AgentState

logger = logging.getLogger(__name__)


def present_to_user_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """
    向用户展示生成结果摘要，通过 interrupt() 暂停图执行等待反馈。

    CLI 模式：检测 config 中的 interactive=False，跳过中断自动确认。
    Chainlit 模式：调用 interrupt() 暂停，等待用户按钮响应。
    """
    spec = state.get("validated_spec")
    feedback_round = state.get("feedback_round", 0)
    max_rounds = state.get("max_feedback_rounds", 3)
    preview_path = state.get("preview_path")
    output_docx_path = state.get("output_docx_path")

    # 构建摘要（幂等，仅从 state 读取）
    summary_md = _build_summary_markdown(spec)
    spec_summary = _build_spec_summary_dict(spec)

    # CLI 非交互模式：跳过中断
    interactive = config.get("configurable", {}).get("interactive", True)
    if not interactive:
        logger.info("CLI 模式：跳过中断，自动确认交付")
        return {
            "messages": [AIMessage(content=summary_md)],
            "next_action": "confirm",
        }

    # Chainlit 交互模式：中断等待用户反馈
    logger.info(f"Chainlit 模式：中断等待用户确认（第 {feedback_round + 1} 轮）")
    interrupt_data = {
        "type": "awaiting_confirmation",
        "summary_markdown": summary_md,
        "spec_summary": spec_summary,
        "preview_filename": Path(preview_path).name if preview_path else "",
        "output_docx_path": output_docx_path,
        "feedback_round": feedback_round,
        "max_feedback_rounds": max_rounds,
    }

    user_response = interrupt(interrupt_data)

    # 处理用户响应
    if isinstance(user_response, dict) and user_response.get("action") == "modify":
        feedback_text = user_response.get("feedback_text", "")
        logger.info(f"用户选择修改: {feedback_text[:50]}...")
        return {
            "messages": [AIMessage(content=summary_md)],
            "next_action": "modify",
            "user_feedback_text": feedback_text,
        }
    elif user_response == "confirm":
        logger.info("用户确认，交付最终文件")
        return {
            "messages": [AIMessage(content=summary_md)],
            "next_action": "confirm",
        }
    else:
        logger.info("用户取消生成")
        return {
            "messages": [AIMessage(content="已取消模板生成")],
            "next_action": "cancel",
        }


def _build_summary_markdown(spec) -> str:
    if spec is None:
        return "_无模板规格_"

    lines = ["## 模板生成完毕，请确认以下排版配置：\n"]
    gs = spec.global_style
    indent_info = ""
    if gs.paragraph_format.first_line_indent_cm > 0:
        indent_info = f"，首行缩进 {gs.paragraph_format.first_line_indent_cm:.2f}cm"

    lines.append(
        f"- **正文**：{gs.font.name_east_asian} {gs.font.size_pt}pt，"
        f"{gs.paragraph_format.line_spacing}倍行距{indent_info}"
    )
    for h in spec.heading_styles:
        lines.append(
            f"- **{h.display_name or h.style_id}**："
            f"{h.font.name_east_asian} {h.font.size_pt}pt"
        )
    if spec.caption_style:
        lines.append(
            f"- **题注**：{spec.caption_style.font.name_east_asian} "
            f"{spec.caption_style.font.size_pt}pt"
        )
    if spec.reference_style:
        lines.append("- **参考文献**：悬挂缩进已配置")
    if spec.table_style and spec.table_style.enabled:
        lines.append("- **三线表**：已配置")
    if spec.header_footer:
        lines.append("- **页眉页脚**：已配置")

    return "\n".join(lines)


def _build_spec_summary_dict(spec) -> dict:
    if spec is None:
        return {}
    return {
        "global_style": {
            "font": spec.global_style.font.name_east_asian,
            "size_pt": spec.global_style.font.size_pt,
            "line_spacing": spec.global_style.paragraph_format.line_spacing,
        },
        "headings": [
            {
                "level": i + 1,
                "display_name": h.display_name or h.style_id,
                "font": h.font.name_east_asian,
                "size_pt": h.font.size_pt,
            }
            for i, h in enumerate(spec.heading_styles)
        ],
        "has_caption": spec.caption_style is not None,
        "has_reference": spec.reference_style is not None,
        "has_table_style": spec.table_style is not None and spec.table_style.enabled,
        "has_header_footer": spec.header_footer is not None,
    }
