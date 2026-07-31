"""样式组合模型：单一样式定义、表格样式、页眉页脚配置。"""

from typing import Optional
from pydantic import BaseModel, Field, model_validator
from .style_primitives import (
    FontConfig,
    ParagraphFormatConfig,
    NumberingConfig,
    StyleTypeEnum,
    PageNumberPosition,
    AlignmentEnum,
)


class StyleDefinition(BaseModel):
    """单一样式定义，对应 Word 内置样式体系中的一条样式。"""

    style_id: str = Field(
        description="内置样式 ID，如 'Normal', 'Heading1', 'Heading2', 'Caption'",
    )
    display_name: str = Field(
        default="",
        description="显示名称，如 '正文', '一级标题', '题注'",
    )
    style_type: StyleTypeEnum = StyleTypeEnum.PARAGRAPH
    font: FontConfig = Field(default_factory=FontConfig)
    paragraph_format: ParagraphFormatConfig = Field(default_factory=ParagraphFormatConfig)
    numbering: Optional[NumberingConfig] = None
    based_on_style: Optional[str] = Field(
        default=None,
        description="继承的基础样式 ID",
    )
    next_paragraph_style: Optional[str] = Field(
        default=None,
        description="后续段落自动应用的样式 ID",
    )

    @model_validator(mode="after")
    def validate_heading_numbering(self):
        """标题样式若启用编号，其 level 必须与标题级别匹配。"""
        if self.style_id.startswith("Heading") and self.numbering and self.numbering.enabled:
            try:
                heading_level = int(self.style_id.replace("Heading", ""))
            except ValueError:
                return self
            if self.numbering.level != heading_level:
                raise ValueError(
                    f"{self.style_id} 编号级别应为 {heading_level}，"
                    f"当前为 {self.numbering.level}"
                )
        return self


class TableStyleConfig(BaseModel):
    """三线表样式配置 — 仅保留顶线、底线和栏目线，无竖线。"""

    enabled: bool = False
    top_line_weight_pt: float = Field(
        default=1.5, ge=0.25, le=6.0,
        description="顶线粗细（磅），标准三线表 = 1.5pt",
    )
    bottom_line_weight_pt: float = Field(
        default=1.5, ge=0.25, le=6.0,
        description="底线粗细（磅）",
    )
    header_line_weight_pt: float = Field(
        default=0.75, ge=0.25, le=6.0,
        description="栏目线粗细（磅），标准三线表 = 0.75pt",
    )
    no_vertical_borders: bool = True
    no_interior_horizontal: bool = True
    header_row_bold: bool = True


class HeaderFooterConfig(BaseModel):
    """页眉页脚配置。"""

    header_enabled: bool = False
    footer_enabled: bool = False
    different_first_page: bool = False
    different_odd_even: bool = False
    header_text: Optional[str] = Field(
        default=None,
        description="页眉文本，支持 {{PAGE}} 占位符",
    )
    footer_text: Optional[str] = Field(
        default=None,
        description="页脚文本",
    )
    show_page_number: bool = True
    page_number_position: PageNumberPosition = PageNumberPosition.CENTER
    page_number_start: int = 1
    show_header_line: bool = Field(
        default=False,
        description="页眉下方横线，学术论文常用",
    )
    header_line_weight_pt: float = Field(
        default=0.75, ge=0.25, le=6.0,
    )
