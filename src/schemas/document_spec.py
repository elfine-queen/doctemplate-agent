"""顶级文档契约 — LLM 与执行引擎之间的唯一数据接口。"""

from typing import List, Optional, Literal, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field
from .style_definitions import (
    StyleDefinition,
    TableStyleConfig,
    HeaderFooterConfig,
)
from .style_primitives import FontConfig, ParagraphFormatConfig, AlignmentEnum


class PageSetupConfig(BaseModel):
    """页面设置。"""

    page_width_cm: float = Field(default=21.0, ge=10.0, le=50.0, description="A4=21cm")
    page_height_cm: float = Field(default=29.7, ge=10.0, le=50.0, description="A4=29.7cm")
    margin_top_cm: float = Field(default=2.54, ge=0.0, le=10.0)
    margin_bottom_cm: float = Field(default=2.54, ge=0.0, le=10.0)
    margin_left_cm: float = Field(default=3.18, ge=0.0, le=10.0)
    margin_right_cm: float = Field(default=3.18, ge=0.0, le=10.0)
    orientation: Literal["portrait", "landscape"] = "portrait"


class DocumentTemplateSpec(BaseModel):
    """
    文档模板完整规格书。

    这是全系统核心边界：
    - LLM 必须输出符合此 Schema 的 JSON
    - 执行引擎只消费此 Schema 的实例
    - 防幻觉：所有字段有严格范围约束和白名单校验
    """

    # 元数据
    spec_version: str = Field(default="1.0.0")
    generated_at: datetime = Field(default_factory=datetime.now)
    source_description: str = Field(
        default="",
        description="原始用户输入的摘要，用于追溯",
    )

    # 页面设置
    page_setup: PageSetupConfig = Field(default_factory=PageSetupConfig)

    # 核心样式
    global_style: StyleDefinition = Field(
        default_factory=lambda: StyleDefinition(
            style_id="Normal",
            display_name="正文",
            font=FontConfig(
                name_ascii="Times New Roman",
                name_east_asian="宋体",
                size_pt=12.0,  # 小四
            ),
            paragraph_format=ParagraphFormatConfig(
                alignment=AlignmentEnum.JUSTIFY,
                line_spacing=1.5,
                first_line_indent_cm=0.74,
            ),
        ),
        description="全局默认样式 (Normal)，所有未覆盖样式的基础",
    )
    heading_styles: List[StyleDefinition] = Field(
        default_factory=list,
        description="多级标题样式列表，按级别升序 (Heading1, Heading2, ...)",
    )

    # 可选专项样式
    caption_style: Optional[StyleDefinition] = Field(
        default=None,
        description="图/表题注样式",
    )
    reference_style: Optional[StyleDefinition] = Field(
        default=None,
        description="参考文献样式，含悬挂缩进",
    )
    table_style: Optional[TableStyleConfig] = Field(
        default=None,
        description="三线表配置",
    )

    # 页眉页脚
    header_footer: Optional[HeaderFooterConfig] = None

    # 扩展
    extra_styles: List[StyleDefinition] = Field(
        default_factory=list,
        description="用户自定义的额外样式",
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="保留字段：源文件哈希、用户 ID 等",
    )
