"""模板预览 — 在生成的空白模板中填入示例文本，供用户直观查看排版效果。"""

from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


# 中文 Lorem Ipsum 示例文本
_DEMO_CONTENT = {
    "heading1": "第一章  绪论",
    "heading2": "第一节  研究背景与意义",
    "heading3": "一、国内外研究现状",
    "body": (
        "随着信息技术的快速发展，人工智能在文档处理领域的应用日益广泛。"
        "本文旨在设计并实现一个基于大语言模型的智能文档模板生成系统，"
        "通过自然语言交互的方式，帮助用户快速创建符合规范的标准文档模板。"
        "该系统采用LangGraph作为Agent编排框架，结合python-docx文档引擎，"
        "实现了从排版需求理解到模板生成的全自动化流程。"
    ),
    "body_extra": (
        "在学术写作和公文处理场景中，格式排版一直是一个耗时且容易出错的环节。"
        "传统的做法是手工设置各级标题、正文字体字号、段落间距、页边距等参数，"
        "或者寻找已有的模板文件进行参考和修改。这些方式效率低下，且难以保证"
        "最终输出的格式严格符合给定的规范要求。"
    ),
    "caption": "图 1-1  系统架构图",
    "reference": "[1] 张三, 李四. 智能文档处理技术综述[J]. 计算机学报, 2024, 47(3): 456-478.",
}


def fill_preview_sample(docx_path: str, output_dir: str = "output") -> str:
    """在 Word 模板中填入示例文本，返回预览文件路径。"""
    path = Path(docx_path)
    if not path.exists():
        raise FileNotFoundError(f"模板文件不存在: {docx_path}")

    doc = Document(str(path))

    _fill_content(doc)
    _add_sample_table(doc)

    preview_name = f"preview_{path.stem}.docx"
    preview_path = str(Path(output_dir) / preview_name)
    doc.save(preview_path)
    return preview_path


def _fill_content(doc: Document) -> None:
    """填入演示内容。若文档为空则添加演示段落。"""
    if doc.paragraphs:
        _fill_existing_paragraphs(doc)
    else:
        _add_demo_paragraphs(doc)


def _fill_existing_paragraphs(doc: Document) -> None:
    """逐段填入演示内容（文档已有段落时）。"""
    body_used = False

    for para in doc.paragraphs:
        style_name = para.style.name if para.style else ""

        if "Heading 1" in style_name or "heading 1" in style_name.lower():
            para.text = _DEMO_CONTENT["heading1"]
            body_used = False
        elif "Heading 2" in style_name or "heading 2" in style_name.lower():
            para.text = _DEMO_CONTENT["heading2"]
            body_used = False
        elif "Heading 3" in style_name or "heading 3" in style_name.lower():
            para.text = _DEMO_CONTENT["heading3"]
            body_used = False
        elif "Caption" in style_name:
            para.text = _DEMO_CONTENT["caption"]
        elif "Reference" in style_name:
            para.text = _DEMO_CONTENT["reference"]
        elif "Normal" in style_name:
            if not body_used:
                para.text = _DEMO_CONTENT["body"]
                body_used = True
            else:
                para.text = _DEMO_CONTENT["body_extra"]


def _add_demo_paragraphs(doc: Document) -> None:
    """文档为空时，用内置样式添加演示段落。"""
    # 一级标题
    h1 = doc.add_paragraph(_DEMO_CONTENT["heading1"])
    try:
        h1.style = doc.styles["Heading 1"]
    except KeyError:
        pass

    # 正文
    body = doc.add_paragraph(_DEMO_CONTENT["body"])
    try:
        body.style = doc.styles["Normal"]
    except KeyError:
        pass

    # 二级标题
    h2 = doc.add_paragraph(_DEMO_CONTENT["heading2"])
    try:
        h2.style = doc.styles["Heading 2"]
    except KeyError:
        pass

    # 正文
    body2 = doc.add_paragraph(_DEMO_CONTENT["body_extra"])
    try:
        body2.style = doc.styles["Normal"]
    except KeyError:
        pass

    # 参考文献
    ref = doc.add_paragraph(_DEMO_CONTENT["reference"])
    try:
        ref.style = doc.styles["Reference"]
    except KeyError:
        pass


def _add_sample_table(doc: Document) -> None:
    """添加三线表示例。"""
    try:
        table_style = doc.styles["ThreeLineTable"]
    except KeyError:
        return

    # 在文档末尾添加表格
    table = doc.add_table(rows=4, cols=4, style="ThreeLineTable")
    headers = ["序号", "方法名称", "准确率", "F1值"]
    data = [
        ["1", "BERT-Base", "89.3%", "87.1%"],
        ["2", "RoBERTa", "91.2%", "89.5%"],
        ["3", "GPT-4", "94.8%", "93.2%"],
    ]

    for i, header in enumerate(headers):
        table.cell(0, i).text = header
        table.cell(0, i).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    for row_idx, row_data in enumerate(data, start=1):
        for col_idx, cell_text in enumerate(row_data):
            table.cell(row_idx, col_idx).text = cell_text
            table.cell(row_idx, col_idx).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    # 表后加题注
    caption_para = doc.add_paragraph(_DEMO_CONTENT["caption"])
    try:
        caption_para.style = doc.styles["Caption"]
    except KeyError:
        pass
