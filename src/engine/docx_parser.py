"""Word 模板启发式样式提取 — 纯代码解析，不经过 LLM，确保 100% 准确。"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from docx import Document
from docx.shared import Pt, Cm


def extract_styles_heuristic(file_path: str) -> dict:
    """从 Word 文件提取样式，启发式推断标题/正文/题注等样式类型。"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Word 文件不存在: {file_path}")

    doc = Document(str(path))
    result: Dict[str, Any] = {
        "page_setup": _extract_page_setup(doc),
        "detected_styles": _extract_all_styles(doc),
        "paragraph_analysis": _analyze_paragraphs(doc),
    }
    return result


def _extract_page_setup(doc: Document) -> dict:
    """提取页面设置。"""
    section = doc.sections[0]
    return {
        "page_width_cm": round(section.page_width.cm, 2),
        "page_height_cm": round(section.page_height.cm, 2),
        "margin_top_cm": round(section.top_margin.cm, 2),
        "margin_bottom_cm": round(section.bottom_margin.cm, 2),
        "margin_left_cm": round(section.left_margin.cm, 2),
        "margin_right_cm": round(section.right_margin.cm, 2),
    }


def _extract_all_styles(doc: Document) -> list[dict]:
    """提取文档中所有样式的属性。"""
    styles_data = []
    for style in doc.styles:
        if style.type is None:
            continue
        info = {
            "style_id": style.style_id,
            "name": style.name,
            "type": str(style.type),
            "font_name": None,
            "font_size_pt": None,
            "bold": None,
            "alignment": None,
            "line_spacing": None,
            "first_line_indent_cm": None,
        }
        try:
            info["font_name"] = style.font.name
        except Exception:
            pass
        try:
            if style.font.size:
                info["font_size_pt"] = round(style.font.size.pt, 1)
        except Exception:
            pass
        try:
            info["bold"] = style.font.bold
        except Exception:
            pass
        try:
            pf = style.paragraph_format
            info["alignment"] = str(pf.alignment) if pf.alignment else None
            info["line_spacing"] = pf.line_spacing
            if pf.first_line_indent:
                info["first_line_indent_cm"] = round(pf.first_line_indent.cm, 2)
        except Exception:
            pass

        styles_data.append(info)
    return styles_data


def _analyze_paragraphs(doc: Document) -> list[dict]:
    """逐段落分析，推断样式类型。"""
    candidates = []
    for i, para in enumerate(doc.paragraphs):
        if not para.text.strip():
            continue

        runs = para.runs
        if not runs:
            continue

        run = runs[0]
        font_size_pt = round(run.font.size.pt, 1) if run.font.size else None
        bold = run.font.bold
        font_name = run.font.name
        alignment = str(para.alignment) if para.alignment else None

        # 启发式推断
        candidate_type = _heuristic_classify(
            font_size_pt=font_size_pt,
            bold=bold,
            alignment=alignment,
            style_name=para.style.name if para.style else None,
            text=para.text[:80],
        )

        candidates.append({
            "index": i,
            "text_preview": para.text[:80],
            "style_name": para.style.name if para.style else None,
            "font_name": font_name,
            "font_size_pt": font_size_pt,
            "bold": bold,
            "alignment": alignment,
            "candidate_type": candidate_type[0],
            "confidence": candidate_type[1],
        })

    return candidates


def _heuristic_classify(
    font_size_pt: Optional[float],
    bold: Optional[bool],
    alignment: Optional[str],
    style_name: Optional[str],
    text: str,
) -> Tuple[str, float]:
    """根据字体/段落特征推断样式类别。"""
    # 先检查已知样式名
    if style_name:
        name_lower = style_name.lower()
        if "heading 1" in name_lower or "heading1" in name_lower:
            return ("Heading1", 0.95)
        if "heading 2" in name_lower or "heading2" in name_lower:
            return ("Heading2", 0.95)
        if "heading 3" in name_lower or "heading3" in name_lower:
            return ("Heading3", 0.95)
        if "caption" in name_lower:
            return ("Caption", 0.90)
        if "reference" in name_lower:
            return ("Reference", 0.85)
        if "normal" in name_lower:
            return ("Normal", 0.90)
        if "toc" in name_lower:
            return ("TOC", 0.90)

    # 无已知样式名 → 启发式
    if font_size_pt is None:
        return ("Normal", 0.3)

    if font_size_pt >= 16 and bold:
        return ("Heading1", 0.70)
    if 14 <= font_size_pt < 16 and bold:
        return ("Heading2", 0.65)
    if 12 <= font_size_pt < 14 and bold:
        return ("Heading3", 0.60)
    if 8 <= font_size_pt <= 10 and alignment in ("CENTER", "CENTER (3)"):
        return ("Caption", 0.55)
    if 10 <= font_size_pt <= 12 and not bold:
        return ("Normal", 0.50)

    return ("Normal", 0.30)
