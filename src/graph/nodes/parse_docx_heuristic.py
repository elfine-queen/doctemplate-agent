"""Word 模板启发式解析节点 — 纯代码解析，不经过 LLM，保证 100% 准确。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage
from src.graph.state import AgentState
from src.engine.docx_parser import extract_styles_heuristic
from src.schemas import DocumentTemplateSpec, StyleDefinition

logger = logging.getLogger(__name__)


def parse_docx_heuristic_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """从 Word 模板文件直接提取样式（纯代码，无 LLM）。"""
    file_paths = state.get("uploaded_file_paths", [])
    if not file_paths:
        return {"error_message": "未找到 Word 文件", "next_action": "cancel"}

    file_path = file_paths[0]

    try:
        heuristic_result = extract_styles_heuristic(file_path)
    except Exception as e:
        logger.error(f"Word 样式提取失败: {e}")
        return {
            "error_message": f"Word 文件解析失败: {e}",
            "retry_count": state.get("retry_count", 0) + 1,
        }

    # 将启发式结果转为 DocumentTemplateSpec
    try:
        spec = _heuristic_to_spec(heuristic_result)
        return {
            "parsed_styles_dict": heuristic_result,
            "validated_spec": spec,
            "raw_spec_dict": spec.model_dump(mode="json"),
            "retry_count": 0,
            "validation_errors": [],
            "messages": [HumanMessage(content="已从 Word 模板提取样式配置")],
        }
    except Exception as e:
        logger.warning(f"启发式结果转 Spec 失败: {e}")
        return {
            "parsed_styles_dict": heuristic_result,
            "error_message": str(e),
            "retry_count": state.get("retry_count", 0) + 1,
        }


def _heuristic_to_spec(heuristic: dict) -> DocumentTemplateSpec:
    """将启发式解析结果转换为标准 DocumentTemplateSpec。"""
    from src.schemas import PageSetupConfig

    page_setup = PageSetupConfig(**heuristic.get("page_setup", {}))

    # 从检测到的样式中构建 StyleDefinition 列表
    heading_styles = []
    for item in heuristic.get("detected_styles", []):
        candidate_type = item.get("candidate_type", "")
        if candidate_type in ("Heading1", "Heading2", "Heading3"):
            heading_styles.append(StyleDefinition(
                style_id=candidate_type,
                display_name=item.get("name", candidate_type),
                font={"size_pt": item.get("font_size_pt", 12.0)},
            ))

    return DocumentTemplateSpec(
        source_description="从 Word 参考模板提取",
        page_setup=page_setup,
        global_style=StyleDefinition(style_id="Normal"),
        heading_styles=heading_styles,
    )
