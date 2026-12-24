#!/usr/bin/env python3
"""juja-builder (scripts/proposal.py): the single CLI of the research service proposal writing pipeline.


Composition: hwpx_report.py is the format-agnostic typesetting layer (manuscript parser, inline notation, table layout calculation, figure size, TOC order) and the hwpx writer,
docx_report.py is the docx writer. This file handles judgments per output type (heading numbers, bands, caption numbers, table width directives) and the verdict rules.
Why the split: one content source (MD manuscripts) and one format source (settings), with judgments computed once, so hwpx and docx record the same result.
Verified environment: Python 3.13.18, python-hwpx 7.3.1, python-hwpx-automation 8.3.1, python-docx 1.2.0, lxml 6.2.1, pillow 13.0.0, poppler 24.02, LibreOffice 24.2 (docx rendering)

Format notice: 본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.
Trademark notice: 한/글 (Hangul), Hancom Office, and HWPX are trademarks of Hancom Inc. (한글과컴퓨터)
Non-affiliation notice: this tool is an independent tool with no affiliation with Hancom Inc.
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import copy
import zipfile
from dataclasses import dataclass
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "assets")
sys.path.insert(0, SCRIPT_DIR)
import hwpx_report as lib  # noqa: E402  format-agnostic layer such as the parser and table layout calculation, and the hwpx writer. This module also sets the display filter for deprecation warnings
import docx_report as docx_lib  # noqa: E402  docx writer
import toc_refs  # noqa: E402  lookup and static conversion of TOC bookmarks and page references
import hwpx_memo  # noqa: E402  attaching and reading memos
from lxml import etree  # noqa: E402  installed together as a python-hwpx dependency

HP = lib.HP
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
ROMAN = ["Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ", "Ⅴ", "Ⅵ", "Ⅶ", "Ⅷ", "Ⅸ", "Ⅹ", "Ⅺ", "Ⅻ"]

# ═══════════════════════════════════════════════════════════════════════
# Settings 1: default skeleton and proposal profile
# ═══════════════════════════════════════════════════════════════════════
# init and build create the default skeleton in workspace/_양식/ by putting the definitions below on an empty new python-hwpx document.
# Why generated in code: no template file ships with the skill, and every style value stays reproducible from this settings part
SKELETON_FONT_BODY = "나눔바른고딕"   # fontface id 0: body, tables, notes
# fontface id 1: heading family. The bold font must be grouped under the same name for bold to show in both 한/글 and approximate renderers
# (NanumSquare splits names by weight, so bold displays differently per renderer)
SKELETON_FONT_HEAD = "나눔바른고딕"
SKELETON_TEXT_COLOR = "#000000"
SKELETON_BULLET_OFFSET_TYPE = "HWPUNIT"  # unit of the gap between symbol and text. PERCENT is proportional to symbol width, so the gap vanishes for narrow symbols
SKELETON_BULLET_OFFSET = "600"           # gap between symbol and text (6pt)
SKELETON_TOC_TAB_POS = 48100             # right tab position of TOC page numbers (margin of 90 from the body width 48190)
# Page setup (HWPUNIT, 1mm = 283.46)
SKELETON_PAGE_MARGIN = {"left": 5669, "right": 5669, "top": 4252, "bottom": 4252, "header": 2835, "footer": 2835}
# Level symbols (한/글 bullet feature). The special symbols □, ○, -, · of Article 2 of 「행정업무의 운영 및 혁신에 관한 규정 시행규칙」
# Level 4 (·) and notes (※) also use the bullet feature. The gap after the symbol (a fixed HWPUNIT value) applies equally to narrow symbols,
# and the second line aligns with the text start of the first line (writing the symbol as body text lost the space after ※
# and shifted the start of the second line in rhwp rendering)
SKELETON_GLYPHS = {"square": "□", "circle": "○", "dash": "-", "dot": "·", "note": "※", "cell_bullet": "·", "cell_dash": "-",
                   "summary": "◇"}
# Style definitions. This table is the single source of the skeleton styles and of the role → style name mapping of PROFILES
# font: body|head, pt: font size, align, left/indent/prev/next: HWPUNIT, ls: line spacing %,
# bullet: bullet key (SKELETON_GLYPHS), keep: keep with next, widow: widow and orphan control
# Why widow 0: widow and orphan control pushes paragraph lines at a page boundary to the next page, which leaves blank lines at the page bottom and makes the page layout of the approximate renderers differ from Hangul.
# A line or two carried over to the next page is placed on the page before it by the page fill criteria (SKILL.md Typesetting section)
SKELETON_STYLES = [
    # name           role key         font    pt    bold   align      left  indent prev  next  ls   bullet         keep widow
    ("장 제목",      "chapter",       "head", 20.0, True,  "LEFT",    0,    0,     0,    0,    140, None,          1, 0),
    ("절",         "section",       "head", 15.0, True,  "LEFT",    0,    0,     2500, 300,  140, None,          1, 0),
    ("항",         "subsection",    "head", 14.0, True,  "LEFT",    0,    0,     2000, 200,  140, None,          1, 0),
    ("목",         "ganada",        "head", 13.0, True,  "LEFT",    300,  0,     1500, 100,  140, None,          1, 0),
    ("□ 논점",       "square",        "head", 13.0, True,  "JUSTIFY", 500,  0,     1500, 0,    140, "square",      1, 0),
    ("○ 주장",       "circle",        "body", 12.0, False, "JUSTIFY", 1000, 0,     1000, 0,    140, "circle",      0, 0),
    ("- 근거",       "dash",          "body", 12.0, False, "JUSTIFY", 2410, 0,     700,  0,    140, "dash",        0, 0),
    ("· 상세",       "dot",           "body", 12.0, False, "JUSTIFY", 3410, 0,     700,  0,    140, "dot",         0, 0),
    ("※ 주석",       "note",          "body", 10.0, False, "JUSTIFY", 3000, 0,     400,  0,    140, "note",        0, 0),
    ("표 위치",      "table_pos",     "body", 10.0, False, "CENTER",  0,    0,     800,  1000, 160, None,          0, 0),
    ("표 본문",      "table_cell",    "body", 10.0, False, "CENTER",  0,    0,     0,    0,    130, None,          0, 0),
    ("표 본문 왼쪽", "table_cell_left", "body", 10.0, False, "LEFT",  0,    0,     0,    0,    130, None,          0, 0),
    ("표 글머리",    "table_cell_bullet", "body", 10.0, False, "LEFT", 0,   0,     0,    150,  130, "cell_bullet", 0, 0),
    ("표 하이픈",    "table_cell_dash", "body", 10.0, False, "LEFT",  1000, 0,     0,    150,  130, "cell_dash",   0, 0),
    ("표 캡션",      "table_title",   "head", 10.5, True,  "CENTER",  0,    0,     0,    0,    150, None,          1, 0),
    ("그림 캡션",    "fig_title",     "head", 10.5, True,  "CENTER",  0,    0,     0,    0,    150, None,          1, 0),
    ("그림 위치",    "fig_pos",       "body", 10.0, False, "CENTER",  0,    0,     1000, 1000, 160, None,          0, 0),
    ("단위",         "unit",          "body", 9.0,  False, "RIGHT",   0,    0,     300,  0,    150, None,          0, 0),
    ("출처",         "source",        "body", 9.0,  False, "LEFT",    0,    0,     300,  0,    140, None,          0, 0),
    ("밴드 위치",    "band_pos",      "body", 10.0, False, "CENTER",  0,    0,     1200, 600,  160, None,          1, 0),   # paragraph holding a band (spacing before and after, keep with next)
    ("밴드 제목",     "band_cell",     "head", 12.0, True,  "LEFT",    0,    0,     0,    0,    130, None,          0, 0),   # text style of the band number cell and title cell
    ("목차 장",      "toc_chapter",   "head", 14.0, True,  "LEFT",    0,    0,     1000, 0,    155, None,          0, 0),
    ("목차 절",      "toc_section",   "body", 12.0, False, "LEFT",    1500, 0,     500,  0,    155, None,          0, 0),
    ("문서 제목",    "doc_title",     "head", 20.0, True,  "CENTER",  0,    0,     0,    1500, 140, None,          1, 0),   # first line of a planning report (build --title)
    ("요약",         "summary",       "body", 12.0, True,  "JUSTIFY", 0,    0,     250,  250,  150, "summary",     0, 0),   # summary lines inside a summary box (◇ bullet, bold). Kept at the end of the table so existing style numbers stay the same
]
# Base styles: styles already present in an empty new python-hwpx document. Overwritten with these values when the skeleton is created so hwpx and docx read the same values
SKELETON_BASE_STYLES = [
    ("바탕글",       "body",          "body", 10.0, False, "JUSTIFY", 0,    0,     0,    0,    160, None,          0, 0),
    ("쪽 번호",      "page_number",   "body", 10.0, False, "JUSTIFY", 0,    0,     0,    0,    160, None,          0, 0),
    ("머리말",       "header_text",   "body", 9.0,  False, "JUSTIFY", 0,    0,     0,    0,    150, None,          0, 0),
    ("각주",         "footnote",      "body", 9.0,  False, "LEFT",    0,    -1310, 0,    0,    130, None,          0, 0),   # prevents widened character spacing in source URLs and bibliographic notation
]
# Front of the style list. Hangul assigns the shortcuts Ctrl+1 to Ctrl+0 to the 1st to 10th styles of the list in turn
# Why this order: the first place of the Hangul default list (바탕글) is kept. The band title style, which holds chapter titles, takes Ctrl+2, the body levels applied most often while editing start at Ctrl+3, and the headings from the section level down follow
SKELETON_SHORTCUT_KEEP = 1   # number of leading base styles of the blank new document that keep their places (바탕글)
SKELETON_SHORTCUT_ROLES = ("band_cell", "square", "circle", "dash", "dot", "note", "section", "subsection", "ganada")   # role order placed after them
SKELETON_PAGE_SIZE = (59528, 84186)   # A4 width, height (HWPUNIT)
# NanumBarunGothic glyph widths (em). For computing symbol width of docx bullets. 한/글 measures directly from the font, so hwpx does not use this
SKELETON_GLYPH_EM = {"□": 0.892, "○": 0.892, "-": 0.583, "·": 0.446, "※": 0.892, "◇": 0.892, " ": 0.224}
# Space width (em). The skeleton character shape turns off 'space suited to the font' (useFontSpace=0), so 한/글 fixes spaces at half the font size
# docx adds character spacing to spaces to match the same width
SKELETON_SPACE_EM = 0.5
# emphasis sentence: a dedicated style that holds one ❍ claim in a gray box. The symbol is three ▷, which overlaps neither the existing tiers (□, ○, -, ·, ※) nor the summary line (◇)
# Why body text and a tab: the bullet feature of 한/글 takes one character, so the symbol is written as body text at the head of the sentence. A tab after the symbol and a hanging indent start the sentence of the first line and the second line at the same position
# (the same way as source rows. The two lines start at the same position whatever the glyph widths of the font and renderer)
EMPHASIS_MARK = "▷▷▷"            # symbol written at the head of an emphasis sentence, followed by a tab
EMPHASIS_ROLE = "emphasis"       # style role of an emphasis sentence. A client template whose profile lacks this role writes the symbol in the SUMMARY_FALLBACK_ROLE style
EMPHASIS_PT = 12.0               # font size of an emphasis sentence (same as the summary line)
EMPHASIS_GLYPH_EM = 1.0          # upper bound of one symbol width (full width, multiple of the font size). The bound keeps the symbol short of the tab position whatever width a renderer gives it
EMPHASIS_GAP_EM = 0.4            # gap between the symbol and the sentence (multiple of the font size)
EMPHASIS_HANG = round((len(EMPHASIS_MARK) * EMPHASIS_GLYPH_EM + EMPHASIS_GAP_EM) * EMPHASIS_PT * 100)   # hanging indent width (HWPUNIT). The upper bound of the symbol width plus the gap
SKELETON_STYLES.append(("강조", EMPHASIS_ROLE, "body", EMPHASIS_PT, True, "LEFT", 0, 0, 250, 250, 150, None, 0, 0))
# lib.Builder validates every profile value as a style name, so keys that are not style names are removed before passing to the typesetter (including keys ending in _pt)
PROFILE_EXTRA_KEYS = ("item_format", "chapter_label", "chapter_band")


# Basis of the number notation put before heading style names. The notation is the number format of the profile filled with the sample numbers below (1. 절, 1.1 절)
# Why names per profile: the number format differs by output type, so the name in the 한/글 style list shows the number notation of that level
HEADING_FORMAT_KEYS = {"section": "section_format", "subsection": "subsection_format", "ganada": "item_format"}
HEADING_SAMPLE_NUMBERS = {"n": 1, "r": ROMAN[0], "c": 1, "s": 1, "ss": 1, "i": 1}


def with_heading_names(profile: dict) -> dict:
    """Return a copy of the profile whose heading role style names carry the number notation in front"""
    named = dict(profile)
    for role, key in HEADING_FORMAT_KEYS.items():
        notation = profile[key].format(**HEADING_SAMPLE_NUMBERS, g=lib.letter_label(1), t="").strip()
        named[role] = f"{notation} {profile[role]}" if notation else profile[role]
    return named


def profile_styles(profile: dict) -> list:
    """SKELETON_STYLES with each style name replaced by the name the profile gives its role. The hwpx skeleton and docx use the same names"""
    return [(profile.get(role, name), role, *rest) for name, role, *rest in SKELETON_STYLES]


# Paragraph break settings (build --keep-next, --widow-orphan). The defaults are the keep and widow values of the style table
KEEP_NEXT_CHOICES = ("on", "off")
DEFAULT_KEEP_NEXT = "on"
# Roles whose keep-with-next setting is turned off (--keep-next off). The heading levels kept from being stranded at a page end: chapter, section, subsection and item headings, □, band, document title
# Table captions and figure captions stay, because their setting ties them to the table or figure
KEEP_NEXT_OFF_ROLES = ("chapter", "section", "subsection", "ganada", "square", "band_pos", "doc_title")
# Roles that get widow and orphan control (--widow-orphan). The heading and body levels that split by line at a page boundary
WIDOW_ROLES = ("chapter", "section", "subsection", "ganada", "square", "circle", "dash", "dot", "note", "doc_title")


def with_break_options(styles: list, keep_next: bool = True, widow: bool = False) -> list:
    """Style table with the paragraph break settings changed. The hwpx skeleton and the docx styles are made from the same table, so both formats get the same settings.
    With keep_next False, the keep-with-next setting of the KEEP_NEXT_OFF_ROLES styles is removed.
    Why: the approximate renderers leave this setting out of the page layout, so a document without it has the same page layout in the renderer and in 한/글.
    With widow True, widow and orphan control is turned on for the WIDOW_ROLES styles"""
    out = []
    for *head, keep, widow_on in styles:
        role = head[1]
        out.append((*head, 0 if not keep_next and role in KEEP_NEXT_OFF_ROLES else keep, 1 if widow and role in WIDOW_ROLES else widow_on))
    return out


PROFILES = {
    "proposal": {
        **lib.PROFILES["chapter"],
        # role → style name comes from SKELETON_STYLES. Level symbols, fonts, and paragraph margins are set by the skeleton's styles
        **{role: name for name, role, *_ in SKELETON_STYLES},
        "body": "바탕글",                    # default style of an empty new python-hwpx document
        "chapter_format": "{r}. {t}",       # Ⅰ. 제안 개요
        "chapter_label": "{r}",             # chapter band number cell
        "section_format": "{s}. {t}",       # 1. 제안 배경 및 필요성
        "subsection_format": "{g} {t}",     # 가. subsection ({g} is the letter notation of the letters label, "가.")
        "item_format": "{i}) {t}",          # 1) item
        "caption_prefix": None,             # None=unnumbered caption <title> (proposal convention). "{c}-" gives automatic numbering <표 1-1>
        "chapter_pt": 2000, "section_pt": 1600, "subsection_pt": 1400,  # sizes for hierarchy. None means the skeleton size
    },
}
# Planning report: the same hierarchy as the proposal (Ⅰ., 1., 가., 1)) and unnumbered captions. The document title is build --title
PROFILES["plan"] = dict(PROFILES["proposal"])
# Pre-diagnosis report: final report convention (제1장, 1.1, 1.1.1, 가.) and caption numbers per chapter (<표 1-1>). Numbered captions are what the list of tables and list of figures contain
PROFILES["report"] = {
    **PROFILES["proposal"],
    "chapter_format": "제{n}장 {t}", "chapter_label": "제{n}장",
    "section_format": "{c}.{s} {t}", "subsection_format": "{c}.{s}.{ss} {t}", "item_format": "{g} {t}",
    "caption_prefix": "{c}-",
    "chapter_band": {"label_w": 7600, "label_pt": 1800},   # one line up to "제10장". The width equals the Module band so title start lines align
}
# R&D plan: the customary body numbering of R&D plan forms (1., 1), (1), 가.) and unnumbered captions. When a designated form numbers differently, set it with formats in the label file
PROFILES["rnd"] = {
    **PROFILES["proposal"],
    "chapter_format": "{n}. {t}", "chapter_label": "{n}",
    "section_format": "{s}) {t}", "subsection_format": "({ss}) {t}", "item_format": "{g} {t}",
    # Why a small chapter band: the top-level item titles of the forms are long and wrap to two lines at the proposal chapter title size. The document has a page limit, so the band height is reduced as well
    # The band font size is kept different from the section and subsection title sizes (section_pt, subsection_pt). With the same value the section title would share the white character shape of the number cell
    "chapter_band": {"label_pt": 1700, "title_pt": 1700, "rows": 1.9},
}
# Put the number notation before the heading style names of the built-in profiles. Applied after every number format is set
PROFILES = {key: with_heading_names(profile) for key, profile in PROFILES.items()}
# Style names by which render finds page-end headings in a document with the keep-with-next setting turned off (build --keep-next off). Heading style names differ between profiles, so the names of every default profile are collected
lib.KEEP_NEXT_STYLE_NAMES = frozenset(profile[role] for profile in PROFILES.values() for role in KEEP_NEXT_OFF_ROLES if profile.get(role))
# Output type: recorded in state.json by init --kind. Sets build's default profile. The delivered file name is the label output.<type> (hwpx_report.py LABEL_DEFAULTS)
KINDS = {"proposal": {"profile": "proposal"},
         "report": {"profile": "report"},
         "plan": {"profile": "plan"},
         "rnd": {"profile": "rnd"}}
# Color theme: applies only to bands and summary boxes. Chosen with build --theme. base fills the chapter number cell, tint fills the Module label cell,
# dark is the label text, the Task label border, and the top and bottom rules of a summary box. pale fills a summary box
THEMES = {
    "navy": {"base": "#6B8EC2", "tint": "#E3E9F3", "dark": "#35578F", "pale": "#EDF1F8"},
    "mono": {"base": "#262626", "tint": "#D9D9D9", "dark": "#1A1A1A", "pale": "#EFEFEF"},
}
DEFAULT_THEME = "navy"
# Table format keeps the typesetter defaults regardless of theme (black 0.15mm rules, gray #D9D9D9 header). Why: it must match the conventional format editors use when fixing tables in 한/글
lib.CELL_MARGIN = (510, 510, 280, 280)   # 1mm top and bottom cell margin. Keeps the first line of bullet cells off the rule
lib.FIG_CAPTION_SIDE = "BOTTOM"          # table captions above, figure captions below (convention). The caption attaches to the transparent table, so it comes after the source rows
lib.TOC_UNIT_W = (630, 540)              # approximate width of one half-width character at NanumBarunGothic 14pt and 12pt
# Bands: a one-row composition of number cell, empty cell, and title cell. Weight decreases from fill (chapter) to light fill (Module) to border (Task)
# Color values are theme keys (base, tint, dark) or "white". label_w: number cell width (HWPUNIT). Module and Task have the same width so title start lines align
# rows: multiple of the one-line row height
BAND_STYLE = {
    "chapter": {"label_w": 4200, "fill": "base", "border": None, "label_color": "white", "label_pt": 2000,
                "title_pt": 2000, "rows": 2.2},
    "module":  {"label_w": 7600, "fill": "tint", "border": None, "label_color": "dark", "label_pt": 1150,
                "title_pt": 1350, "rows": 1.5},
    "task":    {"label_w": 7600, "fill": None, "border": "dark", "label_color": "dark", "label_pt": 1100,
                "title_pt": 1200, "rows": 1.3},
    # divider page: the chapter band composition enlarged and placed near the middle of the page. One line up to "제10장"
    "divider": {"label_w": 11000, "fill": "base", "border": None, "label_color": "white", "label_pt": 2600,
                "title_pt": 2600, "rows": 3.5},
}
DIVIDER_TOP_LINES = 18   # empty 바탕글 lines above the divider band (288pt of about 700pt body height). The band sits slightly above the middle of the page
BAND_GAP_W = 1000        # width of the empty cell between the number cell and title cell (about 3.5mm). An empty cell instead of cell margins makes the gap look the same in every renderer
BAND_BORDER_W_MM = 0.12
# addition per line for row height estimation. 10pt table text × 130% line spacing = 1300, plus 150 spacing after cell bullet paragraphs
lib.ROW_LINE_H = 1450
BAND_POS_ROLE = "band_pos"
# Summary box: a one-row, one-cell table that holds the summary lines of a chapter or section. The fill is a pale theme color and rules go on the top and bottom only (Summary Box section of references/extras.md)
# Why a table: as with bands, table cell fill displays more consistently across renderers than paragraph shading, and the box moves as one object in Hangul
# The manuscript notation is the directive line `(요약 상자: sentence)`. Consecutive directive lines go into one box
# Why a directive line: symbols such as ◇ overlap with the item symbols in the RFP text and in text the user provides, so those lines were typeset as summary boxes. A parenthesized directive line has the same form as the width, long table, page boundary and typesetting adjustment lines
SUMMARY_LINE_RE = lib.SUMMARY_LINE_RE   # the regex lives in the typesetter. The source line continuation test (lib._is_source_tail) leaves directive lines out with the same regex
SUMMARY_MARK = "◇"               # symbol typed as body text at the start of a summary line in a client form without the summary style. The default form shows it as the bullet of the summary style
SUMMARY_ROLE = "summary"         # style role of summary lines. A client form whose profile lacks this role uses the SUMMARY_FALLBACK_ROLE style with the symbol typed as body text
SUMMARY_FALLBACK_ROLE = "circle"
SUMMARY_STYLE = {"fill": "pale", "border": "dark", "sides": ("top", "bottom")}   # color values are theme keys
SUMMARY_CELL_MARGIN = (850, 850, 425, 425)   # inner margins of the box: left, right, top, bottom (HWPUNIT. 3mm on the sides, 1.5mm on the top and bottom)
SUMMARY_LINES_DEFAULT = 3        # default number of lines in one summary box. More lines get a check volume warning
# the ※ in transparent-row notes below tables and figures is typed as body text, so users can delete or change it like ordinary text in Hangul and edit the notes easily
NOTE_PREFIX = "※ "       # marker of note lines below tables and figures that are not source lines
# symbols the typesetter writes as body text when the detail or note style of a client skeleton has no bullet definition. The default skeleton uses the bullet feature
lib.MANUAL_SYMBOLS = {**lib.MANUAL_SYMBOLS, "dot": "· ", "note": "※ "}
TASK_BAND_RE = re.compile(r"^(Module|Task|Step)\s*([\d\-.]+)[.\s]+(.*)$", re.I)
LONG_SPEC_RE = re.compile(r"^\(\s*장표\s*[:：]\s*(engine|split)(?:\s+(\d+))?\s*\)$")   # long-table directive line: (장표: engine) treat-as-character off and engine split, (장표: split 10) physical split every 10 rows
PAGE_SPLIT_SPEC_RE = re.compile(r"^\(\s*쪽\s*경계\s*[:：]\s*(.+?)\s*\)$")   # page boundary directive line: (쪽 경계: 셀 단위 나눔) split by cell, (쪽 경계: 나눔) split, (쪽 경계: 나누지 않음) no split
EMPHASIS_LINE_RE = re.compile(r"^\(\s*강조\s*[:：]\s*(.+?)\s*\)$")   # emphasis directive line: (강조: 열 3) one body column, (강조: 행 2) one body row. Write it only in a diagram-like table set as a hero element
EMPHASIS_SENTENCE_RE = lib.EMPHASIS_SENTENCE_RE
EMPHASIS_SENTENCE_NOTICE = 3        # count above which build reports the emphasis sentences, because hero elements number 1-3 or so for a document of 30-50 pages
TABLE_PAGE_LINES = 30            # a table estimated at this many lines or more (unit row, source rows and ※ note rows included) may run past one page and gets a [long table HITL] warning (approximation for body-width tables)
TABLE_LINE_UNITS = 80            # weighted character width of one table line (about 40 Korean characters). The basis of column width allocation
HEADLESS_SPEC_RE = re.compile(r"^\(\s*머리글\s*[:：]\s*없음\s*\)$")   # headerless table directive line: (머리글: 없음). The first row is typeset as body cells too, and only cells starting with `# ` take the header shape
UNCOUNTED_SPEC_RE = re.compile(r"^\(\s*표\s*번호\s*[:：]\s*제외\s*\)$")   # uncounted table directive line: (표 번호: 제외). The caption stays without a number and the table leaves the table number count and the list of tables (form tables such as a cover or a summary)
DIAGRAM_SPEC_RE = re.compile(r"^\(\s*도식\s*[:：]\s*상자\s*\)$")   # box diagram directive line: (도식: 상자). Box title cells are `# title`; flow mark cells and empty cells are typeset without borders
WIDTH_SPEC_RE = re.compile(r"^\(\s*(?:폭|열폭)\s*[:：]\s*(.+?)\s*\)$")   # table width directive line: (폭: 실적) group name or (폭: 15, 20, 25) column width values
WIDTH_VALUE_SEP_RE = re.compile(r"[,，\s]+")      # separator of column width values (comma or space)
WIDTH_VALUE_RE = re.compile(r"\d+(?:\.\d+)?%?")   # one column width value. A value with a trailing % is the table width of the earlier ratio notation and gets a WARN
WIDTH_PCT_MAX = 100              # base of column width values (table width cap = 100). A sum above this value puts the table outside the cap
WIDTH_PCT_TOL = 0.01             # tolerance for floating-point error in the sum of column widths (33.34 + 33.33 + 33.33 and so on)
WIDTH_PCT_DIGITS = 2             # decimal places of the column width % in build INFO lines. The precision at which printed values are copied into a directive line
WIDTH_ONE_CHAR_W = lib.CELL_MARGIN[0] + lib.CELL_MARGIN[1] + 2 * lib.CELL_UNIT_W   # column width that holds one Hangul character. A narrower value is taken as a value written as a ratio and gets a WARN

# ═══════════════════════════════════════════════════════════════════════
# Settings 2: workspace file names and verdict criteria
# ═══════════════════════════════════════════════════════════════════════
F_STATE = "state.json"
F_STRATEGY = "00_제안전략서.md"
F_DIAGNOSIS = "00_진단서.md"   # design document of the pre-diagnosis report (corresponds to the proposal strategy file)
F_PLAN_DESIGN = "00_기획설계.md"   # design document of the planning report
F_RND_DESIGN = "00_과제설계.md"    # design document of the R&D plan (project design file)
# design document template per output type: type → (assets template, workspace file name). The proposal has its own branch in cmd_init
DESIGN_TEMPLATES = {"report": ("diagnosis.md", F_DIAGNOSIS), "plan": ("plan-design.md", F_PLAN_DESIGN),
                    "rnd": ("rnd-design.md", F_RND_DESIGN)}
# reference file to follow per output type (init completion notice). The procedure source for proposals is SKILL.md
KIND_GUIDES = {"report": "references/report.md", "plan": "references/planning.md", "rnd": "references/rnd-plan.md"}
F_COMPANY = "회사자료.md"
F_RFP_TEXT = "01_RFP원문.md"
F_REQ = "01_요구항목표.md"
F_SCORE = "01_배점표.md"
F_LEDGER = "02_섹션대장.md"
F_STORYLINE = "02_스토리라인.md"
F_REPORT = "05_점검기록.md"
D_DECK = "발표자료"
D_MANUSCRIPT = "원고"
D_DELIVER = "납품"
D_SELFTEST = "_렌더시험"   # selftest output folder (sample manuscript, sample hwpx, PDF, PNG)
D_PART = "_구간조판"       # default output folder of build --part (part files for review). Kept apart from the delivery folder
F_PART = "구간{spec}"      # default name of a part file. spec is the --part value
PART_LIST = "list"         # the build --part value that prints the part list
PART_TITLE_CHARS = 40      # character cap of the first element text shown in the part list
BODY_KINDS = ("square", "circle", "dash", "dot", "note")   # body paragraphs whose footnote citations the writers process
D_TEMPLATE = "_양식"       # default skeleton folder. Created by init and build
F_SKELETON = "proposal.hwpx"
SELFTEST_MIN_PAGES = 1     # render test PASS condition: one or more PNG pages
# Why the sample holds chapter, section, bands, □, ❍, evidence, and a table: to reveal at the start any renderer defect in drawing proposal-specific elements
SELFTEST_SAMPLE = """# 렌더 시험

## 표본 절

Module 1. 표본 모듈

Task 1-1. 표본 과업

□ 표본 논점

- (표본) 계위와 글머리 표시 확인
    + 근거 줄 표시 확인
        + 상세 줄 표시 확인

<표> 표본 표

| 항목 | 내용 |
|---|---|
| 셀 | 한글 표시 확인 |
"""
COMMON_TEMPLATES = {"41_제안사일반현황.md": "overview.md", "61_수행조직.md": "organization.md", "62_관리부문.md": "management.md"}
PREFIX_DENSITY = "5"          # check density target (execution part)
PREFIX_FILL = ("4", "6")      # check fill target (common part)
PREFIX_VOLUME = ("3", "4", "5", "6")    # check volume target. The lone □ verdict covers all manuscripts, composition unit lower bounds the original part (3, 5)
PREFIX_ORIGINAL = ("3", "5")
# Sequence prefix (optional). Attached as in `10-51_추진체계.md` when the chapter order of the RFP's specified TOC differs from the default order.
# Why: if the first digit of the file name served as both merge order and check type, the chapter order of a specified TOC could not be followed. The sequence prefix sets the order and the first digit after it sets the type
ORDER_PREFIX_RE = re.compile(r"^\d+-")

CONCRETE_MARK_RE = re.compile(r"\([^)]{0,6}(대상|자료|방법|기준|절차|범위|규모|구성|설계|산정|선정|편성|기록)[^)]{0,6}\)")
QUANTITY_MANY = 6   # warn of excessive listing if one Task has more figures than this
QUANTITY_RE = re.compile(r"\d[\d,]*\s*(건|명|회|개소|개|종|차|주|일|개월|기관|과제|표본|응답)")

# Volume units (usual composition of a qualitative technical proposal: 2-3 ❍ per □, 2 or more evidence hyphens or ※, one visual)
VOLUME_MIN_CIRCLE = 2       # lower bound of ❍ under □
VOLUME_MIN_EVIDENCE = 2     # lower bound of hyphens + ※ under □
VOLUME_MIN_BLOCK_PER_TASK = 1   # lower bound of tables or figures per Task
VOLUME_TASK_MIN_CHARS = 900     # lower bound of body characters per Task (about 1.5 pages). A usual Task runs 2-5 pages
VOLUME_SQUARE_MIN_CHARS = 350   # lower bound of characters per □ (about 0.5 page)
# Level count caps (SKILL.md Volume Units section). Overruns are check volume warnings and do not count toward the verdict
YEAR_UNIT_RE = re.compile(r"\d+\s*(차\s*년도|년차)")   # year-unit headings of an R&D plan ("1단계 1년차", "2차년도", and so on)
SQUARE_PER_SECTION_MAX = 4       # □ within a section (##) or subsection (###). Group into subsections at 5 or more
CIRCLE_PER_SQUARE_MAX = 4        # ❍ under □
DASH_PER_CIRCLE_MAX = 3          # hyphens under ❍. Convert to a table at 4 or more
# The two caps below are based on the screen and PDF export of the Hangul program. The behavior of a review renderer can differ after an update,
# so no result of a specific renderer version is given as the basis. A review render may wrap lines at other positions
SQUARE_TITLE_MAX = 40           # □ heading cap (13pt bold, one line at body width)
LINE_MAX = {"circle": 86, "dash": 84, "dot": 82, "note": 50, "summary": 76}   # ❍, hyphen, ․, and summary lines are capped at 2 lines, ※ at 1 line (characters including spaces)
# the summary line cap is the ❍ cap times the line width ratio (inner box width ÷ ❍ line width, about 0.95), which gives 81.8, lowered to allow for the wider bold glyphs
SCHEDULE_MARK = "■"              # period cell notation in the schedule chart. Converted to a shaded cell at typesetting
SCHEDULE_FILL = "#D9D9D9"      # fill of schedule period cells (the same gray as table headers)

# Verdict criteria (check wording/tone)
FORBIDDEN_DEFAULT = ["가용가능", "할 수 있다", "할 수 있음", "고려하고 있", "검토할 예정", "노력하겠", "가능할 것으로", "필요시 검토"]
SENTENCE_WARN = [(r"—", "em dash"), (r"가 아닌 ", "contrast construction 'X가 아닌 Y'"), (r"이 아니라 ", "contrast construction 'X가 아니라 Y'"),
                 (r"(으며|하며|이며)\s", "compound sentence with connective ending"), (r"(?<=[가-힣])(하고|되고)\s", "compound sentence with connective ending (-하고)"), (r"(그리고|그러나|그래서|하지만)\s", "conjunctive adverb"),
                 (r"(본 제안서|본 절에서|앞서 언급|다음과 같이|살펴보면|정리하면|요약하면)", "meta statement marker"),
                 (r"(MECE|피라미드 원칙|제1원칙|맥킨지식)", "thinking framework name exposed")]
SENTENCE_WARN_SHOWN = 3   # locations per label of a sentence warning printed on screen. The rest is summarized as a count. 05_점검기록.md records every location
FRAMEWORK_FAIL = [(r"\b(SCQA|SCR|SCQ|PREP|WWH)\b", "framework name exposed"),
                  (r"\((S|C|Q|A|R)\s*(상황|전개(?:\(문제\))?|질문|답변?|해결(?:\(해소\))?)\)", "framework stage name exposed"),
                  (r"(상황|전개(?:\(문제\))?|질문|해결(?:\(해소\))?)\s*단계로\s*(구성|서술)", "framework stage name exposed")]
TONE_FAIL = [(r"(그간|그동안)[^.\n]{0,25}(소홀|미흡|부족|치중|그쳐|그친)", "implying client policy shortcomings"),
             (r"(형식적|관행적|소극적)[^.\n]{0,15}(운영|협의|추진|대응)", "criticizing client practice"),
             (r"(제안요청서|RFP)(에|의|가|는)[^.\n]{0,15}(더하여|보완하여|미비|흠결|불명확)", "correcting the RFP"),
             # 역산(?!업): excludes partial matches in compounds such as "지역산업연관표" and "지역산업진흥원"
             (r"(역산(?!업)|채점|평가위원|통제 ?배점|배점 귀속|완결조건|섹션 ?대장|적대적|채움본|미배치)", "internal logic vocabulary exposed (vocabulary of the evaluation and writing process. State the actual content that belongs there. Even in schedule contexts express 역산 as 체계적 일정 수립 or 효율적 일정 편성)"),
             (r"(?<![가-힣])(이면 ?니즈|표면 ?니즈|표면 ?목적|판단문|문형|구성 ?단위|변별력|결정 ?장소|지시 ?어휘|조판|치환|오리지널 ?파트|공통 ?파트|히어로|흐린 눈)", "instruction vocabulary leak (terms of the skill's instructions. Describe the actual content that belongs there. references/lexicon.md replacement table)"),
             (r"(작업분해도|WBS|마일스톤|임계경로|워크 ?패키지|이터레이션|페인포인트|딜리버리|인사이트|온보딩)", "management loanwords"),
             (r"(?<![가-힣])(포인트|세팅|케이스|니즈|픽스|컨펌|어필|메리트)(?=[\s,.)을를은는이가의로와과에별도]|$)", "semi-colloquial vocabulary (replace with the formal words of the references/lexicon.md replacement table)"),
             (r"(입력값|출력값|인계|게이트|관문|입력(이|으로|되| ?자료)|출력(이|으로|물)|연결을 확보|매핑|인터페이스|파이프라인|연계 구조|산출물 연계)", "software design phrasing (in execution plans outside architecture descriptions, convert to '활용 자료', '~에 활용', '대응표')"),
             (r"(과업의 답|답이 되|답을 제시|전제 ?조건|누락 ?없이|빠짐 ?없이|대응 관계|과업의 핵심 ?답|과업 ?방향|수행 ?여건|일정 ?정합|근거 ?누적|Task 배치|도달 ?상태|도달 ?시점|분석형|조사형|도출형|지원형|수행내용 구성|열 번호|행 번호|(?<![가-힣])열은 |주차 단위|N주 단위)", "framework language and internal judgment exposed (the skill's design vocabulary and the author's checking language. Describe the resulting content directly)"),
             (r"(Task|Module|모듈)\s*\d+(-\d+)?(\s*(의|에서|을|를|과|와|은|는|에|로|으로)\s|\s+[가-힣])|(?<![가-힣])(앞|위|이전|전술|후술|다음|아래|해당|상기|하기)\s*(절|장|항)(?=[\s.,)에의을를은는이가과와로도만까부]|$)|(앞|이전|전술|후술|해당|상기)\s*(모듈|Task|Module)|(을|를)\s*참조|참조하", "cross reference (do not point to other sections, modules, or Tasks by number. Restate the needed content in place. Number references are allowed only in cells of the overview table, quick-reference table, schedule chart, and division of duties table)"),
             (r"\d+\s*개\s*(Module|Task|모듈|영역|축|전략|방안|과제|단계|원칙|방향|관점|부문|파트)", "count declaration (declaring the count of your own structure. Present the items themselves)"),
             (r"\d+\s*종(?!류|합|료|목|사)", "N-kinds declaration (list material and target names by their real names. Allowed only when a list table is in the same place)"),
             (r"(쓰임새|쓰임|짜임새|얼개|뼈대|밑그림|출발점|손질|채비|매만지|다듬|목표 ?값|(일정|보고|회의|과업)[을를의]? ?동기화|일정[을를]? ?정렬)", "unconventional vocabulary (use the replacements in references/lexicon.md)"),
             (r"\d+\s*(대|가지)\s*(전략|방안|과제|핵심|원칙|방향)", "count declaration (present the items themselves without declaring a count. If it quotes an external plan verbatim, record it as a misjudgment reason)"),
             (r"(?<![가-힣])본 (과업|연구|제안|사업|용역|제안서)", "\"this engagement\" declaration (enter with content without self-reference. If a reference is needed, '과업' or the real project name)"),
             (r"(발주처|주관기관|주관부처)[^.\n]{0,20}(협조|제공|지원)[^.\n]{0,12}(전제|조건)|(을|를)\s*전제로|(확보|제공)(되어야|돼야)\s*(수행|추진|착수)", "precondition statement (a sentence that sets conditions for the client. Describe how to obtain materials as the proposer's procedure)"),
             (r"(범위|과업|연구)(에|에서)\s*(포함하지|포함되지|다루지)\s*않|제외\s*범위", "exclusion declaration (do not declare exclusions the client did not ask about. Reflect only exclusions the RFP states in the scope table)"),
             (r"(RFP|제안요청서|과업지시서|공고문?|작성요령)(가|는|이|에서)\s*(제시|요구|명시|규정|정)", "RFP as subject (do not make the RFP or the announcement the subject of a sentence. Describe the presented content itself)"),
             (r"(RFP|제안요청서|공고문?)의\s*[^.\n|]{0,14}(을|를)\s*(모두\s*)?(승계|상회|충족|준수|반영|수용)", "RFP response declaration (a statement that the announcement's requirements were followed. Describe the required content itself as goals and figures, and show the comparison with the required level as a table column)"),
             (r"(아래|위|다음|상기|하기|해당)\s*(표|그림|도표)(는|은|에서|와 같이|과 같이)", "table-pointing meta statement (state what the table says as ❍ and place the table. Delete '아래 표는')"),
             (r"(첫째|둘째|셋째|넷째|다섯째|여섯째|첫\s*번째|두\s*번째|세\s*번째|네\s*번째|다섯\s*번째|하나는|다른 하나는|마지막으로)", "ordinal enumeration (do not chain with 첫째, 둘째. Give each item a ❍ or convert to a table)"),
             (r"(제안요청서|RFP|과업지시서|요구사항|요구항목|평가항목|평가기준)(의|에|에서)?\s*(요구|내용|취지|목적|기준)?(에|을|를|과|와)?\s*(대응|부합|충실|준수|맞추|맞게|따라|반영하여|고려하여)", "RFP compliance declaration (use the original requirement wording directly in Task names and descriptions)"),
             (r"것(임|이다|입니다|이었음)?[.)]?\s*$", "colloquial '것' ending ('남은 것', '해야 할 것', '과업의 포인트인 것'. Convert to nominal endings: '~ 잔존', '~ 필요', '~이 과업의 핵심')"),
             (r"(는데|은데|한데|인데|(?<!가)운데|더라|거든|잖아)[.)]?\s*$", "colloquial ending ('-는데' and '-인데' are explanatory endings. Break the sentence and end with a nominal form)"),
             (r"(는|은|을|를|할|될|된|인|한)\s*(게|거|걸|건)(?!\s*\d)(\s|$)", "colloquial contraction ('~하는 게' → '~하는 것이' or a nominal form, '~할 거' → '~ 예정', '~하는 건' → '~은')"),
             (r"\s(듯함|듯하다|듯|셈|편|만함|터)[.)]?\s*$|(로|고|다고)\s*(봄|보임|보여짐|여겨짐)[.)]?\s*$|(?<![가-힣])(식으로|쪽으로|쪽에서)\s", "colloquialism mistaken for formal style ('~듯', '~인 셈', '~하는 편', '~로 봄', '~식으로', '~쪽'. Judge with grounds or convert to '~로 판단', '~로 확인')"),
             (r"(^|\s)(일단|약간|좀|꽤|딱|그냥|어쨌든|아무튼|나름)\s", "colloquial adverb (delete or replace with figures or criteria)"),
             (r"^```", "code block fence (formulas go in two-column tables)")]
# Design-file-only expressions. Expressions used only in the design files of pre-diagnosis and planning reports (00_진단서.md, 00_기획설계.md) and in the skill instructions
# The criterion is an expression that neither a description of an analysis method nor a paper uses. Words used as the name of an analysis method or as a term of the task field
# (가설, 진단, 핵심 질문, 이슈 트리, and so on) are needed where the method used is stated, so they are outside the targets. Row numbers of design files (Q1, H1, and so on) overlap with quarter notation, so they are outside the targets (a self-review item)
DESIGN_TERM_FAIL = [(r"뿌리 ?질문|(지지|반증) ?조건|(목표 ?설정|갭 ?분석) ?계통", "design-file-only expression (an expression used only in the diagnosis file and the planning design. State the actual content there, such as the content of the question, the data confirmed, or the order of analysis)")]
# FAIL lists added to the tone check per type. A type without a list (proposal, R&D plan) applies TONE_FAIL and FRAMEWORK_FAIL only
TONE_FAIL_BY_KIND = {"report": DESIGN_TERM_FAIL, "plan": DESIGN_TERM_FAIL}
# Periods on hierarchy lines. One sentence per level item. Joining two sentences with a period or ending a line with a period is judged FAIL
# Targets are □, ❍(-), evidence (+), and ※ lines and summary box directive lines. Table cells, footnotes, source lines, and captions are excluded because dates and bibliographic notation use periods
HIER_LINE_RE = re.compile(r"^\s*(□|[-+*]\s|※)")
PERIOD_EXEMPT_RE = re.compile(r"^\s*(\[\^|※\s*출처|출처\s*[:：]|<표>|!\[)")
PERIOD_MID_RE = re.compile(r"[가-힣)\]\"”'’%]\.\s+[가-힣(A-Za-z\d]")   # the form "확정. 이후". Decimal points (3.5) and URLs are excluded
PERIOD_END_RE = re.compile(r"[가-힣)\]\"”'’%]\.\s*$")
# colloquial dependent nouns (듯, 셈, 편, 터, 만함) require a preceding space. Prevents conflicts with nominal endings such as "개편", "재편", "데이터", "센터"
TONE_WARN = [(r"(최대|최초|유일|최고|최상)의?\s", "superlative assertion. Check the comparison grounds"),
             (r"\bRFP\b|제안요청서|과업지시서", "RFP mention. Outside the header of the requirement quick-reference table, describe engagement content. If an organization must be named, use its real name"),
             (r"(획기적|혁신적|선도적|압도적|진정한)", "exaggerating modifier"),
             (r"판정", "판정 (ruling). Replace with the actual act such as 검토, 확인, 결정")]
# Agency naming verdict. Why: '발주처' is a working term the proposer side uses for the counterpart. Carried into manuscripts it makes supplier-view sentences that set the reader as a third party, so the real name is prompted
CLIENT_TERM = r"발주\s?(처|기관|부서)"
CLIENT_SUBJECT_RE = re.compile(CLIENT_TERM + r"(는|은|가|이|에서는|께서는)(?![가-힣])")
CLIENT_TERM_RE = re.compile(CLIENT_TERM)
# column names of track record tables are conventional notation for the contract counterpart of past engagements, so they are excluded from the verdict
CLIENT_HEADER_CELL_RE = re.compile(r"\|\s*" + CLIENT_TERM + r"\s*(?=\|)")
CLIENT_SLOT_RE = re.compile(r"\[기관명\]")
CLIENT_SUBJECT_LABEL = "client as subject (delete the subject and write target and state in the predicate. If a reference is needed, the real name from the Agency Naming section of 00_제안전략서.md)"
CLIENT_TERM_LABEL = "leftover '발주처' naming. Write the organization's real name (Agency Naming section of 00_제안전략서.md)"
CLIENT_SLOT_LABEL = "leftover agency naming slot (replace with the notation of the Agency Naming section of 00_제안전략서.md)"
SUM_LABEL_RE = re.compile(r"^\s*(합\s*계|계|총\s*계|소\s*계)\s*$")
SUM_SUFFIX_RE = re.compile(r"^.*\s(합\s*계|계|총\s*계|소\s*계)\s*$")   # total names with leading words such as "1차년도 계" and "단계 소계". They can be item names such as "자본 총계", so a mismatch is handled as a warning
NUM_CELL_RE = re.compile(r"^[\d,]+(\.\d+)?%?$")
# Headers of ratio columns (도입률, 증가율, 구성비, and so on). Why: a ratio in the total row is recalculated on the totals, so it is not compared with the sum of the items
RATIO_HEADER_RE = re.compile(r"(비율|비중|구성비|점유율|[률율]\s*(\(|$)|%)")
STAGES = ["strategy", "rfp", "ledger", "core", "common", "check", "build"]
CHECK_NAMES = ("rfp", "density", "volume", "wording", "tone", "numbers", "fill")   # names of the individual checks (targets of check all --skip)
# check all targets per type. Density (per Task) and common part substitution are proposal-only
# The dictionary term appearance check of wording applies only to types with a key wording dictionary (proposal, R&D plan). Types without one (pre-diagnosis report, planning report) check prohibited expressions and sentence warnings only
CHECKS_BY_KIND = {"proposal": ("rfp", "density", "volume", "wording", "tone", "numbers", "fill"),
                  "report": ("rfp", "volume", "wording", "tone", "numbers", "fill"),
                  "plan": ("volume", "wording", "tone", "numbers", "fill"),
                  # R&D plan: requirement item placement is compared with section numbers of the project design file. Volume follows the planning report way (goal and schedule sections are table-centered). Wording and tone use the key wording dictionary of the project design file as the source
                  "rnd": ("rfp", "volume", "wording", "tone", "numbers", "fill")}   # fill for types other than proposals only warns on leftover [확인]
# check tone whitelist sources. The key wording dictionary (00_제안전략서.md) and the Module and Task names of the module overview table (02_모듈총괄표.md).
# Original RFP terms and framework names the user confirmed are not tone verdict targets. Fixed in state.json at the first check tone to block later arbitrary additions
# The module overview table is a step 2 design output like 02_섹션대장 and 02_스토리라인, so it sits at the workspace root.
# Why: as a numbered file inside 원고/, the table's position would be tied to file name order and fall under an earlier chapter (proposer general status, and so on) in a specified TOC.
# The table's position is set by the insertion directive line `(삽입: 모듈총괄표)` in the manuscript, and build turns it into the table when merging. The table has one original
F_MODULE_TABLE = "02_모듈총괄표.md"
MODULE_TABLE_SUFFIX = "모듈총괄표.md"   # identifying suffix for compatibility with workspaces of the old method (원고/50_모듈총괄표.md)
INSERT_MODULE_RE = re.compile(r"^\(\s*삽입\s*[:：]\s*모듈총괄표\s*\)$")
WHITELIST_MASK = "◇"
WHITELIST_MIN_LEN = 4   # masking 2-3 character common nouns ("조사", "매핑") hides other verdicts such as "조사형", so they are excluded
# Citation entries. The organization, author and material names of works cited in source lines and footnote definitions keep their published wording, so the tone, vocabulary and figure-notation checks mask them
# The format is the source notation of the Manuscript Hierarchy section of SKILL.md, `organization or author (year), material name`. An entry divided by the source separator (lib.SOURCE_SEP) is a citation as a whole when it starts in this format
# Why per entry: excluding a whole source line or footnote definition leaves commentary written on the same line outside the checks. An entry that does not fit the format is read as commentary and checked as is
CITATION_ENTRY_RE = re.compile(r"\s*\S.*?[(（]\s*\d{4}\s*[)）]\s*,\s*\S")
CITATION_MASK = "◆"
# Sentence warnings (SENTENCE_WARN labels) that also apply to citation entries. Punctuation can be replaced without changing the words that identify the work
CITATION_CHECKED = ("em dash",)
# Guidance appended to findings from source lines and footnote definitions. Why: it steers the fix to the format or the commentary and away from shortening or rewording the cited work
CITATION_HINT = " (source line or footnote definition. For a cited work, write it as 'organization or author (year), material name' and keep the organization name and the material name as published. For commentary, fix the flagged wording)"
TABLE_SEP_RE = lib.TABLE_SEP_RE
Element = lib.Element


# ═══════════════════════════════════════════════════════════════════════
# 1. Manuscript parsing: adds only Module/Task bands on top of the typesetter's parser
# ═══════════════════════════════════════════════════════════════════════
def parse_markdown(path: str) -> tuple[list[Element], dict[str, str]]:
    """Put proposal notation on top of lib.parse_markdown.
    - `(폭: ...)`, `(장표: ...)`, `(쪽 경계: ...)`, `(강조: ...)`, `(도식: 상자)`, `(머리글: 없음)`, and `(표 번호: 제외)` directive lines are stripped before passing to the lib parser and recorded against the next table's sequence (so caption attachment does not break even when placed between caption and table)
    - `Module 1. title` and `Task 1-1. title` lines are turned into band elements
    - `(요약 상자: sentence)` directive lines are turned into summary elements, and consecutive summary lines are gathered into one element (one box)"""
    raw = pathlib.Path(path).read_text(encoding="utf-8").split("\n")
    kept, specs, longs, splits, emphs, diagrams, headless, uncounted, table_idx, in_table = [], {}, {}, {}, {}, set(), set(), set(), 0, False
    for ln in raw:
        st = ln.strip()
        if (m := WIDTH_SPEC_RE.match(st)):
            specs[table_idx] = m.group(1)
            continue
        if (m := LONG_SPEC_RE.match(st)):
            longs[table_idx] = (m.group(1), int(m.group(2)) if m.group(2) else None)
            continue
        if (m := PAGE_SPLIT_SPEC_RE.match(st)):
            splits[table_idx] = m.group(1)
            continue
        if (m := EMPHASIS_LINE_RE.match(st)):
            emphs[table_idx] = m.group(1)
            continue
        if DIAGRAM_SPEC_RE.match(st):
            diagrams.add(table_idx)
            continue
        if HEADLESS_SPEC_RE.match(st):
            headless.add(table_idx)
            continue
        if UNCOUNTED_SPEC_RE.match(st):
            uncounted.add(table_idx)
            continue
        is_row = st.startswith("|")
        if is_row and not in_table:
            table_idx += 1
        in_table = is_row
        kept.append(ln)
    src = path
    if specs or longs or splits or emphs or diagrams or headless or uncounted:  # image relative paths are based on the manuscript folder, so a temporary copy is placed in the same folder
        src = os.path.join(os.path.dirname(os.path.abspath(path)), f".{os.path.basename(path)}.tmp")
        pathlib.Path(src).write_text("\n".join(kept), encoding="utf-8")
    try:
        elems, footnotes = lib.parse_markdown(src)
    finally:
        if src != path and os.path.exists(src):
            os.remove(src)
    ti = 0
    for e in elems:
        if e.kind == "table":
            if ti in specs:
                e.data["width_spec"] = specs[ti]
            if ti in longs:
                e.data["long_spec"] = longs[ti]
            if ti in splits:
                e.data["pagesplit"] = splits[ti]
            if ti in emphs:
                e.data["emphasis"] = emphs[ti]
            if ti in diagrams:
                lib.mark_diagram(e)
            if ti in headless:
                lib.mark_headless(e)
            if ti in uncounted:
                e.data["uncounted"] = True
            ti += 1
        elif e.kind in ("circle", "square") and (m := TASK_BAND_RE.match(e.text)):
            e.kind = "band"
            e.data["kind"] = "module" if m.group(1).lower() == "module" else "task"
    return merge_summary_lines(elems), footnotes


def merge_summary_lines(elems: list[Element]) -> list[Element]:
    """Turn summary box directive lines into summary elements and add consecutive summary lines to the lines of the element before them. A directive line without a sentence is dropped.
    The typesetting adjustment each summary line received goes into fits in line order (one summary line is one element for an adjustment line).
    Why after the parser: the lib parser reads this directive line as a ○ statement, so the element kind is changed at this layer, as with bands"""
    out: list[Element] = []
    for e in elems:
        if e.kind == "circle" and (m := EMPHASIS_SENTENCE_RE.match(e.text)):   # an emphasis sentence directive line is one box that holds one sentence. It is not merged with adjacent summary lines
            if m.group(1):
                e.kind, e.text = "summary", m.group(1)
                e.data["lines"], e.data["fits"], e.data["emphasis"] = [m.group(1)], [e.data.get("fit")], True
                out.append(e)
            continue
        if e.kind == "circle" and (m := SUMMARY_LINE_RE.match(e.text)):
            line = m.group(1)
            if not line:
                continue
            if out and out[-1].kind == "summary" and not out[-1].data.get("emphasis"):
                out[-1].data["lines"].append(line)
                out[-1].data["fits"].append(e.data.get("fit"))
                if e.data.get("fit_issues"):
                    out[-1].data.setdefault("fit_issues", []).extend(e.data["fit_issues"])
                continue
            e.kind, e.text = "summary", line
            e.data["lines"], e.data["fits"] = [line], [e.data.get("fit")]
        out.append(e)
    return out


def summary_plain(line: str) -> tuple[str, int]:
    """The characters of a summary line without emphasis and script notation, and the number of footnote citations. A summary box holds plain characters only"""
    segs = lib.inline_segments(line)
    return "".join(seg for kind, seg in segs if kind != "footnote"), sum(kind == "footnote" for kind, _ in segs)


def parse_for_check(path: str) -> tuple[list[Element], dict[str, str]]:
    """The element list for checks. Restores the escape placeholder characters in element text so that they do not reach check messages (checks do not typeset)"""
    elems, footnotes = parse_markdown(path)
    for e in elems:
        e.text = lib.release_escapes(e.text)
    return elems, footnotes


def table_title(e: Element) -> str:
    """Name that points to a table in WARN and INFO lines (caption text, '-' without a caption)"""
    return lib.release_escapes(e.text) or "-"


def width_spec_values(spec: str) -> list[str] | None:
    """List of value strings if the value of a table width directive is a list of column width values, None if it is a group name"""
    parts = [x for x in WIDTH_VALUE_SEP_RE.split(spec.strip()) if x]
    return parts if parts and all(WIDTH_VALUE_RE.fullmatch(x) for x in parts) else None


def width_pct(w: float, max_w: int) -> float:
    """A width (HWPUNIT) in the unit of column width values (% of the table width cap)"""
    return round(w * WIDTH_PCT_MAX / max_w, WIDTH_PCT_DIGITS)


def pct_text(values: list[float]) -> str:
    """A list of % values as a string that can be copied into a directive line as it is ('9.18, 12.98')"""
    return ", ".join(f"{v:.{WIDTH_PCT_DIGITS}f}" for v in values)


def one_char_width(fit: dict | None) -> int:
    """Cell width that holds one Hangul character. Tables with a typesetting adjustment of font size, glyph ratio or cell margin reflect those values"""
    margin = lib.fit_cell_margin(fit)
    return round(margin[0] + margin[1] + 2 * lib.CELL_UNIT_W * lib.fit_char_scale(fit) * lib.fit_size_scale(10.0, fit))


def narrow_cell_pct(values: list[float], rows: list[list[str]], max_w: int, min_w: int = WIDTH_ONE_CHAR_W) -> float | None:
    """Width (%) of a cell narrower than the width that holds one Hangul character. Merged cells count by their combined width. None when there is no such cell.
    Why: tables transcribed from forms keep narrow columns that align cell boundaries, and those columns are used only as parts of merged cells. Checking column by column would reject the width directive of such tables"""
    for row in rows:
        c = 0
        while c < len(values):
            end = c
            while end + 1 < len(values) and end + 1 < len(row) and row[end + 1].strip() == "<":
                end += 1
            if not (c < len(row) and row[c].strip() == "^" and end > c):   # lower rows of a rectangular merge are checked at the anchor row
                pct = sum(values[c:end + 1])
                if max_w * pct / WIDTH_PCT_MAX < min_w:
                    return pct
            c = end + 1
    return None


def spec_col_widths(parts: list[str], ncol: int, max_w: int, title: str, report=print, rows: list[list[str]] | None = None,
                    fit: dict | None = None) -> list[int] | None:
    """Turn a column width value directive ((폭: 15, 20, 25)) into column widths. Each value is the width of one column (% of the table width cap) and the sum of the values is the table width.
    Why: a given value must become the size of the column as it is, so that columns with the same value are typeset at the same width in different tables. The given values are used as they are, regardless of the table width floor.
    If the values do not fit, report a WARN and return None so that the table is typeset by per-table calculation"""
    spec = ", ".join(parts)
    if any(x.endswith("%") for x in parts):
        report(f"WARN: table '{title}' (폭: {spec}) has a % value, which is not read. Give each column its width as % of the table width cap. Typeset by per-table calculation")
        return None
    values = [float(x) for x in parts]
    if len(values) != ncol:
        report(f"WARN: table '{title}' has {len(values)} column width values for {ncol} columns. Typeset by per-table calculation")
        return None
    narrow_pct = narrow_cell_pct(values, rows, max_w, one_char_width(fit)) if rows else None
    narrow = [narrow_pct] if narrow_pct is not None else [] if rows else [v for v in values if max_w * v / WIDTH_PCT_MAX < WIDTH_ONE_CHAR_W]
    if narrow:
        report(f"WARN: table '{title}' column width value {narrow[0]:g}% is narrower than the width that holds one Hangul character, {pct_text([width_pct(WIDTH_ONE_CHAR_W, max_w)])}%. "
               "Typeset by per-table calculation. Each value is the width of one column (% of the table width cap) and the sum of the values is the table width")
        return None
    total = sum(values)
    if total > WIDTH_PCT_MAX + WIDTH_PCT_TOL:
        report(f"WARN: table '{title}' column widths sum to {total:g}%, over {WIDTH_PCT_MAX}%. Typeset by per-table calculation")
        return None
    # Round each column on its own. Collecting the remainder in one column would give columns with the same value different widths. The error of the sum stays within half the column count in HWPUNIT
    return [round(max_w * v / WIDTH_PCT_MAX) for v in values]


def estimate_table_lines(rows: list[list[str]]) -> int:
    """Approximate the table height in lines. Column widths are allocated in proportion to each column's maximum weighted length, and cell line counts sum the folded lines of each <br> segment."""
    ncol = max(len(r) for r in rows)
    need = [0] * ncol
    for r in rows:
        for c, v in enumerate(r):
            need[c] = max(need[c], max((lib._weighted_len(s.strip()) for s in v.split("<br>")), default=0), 4)
    total = sum(need) or 1
    caps = [max(6, TABLE_LINE_UNITS * n // total) for n in need]
    lines = 0
    for r in rows:
        row_lines = 1
        for c, v in enumerate(r):
            segs = [s.strip() for s in v.split("<br>")] or [""]
            row_lines = max(row_lines, sum(max(1, -(-lib._weighted_len(s) // caps[c])) for s in segs))
        lines += row_lines
    return lines


def attached_row_lines(table: Element, after: list[Element], source_layout: str) -> int:
    """Estimated line count of the transparent rows attached to a table (unit row, source rows, ※ note rows). Counts the unit, source and note lines right after the table, the same range the typesetter attaches.
    A transparent row spans the whole table width, so one line holds TABLE_LINE_UNITS. A source line is split by the source line layout (source_layout) and each split line adds its wrapped line count.
    Why: transparent rows are placed as one object with the table, so they count toward the table height when judging whether it may run past one page"""
    has_unit = bool(table.data.get("unit"))
    texts = []
    for nx in after:
        if nx.kind in ("note", "source"):
            if nx.kind == "source" or lib.SOURCE_RE.match(nx.text):
                texts.append(lib.row_breaks(lib.source_text(nx.text, source_layout)))
            else:
                texts.append(NOTE_PREFIX + lib.row_breaks(nx.text))
        elif nx.kind == "unit" and not has_unit:   # as in typesetting, only one unit line attaches to the table
            has_unit = True
        else:
            break
    folded = sum(max(1, -(-lib._weighted_len(ln.strip()) // TABLE_LINE_UNITS)) for t in texts for ln in t.split("\n"))
    return int(has_unit) + folded


def lint(elems: list[Element], long_table: str | None = None, cell_break: bool = False,
         source_layout: str = lib.DEFAULT_SOURCE_LAYOUT) -> list[str]:
    out = lib.lint(elems, long_table) + lib.lint_counts(elems) if hasattr(lib, "lint_counts") else lib.lint(elems, long_table)
    for e in elems:
        if e.kind == "summary" and (dropped := sum(summary_plain(ln)[1] for ln in e.data["lines"])):
            out.append(f"[summary box footnote] {dropped} footnote citation(s) in the box '{e.text[:24]}' are left out of typesetting. Put the source on the evidence paragraph of the summarized body text")
    strong = [e for e in elems if e.kind == "summary" and e.data.get("emphasis")]
    for e in strong:
        out.append("[Emphasis sentence] emphasis sentence applied: '{text}'. Use an emphasis sentence only in work where the user chose it in the kickoff questions, on a sentence set as a hero element".format(text=e.text[:24]))
    if len(strong) > EMPHASIS_SENTENCE_NOTICE:
        out.append("[Emphasis sentence] {n} emphasis sentences. Compare with the hero element table whether the count fits the number of hero elements (1-3 or so for a document of 30-50 pages) and the volume of the document".format(n=len(strong)))
    for idx, e in enumerate(elems):
        if e.kind != "table" or e.data.get("long_spec"):
            continue
        if lib.table_page_split(e, False, cell_break):   # a table divided at page boundaries is placed across pages even when it runs past one page, so it gets no notice
            continue
        rows = e.data.get("rows") or []
        est = estimate_table_lines(rows) + attached_row_lines(e, elems[idx + 1:], source_layout)
        if est >= TABLE_PAGE_LINES and len(rows) <= lib.LONG_TABLE_ROWS:
            out.append(f"[long table HITL] '{e.text[:24]}' {len(rows)} rows estimated at {est} lines: may run past one page. Ask the user to choose (장표: engine) treat-as-character off or (장표: split N) physical split")
    return [lib.release_escapes(s) for s in out]


# ═══════════════════════════════════════════════════════════════════════
# 2. Typesetting: format-agnostic judgments (ProposalLayout) and writers per format (ProposalBuilder for hwpx, ProposalDocxBuilder for docx)
# ═══════════════════════════════════════════════════════════════════════
def advance_heading(n: dict, page_break: str, level: int) -> bool:
    """Advances the heading numbers and returns whether a new page starts before this heading. Shared by typesetting (ProposalLayout.heading) and part splitting (page_parts)
    Why one function: the boundaries of the part list and the page breaks of the output come from the same rule"""
    if level == 1:
        n.update(chapter=n["chapter"] + 1, section=0, subsection=0, ganada=0)
        # the document's first chapter gets no page break. The same for partial manuscripts whose chapter number is not 1 (--chapter-start)
        brk = page_break in ("chapter", "section") and n.get("chapters_done", 0) > 0
        n["chapters_done"] = n.get("chapters_done", 0) + 1
        return brk
    if level == 2:
        n.update(section=n["section"] + 1, subsection=0, ganada=0)
        brk = page_break == "section" and not (n["section"] == 1 and n["chapter"] > 0) and n["total_section"] > 0
        n["total_section"] += 1
        return brk
    if level == 3:
        n.update(subsection=n["subsection"] + 1, ganada=0)
    else:
        n["ganada"] += 1
    return False


@dataclass
class Part:
    """A part: the elements from one new-page start up to the next. Its page layout is independent of the parts around it"""
    start: int        # index of the first element
    end: int          # index after the last element
    title: str        # manuscript notation of the first element, shown in the part list
    counters: dict    # heading numbers just before the first element (the writer's n)


def page_parts(elems: list[Element], page_break: str, divider: bool, chapter_start: int) -> list[Part]:
    """Splits the manuscript elements into parts. A part starts at a heading that sets a new page, at a chapter heading of a document with divider pages, and at the element after a page break line"""
    n = {"chapter": chapter_start - 1, "section": 0, "subsection": 0, "ganada": 0, "total_section": 0}
    parts, after_break = [], False
    for i, e in enumerate(elems):
        before = dict(n)
        heading_break = e.kind == "heading" and (advance_heading(n, page_break, e.level) or (divider and e.level == 1))
        if e.kind == "pagebreak":   # a page break line stays at the end of the part before it; the next element starts a new part
            after_break = bool(parts)
            continue
        if not parts or heading_break or after_break:
            if parts:
                parts[-1].end = i
            mark = "#" * e.level + " " if e.kind == "heading" else ""
            parts.append(Part(i, len(elems), (mark + (e.text or e.kind).split("\n")[0])[:PART_TITLE_CHARS], before))
        after_break = False
    return parts


@dataclass
class PartFrame:
    """The conditions around a part build. The writers use it to typeset the part at the same position, with the same numbers and the same page-break conditions as in the full document
    Why guide pages: in the full document the first element of a part comes right after a page break and the page break of the next part follows its last element
    Renderers treat the first paragraph and the end of a document in their own ways, so a page that holds only a guide paragraph goes before and after the part, which puts the part between real page breaks"""
    span: tuple[int, int]   # element range to typeset (index of the first element, index after the last)
    counters: dict | None   # heading numbers just before the first element of the part. None for the first part of the document
    notes: int              # number of footnotes the elements before the part leave in the document
    lead: str | None        # text of the guide page before the part. None for the first part (the start of the document in the full document too)
    trail: str | None       # text of the guide page after the part. None for the last part (the end of the document in the full document too)


def notes_before(elems: list[Element], footnotes: dict, notes: lib.NoteRegistry) -> int:
    """Number of footnotes the elements before a part leave in the document. Footnote citations go into a NoteRegistry in the same order as the element loop of the writers (ProposalLayout.build)
    Why: the digit count of a footnote number moves line breaks, so the footnote numbers of a part file start at the same number as in the full document
    Footnotes left out by same-page duplicate removal depend on the page layout and are not counted"""
    count, has_para, skip = 0, False, 0
    for idx, e in enumerate(elems):
        if skip:
            skip -= 1
            continue
        if e.kind in ("table", "image"):   # the note, source and unit lines right after become bottom rows of the block, not footnotes
            has_unit = bool(e.data.get("unit"))
            for nx in elems[idx + 1:]:
                if nx.kind == "unit" and e.kind == "table" and not has_unit:
                    has_unit = True
                elif nx.kind not in ("note", "source"):
                    break
                skip += 1
        kind = "source" if e.kind == "note" and lib.SOURCE_RE.match(e.text) else e.kind
        notes.enter(kind, e.level)
        texts = []
        if kind in BODY_KINDS or (kind == "source" and not has_para):   # citations in a body paragraph. A source line without a paragraph before it is a note paragraph
            texts = [footnotes.get(seg, "") for seg_kind, seg in lib.inline_segments(e.text) if seg_kind == "footnote"]
            has_para = has_para or kind in BODY_KINDS
        elif kind == "source":   # a source line after body text is a footnote of the paragraph before it
            texts = [lib.source_label(" ".join(e.text.split("\n")))[1]]
        elif kind in ("heading", "band", "summary"):
            has_para = False
        for text in texts:
            if notes.resolve(text)[0] is lib.NoteAction.NEW:
                notes.remember(True)
                count += 1
    return count


def parse_part_spec(spec: str, total: int) -> tuple[int, int] | None:
    """Turns the --part value 'N' or 'N-M' into (first part number, last part number). Numbers start at 1. None for a value out of range"""
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", spec.strip())
    if not m:
        return None
    first, last = int(m.group(1)), int(m.group(2) or m.group(1))
    return (first, last) if 1 <= first <= last <= total else None


class ProposalLayout:
    """Typesetting judgments for proposals, pre-diagnosis reports, and planning reports. The hwpx and docx writers both inherit it and record the same results
    Judgment targets: heading numbers and page breaks, band composition, summary box composition, caption text and numbers, table width and long-table directives, notes below tables, element traversal
    Record functions the writers implement: para, heading_para, band_emit (records the number-cell paragraph in band_host), summary_emit, chapter_started, add_footnote,
    add_bookmark, after_table, after_image, _front_matter, set_page_number, set_header, save,
    binding_chapter_start, binding_anchor, binding_divider_end (binding page alignment)"""
    caption_uncounted = False   # whether the table being written is a (표 번호: 제외) table. The writer turns it on only while it writes the table caption

    def _cell_line_role(self, line: str) -> str | None:
        """A cell line with only one symbol (○ in a comparison matrix, and so on) is not treated as a bullet.
        Why: lib judges lines starting with ○ as cell bullets, removes the symbol, and applies the bullet style. Size and alignment then mismatched ● and ◐."""
        if len(line.strip()) <= 1:
            return None
        return super()._cell_line_role(line)

    def heading(self, level: int, text: str):
        """Roman chapters (Ⅰ.), Arabic sections (1.), 가나다 subsections (가.), items (1)). Numbers are written in the body and outline numbers are turned off.
        The report profile uses 제1장, 1.1, 1.1.1, 가. The profile sets the format strings"""
        text = lib.NUM_PREFIX_RE.sub("", text).strip()
        role = ("chapter", "section", "subsection", "ganada")[level - 1]
        pt = None
        if advance_heading(self.n, self.page_break, level):
            self.pending_break = True
        if level == 1:
            c = self.n["chapter"]
            label = self.p["chapter_format"].format(n=c, r=ROMAN[(c - 1) % len(ROMAN)], t=text)
            pt = self.p.get("chapter_pt")
        elif level == 2:
            label = self.p["section_format"].format(c=max(self.n["chapter"], 1), s=self.n["section"], t=text)
            pt = self.p.get("section_pt")
        elif level == 3:
            ss = self.n["subsection"]
            label = self.p["subsection_format"].format(c=max(self.n["chapter"], 1), s=max(self.n["section"], 1), ss=ss, g=lib.letter_label(ss), t=text)
            pt = self.p.get("subsection_pt")
        else:
            i = self.n["ganada"]
            label = self.p.get("item_format", "{g} {t}").format(i=i, g=lib.letter_label(i), t=text)
        if level == 1:  # chapter titles are bands like Module and Task. The label is recorded as is for the TOC text
            self.cap_n = {"TABLE": 0, "PICTURE": 0}
            band_label = self.p.get("chapter_label", "{r}").format(n=c, r=ROMAN[(c - 1) % len(ROMAN)])
            if getattr(self, "divider", False):  # divider page: a page holding only the chapter title. The body starts from the first section on the next page
                self.pending_break = False
                p = self.divider_emit(self.band_spec(lib.Element("band", label, data={"kind": "divider", "label": band_label, "title": text})),
                                      new_page=self._body_started)
                self.toc_mark("chapter", label, self.band_host)
                self.after_block = True
                self.pending_break = True
                if self.binding:   # binding page alignment: the even page after the divider stays blank and the chapter body starts on an odd page
                    self.binding_divider_end()
            else:
                aligned = self.binding and self.pending_break   # binding page alignment: a chapter that starts a new page starts on an odd page
                if aligned:
                    self.binding_chapter_start()
                p = self.band(lib.Element("band", label, data={"kind": "chapter", "label": band_label, "title": text}))
                if aligned:
                    self.binding_anchor(p)
        else:
            p = self.heading_para(role, label, pt)
            self.toc_mark(role, label, p)
        if level == 1:
            self.chapter_started(p)

    def band_spec(self, e: Element) -> dict:
        """Width and height of the one-row, three-cell band (number cell, empty cell, title cell), and per cell (text, size, text color, alignment, fill, border)"""
        kind = e.data["kind"]
        label, title = e.data.get("label"), e.data.get("title")
        if label is None:  # separate the number and title from a Module or Task manuscript line
            m = TASK_BAND_RE.match(e.text)
            label, title = (f"{m.group(1)} {m.group(2).rstrip('.')}", m.group(3).strip()) if m else ("", e.text)
        st = {**BAND_STYLE[kind], **(self.p.get("chapter_band", {}) if kind == "chapter" else {})}
        color = {**THEMES[getattr(self, "theme", DEFAULT_THEME)], "white": "#FFFFFF"}.get
        return {"widths": [st["label_w"], BAND_GAP_W, self.table_max_w - st["label_w"] - BAND_GAP_W],
                "height": int(lib.ROW_BASE_H * st["rows"]),
                "cells": [(label, st["label_pt"], color(st["label_color"]), "CENTER",
                           color(st["fill"]) if st["fill"] else None, color(st["border"]) if st["border"] else None),
                          ("", st["title_pt"], "#000000", "LEFT", None, None),
                          (title, st["title_pt"], "#000000", "LEFT", None, None)]}

    def band(self, e: Element):
        """Place a chapter, Module, or Task title as a one-row, three-cell table. Returns the paragraph holding the band (or the first paragraph) for restarting the chapter's caption numbers.
        The TOC bookmark goes in the number-cell paragraph (band_host). Why: in the paragraph holding the band table, moving the band would require moving the bookmark control code separately"""
        p = self.band_emit(self.band_spec(e))
        self.toc_mark(e.data["kind"], e.text.strip(), self.band_host)
        self.after_block = True
        return p

    def summary_spec(self, e: Element) -> dict:
        """Width, lines, per-line typesetting adjustments, fill, rules, inner margins, and style role of the one-row, one-cell summary box"""
        theme = THEMES[getattr(self, "theme", DEFAULT_THEME)]
        role = SUMMARY_ROLE if self.p.get(SUMMARY_ROLE) else SUMMARY_FALLBACK_ROLE
        mark = "" if role == SUMMARY_ROLE else SUMMARY_MARK + " "   # a form without the summary style gets the symbol as body text
        return {"width": self.table_max_w, "lines": [mark + summary_plain(ln)[0] for ln in e.data["lines"]], "role": role,
                "fits": e.data["fits"],
                "fill": theme[SUMMARY_STYLE["fill"]], "border": theme[SUMMARY_STYLE["border"]],
                "sides": list(SUMMARY_STYLE["sides"]), "margin": SUMMARY_CELL_MARGIN}

    def emphasis_spec(self, e: Element) -> dict:
        """Emphasis sentence box: one conclusion sentence typeset with a dedicated symbol and bold text in a pale gray box. It uses the same one-row one-cell table as the summary box, with a different symbol, fill, and lines so that it reads apart from the summary box"""
        role = EMPHASIS_ROLE if self.p.get(EMPHASIS_ROLE) else SUMMARY_FALLBACK_ROLE
        return {"width": self.table_max_w, "lines": [EMPHASIS_MARK + "\t" + summary_plain(ln)[0] for ln in e.data["lines"]], "role": role,
                "fits": e.data["fits"], "fill": lib.EMPHASIS_FILL, "border": lib.EMPHASIS_FILL, "sides": [], "margin": SUMMARY_CELL_MARGIN,
                "hang": EMPHASIS_HANG}

    def summary(self, e: Element):
        """Place consecutive summary lines in a one-row, one-cell box"""
        self.summary_emit(self.emphasis_spec(e) if e.data.get("emphasis") else self.summary_spec(e))
        self.after_block = True

    def caption_label(self, kind: str, text: str) -> dict:
        """Caption text. Unnumbered profiles use <title> for tables and [title] for figures. Numbered profiles use <표 1-3> title and [그림 1-3] title
        Returns: open (before the number), num (the number, None if absent), close (after the number), text (the whole). Writers register numbered captions in the list of tables and list of figures through mark_caption
        The word and brackets are the caption labels (hwpx_report.py LABEL_DEFAULTS)"""
        prefix = self.p.get("caption_prefix")
        cap = lib.label("caption.table" if kind == "TABLE" else "caption.figure")
        if prefix is None or self.caption_uncounted:   # a (표 번호: 제외) table takes an unnumbered caption in a numbered caption profile too
            label = f"{cap['open']}{text}{cap['close']}"
            return {"open": label, "num": None, "close": "", "text": label}
        self.cap_n[kind] = self.cap_n.get(kind, 0) + 1
        num = self.cap_n[kind]
        open_b, close_b = f"{cap['open']}{cap['label']} ", f"{cap['close']} "
        head = open_b + prefix.format(c=max(self.n["chapter"], 1))
        full = f"{head}{num}{close_b}{text}"
        return {"open": head, "num": num, "close": close_b + text, "text": full}

    def unify_table_widths(self, elems: list[Element]):
        """Turn table width directives into column widths. A directive is a `(폭: ...)` line in the manuscript that the model sets qualitatively after checking whether a layout repeats.
        (폭: group name) tables with the same group name share a width computed once over all rows of the group (based on the largest needed width, so narrow widths do not propagate)
        (폭: 15, 20, 25) each value is the width of one column (% of the table width cap). The sum of the values is the table width (spec_col_widths)
        Tables without a directive are computed per table by the lib rules. Only with `--unify auto` are tables with the same header or first-column labels grouped automatically
        Why manual first: which tables share a layout is a document design judgment, and machine judgment creates mistakes."""
        tables = [e for e in elems if e.kind == "table" and e.data.get("rows")]
        report = self.width_report()
        groups: dict[tuple, list[Element]] = {}
        for e in tables:
            spec = e.data.get("width_spec")
            if not spec:
                continue
            parts = width_spec_values(spec)
            if parts:
                ncol = max(len(r) for r in e.data["rows"])
                widths = spec_col_widths(parts, ncol, self.table_max_w, table_title(e), report, e.data["rows"], e.data.get("fit"))
                if widths:
                    e.data["col_widths"] = widths
            else:
                groups.setdefault(("G", spec), []).append(e)
        if getattr(self, "unify_mode", "manual") == "auto":
            def header_key(e): return ("H", tuple(c.strip() for c in e.data["rows"][0]))
            def label_key(e): return ("L", len(e.data["rows"][0]), tuple(r[0].strip() for r in e.data["rows"] if r))
            from collections import Counter
            free = [e for e in tables if not e.data.get("width_spec")]
            hc, lc = Counter(header_key(e) for e in free), Counter(label_key(e) for e in free)
            for e in free:
                if hc[header_key(e)] >= 2:
                    groups.setdefault(header_key(e), []).append(e)
                elif lc[label_key(e)] >= 2:
                    groups.setdefault(label_key(e), []).append(e)
        for key, group in groups.items():
            # tables with a different column count (module overview tables of modules with different Task counts, and so on) are unified with tables of the same column count
            by_ncol: dict[int, list] = {}
            for t in group:
                by_ncol.setdefault(len(t.data["rows"][0]), []).append(t)
            for sub in by_ncol.values():
                widths = lib.calc_col_widths([r for t in sub for r in t.data["rows"]], self.table_max_w)
                for t in sub:
                    t.data["col_widths"] = widths

    def width_report(self):
        """Print function for column width WARN and INFO lines. Column widths do not depend on the output format, so when both formats are produced only the first format prints"""
        return print if getattr(self, "report_widths", True) else (lambda *_: None)

    def report_table_widths(self, elems: list[Element]):
        """Report the current width and the no-wrap width of tables with a table width directive and tables whose cells wrap as INFO (% of the table width cap).
        Why: column width values are set from these numbers instead of an estimate from the rendered PNGs, which reduces tables widened more than needed.
        A physically split table shares the column widths of the whole table before the split, so the line is printed once per table before typesetting"""
        report = self.width_report()
        for e in elems:
            if e.kind != "table" or not e.data.get("rows"):
                continue
            rows, max_w = e.data["rows"], self.table_max_w
            widths = e.data.get("col_widths") or lib.calc_col_widths(rows, max_w)
            nowrap = lib.one_line_col_widths(rows)
            if e.data.get("width_spec") or any(w < n for w, n in zip(widths, nowrap)):
                report(f"INFO: table '{table_title(e)}' as % of the table width cap: current {pct_text([width_pct(sum(widths), max_w)])}% "
                       f"(columns {pct_text([width_pct(w, max_w) for w in widths])}), "
                       f"no-wrap {pct_text([width_pct(sum(nowrap), max_w)])}% (columns {pct_text([width_pct(w, max_w) for w in nowrap])})")

    def table(self, e: Element):
        """Apply table width and long-table directives, then call the writer's table record"""
        forced = e.data.get("col_widths")
        original = lib.calc_col_widths
        if forced:
            lib.calc_col_widths = lambda rows, max_w: list(forced)  # use the widths set by a directive (column width values, the group's common width) instead of the lib calculation
        long_spec = e.data.get("long_spec")  # (장표: engine|split N) directive: applies long-table handling to this table only, regardless of row count
        saved_rows, saved_mode = lib.LONG_TABLE_ROWS, self.long_table_mode
        if long_spec:
            mode, chunk = long_spec
            self.long_table_mode = mode
            lib.LONG_TABLE_ROWS = 0 if mode == "engine" else (chunk or 12) + 1
        try:
            r = super().table(e)
        finally:
            lib.calc_col_widths = original
            lib.LONG_TABLE_ROWS, self.long_table_mode = saved_rows, saved_mode
        self.after_table(e)
        return r

    def image(self, e: Element):
        r = super().image(e)
        self.after_image(e)
        return r

    @staticmethod
    def special_cell(val: str) -> str | None:
        """A cell whose value is a single ■ is a period cell of the schedule chart. Conventionally the period is shown by fill instead of text. Returns the fill color"""
        return SCHEDULE_FILL if val.strip() == SCHEDULE_MARK else None

    def build(self, elems: list[Element], footnotes: dict, out: str):
        """Element traversal. Notes and source lines right after tables and figures are attached as bottom rows of the block, and source lines after body text move into a footnote of the preceding paragraph"""
        self.check_toc_styles()
        self.unify_table_widths(elems)   # width groups are computed from the tables of the whole document, so table widths of a part build match the full build
        frame = getattr(self, "part_frame", None)   # conditions around a part build (build --part, PartFrame). None for a full build
        if frame:
            elems = elems[frame.span[0]:frame.span[1]]
        self.report_table_widths(elems)
        self.last_para = None
        self._body_started = False   # whether the first body element was recorded. Used for page break decisions of divider pages
        if frame and frame.lead:   # guide page before the part. The first element of the part comes right after a page break, as in the full document
            self.n.update(frame.counters)
            self.para("body", frame.lead)
            self.pending_break = True
            self._body_started = True
        # With divider pages on, the first body page moves on to the chapter 1 divider and leaves a page with only the title line. The user did not ask for that title page, so skip it. The cover (--cover) carries the document title
        if getattr(self, "doc_title", None) and not getattr(self, "divider", False) and not (frame and frame.lead):
            self.para("doc_title", self.doc_title)
            self._body_started = True
        skip = 0
        for idx, e in enumerate(elems):
            if skip:
                skip -= 1
                continue
            if e.kind in ("table", "image"):
                srcs, consumed = [], 0
                for nx in elems[idx + 1:]:
                    if nx.kind in ("note", "source"):  # source lines as is, other notes keep the ※ marker
                        text = lib.row_breaks(lib.source_text(inline_note_footnotes(nx.text, footnotes), self.source_layout))
                        srcs.append(text if nx.kind == "source" or lib.SOURCE_RE.match(text) else NOTE_PREFIX + text)
                    elif nx.kind == "unit" and e.kind == "table" and not e.data.get("unit"):
                        e.data["unit"] = nx.text
                    else:
                        break
                    consumed += 1
                e.data["sources"] = srcs
                skip = consumed
            if e.kind == "note" and lib.SOURCE_RE.match(e.text):
                e.kind = "source"   # a `※ 출처:` line after body text is a source line too. Body sources are footnotes, so it moves like a `출처:` line
            self.notes.enter(e.kind, e.level)
            self.fit = e.data.get("fit")
            if e.kind == "source":   # a source line after body text moves into a footnote, so its lines are joined
                e.text = " ".join(e.text.split("\n"))
            if e.kind == "heading":
                self.heading(e.level, e.text)
                self.last_para = None   # cut the link so a source line after a heading or band does not become a footnote of the previous section's paragraph
            elif e.kind == "band":
                self.band(e)
                self.last_para = None
            elif e.kind == "summary":
                self.summary(e)
                self.last_para = None   # break the link so a source line after the box does not attach as a footnote to the paragraph before the box
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                self.last_para = self.para(e.kind, e.text, footnotes)
            elif e.kind == "unit":
                self.para("unit", e.text)
            elif e.kind == "source":
                if self.last_para is not None:
                    self.add_footnote(self.last_para, lib.source_label(e.text)[1])   # the footnote holds the source text without the source label (such as `출처:`), so it matches a `[^n]` footnote of the same source for merging
                else:
                    self.para("note", e.text, footnotes)
            elif e.kind == "table":
                self.table(e)
            elif e.kind == "image":
                self.image(e)
            elif e.kind == "pagebreak":
                self.pending_break = True
            if e.kind != "pagebreak":
                self._body_started = True
        self.fit = None
        if frame and frame.trail:   # guide page after the part. A page break follows the last element of the part, as in the full document
            self.pending_break = True
            self.para("body", frame.trail)
        if self.toc or self.cover or self.letter:
            self._front_matter(self.cover)
        self.set_page_number(self.page_number)
        self.set_header(self.header_spec)
        self.save(out)


class ProposalBuilder(ProposalLayout, lib.Builder):
    """hwpx writer. Judgments by ProposalLayout, recording by python-hwpx"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cap_n = {"TABLE": 0, "PICTURE": 0}
        self.pending_caption = None   # numbered caption waiting to be registered in the TOC (kind, caption_label return value, object)

    def _sized_char(self, height: int, bold: bool) -> str:
        """charPr that changes only size and weight based on the chapter style font (heading hierarchy, band text)."""
        return self._cover_char(height, bold)

    def _border_fill(self, sides: list[str], fill: str | None = None) -> str:
        """Normalize hatchColor to 6 digits in lib's border definition.
        Why: python-hwpx writes hatchColor with 8 digits (#FF000000), but files authored in 한/글 use only 6 digits. Prevents wrong fill color display."""
        bid = super()._border_fill(sides, fill)
        el = self.header.element.find(f".//{HH}borderFill[@id='{bid}']")
        if el is not None:
            HC = "{http://www.hancom.co.kr/hwpml/2011/core}"
            for wb in el.iter(f"{HC}winBrush"):
                if len(wb.get("hatchColor", "")) == 9:
                    wb.set("hatchColor", "#" + wb.get("hatchColor")[3:])
        return bid

    def attach_caption(self, holder, kind: str, text: str, side: str, width: int):
        """If caption_prefix is None, attach an unnumbered caption <title> to the object (proposal convention). If set, lib's automatically numbered caption."""
        label = self.caption_label(kind, text)
        if label["num"] is not None:
            self.pending_caption = (kind, label, holder)   # the TOC registration happens after the object is recorded (mark_pending_caption)
            return super().attach_caption(holder, kind, text, side, width)
        role = "table_title" if kind == "TABLE" else "fig_title"
        r = self.refs(role)
        # set_caption is a method outside the python-hwpx public name list. Kept because the list has no other name that creates captions
        cap = holder.set_caption("", side=side, width=width, gap=lib.CAPTION_GAP, char_pr_id_ref=r["char_pr_id_ref"])
        cp = cap.paragraphs[0]
        cp.element.set("paraPrIDRef", str(r["para_pr_id_ref"]))
        cp.element.set("styleIDRef", str(r["style"]))
        for run in [c for c in cp.element if c.tag == f"{HP}run"]:
            cp.element.remove(run)
        cp.add_run(label["text"], char_pr_id_ref=r["char_pr_id_ref"])

    def _band_char(self, height: int, color: str) -> str:
        """charPr that changes size, weight, and text color based on the chapter style font (bands only. White text for chapter bands)."""
        base = str(self.refs("chapter")["char_pr_id_ref"])

        def mod(e):
            e.set("height", str(height))
            e.set("textColor", color)
            if e.find(f"{HH}bold") is None:
                anchor = e.find(f"{HH}offset")
                e.insert(list(e).index(anchor) + 1, etree.Element(f"{HH}bold"))
        font = self.header.element.find(f".//{HH}charPr[@id='{base}']").find(f"{HH}fontRef").get("hangul")
        return self.header.ensure_char_property(
            predicate=lambda e: e.get("height") == str(height) and e.get("textColor") == color
            and e.find(f"{HH}fontRef").get("hangul") == font and e.find(f"{HH}bold") is not None,
            modifier=mod, base_char_pr_id=base).get("id")

    def heading_para(self, role: str, label: str, pt: int | None):
        p = self.para(role, label, no_heading=True)
        if pt:
            cp = self._fit_cp(self._sized_char(pt, True), self.fit)
            for run in p.element.iter(f"{HP}run"):
                run.set("charPrIDRef", cp)
        return p

    def chapter_started(self, p):
        if self.p.get("caption_prefix"):  # restart from <표 N-1> per chapter
            p.add_number_restart(kind="TABLE", number=1)
            p.add_number_restart(kind="PICTURE", number=1)

    def band_emit(self, spec: dict):
        """Put a one-row, three-cell table in the band position paragraph. Why a table: table cell fill displays more consistently across renderers than paragraph shading"""
        self.gap()
        r = self._centered_refs(BAND_POS_ROLE)
        p = self.doc.add_paragraph("", **r)
        p.page_break = self._take_break()
        t = p.add_table(1, len(spec["cells"]), width=self.table_max_w)
        t.element.set("numberingType", "NONE")  # bands are excluded from the table number count (prevents contaminating automatic caption numbers)
        t.set_column_widths(spec["widths"])
        ref = self.refs("band_cell")
        height = spec["height"]
        empty = self._band_fill(None, None)
        fills = [self._band_fill(fill, border) if (fill or border) or ci == 0 else empty
                 for ci, (_, _, _, _, fill, border) in enumerate(spec["cells"])]
        for ci, (text, pt, color, align, _, _) in enumerate(spec["cells"]):
            t.set_cell_text(0, ci, text)
            cell = t.cell(0, ci)
            cp = self._band_char(pt, color)
            for pe in cell.element.iter(f"{HP}p"):
                pe.set("paraPrIDRef", self._aligned_pp(str(ref["para_pr_id_ref"]), align))
                pe.set("styleIDRef", str(ref["style"]))
                for run in pe.iter(f"{HP}run"):
                    run.set("charPrIDRef", cp)
            cell.element.set("borderFillIDRef", fills[ci])
            cell.set_size(height=height)
            sub = cell.element.find(f"{HP}subList")
            if sub is not None:
                sub.set("vertAlign", "CENTER")
            if ci == 0:
                self.band_host = next(cell.element.iter(f"{HP}p"))   # paragraph of the number cell. The TOC bookmark goes here so that it moves with the band
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(height))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        return p

    def summary_emit(self, spec: dict):
        """Put a one-row, one-cell table in the band position paragraph and record one cell paragraph per summary line. Hangul grows the row to fit the content, so only a minimum height is set"""
        self.gap()
        r = self._centered_refs(BAND_POS_ROLE)
        p = self.doc.add_paragraph("", **r)
        p.page_break = self._take_break()
        t = p.add_table(1, 1, width=spec["width"])
        t.element.set("numberingType", "NONE")  # summary boxes are left out of the table number count (keeps caption auto-numbering clean)
        t.set_column_widths([spec["width"]])
        t.set_cell_text(0, 0, "\n".join(spec["lines"]), split_paragraphs=True)
        cell = t.cell(0, 0)
        ref = self.refs(spec["role"])
        pp = str(ref["para_pr_id_ref"])
        if spec["role"] not in (SUMMARY_ROLE, EMPHASIS_ROLE):   # turn off the bullet of the substitute style. summary_spec puts the summary line symbol in as body text
            pp = self._no_bullet_pp(pp)
        if spec.get("hang"):   # emphasis sentence: a tab after the symbol and a hanging indent start the sentence of the first line and the second line at the same position
            pp = self._hanging_pp(pp, spec["hang"])
        cp = self._run_style(str(ref["char_pr_id_ref"]), bold=True)
        for pe, line, fit in zip(cell.element.iter(f"{HP}p"), spec["lines"], spec["fits"]):   # typesetting adjustments (ratio, letter spacing, line spacing, one-line setting) apply per summary line
            line_pp, line_cp = self._fit_pp(pp, fit), self._fit_cp(cp, fit)
            if (fit or {}).get(lib.FIT_ONE_LINE):
                self._note_one_line(line, line_cp, spec["width"] - spec["margin"][0] - spec["margin"][1] - self._para_lead(line_pp, line_cp))
                line_pp = self._one_line_pp(line_pp)
            pe.set("paraPrIDRef", line_pp)
            pe.set("styleIDRef", str(ref["style"]))
            for run in pe.iter(f"{HP}run"):
                run.set("charPrIDRef", line_cp)
        cell.element.set("borderFillIDRef", self._band_fill(spec["fill"], spec["border"], spec["sides"]))
        cell.element.set("hasMargin", "1")  # needed for the cellMargin values to apply
        cm = cell.element.find(f"{HP}cellMargin")
        if cm is not None:
            for side, mv in zip(("left", "right", "top", "bottom"), spec["margin"]):
                cm.set(side, str(mv))
        height = lib.ROW_BASE_H * len(spec["lines"])
        cell.set_size(height=height)
        sub = cell.element.find(f"{HP}subList")
        if sub is not None:
            sub.set("vertAlign", "CENTER")
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(height))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        return p

    def divider_emit(self, spec: dict, new_page: bool):
        """Divider page: a divider band after an empty 바탕글 line. The header, footer, and page number of this page are hidden (한/글 hide)"""
        body = self.refs("body")
        aligned = self.binding and new_page   # binding page alignment: a divider that starts a new page goes on an odd page
        if aligned:
            self.binding_chapter_start()
        first = None
        for i in range(DIVIDER_TOP_LINES):
            q = self.doc.add_paragraph("", **body)
            q.page_break = i == 0 and new_page
            first = first or q
        first.add_page_hiding(header=True, footer=True, page_num=True)
        if aligned:
            self.binding_anchor(first)
        return self.band_emit(spec)

    def binding_chapter_start(self):
        """Binding page alignment: put a blank page before a chapter whose previous chapter ends on an odd page. The page layout lookup decides the chapters"""
        if self._binding_blank(lib.BINDING_CHAPTER_KEY.format(n=self.n["chapter"])):
            self._blank_page()

    def binding_anchor(self, p):
        """Record the first paragraph of a chapter (with a divider, the first paragraph of the divider page). The page layout lookup places the blank pages by the page of this paragraph"""
        self.binding_anchors[lib.BINDING_CHAPTER_KEY.format(n=self.n["chapter"])] = p.element

    def binding_divider_end(self):
        """Binding page alignment: leave the even page after a divider blank. A divider is one page, so the blank page is always inserted without a page layout lookup"""
        self._blank_page()

    def _band_fill(self, fill: str | None, border: str | None, sides: list[str] | None = None) -> str:
        """Fill and border of band cells and summary boxes. The border color is set separately from table rules. Without sides, all four sides"""
        sides = (sides or ["top", "bottom", "left", "right"]) if border else []
        bid = str(self.doc.styles.ensure_border_fill(border_color=border or lib.BORDER_COLOR, border_width_mm=BAND_BORDER_W_MM,
                                                     active_borders=sides, fill_color=fill))
        el = self.header.element.find(f".//{HH}borderFill[@id='{bid}']")
        if el is not None:
            for side in ("left", "right", "top", "bottom"):
                b = el.find(f"{HH}{side}Border")
                if b is not None:
                    b.set("type", "SOLID" if side in sides else "NONE")
            HC = "{http://www.hancom.co.kr/hwpml/2011/core}"
            for wb in el.iter(f"{HC}winBrush"):
                if len(wb.get("hatchColor", "")) == 9:
                    wb.set("hatchColor", "#" + wb.get("hatchColor")[3:])
        return bid

    def mark_pending_caption(self):
        """Registers a table or figure with a numbered caption in the TOC and puts the bookmark inside the object
        Why after the object is recorded: recording cell text rebuilds the runs, which would delete a bookmark inserted earlier"""
        if self.pending_caption:
            kind, label, holder = self.pending_caption
            self.pending_caption = None
            self.mark_caption(kind, label, self.object_host(holder))

    def _last_tbl(self):
        tbls = list(self.doc.sections[-1].element.iter(f"{HP}tbl"))
        return tbls[-1] if tbls else None

    def after_table(self, e: Element):
        """Turn ■ cells into shaded cells, and remove from the number count the tables without captions in numbered caption profiles and the (표 번호: 제외) tables (so list of tables numbers match 한/글 automatic numbers)"""
        self.mark_pending_caption()
        tbl = self._last_tbl()
        if tbl is None:
            return
        if (e.data.get("uncounted") or (self.p.get("caption_prefix") and not e.text)) and tbl.get("numberingType") == "TABLE":
            tbl.set("numberingType", "NONE")
        rows = e.data.get("rows") or []
        if not any(self.special_cell(c) for row in rows for c in row):
            return
        ncol = int(tbl.get("colCnt"))
        for tc in tbl.iter(f"{HP}tc"):
            texts = [t for t in tc.iter(f"{HP}t")]
            fill = self.special_cell("".join((t.text or "") for t in texts))
            if not fill:
                continue
            for t in texts:
                t.text = ""
            # Why: shaded cells must also follow the table's outer left and right rule so no vertical lines appear on the first and last columns
            c0 = int(tc.find(f"{HP}cellAddr").get("colAddr"))
            c1 = c0 + int(tc.find(f"{HP}cellSpan").get("colSpan")) - 1
            tc.set("borderFillIDRef", self._border_fill(lib.edge_sides(c0, c1, ncol), fill))

    def after_image(self, e: Element):
        self.mark_pending_caption()
        tbl = self._last_tbl()
        if tbl is not None and self.p.get("caption_prefix") and not e.text and tbl.get("numberingType") == "PICTURE":
            tbl.set("numberingType", "NONE")

    def add_footnote(self, p, text: str, tail: bool = True):
        """Part build: writes the number of the full document into footnote number cross-references"""
        made = len(self.notes.handles)
        super().add_footnote(p, text, tail)
        frame = getattr(self, "part_frame", None)
        if frame and frame.notes and len(self.notes.handles) > made:   # a citation that wrote a new footnote
            inst_id, _, suffix = self.notes.handles[len(self.notes.keys) - 1]
            self.notes.remember((inst_id, str(frame.notes + len(self.notes.handles)), suffix))

    def renumber_notes(self, start: int):
        """Rewrites the stored footnote numbers in document order from start. Part builds only
        Why right before saving: python-hwpx renumbers the stored numbers of earlier footnotes from 1 whenever a footnote is added. A renderer that draws the stored values then typesets with the same digit count as the full document"""
        for number, el in enumerate(self.doc.sections[-1].element.iter(f"{HP}footNote"), start):
            el.set("number", str(number))
            for auto in el.iter(f"{HP}autoNum"):
                auto.set("num", str(number))

    def save(self, out: str):
        frame = getattr(self, "part_frame", None)
        if frame and frame.notes:
            self.renumber_notes(frame.notes + 1)
        report = self.doc.validate()
        issues = getattr(report, "issues", [])
        if issues:
            print(f"WARN: {len(issues)} schema validation issues")
            for it in list(issues)[:5]:
                print("   ", it)
        self.note_positions = self.find_note_positions()
        self.binding_positions = self.find_binding_positions()
        self.doc.save(os.path.abspath(out))
        self.doc.close()


class ProposalDocxBuilder(ProposalLayout, docx_lib.DocxBuilder):
    """docx writer. Judgments by ProposalLayout, recording by docx_report.DocxBuilder"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cap_n = {"TABLE": 0, "PICTURE": 0}

    def save(self, out: str):
        frame = getattr(self, "part_frame", None)
        if frame and frame.notes:   # part build: footnote numbers start at the number of the full document
            sect = self.doc.sections[0]._sectPr
            references = (docx_lib.qn("w:headerReference"), docx_lib.qn("w:footerReference"))
            start = docx_lib._w("footnotePr")
            start.append(docx_lib._w("numStart", val=frame.notes + 1))
            sect.insert(sum(child.tag in references for child in sect), start)
        super().save(out)


LETTER_KEYS = ("title", "to", "body", "date", "org", "rep", "people")   # keys of the letter file. to and body are required
LETTER_PERSON_KEYS = ("role", "name", "rank")                           # keys of a people entry. name is required


def load_letter(path: str) -> dict:
    """Read the letter file (JSON) and shape it into the values passed to typesetting. Format errors are collected and stop with an ERROR
    title: title (the label title when omitted, no title line when empty), to: addressee, body: submission sentence (a string or a list of paragraphs),
    date: date, org: submitting organization, rep: position and name of its representative, people: list of participants (role, name, rank). The principal investigator comes first"""
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        sys.exit(f"ERROR: cannot read the letter file {path} ({ex})")
    if not isinstance(data, dict):
        sys.exit(f"ERROR: the letter file must be a JSON object {path}")
    errors = [f"unknown key '{k}' (allowed keys: {', '.join(LETTER_KEYS)})" for k in data if k not in LETTER_KEYS]
    body = data.get("body")
    body = [body] if isinstance(body, str) else body
    if not (isinstance(body, list) and body and all(isinstance(line, str) and line.strip() for line in body)):
        errors.append("body: give the submission sentence as a string or a list of strings")
    if not (isinstance(data.get("to"), str) and data["to"].strip()):
        errors.append("to: give the addressee as a string")
    errors += [f"{k}: must be a string" for k in ("title", "date", "org", "rep") if not isinstance(data.get(k, ""), str)]
    people = data.get("people", [])
    if not isinstance(people, list):
        errors.append("people: must be a list")
        people = []
    for no, person in enumerate(people, 1):
        if not isinstance(person, dict) or any(not isinstance(v, str) for v in person.values()):
            errors.append(f"people entry {no}: must be a JSON object with string values")
            continue
        errors += [f"people entry {no}: unknown key '{k}' (allowed keys: {', '.join(LETTER_PERSON_KEYS)})"
                   for k in person if k not in LETTER_PERSON_KEYS]
        if not person.get("name", "").strip():
            errors.append(f"people entry {no}: name is required")
    if errors:
        sys.exit(f"ERROR: format errors in the letter file {path}\n  " + "\n  ".join(errors))
    return {**data, "body": body, "people": people}


def load_state(work: str) -> dict:
    path = os.path.join(work, F_STATE)
    if os.path.exists(path):
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    return {"created": datetime.now().isoformat(timespec="seconds"), "stages": {}, "checks": {}, "files": {}}


def save_state(work: str, st: dict):
    st["updated"] = datetime.now().isoformat(timespec="seconds")
    pathlib.Path(os.path.join(work, F_STATE)).write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def record(work: str, key: str, passed: bool, detail: dict):
    st = load_state(work)
    st["checks"][key] = {"pass": passed, "at": datetime.now().isoformat(timespec="seconds"), **detail}
    save_state(work, st)


LABELS_NONE = "none"   # --labels none: clear the label file recorded in the workspace state.json


def use_labels(work: str | None, opt: str | None) -> str | None:
    """Apply the label file. A --labels value is recorded in the workspace state.json. Without a value the recorded file is used. none clears the record
    Why record it: check (recognition of manuscript notation) and build (document labels) must read the manuscripts with the same labels, or verdicts and typesetting diverge"""
    path = None
    if opt and opt != LABELS_NONE:
        path = os.path.abspath(opt)
        if not os.path.exists(path):
            sys.exit(f"ERROR: label file not found {opt}")
    if work:
        st = load_state(work)
        if opt == LABELS_NONE and "labels" in st:
            st.pop("labels")
            save_state(work, st)
        elif path and st.get("labels") != path:
            st["labels"] = path
            save_state(work, st)
        elif not opt:
            path = st.get("labels")
            if path and not os.path.exists(path):
                sys.exit(f"ERROR: label file recorded in state.json not found {path}. Set it again with a --labels path or clear it with --labels none")
    if path:
        changed = lib.load_labels(path)
        print(f"labels: {path} ({len(changed)} keys overridden)")
    return path


def manuscript_kind(path: str) -> str:
    """File name without the sequence prefix. The first character is the check type (3, 5 original. 4, 6 common)"""
    return ORDER_PREFIX_RE.sub("", os.path.basename(path))


def manuscript_files(work: str, prefix: str = "") -> list[str]:
    """The merge order is the order of full file names. prefix applies to the name without the sequence prefix"""
    files = sorted(glob.glob(os.path.join(work, D_MANUSCRIPT, "*.md")))
    return [f for f in files if manuscript_kind(f).startswith(prefix)]


def legacy_module_table(work: str) -> str | None:
    found = [f for f in manuscript_files(work) if manuscript_kind(f).endswith(MODULE_TABLE_SUFFIX)]
    return found[0] if found else None


def module_table_path(work: str) -> str:
    root = os.path.join(work, F_MODULE_TABLE)
    return root if os.path.exists(root) else (legacy_module_table(work) or root)


def caption_start(line: str) -> bool:
    """Whether a line starts with the table caption notation (<표> title). The token is the notation.table label (default 표 plus tokens added by a label file)"""
    st = line.strip()
    return any(st.startswith(f"<{t}>") for t in lib.label("notation.table"))


def module_table_block(work: str) -> str:
    """Take from the caption (<표>) through the last table row in 02_모듈총괄표.md. Includes the (장표: ) and (폭: ) directive lines between caption and table."""
    lines = pathlib.Path(os.path.join(work, F_MODULE_TABLE)).read_text(encoding="utf-8").split("\n")
    rows = [i for i, ln in enumerate(lines) if ln.strip().startswith("|")]
    if not rows:
        sys.exit(f"ERROR: {F_MODULE_TABLE} has no table")
    caps = [i for i, ln in enumerate(lines[:rows[0]]) if caption_start(ln)]
    return "\n".join(lines[(caps[-1] if caps else rows[0]):rows[-1] + 1])


def expand_module_table(work: str, text: str) -> tuple[str, int]:
    """Turn the insertion directive line of the manuscript into the table. Returns (changed body, number of replacements)"""
    out, count = [], 0
    for ln in text.split("\n"):
        if INSERT_MODULE_RE.match(ln.strip()):
            out += ["", module_table_block(work), ""]
            count += 1
        else:
            out.append(ln)
    return "\n".join(out), count


# ═══════════════════════════════════════════════════════════════════════
# Default skeleton creation (applies the SKELETON_* definitions of settings 1 to an empty new python-hwpx document)
# ═══════════════════════════════════════════════════════════════════════
SK_HC = "{http://www.hancom.co.kr/hwpml/2011/core}"


class SkeletonBaseError(Exception):
    """Raised when the empty new python-hwpx document is missing or its structure differs from expectations"""


def _skeleton_base_path() -> str:
    import hwpx
    return os.path.join(os.path.dirname(hwpx.__file__), "data", "Skeleton.hwpx")


def _sk_container(head, tag):
    el = head.find(f".//{HH}{tag}")
    if el is None:
        raise SkeletonBaseError(f"header.xml has no {tag} element")
    return el


def _sk_renumber(container):
    container.set("itemCnt", str(len(container)))


def _sk_set_fonts(head):
    """Replace the font lists of every language with two fonts, body (0) and heading (1). Base styles (바탕글, 각주, and so on) use the body font"""
    for ff in head.iter(f"{HH}fontface"):
        for f, face in zip(ff.findall(f"{HH}font"), (SKELETON_FONT_BODY, SKELETON_FONT_HEAD)):
            f.set("face", face)
            ti = f.find(f"{HH}typeInfo")
            if ti is not None:
                ti.set("familyType", "FCAT_GOTHIC")
    for cp in head.iter(f"{HH}charPr"):
        ref = cp.find(f"{HH}fontRef")
        for k in list(ref.attrib):
            ref.set(k, "0")


def _sk_add_char(head, template, font_id, pt, bold) -> str:
    cps = _sk_container(head, "charProperties")
    el = copy.deepcopy(template)
    el.set("id", str(len(cps)))
    el.set("height", str(int(round(pt * 100))))
    el.set("textColor", SKELETON_TEXT_COLOR)
    ref = el.find(f"{HH}fontRef")
    for k in list(ref.attrib):
        ref.set(k, str(font_id))
    for b in el.findall(f"{HH}bold"):
        el.remove(b)
    if bold:
        el.insert(list(el).index(el.find(f"{HH}offset")) + 1, etree.Element(f"{HH}bold"))
    cps.append(el)
    _sk_renumber(cps)
    return el.get("id")


def _sk_add_bullet(head, char) -> str:
    bullets = head.find(f".//{HH}bullets")
    if bullets is None:  # an empty new document has no bullet list, so create it after the numbering list
        bullets = etree.Element(f"{HH}bullets", itemCnt="0")
        _sk_container(head, "numberings").addnext(bullets)
    el = etree.SubElement(bullets, f"{HH}bullet", id=str(len(bullets) + 1), char=char, useImage="0")
    etree.SubElement(el, f"{HH}paraHead", level="0", align="LEFT", useInstWidth="0", autoIndent="1",
                     widthAdjust="0", textOffsetType=SKELETON_BULLET_OFFSET_TYPE, textOffset=SKELETON_BULLET_OFFSET,
                     numFormat="DIGIT", charPrIDRef="4294967295", checkable="0")
    _sk_renumber(bullets)
    return el.get("id")


def _sk_add_toc_tab(head) -> str:
    """Right-aligned dotted tab of TOC paragraphs. The basis on which 한/글 aligns page numbers to the right end"""
    tabs = _sk_container(head, "tabProperties")
    tp = etree.SubElement(tabs, f"{HH}tabPr", id=str(len(tabs)), autoTabLeft="0", autoTabRight="0")
    sw = etree.SubElement(tp, f"{HP}switch")
    case = etree.SubElement(sw, f"{HP}case")
    case.set(f"{HP}required-namespace", "http://www.hancom.co.kr/hwpml/2016/HwpUnitChar")
    etree.SubElement(case, f"{HH}tabItem", pos=str(SKELETON_TOC_TAB_POS), type="RIGHT", leader="DOT", unit="HWPUNIT")
    default = etree.SubElement(sw, f"{HP}default")
    etree.SubElement(default, f"{HH}tabItem", pos=str(SKELETON_TOC_TAB_POS * 2), type="RIGHT", leader="DOT")
    _sk_renumber(tabs)
    return tp.get("id")


def _sk_add_para(head, template, align, left, indent, prev, nxt, ls, bullet_id, keep, widow, tab_id=None) -> str:
    pps = _sk_container(head, "paraProperties")
    el = copy.deepcopy(template)
    el.set("id", str(len(pps)))
    if tab_id is not None:
        el.set("tabPrIDRef", tab_id)
    el.find(f"{HH}align").set("horizontal", align)
    hd = el.find(f"{HH}heading")
    hd.set("type", "BULLET" if bullet_id else "NONE")
    hd.set("idRef", bullet_id or "0")
    hd.set("level", "0")
    bs = el.find(f"{HH}breakSetting")
    bs.set("breakNonLatinWord", "KEEP_WORD")  # line breaks by word
    bs.set("keepWithNext", str(keep))
    bs.set("widowOrphan", str(widow))
    for m in el.iter(f"{HH}margin"):
        for tag, val in (("intent", indent), ("left", left), ("prev", prev), ("next", nxt)):
            m.find(f"{SK_HC}{tag}").set("value", str(val))
    for s in el.iter(f"{HH}lineSpacing"):
        s.set("value", str(ls))
    pps.append(el)
    _sk_renumber(pps)
    return el.get("id")


def _sk_add_style(head, name, pp, cp):
    styles = _sk_container(head, "styles")
    sid = str(len(styles))
    etree.SubElement(styles, f"{HH}style", id=sid, type="PARA", name=name, engName="", paraPrIDRef=pp,
                     charPrIDRef=cp, nextStyleIDRef=sid, langID="1042", lockForm="0")
    _sk_renumber(styles)


def _sk_build_header(xml: bytes, styles: list) -> bytes:
    head = etree.fromstring(xml)
    _sk_set_fonts(head)
    char_tpl = head.find(f".//{HH}charPr[@id='0']")
    para_tpl = head.find(f".//{HH}paraPr[@id='0']")
    if char_tpl is None or para_tpl is None:
        raise SkeletonBaseError("header.xml has no character shape or paragraph shape with id 0")
    char_tpl, para_tpl = copy.deepcopy(char_tpl), copy.deepcopy(para_tpl)
    toc_tab = _sk_add_toc_tab(head)
    for name, role, font, pt, bold, align, left, indent, prev, nxt, ls, bkey, keep, widow in styles:
        cp = _sk_add_char(head, char_tpl, 1 if font == "head" else 0, pt, bold)
        bullet_id = _sk_add_bullet(head, SKELETON_GLYPHS[bkey]) if bkey else None
        pp = _sk_add_para(head, para_tpl, align, left, indent, prev, nxt, ls, bullet_id, keep, widow,
                          toc_tab if role.startswith("toc_") else None)
        _sk_add_style(head, name, pp, cp)
    _sk_apply_base_styles(head)
    _sk_order_styles(head, styles)
    return etree.tostring(head, xml_declaration=True, encoding="UTF-8", standalone=True)


def _sk_order_styles(head, style_rows: list):
    """Move the template styles to the front of the style list and renumber the style ids in list order. The order is the styles of the shortcut roles, the other template styles, then the base styles of the blank new document
    Why renumber: Hangul finds a style by its place in the list, not by its id, so the id is kept equal to the place"""
    styles = _sk_container(head, "styles")
    names = [name for role in SKELETON_SHORTCUT_ROLES for name, r, *_ in style_rows if r == role]
    names += [name for name, *_ in style_rows if name not in names]   # the other template styles follow the shortcut roles in definition order
    front = [styles.find(f"{HH}style[@name='{name}']") for name in names]
    rest = [st for st in styles if st not in front]
    ordered = rest[:SKELETON_SHORTCUT_KEEP] + front + rest[SKELETON_SHORTCUT_KEEP:]
    new_id = {st.get("id"): str(place) for place, st in enumerate(ordered)}
    for st in ordered:
        styles.append(st)   # lxml append moves an existing child to the end, so calling it in order rearranges the list
        st.set("id", new_id[st.get("id")])
        st.set("nextStyleIDRef", new_id[st.get("nextStyleIDRef")])


def _sk_apply_base_styles(head):
    """Set the base styles of the empty new document (바탕글, 쪽 번호, 머리말, 각주) to the settings values. If values are equal, the XML stays as is"""
    for name, _role, _font, pt, bold, align, left, indent, prev, nxt, ls, _b, keep, widow in SKELETON_BASE_STYLES:
        st = head.find(f".//{HH}style[@name='{name}']")
        if st is None:
            raise SkeletonBaseError(f"base style {name} missing from header.xml")
        cp = head.find(f".//{HH}charPr[@id='{st.get('charPrIDRef')}']")
        pp = head.find(f".//{HH}paraPr[@id='{st.get('paraPrIDRef')}']")
        cp.set("height", str(int(round(pt * 100))))
        cp.set("textColor", SKELETON_TEXT_COLOR)
        for b in cp.findall(f"{HH}bold"):
            cp.remove(b)
        if bold:
            cp.insert(list(cp).index(cp.find(f"{HH}offset")) + 1, etree.Element(f"{HH}bold"))
        pp.find(f"{HH}align").set("horizontal", align)
        bs = pp.find(f"{HH}breakSetting")
        bs.set("keepWithNext", str(keep))
        bs.set("widowOrphan", str(widow))
        for m in pp.iter(f"{HH}margin"):
            # the default branch of hp:switch records old units (twice HWPUNIT). The same way as files authored in 한/글
            scale = 2 if m.getparent().tag == f"{HP}default" else 1
            for tag, val in (("intent", indent), ("left", left), ("prev", prev), ("next", nxt)):
                m.find(f"{SK_HC}{tag}").set("value", str(val * scale))
        for sp in pp.iter(f"{HH}lineSpacing"):
            sp.set("value", str(ls))


def _sk_build_section(xml: bytes) -> bytes:
    s = xml.decode("utf-8")
    m = re.search(r"<hp:margin [^>]*/>", s)
    if m is None:
        raise SkeletonBaseError("section0.xml has no page margin element")
    new = ('<hp:margin header="{header}" footer="{footer}" gutter="0" left="{left}" right="{right}" '
           'top="{top}" bottom="{bottom}"/>').format(**SKELETON_PAGE_MARGIN)
    s = s.replace(m.group(0), new, 1)
    pm = re.search(r'<hp:pagePr [^>]*>', s)
    if pm is None:
        raise SkeletonBaseError("section0.xml has no page size element")
    # The paragraphs of the blank new document must refer only to the leading base styles that keep their places, so that they point to the same styles after the reorder
    if any(int(ref) >= SKELETON_SHORTCUT_KEEP for ref in re.findall(r'styleIDRef="(\d+)"', s)):
        raise SkeletonBaseError("a section0.xml paragraph refers to a style outside the base styles that keep their places")
    sized = re.sub(r'width="\d+"', f'width="{SKELETON_PAGE_SIZE[0]}"', pm.group(0))
    sized = re.sub(r'height="\d+"', f'height="{SKELETON_PAGE_SIZE[1]}"', sized)
    s = s.replace(pm.group(0), sized, 1)
    # the first paragraph's line layout cache (horzsize) remains at the value for the empty new document's default margins (30mm left and right)
    # as in files authored in 한/글, the cache is matched to the actual body width so margin settings and cache do not diverge
    text_width = SKELETON_PAGE_SIZE[0] - SKELETON_PAGE_MARGIN["left"] - SKELETON_PAGE_MARGIN["right"]
    s = re.sub(r'(<hp:lineseg [^>]*?horzsize=")\d+(")', rf'\g<1>{text_width}\g<2>', s)
    return s.encode("utf-8")


def default_skeleton_path(base_dir: str) -> str:
    return os.path.join(base_dir, D_TEMPLATE, F_SKELETON)


def write_default_skeleton(base_dir: str, profile: dict, keep_next: bool = True, widow: bool = False) -> str:
    """Create the default skeleton in base_dir/_양식/ and return its path. Rewritten with the same content on every call. keep_next and widow are the paragraph break settings (build --keep-next, --widow-orphan)
    Why regenerate every time: keeps the workspace template from diverging from the settings part even when the skill is updated. Change the template by editing the settings part or with build --skeleton"""
    base = _skeleton_base_path()
    if not os.path.exists(base):
        sys.exit(f"ERROR: empty new python-hwpx document not found {base}. Check the python-hwpx installation and version (reinstall the verified version with `pip install {lib.HWPX_VERIFIED_PIP_SPEC}`)")
    out = default_skeleton_path(base_dir)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    try:
        with zipfile.ZipFile(base) as zin, zipfile.ZipFile(tmp, "w") as zout:
            for n in zin.namelist():
                d = zin.read(n)
                if n == "Contents/header.xml":
                    d = _sk_build_header(d, with_break_options(profile_styles(profile), keep_next, widow))
                elif n == "Contents/section0.xml":
                    d = _sk_build_section(d)
                elif n == "Contents/content.hpf":
                    d = lib.clear_author_metadata(d.decode("utf-8")).encode("utf-8")
                elif n == "Preview/PrvText.txt":
                    d = b""
                method = zipfile.ZIP_STORED if n == "mimetype" else zipfile.ZIP_DEFLATED
                zout.writestr(n, d, compress_type=method)
    # kinds of structural change: missing required elements (SkeletonBaseError, AttributeError), missing parts (KeyError), order mismatch (ValueError), XML corruption
    except (SkeletonBaseError, AttributeError, KeyError, ValueError, etree.XMLSyntaxError) as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        sys.exit(f"ERROR: failed to create the default skeleton ({e}). The structure of the empty new python-hwpx document presumably changed (reinstall the verified version with `pip install {lib.HWPX_VERIFIED_PIP_SPEC}`)")
    os.replace(tmp, out)
    return out


def cmd_init(a):
    work = a.work
    kind = a.kind
    st = load_state(work)
    if st.get("kind") and st["kind"] != kind:
        sys.exit(f"ERROR: the output type of this workspace is {st['kind']}. To change the type, run init in a new workspace")
    os.makedirs(os.path.join(work, D_MANUSCRIPT), exist_ok=True)
    os.makedirs(os.path.join(work, D_DELIVER), exist_ok=True)
    made = []
    if kind == "proposal":  # the proposal strategy file, company data, and common part templates are proposal-only
        for src, dst in (("strategy.md", F_STRATEGY), ("company.md", F_COMPANY)):
            target = os.path.join(work, dst)
            if not os.path.exists(target):
                shutil.copy(os.path.join(ASSET_DIR, src), target)
                made.append(dst)
        for dst, src in COMMON_TEMPLATES.items():
            target = os.path.join(work, D_MANUSCRIPT, dst)
            if not os.path.exists(target):
                shutil.copy(os.path.join(ASSET_DIR, "common", src), target)
                made.append(f"{D_MANUSCRIPT}/{dst}")
    elif kind in DESIGN_TEMPLATES:  # the diagnosis file of reports, the planning design of plans, the project design file of R&D plans
        src, dst = DESIGN_TEMPLATES[kind]
        target = os.path.join(work, dst)
        if not os.path.exists(target):
            shutil.copy(os.path.join(ASSET_DIR, src), target)
            made.append(dst)
    made.append(os.path.relpath(write_default_skeleton(work, PROFILES[KINDS[kind]["profile"]]), work))
    st = load_state(work)
    st["kind"] = kind
    st["stages"]["init"] = datetime.now().isoformat(timespec="seconds")
    save_state(work, st)
    print(f"OK: {work} ({kind}) created files {made}")
    if kind == "proposal":
        print("Next: confirm render path PASS with `selftest`, then run `rfp` and the kickoff questions. Fill the [확인] items of 00_제안전략서.md and 회사자료.md from user answers")
    else:
        print(f"Next: confirm render path PASS with `selftest`, then follow {KIND_GUIDES[kind]} for the procedure")


# ═══════════════════════════════════════════════════════════════════════
# 5. RFP conversion: source text and empty table templates (the model does the extraction)
# ═══════════════════════════════════════════════════════════════════════
MERGE_UP = "^"      # merge marker same as the manuscript notation: vertical merge with the cell above
MERGE_LEFT = "<"    # horizontal merge with the left cell


def _hwpx_paragraph_lines(p) -> list[str]:
    """Convert one paragraph into text lines and table lines. Tables sit in runs inside the paragraph, so output is split in character order"""
    out, buf = [], []
    for run in p.findall(f"{HP}run"):
        for child in run:
            tag = etree.QName(child).localname
            if tag == "t":
                buf.append("".join(child.itertext()))
            elif tag == "tbl":
                if "".join(buf).strip():
                    out.append("".join(buf).strip())
                buf = []
                out += [""] + _hwpx_table_lines(child) + [""]
            else:  # objects with sub-paragraphs such as text boxes output those paragraphs in sequence
                for sub in child.iter(f"{HP}subList"):
                    for sp in sub.findall(f"{HP}p"):
                        out += _hwpx_paragraph_lines(sp)
    if "".join(buf).strip():
        out.append("".join(buf).strip())
    return out


def _hwpx_cell_text(tc) -> str:
    """Join the paragraphs of a cell with <br>. Tables inside a cell have only their text joined (a table inside a table cannot be expressed as a markdown table)"""
    parts = []
    for sub in tc.findall(f"{HP}subList"):
        for sp in sub.findall(f"{HP}p"):
            text = " ".join(line for line in _hwpx_paragraph_lines(sp) if line and not line.startswith("|"))
            nested = [" ".join(t.itertext()).strip() for t in sp.iter(f"{HP}tbl")]
            parts.append(" ".join([text] + [n for n in nested if n]).strip())
    return "<br>".join(x for x in parts if x).replace("|", "/")


def _hwpx_table_lines(tbl) -> list[str]:
    """Fill the grid by cell addresses and merge spans, and mark merged positions with ^ and <. The python-hwpx-automation Markdown conversion outputs merged positions as empty cells, so the merge spans of points cannot be read"""
    rows, cols = int(tbl.get("rowCnt", "0")), int(tbl.get("colCnt", "0"))
    if not rows or not cols:
        return []
    grid = [["" for _ in range(cols)] for _ in range(rows)]
    for tr in tbl.findall(f"{HP}tr"):
        for tc in tr.findall(f"{HP}tc"):
            addr, span = tc.find(f"{HP}cellAddr"), tc.find(f"{HP}cellSpan")
            r, c = int(addr.get("rowAddr")), int(addr.get("colAddr"))
            rs = int(span.get("rowSpan", "1")) if span is not None else 1
            cs = int(span.get("colSpan", "1")) if span is not None else 1
            if r >= rows or c >= cols:
                continue
            grid[r][c] = _hwpx_cell_text(tc)
            for rr in range(r, min(r + rs, rows)):
                for cc in range(c, min(c + cs, cols)):
                    if (rr, cc) != (r, c):
                        grid[rr][cc] = MERGE_LEFT if rr == r else MERGE_UP
    if all(cell in ("", MERGE_UP, MERGE_LEFT) for row in grid for cell in row):
        return []  # empty tables used for page layout carry no source information and are skipped
    lines = ["| " + " | ".join(grid[0]) + " |", "|" + "---|" * cols]
    return lines + ["| " + " | ".join(row) + " |" for row in grid[1:]]


def hwpx_to_markdown(path: str) -> str:
    with zipfile.ZipFile(path) as z:
        names = sorted((n for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n)),
                       key=lambda n: int(re.search(r"\d+", os.path.basename(n)).group()))
        lines = []
        for n in names:
            root = etree.fromstring(z.read(n))
            for p in root.findall(f"{HP}p"):
                lines += _hwpx_paragraph_lines(p)
    return "\n".join(lines)


def read_document(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".hwpx":
        return hwpx_to_markdown(path)
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            sys.exit("ERROR: pdftotext missing. Install poppler (pdftotext) and retry")
        return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
    if ext == ".docx":
        import docx
        d = docx.Document(path)
        out = [p.text for p in d.paragraphs]
        for t in d.tables:
            rows = [[c.text.strip().replace("\n", " ") for c in r.cells] for r in t.rows]
            if rows:
                out.append("| " + " | ".join(rows[0]) + " |")
                out.append("|" + "---|" * len(rows[0]))
                out.extend("| " + " | ".join(r) + " |" for r in rows[1:])
        return "\n".join(out)
    if ext in (".md", ".txt"):
        return pathlib.Path(path).read_text(encoding="utf-8")
    sys.exit(f"ERROR: unsupported input format {ext} (hwpx, pdf, docx, md)")


REQ_TABLE_HEADER = ["번호", "상위 항목", "요구항목 원문", "배치 섹션", "비고"]
SCORE_TABLE_HEADER = ["평가항목", "세부평가항목", "평가기준 원문", "배점", "결정 섹션"]
# guidance on the value to enter in the placement section column of the requirement item table (comparison source per output type. Planning reports are outside the rfp check)
RFP_PLACE_GUIDE = {"proposal": "section IDs of 02_섹션대장.md",
                   "report": "section numbers of the TOC design table in 02_스토리라인.md (for example 2.1)",
                   "rnd": f"section numbers of the section structure table in {F_RND_DESIGN} (for example 2-1)"}
# guidance lines of the requirement item table and the scoring table for R&D plans. The source of the transfer rules is the references/rnd-plan.md Announcement Dissection section
RND_REQ_HEAD = "- Read 01_RFP원문.md and the announcement materials (announcement text, writing guide of the designated form) and transfer the lowest-level requirement items row by row verbatim. No summarizing or restating"
RND_REQ_GUIDE = "- Transfer the lowest-level items of the RFP goals, research content, performance indicators and special notes, and the instruction sentences of the designated form's writing guide"
RND_SCORE_TABLE_HEADER = ["평가항목", "세부 평가항목 또는 평가표 문항", "평가기준 원문", "배점", "답하는 절"]
RND_SCORE_GUIDE = ["- Transfer the selection evaluation items and points of the announcement text, RFP and evaluation sheet verbatim. The points column holds numbers only. For an announcement that gives no points, leave the points column empty and keep the order of the evaluation items",
                   f"- In the answering section column (답하는 절), enter section numbers of the section structure table in {F_RND_DESIGN} (commas for multiple)"]
RND_SECTION_KEY = "절 이름"   # header word found only in the section structure table of the project design file. The first column of that table (section number) is the comparison source for requirement item placement


def _md_table(header: list[str], rows: list[list[str]]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return out


def cmd_rfp(a):
    """Convert the RFP into text and place empty table templates.
    Why: RFP section structure, bullets, and table use differ by client, so regex extraction yields 0 items on table-form RFPs and broken lines on PDFs.
    The model reads 01_RFP원문.md and copies requirement items and points into the tables verbatim. Later commands (ledger, check rfp) read only the tables."""
    work = a.work
    if not os.path.isfile(a.input):
        sys.exit(f"ERROR: RFP file not found: {a.input}")
    os.makedirs(work, exist_ok=True)
    text = read_document(a.input)

    head = ["# RFP 원문", f"- 입력 파일 {os.path.basename(a.input)}", f"- 변환 문자 수 {len(text)}",
            f"- In tables, `{MERGE_UP}` marks a cell merged with the cell above and `{MERGE_LEFT}` with the left cell", "", "## 원문 전체", "", text]
    pathlib.Path(os.path.join(work, F_RFP_TEXT)).write_text("\n".join(head), encoding="utf-8")

    kind = load_state(work).get("kind") or "proposal"
    place = RFP_PLACE_GUIDE.get(kind, RFP_PLACE_GUIDE["report"])
    req = ["# 요구항목 전수 추출표",
           RND_REQ_HEAD if kind == "rnd" else
           "- Read the task content sections (detailed execution content, engagement scope) of 01_RFP원문.md and transfer the lowest-level items row by row verbatim. No summarizing or restating",
           "- In the parent item column, enter the parent headings the item belongs to (e.g. 1. 현황 분석 > 가. 정책 동향). The grounds for placement decisions",
           f"- Enter {place} in the placement section column (commas for multiple). Run `check rfp` after filling every row",
           "- Transfer items inside source tables as rows too. Replace `|` inside cells with `/`. In source tables, `^` marks a cell merged with the cell above and `<` with the left cell",
           *([RND_REQ_GUIDE] if kind == "rnd" else []), "",
           *_md_table(REQ_TABLE_HEADER, [["R1", "", "", "", ""]])]
    pathlib.Path(os.path.join(work, F_REQ)).write_text("\n".join(req) + "\n", encoding="utf-8")

    sc = ["# 배점표",
          "- Read the proposal evaluation section of 01_RFP원문.md (evaluation items, points, evaluation criteria) and fill the breakdown table by detailed evaluation item. The points column holds numbers only",
          "- The deciding section is the ID of the section read to assign that score (commas for multiple, split evenly). Quantitative items (credit rating and other appended forms) get `정량`",
          "- Confirm basic project conditions (project name, period, budget, eligibility, deadline) and writing rules (ban on vague expressions, quantification, volume cap, reference tables, abbreviations) in the source and enter them in 00_제안전략서.md", "",
          "## 전개표", "", *_md_table(SCORE_TABLE_HEADER, [["", "", "", "", ""]])]
    if kind == "proposal":  # the scoring table that ledger reads is proposal-only. Report placement sections are section numbers
        pathlib.Path(os.path.join(work, F_SCORE)).write_text("\n".join(sc) + "\n", encoding="utf-8")
    elif kind == "rnd":  # the scoring table of an R&D plan keeps the source text of the selection evaluation items. Points attributed per section are organized in the project design file
        rnd_sc = ["# 배점표", *RND_SCORE_GUIDE, "", "## 전개표", "", *_md_table(RND_SCORE_TABLE_HEADER, [["", "", "", "", ""]])]
        pathlib.Path(os.path.join(work, F_SCORE)).write_text("\n".join(rnd_sc) + "\n", encoding="utf-8")

    st = load_state(work)
    st["stages"]["rfp"] = datetime.now().isoformat(timespec="seconds")
    st["files"]["rfp"] = os.path.abspath(a.input)
    save_state(work, st)
    if kind == "proposal":
        print(f"OK: {F_RFP_TEXT} ({len(text)} characters), {F_REQ} and {F_SCORE} placed as empty tables")
        print("Next: read 01_RFP원문.md, fill 01_요구항목표.md and the breakdown table of 01_배점표.md, then run `ledger`")
    elif kind == "rnd":
        print(f"OK: {F_RFP_TEXT} ({len(text)} characters), {F_REQ} and {F_SCORE} placed as empty tables")
        print(f"Next: read 01_RFP원문.md and the announcement materials, then fill the two tables and the requirements table of {F_RND_DESIGN} ({KIND_GUIDES['rnd']} Announcement Dissection section)")
    else:
        print(f"OK: {F_RFP_TEXT} ({len(text)} characters), {F_REQ} placed as an empty table")
        print("Next: read 01_RFP원문.md and fill 01_요구항목표.md. The placement section column holds section numbers of the step 2 TOC")


# ═══════════════════════════════════════════════════════════════════════
# 5-1. Deck input: normalize pptx and pdf into a reference PDF and convert the source text (the main body is deck_source.py)
# ═══════════════════════════════════════════════════════════════════════
def cmd_deck(a):
    """Treat the deck the same way as the RFP. The body text is converted to a file. The model that read the full source does the extraction and judgment"""
    import deck_source
    work = a.work
    os.makedirs(work, exist_ok=True)
    deck_source.parse(a.input, os.path.join(work, D_DECK), allow_garbled=a.allow_garbled)
    st = load_state(work)
    st["stages"]["deck"] = datetime.now().isoformat(timespec="seconds")
    st["files"]["deck"] = os.path.abspath(a.input)
    save_state(work, st)
    deck_source.say(f"Next: read the full text of {D_DECK}/원문.md (the same way as 01_RFP원문.md). Check diagrams in the thumbnail sheets of {D_DECK}/sheets")


def cmd_figure(a):
    import deck_source
    out_dir = os.path.join(a.work, D_DECK)
    if a.grid:
        deck_source.grid(out_dir, a.page)
    else:
        deck_source.figure(out_dir, a.page, a.crop, a.name, not a.no_trim, a.pdf)


# ═══════════════════════════════════════════════════════════════════════
# 6. Section ledger
# ═══════════════════════════════════════════════════════════════════════
def parse_table_rows(md: str, header_key: str) -> list[list[str]]:
    """Return the data rows of the pipe table that contains header_key (separator excluded)."""
    lines = md.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip().startswith("|") and header_key in ln:
            rows = []
            for ln2 in lines[i + 1:]:
                if not ln2.strip().startswith("|"):
                    break
                if TABLE_SEP_RE.match(ln2.strip()):
                    continue
                rows.append([c.strip() for c in ln2.strip().strip("|").split("|")])
            return rows
    return []


def score_by_section(work: str) -> tuple[dict[str, float], int]:
    rows = parse_table_rows(pathlib.Path(os.path.join(work, F_SCORE)).read_text(encoding="utf-8"), "결정 섹션")
    totals: dict[str, float] = {}
    n = 0
    for r in rows:
        if len(r) < 5 or not r[3].strip():
            continue
        try:
            pts = float(re.sub(r"[^\d.]", "", r[3]))
        except ValueError:
            continue
        ids = [x.strip() for x in re.split(r"[,，/]", r[4]) if x.strip()]
        if not ids:
            continue
        n += 1
        for sid in ids:
            totals[sid] = totals.get(sid, 0) + pts / len(ids)
    return totals, n


def section_sort_key(sid: str) -> tuple:
    """Sort section IDs such as Ⅱ-1 and Ⅲ-2 by chapter number and section number."""
    m = re.match(r"([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]|[IVX]+|\d+)[-.]?(\d+)?", sid)
    if not m:
        return (99, 0, sid)
    ch = m.group(1)
    ci = ROMAN.index(ch) + 1 if ch in ROMAN else (["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"].index(ch) + 1
                                                  if ch in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X") else int(ch))
    return (ci, int(m.group(2) or 0), sid)


def cmd_ledger(a):
    work = a.work
    totals, n = score_by_section(work)
    path = os.path.join(work, F_LEDGER)
    st = load_state(work)
    existing = parse_table_rows(pathlib.Path(path).read_text(encoding="utf-8"), "섹션ID") if os.path.exists(path) else []
    by_id = {r[0]: r for r in existing if r and r[0]}
    ids = sorted(dict.fromkeys(list(by_id) + [k for k in totals if k != "정량"]), key=section_sort_key)
    out = ["# 섹션대장", f"- Tallied {n} breakdown rows of the scoring table. Attributed points are computed automatically from the deciding-section column, and the type is 오리지널 or 공통",
           "- The manuscript file is the file name under 원고/. Status is updated from check results", "",
           "| 섹션ID | 섹션명 | 유형 | 통제배점 | 원고파일 | 상태 |", "|---|---|---|---|---|---|"]
    for sid in ids:
        r = by_id.get(sid, [sid, "", "", "", "", ""]) + [""] * 6
        pts = totals.get(sid)
        pts_s = f"{pts:g}" if pts is not None else r[3]
        status = []
        for key, val in st.get("checks", {}).items():
            if key.startswith("density:") and r[4] and r[4] in key:
                status.append("density " + ("PASS" if val["pass"] else "FAIL"))
        out.append(f"| {sid} | {r[1]} | {r[2]} | {pts_s} | {r[4]} | {' '.join(status) or r[5]} |")
    unassigned = "quantitative " + f"{totals['정량']:g} points" if "정량" in totals else ""
    pathlib.Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")
    st["stages"]["ledger"] = datetime.now().isoformat(timespec="seconds")
    save_state(work, st)
    print(f"OK: {F_LEDGER} sections {len(ids)}, point total {sum(totals.values()):g} points {unassigned}")
    if not existing:
        print("Next: fill the section name, type, and manuscript file columns, then run `ledger` again (attributed points are kept automatically)")


# ═══════════════════════════════════════════════════════════════════════
# 7. Checks (check)
# ═══════════════════════════════════════════════════════════════════════
def _print_result(name: str, passed: bool, fails: list[str], warns: list[str] | None = None):
    print(f"[{name}] {'PASS' if passed else 'FAIL'}")
    for f in fails[:40]:
        print("   FAIL", f)
    if len(fails) > 40:
        print(f"   ... and {len(fails) - 40} more")
    for w in (warns or [])[:20]:
        print("   WARN", w)


OUT_OF_SCOPE = "범위 외"   # notation for requirement items outside the output range of a pre-diagnosis report (report.md Procedure section)
SECTION_NO_RE = re.compile(r"\d+\.\d+")


def rfp_place_ids(work: str) -> tuple[set[str], str, str]:
    """Comparison source for the placement section column. For proposals, section IDs of the section ledger; for pre-diagnosis reports, section numbers of the storyline TOC design table; for R&D plans, section numbers of the section structure table in the project design file
    Returns: (set of valid values, source name, guidance text when the source is missing)"""
    kind = load_state(work).get("kind") or "proposal"
    if kind == "report":
        path = os.path.join(work, F_STORYLINE)
        rows = parse_table_rows(pathlib.Path(path).read_text(encoding="utf-8"), "작성 방식") if os.path.exists(path) else []
        ids = {m.group() for r in rows if len(r) > 1 for m in SECTION_NO_RE.finditer(r[1])}
        return ids, "the storyline TOC design table", f"{F_STORYLINE} has no section numbers in its TOC design table."
    if kind == "rnd":   # number notation differs by form, so the notation entered in the table is compared as is without a format check
        path = os.path.join(work, F_RND_DESIGN)
        rows = parse_table_rows(pathlib.Path(path).read_text(encoding="utf-8"), RND_SECTION_KEY) if os.path.exists(path) else []
        ids = {r[0] for r in rows if r and r[0] and "[확인]" not in r[0]}
        return ids, "section structure table of the project design file", f"No section numbers in the section structure table of {F_RND_DESIGN}."
    path = os.path.join(work, F_LEDGER)
    ledger = parse_table_rows(pathlib.Path(path).read_text(encoding="utf-8"), "섹션ID") if os.path.exists(path) else []
    return {r[0] for r in ledger if r and r[0]}, "the section ledger", f"{F_LEDGER} missing (before the step 2 ledger)."


def check_rfp(work: str) -> tuple[bool, list[str], list[str]]:
    if not os.path.exists(os.path.join(work, F_REQ)):
        return False, [f"{F_REQ} missing. The `rfp` command has not run"], []
    rows = parse_table_rows(pathlib.Path(os.path.join(work, F_REQ)).read_text(encoding="utf-8"), "요구항목 원문")
    ids, source, missing = rfp_place_ids(work)
    fails, warns = [], []
    if not ids:
        warns.append(f"{missing} Placement section values not compared. Rerun after writing that file")
    for r in rows:
        if len(r) < 4 or not r[0]:
            continue
        if not r[3].strip():
            fails.append(f"{r[0]} placement section empty: {r[2][:40]}")
            continue
        for sid in re.split(r"[,，/]", r[3]):
            sid = sid.strip()
            if sid and ids and sid not in ids and sid != OUT_OF_SCOPE:
                fails.append(f"{r[0]} placement section '{sid}' not in {source} (check the ID)")
    if not rows:
        fails.append("the requirement table has no rows")
    return not fails, fails, warns


def _segments(lines: list[str]) -> list[tuple[str, list[str]]]:
    """Split manuscripts by Task or Step band. A Task span ends before the next Task, a Module band, or a chapter or section heading (#).
    Why: cutting spans only at the next Task adds the subsection after the last Task or the next Module introduction to that Task and causes misjudgments"""
    segs: list[tuple[str, list[str]]] = []
    cur_name, cur = None, []
    for ln in lines:
        s = ln.strip()
        m = TASK_BAND_RE.match(s)
        if m or re.match(r"#{1,6}\s", s):
            if cur_name is not None:
                segs.append((cur_name, cur))
            is_task = m is not None and m.group(1).lower() != "module"
            cur_name, cur = (s[:40] if is_task else None), []
        else:
            cur.append(ln)
    if cur_name is not None:
        segs.append((cur_name, cur))
    return segs


def check_density(path: str) -> tuple[bool, list[str], list[str]]:
    lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    fails, warns = [], []
    elems, _ = parse_for_check(path)
    for msg in lint(elems):
        if "lone □" in msg:
            fails.append(msg)
        elif "HITL" not in msg:
            warns.append(msg)
    segs = _segments(lines)
    for name, body in segs:
        text = "\n".join(body)
        miss = []
        if "(목적)" not in text:
            miss.append("(목적) description")
        # Why: a figure adopted from a source also counts as a Task's evidence block (same criterion as check volume)
        if not any(ln.strip().startswith(("|", "![")) for ln in body):
            miss.append("table or figure (a filled table fitting the analysis method for analysis-centered Tasks, a criteria table or draft for derivation-centered Tasks)")
        if "산출물" not in text:
            miss.append("(산출물) description")
        if not QUANTITY_RE.search(text) and not CONCRETE_MARK_RE.search(text):  # figures, or specification of target, material, method, or criterion
            miss.append("grounds of concreteness (scale figures or a description of target, material, method, criterion, or procedure)")
        n_num = len(QUANTITY_RE.findall("\n".join(mask_citations(body))))   # an ordinal in a cited title ('제5차') is not a figure of the Task
        if n_num > QUANTITY_MANY:
            warns.append(f"{name}: {n_num} figures. Check whether figures were attached to uncountable work")
        if miss:
            fails.append(f"{name}: {', '.join(miss)} missing")
    if not segs and not any(ln.strip().startswith("|") for ln in lines):
        warns.append("manuscript without tables. One or more evidence tables recommended")
    return not fails, fails, warns


# sources of the key wording dictionary: (design file, header word of the dictionary table). The proposal strategy file for proposals, the project design file for R&D plans
WORDING_SOURCES = ((F_STRATEGY, "RFP 용어"), (F_RND_DESIGN, "공고 용어"))
APPROVAL_LINE_RE = re.compile(r"^\s*[-+*]\s*\((?:Approval|승인)\)\s*(.*)$", re.M)   # approval line at the top of a design file (English or Korean label)


def design_approved(path: str) -> bool:
    """Return whether the (Approval) line of a design file holds an approval record. A line with a leftover [확인] marker is not approved"""
    if not os.path.exists(path):
        return False
    m = APPROVAL_LINE_RE.search(pathlib.Path(path).read_text(encoding="utf-8"))
    return bool(m and m.group(1).strip() and "[확인]" not in m.group(1))


def _strategy_wording(work: str) -> tuple[list[list[str]], list[str]]:
    """Rows of the key wording dictionary and the list of prohibited expressions. Empty lists for a workspace without a design file that holds the dictionary"""
    source = next(((os.path.join(work, name), key) for name, key in WORDING_SOURCES
                   if os.path.exists(os.path.join(work, name))), None)
    if source is None:
        return [], []
    md = pathlib.Path(source[0]).read_text(encoding="utf-8")
    terms = parse_table_rows(md, source[1])
    forbidden = []
    m = re.search(r"^#+\s*금지 표현.*?$(.*?)(?=^#+\s|\Z)", md, re.S | re.M)
    if m:
        forbidden = [re.sub(r"^\s*[-+*]\s*", "", ln).strip() for ln in m.group(1).splitlines() if re.match(r"^\s*[-+*]\s+\S", ln)]
    return terms, forbidden


# Check how requirement IDs are written in the manuscripts
# Why: evaluators use the IDs to see whether each requirement is covered, so an ID missing from its section reads as a missing requirement
REQ_ID_RE = re.compile(r"^[A-Za-z가-힣]{2,}[-_]\d+")   # an ID made of a classification abbreviation or name, a separator, and a number (SFR-001, 기능-01)
REQ_ROW_ID_RE = re.compile(r"^[A-Z]\d+$")              # row identifiers of the design file (R1, W2). Numbers that are not written in the manuscripts
REQ_DETAIL_SUFFIX_RE = re.compile(r"^(.+\d)-\d+$")     # serial number of a detail row (SFR-001-1). The part before it is the ID
REQ_NAME_SEP = ">"                                     # path separator of the parent item column (classification > name). The last part is the requirement name
REQ_LABEL = "(요구사항)"
REQ_ID_ABSENT_LABEL = "requirement ID '{rid}' occurs 0 times in the manuscripts (write each ID of the requirement items table in the manuscripts together with the requirement name)"
REQ_ID_SECTION_LABEL = "requirement ID '{rid}' is missing from the manuscripts of its placement sections ({sec}) (an entry only in another manuscript such as the lookup table does not read as a description in that section. Write it with its name under the (요구사항) label of the placement section)"
REQ_ROW_ID_LABEL = "row identifier '{rid}' is written under a (요구사항) label (a number for the design file. Write the RFP's task item name) {where}"
REQ_NAME_LABEL = "requirement ID '{rid}' and its name '{name}' are never written on the same line (write an ID together with the requirement name)"
REQ_NAME_WARN_MAX = 5   # print limit for the name warnings. The rest is summarized as a count


def _requirement_id_findings(work: str, texts: dict[str, str]) -> tuple[list[str], list[str]]:
    """Check that the requirement IDs of the requirement items table are written correctly in the manuscripts. Returns (FAIL list, WARN list)
    FAIL: an ID missing from the manuscripts of its placement sections, a row identifier written under a (요구사항) label. WARN: an ID never written on the same line as its name
    Detail rows (SFR-001-1) are merged into their ID (SFR-001). For a section without a manuscript file in the section ledger, only the occurrence in all manuscripts is checked"""
    req = os.path.join(work, F_REQ)
    if not os.path.exists(req):
        return [], []
    placed: dict[str, set[str]] = {}
    names: dict[str, str] = {}
    row_ids: list[str] = []
    for r in parse_table_rows(pathlib.Path(req).read_text(encoding="utf-8"), "요구항목 원문"):
        if len(r) < 4 or OUT_OF_SCOPE in r[3]:
            continue
        if REQ_ROW_ID_RE.match(r[0]):
            row_ids.append(r[0])
        if not REQ_ID_RE.match(r[0]):
            continue
        detail = REQ_DETAIL_SUFFIX_RE.match(r[0])
        rid = detail.group(1) if detail else r[0]
        placed.setdefault(rid, set()).update(x.strip() for x in re.split(r"[,，/]", r[3]) if x.strip())
        if REQ_NAME_SEP in r[1]:
            names.setdefault(rid, r[1].rsplit(REQ_NAME_SEP, 1)[1].strip())
    ledger = os.path.join(work, F_LEDGER)
    rows = parse_table_rows(pathlib.Path(ledger).read_text(encoding="utf-8"), "섹션ID") if os.path.exists(ledger) else []
    sec_files = {r[0]: [os.path.basename(x.strip()) for x in re.split(r"[,，]", r[4]) if x.strip()] for r in rows if len(r) > 4 and r[0]}
    lines = [(name, i, ln) for name, text in texts.items() for i, ln in enumerate(text.splitlines(), 1)]
    fails, name_warns = [], []
    for rid, sections in placed.items():
        pat = re.compile(rf"(?<![A-Za-z0-9]){re.escape(rid)}(?![0-9])")
        hits = [(name, ln) for name, _, ln in lines if pat.search(ln)]
        found = {name for name, _ in hits}
        if not found:
            fails.append(REQ_ID_ABSENT_LABEL.format(rid=rid))
            continue
        wanted = {f for s in sections for f in sec_files.get(s, [])}
        if wanted and not any(w in name for w in wanted for name in found):
            fails.append(REQ_ID_SECTION_LABEL.format(rid=rid, sec=", ".join(sorted(sections))))
        if names.get(rid) and not any(names[rid] in ln for _, ln in hits):
            name_warns.append(REQ_NAME_LABEL.format(rid=rid, name=names[rid]))
    if row_ids:
        row_pat = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(x) for x in dict.fromkeys(row_ids)) + r")(?![0-9A-Za-z-])")
        for name, i, ln in lines:
            if REQ_LABEL in ln and (m := row_pat.search(ln)):
                fails.append(REQ_ROW_ID_LABEL.format(rid=m.group(1), where=f"{name}:{i}"))
    if len(name_warns) > REQ_NAME_WARN_MAX:
        name_warns = name_warns[:REQ_NAME_WARN_MAX] + [f"{len(name_warns) - REQ_NAME_WARN_MAX} more requirement IDs never written on the same line as their names"]
    return fails, name_warns


def check_wording(work: str) -> tuple[bool, list[str], list[str], list[str]]:
    """Returns (verdict, FAIL list, WARN list for the screen, WARN list for the record). The screen list summarizes sentence warnings as SENTENCE_WARN_SHOWN locations per label plus a count of the rest, and the record list holds every location
    Why a separate record list: a summarized list does not show where to fix, so the sentence warnings could not all be reviewed"""
    terms, forbidden = _strategy_wording(work)
    # section IDs in the responding section column are turned into manuscript files of the section ledger to set the scope. File name fragments are compared as written
    ledger = os.path.join(work, F_LEDGER)
    sec_files = {r[0]: os.path.basename(r[4]) for r in parse_table_rows(pathlib.Path(ledger).read_text(encoding="utf-8"), "섹션ID")
                 if len(r) > 4 and r[0] and r[4]} if os.path.exists(ledger) else {}
    files = manuscript_files(work)
    texts = {os.path.basename(f): pathlib.Path(f).read_text(encoding="utf-8") for f in files}
    fails, warns = [], []
    if not files:
        return False, ["no files in 원고/"], [], []
    for r in terms:
        if len(r) < 2 or not r[0] or r[0].startswith("["):
            continue
        rfp_term, use_term = r[0], (r[1] or r[0])
        sec = r[2] if len(r) > 2 else ""
        wanted = {sec_files.get(x.strip(), x.strip()) for x in re.split(r"[,，/]", sec) if x.strip()}
        scope = {k: v for k, v in texts.items() if not wanted or any(w in k for w in wanted)} or texts
        hits = sum(v.count(use_term) for v in scope.values())
        if hits == 0:
            fails.append(f"wording '{use_term}' (RFP '{rfp_term}') appears 0 times (scope {sec or 'all'})")
        variants = {k for k, v in texts.items() if rfp_term != use_term and rfp_term in v}
        if variants:
            warns.append(f"RFP notation '{rfp_term}' mixed with proposal notation '{use_term}': {sorted(variants)}")
    if work_kind(work) == "proposal":   # writing the IDs is a requirement for proposals. Reports and plans do not write requirement numbers in the body
        id_fails, id_warns = _requirement_id_findings(work, texts)
        fails += id_fails
        warns += id_warns
    raw_lines = {k: v.splitlines() for k, v in texts.items()}
    cite_starts = {k: citation_starts(v) for k, v in raw_lines.items()}
    # the wording of cited works is outside prohibited expressions and sentence warnings, so the checks read lines with citation entries masked
    cited_lines = {k: [mask_citation_entries(raw, start) for raw, start in zip(v, cite_starts[k])] for k, v in raw_lines.items()}
    for term in dict.fromkeys(FORBIDDEN_DEFAULT + forbidden):
        if not term:
            continue
        for k, lines in cited_lines.items():
            for i, (ln, start) in enumerate(zip(lines, cite_starts[k]), 1):
                if term in ln:
                    fails.append(f"prohibited expression '{term}' {k}:{i}{citation_hint(start)}")
    record_warns = list(warns)
    for pat, label in SENTENCE_WARN:
        found = []
        in_citation = label in CITATION_CHECKED   # a warning that also applies to citation entries is checked on the unmasked line
        for k, lines in raw_lines.items():
            for i, (raw, cited, start) in enumerate(zip(lines, cited_lines[k], cite_starts[k]), 1):
                if raw.strip().startswith("|") or raw.strip().startswith(">"):
                    continue
                if re.search(pat, raw if in_citation else cited):
                    found.append(f"{label} {k}:{i} {raw.strip()[:50]}{'' if in_citation else citation_hint(start)}")
        warns += found[:SENTENCE_WARN_SHOWN]
        if len(found) > SENTENCE_WARN_SHOWN:
            warns.append(f"{label} and {len(found) - SENTENCE_WARN_SHOWN} more")
        record_warns += found
    return not fails, fails, warns, record_warns


def check_residual(work: str) -> tuple[bool, list[str], list[str]]:
    """Locations of leftover [확인] in pre-diagnosis and planning reports. Not counted in the verdict and used as the list of user questions at step 5"""
    warns = []
    for f in manuscript_files(work):
        for i, ln in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if "[확인" in ln:
                warns.append(f"leftover [확인] {os.path.basename(f)}:{i} {ln.strip()[:60]} (resolve by asking the user before delivery)")
    return True, [], warns


MANUAL_HEADING = "## 수동 기록"   # section of 05_점검기록.md preserved when check all reruns


def write_check_report(work: str, auto_lines: list[str]):
    """Rewrite the automatic verdict results while preserving the manual records section and below. Keeps records of self-review, render review, and discretionary adjustments from being erased by reruns"""
    path = os.path.join(work, F_REPORT)
    old = pathlib.Path(path).read_text(encoding="utf-8") if os.path.exists(path) else ""
    i = old.find(MANUAL_HEADING)
    manual = old[i:] if i >= 0 else f"{MANUAL_HEADING}\n\n- Records of self-review, render review, and discretionary adjustments. This section and below are preserved even when check all reruns\n"
    pathlib.Path(path).write_text("\n".join(auto_lines).rstrip() + "\n\n" + manual, encoding="utf-8")


# Self-review record per manuscript file (pre-diagnosis report, planning report). A `- (Review) file name: defects found and fixes made` line in the manual records section
# Why: a review that reads the whole document at once can hardly confirm the defects of each file in a large document. The record of the per-file review becomes a condition of check all and build
REVIEW_KINDS = ("report", "plan")
REVIEW_LINE_RE = re.compile(r"^\s*[-+*]\s*\((?:Review|검토)\)\s*(.+?\.md)\s*(?:[:：]|$)", re.M)   # English or Korean label
REVIEW_ABSENT_LABEL = ("no review record for {name} (read the file again, run the deletion test, the author-subject check, and the name check, then write a "
                       "`- (Review) {name}: defects found and fixes made` line under the `{heading}` section of {report})")


def check_review(work: str) -> tuple[bool, list[str], list[str]]:
    """Check that every manuscript file has a review record line in the manual records section. A record is identified by the file name
    Manuscript changes after the record are not detected (the re-review rule is in the SKILL.md Checks section)"""
    path = os.path.join(work, F_REPORT)
    text = pathlib.Path(path).read_text(encoding="utf-8") if os.path.exists(path) else ""
    i = text.find(MANUAL_HEADING)
    manual = text[i:] if i >= 0 else ""
    reviewed = {os.path.basename(m.group(1).strip().strip("`")) for m in REVIEW_LINE_RE.finditer(manual)}
    fails = [REVIEW_ABSENT_LABEL.format(name=os.path.basename(f), report=F_REPORT, heading=MANUAL_HEADING)
             for f in manuscript_files(work) if os.path.basename(f) not in reviewed]
    return not fails, fails, []


def manuscript_hash(work: str) -> str:
    """Fingerprint of the manuscripts check all judged. The basis on which build detects manuscript changes after the verdict. Includes the module overview table because build inserts it into the manuscripts"""
    import hashlib
    h = hashlib.sha256()
    for f in manuscript_files(work) + [p for p in [module_table_path(work)] if os.path.exists(p)]:
        h.update(os.path.basename(f).encode("utf-8"))
        h.update(pathlib.Path(f).read_bytes())
    labels = load_state(work).get("labels")
    if labels and os.path.exists(labels):  # the label file changes how manuscript notation is recognized, so it is part of the fingerprint. Without a record the fingerprint is as before
        h.update(b"labels")
        h.update(pathlib.Path(labels).read_bytes())
    return h.hexdigest()


def check_fill(work: str) -> tuple[bool, list[str], list[str]]:
    fails, warns = [], []
    for f in [x for pre in PREFIX_FILL for x in manuscript_files(work, pre)]:
        name = os.path.basename(f)
        for i, ln in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if "[확인" in ln:
                fails.append(f"leftover substitution {name}:{i} {ln.strip()[:60]}")
        rows = parse_table_rows(pathlib.Path(f).read_text(encoding="utf-8"), "참여율")
        if rows:
            hdr_line = next(ln for ln in pathlib.Path(f).read_text(encoding="utf-8").split("\n") if "참여율" in ln and ln.strip().startswith("|"))
            cols = [c.strip() for c in hdr_line.strip().strip("|").split("|")]
            ci = next(i for i, c in enumerate(cols) if "참여율" in c)
            total = 0.0
            for r in rows:
                if len(r) > ci and re.search(r"\d", r[ci]):
                    v = float(re.sub(r"[^\d.]", "", r[ci]) or 0)
                    total += v
                    if v > 100:
                        fails.append(f"participation rate over 100% {name}: {r[0]} {v:g}%")
            warns.append(f"{name} participation rate total {total:g}% (compare with the person-month calculation)")
    # [확인] in the original part is a temporary marker while writing. The verdict is unchanged, and only leftover locations are reported for user questions before delivery
    for f in [x for pre in PREFIX_ORIGINAL for x in manuscript_files(work, pre)]:
        name = os.path.basename(f)
        for i, ln in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if "[확인" in ln:
                warns.append(f"leftover [확인] in the original part {name}:{i} {ln.strip()[:60]} (resolve by asking the user before delivery)")
    return not fails, fails, warns


# output types that fix the whitelist and their not-fixed notices. The fixing condition is in _whitelist_ready
WHITELIST_PENDING = {
    "proposal": "whitelist not fixed (module overview table missing or [확인] left in the key wording dictionary). Fixed at the first check tone after step 2 is complete",
    "rnd": "whitelist not fixed (project design file not approved or [확인] left in the key wording dictionary). Fixed at the first check tone after the project design file is approved",
}
ACRONYM_RE = re.compile(r"[A-Z][A-Z0-9&]+")   # uppercase English abbreviations (RFP, ISP) go into the whitelist even when short. Short Korean nouns are excluded because they hide other verdicts


def _whitelist_terms(work: str) -> list[str]:
    """Collect terms of the key wording dictionary (proposal, R&D plan) or the RFP terms table of the diagnosis file (pre-diagnosis report), and Module and Task names of the module overview table."""
    terms: list[str] = []
    for r in _strategy_wording(work)[0]:
        terms += [c.strip() for c in r[:2] if c.strip() and "[확인]" not in c]
    diag = os.path.join(work, F_DIAGNOSIS)
    if os.path.exists(diag):  # pre-diagnosis report: original RFP terms and manuscript notation in the RFP terms table of the diagnosis file (domain terms such as '평가위원' in R&D evaluation engagements)
        for r in parse_table_rows(pathlib.Path(diag).read_text(encoding="utf-8"), "RFP 용어"):
            terms += [c.strip() for c in r[:2] if c.strip() and "[확인]" not in c]
    mod = module_table_path(work)
    if os.path.exists(mod):
        for r in parse_table_rows(pathlib.Path(mod).read_text(encoding="utf-8"), "Module"):
            for c in r[:2]:
                name = TASK_BAND_RE.sub(lambda m: m.group(3), c.strip())
                if name:
                    terms.append(name)
    terms = [t for t in dict.fromkeys(terms)
             if (len(t) >= WHITELIST_MIN_LEN or ACRONYM_RE.fullmatch(t)) and "[확인]" not in t]
    return sorted(terms, key=len, reverse=True)   # mask longer terms first to prevent partial matches


def _whitelist_ready(work: str) -> bool:
    """The fixing point is after step 2 is complete: the module overview table exists and no [확인] remains in the key wording dictionary.
    An R&D plan has no module overview table, so the approval record of the project design file is the condition.
    Why: fixing before the framework is settled misjudges normal dictionary filling and module name finalization as a source change FAIL."""
    if work_kind(work) == "rnd":
        if not design_approved(os.path.join(work, F_RND_DESIGN)):
            return False
    elif not os.path.exists(module_table_path(work)):
        return False
    rows = _strategy_wording(work)[0]
    return bool(rows) and not any("[확인]" in c for r in rows for c in r[:2])


def _lock_whitelist(work: str, terms: list[str], reset: bool) -> tuple[str | None, str | None]:
    """When the fixing conditions are met, fix the whitelist in state.json. If the sources change afterward, return (FAIL reason, None); if not fixed, return (None, WARN reason).
    Why: blocks appending terms to the dictionary or module names to avoid FAIL. Release is allowed only with --reset-whitelist on the user's instruction."""
    st = load_state(work)
    locked = st.get("whitelist")
    if locked is None and not reset and not _whitelist_ready(work):
        return None, WHITELIST_PENDING[work_kind(work)]
    if locked is None or reset:
        st["whitelist"] = {"terms": terms, "locked_at": datetime.now().isoformat(timespec="seconds")}
        save_state(work, st)
        return None, None
    added = sorted(set(terms) - set(locked["terms"]))
    removed = sorted(set(locked["terms"]) - set(terms))
    if added or removed:
        return f"whitelist source changed (fixed {locked['locked_at']}). Added {added[:5]} removed {removed[:5]}. With a user instruction, `check tone --reset-whitelist`", None
    return None, None


# Usage check notice for flagged vocabulary that the whitelist masks from the tone check
# Why: a term registered in the dictionary (인터페이스, 게이트웨이, 평가위원회, and so on) is masked from the tone check, so a use that describes people or organizations can stay unchecked. The warning lists the terms and occurrence counts for the writer to check in the manuscripts
WHITELIST_AUDIT_LABEL = "whitelist terms that contain flagged vocabulary ({n} terms): {items}. Check in the manuscripts that each term is used as an original RFP term, a confirmed name, or the name of a technical object (a system, data, equipment, a work product, and so on)"
WHITELIST_AUDIT_ITEM = "{term} ({count})"


def tone_fail_patterns(kind: str) -> list[tuple[str, str]]:
    """FAIL list of the tone check. The common lists plus the per-type list (TONE_FAIL_BY_KIND)"""
    return TONE_FAIL + FRAMEWORK_FAIL + TONE_FAIL_BY_KIND.get(kind, [])


def _masked_tone_terms(work: str, terms: list[str], kind: str) -> list[tuple[str, int]]:
    """Whitelist terms that contain flagged vocabulary of the tone check, with their occurrence counts in the manuscripts. Terms with zero occurrences are left out
    terms is sorted with longer terms first. A counted term is masked in the text before the next term is counted, so a short term inside a longer term is not counted twice"""
    tone_terms = {t for t in terms if any(re.search(pat, t) for pat, _ in tone_fail_patterns(kind))}
    if not tone_terms:
        return []
    body = "\n".join(pathlib.Path(f).read_text(encoding="utf-8") for f in manuscript_files(work))
    found = []
    for t in terms:
        count = body.count(t)
        if count:
            body = body.replace(t, WHITELIST_MASK * len(t))
            if t in tone_terms:
                found.append((t, count))
    return found


def _mask_whitelist(ln: str, terms: list[str]) -> str:
    for t in terms:
        if t in ln:
            ln = ln.replace(t, WHITELIST_MASK * len(t))
    return ln


def _source_body_start(raw: str) -> tuple[int, bool] | None:
    """For a source line, (start of the text after the source label, whether the next line is read on). Otherwise None.
    The order follows the typesetter parser (lib.parse_markdown): quote line (>), line starting with a source label, ※ note line, ※ note inside a bullet"""
    st = raw.strip()
    reads_next = True
    if st.startswith(">"):
        text = st.lstrip("> ")
    elif lib.SOURCE_RE.match(st):
        text = st
    elif (note := lib._note_text(st)) is not None:
        text = note
    elif (m := lib.BULLET_RE.match(raw)) and (note := lib._note_text(m.group(2).strip())) is not None:
        text, reads_next = note, False   # the parser does not read on after a ※ source line inside a bullet
    else:
        return None
    label = lib.SOURCE_RE.match(text)
    if not label:
        return None
    return len(raw.rstrip()) - len(text) + label.end(), reads_next


def citation_starts(lines: list[str]) -> list[int | None]:
    """For each line, the start of the text that holds citation entries. None for lines other than source lines, lines read on from them, and footnote definitions.
    Why reuse the parser rules: the lines the checks read as citation places must be the lines the typesetter sets as source rows or footnotes"""
    starts: list[int | None] = []
    row_open = False   # the previous source line ended with the source separator, so the next line is read as the same source row
    for raw in lines:
        st = raw.strip()
        start, reads_next = None, False
        if row_open and lib._is_source_tail(raw):
            start, reads_next = len(raw.rstrip()) - len(st.lstrip("> ")), True
        elif (m := lib.FOOTNOTE_DEF_RE.match(st)):
            start = len(raw.rstrip()) - len(st) + m.start(2)
        elif (found := _source_body_start(raw)) is not None:
            start, reads_next = found
        starts.append(start)
        row_open = reads_next and st.endswith(lib.SOURCE_SEP)
    return starts


def mask_citation_entries(raw: str, start: int | None) -> str:
    """The line with citation entries replaced by mask characters of the same length. The text after start is divided by the source separator and only entries in the bibliographic format are masked"""
    if start is None:
        return raw
    entries = [CITATION_MASK * len(e) if CITATION_ENTRY_RE.match(e) else e for e in raw[start:].split(lib.SOURCE_SEP)]
    return raw[:start] + lib.SOURCE_SEP.join(entries)


def mask_citations(lines: list[str]) -> list[str]:
    """Manuscript lines with citation entries masked (line count and character positions kept)"""
    return [mask_citation_entries(raw, start) for raw, start in zip(lines, citation_starts(lines))]


def citation_hint(start: int | None) -> str:
    """Guidance appended to a finding from a source line or footnote definition. Empty string for other lines"""
    return CITATION_HINT if start is not None else ""


def period_check_text(raw: str, cite_start: int | None) -> str | None:
    """Text for the period check. A summary box directive line gives the summary sentence inside the parentheses, a level line gives the line with citation entries masked, and any other line gives None.
    Why citation entries are masked: periods in a citation entry (p. 12, op. cit.) are bibliographic notation. Commentary on the same line is checked as is"""
    if (m := SUMMARY_LINE_RE.match(raw.strip()) or EMPHASIS_SENTENCE_RE.match(raw.strip())):
        return m.group(1)
    if HIER_LINE_RE.match(raw) and not PERIOD_EXEMPT_RE.match(raw):
        return mask_citation_entries(raw, cite_start)
    return None


def _client_term_findings(ln: str) -> tuple[list[str], list[str]]:
    """Agency naming verdict. '발주처' in subject position and unfilled naming slots are FAIL, other '발주처' are WARN.
    Why: some uses such as '발주처 협의' conventionally remain, so a blanket FAIL gives many false positives. Only repeated subjects are a certain defect."""
    body = CLIENT_HEADER_CELL_RE.sub("|", ln)
    fails, warns = [], []
    if CLIENT_SLOT_RE.search(body):
        fails.append(CLIENT_SLOT_LABEL)
    if CLIENT_SUBJECT_RE.search(body):
        fails.append(CLIENT_SUBJECT_LABEL)
    elif CLIENT_TERM_RE.search(body):
        warns.append(CLIENT_TERM_LABEL)
    return fails, warns


def check_tone(work: str, reset_whitelist: bool = False, kind: str = "proposal") -> tuple[bool, list[str], list[str]]:
    fails, warns = [], []
    terms = _whitelist_terms(work)
    masked = _masked_tone_terms(work, terms, kind)
    if masked:
        warns.append(WHITELIST_AUDIT_LABEL.format(n=len(masked), items=", ".join(WHITELIST_AUDIT_ITEM.format(term=t, count=n) for t, n in masked)))
    # whitelist fixing applies to the types that hold a key wording dictionary (proposal, R&D plan). Reports and plans only mask the collected terms
    lock_fail, lock_warn = _lock_whitelist(work, terms, reset_whitelist) if kind in WHITELIST_PENDING else (None, None)
    if lock_fail:
        fails.append(lock_fail)
    if lock_warn:
        warns.append(lock_warn)
    for f in manuscript_files(work):
        name = os.path.basename(f)
        lines = pathlib.Path(f).read_text(encoding="utf-8").splitlines()
        for i, (raw, cite_start) in enumerate(zip(lines, citation_starts(lines)), 1):
            ln = _mask_whitelist(mask_citation_entries(raw, cite_start), terms)
            st = ln.strip()
            if lib.FIT_RE.match(st):   # an adjustment line is notation for the typesetter, so the tone check skips it
                continue
            in_cell = st.startswith("|")
            where = f"{name}:{i} {raw.strip()[:50]}{citation_hint(cite_start)}"
            for pat, label in tone_fail_patterns(kind):
                if in_cell and "cross reference" in label:  # Task and Module numbers in table cells are normal use in overview, quick-reference, and schedule tables
                    continue
                if (TASK_BAND_RE.match(st) or st.startswith("<표>") or WIDTH_SPEC_RE.match(st)) and "cross reference" in label:
                    continue
                if (hit := re.search(pat, ln)):
                    # Why show the matched word: one check groups several words, so the guidance text alone does not tell which word to fix
                    fails.append(f"{label} [{hit.group().strip()}] {where}")
            for pat, label in TONE_WARN:
                if re.search(pat, ln):
                    warns.append(f"{label} {where}")
            client_fail, client_warn = _client_term_findings(ln)
            fails += [f"{label} {where}" for label in client_fail]
            warns += [f"{label} {where}" for label in client_warn]
            if (sentence := period_check_text(raw, cite_start)) is not None:
                if PERIOD_MID_RE.search(sentence):
                    fails.append(f"two sentences on one level item (sentences joined by a period. Split the second sentence into a separate level) {where}")
                elif PERIOD_END_RE.search(sentence):
                    fails.append(f"period at line end (no period after a nominal ending) {where}")
    return not fails, fails, warns


def _table_blocks(lines: list[str]) -> list[tuple[int, list[list[str]]]]:
    blocks, i = [], 0
    while i < len(lines):
        if lines[i].strip().startswith("|"):
            j = i
            rows = []
            while j < len(lines) and lines[j].strip().startswith("|"):
                if not TABLE_SEP_RE.match(lines[j].strip()):
                    rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            blocks.append((i + 1, rows))
            i = j
            continue
        i += 1
    return blocks


def _is_value_cell(cell: str) -> bool:
    text = cell.replace(" ", "")
    return bool(NUM_CELL_RE.match(text)) or text in ("-", "–")


def _resolved_labels(rows: list[list[str]]) -> list[list[str]]:
    """List of name cells per row. Merge marks ('^' for the cell above, '<' for the left cell) are replaced by the text of the cell they point to.
    The name cells run up to the first value cell in rows that hold a total name. This keeps name cells that write a stage or year as a number from being read as values"""
    width = 0
    for r in rows:
        first_value = next((ci for ci, cell in enumerate(r) if _is_value_cell(cell)), len(r))
        if any(SUM_LABEL_RE.match(cell) or SUM_SUFFIX_RE.match(cell) for cell in r[:first_value]):
            width = max(width, first_value)
    out: list[list[str]] = []
    for r in rows:
        labels = []
        for ci, cell in enumerate(r[:width]):
            if cell == "^" and out and ci < len(out[-1]):
                cell = out[-1][ci]
            elif cell == "<" and labels:
                cell = labels[-1]
            labels.append(cell)
        out.append(labels)
    return out


def _cell_number(row: list[str], c: int) -> float | None:
    """Value of a cell used in a sum. None for a non-numeric cell"""
    if c >= len(row):
        return None
    text = row[c].replace(" ", "")
    return float(text.replace(",", "").rstrip("%")) if NUM_CELL_RE.match(text) else None


def _sum_tolerance(vals: list[float], shown: float) -> float:
    """Tolerance for the total comparison. A column of integers allows only accumulated rounding (0.5 per value), and a column with decimals keeps the earlier criterion (0.5%).
    Why: with a ratio criterion on an amount table in thousand-won units, differences of several hundred thousand would pass."""
    if all(float(v).is_integer() for v in [*vals, shown]):
        return 0.5 * len(vals)
    return max(0.05, abs(sum(vals)) * 0.005)


def check_numbers(work: str) -> tuple[bool, list[str], list[str]]:
    """Recalculate the total rows and composition ratio columns of tables. Replaces the model's mental arithmetic.
    Why compare by range: in a table with several layers of total rows, such as year totals, stage subtotals and a grand total, each total row adds a different range.
    A total row passes when its value matches one of the sums of detail rows from after an earlier total row (or the start of the table) up to the row before it.
    A row with a category name beside the total name, such as '총계 | 현금', is also compared with the sum of detail rows that carry the same category name."""
    fails, warns = [], []
    for f in manuscript_files(work):
        name = os.path.basename(f)
        lines = pathlib.Path(f).read_text(encoding="utf-8").splitlines()
        for start, rows in _table_blocks(lines):
            if len(rows) < 3:
                continue
            data = rows[1:]
            labels = _resolved_labels(data)
            exact = [any(SUM_LABEL_RE.match(cell) for cell in ls) for ls in labels]
            is_sum = [e or any(SUM_SUFFIX_RE.match(cell) for cell in ls) for e, ls in zip(exact, labels)]
            body = [r for r, s in zip(data, is_sum) if not s]
            bounds = [0] + [i + 1 for i, s in enumerate(is_sum) if s]   # positions where a summing range can start
            for i, tr in enumerate(data):
                if not is_sum[i]:
                    continue
                qualifiers = [cell for cell in labels[i] if cell and not SUM_LABEL_RE.match(cell) and not SUM_SUFFIX_RE.match(cell)]
                for c in range(len(labels[i]), min(len(tr), len(rows[0]))):
                    shown = _cell_number(tr, c)
                    if shown is None or RATIO_HEADER_RE.search(rows[0][c]) or tr[c].rstrip().endswith("%"):
                        continue   # ratio column. The composition ratio warning below checks the sum of composition ratios
                    candidates = []
                    for b in (x for x in bounds if x < i):
                        window = [k for k in range(b, i) if not is_sum[k]]
                        groups = [window] + [[k for k in window if q in labels[k]] for q in qualifiers]
                        for group in groups:
                            vals = [v for k in group if (v := _cell_number(data[k], c)) is not None]
                            if vals:
                                candidates.append((sum(vals), _sum_tolerance(vals, shown)))
                    if not candidates:
                        continue
                    nearest, tolerance = min(candidates, key=lambda x: abs(x[0] - shown) - x[1])
                    if abs(shown - nearest) > tolerance:
                        row_name = " ".join(dict.fromkeys(x for x in labels[i] if x and x != "^"))
                        msg = f"total mismatch {name}:{start} row '{row_name}' column '{rows[0][c]}' shown {shown:,.10g} calculated {nearest:,.10g}"
                        (fails if exact[i] else warns).append(msg if exact[i] else msg + " (a row assumed to be a total row. No action if it is an item name)")
            for c in range(1, len(rows[0])):
                if not re.search(r"(비율|비중|구성비|점유율|%)", rows[0][c]):
                    continue
                vals = [float(r[c].replace(",", "").rstrip("%")) for r in body
                        if c < len(r) and NUM_CELL_RE.match(r[c].replace(" ", ""))]
                if len(vals) >= 3 and 90 < sum(vals) < 110 and abs(sum(vals) - 100) > 0.5:
                    warns.append(f"composition ratio total {sum(vals):.1f}% {name}:{start} column '{rows[0][c]}'")
    return not fails, fails, warns




# ═══════════════════════════════════════════════════════════════════════
# 7-2. Volume unit verdict (check volume)
# ═══════════════════════════════════════════════════════════════════════
def count_warnings(elems: list[Element]) -> list[str]:
    """Return as warnings the points where the number of sibling items exceeds the cap for the level. Reported once per group, at the first overrun.
    Why: sibling items over the cap blur the point, so this signals splitting into subsections or converting to a table"""
    out: list[str] = []
    squares = circles = dashes = 0
    sec_name = sq_name = ci_name = ""
    year_level = None   # level of a year-unit heading. Below it each year lists □ items per institution, so the □ count warning is skipped
    for e in elems:
        if e.kind in ("heading", "band"):
            squares = circles = dashes = 0
            sec_name, sq_name, ci_name = e.text[:24], "", ""
            if e.kind == "heading":
                if YEAR_UNIT_RE.search(e.text):
                    year_level = e.level
                elif year_level is not None and e.level <= year_level:
                    year_level = None
        elif e.kind == "square":
            squares += 1
            if squares == SQUARE_PER_SECTION_MAX + 1 and year_level is None:
                out.append(f"[level count] '{sec_name}' has {squares} or more □ (cap {SQUARE_PER_SECTION_MAX}). Group into subsections (###)")
            circles = dashes = 0
            sq_name, ci_name = e.text[:24], ""
        elif e.kind == "circle":
            circles += 1
            if sq_name and circles == CIRCLE_PER_SQUARE_MAX + 1:
                out.append(f"[level count] □ '{sq_name}' has {circles} or more ❍ (cap {CIRCLE_PER_SQUARE_MAX}). Split the □")
            dashes, ci_name = 0, e.text[:24]
        elif e.kind == "dash":
            dashes += 1
            if ci_name and dashes == DASH_PER_CIRCLE_MAX + 1:
                out.append(f"[level count] ❍ '{ci_name}' has {dashes} or more hyphens (cap {DASH_PER_CIRCLE_MAX}). Convert to a table")
    return out


# targets of the empty level line warning: paragraph element kinds that start with a level mark, and the element text left when no content follows the mark
# (a hyphen written alone without a space, and the like, is read as a plain paragraph by the parser, so the mark stays as the text)
BULLET_KINDS = ("square", "circle", "dash", "dot", "note")
BARE_BULLET_TEXTS = ("", "-", "*", "+")


def check_volume(path: str, original: bool | None = None, style: bool | None = None) -> tuple[bool, list[str], list[str]]:
    """Two or more ❍ and two or more evidence lines (hyphen, ※) per □, one or more tables or figures per Task, and lower bounds on body characters.
    Why: well-written proposals build volume by filling composition units without stretching sentences. It is the only path that keeps both the short-sentence discipline and the volume."""
    elems, _ = parse_for_check(path)
    fails, warns = [], []
    squares: list[dict] = []
    tasks: list[dict] = []
    cur_sq = cur_task = None
    if original is None:
        original = manuscript_kind(path)[:1] in PREFIX_ORIGINAL
    if style is None:  # □ heading line cap and level count warnings. Planning reports get only these warnings, without lower bounds
        style = original
    prev_text = ""
    for e in elems:
        if e.kind in BULLET_KINDS and e.text.strip() in BARE_BULLET_TEXTS:   # Why: a line with only a mark and no content goes into the delivered file as an empty bullet paragraph
            warns.append(f"[empty level line] the line after '{prev_text[:24]}' has only a level mark and no content, so it is typeset as an empty bullet paragraph. Fill in the content or delete the line")
        elif e.text.strip():
            prev_text = e.text.strip()
        if e.kind == "band" and e.data.get("kind") == "task":
            cur_task = {"name": e.text[:30], "blocks": 0, "chars": 0}
            tasks.append(cur_task)
            cur_sq = None
        elif e.kind == "band" or e.kind == "heading":
            cur_sq = None
        elif e.kind == "square":
            cur_sq = {"name": e.text[:30], "title": e.text, "circle": 0, "evidence": 0, "chars": len(e.text), "block_first": False}
            squares.append(cur_sq)
        elif e.kind == "summary":   # a summary box is left out of the □ composition units and character counts. Only the line count and line length are checked
            if len(e.data["lines"]) > SUMMARY_LINES_DEFAULT:
                warns.append(f"summary box of {len(e.data['lines'])} lines (default {SUMMARY_LINES_DEFAULT}). Shorten to {SUMMARY_LINES_DEFAULT} lines unless the user set another line count: {e.text[:24]}")
            for ln in e.data["lines"]:
                if len(ln) > LINE_MAX["summary"]:
                    warns.append(f"summary line {len(ln)} characters (2-line cap {LINE_MAX['summary']} characters). Shorten by deleting modifiers and elaboration: {ln[:24]}")
        elif e.kind == "note" and lib.SOURCE_RE.match(e.text):
            continue   # a `※ 출처:` line carries bibliographic data like a `출처:` line. Left out of the ※ line cap, evidence lines, and character counts
        elif e.kind in ("circle", "dash", "dot", "note"):
            if len(e.text) > LINE_MAX[e.kind]:
                warns.append(f"{e.kind} item {len(e.text)} characters ({'1-line' if e.kind == 'note' else '2-line'} cap {LINE_MAX[e.kind]} characters). Split the sentence and add a level, or convert to a table: {e.text[:24]}")
            if cur_sq is not None:
                cur_sq["chars"] += len(e.text)
                if e.kind == "circle":
                    cur_sq["circle"] += 1
                else:
                    cur_sq["evidence"] += 1
        if cur_sq is not None and e.kind in ("table", "image") and cur_sq["circle"] == 0:
            cur_sq["block_first"] = True   # a table or figure comes right under □ without ❍
        if cur_task is not None:
            if e.kind in ("table", "image"):
                cur_task["blocks"] += 1
                cur_task["chars"] += sum(len(c) for row in e.data.get("rows", []) for c in row)
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                cur_task["chars"] += len(e.text)
    for s in squares:
        if s["circle"] == 0:
            fails.append(f"□ '{s['name']}' alone. □ is a point and needs at least one ❍ below it. If only a table follows, first state what the table says as ❍")
        elif s["block_first"]:
            fails.append(f"□ '{s['name']}' has a table or figure right below it without ❍. Place a ❍ stating what the table says before it")
        elif original and s["circle"] < VOLUME_MIN_CIRCLE:
            fails.append(f"□ '{s['name']}' has {s['circle']} ❍ (lower bound {VOLUME_MIN_CIRCLE}). Split claims or merge □")
        if style and len(s["title"]) > SQUARE_TITLE_MAX:
            warns.append(f"□ '{s['name']}' heading {len(s['title'])} characters (one-line cap {SQUARE_TITLE_MAX} characters). Keep only the key words of the judgment and move elaboration to ❍")
        if not original:
            continue
        if s["evidence"] < VOLUME_MIN_EVIDENCE:
            warns.append(f"□ '{s['name']}' evidence lines (hyphen, ※) {s['evidence']} (recommended {VOLUME_MIN_EVIDENCE} or more). Add figures, material names, and cases on the evidence level")
        if s["chars"] < VOLUME_SQUARE_MIN_CHARS:
            warns.append(f"□ '{s['name']}' character count {s['chars']} (recommended {VOLUME_SQUARE_MIN_CHARS} or more)")
    if style:
        warns += count_warnings(elems)
    for t in tasks:
        if t["blocks"] < VOLUME_MIN_BLOCK_PER_TASK:
            fails.append(f"{t['name']} tables or figures {t['blocks']}. Place a filled table fitting the analysis method or a criteria table")
        if t["chars"] < VOLUME_TASK_MIN_CHARS:
            warns.append(f"{t['name']} body character count {t['chars']} (recommended {VOLUME_TASK_MIN_CHARS} or more). Add a named analysis target list, a filled preliminary survey table, a diagnosis item table, or a comparison matrix")
    return not fails, fails, warns


def resolve_manuscript(work: str, name: str) -> str:
    """Resolve the --file path. Searched relative to the current folder, the workspace, and the manuscript folder, in that order"""
    for cand in (name, os.path.join(work, name), os.path.join(work, D_MANUSCRIPT, os.path.basename(name))):
        if os.path.exists(cand):
            return cand
    sys.exit(f"ERROR: manuscript file not found {name} (not found relative to the current folder, the workspace, or {D_MANUSCRIPT}/)")


def cmd_check(a):
    work = a.work
    kind = work_kind(work)
    results = {}
    labels = use_labels(work, a.labels)
    # check all --skip: run without the named checks. The skip and its reason go into 05_점검기록.md and state.json, and build accepts this PASS record
    skips = [x.strip() for x in (a.skip or "").split(",") if x.strip()]
    if skips and a.what != "all":
        sys.exit("ERROR: --skip is for check all only")
    if (bad := [x for x in skips if x not in CHECK_NAMES]):
        sys.exit(f"ERROR: unknown check names {bad} (check names: {', '.join(CHECK_NAMES)})")
    if (extra := [x for x in skips if x not in CHECKS_BY_KIND[kind]]):
        print(f"WARN: --skip {extra} not in the check all list of the {kind} type. Ignored")
    skips = [x for x in CHECKS_BY_KIND[kind] if x in skips]
    reason = a.skip_reason or "no reason given (state one with --skip-reason)"
    if skips:
        print(f"[skipped] {', '.join(skips)} (reason: {reason})")

    def run(name: str) -> bool:
        """Individual checks run regardless of type. all runs the check list for the type (CHECKS_BY_KIND) minus the --skip targets"""
        return a.what == name or (a.what == "all" and name in CHECKS_BY_KIND[kind] and name not in skips)
    if run("rfp"):
        ok, fails, warns = check_rfp(work)
        _print_result("requirement placement", ok, fails, warns)
        record(work, "rfp", ok, {"fails": fails})
        results["requirement placement"] = (ok, fails, warns)
    if run("density"):
        targets = [resolve_manuscript(work, a.file)] if a.file else manuscript_files(work, PREFIX_DENSITY)
        for f in targets:
            ok, fails, warns = check_density(f)
            _print_result(f"density {os.path.basename(f)}", ok, fails, warns)
            record(work, f"density:{os.path.basename(f)}", ok, {"fails": fails})
            results[f"density {os.path.basename(f)}"] = (ok, fails, warns)
    if run("volume"):
        if kind == "proposal":
            targets = [resolve_manuscript(work, a.file)] if a.file else [f for p in PREFIX_VOLUME for f in manuscript_files(work, p)]
        else:
            targets = [resolve_manuscript(work, a.file)] if a.file else manuscript_files(work)
        original = None if kind == "proposal" else kind == "report"   # reports apply composition unit lower bounds to all manuscripts
        for f in targets:
            ok, fails, warns = check_volume(f, original, None if kind == "proposal" else True)
            _print_result(f"volume composition {os.path.basename(f)}", ok, fails, warns)
            record(work, f"volume:{os.path.basename(f)}", ok, {"fails": fails})
            results[f"volume composition {os.path.basename(f)}"] = (ok, fails, warns)
    if run("wording"):
        ok, fails, warns, record_warns = check_wording(work)
        _print_result("wording", ok, fails, warns)
        record(work, "wording", ok, {"fails": fails})
        results["wording"] = (ok, fails, record_warns)
    if run("tone"):
        ok, fails, warns = check_tone(work, a.reset_whitelist, kind)
        _print_result("tone and vocabulary", ok, fails, warns)
        record(work, "tone", ok, {"fails": fails})
        results["tone and vocabulary"] = (ok, fails, warns)
    if run("numbers"):
        ok, fails, warns = check_numbers(work)
        _print_result("figure check", ok, fails, warns)
        record(work, "numbers", ok, {"fails": fails})
        results["figure check"] = (ok, fails, warns)
    if run("fill"):
        name = "common part substitution" if kind == "proposal" else "leftover confirmation markers"
        ok, fails, warns = check_fill(work) if kind == "proposal" else check_residual(work)
        _print_result(name, ok, fails, warns)
        record(work, "fill", ok, {"fails": fails})
        results[name] = (ok, fails, warns)
    if a.what == "all" and kind in REVIEW_KINDS:   # the review record is a condition independent of language, so it is not a --skip target
        ok, fails, warns = check_review(work)
        _print_result("review record", ok, fails, warns)
        record(work, "review", ok, {"fails": fails})
        results["review record"] = (ok, fails, warns)
    if a.what == "all":
        out = ["# 점검기록", f"- Run {datetime.now().isoformat(timespec='minutes')}"] + ([f"- Labels {labels}"] if labels else []) + [""]
        if skips:
            out += ["## Skipped checks", f"- (skipped) {', '.join(skips)} (check all --skip)", f"- (reason) {reason}", ""]
        for name, (ok, fails, warns) in results.items():
            out.append(f"## {name} {'PASS' if ok else 'FAIL'}")
            out += [f"- (defect) {f}" for f in fails] + [f"- (warning) {w}" for w in warns] + [""]
        write_check_report(work, out)
        allok = all(v[0] for v in results.values())
        st = load_state(work)
        st["stages"]["check"] = datetime.now().isoformat(timespec="seconds")
        st["checks"]["all"] = {"pass": allok, "hash": manuscript_hash(work),
                               **({"skipped": skips, "skip_reason": reason} if skips else {})}
        save_state(work, st)
        print(f"{'OK' if allok else 'FAIL'}: {F_REPORT} recorded. {'build may proceed' if allok else 'fix defects and rerun'}")
        sys.exit(0 if allok else 1)


# ═══════════════════════════════════════════════════════════════════════
# 8. Typesetting, render, and skeleton commands (the typesetter body is hwpx_report.py)
# ═══════════════════════════════════════════════════════════════════════
def _profile_for_builder(profile: dict) -> dict:
    """lib.Builder validates every profile value as a style name, so pass a copy without keys that are not style names (sizes, format strings, band settings)."""
    return {k: v for k, v in profile.items() if not k.endswith("_pt") and k not in PROFILE_EXTRA_KEYS}


def docx_spec(profile: dict, keep_next: bool = True, widow: bool = False) -> dict:
    """Template definition passed to the docx writer. Uses only the settings values (SKELETON_*) shared with the hwpx skeleton. keep_next and widow are the paragraph break settings"""
    return {"fonts": {"body": SKELETON_FONT_BODY, "head": SKELETON_FONT_HEAD}, "color": SKELETON_TEXT_COLOR,
            "styles": SKELETON_BASE_STYLES + with_break_options(profile_styles(profile), keep_next, widow),
            "glyphs": SKELETON_GLYPHS, "glyph_em": SKELETON_GLYPH_EM,
            "bullet_offset": int(SKELETON_BULLET_OFFSET), "toc_tab": SKELETON_TOC_TAB_POS, "band_border_mm": BAND_BORDER_W_MM,
            "space_em": SKELETON_SPACE_EM, "divider_top_lines": DIVIDER_TOP_LINES,
            "page": {"width": SKELETON_PAGE_SIZE[0], "height": SKELETON_PAGE_SIZE[1], **SKELETON_PAGE_MARGIN}}


def work_kind(work: str | None) -> str:
    """Output type of the workspace (init --kind). Proposal if there is no record"""
    return (load_state(work).get("kind") if work else None) or "proposal"


def module_table_parent(files: list[str]) -> str | None:
    """Return the file whose heading (# or ##) the module overview table sits under. If the overview table file has a heading before the table, the file itself.
    Why: if the overview table file has no chapter or section heading, the table is typeset under the last section of the previous file (proposer general status in the default composition)."""
    parent = None
    for f in files:
        is_table_file = manuscript_kind(f).endswith(MODULE_TABLE_SUFFIX)
        for ln in pathlib.Path(f).read_text(encoding="utf-8").split("\n"):
            st = ln.strip()
            if is_table_file and (st.startswith("|") or caption_start(st)):
                return parent
            if re.match(r"^#{1,2} ", st):
                parent = f
    return None


FOOTNOTE_REF_RE = re.compile(r"\[\^([^\]]+)\]")


def inline_note_footnotes(text: str, footnotes: dict) -> str:
    """Note rows below tables and figures are transparent table rows that cannot hold footnotes, so footnote notation prints as literal text.
    Write the footnote content out in parentheses and warn to fix the manuscript"""
    def repl(m):
        body = footnotes.get(m.group(1), "")
        label = re.sub(r"^f\d+-", "", m.group(1))   # the file scope prefix added when merging is not in the manuscript, so it is removed in the notice
        print(f"WARN: footnote [^{label}] on a note line below a table typeset as a parenthesized source. Move it to a `※ 출처:` line in the manuscript")
        return f" ({body})" if body else ""
    return FOOTNOTE_REF_RE.sub(repl, text)
FOOTNOTE_DEF_LINE_RE = re.compile(r"^\[\^([^\]]+)\]:", re.M)


def scope_footnotes(text: str, scope: str) -> tuple[str, list[str]]:
    """Attach a file scope prefix to footnote labels. The merge parser collects footnote definitions into one dictionary keyed by label,
    so using [^1] in every file lets a later file's definition overwrite an earlier file's footnote. Returns: (converted manuscript, list of warnings)"""
    defs = FOOTNOTE_DEF_LINE_RE.findall(text)
    warns = [f"duplicate footnote definition [^{x}]" for x in sorted({d for d in defs if defs.count(d) > 1})]
    undefined = sorted(set(FOOTNOTE_REF_RE.findall(text)) - set(defs))
    warns += [f"footnote without definition [^{x}] (typeset as an empty footnote)" for x in undefined]
    return FOOTNOTE_REF_RE.sub(lambda m: f"[^{scope}-{m.group(1)}]", text), warns


def cmd_build(a):
    work = a.input if os.path.isdir(a.input) else None
    kind = work_kind(work)
    use_labels(work, a.labels)
    profile_key = a.profile or KINDS[kind]["profile"]
    profile = PROFILES.get(profile_key) if profile_key in PROFILES else json.loads(pathlib.Path(profile_key).read_text(encoding="utf-8"))
    profile = lib.apply_format_labels(profile)   # label formats.* override the heading number formats when present
    formats = ("hwpx", "docx") if a.format == "both" else (a.format,)
    if "docx" in formats and (a.skeleton or profile_key not in PROFILES):
        sys.exit("ERROR: docx supports only the default template (settings definitions). Typeset client templates (--skeleton, profile JSON) with --format hwpx")
    skeleton = None
    keep_next, widow = a.keep_next == "on", a.widow_orphan   # paragraph break settings. They apply to the default template
    if "hwpx" in formats:
        if a.skeleton:
            skeleton = a.skeleton
            if not keep_next or widow:
                print("INFO: [paragraph break settings] a client template keeps the settings of its own styles, so --keep-next and --widow-orphan are not applied")
        elif profile_key in PROFILES:  # default profile: created in _양식/ of the workspace (for a single manuscript, the folder holding it)
            skeleton = write_default_skeleton(work or os.path.dirname(os.path.abspath(a.input)), profile, keep_next, widow)
        else:
            sys.exit("ERROR: with a profile JSON, also set the skeleton hwpx with --skeleton")
        if not os.path.exists(skeleton):
            sys.exit(f"ERROR: skeleton not found {skeleton}")
    if work:  # workspace: merge 원고/*.md in file name order
        files = manuscript_files(work)
        if not files:
            sys.exit(f"ERROR: no manuscripts in {work}/{D_MANUSCRIPT}/")
        merged = os.path.join(work, D_DELIVER, "_합본.md")
        os.makedirs(os.path.dirname(merged), exist_ok=True)
        has_design = os.path.exists(os.path.join(work, F_MODULE_TABLE))
        inserted = 0
        with open(merged, "w", encoding="utf-8") as fo:
            for i, f in enumerate(files, 1):
                text, fn_warns = scope_footnotes(pathlib.Path(f).read_text(encoding="utf-8"), f"f{i}")
                for w in fn_warns:
                    print(f"WARN: {os.path.basename(f)} {w}")
                if has_design:
                    text, n = expand_module_table(work, text)
                    inserted += n
                fo.write(text.rstrip() + "\n\n")
        # a proposal requires the module overview table once at the start of the execution measures. Reports and plans are optional (0 or 1 time)
        need_one = kind == "proposal"
        if has_design and (inserted != 1 if need_one else inserted > 1) and not legacy_module_table(work):
            msg = (f"module overview table insertion directive lines: {inserted}. After the ❍ text where the execution measures start, "
                   "write one `(삽입: 모듈총괄표)` line and then build")
            if not a.force:
                sys.exit("ERROR: " + msg)
            print("WARN: " + msg)
        src = merged
        out_base = os.path.splitext(a.output)[0] if a.output else os.path.join(work, D_DELIVER, lib.label(f"output.{kind}"))
        parent = module_table_parent(files)
        if kind == "proposal" and parent and manuscript_kind(parent)[:1] in PREFIX_FILL:  # --force is for trial typesetting, so it warns instead of stopping
            msg = (f"the module overview table sits under a common part heading ({os.path.basename(parent)}). "
                   f"Move the chapter heading (#) or section heading (##) where the execution measures start to the first line of the module overview table file, then build")
            if not a.force:
                sys.exit("ERROR: " + msg)
            print("WARN: " + msg)
        st = load_state(work)
        rec = st.get("checks", {}).get("all", {})
        if not rec.get("pass") and not a.force:
            sys.exit("ERROR: no `check all` PASS record. Fix the defects, pass check all, then build. Use --force only for trial typesetting")
        if rec.get("hash") and rec["hash"] != manuscript_hash(work) and not a.force:
            sys.exit("ERROR: manuscripts, the module overview table, or the label file changed after check all passed. Rerun check all, then build")
        if rec.get("pass") and rec.get("skipped"):
            print(f"NOTE: the check all PASS record skipped {', '.join(rec['skipped'])} (reason: {rec.get('skip_reason', '')})")
        print(f"merged {len(files)} files → {merged}")
    else:
        src = a.input
        out_base = os.path.splitext(a.output or a.input)[0]
    if a.toc_scope and not a.toc:
        sys.exit("ERROR: pass --toc-scope together with --toc")
    if a.toc_pages != lib.DEFAULT_TOC_PAGES and not (a.toc and a.page_number):
        sys.exit("ERROR: pass --toc-pages rhwp|soffice together with --toc and --page-number")
    toc_scope = lib.parse_toc_scope(a.toc_scope)
    if a.toc_scope and profile.get("caption_prefix") is None and set(toc_scope) & set(lib.TOC_LIST_KINDS):
        print("NOTE: captions in this profile have no numbers, so tables and figures are not listed in the TOC (only numbered captions are listed)")
    if a.binding and a.page_break == "none":
        sys.exit("ERROR: --binding applies to documents whose chapters start on a new page; pass it with --page-break chapter or section")
    elems, footnotes = parse_markdown(src)
    divider = (a.divider or ("on" if "report" in (kind, profile_key) else "off")) == "on"   # divider default: ON for reports, OFF otherwise
    letter = load_letter(a.letter) if a.letter and not a.part else None   # a part build leaves out the submission letter and binding page alignment like the cover and the TOC
    binding = a.binding and not a.part
    binding_plans: dict[str, frozenset | None] = {}   # format → units that take a blank page before them (plan_binding). Empty in the typeset before the lookup
    part_frame, part_note = None, ""
    if a.part:   # part build: a small document that goes through the same writers and renderers, so no format or renderer needs its own handling
        parts = page_parts(elems, a.page_break, divider, a.chapter_start)
        if a.part.strip() == PART_LIST:
            print(f"{len(parts)} parts (page break {a.page_break}, divider {'on' if divider else 'off'}). "
                  "A part starts on a new page; pass its number as --part N or --part N-M")
            for no, part in enumerate(parts, 1):
                print(f"  {no:>3}  {part.end - part.start:>4} elements  {part.title}")
            return
        span = parse_part_spec(a.part, len(parts))
        if span is None:
            sys.exit(f"ERROR: --part does not accept '{a.part}'. Allowed values: {PART_LIST}, N, N-M (N and M are part numbers from 1 to {len(parts)})")
        first, last = parts[span[0] - 1], parts[span[1] - 1]
        spec, has_lead, has_trail = a.part.strip(), first.start > 0, last.end < len(elems)
        notes_count = 0
        if has_lead:
            notes_count = notes_before(elems[:first.start], footnotes, lib.NoteRegistry(a.footnote_merge, a.footnote_repeat or lib.DEFAULT_NOTE_REPEAT))
        part_frame = PartFrame((first.start, last.end), dict(first.counters) if has_lead else None, notes_count,
                               f"[Part build] {spec} of {len(parts)} parts. This guide page comes before the part; the part starts on the next page" if has_lead else None,
                               f"[Part build] End of {spec} of {len(parts)} parts. This guide page comes after the part" if has_trail else None)
        pages = ("The first and the last page are guide pages; review the pages between them" if has_lead and has_trail else "The first page is a guide page; review from page 2" if has_lead
                 else "The last page is a guide page; review up to the page before it" if has_trail else "No guide pages")
        part_note = (f"Part build: {spec} of {len(parts)} parts ({first.title}). {pages}. "
                     f"The cover and the table of contents are left out; footnote numbers start at {notes_count + 1}; page and caption numbers are counted within this file")
        spec_name = F_PART.format(spec=spec)
        if not a.output:   # a default path that does not overwrite the delivery file
            out_base = os.path.join(work, D_PART, spec_name) if work else f"{os.path.splitext(a.input)[0]}.{spec_name}"
        os.makedirs(os.path.dirname(os.path.abspath(out_base)), exist_ok=True)
    part_elems = elems[part_frame.span[0]:part_frame.span[1]] if part_frame else elems
    msgs = lint(part_elems, a.long_table, a.cell_break, a.source_layout)
    for msg in msgs:
        print("LINT:", msg)
    if a.long_table is None and any("[long table HITL]" in m for m in msgs):
        sys.exit("ERROR: a table needs long-table handling but --long-table is not set. Set the kickoff answer (engine or split) with --long-table, then build")

    def make(fmt: str, out: str, notes: lib.NoteRegistry, toc_pages: list[int] | None = None) -> ProposalLayout:
        """One typesetting run and the post-processing of the saved file. Manuscript elements change during typesetting, so a copy is passed
        toc_pages holds the renderer page numbers to write as plain text (TOC listing order). None with the bookmark method and in the typeset for page lookup"""
        if fmt == "hwpx":
            b = ProposalBuilder(skeleton, _profile_for_builder(profile), page_break=a.page_break)
            b.p = profile
        else:
            b = ProposalDocxBuilder(docx_spec(profile, keep_next, widow), profile, page_break=a.page_break)
        b.numbered_square = False
        b.source_layout = a.source_layout
        b.toc = a.toc and not a.part   # the cover and the TOC sit in another section and do not affect the body page layout. A part build leaves them out
        b.toc_pages = toc_pages
        b.page_number = a.page_number
        b.toc_scope = toc_scope
        b.cover = dict(kv.split("=", 1) for kv in a.cover.split(";") if "=" in kv) if a.cover and not a.part else None
        b.letter = letter
        b.binding = binding
        b.binding_blanks = binding_plans.get(fmt, frozenset())
        b.part_frame = part_frame
        b.header_spec = a.header
        b.merge_mode = a.merge
        b.long_table_mode = a.long_table or "split"
        b.cell_break = a.cell_break
        b.note_space = a.footnote_space
        b.notes = notes
        b.unify_mode = a.unify
        b.report_widths = fmt == formats[0]   # column width WARN and INFO lines do not depend on the format, so only the first format prints them
        b.theme = a.theme
        b.doc_title = a.title
        b.divider = divider
        b.n["chapter"] = a.chapter_start - 1   # align chapter numbers of a partial manuscript with the full TOC
        b.build(copy.deepcopy(elems), footnotes, out)
        lib.release_escapes_in_file(out)
        if fmt == "hwpx":
            fixed = lib.repair_manifest(out)
            if fixed:
                print(f"WARN: {fixed} images not registered in the manifest were corrected automatically")
        return b

    def plan_page_dedupe(fmt: str, out: str) -> tuple[dict[int, int], int]:
        """Settles the targets of the same-page footnote cleanup by repeating typesetting and page reading. Returns: (citation index → citation index of the footnote kept on the same page, number of footnotes kept).
        Why repeat: removing a footnote changes the page layout, so the cleaned document is read again and the targets are fixed when they stop changing.
        The notices of the page-reading passes are discarded. The caller typesets once more with the fixed targets and prints the notices once"""
        drop, pinned = {}, set()
        for round_no in range(lib.PAGE_DEDUPE_MAX_ROUNDS):
            notes = lib.NoteRegistry(a.footnote_merge, a.footnote_repeat, drop, probe=True)
            with contextlib.redirect_stdout(io.StringIO()):
                b = make(fmt, out, notes)
            if fmt == "hwpx":
                pages, why = lib.hwpx_note_pages(out, b.note_positions), lib.PAGE_DEDUPE_NO_RHWP_PAGES
            else:
                pages, why = lib.docx_note_pages(out, len(notes.keys)), lib.PAGE_DEDUPE_NO_DOCX_PAGES
            if pages is None:
                print(f"INFO: [same-page footnote cleanup] skipped for {fmt} because the page layout could not be read ({why}). Duplicate footnotes are typeset as they are")
                return {}, 0
            plan = lib.page_duplicate_plan(notes, pages, pinned)
            if plan == drop:
                return drop, len(pinned)
            if round_no >= lib.PAGE_DEDUPE_FREE_ROUNDS:   # a citation that left the targets is never added again, which ends the rounds
                pinned |= drop.keys() - plan.keys()
            drop = plan
        print(f"INFO: [same-page footnote cleanup] skipped for {fmt} because the targets did not settle after {lib.PAGE_DEDUPE_MAX_ROUNDS} rounds of typesetting and page reading. "
              "Duplicate footnotes are typeset as they are")
        return {}, 0

    def plan_binding(out: str, page_drop: dict[int, int]) -> frozenset | None:
        """Set the units that take a blank page before them in binding page alignment (hwpx) by a typeset and a page lookup. When the pages cannot be looked up, print a notice and return None so that
        the writer inserts only the blank pages after one-page units (cover, submission letter). The blank page after a divider is inserted with or without the lookup
        Why two typesets: the pages where the TOC and the chapters end are known only after a renderer lays out the typeset document
        The notices of the lookup typeset are dropped. The caller typesets once more and prints the notices once"""
        with contextlib.redirect_stdout(io.StringIO()):
            b = make("hwpx", out, lib.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop))
        pages = lib.hwpx_binding_pages(out, b.binding_positions)
        if pages is None:
            print(f"INFO: [binding page alignment] the page layout of the hwpx could not be read, so only the blank pages after the cover, submission letter and divider pages are inserted ({lib.PAGE_DEDUPE_NO_RHWP_PAGES}). "
                  "Add the blank pages after the TOC and before chapters in 한/글 after checking the page count")
            return None
        return lib.binding_blanks(pages)

    def binding_notice(fmt: str, b: ProposalLayout, out: str) -> str:
        """One result line of binding page alignment. For hwpx the page layout of the output document with the blank pages is looked up again to confirm the odd-page starts"""
        if fmt == "docx":
            return (f"Binding page alignment (docx): {b.binding_sections} odd-page section breaks applied. "
                    "Word inserts the blank pages when printing and saving as PDF; the editing view does not show them")
        head = f"Binding page alignment (hwpx): {b.binding_blank_count} blank pages inserted"
        pages = lib.hwpx_binding_pages(out, b.binding_positions)
        if pages is None:
            return f"{head}. The page layout could not be read, so check the odd-page starts in 한/글"
        even = sorted(key for key, page in pages.items() if page % 2)   # page indexes from 0. An odd index is an even page
        if even:
            return (f"WARN: [binding page alignment] {head}. {len(even)} units could not be confirmed on odd pages ({', '.join(even)}). "
                    "Check the first page of those units in the rendered PNGs")
        return (f"{head}. The {len(pages)} units placed on odd pages (submission letter, TOC, body, chapters that start a new page) begin on odd pages (by the rhwp page layout). "
                "Where 한/글 lays out pages differently, add or delete blank pages in 한/글")

    def plan_toc_pages(fmt: str, out: str, page_drop: dict[int, int]) -> list[int] | None:
        """Sets the renderer page numbers by typesetting with the bookmark method and reading the pages. Returns: page numbers in TOC listing order (the first page of the body section is 1)
        When the pages cannot be read or an entry has no page, reports it and returns None so that the caller typesets the whole document with the bookmark method
        Why two typesets: a page is fixed only when a renderer lays out the typeset document. The TOC sits in a section apart from the body, so the page number text does not change the body page layout
        Notices of the typeset for page lookup are discarded. The caller typesets once more and prints the notices once"""
        with contextlib.redirect_stdout(io.StringIO()):
            b = make(fmt, out, lib.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop))
        names = [name for _, _, name in b.toc_items if name]
        if not names:   # a document with no listed items, or one whose TOC was skipped for lack of TOC styles
            return None
        pages, why = lib.toc_pages(out, a.toc_pages)
        missing = [name for name in names if name not in (pages or {})]
        if pages is not None and missing:
            why = f"{len(missing)} entries without a page: {', '.join(missing[:lib.TOC_PAGES_MISSING_SHOWN])}"
        if pages is None or missing:
            print(f"INFO: [TOC page number method] the pages of the {fmt} could not be read, so the document is typeset with the bookmark method ({why})")
            return None
        return [pages[name] for name in names]

    if a.footnote_repeat and not a.footnote_merge:
        sys.exit("ERROR: pass --footnote-repeat together with --footnote-merge")
    a.footnote_repeat = a.footnote_repeat or lib.DEFAULT_NOTE_REPEAT
    parity = None
    if len(formats) == 2 and a.footnote_page_dedupe:
        # the same-page footnote cleanup reads pages from a different renderer per format, so the footnotes that remain differ by format. The paragraph text comparison uses a typesetting pass before the cleanup
        with contextlib.redirect_stdout(io.StringIO()):
            for fmt in formats:
                make(fmt, f"{out_base}.{fmt}", lib.NoteRegistry(a.footnote_merge, a.footnote_repeat))
        parity = check_parity(f"{out_base}.hwpx", f"{out_base}.docx")
    made = {}
    for fmt in formats:
        out = f"{out_base}.{fmt}"
        page_drop, kept = plan_page_dedupe(fmt, out) if a.footnote_page_dedupe else ({}, 0)
        if binding and fmt == "hwpx":   # set before the TOC page lookup because a blank page shifts the page numbers after it
            binding_plans[fmt] = plan_binding(out, page_drop)
        toc_pages = plan_toc_pages(fmt, out, page_drop) if a.toc_pages != lib.DEFAULT_TOC_PAGES and not a.part else None
        b = make(fmt, out, lib.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop), toc_pages)
        if binding:
            print(binding_notice(fmt, b, out))
        if a.toc and not a.part:   # the pages of a docx are read with LibreOffice whatever the --toc-pages value
            renderer = None if toc_pages is None else "soffice" if fmt == "docx" else a.toc_pages
            print(lib.toc_notice(b.toc_items, fmt, renderer))
        made[fmt] = out
        note_info = f", merged footnote references {b.notes.count(lib.NoteState.SCOPE_REPEAT)}" if a.footnote_merge else ""
        if a.footnote_page_dedupe:
            note_info += f", same-page duplicate footnotes removed {b.notes.count(lib.NoteState.PAGE_DROP)}"
        if b.one_line_count:
            note_info += f", one-line settings {b.one_line_count}"
        print(f"OK: {out} (elements {len(part_elems)}, footnotes {len(footnotes)}{note_info})")
        if kept:
            print(f"INFO: [same-page footnote cleanup] {kept} footnotes were kept because each cleanup moved them to a different page from the remaining footnote")
    if len(made) == 2:  # both formats produced together: compare the character order of paragraphs
        diffs = check_parity(made["hwpx"], made["docx"]) if parity is None else parity
        if diffs:
            print(f"WARN: hwpx and docx paragraph text mismatch in {len(diffs)} places (signals a typesetting code defect)")
            for d in diffs[:5]:
                print("   ", d)
        else:
            print(f"OK: hwpx and docx paragraph text match ({len(hwpx_paragraph_texts(made['hwpx'])[0])} paragraphs, TOC page numbers excluded)")
    if part_note:
        print(part_note)
    if work and not a.part:   # part files are for review, so the delivery record (state.json) stays as it is
        st = load_state(work)
        st["stages"]["build"] = datetime.now().isoformat(timespec="seconds")
        for fmt, out in made.items():
            st["files"][fmt] = os.path.abspath(out)
        save_state(work, st)


W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TOC_NUM_RE = re.compile(r"\t[^\t]*$")   # stored values of TOC page references are calculated by the editor, so they are excluded from the comparison


HWPX_CAPTION_BELOW = "BOTTOM"   # side value of a caption placed below its object


def _hwpx_visual_paragraphs(el):
    """Walks paragraphs in the order they appear on the page. Why: a caption below is stored before the rows of its object in the XML,
    so reading in document order disagrees with the docx, where the caption paragraph follows the table. Captions above and everything else keep document order"""
    if el.tag == f"{HP}p":
        yield el
    below = []
    for c in el:
        if c.tag == f"{HP}caption" and c.get("side") == HWPX_CAPTION_BELOW:
            below.append(c)
        else:
            yield from _hwpx_visual_paragraphs(c)
    for c in below:
        yield from _hwpx_visual_paragraphs(c)


def hwpx_paragraph_texts(path: str) -> tuple[list[str], list[str]]:
    """Paragraph text of the hwpx body (including table cells and captions, excluding headers) and footnote text. In the order shown on the page"""
    body, notes = [], []
    with zipfile.ZipFile(path) as z:
        for n in sorted(x for x in z.namelist() if re.match(r"Contents/section\d+\.xml$", x)):
            for p in _hwpx_visual_paragraphs(etree.fromstring(z.read(n))):
                anc = {a.tag for a in p.iterancestors()}
                if f"{HP}header" in anc or f"{HP}footer" in anc:
                    continue
                buf = []
                for t in p.iter(f"{HP}t"):
                    owner = next(a for a in t.iterancestors() if a.tag == f"{HP}p")
                    if owner is not p:
                        continue
                    buf.append(t.text or "")
                    buf += ["\t" + (c.tail or "") for c in t if c.tag == f"{HP}tab"]
                text = "".join(buf)
                if text.strip():
                    (notes if f"{HP}footNote" in anc else body).append(text)
    return body, notes


def docx_paragraph_texts(path: str) -> tuple[list[str], list[str]]:
    """Paragraph text of the docx body and footnote text. Caption number fields and the parenthesis after footnote numbers are removed to match hwpx automatic numbers"""
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
        fn = etree.fromstring(z.read("word/footnotes.xml")) if "word/footnotes.xml" in z.namelist() else None
    body = []
    for p in root.iter(f"{W_NS}p"):
        buf, after_ref = [], False
        for el in p.iter(f"{W_NS}t", f"{W_NS}tab", f"{W_NS}footnoteReference"):
            if el.tag == f"{W_NS}footnoteReference":
                after_ref = True
            elif any(a.tag == f"{W_NS}fldSimple" for a in el.iterancestors()):
                continue
            elif el.tag == f"{W_NS}tab":
                buf.append("\t")
            elif after_ref and el.text == docx_lib.FOOTNOTE_SUFFIX:
                after_ref = False
            else:
                buf.append(el.text or "")
        if "".join(buf).strip():
            body.append("".join(buf))
    notes = []
    for note in (fn.findall(f"{W_NS}footnote") if fn is not None else []):
        if not note.get(f"{W_NS}type"):
            text = "".join(t.text or "" for t in note.iter(f"{W_NS}t"))
            notes.append(text[len(docx_lib.FOOTNOTE_SUFFIX):].strip())
    return body, notes


def check_parity(hwpx_path: str, docx_path: str) -> list[str]:
    """Compare the character order of paragraphs of hwpx and docx made from the same manuscript. Returns a list of differences (empty if they match)"""
    hb, hn = hwpx_paragraph_texts(hwpx_path)
    db, dn = docx_paragraph_texts(docx_path)
    hb, db = [TOC_NUM_RE.sub("", t) for t in hb], [TOC_NUM_RE.sub("", t) for t in db]
    diffs = [f"{i + 1}: paragraph mismatch, hwpx '{a[:30]}' docx '{b[:30]}'" for i, (a, b) in enumerate(zip(hb, db)) if a != b]
    if len(hb) != len(db):
        diffs.append(f"paragraph count hwpx {len(hb)} docx {len(db)}")
    if [t.strip() for t in hn] != dn:
        diffs.append(f"footnotes hwpx {len(hn)} docx {len(dn)} mismatch")
    return diffs


STATIC_SUFFIX = "_static"   # suffix added to the file name of the static copy. The submitted file is never overwritten
STATIC_SCOPE_ALL = "all"    # every item whose kind was identified
# Heading style names before the number notation was added (role → name). Used by TOC staticizing to classify the items of documents made with an earlier version
LEGACY_HEADING_STYLES = {"section": "절 제목", "subsection": "항 제목", "ganada": "목 제목"}
STATIC_STYLE_ROLES = {"chapter": "chapter", "section": "section", "subsection": "subsection", "ganada": "ganada",
                      "table_title": "table", "fig_title": "figure", "fig_pos": "figure"}
# caption styles are docx caption paragraphs; the figure position style is the hwpx paragraph holding a figure that is not placed in a table (lib.FIGURE_IN_TABLE off)
REF_STATE_TEXT = {toc_refs.RefState.UPDATED: "updated", toc_refs.RefState.PLACEHOLDER: "placeholder"}


def cmd_toc_static(a):
    """Post-build static conversion: removes bookmarks of the given kinds from the submitted file and turns the page references to them into plain text
    Items whose page numbers were not updated (placeholder) are skipped and reported. Why: only 한/글 and Word calculate the real pages"""
    if a.profile in PROFILES:
        # Heading style names of the built-in template differ by output type, so classify by the names of every built-in profile and the names of earlier versions
        profiles = [LEGACY_HEADING_STYLES, *PROFILES.values()]
    else:
        profiles = [json.loads(pathlib.Path(a.profile).read_text(encoding="utf-8"))]
    style_kinds = {profile[role]: kind for profile in profiles for role, kind in STATIC_STYLE_ROLES.items() if profile.get(role)}
    items = toc_refs.scan(a.input, style_kinds)
    if not items:
        sys.exit("ERROR: no bookmark is targeted by a page reference (no TOC page numbers, or the file is already static)")
    for it in items:   # kind, stored page number, update state, bookmark name, text of the paragraph holding the bookmark
        print(f"{it.kind}\t{'|'.join(it.values)}\t{REF_STATE_TEXT[it.state]}\t{it.name}\t{it.text}")
    counts = {k: sum(it.kind == k for it in items) for k in (*toc_refs.KINDS, toc_refs.OTHER)}
    print("Items by kind: " + ", ".join(f"{k} {n}" for k, n in counts.items() if n))
    if not a.scope:
        print(f"Pass the scope to make static with --scope (comma-separated or {STATIC_SCOPE_ALL}). The file is unchanged")
        return
    allowed = (*toc_refs.KINDS, toc_refs.OTHER)
    wanted = set(toc_refs.KINDS) if a.scope == STATIC_SCOPE_ALL else set(lib.parse_toc_kinds(a.scope, allowed, "--scope"))
    chosen = [it for it in items if it.kind in wanted]
    targets = [it for it in chosen if it.state is toc_refs.RefState.UPDATED]
    skipped = [it for it in chosen if it.state is not toc_refs.RefState.UPDATED]
    if skipped:
        how = "Update them in Word with Ctrl+A then F9, save" if toc_refs.is_docx(a.input) else "Open the file in 한/글, save it"
        print(f"WARN: {len(skipped)} items whose page numbers were not updated are left as they are. {how} and submit it again: "
              + ", ".join(it.name for it in skipped))
    if not targets:
        print("Nothing was made static. The file is unchanged")
        return
    stem, ext = os.path.splitext(a.input)
    out = a.output or f"{stem}{STATIC_SUFFIX}{ext}"
    if os.path.abspath(out) == os.path.abspath(a.input):
        sys.exit("ERROR: the output must not overwrite the submitted file. Pass another path with -o")
    toc_refs.make_static(a.input, out, {it.name for it in targets})
    kept = toc_refs.scan(out, style_kinds)
    print(f"OK: {out} ({len(targets)} made static, {len(skipped)} skipped, {len(kept)} bookmarks and page references kept)")


MEMO_WHERE_BODY = "body"


def cmd_memo(a):
    """Attaches a memo to the paragraph holding the phrase of each memo JSON entry, then reads the saved file again and prints its memos.
    Without the JSON, only prints the memos in the document.
    Why read again: the review renderers do not show memos, so this output is the check of what was saved"""
    if not os.path.exists(a.input):
        sys.exit(f"ERROR: input file not found {a.input}")
    if not a.input.lower().endswith(".hwpx"):
        sys.exit(f"ERROR: memo is hwpx only ({a.input})")
    document_class = lib.hwpx_document_class()
    doc = document_class.open(os.path.abspath(a.input))
    if not a.spec:
        print_memos(hwpx_memo.memos(doc))
        return
    if not os.path.exists(a.spec):
        sys.exit(f"ERROR: input file not found {a.spec}")
    try:
        entries = hwpx_memo.load_spec(a.spec)
    except ValueError as ex:   # a JSON syntax error is a ValueError too
        sys.exit(f"ERROR: memo JSON error: {ex}")
    before = len(hwpx_memo.memos(doc))
    outcomes = hwpx_memo.attach(doc, entries)
    for i, outcome in enumerate(outcomes, 1):
        print("\n".join(memo_outcome_lines(i, outcome)))
    failed = sum(outcome.result in hwpx_memo.PROBLEMS for outcome in outcomes)
    if failed:   # nothing is saved, so no file is left with only part of the entries
        sys.exit(f"ERROR: {failed} entries could not be attached. The file is unchanged. Fix the memo JSON and run again")
    added = sum(outcome.result is hwpx_memo.Result.ADDED for outcome in outcomes)
    if not added:
        print("No memo added. The file is unchanged")
        return
    out = a.output or a.input
    doc.save(os.path.abspath(out))
    saved = hwpx_memo.memos(document_class.open(os.path.abspath(out)))
    if len(saved) != before + added:
        sys.exit(f"ERROR: the saved file holds {len(saved)} memos, not the expected {before + added} ({out})")
    print_memos(saved)
    print(f"OK: {added} memos added, {len(outcomes) - added} skipped -> {out}")


def memo_place(candidate) -> str:
    """Label of a paragraph's place and text. Table cell rows and columns count from 1"""
    if candidate.where == "cell" and candidate.row is not None:
        where = f"table cell row {candidate.row + 1} col {candidate.col + 1}"
    else:
        where = MEMO_WHERE_BODY if candidate.where == "body" else candidate.where
    return f"[{where}] {hwpx_memo.excerpt(candidate.text)}"


def memo_outcome_lines(i: int, outcome) -> list[str]:
    """Turns the outcome of one memo JSON entry into output lines"""
    result, entry = outcome.result, outcome.entry
    at = entry[hwpx_memo.KEY_AT]
    if result is hwpx_memo.Result.ADDED:
        return [f"memo {i}: added {memo_place(outcome.target)} <- {hwpx_memo.excerpt(entry[hwpx_memo.KEY_TEXT])}"]
    if result is hwpx_memo.Result.EXISTS:
        return [f"memo {i}: skipped (the paragraph already has a memo with the same text) {memo_place(outcome.target)}"]
    if result is hwpx_memo.Result.NOT_FOUND:
        if outcome.elsewhere:
            return [f"ERROR: memo {i}: the phrase '{at}' is only in places outside the memo targets ({', '.join(outcome.elsewhere)}). "
                    "Memo targets are body paragraphs and table cells"]
        return [f"ERROR: memo {i}: no body paragraph or table cell holds the phrase '{at}'"]
    if result is hwpx_memo.Result.REFUSED:
        return [f"ERROR: memo {i}: python-hwpx refused the memo ({outcome.detail}). Set match to characters that lie within one stretch "
                "of the same character shape in the paragraph"]
    n = len(outcome.candidates)
    if result is hwpx_memo.Result.AMBIGUOUS:
        head = (f"ERROR: memo {i}: {n} paragraphs hold the phrase '{at}'. Change at to a phrase found in one paragraph only, "
                "or set nth to one of the numbers below")
    else:
        head = f"ERROR: memo {i}: nth {entry[hwpx_memo.KEY_NTH]} is beyond the {n} paragraphs that hold the phrase '{at}'"
    return [head] + [f"    {k}. {memo_place(c)}" for k, c in enumerate(outcome.candidates, 1)]


def print_memos(found: list):
    """Prints the memos in the document: text of the anchor paragraph, memo text, author"""
    print(f"Memos in the document: {len(found)}")
    for k, memo in enumerate(found, 1):
        para = "(memo not anchored to a paragraph)" if memo.paragraph_text is None else hwpx_memo.excerpt(memo.paragraph_text)
        author = f" (author {memo.author})" if memo.author else ""
        print(f"  {k}. {para} <- {hwpx_memo.excerpt(memo.text)}{author}")


_ORIGINAL_COL_ALIGNS = lib.col_aligns


def _col_aligns_symbol_neutral(rows: list[list[str]], explicit: list[str | None]) -> list[str]:
    """Cells with only one symbol (○ in a comparison matrix, ■ in a schedule chart) do not count as bullets in the column alignment judgment.
    Why: lib sets a column to LEFT if it has a cell starting with ○. Symbol columns leaned left together with ● and ◐. Explicit markers take priority as before."""
    masked = [rows[0]] + [["" if v.strip() in lib.BULLET_PREFIXES else v for v in r] for r in rows[1:]]
    return _ORIGINAL_COL_ALIGNS(masked, explicit)


lib.col_aligns = _col_aligns_symbol_neutral

_ORIGINAL_RENDER_COPY = lib.render_copy


def _cell_bullet_paras(header_xml: str) -> dict[str, str]:
    """paraPr id of bullet styles placed inside cells (style name containing '표' or '요약', heading BULLET) → bullet character."""
    bullets = dict(re.findall(r'<hh:bullet id="(\d+)"[^>]*char="([^"]*)"', header_xml))
    out = {}
    for m in re.finditer(r'<hh:paraPr id="(\d+)".*?</hh:paraPr>', header_xml, re.S):
        pp_id, body = m.group(1), m.group(0)
        h = re.search(r'<hh:heading type="BULLET" idRef="(\d+)"', body)
        if h and re.search(rf'<hh:style [^>]*name="[^"]*(?:표|요약)[^"]*"[^>]*paraPrIDRef="{pp_id}"', header_xml):
            out[pp_id] = bullets.get(h.group(1), "◦").replace("\u00ad", "-")
    return out


def _render_copy_with_bullets(src: str, strip_newnum: bool = False) -> str:
    """In the review copy, replace soft hyphens in bullet definitions (header.xml) with hyphens and write the bullets of table cells and summary boxes as body text.
    Why: approximate renderers do not draw soft hyphen bullets or bullets inside table cells, so levels and cell items look empty. The original hwpx is unchanged."""
    work = _ORIGINAL_RENDER_COPY(src, strip_newnum)
    tmp = work + ".tmp"
    with zipfile.ZipFile(work) as zin:
        cell_bullets = _cell_bullet_paras(zin.read("Contents/header.xml").decode("utf-8"))
    with zipfile.ZipFile(work) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            d = zin.read(it.filename)
            if it.filename == "Contents/header.xml":
                d = d.decode("utf-8").replace('char="\u00ad"', 'char="-"').encode("utf-8")
            # rhwp draws cell bullets directly, so character insertion applies only to the soffice path (strip_newnum) to prevent double display.
            # Renderer behavior can differ after an update, so no checked version is recorded here. If a review render shows cell bullets twice or not at all, check this branch again
            if it.filename.startswith("Contents/section") and it.filename.endswith(".xml") and cell_bullets and strip_newnum:
                t = d.decode("utf-8")
                for pp_id, ch in cell_bullets.items():
                    t = re.sub(rf'(<hp:p [^>]*paraPrIDRef="{pp_id}"[^>]*>.*?<hp:t>)', rf'\g<1>{ch} ', t, flags=re.S)
                d = t.encode("utf-8")
            if it.filename == "mimetype":
                zout.writestr(zipfile.ZipInfo("mimetype"), d, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(it.filename, d)
    os.replace(tmp, work)
    return work


def cmd_render(a):
    lib.render_copy = _render_copy_with_bullets
    return lib.cmd_render(a)


def _run_self(args: list[str]) -> subprocess.CompletedProcess:
    """Run this CLI as a subprocess. Why: catches sys.exit errors of build and render to record them as verdict results"""
    return subprocess.run([sys.executable, os.path.abspath(__file__), *args], capture_output=True, text=True)


def cmd_selftest(a):
    """Typeset and render a sample manuscript to judge whether the render path works. The result is recorded in state.json checks.render.
    Why: finds renderer defects at the start, when the context has room, to prevent failures to secure a renderer at step 6"""
    out_dir = os.path.abspath(os.path.join(a.work, D_SELFTEST))  # Why: keeps the state.json record path independent of the working location
    os.makedirs(out_dir, exist_ok=True)
    sample_md = os.path.join(out_dir, "표본.md")
    sample_hwpx = os.path.join(out_dir, "표본.hwpx")
    pathlib.Path(sample_md).write_text(SELFTEST_SAMPLE, encoding="utf-8")

    built = _run_self(["build", sample_md, sample_hwpx, "--skeleton", write_default_skeleton(a.work, PROFILES[KINDS[work_kind(None)]["profile"]])])
    if built.returncode != 0 or not os.path.exists(sample_hwpx):
        record(a.work, "render", False, {"stage": "build", "error": (built.stderr or built.stdout)[-400:]})
        sys.exit(f"FAIL[build]: sample typesetting failed. Check dependency installation (Preparation section)\n{(built.stderr or built.stdout)[-400:]}")

    render_args = (["render", sample_hwpx, "--engine", a.engine] + (["--rhwp", a.rhwp] if a.rhwp else [])
                   + (["--png-mode"] if a.png_mode else []))
    rendered = _run_self(render_args)
    pages_dir = os.path.splitext(sample_hwpx)[0] + "_pages"
    pages = len(glob.glob(os.path.join(pages_dir, "*.png")))
    engine = m.group(1) if (m := re.search(r"OK\[([^\]]+)\]", rendered.stdout)) else ""
    passed = rendered.returncode == 0 and pages >= SELFTEST_MIN_PAGES
    detail = {"stage": "render", "engine": engine, "pages": pages, "png_dir": pages_dir}
    if not passed:
        detail["error"] = (rendered.stderr or rendered.stdout)[-400:]
    record(a.work, "render", passed, detail)
    if not passed:
        sys.exit(f"FAIL[render]: engine {engine or 'none'}, PNG {pages} page(s). Move to a remaining route or the fallback renderer in the Preparation section\n{detail['error']}")
    print(f"PASS[{engine}]: sample rendered {pages} page(s) → {pages_dir}/ (open the PNG and check bullets, bands, and tables)")
    # docx path: typeset the same sample as docx and render with LibreOffice. Result in checks.render_docx (a gate only for docx delivery)
    sample_docx = os.path.join(out_dir, "표본_docx.docx")   # a separate name so the PNG folder does not overlap with the hwpx sample
    built = _run_self(["build", sample_md, sample_docx, "--format", "docx"])
    if built.returncode != 0 or not os.path.exists(sample_docx):
        record(a.work, "render_docx", False, {"stage": "build", "error": (built.stderr or built.stdout)[-400:]})
        print(f"WARN[docx]: sample docx typesetting failed. Check the python-docx installation (Preparation section)\n{(built.stderr or built.stdout)[-400:]}")
        return
    if not lib.find_soffice():
        record(a.work, "render_docx", False, {"stage": "render", "error": "LibreOffice missing"})
        print("WARN[docx]: docx render review impossible because LibreOffice is missing. For docx delivery, install LibreOffice per the Preparation section")
        return
    rendered = _run_self(["render", sample_docx])
    docx_pages_dir = os.path.splitext(sample_docx)[0] + "_pages"
    n_docx = len(glob.glob(os.path.join(docx_pages_dir, "*.png")))
    ok = rendered.returncode == 0 and n_docx >= SELFTEST_MIN_PAGES
    record(a.work, "render_docx", ok, {"stage": "render", "pages": n_docx, "png_dir": docx_pages_dir})
    print(f"{'PASS' if ok else 'WARN'}[docx]: sample rendered {n_docx} page(s) → {docx_pages_dir}/")


def main():
    ap = argparse.ArgumentParser(description="juja-builder CLI", epilog=lib.CLI_NOTICE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create the workspace")
    p.add_argument("work")
    p.add_argument("--kind", default="proposal", choices=sorted(KINDS), help="output type: proposal (default), report (pre-diagnosis report), plan (planning report), rnd (R&D plan)")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("rfp", help="RFP (hwpx|pdf|docx|md) → 01_RFP원문.md and empty requirement and scoring tables")
    p.add_argument("input")
    p.add_argument("work")
    p.set_defaults(func=cmd_rfp)

    p = sub.add_parser("ledger", help="create and update the section ledger by tallying the scoring table")
    p.add_argument("work")
    p.set_defaults(func=cmd_ledger)

    p = sub.add_parser("deck", help="proposal deck (pptx|pdf) → 발표자료/ 원문.md and diagram capture material")
    p.add_argument("input")
    p.add_argument("work")
    p.add_argument("--allow-garbled", action="store_true", help="proceed with an incomplete text layer PDF on the premise of reading page PNGs (only on the user's decision)")
    p.set_defaults(func=cmd_deck)

    p = sub.add_parser("figure", help="deck page → diagram PNG for insertion (발표자료/figures)")
    p.add_argument("work")
    p.add_argument("page", type=int)
    p.add_argument("--grid", action="store_true", help="create only a 10%% grid PNG for reading crop values")
    p.add_argument("--crop", help="left,top,right,bottom percentages (e.g. 4,28,97,96)")
    p.add_argument("--name", help="file name suffix")
    p.add_argument("--no-trim", action="store_true", help="turn off automatic removal of outer margins")
    p.add_argument("--pdf", help="replacement capture source PDF. Capture from the PDF saved by PowerPoint a diagram whose text overflowed in the pptx conversion")
    p.set_defaults(func=cmd_figure)

    p = sub.add_parser("check", help="rfp | density | volume | wording | tone | numbers | fill | all")
    p.add_argument("what", choices=[*CHECK_NAMES, "all"])
    p.add_argument("work")
    p.add_argument("--file", help="one manuscript for density/volume")
    p.add_argument("--reset-whitelist", action="store_true", help="refix the tone whitelist (only on the user's instruction)")
    p.add_argument("--skip", help="checks to leave out of check all (comma separated, for example density,wording,tone,numbers). Only for the Korean-specific checks of manuscripts not written in Korean")
    p.add_argument("--skip-reason", help="reason for --skip. Recorded in 05_점검기록.md and state.json")
    p.add_argument("--labels", help="label file (JSON). Applied to the recognition of manuscript notation and recorded in state.json (none clears the record)")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("build", help="workspace (merge of 원고/*.md) or manuscript.md → hwpx, docx")
    p.add_argument("input")
    p.add_argument("output", nargs="?", help="output path (--format sets the extension)")
    p.add_argument("--profile", default=None, help="proposal | report | plan | profile JSON path (default: the workspace output type, proposal for a single manuscript)")
    p.add_argument("--format", default="hwpx", choices=["hwpx", "docx", "both"], help="output format (kickoff answer). Both formats are typeset from the same manuscripts and template definitions")
    p.add_argument("--title", help="document title on the first line of the body (planning report; skipped with --divider on)")
    p.add_argument("--chapter-start", type=int, default=1, help="first chapter number (the number in the full TOC when producing only some chapters)")
    p.add_argument("--divider", choices=["on", "off"], default=None, help="chapter divider pages (default: on for pre-diagnosis reports, off for the other types)")
    p.add_argument("--skeleton", help="skeleton hwpx (default: workspace/_양식/proposal.hwpx generated on every run)")
    p.add_argument("--page-break", default="chapter", choices=["chapter", "section", "none"])
    p.add_argument("--long-table", default=None, choices=["engine", "split"], help="default handling of long tables (kickoff answer). split=split into chunk tables with the header row repeated, engine=한/글 engine split. build stops if a table needs it and this is not set")
    p.add_argument("--cell-break", action="store_true", help="split every table by cell at page boundaries (default OFF). A (쪽 경계: ) directive line changes it per table")
    p.add_argument("--merge", default="auto", choices=["auto", "explicit", "none"])
    p.add_argument("--toc", action="store_true", help="insert a TOC (default OFF). With --page-number, each listed item gets a bookmark and its page number is recorded as a page reference field")
    p.add_argument("--toc-scope", help=f"TOC scope (answer to the kickoff questions, comma-separated). Default {','.join(lib.TOC_SCOPE_DEFAULT)}. "
                                       f"Items: {', '.join(toc_refs.KINDS)}. table and figure list numbered captions only")
    p.add_argument("--toc-pages", default=lib.DEFAULT_TOC_PAGES, choices=list(lib.TOC_PAGE_METHODS),
                   help="TOC page number method (kickoff answer): bookmark=bookmarks and page reference fields (default), rhwp and soffice=page numbers "
                        "calculated from that renderer's page layout and written as plain text. rhwp applies to hwpx, soffice to hwpx (H2Orestart) and docx. "
                        "A docx is always calculated with LibreOffice. Pass together with --toc and --page-number")
    p.add_argument("--page-number", action="store_true", help="footer page numbers (default OFF)")
    p.add_argument("--cover", help='cover: "title=title;subtitle=subtitle;date=YYYY. M.;org=organization"')
    p.add_argument("--letter", help="submission letter file (JSON). Puts a one-page submission letter between the cover and the TOC (only when the user asks). "
                                    "Keys: to addressee, body submission sentence, date, org submitting organization, rep representative, people participants (role, name, rank), title")
    p.add_argument("--binding", action="store_true",
                   help="binding page alignment (default OFF): the cover, submission letter, TOC, body, divider pages and chapters that start a new page start on odd pages and the even pages "
                        "between them are blank pages without a header, footer or page number. hwpx sets the blank pages from the rhwp page layout and docx uses odd-page section breaks")
    p.add_argument("--header", help='header: "text;align=LEFT|CENTER|RIGHT" (RIGHT by default)')
    p.add_argument("--source-layout", default=lib.DEFAULT_SOURCE_LAYOUT, choices=list(lib.SOURCE_LAYOUTS),
                   help="line layout of table and figure source rows (kickoff answer): auto=lines as written (default), break=one line per source, inline=joined into one line")
    p.add_argument("--footnote-merge", default=None, choices=list(lib.NOTE_MERGE_SCOPES),
                   help="source footnote merging (set only when the user chose merging or merging with omission in the kickoff questions, off by default). "
                        "Merges footnotes that repeat the same text inside the scope into the first footnote. "
                        "Scope: square=□, section=section (##), chapter=chapter (#), document=whole document")
    p.add_argument("--footnote-repeat", default=None, choices=list(lib.NOTE_REPEATS),
                   help="how a citation merged by source footnote merging is shown: number=cross-reference to the first footnote number (default), "
                        "omit=nothing (when the user chose merging with omission in the kickoff questions). Pass it together with --footnote-merge")
    p.add_argument("--footnote-space", action="store_true",
                   help="footnote spacing (off by default: the text follows the footnote number with no space): puts one space after the footnote number and aligns the second line with the start of the text after the space")
    p.add_argument("--keep-next", default=DEFAULT_KEEP_NEXT, choices=list(KEEP_NEXT_CHOICES),
                   help="keep-with-next setting of bands, headings and □: on=keeps a heading on the same page as the content below (default), off=removes the setting. "
                        "The approximate renderers leave this setting out, so off makes the page layout of the renderer and of 한/글 the same. Applies to the default template")
    p.add_argument("--widow-orphan", action="store_true",
                   help="widow and orphan control (off by default): keeps the first or the last line of a heading or body level paragraph from standing alone on another page. "
                        "Blank lines can remain at the page bottom, and the hwpx approximate renderer leaves this setting out. Applies to the default template")
    p.add_argument("--footnote-page-dedupe", action="store_true",
                   help="same-page footnote cleanup (set only when the user chose on in the kickoff questions, off by default). "
                        "When two or more footnotes with the same text fall on one page, only the first is kept. "
                        "Pages are read from the page layout of the review renderer (rhwp for hwpx, LibreOffice and poppler for docx)")
    p.add_argument("--unify", default="manual", choices=["manual", "auto"], help="table width unification: manual=apply only (폭: ...) directives in manuscripts (default), auto=also group tables of the same layout automatically")
    p.add_argument("--theme", default=DEFAULT_THEME, choices=sorted(THEMES), help="band color theme: navy (default), mono (black and gray). Table format does not depend on the theme")
    p.add_argument("--labels", help="label file (JSON). Overrides the document's fixed strings, manuscript notation, language tags, and delivered file names. For a workspace it is recorded in state.json (none clears the record)")
    p.add_argument("--part", help=f"part build: {PART_LIST} prints only the part list (a part starts on a new page), N or N-M typesets only those parts. "
                                  f"Heading numbers and table width groups stay as in the full document and the cover and the TOC are left out. Without an output path the file goes to work folder/{D_PART}/ (for the review of large documents)")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("toc-static", help="post-build static conversion: makes a copy in which the bookmarks of the given items are removed and their TOC page numbers are plain text")
    p.add_argument("input", help="hwpx or docx saved after updating page numbers in 한/글 or Word")
    p.add_argument("--scope", help=f"item kinds to make static (comma-separated or {STATIC_SCOPE_ALL}). Omit it to print the item status only")
    p.add_argument("-o", "--output", help=f"output path (default: the source name with the {STATIC_SUFFIX} suffix)")
    p.add_argument("--profile", default="proposal", help="profile used to identify item kinds from style names (omit for the default template; a profile JSON for a client template)")
    p.set_defaults(func=cmd_toc_static)

    p = sub.add_parser("memo", help='attach memos the user asked for (hwpx only). Memo JSON [{"at": "phrase in the paragraph", "text": "memo text"}]. '
                                    "Without the JSON, only prints the memos in the document")
    p.add_argument("input")
    p.add_argument("spec", nargs="?", help="memo JSON. Entry keys: at (phrase that finds the paragraph), text (memo text), "
                                           "match (characters to put the memo on; whole paragraph when omitted), "
                                           "nth (which paragraph when several hold the phrase, from 1), author")
    p.add_argument("-o", "--output", help="output path (default: saved to the input file)")
    p.set_defaults(func=cmd_memo)

    p = sub.add_parser("render", help="hwpx or docx → PDF + PNG (delegated to hwpx_report.py render. docx uses LibreOffice)")
    p.add_argument("input")
    p.add_argument("--outdir")
    p.add_argument("--dpi", type=int, default=lib.RENDER_DPI)
    p.add_argument("--rhwp")
    p.add_argument("--keep-soft-hyphen", action="store_true")
    p.add_argument("--engine", default="auto", choices=["auto", "rhwp", "soffice"])
    p.add_argument("--png-mode", action="store_true", help="write a PDF that holds the page PNG output of rhwp in page order (applies only to the rhwp route of hwpx)")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("selftest", help="judge the render path by typesetting and rendering a sample manuscript (start gate, recorded in state.json checks.render)")
    p.add_argument("work")
    p.add_argument("--rhwp")
    p.add_argument("--engine", default="auto", choices=["auto", "rhwp", "soffice"])
    p.add_argument("--png-mode", action="store_true", help="write a PDF that holds the page PNG output of rhwp in page order (applies only to the rhwp route of hwpx)")
    p.set_defaults(func=cmd_selftest)

    p = sub.add_parser("skeleton", help="client template.hwpx → skeleton + draft profile (delegated to hwpx_report.py skeleton)")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--section", type=int)
    p.set_defaults(func=lib.cmd_skeleton)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
