"""内置预设模板 — 学位论文 / 党政机关公文 / 简历。

预设是完整的 DocumentTemplateSpec，用户可一键套用后再用自然语言微调。
"""

from typing import Dict, List

from src.schemas import (
    AlignmentEnum,
    DocumentTemplateSpec,
    FontConfig,
    HeaderFooterConfig,
    NumberingConfig,
    NumFormatEnum,
    PageSetupConfig,
    ParagraphFormatConfig,
    StyleDefinition,
    TableStyleConfig,
)

# ── 学位论文（通用学术规范）────────────────────────────────
_THESIS = DocumentTemplateSpec(
    source_description="学位论文预设模板",
    page_setup=PageSetupConfig(
        margin_top_cm=2.54, margin_bottom_cm=2.54,
        margin_left_cm=3.18, margin_right_cm=3.18,
    ),
    global_style=StyleDefinition(
        style_id="Normal", display_name="正文",
        font=FontConfig(name_ascii="Times New Roman", name_east_asian="宋体", size_pt=12.0),
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.JUSTIFY, line_spacing=1.5, first_line_indent_cm=0.74,
        ),
    ),
    heading_styles=[
        StyleDefinition(
            style_id="Heading1", display_name="一级标题",
            font=FontConfig(name_east_asian="黑体", size_pt=16.0, bold=True),
            paragraph_format=ParagraphFormatConfig(
                alignment=AlignmentEnum.CENTER, space_before_pt=12.0, space_after_pt=6.0,
            ),
            numbering=NumberingConfig(enabled=True, level=1, text_template="第%1章"),
        ),
        StyleDefinition(
            style_id="Heading2", display_name="二级标题",
            font=FontConfig(name_east_asian="黑体", size_pt=15.0, bold=True),
            paragraph_format=ParagraphFormatConfig(
                alignment=AlignmentEnum.LEFT, space_before_pt=6.0, space_after_pt=3.0,
            ),
            numbering=NumberingConfig(enabled=True, level=2, text_template="%1.%2"),
        ),
        StyleDefinition(
            style_id="Heading3", display_name="三级标题",
            font=FontConfig(name_east_asian="黑体", size_pt=14.0, bold=True),
            paragraph_format=ParagraphFormatConfig(
                alignment=AlignmentEnum.LEFT, space_before_pt=3.0, space_after_pt=3.0,
            ),
            numbering=NumberingConfig(enabled=True, level=3, text_template="%1.%2.%3"),
        ),
    ],
    caption_style=StyleDefinition(
        style_id="Caption", display_name="题注",
        font=FontConfig(name_east_asian="黑体", size_pt=9.0),
        paragraph_format=ParagraphFormatConfig(alignment=AlignmentEnum.CENTER),
    ),
    reference_style=StyleDefinition(
        style_id="Reference", display_name="参考文献",
        font=FontConfig(name_ascii="Times New Roman", name_east_asian="宋体", size_pt=10.5),
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.JUSTIFY, hanging_indent_cm=0.74,
        ),
    ),
    table_style=TableStyleConfig(enabled=True),
    header_footer=HeaderFooterConfig(
        header_enabled=True, show_page_number=True, show_header_line=True,
    ),
)

# ── 党政机关公文（GB/T 9704）───────────────────────────────
_OFFICIAL = DocumentTemplateSpec(
    source_description="党政机关公文预设模板",
    page_setup=PageSetupConfig(
        margin_top_cm=3.7, margin_bottom_cm=3.5,
        margin_left_cm=2.8, margin_right_cm=2.6,
    ),
    global_style=StyleDefinition(
        style_id="Normal", display_name="正文",
        font=FontConfig(name_ascii="Times New Roman", name_east_asian="仿宋", size_pt=16.0),
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.JUSTIFY, line_spacing=1.5, first_line_indent_cm=1.0,
        ),
    ),
    heading_styles=[
        StyleDefinition(
            style_id="Heading1", display_name="一级标题",
            font=FontConfig(name_east_asian="黑体", size_pt=16.0),
            paragraph_format=ParagraphFormatConfig(alignment=AlignmentEnum.LEFT),
            numbering=NumberingConfig(
                enabled=True, level=1,
                num_format=NumFormatEnum.CHINESE_COUNTING, text_template="%1、",
            ),
        ),
        StyleDefinition(
            style_id="Heading2", display_name="二级标题",
            font=FontConfig(name_east_asian="楷体", size_pt=16.0, bold=True),
            paragraph_format=ParagraphFormatConfig(alignment=AlignmentEnum.LEFT),
            numbering=NumberingConfig(enabled=True, level=2, text_template="（%1）"),
        ),
        StyleDefinition(
            style_id="Heading3", display_name="三级标题",
            font=FontConfig(name_east_asian="仿宋", size_pt=16.0, bold=True),
            paragraph_format=ParagraphFormatConfig(alignment=AlignmentEnum.LEFT),
            numbering=NumberingConfig(enabled=True, level=3, text_template="%1."),
        ),
    ],
    header_footer=HeaderFooterConfig(
        footer_enabled=True, show_page_number=True, show_header_line=False,
    ),
)

# ── 简历 ─────────────────────────────────────────────────
_RESUME = DocumentTemplateSpec(
    source_description="简历预设模板",
    page_setup=PageSetupConfig(
        margin_top_cm=2.0, margin_bottom_cm=2.0,
        margin_left_cm=2.2, margin_right_cm=2.2,
    ),
    global_style=StyleDefinition(
        style_id="Normal", display_name="正文",
        font=FontConfig(name_ascii="Calibri", name_east_asian="微软雅黑", size_pt=10.5),
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.LEFT, line_spacing=1.2,
        ),
    ),
    heading_styles=[
        StyleDefinition(
            style_id="Heading1", display_name="姓名标题",
            font=FontConfig(name_ascii="Calibri", name_east_asian="微软雅黑", size_pt=22.0, bold=True),
            paragraph_format=ParagraphFormatConfig(alignment=AlignmentEnum.CENTER, space_after_pt=6.0),
        ),
        StyleDefinition(
            style_id="Heading2", display_name="章节标题",
            font=FontConfig(name_ascii="Calibri", name_east_asian="微软雅黑", size_pt=14.0, bold=True),
            paragraph_format=ParagraphFormatConfig(
                alignment=AlignmentEnum.LEFT, space_before_pt=10.0, space_after_pt=4.0,
            ),
        ),
    ],
)

_PRESETS: Dict[str, DocumentTemplateSpec] = {
    "学位论文": _THESIS,
    "公文": _OFFICIAL,
    "简历": _RESUME,
}


def list_presets() -> List[str]:
    """返回所有预设名称。"""
    return list(_PRESETS.keys())


def get_preset(name: str) -> DocumentTemplateSpec:
    """按名称获取预设（返回深拷贝，调用方可安全修改）。"""
    if name not in _PRESETS:
        raise KeyError(f"未知预设「{name}」，可选：{list_presets()}")
    return _PRESETS[name].model_copy(deep=True)
