"""LLM 样式提取器 — 文本/PDF内容 -> 原始规格 dict（Pydantic 校验由 validate 节点负责）。

结构化输出策略：
1. 优先使用 Anthropic Tool Use 强制模型输出符合 Schema 的 JSON（失败率最低）
2. 端点不支持 Tool Use（如某些兼容 API）时降级为纯文本 JSON 提取
"""

import base64
import json
import logging
from pathlib import Path
from typing import Optional, List, Union

from src.llm.client import get_sync_client, get_async_client, get_model
from src.llm.prompts import (
    build_system_prompt,
    build_error_correction_prompt,
    build_feedback_parsing_prompt,
)
from src.schemas import DocumentTemplateSpec, StyleModification

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = build_system_prompt()

# ── Tool Use 定义 ─────────────────────────────────────────
_SPEC_TOOL_NAME = "submit_document_spec"
_MOD_TOOL_NAME = "submit_modifications"


def _spec_tool() -> dict:
    return {
        "name": _SPEC_TOOL_NAME,
        "description": "提交从排版要求中解析出的完整文档模板规格",
        "input_schema": DocumentTemplateSpec.model_json_schema(),
    }


def _modifications_tool() -> dict:
    return {
        "name": _MOD_TOOL_NAME,
        "description": "提交解析出的样式修改列表",
        "input_schema": {
            "type": "object",
            "properties": {
                "modifications": {
                    "type": "array",
                    "items": StyleModification.model_json_schema(),
                },
            },
            "required": ["modifications"],
        },
    }


# ── 消息构建 ──────────────────────────────────────────────

def _build_extraction_message(
    text: str,
    previous_errors: Optional[List[str]],
    previous_response: Optional[str],
    rag_context: Optional[str],
) -> str:
    if previous_errors:
        return build_error_correction_prompt(
            original_text=text,
            previous_response=previous_response or "(上次输出未能解析为 JSON)",
            errors=previous_errors,
        )
    parts = ["请根据以下排版要求，生成对应的文档模板规格：", "", text]
    if rag_context:
        parts.insert(0, rag_context)
        parts.insert(1, "")
    return "\n".join(parts)


# ── 响应解析 ──────────────────────────────────────────────

def _parse_response_content(content) -> dict:
    """从响应中提取结构化数据：优先 tool_use 块，其次文本 JSON。"""
    if isinstance(content, list):
        for block in content:
            if getattr(block, "type", None) == "tool_use":
                return block.input
    return _extract_json_from_response(content)


def _extract_json_from_response(content) -> dict:
    """从文本响应中提取 JSON（处理 code block 包裹等情况）。"""
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if hasattr(block, "text"):
                text_parts.append(block.text)
        text = "\n".join(text_parts)
    else:
        text = str(content)

    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    return json.loads(text)


# ── 带 Tool Use 降级链的调用 ──────────────────────────────

def _create_message(client, model: str, system: str,
                    user_message: Union[str, list],
                    max_tokens: int, tool: Optional[dict]):
    """同步调用：先尝试 Tool Use，端点不支持时降级为纯文本。"""
    kwargs = {
        "model": model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": user_message}],
    }
    if tool is not None:
        try:
            return client.messages.create(
                **kwargs,
                tools=[tool],
                tool_choice={"type": "tool", "name": tool["name"]},
            )
        except Exception as e:
            logger.info("Tool Use 不可用，降级为纯文本 JSON 模式: %s", e)
    return client.messages.create(**kwargs)


async def _create_message_async(client, model: str, system: str,
                                user_message: Union[str, list],
                                max_tokens: int, tool: Optional[dict]):
    """异步调用：先尝试 Tool Use，端点不支持时降级为纯文本。"""
    kwargs = {
        "model": model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": user_message}],
    }
    if tool is not None:
        try:
            return await client.messages.create(
                **kwargs,
                tools=[tool],
                tool_choice={"type": "tool", "name": tool["name"]},
            )
        except Exception as e:
            logger.info("Tool Use 不可用，降级为纯文本 JSON 模式: %s", e)
    return await client.messages.create(**kwargs)


# ── 对外接口 ──────────────────────────────────────────────

def extract_raw_from_text(
    text: str,
    previous_errors: Optional[List[str]] = None,
    previous_response: Optional[str] = None,
    rag_context: Optional[str] = None,
) -> dict:
    """从文本提取原始规格 dict（不做 Pydantic 校验，校验由 validate 节点执行）。

    Args:
        text: 用户输入文本（自然语言或 PDF 提取文本）
        previous_errors: 上一次校验失败的错误列表（重试时传入）
        previous_response: 上一次 LLM 输出的原始 JSON 字符串（重试时传入）
        rag_context: RAG 检索到的排版规范上下文

    Returns:
        LLM 输出的原始 dict
    """
    client = get_sync_client()
    user_message = _build_extraction_message(
        text, previous_errors, previous_response, rag_context
    )
    response = _create_message(
        client, get_model(), SYSTEM_PROMPT, user_message, 4096, _spec_tool()
    )
    return _parse_response_content(response.content)


async def extract_raw_from_text_async(
    text: str,
    previous_errors: Optional[List[str]] = None,
    previous_response: Optional[str] = None,
    rag_context: Optional[str] = None,
) -> dict:
    """异步版本：从文本提取原始规格 dict。"""
    client = get_async_client()
    user_message = _build_extraction_message(
        text, previous_errors, previous_response, rag_context
    )
    response = await _create_message_async(
        client, get_model(), SYSTEM_PROMPT, user_message, 4096, _spec_tool()
    )
    return _parse_response_content(response.content)


def extract_spec_from_text(
    text: str,
    previous_errors: Optional[List[str]] = None,
    previous_response: Optional[str] = None,
    rag_context: Optional[str] = None,
) -> DocumentTemplateSpec:
    """从文本提取并校验为 DocumentTemplateSpec（独立调用场景使用，如评估脚本）。"""
    raw = extract_raw_from_text(
        text,
        previous_errors=previous_errors,
        previous_response=previous_response,
        rag_context=rag_context,
    )
    return DocumentTemplateSpec(**raw)


_MIME_BY_EXT = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".bmp": "image/bmp",
    ".webp": "image/webp",
}

_VISION_INSTRUCTION = """请分析这张排版截图，提取其中的文档排版规格：
- 正文与各级标题的字体（中文/西文）、字号（磅）、加粗、对齐方式
- 行距、首行缩进、段前段后间距
- 页面设置（如能判断）
- 题注、参考文献、三线表、页眉页脚（如截图中存在）
对无法从图中判断的属性，使用中文排版常识中的默认值。"""


async def extract_raw_from_image_async(
    image_path: str,
    previous_errors: Optional[List[str]] = None,
    previous_response: Optional[str] = None,
    rag_context: Optional[str] = None,
) -> dict:
    """用视觉模型从排版截图中提取原始规格 dict。"""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"图片文件不存在: {image_path}")

    media_type = _MIME_BY_EXT.get(path.suffix.lower(), "image/png")
    image_data = base64.b64encode(path.read_bytes()).decode("utf-8")

    if previous_errors:
        text = build_error_correction_prompt(
            original_text=_VISION_INSTRUCTION,
            previous_response=previous_response or "(上次输出未能解析为 JSON)",
            errors=previous_errors,
        )
    else:
        text = _VISION_INSTRUCTION
        if rag_context:
            text = f"{rag_context}\n\n{_VISION_INSTRUCTION}"

    content = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media_type,
                "data": image_data,
            },
        },
        {"type": "text", "text": text},
    ]

    client = get_async_client()
    response = await _create_message_async(
        client, get_model(), SYSTEM_PROMPT, content, 4096, _spec_tool()
    )
    return _parse_response_content(response.content)


def parse_user_modifications(
    feedback_text: str,
    current_spec: DocumentTemplateSpec,
) -> List[StyleModification]:
    """将用户的自然语言修改指令解析为结构化修改列表。"""
    client = get_sync_client()

    spec_json = json.dumps(
        current_spec.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
    )
    prompt = build_feedback_parsing_prompt(spec_json)

    response = _create_message(
        client, get_model(), prompt, feedback_text, 2048, _modifications_tool()
    )
    raw = _parse_response_content(response.content)

    items = raw.get("modifications", raw) if isinstance(raw, dict) else raw
    return [StyleModification(**item) for item in items]


async def parse_user_modifications_async(
    feedback_text: str,
    current_spec: DocumentTemplateSpec,
) -> List[StyleModification]:
    """异步版本：解析用户修改指令。"""
    client = get_async_client()

    spec_json = json.dumps(
        current_spec.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
    )
    prompt = build_feedback_parsing_prompt(spec_json)

    response = await _create_message_async(
        client, get_model(), prompt, feedback_text, 2048, _modifications_tool()
    )
    raw = _parse_response_content(response.content)

    items = raw.get("modifications", raw) if isinstance(raw, dict) else raw
    return [StyleModification(**item) for item in items]
