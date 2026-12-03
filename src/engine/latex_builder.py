r"""LaTeX 模板生成引擎 — 将 DocumentTemplateSpec 转为高保真 .tex 模板。

保真度设计（与 Word 端对等）：
- 字号：中文字号映射 ctex \zihao 命令（三号→\zihao{3}），非标准磅值用 \fontsize
- 行距：setspace 宏包 \setstretch（不污染全文档的 \linespread 已弃用）
- 首行缩进：indentfirst 宏包 + \parindent 精确到厘米
- 标题：titlesec 完整参数（字号/对齐/加粗/段前段后间距）
- 三线表：booktabs，线宽取自 TableStyleConfig
- 题注：caption 宏包
- 页眉页脚：fancyhdr，支持页眉横线、页码位置、奇偶页不同
"""

from pathlib import Path
from src.schemas import DocumentTemplateSpec, AlignmentEnum


# ── 中文字号（磅）→ ctex \zihao 参数 ──────────────────────
_ZIHAO_MAP = {
    42.0: "0",    # 初号
    36.0: "-0",   # 小初
    26.0: "1",    # 一号
    24.0: "-1",   # 小一
    22.0: "2",    # 二号
    18.0: "-2",   # 小二
    16.0: "3",    # 三号
    15.0: "-3",   # 小三
    14.0: "4",    # 四号
    12.0: "-4",   # 小四
    10.5: "5",    # 五号
    9.0: "-5",    # 小五
    7.5: "6",     # 六号
    6.5: "-6",    # 小六
    5.5: "7",     # 七号
    5.0: "-7",    # 小七
}

# ── 常用中文字体 → ctex 字体命令 ──────────────────────────
_CJK_FONT_CMD = {
    "宋体": "\\songti",
    "黑体": "\\heiti",
    "楷体": "\\kaishu",
    "仿宋": "\\fangsong",
}

# ── 对齐 → titlesec 对齐命令 ──────────────────────────────
_TITLESEC_ALIGN = {
    AlignmentEnum.LEFT: "\\filright",
    AlignmentEnum.CENTER: "\\filcenter",
    AlignmentEnum.RIGHT: "\\filleft",
    AlignmentEnum.JUSTIFY: "\\filright",
    AlignmentEnum.DISTRIBUTE: "\\filright",
}

_HEADING_CMD = {1: "section", 2: "subsection", 3: "subsubsection"}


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


def _size_cmd(size_pt: float, line_spacing: float = 1.3) -> str:
    """字号命令：标准中文字号用 \\zihao，其他磅值用 \\fontsize。"""
    zihao = _ZIHAO_MAP.get(float(size_pt))
    if zihao is not None:
        return f"\\zihao{{{zihao}}}"
    return f"\\fontsize{{{size_pt}pt}}{{{round(size_pt * line_spacing, 1)}pt}}\\selectfont"


def _cjk_font_cmd(font_name: str) -> str:
    """中文字体命令：常用字体用 ctex 命令，其他字体用 xeCJK 的 \\CJKfontspec 即时指定。"""
    cmd = _CJK_FONT_CMD.get(font_name)
    if cmd:
        return cmd
    return f"\\CJKfontspec{{{font_name}}}"


def _font_spec_cmd(font, line_spacing: float = 1.3) -> str:
    """组合字体命令：中文字体 + 字号 + 加粗。"""
    parts = [_cjk_font_cmd(font.name_east_asian), _size_cmd(font.size_pt, line_spacing)]
    if font.bold:
        parts.append("\\bfseries")
    if font.italic:
        parts.append("\\itshape")
    return "".join(parts)


# ── 导言区 ────────────────────────────────────────────────

def _generate_preamble(spec: DocumentTemplateSpec) -> str:
    lines = []
    lines.append("% 自动生成的 LaTeX 文档模板（需 XeLaTeX 编译）")
    lines.append(f"% 来源: {spec.source_description}")
    lines.append(f"% 生成时间: {spec.generated_at.isoformat()}")
    lines.append("")

    gs = spec.global_style
    ps = spec.page_setup

    # 文档类：ctexart 支持中文，基础字号取最接近的 10/11/12pt
    base_size = _base_documentclass_size(gs.font.size_pt)
    twoside = ", twoside" if (
        spec.header_footer and spec.header_footer.different_odd_even
    ) else ""
    lines.append(f"\\documentclass[{base_size}, a4paper{twoside}]{{ctexart}}")
    lines.append("")

    # 页面设置
    lines.append("% ── 页面设置 ──")
    landscape = ps.orientation == "landscape"
    geom_opts = [
        f"paperwidth={ps.page_width_cm}cm",
        f"paperheight={ps.page_height_cm}cm",
        f"top={ps.margin_top_cm}cm",
        f"bottom={ps.margin_bottom_cm}cm",
        f"left={ps.margin_left_cm}cm",
        f"right={ps.margin_right_cm}cm",
    ]
    if landscape:
        geom_opts.append("landscape")
    lines.append("\\usepackage[")
    lines.append(",\n".join(f"  {o}" for o in geom_opts))
    lines.append("]{geometry}")
    lines.append("")

    # 全局字体
    lines.append("% ── 全局字体 ──")
    lines.append(f"\\setCJKmainfont{{{gs.font.name_east_asian}}}")
    lines.append(f"\\setmainfont{{{gs.font.name_ascii}}}")
    # documentclass 基础字号只有 10/11/12pt 三档，正文精确字号在文档开始处强制设定
    global_font_cmd = _font_spec_cmd(gs.font, gs.paragraph_format.line_spacing)
    lines.append(f"\\AtBeginDocument{{{global_font_cmd}}}")
    lines.append("")

    # 行距（setspace，不影响浮动体与脚注）
    spacing = gs.paragraph_format.line_spacing
    lines.append("% ── 行距 ──")
    lines.append("\\usepackage{setspace}")
    lines.append(f"\\setstretch{{{spacing}}}")
    lines.append("")

    # 首行缩进
    indent_cm = gs.paragraph_format.first_line_indent_cm
    lines.append("% ── 段落缩进 ──")
    if indent_cm > 0:
        lines.append("\\usepackage{indentfirst}  % 章节首段也缩进")
        lines.append(f"\\setlength{{\\parindent}}{{{indent_cm}cm}}")
    else:
        lines.append("\\setlength{\\parindent}{0pt}")
    lines.append("")

    # 标题样式
    if spec.heading_styles:
        lines.append("% ── 标题样式 ──")
        lines.append("\\usepackage{titlesec}")
        for h in spec.heading_styles:
            level = _heading_level(h.style_id)
            cmd = _HEADING_CMD.get(level, "section")
            align = _TITLESEC_ALIGN.get(h.paragraph_format.alignment, "\\filright")
            font_cmd = _font_spec_cmd(h.font, h.paragraph_format.line_spacing)
            before = h.paragraph_format.space_before_pt
            after = h.paragraph_format.space_after_pt

            lines.append(
                f"\\titleformat{{\\{cmd}}}"
                f"{{{align}{font_cmd}}}"
                f"{{\\the{cmd}}}"
                f"{{1em}}"
                f"{{}}"
            )
            lines.append(
                f"\\titlespacing*{{\\{cmd}}}"
                f"{{0pt}}{{{before}pt}}{{{after}pt}}"
            )
        lines.append("")

    # 题注
    if spec.caption_style:
        cap = spec.caption_style
        lines.append("% ── 题注 ──")
        cap_font = _size_cmd(cap.font.size_pt)
        cap_align = _caption_align_option(cap.paragraph_format.alignment)
        bold = ",labelfont=bf" if cap.font.bold else ""
        lines.append(f"\\usepackage[font={{{cap_font}}}{bold}, justification={cap_align}]{{caption}}")
        lines.append("")

    # 三线表
    if spec.table_style and spec.table_style.enabled:
        ts = spec.table_style
        lines.append("% ── 三线表（booktabs）──")
        lines.append("\\usepackage{booktabs}")
        lines.append(f"\\setlength{{\\heavyrulewidth}}{{{ts.top_line_weight_pt}pt}}   % 顶线/底线")
        lines.append(f"\\setlength{{\\lightrulewidth}}{{{ts.header_line_weight_pt}pt}}   % 栏目线")
        lines.append(f"\\setlength{{\\cmidrulewidth}}{{{ts.header_line_weight_pt}pt}}")
        lines.append("")

    # 页眉页脚
    if spec.header_footer:
        hf = spec.header_footer
        lines.append("% ── 页眉页脚 ──")
        lines.append("\\usepackage{fancyhdr}")
        lines.append("\\pagestyle{fancy}")
        lines.append("\\fancyhf{}  % 清空默认")
        if hf.header_enabled and hf.header_text:
            header_text = hf.header_text.replace("{{PAGE}}", "\\thepage")
            if hf.different_odd_even:
                lines.append(f"\\fancyhead[CE]{{{header_text}}}")
                lines.append(f"\\fancyhead[CO]{{{header_text}}}")
            else:
                lines.append(f"\\fancyhead[C]{{{header_text}}}")
        if hf.show_page_number:
            pos = hf.page_number_position.value
            lines.append(f"\\fancyfoot[{pos[0]}]{{\\thepage}}  % 页码位置: {pos}")
        rule_pt = hf.header_line_weight_pt if hf.show_header_line else 0.0
        lines.append(f"\\renewcommand{{\\headrulewidth}}{{{rule_pt}pt}}")
        if hf.different_first_page:
            lines.append("\\fancypagestyle{plain}{\\fancyhf{}\\renewcommand{\\headrulewidth}{0pt}}")
        lines.append("")

    return "\n".join(lines)


def _base_documentclass_size(size_pt: float) -> str:
    """ctexart 基础字号只支持 10/11/12pt，取最近值（精确字号由 \\zihao 控制）。"""
    if size_pt >= 11.5:
        return "12pt"
    if size_pt >= 10.5:
        return "11pt"
    return "10pt"


def _heading_level(style_id: str) -> int:
    if style_id.startswith("Heading"):
        try:
            return int(style_id.replace("Heading", ""))
        except ValueError:
            pass
    return 1


def _caption_align_option(alignment: AlignmentEnum) -> str:
    return {
        AlignmentEnum.CENTER: "centered",
        AlignmentEnum.LEFT: "raggedright",
        AlignmentEnum.RIGHT: "raggedleft",
        AlignmentEnum.JUSTIFY: "justified",
        AlignmentEnum.DISTRIBUTE: "justified",
    }.get(alignment, "centered")


# ── 演示内容 ──────────────────────────────────────────────

def _generate_demo_content(spec: DocumentTemplateSpec) -> str:
    """生成演示内容，展示各级标题、正文、三线表、题注与参考文献格式。"""
    lines = []

    lines.append("% ===== 演示内容（可删除，替换为正文） =====\n")

    if spec.heading_styles:
        lines.append("\\tableofcontents")
        lines.append("\\newpage\n")

    body_demo = (
        "这是正文演示段落。此处的字体、字号、行距和首行缩进均按照模板规格自动生效，"
        "无需手工设置。将此段替换为你的实际内容即可。"
    )

    for h in spec.heading_styles:
        level = _heading_level(h.style_id)
        cmd = _HEADING_CMD.get(level, "section")
        label = h.display_name or f"标题{level}"
        lines.append(f"\\{cmd}{{{label}}}")
        lines.append(body_demo)
        lines.append("")

    # 三线表演示
    if spec.table_style and spec.table_style.enabled:
        lines.append("% 三线表演示")
        lines.append("\\begin{table}[htbp]")
        lines.append("  \\centering")
        if spec.caption_style:
            lines.append("  \\caption{三线表示例}")
        lines.append("  \\begin{tabular}{ccc}")
        lines.append("    \\toprule")
        lines.append("    方法 & 准确率 & F1值 \\\\")
        lines.append("    \\midrule")
        lines.append("    方法A & 89.3\\% & 87.1\\% \\\\")
        lines.append("    方法B & 91.2\\% & 89.5\\% \\\\")
        lines.append("    \\bottomrule")
        lines.append("  \\end{tabular}")
        lines.append("\\end{table}")
        lines.append("")

    # 参考文献演示
    if spec.reference_style:
        ref = spec.reference_style
        hang_cm = ref.paragraph_format.hanging_indent_cm
        lines.append("% 参考文献（悬挂缩进）")
        lines.append("\\begin{thebibliography}{99}")
        if hang_cm > 0:
            lines.append(f"\\setlength{{\\itemindent}}{{-{hang_cm}cm}}")
            lines.append(f"\\setlength{{\\leftmargin}}{{{hang_cm}cm}}")
        lines.append("\\bibitem{ref1} 张三, 李四. 智能文档处理技术综述[J]. 计算机学报, 2024, 47(3): 456-478.")
        lines.append("\\bibitem{ref2} 王五. 排版自动化研究[D]. 北京: 清华大学, 2023.")
        lines.append("\\end{thebibliography}")

    return "\n".join(lines)
