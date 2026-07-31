"""模板预览填充单元测试。"""

import os
import tempfile
import pytest
from docx import Document

from src.schemas import (
    DocumentTemplateSpec,
    StyleDefinition,
    FontConfig,
    ParagraphFormatConfig,
    TableStyleConfig,
    HeaderFooterConfig,
)
from src.engine.docx_builder import build_document
from src.engine.preview_filler import fill_preview_sample


@pytest.fixture
def temp_output_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_docx_path(temp_output_dir, default_style):
    """先生成一个基础模板，再填充预览。"""
    spec = DocumentTemplateSpec(
        source_description="preview_test",
        global_style=default_style,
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
        caption_style=StyleDefinition(style_id="Caption"),
        reference_style=StyleDefinition(
            style_id="Reference",
            paragraph_format=ParagraphFormatConfig(hanging_indent_cm=0.74),
        ),
        table_style=TableStyleConfig(enabled=True),
        header_footer=HeaderFooterConfig(
            header_enabled=True,
            footer_enabled=True,
            show_page_number=True,
        ),
    )
    return build_document(spec, output_dir=temp_output_dir)


class TestPreviewFiller:
    def test_preview_creates_file(self, sample_docx_path, temp_output_dir):
        preview_path = fill_preview_sample(sample_docx_path, output_dir=temp_output_dir)
        assert os.path.exists(preview_path)
        assert "preview_" in os.path.basename(preview_path)

    def test_preview_fills_heading_content(self, sample_docx_path, temp_output_dir):
        preview_path = fill_preview_sample(sample_docx_path, output_dir=temp_output_dir)
        doc = Document(preview_path)

        found_h1 = False
        for para in doc.paragraphs:
            if para.style and "Heading 1" in para.style.name and "绪论" in para.text:
                found_h1 = True
                break
        assert found_h1, "预览文档应包含一级标题演示内容"

    def test_preview_has_table(self, sample_docx_path, temp_output_dir):
        preview_path = fill_preview_sample(sample_docx_path, output_dir=temp_output_dir)
        doc = Document(preview_path)

        assert len(doc.tables) > 0, "预览文档应包含三线表示例"

    def test_nonexistent_file_raises(self, temp_output_dir):
        with pytest.raises(FileNotFoundError):
            fill_preview_sample("nonexistent.docx", output_dir=temp_output_dir)
