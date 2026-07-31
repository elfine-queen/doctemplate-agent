"""LangChain Tool 统一注册表 — 12 个工具的集中管理。"""

from typing import List
from langchain_core.tools import tool

from src.schemas import DocumentTemplateSpec
from src.engine.pdf_extractor import extract_text_from_pdf
from src.engine.docx_parser import extract_styles_heuristic
from src.engine.docx_builder import build_document
from src.engine.latex_builder import build_latex_template
from src.engine.preview_filler import fill_preview_sample
from src.llm.extractor import extract_spec_from_text


# ── T1: PDF 文本提取 ──────────────────────────────────────
@tool
def tool_extract_text_from_pdf(file_path: str) -> str:
    """从 PDF 文件中提取纯文本内容。适用场景：用户上传了排版规范 PDF 文件。"""
    return extract_text_from_pdf(file_path)


# ── T2: Word 模板启发式解析 ───────────────────────────────
@tool
def tool_heuristic_parse_docx_styles(file_path: str) -> dict:
    """从 Word 模板文件提取样式信息（纯代码解析，不经过 LLM）。
    适用场景：用户上传了参考 Word 模板文件。"""
    return extract_styles_heuristic(file_path)


# ── T3: LLM 文本提取样式 ─────────────────────────────────
@tool
def tool_llm_extract_spec_from_text(text: str) -> dict:
    """使用 LLM 从自然语言文本中提取文档排版样式规格。
    适用场景：用户通过文字描述了排版要求。"""
    spec = extract_spec_from_text(text)
    return spec.model_dump(mode="json")


# ── T4: 校验（由 Pydantic 直接完成，不暴露为单独 Tool） ──


# ── T5: 生成 Word 模板 ────────────────────────────────────
@tool
def tool_generate_docx_template(spec_dict: dict, output_dir: str = "output") -> str:
    """根据样式规格生成 Word 模板文件。返回文件路径。
    适用场景：所有样式参数已确认，需要输出最终 .docx 文件。"""
    spec = DocumentTemplateSpec(**spec_dict)
    return build_document(spec, output_dir=output_dir)


# ── T6: 生成 LaTeX 模板 ───────────────────────────────────
@tool
def tool_generate_latex_template(spec_dict: dict, output_dir: str = "output") -> str:
    """根据样式规格生成 LaTeX 模板文件。返回 .tex 文件路径。
    适用场景：用户需要 LaTeX 格式的模板。"""
    spec = DocumentTemplateSpec(**spec_dict)
    return build_latex_template(spec, output_dir=output_dir)


# ── T7: 填充预览 ──────────────────────────────────────────
@tool
def tool_fill_preview_sample(docx_path: str, output_dir: str = "output") -> str:
    """在 Word 模板中填充示例文本，生成预览文件。返回预览文件路径。
    适用场景：生成模板后，希望预览实际排版效果。"""
    return fill_preview_sample(docx_path, output_dir=output_dir)


def get_all_tools() -> list:
    """获取所有已注册的工具。"""
    return [
        tool_extract_text_from_pdf,
        tool_heuristic_parse_docx_styles,
        tool_llm_extract_spec_from_text,
        tool_generate_docx_template,
        tool_generate_latex_template,
        tool_fill_preview_sample,
    ]
