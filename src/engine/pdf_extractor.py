"""PDF 文本提取 — pdfplumber 主提取，PyMuPDF 辅助结构信息。"""

from pathlib import Path


def extract_text_from_pdf(file_path: str) -> str:
    """从 PDF 文件提取纯文本内容。"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF 文件不存在: {file_path}")

    text = _extract_with_pdfplumber(path)
    if not text.strip():
        text = _extract_with_pymupdf_fallback(path)

    return text.strip()


def _extract_with_pdfplumber(path: Path) -> str:
    """使用 pdfplumber 提取文本（含表格文本）。"""
    import pdfplumber

    parts = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                parts.append(page_text)

            # 提取表格内容
            tables = page.extract_tables()
            for table in tables:
                if table:
                    for row in table:
                        row_text = " | ".join(
                            str(cell) if cell else "" for cell in row
                        )
                        parts.append(row_text)

    return "\n\n".join(parts)


def _extract_with_pymupdf_fallback(path: Path) -> str:
    """PyMuPDF 降级提取 — 用于 pdfplumber 无法处理的场景。"""
    import fitz  # PyMuPDF

    parts = []
    doc = fitz.open(str(path))
    for page in doc:
        text = page.get_text()
        if text:
            parts.append(text)
    doc.close()
    return "\n\n".join(parts)
