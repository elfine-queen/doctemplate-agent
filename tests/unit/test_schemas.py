"""Pydantic Schema 校验单元测试 — 验证数据契约的边界行为。"""

import pytest
from pydantic import ValidationError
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


class TestFontConfig:
    def test_default_values(self):
        font = FontConfig()
        assert font.name_ascii == "Times New Roman"
        assert font.name_east_asian == "宋体"
        assert font.size_pt == 12.0
        assert font.bold is False

    def test_size_out_of_range_low(self):
        with pytest.raises(ValidationError):
            FontConfig(size_pt=0.5)

    def test_size_out_of_range_high(self):
        with pytest.raises(ValidationError):
            FontConfig(size_pt=100.0)

    def test_invalid_color_hex(self):
        with pytest.raises(ValidationError):
            FontConfig(color_hex="red")

    def test_valid_color_hex(self):
        font = FontConfig(color_hex="#FF0000")
        assert font.color_hex == "#FF0000"

    def test_custom_font(self):
        font = FontConfig(
            name_ascii="Arial",
            name_east_asian="黑体",
            size_pt=16.0,
            bold=True,
        )
        assert font.name_east_asian == "黑体"
        assert font.size_pt == 16.0
        assert font.bold is True


class TestParagraphFormatConfig:
    def test_default_values(self):
        fmt = ParagraphFormatConfig()
        assert fmt.alignment == AlignmentEnum.JUSTIFY
        assert fmt.line_spacing == 1.5
        assert fmt.first_line_indent_cm == 0.0

    def test_line_spacing_out_of_range(self):
        with pytest.raises(ValidationError):
            ParagraphFormatConfig(line_spacing=0.5)

    def test_negative_indent_not_allowed(self):
        with pytest.raises(ValidationError):
            ParagraphFormatConfig(first_line_indent_cm=-1.0)


class TestNumberingConfig:
    def test_default_disabled(self):
        num = NumberingConfig()
        assert num.enabled is False

    def test_level_out_of_range(self):
        with pytest.raises(ValidationError):
            NumberingConfig(enabled=True, level=10)

    def test_chinese_numbering(self):
        num = NumberingConfig(
            enabled=True,
            level=1,
            num_format=NumFormatEnum.CHINESE_COUNTING,
            text_template="第%1章",
        )
        assert num.num_format == NumFormatEnum.CHINESE_COUNTING


class TestStyleDefinition:
    def test_heading_numbering_level_mismatch(self):
        """标题编号 level 与标题级别不匹配时应拒绝。"""
        with pytest.raises(ValidationError):
            StyleDefinition(
                style_id="Heading1",
                display_name="一级标题",
                numbering=NumberingConfig(
                    enabled=True,
                    level=2,  # 错误：Heading1 必须是 level 1
                ),
            )

    def test_heading_numbering_level_match(self):
        """正确匹配时应通过校验。"""
        style = StyleDefinition(
            style_id="Heading2",
            display_name="二级标题",
            numbering=NumberingConfig(
                enabled=True,
                level=2,
            ),
        )
        assert style.numbering.level == 2

    def test_normal_style_needs_no_numbering(self):
        style = StyleDefinition(
            style_id="Normal",
            display_name="正文",
        )
        assert style.numbering is None


class TestTableStyleConfig:
    def test_default_disabled(self):
        cfg = TableStyleConfig()
        assert cfg.enabled is False

    def test_standard_three_line_table(self):
        cfg = TableStyleConfig(enabled=True)
        assert cfg.top_line_weight_pt == 1.5
        assert cfg.bottom_line_weight_pt == 1.5
        assert cfg.header_line_weight_pt == 0.75
        assert cfg.no_vertical_borders is True
        assert cfg.no_interior_horizontal is True


class TestHeaderFooterConfig:
    def test_default_disabled(self):
        cfg = HeaderFooterConfig()
        assert cfg.header_enabled is False
        assert cfg.footer_enabled is False

    def test_academic_paper_config(self):
        cfg = HeaderFooterConfig(
            header_enabled=True,
            footer_enabled=True,
            different_first_page=True,
            show_page_number=True,
            show_header_line=True,
        )
        assert cfg.different_first_page is True


class TestPageSetupConfig:
    def test_a4_default(self):
        ps = PageSetupConfig()
        assert ps.page_width_cm == 21.0
        assert ps.page_height_cm == 29.7
        assert ps.orientation == "portrait"

    def test_landscape(self):
        ps = PageSetupConfig(orientation="landscape")
        assert ps.orientation == "landscape"


class TestDocumentTemplateSpec:
    def test_minimal_spec(self):
        """最简规格书：仅有全局样式。"""
        spec = DocumentTemplateSpec(
            global_style=StyleDefinition(
                style_id="Normal",
                display_name="正文",
            ),
        )
        assert spec.spec_version == "1.0.0"
        assert spec.global_style.style_id == "Normal"
        assert spec.heading_styles == []

    def test_complete_spec(self, complete_spec):
        """完整规格书应通过校验。"""
        assert len(complete_spec.heading_styles) == 3
        assert complete_spec.caption_style is not None
        assert complete_spec.reference_style is not None
        assert complete_spec.table_style is not None
        assert complete_spec.header_footer is not None

    def test_spec_serialization(self, complete_spec):
        """验证规格书可以序列化为 dict 并反序列化回来。"""
        data = complete_spec.model_dump()
        restored = DocumentTemplateSpec(**data)
        assert restored.source_description == complete_spec.source_description

    def test_spec_json_schema(self):
        """验证可以生成 JSON Schema，供 LLM Prompt 使用。"""
        schema = DocumentTemplateSpec.model_json_schema()
        assert "properties" in schema
        assert "global_style" in schema["properties"]
