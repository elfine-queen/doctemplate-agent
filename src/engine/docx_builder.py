"""Word 模板生成引擎 — 接收 DocumentTemplateSpec，输出 .docx 文件。"""

from pathlib import Path
from typing import Optional
from lxml import etree
from docx import Document
from docx.shared import Pt, Cm, Inches, Emu, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

from src.schemas import (
    DocumentTemplateSpec,
    StyleDefinition,
    TableStyleConfig,
    HeaderFooterConfig,
    AlignmentEnum,
    StyleTypeEnum,
)


# ── 字号磅值对照 ──────────────────────────────────────────
_ALIGNMENT_MAP = {
    AlignmentEnum.LEFT: WD_ALIGN_PARAGRAPH.LEFT,
    AlignmentEnum.CENTER: WD_ALIGN_PARAGRAPH.CENTER,
    AlignmentEnum.RIGHT: WD_ALIGN_PARAGRAPH.RIGHT,
    AlignmentEnum.JUSTIFY: WD_ALIGN_PARAGRAPH.JUSTIFY,
    AlignmentEnum.DISTRIBUTE: WD_ALIGN_PARAGRAPH.DISTRIBUTE,
}

_STYLE_TYPE_MAP = {
    StyleTypeEnum.PARAGRAPH: WD_STYLE_TYPE.PARAGRAPH,
    StyleTypeEnum.CHARACTER: WD_STYLE_TYPE.CHARACTER,
    StyleTypeEnum.TABLE: WD_STYLE_TYPE.TABLE,
}

# Word 内置样式 ID 到 OOXML 枚举名的映射
_BUILTIN_STYLE_MAP = {
    "Normal": "Normal",
    "Heading1": "Heading 1",
    "Heading2": "Heading 2",
    "Heading3": "Heading 3",
    "Heading4": "Heading 4",
    "Heading5": "Heading 5",
    "Heading6": "Heading 6",
    "Heading7": "Heading 7",
    "Heading8": "Heading 8",
    "Heading9": "Heading 9",
    "Caption": "Caption",
}


def build_document(spec: DocumentTemplateSpec, output_dir: str = "output") -> str:
    """主函数：根据规格书生成 Word 文档，返回文件路径。"""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    doc = Document()

    _setup_page(doc, spec.page_setup)
    _apply_normal_style(doc, spec.global_style)
    _apply_heading_styles(doc, spec.heading_styles)

    if spec.caption_style:
        _apply_caption_style(doc, spec.caption_style)
    if spec.reference_style:
        _apply_reference_style(doc, spec.reference_style)
    if spec.table_style and spec.table_style.enabled:
        _apply_table_style(doc, spec.table_style)
    if spec.header_footer:
        _setup_header_footer(doc, spec.header_footer)

    for extra in spec.extra_styles:
        _apply_custom_style(doc, extra)

    filename = f"template_{_sanitize_name(spec.source_description)}.docx"
    output_path = str(Path(output_dir) / filename)
    doc.save(output_path)
    return output_path


def _sanitize_name(desc: str) -> str:
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in desc)
    return safe[:30] or "untitled"


# ── 页面设置 ──────────────────────────────────────────────

def _setup_page(doc: Document, config) -> None:
    for section in doc.sections:
        section.page_width = Cm(config.page_width_cm)
        section.page_height = Cm(config.page_height_cm)
        section.top_margin = Cm(config.margin_top_cm)
        section.bottom_margin = Cm(config.margin_bottom_cm)
        section.left_margin = Cm(config.margin_left_cm)
        section.right_margin = Cm(config.margin_right_cm)
        if config.orientation == "landscape":
            section.orientation = WD_ORIENT.LANDSCAPE


# ── 样式辅助方法 ──────────────────────────────────────────

def _get_builtin_name(style_id: str) -> str:
    return _BUILTIN_STYLE_MAP.get(style_id, style_id)


def _apply_font_to_run_props(rPr, font_config) -> None:
    """将 FontConfig 应用到 w:rPr 元素。

    注意：OOXML 规范要求所有字体属性必须作为 w:rPr 的**子元素**，
    而不是 w:rPr 的直接属性。MS Word 严格遵守此规范，WPS 较为宽松。
    因此此处：1) 仅操作子元素 2) 清除 w:rPr 上的直接属性 3) 清除主题引用。
    """
    _OOML_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    # ── 第一步：清除 w:rPr 上所有非法的直接属性（OOXML 不认这些）──
    for bad_attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs",
                     "w:sz", "w:szCs", "w:b", "w:bCs",
                     "w:i", "w:iCs", "w:u", "w:color"):
        rPr.attrib.pop(qn(bad_attr), None)

    # ── 第二步：操作 w:rFonts 子元素（字体名）──
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = etree.SubElement(rPr, qn("w:rFonts"))

    # 清除所有主题引用（否则 Word 会用主题字体覆盖显式字体）
    for theme_attr in ("w:asciiTheme", "w:eastAsiaTheme", "w:hAnsiTheme",
                       "w:cstheme", "w:bidiTheme"):
        rFonts.attrib.pop(qn(theme_attr), None)

    # 设置显式字体名
    rFonts.set(qn("w:ascii"), font_config.name_ascii)
    rFonts.set(qn("w:hAnsi"), font_config.name_ascii)
    rFonts.set(qn("w:eastAsia"), font_config.name_east_asian)
    rFonts.set(qn("w:cs"), font_config.name_ascii)

    # ── 第三步：w:sz / w:szCs 子元素（字号）──
    sz_half_pt = str(int(font_config.size_pt * 2))
    for tag in ("w:sz", "w:szCs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set(qn("w:val"), sz_half_pt)

    # ── 第四步：w:b / w:bCs 子元素（加粗）──
    val = "1" if font_config.bold else "0"
    for tag in ("w:b", "w:bCs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set(qn("w:val"), val)

    # ── 第五步：w:i / w:iCs 子元素（斜体）──
    val = "1" if font_config.italic else "0"
    for tag in ("w:i", "w:iCs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set(qn("w:val"), val)

    # ── 第六步：w:u 子元素（下划线）──
    u_el = rPr.find(qn("w:u"))
    if font_config.underline:
        if u_el is None:
            u_el = etree.SubElement(rPr, qn("w:u"))
        u_el.set(qn("w:val"), "single")
    elif u_el is not None:
        u_el.set(qn("w:val"), "none")

    # ── 第七步：w:color 子元素（颜色）──
    color_el = rPr.find(qn("w:color"))
    if color_el is None:
        color_el = etree.SubElement(rPr, qn("w:color"))
    # 清除旧的 themeColor / themeShade 等属性
    for bad in ("w:themeColor", "w:themeShade", "w:themeTint"):
        color_el.attrib.pop(qn(bad), None)
    hex_val = (font_config.color_hex or "#000000").lstrip("#")
    color_el.set(qn("w:val"), hex_val.upper())


def _apply_paragraph_format_to_pPr(pPr, fmt) -> None:
    """将 ParagraphFormatConfig 应用到 w:pPr 元素。

    总是显式设置缩进值（即使为 0），以覆盖可能从父样式继承的值。
    """
    jc = pPr.find(qn("w:jc"))
    if jc is None:
        jc = etree.SubElement(pPr, qn("w:jc"))
    alignment = _ALIGNMENT_MAP.get(fmt.alignment, WD_ALIGN_PARAGRAPH.JUSTIFY)
    jc.set(qn("w:val"), alignment.name.lower())

    # 行距
    spacing = pPr.find(qn("w:spacing"))
    if spacing is None:
        spacing = etree.SubElement(pPr, qn("w:spacing"))

    rule_map = {"MULTIPLE": "auto", "EXACTLY": "exact", "AT_LEAST": "atLeast"}
    spacing.set(qn("w:lineRule"), rule_map.get(fmt.line_spacing_rule, "auto"))
    spacing.set(qn("w:line"), str(int(fmt.line_spacing * 240)))

    spacing.set(qn("w:before"), str(int(fmt.space_before_pt * 20)))
    spacing.set(qn("w:after"), str(int(fmt.space_after_pt * 20)))

    # 缩进：总是显式设置以覆盖父样式继承
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = etree.SubElement(pPr, qn("w:ind"))
    # 先删除旧的 w:ind 再重建，确保彻底覆盖继承
    pPr.remove(ind)
    ind = etree.SubElement(pPr, qn("w:ind"))

    first_line_twips = int(fmt.first_line_indent_cm * 567)
    ind.set(qn("w:firstLine"), str(first_line_twips))

    hanging_twips = int(fmt.hanging_indent_cm * 567)
    ind.set(qn("w:hanging"), str(hanging_twips))


def _apply_style_definition(doc: Document, style_def: StyleDefinition) -> None:
    """将 StyleDefinition 应用到一个 Word 内置样式或自定义样式。

    先通过 python-docx 高层 API 设置基本属性（保证 API 可读性），
    再通过 XML 补丁修复主题字体覆盖和中英文字体分离问题。
    """
    builtin_name = _get_builtin_name(style_def.style_id)

    try:
        style = doc.styles[builtin_name]
    except KeyError:
        style = doc.styles.add_style(builtin_name, _STYLE_TYPE_MAP.get(style_def.style_type, WD_STYLE_TYPE.PARAGRAPH))

    # 通过 python-docx API 设置基本属性
    style.font.name = style_def.font.name_ascii
    style.font.size = Pt(style_def.font.size_pt)
    style.font.bold = style_def.font.bold
    style.font.italic = style_def.font.italic
    style.font.underline = style_def.font.underline
    if style_def.font.color_hex:
        hex_color = style_def.font.color_hex.lstrip("#")
        style.font.color.rgb = RGBColor(
            int(hex_color[0:2], 16),
            int(hex_color[2:4], 16),
            int(hex_color[4:6], 16),
        )

    pf = style.paragraph_format
    pf.alignment = _ALIGNMENT_MAP.get(style_def.paragraph_format.alignment, WD_ALIGN_PARAGRAPH.JUSTIFY)
    pf.line_spacing = style_def.paragraph_format.line_spacing
    pf.space_before = Pt(style_def.paragraph_format.space_before_pt)
    pf.space_after = Pt(style_def.paragraph_format.space_after_pt)

    if style_def.paragraph_format.first_line_indent_cm > 0:
        pf.first_line_indent = Cm(style_def.paragraph_format.first_line_indent_cm)

    # XML 补丁：修复 w:rFonts 主题覆盖 + 中英文字体分离 + 段落格式
    _patch_style_xml(style, style_def)


def _patch_style_xml(style, style_def: StyleDefinition) -> None:
    """通过底层 XML 操作实现中英文字体分离和更精细的格式设置。"""
    style_elem = style.element

    # 处理 rPr（字符属性）
    rPr = style_elem.find(qn("w:rPr"))
    if rPr is None:
        rPr = etree.SubElement(style_elem, qn("w:rPr"))
    _apply_font_to_run_props(rPr, style_def.font)

    # 处理 pPr（段落属性）
    pPr = style_elem.find(qn("w:pPr"))
    if pPr is None:
        pPr = etree.Element(qn("w:pPr"))
        style_elem.insert(0, pPr)
    _apply_paragraph_format_to_pPr(pPr, style_def.paragraph_format)

    # 设置后续样式
    if style_def.next_paragraph_style:
        next_name = _get_builtin_name(style_def.next_paragraph_style)
        next_style = pPr.find(qn("w:next"))
        if next_style is None:
            next_style = etree.SubElement(pPr, qn("w:next"))
        next_style.set(qn("w:val"), next_name)


# ── 全局默认样式 ──────────────────────────────────────────

def _apply_normal_style(doc: Document, style_def: StyleDefinition) -> None:
    """修改 Normal 样式 — 用户粘贴纯文本时的兜底样式。"""
    style_def.style_id = "Normal"
    style_def.display_name = style_def.display_name or "正文"
    _apply_style_definition(doc, style_def)


# ── 多级标题样式 + 多级列表绑定 ──────────────────────────

def _apply_heading_styles(doc: Document, headings: list[StyleDefinition]) -> None:
    if not headings:
        return

    for heading_def in headings:
        heading_def.style_type = StyleTypeEnum.PARAGRAPH
        _apply_style_definition(doc, heading_def)

    # 绑定多级列表（标题自动编号）
    headings_with_numbering = [h for h in headings if h.numbering and h.numbering.enabled]
    if headings_with_numbering:
        _bind_multilevel_list(doc, headings_with_numbering)


def _bind_multilevel_list(doc: Document, headings: list[StyleDefinition]) -> None:
    """通过底层 OOXML XML 绑定多级列表编号。"""
    numbering_part = doc.part.numbering_part
    numbering_elem = numbering_part.element

    # 创建 abstractNum
    abstract_num_id = 0
    abstract_elem = etree.SubElement(numbering_elem, qn("w:abstractNum"))
    abstract_elem.set(qn("w:abstractNumId"), str(abstract_num_id))

    # 多级列表链接配置
    lvl_elem = etree.SubElement(abstract_elem, qn("w:multiLevelType"))
    lvl_elem.set(qn("w:val"), "hybridMultilevel")

    for heading in headings:
        level = heading.numbering.level
        # 编号格式代码映射
        fmt_map = {
            "decimal": "decimal",
            "upperRoman": "upperRoman",
            "lowerRoman": "lowerRoman",
            "chineseCounting": "chineseCounting",
            "chineseLegalSimplified": "chineseLegalSimplified",
            "bullet": "bullet",
        }
        num_fmt = fmt_map.get(heading.numbering.num_format.value, "decimal")

        lvl = etree.SubElement(abstract_elem, qn("w:lvl"))
        lvl.set(qn("w:ilvl"), str(level - 1))
        start = etree.SubElement(lvl, qn("w:start"))
        start.set(qn("w:val"), str(heading.numbering.start_at))
        numFmt = etree.SubElement(lvl, qn("w:numFmt"))
        numFmt.set(qn("w:val"), num_fmt)

        # 编号文本模板
        lvlText = etree.SubElement(lvl, qn("w:lvlText"))
        lvlText.set(qn("w:val"), heading.numbering.text_template)
        lvlJc = etree.SubElement(lvl, qn("w:lvlJc"))
        lvlJc.set(qn("w:val"), "left")

        # 缩进设置
        pPr = etree.SubElement(lvl, qn("w:pPr"))
        ind = etree.SubElement(pPr, qn("w:ind"))
        ind.set(qn("w:left"), str(level * 720))   # 左缩进随级别递增
        ind.set(qn("w:hanging"), "360")

    # 创建 num 并绑定到样式
    num_id = 1
    num_elem = etree.SubElement(numbering_elem, qn("w:num"))
    num_elem.set(qn("w:numId"), str(num_id))
    abstract_ref = etree.SubElement(num_elem, qn("w:abstractNumId"))
    abstract_ref.set(qn("w:val"), str(abstract_num_id))

    # 将每个标题样式关联到编号
    for heading in headings:
        builtin_name = _get_builtin_name(heading.style_id)
        style = doc.styles[builtin_name]
        pPr = style.element.find(qn("w:pPr"))
        if pPr is None:
            pPr = etree.SubElement(style.element, qn("w:pPr"))
        numPr = etree.SubElement(pPr, qn("w:numPr"))
        ilvl = etree.SubElement(numPr, qn("w:ilvl"))
        ilvl.set(qn("w:val"), str(heading.numbering.level - 1))
        num_id_elem = etree.SubElement(numPr, qn("w:numId"))
        num_id_elem.set(qn("w:val"), str(num_id))


# ── 题注样式 ──────────────────────────────────────────────

def _apply_caption_style(doc: Document, style_def: StyleDefinition) -> None:
    style_def.style_id = "Caption"
    style_def.display_name = style_def.display_name or "题注"
    _apply_style_definition(doc, style_def)


# ── 参考文献样式 ──────────────────────────────────────────

def _apply_reference_style(doc: Document, style_def: StyleDefinition) -> None:
    """创建 'Reference' 自定义样式，悬挂缩进。"""
    try:
        doc.styles["Reference"]
    except KeyError:
        doc.styles.add_style("Reference", WD_STYLE_TYPE.PARAGRAPH)
    _apply_style_definition(doc, style_def)


# ── 三线表样式 ────────────────────────────────────────────

def _apply_table_style(doc: Document, config: TableStyleConfig) -> None:
    """创建自定义表格样式 'ThreeLineTable'。"""
    try:
        style = doc.styles["ThreeLineTable"]
    except KeyError:
        style = doc.styles.add_style("ThreeLineTable", WD_STYLE_TYPE.TABLE)

    tbl_style = style._element
    tblPr = tbl_style.find(qn("w:tblPr"))
    if tblPr is None:
        tblPr = etree.SubElement(tbl_style, qn("w:tblPr"))

    # 边框
    borders = tblPr.find(qn("w:tblBorders"))
    if borders is not None:
        tblPr.remove(borders)
    borders = etree.SubElement(tblPr, qn("w:tblBorders"))

    _add_border(borders, "top", config.top_line_weight_pt)
    _add_border(borders, "bottom", config.bottom_line_weight_pt)
    _add_border(borders, "insideH", config.header_line_weight_pt)

    if config.no_vertical_borders:
        _add_border(borders, "left", 0)
        _add_border(borders, "right", 0)
        _add_border(borders, "insideV", 0)

    if config.no_interior_horizontal:
        # insideH 已设为栏目线粗细，但实际应仅保留顶线、底线、栏目线（标题行下）
        # 由于 python-docx 限制，这里简化处理
        pass

    # 表头行加粗
    if config.header_row_bold:
        tblLook = tblPr.find(qn("w:tblLook"))
        if tblLook is None:
            tblLook = etree.SubElement(tblPr, qn("w:tblLook"))
        tblLook.set(qn("w:firstRow"), "1")

    # 无 vertical borders
    if config.no_vertical_borders:
        _add_border(borders, "left", 0)
        _add_border(borders, "right", 0)
        _add_border(borders, "insideV", 0)


def _add_border(parent, edge: str, weight_pt: float) -> None:
    """添加单一边框元素，weight 为 0 表示无边框。"""
    border = etree.SubElement(parent, qn(f"w:{edge}"))
    if weight_pt > 0:
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), str(int(weight_pt * 8)))  # 1/8pt 单位
        border.set(qn("w:space"), "0")
        border.set(qn("w:color"), "000000")
    else:
        border.set(qn("w:val"), "none")
        border.set(qn("w:sz"), "0")
        border.set(qn("w:color"), "auto")


# ── 页眉页脚 ──────────────────────────────────────────────

def _setup_header_footer(doc: Document, config: HeaderFooterConfig) -> None:
    for section in doc.sections:
        # 奇偶页不同、首页不同
        sectPr = section._sectPr
        if config.different_first_page:
            titlePg = sectPr.find(qn("w:titlePg"))
            if titlePg is None:
                etree.SubElement(sectPr, qn("w:titlePg"))

        if config.different_odd_even:
            evenAndOddHeaders = sectPr.find(qn("w:evenAndOddHeaders"))
            if evenAndOddHeaders is None:
                etree.SubElement(sectPr, qn("w:evenAndOddHeaders"))

        # 页眉
        if config.header_enabled:
            header = section.header
            header.is_linked_to_previous = False
            _fill_header(header, config)

        # 页脚（页码）
        if config.footer_enabled and config.show_page_number:
            footer = section.footer
            footer.is_linked_to_previous = False
            _fill_footer(footer, config)


def _fill_header(header, config: HeaderFooterConfig) -> None:
    text = config.header_text or ""
    paragraph = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if "{{PAGE}}" in text:
        # 插入 "第 X 页" 格式的域代码
        parts = text.split("{{PAGE}}")
        if parts[0]:
            run = paragraph.add_run(parts[0])
        _add_page_field(paragraph)
        if len(parts) > 1 and parts[1]:
            run = paragraph.add_run(parts[1])
    elif text:
        run = paragraph.add_run(text)

    # 页眉横线
    if config.show_header_line:
        pPr = paragraph._element.get_or_add_pPr()
        pBdr = etree.SubElement(pPr, qn("w:pBdr"))
        bottom = etree.SubElement(pBdr, qn("w:bottom"))
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), str(int(config.header_line_weight_pt * 8)))
        bottom.set(qn("w:space"), "4")
        bottom.set(qn("w:color"), "000000")


def _fill_footer(footer, config: HeaderFooterConfig) -> None:
    text = config.footer_text or ""
    paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()

    pos_map = {
        "CENTER": WD_ALIGN_PARAGRAPH.CENTER,
        "LEFT": WD_ALIGN_PARAGRAPH.LEFT,
        "RIGHT": WD_ALIGN_PARAGRAPH.RIGHT,
    }
    paragraph.alignment = pos_map.get(config.page_number_position.value, WD_ALIGN_PARAGRAPH.CENTER)

    if "{{PAGE}}" in text:
        parts = text.split("{{PAGE}}")
        if parts[0]:
            run = paragraph.add_run(parts[0])
        _add_page_field(paragraph)
        if len(parts) > 1 and parts[1]:
            run = paragraph.add_run(parts[1])
    else:
        _add_page_field(paragraph)


def _add_page_field(paragraph) -> None:
    """插入 PAGE 域代码（Word 页码字段）。"""
    run = paragraph.add_run()
    fldChar_begin = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
    run._element.append(fldChar_begin)
    instrText = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
    run._element.append(instrText)
    fldChar_end = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
    run._element.append(fldChar_end)


# ── 自定义样式 ────────────────────────────────────────────

def _apply_custom_style(doc: Document, style_def: StyleDefinition) -> None:
    """应用用户自定义的额外样式。"""
    try:
        doc.styles[style_def.style_id]
    except KeyError:
        doc.styles.add_style(style_def.style_id, _STYLE_TYPE_MAP.get(style_def.style_type, WD_STYLE_TYPE.PARAGRAPH))
    _apply_style_definition(doc, style_def)
