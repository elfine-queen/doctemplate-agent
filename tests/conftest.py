"""pytest fixtures — 为所有测试提供共享的测试数据。"""

import pytest
from src.schemas import (
    FontConfig,
    ParagraphFormatConfig,
    NumberingConfig,
    NumFormatEnum,
    StyleDefinition,
    TableStyleConfig,
    HeaderFooterConfig,
    PageSetupConfig,
    DocumentTemplateSpec,
    AlignmentEnum,
)


@pytest.fixture
def default_font() -> FontConfig:
    return FontConfig(
        name_ascii="Times New Roman",
        name_east_asian="宋体",
        size_pt=12.0,
    )


@pytest.fixture
def default_paragraph_format() -> ParagraphFormatConfig:
    return ParagraphFormatConfig(
        alignment=AlignmentEnum.JUSTIFY,
        line_spacing=1.5,
        first_line_indent_cm=0.74,
    )


@pytest.fixture
def default_style(default_font, default_paragraph_format) -> StyleDefinition:
    """Normal 样式 — 正文默认配置。"""
    return StyleDefinition(
        style_id="Normal",
        display_name="正文",
        font=default_font,
        paragraph_format=default_paragraph_format,
    )


@pytest.fixture
def heading1_style() -> StyleDefinition:
    """一级标题：黑体三号(16pt)，居中，段前段后间距。"""
    return StyleDefinition(
        style_id="Heading1",
        display_name="一级标题",
        font=FontConfig(
            name_ascii="Times New Roman",
            name_east_asian="黑体",
            size_pt=16.0,
            bold=True,
        ),
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.CENTER,
            line_spacing=1.5,
            first_line_indent_cm=0.0,
            space_before_pt=12.0,
            space_after_pt=6.0,
        ),
        numbering=NumberingConfig(
            enabled=True,
            level=1,
            num_format=NumFormatEnum.DECIMAL,
            text_template="%1.",
        ),
    )


@pytest.fixture
def heading2_style() -> StyleDefinition:
    """二级标题：黑体小三(15pt)。"""
    return StyleDefinition(
        style_id="Heading2",
        display_name="二级标题",
        font=FontConfig(
            name_ascii="Times New Roman",
            name_east_asian="黑体",
            size_pt=15.0,
            bold=True,
        ),
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.LEFT,
            line_spacing=1.5,
            first_line_indent_cm=0.0,
            space_before_pt=6.0,
            space_after_pt=3.0,
        ),
        numbering=NumberingConfig(
            enabled=True,
            level=2,
            num_format=NumFormatEnum.DECIMAL,
            text_template="%1.%2",
        ),
        based_on_style="Heading1",
    )


@pytest.fixture
def heading3_style() -> StyleDefinition:
    """三级标题：黑体四号(14pt)。"""
    return StyleDefinition(
        style_id="Heading3",
        display_name="三级标题",
        font=FontConfig(
            name_ascii="Times New Roman",
            name_east_asian="黑体",
            size_pt=14.0,
            bold=True,
        ),
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.LEFT,
            line_spacing=1.5,
            first_line_indent_cm=0.0,
            space_before_pt=3.0,
            space_after_pt=3.0,
        ),
        numbering=NumberingConfig(
            enabled=True,
            level=3,
            num_format=NumFormatEnum.DECIMAL,
            text_template="%1.%2.%3",
        ),
        based_on_style="Heading2",
    )


@pytest.fixture
def caption_style() -> StyleDefinition:
    """题注样式：居中，黑体小五(9pt)。"""
    return StyleDefinition(
        style_id="Caption",
        display_name="题注",
        font=FontConfig(
            name_ascii="Times New Roman",
            name_east_asian="黑体",
            size_pt=9.0,
        ),
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.CENTER,
            line_spacing=1.5,
            first_line_indent_cm=0.0,
        ),
    )


@pytest.fixture
def reference_style(default_font) -> StyleDefinition:
    """参考文献样式：悬挂缩进 0.74cm。"""
    return StyleDefinition(
        style_id="Reference",
        display_name="参考文献",
        font=default_font,
        paragraph_format=ParagraphFormatConfig(
            alignment=AlignmentEnum.JUSTIFY,
            line_spacing=1.5,
            first_line_indent_cm=0.0,
            hanging_indent_cm=0.74,
        ),
    )


@pytest.fixture
def table_style() -> TableStyleConfig:
    return TableStyleConfig(
        enabled=True,
        top_line_weight_pt=1.5,
        bottom_line_weight_pt=1.5,
        header_line_weight_pt=0.75,
    )


@pytest.fixture
def header_footer() -> HeaderFooterConfig:
    return HeaderFooterConfig(
        header_enabled=True,
        footer_enabled=True,
        show_page_number=True,
        show_header_line=True,
    )


@pytest.fixture
def page_setup() -> PageSetupConfig:
    return PageSetupConfig()


@pytest.fixture
def complete_spec(
    default_style,
    heading1_style,
    heading2_style,
    heading3_style,
    caption_style,
    reference_style,
    table_style,
    header_footer,
    page_setup,
) -> DocumentTemplateSpec:
    """一个完整的学术论文规格书，用于集成测试。"""
    return DocumentTemplateSpec(
        source_description="标准学术论文模板",
        page_setup=page_setup,
        global_style=default_style,
        heading_styles=[heading1_style, heading2_style, heading3_style],
        caption_style=caption_style,
        reference_style=reference_style,
        table_style=table_style,
        header_footer=header_footer,
    )
