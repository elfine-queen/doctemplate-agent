"""RAG 检索器 — 根据用户查询检索相关排版规范片段。

使用两级检索策略：
1. 优先使用 ChromaDB 向量检索（需要可用的嵌入模型）
2. 否则使用纯 Python TF-IDF 关键词检索（无外部依赖）
"""

import logging
import re
from collections import Counter
from math import log
from typing import Optional

from src.rag.loader import load_knowledge_base

logger = logging.getLogger(__name__)

DEFAULT_TOP_K = 4

# 全局缓存：加载一次后可复用
_chunks_cache: Optional[list[dict]] = None


def _get_chunks() -> list[dict]:
    """获取知识库分块（带缓存）。"""
    global _chunks_cache
    if _chunks_cache is None:
        _chunks_cache = load_knowledge_base()
    return _chunks_cache


def _tokenize(text: str) -> list[str]:
    """中文文本分词：提取中文字符 unigram + bigram + 英文单词 + 数字序列。"""
    tokens: list[str] = []

    # 提取中文连续片段中的 unigram 和 bigram
    chinese_chars = re.findall(r"[一-鿿]", text)
    for ch in chinese_chars:
        tokens.append(ch)
    for i in range(len(chinese_chars) - 1):
        tokens.append(chinese_chars[i] + chinese_chars[i + 1])

    # 提取英文单词（3字符以上，过滤常见停用词）
    english_words = re.findall(r"[a-zA-Z]{3,}", text)
    for w in english_words:
        if w.lower() not in ("the", "and", "for", "with", "from", "this", "that"):
            tokens.append(w.lower())

    # 提取数字序列（如 1.5, 0.74, 7714）
    numbers = re.findall(r"\d+\.?\d*", text)
    for n in numbers:
        tokens.append(n)

    # 提取中文标点前后的关键模式（如 "三号 16pt", "小四 12pt"）
    patterns = re.findall(
        r"[一-鿿]+[：:][一-鿿\w]+",
        text,
    )
    for p in patterns:
        tokens.append(p)

    return tokens


def _compute_tf_idf_score(query: str, chunk_text: str, doc_freq: Counter, num_docs: int) -> float:
    """计算查询与文档块的 TF-IDF 余弦相似度（简化版）。"""
    query_tokens = _tokenize(query)
    chunk_tokens = _tokenize(chunk_text)

    if not query_tokens or not chunk_tokens:
        return 0.0

    # 对查询中的稀有词给予更高权重
    query_tf = Counter(query_tokens)
    score = 0.0

    for token in set(query_tokens):
        if token in chunk_text:
            qf = query_tf[token]
            # IDF：稀有词权重更高
            df = doc_freq.get(token, 1)
            idf = log((num_docs + 1) / (df + 1)) + 1.0
            # 在 chunk 中该 token 出现次数
            chunk_count = len(re.findall(re.escape(token), chunk_text))
            score += qf * idf * min(chunk_count, 10)  # 限制上限

    # 长度归一化
    length_norm = (len(query_tokens) * len(_tokenize(chunk_text))) ** 0.5
    if length_norm > 0:
        score /= length_norm

    return score


def _build_doc_freq(chunks: list[dict]) -> Counter:
    """构建文档频率表。"""
    df: Counter = Counter()
    for c in chunks:
        tokens = set(_tokenize(c["content"]))
        for t in tokens:
            df[t] += 1
    return df


def retrieve_relevant_standards(
    query: str,
    top_k: int = DEFAULT_TOP_K,
) -> str:
    """根据用户查询检索相关排版规范。

    使用 TF-IDF 关键词匹配，对中文排版术语有良好的检索效果。

    Args:
        query: 用户输入或排版要求文本
        top_k: 返回的相似片段数量

    Returns:
        拼接后的规范文本，如果未找到相关结果则返回空字符串
    """
    if not query.strip():
        return ""

    chunks = _get_chunks()
    if not chunks:
        logger.warning("知识库为空，无法检索")
        return ""

    num_docs = len(chunks)
    doc_freq = _build_doc_freq(chunks)

    # 对每个分块评分
    scored = []
    for chunk in chunks:
        s = _compute_tf_idf_score(query, chunk["content"], doc_freq, num_docs)
        if s > 0:
            scored.append((s, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)

    if not scored:
        logger.info("RAG 检索未找到相关结果，查询: %s", query[:80])
        return ""

    top = scored[:top_k]

    logger.info(
        "RAG 检索到 %d 个相关片段，分数: %s",
        len(top),
        [f"{s:.4f}" for s, _ in top],
    )

    # 拼接结果
    parts = []
    for score, chunk in top:
        meta = chunk.get("metadata", {})
        source = meta.get("source", "未知")
        section = meta.get("section", "")
        header = f"【来源：{source}】{section}（相关度: {score:.2f}）"
        parts.append(f"### {header}\n\n{chunk['content']}")

    return "\n\n---\n\n".join(parts)


def retrieve_as_context(query: str, top_k: int = DEFAULT_TOP_K) -> Optional[str]:
    """检索相关规范并以 LLM 上下文格式返回。"""
    result = retrieve_relevant_standards(query, top_k)
    if not result:
        return None

    return f"""## 检索到的排版规范参考

以下是从排版规范知识库中检索到的相关标准，请参考这些规范校验并增强用户的排版要求：

{result}

---
请基于以上规范知识，以及用户原始的排版要求，输出完整的 JSON 规格。如果用户的要求与规范有冲突，以规范为准，并在 source_description 中注明。"""


def refresh_cache():
    """刷新知识库缓存（知识库文件更新后调用）。"""
    global _chunks_cache
    _chunks_cache = None
    return _get_chunks()
