"""Anthropic 客户端封装 — 单例模式，含重试与超时。"""

import logging
from functools import lru_cache
from anthropic import Anthropic, AsyncAnthropic
from anthropic import APIStatusError, RateLimitError, APITimeoutError

from src.config import ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, ANTHROPIC_MODEL

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
REQUEST_TIMEOUT = 120.0


@lru_cache(maxsize=1)
def get_sync_client() -> Anthropic:
    """获取同步 Anthropic 客户端（单例）。"""
    kwargs = {"api_key": ANTHROPIC_API_KEY, "timeout": REQUEST_TIMEOUT}
    if ANTHROPIC_BASE_URL:
        kwargs["base_url"] = ANTHROPIC_BASE_URL
    return Anthropic(**kwargs)


@lru_cache(maxsize=1)
def get_async_client() -> AsyncAnthropic:
    """获取异步 Anthropic 客户端（单例）。"""
    kwargs = {"api_key": ANTHROPIC_API_KEY, "timeout": REQUEST_TIMEOUT}
    if ANTHROPIC_BASE_URL:
        kwargs["base_url"] = ANTHROPIC_BASE_URL
    return AsyncAnthropic(**kwargs)


def get_model() -> str:
    return ANTHROPIC_MODEL
