"""Chainlit UI 入口 — 智能文档模板生成 Agent 聊天界面。

启动方式: chainlit run src/ui/app.py
"""

import uuid
import logging

import chainlit as cl
from langgraph.types import Command

from src.graph.builder import build_graph
from src.engine.presets import get_preset, list_presets
from src.storage.checkpointer import create_async_checkpointer
from src.storage.style_repo import get_style, list_styles
from src.ui.handlers import (
    build_initial_state,
    save_uploaded_file,
    render_confirmation_ui,
)
from src.ui.components import (
    display_welcome_message,
    display_progress_step,
    display_final_results,
    display_error,
)

logger = logging.getLogger(__name__)

# 全局图实例（懒加载，SQLite 持久化 checkpointer，会话可跨重启恢复）
_graph = None


async def _get_graph():
    global _graph
    if _graph is None:
        checkpointer = create_async_checkpointer()
        await checkpointer.setup()
        _graph = build_graph(checkpointer=checkpointer)
    return _graph


@cl.on_chat_start
async def on_chat_start():
    """会话初始化：欢迎语 + 预设模板/历史样式快捷入口。"""
    graph = await _get_graph()
    await display_welcome_message()
    thread_id = str(uuid.uuid4())
    cl.user_session.set("graph", graph)
    cl.user_session.set("thread_id", thread_id)
    await _render_quick_start_actions(thread_id)


async def _render_quick_start_actions(thread_id: str):
    """渲染预设模板与历史样式的一键入口按钮。"""
    actions = [
        cl.Action(
            name="use_preset",
            payload={"name": name},
            label=f"预设：{name}",
            description=f"使用{name}预设模板",
        )
        for name in list_presets()
    ]

    try:
        recent = list_styles(limit=3)
    except Exception:
        recent = []
    for s in recent:
        actions.append(
            cl.Action(
                name="use_style",
                payload={"style_id": s["id"]},
                label=f"历史：{s['name'][:12]}",
                description="从历史样式库继续",
            )
        )

    await cl.Message(
        content="**快捷开始**：一键套用预设模板或最近使用的样式（之后仍可用自然语言微调）：",
        actions=actions,
    ).send()


async def _run_with_spec(spec, thread_id: str):
    """用预设/历史 spec 直接启动生成流程（跳过解析，直达校验）。"""
    graph = cl.user_session.get("graph")
    config = {"configurable": {"thread_id": thread_id, "interactive": True}}

    initial_state = build_initial_state(
        input_text=f"使用模板：{spec.source_description}",
        thread_id=thread_id,
    )
    initial_state["validated_spec"] = spec
    initial_state["raw_spec_dict"] = spec.model_dump(mode="json")

    await cl.Message(content=f"已加载「{spec.source_description}」，正在生成预览...").send()

    try:
        interrupted = await _consume_stream(
            graph.astream(initial_state, config, stream_mode="updates"),
            config,
            thread_id,
        )
        if not interrupted:
            final_state = graph.get_state(config).values
            await display_final_results(final_state)
    except Exception as e:
        logger.error(f"预设流程执行失败: {e}", exc_info=True)
        await display_error(str(e))


@cl.action_callback("use_preset")
async def on_use_preset(action: cl.Action):
    """使用预设模板。"""
    await action.remove()
    try:
        spec = get_preset(action.payload["name"])
    except KeyError as e:
        await display_error(str(e))
        return
    thread_id = cl.user_session.get("thread_id")
    await _run_with_spec(spec, thread_id)


@cl.action_callback("use_style")
async def on_use_style(action: cl.Action):
    """从样式库加载历史样式。"""
    await action.remove()
    spec = get_style(action.payload["style_id"])
    if spec is None:
        await display_error("该样式不存在或已被删除")
        return
    thread_id = cl.user_session.get("thread_id")
    await _run_with_spec(spec, thread_id)


async def _consume_stream(stream, config, thread_id):
    """消费流式输出，遇到 interrupt 返回 True，否则返回 False。"""
    interrupted = False
    interrupt_data = None
    async for chunk in stream:
        if "__interrupt__" in chunk:
            interrupt_data = chunk["__interrupt__"][0].value
            interrupted = True
            break
        for node_name in chunk:
            await display_progress_step(node_name)
    if interrupted:
        await render_confirmation_ui(interrupt_data, thread_id)
    return interrupted


@cl.on_message
async def on_message(message: cl.Message):
    """处理用户消息（文本或文件上传）。"""
    graph = cl.user_session.get("graph")
    thread_id = cl.user_session.get("thread_id")
    config = {"configurable": {"thread_id": thread_id, "interactive": True}}

    # 解析输入
    if message.elements and len(message.elements) > 0:
        file_el = message.elements[0]
        file_path = save_uploaded_file(file_el.path, thread_id)
        initial_state = build_initial_state(
            input_text=message.content or "",
            file_path=file_path,
            file_mime=file_el.mime,
            thread_id=thread_id,
        )
    else:
        initial_state = build_initial_state(
            input_text=message.content,
            thread_id=thread_id,
        )

    await cl.Message(content="正在分析您的排版要求...").send()

    try:
        interrupted = await _consume_stream(
            graph.astream(initial_state, config, stream_mode="updates"),
            config,
            thread_id,
        )
        if not interrupted:
            final_state = graph.get_state(config).values
            await display_final_results(final_state)

    except Exception as e:
        logger.error(f"图执行失败: {e}", exc_info=True)
        await display_error(str(e))


# ── 按钮回调 ──────────────────────────────────────────────

@cl.action_callback("confirm_generation")
async def on_confirm(action: cl.Action):
    """确认生成：恢复图执行 → 生成 LaTeX → 交付。"""
    thread_id = action.payload["thread_id"]
    config = {"configurable": {"thread_id": thread_id, "interactive": True}}
    graph = cl.user_session.get("graph")

    await action.remove()
    await cl.Message(content="正在生成 LaTeX 模板...").send()

    try:
        async for chunk in graph.astream(
            Command(resume="confirm"), config, stream_mode="updates"
        ):
            for node_name in chunk:
                await display_progress_step(node_name)

        final_state = graph.get_state(config).values
        await display_final_results(final_state)

    except Exception as e:
        logger.error(f"确认执行失败: {e}", exc_info=True)
        await display_error(str(e))


@cl.action_callback("modify_generation")
async def on_modify(action: cl.Action):
    """修改要求：弹出输入框收集反馈 → 恢复图执行 → 重新确认。"""
    thread_id = action.payload["thread_id"]
    config = {"configurable": {"thread_id": thread_id, "interactive": True}}
    graph = cl.user_session.get("graph")

    await action.remove()

    response = await cl.AskUserMessage(
        content="请输入需要修改的内容（如：标题改成黑体三号，正文行距改成2倍）：",
        timeout=300,
    ).send()

    if response is None:
        await cl.Message(content="修改已超时，流程取消。").send()
        return

    feedback_text = response["output"]
    await cl.Message(
        content=f"收到修改要求：_{feedback_text}_\n\n正在重新生成..."
    ).send()

    try:
        resume_value = {"action": "modify", "feedback_text": feedback_text}
        interrupted = await _consume_stream(
            graph.astream(Command(resume=resume_value), config, stream_mode="updates"),
            config,
            thread_id,
        )
        if not interrupted:
            final_state = graph.get_state(config).values
            await display_final_results(final_state)

    except Exception as e:
        logger.error(f"修改执行失败: {e}", exc_info=True)
        await display_error(str(e))


@cl.action_callback("cancel_generation")
async def on_cancel(action: cl.Action):
    """取消生成。"""
    thread_id = action.payload["thread_id"]
    config = {"configurable": {"thread_id": thread_id, "interactive": True}}
    graph = cl.user_session.get("graph")

    await action.remove()

    async for chunk in graph.astream(
        Command(resume="cancel"), config, stream_mode="updates"
    ):
        pass

    await cl.Message(content="已取消本次模板生成。如需重新开始，请发送新的排版要求。").send()
