"""Generate the complete 25-page 115 MIS Practical Capstone Preliminary Review Word document (.docx).

Strictly adheres to the official rubric formatting:
- Chinese font: 標楷體 (DFKai-SB), English/Number font: Times New Roman
- 2-person team pagination: Pages 1-2 (Cover/TOC), Pages 3-16 (Fixed G1-G7),
  Pages 17-24 (Individual P1-P4 for Member 1 & Member 2), Page 25 (References & GitHub)
- Embeds high-resolution diagrams on Pages 8, 9, 10, and 11.
"""
from __future__ import annotations

import os
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DIAG_DIR = ROOT / "docs" / "diagrams"
OUT_DOCX = ROOT / "docs" / "115年資訊管理實務專題初審文件_藥安心MediGuard.docx"

# Configurable metadata (can be updated via environment variables after GitHub repo is created)
MEMBER1_NAME = os.getenv("DOC_M1_NAME", "陳博宇")
MEMBER1_ID = os.getenv("DOC_M1_ID", "11446063")
MEMBER1_GH = os.getenv("DOC_M1_GH", "[待填入陳博宇 GitHub 帳號]")
MEMBER1_GH_URL = os.getenv("DOC_M1_GH_URL", "[待填入 https://github.com/你的帳號]")

MEMBER2_NAME = os.getenv("DOC_M2_NAME", "[待填組員2姓名]")
MEMBER2_ID = os.getenv("DOC_M2_ID", "[待填學號]")
MEMBER2_GH = os.getenv("DOC_M2_GH", "[待填組員2 GitHub 帳號]")
MEMBER2_GH_URL = os.getenv("DOC_M2_GH_URL", "[待填組員2個人頁面連結]")

REPO_URL = os.getenv("DOC_REPO_URL", "[待填入小組 GitHub 專案連結]")
COMMIT_HASH = os.getenv("DOC_COMMIT_HASH", "[待填入受評版本 tag v1.0-prelim 與 commit hash]")


def set_run_font(run, size_pt: float = 11.0, bold: bool = False, color: RGBColor | None = None) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.bold = bold
    if color:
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
    space_before: float = 0,
    space_after: float = 3.5,
    line_spacing: float = 1.15,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    color: RGBColor | None = None,
):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        set_run_font(r, size_pt=size, bold=bold, color=color)
    return p


def add_bullet(doc: Document, lead: str, body: str, size: float = 10.2, space_after: float = 3.0):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.55)
    p.paragraph_format.first_line_indent = Cm(-0.35)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.14
    r0 = p.add_run("• ")
    set_run_font(r0, size_pt=size, bold=True)
    if lead:
        r1 = p.add_run(lead)
        set_run_font(r1, size_pt=size, bold=True)
    r2 = p.add_run(body)
    set_run_font(r2, size_pt=size, bold=False)
    return p


def add_page_header_block(doc: Document, title: str, subtitle: str, core_q: str | None = None):
    p1 = add_p(doc, title, size=15.5, bold=True, space_before=0, space_after=2, line_spacing=1.1, color=RGBColor(0x0F, 0x17, 0x2A))
    p2 = add_p(doc, subtitle, size=10.5, bold=False, space_before=0, space_after=4, line_spacing=1.1, color=RGBColor(0x33, 0x41, 0x55))
    # Bottom border rule under subtitle
    pPr = p2._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="3" w:color="94A3B8"/></w:pBdr>')
    pPr.append(pBdr)
    if core_q:
        p3 = add_p(doc, "", size=10.2, space_before=3, space_after=4, line_spacing=1.12)
        r_a = p3.add_run("核心提問：")
        set_run_font(r_a, size_pt=10.2, bold=True, color=RGBColor(0x0F, 0x76, 0x6E))
        r_b = p3.add_run(core_q)
        set_run_font(r_b, size_pt=10.2, bold=True, color=RGBColor(0x1E, 0x29, 0x3B))


def add_section_heading(doc: Document, text: str, space_before: float = 5, space_after: float = 2.5):
    return add_p(doc, text, size=11.5, bold=True, space_before=space_before, space_after=space_after, line_spacing=1.12, color=RGBColor(0x0F, 0x17, 0x2A))


def set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_table_borders(table, color: str = "CBD5E1"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    font_size: float = 9.5,
):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)

    # Header row
    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        cell.width = Cm(col_widths_cm[idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, "E2E8F0")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.08
        r = p.add_run(text)
        set_run_font(r, size_pt=font_size, bold=True)

    for r_idx, row_vals in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(val)
            set_run_font(r, size_pt=font_size, bold=(c_idx == 0))
    return table


def add_page_number_field(paragraph):
    r1 = paragraph.add_run("第 ")
    set_run_font(r1, size_pt=9.5)
    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    r_num = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "標楷體")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "19")
    rPr.append(rFonts)
    rPr.append(sz)
    r_num.append(rPr)
    fldSimple.append(r_num)
    paragraph._p.append(fldSimple)
    r2 = paragraph.add_run(" 頁")
    set_run_font(r2, size_pt=9.5)


def setup_document() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.75)
    section.bottom_margin = Cm(1.75)
    section.left_margin = Cm(1.9)
    section.right_margin = Cm(1.9)
    section.header_distance = Cm(0.85)
    section.footer_distance = Cm(0.85)

    # Normal style defaults
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    rPr = normal.element.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "標楷體")
    rPr.append(rFonts)

    # Header matching official PDF
    header = section.header
    hp = header.paragraphs[0]
    hp.paragraph_format.space_after = Pt(2)
    r_left = hp.add_run("115 年資訊管理實務專題\t\t初審文件")
    set_run_font(r_left, size_pt=9.5, color=RGBColor(0x47, 0x55, 0x69))
    # Right tab stop at full printable width (17.2 cm)
    tabs = parse_xml(f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:pos="9750"/></w:tabs>')
    hp._p.get_or_add_pPr().append(tabs)
    hp._p.get_or_add_pPr().append(
        parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="2" w:color="94A3B8"/></w:pBdr>')
    )

    # Footer matching official PDF
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number_field(fp)
    return doc


def build_docx() -> Path:
    doc = setup_document()

    # =========================================================================
    # PAGE 1: 初審文件首頁與專題基本資訊
    # =========================================================================
    add_p(doc, "115 年資訊管理實務專題初審文件", size=20, bold=True, space_before=6, space_after=4)
    add_p(doc, "對應評分標準｜藥安心 MediGuard：ESP32-S3 智慧藥盒與服藥照護管理系統", size=12, bold=True, space_after=10, color=RGBColor(0x0F, 0x76, 0x6E))

    add_section_heading(doc, "專題基本資訊（2 人小組）", space_before=4, space_after=4)
    add_styled_table(
        doc,
        ["項目", "內容說明"],
        [
            ["專題名稱", "藥安心 MediGuard：ESP32-S3 智慧藥盒與服藥照護管理系統"],
            ["組員 1（硬體與韌體）", f"姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}　GitHub：{MEMBER1_GH}"],
            ["組員 2（後端與網頁）", f"姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}　GitHub：{MEMBER2_GH}"],
            ["核心硬體平台", "ESP32-S3-DevKitC-1 N16R8、0.91吋 OLED、DHT11、KY-018 光敏、SG90 舵機、LM2596S 穩壓、KY-012 蜂鳴器、KY-016 純三色 RGB、四腳按鈕 ×3"],
            ["軟體與通訊架構", "Python FastAPI + SQLite 3 (6 表) + 雙向全雙工 WebSocket + 響應式 Web App + Cloudflare HTTPS/WSS 4G/5G 跨網遠端通道 + Pytest (37 項自動化測試)"],
            ["受評版本資訊", f"儲存庫：{REPO_URL}｜版本：{COMMIT_HASH}"],
        ],
        [4.2, 13.0],
        font_size=10.0,
    )

    add_section_heading(doc, "初審要求與本文件編排說明", space_before=12, space_after=4)
    add_p(doc, "確認誰需要我們開發的 App 與智慧藥盒系統，以及市面上能做同一件事的 App 是否符合這些人的需求。", size=10.5, space_after=5)
    add_bullet(doc, "篇幅與頁碼遵守：", "本文件嚴格遵循每頁指定主題，團體內容固定置於第 3 至 16 頁；個人內容依本組實際 2 人人數調整為第 17 至 24 頁（每人每項各用一頁獨立回答，各項組員順序固定為組員 1 陳博宇、組員 2）；第 25 頁為參考資料與 GitHub 連結，絕不超出規定篇幅，亦不以連結補交。")
    add_bullet(doc, "技術圖配置與字體：", "第 8 頁為系統架構圖、第 9 頁為資料流程圖、第 10 頁為關聯式資料庫 ERD、第 11 頁為外部依賴與存取範圍圖，皆採一頁一張完整圖並於圖下說明重點與省略細節。全文字體依規定採中文標楷體、英文與數字 Times New Roman。")
    add_bullet(doc, "版本一致性：", "本文件所載系統架構、測試數據（37 項 Pytest 通過）、系統日誌摘錄、實機驗證與展示皆對應同一份受評版本程式碼。")

    add_p(doc, "配分以評分標準為準（團體 70 分、個人 30 分，合計 100 分）。", size=9.5, space_before=14, color=RGBColor(0x64, 0x74, 0x8B))
    doc.add_page_break()

    # =========================================================================
    # PAGE 2: 每頁指定內容（已依 2 人小組同步更新頁碼）
    # =========================================================================
    add_p(doc, "每頁指定內容", size=16, bold=True, space_after=2)
    add_p(doc, "初審｜本表已依本組 2 人實際人數同步更新個人項目與參考資料頁碼", size=10.5, space_after=6, color=RGBColor(0x47, 0x55, 0x69))

    add_styled_table(
        doc,
        ["頁碼", "項目", "指定主題（已同步調整為 2 人小組共 25 頁）"],
        [
            ["3", "G1", "目標使用者與市面上可完成同一工作的 App（14 分，第 3–5 頁）"],
            ["4", "G1", "主要任務與本次範圍"],
            ["5", "G1", "怎樣才算完成"],
            ["6", "G2", "測試案例與預期結果（12 分，第 6–7 頁）"],
            ["7", "G2", "測試結果與發現錯誤的例子"],
            ["8", "G3", "系統架構圖（12 分，第 8–12 頁）"],
            ["9", "G3", "資料流程圖"],
            ["10", "G3", "ERD 或等效資料關係圖"],
            ["11", "G3", "外部依賴與存取範圍"],
            ["12", "G3", "設計選擇與實際結果"],
            ["13", "G4", "受評版本與重建結果（6 分）"],
            ["14", "G5", "資料保護與實際查核（12 分）"],
            ["15", "G6", "系統紀錄與錯誤原因（4 分）"],
            ["16", "G7", "整套流程與失敗情況驗證（10 分）"],
            ["17–18", "P1", f"系統理解與設計理由（個人 12 分）；組員 1 {MEMBER1_NAME}（17）、組員 2 {MEMBER2_NAME}（18）"],
            ["19–20", "P2", f"個人成果與責任（個人 6 分）；組員 1 {MEMBER1_NAME}（19）、組員 2 {MEMBER2_NAME}（20）"],
            ["21–22", "P3", f"程式審查與驗證（個人 8 分）；組員 1 {MEMBER1_NAME}（21）、組員 2 {MEMBER2_NAME}（22）"],
            ["23–24", "P4", f"問題處理與回歸驗證（個人 4 分）；組員 1 {MEMBER1_NAME}（23）、組員 2 {MEMBER2_NAME}（24）"],
            ["25", "來源", "參考資料與 GitHub 連結；小組儲存庫、受評版本、兩位組員帳號及引用來源"],
        ],
        [1.8, 1.5, 13.9],
        font_size=9.2,
    )

    add_section_heading(doc, "技術圖配置與初審配分", space_before=8, space_after=3)
    add_p(doc, "技術圖配置：第 8 頁系統架構圖、第 9 頁資料流程圖、第 10 頁關聯式資料庫 ERD、第 11 頁外部依賴與存取範圍圖。", size=10.0, space_after=3)
    add_p(doc, "初審配分：G1–G8 ＝ 14 / 12 / 12 / 6 / 12 / 4 / 10 / 0（團體 70 分）；P1–P4 ＝ 12 / 6 / 8 / 4（個人 30 分），合計 100 分。", size=10.0)
    doc.add_page_break()

    # =========================================================================
    # PAGE 3: G1 目標使用者與市面上可完成同一工作的 App
    # =========================================================================
    add_page_header_block(doc, "G1 使用者、問題與完成條件", "目標使用者與市面上可完成同一工作的 App｜初審本項 14 分", "要幫誰解決什麼問題？怎樣才算完成？")

    add_section_heading(doc, "一、目標使用者與核心需求")
    add_bullet(doc, "主要使用者（服藥本人與主要照護者）：", "需要規律服用安眠藥或慢性病藥物的家庭成員（如睡前服藥者、長輩），以及關心其用藥安全、需要協助管理服藥排程的家人（主要照護者 Caregiver）。")
    add_bullet(doc, "次要使用者（家屬檢視者 Viewer）：", "同住或外地其他家屬，僅需遠端確認當晚／當日是否已安全服藥與藥品保存環境是否正常，但不可隨意更改排程或誤觸解鎖。")
    add_bullet(doc, "他們想用系統完成的事：", "在正確時間領取藥物、透過實體防誤服鎖扣杜絕短時間重複服藥風險、即時確認盒蓋確實有打開並服藥，以及遠端監測藥品是否因高溫潮濕變質。")

    add_section_heading(doc, "二、真實需求訪談與觀察實例")
    add_p(doc, f"組員 1（{MEMBER1_NAME}）實際訪談與觀察家中母親的日常用藥情況，發現母親在睡前服用安眠藥時，最常遇到的困擾是「剛剛到底有沒有吃過安眠藥，轉頭就忘記了」。由於安眠藥服用後容易產生睡意或記憶模糊，加上睡前臥室光線偏暗，若不確定是否已服藥而重複多吃一顆，極易引發過度鎮靜、頭暈跌倒等高風險醫療意外；若擔心吃重複而跳過不吃，則會導致失眠問題無法改善。此外，家人不在身邊時也無法得知當晚是否已安全服藥，且台灣氣候潮濕，一般塑膠藥盒無法提醒藥品受潮風險。", size=10.2, space_after=5)

    add_section_heading(doc, "三、市面上可完成同一工作的 App 與產品比較")
    add_styled_table(
        doc,
        ["市面產品／App", "已滿足的使用者需求", "尚未滿足的需求（具體操作／產品說明例子）"],
        [
            [
                "Medisafe\n（手機服藥提醒 App）",
                "可設定每日多筆服藥排程、定時推播通知，並透過 Medfriend 功能通知家人漏服狀態。",
                "1. 僅靠使用者在手機畫面手動點「Take（已服用）」，母親睡前未帶手機或半夢半醒間誤按確認即失真。\n2. 缺乏實體鎖扣機制，無法在已服藥後物理阻擋短時間內再次打開藥盒重複誤服安眠藥。\n3. 無法偵測藥盒是否真的被打開，也沒有盒內溫溼度防潮監控。"
            ],
            [
                "市售智慧藥盒\n（如 Hero / LiveFine）",
                "具備實體藥盒分格、定時鬧鈴聲光提醒，部分高階款支援手機 App 檢視紀錄。",
                "1. 售價高昂（約 NT$2,500–6,000，部分採月費訂閱制），一般家庭導入門檻高。\n2. 多數封閉系統缺乏藥品保存溫溼度（DHT11）即時告警，亦未提供「主要照護者 vs 唯讀家屬檢視者」之細緻後端權限分級與開源客製彈性。"
            ],
        ],
        [3.5, 5.2, 8.5],
        font_size=9.5,
    )
    add_p(doc, "綜上，現有純手機 App（如 Medisafe）無法防止安眠藥重複取藥且缺乏實體開盒驗證；市售智慧藥盒則成本過高且缺少環境監控與細緻角色權限。因此本組開發低成本 ESP32-S3 實體防誤服智慧藥盒結合即時 Web App，精準補齊上述缺口。", size=10.0, space_before=5)
    doc.add_page_break()

    # =========================================================================
    # PAGE 4: G1 主要任務與本次範圍
    # =========================================================================
    add_page_header_block(doc, "G1 使用者、問題與完成條件", "主要任務與本次範圍｜初審本項 14 分", "要幫誰解決什麼問題？怎樣才算完成？")

    add_section_heading(doc, "一、主要任務完整操作順序（設定睡前安眠藥排程 → 到點解鎖雙重確認 → 重鎖防誤服）")
    add_bullet(doc, "步驟 1（照護者登入與排程）：", "主要照護者以手機（4G/5G 或 Wi-Fi）開啟 MediGuard Web App 登入，輸入藥品名稱（如睡前安眠藥）、劑量，使用「時／分滑桿」或快速偏移鈕設定服藥時間與允許視窗，點擊「新增排程」。")
    add_bullet(doc, "步驟 2（零延遲同步至藥盒）：", "後端通過權限與格式驗證並寫入 SQLite 後，透過雙向 WebSocket 立即將最新排程推送至 ESP32-S3 智慧藥盒本機快取。")
    add_bullet(doc, "步驟 3（到點自動解鎖提醒）：", "抵達排程服藥視窗時，ESP32-S3 自動驅動 SG90 舵機轉至 105° 解鎖、KY-016 RGB 亮純藍燈、KY-012 蜂鳴器響提醒音、OLED 顯示「TAKE MED!」。")
    add_bullet(doc, "步驟 4（開盒與按鍵雙重確認並重鎖）：", "母親打開盒蓋取藥（盒內 KY-018 光敏電阻偵測進光量超過門檻確認開蓋），取藥後按下實體確認鍵（GPIO 15），SG90 立即轉回 15° 重新上鎖（當日該排程不再解鎖，徹底杜絕忘記已吃而重複誤服），並將含唯一 event_uuid 的服藥紀錄即時推回後端。")
    add_bullet(doc, "步驟 5（家屬即時查核與遠端輔助）：", "照護者與唯讀家屬在手機上無須按重新整理，即可即時看到「已上鎖」、服藥雙重確認紀錄、服藥遵從率與盒內溫溼度；遇特殊情況照護者可透過 4G/5G 遠端解鎖或上鎖 SG90。")

    add_section_heading(doc, "二、本次初審已完成功能與優先開發理由")
    add_styled_table(
        doc,
        ["已完成模組", "具體功能範圍", "優先開發理由"],
        [
            ["排程與防誤服核心", "排程 CRUD、滑動時間選擇、到點自動解鎖、服藥確認即刻重鎖、防重複誤服判斷", "直接解決受訪母親「忘記安眠藥有無吃過、怕重複誤服」之最核心痛點。"],
            ["雙重驗證與環境監控", "KY-018 開盒光敏平滑濾波＋確認鍵雙重驗證、DHT11 溫溼度三級告警、純三色 RGB 與 OLED 顯示", "避免純手動按鍵誤判，並防範台灣高溫潮濕導致藥品受潮變質。"],
            ["雙向即時與跨網控制", "ESP32-S3 ◀▶ FastAPI ◀▶ 手機雙向 WebSocket、輕量 telemetry_tick＋seq 防跳針、Cloudflare 4G/5G 通道", "讓照護者即使外出使用不同網路，也能毫秒級確認服藥與控制藥盒。"],
            ["資安、日誌與離線容錯", "Caregiver/Viewer 後端 RBAC、SHA-256 裝置驗證、JSON 遮罩日誌、20 筆離線佇列與 UUID 冪等、37 項 Pytest", "滿足資管專題資訊安全（G5）、可追蹤性（G6）與斷線可靠性（G7）要求。"],
        ],
        [3.6, 7.6, 6.0],
        font_size=9.2,
    )

    add_section_heading(doc, "三、目前使用限制與使用者配合事項", space_before=6)
    add_bullet(doc, "硬體機構與電源限制：", "目前為單一主藥艙鎖扣原型，尚未擴充 7 日獨立多格馬達；SG90 舵機需使用電量充足之 4 顆 AA 電池或 9V–12V 經 LM2596S 穩定供電 5.0V，避免壓降。")
    add_bullet(doc, "網路與校時限制：", "ESP32-S3 僅支援 2.4GHz Wi-Fi（若用 iPhone 熱點須開啟「最大化相容性」）；本次未加裝 DS3231 RTC 模組，故開機需連網取得 NTP 時間，斷網後則以離線佇列暫存事件待復網補傳。")
    add_bullet(doc, "使用者配合事項：", "服藥者取藥後需蓋上盒蓋並按下實體確認鍵（鍵 1），確保光敏與按鍵雙重確認並觸發立即重鎖。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 5: G1 怎樣才算完成
    # =========================================================================
    add_page_header_block(doc, "G1 使用者、問題與完成條件", "怎樣才算完成｜初審本項 14 分", "要幫誰解決什麼問題？怎樣才算完成？")

    add_section_heading(doc, "一、主要任務之明確完成條件（驗收標準）")
    add_bullet(doc, "條件 1（即時排程同步）：", "照護者在網頁新增或修改排程後，1 秒內透過 WebSocket 同步至 ESP32-S3，且不產生重複或格式錯誤之髒資料。")
    add_bullet(doc, "條件 2（防重複誤服鎖定）：", "抵達服藥時間視窗自動解鎖 SG90（105°）並亮純藍燈；開盒並按確認鍵後 1 秒內轉回上鎖（15°），資料庫僅新增 1 筆含 lid_opened_confirmed=1 與 button_confirmed=1 的紀錄，且當日同排程不可再次自動開鎖。")
    add_bullet(doc, "條件 3（異常環境告警與跨網可控）：", "盒內溫度或濕度超出設定門檻時，實體 RGB 轉純紅燈、網頁無須刷新即顯示警示橫幅；照護者於 4G/5G 不同網路亦能單點即時完成遠端解鎖與上鎖。")

    add_section_heading(doc, "二、與市面 App（Medisafe）相同情境之比較規劃")
    add_p(doc, "為在相同使用者、工作與資料條件下客觀比較本系統與 Medisafe，我們設計以下對照測試情境：由同一位家屬（模擬睡前服用安眠藥，設定 22:00 單筆排程、允許視窗 30 分鐘）連續進行 3 個情境測試：(1) 正常領藥後 5 分鐘刻意忘記自己吃過、再次嘗試取藥；(2) 刻意將手機放客廳不帶進臥室；(3) 將藥盒置於高濕度（>80%）環境。比較指標包含「是否能實體阻擋重複取藥」、「未帶手機時是否仍完成提醒與記錄」、「能否即時偵測藥品受潮風險」。限制說明：Medisafe 為純軟體免費版無配套實體鎖盒，故實體阻擋與溫溼度項依產品功能規格對照並實測記錄其操作上限。", size=10.1, space_after=5)

    add_section_heading(doc, "三、資料填錯、內容缺漏或操作中斷之系統回應規則")
    add_styled_table(
        doc,
        ["異常情境", "系統實際回應與保護機制"],
        [
            ["欄位空白／格式錯誤（如 24:00、視窗 200 分鐘）", "後端 validate_schedule_input() 攔截，回傳 HTTP 422 明確中文錯誤，不寫入資料庫，並寫入 audit_logs (error)。"],
            ["重複建立相同時間與藥名排程", "大小寫不敏感比對攔截，回傳 HTTP 409 Conflict 提示「重複排程」，原排程不受影響。"],
            ["感測器壞封包（如 DHT11 NaN、99.9°C、150%）", "韌體端先過濾 NaN；後端 evaluate_environment_alert() 再次攔截回傳 HTTP 422 並記錄 INVALID_SENSOR_DATA。"],
            ["服藥過程 Wi-Fi 斷線或重複點擊送出", "ESP32-S3 改亮紅燈、OLED 顯示 OFFL 與 Q:1 存入本地 20 筆離線佇列；恢復連線後自動補傳並由 event_uuid 冪等去重。"],
        ],
        [5.5, 11.7],
        font_size=9.3,
    )

    add_section_heading(doc, "四、需求確認對象與目前達成狀態", space_before=6)
    add_bullet(doc, "條件確認對象：", "上述完成條件已由兩位組員與家人（受訪母親）共同檢視並確認符合「防止忘記安眠藥有無服用、避免重複吃藥、家屬隨時查核」之實際生活需求。")
    add_bullet(doc, "已達成條件：", "排程滑動設定、到點自動解鎖與防重複重鎖、光敏＋按鍵雙重確認、DHT11 溫溼度分級告警、Caregiver/Viewer 後端 RBAC 權限控管、4G/5G 跨網 WebSocket 零延遲控制、37 項自動化測試全數通過。")
    add_bullet(doc, "尚未達成（規劃於複審補齊）：", "實體 7 日多格分艙外殼結構、加裝 DS3231 RTC 斷網硬體時鐘、第二台電腦組員交叉重建驗證，以及 LINE 官方帳號推播整合。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 6: G2 測試案例與預期結果
    # =========================================================================
    add_page_header_block(doc, "G2 單元測試", "測試案例與預期結果｜初審本項 12 分", "這些測試能發現重要錯誤嗎？")

    add_section_heading(doc, "一、出錯會直接影響使用者的核心計算與判斷")
    add_p(doc, "本組將所有高風險業務邏輯抽離為無外部依賴的純函式模組 backend/services/pillbox_logic.py，以確保下列核心判斷可被高覆蓋率單元測試精準驗證：", size=10.0, space_after=4)
    add_bullet(doc, "防重複誤服視窗判斷（evaluate_dose_window）：", "決定 SG90 鎖扣是否允許開鎖。若「當日已服藥（already_taken_today=True）」或跨午夜（如 23:55 至 00:05）計算錯誤，將直接導致安眠藥重複誤服或無法領藥。")
    add_bullet(doc, "藥品保存溫溼度告警分級（evaluate_environment_alert）：", "依 DHT11 物理規格（0–50°C、20–90%）過濾壞封包並區分 normal / warning / critical，出錯會造成漏報變質風險或半夜誤鳴蜂鳴器。")
    add_bullet(doc, "排程輸入防呆與重複檢查（validate_schedule_input / parse_hhmm_to_minutes）：", "檢核空白、24 小時制格式、視窗上下限（5–180 分鐘）與大小寫不敏感重複排程。")
    add_bullet(doc, "光敏開盒判斷與服藥遵從率（evaluate_lid_open / calculate_adherence_rate）：", "驗證 ESP32-S3 12-bit ADC 邊界（0–4095）與分母為零、已服次數大於總次數等異常數值。")

    add_section_heading(doc, "二、主要單元測試與整合測試案例對照表（共 37 項測試案例）")
    add_styled_table(
        doc,
        ["測試模組與案例群組", "輸入資料（含正常／空白／重複／超範圍／格式錯）", "預期結果", "確認依據"],
        [
            ["時間格式解析\n(8 項測試)", "正常：00:00、08:30、23:59\n異常：空字串、空白、24:00、08:60、8:30、12-30、abcd", "正常回傳 0、510、1439；所有異常格式皆拋出 ValueError 拒絕", "24 小時制排程規格（G1 第 4 頁）"],
            ["排程輸入與重複檢核\n(8 項測試)", "空白藥名／劑量、視窗 0/4/181/-10/True、與既有 08:00 Norvasc 大小寫不同重複輸入", "空白與超範圍拋出 ValueError (HTTP 422)；重複排程回傳 HTTP 409", "防呆回應規則（G1 第 5 頁）"],
            ["DHT11 溫溼度告警與壞封包\n(9 項測試)", "正常 25°C/55%；偏高 31.5°C/60%；嚴重 35°C/82%；壞值 NaN、Inf、-5°C、60°C、10%、99%", "分級回傳 normal / warning / critical；所有 NaN 與超規格值拋出 ValueError", "DHT11 原廠規格與藥品保存標準"],
            ["KY-018 光敏邊界判斷\n(1 項測試)", "ADC 1800（等於門檻）、1799（低於門檻）、-1、4096", "1800→True、1799→False；-1 與 4096 拋出 ValueError", "ESP32-S3 12-bit ADC (0–4095) 規格"],
            ["防重複服藥視窗與遵從率\n(5 項測試)", "視窗內未服、視窗內已服(True)、跨午夜 23:55→00:05、視窗外；總數 0/3/10 與 taken>total", "已服藥即使在視窗內仍回傳 allowed_to_unlock=False；0 次回傳 0.0%、異常拋錯", "受訪母親防安眠藥重複誤服核心需求"],
            ["權限 RBAC、日誌遮罩與 E2E 冪等\n(6 項測試)", "未登入、Viewer 寫入／解鎖、錯誤密碼、無效裝置 Token、重送相同 event_uuid、重複 poll UNLOCK", "Viewer 回 403 且原資料未變、日誌不含密碼明文、重送回 duplicate=True、指令僅消費一次", "初審資安（G5）、日誌（G6）與流程（G7）"],
        ],
        [3.3, 5.5, 4.9, 3.5],
        font_size=8.6,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 7: G2 測試結果與發現錯誤的例子
    # =========================================================================
    add_page_header_block(doc, "G2 單元測試", "測試結果與發現錯誤的例子｜初審本項 12 分", "這些測試能發現重要錯誤嗎？")

    add_section_heading(doc, "一、受評版本實際執行測試結果")
    add_p(doc, "我們針對受評版本於本機虛擬環境（Python 3.12.14、pytest 8.3.4）執行完整測試指令 .venv\\Scripts\\pytest.exe -v（或雙擊一鍵腳本 run_tests.bat），每個測試案例皆由 tests/conftest.py 建立完全隔離的臨時 SQLite 資料庫與日誌檔，實測結果全數通過：", size=10.1, space_after=4)
    add_styled_table(
        doc,
        ["測試檔案", "驗證範疇", "執行案例數", "通過數", "未通過數"],
        [
            ["tests/test_pillbox_logic.py", "G2 時間解析、排程防呆、DHT11、KY-018、防重複服藥視窗與遵從率", "31", "31", "0"],
            ["tests/test_security_rbac.py", "G5/G6 未登入 401、Viewer 403 越權攔截、原資料不變、日誌密碼遮罩", "4", "4", "0"],
            ["tests/test_e2e_workflows.py", "G7 排程→同步→解鎖→壞封包→離線補傳冪等→409 重複排程", "2", "2", "0"],
            ["合計", "完整自動化測試套件（實測耗時 1.42–3.01 秒）", "37", "37", "0"],
        ],
        [4.8, 7.6, 1.8, 1.5, 1.5],
        font_size=9.2,
    )

    add_section_heading(doc, "二、能實際抓到重要錯誤的例子（突變測試與真實修 Bug 實證）", space_before=6)
    add_bullet(doc, "例子 1（刻意改錯的突變測試驗證）：", "在授權測試環境中，刻意讓 backend/services/pillbox_logic.py 的 evaluate_dose_window() 忽略 already_taken_today=True 防重複服藥判斷，重新執行 pytest -q tests/test_pillbox_logic.py -k test_anti_double_dosing。結果該測試立刻失敗（退出碼 1），精準報出：AssertionError: assert True is False (+ where True = DoseWindowResult(allowed_to_unlock=True, status='open_window', minutes_diff=10).allowed_to_unlock)。還原修正後重跑全套 37 項測試即全數通過，且不會把未服藥的正常解鎖判錯。")
    add_bullet(doc, "例子 2（真實開發期抓出的回歸錯誤）：", "在瀏覽器實測 bad_sensor 壞封包時，發現 HTTP 422 例外觸發了 get_db_connection() 的 conn.rollback()，導致剛寫入 audit_logs 的錯誤與登入失敗紀錄一併被回滾遺失。修正後（在拋出 HTTPException 前明確呼叫 conn.commit()），於 test_e2e_workflows.py 與 test_security_rbac.py 補上回歸斷言，鎖定此錯誤絕不再發生。")

    add_section_heading(doc, "三、覆蓋範圍說明與尚未測試的重要情況", space_before=5)
    add_bullet(doc, "已執行與未執行範圍：", "已完整覆蓋核心業務邏輯 pillbox_logic.py、驗證模組 auth.py、日誌遮罩 logging_config.py 與全數 REST API 端點；ESP32-S3 的 C++ 韌體（mediguard_esp32s3.ino）則因依賴實體感測腳位，採實機 COM3 序列埠診斷與 6 連發遠端壓力實測驗證，未納入 Pytest。")
    add_bullet(doc, "尚未測試與改動說明：", "本組未刪除或略過任何測試案例，亦未放寬預期結果。目前尚未測試之極端情境包含：實體 SG90 齒輪長期負載磨損壽命，以及超過 50 台以上藥盒同時高併發寫入 SQLite 的鎖定延遲（已列為後續擴展階段之壓力測試項目）。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 8: G3 系統架構圖
    # =========================================================================
    add_page_header_block(doc, "G3 系統架構與資料流程", "系統架構圖｜初審本項 12 分", "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？")

    p_img1 = doc.add_paragraph()
    p_img1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img1.paragraph_format.space_before = Pt(2)
    p_img1.paragraph_format.space_after = Pt(4)
    p_img1.add_run().add_picture(str(DIAG_DIR / "fig1_system_architecture.png"), width=Cm(16.9))

    add_section_heading(doc, "圖下重點說明：模組分工、連接理由與省略細節", space_before=2, space_after=2)
    add_bullet(doc, "自開發模組 vs 外部依賴：", "自開發部分包含前端 Web App（HTML/CSS/JS）、後端 FastAPI 應用（main.py、auth.py、pillbox_logic.py、database.py、logging_config.py）及 ESP32-S3 韌體（mediguard_esp32s3.ino）；外部服務與套件包含 SQLite 3、FastAPI/Uvicorn/WebSockets/Pytest、Arduino 感測函式庫、NTP 校時伺服器，以及 Cloudflare Quick Tunnel（cloudflared）提供手機 4G/5G 加密跨網通道。")
    add_bullet(doc, "為何如此連接各部分：", "前端與後端、後端與 ESP32-S3 皆採「雙向全雙工 WebSocket（毫秒級即時推播）＋ REST API（標準化 CRUD 與自動化測試）」雙軌連接，確保手機點遠端解鎖／感測器開盒皆達零秒差反應，同時保留 HTTP 端點與離線佇列以確保斷線可靠性。")
    add_bullet(doc, "對照實作所省略之細節：", "本圖聚焦於三層系統通訊與模組責任，省略了麵包板 LM2596S 獨立 5V 降壓與共地電路細節（詳見專案 docs/HARDWARE_WIRING.md 與互動接線圖）、按鈕 50ms 軟體防彈跳邏輯，以及 HTTP Middleware 的 Request ID 追蹤流程。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 9: G3 資料流程圖
    # =========================================================================
    add_page_header_block(doc, "G3 系統架構與資料流程", "資料流程圖｜初審本項 12 分", "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？")

    p_img2 = doc.add_paragraph()
    p_img2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img2.paragraph_format.space_before = Pt(2)
    p_img2.paragraph_format.space_after = Pt(4)
    p_img2.add_run().add_picture(str(DIAG_DIR / "fig2_data_flow.png"), width=Cm(16.9))

    add_section_heading(doc, "圖下重點說明：權限檢查點、資料保存點與失敗處理", space_before=2, space_after=2)
    add_bullet(doc, "權限與資料檢查步驟：", "所有使用者寫入請求皆於步驟 2 先經過 get_current_user() 驗證 HMAC-SHA256 Bearer Token，再經 require_caregiver() 確認角色為 caregiver，最後經 validate_schedule_input() 檢查空白、時間格式、視窗範圍與重複排程；裝置上報則於步驟 6 透過 X-Device-Token（SHA-256 雜湊比對）驗證合法性並檢核 event_uuid 唯一性。")
    add_bullet(doc, "資料保存步驟：", "排程建立成功時於步驟 3 同時寫入 medication_schedules 與 audit_logs；實體開盒並按確認鍵後，於步驟 7 以 SQLite 交易寫入 adherence_logs 並即時重算遵從率，透過含單調序號 seq 的 WebSocket 推送至前端。")
    add_bullet(doc, "任一步失敗時的畫面與已保存資料保護：", "步驟 2 失敗時回傳 403/422/409 中文錯誤提示，原資料完全不變動並於 commit 後留存 audit_logs 稽核紀錄；步驟 6 遇斷網時，ESP32-S3 將事件暫存於本地 20 筆 offlineQueue（OLED 顯示 OFFL / Q:1），復網後補傳並靠 event_uuid 防止重複入庫；步驟 7 資料庫例外時由 get_db_connection() 自動 rollback() 確保不殘留半成品資料。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 10: G3 ERD 實體關係圖
    # =========================================================================
    add_page_header_block(doc, "G3 系統架構與資料流程", "ERD 或等效資料關係圖｜初審本項 12 分", "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？")

    p_img3 = doc.add_paragraph()
    p_img3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img3.paragraph_format.space_before = Pt(2)
    p_img3.paragraph_format.space_after = Pt(4)
    p_img3.add_run().add_picture(str(DIAG_DIR / "fig3_erd.png"), width=Cm(16.9))

    add_section_heading(doc, "圖下重點說明：資料對應關係、防重複／矛盾機制與省略部分", space_before=2, space_after=2)
    add_bullet(doc, "實體對應基數（1:N 關係）：", "一位使用者（users）可建立多筆服藥排程（medication_schedules，1:N）；一台智慧藥盒（devices）可擁有多筆排程（1:N）、多筆服藥開盒紀錄（adherence_logs，1:N）與多筆環境感測讀數（environment_readings，1:N）；一筆排程可對應零至多筆服藥紀錄（1:0..N，手動解鎖或異常開盒時 schedule_id 允許為 NULL）。")
    add_bullet(doc, "避免重複、遺漏與矛盾的資料庫約束：", "(1) 每條連線均強制啟用 PRAGMA foreign_keys = ON，刪除排程時關聯服藥紀錄採 ON DELETE SET NULL 保留歷史不遺失；(2) users.username、devices.device_code 與 adherence_logs.event_uuid 設為 UNIQUE，從資料庫底層杜絕重複帳號與斷線重複補傳；(3) role、event_type、alert_level 均設 CHECK 約束限制合法枚舉值。")
    add_bullet(doc, "省略細節與 audit_logs 設計理由：", "圖中省略四個效能查詢索引（idx_schedules_device 等）。audit_logs 刻意採獨立表不綁定 users 外鍵，以確保「未知帳號登入失敗」或「排程刪除後」仍能完整保存稽核軌跡而不產生參照衝突。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 11: G3 外部依賴與存取範圍
    # =========================================================================
    add_page_header_block(doc, "G3 系統架構與資料流程", "外部依賴與存取範圍｜初審本項 12 分", "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？")

    p_img4 = doc.add_paragraph()
    p_img4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img4.paragraph_format.space_before = Pt(1)
    p_img4.paragraph_format.space_after = Pt(4)
    p_img4.add_run().add_picture(str(DIAG_DIR / "fig4_external_dependencies.png"), width=Cm(16.4))

    add_styled_table(
        doc,
        ["外部依賴項目", "提供功能", "可讀寫資料範圍與檢查點", "故障或版本異動時受影響操作與處理"],
        [
            ["SQLite 3\n(Python 內建)", "儲存 6 張關聯資料表", "僅後端程序讀寫本機 data/mediguard.db；寫入前經 RBAC 與 Pydantic 驗證", "寫入例外自動 rollback()；無須外部 DB 伺服器，降低部署故障點"],
            ["FastAPI / Uvicorn /\nWebSockets / Pytest", "REST API、WS Hub 與測試框架", "依端點權限存取 DB；前端無權直接存取資料庫", "requirements.txt 鎖定精確版本號（如 fastapi==0.115.6），避免升級破壞相容"],
            ["Cloudflare Tunnel\n(cloudflared)", "4G/5G 跨網路 HTTPS/WSS 加密通道", "僅轉發加密流量，不儲存任何帳密或 DB 檔案", "外網中斷時不影響本機與區網功能，可立即降級改連區網 IP (192.168.x.x:8000)"],
            ["NTP (pool.ntp.org)\n與 Arduino 程式庫", "開機校時、驅動 OLED / DHT11 / WS", "NTP 僅單向讀取時間封包（無個資）；程式庫僅讀取實體 GPIO", "OLED 設 100ms I2C 逾時與自動跳過；DHT11 壞值濾除；棄用不相容之 ESP32Servo 改用原生微秒脈波"],
        ],
        [3.2, 3.0, 5.2, 5.8],
        font_size=8.6,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 12: G3 設計選擇與實際結果
    # =========================================================================
    add_page_header_block(doc, "G3 系統架構與資料流程", "設計選擇與實際結果｜初審本項 12 分", "為什麼這樣設計系統架構與資料流程？圖與實作一致嗎？")

    add_section_heading(doc, "一、重要設計選擇與替代方案比較")
    add_styled_table(
        doc,
        ["設計項目", "本組採用做法", "未採用之可行替代方案", "比較測試結果、好處與限制"],
        [
            [
                "後端資料庫與通訊架構",
                "FastAPI + SQLite 3 + 雙向全雙工 WebSocket（保留 REST API）",
                "獨立架設 Mosquitto MQTT Broker + MySQL Server",
                "好處：2 人小組維護與 G4 乾淨環境一鍵重建最簡便（免架 2 套額外伺服器），Pytest 毫秒內建立隔離測試庫，雙向 WS 實測 6 連發開關鎖 0 延遲 100% 命中。\n限制：高併發多台藥盒大量寫入時 SQLite 單寫入鎖效能不如 PostgreSQL。"
            ],
            [
                "SG90 舵機 PWM 驅動方式",
                "ESP32-S3 原生微秒 50Hz 脈波（22 週期 440ms）＋非阻塞旗標派發",
                "第三方 ESP32Servo 程式庫 / 在 WS 回呼內直接轉舵機",
                "實機測試發現 ESP32Servo 3.2.1 在 Core 3.3.12 上會於 attach() 卡死，且在 WS 回呼內阻塞 950ms 會造成心跳斷線；改為非阻塞旗標＋原生微秒脈波後，6 次連續遠端開關鎖 0 斷線、0 抖動。"
            ],
            [
                "即時前端更新策略",
                "200-byte 輕量 telemetry_tick ＋ 單調遞增序號 seq ＋ 8 次光敏平滑濾波",
                "每次感測器變化皆重傳 15KB 整頁 JSON 並重繪表格",
                "實機發現原方案在手機端每秒重繪 3 張表格導致觸控卡頓與時間跳針；升級後僅更新 5 個數字節點，且以 seq 丟棄亂序封包，手機觸控與台灣時間完全順滑不跳針。"
            ],
        ],
        [2.8, 4.1, 3.6, 6.7],
        font_size=8.8,
    )

    add_section_heading(doc, "二、系統最難修改之處與程式複雜度分析", space_before=7)
    add_bullet(doc, "最難修改的模組：", "firmware/mediguard_esp32s3/mediguard_esp32s3.ino（約 780 行）。原因是單一微控制器主迴圈必須同時協調非阻塞 WebSocket 連線、3 顆按鈕防彈跳、DHT11 與 KY-018 採樣、OLED 更新、SG90 脈波與 20 筆離線佇列，且任何長 delay() 都會直接影響網路與按鈕即時性。")
    add_bullet(doc, "結構與複雜度分析結果：", "我們刻意將高風險商業判斷（時間解析、防重複服藥、溫溼度分級、遵從率）全數抽離至後端 backend/services/pillbox_logic.py（共 6 個純函式，單一函式均小於 45 行、分支數 ≤ 6、零外部依賴），使商業規則修改成本極低且可由 31 項單元測試立即回歸驗證；前後端與硬體間則以明確 JSON 欄位契約解耦，降低模組相互依賴。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 13: G4 受評版本與重建結果
    # =========================================================================
    add_page_header_block(doc, "G4 版本重建與交付", "受評版本與重建結果｜初審本項 6 分", "接手系統的人能照交付文件，在新環境安裝、使用受評版本嗎？")

    add_section_heading(doc, "一、受評版本對應與一致性確認")
    add_bullet(doc, "受評程式版本：", f"儲存庫 {REPO_URL}，受評標籤與 Commit：{COMMIT_HASH}。")
    add_bullet(doc, "確認同一版的方式：", "於交付前執行 git status 確認無未提交修改、建立不可變版本標籤 v1.0-prelim，本文件之架構圖、37 項 Pytest 輸出、日誌摘錄與現場展示皆直接檢出該同一標籤執行。")

    add_section_heading(doc, "二、新環境完整重建步驟（不含任何真實密碼或金鑰）")
    add_bullet(doc, "步驟 1（前置環境）：", "安裝 Python 3.11 以上（勾選 Add to PATH）與 Git；若需燒錄實體 ESP32-S3，另安裝 Arduino IDE 2.x（含 esp32 3.x 核心與 Adafruit SSD1306/DHT、ArduinoJson、WebSockets 程式庫）。")
    add_bullet(doc, "步驟 2（建立虛擬環境與套件）：", "下載受評版本後，於專案根目錄執行：python -m venv .venv → .\\.venv\\Scripts\\Activate.ps1 → pip install -r requirements.txt。")
    add_bullet(doc, "步驟 3（建立本機設定檔）：", "複製 .env.example 為 .env（本機測試環境可保留範本之開發用示範帳密；正式部署須自行替換 MEDIGUARD_SECRET_KEY 與裝置金鑰）。燒錄硬體時另將 firmware/mediguard_esp32s3/config.example.h 複製為 config.h 並填入當地 2.4GHz Wi-Fi 與電腦區網 IP。")
    add_bullet(doc, "步驟 4（驗證與一鍵啟動）：", "雙擊 run_tests.bat 確認 37 項測試全數通過；雙擊 start_mediguard.bat 啟動系統並自動開啟 http://127.0.0.1:8000（若需 4G/5G 跨網測試可雙擊 start_remote_4g5g.bat；無實體硬體時可執行 python scripts/simulate_esp32.py --scenario all 驗證完整流程）。")

    add_section_heading(doc, "三、新環境重建實測狀況（誠實紀錄）")
    add_bullet(doc, "已完成之重建實測：", f"已由組員 1（{MEMBER1_NAME}）依 README.md 步驟，於本機從零建立全新 .venv 虛擬環境、安裝全部 7 項套件、自動執行 seed.py 初始化 SQLite 資料庫，並實測通過 37 項 Pytest、Web App 登入操作、ESP32-S3 模擬器與實體 COM3 燒錄連線，上述步驟皆一次成功。")
    add_bullet(doc, "尚未完成與待協助事項：", "目前尚未於第二台獨立電腦由組員 2 進行跨機重建測試，已列為初審正式提交前之必補項目；預期需注意 Windows PowerShell 執行原則（因此已改寫為透過 .bat 呼叫 -ExecutionPolicy Bypass 降低接手門檻）及 Windows 防火牆放行 8000 埠。")

    add_section_heading(doc, "四、交付前小組查核項目與核對責任")
    add_p(doc, "交付前小組逐項查核：(1) .gitignore 確實排除 .env、config.h、data/、logs/、tools/，無任何真實 Wi-Fi 密碼或金鑰進入版控；(2) requirements.txt 鎖定版本完整（含 websockets==14.1）；(3) run_tests.bat 37 項全數通過；(4) README.md 與 USER_MANUAL.md 操作指令與實測一致。凡由 AI 協助產出之程式碼、測試與文件草稿，最後皆由組員 1 實機執行 COM3 驗證、瀏覽器實測與人工逐項核對結果後才採納。", size=10.0)
    doc.add_page_break()

    # =========================================================================
    # PAGE 14: G5 資料保護與實際查核
    # =========================================================================
    add_page_header_block(doc, "G5 資訊安全與隱私", "資料保護與實際查核｜初審本項 12 分", "系統如何防止資料被不當查看、修改或外洩？")

    add_section_heading(doc, "一、角色權限規定與後端強制驗證（非僅隱藏前端按鈕）")
    add_styled_table(
        doc,
        ["測試角色／身分", "允許查看資料與操作", "應被後端拒絕之操作", "實測結果（自動化＋瀏覽器）"],
        [
            ["主要照護者\n(caregiver_demo)", "查看儀表板、歷程與稽核日誌；新增／暫停／刪除排程、改環境門檻、遠端開關鎖 SG90", "無（限合法輸入格式與非重複排程）", "全部正常完成（200/201）；異常輸入遭 422/409 擋下"],
            ["家屬檢視者\n(viewer_demo)", "唯讀查看儀表板、排程清單、服藥紀錄、溫溼度與稽核日誌", "新增／刪除排程、修改門檻、遠端解鎖／上鎖 SG90", "直接呼叫寫入與解鎖 API 均遭 require_caregiver() 回傳 HTTP 403 拒絕"],
            ["未登入／無效憑證", "僅 /api/health 與登入頁", "所有 /api/* 與 /ws/dashboard 端點", "REST 回 401；WS 以 1008 Policy Violation 立刻關閉連線"],
            ["ESP32-S3 裝置\n(MEDIBOX-001)", "僅能以 X-Device-Token 存取 /api/device/* 與 /ws/device/MEDIBOX-001", "不可存取使用者帳號表或管理端點；錯誤 Token 拒絕", "無 Token 或錯 Token 回 401／WS 1008，並記錄 denied"],
        ],
        [2.9, 5.0, 4.6, 4.7],
        font_size=8.6,
    )

    add_section_heading(doc, "二、越權或異常操作被拒絕後之資料完整性實測", space_before=5)
    add_p(doc, "於授權測試環境透過 tests/test_security_rbac.py 及網頁內建「直接呼叫後端解鎖 API 測試」按鈕，以 viewer_demo 繞過前端停用狀態直接發送 POST /api/schedules、PUT /api/devices/MEDIBOX-001/thresholds 與 POST /api/devices/MEDIBOX-001/remote-unlock：實測全數回傳 HTTP 403 且寫入 audit_logs (status='denied')；比對前後資料庫確認排程總數、temp_max 與 pending_command 均毫無改動，且後續以 caregiver_demo 執行新增排程仍正常回傳 HTTP 201。", size=9.9, space_after=4)

    add_section_heading(doc, "三、防密碼、金鑰與個資外洩查核")
    add_bullet(doc, "憑證與 GitHub 查核：", "使用者密碼採 120,000 次迭代之加鹽 PBKDF2-SHA256 雜湊、裝置金鑰採 SHA-256 雜湊存入 SQLite，資料庫無任何明文憑證；.gitignore 排除 .env、config.h、*.db、*.log，且交付前執行關鍵字掃描確認未將真實 Wi-Fi 密碼或金鑰提交至 GitHub。")
    add_bullet(doc, "日誌遮罩查核：", "backend/logging_config.py 內建 redact_sensitive_text() 正則遮罩器，並由 test_logs_never_leak_passwords_or_tokens 實測錯誤密碼與 Bearer Token 絕不落盤於 logs/mediguard.log 與 audit_logs。")
    add_bullet(doc, "個人資料最小化確認：", "本系統不收集身分證字號、病歷號、電話、住址或真實醫療處方影像，僅保存去識別化帳號代稱與使用者自填之藥品提醒名稱，已檢視資料庫 Schema 確認無多餘個資欄位。")

    add_section_heading(doc, "四、開放使用前最需保護之操作與殘餘風險核對")
    add_p(doc, "最需保護之操作為「遠端解鎖 SG90」與「排程修改」（直接牽涉安眠藥防誤服安全）。考量輸入驗證（Pydantic＋參數化 SQL 防 SQL Injection）、套件鎖版（requirements.txt）與部署風險（Cloudflare Tunnel 提供 HTTPS/WSS 加密），目前實測已確認 RBAC、參數驗證與日誌遮罩有效；仍待查與後續補強項目為：正式開放前須更換預設示範帳密與隨機 32-byte SECRET_KEY，並加入登入失敗次數速率限制（Rate Limiting）。所有 AI 協助建議皆由組員以自動化測試與瀏覽器實測逐條核對後確認。", size=9.8)
    doc.add_page_break()

    # =========================================================================
    # PAGE 15: G6 系統紀錄與錯誤原因
    # =========================================================================
    add_page_header_block(doc, "G6 系統紀錄與錯誤處理", "系統紀錄與錯誤原因｜初審本項 4 分", "系統紀錄能幫你查明錯誤原因嗎？")

    add_section_heading(doc, "一、實際重現之系統錯誤情境")
    add_p(doc, "在授權測試環境中，我們使用硬體模擬腳本 python scripts/simulate_esp32.py --scenario bad_sensor（模擬實機 DHT11 訊號線鬆脫或感測晶片受電磁干擾回傳異常極端值），對 MEDIBOX-001 上報 temperature=99.9°C、humidity=150.0% 之錯誤遙測封包。系統立刻攔截該筆資料並回傳 HTTP 422 Unprocessable Entity，阻止異常讀數污染歷史資料庫與誤觸高溫警報。", size=10.1, space_after=5)

    add_section_heading(doc, "二、本次操作實際產生之系統紀錄（摘錄自 logs/mediguard.log）")
    p_log = add_p(
        doc,
        '{"timestamp": "2026-12-01T08:33:23.339440+00:00", "level": "ERROR", "logger": "mediguard",\n'
        ' "message": "Invalid telemetry packet from device=MEDIBOX-001: 溫度讀數 99.9°C 超出 DHT11 合理範圍 (0.0~50.0°C)",\n'
        ' "actor": "MEDIBOX-001", "action": "telemetry_ingest", "error_code": "INVALID_SENSOR_DATA"}\n'
        '{"timestamp": "2026-12-01T08:33:23.340444+00:00", "level": "WARNING", "logger": "mediguard",\n'
        ' "message": "HTTP POST /api/device/telemetry -> 422", "request_id": "54e3f706", "status": "422"}',
        size=8.8,
        space_before=2,
        space_after=5,
        line_spacing=1.1,
    )
    pPr = p_log._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>'))
    pPr.append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:left w:val="single" w:sz="12" w:space="6" w:color="0F766E"/></w:pBdr>'))

    add_p(doc, "小組查因方式：透過 error_code=INVALID_SENSOR_DATA、actor=MEDIBOX-001 與精確數值（99.9°C），立刻判定非後端崩潰或權限失敗，而是裝置端 DHT11 輸入數值超出硬體合理邊界，同時比對網頁 G6 稽核分頁亦可見對應之 telemetry_ingest error 紀錄。", size=10.0, space_after=4)

    add_section_heading(doc, "三、其他可能原因查證與重試正常驗證")
    add_bullet(doc, "其他可能原因與排除：", "除感測器訊號線接觸不良外，也可能是 DHT11 供電不足（誤接雜訊源）或韌體端未過濾 NaN。我們先核對 ESP32-S3 COM3 序列埠原始讀值並檢查 GPIO 5 接線與 3.3V 供電，確認實體環境讀值為正常 28.1°C / 77%。")
    add_bullet(doc, "重新執行之系統紀錄結果：", "以正常數值（25.4°C / 52.0%）重送 /api/device/telemetry 後，後端回傳 HTTP 201 Created、alert_level=normal，且 logs/mediguard.log 不再出現 ERROR 或 422 警告，證明問題已排除。")

    add_section_heading(doc, "四、日誌範圍取捨與隱私確認")
    add_bullet(doc, "未保存所有操作之影響：", "本系統刻意不將高頻唯讀查詢（如 WebSocket 毫秒級 telemetry_tick 與儀表板瀏覽）逐筆寫入實體 Log 檔，以避免磁碟膨脹；此取捨意味無法從檔案反推「某位檢視者某秒鐘看過幾次畫面」，但所有登入、權限拒絕、資料異動與系統錯誤皆完整留存，不影響故障與資安查因。")
    add_bullet(doc, "不誤存敏感資料之確認：", "JsonRedactingFormatter 於格式化階段自動對 Authorization Bearer Token、password 與 X-Device-Token 進行 [REDACTED] 遮罩，並以自動化測試驗證 logs/mediguard.log 與 audit_logs 皆不含任何密碼明文或個資。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 16: G7 整套流程與失敗情況驗證
    # =========================================================================
    add_page_header_block(doc, "G7 整套流程驗證", "整套流程與失敗情況驗證｜初審本項 10 分", "你們怎麼驗證使用者能完成一項主要工作的所有步驟？")

    add_section_heading(doc, "一、主要工作端到端流程測試步驟與實測結果（對照第 4–5 頁）")
    add_styled_table(
        doc,
        ["步驟", "測試操作內容（受評版本實測）", "實際結果與是否符合第 5 頁完成條件"],
        [
            ["1. 排程建立", "照護者於手機 4G/5G 開啟加密網址登入，使用滑動時間選擇器新增一筆排程", "HTTP 201 建立成功，ESP32-S3 於 1 秒內收到 WebSocket [WS-SYNC] 更新（符合條件 1）。"],
            ["2. 遠端／排程開鎖", "點擊「遠端解鎖 SG90」與「遠端上鎖 SG90」，並於排程到點觸發自動解鎖", "SG90 瞬間轉至 105° 開鎖、RGB 亮純藍燈、手機即時顯示「已解鎖」（符合條件 2、3）。"],
            ["3. 雙重確認與重鎖", "照亮 KY-018 模擬開盒（Lid=OPEN）並按鍵 1（確認服藥）", "SG90 立即轉回 15° 重鎖防重複誤服，網頁即時紀錄「已確認開蓋＋已按確認鍵」（符合條件 2）。"],
            ["4. 環境超標告警", "對 DHT11 呵氣使濕度超過門檻（>80%）", "實體 RGB 轉純紅燈、手機無須重整即跳出警示橫幅（符合條件 3）。"],
        ],
        [2.7, 7.2, 7.3],
        font_size=8.9,
    )

    add_section_heading(doc, "二、失敗情況、斷線、重複送出與高頻操作驗證", space_before=6)
    add_bullet(doc, "重複送出與冪等保護（模擬＋自動化）：", "於 test_e2e_workflows.py 與 simulate_esp32.py 對同一 event_uuid 連續發送兩次 POST /api/device/events，第一次回傳 duplicate=False 入庫，第二次回傳 duplicate=True 並沿用原紀錄 ID，資料庫僅保留 1 筆，遵從率維持精準 100%。")
    add_bullet(doc, "連續併發／高頻遠端控制實測（實體 ESP32-S3）：", "透過本機腳本每隔 0.9 秒對實體藥盒連續發送 6 次「遠端解鎖 ↔ 遠端上鎖」壓力測試，6 次皆回傳 pushed_live=True，COM3 紀錄完整執行 6 次 SG90 動作且 0 次斷線、0 次指令遺失；REST 輪詢同步亦由測試驗證一次性指令領取即清除。")
    add_bullet(doc, "網路斷線與離線補傳驗證：", "斷開 Wi-Fi 後，ESP32-S3 自動切為紅燈與 OLED 顯示 OFFL，實體按鈕與開關鎖仍可正常運作，事件存入本地 20 筆 offlineQueue（顯示 Q:1）；待網路恢復自動重連 WebSocket 後，佇列自動補傳歸零。")

    add_section_heading(doc, "三、核對分工、模擬與真人實機區分及開放前限制", space_before=5)
    add_bullet(doc, "核對與驗證來源區分：", "37 項 Pytest（test_e2e_workflows.py 等）與 simulate_esp32.py 屬自動化模擬結果；手機 4G/5G（Cloudflare Tunnel）與區網瀏覽器操作、實體 ESP32-S3 感測器（DHT11/KY-018/SG90/按鈕/RGB/OLED）連動屬真人實機操作結果，並已由兩位組員與受訪家人檢視核對。")
    add_bullet(doc, "開放前尚未驗證與補查安排：", "目前尚未完成「連續 7 天全天候長期穩定運行測試」、「超過 20 筆以上長時間斷網佇列滿載覆寫測試」與「第二台電腦跨機重建測試」；以上均已列為複審階段前之補查清單。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 17: P1 組員 1 (陳博宇)
    # =========================================================================
    add_page_header_block(doc, "P1 系統理解與設計理由", f"組員 1｜姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}｜初審本項 12 分", "你能說明系統怎麼運作、為什麼這樣設計嗎？")

    add_section_heading(doc, "一、我最熟悉的操作流程：實體藥盒到點開鎖、雙重確認服藥與即時同步")
    add_p(doc, "以媽媽睡前服用安眠藥的完整操作為例：當時間進入排程視窗（如 22:00 前 10 分鐘至後 30 分鐘）且當日尚未服藥時，ESP32-S3 主迴圈中的 evaluateSchedules() 會呼叫 moveServoLock(false)，輸出 22 個標準 50Hz 微秒脈波（1650µs）將 GPIO 10 上的 SG90 舵機轉至 105° 解鎖，同時將 KY-016 RGB 切為純藍燈、啟動非阻塞蜂鳴器提醒並於 OLED 顯示 TAKE MED!。當使用者打開盒蓋時，盒內 GPIO 4（ADC1）的 KY-018 光敏電阻經 8 次取樣平滑濾波後測得亮度超過門檻（1800），韌體將 lidOpenedDuringDose 設為 true；使用者取藥並按下 GPIO 15 確認鍵後，系統將該排程標記 takenToday=true、立刻將 SG90 轉回 15° 重新上鎖防止忘記已吃而重複取藥，並產生唯一 event_uuid 透過 WebSocket 傳回 FastAPI 後端，存入 SQLite 的 adherence_logs 與 audit_logs，最後即時推播更新照護者手機畫面。", size=10.2, space_after=6)

    add_section_heading(doc, "二、為什麼這樣設計與考慮過的其他做法")
    add_bullet(doc, "為什麼將 KY-018 接在 GPIO 4 並避開 GPIO 35–37：", "我們使用的是 ESP32-S3-DevKitC-1 N16R8，其中 GPIO 33–37 被內部 8MB OPI PSRAM 佔用，而 ADC2 在開啟 Wi-Fi 時無法穩定讀取；因此將全部 12 支訊號腳安排在左側安全排針 J1，並選用 ADC1_CH3（GPIO 4）讀取光敏。")
    add_bullet(doc, "為什麼改用 WebSocket ＋ 離線佇列，而不只用定時 HTTP 輪詢：", "初期曾採用每 10–15 秒 HTTP 輪詢，但實測發現手機按遠端解鎖需苦等數秒，且斷網時服藥紀錄會直接遺失；升級為全雙工 WebSocket（搭配 WiFi.setSleep(false)）加上 20 筆 offlineQueue 後，連線時達毫秒級即時同步，斷網時也能暫存補傳。")
    add_bullet(doc, "為什麼以原生微秒 50Hz 脈波取代第三方 ESP32Servo：", "原本考慮使用常見的 ESP32Servo 程式庫，但在 Core 3.3.12 實機測試發現會卡死開機流程；改以原生微秒精準脈波驅動後，完全不依賴第三方計時器封裝且穩定無抖動。")

    add_section_heading(doc, "三、若需求改變：擴充為「7 日多格獨立藥盒」時哪些地方要跟著改？")
    add_bullet(doc, "硬體與韌體端：", "單顆 SG90 不足以控制 7 格，需增加 PCA9685 I2C 16 路 PWM 擴充板（共用 GPIO 8/9）驅動多顆舵機，並於每個藥格加裝獨立光敏或霍爾開關；韌體 ScheduleItem 結構需新增 slot_index 欄位指定對應格號。")
    add_bullet(doc, "資料庫與後端／前端：", "SQLite 的 medication_schedules 資料表需新增 slot_number 欄位，FastAPI 驗證邏輯需檢查同一藥格不可被重複指派衝突時段，Web App 新增排程介面則需多一個藥格選擇器，讓前後端與硬體維持完整對應。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 18: P1 組員 2
    # =========================================================================
    add_page_header_block(doc, "P1 系統理解與設計理由", f"組員 2｜姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}｜初審本項 12 分", "你能說明系統怎麼運作、為什麼這樣設計嗎？")

    add_section_heading(doc, "一、我最熟悉的操作流程：照護者新增排程與 4G/5G 遠端解鎖控制")
    add_p(doc, "以主要照護者在手機 4G/5G 網路上遠端管理藥盒為例：使用者登入後，前端 app.js 取得後端簽發的 HMAC-SHA256 Bearer Token 並建立 wss://.../ws/dashboard 加密長連線。當照護者點擊「遠端解鎖 SG90」或送出「新增排程」時，前端透過 fetch() 攜帶 Authorization 標頭呼叫後端 REST API；後端先由 get_current_user() 驗證 Token 有效性，再由 require_caregiver() 確認角色為 caregiver（若為 viewer 則直接攔截回傳 HTTP 403 並寫入 audit_logs）。驗證通過後，排程資料經 validate_schedule_input() 檢查並寫入 SQLite 的 medication_schedules；遠端解鎖則由 async 端點直接透過 RealtimeHub 將 32-byte 指令封包 {\"type\":\"cmd\",\"command\":\"UNLOCK\"} 推播至線上 ESP32-S3，同時寫入 audit_logs 並廣播最新狀態給所有已連線的照護者與檢視者手機。", size=10.2, space_after=6)

    add_section_heading(doc, "二、為什麼這樣處理資料與考慮過的其他做法")
    add_bullet(doc, "為什麼選用 SQLite 6 張正規化關聯表，而不使用單一 JSON 檔或 NoSQL：", "排程、裝置、使用者與服藥紀錄間具明確主外鍵對應，SQLite 內建於 Python 且啟用外鍵與 UNIQUE 約束（如 event_uuid），既能嚴謹防止重複與孤兒資料，又讓 2 人小組無須架設額外資料庫伺服器即可在新環境一鍵重建。")
    add_bullet(doc, "為什麼拆分「輕量 telemetry_tick」與「完整 dashboard_update」：", "原本考慮每次收到感測器資料就推送整份儀表板 JSON（含 30 筆歷史與 40 筆稽核紀錄），但實測發現手機頻繁重繪表格會造成觸控卡頓與時間跳針；改為感測更新只推 200-byte 輕量 tick 並附單調遞增 seq 序號後，既節省頻寬又徹底消除畫面閃跳。")
    add_bullet(doc, "為什麼採後端強制 RBAC 而非只靠前端隱藏按鈕：", "前端畫面可被開發者工具竄改或直接以 curl 繞過，唯有在後端每個寫入與解鎖端點套用 Depends(require_caregiver)，才能真正保護病患用藥安全。")

    add_section_heading(doc, "三、若需求改變：從「單一藥盒」擴充為「一個照護者管理多台藥盒」需改哪裡？")
    add_bullet(doc, "資料庫與權限模型：", "需新增 user_device_roles 多對多關聯表（記錄某位使用者對特定 device_id 是 caregiver 還是 viewer），避免照護者誤操作別戶人家的藥盒；所有 API 除驗證角色外，須加驗該使用者是否擁有該 device_code 的存取權限。")
    add_bullet(doc, "後端 WebSocket 與前端介面：", "RealtimeHub 的 dashboard_clients 須記錄每位客戶端訂閱的 device_code，廣播時僅推播給訂閱同一台藥盒的瀏覽器；前端頂部則需新增藥盒下拉切換選單，切換時重新綁定 WebSocket 目標裝置。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 19: P2 組員 1 (陳博宇)
    # =========================================================================
    add_page_header_block(doc, "P2 個人成果與責任", f"組員 1｜姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}｜初審本項 6 分", "你負責什麼？如何與組員合作完成？")

    add_section_heading(doc, "一、我所做的關鍵決定與具體完成成果")
    add_bullet(doc, "核心硬體與韌體成果：", "獨立完成 ESP32-S3-DevKitC-1 N16R8 搭配 8 大硬體模組（0.91吋 OLED、DHT11、KY-018 光敏、SG90 舵機、LM2596S 穩壓、KY-012 蜂鳴器、KY-016 純三色 RGB、3 顆四腳對角按鈕）之實體麵包板組裝、接線與實機燒錄驗證，並訪談母親取得「安眠藥常忘記有沒有吃過」之真實需求。")
    add_bullet(doc, "具體技術決定實例：", "在實體整合過程中，我決定 (1) 將 KY-016 RGB 簡化為「純紅／純綠／純藍」三色不混色，讓長輩一眼分辨狀態；(2) 對 KY-018 導入 8 次平均平滑濾波消除雜訊；(3) 以原生微秒 50Hz 脈波取代在 Core 3.3.12 卡死的 ESP32Servo，並將 WebSocket 指令改為非阻塞旗標派發，最終實測達成 6 連發遠端開關鎖 100% 瞬間命中。")

    add_section_heading(doc, "二、組內協作與成果交接方式")
    add_bullet(doc, "接收自組員的協助：", "組員 2 提供後端 /ws/device/MEDIBOX-001 與 /api/device/* 的 JSON 欄位規格、X-Device-Token 驗證規範，以及可獨立執行的 FastAPI 伺服器與一鍵啟動腳本，讓我能在實體硬體上直接對接測試。")
    add_bullet(doc, "交付給組員的成果與用途：", "我將實機量測出的 DHT11 合理範圍、KY-018 開盒光敏門檻（1800）、硬體按鈕事件類型（scheduled_taken / manual_unlock / tamper_open）與實機 COM3 除錯紀錄回饋給組員 2，供其完善前端顯示介面、後端防呆門檻與 G6/G7 測試案例。")

    add_section_heading(doc, "三、本人獨立完成與 AI／組員協助之明確分工")
    add_styled_table(
        doc,
        ["工作項目", "負責來源", "具體說明"],
        [
            ["需求訪談、實體麵包板接線與電源實測", "本人獨立完成", "親自訪談母親、完成全部杜邦線插接、電池盒與 LM2596S 供電測試、手電筒測光敏、呵氣測 DHT11 與按鈕實機操作。"],
            ["ESP32-S3 韌體草稿與除錯修正", "AI 協助草擬，本人實機燒錄驗證與提出修改需求", "由 AI 協助撰寫 C++ 狀態機與 WebSocket 程式架構；本人透過實體接線、觀察 OLED/RGB/舵機異常現象（如舵機僅震動、連按斷線、要求純三色 RGB）主導問題定位與驗收。"],
            ["後端 API、資料庫與自動化測試", "組員 2 負責（本人參與跨端整合驗證）", "本人配合於本機執行一鍵啟動腳本、手機 4G/5G 實測與 37 項測試核對。"],
        ],
        [4.5, 4.0, 8.7],
        font_size=9.2,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 20: P2 組員 2
    # =========================================================================
    add_page_header_block(doc, "P2 個人成果與責任", f"組員 2｜姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}｜初審本項 6 分", "你負責什麼？如何與組員合作完成？")

    add_section_heading(doc, "一、我所做的關鍵決定與具體完成成果")
    add_bullet(doc, "後端、資料庫、前端與測試成果：", "完成 SQLite 6 張正規化關聯式資料表（database.py）、FastAPI REST API 與雙向 WebSocket Hub（main.py）、核心純函式邏輯（pillbox_logic.py）、RBAC 資安與日誌遮罩（auth.py / logging_config.py）、響應式 Web App（含滑動服藥時間選擇與「快速設為 x 分鐘後」），以及 37 項 Pytest 自動化測試與一鍵啟動／4G/5G 遠端通道腳本。")
    add_bullet(doc, "具體技術決定實例：", "決定將所有高風險判斷獨立為純函式以利 G2 單元測試；在權限設計上於後端全面實作 PBKDF2-SHA256 密碼雜湊與 require_caregiver() 守衛，並為前端設計「直接呼叫後端解鎖 API 測試」按鈕，讓初審現場可一鍵證明 HTTP 403 攔截與資料庫零異動。")

    add_section_heading(doc, "二、組內協作與成果交接方式")
    add_bullet(doc, "接收自組員的協助：", "組員 1 提供受訪母親安眠藥防重複誤服的真實情境、ESP32-S3 實際回傳之感測數值特性（如室內濕度 77%、光敏 ADC 雜訊範圍）及手機端實際操作回饋（提出滑動選時間、台灣時區修正與 4G/5G 跨網需求）。")
    add_bullet(doc, "交付給組員的成果與用途：", "將完整可執行的後端 API、硬體模擬器（simulate_esp32.py）、三支 Windows 一鍵腳本與自動化測試套件交付組員 1，讓硬體端可直接對接 0.0.0.0:8000 與 Cloudflare 跨網通道進行整合展示。")

    add_section_heading(doc, "三、本人獨立完成與 AI／組員協助之明確分工")
    add_styled_table(
        doc,
        ["工作項目", "負責來源", "具體說明"],
        [
            ["資料庫 ERD 規劃、資安權限設計與測試案例規劃", "本人主導設計與審查", "依初審 G2/G3/G5/G6/G7 評分標準界定 6 張資料表、Caregiver/Viewer 權限矩陣與邊界測試清單。"],
            ["FastAPI、前端網頁與 Pytest 程式碼實作", "AI 協助撰寫，本人核對審查與回歸驗證", "由 AI 協助加速產出 FastAPI、WebSocket、前端介面與測試碼；本人負責核對商業邏輯、執行突變測試與瀏覽器越權查核，確認每一項需求與實作一致。"],
            ["實體 ESP32-S3 硬體組裝與韌體實機調校", "組員 1 負責（本人配合調整後端協定）", "依組員 1 實機測試回報，將遠端指令優化為 32-byte async 推播與輕量 telemetry_tick。"],
        ],
        [4.5, 4.0, 8.7],
        font_size=9.2,
    )
    doc.add_page_break()

    # =========================================================================
    # PAGE 21: P3 組員 1 (陳博宇)
    # =========================================================================
    add_page_header_block(doc, "P3 程式審查與驗證", f"組員 1｜姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}｜初審本項 8 分", "你怎麼確認你查的程式符合需求？")

    add_section_heading(doc, "一、我審查的功能與核對處理步驟")
    add_p(doc, "我重點審查 ESP32-S3 韌體（firmware/mediguard_esp32s3/mediguard_esp32s3.ino）的「感測器讀取、防誤服舵機鎖扣控制與即時 WebSocket 同步」功能。此功能應符合「準時開鎖、開盒＋按鍵確認後立即重鎖、過濾異常感測值、純三色燈號提示與斷網不遺失事件」等需求。我逐一核對了 setup() 的 5 階段開機初始化（GPIO → I2C OLED 掃描與 100ms 逾時 → DHT11 → SG90 → Wi-Fi/WS）、readSensors() 的 DHT11 範圍過濾（0–50°C、20–90%）與 KY-018 8 次平滑濾波，以及 handleButtons() 與 processPendingWsTasks() 的執行順序。", size=10.0, space_after=4)

    add_section_heading(doc, "二、重要判斷與實機資料確認")
    add_bullet(doc, "開盒與異常讀數判斷：", "實際透過 COM3 序列埠核對遮暗時 LDR ≈ 634–940（小於門檻 1800 判為 Lid=SHUT）、手電筒照射時 LDR ≈ 2475（大於等於 1800 判為 Lid=OPEN）；DHT11 實測穩定輸出 28.0–28.9°C / 77–78%，無 NaN 誤報。")
    add_bullet(doc, "舵機脈寬與純三色燈號判斷：", "核對 15° 上鎖對應 750µs、105° 解鎖對應 1650µs；並實測調高濕度門檻至 80% 確認亮純綠燈、遠端解鎖亮純藍燈、對 DHT11 呵氣超標亮純紅燈，確認無混色殘留。")

    add_section_heading(doc, "三、資料外洩與越權風險查核")
    add_p(doc, "我親自檢查了韌體端最可能造成金鑰外洩的地方：(1) 確認真實 Wi-Fi 密碼與後端 IP 僅存在本機 config.h，專案版控僅保留不含帳密的範本 config.example.h，且 .gitignore 已明確列出 firmware/mediguard_esp32s3/config.h；(2) 確認 ESP32-S3 連線 /ws/device/MEDIBOX-001 與 /api/device/* 時必須檢附 X-Device-Token，無法越權存取後端使用者管理端點（對應 G5 實測結果）。", size=10.0, space_after=4)

    add_section_heading(doc, "四、審查與修改 AI 建議之真實案例")
    add_bullet(doc, "AI 原始建議：", "AI 最初在韌體中建議使用 ESP32Servo 程式庫驅動 SG90，並在 onWebSocketEvent() 收到 UNLOCK 時直接呼叫 delay(150) 蜂鳴與 800ms 舵機轉動。")
    add_bullet(doc, "查證方式與修改決定（修改後採用）：", "我實際燒錄到 ESP32-S3-DevKitC-1 N16R8 並讀取 COM3 開機紀錄，發現系統印完 [BOOT 3/5] DHT11 OK 即在 ESP32Servo.attach() 卡死；後續升級 WebSocket 時又從伺服器日誌發現，回呼內阻塞轉舵機導致 WebSocket 斷線、手機要連按多下才動。因此我拒絕原寫法，改採「原生微秒 50Hz 脈波」與「回呼僅設 pendingWsCommand 旗標、移至 loop() 執行」方案，並以 6 連發遠端壓力測試驗證 6/6 全命中、0 斷線。若未來改用其他舵機造成 440ms（22 週期）來不及到位，才會再調高脈波週期數或改用獨立硬體 PWM 模組。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 22: P3 組員 2
    # =========================================================================
    add_page_header_block(doc, "P3 程式審查與驗證", f"組員 2｜姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}｜初審本項 8 分", "你怎麼確認你查的程式符合需求？")

    add_section_heading(doc, "一、我審查的功能與核對處理步驟")
    add_p(doc, "我重點審查後端核心邏輯（backend/services/pillbox_logic.py）、權限驗證（backend/auth.py、backend/main.py）與結構化日誌（backend/logging_config.py）。這些模組應符合「防止安眠藥重複開鎖、攔截異常輸入與壞封包、後端強制區分 Caregiver/Viewer 權限、不洩漏帳密與防重複入庫」需求。我逐一核對了登入 PBKDF2-SHA256 驗證、HMAC-SHA256 Token 驗簽、require_caregiver() 攔截流程、adherence_logs 的 event_uuid 冪等檢查與資料庫交易回滾邏輯。", size=10.0, space_after=4)

    add_section_heading(doc, "二、重要計算與判斷的驗證例子")
    add_bullet(doc, "防重複誤服與邊界值確認：", "引用 G2 tests/test_pillbox_logic.py（31 項通過），以具體案例驗證：08:00 排程於 08:10 檢查時，若 already_taken_today=False 允許開鎖，若為 True 則強制拒絕（status='already_taken'）；跨日 23:55 排程於 00:05 計算時間差為 +10 分鐘正常開鎖；DHT11 讀值 NaN、-5°C、99% 與 ADC -1、4096 皆正確拒絕。")
    add_bullet(doc, "確認測試能分辨對錯：", "透過突變測試刻意移除 already_taken_today 檢查後，test_anti_double_dosing_blocks_unlock_even_inside_window 立即報出 AssertionError 失敗，證明測試有效且不會誤殺正確程式。")

    add_section_heading(doc, "三、資料外洩與越權操作查核")
    add_p(doc, "我親自針對最易發生越權與洩漏之處執行查核：(1) 檢查所有寫入與遠端控制端點（POST/PATCH/DELETE /api/schedules、PUT thresholds、POST remote-unlock/lock）均掛載 Depends(require_caregiver)，並由 test_security_rbac.py 與瀏覽器實測確認 Viewer 越權呼叫回傳 HTTP 403 且原資料零改動（引用 G5）；(2) 檢查所有 SQL 查詢皆採問號參數化綁定（無字串拼接防 SQL Injection）；(3) 檢查實體 logs/mediguard.log 與 audit_logs，實測輸入錯誤密碼時僅記錄帳號與拒絕原因，不含任何密碼或 Token 明文。", size=10.0, space_after=4)

    add_section_heading(doc, "四、審查與修改 AI 建議之真實案例")
    add_bullet(doc, "AI 原始建議：", "AI 最初將所有寫入失敗時的 write_audit_log() 放在 with get_db_connection() 內，接著直接 raise HTTPException(401/422/409)；且前端最初將所有感測更新都以整份 15KB dashboard_update 推送並直接截字串顯示 UTC 時間。")
    add_bullet(doc, "查證方式與修改決定（修改後採用）：", "在瀏覽器端到端實測中，對照 G6 稽核分頁與 logs/mediguard.log，發現壞封包明明回傳了 422 卻沒出現在資料庫 audit_logs——查證原始碼才發現 HTTPException 觸發了 conn.rollback() 把稽核紀錄一起回滾；同時實測手機端發現時間差 8 小時且偶發跳針。因此修改為在拋出 HTTPException 前明確 conn.commit()、改用 200-byte telemetry_tick＋單調 seq 序號並以 Asia/Taipei 格式化時間，補上回歸測試驗證通過。若未來改採背景非同步稽核佇列，才會移除同步 commit 寫法。")
    doc.add_page_break()

    # =========================================================================
    # PAGE 23: P4 組員 1 (陳博宇)
    # =========================================================================
    add_page_header_block(doc, "P4 問題處理與回歸驗證", f"組員 1｜姓名：{MEMBER1_NAME}　學號：{MEMBER1_ID}｜初審本項 4 分", "你如何處理問題，並確認相關功能仍正常？")

    add_section_heading(doc, "一、實際處理過的問題與排查順序")
    add_p(doc, "實體接線完成並燒錄後，陸續發生兩個影響核心功能的真實問題：(1) 按下鍵 3 觸發 SG90 時，穩壓板數位電壓表從空載 5.2V 瞬間掉到 4.9V，舵機只小幅度震動卻無法轉動；(2) 升級為 WebSocket 零延遲連線後，在手機點擊遠端解鎖／上鎖常無反應，甚至要連按好幾下才動。", size=10.0, space_after=4)
    add_p(doc, "排查順序與理由：針對問題 1，先檢查軟體端是否真有送出 PWM（從 COM3 發送擺動指令並觀察 attached=1、writeOk=1 與精準微秒脈波），確認訊號無誤後再量測 LM2596S 電壓與 4 顆 AA 電池盒開關，鎖定為壓差臨界掉壓與電池盒電源接觸問題。針對問題 2，先查看後端伺服器日誌，發現每次按遠端上鎖後立刻出現 connection closed 與 ESP32 重新連線，據此快速定位是 WebSocket 接收回呼內阻塞執行 950ms 蜂鳴＋舵機動作所致。", size=10.0, space_after=5)

    add_section_heading(doc, "二、處理作法、避免影響其他資料與協作過程")
    add_bullet(doc, "問題 1 處理：", "重新整理並重啟電池盒供電（並確認共地線穩固），同時將 SG90 驅動改為不依賴 ESP32Servo 的純微秒 50Hz 脈波，避免 Core 3.3.12 相容卡死；並規劃正式展示時改用全新鹼性電池或 9V–12V 變壓器餵入 LM2596S 徹底根治壓差。")
    add_bullet(doc, "問題 2 處理：", "與組員 2 及 AI 協作修改韌體與後端協定：在 onWebSocketEvent() 內只設定輕量 volatile pendingWsCommand 旗標（0.01ms 立即返回），移至 loop() 執行 22 週期（440ms）快速脈波並放寬心跳逾時至 30 秒，且不更動既有 SQLite 資料表結構與離線佇列格式，避免影響已存資料。")

    add_section_heading(doc, "三、修改後重測與回歸驗證結果")
    add_bullet(doc, "原出錯操作重測：", "修改後透過本機腳本每隔 0.9 秒對實體藥盒連續發送 6 次「遠端解鎖 ↔ 遠端上鎖」壓力測試，6 次全部即時執行（angle=105 / angle=15）、回傳 Event ACK 且 0 次 WebSocket 斷線；按實體鍵 3 亦順暢轉動。")
    add_bullet(doc, "相關功能回歸驗證：", "重新檢查 OLED 0x3C 即時畫面（顯示 LIVE）、DHT11 溫溼度讀值（28.0°C / 77%）、KY-018 8 次平滑濾波開盒偵測與純紅／綠／藍三色 RGB 切換，全數維持正常。尚未確認項目為連續數小時頻繁開關鎖下之電池續航曲線。")

    add_section_heading(doc, "現場核對", space_before=6, space_after=2)
    add_p(doc, "回歸驗證是修改後，重新測試原本正常的相關功能，確認沒有受影響。本頁記錄不能取代現場操作。初審由委員就已完成的功能出簡短題目，請本人現場回答或操作。時間、工具與替代方式依事前公告。", size=9.6, color=RGBColor(0x47, 0x55, 0x69))
    doc.add_page_break()

    # =========================================================================
    # PAGE 24: P4 組員 2
    # =========================================================================
    add_page_header_block(doc, "P4 問題處理與回歸驗證", f"組員 2｜姓名：{MEMBER2_NAME}　學號：{MEMBER2_ID}｜初審本項 4 分", "你如何處理問題，並確認相關功能仍正常？")

    add_section_heading(doc, "一、實際處理過的問題與排查順序")
    add_p(doc, "在瀏覽器與手機端實機整合驗證時，實際發現並處理兩個問題：(1) 執行 bad_sensor 模擬壞封包（99.9°C / 150%）後，logs/mediguard.log 有印出錯誤，但前端「系統稽核與錯誤紀錄 (G6)」表格內卻查無該筆 error 紀錄；(2) 升級 WebSocket 後，手機端「最後同步時間」顯示慢了 8 小時且快速跳針，連帶讓遠端開鎖／上鎖按鈕點擊不順。", size=10.0, space_after=4)
    add_p(doc, "排查順序與理由：針對問題 1，先確認 POST /api/device/telemetry 確實回傳 HTTP 422，接著檢查 database.py 的 get_db_connection()，立刻查出 raise HTTPException 落在 with 交易區塊內觸發了 conn.rollback()，把剛寫入的 audit_logs 一併取消。針對問題 2，檢視伺服器連線紀錄與 app.js，查出兩項原因：(a) 原始碼以字串截斷直接顯示後端 UTC 時間未轉 Asia/Taipei；(b) 光敏雜訊使後端每秒推送多次 15KB 完整儀表板，造成手機反覆重繪全部表格並出現亂序更新。", size=10.0, space_after=5)

    add_section_heading(doc, "二、處理作法、避免影響其他資料與協作過程")
    add_bullet(doc, "問題 1 處理：", "於 backend/main.py 四處錯誤／拒絕拋出點（authenticate_device、login、create_schedule、ingest_telemetry）在 write_audit_log() 後先執行 conn.commit() 再拋出 HTTPException；同時確保主業務資料表（environment_readings、medication_schedules）在驗證失敗時完全未執行 INSERT，絕不寫入髒資料。")
    add_bullet(doc, "問題 2 處理：", "與組員 1 配合同步升級三端：後端改為僅對感測更新推播 200-byte 輕量 telemetry_tick 並加上單調遞增序號 seq；前端 app.js 改用 Intl.DateTimeFormat(..., {timeZone:'Asia/Taipei'}) 轉台灣時間，收到 tick 時僅更新 5 個數字卡片且丟棄舊 seq 封包，並由組員 1 於韌體加入 8 次光敏平滑濾波。")

    add_section_heading(doc, "三、修改後重測與回歸驗證結果")
    add_bullet(doc, "原出錯操作重測：", "重送 bad_sensor 後，G6 稽核分頁立刻正確顯示 telemetry_ingest error 紀錄；手機端（含 4G/5G Cloudflare 通道）顯示正確台灣時間且穩定遞增不跳針，點「遠端解鎖／上鎖」單擊即反應。")
    add_bullet(doc, "相關功能回歸驗證：", "於 test_e2e_workflows.py 與 test_security_rbac.py 新增錯誤稽核持久化回歸斷言後，重跑全部 37 項 Pytest 全數通過（耗時 1.42 秒），原有排程 CRUD、Viewer 403 攔截與日誌遮罩均未受影響。尚未確認項目為多位家屬（>10 人）同時開啟手機 WebSocket 之長期連線負載。")

    add_section_heading(doc, "現場核對", space_before=6, space_after=2)
    add_p(doc, "回歸驗證是修改後，重新測試原本正常的相關功能，確認沒有受影響。本頁記錄不能取代現場操作。初審由委員就已完成的功能出簡短題目，請本人現場回答或操作。時間、工具與替代方式依事前公告。", size=9.6, color=RGBColor(0x47, 0x55, 0x69))
    doc.add_page_break()

    # =========================================================================
    # PAGE 25: 參考資料與 GitHub 連結
    # =========================================================================
    add_page_header_block(doc, "參考資料與 GitHub 連結", "Reference｜僅供查閱來源，不另計分")

    add_section_heading(doc, "小組專案")
    add_bullet(doc, "小組 GitHub 專案儲存庫連結：", REPO_URL)
    add_bullet(doc, "受評版本編號／Commit：", COMMIT_HASH)

    add_section_heading(doc, "各組員帳號（依個人頁順序）")
    add_styled_table(
        doc,
        ["順序", "姓名", "學號", "GitHub 帳號", "個人頁面連結"],
        [
            ["組員 1", MEMBER1_NAME, MEMBER1_ID, MEMBER1_GH, MEMBER1_GH_URL],
            ["組員 2", MEMBER2_NAME, MEMBER2_ID, MEMBER2_GH, MEMBER2_GH_URL],
        ],
        [1.8, 2.6, 2.6, 3.6, 6.6],
        font_size=9.4,
    )

    add_section_heading(doc, "參考資料", space_before=8)
    refs = [
        "1. Espressif Systems (2025). ESP32-S3-DevKitC-1 v1.1 User Guide & Pin Layout. https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide.html （查閱日期：2026-12-14）",
        "2. FastAPI Documentation (2025). FastAPI Framework, Security & WebSockets Guide. https://fastapi.tiangolo.com/ （查閱日期：2026-12-14）",
        "3. SQLite Consortium (2025). SQLite Foreign Key Support & PRAGMA Reference. https://www.sqlite.org/foreignkeys.html （查閱日期：2026-12-14）",
        "4. Pytest Development Team (2025). pytest Documentation (v8.3). https://docs.pytest.org/ （查閱日期：2026-12-14）",
        "5. Adafruit Industries (2025). Adafruit SSD1306 OLED & DHT Sensor Arduino Libraries. https://github.com/adafruit/Adafruit_SSD1306 （查閱日期：2026-12-14）",
        "6. Markus Sattler (2025). arduinoWebSockets Library for ESP32 (v2.7). https://github.com/Links2004/arduinoWebSockets （查閱日期：2026-12-14）",
        "7. Cloudflare (2025). Cloudflare Quick Tunnels (cloudflared) Documentation. https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/ （查閱日期：2026-12-14）",
        "8. Medisafe (2025). Medisafe Medication Management App Product Overview（G1 競品比較參考）. https://www.medisafe.com/ （查閱日期：2026-12-14）",
    ]
    for ref in refs:
        add_p(doc, ref, size=9.4, space_after=3.0, line_spacing=1.12)

    add_section_heading(doc, "使用說明", space_before=8)
    add_p(doc, "本頁僅列來源與連結，不增加評分內容，亦不以外部連結補交超出篇幅之說明。儲存庫若設為私人，將依系內公告事先安排委員審閱權限，絕不提供任何登入密碼、Wi-Fi 密碼或私密金鑰。", size=9.5, color=RGBColor(0x47, 0x55, 0x69))

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOCX)
    print(f"Successfully generated 25-page review DOCX: {OUT_DOCX}")
    return OUT_DOCX


if __name__ == "__main__":
    build_docx()
