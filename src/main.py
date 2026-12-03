"""智能文档模板生成 Agent — 主入口。

支持两种运行模式：
1. CLI 模式：python -m src.main --text "排版要求"
2. Chainlit UI 模式：chainlit run src/ui/app.py
"""

import argparse
import asyncio
import logging
from pathlib import Path

from src.config import (
    OUTPUT_DIR,
    MAX_VALIDATION_RETRIES,
    MAX_FEEDBACK_ROUNDS,
)
from src.graph.builder import build_graph
from src.graph.state import AgentState
from src.storage.checkpointer import create_async_checkpointer

logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger(__name__)


async def _run_graph(user_text: str, thread_id: str) -> dict:
    """异步执行图：SQLite 持久化 checkpointer，支持中断恢复。"""
    checkpointer = create_async_checkpointer()
    await checkpointer.setup()
    graph = build_graph(checkpointer=checkpointer)

    initial_state: AgentState = {
        "messages": [],
        "session_id": thread_id,
        "user_id": None,
        "input_mode": "text",
        "user_input_text": user_text,
        "uploaded_file_paths": [],
        "extracted_text": None,
        "parsed_styles_dict": None,
        "raw_spec_dict": None,
        "validated_spec": None,
        "validation_errors": [],
        "retry_count": 0,
        "max_retries": MAX_VALIDATION_RETRIES,
        "rag_context": None,
        "feedback_round": 0,
        "max_feedback_rounds": MAX_FEEDBACK_ROUNDS,
        "preview_path": None,
        "preview_pdf_path": None,
        "user_feedback_text": None,
        "output_docx_path": None,
        "output_latex_path": None,
        "next_action": "confirm",
        "error_message": None,
    }

    return await graph.ainvoke(
        initial_state,
        {"configurable": {"thread_id": thread_id, "interactive": False}},
    )


def run_cli(user_text: str, output_dir: str | None = None) -> dict:
    """CLI 模式：输入文本描述，输出 Word/LaTeX 模板。"""
    output = output_dir or OUTPUT_DIR
    Path(output).mkdir(parents=True, exist_ok=True)

    logger.info("开始处理排版要求...")
    final_state = asyncio.run(_run_graph(user_text, "cli-session"))

    result = {
        "docx_path": final_state.get("output_docx_path"),
        "latex_path": final_state.get("output_latex_path"),
        "preview_path": final_state.get("preview_path"),
        "error": final_state.get("error_message"),
    }

    if result["docx_path"]:
        logger.info(f"Word 模板: {result['docx_path']}")
    if result["latex_path"]:
        logger.info(f"LaTeX 模板: {result['latex_path']}")
    if result["error"]:
        logger.error(f"错误: {result['error']}")

    return result


def main():
    parser = argparse.ArgumentParser(
        description="智能文档模板生成 Agent — 输入排版要求，输出 Word/LaTeX 模板"
    )
    parser.add_argument(
        "--text", "-t",
        type=str,
        help="排版要求文本（自然语言描述）",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="输出目录",
    )
    args = parser.parse_args()

    if args.text:
        run_cli(args.text, output_dir=args.output)
    else:
        parser.print_help()
        print("\n示例: python -m src.main -t '标题黑体三号，正文宋体小四，1.5倍行距'")


if __name__ == "__main__":
    main()
