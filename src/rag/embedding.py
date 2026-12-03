"""轻量级字符 N-gram 嵌入函数 — 纯 Python 实现，无需 ML 库。

对中文文本使用字符 bigram 特征向量，对短文本和排版术语有较好的区分度。
兼容 ChromaDB EmbeddingFunction 接口。
"""

import hashlib
import logging
from collections import Counter
from typing import List

from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

logger = logging.getLogger(__name__)

# 嵌入向量维度（哈希桶数量）
EMBEDDING_DIM = 384


class CharNGramEmbeddingFunction(EmbeddingFunction):
    """基于字符 N-gram（unigram + bigram）的嵌入函数。

    使用特征哈希将可变长度文本映射到固定维度的浮点向量，
    适合 ChromaDB 的向量存储和相似度搜索。
    对中文排版术语和标准规范文本有较好的区分能力。
    """

    def __init__(self, dim: int = EMBEDDING_DIM):
        self._dim = dim

    @staticmethod
    def name() -> str:
        """ChromaDB 要求的嵌入函数标识。"""
        return "char-ngram"

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_one(text) for text in input]

    def _embed_one(self, text: str) -> List[float]:
        """将单段文本编码为固定维度向量。"""
        if not text:
            return [0.0] * self._dim

        # 提取特征：unigram + bigram
        features: Counter = Counter()

        # 清洗文本，保留中文字符、英文单词、数字、标点
        clean_chars: list[str] = []
        for ch in text:
            if ch.isspace():
                clean_chars.append(" ")
            elif ch.isprintable():
                clean_chars.append(ch)

        # unigram
        for ch in clean_chars:
            features[("1", ch)] += 1

        # bigram（字符对，捕获中文词语组合）
        for i in range(len(clean_chars) - 1):
            pair = clean_chars[i] + clean_chars[i + 1]
            features[("2", pair)] += 1

        # trigram（字符三元组，增强短语匹配）
        for i in range(len(clean_chars) - 2):
            triple = clean_chars[i] + clean_chars[i + 1] + clean_chars[i + 2]
            features[("3", triple)] += 1

        if not features:
            return [0.0] * self._dim

        # 特征哈希 → 固定维度向量
        vector = [0.0] * self._dim
        for feat_key, count in features.items():
            # 使用特征键字符串哈希到桶索引
            feat_str = str(feat_key)
            h = hashlib.md5(feat_str.encode("utf-8")).hexdigest()
            # 将哈希值映射到多个桶以降低碰撞影响
            for offset in range(3):
                bucket = int(h[offset * 8 : offset * 8 + 8], 16) % self._dim
                vector[bucket] += count

        # L2 归一化
        norm = sum(v * v for v in vector) ** 0.5
        if norm > 0:
            vector = [v / norm for v in vector]

        return vector


def get_char_ngram_embedding_fn() -> CharNGramEmbeddingFunction:
    """获取字符 N-gram 嵌入函数实例。"""
    return CharNGramEmbeddingFunction()
