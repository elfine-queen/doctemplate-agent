"""Chainlit 事件处理器：输入解析、状态构建、中断 UI 渲染。"""

import uuid
import shutil
import logging
from pathlib import Path
from typing import Optional

import chainlit as cl
from src.graph.state import AgentState
from src.config import OUTPUT_DIR

logger = logging.getLogger(__name__)

# MIME 类型 → input_mode 映射
MIME_TO_MODE = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/msword": "docx",
    "image/png": "image",
    "image/jpeg": "image",
    "image/bmp": "image",
    "image/webp": "image",
}


def build_initial_state(
    input_text: str = "",
    file_path: Optional[str] = None,
    file_mime: Optional[str] = None,
    thread_id: Optional[str] = None,
) -> AgentState:
    """根据用户输入构建初始 AgentState。"""
    session_id = thread_id or str(uuid.uuid4())  # AgentState 中 session_id 是 str 类型

    if file_path:
        input_mode = MIME_TO_MODE.get(file_mime or "", "text")
        uploaded_paths = [file_path]
        user_text = input_text
    else:
        input_mode = "text"
        uploaded_paths = []
        user_text = input_text

    logger.info(
        f"构建初始状态: session={session_id}, mode={input_mode}, "
        f"text={user_text[:50] if user_text else ''}, files={uploaded_paths}"
    )

    return {
        "messages": [],
        "session_id": session_id,
        "user_id": None,
        "input_mode": input_mode,
        "user_input_text": user_text,
        "uploaded_file_paths": uploaded_paths,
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
        "user_feedback_text": None,
        "output_docx_path": None,
        "output_latex_path": None,
        "next_action": "confirm",
        "error_message": None,
    }


def save_uploaded_file(file_path: str, thread_id: str) -> str:
    """将上传的文件复制到持久化目录。"""
    upload_dir = Path(OUTPUT_DIR) / "uploads" / thread_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest_path = upload_dir / Path(file_path).name
    shutil.copy2(file_path, str(dest_path))
    logger.info(f"文件已复制到: {dest_path}")
    return str(dest_path)


async def render_confirmation_ui(
    interrupt_data: dict,
    thread_id: str,
):
    """根据 interrupt 数据渲染确认 UI：摘要 + 操作按钮。"""
    summary_md = interrupt_data.get("summary_markdown", "")
    feedback_round = interrupt_data.get("feedback_round", 0)
    max_rounds = interrupt_data.get("max_feedback_rounds", 3)

    # 构建按钮
    actions = [
        cl.Action(
            name="confirm_generation",
            payload={"thread_id": thread_id},
            label="确认生成",
            description="确认排版配置，生成最终文件",
        ),
        cl.Action(
            name="cancel_generation",
            payload={"thread_id": thread_id},
            label="取消",
            description="放弃本次生成",
        ),
    ]

    can_modify = feedback_round < max_rounds
    if can_modify:
        actions.insert(
            1,
            cl.Action(
                name="modify_generation",
                payload={
                    "thread_id": thread_id,
                    "feedback_round": feedback_round,
                },
                label="修改要求",
                description="输入新的修改要求来调整模板",
            ),
        )

    # 轮次信息
    round_info = ""
    if feedback_round > 0:
        round_info = f"\n\n> *修改轮次：第 {feedback_round}/{max_rounds} 轮*"
    if not can_modify:
        round_info += "\n\n> **已达到最大修改次数**，请确认生成或取消。"

    content = f"{summary_md}{round_info}"

    await cl.Message(
        content=content,
        actions=actions,
    ).send()
