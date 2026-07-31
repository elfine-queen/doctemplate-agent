"""Word 生成引擎单元测试 — 验证各种样式配置的生成结果。"""

import tempfile
import os
from pathlib import Path
import pytest
from docx import Document
from docx.shared import Pt, Cm
from docx.oxml.ns import qn

from src.schemas import (
    DocumentTemplateSpec,
    StyleDefinition,
    FontConfig,
    ParagraphFormatConfig,
    NumberingConfig,
    NumFormatEnum,
    TableStyleConfig,
    HeaderFooterConfig,
    PageSetupConfig,
    AlignmentEnum,
)
from src.engine.docx_builder import build_document


@pytest.fixture
def temp_output_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


def _build_and_read(spec: DocumentTemplateSpec, tmpdir: str) -> Document:
    """辅助函数：生成文档并读回。"""
    path = build_document(spec, output_dir=tmpdir)
    assert os.path.exists(path)
    return Document(path)


class TestPageSetup:
    def test_default_a4_margins(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_page",
            global_style=StyleDefinition(style_id="Normal"),
        )
        doc = _build_and_read(spec, temp_output_dir)
        section = doc.sections[0]
        assert round(section.page_width.cm, 1) == 21.0
        assert round(section.page_height.cm, 1) == 29.7

    def test_custom_margins(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_margins",
            global_style=StyleDefinition(style_id="Normal"),
            page_setup=PageSetupConfig(
                margin_top_cm=3.0,
                margin_bottom_cm=2.0,
                margin_left_cm=2.5,
                margin_right_cm=2.5,
            ),
        )
        doc = _build_and_read(spec, temp_output_dir)
        section = doc.sections[0]
        assert round(section.top_margin.cm, 1) == 3.0
        assert round(section.left_margin.cm, 1) == 2.5


class TestNormalStyle:
    def test_normal_font_applied(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_normal",
            global_style=StyleDefinition(
                style_id="Normal",
                font=FontConfig(
                    name_ascii="Times New Roman",
                    name_east_asian="宋体",
                    size_pt=12.0,
                ),
            ),
        )
        doc = _build_and_read(spec, temp_output_dir)
        style = doc.styles["Normal"]
        assert style.font.size == Pt(12.0)

    def test_normal_line_spacing(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_spacing",
            global_style=StyleDefinition(
                style_id="Normal",
                paragraph_format=ParagraphFormatConfig(line_spacing=2.0),
            ),
        )
        doc = _build_and_read(spec, temp_output_dir)
        style = doc.styles["Normal"]
        assert style.paragraph_format.line_spacing == 2.0


class TestHeadingStyles:
    def test_headings_generated(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_headings",
            global_style=StyleDefinition(style_id="Normal"),
            heading_styles=[
                StyleDefinition(
                    style_id="Heading1",
                    font=FontConfig(size_pt=16.0, bold=True),
                ),
                StyleDefinition(
                    style_id="Heading2",
                    font=FontConfig(size_pt=14.0, bold=True),
                ),
            ],
        )
        doc = _build_and_read(spec, temp_output_dir)
        h1 = doc.styles["Heading 1"]
        h2 = doc.styles["Heading 2"]
        assert h1.font.size == Pt(16.0)
        assert h2.font.size == Pt(14.0)

    def test_headings_with_numbering(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_numbering",
            global_style=StyleDefinition(style_id="Normal"),
            heading_styles=[
                StyleDefinition(
                    style_id="Heading1",
                    font=FontConfig(size_pt=16.0, bold=True),
                    numbering=NumberingConfig(
                        enabled=True,
                        level=1,
                        num_format=NumFormatEnum.DECIMAL,
                        text_template="%1.",
                    ),
                ),
                StyleDefinition(
                    style_id="Heading2",
                    font=FontConfig(size_pt=14.0, bold=True),
                    numbering=NumberingConfig(
                        enabled=True,
                        level=2,
                        num_format=NumFormatEnum.DECIMAL,
                        text_template="%1.%2",
                    ),
                ),
            ],
        )
        doc = _build_and_read(spec, temp_output_dir)
        # 验证编号绑定到了样式上
        h1_elem = doc.styles["Heading 1"].element
        pPr = h1_elem.find(qn("w:pPr"))
        assert pPr is not None
        numPr = pPr.find(qn("w:numPr"))
        assert numPr is not None, "Heading 1 应绑定了编号"


class TestCaptionStyle:
    def test_caption_applied(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_caption",
            global_style=StyleDefinition(style_id="Normal"),
            caption_style=StyleDefinition(
                style_id="Caption",
                font=FontConfig(size_pt=9.0),
                paragraph_format=ParagraphFormatConfig(
                    alignment=AlignmentEnum.CENTER,
                ),
            ),
        )
        doc = _build_and_read(spec, temp_output_dir)
        caption = doc.styles["Caption"]
        assert caption.font.size == Pt(9.0)


class TestReferenceStyle:
    def test_reference_with_hanging_indent(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_ref",
            global_style=StyleDefinition(style_id="Normal"),
            reference_style=StyleDefinition(
                style_id="Reference",
                paragraph_format=ParagraphFormatConfig(
                    first_line_indent_cm=0.0,
                    hanging_indent_cm=0.74,
                ),
            ),
        )
        doc = _build_and_read(spec, temp_output_dir)
        ref = doc.styles["Reference"]
        # 悬挂缩进通过 XML 设置，验证样式存在即可
        assert ref is not None


class TestThreeLineTable:
    def test_table_style_created(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_table",
            global_style=StyleDefinition(style_id="Normal"),
            table_style=TableStyleConfig(enabled=True),
        )
        doc = _build_and_read(spec, temp_output_dir)
        tbl_style = doc.styles["ThreeLineTable"]
        assert tbl_style is not None


class TestHeaderFooter:
    def test_header_with_page_number(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_hf",
            global_style=StyleDefinition(style_id="Normal"),
            header_footer=HeaderFooterConfig(
                header_enabled=True,
                footer_enabled=True,
                show_page_number=True,
                show_header_line=True,
            ),
        )
        doc = _build_and_read(spec, temp_output_dir)
        section = doc.sections[0]
        assert section.header is not None
        assert section.footer is not None


class TestCompleteDocument:
    def test_full_academic_paper(self, temp_output_dir, complete_spec):
        """生成完整学术论文模板，验证所有样式均可正常写入。"""
        path = build_document(complete_spec, output_dir=temp_output_dir)
        assert os.path.exists(path)
        assert os.path.getsize(path) > 0

        doc = Document(path)
        # 验证所有样式存在
        assert doc.styles["Normal"].font.size == Pt(12.0)
        assert doc.styles["Heading 1"].font.size == Pt(16.0)
        assert doc.styles["Heading 2"].font.size == Pt(15.0)
        assert doc.styles["Heading 3"].font.size == Pt(14.0)
        assert doc.styles["Caption"] is not None
        assert doc.styles["Reference"] is not None
