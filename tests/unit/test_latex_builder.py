"""LaTeX 模板生成单元测试。"""

import os
import tempfile
import pytest
from src.schemas import (
    DocumentTemplateSpec,
    StyleDefinition,
    FontConfig,
    ParagraphFormatConfig,
    AlignmentEnum,
)
from src.engine.latex_builder import build_latex_template


@pytest.fixture
def temp_output_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


class TestLatexBuilder:
    def test_minimal_tex_generated(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_latex",
            global_style=StyleDefinition(
                style_id="Normal",
                font=FontConfig(
                    name_ascii="Times New Roman",
                    name_east_asian="宋体",
                ),
            ),
        )
        path = build_latex_template(spec, output_dir=temp_output_dir)
        assert os.path.exists(path)
        assert path.endswith(".tex")

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "\\documentclass" in content
        assert "\\begin{document}" in content
        assert "\\end{document}" in content

    def test_with_headings(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_headings",
            global_style=StyleDefinition(style_id="Normal"),
            heading_styles=[
                StyleDefinition(
                    style_id="Heading1",
                    font=FontConfig(size_pt=16.0),
                    paragraph_format=ParagraphFormatConfig(alignment=AlignmentEnum.CENTER),
                ),
                StyleDefinition(
                    style_id="Heading2",
                    font=FontConfig(size_pt=14.0),
                ),
            ],
        )
        path = build_latex_template(spec, output_dir=temp_output_dir)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        assert "\\usepackage{titlesec}" in content
        assert "\\section" in content
        assert "\\subsection" in content

    def test_with_line_spacing(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_spacing",
            global_style=StyleDefinition(
                style_id="Normal",
                paragraph_format=ParagraphFormatConfig(line_spacing=1.5),
            ),
        )
        path = build_latex_template(spec, output_dir=temp_output_dir)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        assert "\\linespread{1.5}" in content
