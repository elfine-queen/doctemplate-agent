"""用户反馈与修改请求模型。"""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class StyleModification(BaseModel):
    """单一样式的修改指令，由 LLM 从用户自然语言反馈中解析。"""

    target_style_id: str = Field(
        description="要修改的样式 ID，如 'Normal', 'Heading1'",
    )
    property_path: str = Field(
        description="属性路径，如 'font.size_pt', 'paragraph_format.line_spacing'",
    )
    new_value: str = Field(
        description="新的属性值（字符串形式，由执行层按类型解析）",
    )
    reason: Optional[str] = Field(
        default=None,
        description="修改理由，用于向用户确认时展示",
    )


class UserFeedbackRequest(BaseModel):
    """用户反馈的修改请求 — 多轮对话精调的数据载体。"""

    feedback_text: str = Field(
        description="用户原始反馈文本",
    )
    modifications: List[StyleModification] = Field(
        default_factory=list,
        description="LLM 解析后的结构化修改列表",
    )
    desired_output_format: Literal["docx", "latex", "both"] = "docx"
    confirm_generation: bool = Field(
        default=False,
        description="用户是否确认生成最终文件",
    )
