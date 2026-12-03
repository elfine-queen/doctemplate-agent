"""预设模板与样式库单元测试。"""

import pytest
from src.engine.presets import get_preset, list_presets
from src.graph.nodes.feedback_loop import describe_modifications
from src.schemas import DocumentTemplateSpec, StyleDefinition, StyleModification


class TestPresets:
    def test_three_presets_available(self):
        names = list_presets()
        assert set(names) == {"学位论文", "公文", "简历"}

    def test_preset_valid_spec(self):
        for name in list_presets():
            spec = get_preset(name)
            assert isinstance(spec, DocumentTemplateSpec)
            assert spec.global_style.font.size_pt > 0
            assert len(spec.heading_styles) >= 2

    def test_preset_returns_independent_copy(self):
        a = get_preset("学位论文")
        b = get_preset("学位论文")
        a.global_style.font.size_pt = 99.0
        assert b.global_style.font.size_pt != 99.0
        assert get_preset("学位论文").global_style.font.size_pt != 99.0

    def test_unknown_preset_raises(self):
        with pytest.raises(KeyError, match="未知预设"):
            get_preset("不存在的模板")


class TestModificationDiff:
    def test_diff_shows_old_and_new(self):
        spec = DocumentTemplateSpec(
            source_description="测试",
            global_style=StyleDefinition(style_id="Normal"),
        )
        mods = [StyleModification(
            target_style_id="Normal",
            property_path="font.size_pt",
            new_value="16",
            reason="用户要求",
        )]
        lines = describe_modifications(spec, mods)
        assert len(lines) == 1
        assert "12.0 → 16" in lines[0]  # 默认 12pt → 16
        assert "用户要求" in lines[0]

    def test_diff_fallback_on_unresolvable(self):
        spec = DocumentTemplateSpec(
            source_description="测试",
            global_style=StyleDefinition(style_id="Normal"),
        )
        mods = [StyleModification(
            target_style_id="不存在的目标",
            property_path="font.size_pt",
            new_value="16",
        )]
        lines = describe_modifications(spec, mods)
        assert len(lines) == 1
        assert "→ 16" in lines[0]  # 无旧值但不报错
