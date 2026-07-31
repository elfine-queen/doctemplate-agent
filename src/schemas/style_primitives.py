"""排版原子级模型：字体、段落、编号配置。"""

from enum import Enum
from typing import Optional, Literal
from pydantic import BaseModel, Field


class AlignmentEnum(str, Enum):
    LEFT = "LEFT"
    CENTER = "CENTER"
    RIGHT = "RIGHT"
    JUSTIFY = "JUSTIFY"
    DISTRIBUTE = "DISTRIBUTE"


class StyleTypeEnum(str, Enum):
    PARAGRAPH = "PARAGRAPH"
    CHARACTER = "CHARACTER"
    TABLE = "TABLE"


class PageNumberPosition(str, Enum):
    CENTER = "CENTER"
    LEFT = "LEFT"
    RIGHT = "RIGHT"


class NumFormatEnum(str, Enum):
    DECIMAL = "decimal"
    UPPER_ROMAN = "upperRoman"
    LOWER_ROMAN = "lowerRoman"
    CHINESE_COUNTING = "chineseCounting"
    CHINESE_LEGAL_SIMPLIFIED = "chineseLegalSimplified"
    BULLET = "bullet"


class FontConfig(BaseModel):
    """字体配置。西文和中文字体分别设置，适配 Word 的字体回退机制。"""

    name_ascii: str = Field(
        default="Times New Roman",
        description="西文字体名",
    )
    name_east_asian: str = Field(
        default="宋体",
        description="中文字体名",
    )
    size_pt: float = Field(
        default=12.0,
        ge=1.0,
        le=72.0,
        description="字号（磅），小四=12pt, 三号=16pt",
    )
    bold: bool = False
    italic: bool = False
    underline: bool = False
    color_hex: Optional[str] = Field(
        default=None,
        pattern=r"^#[0-9a-fA-F]{6}$",
        description="字体颜色，十六进制 RGB",
    )


class ParagraphFormatConfig(BaseModel):
    """段落格式配置。"""

    alignment: AlignmentEnum = AlignmentEnum.JUSTIFY
    line_spacing: float = Field(
        default=1.5,
        ge=1.0,
        le=5.0,
        description="行距倍数",
    )
    line_spacing_rule: Literal["MULTIPLE", "EXACTLY", "AT_LEAST"] = "MULTIPLE"
    space_before_pt: float = Field(default=0.0, ge=0.0, description="段前间距（磅）")
    space_after_pt: float = Field(default=0.0, ge=0.0, description="段后间距（磅）")
    first_line_indent_cm: float = Field(
        default=0.0,
        ge=0.0,
        description="首行缩进（厘米），正文常用 0.74cm（约2字符），标题为0",
    )
    hanging_indent_cm: float = Field(
        default=0.0,
        ge=0.0,
        description="悬挂缩进（厘米），参考文献常用 0.74cm",
    )


class NumberingConfig(BaseModel):
    """多级列表/编号配置。"""

    enabled: bool = False
    level: int = Field(default=1, ge=1, le=9, description="列表级别 (1-9)")
    num_format: NumFormatEnum = NumFormatEnum.DECIMAL
    text_template: str = Field(
        default="%1.",
        description="编号文本模板，如 '%1.' → '1.'，'第%1章' → '第1章'",
    )
    start_at: int = Field(default=1, ge=1)
