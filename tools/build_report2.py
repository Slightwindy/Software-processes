# -*- coding: utf-8 -*-
"""在课程模板原文件之上生成报告：
   成绩单页 / 作业内容页（变更记录 + 评分标准）保持模板原样，只填内容；
   之后追加「目录」与「正文」两节，按模版说明设置字体字号与页边距。
"""
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ROOT = os.path.abspath(os.path.join(HERE, ".."))
TEMPLATE = os.path.join(ROOT, "20260920.软件工程作业成绩单.docx")
OUT = os.path.join(ROOT, "宿舍智造局-软件工程作业报告.docx")

SONG = "宋体"
HEI = "黑体"
TNR = "Times New Roman"
YAHEI = "微软雅黑"

TEAM = [
    ("龚泽涛", "20241182", "系统架构与宿舍管理开发", "系统架构、宿舍与成员管理、数据持久化、系统集成。"),
    ("包函睿", "20243982", "前端架构与交互开发", "前端架构、页面渲染、交互组件、移动端原型设计。"),
    ("胡馨元", "20241571", "宿舍投票与软件质量保障", "宿舍投票、计票与结算逻辑、接口测试、缺陷分析。"),
    ("姚聚琰", "20241138", "需求建模与场景配方开发", "需求建模、场景配方模型、场景编辑与校验、用例设计。"),
    ("赵敏", "20241292", "虚拟设备与场景执行引擎开发", "虚拟设备管理、场景执行引擎、状态建模、类图与ER图。"),
    ("张轩睿", "20240830", "场景集市与宿舍拼团开发", "场景集市、配方导入与去重、拼团判定、订单生成。"),
]
SELF_SCORE = ["97", "94", "94", "94", "95", "95"]
CONTRIB = ["A", "A", "A", "A", "A", "A"]

CHANGE_ROWS = [
    ["2026/09/20", "1.0", "初始版本：确定选题与产品定位", "龚泽涛"],
    ["2026/10/05", "1.1", "需求：补充用户角色与使用场景", "姚聚琰"],
    ["2026/10/12", "1.2", "需求：新增需求列表与用例规约", "姚聚琰"],
    ["2026/10/19", "1.3", "需求：补充非功能需求和数据来源", "胡馨元"],
    ["2026/10/26", "1.4", "概要设计：总体架构与模块划分", "龚泽涛"],
    ["2026/11/02", "1.5", "概要设计：场景导入、拼团顺序图及订单状态图", "张轩睿"],
    ["2026/11/02", "1.6", "概要设计：顺序图、ER 图与表结构", "赵敏"],
    ["2026/11/09", "1.7", "详细设计：场景引擎与投票", "包函睿"],
    ["2026/11/09", "1.8", "详细设计：场景集市、导入去重及拼团订单", "张轩睿"],
    ["2026/11/15", "1.9", "详细设计：替换为真实运行截图", "包函睿"],
    ["2026/11/18", "1.10", "附录：分工、讨论记录与工具说明", "张轩睿"],
    ["2026/11/20", "2.0", "终稿：核对图表编号与目录页码", "龚泽涛"],
]


# --------------------------------------------------------------- 基础工具
def set_run_font(run, ascii_font=SONG, ea_font=SONG, size=12, bold=False, color=None):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), ea_font)


def style_font(style, ascii_font, ea_font, size, bold=False, color=None):
    style.font.name = ascii_font
    style.font.size = Pt(size)
    style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), ea_font)
    # 清除主题字体，避免 Word 用主题字体覆盖
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rFonts.get(qn(attr)) is not None:
            del rFonts.attrib[qn(attr)]


def para_border_bottom(par, sz=6, color="808080"):
    pPr = par._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)


def add_page_number(par):
    run = par.add_run()
    for kind, text in (("begin", None), ("instr", " PAGE "), ("separate", None),
                       ("text", "1"), ("end", None)):
        if kind == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        elif kind == "text":
            el = OxmlElement("w:t")
            el.text = text
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        run._r.append(el)
    set_run_font(run, TNR, SONG, 10.5)


def set_page_numbering(section, start=None, fmt=None):
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))
    if fmt is not None:
        pgNumType.set(qn("w:fmt"), fmt)


def set_cell_border(cell, edge, sz=8, color="000000"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    el = borders.find(qn(f"w:{edge}"))
    if el is None:
        el = OxmlElement(f"w:{edge}")
        borders.append(el)
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), color)


def put_cell(cell, text, size=10.5, bold=False, align="center", ea=SONG, ascii_font=TNR):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = {"center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    pf = p.paragraph_format
    pf.space_before = Pt(1)
    pf.space_after = Pt(1)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.first_line_indent = Pt(0)
    if text:
        run = p.add_run(str(text))
        set_run_font(run, ascii_font, ea, size, bold)


def three_line_table(doc, header, rows, widths, size=10.5, head_size=10.5,
                     align=None, caption=None):
    n_cols = len(header)
    table = doc.add_table(rows=1 + len(rows), cols=n_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr

    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    for i, w in enumerate(widths):
        table.columns[i].width = Cm(w)

    borders = OxmlElement("w:tblBorders")
    for edge, sz in (("top", 12), ("bottom", 12), ("left", 0), ("right", 0),
                     ("insideH", 0), ("insideV", 0)):
        el = OxmlElement(f"w:{edge}")
        if sz:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        else:
            el.set(qn("w:val"), "none")
            el.set(qn("w:sz"), "0")
        borders.append(el)
    tblPr.append(borders)

    mar = OxmlElement("w:tblCellMar")
    for edge, w in (("top", 40), ("left", 80), ("bottom", 40), ("right", 80)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(w))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)

    align = align or ["center"] * n_cols
    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for row in table.rows:
        rp = row._tr.get_or_add_trPr()
        rp.append(OxmlElement("w:cantSplit"))

    for i, h in enumerate(header):
        cell = table.rows[0].cells[i]
        cell.width = Cm(widths[i])
        put_cell(cell, h, size=head_size, bold=True)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_border(cell, "bottom", sz=6)
        for cp in cell.paragraphs:
            cp.paragraph_format.keep_with_next = True

    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = table.rows[r_i + 1].cells[c_i]
            cell.width = Cm(widths[c_i])
            put_cell(cell, val, size=size, align=align[c_i])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    # 小表整体保持同页；大表允许跨页，但表头不能单独留在页尾
    keep_all = len(rows) <= 6
    rows_to_keep = table.rows[:-1] if keep_all else table.rows[:1]
    for row in rows_to_keep:
        for cell in row.cells:
            for cp in cell.paragraphs:
                cp.paragraph_format.keep_with_next = True

    if caption:
        p = doc.add_paragraph(style="TableCaption")
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(caption)
        set_run_font(run, TNR, SONG, 10.5)
        table._tbl.addprevious(p._p)
    return table


def add_figure(doc, path, width_cm, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.add_run().add_picture(os.path.join(ROOT, path), width=Cm(width_cm))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(0)
    cap.paragraph_format.space_after = Pt(10)
    cap.paragraph_format.first_line_indent = Pt(0)
    cap.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    run = cap.add_run(caption)
    set_run_font(run, TNR, SONG, 10.5)


def add_figure_row(doc, items, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    for idx, (path, w) in enumerate(items):
        run = p.add_run()
        run.add_picture(os.path.join(ROOT, path), width=Cm(w))
        if idx < len(items) - 1:
            gap = p.add_run("  ")
            set_run_font(gap, TNR, SONG, 10)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(0)
    cap.paragraph_format.space_after = Pt(12)
    cap.paragraph_format.first_line_indent = Pt(0)
    cap.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    run = cap.add_run(caption)
    set_run_font(run, TNR, SONG, 10.5)


# --------------------------------------------------------------- 模板页填写
def fill_grade_sheet(doc):
    t = doc.tables[0]
    put_cell(t.cell(0, 2), "码到成功小组（6 人）", 11, ea=YAHEI)
    put_cell(t.cell(0, 6), "宿舍智造局——虚拟智慧宿舍场景集市与拼团平台", 10.5, True, ea=YAHEI)
    for i, (name, no, role, work) in enumerate(TEAM):
        put_cell(t.cell(3, 2 + i), no, 10.5, ea=YAHEI)
        put_cell(t.cell(4, 2 + i), name, 10.5, ea=YAHEI)
        put_cell(t.cell(5, 2 + i), work, 8, align="left", ea=YAHEI)
        put_cell(t.cell(6, 2 + i), CONTRIB[i], 10.5, ea=YAHEI)
        put_cell(t.cell(7, 2 + i), SELF_SCORE[i], 10.5, ea=YAHEI)

    # 压缩两处行高，保证成绩单保持 1 页（与模板“保持1页”的要求一致）
    for row, hcm in ((2, 4.5), (5, 7.0)):
        trPr = t.rows[row]._tr.trPr
        el = trPr.find(qn("w:trHeight"))
        if el is not None:
            el.set(qn("w:val"), str(int(hcm * 567)))


def fill_change_log(doc):
    t = doc.tables[1]
    while len(t.rows) - 1 < len(CHANGE_ROWS):
        t.add_row()
    for i, row in enumerate(CHANGE_ROWS, start=1):
        for c, val in enumerate(row):
            put_cell(t.cell(i, c), val, 9, align="center")


def tighten_standard(doc):
    for p in doc.paragraphs:
        txt = p.text.strip()
        if txt[:2] in ("1、", "2、", "3、", "4、", "5、") and ("分）" in txt or "（5 分）" in txt):
            pf = p.paragraph_format
            pf.space_before = Pt(3)
            pf.space_after = Pt(3)


def truncate_form(doc):
    """删除模版说明与示例案例，只保留成绩单页与作业内容页。"""
    body = doc.element.body
    children = list(body)
    # 0..14 依次是：提醒段落、成绩单表格、分节符、作业内容标题、变更记录、评分标准、分节符
    keep_upto = None
    for i, ch in enumerate(children):
        if ch.tag != qn("w:p"):
            continue
        pPr = ch.find(qn("w:pPr"))
        if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
            if i > 10:            # 第二个分节符，即作业内容页结束
                keep_upto = i
                break
    if keep_upto is None:
        raise RuntimeError("未找到分节符")
    for ch in children[keep_upto + 1:]:
        if ch.tag == qn("w:sectPr"):     # 保留文档级 sectPr
            continue
        body.remove(ch)


# --------------------------------------------------------------- 样式
def setup_styles(doc):
    # 标题：黑体三号居中 / 黑体小三 / 黑体四号（模版说明）
    specs = [("Heading 1", 16, WD_ALIGN_PARAGRAPH.CENTER, 26, 18),
             ("Heading 2", 15, WD_ALIGN_PARAGRAPH.LEFT, 24, 8),
             ("Heading 3", 14, WD_ALIGN_PARAGRAPH.LEFT, 22, 6)]
    for name, size, align, ls, after in specs:
        st = doc.styles[name]
        style_font(st, TNR, HEI, size, bold=False, color=RGBColor(0, 0, 0))
        pf = st.paragraph_format
        pf.alignment = align
        pf.space_before = Pt(14 if name != "Heading 1" else 6)
        pf.space_after = Pt(after)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(ls)
        pf.first_line_indent = Pt(0)
        pf.keep_with_next = True

    # 正文样式：中文宋体小四、英文 Times New Roman、行距固定 20 磅、首行缩进 2 字符
    from docx.enum.style import WD_STYLE_TYPE
    try:
        st = doc.styles["正文内容"]
    except KeyError:
        st = doc.styles.add_style("正文内容", WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles["Normal"]
    style_font(st, TNR, SONG, 12)
    pf = st.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(20)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(24)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    cap = doc.styles.add_style("TableCaption", WD_STYLE_TYPE.PARAGRAPH)
    style_font(cap, TNR, SONG, 10.5)
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.first_line_indent = Pt(0)
    cap.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE


def page_setup(section):
    section.orientation = 0
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(3.17)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.6)


# --------------------------------------------------------------- 目录
def build_toc(doc):
    section = doc.sections[-1]
    page_setup(section)
    set_page_numbering(section, start=1, fmt="lowerRoman")

    section.header.is_linked_to_previous = False
    for p in section.header.paragraphs:
        p.text = ""

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.text = ""
    add_page_number(fp)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(18)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    run = p.add_run("目  录")
    set_run_font(run, TNR, HEI, 16)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), 'TOC \\o "1-3" \\h \\z \\u')
    inner = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "（在此处右键选择“更新域”可刷新目录）"
    inner.append(t)
    fld.append(inner)
    run._r.addnext(fld)


# --------------------------------------------------------------- 正文
def build_body(doc):
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    page_setup(section)
    set_page_numbering(section, start=1, fmt="decimal")

    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.paragraph_format.first_line_indent = Pt(0)
    hp.text = ""
    run = hp.add_run("《软件工程》作业单")
    set_run_font(run, TNR, SONG, 9)
    para_border_bottom(hp, sz=6, color="808080")

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.text = ""
    add_page_number(fp)

    from report_content import BLOCKS

    first_h1 = True
    for block in BLOCKS:
        kind = block[0]
        if kind == "h1":
            p = doc.add_paragraph(block[1], style="Heading 1")
            p.paragraph_format.page_break_before = not first_h1
            first_h1 = False
        elif kind == "h2":
            doc.add_paragraph(block[1], style="Heading 2")
        elif kind == "h3":
            doc.add_paragraph(block[1], style="Heading 3")
        elif kind == "p":
            p = doc.add_paragraph(style="正文内容")
            run = p.add_run(block[1])
            set_run_font(run, TNR, SONG, 12)
        elif kind == "quote":
            p = doc.add_paragraph(style="正文内容")
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.right_indent = Cm(0.5)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            run = p.add_run(block[1])
            set_run_font(run, TNR, SONG, 10.5)
            run.font.color.rgb = RGBColor(0x44, 0x44, 0x55)
        elif kind in ("ul", "ol"):
            for idx, item in enumerate(block[1]):
                p = doc.add_paragraph(style="正文内容")
                p.paragraph_format.left_indent = Cm(0.75)
                p.paragraph_format.first_line_indent = Cm(0)
                prefix = ("（%d）" % (idx + 1)) if kind == "ol" else "· "
                run = p.add_run(prefix + item)
                set_run_font(run, TNR, SONG, 12)
        elif kind == "fig":
            add_figure(doc, block[1], block[3], block[2])
        elif kind == "figrow":
            add_figure_row(doc, block[1], block[2])
        elif kind == "tab":
            spec = block[1]
            three_line_table(doc, spec["header"], spec["rows"], spec["widths"],
                             size=spec.get("size", 10.5),
                             head_size=spec.get("head_size", 10.5),
                             align=spec.get("align"),
                             caption=spec["caption"])
        elif kind == "code":
            for line in block[1].split("\n"):
                p = doc.add_paragraph(style="正文内容")
                p.paragraph_format.left_indent = Cm(0.8)
                p.paragraph_format.first_line_indent = Pt(0)
                p.paragraph_format.line_spacing = Pt(14)
                run = p.add_run(line)
                set_run_font(run, "Consolas", "Consolas", 8.5)
        elif kind == "field":
            p = doc.add_paragraph(style="正文内容")
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.left_indent = Cm(0.74)
            r1 = p.add_run(block[1])
            set_run_font(r1, TNR, HEI, 12)
            r2 = p.add_run(block[2])
            set_run_font(r2, TNR, SONG, 12)
        elif kind == "pagebreak":
            doc.add_page_break()


def main():
    doc = Document(TEMPLATE)
    fill_grade_sheet(doc)
    fill_change_log(doc)
    tighten_standard(doc)
    truncate_form(doc)
    setup_styles(doc)
    build_toc(doc)
    build_body(doc)
    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
