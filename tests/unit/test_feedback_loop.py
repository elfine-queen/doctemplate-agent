"""feedback_loop 修改应用逻辑的单元测试。

覆盖批次一修复的核心 bug：
- target_style_id 必须正确路由到对应样式容器
- 类型安全转换（bool、float、枚举）
- 非法目标/路径给出明确错误
"""

import pytest
from pydantic import ValidationError

from src.graph.nodes.feedback_loop import apply_modifications
from src.schemas import (
    AlignmentEnum,
    DocumentTemplateSpec,
    StyleDefinition,
    StyleModification,
)


def _spec_with_headings() -> DocumentTemplateSpec:
    return DocumentTemplateSpec(
        source_description="测试",
        global_style=StyleDefinition(style_id="Normal", display_name="正文"),
        heading_styles=[
            StyleDefinition(style_id="Heading1", display_name="一级标题"),
            StyleDefinition(style_id="Heading2", display_name="二级标题"),
        ],
    )


class TestTargetRouting:
    def test_modify_normal_font_size(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="Normal",
            property_path="font.size_pt",
            new_value="14",
        )]
        updated = apply_modifications(spec, mods)
        assert updated.global_style.font.size_pt == 14.0
        # 标题不受影响
        assert updated.heading_styles[0].font.size_pt == 12.0

    def test_modify_heading_by_english_id(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="Heading2",
            property_path="font.size_pt",
            new_value="16",
        )]
        updated = apply_modifications(spec, mods)
        assert updated.heading_styles[1].font.size_pt == 16.0
        assert updated.heading_styles[0].font.size_pt == 12.0

    def test_modify_heading_by_chinese_name(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="一级标题",
            property_path="font.name_east_asian",
            new_value="黑体",
        )]
        updated = apply_modifications(spec, mods)
        assert updated.heading_styles[0].font.name_east_asian == "黑体"

    def test_modify_heading_by_cn_level(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="二级标题",
            property_path="font.bold",
            new_value="true",
        )]
        updated = apply_modifications(spec, mods)
        assert updated.heading_styles[1].font.bold is True

    def test_unknown_target_raises(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="Bibliography",
            property_path="font.size_pt",
            new_value="10",
        )]
        with pytest.raises(ValueError, match="无法识别的修改目标"):
            apply_modifications(spec, mods)

    def test_missing_heading_raises(self):
        spec = _spec_with_headings()  # 只有 Heading1/2
        mods = [StyleModification(
            target_style_id="Heading3",
            property_path="font.size_pt",
            new_value="14",
        )]
        with pytest.raises(ValueError, match="不存在标题样式"):
            apply_modifications(spec, mods)

    def test_unconfigured_caption_raises(self):
        spec = _spec_with_headings()  # 无 caption_style
        mods = [StyleModification(
            target_style_id="Caption",
            property_path="font.size_pt",
            new_value="9",
        )]
        with pytest.raises(ValueError, match="未配置"):
            apply_modifications(spec, mods)


class TestTypeCoercion:
    def test_bool_false_not_truthy(self):
        """修复 bool("False") == True 的脏转换。"""
        spec = _spec_with_headings()
        spec.global_style.font.bold = True
        mods = [StyleModification(
            target_style_id="Normal",
            property_path="font.bold",
            new_value="false",
        )]
        updated = apply_modifications(spec, mods)
        assert updated.global_style.font.bold is False

    def test_float_from_string(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="Normal",
            property_path="paragraph_format.line_spacing",
            new_value="2.0",
        )]
        updated = apply_modifications(spec, mods)
        assert updated.global_style.paragraph_format.line_spacing == 2.0

    def test_enum_case_insensitive(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="Heading1",
            property_path="paragraph_format.alignment",
            new_value="center",
        )]
        updated = apply_modifications(spec, mods)
        assert updated.heading_styles[0].paragraph_format.alignment == AlignmentEnum.CENTER

    def test_out_of_range_rejected(self):
        """Pydantic 校验层拦截超范围值。"""
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="Normal",
            property_path="font.size_pt",
            new_value="500",  # 超过 72pt 上限
        )]
        with pytest.raises(ValidationError):
            apply_modifications(spec, mods)


class TestPathValidation:
    def test_invalid_path_raises(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="Normal",
            property_path="font.nonexistent_field",
            new_value="x",
        )]
        with pytest.raises(ValueError, match="不存在"):
            apply_modifications(spec, mods)

    def test_page_setup_modification(self):
        spec = _spec_with_headings()
        mods = [StyleModification(
            target_style_id="PageSetup",
            property_path="margin_top_cm",
            new_value="3.7",
        )]
        updated = apply_modifications(spec, mods)
        assert updated.page_setup.margin_top_cm == 3.7

    def test_multiple_modifications_atomic(self):
        spec = _spec_with_headings()
        mods = [
            StyleModification(target_style_id="Normal", property_path="font.size_pt", new_value="14"),
            StyleModification(target_style_id="Heading1", property_path="font.size_pt", new_value="16"),
            StyleModification(target_style_id="Normal", property_path="paragraph_format.line_spacing", new_value="2"),
        ]
        updated = apply_modifications(spec, mods)
        assert updated.global_style.font.size_pt == 14.0
        assert updated.heading_styles[0].font.size_pt == 16.0
        assert updated.global_style.paragraph_format.line_spacing == 2.0
