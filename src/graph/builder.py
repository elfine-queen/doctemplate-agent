"""LangGraph 状态图组装 — 连接所有节点与边，构建完整的 Agent 执行图。

图结构（8 节点，每条边有真实职责）：

    START → classify_input → parse_nl / parse_pdf / parse_docx_heuristic / parse_image
                                 │  (产出 raw_spec_dict，LLM 节点附 RAG 检索)
                                 ▼
                          validate_spec ──校验失败──→ 回到对应解析节点（带错误重试，≤3次）
                                 │ 校验通过
                                 ▼
                          generate_docx → generate_preview → present_to_user (interrupt)
                                 │                                    │
              generate_latex ←── confirm                    modify → feedback_loop ─→ validate_spec
                 │                                             cancel → END
                END
"""

import logging
from typing import Optional
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from src.graph.state import AgentState
from src.graph.edges import route_by_input_mode, route_after_validation, route_after_present
from src.graph.nodes.classify_input import classify_input_node
from src.graph.nodes.parse_nl import parse_nl_node
from src.graph.nodes.parse_pdf import parse_pdf_node
from src.graph.nodes.parse_docx_heuristic import parse_docx_heuristic_node
from src.graph.nodes.parse_image import parse_image_node
from src.graph.nodes.validate_spec import validate_spec_node
from src.graph.nodes.generate_docx import generate_docx_node
from src.graph.nodes.generate_latex import generate_latex_node
from src.graph.nodes.generate_preview import generate_preview_node
from src.graph.nodes.present_to_user import present_to_user_node
from src.graph.nodes.feedback_loop import feedback_loop_node

logger = logging.getLogger(__name__)

_PARSE_NODES = {
    "text": "parse_nl",
    "pdf": "parse_pdf",
    "docx": "parse_docx_heuristic",
    "image": "parse_image",
}


def build_graph(checkpointer: Optional[MemorySaver] = None):
    """
    构建并编译完整的 LangGraph 状态图。

    Args:
        checkpointer: 可选的检查点存储。默认使用 MemorySaver。

    Returns:
        编译后的 CompiledStateGraph 实例
    """
    if checkpointer is None:
        checkpointer = MemorySaver()

    builder = StateGraph(AgentState)

    # ── 添加所有节点 ──
    builder.add_node("classify_input", classify_input_node)
    builder.add_node("parse_nl", parse_nl_node)
    builder.add_node("parse_pdf", parse_pdf_node)
    builder.add_node("parse_docx_heuristic", parse_docx_heuristic_node)
    builder.add_node("parse_image", parse_image_node)
    builder.add_node("validate_spec", validate_spec_node)
    builder.add_node("generate_docx", generate_docx_node)
    builder.add_node("generate_latex", generate_latex_node)
    builder.add_node("generate_preview", generate_preview_node)
    builder.add_node("present_to_user", present_to_user_node)
    builder.add_node("feedback_loop", feedback_loop_node)

    # ── 连线 ──
    # 入口 → 分类 → 各解析节点（preset 模式跳过解析直达校验）
    builder.add_edge(START, "classify_input")
    builder.add_conditional_edges(
        "classify_input",
        route_by_input_mode,
        {**_PARSE_NODES, "preset": "validate_spec"},
    )

    # 解析 → 校验（所有解析节点汇聚到同一校验节点）
    for node in _PARSE_NODES.values():
        builder.add_edge(node, "validate_spec")

    # 校验分支：通过 → 生成；失败 → 回解析节点重试；超限 → 终止
    builder.add_conditional_edges(
        "validate_spec",
        route_after_validation,
        {
            "generate": "generate_docx",
            **{mode: node for mode, node in _PARSE_NODES.items()},
            "error_end": END,
        },
    )

    # 生成 → 预览 → 展示
    builder.add_edge("generate_docx", "generate_preview")
    builder.add_edge("generate_preview", "present_to_user")

    # 展示 → 用户选择分支
    builder.add_conditional_edges(
        "present_to_user",
        route_after_present,
        {
            "deliver": "generate_latex",
            "feedback_loop": "feedback_loop",
            "cancel_end": END,
        },
    )

    # 反馈循环 → 校验（应用修改后重新生成）
    builder.add_edge("feedback_loop", "validate_spec")

    # 最终输出
    builder.add_edge("generate_latex", END)

    logger.info("LangGraph 状态图已编译")
    return builder.compile(checkpointer=checkpointer)
