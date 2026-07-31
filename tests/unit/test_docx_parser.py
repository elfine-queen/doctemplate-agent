"""Word 启发式样式解析单元测试。"""

import pytest
from unittest.mock import patch, MagicMock
from src.engine.docx_parser import (
    extract_styles_heuristic,
    _heuristic_classify,
)


class TestHeuristicClassify:
    def test_known_style_heading1(self):
        result = _heuristic_classify(
            font_size_pt=16.0, bold=True, alignment="CENTER",
            style_name="heading 1", text="第一章",
        )
        assert result[0] == "Heading1"
        assert result[1] >= 0.9

    def test_unknown_style_heading1_candidate(self):
        result = _heuristic_classify(
            font_size_pt=18.0, bold=True, alignment="CENTER",
            style_name=None, text="绪论",
        )
        assert result[0] == "Heading1"
        assert result[1] >= 0.6

    def test_unknown_style_heading2_candidate(self):
        result = _heuristic_classify(
            font_size_pt=14.0, bold=True, alignment="LEFT",
            style_name=None, text="研究背景",
        )
        assert result[0] == "Heading2"
        assert result[1] >= 0.6

    def test_unknown_style_normal_candidate(self):
        result = _heuristic_classify(
            font_size_pt=12.0, bold=False, alignment="JUSTIFY",
            style_name=None, text="正文内容",
        )
        assert result[0] == "Normal"
        assert result[1] >= 0.4

    def test_unknown_style_low_confidence(self):
        result = _heuristic_classify(
            font_size_pt=None, bold=None, alignment=None,
            style_name=None, text="",
        )
        assert result[1] <= 0.3

    def test_caption_style_known(self):
        result = _heuristic_classify(
            font_size_pt=9.0, bold=False, alignment="CENTER (3)",
            style_name="Caption", text="图 1-1",
        )
        assert result[0] == "Caption"

    def test_caption_style_heuristic(self):
        result = _heuristic_classify(
            font_size_pt=9.0, bold=False, alignment="CENTER (3)",
            style_name=None, text="",
        )
        assert result[0] == "Caption"
