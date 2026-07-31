"""全局配置，从 .env 文件和系统环境变量读取。"""

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


def _require(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise RuntimeError(f"缺少必要的环境变量: {key}，请在 .env 文件中配置")
    return value


# Anthropic
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_BASE_URL: str = os.getenv("ANTHROPIC_BASE_URL", "")
ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

# LangSmith
LANGCHAIN_TRACING_V2: str = os.getenv("LANGCHAIN_TRACING_V2", "false")
LANGCHAIN_API_KEY: str = os.getenv("LANGCHAIN_API_KEY", "")
LANGCHAIN_PROJECT: str = os.getenv("LANGCHAIN_PROJECT", "doctemplate-agent")

# Chroma
CHROMA_PERSIST_DIR: str = os.getenv(
    "CHROMA_PERSIST_DIR",
    str(PROJECT_ROOT / "data" / "chroma"),
)

# SQLite
SQLITE_PATH: str = os.getenv(
    "SQLITE_PATH",
    str(PROJECT_ROOT / "data" / "agent.db"),
)

# 输出目录
OUTPUT_DIR: str = os.getenv(
    "OUTPUT_DIR",
    str(PROJECT_ROOT / "output"),
)

# Agent 参数
MAX_VALIDATION_RETRIES: int = 3
MAX_FEEDBACK_ROUNDS: int = 3

# 确保必要目录存在
Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
Path(CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
Path(SQLITE_PATH).parent.mkdir(parents=True, exist_ok=True)
