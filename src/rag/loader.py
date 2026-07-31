"""知识库文档加载与分块。

从 data/knowledge/ 目录加载 .txt 文件，按章节标题分块，每块保留上下文元数据。
"""

import logging
import re
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

# 匹配各级标题（#、##、### 等）
_HEADING_PATTERN = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)


def _split_by_headings(text: str, source_name: str) -> list[dict]:
    """按 Markdown 标题将文本拆分为块，每块为一个逻辑章节。

    返回 [{"content": str, "metadata": dict}]。
    """
    chunks: list[dict] = []
    lines = text.split("\n")

    current_title = source_name
    current_lines: list[str] = []
    section_level = 0

    for line in lines:
        m = _HEADING_PATTERN.match(line.strip())
        if m:
            # 保存上一个块
            body = "\n".join(current_lines).strip()
            if body:
                chunks.append({
                    "content": f"# {current_title}\n\n{body}",
                    "metadata": {
                        "source": source_name,
                        "section": current_title,
                        "level": section_level,
                    },
                })
            # 开始新块
            level = len(m.group(1))
            current_title = m.group(2).strip()
            current_lines = []
            section_level = level
        else:
            current_lines.append(line)

    # 保存最后一个块
    body = "\n".join(current_lines).strip()
    if body:
        chunks.append({
            "content": f"# {current_title}\n\n{body}",
            "metadata": {
                "source": source_name,
                "section": current_title,
                "level": section_level,
            },
        })

    return chunks


def _smart_chunk_long_section(content: str, metadata: dict, max_chars: int = 2000) -> list[dict]:
    """对过长的章节做进一步切分，按段落边界断开。"""
    if len(content) <= max_chars:
        return [{"content": content, "metadata": metadata}]

    chunks: list[dict] = []
    paragraphs = content.split("\n\n")
    current_text = ""
    part = 0

    for para in paragraphs:
        if len(current_text) + len(para) > max_chars and current_text:
            part += 1
            chunks.append({
                "content": current_text.strip(),
                "metadata": {**metadata, "part": part},
            })
            current_text = para
        else:
            if current_text:
                current_text += "\n\n" + para
            else:
                current_text = para

    if current_text.strip():
        part += 1
        chunks.append({
            "content": current_text.strip(),
            "metadata": {**metadata, "part": part},
        })

    return chunks


def load_knowledge_base(knowledge_dir: Optional[str] = None) -> list[dict]:
    """加载知识库目录中所有 .txt 文件并返回分块列表。

    Args:
        knowledge_dir: 知识库目录路径，默认为 data/knowledge/

    Returns:
        [{"content": str, "metadata": dict}]
    """
    if knowledge_dir is None:
        knowledge_dir = str(Path(__file__).resolve().parent.parent.parent / "data" / "knowledge")

    kb_path = Path(knowledge_dir)
    if not kb_path.exists():
        logger.warning("知识库目录不存在: %s", kb_path)
        return []

    all_chunks: list[dict] = []

    for txt_file in sorted(kb_path.glob("*.txt")):
        logger.info("加载知识库文件: %s", txt_file.name)
        text = txt_file.read_text(encoding="utf-8")

        # 按章节标题分块
        section_chunks = _split_by_headings(text, txt_file.stem)
        if not section_chunks:
            # 无标题时整个文件作为一个块
            section_chunks = [{
                "content": text,
                "metadata": {"source": txt_file.stem, "section": txt_file.stem},
            }]

        # 对过长章节做智能切分
        for chunk in section_chunks:
            sub_chunks = _smart_chunk_long_section(chunk["content"], chunk["metadata"])
            all_chunks.extend(sub_chunks)

    logger.info("知识库加载完成，共 %d 个文本块", len(all_chunks))
    return all_chunks


def get_chunk_texts(chunks: list[dict]) -> list[str]:
    """提取分块列表中的纯文本内容。"""
    return [c["content"] for c in chunks]


def get_chunk_metadatas(chunks: list[dict]) -> list[dict]:
    """提取分块列表中的元数据。"""
    return [c["metadata"] for c in chunks]


def get_chunk_ids(chunks: list[dict]) -> list[str]:
    """为每个分块生成唯一 ID。"""
    ids = []
    for i, c in enumerate(chunks):
        src = c["metadata"].get("source", "unknown")
        sec = c["metadata"].get("section", "unknown")
        part = c["metadata"].get("part", "")
        pid = f"{src}/{sec}"
        if part:
            pid += f"/p{part}"
        # 去重后缀
        ids.append(f"{pid}#{i}")
    return ids
