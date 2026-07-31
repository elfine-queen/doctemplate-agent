"""LaTeX 模板生成引擎 — 将 DocumentTemplateSpec 转为 .cls 或完整 .tex 文件。"""

from pathlib import Path
from src.schemas import DocumentTemplateSpec, AlignmentEnum


def build_latex_template(spec: DocumentTemplateSpec, output_dir: str = "output") -> str:
    """根据规格书生成 LaTeX 模板文件，返回文件路径。"""
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    filename = f"template_{_sanitize_name(spec.source_description)}.tex"
    output_path = str(Path(output_dir) / filename)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(_generate_preamble(spec))
        f.write("\n\\begin{document}\n\n")
        f.write(_generate_demo_content(spec))
        f.write("\n\\end{document}\n")

    return output_path


def _sanitize_name(desc: str) -> str:
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in desc)
    return safe[:30] or "untitled"


def _generate_preamble(spec: DocumentTemplateSpec) -> str:
    lines = []
    lines.append("% 自动生成的 LaTeX 文档模板")
    lines.append(f"% 来源: {spec.source_description}")
    lines.append(f"% 生成时间: {spec.generated_at.isoformat()}")
    lines.append("")

    # 文档类
    doc_class = "ctexart"  # 中文支持
    font_size = _size_to_latex(spec.global_style.font.size_pt)
    lines.append(f"\\documentclass[{font_size}, a4paper]{{{doc_class}}}")
    lines.append("")

    # 页面设置
    ps = spec.page_setup
    lines.append("% 页面设置")
    lines.append("\\usepackage[")
    lines.append(f"  top={ps.margin_top_cm}cm,")
    lines.append(f"  bottom={ps.margin_bottom_cm}cm,")
    lines.append(f"  left={ps.margin_left_cm}cm,")
    lines.append(f"  right={ps.margin_right_cm}cm")
    lines.append("]{geometry}")
    lines.append("")

    # 字体设置
    gs = spec.global_style
    lines.append("% 全局字体")
    lines.append(f"\\setCJKmainfont{{{gs.font.name_east_asian}}}")
    lines.append("")

    # 标题样式
    if spec.heading_styles:
        lines.append("% 标题样式")
        lines.append("\\usepackage{titlesec}")
        for h in spec.heading_styles:
            level = int(h.style_id.replace("Heading", "")) if h.style_id.startswith("Heading") else 1
            cmd_map = {1: "section", 2: "subsection", 3: "subsubsection"}
            cmd = cmd_map.get(level, "section")
            fmt = _alignment_to_latex(h.paragraph_format.alignment)

            lines.append(
                f"\\titleformat{{\\{cmd}}}"
                f"{{\\fontsize{{{h.font.size_pt}pt}}{{{h.paragraph_format.line_spacing * h.font.size_pt}pt}}"
                f"\\bfseries}}{{\\the{cmd}}}{{1em}}{{}}"
            )
        lines.append("")

    # 行距
    lines.append("% 行距")
    lines.append(f"\\linespread{{{spec.global_style.paragraph_format.line_spacing}}}")
    lines.append("")

    # 参考文献
    if spec.reference_style:
        lines.append("% 参考文献")
        lines.append("\\usepackage[backend=biber]{biblatex}")
        lines.append("")

    # 页眉页脚
    if spec.header_footer and spec.header_footer.show_page_number:
        lines.append("% 页眉页脚")
        lines.append("\\usepackage{fancyhdr}")
        lines.append("\\pagestyle{fancy}")
        lines.append("")

    content = "\n".join(lines)
    return content


def _generate_demo_content(spec: DocumentTemplateSpec) -> str:
    """生成演示内容，展示各级标题和正文格式。"""
    lines = []

    lines.append("% ===== 演示内容 =====\n")

    if spec.heading_styles:
        lines.append("\\tableofcontents")
        lines.append("\\newpage\n")

    for h in spec.heading_styles:
        level = int(h.style_id.replace("Heading", "")) if h.style_id.startswith("Heading") else 1
        cmd = {1: "section", 2: "subsection", 3: "subsubsection"}.get(level, "section")
        label = h.display_name or f"标题{level}"
        lines.append(f"\\{cmd}{{{label}}}")
        lines.append(f"这是{label}下的正文内容。此处应填入对应的正文内容，格式将自动套用。")
        lines.append("")

    # 参考文献区域
    if spec.reference_style:
        lines.append("\\section*{参考文献}")
        lines.append("\\begin{thebibliography}{99}")
        lines.append("\\bibitem{ref1} 示例参考文献条目一。")
        lines.append("\\bibitem{ref2} 示例参考文献条目二。")
        lines.append("\\end{thebibliography}")

    return "\n".join(lines)


def _size_to_latex(size_pt: float) -> str:
    if size_pt >= 16:
        return "12pt"  # LaTeX book/report 支持 10/11/12pt
    elif size_pt >= 12:
        return "11pt"
    return "10pt"


def _alignment_to_latex(alignment: AlignmentEnum) -> str:
    mapping = {
        AlignmentEnum.LEFT: "\\raggedright",
        AlignmentEnum.CENTER: "\\centering",
        AlignmentEnum.RIGHT: "\\raggedleft",
        AlignmentEnum.JUSTIFY: "",
    }
    return mapping.get(alignment, "")
