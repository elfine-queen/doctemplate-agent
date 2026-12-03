"""输入分类节点 — 判断用户输入模式（text/pdf/docx/image）。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from src.graph.state import AgentState

logger = logging.getLogger(__name__)


def classify_input_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """分类节点：判断输入类型。

    preset 模式：spec 已由预设/样式库直接提供，跳过解析直达校验。
    """
    if state.get("validated_spec") is not None:
        return {"input_mode": "preset"}

    # 如果有上传文件，根据扩展名判断
    file_paths = state.get("uploaded_file_paths", [])
    if file_paths:
        ext = file_paths[0].lower()
        if ext.endswith(".pdf"):
            return {"input_mode": "pdf"}
        elif ext.endswith((".docx", ".doc")):
            return {"input_mode": "docx"}
        elif ext.endswith((".png", ".jpg", ".jpeg", ".bmp", ".webp")):
            return {"input_mode": "image"}

    # 默认文本模式
    return {"input_mode": "text"}
