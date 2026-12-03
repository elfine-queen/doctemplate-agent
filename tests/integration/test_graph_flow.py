"""LangGraph 全流程集成测试 — 验证状态图端到端可运行。"""

import asyncio
import pytest
from unittest.mock import patch, MagicMock
from langgraph.checkpoint.memory import MemorySaver

from src.graph.state import AgentState
from src.graph.builder import build_graph
from src.schemas import DocumentTemplateSpec, StyleDefinition


@pytest.fixture
def graph():
    return build_graph(checkpointer=MemorySaver())


@pytest.fixture
def base_state():
    return {
        "messages": [],
        "session_id": "test-session-1",
        "user_id": None,
        "input_mode": "text",
        "user_input_text": "标题黑体三号，正文宋体小四，1.5倍行距",
        "uploaded_file_paths": [],
        "extracted_text": None,
        "parsed_styles_dict": None,
        "raw_spec_dict": None,
        "validated_spec": None,
        "validation_errors": [],
        "retry_count": 0,
        "max_retries": 3,
        "rag_context": None,
        "feedback_round": 0,
        "max_feedback_rounds": 3,
        "preview_path": None,
        "preview_pdf_path": None,
        "user_feedback_text": None,
        "output_docx_path": None,
        "output_latex_path": None,
        "next_action": "confirm",
        "error_message": None,
    }


class TestGraphStructure:
    def test_graph_compiles(self, graph):
        """验证图可以编译。"""
        assert graph is not None

    def test_graph_has_all_nodes(self, graph):
        """验证所有关键节点已注册。"""
        node_names = {n for n in graph.nodes if n not in ("__start__", "__end__")}
        required = {
            "classify_input", "parse_nl", "parse_pdf", "parse_docx_heuristic",
            "validate_spec", "generate_docx", "generate_preview", "present_to_user",
        }
        for name in required:
            assert name in node_names, f"图中缺少节点: {name}"


class TestGraphFlow:
    def test_text_mode_flow(self, graph, base_state):
        """测试文本模式下的全流程（mock LLM）。"""
        mock_spec = DocumentTemplateSpec(
            source_description="测试模板",
            global_style=StyleDefinition(
                style_id="Normal",
                display_name="正文",
            ),
        )

        with patch(
            "src.graph.nodes.parse_nl.extract_raw_from_text_async",
            return_value=mock_spec.model_dump(mode="json"),
        ):
            final_state = asyncio.run(graph.ainvoke(
                base_state,
                {"configurable": {"thread_id": "test-thread-1", "interactive": False}},
            ))

        assert final_state["validated_spec"] is not None
        assert final_state["output_docx_path"] is not None, "应生成 Word 模板"
        assert final_state["output_docx_path"].endswith(".docx")

    def test_text_mode_flow_async(self, graph, base_state):
        """异步运行文本模式（验证 async 可用）。"""
        mock_spec = DocumentTemplateSpec(
            source_description="测试模板",
            global_style=StyleDefinition(style_id="Normal"),
        )

        with patch(
            "src.graph.nodes.parse_nl.extract_raw_from_text_async",
            return_value=mock_spec.model_dump(mode="json"),
        ):
            final_state = asyncio.run(graph.ainvoke(
                base_state,
                {"configurable": {"thread_id": "test-thread-2", "interactive": False}},
            ))

        assert final_state["validated_spec"] is not None

    def test_graph_without_llm_call(self, graph, base_state):
        """使用预先构造的 spec 走生成流程，不调用 LLM。"""
        spec = DocumentTemplateSpec(
            source_description="纯代码测试",
            global_style=StyleDefinition(style_id="Normal"),
        )

        state_with_spec = {
            **base_state,
            "validated_spec": spec,
            "raw_spec_dict": spec.model_dump(mode="json"),
            "input_mode": "docx",  # docx 模式会直接在 validate_spec 通过
            "uploaded_file_paths": ["dummy.docx"],  # 防止 classify 回退为 text 模式
        }

        final_state = asyncio.run(graph.ainvoke(
            state_with_spec,
            {"configurable": {"thread_id": "test-thread-3", "interactive": False}},
        ))

        assert final_state["output_docx_path"] is not None
        assert final_state["output_latex_path"] is not None

    def test_preset_mode_skips_parsing(self, graph, base_state):
        """preset 模式（预设/样式库直达）：跳过解析节点，不调用 LLM。"""
        from src.engine.presets import get_preset
        spec = get_preset("学位论文")

        state_with_spec = {
            **base_state,
            "validated_spec": spec,
            "raw_spec_dict": spec.model_dump(mode="json"),
        }

        # parse 节点若被误触发（真实 LLM 调用），直接失败暴露问题
        with patch(
            "src.graph.nodes.parse_nl.extract_raw_from_text_async",
            side_effect=AssertionError("preset 模式不应触发 LLM 解析"),
        ):
            final_state = asyncio.run(graph.ainvoke(
                state_with_spec,
                {"configurable": {"thread_id": "test-thread-4", "interactive": False}},
            ))

        assert final_state["output_docx_path"] is not None
        assert final_state["output_latex_path"] is not None
