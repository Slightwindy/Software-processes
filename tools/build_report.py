# -*- coding: utf-8 -*-
"""生成《软件工程》作业报告 DOCX：封面成绩单 + 变更记录 + 目录 + 正文六章。"""
import os
import sys

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "宿舍智造局-软件工程作业报告.docx")

SONG = "宋体"
HEI = "黑体"
TNR = "Times New Roman"

TEAM = [
    ("龚泽涛", "20241182", "组长", "选题与竞品分析、总体方案与集成、演示脚本"),
    ("姚聚琰", "20241138", "场景设计", "场景配方模型、用例图与用例规约、场景内容设计"),
    ("包函睿", "20243982", "前端开发", "手机端界面实现、原型图输出、交互细节"),
    ("赵敏", "20241292", "后端开发", "系统架构与接口、场景执行引擎、类图与数据库设计"),
    ("胡馨元", "20241571", "测试", "测试用例与缺陷跟踪、投票/拼团规则验证"),
    ("张轩睿", "20240830", "文档", "文档排版与图表、会议记录整理、变更记录维护"),
]
SELF_SCORE = ["95", "93", "92", "94", "88", "89"]
CONTRIB = ["A", "A", "A", "A", "B", "B"]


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
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr, fld_sep, txt, fld_end):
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


def cell_text(cell, text, size=10.5, bold=False, align="center", font=SONG, color=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = {"center": WD_ALIGN_PARAGRAPH.CENTER, "left": WD_ALIGN_PARAGRAPH.LEFT,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    pf = p.paragraph_format
    pf.space_before = Pt(2)
    pf.space_after = Pt(2)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.first_line_indent = Pt(0)
    run = p.add_run(str(text))
    set_run_font(run, TNR if font == TNR else font, font, size, bold, color)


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


def three_line_table(doc, header, rows, widths, size=10.5, head_size=10.5, align=None,
                     caption=None, cap_no=None):
    """三线表：上下粗线 + 表头下细线"""
    n_cols = len(header)
    table = doc.add_table(rows=1 + len(rows), cols=n_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr

    # 固定布局 + 指定总宽，避免 WPS/Word 按内容重新分配列宽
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
    for edge, sz in (("top", 12), ("bottom", 12), ("left", 0), ("right", 0), ("insideH", 0), ("insideV", 0)):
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
    # 表头重复 + 行内不断页
    trPr = table.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    trPr.append(th)
    for row in table.rows:
        rp = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        rp.append(cs)

    for i, h in enumerate(header):
        cell = table.rows[0].cells[i]
        cell.width = Cm(widths[i])
        cell_text(cell, h, size=head_size, bold=True)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_border(cell, "bottom", sz=6)
        for cp in cell.paragraphs:
            cp.paragraph_format.keep_with_next = True
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = table.rows[r_i + 1].cells[c_i]
            cell.width = Cm(widths[c_i])
            cell_text(cell, val, size=size, align=align[c_i])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    # 小表整体保持在同一页；大表允许跨页，但表头不能单独留在页尾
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
        # 题注放在表格之前：将段落移动到表格前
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
    """多张图并排，items = [(path, width_cm), ...]"""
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


# --------------------------------------------------------------- 页面设置
def setup_page(section, landscape=False):
    if landscape:
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Cm(42)
        section.page_height = Cm(29.7)
    else:
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.8)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.6)


def setup_styles(doc):
    normal = doc.styles["Normal"]
    style_font(normal, TNR, SONG, 12)
    pf = normal.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(20)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(24)

    h1 = doc.styles["Heading 1"]
    style_font(h1, TNR, HEI, 16, bold=True, color=RGBColor(0, 0, 0))
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(18)
    h1.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    h1.paragraph_format.line_spacing = Pt(26)
    h1.paragraph_format.first_line_indent = Pt(0)
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    style_font(h2, TNR, HEI, 15, bold=True, color=RGBColor(0, 0, 0))
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(8)
    h2.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    h2.paragraph_format.line_spacing = Pt(24)
    h2.paragraph_format.first_line_indent = Pt(0)
    h2.paragraph_format.keep_with_next = True

    h3 = doc.styles["Heading 3"]
    style_font(h3, TNR, HEI, 14, bold=True, color=RGBColor(0, 0, 0))
    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3.paragraph_format.space_before = Pt(10)
    h3.paragraph_format.space_after = Pt(6)
    h3.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    h3.paragraph_format.line_spacing = Pt(22)
    h3.paragraph_format.first_line_indent = Pt(0)
    h3.paragraph_format.keep_with_next = True

    for name, size, ls in (("TOC 1", 12, 17), ("TOC 2", 10.5, 15)):
        try:
            st = doc.styles[name]
        except KeyError:
            from docx.enum.style import WD_STYLE_TYPE
            st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style_font(st, TNR, SONG, size)
        st.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        st.paragraph_format.line_spacing = Pt(ls)
        st.paragraph_format.space_before = Pt(0)
        st.paragraph_format.space_after = Pt(0)
        st.paragraph_format.first_line_indent = Pt(0)

    cap = doc.styles.add_style("TableCaption", 1)
    style_font(cap, TNR, SONG, 10.5)
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.first_line_indent = Pt(0)
    cap.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE


# --------------------------------------------------------------- 成绩单页
def build_grade_sheet(doc):
    section = doc.sections[0]
    setup_page(section, landscape=True)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.4)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.8)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run("《软件工程》作业成绩")
    set_run_font(run, TNR, HEI, 22, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run("2026-2027 学年第一学期")
    set_run_font(run, TNR, SONG, 10.5)

    cols = 10
    table = doc.add_table(rows=9, cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.style = "Table Grid"

    widths = [1.9, 2.5] + [4.0] * 8
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            cell.width = Cm(widths[i])

    # 第一行：组号/组名 + 题目
    t = table.cell(0, 0)
    t = t.merge(table.cell(0, 1))
    cell_text(t, "组号/组名", 9, True, "center", SONG, RGBColor(0xFF, 0x00, 0x00))
    v = table.cell(0, 2).merge(table.cell(0, 4))
    cell_text(v, "码到成功小组（6 人）", 11)
    h = table.cell(0, 5)
    cell_text(h, "题目", 9, True, "center", SONG, RGBColor(0xFF, 0x00, 0x00))
    title = table.cell(0, 6).merge(table.cell(0, 9))
    cell_text(title, "宿舍智造局——虚拟智慧宿舍场景集市与拼团平台", 11, True)

    # 序号行
    seq_head = table.cell(1, 0).merge(table.cell(4, 0))
    cell_text(seq_head, "组  员", 10.5, True)
    seq_lab = table.cell(1, 1)
    cell_text(seq_lab, "序    号", 9, True)
    for i in range(8):
        cell_text(table.cell(1, 2 + i), str(i + 1), 9, True)

    # 相片行
    cell_text(table.cell(2, 1), "相    片\n（证件/大头照）", 8.5, True)
    table.cell(2, 0).merge(table.cell(2, 0))

    # 学号、姓名
    cell_text(table.cell(3, 1), "学    号", 9, True)
    cell_text(table.cell(4, 1), "姓    名", 9, True)
    for i in range(8):
        cell_text(table.cell(3, 2 + i), TEAM[i][1] if i < len(TEAM) else "", 10)
        cell_text(table.cell(4, 2 + i), TEAM[i][0] if i < len(TEAM) else "", 10)

    # 分工 / 贡献度 / 自评 / 教师
    g = table.cell(5, 0).merge(table.cell(8, 0))
    cell_text(g, "汇报\n成绩", 10.5, True)
    cell_text(table.cell(5, 1), "组员分工\n（避免重叠工作，内容可以列细）", 8.5, True)
    for i in range(8):
        cell_text(table.cell(5, 2 + i), TEAM[i][3] if i < len(TEAM) else "", 7.5, align="left")
    cell_text(table.cell(6, 1), "贡献度\n(ABCDE 等级)", 8.5, True)
    for i in range(8):
        cell_text(table.cell(6, 2 + i), CONTRIB[i] if i < len(CONTRIB) else "", 10)
    cell_text(table.cell(7, 1), "自评成绩\n(100 分制)", 8.5, True)
    for i in range(8):
        cell_text(table.cell(7, 2 + i), SELF_SCORE[i] if i < len(SELF_SCORE) else "", 10)
    cell_text(table.cell(8, 1), "教师成绩", 8.5, True)

    # 行高
    heights = [1.5, 0.9, 4.2, 0.9, 0.9, 5.4, 0.9, 0.9, 0.9]
    for row, hcm in zip(table.rows, heights):
        trPr = row._tr.get_or_add_trPr()
        trHeight = OxmlElement("w:trHeight")
        trHeight.set(qn("w:val"), str(int(hcm * 567)))
        trHeight.set(qn("w:hRule"), "atLeast")
        trPr.append(trHeight)


# --------------------------------------------------------------- 变更记录页
def build_change_page(doc):
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_page(section)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(18)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run("《软件工程》作业内容")
    set_run_font(run, TNR, HEI, 18, bold=True)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run("变更记录")
    set_run_font(run, TNR, HEI, 14, bold=True)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run("（作者不应合注，工作重合部分用版本迭代区分，标注变更细节）")
    set_run_font(run, TNR, SONG, 10.5)

    rows = [
        ["2026/09/20", "1.0", "初始版本：确定选题「宿舍智造局」，完成竞品分析与产品定位", "龚泽涛"],
        ["2026/10/05", "1.1", "需求分析：新增 1.1—1.3 节，补充用户角色与典型使用场景", "姚聚琰"],
        ["2026/10/12", "1.2", "需求分析：新增功能性需求列表与用例规约，修订用例图", "姚聚琰"],
        ["2026/10/19", "1.3", "需求分析：补充非功能性需求与数据来源说明", "胡馨元"],
        ["2026/10/26", "1.4", "概要设计：新增第 4 章总体架构、模块划分与类图", "赵敏"],
        ["2026/11/02", "1.5", "概要设计：补充 4 个顺序图与 ER 图、表结构", "赵敏"],
        ["2026/11/09", "1.6", "详细设计：新增第 5 章场景引擎、投票与拼团设计", "包函睿"],
        ["2026/11/15", "1.7", "详细设计：替换为软件真实运行截图，补充原型说明", "包函睿"],
        ["2026/11/18", "1.8", "附录：新增小组分工、讨论记录与工具说明；统一排版", "张轩睿"],
        ["2026/11/20", "1.9", "终稿：核对图表编号与目录，补充测试结论与项目复盘", "龚泽涛"],
    ]
    three_line_table(
        doc,
        ["日期", "版本", "变更说明", "作者"],
        rows,
        widths=[3.0, 1.8, 7.6, 2.6],
        size=9.5,
        head_size=10,
        align=["center", "center", "left", "center"],
    )

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run("评分标准：")
    set_run_font(run, TNR, HEI, 14, bold=True)

    items = [
        "1、工具统一（至少使用一种协作工具），分工明确，并有合理变更记录，能够按照软件工程的阶段完成相应的文档。（20 分）",
        "2、根据实际选择需求设计的描述形式（推荐为 UML），并由适量的图表。（25 分）",
        "3、使用一种原型表现形式（推荐使用计算机等工具）进行原型设计，并有适量的原型图。（25 分）",
        "4、文档结构清晰，排版符合规范。（15 分）",
        "5、最后附注小组讨论的记录材料。（5 分）",
    ]
    for it in items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.first_line_indent = Pt(24)
        run = p.add_run(it)
        set_run_font(run, TNR, SONG, 12)


# --------------------------------------------------------------- 目录页
def build_toc_page(doc):
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_page(section)
    set_page_numbering(section, start=1, fmt="lowerRoman")

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(fp)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(16)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run("目  录")
    set_run_font(run, TNR, HEI, 16, bold=True)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), 'TOC \\o "1-2" \\h \\z \\u')
    inner = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "（右键选择“更新域”可刷新目录页码）"
    inner.append(t)
    fld.append(inner)
    run._r.addnext(fld)


# --------------------------------------------------------------- 正文
def build_body(doc):
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_page(section)
    set_page_numbering(section, start=1, fmt="decimal")

    # 页眉
    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.paragraph_format.first_line_indent = Pt(0)
    run = hp.add_run("《软件工程》作业单")
    set_run_font(run, TNR, SONG, 9)
    para_border_bottom(hp, sz=6, color="808080")

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number(fp)

    from report_content import BLOCKS

    fig_no = {"2": 0, "3": 0, "4": 0, "5": 0}
    first_h1 = True
    for block in BLOCKS:
        kind = block[0]
        if kind == "h1":
            p = doc.add_paragraph(block[1], style="Heading 1")
            if first_h1:
                p.paragraph_format.page_break_before = False
                first_h1 = False
            else:
                p.paragraph_format.page_break_before = True
        elif kind == "h2":
            doc.add_paragraph(block[1], style="Heading 2")
        elif kind == "h3":
            doc.add_paragraph(block[1], style="Heading 3")
        elif kind == "p":
            p = doc.add_paragraph()
            run = p.add_run(block[1])
            set_run_font(run, TNR, SONG, 12)
        elif kind == "quote":
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.right_indent = Cm(0.5)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.first_line_indent = Pt(0)
            run = p.add_run(block[1])
            set_run_font(run, TNR, SONG, 10.5)
            run.font.color.rgb = RGBColor(0x44, 0x44, 0x55)
        elif kind == "ul" or kind == "ol":
            for idx, item in enumerate(block[1]):
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.75)
                p.paragraph_format.first_line_indent = Cm(-0.0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                prefix = ("（%d）" % (idx + 1)) if kind == "ol" else "· "
                run = p.add_run(prefix + item)
                set_run_font(run, TNR, SONG, 12)
        elif kind == "fig":
            path, caption, width = block[1], block[2], block[3]
            add_figure(doc, path, width, caption)
        elif kind == "figrow":
            add_figure_row(doc, block[1], block[2])
        elif kind == "tab":
            spec = block[1]
            three_line_table(
                doc,
                spec["header"],
                spec["rows"],
                spec["widths"],
                size=spec.get("size", 10.5),
                head_size=spec.get("head_size", 10.5),
                align=spec.get("align"),
                caption=spec["caption"],
            )
        elif kind == "code":
            for line in block[1].split("\n"):
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.8)
                p.paragraph_format.first_line_indent = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
                p.paragraph_format.line_spacing = Pt(14)
                run = p.add_run(line)
                set_run_font(run, "Consolas", "Consolas", 8.5)
        elif kind == "pagebreak":
            doc.add_page_break()


def main():
    doc = Document()
    setup_styles(doc)
    build_grade_sheet(doc)
    build_change_page(doc)
    build_toc_page(doc)
    build_body(doc)
    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main()
