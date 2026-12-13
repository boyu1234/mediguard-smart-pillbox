"""Generate the official-PDF-faithful 25-page 115 MIS Practical Capstone Preliminary Review DOCX.

Strictly mirrors the uploaded official PDF template (初審文件_(1).pdf):
- Pure black-and-white academic styling (no decorative color banners)
- Header: Left "115 年資訊管理實務專題", Right "初審文件" with thin black bottom rule
- Footer: Centered "第 X 頁" (dynamic Word PAGE field)
- Fonts: Chinese 標楷體 (DFKai-SB), English/Numbers Times New Roman (10.5-11pt normal body)
- Page 1: 100% verbatim untouched official instructions & bottom note
- Page 2: Exact official layout & rubric, updated strictly to 2-person pagination (17-25)
- Pages 3-25: Every official title, subtitle, divider, 核心提問, subheading, guiding bullet prompt,
  P4 現場核對, and Page 25 使用說明 preserved verbatim; concise evidence-backed answers placed
  directly beneath each official bullet prompt ("答：...") while staying strictly 25 pages.
"""
from __future__ import annotations

import os
from pathlib import Path
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DIAG_DIR = ROOT / "docs" / "diagrams"
OUT_DOCX = ROOT / "docs" / "115年資訊管理實務專題初審文件.docx"

# Verified metadata
MEMBER1_NAME = os.getenv("DOC_M1_NAME", "陳博宇")
MEMBER1_ID = os.getenv("DOC_M1_ID", "11446063")
MEMBER1_GH = os.getenv("DOC_M1_GH", "boyu1234")
MEMBER1_GH_URL = os.getenv("DOC_M1_GH_URL", "https://github.com/boyu1234")

# Official PDF blank underline style for Member 2 (to be filled in later)
MEMBER2_NAME = os.getenv("DOC_M2_NAME", "＿＿＿＿")
MEMBER2_ID = os.getenv("DOC_M2_ID", "＿＿＿＿")
MEMBER2_GH = os.getenv("DOC_M2_GH", "＿＿＿＿")
MEMBER2_GH_URL = os.getenv("DOC_M2_GH_URL", "＿＿＿＿")

REPO_URL = os.getenv("DOC_REPO_URL", "https://github.com/boyu1234/mediguard-smart-pillbox")
TAG_URL = os.getenv("DOC_TAG_URL", "https://github.com/boyu1234/mediguard-smart-pillbox/tree/v1.0-prelim")
CODE_COMMIT = os.getenv("DOC_COMMIT_HASH", "v1.0-prelim（程式與測試基準 Commit：04ec471）")

BLACK = RGBColor(0x00, 0x00, 0x00)
DARK_GRAY = RGBColor(0x22, 0x22, 0x22)


def set_run_font(
    run,
    size_pt: float = 10.5,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = BLACK,
) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "標楷體")
    rFonts.set(qn("w:cs"), "Times New Roman")


def add_p(
    doc: Document,
    text: str = "",
    size: float = 10.5,
    bold: bool = False,
    italic: bool = False,
    space_before: float = 0,
    space_after: float = 3.0,
    line_spacing: float = 1.15,
    left_indent_cm: float = 0.0,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    color: RGBColor = BLACK,
):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if left_indent_cm:
        p.paragraph_format.left_indent = Cm(left_indent_cm)
    if text:
        r = p.add_run(text)
        set_run_font(r, size_pt=size, bold=bold, italic=italic, color=color)
    return p


def add_official_bullet(
    doc: Document,
    text: str,
    size: float = 10.5,
    space_before: float = 1.5,
    space_after: float = 1.5,
    line_spacing: float = 1.13,
):
    """Render an untouched official guiding bullet prompt ('• ...')."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.55)
    p.paragraph_format.first_line_indent = Cm(-0.35)
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    r = p.add_run(f"• {text}")
    set_run_font(r, size_pt=size, bold=False, color=BLACK)
    return p


def add_answer(
    doc: Document,
    text: str,
    size: float = 10.5,
    space_before: float = 0.5,
    space_after: float = 4.0,
    line_spacing: float = 1.13,
    prefix: str = "答：",
):
    """Render concise student answer indented directly beneath an official prompt."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.85)
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if prefix:
        r0 = p.add_run(prefix)
        set_run_font(r0, size_pt=size, bold=True, color=BLACK)
    r1 = p.add_run(text)
    set_run_font(r1, size_pt=size, bold=False, color=BLACK)
    return p


def add_qa(
    doc: Document,
    question: str,
    answer: str,
    q_size: float = 10.5,
    a_size: float = 10.5,
    q_after: float = 1.5,
    a_after: float = 4.5,
    line_spacing: float = 1.13,
):
    add_official_bullet(doc, question, size=q_size, space_before=1.5, space_after=q_after, line_spacing=line_spacing)
    add_answer(doc, answer, size=a_size, space_before=0.5, space_after=a_after, line_spacing=line_spacing)


def add_divider(paragraph, color: str = "CCCCCC", sz: str = "4", space: str = "4"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="{space}" w:color="{color}"/></w:pBdr>'
    )
    pPr.append(pBdr)


def add_page_header_block(
    doc: Document,
    title: str,
    subtitle: str,
    core_q: str | None = None,
    subheading: str | None = None,
    compact: bool = False,
):
    """Mirror the official PDF page header block verbatim."""
    add_p(doc, title, size=16.5, bold=True, space_before=0, space_after=2.5, line_spacing=1.08)
    p_sub = add_p(
        doc,
        subtitle,
        size=10.8,
        bold=False,
        space_before=0,
        space_after=5.0 if compact else 7.0,
        line_spacing=1.08,
    )
    add_divider(p_sub, color="CCCCCC", sz="4", space="4")
    if core_q:
        p_core = add_p(
            doc,
            "",
            size=10.5,
            space_before=3.5 if compact else 5.0,
            space_after=4.0 if compact else 5.5,
            line_spacing=1.12,
        )
        r_a = p_core.add_run("核心提問：")
        set_run_font(r_a, size_pt=10.5, bold=True, color=BLACK)
        r_b = p_core.add_run(core_q)
        set_run_font(r_b, size_pt=10.5, bold=False, color=BLACK)
    if subheading:
        add_p(
            doc,
            subheading,
            size=13.0 if not compact else 12.0,
            bold=True,
            space_before=1.5 if compact else 3.0,
            space_after=3.0 if compact else 4.5,
            line_spacing=1.1,
        )


def set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_booktabs_borders(table):
    """Minimalist black-and-white horizontal-only borders matching official PDF Page 2."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="999999"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="999999"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="none"/>'
        f'<w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_row_bottom_border(row, color: str = "999999", sz: str = "4"):
    for cell in row.cells:
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/></w:tcBorders>'
        )
        tcPr.append(tcBorders)


def set_cell_margins(cell, top=35, bottom=35, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def add_clean_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    font_size: float = 10.0,
    pad_v: int = 35,
    header_fill: str = "EFEFEF",
    row_lines: bool = False,
):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_booktabs_borders(table)

    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        cell.width = Cm(col_widths_cm[idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, header_fill)
        set_cell_margins(cell, top=pad_v + 15, bottom=pad_v + 15, left=70, right=70)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0.5)
        p.paragraph_format.space_after = Pt(0.5)
        p.paragraph_format.line_spacing = 1.08
        r = p.add_run(text)
        set_run_font(r, size_pt=font_size, bold=False, color=BLACK)
    set_row_bottom_border(table.rows[0], color="999999", sz="4")

    for r_idx, row_vals in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        for c_idx, val in enumerate(row_vals):
            cell = cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=pad_v, bottom=pad_v, left=70, right=70)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0.5)
            p.paragraph_format.space_after = Pt(0.5)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(val)
            set_run_font(r, size_pt=font_size, bold=False, color=BLACK)
        if row_lines and r_idx < len(rows) - 1:
            set_row_bottom_border(table.rows[r_idx + 1], color="DDDDDD", sz="4")
    return table


def add_page_number_field(paragraph):
    r1 = paragraph.add_run("第 ")
    set_run_font(r1, size_pt=10.0, color=BLACK)
    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    r_num = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "標楷體")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "20")
    rPr.append(rFonts)
    rPr.append(sz)
    r_num.append(rPr)
    fldSimple.append(r_num)
    paragraph._p.append(fldSimple)
    r2 = paragraph.add_run(" 頁")
    set_run_font(r2, size_pt=10.0, color=BLACK)


def add_picture_centered(doc: Document, filename: str, width_cm: float, space_before: float = 2.0, space_after: float = 3.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.add_run().add_picture(str(DIAG_DIR / filename), width=Cm(width_cm))
    return p


def setup_document() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.75)
    section.bottom_margin = Cm(1.65)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    section.header_distance = Cm(0.85)
    section.footer_distance = Cm(0.85)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = BLACK
    rPr = normal.element.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "標楷體")
    rPr.append(rFonts)

    # Header matching official PDF: Left "115 年資訊管理實務專題", Flush-Right "初審文件", thin black bottom rule
    header = section.header
    hp = header.paragraphs[0]
    hp.paragraph_format.space_before = Pt(0)
    hp.paragraph_format.space_after = Pt(0)
    hp.paragraph_format.line_spacing = 1.0
    # Use a 1x2 full-width table so right text is guaranteed flush-right in every Word version
    htbl = header.add_table(rows=1, cols=2, width=Cm(17.0))
    htbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    htbl.autofit = False
    htbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="none"/><w:left w:val="none"/><w:right w:val="none"/>'
            f'<w:insideH w:val="none"/><w:insideV w:val="none"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            f'</w:tblBorders>'
        )
    )
    c_left, c_right = htbl.rows[0].cells[0], htbl.rows[0].cells[1]
    c_left.width = Cm(11.0)
    c_right.width = Cm(6.0)
    set_cell_margins(c_left, top=0, bottom=40, left=0, right=0)
    set_cell_margins(c_right, top=0, bottom=40, left=0, right=0)
    pl = c_left.paragraphs[0]
    pl.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pl.paragraph_format.space_before = Pt(0)
    pl.paragraph_format.space_after = Pt(0)
    set_run_font(pl.add_run("115 年資訊管理實務專題"), size_pt=10.0, color=BLACK)
    pr = c_right.paragraphs[0]
    pr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pr.paragraph_format.space_before = Pt(0)
    pr.paragraph_format.space_after = Pt(0)
    set_run_font(pr.add_run("初審文件"), size_pt=10.0, color=BLACK)
    # Remove the empty default paragraph above the header table
    hp._element.getparent().remove(hp._element)

    # Footer matching official PDF: centered "第 X 頁"
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number_field(fp)
    return doc


def build_docx() -> Path:
    doc = setup_document()

    # =========================================================================
    # PAGE 1: 100% VERBATIM UNTOUCHED OFFICIAL COVER & INSTRUCTIONS
    # =========================================================================
    add_p(doc, "115 年資訊管理實務專題初審文件", size=17.5, bold=True, space_before=6, space_after=4, line_spacing=1.1)
    p_s1 = add_p(doc, "對應評分標準", size=11.0, bold=False, space_before=0, space_after=14, line_spacing=1.1)
    add_divider(p_s1, color="CCCCCC", sz="4", space="8")

    add_p(doc, "初審要求", size=13.5, bold=True, space_before=12, space_after=6, line_spacing=1.15)
    add_p(
        doc,
        "確認誰需要你們開發的 App，以及市面上能做同一件事的 App 是否符合這些人的需求。",
        size=11.0,
        space_after=8,
        line_spacing=1.35,
    )
    page1_bullets = [
        "每頁主題固定，內容與呈現方式由學生決定，不要求填滿頁面。團體內容寫在第 3 至 16 頁，頁碼固定；個人內容從第 17 頁開始，依實際人數調整頁數。超出各項規定篇幅的內容不予評分，也不得以連結補交。",
        "本文件以四人一組為例，可按實際人數增減 P1 至 P4 的頁數。每人每項各用一頁獨立回答，各項的組員順序相同。G 是團體項目，P 是個人項目。",
        "個人頁著重本人：P1 說明運作與設計理由，P2 說明工作與合作，P3 說明程式正確性、安全檢查與採用理由，P4 說明問題處理與修改後的檢查。可引用團體頁，避免重複。",
        "技術圖放在指定的團體頁面，一頁以一張完整圖為原則，圖下說明重點與省略內容。可以橫式。中文標楷體，英文 Times New Roman。",
        "P4 之後的參考資料頁列參考資料、小組 GitHub 儲存庫、受評版本及組員帳號，只供核對，不另計分。受評版本是文件、測試與展示使用的同一份程式。",
    ]
    for b in page1_bullets:
        add_official_bullet(doc, b, size=11.0, space_before=3.0, space_after=5.5, line_spacing=1.35)

    add_p(
        doc,
        "配分以評分標準為準；本文件不新增給分門檻。尚待系內核准。",
        size=10.5,
        space_before=240,
        space_after=0,
        line_spacing=1.2,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 2: 每頁指定內容（依官方指示同步更新為二人一組頁碼 17–25）
    # =========================================================================
    add_p(doc, "每頁指定內容", size=17.5, bold=True, space_before=2, space_after=3, line_spacing=1.1)
    p_s2 = add_p(doc, "初審｜本組為二人一組", size=11.0, bold=False, space_before=0, space_after=10, line_spacing=1.1)
    add_divider(p_s2, color="CCCCCC", sz="4", space="6")

    add_clean_table(
        doc,
        ["頁碼", "項目", "指定主題"],
        [
            ["3", "G1", "目標使用者與市面上可完成同一工作的 App"],
            ["4", "G1", "主要任務與本次範圍"],
            ["5", "G1", "怎樣才算完成"],
            ["6", "G2", "測試案例與預期結果"],
            ["7", "G2", "測試結果與發現錯誤的例子"],
            ["8", "G3", "系統架構圖"],
            ["9", "G3", "資料流程圖"],
            ["10", "G3", "ERD 或等效資料關係圖"],
            ["11", "G3", "外部依賴與存取範圍"],
            ["12", "G3", "設計選擇與實際結果"],
            ["13", "G4", "受評版本與重建結果"],
            ["14", "G5", "資料保護與實際查核"],
            ["15", "G6", "系統紀錄與錯誤原因"],
            ["16", "G7", "整套流程與失敗情況驗證"],
            ["17–18", "P1", "系統理解與設計理由；組員 1 至 2 依序各一頁（17、18）。"],
            ["19–20", "P2", "個人成果與責任；組員 1 至 2 依序各一頁（19、20）。"],
            ["21–22", "P3", "程式審查與驗證；組員 1 至 2 依序各一頁（21、22）。"],
            ["23–24", "P4", "問題處理與回歸驗證；組員 1 至 2 依序各一頁（23、24）。"],
            ["25", "來源", "參考資料與 GitHub 連結；小組儲存庫、受評版本、各組員帳號及引用來源。"],
        ],
        [1.9, 1.8, 13.3],
        font_size=10.0,
        pad_v=36,
    )

    add_p(
        doc,
        "團體頁碼固定。P1 至 P4 每人每項一頁，可按實際人數增減，各項組員順序相同。參考資料頁接在 P4 之後，請同步更新本表的個人項目與參考資料頁碼。",
        size=10.5,
        space_before=7,
        space_after=10,
        line_spacing=1.25,
    )
    add_p(doc, "技術圖配置", size=13.0, bold=True, space_before=4, space_after=5, line_spacing=1.15)
    add_p(
        doc,
        "初審第 8 頁架構圖、第 9 頁資料流程圖、第 10 頁 ERD 或等效資料關係圖。第 11 頁可依需要用一張圖說明外部依賴。",
        size=10.5,
        space_after=10,
        line_spacing=1.25,
    )

    add_p(
        doc,
        "初審配分：G1–G8 ＝ 14 ／ 12 ／ 12 ／ 6 ／ 12 ／ 4 ／ 10 ／ 0；P1–P4 ＝ 12 ／ 6 ／ 8 ／ 4。",
        size=10.5,
        space_before=78,
        space_after=5,
        line_spacing=1.2,
    )
    add_p(doc, "團體 70 分、個人 30 分，合計 100 分。", size=10.5, space_after=0, line_spacing=1.2)
    doc.add_page_break()

    # =========================================================================
    # PAGE 3: G1 目標使用者與市面上可完成同一工作的 App
    # =========================================================================
    add_page_header_block(
        doc,
        "G1 使用者、問題與完成條件",
        "目標使用者與市面上可完成同一工作的 App ｜初審本項 14 分",
        "要幫誰解決什麼問題？怎樣才算完成？",
        "誰有需要？市面 App 能滿足嗎？",
    )
    add_qa(
        doc,
        "誰需要你們開發的 App？他們想用它做什麼？",
        "本專題「藥安心 MediGuard」服務兩類家庭使用者：(1) 主要服藥者與主要照護者（Caregiver）：需要規律服用安眠藥或慢性病藥物的家庭成員（如睡前服藥者、長輩）及協助管理排程的家人，希望系統在正確時間實體解鎖取藥、服藥後立刻物理重鎖以杜絕忘記已吃而重複服藥，並監測藥品保存環境是否高溫潮濕；(2) 家屬檢視者（Viewer）：同住或外地其他家人，希望遠端即時確認當晚是否已安全服藥與環境是否正常，但不可誤改排程或誤觸解鎖。",
    )
    add_qa(
        doc,
        "你們怎麼知道這些人有這個需要？請舉一次談話或觀察的例子。",
        f"組員 1（{MEMBER1_NAME}）實際訪談並觀察家中母親的日常用藥情況，發現母親睡前服用安眠藥時，最常面臨「剛剛到底有沒有吃過安眠藥，轉頭就忘記」的困擾。由於安眠藥服用後易產生睡意與記憶模糊，加上睡前臥室光線偏暗，若不確定是否吃過而重複多吃一顆，極易引發過度鎮靜或半夜頭暈跌倒；若擔心重複而刻意不吃，又會導致嚴重失眠。家人不在身邊時也無從得知當晚有無確實開盒服藥，且台灣氣候潮濕，一般塑膠藥盒無法提醒藥品受潮變質。",
    )
    add_qa(
        doc,
        "市面上哪個 App 已能做同一件事？請寫出名稱。它滿足了這些使用者的哪些需求？哪些還沒滿足？請舉一個操作或產品說明中的例子。",
        "我們查閱並比較了市面最具代表性的服藥提醒 App「Medisafe」及市售智慧藥盒（如 Hero、LiveFine）：\n"
        "• Medisafe（純手機 App）：已滿足多筆每日排程設定、定時推播通知，以及透過 Medfriend 通知親友漏服。但尚未滿足關鍵安全需求——操作上僅由使用者在手機畫面手動點「Take（已服用）」即結案，若母親睡前未把手機帶進臥室、或在迷糊中誤按確認便完全失真；更缺乏實體鎖扣，無法在服藥後物理阻擋短時間內再次打開藥盒重複吃安眠藥，也無法偵測藥盒是否真被打開或盒內溫溼度。\n"
        "• 市售智慧藥盒（Hero／LiveFine）：已具備實體分格與鬧鈴提醒，但售價高昂（約 NT$2,500–6,000，部分需月費訂閱），且缺少盒內溫溼度（DHT11）即時防潮告警，亦無「主要照護者 vs 唯讀檢視者」之後端細緻權限控管。因此本組開發低成本 ESP32-S3 實體防誤服智慧藥盒搭配即時 Web App 補齊缺口。",
        a_after=6.0,
    )
    add_p(
        doc,
        "比較的 App 可以是使用者沒用過的產品。如果它已能滿足需求，請照實說明；若未找到合適的 App，請寫出查過哪些產品或資料。",
        size=10.0,
        space_before=6,
        space_after=0,
        line_spacing=1.2,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 4: G1 主要任務與本次範圍
    # =========================================================================
    add_page_header_block(
        doc,
        "G1 使用者、問題與完成條件",
        "主要任務與本次範圍｜初審本項 14 分",
        "要幫誰解決什麼問題？怎樣才算完成？",
        "這次完成哪些工作與功能？",
    )
    add_qa(
        doc,
        "請選你們 App 的一項主要工作，按順序說明使用者從開始到完成要做哪些操作。",
        "選定主要工作為「照護者設定睡前安眠藥排程 → 藥盒到點自動解鎖與開盒／按鍵雙重確認 → 立即重鎖防重複誤服與家屬即時同步」：\n"
        "1. 照護者登入與排程：主要照護者以手機（4G/5G 或 Wi-Fi）開啟 MediGuard Web App 登入，輸入藥名（如睡前安眠藥）與劑量，以「時／分滑桿」或「快速設為 x 分鐘後」設定服藥時間與允許視窗並送出。\n"
        "2. 即時同步至藥盒：後端通過權限與防呆驗證存入 SQLite 後，經雙向 WebSocket 於 1 秒內同步至 ESP32-S3 本機快取。\n"
        "3. 到點自動解鎖提醒：進入服藥視窗且當日未服藥時，ESP32-S3 驅動 SG90 舵機轉至 105° 解鎖、KY-016 RGB 亮純藍燈、KY-012 蜂鳴器提示、OLED 顯示 TAKE MED!。\n"
        "4. 雙重確認與防重複重鎖：服藥者掀蓋取藥（盒內 KY-018 光敏電阻測得進光量大於等於門檻 1800 確認開蓋），接著按下實體確認鍵（GPIO 15），SG90 立即轉回 15° 上鎖（當日同排程不再自動開鎖，杜絕忘記已吃而重複取藥），並將含唯一 event_uuid 的服藥紀錄即時推回後端。\n"
        "5. 家屬零延遲查核：照護者與唯讀家屬手機免重整即可看到「已上鎖」、雙重確認紀錄、遵從率與盒內溫溼度。",
    )
    add_qa(
        doc,
        "你們的 App 這次已完成哪些功能？為什麼先做這些？",
        "本次初審已完成四大核心模組：(1) 排程 CRUD、滑動時間與快速設為 x 分鐘後、到點解鎖與防重複服藥判斷——因直接解決受訪母親最核心的安眠藥重複誤服痛點；(2) KY-018 8 次平滑光敏開蓋偵測＋實體確認鍵雙重驗證、DHT11 溫溼度三級告警、純紅／綠／藍三色 RGB 與 OLED 狀態顯示——避免純手機誤按並防潮；(3) 雙向 WebSocket 零延遲同步（含 200-byte telemetry_tick 與單調序號 seq 防手機時間跳針）與 Cloudflare 4G/5G 跨網遠端開關鎖——確保家屬外出也能即時掌握；(4) Caregiver／Viewer 後端 RBAC 權限、SHA-256 裝置認證、JSON 遮罩日誌、20 筆離線佇列與 37 項 Pytest 自動化測試——確保系統安全、可查因與斷線不漏資料。",
    )
    add_qa(
        doc,
        "你們的 App 目前有哪些使用限制？使用者需要配合什麼？",
        "目前限制：(1) 硬體為單一主藥艙鎖扣原型，尚未擴充 7 日獨立多格分艙馬達；(2) 本次未加裝 DS3231 硬體時鐘模組，開機須連 2.4GHz Wi-Fi 取得 NTP 校時（斷網後可依本地佇列暫存事件，復網自動補傳）；(3) SG90 舵機須以電量充足之 4 顆 AA 電池或 9V–12V 經 LM2596S 穩定供電 5.0V，避免掉壓震動。使用者配合事項：取藥後須蓋回盒蓋並按下實體確認鍵（鍵 1）完成雙重確認與立即重鎖；若用 iPhone 熱點供藥盒連線，須開啟「最大化相容性（2.4GHz）」。",
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 5: G1 怎樣才算完成
    # =========================================================================
    add_page_header_block(
        doc,
        "G1 使用者、問題與完成條件",
        "怎樣才算完成｜初審本項 14 分",
        "要幫誰解決什麼問題？怎樣才算完成？",
        "怎樣才算完成？怎麼比較結果？",
    )
    add_qa(
        doc,
        "以你們 App 的一項主要工作為例，使用者要得到什麼結果才算完成？若有能做同一件事的市面 App，你們會如何在相同的使用者、工作與資料下比較結果？若找不到合適的 App，請說明限制。",
        "以第 4 頁「睡前安眠藥排程與防重複服藥」為例，須同時達成四項結果才算完成：(1) 照護者新增排程後 1 秒內同步至 ESP32-S3 且無重複髒資料；(2) 到點自動解鎖 SG90（105°）並亮純藍燈，使用者開蓋並按確認鍵後 1 秒內轉回 15° 重鎖；(3) 資料庫僅寫入 1 筆含 lid_opened_confirmed=1 與 button_confirmed=1 的紀錄，且當日同排程不可再自動解鎖；(4) 盒內溫溼度超標時 RGB 亮純紅燈、手機免重整即時顯示警示，且 4G/5G 跨網遠端開關鎖單擊即到位。\n"
        "與市面 App（Medisafe）相同情境比較方法：由同一位家屬以相同 22:00 睡前安眠藥排程（允許視窗 30 分鐘）執行三組對照測試——(a) 領藥後 5 分鐘模擬忘記已吃再次嘗試取藥；(b) 手機放客廳不帶入臥室；(c) 置於高濕（>80%）環境；記錄「是否物理阻擋重複取藥」、「未帶手機是否完成提醒記錄」與「是否偵測受潮」。比較限制：Medisafe 免費版為純手機軟體無配套實體鎖盒，故實體阻擋與環境感測依其產品規格對照並記錄上限。",
    )
    add_qa(
        doc,
        "資料填錯、內容缺漏或操作中斷時，你們的 App 應怎麼回應？",
        "(1) 欄位空白、時間格式錯（如 24:00）或視窗超範圍（<5 或 >180 分鐘）：由後端 validate_schedule_input() 攔截，回傳 HTTP 422 明確中文提示，不寫入資料庫，並記一筆 audit_logs (error)。\n"
        "(2) 重複新增同時段同藥名排程（大小寫不敏感）：攔截並回傳 HTTP 409 Conflict 提示「重複排程」，原資料不變。\n"
        "(3) 感測器壞封包（如 DHT11 NaN、99.9°C、150%）：韌體端先過濾 NaN，後端再次攔截回傳 HTTP 422 並記錄 INVALID_SENSOR_DATA。\n"
        "(4) 服藥過程 Wi-Fi 斷線或重複送出：ESP32-S3 亮紅燈、OLED 顯示 OFFL 與 Q:1 存入 20 筆本地離線佇列，實體鎖扣照常運作；復網後自動補傳並以 event_uuid 冪等去重，絕不重複計入遵從率。",
    )
    add_qa(
        doc,
        "誰確認過這些條件符合使用者的需要？你們的 App 已達成哪些條件？哪些還沒達成？",
        "(1) 條件確認對象：上述完成條件已由兩位組員與受訪家人（組員 1 母親）共同確認，符合「防止安眠藥忘記有無吃過、杜絕重複服藥、家屬隨時查核」之生活需求。\n"
        "(2) 已達成：滑動／快速排程設定、到點自動解鎖與防重複重鎖、光敏＋按鍵雙重確認、DHT11 三級環境告警、Caregiver／Viewer 後端 RBAC、4G/5G 跨網 WebSocket 零延遲同步與 37 項 Pytest 全數通過。\n"
        "(3) 尚未達成（規劃於複審補齊）：實體 7 日多格分艙機構、加裝 DS3231 斷網硬體時鐘、第二台獨立電腦交叉重建測試及 LINE 官方帳號推播通知。",
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 6: G2 測試案例與預期結果
    # =========================================================================
    add_page_header_block(
        doc,
        "G2 單元測試",
        "測試案例與預期結果｜初審本項 12 分",
        "這些測試能發現重要錯誤嗎？",
        "要測什麼？應該得到什麼結果？",
        compact=True,
    )
    add_qa(
        doc,
        "哪些計算或判斷一旦出錯，會影響使用者？例如金額計算、名次排序或預約是否成立。",
        "我們將高風險核心判斷抽離至無外部依賴的純函式模組 backend/services/pillbox_logic.py，包含：(1) 防重複誤服視窗判斷（evaluate_dose_window）：若「當日已服藥」或跨午夜（如 23:55→00:05）判錯，會直接導致安眠藥重複開鎖誤服或該吃卻打不開；(2) 溫溼度告警分級（evaluate_environment_alert）：判錯會漏報藥品受潮變質或半夜誤鳴蜂鳴器；(3) 排程時間解析與重複檢查（parse_hhmm_to_minutes／validate_schedule_input）；(4) KY-018 光敏開盒判斷（evaluate_lid_open）與服藥遵從率（calculate_adherence_rate）。",
        q_size=10.3,
        a_size=10.3,
        a_after=3.5,
    )
    add_qa(
        doc,
        "給系統什麼資料時，應得到什麼結果？你們根據哪些需求或資料確認這個預期結果？",
        "依據 G1 受訪母親防安眠藥重複誤服需求、DHT11 原廠感測規格（0–50°C、20–90%）與 ESP32-S3 12-bit ADC（0–4095）定義預期結果：\n"
        "• 08:00 排程（視窗 30 分）於 08:10 檢查：未服藥（already_taken_today=False）應回傳 allowed_to_unlock=True、status='open_window'；已服藥（True）應強制拒絕（allowed_to_unlock=False、status='already_taken'）；跨午夜 23:55 排程於 00:05 應算出 minutes_diff=+10 允許開鎖。\n"
        "• DHT11 25°C/55% 回傳 normal；31.5°C/60%（高於 30°C 門檻）回傳 warning；35°C/82%（高於 30+3°C 或 70+10%）回傳 critical。\n"
        "• KY-018 ADC=1800（等於門檻）判開蓋 True、1799 判關閉 False；遵從率 3/4 回傳 75.0%、0/0 回傳 0.0%。",
        q_size=10.3,
        a_size=10.3,
        a_after=3.5,
    )
    add_qa(
        doc,
        "空白、重複、超出範圍或格式錯誤的資料，應怎麼處理？哪些測試檢查了這些情況？",
        "所有非法資料皆須拒絕（拋出 ValueError 或回傳 HTTP 422/409/403）且不可污染資料庫，共由 37 項 Pytest 案例覆蓋：\n"
        "• 空白與格式錯：空藥名、純空白劑量、時間空字串／24:00／08:60／8:30／abcd → test_parse_hhmm_invalid_values 與 test_validate_schedule_rejects_blank_and_bad_window（16 項）。\n"
        "• 重複資料：與既有 08:00 Norvasc 大小寫不同之重複排程回 409；重送相同 event_uuid 回 duplicate=True 不重複入庫 → test_validate_schedule_rejects_duplicate_case_insensitive 與 test_e2e_workflows.py。\n"
        "• 超出範圍與壞值：視窗 0/4/181/-10/bool、DHT11 NaN/Inf/-5°C/60°C/10%/99%、ADC -1/4096、已服次數大於總次數 → test_pillbox_logic.py（31 項）與 test_security_rbac.py（4 項）。",
        q_size=10.3,
        a_size=10.3,
        a_after=2.0,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 7: G2 測試結果與發現錯誤的例子
    # =========================================================================
    add_page_header_block(
        doc,
        "G2 單元測試",
        "測試結果與發現錯誤的例子｜初審本項 12 分",
        "這些測試能發現重要錯誤嗎？",
        "實際測試結果如何？能抓到錯誤嗎？",
        compact=True,
    )
    add_qa(
        doc,
        "你們對受評版本執行了哪些測試？哪些通過，哪些未通過？",
        "針對受評版本於隔離臨時 SQLite 與日誌環境（Python 3.12.14、pytest 8.3.4）執行 .venv\\Scripts\\pytest.exe -v（或 run_tests.bat），實測共 37 項測試、37 項全數通過、0 項未通過（耗時 1.42–3.01 秒）：\n"
        "• tests/test_pillbox_logic.py（31/31 通過）：時間解析、排程防呆、DHT11、KY-018、防重複服藥視窗與遵從率。\n"
        "• tests/test_security_rbac.py（4/4 通過）：未登入 401、Viewer 403 越權攔截且原資料不變、錯誤密碼與 Token 不落盤日誌。\n"
        "• tests/test_e2e_workflows.py（2/2 通過）：排程→同步→解鎖→壞封包稽核→離線 UUID 冪等補傳→409 重複排程。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "請舉一個程式出錯的例子。哪個測試能發現這個錯誤？修正程式後，同一個測試能通過嗎？測試會把正確的結果判錯嗎？可在取得授權的測試環境刻意把程式改錯，確認測試會失敗。",
        "(1) 刻意改錯實測（防重複服藥判斷）：在授權測試環境中，刻意讓 backend/services/pillbox_logic.py 的 evaluate_dose_window() 忽略 already_taken_today=True 判斷，重跑 pytest -q tests/test_pillbox_logic.py -k test_anti_double_dosing 立刻失敗（退出碼 1），精準報出 AssertionError: assert True is False（allowed_to_unlock 誤為 True）。還原修正後同測試立即通過，且未服藥之正常解鎖測試維持通過，不會誤殺正確程式。\n"
        "(2) 真實修 Bug 例子：開發期實測 bad_sensor 壞封包時，發現拋出 HTTP 422 觸發 conn.rollback() 導致 audit_logs 錯誤紀錄一併遺失；修正為拋例外前先 conn.commit() 並於 test_e2e_workflows.py 與 test_security_rbac.py 補上回歸斷言後全數通過。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "若列出覆蓋率，請說明測試執行過哪些程式、哪些尚未執行。若用突變測試（刻意在程式放入小錯誤，看測試能否發現），哪些錯誤沒被發現？",
        "已執行覆蓋 backend/services/pillbox_logic.py、backend/auth.py、backend/logging_config.py、backend/database.py 與 backend/main.py 全數 REST 端點；尚未納入 Pytest 自動執行的部分為 ESP32-S3 C++ 韌體（mediguard_esp32s3.ino，改由 COM3 實機序列埠與 6 連發壓力測試驗證）及前端純視覺排版。上述防重複服藥突變已被精準抓出；未測到之細微變異如 OLED 顯示文字截斷或蜂鳴器頻率偏差則須仰賴實機目視與聽覺檢查。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "哪些重要情況還沒測？若刪除、略過測試或改動預期結果，為什麼？原本要檢查的問題如何確認？",
        "本組未刪除或略過任何測試案例，亦未放寬預期結果。目前尚未測試之重要情況包含：(1) SG90 齒輪連續數週負載磨損與電池長期續航；(2) 50 台以上藥盒同時併發寫入 SQLite 之鎖定延遲（規劃於複審擴充壓測）。",
        q_size=10.3,
        a_size=10.2,
        a_after=2.0,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 8: G3 系統架構圖
    # =========================================================================
    add_page_header_block(
        doc,
        "G3 系統架構與資料流程",
        "系統架構圖｜初審本項 12 分",
        "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？",
        "系統有哪些部分？怎麼連接？",
        compact=True,
    )
    add_official_bullet(doc, "請用一張架構圖，畫出系統有哪些部分、各自做什麼、彼此怎麼連接。", size=10.2, space_after=1.5)
    add_picture_centered(doc, "fig1_system_architecture.png", width_cm=15.6, space_before=1.5, space_after=3.0)
    add_qa(
        doc,
        "哪些由你們開發？哪些使用外部服務、套件、模型或裝置？",
        "自開發模組為前端響應式 Web App（index.html／styles.css／app.js）、後端 FastAPI 服務（main.py／auth.py／pillbox_logic.py／database.py／logging_config.py）及 ESP32-S3 韌體（mediguard_esp32s3.ino）。外部套件與服務為 Python SQLite 3、FastAPI／Uvicorn／WebSockets／Pytest、Arduino 感測函式庫、NTP 校時伺服器、Cloudflare Quick Tunnel（cloudflared 4G/5G 加密通道）與實體感測模組。",
        q_size=10.2,
        a_size=10.1,
        a_after=3.0,
        line_spacing=1.1,
    )
    add_qa(
        doc,
        "你們為什麼這樣連接系統的各個部分？對照實際運作的系統，架構圖畫出了哪些關係、略去了哪些細節？",
        "前／後端與後端／ESP32-S3 均採「雙向全雙工 WebSocket（毫秒級即時推播）＋ REST API（標準化 CRUD 與自動化測試）」雙軌設計，兼顧手機點解鎖與開盒偵測的零秒差同步與斷線重傳可靠性。圖中已完整呈現三層模組、通訊協定與認證標頭，省略了麵包板 LM2596S 獨立 5V 降壓共地線路（另載於 docs/HARDWARE_WIRING.md）、按鈕 50ms 防彈跳與 Middleware Request ID 細節。",
        q_size=10.2,
        a_size=10.1,
        a_after=1.0,
        line_spacing=1.1,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 9: G3 資料流程圖
    # =========================================================================
    add_page_header_block(
        doc,
        "G3 系統架構與資料流程",
        "資料流程圖｜初審本項 12 分",
        "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？",
        "一次操作中，資料怎麼處理與保存？",
        compact=True,
    )
    add_official_bullet(doc, "選一次主要操作，用一張圖說明資料從哪裡輸入、怎麼處理，最後保存或顯示在哪裡。", size=10.2, space_after=1.5)
    add_picture_centered(doc, "fig2_data_flow.png", width_cm=15.6, space_before=1.5, space_after=3.0)
    add_qa(
        doc,
        "在哪些步驟檢查資料與操作權限？在哪些步驟保存資料？",
        "權限與資料檢查點：步驟 2 先由 get_current_user() 驗證 HMAC-SHA256 Bearer Token、require_caregiver() 檢查角色，再由 validate_schedule_input() 檢核空白、時間格式、視窗上下限與重複排程；步驟 6 則檢驗裝置 X-Device-Token（SHA-256 雜湊比對）與 event_uuid 唯一性。資料保存點：步驟 3 寫入 medication_schedules 與 audit_logs；步驟 7 以 SQLite 交易寫入 adherence_logs、重算遵從率並推播最新狀態至手機。",
        q_size=10.2,
        a_size=10.1,
        a_after=3.0,
        line_spacing=1.1,
    )
    add_qa(
        doc,
        "其中一步失敗時，使用者會看到什麼？已保存的資料怎麼處理？",
        "步驟 2 權限不足或格式錯誤時，前端顯示 HTTP 403/422/409 中文錯誤提示，原資料表完全不動並於 commit 後留存 audit_logs 紀錄；步驟 6 若遇 Wi-Fi 斷線，ESP32-S3 亮紅燈、OLED 顯示 OFFL／Q:1 暫存於本地 20 筆離線佇列，復網後補傳並靠 event_uuid 防止重複入庫；步驟 7 資料庫例外則由 get_db_connection() 自動 rollback() 避免殘留半成品資料。",
        q_size=10.2,
        a_size=10.1,
        a_after=1.0,
        line_spacing=1.1,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 10: G3 ERD 或等效資料關係圖
    # =========================================================================
    add_page_header_block(
        doc,
        "G3 系統架構與資料流程",
        "ERD 或等效資料關係圖｜初審本項 12 分",
        "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？",
        "資料之間怎麼對應？",
        compact=True,
    )
    add_official_bullet(
        doc,
        "使用關聯式資料庫時，請畫實體關係圖（ERD），標示資料表、主鍵、外鍵與資料間的關係。主鍵用來辨識每筆資料；外鍵連接相關資料表。",
        size=10.1,
        space_after=1.0,
        line_spacing=1.1,
    )
    add_official_bullet(
        doc,
        "不使用關聯式資料庫時，請用適合的圖說明資料結構、模型輸入輸出或裝置間的資料關係，並說明選圖理由。",
        size=10.1,
        space_before=0.5,
        space_after=1.0,
        line_spacing=1.1,
    )
    add_answer(doc, "本系統使用關聯式資料庫 SQLite 3，故採用實體關係圖（ERD）呈現全部 6 張資料表與主外鍵關聯：", size=10.0, space_after=1.5, line_spacing=1.08)
    add_picture_centered(doc, "fig3_erd.png", width_cm=15.0, space_before=1.0, space_after=2.5)
    add_qa(
        doc,
        "一筆資料能對應幾筆其他資料？如何避免重複、遺漏或互相矛盾？請在圖下說明，並交代省略的部分。",
        "基數對應：1 位使用者（users）可建多筆排程（1:N）；1 台藥盒（devices）對應多筆排程、服藥紀錄（adherence_logs）與環境讀數（environment_readings，皆 1:N）；1 筆排程對應 0 至多筆服藥紀錄（1:0..N，手動解鎖時 schedule_id 為 NULL）。防重複／矛盾機制：強制啟用 PRAGMA foreign_keys = ON；排程刪除採 ON DELETE SET NULL 保留服藥歷史；username、device_code、event_uuid 設 UNIQUE 防止重複建檔與斷線重複補傳；role／event_type／alert_level 設 CHECK 枚舉約束。省略部分：圖中省略 4 個查詢索引（如 idx_schedules_device）；audit_logs 刻意不綁 users 外鍵以完整保留未知帳號登入失敗與刪除後稽核紀錄。",
        q_size=10.1,
        a_size=10.0,
        a_after=1.0,
        line_spacing=1.09,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 11: G3 外部依賴與存取範圍
    # =========================================================================
    add_page_header_block(
        doc,
        "G3 系統架構與資料流程",
        "外部依賴與存取範圍｜初審本項 12 分",
        "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？",
        "系統要用哪些外部服務或工具？能讀寫哪些資料？",
        compact=True,
    )
    add_qa(
        doc,
        "系統用到哪些資料庫、外部服務、套件、模型或裝置？它們各自提供什麼功能？",
        "資料庫為 Python 內建 SQLite 3（儲存 6 張關聯表）；後端套件為 FastAPI、Uvicorn、WebSockets、Pydantic、Pytest（提供 REST／WS 服務與測試）；跨網外部服務為 Cloudflare Quick Tunnel（cloudflared，提供手機 4G/5G HTTPS/WSS 通道）與 pool.ntp.org（開機校時）；硬體端為 ESP32-S3-DevKitC-1 與 8 模組搭配 Adafruit SSD1306/DHT、ArduinoJson、WebSockets 程式庫。",
        q_size=10.1,
        a_size=10.0,
        a_after=2.0,
        line_spacing=1.09,
    )
    add_qa(
        doc,
        "你們的程式及使用的資料庫、服務、套件、模型或裝置，各能讀取或修改哪些資料？在哪裡檢查權限與資料內容？",
        "僅後端程序可讀寫本機 data/mediguard.db，前端瀏覽器無權直接碰觸資料庫；寫入與控制端點統一於後端 get_current_user()＋require_caregiver() 與 Pydantic/pillbox_logic.py 檢查權限與格式；ESP32-S3 僅能以 X-Device-Token 讀寫該裝置所屬排程、遙測與事件；Cloudflare 僅加密轉發流量不存資料；NTP 僅單向讀取時間封包不含個資。",
        q_size=10.1,
        a_size=10.0,
        a_after=2.0,
        line_spacing=1.09,
    )
    add_qa(
        doc,
        "外部服務故障或版本改變時，哪些操作會受影響？目前怎麼處理？可用一張圖說明。",
        "Cloudflare 中斷時僅影響外網 4G/5G 連線，可立即降級改連區網 IP（192.168.x.x:8000）；Python 套件以 requirements.txt 鎖定版本防破壞相容；Arduino 端棄用不相容之 ESP32Servo 改用原生微秒脈波、OLED 設 100ms 逾時跳過、DHT11 過濾 NaN。詳細依賴與存取邊界如下圖：",
        q_size=10.1,
        a_size=10.0,
        a_after=2.0,
        line_spacing=1.09,
    )
    add_picture_centered(doc, "fig4_external_dependencies.png", width_cm=15.0, space_before=1.0, space_after=1.0)
    doc.add_page_break()

    # =========================================================================
    # PAGE 12: G3 設計選擇與實際結果
    # =========================================================================
    add_page_header_block(
        doc,
        "G3 系統架構與資料流程",
        "設計選擇與實際結果｜初審本項 12 分",
        "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？",
        "為什麼選這種設計？實際效果如何？",
    )
    add_qa(
        doc,
        "請選一項重要設計：為什麼採用它，而不選另一個可行做法？",
        "我們在三個關鍵處做出明確取捨：(1) 採「FastAPI + SQLite 3 + 雙向全雙工 WebSocket（保留 REST）」而非「額外架設 Mosquitto MQTT Broker + MySQL」——可大幅降低 2 人小組維護與 G4 新環境一鍵重建門檻，又能直接由 Pytest 毫秒內建立隔離測試庫；(2) SG90 舵機採「ESP32-S3 原生微秒 50Hz 脈波＋非阻塞旗標派發」而非「ESP32Servo 程式庫或於 WS 回呼內直接轉動」；(3) 前端採「200-byte 輕量 telemetry_tick ＋ 單調遞增 seq 序號」而非「每次感測變化重傳 15KB 整頁 JSON」。",
    )
    add_qa(
        doc,
        "針對這項設計，做過哪些比較、修改或測試？結果能說明這個選擇的哪些好處與限制？",
        "(1) 實機測試結果：原 ESP32Servo 3.2.1 在 Core 3.3.12 上於 attach() 卡死，且在 WS 回呼內阻塞 950ms 造成手機點開鎖要連按多下才動；改為原生微秒脈波（22 週期 440ms）與非阻塞旗標後，每隔 0.9 秒連續 6 次遠端開關鎖實測 6/6 全命中、0 次斷線。前端改用輕量 tick＋seq 與 8 次光敏平滑濾波後，徹底消除手機觸控卡頓與時間跳針。\n"
        "(2) 好處與限制：好處是部署零額外伺服器、即時性與穩定度極高、37 項測試跑完僅需 1.42–3.01 秒；限制是 SQLite 屬單寫入鎖架構，若未來擴展至上百台藥盒高併發寫入，須改遷至 PostgreSQL。",
    )
    add_qa(
        doc,
        "哪個部分最難修改？若分析程式的判斷分支數量、程式長度或模組間的相互依賴，結果說明什麼？",
        "最難修改的是 firmware/mediguard_esp32s3/mediguard_esp32s3.ino（約 780 行），因單顆 MCU 主迴圈同時協調 WebSocket、3 顆按鈕防彈跳、DHT11、KY-018、OLED、SG90 與 20 筆離線佇列，任何長 delay() 皆會牽動網路與按鍵即時性。相對地，我們已將高風險業務邏輯全數抽離至後端 backend/services/pillbox_logic.py（6 個純函式，各小於 45 行、分支數 ≤ 6、零外部依賴），並以固定 JSON 契約解耦硬體與前後端，使商業規則修改風險降到最低且可即時回歸驗證。",
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 13: G4 受評版本與重建結果
    # =========================================================================
    add_page_header_block(
        doc,
        "G4 版本重建與交付",
        "受評版本與重建結果｜初審本項 6 分",
        "接手系統的人能照交付文件，在新環境安裝、使用受評版本嗎？",
        "本頁要回答的問題",
        compact=True,
    )
    add_qa(
        doc,
        "文件、測試與展示對應哪個程式版本？怎麼確認是同一版？",
        f"對應小組 GitHub 儲存庫 {REPO_URL} 之受評標籤 {CODE_COMMIT}（標籤連結：{TAG_URL}）。交付前以 git status 確認工作樹乾淨、建立對應標籤 v1.0-prelim，本文件之架構圖、37 項 Pytest 輸出、日誌摘錄與現場展示皆自同一受評版本檢出執行。",
        q_size=10.3,
        a_size=10.3,
        a_after=3.5,
    )
    add_qa(
        doc,
        "要在新環境重建這一版，需準備哪些設定、資料及步驟？請勿附密碼或金鑰。",
        "1. 前置環境：安裝 Python 3.11+（勾選 Add to PATH）與 Git；若要燒錄實體 ESP32-S3，另裝 Arduino IDE 2.x 及 esp32 3.x 核心與 README 所列 4 套程式庫。\n"
        "2. 套件與設定：下載受評版本後於根目錄執行 python -m venv .venv → .\\.venv\\Scripts\\Activate.ps1 → pip install -r requirements.txt；複製 .env.example 為 .env（本機示範可沿用範本設定，正式部署請自行替換 MEDIGUARD_SECRET_KEY 與裝置金鑰；不含任何真實密碼）；實體燒錄則複製 firmware/mediguard_esp32s3/config.example.h 為 config.h 填入當地 2.4GHz Wi-Fi 與電腦區網 IP。\n"
        "3. 啟動與驗證：雙擊 run_tests.bat 確認 37 項全通過；雙擊 start_mediguard.bat 自動以 seed.py 初始化 SQLite 並開啟 http://127.0.0.1:8000（跨網 4G/5G 測試可執行 start_remote_4g5g.bat；無硬體時可跑 python scripts/simulate_esp32.py --scenario all）。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "誰照文件在新環境安裝、操作過受評版本？哪些步驟成功？哪些還需協助？",
        f"目前已由組員 1（{MEMBER1_NAME}）依 README.md 於本機從零建立全新 .venv 虛擬環境、安裝全部套件、自動建立資料庫並驗證 37 項 Pytest、Web App 操作、模擬器與實體 COM3 燒錄連線，皆一次成功。誠實說明：目前尚未於第二台獨立電腦進行跨機重建測試（已列為正式提交前必補項目）；預期接手者較易遇到 Windows PowerShell 執行原則限制（已改寫為 .bat 帶 -ExecutionPolicy Bypass 降低門檻）與防火牆放行 8000 埠。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "交付前，小組檢查了哪些項目？組員或 AI 協助檢查時，最後由誰核對結果？",
        "交付前逐項檢查：(1) .gitignore 完整排除 .env、config.h、data/、logs/、tools/ 並掃描確認零真實 Wi-Fi 密碼或金鑰進入 Git 歷史；(2) requirements.txt 版本鎖定完整；(3) run_tests.bat 37/37 通過；(4) README.md 與 USER_MANUAL.md 與實測一致。凡 AI 協助產出之程式、測試與文件，最終皆由組員 1 實機執行 COM3、瀏覽器實測與人工逐項核對後才定案。",
        q_size=10.3,
        a_size=10.2,
        a_after=1.5,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 14: G5 資料保護與實際查核 (6 official questions — tightly balanced to 1 page at 10pt!)
    # =========================================================================
    add_page_header_block(
        doc,
        "G5 資訊安全與隱私",
        "資料保護與實際查核｜初審本項 12 分",
        "系統如何防止資料被不當查看、修改或外洩？",
        "本頁要回答的問題",
        compact=True,
    )
    add_qa(
        doc,
        "哪些人能看哪些資料、做哪些操作？如何確認不是只把畫面上的按鈕藏起來？",
        "主要照護者（caregiver_demo）可查看全部資料並執行排程 CRUD、改門檻與遠端開關鎖 SG90；家屬檢視者（viewer_demo）僅能唯讀檢視；未登入者僅能看登入頁與 /api/health；ESP32-S3 僅能以 X-Device-Token 存取 /api/device/* 與裝置 WS。除前端停用按鈕外，後端所有寫入與控制端點皆強制掛載 Depends(require_caregiver)，並由 test_security_rbac.py 及網頁「直接呼叫後端解鎖 API 測試」繞過畫面實測確認回傳 HTTP 403。",
        q_size=10.0,
        a_size=9.9,
        q_after=0.8,
        a_after=2.5,
        line_spacing=1.08,
    )
    add_qa(
        doc,
        "在取得授權的測試環境中，各測試帳號可以看哪些資料、做哪些操作？哪些操作應被拒絕？實測結果符合你們的權限規定嗎？",
        "實測四種身分全數符合規定：(1) caregiver_demo 執行新增／刪改排程與遠端開關鎖皆成功（200/201）；(2) viewer_demo 讀取儀表板正常（200），但直接發送 POST /api/schedules、PUT thresholds 與 POST remote-unlock 全遭後端回傳 HTTP 403 拒絕；(3) 未登入或偽造 Token 呼叫 API 回 401、連 WS 以 1008 關閉；(4) 錯誤 X-Device-Token 回 401 並記 denied。",
        q_size=10.0,
        a_size=9.9,
        q_after=0.8,
        a_after=2.5,
        line_spacing=1.08,
    )
    add_qa(
        doc,
        "在同一環境中，異常輸入或無權限操作被拒絕後，原資料有沒有被改動？應允許的正常操作仍能完成嗎？",
        "由 test_security_rbac.py 與瀏覽器實測前後比對 SQLite：viewer_demo 越權呼叫與 422 異常輸入被拒後，排程總數、temp_max 與 pending_command 均零改動，並留存 audit_logs (status='denied'/'error')；隨後以 caregiver_demo 正常新增排程仍回傳 HTTP 201 順利完成。",
        q_size=10.0,
        a_size=9.9,
        q_after=0.8,
        a_after=2.5,
        line_spacing=1.08,
    )
    add_qa(
        doc,
        "你們怎麼查網頁、Log、GitHub 或給 AI 的內容是否洩露密碼、金鑰或個資？",
        "資料庫密碼採 120,000 次加鹽 PBKDF2-SHA256、裝置金鑰採 SHA-256 雜湊無明文；backend/logging_config.py 以正則自動將 Bearer Token、password 與 X-Device-Token 遮罩為 [REDACTED]，並由 test_logs_never_leak_passwords_or_tokens 驗證 logs/mediguard.log 與 audit_logs 不含明文；上傳 GitHub 前執行全歷史關鍵字掃描確認零 .env、零 config.h、零真實 Wi-Fi 密碼。",
        q_size=10.0,
        a_size=9.9,
        q_after=0.8,
        a_after=2.5,
        line_spacing=1.08,
    )
    add_qa(
        doc,
        "若收集個人資料，為什麼需要？誰管理、怎麼保存、何時刪除？若不收集，如何確認？",
        "本系統不收集身分證字號、病歷號、電話、住址或處方影像，僅存去識別化帳號代稱與自填藥品提醒名稱；已逐欄檢視 backend/database.py 6 張資料表 Schema 確認無多餘個資欄位，且本機資料庫可由照護者隨時刪除或清空。",
        q_size=10.0,
        a_size=9.9,
        q_after=0.8,
        a_after=2.5,
        line_spacing=1.08,
    )
    add_qa(
        doc,
        "開放使用前，哪項資料或操作最需要保護？考量輸入、套件及部署等風險，說明誰查過、實測能確認什麼、哪些仍待查。若由 AI 協助，請說明如何核對它的判斷。",
        "最需保護「遠端解鎖 SG90」與「排程修改」（攸關安眠藥防誤服安全）。已由組員核對參數化 SQL（防 SQLi）、Pydantic 驗證、requirements.txt 鎖版與 Cloudflare HTTPS/WSS 加密，並以自動化測試與瀏覽器實測確認 RBAC 與日誌遮罩有效；仍待補查強化：正式開放前須更換預設示範帳密與隨機 32-byte SECRET_KEY，並新增登入失敗速率限制。AI 協助之資安建議皆經組員以實測 403/401 與掃描日誌逐項核對後才採納。",
        q_size=10.0,
        a_size=9.9,
        q_after=0.8,
        a_after=1.0,
        line_spacing=1.08,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 15: G6 系統紀錄與錯誤原因
    # =========================================================================
    add_page_header_block(
        doc,
        "G6 系統紀錄與錯誤處理",
        "系統紀錄與錯誤原因｜初審本項 4 分",
        "系統紀錄能幫你查明錯誤原因嗎？",
        "本頁要回答的問題",
        compact=True,
    )
    add_qa(
        doc,
        "請選一次實際發生或在取得授權的測試環境重現的系統錯誤。當時是誰做了什麼操作，或是系統自動執行了哪項工作？發生什麼事？",
        "在授權測試環境執行模擬腳本 python scripts/simulate_esp32.py --scenario bad_sensor（模擬實機 DHT11 訊號線鬆脫或電磁干擾回傳極端壞值），以裝置 MEDIBOX-001 上報 temperature=99.9°C、humidity=150.0% 之遙測封包。後端立即攔截並回傳 HTTP 422 Unprocessable Entity，阻止異常讀數寫入歷史資料庫與誤發高溫警報。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.0,
    )
    add_official_bullet(
        doc,
        "哪些系統紀錄（Log）來自這次操作？請摘出有用的內容，說明小組怎麼據此查找原因。",
        size=10.3,
        space_after=1.5,
    )
    p_log = add_p(
        doc,
        '{"timestamp":"2026-12-01T08:33:23.339440+00:00","level":"ERROR","logger":"mediguard",\n'
        ' "message":"Invalid telemetry packet from device=MEDIBOX-001: 溫度讀數 99.9°C 超出 DHT11 合理範圍 (0.0~50.0°C)",\n'
        ' "actor":"MEDIBOX-001","action":"telemetry_ingest","error_code":"INVALID_SENSOR_DATA"}\n'
        '{"timestamp":"2026-12-01T08:33:23.340444+00:00","level":"WARNING","logger":"mediguard",\n'
        ' "message":"HTTP POST /api/device/telemetry -> 422","request_id":"54e3f706","status":"422"}',
        size=8.9,
        space_before=1.5,
        space_after=2.5,
        line_spacing=1.08,
        left_indent_cm=0.85,
    )
    pPr = p_log._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F3F4F6"/>'))
    pPr.append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:left w:val="single" w:sz="8" w:space="6" w:color="666666"/></w:pBdr>'))
    add_answer(
        doc,
        "小組依據 error_code=INVALID_SENSOR_DATA、actor=MEDIBOX-001、request_id=54e3f706 與異常數值 99.9°C，立即排除後端崩潰或權限失敗，鎖定為裝置端 DHT11 讀值超出物理邊界；同時網頁 G6 稽核分頁亦同步留存該筆 telemetry_ingest error 紀錄。",
        size=10.2,
        space_after=3.5,
    )
    add_qa(
        doc,
        "這個錯誤還可能有哪些原因？你們怎麼查證？重新執行出錯的操作時，系統紀錄顯示什麼結果？",
        "其他可能原因包含 DHT11 3.3V 供電不穩、GPIO 5 杜邦線接觸不良或韌體未過濾 NaN。我們透過 COM3 序列埠核對實體原始讀值並檢查接線，確認實機環境穩定為 28.1°C／77%。重新發送正常數值（25.4°C／52.0%）至 /api/device/telemetry 後，後端回傳 HTTP 201 Created、alert_level=normal，且 logs/mediguard.log 不再出現 ERROR 或 422 警告。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "紀錄若未保存所有操作，會影響哪些判斷？如何確認沒有誤存不必要的個人資料、使用者輸入或登入資料？",
        "為免磁碟膨脹，本系統不將高頻唯讀查詢（如毫秒級 WebSocket telemetry_tick 與儀表板瀏覽）逐筆寫入實體 Log 檔，因此無法反推「某位檢視者某秒看過幾次畫面」；但所有登入、權限拒絕、資料異動與錯誤皆完整記錄，不影響資安與故障追查。同時透過 JsonRedactingFormatter 自動遮罩密碼與 Token，並由自動化測試確認日誌檔零明文憑證與多餘個資。",
        q_size=10.3,
        a_size=10.2,
        a_after=1.5,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 16: G7 整套流程與失敗情況驗證
    # =========================================================================
    add_page_header_block(
        doc,
        "G7 整套流程驗證",
        "整套流程與失敗情況驗證｜初審本項 10 分",
        "你們怎麼驗證使用者能完成一項主要工作的所有步驟？",
        "本頁要回答的問題",
        compact=True,
    )
    add_qa(
        doc,
        "請選第 4 頁中的一項主要工作，說明本次受評版本從開始操作到完成的測試步驟與結果。結果符合第 5 頁的完成條件嗎？",
        "選定第 4 頁「照護者設定排程 → 到點解鎖雙重確認 → 重鎖防誤服與環境告警」執行端到端驗證：(1) 照護者於手機 4G/5G 登入並以滑桿新增排程 → HTTP 201 且 ESP32-S3 於 1 秒內收到 [WS-SYNC]（符合條件 1）；(2) 抵達服藥視窗與點擊遠端解鎖 → SG90 瞬間轉至 105°、RGB 亮純藍燈、手機即時顯示已解鎖（符合條件 2、3）；(3) 照亮 KY-018 模擬開蓋（Lid=OPEN）並按鍵 1 確認服藥 → SG90 立即轉回 15° 重鎖，網頁即時新增 1 筆雙重確認紀錄且同排程不再自動解鎖（符合條件 2）；(4) 對 DHT11 呵氣使濕度 >80% → 實體 RGB 轉純紅燈、手機免重整顯示警示橫幅（符合條件 3）。全數符合第 5 頁完成條件。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "斷線、重複送出或多人同時操作時會發生什麼事？請選和系統用途有關的情況測試。",
        "(1) 斷線與離線補傳：斷開 Wi-Fi 後，ESP32-S3 亮紅燈、OLED 顯示 OFFL 與 Q:1，實體按鍵與鎖扣仍正常運作並暫存於 20 筆 offlineQueue，復網自動重連 WS 後自動補傳歸零。\n"
        "(2) 重複送出冪等保護：對同一 event_uuid 連送兩次 POST /api/device/events，首次回 duplicate=False 入庫，第二次回 duplicate=True 並沿用原紀錄 ID，遵從率維持精準不重複。\n"
        "(3) 高頻連續遠端操作：以腳本每隔 0.9 秒對實體藥盒連發 6 次「遠端解鎖 ↔ 遠端上鎖」，6 次皆回 pushed_live=True，COM3 完整執行 6 次 SG90 轉動且 0 斷線、0 遺失；指令領取採一次性清除避免重複觸發。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "除了撰寫測試的人，還有誰核對過這項工作的測試步驟和預期結果？哪些結果來自模擬，哪些來自真人操作？",
        "自動化模擬結果來自 37 項 Pytest（test_e2e_workflows.py 等）與 simulate_esp32.py；真人實機結果來自手機 4G/5G（Cloudflare 加密通道）與區網網頁操作連動實體 ESP32-S3（SG90、DHT11、KY-018、按鈕、RGB、OLED）。所有測試步驟與完成結果皆由兩位組員與受訪家人（組員 1 母親）共同檢視核對。",
        q_size=10.3,
        a_size=10.2,
        a_after=3.5,
    )
    add_qa(
        doc,
        "開放使用前，哪些重要情況還沒驗證？目前有哪些使用限制或補查安排？",
        "尚未驗證「連續 7 天全天候長期穩定運行」、「超過 20 筆超長斷網離線佇列滿載覆寫」及「第二台獨立電腦跨機重建」；目前單一主藥艙且需穩定 5V 電源，以上均已排入複審階段補查清單。",
        q_size=10.3,
        a_size=10.2,
        a_after=1.5,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 17: P1 組員 1 (陳博宇)
    # =========================================================================
    add_page_header_block(
        doc,
        "P1 系統理解與設計理由",
        f"組員 1 ｜姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}｜初審本項 12 分",
        "你能說明系統怎麼運作、為什麼這樣設計嗎？",
        "本頁要回答的問題",
    )
    add_qa(
        doc,
        "選一項你熟悉的操作，用自己的話說明：使用者做什麼？系統怎麼處理？資料存哪裡？",
        "以媽媽睡前服用安眠藥為例：抵達排程視窗（例如 22:00 前 10 分至後 30 分）且當日尚未服藥時，ESP32-S3 主迴圈的 evaluateSchedules() 會呼叫 moveServoLock(false)，從 GPIO 10 輸出 22 個 50Hz 微秒脈波（1650µs）將 SG90 舵機轉至 105° 解鎖，同時 KY-016 RGB 亮純藍燈、KY-012 蜂鳴器提醒、OLED 顯示 TAKE MED!。使用者打開盒蓋時，盒內 GPIO 4（ADC1）的 KY-018 光敏經 8 次取樣平滑濾波測得進光量 ≥ 1800，標記 lidOpenedDuringDose=true；取藥後按下 GPIO 15 實體確認鍵，韌體立即將該排程標記 takenToday=true、把 SG90 轉回 15° 重新上鎖防止忘記已吃而重複取藥，並產生唯一 event_uuid 經 WebSocket 送回 FastAPI 後端，寫入 SQLite 的 adherence_logs 與 audit_logs，同時即時推播更新家人手機畫面。",
    )
    add_qa(
        doc,
        "以你剛說的操作為例，小組為什麼這樣處理資料？你考慮過哪些其他做法？",
        "1. 腳位與感測：本板為 ESP32-S3-DevKitC-1 N16R8，GPIO 33–37 被內部 8MB OPI PSRAM 佔用且 ADC2 開 Wi-Fi 時會衝突，因此全部訊號改接左側安全腳 J1，光敏特別接在 ADC1（GPIO 4）並加 8 次平滑濾波。\n"
        "2. 通訊協定：原本考慮只用每 10–15 秒 HTTP 輪詢，但實測遠端解鎖會延遲且斷網漏紀錄；改為全雙工 WebSocket（搭配 WiFi.setSleep(false)）加 20 筆離線佇列後，有網毫秒級同步、斷網自動暫存補傳。\n"
        "3. 舵機驅動：原本嘗試第三方 ESP32Servo 程式庫，但在 Core 3.3.12 上會卡死開機，改用原生微秒 50Hz 脈波後穩定無抖動。",
    )
    add_qa(
        doc,
        "如果一項需求改變，哪些地方要跟著改？為什麼？",
        "若需求改為「7 日多格獨立藥盒」，影響包含：(1) 硬體與韌體：單顆 SG90 不夠，須在既有 I2C（GPIO 8/9）加掛 PCA9685 16 路 PWM 擴充板驅動多顆舵機與各格開蓋感測，韌體 ScheduleItem 結構須加 slot_index 對應格號；(2) 資料庫與前後端：SQLite 的 medication_schedules 須新增 slot_number 欄位，後端驗證須防止同藥格被排程衝突指派，Web App 排程表單也須新增藥格下拉選單，才能維持三端資料一致。",
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 18: P1 組員 2
    # =========================================================================
    add_page_header_block(
        doc,
        "P1 系統理解與設計理由",
        f"組員 2 ｜姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}｜初審本項 12 分",
        "你能說明系統怎麼運作、為什麼這樣設計嗎？",
        "本頁要回答的問題",
    )
    add_qa(
        doc,
        "選一項你熟悉的操作，用自己的話說明：使用者做什麼？系統怎麼處理？資料存哪裡？",
        "以主要照護者在手機 4G/5G 網路遠端管理排程與解鎖藥盒為例：使用者登入後，前端 app.js 取得後端簽發之 HMAC-SHA256 Bearer Token 並建立 wss://.../ws/dashboard 加密長連線。當照護者送出「新增排程」或點擊「遠端解鎖 SG90」時，前端透過 fetch() 帶上 Authorization 標頭呼叫後端 API；後端先由 get_current_user() 驗簽，再由 require_caregiver() 確認角色（若為 viewer 直接回 403 並記稽核）。通過後，排程經 validate_schedule_input() 檢查並存入 SQLite 的 medication_schedules；遠端解鎖則由 async 端點經 RealtimeHub 立刻將 32-byte 指令 {\"type\":\"cmd\",\"command\":\"UNLOCK\"} 推給線上 ESP32-S3，寫入 audit_logs 並即時廣播狀態給所有連線手機。",
    )
    add_qa(
        doc,
        "以你剛說的操作為例，小組為什麼這樣處理資料？你考慮過哪些其他做法？",
        "1. 資料庫選型：放棄單一 JSON 檔或獨立 MySQL，選用 Python 內建 SQLite 3 搭配 6 張正規化關聯表、外鍵與 UNIQUE 約束（如 event_uuid），既防止重複與孤兒資料，又能讓新環境一鍵重建免裝額外資料庫。\n"
        "2. 推播封包拆分：初期感測器一變動就重推 15KB 完整儀表板，造成手機反覆重繪卡頓與時間跳針；改拆為 200-byte 輕量 telemetry_tick 加單調遞增 seq 序號後，只更新 5 個數字並自動丟棄亂序封包。\n"
        "3. 後端強制 RBAC：前端隱藏按鈕可被開發者工具或 curl 繞過，唯有後端每個寫入端點都套用 require_caregiver() 才真正安全。",
    )
    add_qa(
        doc,
        "如果一項需求改變，哪些地方要跟著改？為什麼？",
        "若需求改為「一位照護者同時管理多台智慧藥盒」，須連動修改：(1) 資料庫與權限：新增 user_device_roles 多對多關聯表，所有 API 除驗證角色外須核對使用者是否擁有該 device_code 權限，避免誤控他人藥盒；(2) WebSocket 與前端：RealtimeHub 的 dashboard_clients 須記錄各自訂閱的 device_code 分流廣播，前端頂部則須加上藥盒切換選單並於切換時重新綁定 WS 目標裝置。",
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 19: P2 組員 1 (陳博宇)
    # =========================================================================
    add_page_header_block(
        doc,
        "P2 個人成果與責任",
        f"組員 1 ｜姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}｜初審本項 6 分",
        "你負責什麼？如何與組員合作完成？",
        "本頁要回答的問題",
    )
    add_qa(
        doc,
        "你做了哪些決定、完成哪些成果？請用一個具體例子說明。",
        "我負責需求訪談、硬體電路整合與 ESP32-S3 實機韌體驗證。具體完成成果包含訪談母親確認「睡前安眠藥常忘記有沒有吃過」之真實需求，以及獨立組裝接線並燒錄 ESP32-S3-DevKitC-1 N16R8 與 8 大模組（0.91吋 OLED、DHT11、KY-018、SG90、LM2596S、KY-012、KY-016 RGB、3 顆對角按鈕）。具體決定例子：實測時發現混色燈號對長輩不直觀、光敏數值抖動、且 ESP32Servo 卡死開機，於是我決定將 KY-016 簡化為「純紅／純綠／純藍」三色、替 KY-018 加入 8 次平滑濾波、並改採原生微秒 50Hz 脈波與非阻塞 WS 旗標，實測達成 6 連發遠端開關鎖 100% 瞬間命中。",
    )
    add_qa(
        doc,
        "誰提供資料或協助，讓你完成這項成果？你把成果交給誰？對方怎麼用？",
        "組員 2 提供後端 /ws/device/MEDIBOX-001 與 /api/device/* 的 JSON 欄位契約、X-Device-Token 認證格式及一鍵啟動 FastAPI 腳本，讓我能在實機麵包板上直接對接測試。我則將實機量測出的 DHT11 正常讀值範圍（約 28°C／77%）、KY-018 開盒門檻（1800）、硬體按鈕事件類型與 COM3 序列埠除錯紀錄回饋給組員 2，供其調整後端門檻、前端狀態顯示與 G6/G7 測試情境。",
    )
    add_qa(
        doc,
        "哪些工作由你完成，哪些由組員或 AI 協助？請說清楚各自負責的部分。",
        "(1) 本人獨立完成：母親訪談、麵包板全部杜邦線插接、電池盒與 LM2596S 電壓實測、手電筒照光敏、對 DHT11 呵氣測告警、實體按鈕測試、手機 4G/5G 實機操作與 COM3 驗證。\n"
        "(2) AI 協助、本人把關：由 AI 協助草擬 C++ 韌體狀態機與 WebSocket 程式；由我實機燒錄觀察異常（舵機震動、連按斷線、純三色 RGB 需求）主導修改與最終驗收。\n"
        "(3) 組員 2 負責：後端 FastAPI、SQLite 資料庫、前端 Web App 與 37 項 Pytest 自動化測試（本人參與跨端整合與核對）。",
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 20: P2 組員 2
    # =========================================================================
    add_page_header_block(
        doc,
        "P2 個人成果與責任",
        f"組員 2 ｜姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}｜初審本項 6 分",
        "你負責什麼？如何與組員合作完成？",
        "本頁要回答的問題",
    )
    add_qa(
        doc,
        "你做了哪些決定、完成哪些成果？請用一個具體例子說明。",
        "我負責系統軟體架構、SQLite 資料庫、FastAPI 後端、響應式 Web App 與自動化測試。完成成果包含 6 張正規化資料表（database.py）、REST API 與雙向 WebSocket Hub（main.py）、純函式商業邏輯（pillbox_logic.py）、RBAC 與日誌遮罩（auth.py／logging_config.py）、滑動服藥時間與「快速設為 x 分鐘後」介面、37 項 Pytest 與 Windows 一鍵啟動／4G/5G 遠端通道腳本。具體決定例子：決定於後端全面實作 PBKDF2-SHA256 雜湊與 require_caregiver() 守衛，並在前端加做「直接呼叫後端解鎖 API 測試」按鈕，讓初審現場一鍵驗證 HTTP 403 攔截與資料庫零異動。",
    )
    add_qa(
        doc,
        "誰提供資料或協助，讓你完成這項成果？你把成果交給誰？對方怎麼用？",
        "組員 1 提供受訪母親安眠藥防重複誤服的真實情境、實體 ESP32-S3 回傳之感測器數值特性（室內濕度 77%、光敏 ADC 雜訊區間），以及手機端操作回饋（提出滑動選時間、台灣時區與 4G/5G 跨網控制需求）。我將完整可執行的後端伺服器、硬體模擬器（simulate_esp32.py）、三支一鍵腳本與自動化測試套件交付組員 1，供其實體藥盒對接 0.0.0.0:8000 與 Cloudflare 跨網展示。",
    )
    add_qa(
        doc,
        "哪些工作由你完成，哪些由組員或 AI 協助？請說清楚各自負責的部分。",
        "(1) 本人主導設計與審查：依初審評分標準界定 6 張資料表 ERD、Caregiver／Viewer 權限矩陣、邊界測試清單與回歸驗證準則。\n"
        "(2) AI 協助、本人審查驗收：由 AI 協助加速撰寫 FastAPI、WebSocket、前端程式與測試碼；由本人負責核對商業邏輯、執行突變測試與瀏覽器越權實測，確認程式碼與需求一致。\n"
        "(3) 組員 1 負責：實體 ESP32-S3 麵包板接線、電源調校與實機韌體測試（本人配合將指令升級為 32-byte async 推播與輕量 telemetry_tick）。",
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 21: P3 組員 1 (陳博宇)
    # =========================================================================
    add_page_header_block(
        doc,
        "P3 程式審查與驗證",
        f"組員 1 ｜姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}｜初審本項 8 分",
        "你怎麼確認你查的程式符合需求？",
        "本頁要回答的問題",
        compact=True,
    )
    add_qa(
        doc,
        "請選一項你檢查過的功能。它應符合什麼需求？你核對了哪些處理步驟？",
        "我審查 ESP32-S3 韌體（mediguard_esp32s3.ino）的「感測器讀取、防誤服舵機鎖扣與即時 WebSocket 同步」功能，應符合準時開鎖、開蓋＋按鍵雙重確認立即重鎖、過濾異常感測、純三色燈號與斷網不漏事件等需求。我逐一核對了 setup() 5 階段開機（含 I2C OLED 100ms 逾時）、readSensors() 的 DHT11 合理範圍過濾與 KY-018 8 次平滑濾波，以及 handleButtons() 與 processPendingWsTasks() 之執行順序。",
        q_size=10.1,
        a_size=10.1,
        a_after=3.0,
        line_spacing=1.1,
    )
    add_qa(
        doc,
        "重要計算或判斷應得到什麼結果？你用哪些例子與資料確認？",
        "以實機 COM3 序列埠數據逐筆確認：(1) 遮暗時光敏 LDR≈634–940（<1800 判 Lid=SHUT）、手電筒照射時 LDR≈2475（≥1800 判 Lid=OPEN）；(2) DHT11 實測穩定回傳 28.0–28.9°C／77–78%，無 NaN 誤報；(3) 舵機 15° 上鎖對應 750µs、105° 解鎖對應 1650µs，並實測正常亮純綠、解鎖亮純藍、呵氣超標亮純紅無混色。",
        q_size=10.1,
        a_size=10.1,
        a_after=3.0,
        line_spacing=1.1,
    )
    add_qa(
        doc,
        "你本人查過哪些可能造成資料外洩或越權操作的地方？怎麼查，結果如何？",
        "親自查核兩處高風險點：(1) 檢視 .gitignore 與 Git 追蹤清單，確認含真實 Wi-Fi 密碼與後端 IP 的 firmware/mediguard_esp32s3/config.h 完全排除在外，版控僅留空白範本 config.example.h；(2) 核對韌體 WS／HTTP 標頭均帶 X-Device-Token，對應 G5 實測無法越權存取使用者管理端點。",
        q_size=10.1,
        a_size=10.1,
        a_after=3.0,
        line_spacing=1.1,
    )
    add_qa(
        doc,
        "AI 建議你怎麼實作或測試這個功能？請舉一例，說明你怎麼用需求、紀錄或測試查證，以及為什麼採用、修改後採用或不採用。什麼結果會讓你改變決定？",
        "AI 最初建議用 ESP32Servo 程式庫驅動 SG90，並在 onWebSocketEvent() 收到 UNLOCK 時直接呼叫 delay(150) 蜂鳴與 800ms 舵機轉動。我實際燒錄讀 COM3 開機紀錄發現印完 [BOOT 3/5] DHT11 OK 即在 ESP32Servo.attach() 卡死；後續又從伺服器日誌查出回呼阻塞導致 WS 斷線、手機連按無反應。故我「修改後採用」：改以原生微秒 50Hz 脈波＋回呼僅設 volatile pendingWsCommand 旗標移至 loop() 執行，並以 6 連發壓力實測驗證 6/6 全命中、0 斷線。若未來更換大扭力舵機導致 22 週期（440ms）來不及到位，則會調高脈波數或改加獨立硬體 PWM 板。",
        q_size=10.1,
        a_size=10.1,
        a_after=3.5,
        line_spacing=1.1,
    )
    add_p(
        doc,
        "如果 AI 沒有給你這類建議，請用你自己實際做過的一個程式或測試決定作答。可引用 G2、G5 的結果，說明你怎麼確認測試能分辨正確與錯誤，以及還有哪些限制。",
        size=9.8,
        space_before=2,
        space_after=0,
        line_spacing=1.15,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 22: P3 組員 2
    # =========================================================================
    add_page_header_block(
        doc,
        "P3 程式審查與驗證",
        f"組員 2 ｜姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}｜初審本項 8 分",
        "你怎麼確認你查的程式符合需求？",
        "本頁要回答的問題",
        compact=True,
    )
    add_qa(
        doc,
        "請選一項你檢查過的功能。它應符合什麼需求？你核對了哪些處理步驟？",
        "我審查後端核心判斷（pillbox_logic.py）、權限認證（auth.py／main.py）與結構化日誌（logging_config.py），應符合防止安眠藥重複開鎖、攔截異常輸入與壞封包、後端強制區分 Caregiver／Viewer 權限、不洩漏帳密與防重複入庫等需求。我逐一核對了 PBKDF2-SHA256 密碼雜湊、HMAC-SHA256 Token 驗簽、require_caregiver() 攔截、event_uuid 冪等邏輯與 SQLite 交易回滾流程。",
        q_size=10.1,
        a_size=10.1,
        a_after=3.0,
        line_spacing=1.1,
    )
    add_qa(
        doc,
        "重要計算或判斷應得到什麼結果？你用哪些例子與資料確認？",
        "引用 G2 tests/test_pillbox_logic.py（31 項通過）：以 08:00 排程於 08:10 驗證未服藥允許開鎖、已服藥強制拒絕（status='already_taken'）；跨日 23:55 於 00:05 算出 +10 分鐘正常開鎖；DHT11 NaN／-5°C／99% 與 ADC -1／4096 皆拋錯拒絕。並執行突變測試刻意移除 already_taken_today 檢查，確認測試立刻報出 AssertionError 失敗，證明測試能分辨對錯不誤判。",
        q_size=10.1,
        a_size=10.1,
        a_after=3.0,
        line_spacing=1.1,
    )
    add_qa(
        doc,
        "你本人查過哪些可能造成資料外洩或越權操作的地方？怎麼查，結果如何？",
        "親自查核三處：(1) 檢查所有寫入與控制端點皆掛載 Depends(require_caregiver)，並由 test_security_rbac.py 與瀏覽器實測確認 Viewer 越權呼叫回 HTTP 403 且原資料零異動（引用 G5）；(2) 檢查全部 SQL 皆用問號參數化查詢防 SQL Injection；(3) 實測錯誤密碼登入後檢視 logs/mediguard.log 與 audit_logs，確認不含任何密碼或 Token 明文。",
        q_size=10.1,
        a_size=10.1,
        a_after=3.0,
        line_spacing=1.1,
    )
    add_qa(
        doc,
        "AI 建議你怎麼實作或測試這個功能？請舉一例，說明你怎麼用需求、紀錄或測試查證，以及為什麼採用、修改後採用或不採用。什麼結果會讓你改變決定？",
        "AI 最初把錯誤稽核 write_audit_log() 寫在 with get_db_connection() 內緊接 raise HTTPException(401/422/409)，且前端以整份 15KB 封包直接截字串顯示 UTC 時間。我在瀏覽器實測 bad_sensor 對照 G6 稽核表時，發現 422 錯誤竟未存入資料庫——查碼確認是例外觸發了 conn.rollback()；同時手機顯示慢 8 小時且跳針。因此我「修改後採用」：拋例外前明確 conn.commit()、改為 200-byte telemetry_tick＋單調 seq 並轉 Asia/Taipei，補齊回歸測試全數通過。若未來改採背景非同步稽核佇列，才會移除同步 commit 寫法。",
        q_size=10.1,
        a_size=10.1,
        a_after=3.5,
        line_spacing=1.1,
    )
    add_p(
        doc,
        "如果 AI 沒有給你這類建議，請用你自己實際做過的一個程式或測試決定作答。可引用 G2、G5 的結果，說明你怎麼確認測試能分辨正確與錯誤，以及還有哪些限制。",
        size=9.8,
        space_before=2,
        space_after=0,
        line_spacing=1.15,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 23: P4 組員 1 (陳博宇)
    # =========================================================================
    add_page_header_block(
        doc,
        "P4 問題處理與回歸驗證",
        f"組員 1 ｜姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}｜初審本項 4 分",
        "你如何處理問題，並確認相關功能仍正常？",
        "本頁要回答的問題",
        compact=True,
    )
    add_qa(
        doc,
        "請選一個你實際處理過的問題。發生什麼事？你先查什麼？為什麼？",
        "實機整合時處理了兩個真實問題：(1) 按實體鍵 3 觸發 SG90 時，LM2596S 數位電壓表從空載 5.2V 掉至 4.9V，舵機僅小幅震動卻不轉動；(2) 升級 WebSocket 後，手機點「遠端解鎖／上鎖」常無反應或要連按多下才動。排查順序與理由：問題 1 先從 COM3 確認軟體端確實送出精準 PWM 脈波（排除程式問題），再量測穩壓板與 4 顆 AA 電池盒開關，鎖定為壓差臨界掉壓與電源接觸異常；問題 2 先查後端連線日誌，發現每次點上鎖後立刻出現 connection closed 與 ESP32 重連，快速定位是 WebSocket 接收回呼內阻塞 950ms 轉舵機＋蜂鳴所致。",
        q_size=10.2,
        a_size=10.2,
        a_after=3.5,
        line_spacing=1.12,
    )
    add_qa(
        doc,
        "你怎麼處理這個問題，如何避免影響其他資料？若需要協助，請說明是哪個步驟、由誰提供什麼協助。",
        "問題 1 透過重啟整理電池盒供電並確認共地線穩固後即恢復轉動，同時以純微秒 50Hz 脈波取代卡死的 ESP32Servo，並規劃展示改用全新電池或 9V–12V 變壓器供電根治壓差。問題 2 與組員 2 及 AI 協作修改韌體與後端協定：在 onWebSocketEvent() 內只設輕量 volatile pendingWsCommand 旗標（0.01ms 即返回），移至 loop() 執行 22 週期（440ms）脈波並將心跳逾時放寬至 30 秒；全程不更動既有 SQLite 資料表與離線佇列格式，避免影響已存資料。",
        q_size=10.2,
        a_size=10.2,
        a_after=3.5,
        line_spacing=1.12,
    )
    add_qa(
        doc,
        "你重做原先出錯的操作時，問題還會出現嗎？原本正常的相關功能重測後結果如何？還有哪些情況沒確認？",
        "重測原先出錯操作：以腳本每 0.9 秒對實體藥盒連發 6 次遠端解鎖↔上鎖壓測，6 次全部即時轉動（105°/15°）、回傳 ACK 且 0 次斷線；按實體鍵 3 亦順暢轉動。相關功能回歸測試：重查 OLED 0x3C（顯示 LIVE）、DHT11（28.0°C／77%）、KY-018 8 次平滑開盒偵測與純三色 RGB 切換皆維持正常。尚未確認項目為連續數小時頻繁開關鎖下之電池續航曲線。",
        q_size=10.2,
        a_size=10.2,
        a_after=5.0,
        line_spacing=1.12,
    )
    add_p(doc, "現場核對", size=12.5, bold=True, space_before=6, space_after=4, line_spacing=1.15)
    add_p(
        doc,
        "回歸驗證是修改後，重新測試原本正常的相關功能，確認沒有受影響。本頁記錄不能取代現場操作。初審由委員就已完成的功能出簡短題目，請本人現場回答或操作。時間、工具與替代方式依事前公告。",
        size=10.2,
        space_after=0,
        line_spacing=1.22,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 24: P4 組員 2
    # =========================================================================
    add_page_header_block(
        doc,
        "P4 問題處理與回歸驗證",
        f"組員 2 ｜姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}｜初審本項 4 分",
        "你如何處理問題，並確認相關功能仍正常？",
        "本頁要回答的問題",
        compact=True,
    )
    add_qa(
        doc,
        "請選一個你實際處理過的問題。發生什麼事？你先查什麼？為什麼？",
        "瀏覽器與手機整合實測時實際發現兩項問題：(1) 執行 bad_sensor 壞封包（99.9°C／150%）後，logs/mediguard.log 有印 ERROR，但網頁 G6 稽核表卻查無該筆紀錄；(2) 升級 WebSocket 後，手機端「最後同步時間」慢 8 小時且頻繁跳針，拖慢遠端按鈕反應。排查順序與理由：問題 1 先確認端點回傳 HTTP 422，接著查 database.py 的 get_db_connection()，立刻查出 raise HTTPException 落在 with 交易內觸發 conn.rollback() 把剛寫入的 audit_logs 一併回滾；問題 2 查 app.js 與伺服器日誌，查出未將 UTC 轉 Asia/Taipei 且每秒重推 15KB 整頁 JSON 導致手機重繪過載與亂序更新。",
        q_size=10.2,
        a_size=10.2,
        a_after=3.5,
        line_spacing=1.12,
    )
    add_qa(
        doc,
        "你怎麼處理這個問題，如何避免影響其他資料？若需要協助，請說明是哪個步驟、由誰提供什麼協助。",
        "問題 1 於 backend/main.py 四處錯誤／拒絕拋出點（authenticate_device、login、create_schedule、ingest_telemetry）在 write_audit_log() 後先執行 conn.commit() 再拋 HTTPException，同時確保主業務表在驗證失敗時完全未執行 INSERT，絕不寫入髒資料。問題 2 與組員 1 協作三端同步優化：後端感測更新改推 200-byte 輕量 telemetry_tick 加單調序號 seq；前端 app.js 改以 Asia/Taipei 格式化時間並僅更新 5 個數字卡片、丟棄舊 seq；組員 1 則於韌體端加入 8 次光敏平滑濾波。",
        q_size=10.2,
        a_size=10.2,
        a_after=3.5,
        line_spacing=1.12,
    )
    add_qa(
        doc,
        "你重做原先出錯的操作時，問題還會出現嗎？原本正常的相關功能重測後結果如何？還有哪些情況沒確認？",
        "重測原先出錯操作：重送 bad_sensor 後網頁 G6 稽核分頁立即正確顯示 telemetry_ingest error；手機端（含 4G/5G Cloudflare 通道）顯示正確台灣時間且穩定遞增不跳針，遠端解鎖／上鎖單擊即反應。相關功能回歸驗證：在 test_e2e_workflows.py 與 test_security_rbac.py 補上錯誤稽核持久化回歸斷言後，重跑全部 37 項 Pytest 全數通過（1.42 秒），原有排程 CRUD、Viewer 403 與日誌遮罩均未受影響。尚未確認項目為 >10 位家屬同時開啟手機 WS 之長期併發負載。",
        q_size=10.2,
        a_size=10.2,
        a_after=5.0,
        line_spacing=1.12,
    )
    add_p(doc, "現場核對", size=12.5, bold=True, space_before=6, space_after=4, line_spacing=1.15)
    add_p(
        doc,
        "回歸驗證是修改後，重新測試原本正常的相關功能，確認沒有受影響。本頁記錄不能取代現場操作。初審由委員就已完成的功能出簡短題目，請本人現場回答或操作。時間、工具與替代方式依事前公告。",
        size=10.2,
        space_after=0,
        line_spacing=1.22,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 25: 參考資料與 GitHub 連結（完整保留官方標題、提示與使用說明）
    # =========================================================================
    add_page_header_block(
        doc,
        "參考資料與 GitHub 連結",
        "Reference ｜僅供查閱來源，不另計分",
        compact=True,
    )

    add_p(doc, "小組專案", size=12.0, bold=True, space_before=2, space_after=1.5, line_spacing=1.1)
    add_p(
        doc,
        "請列出小組的 GitHub 專案儲存庫連結、受評版本編號或 commit，以及對應的版本連結。填寫專案儲存庫即可，不必另外建立共用帳號。",
        size=9.8,
        space_after=2.0,
        line_spacing=1.12,
    )
    add_answer(
        doc,
        f"儲存庫連結：{REPO_URL}\n受評版本編號／Commit：{CODE_COMMIT}\n對應版本連結：{TAG_URL}",
        size=9.8,
        space_after=4.0,
        line_spacing=1.12,
        prefix="",
    )

    add_p(doc, "各組員帳號", size=12.0, bold=True, space_before=2, space_after=1.5, line_spacing=1.1)
    add_p(
        doc,
        "依個人頁的組員順序，列出全體組員的姓名、學號、GitHub 帳號與個人頁面連結。",
        size=9.8,
        space_after=2.5,
        line_spacing=1.12,
    )
    add_clean_table(
        doc,
        ["組員順序", "姓名", "學號", "GitHub 帳號", "個人頁面連結"],
        [
            ["組員 1", MEMBER1_NAME, MEMBER1_ID, MEMBER1_GH, MEMBER1_GH_URL],
            ["組員 2", MEMBER2_NAME, MEMBER2_ID, MEMBER2_GH, MEMBER2_GH_URL],
        ],
        [2.0, 2.4, 2.5, 3.3, 6.8],
        font_size=9.5,
        pad_v=26,
        row_lines=True,
    )

    add_p(doc, "參考資料", size=12.0, bold=True, space_before=5, space_after=1.5, line_spacing=1.1)
    add_p(
        doc,
        "請列出本文實際引用的文獻、技術文件及其他來源，註明作者或機構、資料名稱、年份及連結；網頁可補充查閱日期。本文引用處應能對應到本頁的來源。",
        size=9.8,
        space_after=2.5,
        line_spacing=1.12,
    )
    refs = [
        "1. Espressif Systems (2025). ESP32-S3-DevKitC-1 v1.1 User Guide. https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide.html（查閱：2026-12-14）",
        "2. FastAPI Documentation (2025). FastAPI Security & WebSockets Guide. https://fastapi.tiangolo.com/（查閱：2026-12-14）",
        "3. SQLite Consortium (2025). SQLite Foreign Key Support. https://www.sqlite.org/foreignkeys.html（查閱：2026-12-14）",
        "4. pytest Development Team (2025). pytest Documentation (v8.3). https://docs.pytest.org/（查閱：2026-12-14）",
        "5. Adafruit Industries (2025). Adafruit SSD1306 & DHT Arduino Libraries. https://github.com/adafruit/Adafruit_SSD1306（查閱：2026-12-14）",
        "6. Markus Sattler (2025). arduinoWebSockets Library (v2.7). https://github.com/Links2004/arduinoWebSockets（查閱：2026-12-14）",
        "7. Cloudflare (2025). Cloudflare Quick Tunnels (cloudflared). https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/（查閱：2026-12-14）",
        "8. Medisafe (2025). Medisafe Medication Management App Overview（G1 競品比較）. https://www.medisafe.com/（查閱：2026-12-14）",
    ]
    for ref in refs:
        add_p(doc, ref, size=9.2, space_after=1.8, line_spacing=1.08, left_indent_cm=0.4)

    add_p(doc, "使用說明", size=12.0, bold=True, space_before=4, space_after=1.5, line_spacing=1.1)
    add_p(
        doc,
        "本頁只列來源與連結，不增加評分內容。可引用需求、測試、審查紀錄或版本連結，不必逐筆解釋 commit，也不能以外部連結補交超出篇幅的說明。",
        size=9.7,
        space_after=2.5,
        line_spacing=1.12,
    )
    add_p(
        doc,
        "儲存庫不必公開；若為私人儲存庫，請事先安排委員的審閱權限，不提供登入密碼或金鑰。",
        size=9.7,
        space_after=0,
        line_spacing=1.12,
    )

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOCX)
    print(f"Successfully generated official-PDF-faithful 25-page DOCX: {OUT_DOCX}")
    return OUT_DOCX


if __name__ == "__main__":
    build_docx()
