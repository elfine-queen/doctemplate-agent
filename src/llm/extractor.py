"""LLM 样式提取器 — 文本/PDF内容 -> DocumentTemplateSpec。"""

import json
import logging
from typing import Optional, List

from src.llm.client import get_sync_client, get_async_client, get_model
from src.llm.prompts import (
    build_system_prompt,
    build_error_correction_prompt,
    build_feedback_parsing_prompt,
)
from src.schemas import DocumentTemplateSpec, StyleModification
from src.schemas.feedback import UserFeedbackRequest

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = build_system_prompt()


def extract_spec_from_text(
    text: str,
    previous_errors: Optional[List[str]] = None,
    previous_response: Optional[str] = None,
    rag_context: Optional[str] = None,
) -> DocumentTemplateSpec:
    """
    从文本中提取文档模板规格。

    Args:
        text: 用户输入的文本（自然语言或 PDF 提取文本）
        previous_errors: 上一次校验失败的错误列表，用于自修正重试
        previous_response: 上一次 LLM 输出的原始 JSON，用于自修正重试
        rag_context: RAG 检索到的排版规范上下文（可选）

    Returns:
        校验通过的 DocumentTemplateSpec 实例
    """
    client = get_sync_client()
    model = get_model()

    if previous_errors and previous_response:
        user_message = build_error_correction_prompt(
            original_text=text,
            previous_response=previous_response,
            errors=previous_errors,
        )
    else:
        parts = ["请根据以下排版要求，生成对应的文档模板规格 JSON：", "", text]
        if rag_context:
            parts.insert(0, rag_context)
            parts.insert(1, "")
        user_message = "\n".join(parts)

    response = client.messages.create(
        model=model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw_json = _extract_json_from_response(response.content)
    spec = DocumentTemplateSpec(**raw_json)
    return spec


async def extract_spec_from_text_async(
    text: str,
    previous_errors: Optional[List[str]] = None,
    previous_response: Optional[str] = None,
    rag_context: Optional[str] = None,
) -> DocumentTemplateSpec:
    """异步版本的样式提取。"""
    client = get_async_client()
    model = get_model()

    if previous_errors and previous_response:
        user_message = build_error_correction_prompt(
            original_text=text,
            previous_response=previous_response,
            errors=previous_errors,
        )
    else:
        parts = ["请根据以下排版要求，生成对应的文档模板规格 JSON：", "", text]
        if rag_context:
            parts.insert(0, rag_context)
            parts.insert(1, "")
        user_message = "\n".join(parts)

    response = await client.messages.create(
        model=model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw_json = _extract_json_from_response(response.content)
    spec = DocumentTemplateSpec(**raw_json)
    return spec


def extract_spec_with_retry(
    text: str,
    max_retries: int = 3,
) -> DocumentTemplateSpec:
    """
    带自修正重试的提取 — 校验失败时自动将错误反馈注入 Prompt 重新请求。

    这是 LangGraph 解析节点内部调用的核心函数。
    """
    last_response: Optional[str] = None
    errors: List[str] = []

    for attempt in range(max_retries + 1):
        try:
            spec = extract_spec_from_text(
                text=text,
                previous_errors=errors if attempt > 0 else None,
                previous_response=last_response,
            )
            return spec
        except Exception as e:
            logger.warning(f"提取失败（第 {attempt + 1} 次）: {e}")
            errors = [str(e)]
            # 尝试从异常中提取上一个响应（如有）
            # 如果失败发生在 JSON 解析阶段，保留原始响应供修正
            if attempt == 0:
                last_response = _get_last_raw_response()

    raise RuntimeError(f"LLM 样式提取失败，已重试 {max_retries} 次。最后的错误: {errors}")


def parse_user_modifications(
    feedback_text: str,
    current_spec: DocumentTemplateSpec,
) -> List[StyleModification]:
    """
    将用户的自然语言修改指令解析为结构化修改列表。

    Args:
        feedback_text: 用户修改要求文本（如 "标题改成黑体三号，正文行距改成2倍"）
        current_spec: 当前的模板规格

    Returns:
        StyleModification 列表
    """
    client = get_sync_client()
    model = get_model()

    spec_json = json.dumps(
        current_spec.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
    )
    prompt = build_feedback_parsing_prompt(spec_json)

    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=prompt,
        messages=[{"role": "user", "content": feedback_text}],
    )

    raw_json = _extract_json_from_response(response.content)
    modifications = [StyleModification(**item) for item in raw_json]
    return modifications


def _extract_json_from_response(content) -> dict:
    """从 Claude 响应中提取 JSON（处理 code block 包裹等情况）。"""
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if hasattr(block, "text"):
                text_parts.append(block.text)
        text = "\n".join(text_parts)
    else:
        text = str(content)

    # 尝试去除 markdown code block
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    return json.loads(text)


# 模块级变量，用于重试时保留上一次的原始响应
_last_raw_response: Optional[str] = None


def _get_last_raw_response() -> Optional[str]:
    return _last_raw_response
