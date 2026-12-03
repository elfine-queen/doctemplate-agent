"""Anthropic 客户端封装 — 单例模式，含重试与超时。"""

import logging
from functools import lru_cache
from anthropic import Anthropic, AsyncAnthropic

from src.config import ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, ANTHROPIC_MODEL

logger = logging.getLogger(__name__)

MAX_RETRIES = 3           # SDK 内置重试（429/5xx 自动退避）
REQUEST_TIMEOUT = 120.0   # 秒


def _client_kwargs() -> dict:
    kwargs = {
        "api_key": ANTHROPIC_API_KEY,
        "timeout": REQUEST_TIMEOUT,
        "max_retries": MAX_RETRIES,
    }
    if ANTHROPIC_BASE_URL:
        kwargs["base_url"] = ANTHROPIC_BASE_URL
    return kwargs


@lru_cache(maxsize=1)
def get_sync_client() -> Anthropic:
    """获取同步 Anthropic 客户端（单例）。"""
    return Anthropic(**_client_kwargs())


@lru_cache(maxsize=1)
def get_async_client() -> AsyncAnthropic:
    """获取异步 Anthropic 客户端（单例）。"""
    return AsyncAnthropic(**_client_kwargs())


def get_model() -> str:
    return ANTHROPIC_MODEL
