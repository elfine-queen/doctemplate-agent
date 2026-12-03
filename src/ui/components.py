"""可复用的 Chainlit UI 组件。"""

import logging
from pathlib import Path
import chainlit as cl

logger = logging.getLogger(__name__)

# 节点名称 → 中文进度描述
NODE_DISPLAY_NAMES = {
    "classify_input": "正在分析输入类型...",
    "parse_nl": "正在解析排版要求...",
    "parse_pdf": "正在提取 PDF 内容...",
    "parse_docx_heuristic": "正在分析 Word 模板样式...",
    "parse_image": "正在识别图片中的排版信息...",
    "validate_spec": "正在校验排版参数...",
    "generate_docx": "正在生成 Word 模板...",
    "generate_preview": "正在生成预览文件...",
    "present_to_user": "等待确认...",
    "feedback_loop": "正在处理修改要求...",
    "generate_latex": "正在生成 LaTeX 模板...",
}

# 已显示过的节点（避免进度重复）
_SHOWN_NODES: set = set()


def reset_progress_tracker():
    _SHOWN_NODES.clear()


async def display_welcome_message():
    """显示欢迎消息与使用说明。"""
    reset_progress_tracker()

    content = (
        "# 智能文档模板生成 Agent\n\n"
        "我可以帮您将排版要求转化为可直接使用的 Word / LaTeX 模板。\n\n"
        "**支持的输入方式：**\n"
        "- **文字描述**：如「标题黑体三号，正文宋体小四，1.5倍行距」\n"
        "- **上传 PDF**：学校或公司的排版规范文档\n"
        "- **上传 Word**：从已有模板提取样式\n"
        "- **上传图片**：识别排版截图中的样式信息\n\n"
        "请直接输入排版要求，或上传文件开始。"
    )

    await cl.Message(content=content).send()


async def display_progress_step(node_name: str):
    """显示当前处理阶段进度。"""
    if node_name in ("__start__", "__end__"):
        return

    display_name = NODE_DISPLAY_NAMES.get(node_name, f"执行中: {node_name}")

    if node_name not in _SHOWN_NODES:
        _SHOWN_NODES.add(node_name)

    await cl.Message(
        content=f"**{display_name}**",
    ).send()


def _to_posix(path_str: str) -> str:
    """将 Windows 路径转换为 POSIX 格式，避免 Chainlit 前端解析异常。"""
    return path_str.replace("\\", "/")


async def display_final_results(state: dict):
    """展示最终交付结果：PDF 预览（如有）+ 预览 docx + 空白模板 + LaTeX。"""
    docx_path = state.get("output_docx_path")
    latex_path = state.get("output_latex_path")
    preview_path = state.get("preview_path")
    preview_pdf_path = state.get("preview_pdf_path")

    if not docx_path and not latex_path:
        await cl.Message(content="模板生成完成，但未找到输出文件。").send()
        return

    elements = []
    content_lines = ["## 模板交付完成\n"]

    # PDF 预览（可直接在聊天中查看排版效果）
    if preview_pdf_path:
        pdf_name = Path(preview_pdf_path).name
        elements.append(
            cl.File(
                path=_to_posix(str(preview_pdf_path)),
                name=pdf_name,
                display="side",
                mime="application/pdf",
            )
        )
        content_lines.append(f"**PDF 排版预览**：`{pdf_name}`")
        content_lines.append("> 可直接在浏览器中查看各级标题、正文、三线表的实际排版效果。")

    # 预览文件（含示例内容，用户可直接打开查看样式效果）
    if preview_path:
        preview_name = Path(preview_path).name
        safe_path = _to_posix(str(preview_path))
        elements.append(
            cl.File(
                path=safe_path,
                name=preview_name,
                display="side",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        )
        content_lines.append(f"**预览文件（含示例内容）**：`{preview_name}`")
        if not preview_pdf_path:
            content_lines.append("> 打开后可直观查看各级标题和正文的排版效果。")

    # 空白模板
    if docx_path:
        docx_name = Path(docx_path).name
        safe_path = _to_posix(str(docx_path))
        elements.append(
            cl.File(
                path=safe_path,
                name=docx_name,
                display="side",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        )
        content_lines.append(f"**Word 空白模板**：`{docx_name}`")
        content_lines.append("> 基于此模板新建文档，样式将自动生效。")

    if latex_path:
        tex_name = Path(latex_path).name
        safe_path = _to_posix(str(latex_path))
        elements.append(
            cl.File(
                path=safe_path,
                name=tex_name,
                display="side",
                mime="application/x-tex",
            )
        )
        content_lines.append(f"**LaTeX 模板**：`{tex_name}`")

    content_lines.append(
        "\n---\n"
        "如需重新生成，请发送新的排版要求。"
    )

    reset_progress_tracker()

    await cl.Message(
        content="\n".join(content_lines),
        elements=elements,
    ).send()


async def display_error(error_message: str):
    """展示错误信息。"""
    reset_progress_tracker()

    await cl.Message(
        content=(
            "## 出错了\n\n"
            "模板生成过程中遇到问题：\n\n"
            f"> {error_message}\n\n"
            "请检查输入后重试，或联系管理员。"
        ),
    ).send()
