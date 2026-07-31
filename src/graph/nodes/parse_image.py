"""图片多模态解析节点 — Claude Vision 分析截图排版特征。"""

import logging
from typing import Any, Dict
from langchain_core.runnables import RunnableConfig
from src.graph.state import AgentState

logger = logging.getLogger(__name__)

# 注意：此节点为占位实现，完整多模态功能在 Phase 5-6 实现


def parse_image_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """使用 Vision 模型分析图片中的排版特征。"""
    return {
        "error_message": "图片解析功能暂未实现，请使用文字描述或上传 Word/PDF 文件",
        "retry_count": state.get("retry_count", 0) + 1,
    }
