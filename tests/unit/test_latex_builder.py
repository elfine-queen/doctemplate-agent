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
        assert "\\usepackage{setspace}" in content
        assert "\\setstretch{1.5}" in content

    def test_chinese_font_size_zihao(self, temp_output_dir):
        """标准中文字号应映射为 ctex \\zihao 命令。"""
        spec = DocumentTemplateSpec(
            source_description="test_zihao",
            global_style=StyleDefinition(
                style_id="Normal",
                font=FontConfig(size_pt=12.0),  # 小四
            ),
            heading_styles=[
                StyleDefinition(
                    style_id="Heading1",
                    font=FontConfig(size_pt=16.0, bold=True),  # 三号
                ),
            ],
        )
        path = build_latex_template(spec, output_dir=temp_output_dir)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        assert "\\zihao{3}" in content   # 三号
        assert "\\zihao{-4}" in content  # 小四

    def test_first_line_indent(self, temp_output_dir):
        spec = DocumentTemplateSpec(
            source_description="test_indent",
            global_style=StyleDefinition(
                style_id="Normal",
                paragraph_format=ParagraphFormatConfig(first_line_indent_cm=0.74),
            ),
        )
        path = build_latex_template(spec, output_dir=temp_output_dir)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        assert "\\usepackage{indentfirst}" in content
        assert "\\parindent}{0.74cm}" in content.replace("  ", " ") or "\\parindent}{0.74cm}" in content

    def test_three_line_table(self, temp_output_dir):
        from src.schemas import TableStyleConfig
        spec = DocumentTemplateSpec(
            source_description="test_table",
            global_style=StyleDefinition(style_id="Normal"),
            table_style=TableStyleConfig(enabled=True),
        )
        path = build_latex_template(spec, output_dir=temp_output_dir)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        assert "\\usepackage{booktabs}" in content
        assert "\\toprule" in content
        assert "\\midrule" in content
        assert "\\bottomrule" in content
        assert "\\heavyrulewidth}{1.5pt}" in content
        assert "\\lightrulewidth}{0.75pt}" in content

    def test_header_footer(self, temp_output_dir):
        from src.schemas import HeaderFooterConfig
        spec = DocumentTemplateSpec(
            source_description="test_hf",
            global_style=StyleDefinition(style_id="Normal"),
            header_footer=HeaderFooterConfig(
                header_enabled=True,
                header_text="学位论文",
                show_page_number=True,
                show_header_line=True,
            ),
        )
        path = build_latex_template(spec, output_dir=temp_output_dir)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        assert "\\usepackage{fancyhdr}" in content
        assert "\\fancyhead[C]{学位论文}" in content
        assert "\\headrulewidth}{0.75pt}" in content
