#!/usr/bin/env python3
"""hwpx_report.py: a single CLI that typesets Markdown manuscripts on a skeleton extracted from a reference template.


Verified environment: python-hwpx 7.3.1, python-hwpx-automation 8.3.1, lxml 6.2.1, pillow 13.0.0, python-docx 1.2.0, openpyxl 3.1.5,
Python 3.13.18, poppler 24.02. Installation first tries the range in HWPX_PIP_SPEC and the latest versions of the other packages. The record above is for tracing regression causes.

Format notice: 본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.
Trademark notice: 한/글 (Hangul), Hancom Office, and HWPX are trademarks of Hancom Inc. (한글과컴퓨터)
Non-affiliation notice: this tool is an independent tool with no affiliation with Hancom Inc.

Why: one typesetter per input kind would spread norm changes to N places, so the typesetter is this single file and
     other inputs (DOCX, XLSX, HWPX) first converge into Markdown manuscripts.
     Differences by output format live only in the record step. The parser, inline notation, table layout calculation, figure size, and TOC order are format-agnostic functions,
     and docx_report.py (the docx writer) calls the same functions.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import uuid
import warnings
import zipfile
from dataclasses import dataclass, field
from enum import Enum
from typing import NamedTuple

import toc_refs

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# python-hwpx announces the removal of a name with a DeprecationWarning in the versions before the removal. Python hides this warning by default
# when it is raised outside __main__, so warnings attributed to the skill scripts and the hwpx packages are shown. Some announcements do not contain
# the word 'hwpx', so the filter selects warnings by the name of the module they are attributed to instead of by the message. When the -W option is given,
# no filter is added so that the option applies. proposal.py and docx_report.py import this module, so the filter is set only once here
if not sys.warnoptions:
    _own_modules = "|".join(re.escape(name[:-3]) for name in os.listdir(SCRIPT_DIR) if name.endswith(".py"))
    warnings.filterwarnings("default", category=DeprecationWarning,
                            module=rf"(__main__|hwpx(_automation)?(\..*)?|{_own_modules})$")

# ═══════════════════════════════════════════════════════════════════════
# Settings: typesetting values and the role-to-style mapping are adjusted only here
# ═══════════════════════════════════════════════════════════════════════
# Why: the terms of use of Hancom's published HWP and OWPML documents require this wording in the product's user interface, manual, help, and source.
# The wording is kept verbatim from the Hancom download center (https://www.hancom.com/support/downloadCenter/hwpOwpml). Printed at the bottom of CLI --help
HANCOM_FORMAT_NOTICE = "본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다."
# Why: states trademark ownership and non-affiliation so the tool is not mistaken for an official Hancom tool
HANCOM_TRADEMARK_NOTICE = "한/글, 한컴오피스, HWPX는 한글과컴퓨터의 상표"
HANCOM_AFFILIATION_NOTICE = "이 도구는 한글과컴퓨터와 제휴 관계가 없는 독립 도구"
# For output at the bottom of CLI --help. One line per notice (line breaks kept with RawDescriptionHelpFormatter)
CLI_NOTICE = "\n".join((HANCOM_FORMAT_NOTICE, HANCOM_TRADEMARK_NOTICE, HANCOM_AFFILIATION_NOTICE))
# Supported ranges of python-hwpx and python-hwpx-automation (at least the lower bound, below the upper bound).
# Why a range: both packages remove public names only at major boundaries, so the upper bound is the next major. The lower bound is the version this script was verified with
HWPX_VERSION_RANGE = ("7.3.1", "8")
HWPX_AUTOMATION_VERSION_RANGE = ("8.3.1", "9")
HWPX_PIP_SPEC = '"python-hwpx>={},<{}" "python-hwpx-automation>={},<{}"'.format(*HWPX_VERSION_RANGE, *HWPX_AUTOMATION_VERSION_RANGE)
# Verified versions to reinstall when a newer version inside the range fails
HWPX_VERIFIED_PIP_SPEC = f'"python-hwpx=={HWPX_VERSION_RANGE[0]}" "python-hwpx-automation=={HWPX_AUTOMATION_VERSION_RANGE[0]}"'
ASSET_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "assets")

# role → skeleton style name. numbering: manual=numbers written in the body, auto=outline numbers attached
PROFILES = {
    "chapter": {  # chapter-structured documents (제N장 / N.N / N.N.N / 가. / □ / ❍ / - / ․ / ※)
        "numbering": "manual",
        "chapter_format": "제{n}장 {t}",
        "section_format": "{c}.{s} {t}",          # 1.1 title
        "subsection_format": "{c}.{s}.{ss} {t}",  # 1.1.1 title
        "caption_prefix": "{c}-",  # <표 1-3>, [그림 1-3]. Numbers restart per chapter
        "chapter": "장 제목", "section": "절 제목", "subsection": "항 제목", "ganada": "목 제목",
        "square": "논점", "circle": "주장", "dash": "근거", "dot": "상세", "note": "주석",
        "table_pos": "표 위치", "table_cell": "표 본문", "table_cell_left": "표 본문 왼쪽",
        "table_title": "표 캡션", "unit": "단위", "source": "출처",
        "fig_pos": "그림 위치", "fig_title": "그림 캡션", "body": "바탕글",
        "toc_chapter": "목차 장", "toc_section": "목차 절",  # optional: --toc TOC
        "table_cell_bullet": "표 글머리", "table_cell_dash": "표 하이픈",  # optional: cell bullet lines
    },
    "flat": {  # documents without chapters (N.N / N.N.N / 가. / □ / ◦ / - / ․ / *)
        "numbering": "manual",           # standalone documents: bare 1. 2. numbers and 가나다 (written in the body instead of outline numbers)
        "chapter_format": "{t}",
        "section_format": "{s}. {t}",              # 1. title
        "subsection_format": "{s}.{ss} {t}",       # 1.1 title
        "caption_prefix": "",  # <표 3>, [그림 3]
        "chapter": "제목",  # documents without chapters: # is the document title (centered, 20pt bold)
        "section": "1.1", "subsection": "1.1.1", "ganada": "가. 제목",
        "square": "□ 내용", "circle": "◦ 내용", "dash": "- 내용", "dot": "․ 내용", "note": "* 내용",
        "table_pos": "표 위치", "table_cell": "표 내용", "table_cell_left": "표 내용",
        "table_title": "표 제목", "unit": "단위", "source": "출처",
        "fig_pos": "그림위치", "fig_title": "그림 제목", "body": "바탕글",
    },
}

# Table typesetting norms (HWPUNIT). Why: if a table's left edge sticks out past the text start line of the ○ level, it looks misaligned with the hierarchy
TABLE_INDENT_MARGIN = 1500      # level indent subtracted from the body width (table width cap = body width - this value)
TABLE_MIN_RATIO = 0.5           # table width floor (relative to the cap). Prevents too-narrow widths for 2-3 column label tables
COL_MIN_W = 3000                # minimum column width (about 10.6mm)
COL_UNIT_W = 500                # width of one weighted unit (one half-width character) at 10pt table text (one Korean character = 2 units)
COL_PAD_W = 1800                # left and right padding per column + glyph error margin
COL_SEARCH_STEPS = 40           # bisection steps for the column width baseline (converges below 1 HWPUNIT)
CELL_MARGIN = (510, 510, 141, 141)  # cell padding left, right, top, bottom (HWPUNIT)
FIGURE_CELL_MARGIN_TB = 510     # figure cell top and bottom padding (HWPUNIT). Same value as the left and right padding. Wider than the table default to keep room between the figure and the source row
CELL_UNIT_W = 500               # width of one weighted unit for row height estimation (10pt table text)
FIG_CAPTION_SIDE = "BOTTOM"    # figure caption position (TOP | BOTTOM)
MERGE_LABEL_COLS = 2            # maximum number of leading label columns subject to vertical merging (convention of merging consecutive equal values)
LONG_TABLE_ROWS = 25            # above this: treat-as-character off + engine splitting + header row repetition
# How a table is divided at a page boundary. Same as the three choices of the 한/글 table property 'at page boundary'
PAGE_SPLIT_CELL = "cell"        # split by cell: the table breaks only between rows
PAGE_SPLIT_LINE = "line"        # split: the table also breaks between lines inside a cell
PAGE_SPLIT_NONE = "none"        # no split: the whole table stays on one page
# value of a page boundary directive line → division. The value is compared after spaces are removed
PAGE_SPLIT_WORDS = {"셀단위나눔": PAGE_SPLIT_CELL, "셀단위로나눔": PAGE_SPLIT_CELL, "cell": PAGE_SPLIT_CELL,
                    "나눔": PAGE_SPLIT_LINE, "line": PAGE_SPLIT_LINE,
                    "나누지않음": PAGE_SPLIT_NONE, "none": PAGE_SPLIT_NONE}
# pageBreak value of an HWPX table. TABLE breaks only between rows and CELL also breaks between lines inside a cell (the names run against the meanings)
HWPX_PAGE_BREAK = {PAGE_SPLIT_CELL: "TABLE", PAGE_SPLIT_LINE: "CELL"}
# Division that long tables (engine) have been given. It keeps the output of a long table that has no page boundary directive line and no --cell-break unchanged
LONG_TABLE_PAGE_SPLIT = PAGE_SPLIT_LINE
HEADER_FILL = "#D9D9D9"         # table header background (conventional value in policy reports)
# emphasis cells: the one body column or body row that the (강조: 열 N) or (강조: 행 N) directive line of a table sets. Typeset with a pale gray fill and bold text
# Why one column or row: when many cells are emphasized the emphasis disappears, so each table is limited to the one column or row that holds the conclusion
EMPHASIS_FILL = "#F2F2F2"       # emphasis cell fill (a paler gray than the table header)
DIAGRAM_TITLE_MARK = "# "       # mark written at the start of a box title cell in a box diagram table
DIAGRAM_FLOW_SYMBOLS = "▶◀▲▼"   # flow marks between boxes. Cells with only these marks and empty cells are typeset without borders
DIAGRAM_SIDES = ["top", "bottom", "left", "right"]   # box cells get borders on all four sides regardless of the table outer line rule
EMPHASIS_AXES = {"열": "col", "행": "row"}   # value of the emphasis directive line: 열 N (column) or 행 N (row). N starts at 1. Row numbers count body rows without the header rows
EMPHASIS_VALUE_RE = re.compile(r"^(열|행)\s*(\d+)$")
BORDER_WIDTH_MM = 0.15          # cell rule width (conventional value in policy reports)
BORDER_COLOR = "#000000"
# Why: leaving the outer left and right table rules empty is the policy report convention. The leftmost cell has no left rule and the rightmost cell no right rule
EDGE_OPEN_SIDES = True
FIGURE_IN_TABLE = True          # put a figure in a transparent one-column table and set the table's numbering type to figure (manual editing convention)
ROW_BASE_H = 2000               # one-line row height (한/글 expands to fit content, so this is a minimum)
ROW_LINE_H = 1400               # addition per folded or broken line
NUMERIC_CELL = re.compile(r"^[-+±(]?[\d,]+(?:\.\d+)?%?\)?$")
BULLET_PREFIXES = ("·", "•", "ㆍ", "∙", "○", "◦", "❍", "□", "■", "※", "- ", "▪")
NULL_CELL_MARKS = ("-",)       # mark of a cell with no value. Centered regardless of the column alignment (cell_align)

# Figure size norms (mm, body width about 170mm). Why: a figure filling the full width looks misaligned with the body hierarchy,
# and portrait figures run past one page. Landscape is capped by width, square by width, and portrait by height
IMG_LANDSCAPE_W_MM = 140.0      # ratio 1.4 or more
IMG_SQUARE_W_MM = 90.0          # ratio over 0.8 and under 1.4
IMG_PORTRAIT_H_MM = 110.0       # ratio 0.8 or less
IMG_DEFAULT_DPI = 96.0
IMG_URL_TIMEOUT = 20
COVER_TOP_LINES = 8             # empty lines above the cover title
COVER_TITLE_PT = 2400           # cover title 24pt
COVER_SUB_PT = 1600             # subtitle 16pt
COVER_DATE_PT = 1400            # date 14pt
COVER_ORG_PT = 1600             # organization 16pt
COVER_GAP_LINES = 14            # empty lines between the date and the organization
# Submission letter (build --letter): one page between the cover and the TOC. Order: title, addressee, submission sentence, date, organization, representative, people table
LETTER_TOP_LINES = 3            # blank lines above the letter title
LETTER_GAP_LINES = 3            # blank lines between the title, addressee, submission sentence, date and people table
LETTER_TITLE_PT = 2000          # letter title 20pt
LETTER_TO_PT = 1500             # addressee 15pt
LETTER_BODY_PT = 1400           # submission sentence 14pt
LETTER_DATE_PT = 1400           # date 14pt
LETTER_ORG_PT = 1600            # organization 16pt
LETTER_REP_PT = 1300            # representative 13pt. Regular weight, smaller than the organization name
LETTER_PEOPLE_PT = 1300         # people 13pt
LETTER_PEOPLE_WIDTHS = (0.26, 0.22, 0.34)   # column widths of the people table (role, name, rank) as ratios of the body width
LETTER_PEOPLE_ROW_H = 2600      # row height of the people table
BINDING_CHAPTER_KEY = "chapter{n}"   # name of a chapter that starts a new page in binding page alignment (n is the chapter number). The front units are named letter, toc, body
HEADER_ALIGNS = ("LEFT", "CENTER", "RIGHT")   # header alignment values (align in build --header)
TOC_TAB_POS = 48100             # right dotted tab position of TOC styles (skeleton tabPr value)
TOC_SUB_INDENT = 3000           # TOC subsection indent (twice the section's 1500, conventional policy report value)
TOC_UNIT_W = (700, 600)         # width of one weighted unit for estimating TOC tab width (chapter, section). 한/글 recalculates tabs, so this is for approximate renderer display
TOC_LIST_INDENT = 0             # left margin of list of tables and list of figures entries (overrides the TOC section style margin)
# TOC scope (build --toc-scope). Kinds: four heading levels, two band kinds, tables and figures with numbered captions. Same order as toc_refs.KINDS
TOC_SCOPE_DEFAULT = ("chapter", "section", "table", "figure")
TOC_LIST_KINDS = {"table": "toc.tables", "figure": "toc.figures"}   # kinds listed in a separate list → label key of the list title
# left margin of TOC entries (HWPUNIT). Chapters use the TOC chapter style; the others use the TOC section style with this margin
TOC_INDENT = {"chapter": 0, "section": 1500, "subsection": TOC_SUB_INDENT, "ganada": 4500, "module": TOC_SUB_INDENT, "task": 4500}
# TOC page number method (build --toc-pages). bookmark writes bookmarks and page reference fields. rhwp and soffice write, as plain text, the page numbers calculated from that renderer's page layout
TOC_PAGE_METHODS = ("bookmark", "rhwp", "soffice")
DEFAULT_TOC_PAGES = "bookmark"
TOC_PAGE_RENDERERS = {"rhwp": "rhwp", "soffice": "LibreOffice"}   # renderer names used in build output lines
TOC_PAGES_MISSING_SHOWN = 5     # number of entry names shown when reporting entries without a page
BOOKMARK_DROP_CHARS = ";?#"     # characters removed from HWPX bookmark names. The page reference path uses them as separators and markers
DOCX_BOOKMARK_MAX = 40          # length limit of Word bookmark names
DOCX_BOOKMARK_NAME = "toc_{n:03d}_{slug}"   # names starting with an underscore are not used because Word treats them as hidden bookmarks
CAPTION_GAP = 850               # gap between caption and table (python-hwpx default, the value most common in the real corpus)
BLOCK_GAP_LINES = 0             # empty paragraphs before and after table and figure blocks. Spacing is handled by paragraph margins of the table position and figure position styles
# empty body-style paragraphs before and after a long table with treat-as-character off. Such a table is placed apart from the text flow,
# so the paragraph margins of the table position style alone leave it touching the neighboring paragraphs
LONG_TABLE_GAP_LINES = 1
# scope of source footnote merging (build --footnote-merge): □, section (##), chapter (#), whole document
NOTE_MERGE_SCOPES = ("square", "section", "chapter", "document")
NOTE_SCOPE_HEADING_LEVEL = {"section": 2, "chapter": 1}   # the scope changes at headings of this level or above
# how a repeated citation inside the source footnote merging scope is shown (build --footnote-repeat): number is a cross-reference to the first footnote number, omit shows nothing
NOTE_REPEATS = ("number", "omit")
DEFAULT_NOTE_REPEAT = "number"
# rounds of typesetting and page reading for the same-page footnote cleanup (build --footnote-page-dedupe).
# Removing a footnote changes the page layout after it, so the targets settle from the front of the document. The free rounds pick the targets from scratch each time.
# When the targets do not settle within the free rounds, a citation that left the targets is never added again, which ends the rounds. The maximum is a safety value for the case that still does not settle
PAGE_DEDUPE_FREE_ROUNDS = 12
PAGE_DEDUPE_MAX_ROUNDS = 30
# docx bookmark for reading pages in the same-page footnote cleanup (n is the citation index). Written only in the typesetting pass that reads pages, never left in the delivered document
# The name uses letters and digits only. Characters such as the underscore change to another notation when the name becomes a PDF destination name
NOTE_PROBE_BOOKMARK = "jujanoteprobe{n}"
NOTE_PROBE_ID_BASE = 2000000    # first id of the page-reading bookmarks. A range that does not overlap the TOC bookmark ids and the footnote bookmark ids
# The LibreOffice PDF export option and the poppler command below are the names at the time this script was written. They write bookmarks as PDF destinations and list the page of each destination.
# If the installed version prints the notice that the cleanup was skipped, find the option and command with the same function and replace only the values
SOFFICE_PDF_EXPORT = "pdf:writer_pdf_Export"
SOFFICE_PDF_EXPORT_DESTS = 'pdf:writer_pdf_Export:{"ExportBookmarksToPDFDestination":{"type":"boolean","value":"true"}}'
# Export option that keeps the blank pages of odd-page section breaks (docx of build --binding) in the PDF. Added to the export option set
SOFFICE_PDF_KEEP_BLANK = '"IsSkipEmptyPages":{"type":"boolean","value":"false"}'
PDF_DESTS_COMMAND = ("pdfinfo", "-dests")
PDF_TEXT_COMMAND = ("pdftotext",)   # poppler command that prints PDF text with page separators. The TOC page number method uses it to find the marker text of the hwpx lookup copy
PDF_PAGE_SEPARATOR = "\f"           # page separator in the output of PDF_TEXT_COMMAND
CROSSREF_FIELD_ID = "628650598"  # field kind id of 한/글 cross-reference fields (control id "%xrf" as an integer)

# Labels: fixed strings printed into documents, manuscript notation the parser recognizes, and docx language tags. Defaults are the current Korean notation
# A label file (JSON, proposal.py `build --labels`) overrides some keys. Missing keys keep the default, unknown keys are an ERROR
# Why one table and one accessor (label): documents in other languages come from a label file with no per-language branch, and without overrides the document stays as before
LABEL_DEFAULTS = {
    # heading number formats. None keeps the active profile value (chapter_format, chapter_label, section_format, subsection_format, item_format)
    "formats": {"chapter": None, "chapter_label": None, "section": None, "subsection": None, "item": None},
    "letters": {"items": "가나다라마바사아자차카타파하", "format": "{x}."},   # letter sequence and notation of the 가나다 level. {g} in formats
    "toc": {"title": "목  차", "tables": "표 목차", "figures": "그림 목차"},
    "letter": {"title": "제 출 문"},   # title of the submission letter (build --letter). The title of the letter file overrides it
    # captions: word (label) and brackets (open, close) of numbered captions <표 1-1>, Word number field name (seq, None means label)
    "caption": {"table": {"label": "표", "open": "<", "close": ">", "seq": None},
                "figure": {"label": "그림", "open": "[", "close": "]", "seq": None}},
    # manuscript notation: source lines (출처:, (출처)), unit lines ((단위: )), table captions (<표>), figure captions ([그림]). Overrides only add tokens
    "notation": {"source": ["출처", "자료", "주"], "unit": ["단위"], "table": ["표"], "figure": ["그림"]},
    # docx default run language (w:lang). With Latin ko-KR, LibreOffice breaks English words and numbers mid-token (3,|456), so en-US
    "language": {"latin": "en-US", "east_asia": "ko-KR"},
    "output": {"proposal": "제안서", "report": "사전진단보고서", "plan": "기획보고서", "rnd": "연구개발계획서"},   # delivered file names per output type
}
FORMAT_PROFILE_KEYS = {"chapter": "chapter_format", "chapter_label": "chapter_label", "section": "section_format",
                       "subsection": "subsection_format", "item": "item_format"}
# placeholders per format. n chapter number, r Roman chapter number, c chapter, s section, ss subsection, g 가나다 letter (letters.format applied), i item number, t title
FORMAT_FIELDS = {"chapter": ("n", "r", "t"), "chapter_label": ("n", "r"), "section": ("c", "s", "t"),
                 "subsection": ("c", "s", "ss", "g", "t"), "item": ("i", "g", "t")}
# Line layout of source rows. A manuscript source line that ends with the source separator shares one source row with the next line
SOURCE_SEP = ";"
SOURCE_LAYOUTS = ("auto", "break", "inline")   # auto=lines as written, break=one line per source, inline=joined into one line
DEFAULT_SOURCE_LAYOUT = "auto"
SOURCE_SPLIT_RE = re.compile(rf"(?<={re.escape(SOURCE_SEP)})\s+")   # spaces and line boundaries after the source separator
# Glyph widths for the upper bound of a source label width (multiple of the font size). Hangul, Hanja and the note mark are full width, others half width
FULLWIDTH_EM = 1.0
HALFWIDTH_EM = 0.5
SOURCE_LABEL_GAP_EM = 0.25      # gap added to the upper bound of the source label width in a source row (multiple of the font size)
# mark that tells note lines from source lines in the transparent rows below tables and figures. Its Unicode East Asian width is ambiguous (A), but Korean fonts draw it full width like Hangul
NOTE_ROW_MARKS = ("※",)
# Typesetting adjustment lines. Values are changes (%p) against the style values, so one notation works with any form
FIT_RE = re.compile(r"^\(\s*조판\s*조정\s*(시작|끝|begin|end)?\s*(?:[:：]\s*(.*))?\)$")
DIRECTIVE_LINE_RE = re.compile(r"^\([^()]*[:：][^()]*\)$")   # parenthesized directive line ((단위: ), (폭: ), (장표: ), (삽입: ) and so on): one pair of parentheses around the whole line with a colon inside
# Summary box directive line '(요약 상자: sentence)'. The closing parenthesis is the last character of the line. The summary sentence can contain parentheses, so it is matched apart from DIRECTIVE_LINE_RE. proposal.py turns the line into a summary box element
SUMMARY_LINE_RE = re.compile(r"^\(\s*요약\s*상자\s*[:：]\s*(.*?)\s*\)$")
EMPHASIS_SENTENCE_RE = re.compile(r"^\(\s*강조\s*문장\s*[:：]\s*(.*?)\s*\)$")   # emphasis sentence directive line '(강조 문장: sentence)'. A standalone element in the same form as the summary box directive line; it holds one conclusion sentence in a gray box
FIT_ITEM_RE = re.compile(r"^(.+?)\s*([+-]?\d+(?:\.\d+)?)\s*(?:%p|%)?$")   # one item of an adjustment line ('장평 -3')
FIT_KEYS = {"장평": "ratio", "자간": "spacing", "줄간격": "line", "ratio": "ratio", "spacing": "spacing", "line": "line",
            "글자크기": "size", "size": "size", "칸여백": "margin", "margin": "margin",   # font size and cell margin apply to table cells only
            "그림크기": "figure", "figuresize": "figure"}   # figure size applies to figures only
FIT_RANGE_WORDS = {"시작": "begin", "끝": "end", "begin": "begin", "end": "end"}
FIT_BOUNDS = {"ratio": (50, 200), "spacing": (-50, 50), "line": (50, 500),   # value range Hangul accepts (%)
              "size": (7, 20), "margin": (10, 200),   # ranges of the table font size (pt) and the inner cell margin (% of the base margin)
              "figure": (50, 200)}   # range against the base figure size (%). The body width limits enlargement once more (fit_figure)
# One-line item of an adjustment line. It takes the item name without a value, and a table may add column numbers, row numbers and attached row names after it ('한 줄', '한 줄 3-6열', '한 줄 2-4행', '한 줄 출처')
FIT_ONE_LINE = "oneline"                                  # key held in a typesetting adjustment. The value is a tuple holding the target of each item (OneLine)
FIT_ONE_LINE_WORDS = ("한 줄로 입력", "한 줄", "one line")   # item names. Spaces between the words match with or without them (longer names are matched first)
FIT_COLUMN_WORDS = ("열", "cols", "col", "columns")        # words that may be attached to or written apart from the column numbers
FIT_ROW_WORDS = ("행", "rows", "row")                      # words that may be attached to or written apart from the row numbers
# Names of the rows attached to a table or figure. An attached row is one cell across the whole table width, so it is named and not numbered ('한 줄 출처')
FIT_ATTACHED_WORDS = {"단위": "unit", "unit": "unit", "출처": "source", "source": "source", "주석": "note", "note": "note"}
FIT_ATTACHED_KINDS = ("unit", "source", "note")
ONE_LINE_RE = re.compile(r"^(?:%s)(?![A-Za-z])\s*(.*)$" % "|".join(r"\s*".join(map(re.escape, w.split())) for w in FIT_ONE_LINE_WORDS),
                         re.IGNORECASE)
ONE_LINE_SPAN_RE = re.compile(r"^(\d+)(?:-(\d+))?(\D*)$")   # one number ('3') or a range ('3-6') and a word attached after it ('3-6열')
HWPX_LINE_WRAP_SQUEEZE = "SQUEEZE"   # stored value of the one-line setting (lineWrap of a paragraph shape and of a cell). 한/글 narrows the letter spacing to fit the text on one line
# Notice thresholds of the one-line setting. build prints a WARN when the estimated squeeze needed to fit the text on one line is beyond the threshold
# Why letter spacing -6: a NanumBarunGothic Hangul glyph has an advance of 0.892em and an average outline width of 0.83em, so neighbouring glyphs touch from about -6% (advance and outline widths of the font file)
ONE_LINE_WARN_SPACING = -6      # hwpx: estimate of the letter spacing that 한/글 narrows (%)
# Why ratio 90: narrower glyphs look different in width from the paragraphs around them
ONE_LINE_WARN_RATIO = 90        # docx: ratio that build calculates and writes (%)
ONE_LINE_DOCX_SLACK = 0.02      # slack left in the line width when the one-line setting of docx calculates the ratio (share of the line width). Keeps text from wrapping to the next line through the error of the glyph width estimate
ONE_LINE_SAMPLE_CHARS = 20      # cap on the characters of the text shown on a one-line notice line
# NanumBarunGothic glyph widths for the width estimate (multiples of the font size). Used for the squeeze of the one-line setting and the footnote hanging indent. The bold font has the same widths
# A character not in the table counts as the Hangul width when it is East Asian wide or ambiguous (Hangul, Hanja, symbols) and as the half width otherwise
GLYPH_EM = {
    '!': 0.446, '"': 0.297, '#': 0.583, '$': 0.583, '%': 0.892, '&': 0.892, "'": 0.297, '(': 0.446, ')': 0.446,
    '*': 0.446, '+': 0.583, ',': 0.297, '-': 0.583, '.': 0.297, '/': 0.446, '0': 0.583, '1': 0.583, '2': 0.583,
    '3': 0.583, '4': 0.583, '5': 0.583, '6': 0.583, '7': 0.583, '8': 0.583, '9': 0.583, ':': 0.297, ';': 0.297,
    '<': 0.446, '=': 0.583, '>': 0.446, '?': 0.669, '@': 1.052, 'A': 0.644, 'B': 0.627, 'C': 0.639, 'D': 0.721,
    'E': 0.596, 'F': 0.554, 'G': 0.71, 'H': 0.718, 'I': 0.247, 'J': 0.41, 'K': 0.626, 'L': 0.529, 'M': 0.884, 'N': 0.71,
    'O': 0.752, 'P': 0.586, 'Q': 0.752, 'R': 0.61, 'S': 0.592, 'T': 0.621, 'U': 0.696, 'V': 0.635, 'W': 0.961,
    'X': 0.617, 'Y': 0.611, 'Z': 0.594, '[': 0.446, '\\': 0.961, ']': 0.446, '^': 0.434, '_': 0.446, '`': 0.297,
    'a': 0.56, 'b': 0.588, 'c': 0.49, 'd': 0.588, 'e': 0.559, 'f': 0.34, 'g': 0.588, 'h': 0.592, 'i': 0.244, 'j': 0.301,
    'k': 0.53, 'l': 0.244, 'm': 0.892, 'n': 0.592, 'o': 0.577, 'p': 0.588, 'q': 0.588, 'r': 0.383, 's': 0.475,
    't': 0.357, 'u': 0.592, 'v': 0.53, 'w': 0.788, 'x': 0.528, 'y': 0.53, 'z': 0.473, '{': 0.446, '|': 0.446, '}': 0.446,
    '~': 0.669, '·': 0.446, '‘': 0.303, '’': 0.303, '“': 0.446, '”': 0.446,
}
HANGUL_EM = 0.892               # width of one Hangul glyph (multiple of the font size)
SPACE_GLYPH_EM = 0.224          # space width of the font (multiple of the font size). The width of a space drawn by Word
SPACE_EM = 0.5                  # space width in 한/글 (multiple of the font size). The skeleton character shapes do not use the font space width, so it is half the font size. docx adds letter spacing to a space to match the width
KEEP_NEXT_STYLE_NAMES: frozenset = frozenset()   # names of the heading styles that carry the keep-with-next setting in the default template. Used by the page-end title check of a document with the setting turned off; proposal.py fills it from the style table of the settings part
LINE_PERCENT_FALLBACK = 100     # value (%) used to estimate the line height of a style whose line spacing is not a % of the font size
SOURCE_PAREN_EXCLUDE = ("주",)   # tokens left out of the parenthesized source mark. (주) abbreviates 주식회사 (Inc.), so it is not a source line
LANG_TAG_RE = re.compile(r"[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*")
_labels: dict = json.loads(json.dumps(LABEL_DEFAULTS))   # current labels (a copy of the defaults with load_labels overrides applied)

# rhwp renderer
RHWP_RELEASE_PAGE = "https://github.com/edwardkim/rhwp/releases/latest"
RENDER_DPI = 80
PART_REVIEW_PAGES = 50   # page threshold above which render prints the part review notice

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
MANUAL_SYMBOLS = {"square": "□ ", "circle": "○ ", "dash": "- ", "dot": "ㆍ ", "note": "※ "}


# ═══════════════════════════════════════════════════════════════════════
# 1. Markdown parser: normalizes manuscripts into a list of (kind, payload) elements
# ═══════════════════════════════════════════════════════════════════════
@dataclass
class Element:
    kind: str                # heading square circle dash dot note table image pagebreak
    text: str = ""
    level: int = 0           # heading: 1-4, bullet: indent rank
    data: dict = field(default_factory=dict)


HEADING_RE = re.compile(r"^(#{1,4})\s+(.*)$")
BULLET_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
IMAGE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
IMAGE_TEXT_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")   # figure notation left inside body text (lint for a line not read as a figure)
TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
FOOTNOTE_DEF_RE = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
NUM_PREFIX_RE = re.compile(r"^(제\s*\d+\s*장|\d+(?:\.\d+)*\.?|[가-힣]\.)\s+")
SQUARE_MARK = ("□", "■", "☐")
CIRCLE_MARK = ("○", "❍", "◦", "ㅇ")
NOTE_MARK = ("※", "*")


def label(key: str):
    """Label value. key is a dotted path ("toc.title", "caption.table", "notation.source")"""
    v = _labels
    for k in key.split("."):
        v = v[k]
    return v


def letter_label(i: int) -> str:
    """Notation of the i-th letter of the 가나다 level (default "가.")"""
    items = label("letters.items")
    return label("letters.format").format(x=items[(i - 1) % len(items)])


def apply_format_labels(profile: dict) -> dict:
    """Apply formats.* overrides to a copy of the profile. Keys whose value is None keep the profile value"""
    out = dict(profile)
    for k, pk in FORMAT_PROFILE_KEYS.items():
        if _labels["formats"][k] is not None:
            out[pk] = _labels["formats"][k]
    return out


def _alt(tokens: list[str]) -> str:
    """Turn a token list into a regex alternation. Longer tokens come first to prevent prefix matches"""
    return "|".join(re.escape(t) for t in sorted(tokens, key=len, reverse=True))


def _compile_notation():
    """Rebuild the manuscript notation regexes from the current labels. With default labels the verdicts equal the previous regexes"""
    global CAPTION_RE, FIG_CAPTION_RE, UNIT_RE, SOURCE_RE, SOURCE_PAREN_RE
    n = _labels["notation"]
    paren = _alt([t for t in n["source"] if t not in SOURCE_PAREN_EXCLUDE])
    CAPTION_RE = re.compile(rf"^[<＜]\s*(?:{_alt(n['table'])})\s*[^>＞]*[>＞]\s*(.*)$")
    FIG_CAPTION_RE = re.compile(rf"^\[\s*(?:{_alt(n['figure'])})\s*[^\]]*\]\s*(.*)$")
    UNIT_RE = re.compile(rf"^\(\s*(?:{_alt(n['unit'])})\s*[:：].*\)$")
    SOURCE_RE = re.compile(rf"^(?:[(（]\s*(?:{paren})\s*[)）]|(?:{_alt(n['source'])})\s*[:：])")
    SOURCE_PAREN_RE = re.compile(rf"^[(（]\s*({paren})\s*[)）]\s*")   # turns the (출처) notation into "출처: "


_compile_notation()


def load_labels(path: str) -> list[str]:
    """Override the defaults with a label file (JSON). Missing keys keep the default. Unknown keys and format errors are collected and stop with ERROR
    notation.* only adds tokens (the default tokens stay recognized). Returns the list of overridden keys"""
    global _labels
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        sys.exit(f"ERROR: could not read label file {path} ({ex})")
    merged = json.loads(json.dumps(LABEL_DEFAULTS))
    errors: list[str] = []
    changed: list[str] = []

    def walk(src, dst: dict, base: dict, prefix: str):
        if not isinstance(src, dict):
            errors.append(f"{prefix or 'top level'}: JSON object required")
            return
        for k, v in src.items():
            key = f"{prefix}.{k}" if prefix else k
            if k not in base:
                errors.append(f"unknown key '{key}' (keys at this level: {', '.join(base)})")
            elif isinstance(base[k], dict):
                walk(v, dst[k], base[k], key)
            elif isinstance(base[k], list):  # manuscript notation: appended after the default tokens
                vals = [v] if isinstance(v, str) else v
                if not isinstance(vals, list) or not all(isinstance(x, str) and x.strip() for x in vals):
                    errors.append(f"{key}: string or list of strings required")
                    continue
                dst[k] = list(dict.fromkeys(base[k] + [x.strip() for x in vals]))
                changed.append(key)
            elif key == "letters.items" and isinstance(v, list) and v and all(isinstance(x, str) and x for x in v):
                dst[k] = v
                changed.append(key)
            elif not isinstance(v, str):
                errors.append(f"{key}: string required")
            else:
                dst[k] = v
                changed.append(key)
    walk(data, merged, LABEL_DEFAULTS, "")
    sample = {"n": 1, "r": "Ⅰ", "t": "T", "c": 1, "s": 1, "ss": 1, "g": "g", "i": 1}
    for k, fields in FORMAT_FIELDS.items():
        fmt = merged["formats"][k]
        if fmt is None:
            continue
        try:
            fmt.format(**{f: sample[f] for f in fields})
        except (KeyError, IndexError, ValueError):
            errors.append(f"formats.{k}: allowed placeholders are {', '.join('{' + f + '}' for f in fields)}")
    try:
        merged["letters"]["format"].format(x="g")
    except (KeyError, IndexError, ValueError):
        errors.append("letters.format: the allowed placeholder is {x}")
    if not merged["letters"]["items"]:
        errors.append("letters.items: at least one letter required")
    for kind, cap in merged["caption"].items():
        if not (cap["seq"] or cap["label"]).strip():
            errors.append(f"caption.{kind}: an empty label needs seq (the Word number field name)")
    for k, v in merged["language"].items():
        if not LANG_TAG_RE.fullmatch(v):
            errors.append(f"language.{k}: language tag format (for example ko-KR) required '{v}'")
    for k, v in merged["output"].items():
        if not v.strip() or re.search(r"[\\/]", v):
            errors.append(f"output.{k}: file name without path separators required '{v}'")
    if errors:
        sys.exit(f"ERROR: label file {path}: {len(errors)} errors\n" + "\n".join(f"   {e}" for e in errors))
    _labels = merged
    _compile_notation()
    return changed


def _strip_marker(text: str, marks: tuple[str, ...]) -> str | None:
    for m in marks:
        if text.startswith(m):
            return text[len(m):].lstrip()
    return None


def _note_text(text: str) -> str | None:
    """The note text without its note mark (※, *). None when the line is not a note.
    Why: '*' serves as both a note mark and an emphasis mark, so a line that starts with emphasis (**bold**, *italic*) is read as a statement"""
    if text.startswith("**") or ((m := INLINE_RE.match(text)) and m.group().startswith("*")):
        return None
    return _strip_marker(text, NOTE_MARK)


def parse_markdown(path: str) -> tuple[list[Element], dict[str, str]]:
    lines = hold_escapes(pathlib.Path(path).read_text(encoding="utf-8")).splitlines()
    footnotes: dict[str, str] = {}
    indents = sorted({len(m.group(1).expandtabs(4)) for ln in lines
                      if (m := BULLET_RE.match(ln))})
    elems: list[Element] = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()
        i += 1
        if not stripped:
            continue
        if m := FOOTNOTE_DEF_RE.match(stripped):
            footnotes[m.group(1)] = m.group(2)
            continue
        if stripped == "---":
            elems.append(Element("pagebreak"))
            continue
        if m := HEADING_RE.match(stripped):
            elems.append(Element("heading", m.group(2).strip(), len(m.group(1))))
            continue
        if stripped.startswith("|"):
            rows = []
            j = i - 1
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append(lines[j].strip())
                j += 1
            i = j
            tbl = _parse_table(rows, elems)
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and UNIT_RE.match(lines[i].strip()) and not tbl.data.get("unit"):
                tbl.data["unit"] = lines[i].strip()  # a unit line written after the table also becomes the unit row above the table
                i += 1
            elems.append(tbl)
            continue
        if m := IMAGE_RE.match(stripped):
            elems.append(Element("image", m.group(1).strip(),
                                 data={"path": release_escapes(m.group(2).strip()), "base": os.path.dirname(path)}))
            continue
        if m := CAPTION_RE.match(stripped):
            elems.append(Element("table_caption", m.group(1).strip()))
            continue
        if m := FIG_CAPTION_RE.match(stripped):
            if elems and elems[-1].kind == "image":
                elems[-1].text = m.group(1).strip()
            continue
        if UNIT_RE.match(stripped):
            elems.append(Element("unit", stripped))
            continue
        if m := FIT_RE.match(stripped):
            elems.append(Element("fit", stripped, data={"range": FIT_RANGE_WORDS.get(m.group(1)), "spec": m.group(2) or ""}))
            continue
        if stripped.startswith(">"):  # a quote line gets its role from its content (source if it is a source notation, otherwise a note)
            body = stripped.lstrip("> ").strip()
            kind = "source" if SOURCE_RE.match(body) else "note"
            if kind == "source":
                body, i = _read_source(lines, i, body)
            elems.append(Element(kind, SOURCE_PAREN_RE.sub(r"\1: ", body)))
            continue
        if SOURCE_RE.match(stripped):
            stripped, i = _read_source(lines, i, stripped)
            elems.append(Element("source", SOURCE_PAREN_RE.sub(r"\1: ", stripped)))
            continue
        if (t := _strip_marker(stripped, SQUARE_MARK)) is not None:
            elems.append(Element("square", t))
            continue
        if (t := _note_text(stripped)) is not None:
            if SOURCE_RE.match(t):
                t, i = _read_source(lines, i, t)
            elems.append(Element("note", t))
            continue
        if m := BULLET_RE.match(raw):
            indent = len(m.group(1).expandtabs(4))
            rank = indents.index(indent) if indent in indents else len(indents)
            body = m.group(2).strip()
            if (t := _strip_marker(body, CIRCLE_MARK)) is not None:
                elems.append(Element("circle", t))
            elif (t := _strip_marker(body, SQUARE_MARK)) is not None:
                elems.append(Element("square", t))
            elif (t := _note_text(body)) is not None:
                elems.append(Element("note", t))
            else:
                kind = ("circle", "dash", "dot")[min(rank, 2)]
                elems.append(Element(kind, body))
            continue
        if (t := _strip_marker(stripped, CIRCLE_MARK)) is not None:
            elems.append(Element("circle", t))
            continue
        elems.append(Element("circle", stripped))  # ordinary paragraphs are treated as ○ text
    return _apply_fit(elems), footnotes


def _read_source(lines: list[str], i: int, first: str) -> tuple[str, int]:
    """Reads the lines after a source line that ends with the source separator as lines of the same source row. Line boundaries stay as '\\n'"""
    parts = [first]
    while parts[-1].endswith(SOURCE_SEP) and i < len(lines) and _is_source_tail(lines[i]):
        parts.append(lines[i].strip().lstrip("> ").strip())
        i += 1
    return "\n".join(parts), i


def _is_source_tail(line: str) -> bool:
    """A line that can continue a source row. Blank lines and lines that start with another manuscript notation are excluded"""
    s = line.strip().lstrip("> ").strip()
    if not s or s == "---" or s.startswith(("|", "#", "!")) or BULLET_RE.match(line):
        return False
    if DIRECTIVE_LINE_RE.match(s) or FIT_RE.match(s) or SUMMARY_LINE_RE.match(s) or EMPHASIS_SENTENCE_RE.match(s):
        return False
    if _strip_marker(s, SQUARE_MARK + CIRCLE_MARK + NOTE_MARK) is not None:
        return False
    return not any(rx.match(s) for rx in (SOURCE_RE, CAPTION_RE, FIG_CAPTION_RE, FOOTNOTE_DEF_RE))


def source_lines(text: str, layout: str) -> list[str]:
    """Typeset lines of a source row. auto keeps the manuscript lines, break gives one line per source, inline joins them into one line"""
    if layout == "break":
        return SOURCE_SPLIT_RE.split(text)
    lines = text.split("\n")
    return lines if layout == "auto" else [" ".join(lines)]


ROW_BREAK_RE = re.compile(r"[ \t]*<br>[ \t]*")   # forced line break notation in source rows and ※ note rows. Spaces around it are removed so none stay at a line end or start


def row_breaks(text: str) -> str:
    """Turns the <br> notation in a transparent row text into forced line breaks ('\\n'). Applied after the source line layout, so it stays even with inline fixed.
    Why: line breaking in line tidying. A line where only 1-2 characters carry over is split before a unit of meaning, so names do not break apart awkwardly"""
    return ROW_BREAK_RE.sub("\n", text)


def source_text(text: str, layout: str) -> str:
    """Lays out a text that starts with a source label for the line layout (line boundaries are '\\n'). Other notes stay as they are"""
    return "\n".join(source_lines(text, layout)) if SOURCE_RE.match(text) else text


def source_label(text: str) -> tuple[str, str]:
    """Splits a source row text into the source label ('자료:') and the text after it. A text without a label returns an empty label"""
    m = SOURCE_RE.match(text)
    return (m.group(0), text[m.end():].lstrip(" ")) if m else ("", text)


def row_label(text: str) -> tuple[str, str]:
    """Splits a transparent row text into the leading label (source label '자료:' or note mark '※') and the text after it. A text without a label returns an empty label.
    Why: a tab after either label and a hanging indent align the second line with the start of the first-line text. The mark stays as body text, so users can edit it like ordinary text in Hangul"""
    label, body = source_label(text)
    mark = "" if label else next((m for m in NOTE_ROW_MARKS if text.startswith(m)), "")
    return (mark, text[len(mark):].lstrip(" ")) if mark else (label, body)


def label_hang_hu(label: str, size_hu: float, ratio: float = 100, spacing: float = 0) -> int:
    """Hanging indent width: the upper bound of the source label or note mark width plus a gap (HWPUNIT). It aligns the second line of a transparent row with the start of the first-line text.
    A tab puts the first-line text at the same position, so the gap after the label absorbs glyph width differences between fonts"""
    em = sum(FULLWIDTH_EM if _weighted_len(ch) == 2 or ch in NOTE_ROW_MARKS else HALFWIDTH_EM for ch in label)
    return math.ceil(size_hu * (em * ratio + len(label) * spacing) / 100 + size_hu * SOURCE_LABEL_GAP_EM)


def source_row_height(text: str, line_h: float) -> int:
    """Minimum height of a source row (HWPUNIT). A broken source row grows by the style line height for each line after the first"""
    return round(ROW_BASE_H + line_h * text.count("\n"))


@dataclass(frozen=True)
class OneLine:
    """Target of one one-line item. cols and rows are the column numbers and row numbers of the table (from 1, None when not given), attached holds the kinds of attached rows.
    An item with both columns and rows targets the cells where they cross, and an item with one of them targets every cell of those columns or rows"""
    cols: frozenset | None = None
    rows: frozenset | None = None
    attached: frozenset = frozenset()

    @property
    def whole(self) -> bool:
        """An item with no target given. Every cell and attached row of the table is a target"""
        return self.cols is None and self.rows is None and not self.attached

    @property
    def picks_cells(self) -> bool:
        """An item that selects table cells. An item with attached row names only selects no cell"""
        return self.cols is not None or self.rows is not None or not self.attached


def parse_one_line(spec: str) -> OneLine | None:
    """Reads the target spec of a one-line item ('3-6열', '2-4행', '3-6열 2-4행', '출처', 'cols 3-6 rows 2-4'). Returns None when it cannot be read.
    A word attached after a number ('3-6열') and a word written before the numbers ('cols 3-6') set the kind of the numbers, and a number with no word is a column number"""
    picked: dict[str, set[int]] = {"cols": set(), "rows": set()}
    attached: set[str] = set()
    pending: list[int] = []   # numbers whose kind is not set yet (the 2 of '2 4-6열')
    axis, after_name = None, False
    for token in spec.lower().split():
        word_axis = "cols" if token in FIT_COLUMN_WORDS else "rows" if token in FIT_ROW_WORDS else None
        if word_axis:
            if pending:   # a word written apart after the numbers, as in '3-6 열'
                picked[word_axis].update(pending)
                pending = []
            elif not (after_name and word_axis == "rows"):   # the '행' of '출처 행' belongs to the attached row name
                axis = word_axis
            after_name = False
            continue
        after_name = False
        name = next((token[:-len(w)] for w in FIT_ROW_WORDS if token.endswith(w) and token[:-len(w)] in FIT_ATTACHED_WORDS), token)
        if name in FIT_ATTACHED_WORDS:
            attached.add(FIT_ATTACHED_WORDS[name])
            after_name = True
            continue
        span = ONE_LINE_SPAN_RE.match(token)
        if span is None or int(span.group(1)) < 1 or int(span.group(2) or span.group(1)) < int(span.group(1)):
            return None
        numbers = range(int(span.group(1)), int(span.group(2) or span.group(1)) + 1)
        suffix = span.group(3)
        suffix_axis = "cols" if suffix in FIT_COLUMN_WORDS else "rows" if suffix in FIT_ROW_WORDS else None
        if suffix and suffix_axis is None:
            return None
        if suffix_axis:
            picked[suffix_axis].update(pending)
            picked[suffix_axis].update(numbers)
            pending = []
        elif axis:
            picked[axis].update(numbers)
        else:
            pending.extend(numbers)
    picked["cols"].update(pending)
    return OneLine(frozenset(picked["cols"]) or None, frozenset(picked["rows"]) or None, frozenset(attached))


def parse_fit(spec: str) -> tuple[dict[str, float], list[str]]:
    """Reads the values of an adjustment line as {item: change}. The one-line item is {FIT_ONE_LINE: a tuple holding the target of each item (OneLine)}.
    Pieces it cannot read are returned separately"""
    vals: dict[str, float] = {}
    bad: list[str] = []
    specs: list[str] = []   # target spec text of each one-line item
    open_spec = False       # the piece before was a one-line item with targets. A spec continued after a comma ('한 줄 2, 4-6열') is read as the same item
    for piece in filter(None, (s.strip() for s in re.split(r"[,，]", spec))):
        one_line = ONE_LINE_RE.match(piece)
        if one_line is not None:
            open_spec = parse_one_line(one_line.group(1)) is not None and bool(one_line.group(1).strip())
            if parse_one_line(one_line.group(1)) is None:
                bad.append(piece)
            else:
                specs.append(one_line.group(1))
            continue
        if open_spec and parse_one_line(piece) is not None and parse_one_line(f"{specs[-1]} {piece}") is not None:
            specs[-1] = f"{specs[-1]} {piece}"
            continue
        open_spec = False
        m = FIT_ITEM_RE.match(piece)
        key = FIT_KEYS.get(re.sub(r"\s+", "", m.group(1)).lower()) if m else None
        if key is None:
            bad.append(piece)
        else:
            vals[key] = float(m.group(2))
    if specs:
        vals[FIT_ONE_LINE] = tuple(parse_one_line(s) for s in specs)
    return vals, bad


def _apply_fit(elems: list[Element]) -> list[Element]:
    """Moves adjustment lines into data['fit'] of their target elements and drops them from the element list. A single line targets the next element, a begin line targets the elements up to the end line.
    Unreadable values and unpaired begin or end lines are kept in data['fit_issues'] of the following element for lint to report"""
    out: list[Element] = []
    once = ranged = None
    once_text = ""
    issues: list[str] = []
    for e in elems:
        if e.kind != "fit":
            fit = {**(ranged or {}), **(once or {})}
            if fit:
                e.data["fit"] = fit
            if "figure" in (once or {}) and e.kind != "image":
                issues.append(f"[adjustment value] the figure size item of '{once_text}' has no effect because the next element is not a figure. Put the line right before the figure line")
            if issues:
                e.data["fit_issues"], issues = issues, []
            once = None
            out.append(e)
            continue
        vals, bad = parse_fit(e.data["spec"])
        issues += [f"[adjustment value] cannot read '{p}' in '{e.text}'. Write an item (장평, 자간, 줄 간격, 그림 크기) and a change, as in '장평 -3, 자간 -2'. "
                   "Write the one-line item as '한 줄', '한 줄 3-6열', '한 줄 2-4행' or '한 줄 출처'" for p in bad]
        if e.data["range"] == "end":
            if ranged is None:
                issues.append(f"[adjustment range] '{e.text}' has no begin line before it")
            ranged = None
        elif e.data["range"] == "begin":
            ranged = vals
        else:
            once, once_text = vals, e.text
    if ranged is not None:
        issues.append("[adjustment range] no end line, so the begin line applies to the end of the document. Put an end line after the range")
    if issues and out:
        out[-1].data.setdefault("fit_issues", []).extend(issues)
    return out


def fit_value(key: str, base: float, fit: dict | None) -> float:
    """A style value plus the adjustment change (ratio, spacing, line spacing), limited to the range Hangul accepts"""
    low, high = FIT_BOUNDS[key]
    return min(high, max(low, base + (fit or {}).get(key, 0)))


def fit_char_scale(fit: dict | None) -> float:
    """Scale that the ratio and spacing adjustment gives to the glyph width (skeleton base: ratio 100%, spacing 0%). Multiplied into the line count estimate of table rows"""
    return (fit_value("ratio", 100, fit) + fit_value("spacing", 0, fit)) / 100


def fit_size_scale(base_pt: float, fit: dict | None) -> float:
    """Scale that the font size change (pt) of a typesetting adjustment gives to the table font size. Multiplied into the cell line count and the row height estimate"""
    return fit_value("size", base_pt, fit) / base_pt if base_pt and (fit or {}).get("size") else 1.0


def fit_cell_margin(fit: dict | None) -> tuple:
    """Inner cell margin (left, right, top, bottom) with the cell margin change (%p) of a typesetting adjustment applied"""
    if not (fit or {}).get("margin"):
        return CELL_MARGIN
    scale = fit_value("margin", 100, fit) / 100
    return tuple(round(v * scale) for v in CELL_MARGIN)


def fit_row_pad_scale(fit: dict | None, height_scale: float) -> float:
    """Scale that the cell margin change (%p) of a typesetting adjustment gives to the top and bottom padding of a row. Divided by the scale multiplied into the row height (height_scale) so that only the cell margin change remains on the padding"""
    if not (fit or {}).get("margin") or not height_scale:
        return 1.0
    return fit_value("margin", 100, fit) / 100 / height_scale


def fit_line_scale(base: float | None, fit: dict | None) -> float:
    """Scale that a line spacing adjustment gives to the line height. Multiplied into the minimum table row height"""
    return fit_value("line", base, fit) / base if base and (fit or {}).get("line") else 1.0


def one_line_cells(fit: dict | None, nrow: int, ncol: int) -> frozenset:
    """Cells of a table that take the one-line setting (row, column, from 0). Row numbers count the rows of the table with the header rows included.
    An item with both columns and rows selects the cells where they cross, an item with one of them every cell of those columns or rows, and an item with neither every cell. The targets of several items all apply.
    A merged cell is judged by the position of its first cell (top left)"""
    cells: set[tuple[int, int]] = set()
    for item in (fit or {}).get(FIT_ONE_LINE) or ():
        if not item.picks_cells:
            continue
        rows = range(nrow) if item.rows is None else [r - 1 for r in item.rows if r <= nrow]
        cols = range(ncol) if item.cols is None else [c - 1 for c in item.cols if c <= ncol]
        cells.update((r, c) for r in rows for c in cols)
    return frozenset(cells)


def one_line_attached(fit: dict | None) -> frozenset:
    """Kinds of attached rows that take the one-line setting (unit, source, note). The kinds named, and every kind for an item with no target given"""
    kinds: set[str] = set()
    for item in (fit or {}).get(FIT_ONE_LINE) or ():
        kinds.update(FIT_ATTACHED_KINDS if item.whole else item.attached)
    return frozenset(kinds)


def attached_row_kind(text: str) -> str:
    """Kind of a transparent row under a table or figure. A row that starts with a note mark is note, any other row is source"""
    return "note" if not source_label(text)[0] and any(text.startswith(m) for m in NOTE_ROW_MARKS) else "source"


def chunk_fit(fit: dict | None, start: int, count: int) -> dict | None:
    """Typesetting adjustment of a chunk table made by a physical split. Moves the row numbers of the one-line setting to the row numbers of the chunk.
    A chunk is the header row (row 1) followed by count rows of the original table from row start (from 0). Row numbers outside the chunk are left out"""
    items = (fit or {}).get(FIT_ONE_LINE)
    if not items:
        return fit
    moved = tuple(item if item.rows is None else OneLine(
        item.cols, frozenset(1 if r == 1 else r - start + 1 for r in item.rows if r == 1 or start < r <= start + count), item.attached) for item in items)
    return {**fit, FIT_ONE_LINE: moved}


def glyph_em(ch: str, space_em: float) -> float:
    """Width of one character (multiple of the font size, at a ratio of 100%). A space takes the width of the format (space_em), anything else the NanumBarunGothic glyph width"""
    if ch == " ":
        return space_em
    if ch in GLYPH_EM:
        return GLYPH_EM[ch]
    return HANGUL_EM if unicodedata.east_asian_width(ch) in ("W", "F", "A") else HALFWIDTH_EM


def text_width(text: str, size_hu: float, ratio: float = 100, spacing: float = 0, space_em: float = SPACE_EM) -> float:
    """Estimated width of the text laid out on one line (HWPUNIT). A glyph width is the font size x (font width x ratio + letter spacing).
    A space counts as the space_em width whatever the ratio (the fixed space of 한/글 and the space that docx matches with letter spacing)"""
    shown = "".join(seg for kind, seg in inline_segments(text) if kind != "footnote")
    return sum(size_hu * ((space_em if ch == " " else glyph_em(ch, space_em) * ratio / 100) + spacing / 100) for ch in shown)


def squeeze_spacing(text: str, size_hu: float, ratio: float, spacing: float, room: float) -> float:
    """Estimated change in letter spacing needed to fit the text on one line of width room (%p, 0 or below). 0 for text that already fits on one line.
    The one-line setting of 한/글 narrows the letter spacing to fit the text on one line, so this value estimates the degree of the squeeze.
    The overflow divided by the number of characters and the font size is the letter spacing to narrow per character"""
    count = len("".join(seg for kind, seg in inline_segments(text) if kind != "footnote"))
    over = text_width(text, size_hu, ratio, spacing) - room
    return -over * 100 / (count * size_hu) if count and over > 0 else 0.0


def squeeze_ratio(text: str, size_hu: float, ratio: float, spacing: float, room: float) -> float:
    """Estimated change in ratio needed to fit the text on one line of width room (%p, an integer of 0 or below). 0 for text that already fits on one line.
    Only the part of the total width in proportion to the ratio (font width x ratio) shrinks, so it is calculated from the share of the width left after taking out the spaces and the letter spacing.
    The ratio is written as an integer %, so it is rounded down"""
    total = text_width(text, size_hu, ratio, spacing)
    scaled = text_width(text.replace(" ", ""), size_hu, ratio, 0)   # width in proportion to the ratio (without spaces and letter spacing)
    if total <= room or scaled <= 0:
        return 0.0
    return min(0.0, math.floor(ratio * (room - (total - scaled)) / scaled) - ratio)


def squeezed(fit: dict | None, delta: float) -> dict | None:
    """Typesetting adjustment with the ratio change delta added. A format that writes the one-line setting as a ratio (docx) records it by the same route as the ratio of an adjustment"""
    return {**(fit or {}), "ratio": (fit or {}).get("ratio", 0) + delta} if delta else fit


def note_prefix_em(number: str, suffix: str, space_em: float) -> float:
    """Width of the footnote number, the character after it and one space (multiple of the font size). The hanging indent that aligns the second line of a footnote with a space after its number with the text after the space"""
    return sum(glyph_em(ch, space_em) for ch in number + suffix) + space_em


def one_line_warning(found: list[tuple[float, str]], title: str | None, item: str, limit: float) -> str:
    """WARN line for targets whose squeeze under the one-line setting is beyond the notice threshold. found is a list of (estimate, text), title is the table title (None for a paragraph), item is the letter spacing or the ratio"""
    value, sample = min(found)
    sample = "".join(seg for kind, seg in inline_segments(sample) if kind != "footnote")[:ONE_LINE_SAMPLE_CHARS]
    tail = ("The squeeze is large, so check the rendered PNG for overlapping or narrow glyphs and switch to the means of the level chosen for line tidying or a column width change when the squeeze looks unnatural "
            "(one-line setting in the Typesetting section of SKILL.md)")
    if title is None:
        return f"WARN: [one line] '{sample}' needs an estimated {item} of {value:.0f}% (below the notice threshold of {limit}%). {tail}"
    return (f"WARN: [one line] {len(found)} cell(s) of table '{title}' need a {item} below the notice threshold of {limit}% "
            f"(lowest estimated {item} {value:.0f}%, '{sample}'). {tail}")


def _parse_table(rows: list[str], elems: list[Element]) -> Element:
    aligns: list[str | None] = []
    cells: list[list[str]] = []
    for r in rows:
        if TABLE_SEP_RE.match(r):
            for seg in r.strip("|").split("|"):
                s = seg.strip()
                aligns.append("LEFT" if s.startswith(":") and not s.endswith(":")
                              else "RIGHT" if s.endswith(":") and not s.startswith(":")
                              else "CENTER" if s.startswith(":") else None)
            continue
        cells.append([c.strip().replace("<br>", "\n") for c in r.strip().strip("|").split("|")])
    caption, unit = None, None
    for k in range(len(elems) - 1, max(len(elems) - 3, -1), -1):  # absorb the caption and (unit) lines within two lines before a table, in any order
        if elems[k].kind == "unit" and unit is None:
            unit = elems.pop(k).text
        elif elems[k].kind == "table_caption" and caption is None:
            caption = elems.pop(k).text
        else:
            break
    return Element("table", caption or "", data={"rows": cells, "aligns": aligns, "unit": unit})


# ═══════════════════════════════════════════════════════════════════════
# 2. Manuscript lint: reports manuscript defects before typesetting (conversion continues)
# ═══════════════════════════════════════════════════════════════════════
SHORT_SECTION_ELEMS = 8  # below this many elements per section (##), a page break may leave only blank space


def lint(elems: list[Element], long_table: str | None = None) -> list[str]:
    """Manuscript lint. long_table is the --long-table value given to build (when set, the long table notice reports the applied handling instead of asking)"""
    issues = []
    prev_level = 0
    sec_sizes, cur = [], None
    for e in elems:
        issues += e.data.get("fit_issues", [])
        if e.kind == "heading" and e.level <= 2:
            if cur is not None:
                sec_sizes.append(cur)
            cur = 0
        elif cur is not None:
            cur += 1
    if cur is not None:
        sec_sizes.append(cur)
    if sec_sizes:
        short = sum(1 for n in sec_sizes if n < SHORT_SECTION_ELEMS)
        issues.append(f"[page break HITL] of {len(sec_sizes)} chapters and sections, {short} are short (fewer than {SHORT_SECTION_ELEMS} elements): "
                      f"keep the default chapter. If the user asks to change page breaks, use --page-break section|none")
    for idx, e in enumerate(elems):
        if e.kind == "heading":
            if e.level > prev_level + 1 and prev_level:
                issues.append(f"[heading skipped] '{e.text[:30]}' (#{prev_level} followed by #{e.level})")
            prev_level = e.level
        if e.kind in ("square", "circle", "dash", "dot", "note"):
            if any(kind != "code" and IMAGE_TEXT_RE.search(seg) for kind, seg in inline_segments(e.text)):
                issues.append(f"[figure notation] the line '{e.text[:40]}' was not read as a figure, so the notation prints as text. Write one `![caption](path)` alone on its line. "
                              "Set the size with a line such as `(조판 조정: 그림 크기 -10)` before the figure, and rename a file whose name has parentheses")
        if e.kind == "square":
            nxt = next((x.kind for x in elems[idx + 1:] if x.kind != "summary"), None)   # summary boxes and emphasis sentence boxes are not tier lines, so skip them and look at the next element
            if nxt not in ("circle", "dash", "dot", "note"):
                issues.append(f"[lone □] no ○ or - text under '{e.text[:30]}'")
        # A table whose method is set by a (장표: ) directive line (long_spec in proposal.py) is not asked again
        if e.kind == "table" and len(e.data["rows"]) > LONG_TABLE_ROWS and not e.data.get("long_spec"):
            if long_table:   # handling set by the kickoff answer is not asked again; the notice lists the table for the report
                issues.append(f"[long table HITL] table of {len(e.data['rows'])} rows: --long-table {long_table} applied. Report the applied handling to the user"
                              " (write a (장표: ) directive line for a table that needs another handling)")
            else:
                issues.append(f"[long table HITL] table of {len(e.data['rows'])} rows: ask the user to choose --long-table engine|split")
        if e.kind == "table" and e.data.get("pagesplit") and page_split_word(e.data["pagesplit"]) is None:
            issues.append(f"[page boundary value] cannot read '{e.data['pagesplit'][:30]}'. Write one of '셀 단위 나눔' (cell), '나눔' (line) and '나누지 않음' (none)")
        if e.kind == "table" and e.data.get("emphasis"):
            issues.append(emphasis_lint(e))
        if e.kind == "table" and not e.text:
            issues.append("[table caption missing] a caption of the form '<표> title' on the line before the table is recommended")
        for item in (e.data.get("fit", {}).get(FIT_ONE_LINE) or ()) if e.kind == "table" and not e.data.get("split_done") else ():
            nrow, ncol = len(e.data["rows"]), max(len(r) for r in e.data["rows"])
            if over := sorted(c for c in item.cols or () if c > ncol):
                issues.append(f"[adjustment value] one-line column number(s) {', '.join(map(str, over))} of table '{e.text[:30] or '-'}' exceed its {ncol} columns. "
                              f"Column numbers run from 1 to {ncol}")
            if over := sorted(r for r in item.rows or () if r > nrow):
                issues.append(f"[adjustment value] one-line row number(s) {', '.join(map(str, over))} of table '{e.text[:30] or '-'}' exceed its {nrow} rows. "
                              f"Row numbers run from 1 to {nrow}, header rows included")
    return [release_escapes(s) for s in issues + lint_source_position(elems)]


def lint_source_position(elems: list[Element]) -> list[str]:
    """Source lines not attached to a table or figure that have no paragraph before them under the same heading or band.
    The typesetter cannot move such a line into a footnote and prints it as a ※ note paragraph.
    Note, source, and unit lines right after a table or figure attach to the block's bottom rows, so they are skipped"""
    issues, has_para, after_block = [], False, False
    for e in elems:
        if after_block and e.kind in ("note", "source", "unit"):
            continue
        after_block = e.kind in ("table", "image")
        if e.kind in ("heading", "band"):   # the typesetter cuts the paragraph link at headings and bands
            has_para = False
        elif e.kind == "source" or (e.kind == "note" and SOURCE_RE.match(e.text)):
            if not has_para:
                issues.append(f"[source line position] '{e.text[:30]}' has no body paragraph before it under the same heading or band "
                              "and prints as a ※ note paragraph. Put it right after the paragraph it supports")
        elif e.kind in ("square", "circle", "dash", "dot", "note"):
            has_para = True
    return issues


# ═══════════════════════════════════════════════════════════════════════
# 3. Typesetter: places elements on the skeleton with python-hwpx
# ═══════════════════════════════════════════════════════════════════════
def _weighted_len(text: str) -> int:
    return sum(2 if ("\uac00" <= ch <= "\ud7a3" or "\u4e00" <= ch <= "\u9fff") else 1 for ch in text)


def _line_units(cell: str) -> int:
    """Weighted length of the longest line of a cell (units needed to fit everything on one line)."""
    return max((_weighted_len(ln.strip()) for ln in cell.split("\n")), default=0)


def _word_units(cell: str) -> int:
    """Weighted length of the longest word of a cell (minimum units so no word is broken)."""
    return max((_weighted_len(w) for ln in cell.split("\n") for w in ln.split()), default=0)


def one_line_col_widths(rows: list[list[str]]) -> list[int]:
    """Width at which the longest line of each column fits on one line (no-wrap width). A column narrower than this value wraps its cells"""
    ncol = max(len(r) for r in rows)
    cols = [[r[c] if c < len(r) else "" for r in rows] for c in range(ncol)]
    return [max(COL_MIN_W, max(map(_line_units, col)) * COL_UNIT_W + COL_PAD_W) for col in cols]


def calc_col_widths(rows: list[list[str]], max_w: int) -> list[int]:
    """Column width allocation. The sum is the table's actual width.
    If every column fits on one line, each column gets its one-line width (scaled up proportionally if the table is narrower than the floor).
    If not, the table width is set to the cap, and bisection finds the baseline at which the sum of 'column width = min(one-line width, baseline)' equals the cap.
    Why: short columns keep their one-line width and only long columns fold at the baseline. Word width is guaranteed for every column to prevent line breaks in the middle of words."""
    ncol = max(len(r) for r in rows)
    cols = [[r[c] if c < len(r) else "" for r in rows] for c in range(ncol)]
    one_line = one_line_col_widths(rows)
    floor = [max(COL_MIN_W, max(map(_word_units, col)) * COL_UNIT_W + COL_PAD_W) for col in cols]
    if sum(one_line) <= max_w:
        target = max(sum(one_line), int(max_w * TABLE_MIN_RATIO))
        widths = [w * target / sum(one_line) for w in one_line]
    elif sum(floor) >= max_w:
        target = max_w
        widths = [w * target / sum(floor) for w in floor]
    else:
        target = max_w
        lo, hi = 0.0, float(max(one_line))
        for _ in range(COL_SEARCH_STEPS):
            cap = (lo + hi) / 2
            if sum(max(f, min(o, cap)) for o, f in zip(one_line, floor)) < target:
                lo = cap
            else:
                hi = cap
        widths = [max(f, min(o, hi)) for o, f in zip(one_line, floor)]
    out = [int(w) for w in widths]
    out[out.index(max(out))] += target - sum(out)  # the widest column absorbs the rounding remainder
    return out


def header_rows(rows: list[list[str]]) -> int:
    """Number of header rows. If rows merging upward with '^' follow the first row, the header is multi-level."""
    n = 1
    while n < len(rows) and any(v.strip() == "^" for v in rows[n]) and not any(
            NUMERIC_CELL.match(v.replace(" ", "")) for v in rows[n] if v.strip() and v.strip() not in ("^", "<")):
        n += 1
    return n


def table_header_rows(e: "Element", rows: list[list[str]]) -> int:
    """Number of header rows of a table. 0 for a table with the '(머리글: 없음)' directive line (a form table where item names and entry cells sit in one row)"""
    return 0 if e.data.get("headless") else header_rows(rows)


def merge_spans(rows: list[list[str]], mode: str, hdr: int = 1) -> list[tuple[int, int, int]]:
    """Vertical merge spans (col, start_row, end_row). Based on body rows (header excluded).
    mode auto: merge consecutive equal values in leading label columns (before the first numeric column, at most MERGE_LABEL_COLS).
    Lower columns merge only inside the merge spans of upper columns to keep the hierarchy consistent. A cell value '^' is an instruction to merge with the cell above."""
    body = rows[hdr:]
    ncol = len(rows[0])
    spans: list[tuple[int, int, int]] = []
    for c in range(ncol):  # vertical merges of multi-level headers (based on row 0, written with negative offsets)
        k = 0
        while k + 1 < hdr and rows[k + 1][c].strip() == "^":
            k += 1
        if k:
            spans.append((c, -hdr, -hdr + k))
    if not body:
        return spans
    label_cols = []
    if mode == "auto":
        for c in range(min(ncol, MERGE_LABEL_COLS)):
            vals = [r[c].strip() for r in body if r[c].strip() and r[c].strip() not in ("^", "<")]
            if vals and all(NUMERIC_CELL.match(v.replace(" ", "")) for v in vals):
                break
            label_cols.append(c)
    parent_bounds = [(0, len(body) - 1)]
    for c in range(ncol):
        explicit = any(r[c].strip() == "^" for r in body)
        if c not in label_cols and not explicit:
            continue
        new_bounds = []
        for lo, hi in parent_bounds:
            start = lo
            for i in range(lo + 1, hi + 2):
                same = i <= hi and (body[i][c].strip() == "^" or
                                    (c in label_cols and body[i][c].strip() == body[start][c].strip()
                                     and body[start][c].strip() not in ("", "<")))   # '<' is the horizontal merge mark, so it is outside the merging of equal values
                if not same:
                    if i - 1 > start:
                        spans.append((c, start, i - 1))
                    new_bounds.append((start, i - 1))
                    start = i
        parent_bounds = new_bounds
    return _with_explicit_spans(spans, body)


def _with_explicit_spans(spans: list[tuple[int, int, int]], body: list[list[str]]) -> list[tuple[int, int, int]]:
    """Add the spans that '^' marks merge with the cell above, regardless of the merge spans of the parent column.
    Why: the parent column span limit is a rule for the automatic merging of equal values. Applying the same limit to marks the author wrote would typeset them as empty cells without notice"""
    joined = {(c, r) for c, r0, r1 in spans if r0 >= 0 for r in range(r0 + 1, r1 + 1)}   # (column, row merged with the row above)
    joined |= {(c, r) for r in range(1, len(body)) for c, v in enumerate(body[r]) if v.strip() == "^"}
    out = [s for s in spans if s[1] < 0]   # header spans stay as they are
    for c in sorted({c for c, _ in joined}):
        r = 1
        while r < len(body):
            if (c, r) in joined:
                end = r
                while (c, end + 1) in joined:
                    end += 1
                out.append((c, r - 1, end))
                r = end + 1
            else:
                r += 1
    return out


def hmerge_spans(rows: list[list[str]]) -> list[tuple[int, int, int]]:
    """Horizontal merge spans (row, start_col, end_col). A cell value '<' is an instruction to merge with the left cell. Header rows included."""
    spans = []
    for ri, r in enumerate(rows):
        c = 0
        while c < len(r):
            if r[c].strip() == "<":
                c += 1
                continue
            end = c
            while end + 1 < len(r) and r[end + 1].strip() == "<":
                end += 1
            if end > c:
                spans.append((ri, c, end))
            c = end + 1
    return spans


def col_aligns(rows: list[list[str]], explicit: list[str | None]) -> list[str]:
    """Alignment is decided per column. Explicit marker > columns with bullets LEFT > CENTER.
    Why: column alignment follows the role the column plays in the table. Neither the number shape of cell text (year 2005, amount 2,005) nor its length tells roles apart.
    The manuscript author, who sees the whole table, sets RIGHT for quantity columns and LEFT for descriptive text columns with markers"""
    ncol = max(len(r) for r in rows)
    out = []
    for c in range(ncol):
        body = [r[c] for r in rows[1:] if c < len(r) and r[c].strip()]
        if c < len(explicit) and explicit[c]:
            out.append(explicit[c])
        elif any(v.lstrip().startswith(BULLET_PREFIXES) for v in body):
            out.append("LEFT")
        else:
            out.append("CENTER")
    return out


# ── Format-agnostic typesetting judgments (shared by the hwpx and docx writers) ─────────────────────
# Emphasis is recognized only when both inner ends are non-space characters and no asterisk follows on the outside
# Why: tells literal asterisks such as a significance legend ('*p<0.05, **p<0.01') apart from emphasis marks
EMPHASIS_RE = r"(?<!\*){mark}[^*\s](?:[^*]*[^*\s])?{mark}(?!\*)"
INLINE_RE = re.compile("(" + "|".join(EMPHASIS_RE.format(mark=m) for m in (r"\*{3}", r"\*\*", r"\*"))
                       + r"|`[^`]+`|<sup>.*?</sup>|<sub>.*?</sub>|\^[^^\s]+\^|\[\^[^\]]+\])")
# Backslash escapes. An ASCII punctuation character after a backslash is written as it is, without its notation role (the same characters as CommonMark). Backtick spans are left alone
# How: when the manuscript is read, escaped characters are swapped for Unicode noncharacters (32 from U+FDD0). They are restored after the document is saved
# Why: no path of manuscript parsing or typesetting reads an escaped character as notation. Noncharacters are code values that documents do not use
ESCAPABLE = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"
ESCAPE_RE = re.compile(r"(`[^`\n]+`)|\\([" + re.escape(ESCAPABLE) + "])")
ESCAPE_HOLD = {ch: chr(0xFDD0 + i) for i, ch in enumerate(ESCAPABLE)}
ESCAPE_RELEASE = {ord(hold): ch for ch, hold in ESCAPE_HOLD.items()}
XML_ENTITIES = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;"}
ESCAPE_RELEASE_XML = {code: XML_ENTITIES.get(ch, ch) for code, ch in ESCAPE_RELEASE.items()}
ESCAPE_HOLD_BYTES = b"\xef\xb7"            # first two UTF-8 bytes of the placeholder characters (used to find the entries to rewrite in a saved file)
ESCAPE_XML_SUFFIXES = (".xml", ".hpf")     # archive entries that hold text


def hold_escapes(text: str) -> str:
    """Swaps escaped characters for placeholder characters. Backtick spans are left alone"""
    return ESCAPE_RE.sub(lambda m: m.group(1) or ESCAPE_HOLD[m.group(2)], text)


def release_escapes(text: str) -> str:
    """Restores placeholder characters to the escaped characters"""
    return text.translate(ESCAPE_RELEASE)


def release_escapes_in_file(path: str) -> None:
    """Restores the placeholder characters left in the XML entries of a saved document (zip). Entry order and compression are kept.
    Why after saving: text reaches the document through many paths (paragraphs, cells, captions, TOC, bookmark names and so on), so the saved file is handled once"""
    with zipfile.ZipFile(path) as z:
        items = [(info, z.read(info)) for info in z.infolist()]
    held = [i for i, (info, data) in enumerate(items)
            if info.filename.endswith(ESCAPE_XML_SUFFIXES) and ESCAPE_HOLD_BYTES in data]
    if not held:
        return
    for i in held:
        info, data = items[i]
        items[i] = (info, data.decode("utf-8").translate(ESCAPE_RELEASE_XML).encode("utf-8"))
    with zipfile.ZipFile(path, "w") as z:
        for info, data in items:
            z.writestr(info, data)


def inline_segments(text: str) -> list[tuple[str, str]]:
    """Split inline notation into a list of (kind, text). Kinds are text, bold, italic, code, sup, sub, footnote (footnote key)"""
    out = []
    for i, seg in enumerate(INLINE_RE.split(text)):
        if not seg:
            continue
        if i % 2 == 0:   # even items of the split are text outside the marks. They stay literal even when they start with a mark character
            out.append(("text", seg))
        elif seg.startswith("***"):   # bold italic marks are written as bold
            out.append(("bold", seg[3:-3]))
        elif seg.startswith("**"):
            out.append(("bold", seg[2:-2]))
        elif seg.startswith("*"):
            out.append(("italic", seg[1:-1]))
        elif seg.startswith("`"):
            out.append(("code", seg[1:-1]))
        elif seg.startswith("<sup>") or seg.startswith("^"):
            out.append(("sup", seg[5:-6] if seg.startswith("<") else seg[1:-1]))
        elif seg.startswith("<sub>"):
            out.append(("sub", seg[5:-6]))
        else:   # [^key]
            out.append(("footnote", seg[2:-1]))
    return [(kind, release_escapes(seg)) for kind, seg in out]


def edge_sides(c0: int, c1: int, ncol: int) -> list[str]:
    """Sides to draw among the four cell rule sides. The outer left and right table rules stay empty (EDGE_OPEN_SIDES)"""
    sides = ["top", "bottom", "left", "right"]
    if EDGE_OPEN_SIDES and c0 == 0:
        sides.remove("left")
    if EDGE_OPEN_SIDES and c1 == ncol - 1:
        sides.remove("right")
    return sides


def cell_line_count(val: str, width: int, char_scale: float = 1.0, margin: tuple = CELL_MARGIN) -> int:
    """Number of folded lines estimated from the cell text width and cell width"""
    inner = max(width - margin[0] - margin[1], 1)
    return max(1, val.count("\n") + 1,
               sum(math.ceil(_weighted_len(ln) * CELL_UNIT_W * char_scale / inner) for ln in val.split("\n")))


def lines_to_height(lines: int, pad_scale: float = 1.0) -> int:
    """Minimum row height for a line count. Adds the top and bottom padding (the one-line row height minus the line height) to the sum of line heights"""
    return round(ROW_LINE_H * lines + (ROW_BASE_H - ROW_LINE_H) * pad_scale)


def row_heights(rows: list[list[str]], widths: list[int], hdr: int, vspans: list, hspans: list,
                char_scale: float = 1.0, margin: tuple = CELL_MARGIN, pad_scale: float = 1.0, one_line: frozenset = frozenset()) -> list[int]:
    """Minimum height per row reflecting merges. Estimates folded lines from cell text width and column width (한/글 and Word expand to fit content).
    Row indexes count manuscript rows including the header.
    Why: counting the label of an automatic vertical merge span for every row makes every merged row as tall as the label's line count.
    Vertical merge labels are left out of row height calculation, and only if the sum of the span's row heights is smaller than the label height is the shortfall spread evenly over the span's rows.
    one_line holds the cells with the one-line setting (row, column, from 0). Those cells do not wrap, so their lines are counted by line breaks"""

    def count(ri: int, ci: int) -> int:
        if (ri, ci) in one_line:
            return rows[ri][ci].count("\n") + 1
        return cell_line_count(rows[ri][ci], span_w.get((ri, ci), widths[ci]), char_scale, margin)

    anchors_v = {(hdr + r0, c): hdr + r1 for c, r0, r1 in vspans}
    covered = {(r, c) for (a, c), b in anchors_v.items() for r in range(a + 1, b + 1)}
    span_w = {}
    for ri, c0, c1 in hspans:
        span_w[(ri, c0)] = sum(widths[c0:c1 + 1])
        covered |= {(r, c) for r in range(ri, anchors_v.get((ri, c0), ri) + 1) for c in range(c0 + 1, c1 + 1)}   # a rectangular merge also leaves out the cells of the rows below
    heights = []
    for ri, row in enumerate(rows):
        lines = [count(ri, ci) for ci, v in enumerate(row)
                 if (ri, ci) not in covered and (ri, ci) not in anchors_v]
        heights.append(lines_to_height(max(lines, default=1), pad_scale))
    for (a, c), b in anchors_v.items():
        need = lines_to_height(count(a, c), pad_scale)
        short = need - sum(heights[a:b + 1])
        if short > 0:
            n = b - a + 1
            for k in range(n):
                heights[a + k] += short // n + (1 if k < short % n else 0)
    return heights


def cell_lines(val: str, role_fn) -> tuple[str, list[str | None]]:
    """Bullet role per line of a cell value and the value with bullet symbols removed. Cells with the '^' or '<' merge instruction are empty"""
    lines_txt = val.split("\n")
    roles = [role_fn(ln) for ln in lines_txt]
    if any(roles):
        val = "\n".join(re.sub(r"^\s*[◦○ㅇ·•ㆍ-]\s*", "", ln) if br else ln for ln, br in zip(lines_txt, roles))
    return ("" if val.strip() in ("^", "<") else val), roles


def cell_align(col_align: str, text: str) -> str:
    """Horizontal alignment of one body cell. A cell that holds only - because it has no value is centered regardless of the column alignment.
    Why: the empty-value mark sits in the middle of the cell, which sets it apart from a bullet in a left column and a minus sign in a right column"""
    return "CENTER" if text.strip() in NULL_CELL_MARKS else col_align


def cell_role(align: str, is_head: bool) -> tuple[str, str | None]:
    """Role and alignment override of a cell paragraph. Left columns (bullet columns, left-marker columns) use the left style, right-marker columns (quantity columns) right alignment, headers center"""
    role = "table_cell_left" if align == "LEFT" and not is_head else "table_cell"
    return role, ("RIGHT" if not is_head and align == "RIGHT" else None)


def table_spans(rows: list[list[str]], hdr: int, merge_mode: str) -> tuple[list, list]:
    """Vertical merges (col, r0, r1) and horizontal merges (row, c0, c1). Horizontal merges that overlap vertical merges are skipped with a notice"""
    if merge_mode == "none":
        return [], []
    vspans = merge_spans(rows, merge_mode, hdr)
    vcells = {(r, c) for c, r0, r1 in vspans for r in range(r0, r1 + 1)}
    hall = hmerge_spans(rows)
    hset = set(hall)
    rect_rows = {}   # (row, start column) of a rectangular merge -> whether it is the anchor row. The case where every row of a vertical merge span is merged horizontally over the same column range
    for c, r0, r1 in vspans:
        top = next((s for s in hall if s[0] == hdr + r0 and s[1] == c), None)
        if top and all((hdr + r, c, top[2]) in hset for r in range(r0, r1 + 1)):
            rect_rows.update({(hdr + r, c): r == r0 for r in range(r0, r1 + 1)})
    hspans = []
    for ri, c0, c1 in hall:
        if (ri, c0) in rect_rows:
            if rect_rows[(ri, c0)]:   # only the horizontal merge of the anchor row is kept. merge_regions joins it with the vertical merge into a rectangular region
                hspans.append((ri, c0, c1))
            continue
        if any((ri - hdr, c) in vcells for c in range(c0, c1 + 1)):
            print(f"WARN: table row {ri} columns {c0}-{c1} horizontal merge overlaps a vertical merge, skipped")
            continue
        hspans.append((ri, c0, c1))
    return vspans, hspans


def merge_regions(vspans: list, hspans: list, hdr: int) -> list[tuple[int, int, int, int]]:
    """Merge regions (r0, c0, r1, c1). Rows count manuscript rows including the header.
    A horizontal merge that starts at the anchor cell of a vertical merge is joined with it into one rectangular region"""
    h_end = {(ri, c0): c1 for ri, c0, c1 in hspans}
    regions = [(hdr + r0, c, hdr + r1, h_end.pop((hdr + r0, c), c)) for c, r0, r1 in vspans]
    return regions + [(ri, c0, ri, c1) for (ri, c0), c1 in h_end.items()]


def kept_columns(regions: list[tuple[int, int, int, int]], nrow: int, ncol: int) -> list[int]:
    """Manuscript column numbers of the columns where a cell still starts after merging. Columns merged into the left cell in every row are left out"""
    covered = {(rr, cc) for r0, c0, r1, c1 in regions for rr in range(r0, r1 + 1) for cc in range(c0 + 1, c1 + 1)}
    return [ci for ci in range(ncol) if not all((rr, ci) in covered for rr in range(nrow))]


def folded_widths(widths: list, kept: list[int]) -> list:
    """Width list with the widths of the columns missing from kept added to the remaining column on their left"""
    bounds = kept[1:] + [len(widths)]
    return [sum(widths[a:b]) for a, b in zip(kept, bounds)]


def parse_header_spec(spec: str) -> tuple[str, str]:
    """Header text and alignment (build --header "text;align=LEFT|CENTER|RIGHT", RIGHT by default).
    Why the alignment check: HWPX takes an undocumented value as another alignment
    and DOCX stops with a traceback, so both formats stop with the same error"""
    parts = spec.split(";")
    align = next((kv.split("=", 1)[1].strip().upper() for kv in parts[1:] if kv.strip().lower().startswith("align=")), "RIGHT")
    if align not in HEADER_ALIGNS:
        sys.exit(f"ERROR: align in --header does not accept '{align}'. Allowed values: {'|'.join(HEADER_ALIGNS)}")
    return parts[0].strip(), align


def page_split_word(spec: str | None) -> str | None:
    """Reads the value of a page boundary directive line as a division (PAGE_SPLIT_*). None when the line is absent or the value cannot be read"""
    return PAGE_SPLIT_WORDS.get(re.sub(r"\s+", "", spec or "").lower())


def table_page_split(e: Element, long: bool, cell_break: bool) -> str | None:
    """How the table is divided at a page boundary. Returns PAGE_SPLIT_CELL, PAGE_SPLIT_LINE or None (the whole table stays on one page).
    The order is the page boundary directive line of the table, the split by cell of --cell-break, then the existing division of a long table (long).
    A value set per table is a more specific instruction than a document-wide option"""
    word = page_split_word(e.data.get("pagesplit"))
    if word:
        return None if word == PAGE_SPLIT_NONE else word
    if cell_break:
        return PAGE_SPLIT_CELL
    return LONG_TABLE_PAGE_SPLIT if long else None


def mark_diagram(e: Element):
    """Strip the title cell marks of a table with the box diagram directive line '(도식: 상자)' and record the cell positions.
    Why: a diagram-like table has a title cell per box, so typesetting only the first row as the header would give the titles of the other boxes the same shape as content cells"""
    e.data["diagram_titles"] = strip_title_marks(e)


def strip_title_marks(e: Element) -> set[tuple[int, int]]:
    """Strip the title mark ('# ') at the start of cells and return the positions (row, column) of those cells. Cells that hold only the mark are included"""
    marked = set()
    for ri, row in enumerate(e.data["rows"]):
        for ci, val in enumerate(row):
            text = val.strip()
            if text == DIAGRAM_TITLE_MARK.strip() or text.startswith(DIAGRAM_TITLE_MARK):
                row[ci] = text[len(DIAGRAM_TITLE_MARK):].strip()
                marked.add((ri, ci))
    return marked


def mark_headless(e: Element):
    """A table with the '(머리글: 없음)' directive line: the first row is not typeset as the header, and only cells starting with '# ' take the header shape.
    Why: a form table places item name cells and entry cells side by side in one row, so typesetting the whole first row as the header would fill the entry cells too"""
    e.data["headless"] = True
    e.data["label_cells"] = strip_title_marks(e)


def diagram_cell_kind(e: Element, ri: int, ci: int, raw: str, hdr: int) -> str | None:
    """Cell kind in a box diagram table. gap is an empty cell or a flow mark cell, title is a box title cell, box is a box content cell. None when the table is not a box diagram table"""
    titles = e.data.get("diagram_titles")
    if titles is None:
        return None
    text = raw.strip()
    if not text or all(ch in DIAGRAM_FLOW_SYMBOLS for ch in text):
        return "gap"
    return "title" if ri < hdr or (ri, ci) in titles else "box"


def parse_emphasis(spec: str | None) -> tuple[str, int] | None:
    """Read the value of the emphasis directive line as (axis, number). The axis is col or row. An unreadable value gives None"""
    m = EMPHASIS_VALUE_RE.match((spec or "").strip())
    return (EMPHASIS_AXES[m.group(1)], int(m.group(2))) if m else None


def emphasis_cells(e: Element, nrow: int, ncol: int, hdr: int) -> set[tuple[int, int]]:
    """Set of (row, column) emphasis cells. Rows are indexes into rows (header included), columns start at 0. A number out of range gives an empty set.
    For a physically split table, emphasis_offset (the body rows of the earlier chunks) moves the row number to the index inside the chunk"""
    target = parse_emphasis(e.data.get("emphasis"))
    if not target:
        return set()
    axis, n = target
    if axis == "col":
        return {(ri, n - 1) for ri in range(hdr, nrow)} if 1 <= n <= ncol else set()
    ri = hdr + n - 1 - e.data.get("emphasis_offset", 0)
    return {(ri, ci) for ci in range(ncol)} if hdr <= ri < nrow else set()


def emphasis_lint(e: Element) -> str:
    """Lint line for the emphasis directive line. An unreadable value or a number out of range is a value error; otherwise a reminder to check the target"""
    rows, spec = e.data["rows"], e.data["emphasis"]
    ncol, body = max(len(r) for r in rows), len(rows) - header_rows(rows)
    target = parse_emphasis(spec)
    if not target or not 1 <= target[1] <= {"col": ncol, "row": body}[target[0]]:
        return "[Emphasis value] cannot apply '{spec}'. Write one of '열 N' (column) or '행 N' (row). N starts at 1, columns up to {ncol}, body rows without the header rows up to {body}".format(spec=spec[:30], ncol=ncol, body=body)
    return "[Emphasis cells] emphasis applied to {spec} of table '{title}'. Use emphasis cells only in work where the user chose them in the kickoff questions, on the one column or row that holds the conclusion in a diagram-like table set as a hero element".format(spec=spec, title=e.text[:30])


def split_table(e: Element, rows: list[list[str]], widths: list[int]) -> list[Element]:
    """Physical split of a long table. Reattach the header row to each chunk and append (sequence) to the caption.
    widths are the column widths sized from the whole table before the split. Every chunk shares them,
    because sizing each chunk on its own would misalign the column borders between chunks"""
    step = LONG_TABLE_ROWS - 1
    return [Element("table", f"{e.text} ({k})" if e.text else "",
                    data={**e.data, "rows": [rows[0]] + rows[i:i + step], "split_done": True, "split_widths": widths,
                          "emphasis_offset": (k - 1) * step, "fit": chunk_fit(e.data.get("fit"), i, step)})
            for k, i in enumerate(range(1, len(rows), step), 1)]


def parse_toc_kinds(spec: str, allowed: tuple[str, ...], option: str) -> tuple[str, ...]:
    """Validates a comma-separated list of item kinds and returns it. option is the option name used in the error message"""
    kinds = tuple(k.strip() for k in spec.split(",") if k.strip())
    unknown = [k for k in kinds if k not in allowed]
    if unknown or not kinds:
        sys.exit(f"ERROR: {option} does not accept {unknown}. Allowed items: {', '.join(allowed)}")
    return kinds


def parse_toc_scope(spec: str | None) -> tuple[str, ...]:
    """Value of build --toc-scope. The default scope when omitted"""
    return parse_toc_kinds(spec, toc_refs.KINDS, "--toc-scope") if spec else TOC_SCOPE_DEFAULT


def toc_bookmark_name(text: str) -> str:
    """HWPX bookmark name. Removes only the separator characters of the page reference path from the TOC entry text"""
    return "".join(ch for ch in release_escapes(text) if ch not in BOOKMARK_DROP_CHARS).strip()


def docx_bookmark_name(n: int, text: str) -> str:
    """Word bookmark name (starts with a letter; letters, digits and underscores; length limit). The sequence number keeps names unique"""
    slug = re.sub(r"[^0-9A-Za-z가-힣]+", "_", text).strip("_")
    return DOCX_BOOKMARK_NAME.format(n=n, slug=slug)[:DOCX_BOOKMARK_MAX].rstrip("_")


class BookmarkNames:
    """Issues HWPX bookmark names. 한/글 does not register two bookmarks with the same name, so a repeated text gets a sequence number starting at (2)"""

    def __init__(self):
        self.used: set[str] = set()

    def issue(self, text: str) -> str:
        base = toc_bookmark_name(text)
        name, n = base, 1
        while name in self.used:
            n += 1
            name = f"{base}({n})"
        self.used.add(name)
        return name


class TocMarks:
    """Registers the items listed in the TOC. The hwpx and docx writers both inherit this and implement only the bookmark recording (add_bookmark)
    toc_items: list of (kind, TOC text, bookmark name) in document order. A TOC without page numbers has None as the bookmark name
    toc_pages: renderer page numbers (build --toc-pages rhwp|soffice). Page numbers in the order of toc_items; None with the bookmark method"""
    toc_pages: list[int] | None = None

    def toc_mark(self, kind: str, text: str, host):
        """Registers an item that is in the TOC scope and attaches the bookmark that the page reference targets to the host paragraph
        Why the page-number condition: bookmarks serve only as page reference targets, so a TOC without page numbers gets none
        Renderer page numbers are written as plain text, so no bookmark is attached"""
        if not self.toc or kind not in self.toc_scope:
            return
        name = self.add_bookmark(host, text) if self.page_number and self.toc_pages is None else None
        self.toc_items.append((kind, text, name))

    def check_toc_styles(self):
        """Forms without TOC styles skip the TOC. Decided before recording the body so that no unused bookmarks are attached"""
        if self.toc and not (self.p.get("toc_chapter") and self.p.get("toc_section")):
            print("WARN: no TOC styles (toc_chapter, toc_section) in the profile, --toc skipped")
            self.toc = False

    def mark_caption(self, kind: str, label: dict, host):
        """Registers a numbered caption in the list of tables or list of figures (label is the caption_label return value). Unnumbered captions are not listed"""
        if label["num"] is not None:
            self.toc_mark("table" if kind == "TABLE" else "figure", label["text"], host)


def letter_items(letter: dict, page_break: bool) -> list[dict]:
    """Paragraph order of the one-page submission letter: title, addressee, submission sentence, date, organization, representative, people table. letter is the content of the letter file (proposal.load_letter)
    Without title the label title is used; an empty string leaves the title line out"""
    def text(value: str, pt: int, bold: bool, align: str = "CENTER") -> dict:
        return {"kind": "letter", "text": value, "pt": pt, "bold": bold, "align": align}
    gap = [{"kind": "blank"}] * LETTER_GAP_LINES
    items = [{"kind": "blank", "page_break": page_break}] + [{"kind": "blank"}] * (LETTER_TOP_LINES - 1)
    title = letter.get("title", label("letter.title"))
    if title:
        items += [text(title, LETTER_TITLE_PT, True)] + gap
    items += [text(letter["to"], LETTER_TO_PT, True, "LEFT")] + gap
    items += [text(line, LETTER_BODY_PT, False) for line in letter["body"]] + gap
    if letter.get("date"):
        items.append(text(letter["date"], LETTER_DATE_PT, False))
    signer = [text(letter[key], pt, bold) for key, pt, bold in (("org", LETTER_ORG_PT, True), ("rep", LETTER_REP_PT, False)) if letter.get(key)]
    if signer:
        items += [{"kind": "blank"}] + signer
    if letter.get("people"):
        rows = [[person.get("role", ""), person["name"], person.get("rank", "")] for person in letter["people"]]
        items += gap + [{"kind": "people", "rows": rows, "pt": LETTER_PEOPLE_PT}]
    return items + [{"kind": "blank"}]


def front_matter_items(cover: dict | None, toc: bool, toc_items: list[tuple[str, str, str | None]],
                       toc_pages: list[int] | None = None, letter: dict | None = None, binding: bool = False) -> list[dict]:
    """Paragraph order of the cover, submission letter and TOC (including the list of tables and list of figures). The writer only records this list in order
    kind: blank(page_break), cover(text, pt, bold), letter(text, pt, bold, align), people(rows, pt), toc_title(text, page_break),
    toc_entry(item, text, name, page), list_entry(text, name, page), odd_start(key, after_single)
    item is the kind of the listed item; name is the bookmark name that the page reference targets (None for a TOC without page numbers)
    page is the renderer page number to write as plain text; None with the bookmark method
    odd_start is the marker of binding page alignment: the next unit (key: letter, toc, body) starts on an odd page. after_single tells whether the previous unit is one page"""
    items: list[dict] = []

    def unit_start(key: str, after_single: bool):
        if binding and items:   # the first unit of the document starts on page 1, so it takes no marker
            items.append({"kind": "odd_start", "key": key, "after_single": after_single})
    if cover:
        items += [{"kind": "blank"}] * COVER_TOP_LINES
        items.append({"kind": "cover", "text": cover.get("title", ""), "pt": COVER_TITLE_PT, "bold": True})
        if cover.get("subtitle"):
            items += [{"kind": "blank"}, {"kind": "cover", "text": cover["subtitle"], "pt": COVER_SUB_PT, "bold": False}]
        items += [{"kind": "blank"}] * 2
        if cover.get("date"):
            items.append({"kind": "cover", "text": cover["date"], "pt": COVER_DATE_PT, "bold": False})
        items += [{"kind": "blank"}] * COVER_GAP_LINES
        if cover.get("org"):
            items.append({"kind": "cover", "text": cover["org"], "pt": COVER_ORG_PT, "bold": True})
    if letter:
        unit_start("letter", True)
        items += letter_items(letter, page_break=bool(cover))
    if toc:
        unit_start("toc", True)
        # Lists without entries are left out. A scope of tables and figures only would leave a page with the TOC title alone,
        # so the first list takes the first page. With no entries at all, the TOC title stays alone to keep the front matter section
        rows = [(kind, text, name, page) for (kind, text, name), page in zip(toc_items, toc_pages or [None] * len(toc_items))]
        lists = [("toc.title", [{"kind": "toc_entry", "item": kind, "text": text, "name": name, "page": page}
                                for kind, text, name, page in rows if kind not in TOC_LIST_KINDS])]
        lists += [(title_key, [{"kind": "list_entry", "text": text, "name": name, "page": page}
                               for kind, text, name, page in rows if kind == list_kind])
                  for list_kind, title_key in TOC_LIST_KINDS.items()]
        for n, (title_key, entries) in enumerate([x for x in lists if x[1]] or lists[:1]):
            items.append({"kind": "toc_title", "text": label(title_key), "page_break": n > 0 or bool(cover or letter)})
            items += entries
    unit_start("body", not toc)
    return items


def binding_blanks(pages: dict[str, int]) -> frozenset:
    """Names of the units that take a blank page before them in binding page alignment. pages holds the first page index of each unit in the document before the blank pages (from 0 over the whole document)
    Why cumulative: a blank page placed earlier shifts every later unit by one page, so the units are decided from the front in order"""
    blanks, shift = set(), 0
    for key, page in sorted(pages.items(), key=lambda kv: kv[1]):
        if (page + shift) % 2:   # an odd index is an even page
            blanks.add(key)
            shift += 1
    return frozenset(blanks)


def prepare_image(e: Element) -> tuple[bytes, str, float, float] | None:
    """(bytes, format, width mm, height mm) of a figure element. If the file is missing, report it and return None. webp, which 한/글 does not support, is converted to jpg"""
    path = e.data["path"]
    if path.startswith(("http://", "https://")):
        import urllib.request
        req = urllib.request.Request(path, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=IMG_URL_TIMEOUT) as resp:
            data = resp.read()
            ctype = resp.headers.get("Content-Type", "")
        fmt = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/bmp": "bmp",
               "image/webp": "webp"}.get(ctype.split(";")[0].strip(), os.path.splitext(path)[1].lstrip(".").lower() or "png")
    else:
        if not os.path.isabs(path):
            path = os.path.join(e.data["base"], path)
        if not os.path.exists(path):
            print(f"WARN: image not found {path}")
            return None
        data = pathlib.Path(path).read_bytes()
        fmt = os.path.splitext(path)[1].lstrip(".").lower() or "png"
    if fmt == "jpeg":
        fmt = "jpg"
    w_mm, h_mm = image_mm(data)
    if fmt == "webp":
        from PIL import Image
        import io
        buf = io.BytesIO()
        Image.open(io.BytesIO(data)).convert("RGB").save(buf, "JPEG", quality=90)
        data, fmt = buf.getvalue(), "jpg"
    return data, fmt, w_mm, h_mm


def image_mm(data: bytes) -> tuple[float, float]:
    """Apply the figure size norms (width cap for landscape, width cap near square, height cap for portrait)"""
    try:
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(data))
        px_w, px_h = im.size
        dpi = im.info.get("dpi", (IMG_DEFAULT_DPI, IMG_DEFAULT_DPI))[0] or IMG_DEFAULT_DPI
    except Exception:
        px_w, px_h, dpi = 800, 600, IMG_DEFAULT_DPI
    w_mm, h_mm = px_w / dpi * 25.4, px_h / dpi * 25.4
    ratio = w_mm / h_mm
    if ratio >= 1.4:
        scale = IMG_LANDSCAPE_W_MM / w_mm
    elif ratio > 0.8:
        scale = IMG_SQUARE_W_MM / w_mm
    else:
        scale = IMG_PORTRAIT_H_MM / h_mm
    return round(w_mm * scale, 1), round(h_mm * scale, 1)


def fit_figure(w_hu: int, h_hu: int, body_w: int) -> tuple[int, int, int]:
    """Figure size and the width of the transparent table that holds it (HWPUNIT). Returns (figure width, figure height, table width)
    The line that holds the figure is as wide as the cell minus the left and right cell margins, so table width = figure width + those margins.
    Without the margins the right side of the figure is cut by that amount, and a wider table drifts from the figure during manual editing.
    A table wider than the body width leaves the page, so the figure is scaled down in proportion"""
    pad = CELL_MARGIN[0] + CELL_MARGIN[1]
    max_w = body_w - pad
    if w_hu > max_w:
        w_hu, h_hu = max_w, round(h_hu * max_w / w_hu)
    return w_hu, h_hu, w_hu + pad


def figure_size(e: Element, w_mm: float, h_mm: float, body_w: int) -> tuple[int, int, int]:
    """Typeset size of one figure element. Scales the base size (mm) by the figure size change of the adjustment and limits it to the body width. Returns the same as fit_figure.
    A figure with an adjusted size is a target of the render review, so its final size is reported in an INFO line"""
    fit = e.data.get("fit")
    scale = fit_value("figure", 100, fit) / 100
    w_hu, h_hu, table_w = fit_figure(round(w_mm * scale * 7200 / 25.4), round(h_mm * scale * 7200 / 25.4), body_w)
    if change := (fit or {}).get("figure"):
        final_w, final_h = w_hu * 25.4 / 7200, h_hu * 25.4 / 7200
        pct, requested = final_w / w_mm * 100, 100 + change
        note = f", limited from the {requested:g}% written" if abs(pct - requested) >= 1 else ""
        title = release_escapes(e.text or os.path.basename(e.data["path"]))
        print(f"INFO: [figure size] figure '{title}' is {final_w:.1f}mm wide and {final_h:.1f}mm high ({pct:.0f}% of the base size{note}). "
              "Check in the rendered PNGs that the figure looks natural")
    return w_hu, h_hu, table_w


def table_pos_role(profile: dict, has_caption: bool) -> str:
    """Role of the paragraph that holds a table. The table position style keeps a small top margin because it assumes a caption above the table.
    A table without a caption touches the paragraph above, so it uses the figure position style, which has a top margin
    (the table position style when the profile has no figure position style)"""
    return "table_pos" if has_caption or not profile.get("fig_pos") else "fig_pos"


def crossref_begin(field_id: str, command: str, ref_path: str, ref_type: str, content_type: str):
    """Begin control of a cross-reference field (hp:ctrl). Recorded in the structure 한/글 saves
    Parameter names and values are exactly as in files saved by 한/글 (including the "Fiexde" spelling). The trailing numbers of Command are stored values that denote the referenced content"""
    import lxml.etree as ET
    ctrl = ET.Element(f"{HP}ctrl")
    begin = ET.SubElement(ctrl, f"{HP}fieldBegin", id=field_id, type="CROSSREF",
                          name="", editable="0", dirty="0", zorder="-1", fieldid=CROSSREF_FIELD_ID)
    params = (("booleanParam", "Fiexde", "1"), ("integerParam", "Prop", "0"),
              ("stringParam", "Command", command), ("stringParam", "RefPath", ref_path),
              ("stringParam", "RefType", ref_type), ("stringParam", "RefContentType", content_type),
              ("booleanParam", "RefHyperLink", "false"), ("stringParam", "RefOpenType", "HWPHYPERLINK_JUMP_CURRENTTAB"))
    holder = ET.SubElement(begin, f"{HP}parameters", cnt=str(len(params)), name="")
    for tag, name, value in params:
        ET.SubElement(holder, f"{HP}{tag}", name=name).text = value
    return ctrl


def toc_page_ref(run, name: str, value: str):
    """Records a bookmark page-number cross-reference in the run (field begin, stored value text, field end, in this order)
    한/글 recalculates the stored value to the page of the bookmark when it loads the document"""
    import lxml.etree as ET
    field_id = new_object_id()
    run.append(crossref_begin(field_id, f"?{name};6;0;0;0;", f"?{name};", "TARGET_BOOKMARK", "OBJECT_TYPE_PAGE"))
    ET.SubElement(run, f"{HP}t").text = value
    ET.SubElement(ET.SubElement(run, f"{HP}ctrl"), f"{HP}fieldEnd", beginIDRef=field_id, fieldid=CROSSREF_FIELD_ID)


def new_object_id() -> str:
    """Instance id for objects and fields (a 31-bit random number, the range python-hwpx uses for tables and footnotes)"""
    return str(uuid.uuid4().int & 0x7FFFFFFF)


class NoteAction(Enum):
    """How one footnote citation is typeset"""
    NEW = "new"       # a new footnote
    REF = "ref"       # a cross-reference to the number of an earlier footnote
    OMIT = "omit"     # no footnote and no number


class NoteState(Enum):
    """What typesetting did with one footnote citation"""
    EMITTED = "emitted"            # written as a footnote
    SCOPE_REPEAT = "scope_repeat"  # a repeated citation inside the source footnote merging scope
    PAGE_DROP = "page_drop"        # merged into an earlier footnote on the same page by the same-page footnote cleanup


class NoteRegistry:
    """Decisions and citation records for source footnote merging and the same-page footnote cleanup. Format-agnostic so the hwpx and docx writers decide alike.
    When a footnote with the same text appears again inside the scope, the writer records a cross-reference to the first footnote number instead of a new footnote, or shows nothing.
    The citation index counts the footnote citations of the manuscript from 0 in typesetting order and names the same citation in every typesetting pass"""

    def __init__(self, scope: str | None, repeat: str = DEFAULT_NOTE_REPEAT, page_drop: dict[int, int] | None = None,
                 probe: bool = False):
        self.scope = scope            # None means no merging
        self.repeat = repeat          # how a repeated citation inside the scope is shown: number (first footnote number), omit (nothing)
        self.page_drop = page_drop or {}   # same-page footnote cleanup: citation index → citation index of the footnote kept on the same page
        self.probe = probe            # a typesetting pass that reads pages. The writer leaves marks in the document for finding the citation positions
        self.first: dict[str, object] = {}
        self.keys: list[str] = []            # citation index → text used for the merging decision
        self.states: list[NoteState] = []    # citation index → what typesetting did
        self.anchors: list[object] = []      # citation index → citation position used for reading the page (a value of each writer)
        self.handles: dict[int, object] = {}   # citation index written as a footnote → footnote data a cross-reference points to

    @staticmethod
    def _key(text: str) -> str:
        return " ".join(text.split())

    def enter(self, kind: str, level: int = 0):
        """Call before writing an element. Clears the first-footnote record when a scope boundary is crossed"""
        if self.scope == "square":
            edge = kind in ("heading", "band", "square")
        else:
            edge = kind == "heading" and level <= NOTE_SCOPE_HEADING_LEVEL.get(self.scope, 0)
        if edge:
            self.first.clear()

    def resolve(self, text: str, anchor=None) -> tuple[NoteAction, object]:
        """How to typeset one footnote citation, with the footnote data a cross-reference points to. After writing a new footnote, register its data with remember"""
        key, index = self._key(text), len(self.keys)
        self.keys.append(key)
        self.anchors.append(anchor)
        kept = self.page_drop.get(index)
        if kept in self.handles:   # an earlier footnote on the same page stands for this citation
            self.states.append(NoteState.PAGE_DROP)
            if self.scope and key:   # later repeated citations in the scope also point to the kept footnote
                self.first[key] = self.handles[kept]
            shown = self.scope and self.repeat == "number"   # a document that shows the number again also shows it in the same-page cleanup
            return (NoteAction.REF if shown else NoteAction.OMIT), self.handles[kept]
        first = self.first.get(key) if self.scope else None
        if first is not None:
            self.states.append(NoteState.SCOPE_REPEAT)
            return (NoteAction.REF if self.repeat == "number" else NoteAction.OMIT), first
        self.states.append(NoteState.EMITTED)
        return NoteAction.NEW, None

    def remember(self, handle):
        """Call after writing the citation just resolved as a footnote. handle is the footnote data the writer uses to build a cross-reference"""
        index = len(self.keys) - 1
        self.handles[index] = handle
        if self.scope and self.keys[index]:
            self.first[self.keys[index]] = handle

    def count(self, state: NoteState) -> int:
        return self.states.count(state)


def page_duplicate_plan(notes: NoteRegistry, pages: list[int | None], pinned: set[int]) -> dict[int, int]:
    """Targets of the same-page footnote cleanup for the next typesetting pass. Returns: citation index → citation index of the footnote kept on the same page.
    notes is the record of the last pass, pages is the page read for each citation index in the result of that pass (None for a citation whose page could not be read), pinned is the citations left out of the targets.
    On each page, the first of the citations with the same text is kept and the others become targets. A citation cleaned in the last pass is read again by the page of its position,
    so a citation that moved to a different page from the kept footnote after the footnote was removed leaves the targets"""
    drop: dict[int, int] = {}
    first_on_page: dict[tuple[int, str], int] = {}
    for index, key in enumerate(notes.keys):
        if notes.states[index] is NoteState.SCOPE_REPEAT or pages[index] is None or not key:
            continue
        kept = first_on_page.setdefault((pages[index], key), index)
        if kept != index and index not in pinned:
            drop[index] = kept
    return drop


def cell_line_role(line: str, profile: dict) -> str | None:
    """Map ◦ and - lines inside a cell to cell bullet roles (only when the profile has the roles)."""
    st = line.lstrip()
    if st.startswith(("◦", "○", "ㅇ", "·", "•", "ㆍ")) and profile.get("table_cell_bullet"):
        return "table_cell_bullet"
    if st.startswith("- ") and profile.get("table_cell_dash"):
        return "table_cell_dash"
    return None


def _version_numbers(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split("+")[0].split(".") if n.isdigit())


def hwpx_version_supported(version: str) -> bool:
    """Check that the python-hwpx version is inside HWPX_VERSION_RANGE. A version string whose numbers cannot be read passes without a verdict"""
    found = _version_numbers(version)
    low, high = (_version_numbers(v) for v in HWPX_VERSION_RANGE)
    return len(found) < 2 or low <= found < high


def hwpx_document_class():
    """The python-hwpx document class. If the installed version is outside the supported range, print the install command and stop.
    Why: a version outside the range has different method and argument names and ends in an error during typesetting, so the cause is reported where the package is imported"""
    try:
        import hwpx
    except ImportError as ex:
        sys.exit(f"ERROR: python-hwpx not installed ({ex}). Run `pip install {HWPX_PIP_SPEC}` and retry")
    if not hwpx_version_supported(hwpx.__version__):
        sys.exit(f"ERROR: the installed python-hwpx {hwpx.__version__} is outside the supported range. "
                 f"Run `pip install {HWPX_PIP_SPEC}` and retry")
    return hwpx.HwpxDocument


def hwpx_automation(module: str):
    """A submodule of python-hwpx-automation (markdown, forms). If the package is not installed, print the install command and stop"""
    import importlib
    try:
        return importlib.import_module(f"hwpx_automation.{module}")
    except ImportError as ex:
        sys.exit(f"ERROR: python-hwpx-automation not installed ({ex}). Run `pip install {HWPX_PIP_SPEC}` and retry")


class Builder(TocMarks):
    def __init__(self, skeleton: str, profile: dict, page_break: str = "chapter"):
        HwpxDocument = hwpx_document_class()
        try:
            with zipfile.ZipFile(skeleton) as z:
                bad = z.testzip()
            if bad:
                sys.exit(f"ERROR: corrupted skeleton zip entry {bad}. Reinstall the skill package")
            self.doc = HwpxDocument.open(os.path.abspath(skeleton))
        except SystemExit:
            raise
        except Exception as ex:
            sys.exit(f"ERROR: failed to load the skeleton ({type(ex).__name__}: {ex}). "
                     "The skeleton file is intact, so a python-hwpx version problem is likely. Check `pip show python-hwpx` and reinstall the verified version with "
                     f"`pip install {HWPX_VERIFIED_PIP_SPEC}`. "
                     "Do not assemble a new document by calling the python-hwpx API directly. Fix the failing call site in this script")
        self.p = profile
        self.page_break = page_break  # chapter | section | none
        self.styles = {s.name: (sid, s) for sid, s in self.doc.styles.items()}
        missing = [v for k, v in profile.items()
                   if k not in ("numbering", "chapter_format", "section_format", "subsection_format", "caption_prefix") and v is not None and v not in self.styles]
        self.toc_items: list[tuple[str, str, str | None]] = []   # items listed in the TOC (TocMarks)
        self.toc_scope = TOC_SCOPE_DEFAULT
        self.bookmark_names = BookmarkNames()
        if missing:
            sys.exit(f"ERROR: styles missing from the skeleton {missing}: fix the profile or check the list with the `skeleton` command")
        self.n = {"chapter": 0, "section": 0, "subsection": 0, "ganada": 0, "table": 0, "figure": 0,
                  "total_section": 0}
        self.header = self.doc.parts.headers[0]
        self.body_w = self._body_width()
        self.table_max_w = self.body_w - TABLE_INDENT_MARGIN
        self._align_pp: dict[tuple[str, str], str] = {}
        self._bold_cp: dict[str, str] = {}
        self.pending_break = False
        self.manual_symbol = self._manual_symbols()
        self._warned: set[str] = set()
        self.numbered_square = False
        self.source_layout = DEFAULT_SOURCE_LAYOUT
        self.fit = None   # adjustment of the element being typeset (manuscript adjustment line)
        self._fit_cp_cache: dict[tuple, str] = {}
        self.toc = False
        self.page_number = False
        self.long_table_mode = "engine"
        self.cell_break = False
        self.after_block = False
        self.note_space = False       # footnote spacing (build --footnote-space): puts a space after the footnote number and aligns the second line with the text after the space
        self.one_line_count = 0       # number of paragraphs and cells with the one-line setting (adjustment lines of the manuscript)
        self.notes = NoteRegistry(None)   # source footnote merging and the same-page footnote cleanup. The build command replaces it with a record that fits the options
        self.note_positions: list[tuple[int, int, bool]] = []   # citation index → (section index, paragraph index, at paragraph end). Recorded before saving
        self.letter = None            # submission letter (build --letter). One page between the cover and the TOC
        self.binding = False          # binding page alignment (build --binding): the submission letter, TOC, body and chapters start on odd pages and the even pages between them are blank
        self.binding_blanks: frozenset | None = frozenset()   # units set from a page layout lookup (names of the units that take a blank page before them). None when the lookup was unavailable
        self.binding_anchors: dict = {}                       # unit name → first paragraph element of the unit
        self.binding_positions: dict[str, tuple[int, int]] = {}   # unit name → (section index, paragraph index). Recorded before saving
        self.binding_blank_count = 0                          # number of blank pages inserted

    def _manual_symbols(self) -> dict[str, str]:
        """If the style's heading is BULLET, 한/글 draws the symbol. If NONE, the symbol must be written into the body."""
        out = {}
        for role, sym in MANUAL_SYMBOLS.items():
            if self.p.get(role) is None:
                continue
            pp_id = str(self.styles[self.p[role]][1].para_pr_id_ref)
            pp = self.header.paragraph_property(pp_id)
            htype = getattr(getattr(pp, "heading", None), "type", None) or getattr(pp, "heading_type", None)
            if htype is None:  # without the object attribute, read it directly from the XML
                el = self.header.element.find(f".//{{http://www.hancom.co.kr/hwpml/2011/head}}paraPr[@id='{pp_id}']")
                hd = el.find("{http://www.hancom.co.kr/hwpml/2011/head}heading") if el is not None else None
                htype = hd.get("type") if hd is not None else "NONE"
            if str(htype).upper() != "BULLET":
                out[role] = sym
        return out

    # ── Basic elements ───────────────────────────────────────────────────────
    def _body_width(self) -> int:
        sp = self.doc.sections[0].properties
        return sp.page_size.width - sp.page_margins.left - sp.page_margins.right

    def refs(self, role: str) -> dict:
        if self.p.get(role) is None and role not in self._warned:
            self._warned.add(role)
            print(f"WARN: no '{role}' style in the profile → output as 바탕글. The user must choose among deriving it, adding it to the skeleton, or absorbing it into an existing level")
        sid, s = self.styles[self.p[role] or self.p["body"]]
        # keys match the argument names of add_paragraph, add_table, and add_picture. style is the style number (a numeric string) and is not confused with style names
        return {"style": sid, "para_pr_id_ref": s.para_pr_id_ref, "char_pr_id_ref": s.char_pr_id_ref}

    INLINE_RE = INLINE_RE

    def _run_style(self, base_cp: str, **fmt) -> str:
        """Clone the base charPr and add only bold, italic, and script elements.
        Why: the library's ensure_run returns an existing charPr that matches only bold (with a different size), which enlarges header text."""
        key = (base_cp,) + tuple(sorted(fmt.items()))
        if key in self._bold_cp:
            return self._bold_cp[key]
        HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
        base = self.header.element.find(f".//{HH}charPr[@id='{base_cp}']")
        tags = {"bold": "bold", "italic": "italic", "sup": "supscript", "sub": "subscript"}
        wanted = [tags[k] for k, v in (("bold", fmt.get("bold")), ("italic", fmt.get("italic")),
                                       (fmt.get("script"), True)) if v and k in tags]

        def same(e):
            if e.get("height") != base.get("height") or e.get("textColor") != base.get("textColor"):
                return False
            fr, br = e.find(f"{HH}fontRef"), base.find(f"{HH}fontRef")
            if fr is None or br is None or fr.get("hangul") != br.get("hangul"):
                return False
            has = {c.tag.split("}")[1] for c in e}
            return all(t in has for t in wanted) and not ({"bold", "italic", "supscript", "subscript"} & has) - set(wanted)

        def add(e):
            import lxml.etree as ET
            anchor = e.find(f"{HH}offset")
            idx = list(e).index(anchor) + 1 if anchor is not None else len(e)
            for t in wanted:
                e.insert(idx, ET.Element(f"{HH}{t}"))
                idx += 1

        # ensure_char_property of the header part is a method outside the python-hwpx public name list. doc.styles.ensure_run in the list
        # accepts only fixed formatting arguments and cannot replace the predicate and modifier that compare and edit the character shape element directly, so it is kept
        el = self.header.ensure_char_property(predicate=same, modifier=add, base_char_pr_id=base_cp)
        self._bold_cp[key] = el.get("id")
        return self._bold_cp[key]

    def para(self, role: str, text: str, footnotes: dict | None = None, no_heading: bool = False):
        """Set the three references (style, paragraph shape, and character shape) together.
        Why: with style alone, the default shapes of the style apply, and the paragraph and character shapes derived by typesetting adjustment and numbering are not reflected.
        Inline: **bold** *italic* ^superscript^ <sup></sup> <sub></sub> `verbatim` [^n] footnote (at that position)."""
        r = self.refs(role)
        if role == "square" and self.numbered_square and re.match(r"^\d+\.\s", text):
            r["para_pr_id_ref"] = self._no_bullet_pp(str(r["para_pr_id_ref"]))  # 1. 2. 3. numeric headings
        elif no_heading:  # the number is written in the body, so turn off the style's automatic outline number
            r["para_pr_id_ref"] = self._no_bullet_pp(str(r["para_pr_id_ref"]))
        else:
            text = self.manual_symbol.get(role, "") + text
        r["para_pr_id_ref"] = self._fit_pp(r["para_pr_id_ref"], self.fit)
        r["char_pr_id_ref"] = self._fit_cp(r["char_pr_id_ref"], self.fit)
        if (self.fit or {}).get(FIT_ONE_LINE):
            self._note_one_line(text, r["char_pr_id_ref"], self.body_w - self._para_lead(r["para_pr_id_ref"], r["char_pr_id_ref"]))
            r["para_pr_id_ref"] = self._one_line_pp(r["para_pr_id_ref"])

        p = self.doc.add_paragraph("", **r)
        p.page_break = self._take_break()
        cp = str(r["char_pr_id_ref"])
        segments = inline_segments(text)
        for i, (kind, seg) in enumerate(segments):
            if kind == "bold":
                p.add_run(seg, char_pr_id_ref=self._run_style(cp, bold=True))
            elif kind == "italic":
                p.add_run(seg, char_pr_id_ref=self._run_style(cp, italic=True))
            elif kind in ("sup", "sub"):
                p.add_run(seg, char_pr_id_ref=self._run_style(cp, script=kind))
            elif kind == "footnote":
                if footnotes is not None:
                    # a citation with no text after it sits on the last line of the paragraph. This decides the page of a citation in a paragraph that spans two pages
                    tail = all(k == "footnote" or not s.strip() for k, s in segments[i + 1:])
                    self.add_footnote(p, footnotes.get(seg, ""), tail)
            else:  # text, code
                p.add_run(seg, char_pr_id_ref=cp)
        return p

    def _take_break(self) -> bool:
        """Take the pending page break. The caller applies it to page_break of the next paragraph"""
        pending, self.pending_break = self.pending_break, False
        return pending

    def _break_before_block(self, host):
        """Apply a pending page break to the paragraph that holds a table or figure.
        Why: tables and figures do not go through para(), so the page break was dropped for a table or figure right after a page break line"""
        if self.pending_break:
            host.page_break = self._take_break()

    def _blank_page(self, p=None):
        """Blank page with the header, footer and page number hidden (binding page alignment). One page-break paragraph takes the whole page and counts as a page.
        When p is given, that paragraph becomes the paragraph of the blank page"""
        if p is None:
            p = self.doc.add_paragraph("", **self.refs("body"))
        p.page_break = True
        p.add_page_hiding(header=True, footer=True, page_num=True)
        self.binding_blank_count += 1
        return p

    def _binding_blank(self, key: str, after_single: bool = False) -> bool:
        """Whether a blank page goes before the unit. With a page layout lookup the lookup result decides; without one only the places after a one-page unit take a blank page"""
        return key in self.binding_blanks if self.binding_blanks is not None else after_single

    def find_binding_positions(self) -> dict[str, tuple[int, int]]:
        """(section index, paragraph index in the section) of the first paragraph of each unit placed on an odd page. Matched against the page layout output of the renderer. Called right before saving"""
        where = {pe: (si, pi) for si, section in enumerate(self.doc.sections)
                 for pi, pe in enumerate(section.element.findall(f"{HP}p"))}
        return {key: where[pe] for key, pe in self.binding_anchors.items()}

    def add_bookmark(self, p, text: str) -> str:
        """Records a bookmark as the first control of the first run of the paragraph and returns its name. In a paragraph that holds a table it comes before the table
        p is a paragraph object or a paragraph element (paragraphs of table cells and captions are passed as elements)"""
        import lxml.etree as ET
        pe = getattr(p, "element", p)
        name = self.bookmark_names.issue(text)
        run = pe.find(f"{HP}run")
        if run is None:   # paragraph without text. Put the run before the stored line layout
            run = ET.Element(f"{HP}run", charPrIDRef=str(self.refs("body")["char_pr_id_ref"]))
            pe.insert(0, run)
        ctrl = ET.Element(f"{HP}ctrl")
        ET.SubElement(ctrl, f"{HP}bookmark", name=name)
        run.insert(0, ctrl)
        return name

    def object_host(self, holder):
        """Paragraph that receives the TOC bookmark of a table or figure object. For a table object it is the first paragraph of the first cell; otherwise the paragraph holding the object
        Why the first cell: the bookmark sits inside the table object, so it moves with the table. A bookmark inside the caption paragraph makes rhwp draw the caption over the table
        Call it after all cell text is recorded (recording cell text rebuilds the runs)"""
        cell = next(holder.element.iter(f"{HP}tc"), None)
        if cell is not None:
            return next(cell.iter(f"{HP}p"))
        return next(a for a in holder.element.iterancestors() if a.tag == f"{HP}p")

    def add_footnote(self, p, text: str, tail: bool = True):
        """Attach a footnote at the current end of the paragraph. A repeated citation of source footnote merging and a target of the same-page footnote cleanup
        become a cross-reference to the number of an earlier footnote, or show nothing. tail tells whether no paragraph text follows the citation"""
        action, first = self.notes.resolve(text, (p.element, tail))
        if action is NoteAction.REF:
            self._note_crossref(p, *first)
        if action is not NoteAction.NEW:
            return
        el = p.add_footnote(text).element
        if not el.get("instId"):   # the id a cross-reference points to. Older library versions do not write it
            el.set("instId", new_object_id())
        if self.note_space:
            self._space_note(el)
        self.notes.remember((el.get("instId"), el.get("number"), chr(int(el.get("suffixChar", "41")))))

    def find_note_positions(self) -> list[tuple[int, int, bool]]:
        """(section index, paragraph index in the section, at paragraph end) for each footnote citation position. The same-page footnote cleanup compares them with the page layout output of the renderer.
        Call right before saving, after the cover and the table of contents split the sections"""
        where = {}
        for si, section in enumerate(self.doc.sections):
            for pi, pe in enumerate(section.element.findall(f"{HP}p")):
                where[pe] = (si, pi)
        positions = []
        for pe, tail in self.notes.anchors:
            top = pe
            while top not in where:   # a paragraph inside a table cell is read by the position of the paragraph that holds the table
                top = top.getparent()
            positions.append((*where[top], tail and top is pe))
        return positions

    def _note_crossref(self, p, inst_id: str, number: str, suffix: str):
        """Cross-reference to a footnote number. Written in the structure 한/글 saves (a field-begin run, then a superscript run holding
        the number, the field end and the character after the number). The number is a stored value that 한/글 renumbers when it updates cross-references"""
        import lxml.etree as ET
        pe = p.element
        style = self.header.element.find(f".//{HH}style[@id='{pe.get('styleIDRef')}']")
        base_cp = style.get("charPrIDRef") if style is not None else "0"
        runs = pe.findall(f"{HP}run")
        at = list(pe).index(runs[-1]) + 1 if runs else len(pe)   # before the stored line layout, after the last run
        field_id = new_object_id()
        begin_run = ET.Element(f"{HP}run", charPrIDRef=base_cp)
        begin_run.append(crossref_begin(field_id, f"?#{inst_id};3;1;0;0;", f"?#{inst_id};", "TARGET_FOOTNOTE", "OBJECT_TYPE_NUMBER"))
        sup_run = ET.Element(f"{HP}run", charPrIDRef=self._run_style(base_cp, script="sup"))
        ET.SubElement(sup_run, f"{HP}t").text = number
        ET.SubElement(ET.SubElement(sup_run, f"{HP}ctrl"), f"{HP}fieldEnd", beginIDRef=field_id, fieldid=CROSSREF_FIELD_ID)
        ET.SubElement(sup_run, f"{HP}t").text = suffix
        pe.insert(at, begin_run)
        pe.insert(at + 1, sup_run)
        pe.set("paraPrIDRef", self._bullet_shape_pp(pe.get("paraPrIDRef"), base_cp))

    def _bullet_shape_pp(self, base_pp: str, cp: str) -> str:
        """Paragraph shape whose bullet uses the character shape cp. A paragraph shape without a bullet is returned as is.
        Why: when the bullet character shape follows the text, 한/글 shrinks the bullet along with a superscript run in the paragraph"""
        import copy
        key = (str(base_pp), "BULLETSHAPE", str(cp))
        if key in self._align_pp:
            return self._align_pp[key]
        root = self.header.element
        pp = root.find(f".//{HH}paraPr[@id='{base_pp}']")
        hd = pp.find(f"{HH}heading") if pp is not None else None
        src = root.find(f".//{HH}bullet[@id='{hd.get('idRef')}']") if hd is not None and hd.get("type") == "BULLET" else None
        head = src.find(f"{HH}paraHead") if src is not None else None
        if head is None or head.get("charPrIDRef") == str(cp):
            self._align_pp[key] = str(base_pp)
            return self._align_pp[key]
        bullets = src.getparent()
        fixed = copy.deepcopy(src)
        fixed.set("id", str(max(int(b.get("id")) for b in bullets) + 1))
        fixed.find(f"{HH}paraHead").set("charPrIDRef", str(cp))
        bullets.append(fixed)
        bullets.set("itemCnt", str(len(bullets)))
        self._align_pp[key] = self.doc.styles.ensure_paragraph_format(
            base_para_pr_id_ref=base_pp, heading={"type": "BULLET", "idRef": fixed.get("id"), "level": hd.get("level", "0")})
        return self._align_pp[key]

    def _flush_pp(self, base_pp: str) -> str:
        """Paragraph shape with zero left, right, top and bottom margins and zero first-line indent, for the cell paragraph that holds a figure.
        When the body style of a client template has left or right margins, the line narrows by that amount and the figure is cut. Top or bottom margins add spacing inside the cell"""
        key = (str(base_pp), "FLUSH")
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=base_pp, margins={"left": 0, "right": 0, "intent": 0, "prev": 0, "next": 0})
        return self._align_pp[key]

    def _centered_refs(self, role: str) -> dict:
        """Table and figure paragraphs are centered regardless of style alignment. Even if a custom template's table position style is left-aligned, the table does not stick to the left."""
        r = self.refs(role)
        HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
        el = self.header.element.find(f".//{HH}paraPr[@id='{r['para_pr_id_ref']}']")
        al = el.find(f"{HH}align") if el is not None else None
        if al is None or al.get("horizontal") != "CENTER":
            r["para_pr_id_ref"] = self._aligned_pp(str(r["para_pr_id_ref"]), "CENTER")
        return r

    def _aligned_pp(self, base_pp: str, align: str) -> str:
        key = (str(base_pp), align)
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=base_pp, alignment=align)
        return self._align_pp[key]

    def _hanging_pp(self, base_pp: str, hang: int) -> str:
        """Left-aligned hanging indent paragraph shape. The automatic tab for hanging indents puts the text after the first-line tab at the start position of the second line.
        Justified alignment stretches the spaces of a line that ends with a forced line break, so the shape is left-aligned"""
        key = (str(base_pp), "HANG", hang)
        if key not in self._align_pp:
            tab = self.doc.styles.ensure_tab_definition(auto_tab_left=True)
            pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=base_pp, alignment="LEFT",
                                                         margins={"intent": -hang}, tab_pr_id_ref=str(tab))
            node = self.header.element.find(f".//{HH}paraPr[@id='{pp}']")
            for intent in node.iterfind(f".//{HP}default//*"):   # the value stored for older Hangul versions (hp:default) is twice the new value
                if intent.tag.endswith("}intent"):
                    intent.set("value", str(-2 * hang))
            self._align_pp[key] = pp
        return self._align_pp[key]

    def _char_metrics(self, cp) -> tuple[int, int, int]:
        """Font size (HWPUNIT), ratio (%), and spacing (%) of a character shape"""
        node = self.header.element.find(f".//{HH}charPr[@id='{cp}']")
        ratio, spacing = node.find(f"{HH}ratio"), node.find(f"{HH}spacing")
        return (int(node.get("height")), int(ratio.get("hangul")) if ratio is not None else 100,
                int(spacing.get("hangul")) if spacing is not None else 0)

    def _line_percent(self, pp) -> int | None:
        """Line spacing of a paragraph shape (% of the font size). None for another line spacing type"""
        ls = self.header.element.find(f".//{HH}paraPr[@id='{pp}']//{HH}lineSpacing")
        return int(ls.get("value")) if ls is not None and ls.get("type") == "PERCENT" else None

    def _source_row_h(self, text: str) -> int:
        """Minimum height of a source row (HWPUNIT). The line height comes from the font size and line spacing of the source style"""
        u = self.refs("source")
        line = self._line_percent(u["para_pr_id_ref"]) or LINE_PERCENT_FALLBACK
        return source_row_height(text, self._char_metrics(u["char_pr_id_ref"])[0] * line / 100)

    def _char_pt(self, cp) -> float:
        """Font size (pt) of a character shape"""
        el = self.header.element.find(f".//{HH}charPr[@id='{cp}']")
        return int(el.get("height")) / 100 if el is not None and el.get("height", "").isdigit() else 10.0

    def _one_line_pp(self, pp) -> str:
        """Paragraph shape with the one-line setting turned on. 한/글 fits the text of the paragraph on one line by adjusting the letter spacing (the one-line setting of the paragraph shape)"""
        key = (str(pp), "ONELINE")
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, break_setting={"line_wrap": HWPX_LINE_WRAP_SQUEEZE})
        return self._align_pp[key]

    def _para_lead(self, pp, cp) -> float:
        """Width that the left and right margins and the bullet of a paragraph take from the line width (HWPUNIT). The margins are the new 한/글 values (hp:case), or half the legacy values (hp:default) when there are none"""
        node = self.header.element.find(f".//{HH}paraPr[@id='{pp}']")
        case = node.find(f".//{HP}case/{HH}margin")
        margin, scale = (case, 1) if case is not None else (node.find(f".//{HP}default/{HH}margin"), 0.5)
        side = sum(int(v.get("value")) * scale for v in margin if v.tag.rsplit("}", 1)[-1] in ("left", "right")) if margin is not None else 0
        head = node.find(f"{HH}heading")
        bullet = self.header.element.find(f".//{HH}bullet[@id='{head.get('idRef')}']") if head is not None and head.get("type") == "BULLET" else None
        para_head = bullet.find(f"{HH}paraHead") if bullet is not None else None
        if para_head is None:
            return side
        size = self._char_metrics(cp)[0]
        offset = int(para_head.get("textOffset", "0"))
        if para_head.get("textOffsetType", "PERCENT") == "PERCENT":
            offset = size * offset / 100
        return side + size * glyph_em(bullet.get("char", "-"), SPACE_EM) + offset

    def _note_one_line(self, text: str, cp, room: float):
        """Count one paragraph with the one-line setting and print a WARN when the estimated letter spacing is below the notice threshold.
        Why: 한/글 sets no lower limit on the squeeze of the one-line setting, so text that runs far over the line is displayed with overlapping glyphs"""
        self.one_line_count += 1
        size, ratio, spacing = self._char_metrics(cp)
        squeezed_spacing = spacing + squeeze_spacing(text, size, ratio, spacing, room)
        if squeezed_spacing < ONE_LINE_WARN_SPACING:
            print(one_line_warning([(squeezed_spacing, text)], None, "letter spacing", ONE_LINE_WARN_SPACING))

    def _space_note(self, note):
        """Put one space after the footnote number and set the hanging indent of the footnote paragraph to the width of the number, the character after it and the space. The second line starts where the text after the space starts.
        The width differs with the number of digits, so each footnote is calculated with its own number. A segment build uses the numbers of the whole document"""
        para = note.find(f".//{HP}subList/{HP}p")
        texts = [t for t in para.iter(f"{HP}t")] if para is not None else []
        if not texts:
            return
        texts[0].text = " " + (texts[0].text or "")
        frame = getattr(self, "part_frame", None)
        number = str(int(note.get("number")) + (frame.notes if frame and frame.notes else 0))
        size, ratio, spacing = self._char_metrics(texts[0].getparent().get("charPrIDRef"))
        hang = round(size * (note_prefix_em(number, chr(int(note.get("suffixChar", "41"))), SPACE_EM) * ratio / 100
                             + (len(number) + 2) * spacing / 100))
        key = (para.get("paraPrIDRef"), "NOTESPACE", hang)
        if key not in self._align_pp:
            pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=para.get("paraPrIDRef"), margins={"intent": -hang})
            node = self.header.element.find(f".//{HH}paraPr[@id='{pp}']")
            for intent in node.iterfind(f".//{HP}default//*"):   # the value stored for legacy 한/글 (hp:default) is written as twice the new value
                if intent.tag.endswith("}intent"):
                    intent.set("value", str(-2 * hang))
            self._align_pp[key] = pp
        para.set("paraPrIDRef", self._align_pp[key])

    def _fit_pp(self, pp, fit: dict | None) -> str:
        """Paragraph shape with the line spacing adjustment added. A shape whose line spacing is not a % of the font size is left as it is"""
        base = self._line_percent(pp)
        if not (fit or {}).get("line") or base is None:
            return str(pp)
        key = (str(pp), "FIT", fit["line"])
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=pp, line_spacing=round(fit_value("line", base, fit)))
        return self._align_pp[key]

    def _fit_cp(self, cp, fit: dict | None, sized: bool = False) -> str:
        """Character shape with the ratio and spacing adjustment added. sized marks a table cell: the font size change is added too"""
        fit = fit or {}
        size = fit.get("size", 0) if sized else 0
        if not (fit.get("ratio") or fit.get("spacing") or size):
            return str(cp)
        key = (str(cp), fit.get("ratio", 0), fit.get("spacing", 0), size)
        if key not in self._fit_cp_cache:
            def shift(e):
                if size and e.get("height", "").isdigit():
                    e.set("height", str(round(fit_value("size", int(e.get("height")) / 100, fit) * 100)))
                for tag in ("ratio", "spacing"):
                    node = e.find(f"{HH}{tag}")
                    if node is not None:
                        for lang, val in node.attrib.items():
                            node.set(lang, str(round(fit_value(tag, int(val), fit))))
            self._fit_cp_cache[key] = self.header.ensure_char_property(modifier=shift, base_char_pr_id=cp).get("id")
        return self._fit_cp_cache[key]

    def _no_bullet_pp(self, base_pp: str) -> str:
        key = (base_pp, "NOBULLET")
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=base_pp, heading={"type": "NONE", "idRef": "0", "level": "0"})
        return self._align_pp[key]


    def gap(self):
        for _ in range(BLOCK_GAP_LINES):
            self.doc.add_paragraph("", **self.refs("body"))


    def _cover_char(self, height: int, bold: bool) -> str:
        base = str(self.refs("chapter")["char_pr_id_ref"])
        HH = "{http://www.hancom.co.kr/hwpml/2011/head}"

        def mod(e):
            import lxml.etree as ET
            e.set("height", str(height))
            b = e.find(f"{HH}bold")
            if bold and b is None:
                anchor = e.find(f"{HH}offset")
                e.insert(list(e).index(anchor) + 1, ET.Element(f"{HH}bold"))
            if not bold and b is not None:
                e.remove(b)
        font = self.header.element.find(f".//{HH}charPr[@id='{base}']").find(f"{HH}fontRef").get("hangul")
        return self.header.ensure_char_property(
            predicate=lambda e: e.get("height") == str(height) and e.find(f"{HH}fontRef").get("hangul") == font
            and (e.find(f"{HH}bold") is not None) == bold, modifier=mod, base_char_pr_id=base).get("id")

    def _people_table(self, rows: list[list[str]], pt: int):
        """People table of the submission letter: three borderless columns (role, name, rank). Returns the centered paragraph that holds the table
        Why a table: columns aligned with tabs or spaces drift with the font and the renderer"""
        body_ref = self.refs("body")
        p = self.doc.add_paragraph("", **body_ref)
        p.element.set("paraPrIDRef", self._aligned_pp(str(body_ref["para_pr_id_ref"]), "CENTER"))
        widths = [round(self.body_w * ratio) for ratio in LETTER_PEOPLE_WIDTHS]
        t = p.add_table(len(rows), len(widths), width=sum(widths))
        t.element.set("numberingType", "NONE")   # left out of the table numbering
        t.set_column_widths(widths)
        no_border = self._border_fill([])
        cp = self._cover_char(pt, False)
        left = self._aligned_pp(str(body_ref["para_pr_id_ref"]), "LEFT")
        for ri, row in enumerate(rows):
            for ci, value in enumerate(row):
                t.set_cell_text(ri, ci, value)
                cell = t.cell(ri, ci)
                for pe in cell.element.iter(f"{HP}p"):
                    pe.set("paraPrIDRef", left)
                    pe.set("styleIDRef", str(body_ref["style"]))
                    for run in pe.iter(f"{HP}run"):
                        run.set("charPrIDRef", cp)
                cell.element.set("borderFillIDRef", no_border)
                cell.set_size(height=LETTER_PEOPLE_ROW_H)
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        return p

    def _front_matter(self, cover: dict | None):
        """Put the cover, submission letter and TOC in the front section (section0) and move the body into a new section. Body page numbers start from 1."""
        import copy
        import lxml.etree as ET
        s0 = self.doc.sections[0]
        s1 = self.doc.add_section(after=0)
        old = s1.paragraphs[0].element
        old.getparent().replace(old, copy.deepcopy(s0.paragraphs[0].element))
        for p in list(s0.element)[1:]:
            s0.element.remove(p)
            s1.element.append(p)
        self.body_section = s1
        sn = s1.paragraphs[0].element.find(f".//{HP}startNum")
        if sn is not None:
            sn.set("page", "1")
        body_ref = self.refs("body")
        center = self._aligned_pp(str(body_ref["para_pr_id_ref"]), "CENTER")

        def front(text="", cp=None, pp=center, page_break=False):
            p = self.doc.add_paragraph("", **body_ref)
            p.page_break = page_break
            p.element.set("paraPrIDRef", pp)
            if text:
                p.add_run(text, char_pr_id_ref=cp or str(body_ref["char_pr_id_ref"]))
            s0.element.append(p.element)  # add_paragraph appends to the last section, so move it to the front section
            return p
        indent_pp: dict[int, str] = {}   # left margin → paragraph shape derived from the TOC section style
        starting = None   # binding page alignment: name of the unit that starts at the next paragraph
        for it in front_matter_items(cover, self.toc, self.toc_items, self.toc_pages, self.letter, self.binding):
            kind = it["kind"]
            if kind == "odd_start":   # the next unit starts on an odd page. The page layout lookup decides where a blank page is needed
                if self._binding_blank(it["key"], it["after_single"]):
                    self._blank_page(front())
                starting = it["key"]
                continue
            if kind == "blank":
                p = front(page_break=it.get("page_break", False))
            elif kind == "cover":
                p = front(it["text"], self._cover_char(it["pt"], it["bold"]))
            elif kind == "letter":
                p = front(it["text"], self._cover_char(it["pt"], it["bold"]),
                          self._aligned_pp(str(body_ref["para_pr_id_ref"]), it["align"]))
            elif kind == "people":
                p = self._people_table(it["rows"], it["pt"])
                s0.element.append(p.element)
            elif kind == "toc_title":
                ch = self.refs("chapter")
                p = front(it["text"], str(ch["char_pr_id_ref"]), self._aligned_pp(str(ch["para_pr_id_ref"]), "CENTER"),
                          page_break=bool(it["page_break"]))
            else:  # toc_entry, list_entry
                item = it.get("item")
                text = it["text"]
                r = self.refs("toc_chapter" if item == "chapter" else "toc_section")
                pp, cp = str(r["para_pr_id_ref"]), str(r["char_pr_id_ref"])
                left = TOC_LIST_INDENT if kind == "list_entry" else TOC_INDENT[item]
                if kind == "list_entry" or item not in ("chapter", "section"):   # chapters and sections keep the margin of the style
                    if left not in indent_pp:
                        indent_pp[left] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, margins={"left": left})
                    pp = indent_pp[left]
                p = front(text, cp, pp)
                p.element.set("styleIDRef", str(r["style"]))
                if it["name"] or it["page"] is not None:   # entry text, right dotted tab, page number (page reference or plain text), in this order
                    tnode = [t for t in p.element.iter(f"{HP}t") if t.text][-1]
                    unit = TOC_UNIT_W[0] if item == "chapter" else TOC_UNIT_W[1]
                    value = toc_refs.PLACEHOLDER if it["page"] is None else str(it["page"])
                    width = max(TOC_TAB_POS - left - _weighted_len(text) * unit - len(value) * unit, 1000)
                    ET.SubElement(tnode, f"{HP}tab", width=str(width), leader="3", type="2")
                    runs = p.element.findall(f"{HP}run")
                    ref_run = ET.Element(f"{HP}run", charPrIDRef=cp)
                    runs[-1].addnext(ref_run)
                    if it["page"] is None:
                        toc_page_ref(ref_run, it["name"], value)
                    else:
                        ET.SubElement(ref_run, f"{HP}t").text = value
            if starting:
                self.binding_anchors[starting], starting = p.element, None
        if starting:   # body: the first paragraph of the body section
            self.binding_anchors[starting] = s1.paragraphs[0].element

    def set_header(self, spec: str | None):
        """Header (OFF by default). "text;align=LEFT|CENTER|RIGHT". Applied only to body sections.
        python-hwpx writes the header in one place, the ctrl of the first paragraph. Templates made with 6.x also held a header copy and headerApply inside secPr,
        and neither structure is in the OWPML schema, so any left in the template are removed before the paragraph alignment on the ctrl side is set."""
        if not spec:
            return
        text, align = parse_header_spec(spec)
        sec = self.doc.sections[-1]
        self.doc.page.set_header(text=text, section=sec)
        body_pp = str(self.refs("body")["para_pr_id_ref"])
        pp = self._aligned_pp(body_pp, align)
        HPH = f"{HP}header"
        first = sec.paragraphs[0].element
        sec_pr = first.find(f".//{HP}secPr")
        if sec_pr is not None:
            for h in [el for tag in ("header", "headerApply") for el in sec_pr.iter(f"{HP}{tag}")]:
                h.getparent().remove(h)
        for h in first.iter(HPH):
            for pe in h.iter(f"{HP}p"):
                pe.set("paraPrIDRef", pp)

    def set_page_number(self, on: bool):
        """Footer page numbers. OFF by default (prevents number conflicts when documents are combined). When ON, '- N -' at bottom center."""
        for sec in self.doc.sections:  # always remove from the front section, insert in body sections only when on
            fp = sec.paragraphs[0].element
            for ctrl in list(fp.iter(f"{HP}ctrl")):
                if ctrl.find(f"{HP}pageNum") is not None:
                    ctrl.getparent().remove(ctrl)
        first = self.doc.sections[-1].paragraphs[0].element
        for ctrl in list(first.iter(f"{HP}ctrl")):
            if ctrl.find(f"{HP}pageNum") is not None:
                ctrl.getparent().remove(ctrl)
        if on:
            import lxml.etree as ET
            run = first.find(f"{HP}run")
            ctrl = ET.Element(f"{HP}ctrl")
            ET.SubElement(ctrl, f"{HP}pageNum", pos="BOTTOM_CENTER", formatType="DIGIT", sideChar="-")
            # follows the 한/글 authoring order (section definition, column definition, page number). If the page number comes before the column definition, 한/글
            # reads the first section's margins as defaults (30mm left and right), shrinking the body width to 150mm so tables exceed the print area
            anchor = next((c for c in run.findall(f"{HP}ctrl") if c.find(f"{HP}colPr") is not None),
                          run.find(f"{HP}secPr"))
            run.insert(list(run).index(anchor) + 1 if anchor is not None else 0, ctrl)

    def _cell_line_role(self, line: str) -> str | None:
        return cell_line_role(line, self.p)

    def _border_fill(self, sides: list[str], fill: str | None = None) -> str:
        """Create the border definition and check and force the state of the four sides directly on the element.
        Why: depending on the library version, active_borders is interpreted differently, and there were cases where rules remained on transparent rows."""
        HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
        bid = self.doc.styles.ensure_border_fill(border_color=BORDER_COLOR, border_width_mm=BORDER_WIDTH_MM,
                                                 active_borders=sides, fill_color=fill)
        el = self.header.element.find(f".//{HH}borderFill[@id='{bid}']")
        if el is not None:
            for side in ("left", "right", "top", "bottom"):
                b = el.find(f"{HH}{side}Border")
                if b is not None:
                    b.set("type", "SOLID" if side in sides else "NONE")
        return str(bid)

    def _transparent_row(self, t, ri: int, ncol: int, text: str, role: str, align: str, fit: dict | None = None, one_line_w: float | None = None):
        """Transparent merged rows inside a table (unit, source). Kept inside the table so they move with it during manual editing. The glyph ratio and letter spacing of an adjustment line apply as in the body cells, so line tidying uses the same means on transparent rows.
        one_line_w is the table width (HWPUNIT) of a row with the one-line setting. Each line (line break) of the row is fitted on one line"""
        no_border = self._border_fill([])
        u = self.refs(role)
        cp = self._fit_cp(u["char_pr_id_ref"], fit)
        pp = self._aligned_pp(str(u["para_pr_id_ref"]), align)
        label, body = row_label(text) if role == "source" else ("", text)
        if label:   # row that starts with a source label or the ※ mark: a tab and a hanging indent align the second and later lines (forced breaks and wrapped lines) with the start of the first-line text
            text = f"{label}\t{body}"
            pp = self._hanging_pp(pp, label_hang_hu(label, *self._char_metrics(cp)))
        t.set_cell_text(ri, 0, text)
        if one_line_w is not None:   # written as the one-line setting of the cell; the line squeezed most decides the notice
            sub_list = t.cell(ri, 0).element.find(f"{HP}subList")
            if sub_list is not None:
                sub_list.set("lineWrap", HWPX_LINE_WRAP_SQUEEZE)
            metrics = self._char_metrics(cp)
            room = one_line_w - CELL_MARGIN[0] - CELL_MARGIN[1] - (label_hang_hu(label, *metrics) if label else 0)
            self._note_one_line(min(body.split("\n"), key=lambda ln: squeeze_spacing(ln, *metrics, room)), cp, room)
        for pe in t.cell(ri, 0).element.iter(f"{HP}p"):
            pe.set("paraPrIDRef", pp)
            pe.set("styleIDRef", str(u["style"]))
            for run in pe.iter(f"{HP}run"):
                run.set("charPrIDRef", cp)
        for ci in range(ncol):
            t.cell(ri, ci).element.set("borderFillIDRef", str(no_border))
            t.cell(ri, ci).set_size(height=self._source_row_h(text) if role == "source" else ROW_BASE_H)
        if ncol > 1:
            t.merge_cells(ri, 0, ri, ncol - 1)

    def attach_caption(self, holder, kind: str, text: str, side: str, width: int):
        """Object-attached caption (the 한/글 caption feature). The number is an autoNum field and restarts at the start of a chapter. Returns the caption paragraph"""
        role = "table_title" if kind == "TABLE" else "fig_title"
        r = self.refs(role)
        # set_caption is a method outside the python-hwpx public name list. Kept because the list has no other name that creates captions
        cap = holder.set_caption("", side=side, width=width, gap=CAPTION_GAP, char_pr_id_ref=r["char_pr_id_ref"])
        cp = cap.paragraphs[0]
        cp.element.set("paraPrIDRef", str(r["para_pr_id_ref"]))
        cp.element.set("styleIDRef", str(r["style"]))
        for run in [c for c in cp.element if c.tag == f"{HP}run"]:
            cp.element.remove(run)
        cap = label("caption.table" if kind == "TABLE" else "caption.figure")
        open_b, close_b = f"{cap['open']}{cap['label']} ", f"{cap['close']} "
        prefix = self.p.get("caption_prefix", "").format(c=max(self.n["chapter"], 1))
        run = cp.add_run(open_b + prefix, char_pr_id_ref=r["char_pr_id_ref"])
        import lxml.etree as ET
        an = ET.SubElement(ET.SubElement(run.element, f"{HP}ctrl"), f"{HP}autoNum", num="1", numType=kind)
        ET.SubElement(an, f"{HP}autoNumFormat", type="DIGIT", userChar="", prefixChar="", suffixChar="", supscript="0")
        cp.add_run(close_b + text, char_pr_id_ref=r["char_pr_id_ref"])
        return cp

    # ── Heading levels ───────────────────────────────────────────────────────
    def heading(self, level: int, text: str):
        text = NUM_PREFIX_RE.sub("", text).strip()
        role = ("chapter", "section", "subsection", "ganada")[level - 1]
        manual = self.p["numbering"] == "manual"
        if level == 1:
            self.n.update(chapter=self.n["chapter"] + 1, section=0, subsection=0, ganada=0)
            if self.page_break in ("chapter", "section") and self.n["chapter"] > 1:
                self.pending_break = True
            label = self.p["chapter_format"].format(n=self.n["chapter"], t=text)
        elif level == 2:
            self.n.update(section=self.n["section"] + 1, subsection=0, ganada=0)
            label = (self.p.get("section_format", "{c}.{s} {t}").format(c=max(self.n["chapter"], 1), s=self.n["section"], t=text)
                     if manual else text)
            # per-section breaks: the first section right after a chapter and the document's first section are already on a new page, so they are excluded
            if self.page_break == "section" and not (self.n["section"] == 1 and self.n["chapter"] > 0) \
                    and self.n["total_section"] > 0:
                self.pending_break = True
            self.n["total_section"] += 1
        elif level == 3:
            self.n.update(subsection=self.n["subsection"] + 1, ganada=0)
            label = (self.p.get("subsection_format", "{c}.{s}.{ss} {t}").format(
                c=max(self.n["chapter"], 1), s=max(self.n["section"], 1), ss=self.n["subsection"], t=text) if manual else text)
        else:
            self.n["ganada"] += 1
            label = f"{letter_label(self.n['ganada'])} {text}"
        p = self.para(role, label, no_heading=manual and level in (2, 3))
        self.toc_mark(role, label, p)
        if level == 1 and self.p.get("caption_prefix"):  # restart from <표 N-1> per chapter
            p.add_number_restart(kind="TABLE", number=1)
            p.add_number_restart(kind="PICTURE", number=1)

    # ── Tables ──────────────────────────────────────────────────────────────
    def table(self, e: Element):
        rows = [r + [""] * (max(len(x) for x in e.data["rows"]) - len(r)) for r in e.data["rows"]]
        nrow, ncol = len(rows), len(rows[0])
        widths = e.data.get("split_widths") or calc_col_widths(rows, self.table_max_w)
        aligns = col_aligns(rows, e.data["aligns"])
        hdr = table_header_rows(e, rows)
        labels = e.data.get("label_cells", set())
        strong_cells = emphasis_cells(e, nrow, ncol, hdr)
        table_w = sum(widths)
        if nrow > LONG_TABLE_ROWS and self.long_table_mode == "split":  # physical split: reattach the header row to each chunk
            for sub in split_table(e, rows, widths):
                self.table(sub)
            return
        self.gap()
        r = self._centered_refs(table_pos_role(self.p, bool(e.text)))
        unit = e.data.get("unit")
        sources = e.data.get("sources", [])
        head = 1 if unit else 0  # unit row: a transparent merged cell above the header (manual editing convention, aligned to the table's right end)
        engine_long = nrow > LONG_TABLE_ROWS and not e.data.get("split_done")   # long table: treat-as-character goes off
        # table divided at page boundaries: treat-as-character goes off
        page_split = table_page_split(e, engine_long, self.cell_break)
        if page_split:
            self._long_table_gap()
        t = self.doc.add_table(nrow + head + len(sources), ncol, width=table_w, **r)
        self._break_before_block(t.paragraph)
        if e.text:
            self.caption_uncounted = bool(e.data.get("uncounted"))   # the caption of an uncounted table is written without a number and without a list entry
            self.attach_caption(t, "TABLE", e.text, "TOP", table_w)
            self.caption_uncounted = False
        t.set_column_widths(widths)
        bf = {}
        fit = e.data.get("fit")
        attached, table_w = one_line_attached(fit), sum(widths)   # kinds of attached rows that take the one-line setting
        if unit:
            self._transparent_row(t, 0, ncol, unit, "unit", "RIGHT", fit, table_w if "unit" in attached else None)
        for k, src in enumerate(sources):  # source rows: transparent merged cells below the table, left-aligned
            self._transparent_row(t, head + nrow + k, ncol, src, "source", "LEFT", fit, table_w if attached_row_kind(src) in attached else None)
        for ci in range(ncol):
            sides = edge_sides(ci, ci, ncol)
            bf[(ci, True)] = self._border_fill(sides, HEADER_FILL)
            bf[(ci, False)] = self._border_fill(sides)
        cell_cp = str(self.refs("table_cell")["char_pr_id_ref"])
        vspans, hspans = table_spans(rows, hdr, self.merge_mode)
        line_scale = fit_line_scale(self._line_percent(self.refs("table_cell")["para_pr_id_ref"]), fit)
        size_scale = fit_size_scale(self._char_pt(cell_cp), fit)
        height_scale = line_scale * size_scale
        one_line = one_line_cells(fit, nrow, ncol)   # cells that take the one-line setting. Written as the one-line setting of the cell
        tight: list[tuple[float, str]] = []   # cells whose estimated letter spacing is below the notice threshold (letter spacing, text)
        heights = [round(h * height_scale) for h in row_heights(rows, widths, hdr, vspans, hspans, fit_char_scale(fit) * size_scale,
                                                                 fit_cell_margin(fit), fit_row_pad_scale(fit, height_scale), one_line)]
        total_h = sum(heights)
        span_end = {(ri, c0): c1 for ri, c0, c1 in hspans}   # last column of a horizontally merged cell (for the cell width)
        for ri, row in enumerate(rows):
            row_h = heights[ri]
            for ci, val in enumerate(row):
                squeeze = (ri, ci) in one_line and val.strip() not in ("", "^", "<")
                val, bullet_roles = cell_lines(val, self._cell_line_role)
                t.set_cell_text(ri + head, ci, val, split_paragraphs=True)
                cell = t.cell(ri + head, ci)
                cell.set_size(height=row_h)
                kind = diagram_cell_kind(e, ri, ci, val, hdr)
                is_head = ri < hdr if kind is None else kind == "title"   # in a box diagram table every title cell takes the header shape
                is_head = is_head or (ri, ci) in labels   # item name cells of a headerless table
                strong = (ri, ci) in strong_cells
                role, align = cell_role(cell_align(aligns[ci], val), is_head)
                if kind == "gap":
                    align = "CENTER"
                ref = self.refs(role)
                pp = str(ref["para_pr_id_ref"])
                if align:
                    pp = self._aligned_pp(pp, align)
                cp = self._run_style(cell_cp, bold=True) if is_head else str(ref["char_pr_id_ref"])
                for li, pe in enumerate(cell.element.iter(f"{HP}p")):
                    br = bullet_roles[li] if li < len(bullet_roles) and not is_head else None
                    bref = self.refs(br) if br else None
                    pe.set("paraPrIDRef", self._fit_pp(str(bref["para_pr_id_ref"]) if bref else pp, fit))
                    pe.set("styleIDRef", str(bref["style"] if bref else ref["style"]))
                    for run in pe.iter(f"{HP}run"):
                        run_cp = str(bref["char_pr_id_ref"]) if bref else cp
                        if strong:
                            run_cp = self._run_style(run_cp, bold=True)
                        run.set("charPrIDRef", self._fit_cp(run_cp, fit, sized=True))
                if squeeze:
                    sub_list = cell.element.find(f"{HP}subList")
                    if sub_list is not None:
                        sub_list.set("lineWrap", HWPX_LINE_WRAP_SQUEEZE)
                    self.one_line_count += 1
                    margin = fit_cell_margin(fit)
                    room = sum(widths[ci:span_end.get((ri, ci), ci) + 1]) - margin[0] - margin[1]
                    size, ratio, spacing = self._char_metrics(self._fit_cp(cp, fit, sized=True))
                    lowest = min((spacing + squeeze_spacing(ln, size, ratio, spacing, room), ln) for ln in val.split("\n"))
                    if lowest[0] < ONE_LINE_WARN_SPACING:
                        tight.append(lowest)
                cell.element.set("borderFillIDRef", str(bf[(ci, is_head)]))
                cell.element.set("hasMargin", "1")  # needed for cellMargin values to apply
                cm = cell.element.find(f"{HP}cellMargin")
                if cm is not None:
                    for side, mv in zip(("left", "right", "top", "bottom"), fit_cell_margin(fit)):
                        cm.set(side, str(mv))
                if ri < hdr:
                    cell.element.set("header", "1")
        sz = t.element.find(f"{HP}sz")
        if sz is not None:  # if the table height exceeds the sum of row heights, renderers stretch the last row
            sz.set("height", str(total_h + ROW_BASE_H * head + sum(map(self._source_row_h, sources))))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:  # a treat-as-character table follows paragraph alignment, so pos alignment is also set to CENTER to remove interpretation conflicts
            pos.set("horzAlign", "CENTER")
        if tight:
            print(one_line_warning(tight, e.text or rows[0][0], "letter spacing", ONE_LINE_WARN_SPACING))
        regions = merge_regions(vspans, hspans, hdr)
        # the library removes from the grid a column merged into the left cell in every row. kept records the manuscript column numbers of the remaining columns
        kept = kept_columns(regions, nrow, ncol)
        if len(kept) < ncol:
            # when a column is removed, the column numbers of the cells on its right shift left, so regions are merged from the right to keep the column numbers of the remaining regions
            regions = sorted(regions, key=lambda reg: -reg[1])
        for r0, c0, r1, c1 in regions:  # vertical merges (consecutive equal labels, '^' marks), horizontal merges ('<' marks), and rectangular merges where both overlap
            for rr in range(r0, r1 + 1):
                for cc in range(c0, c1 + 1):
                    if (rr, cc) != (r0, c0):
                        t.set_cell_text(head + rr, cc, "")
            t.merge_cells(head + r0, c0, head + r1, c1)
        if len(kept) != t.column_count:   # the case where the library tidies the grid differently. Manuscript column numbers are used as they are
            kept = list(range(ncol))
        elif len(kept) < ncol:
            gone = ", ".join(str(ci + 1) for ci in range(ncol) if ci not in kept)
            print(f"LINT: column(s) {gone} of table '{e.text or rows[0][0]}' are merged into the left cell in every row. Typeset with their widths added to the left column")
        sz_w = t.element.find(f"{HP}sz")
        if sz_w is not None and sz_w.get("width") != str(table_w) and len(kept) == t.column_count:
            # the library sets a lower bound on column width from the margins of single-column cells and widens the table. Before merging every cell is a single-column cell,
            # so even narrow columns used only as parts of merged cells are widened. The specified widths are distributed again after merging
            sz_w.set("width", str(table_w))
            t.set_column_widths(folded_widths(widths, kept))
        # after merging, reset the outer left and right rules by the actual spans (if a merged cell reaches the table edge, that side's rule is left empty)
        for tc in t.element.iter(f"{HP}tc"):
            addr = tc.find(f"{HP}cellAddr")
            span = tc.find(f"{HP}cellSpan")
            if addr is None or span is None:
                continue
            c0 = int(addr.get("colAddr")); r0 = int(addr.get("rowAddr"))
            c1 = c0 + int(span.get("colSpan")) - 1
            if r0 < head or r0 >= head + nrow:
                continue  # unit rows and source rows are transparent (nrow counts rows including the header)
            # convert grid column numbers to manuscript column numbers (the same values when no column was removed)
            c0, c1 = kept[c0], (kept[c1 + 1] - 1 if c1 + 1 < len(kept) else ncol - 1)
            is_head = r0 < head + hdr or (r0 - head, c0) in labels
            fill = HEADER_FILL if is_head else EMPHASIS_FILL if (r0 - head, c0) in strong_cells else None
            sides = edge_sides(c0, c1, ncol)
            kind = diagram_cell_kind(e, r0 - head, c0, rows[r0 - head][c0], hdr)
            if kind:   # box diagram table: box cells get borders on all four sides; empty cells and flow mark cells get no border and no fill
                sides, fill = ([], None) if kind == "gap" else (DIAGRAM_SIDES, HEADER_FILL if kind == "title" else None)
            tc.set("borderFillIDRef", self._border_fill(sides, fill))
        if page_split:  # treat-as-character off, 한/글 divides the table at page boundaries and repeats the header row
            t.element.set("repeatHeader", "1")
            t.element.set("pageBreak", HWPX_PAGE_BREAK[page_split])
            if head:  # 한/글 repeats only the title-cell rows that run from the top of the table, so the unit row is set as title cells too
                for tc in t.element.iter(f"{HP}tc"):
                    addr = tc.find(f"{HP}cellAddr")
                    if addr is not None and addr.get("rowAddr") == "0":
                        tc.set("header", "1")
            if pos is not None:
                pos.set("treatAsChar", "0")
                pos.set("flowWithText", "1")
        if page_split:
            self._long_table_gap()
        self.after_block = True

    def _long_table_gap(self):
        """Empty body-style paragraphs before and after a table with treat-as-character off. A pending page break is applied to the first empty paragraph so that the empty paragraph and the table start a new page together"""
        for _ in range(LONG_TABLE_GAP_LINES):
            self._break_before_block(self.doc.add_paragraph("", **self.refs("body")))

    # ── Figures ────────────────────────────────────────────────────────────
    def image(self, e: Element):
        prepared = prepare_image(e)
        if prepared is None:
            return
        data, fmt, w_mm, h_mm = prepared
        self.gap()
        r = self._centered_refs("fig_pos")
        w_hu, h_hu, table_w = figure_size(e, w_mm, h_mm, self.body_w)
        sources = e.data.get("sources", [])
        if not FIGURE_IN_TABLE:
            pic = self.doc.add_picture(data, fmt, width_mm=w_hu * 25.4 / 7200, height_mm=h_hu * 25.4 / 7200, **r)
            if e.text:
                self.attach_caption(pic, "PICTURE", e.text, "BOTTOM", w_hu)
            for src in sources:
                self.para("source", src)
            self.after_block = True
            return
        # put the figure in a transparent one-column table and set the table to the figure numbering type. The inner figure is excluded from the number count
        t = self.doc.add_table(1 + len(sources), 1, width=table_w, **r)
        self._break_before_block(t.paragraph)
        item = self.doc.media.add_image(data, fmt)
        cell = t.cell(0, 0)
        # the figure cell paragraph takes the body style. The figure position style of the paragraph that holds the table gives the spacing before and after the figure, so the cell carries no paragraph margins
        inner = self._centered_refs("body")
        pic = cell.paragraphs[0].add_picture(item, width=w_hu, height=h_hu, char_pr_id_ref=inner["char_pr_id_ref"])
        img = next((el for el in pic.element.iter() if el.tag.endswith("}img")), None)
        if img is None or not img.get("binaryItemIDRef"):
            sys.exit(f"ERROR: missing figure binary reference ({e.data['path']}). Check the return value of python-hwpx media.add_image")
        pic.element.set("numberingType", "NONE")
        for pe in cell.element.iter(f"{HP}p"):
            pe.set("paraPrIDRef", self._flush_pp(str(inner["para_pr_id_ref"])))
            pe.set("styleIDRef", str(inner["style"]))
        cell.element.set("borderFillIDRef", self._border_fill([]))
        # write the margins used for the table width and the cell height into the cell. The figure size equals the inner cell size even if the library's default table margins change
        cell.element.set("hasMargin", "1")
        cm = cell.element.find(f"{HP}cellMargin")
        if cm is not None:
            cm.set("left", str(CELL_MARGIN[0]))
            cm.set("right", str(CELL_MARGIN[1]))
            cm.set("top", str(FIGURE_CELL_MARGIN_TB))
            cm.set("bottom", str(FIGURE_CELL_MARGIN_TB))
        cell_h = h_hu + 2 * FIGURE_CELL_MARGIN_TB   # the minimum row height is the figure height + the top and bottom figure cell margins. The cell margins give the room inside the cell
        cell.set_size(height=cell_h)
        attached = one_line_attached(e.data.get("fit"))   # kinds of attached rows that take the one-line setting
        for k, src in enumerate(sources):
            self._transparent_row(t, 1 + k, 1, src, "source", "LEFT", e.data.get("fit"), table_w if attached_row_kind(src) in attached else None)
        t.element.set("numberingType", "PICTURE")
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(cell_h + sum(map(self._source_row_h, sources))))
        if e.text:
            self.attach_caption(t, "PICTURE", e.text, FIG_CAPTION_SIDE, table_w)
        self.after_block = True

    @staticmethod
    def _image_mm(data: bytes, fmt: str) -> tuple[float, float]:
        return image_mm(data)

    # ── Run ────────────────────────────────────────────────────────────
    def build(self, elems: list[Element], footnotes: dict, out: str):
        self.check_toc_styles()
        skip = 0
        for idx, e in enumerate(elems):
            if skip:
                skip -= 1
                continue
            if e.kind in ("table", "image"):  # ※, *, and 자료: lines right after are attached as transparent rows at the bottom of the block
                srcs, consumed = [], 0
                for nx in elems[idx + 1:]:
                    if nx.kind in ("note", "source"):
                        srcs.append(row_breaks(source_text(nx.text, self.source_layout)))
                    elif nx.kind == "unit" and e.kind == "table" and not e.data.get("unit"):
                        e.data["unit"] = nx.text  # a unit line written after the table is also pulled up to the unit row above the table
                    else:
                        break
                    consumed += 1
                e.data["sources"] = srcs
                skip = consumed
            if e.kind == "note" and SOURCE_RE.match(e.text):
                e.kind = "source"   # a `※ 출처:` line after body text is a source line too. Body sources are footnotes, so it moves like a `출처:` line
            self.notes.enter(e.kind, e.level)
            self.fit = e.data.get("fit")
            if e.kind == "source":   # a source line after body text moves into a footnote, so its lines are joined
                e.text = " ".join(e.text.split("\n"))
            if e.kind == "heading":
                self.heading(e.level, e.text)
                self.last_para = None   # cut the link so a source line after a heading does not become a footnote of the previous section's paragraph
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                self.last_para = self.para(e.kind, e.text, footnotes)
            elif e.kind == "unit":
                self.para("unit", e.text)
            elif e.kind == "source":  # a source line not attached to a table or figure moves into a footnote of the preceding paragraph
                if self.last_para is not None:
                    self.add_footnote(self.last_para, source_label(e.text)[1])   # the footnote holds the source text without the source label (such as `출처:`), so it matches a `[^n]` footnote of the same source for merging
                else:
                    self.para("note", e.text, footnotes)
            elif e.kind == "table":
                self.table(e)
            elif e.kind == "image":
                self.image(e)
            elif e.kind == "pagebreak":
                self.pending_break = True
        if self.toc or self.cover:
            self._front_matter(self.cover)
        self.set_page_number(self.page_number)
        self.set_header(self.header_spec)
        report = self.doc.validate()
        issues = getattr(report, "issues", [])
        if issues:
            print(f"WARN: {len(issues)} schema validation issues")
            for it in list(issues)[:5]:
                print("   ", it)
        self.note_positions = self.find_note_positions()
        self.doc.save(os.path.abspath(out))
        self.doc.close()


def repair_manifest(path: str) -> int:
    """Compare opf:item of content.hpf with binItem of header.xml and the BinData files, and register what is missing.
    Why: depending on the library version, only the first item gets registered in the manifest when inserting several images,
    and then 한/글 cannot open the other pictures. If everything matches, the file is left untouched."""
    MEDIA = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif",
             "bmp": "image/bmp", "tif": "image/tiff", "tiff": "image/tiff", "svg": "image/svg+xml"}
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        data = {n: z.read(n) for n in names}
    hpf = data["Contents/content.hpf"].decode("utf-8")
    header = data.get("Contents/header.xml", b"").decode("utf-8")
    have = set(re.findall(r'<opf:item[^>]*href="BinData/([^"]+)"', hpf))
    wanted: list[str] = []
    for f in re.findall(r'<hh:binItem[^>]*BinData="([^"]+)"', header):  # priority 1: header.xml binItem
        if f not in wanted:
            wanted.append(f)
    for n in names:  # priority 2: actual BinData files (covers files not in binItem)
        if n.startswith("BinData/") and n.split("/", 1)[1] not in wanted:
            wanted.append(n.split("/", 1)[1])
    missing = [f for f in wanted if f not in have and f"BinData/{f}" in names]
    if not missing:
        return 0
    items = "".join(
        f'<opf:item id="{os.path.splitext(f)[0]}" href="BinData/{f}" '
        f'media-type="{MEDIA.get(os.path.splitext(f)[1].lstrip(".").lower(), "application/octet-stream")}" '
        f'isEmbeded="1"/>' for f in missing)
    hpf = hpf.replace("</opf:manifest>", items + "</opf:manifest>", 1)
    data["Contents/content.hpf"] = hpf.encode("utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo("mimetype"), data["mimetype"], compress_type=zipfile.ZIP_STORED)
        for n in names:
            if n != "mimetype":
                z.writestr(n, data[n])
    return len(missing)


def cmd_build(a):
    profile = PROFILES.get(a.profile) if a.profile in PROFILES else json.loads(pathlib.Path(a.profile).read_text(encoding="utf-8"))
    skeleton = a.skeleton or os.path.join(ASSET_DIR, f"{a.profile}.hwpx")
    if not os.path.exists(skeleton):
        sys.exit(f"ERROR: skeleton not found {skeleton}")
    elems, footnotes = parse_markdown(a.input)
    for msg in lint(elems):
        print("LINT:", msg)
    out = a.output or os.path.splitext(a.input)[0] + ".hwpx"
    b = Builder(skeleton, profile, page_break=a.page_break)
    b.numbered_square = a.numbered_square
    b.source_layout = a.source_layout
    b.toc = a.toc
    b.page_number = a.page_number
    b.toc_scope = parse_toc_scope(a.toc_scope)
    b.cover = dict(kv.split("=", 1) for kv in a.cover.split(";") if "=" in kv) if a.cover else None
    b.header_spec = a.header
    b.merge_mode = a.merge
    b.long_table_mode = a.long_table
    b.build(elems, footnotes, out)
    release_escapes_in_file(out)
    fixed = repair_manifest(out)
    if fixed:
        print(f"WARN: {fixed} images not registered in the manifest were corrected automatically (checking the python-hwpx version is recommended)")
    print(toc_notice(b.toc_items, "hwpx"))
    print(f"OK: {out} (elements {len(elems)}, footnotes {len(footnotes)})")


def toc_notice(toc_items: list[tuple[str, str, str | None]], fmt: str, renderer: str | None = None) -> str:
    """One-line notice about TOC page numbers that build prints. renderer is the renderer (rhwp or soffice) that read the pages of a document with renderer page numbers"""
    if renderer:
        return (f"{len(toc_items)} TOC entries, {len(toc_items)} renderer page numbers ({fmt}, {TOC_PAGE_RENDERERS[renderer]}). "
                "The page numbers are plain text; 한/글 and Word do not recalculate them")
    refs = sum(1 for _, _, name in toc_items if name)
    if not refs:
        return f"{len(toc_items)} TOC entries ({fmt}, no page numbers)" if toc_items else f"no TOC ({fmt})"
    head = f"{len(toc_items)} TOC entries, {refs} bookmarks and page references ({fmt}). Page numbers hold the placeholder '{toc_refs.PLACEHOLDER}';"
    if fmt == "hwpx":
        return f"{head} 한/글 calculates the real pages when it loads the document"
    return f"{head} Word calculates the real pages with Ctrl+A then F9"


# ═══════════════════════════════════════════════════════════════════════
# 4. skeleton: extract an empty template keeping only the style sheet and body section settings from a reference hwpx
# ═══════════════════════════════════════════════════════════════════════
AUTHOR_META_RE = re.compile(r'(<opf:meta name="(creator|lastsaveby|date|CreatedDate|ModifiedDate)"[^>]*>)[^<]*(</opf:meta>)')


def clear_author_metadata(hpf: str) -> str:
    """Empty the author and date metadata in content.hpf, so author details of a reference template or the empty new python-hwpx document do not stay in deliverables"""
    return AUTHOR_META_RE.sub(r"\1\3", hpf)


def cmd_skeleton(a):
    src = zipfile.ZipFile(a.input)
    secs = sorted(n for n in src.namelist() if re.match(r"Contents/section\d+\.xml", n))
    sec_name = f"Contents/section{a.section}.xml" if a.section is not None else secs[-1]
    s = src.read(sec_name).decode("utf-8")
    # Why count depth: when the first paragraph holds a header, footer, or text box, a paragraph end tag inside it comes first, so find the end tag that pairs with the opening tag
    depth = 0
    for tag in re.finditer(r"<hp:p\b[^>]*>|</hp:p>", s):
        depth += -1 if tag.group().startswith("</") else (0 if tag.group().endswith("/>") else 1)
        if depth == 0:
            break
    first = s[: tag.end()]
    first = re.sub(r"<hp:t\b[^>]*>.*?</hp:t>", "<hp:t/>", first, flags=re.S)
    first = re.sub(r"<hp:t\b[^>]*/>", "<hp:t/>", first)
    first = re.sub(r'(<hp:p\b[^>]*?)paraPrIDRef="\d+"', r'\1paraPrIDRef="0"', first, count=1)
    first = re.sub(r'(<hp:p\b[^>]*?)pageBreak="1"', r'\1pageBreak="0"', first, count=1)
    hpf = src.read("Contents/content.hpf").decode("utf-8")
    hpf = re.sub(r'<opf:item id="section[1-9]\d*"[^>]*/>', "", hpf)
    hpf = re.sub(r'<opf:itemref idref="section[1-9]\d*"[^>]*/>', "", hpf)
    hpf = re.sub(r'<opf:item [^>]*href="BinData/[^"]*"[^>]*/>', "", hpf)
    hpf = clear_author_metadata(hpf)
    with zipfile.ZipFile(a.output, "w", zipfile.ZIP_DEFLATED) as z:
        for it in src.infolist():
            n = it.filename
            if n.startswith("BinData/") or re.match(r"Contents/section[1-9]", n) or n == "Preview/PrvImage.png":
                continue
            data = src.read(n)
            if n == "Contents/section0.xml":
                data = (first + "</hs:sec>").encode("utf-8")
            elif n == "Preview/PrvText.txt":
                data = b""  # remove the original preview text
            elif n == "Contents/content.hpf":
                data = hpf.encode("utf-8")
            elif n == "Contents/header.xml":
                data = re.sub(rb'secCnt="\d+"', b'secCnt="1"', data)
            if n == "mimetype":
                z.writestr(zipfile.ZipInfo("mimetype"), data, compress_type=zipfile.ZIP_STORED)
            else:
                z.writestr(it, data)
    doc = hwpx_document_class().open(os.path.abspath(a.output))
    names = [s.name for s in doc.styles.values()]
    bullets = {bid: b.char for bid, b in doc.styles.bullets.items()} if hasattr(doc.styles, "bullets") else {}
    doc.close()
    profile = {"numbering": "manual", "chapter_format": "제{n}장 {t}"}
    guess = {"chapter": ("장 제목", "장"), "section": ("절 제목", "1.1", "절"), "subsection": ("1.1.1",), "ganada": ("가.", "가. 제목"),
             "square": ("□", "□ 내용"), "circle": ("❍ 내용1", "◦ 내용", "○"), "dash": ("- 내용2", "- 내용"),
             "dot": ("․ 내용3", "․ 내용"), "note": ("※ 내용4", "* 내용"), "table_pos": ("표위치", "표 위치"),
             "table_cell": ("표내용", "표 내용"), "table_cell_left": ("표내용(양쪽정렬)", "표내용", "표 내용"),
             "table_title": ("표 제목",), "unit": ("표,그림의 단위", "표 제목"), "source": ("표.그림의 자료및주", "출처", "* 내용"),
             "fig_pos": ("그림위치",), "fig_title": ("그림 제목",), "body": ("바탕글",)}
    for role, cands in guess.items():
        profile[role] = next((c for c in cands if c in names), None)
    prof_path = os.path.splitext(a.output)[0] + ".profile.json"
    pathlib.Path(prof_path).write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {a.output} ({os.path.getsize(a.output)} bytes, section {sec_name})")
    print("Styles:", names)
    print("Bullets:", bullets)
    print(f"Draft profile: {prof_path}: set style names directly for None entries, then pass it with build --profile")


# ═══════════════════════════════════════════════════════════════════════
# 5. export / fill / render / check
# ═══════════════════════════════════════════════════════════════════════
ROLE_MD = {"chapter": "# ", "section": "## ", "subsection": "### ", "ganada": "#### ", "square": "□ ",
           "circle": "- ", "dash": "    + ", "dot": "        + ", "note": "※ ", "source": "> ",
           "table_title": "<표> ", "fig_title": "[그림] "}  # the source role uses the "> " prefix
LEADING_MARK_RE = re.compile(r"^(제\s*\d+\s*장|\d+(?:\.\d+)*\.?|[가-힣]\.|[□■○❍◦ㅇ\-ㆍ·※*]|<표[^>]*>|\[그림[^\]]*\])\s*")


def guess_role(text: str) -> str | None:
    """Role estimation for documents without style names (symbols typed by hand)."""
    for pat, role in ((r"^제\s*\d+\s*장\b", "chapter"), (r"^\d+\.\d+\.\d+\s", "subsection"), (r"^\d+\.\d+\s", "section"),
                      (r"^[가-힣]\.\s", "ganada"), (r"^[□■]", "square"), (r"^[○❍◦ㅇ]", "circle"),
                      (r"^-\s", "dash"), (r"^[ㆍ·•]", "dot"), (r"^[※*]", "note"), (r"^(자료|출처)\s*[:：]", "source"),
                      (r"^<표", "table_title"), (r"^\[그림", "fig_title")):
        if re.match(pat, text):
            return role
    return None


SYMBOL_ROLE = {"□": "square", "■": "square", "○": "circle", "❍": "circle", "◦": "circle", "ㅇ": "circle",
               "-": "dash", "\u00ad": "dash", "ㆍ": "dot", "·": "dot", "․": "dot", "※": "note", "*": "note"}
TEXT_ROLE_RE = [(re.compile(r"^제\s*\d+\s*장\s"), "chapter"), (re.compile(r"^\d+\.\d+\.\d+\s"), "subsection"),
                (re.compile(r"^\d+\.\d+\s"), "section"), (re.compile(r"^[가-힣]\.\s"), "ganada"),
                (re.compile(r"^[<＜]\s*표"), "table_title"), (re.compile(r"^\[\s*그림"), "fig_title"),
                (re.compile(r"^(자료|출처)\s*[:：]"), "source")]


def _guess_role(text: str, bullet_char: str | None) -> str | None:
    """For documents whose style names differ from the norms (reference reports): estimate the level by bullet character → leading symbol → number pattern, in that order."""
    if bullet_char and bullet_char in SYMBOL_ROLE:
        return SYMBOL_ROLE[bullet_char]
    if text and text[0] in SYMBOL_ROLE and (len(text) == 1 or text[1] == " "):
        return SYMBOL_ROLE[text[0]]
    for rx, role in TEXT_ROLE_RE:
        if rx.match(text):
            return role
    return None


def export_hierarchy(doc, profile: dict, image_dir: str | None) -> str:
    """After reverse-mapping style names, estimate the rest by symbol and number patterns and restore Markdown following the hierarchy norms (for round trips of re-edit and build)."""
    rev = {v: k for k, v in profile.items() if isinstance(v, str) and k in ROLE_MD}
    names = {sid: st.name for sid, st in doc.styles.items()}
    HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
    hx = doc.parts.headers[0].element
    bullet_char = {b.get("id"): b.get("char") for b in hx.iter(f"{HH}bullet")}
    pp_bullet = {}
    for pp in hx.iter(f"{HH}paraPr"):
        hd = pp.find(f"{HH}heading")
        if hd is not None and hd.get("type") == "BULLET":
            pp_bullet[pp.get("id")] = bullet_char.get(hd.get("idRef"))
    images = {it.item_id: it for it in doc.media.images}
    out, img_n = [], 0
    if image_dir:
        os.makedirs(image_dir, exist_ok=True)
    for sec in doc.sections:
        for p in sec.paragraphs:
            pics = list(p.element.iter(f"{HP}pic"))
            if pics and image_dir:
                for pic in pics:
                    ref = next((x for x in pic.iter() if x.tag.endswith("}img")), None)
                    item = images.get(ref.get("binaryItemIDRef")) if ref is not None else None
                    if item is None:
                        continue
                    img_n += 1
                    fn = f"img{img_n:03d}.{item.format}"
                    pathlib.Path(os.path.join(image_dir, fn)).write_bytes(doc.package.read(item.href))
                    out.append(f"![]({os.path.basename(image_dir)}/{fn})")
            if p.tables:
                for t in p.tables:
                    grid, seen = [], set()
                    for row in t.cell_map:  # merged cells hold content only at the first position, the rest are empty
                        line = []
                        for pos in row:
                            key = id(pos.cell.element)
                            line.append("" if key in seen else pos.cell.text.replace("\n", "<br>"))
                            seen.add(key)
                        grid.append(line)
                    cap = t.caption.text.strip() if getattr(t, "caption", None) else ""
                    if cap:
                        out.append("<표> " + LEADING_MARK_RE.sub("", cap))
                    out.append("| " + " | ".join(grid[0]) + " |")
                    out.append("|" + "---|" * len(grid[0]))
                    out.extend("| " + " | ".join(r) + " |" for r in grid[1:])
                    out.append("")
                continue
            text = p.text.strip()
            if not text:
                continue
            role = rev.get(names.get(str(p.style_id_ref), ""), None) or guess_role(text)
            if role:
                out.append(ROLE_MD[role] + LEADING_MARK_RE.sub("", text))
            else:
                out.append(text)
    return "\n".join(out) + "\n"


def cmd_export(a):
    doc = hwpx_document_class().open(os.path.abspath(a.input))
    if a.profile:
        profile = PROFILES.get(a.profile) if a.profile in PROFILES else json.loads(pathlib.Path(a.profile).read_text(encoding="utf-8"))
        md = export_hierarchy(doc, profile, a.image_dir)
        out = a.output or os.path.splitext(a.input)[0] + ".md"
        pathlib.Path(out).write_text(md, encoding="utf-8")
        print(f"OK: {out} ({len(md)} characters, levels restored)")
        return
    kw = {"image_dir": a.image_dir, "image_ref_prefix": os.path.basename(a.image_dir) + "/"} if a.image_dir else {}
    md = hwpx_automation("markdown").to_markdown(doc, rich=True, detect_headings=True, **kw)
    out = a.output or os.path.splitext(a.input)[0] + ".md"
    pathlib.Path(out).write_text(md, encoding="utf-8")
    print(f"OK: {out} ({len(md)} characters)")


def cmd_fill(a):
    spec = json.loads(pathlib.Path(a.mapping).read_text(encoding="utf-8"))
    doc = hwpx_document_class().open(os.path.abspath(a.input))
    total = 0
    for old, new in spec.get("replace", {}).items():
        total += doc.text.replace(old, new) or 0
    if spec.get("cells"):  # fill table cells by "label > right" paths
        res = hwpx_automation("forms").fill_by_path(doc, spec["cells"])
        print(f"Table cells: applied {res['applied_count']} failed {res['failed_count']}")
    doc.save(os.path.abspath(a.output or a.input))
    print(f"OK: text substitutions {total} → {a.output or a.input}")


def find_rhwp() -> str | None:
    # folders where cargo install puts executables. Finds an rhwp installed with cargo even in execution environments whose PATH lacks these folders
    cargo_bins = [os.path.join(root, "bin") for root in (os.environ.get("CARGO_INSTALL_ROOT"), os.environ.get("CARGO_HOME"),
                                                          os.path.expanduser("~/.cargo")) if root]
    for cand in (os.path.join(SCRIPT_DIR, "rhwp", "rhwp"), os.path.join(SCRIPT_DIR, "rhwp", "rhwp.exe"),
                 shutil.which("rhwp"), os.path.expanduser("~/.local/bin/rhwp"),
                 *(os.path.join(folder, name) for folder in cargo_bins for name in ("rhwp", "rhwp.exe"))):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def rhwp_supports(rhwp: str, command: str, flag: str | None = None) -> bool:
    """Check that commands and flags exist from the help output. The command names in this script date from when it was written, so they are compared with the installed version."""
    res = subprocess.run([rhwp, command, "--help"], capture_output=True, text=True)
    text = res.stdout + res.stderr
    if res.returncode != 0 and "Usage" not in text and "사용법" not in text:
        return False
    return flag is None or flag in text


def writable_dir(path: str) -> str:
    """Directory for outputs. If next to the original is read-only (/mnt/skills, uploads), use the current working directory."""
    d = os.path.dirname(os.path.abspath(path))
    return d if os.access(d, os.W_OK) else os.getcwd()


def render_copy(src: str, strip_newnum: bool = False) -> str:
    """Review-only copy. Holds only substitutions that work around approximate renderer limits. The delivered file is unchanged.
    - soft hyphen bullets → hyphens (approximate renderers do not draw them)
    - strip_newnum: remove newNum controls in the middle of the body (H2Orestart only. Conversion fails on newNum outside the first paragraph)"""
    work = os.path.join(writable_dir(src), "_render_copy.hwpx")  # ASCII file name (avoids an H2Orestart locale problem)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(work, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            d = zin.read(it.filename)
            if it.filename.startswith("Contents/section") and it.filename.endswith(".xml"):
                t = d.decode("utf-8").replace("\u00ad", "-")
                if strip_newnum:
                    t = re.sub(r'<hp:run charPrIDRef="\d+"><hp:ctrl><hp:newNum[^>]*/></hp:ctrl></hp:run>', "", t)
                d = t.encode("utf-8")
            if it.filename == "mimetype":
                zout.writestr(zipfile.ZipInfo("mimetype"), d, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(it.filename, d)
    return work


def find_soffice() -> str | None:
    return shutil.which("soffice") or shutil.which("libreoffice")


def resolve_engine(engine: str, rhwp_opt: str | None) -> str:
    rhwp = rhwp_opt or find_rhwp()
    if engine == "auto":
        return "rhwp" if rhwp else ("soffice" if find_soffice() else "")
    return engine


def to_pdf(src: str, pdf: str, engine: str, rhwp_opt: str | None, png_mode: bool = False,
           soffice_export: str = SOFFICE_PDF_EXPORT) -> str:
    """hwpx → PDF. engine: rhwp | soffice (auto is settled beforehand by resolve_engine). Returns the name of the engine used.
    png_mode: on the rhwp route, write a PDF that holds the page PNG output in page order. soffice_export: the LibreOffice export filter with its options."""
    rhwp = rhwp_opt or find_rhwp()
    soffice = find_soffice()
    engine = resolve_engine(engine, rhwp_opt)
    if engine == "rhwp":
        if not rhwp:
            sys.exit("ERROR: rhwp not available: obtain it with the procedure in the SKILL.md Preparation section, then pass --rhwp path or place it in scripts/rhwp/")
        if png_mode:
            png_dir = tempfile.mkdtemp(prefix="rhwp-png-")
            try:
                png_pages_to_pdf(rhwp_png_pages(rhwp, src, png_dir), pdf)
            finally:
                shutil.rmtree(png_dir, ignore_errors=True)
            return ENGINE_RHWP_PNG
        if not rhwp_supports(rhwp, "export-pdf"):
            sys.exit("ERROR: this rhwp version has no export-pdf command: find the PDF output command in `rhwp --help` and run it manually")
        cmd = [rhwp, "export-pdf", src, "-o", pdf]
        if rhwp_supports(rhwp, "export-pdf", "--text-as-paths"):
            cmd.append("--text-as-paths")
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(pdf):
            sys.exit(f"ERROR: rhwp conversion failed (may signal a document defect): {(res.stderr or res.stdout)[-400:]}")
        return ENGINE_RHWP
    if engine == "soffice":
        if not soffice:
            sys.exit("ERROR: LibreOffice not available: see the fallback installation procedure in the SKILL.md Preparation section")
        outdir = os.path.join(writable_dir(src), "_lo_out")
        shutil.rmtree(outdir, ignore_errors=True)
        env = {**os.environ, "LANG": os.environ.get("LANG") or "C.UTF-8"}
        # a separate profile per call: a fixed profile causes lock conflicts with other typesetting sessions running at the same time
        profile = tempfile.mkdtemp(prefix="lo-profile-")
        if src.lower().endswith(".docx") and toc_refs.docx_has_odd_sections(src):
            # keep the blank pages before odd-page sections in the PDF. Why: the default export of LibreOffice leaves out automatically inserted blank pages
            soffice_export = (f"{soffice_export[:-1]},{SOFFICE_PDF_KEEP_BLANK}}}" if soffice_export.endswith("}")
                              else f"{soffice_export}:{{{SOFFICE_PDF_KEEP_BLANK}}}")
        cmd = [soffice, f"-env:UserInstallation={pathlib.Path(profile).as_uri()}", "--headless",
               "--convert-to", soffice_export, "--outdir", outdir, src]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
        finally:
            shutil.rmtree(profile, ignore_errors=True)
        made = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + ".pdf")
        is_hwpx = src.lower().endswith(".hwpx")
        if not os.path.exists(made):
            sys.exit(("ERROR: LibreOffice (H2Orestart) conversion failed: the H2Orestart extension is not installed, or it signals a document defect (element order, reference ID): "
                      if is_hwpx else "ERROR: LibreOffice conversion failed (may signal a document defect): ") + (res.stdout + res.stderr)[-300:])
        shutil.move(made, pdf)
        shutil.rmtree(outdir, ignore_errors=True)
        return "soffice(H2Orestart)" if is_hwpx else "soffice"
    sys.exit("ERROR: no renderer: obtain rhwp or LibreOffice+H2Orestart and rerun (SKILL.md Preparation section)")


PAGE_PNG_RE = re.compile(r"p-\d+\.png")   # pdftoppm page PNG name (prefix p). What render deletes and counts

# ── PNG mode (build the PDF from the page PNG output of rhwp) ────────────────
# The command and options below are the names at the time of writing. If they differ from `rhwp --help` of the installed version, replace only the values
RHWP_PNG_COMMAND = "export-png"     # write one PNG per page
RHWP_PNG_DPI_FLAG = "--dpi"
RHWP_PNG_JSON_FLAG = "--json"       # print the list of page PNG paths to stdout as JSON
PNG_MODE_DPI = 200                  # resolution of the page images in the PDF. The level needed to read printed text
PNG_MODE_JPEG_QUALITY = 95          # Pillow stores RGB page images in a PDF as JPEG. A value that reduces compression marks at glyph edges
ENGINE_RHWP = "rhwp"
ENGINE_RHWP_PNG = "rhwp-png"        # engine label of a result rendered in PNG mode


def _natural_key(name: str) -> list:
    """Sort key that compares the digits in a file name as numbers. Keeps the page order when page numbers differ in width"""
    return [int(token) if token.isdigit() else token for token in re.split(r"(\d+)", name)]


def rhwp_png_pages(rhwp: str, src: str, outdir: str) -> list[str]:
    """Run the page PNG output command of rhwp and return the PNG paths in page order."""
    cmd = [rhwp, RHWP_PNG_COMMAND, src, "-o", outdir]
    if rhwp_supports(rhwp, RHWP_PNG_COMMAND, RHWP_PNG_DPI_FLAG):
        cmd += [RHWP_PNG_DPI_FLAG, str(PNG_MODE_DPI)]
    if rhwp_supports(rhwp, RHWP_PNG_COMMAND, RHWP_PNG_JSON_FLAG):
        cmd.append(RHWP_PNG_JSON_FLAG)
    res = subprocess.run(cmd, capture_output=True, text=True)
    pages = sorted((os.path.join(outdir, f) for f in os.listdir(outdir) if f.lower().endswith(".png")),
                   key=lambda path: _natural_key(os.path.basename(path)))
    if res.returncode != 0 or not pages:
        sys.exit("ERROR: rhwp page PNG output failed: the executable may be built without the page PNG output feature. "
                 f"Obtain an executable that has the feature per the PNG mode item of the SKILL.md Preparation section: {(res.stderr or res.stdout)[-400:]}")
    try:   # Use the order of the output list (JSON) when it carries page numbers. For a version with another list format, use the number order of the file names
        listed = [os.path.join(outdir, os.path.basename(page["path"]))
                  for page in sorted(json.loads(res.stdout)["pages"], key=lambda page: page["page"])]
        if listed and all(os.path.exists(path) for path in listed):
            pages = listed
    except (ValueError, KeyError, TypeError):
        pass
    return pages


def png_pages_to_pdf(pages: list[str], pdf: str) -> None:
    """Save a PDF that holds the page PNGs in page order, one per page. The page size follows the resolution recorded in the PNG."""
    try:
        from PIL import Image
    except ImportError:
        sys.exit("ERROR: pillow is not installed: PNG mode needs it to build the PDF. Install the dependencies in the SKILL.md Preparation section and retry")
    dpi = float(PNG_MODE_DPI)
    for index, path in enumerate(pages):
        with Image.open(path) as im:
            dpi = float(im.info.get("dpi", (dpi,))[0] or dpi)
            rgba = im.convert("RGBA")
        sheet = Image.new("RGB", rgba.size, "white")   # fill the transparent background with white paper. JPEG storage in a PDF cannot hold transparency
        sheet.paste(rgba, mask=rgba.getchannel("A"))
        # Why: append page by page to the file so that a long document uses the memory of one page
        sheet.save(pdf, "PDF", append=index > 0, resolution=dpi, quality=PNG_MODE_JPEG_QUALITY)


# ── Row placement check of split tables ────────────────────────────────────
RHWP_PAGES_COMMAND = "dump-pages"   # list the paragraphs and table rows placed on each page
RHWP_PAGES_JSON_FLAG = "--json"
BORDER_TAGS = tuple(f"{HH}{side}Border" for side in ("left", "right", "top", "bottom"))
TABLE_BREAK_SKIPPED = (f"INFO: could not read the page layout output of rhwp {RHWP_PAGES_COMMAND}; the row placement check of split tables is skipped. "
                       "Check the page PNGs for pages that hold only header rows or only source rows")


def table_row_groups(path: str) -> dict[tuple[int, int], tuple[int, int, int, str]]:
    """For each table of the document: (section index, paragraph index) → the value of row_groups"""
    import lxml.etree as ET
    groups = {}
    with zipfile.ZipFile(path) as z:
        fills = ET.fromstring(z.read("Contents/header.xml")).iter(f"{HH}borderFill")
        borderless = {bf.get("id") for bf in fills
                      if [b.get("type") for b in bf if b.tag in BORDER_TAGS] == ["NONE"] * len(BORDER_TAGS)}
        sections = sorted((n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
                          key=lambda n: int(re.search(r"\d+", n).group()))
        for si, name in enumerate(sections):
            for pi, para in enumerate(ET.fromstring(z.read(name)).findall(f"{HP}p")):
                tbl = para.find(f"{HP}run/{HP}tbl")
                if tbl is not None:
                    groups[(si, pi)] = row_groups(tbl, borderless)
    return groups


def row_groups(tbl, borderless: set[str]) -> tuple[int, int, int, str]:
    """(row count, index of the first body row, index of the first source row, caption text) of a table.
    A unit row or a source row is a row made of one merged cell without borders, and a header row is a row made of header cells only"""
    rows = [row.findall(f"{HP}tc") for row in tbl.findall(f"{HP}tr")]
    spans = [cells[0].find(f"{HP}cellSpan") if len(cells) == 1 else None for cells in rows]
    clear = [span is not None and span.get("colSpan") == tbl.get("colCnt") and cells[0].get("borderFillIDRef") in borderless
             for cells, span in zip(rows, spans)]
    head = [all(tc.get("header") == "1" for tc in cells) for cells in rows]
    first_body = next((i for i in range(len(rows)) if not (clear[i] or head[i])), len(rows))
    first_source = len(rows)
    while first_source > first_body and clear[first_source - 1]:
        first_source -= 1
    caption = tbl.find(f"{HP}caption")
    title = "".join(t.text or "" for t in caption.iter(f"{HP}t")) if caption is not None else ""
    return len(rows), first_body, first_source, title


# ── Page reading for the same-page footnote cleanup ────────────────────────────────────────────────
PAGE_DEDUPE_NO_RHWP_PAGES = f"no page layout output from rhwp {RHWP_PAGES_COMMAND}"
PAGE_DEDUPE_NO_DOCX_PAGES = "LibreOffice and poppler could not report the bookmark pages"


def hwpx_paragraph_pages(path: str, rhwp: str) -> dict[tuple[int, int], list[int]] | None:
    """(section index, paragraph index) → page indexes the paragraph is placed on (ascending). Based on the rhwp page layout. None when the page layout output cannot be read"""
    if not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    placed: dict[tuple[int, int], set[int]] = {}
    try:
        for page in json.loads(res.stdout)["pages"]:
            for column in page["columns"]:
                for item in column["items"]:
                    placed.setdefault((page["section"], item["paraIndex"]), set()).add(page["pageIndex"])
    except (json.JSONDecodeError, KeyError, TypeError):
        return None
    return {key: sorted(pages) for key, pages in placed.items()}


def hwpx_note_pages(path: str, positions: list[tuple[int, int, bool]]) -> list[int | None] | None:
    """Page index of each footnote citation position (section index, paragraph index, at paragraph end). None for a citation whose page could not be read.
    None instead of the list when the page layout output is not available.
    Why the XML is compared with the page layout output: page boundaries are a result of the layout engine and are not in the XML the writer produces"""
    rhwp = find_rhwp()
    placed = hwpx_paragraph_pages(path, rhwp) if rhwp else None
    if placed is None:
        return None
    pages = []
    for section, paragraph, tail in positions:
        on = placed.get((section, paragraph), [])
        # in a paragraph that spans two pages, only a citation at the paragraph end is read as the last page. A citation in the middle has no known line position and is not read
        pages.append(on[0] if len(on) == 1 else on[-1] if on and tail else None)
    return pages


def hwpx_binding_pages(path: str, positions: dict[str, tuple[int, int]]) -> dict[str, int] | None:
    """Page lookup of binding page alignment: unit name → index of the first page that holds the first paragraph of the unit (from 0 over the whole document). Based on the rhwp page layout.
    None when the page layout output is unavailable or a paragraph has no page"""
    rhwp = find_rhwp()
    placed = hwpx_paragraph_pages(path, rhwp) if rhwp else None
    if placed is None or any(position not in placed for position in positions.values()):
        return None
    return {key: placed[position][0] for key, position in positions.items()}


def docx_note_pages(path: str, count: int) -> list[int | None] | None:
    """Page of the bookmark of each citation index (0 up to count) in a docx that holds the page-reading bookmarks. None for a citation whose bookmark was not found.
    LibreOffice exports the bookmarks as PDF destinations and poppler lists the page of each destination. None instead of the list when the conversion or the listing is not possible"""
    lister = shutil.which(PDF_DESTS_COMMAND[0])
    if not find_soffice() or not lister:
        return None
    work = tempfile.mkdtemp(prefix="note_pages_")
    try:
        probe = shutil.copy(path, os.path.join(work, "probe.docx"))   # keeps the conversion folder outside the delivery folder
        pdf = os.path.join(work, "probe.pdf")
        try:
            to_pdf(probe, pdf, "soffice", None, soffice_export=SOFFICE_PDF_EXPORT_DESTS)
        except SystemExit:   # a failed conversion is returned as unreadable pages so typesetting goes on without the cleanup
            return None
        listing = subprocess.run([lister, *PDF_DESTS_COMMAND[1:], pdf], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    name = re.escape(NOTE_PROBE_BOOKMARK.format(n="0")).replace("0", r"(\d+)")
    found = {int(m.group(2)): int(m.group(1)) for m in re.finditer(rf'^\s*(\d+)\s.*"{name}"\s*$', listing, re.M)}
    if count and not found:   # a version without the destination export or the destination listing
        return None
    return [found.get(index) for index in range(count)]


# ── Page lookup of the TOC page number method (build --toc-pages rhwp|soffice) ───
FRONT_SECTION = 0   # index of the front section that holds the cover and the TOC. In a document with a TOC the body starts in the next section
TOC_PAGES_NO_HWPX_MARKS = "LibreOffice (H2Orestart) and poppler could not report the marker pages"


def toc_pages(path: str, engine: str) -> tuple[dict[str, int] | None, str]:
    """TOC bookmark name → page number counted from the first page of the body section as 1, read from a document typeset with the bookmark method
    None when no lookup means is available. The second value is the reason to report when the pages could not be read
    engine is rhwp or soffice; a docx supports soffice only"""
    if path.lower().endswith(".docx"):
        return docx_toc_pages(path), PAGE_DEDUPE_NO_DOCX_PAGES
    if engine == "rhwp":
        return hwpx_toc_pages_rhwp(path), PAGE_DEDUPE_NO_RHWP_PAGES
    return hwpx_toc_pages_soffice(path), TOC_PAGES_NO_HWPX_MARKS


def hwpx_toc_pages_rhwp(path: str) -> dict[str, int] | None:
    """Reads the pages of the bookmarks from the rhwp page layout output. A bookmark in paragraph text uses the first page of a line item,
    a bookmark inside a table or band the first page of an object item
    Why item kinds are told apart: a paragraph that holds only an object can leave a line item on the previous page when the object moves to the next page
    The page count before the body is the number of pages in the first section (cover and TOC). A divider page hides its page number and still counts as a page"""
    rhwp = find_rhwp()
    if not rhwp or not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    first_page: dict[tuple[int, int, bool], int] = {}   # (section index, paragraph index, object item) → index of the first page it sits on
    try:
        pages = json.loads(res.stdout)["pages"]
        for page in pages:
            for column in page["columns"]:
                for item in column["items"]:
                    if item.get("isEndnote"):
                        continue
                    place = (page["section"], item["paraIndex"], item["kind"] not in PAGE_ITEM_PARAGRAPH_KINDS)
                    first_page[place] = min(first_page.get(place, page["pageIndex"]), page["pageIndex"])
        front_pages = sum(page["section"] == FRONT_SECTION for page in pages)
    except (json.JSONDecodeError, KeyError, TypeError):
        return None
    places = toc_refs.hwpx_bookmark_places(path)
    return {name: first_page[place] + 1 - front_pages for name, place in places.items() if place in first_page}


def hwpx_toc_pages_soffice(path: str) -> dict[str, int] | None:
    """Converts a lookup copy with marker text to PDF with LibreOffice (H2Orestart) and reads the pages of the markers from the PDF text
    Why marker text: H2Orestart does not carry hwpx bookmarks into the PDF"""
    reader = shutil.which(PDF_TEXT_COMMAND[0])
    if not find_soffice() or not reader:
        return None
    work = tempfile.mkdtemp(prefix="toc_pages_")
    try:
        probe, pdf = os.path.join(work, "probe.hwpx"), os.path.join(work, "probe.pdf")
        names = toc_refs.hwpx_probe_copy(path, probe)
        try:
            to_pdf(render_copy(probe, strip_newnum=True), pdf, "soffice", None)
        except SystemExit:   # a failed conversion is returned as unreadable so that typesetting goes on with the bookmark method
            return None
        text = subprocess.run([reader, *PDF_TEXT_COMMAND[1:], pdf, "-"], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return toc_refs.body_page_numbers(names, toc_refs.mark_pages(text.split(PDF_PAGE_SEPARATOR)))


def docx_toc_pages(path: str) -> dict[str, int] | None:
    """Converts a lookup copy with renamed bookmarks to PDF with LibreOffice and reads the pages of the bookmarks from the PDF destinations
    The page count before the body is the page of the first section break paragraph of the document (with dividers the body spans several sections).
    None for versions that support neither the destination export nor the destination listing"""
    lister = shutil.which(PDF_DESTS_COMMAND[0])
    if not find_soffice() or not lister:
        return None
    work = tempfile.mkdtemp(prefix="toc_pages_")
    try:
        probe, pdf = os.path.join(work, "probe.docx"), os.path.join(work, "probe.pdf")
        names = toc_refs.docx_probe_copy(path, probe)
        try:
            to_pdf(probe, pdf, "soffice", None, soffice_export=SOFFICE_PDF_EXPORT_DESTS)
        except SystemExit:   # a failed conversion is returned as unreadable so that typesetting goes on with the bookmark method
            return None
        listing = subprocess.run([lister, *PDF_DESTS_COMMAND[1:], pdf], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    pages = toc_refs.dest_pages(listing)
    return toc_refs.body_page_numbers(names, pages, odd_start=toc_refs.docx_has_odd_sections(path)) if pages else None


def table_break_warnings(path: str, rhwp: str) -> list[str]:
    """Lines that report, for tables split at a page boundary, the pages that hold only the unit row and header rows or only source rows without a body row. Based on the page layout of rhwp.
    Why: hwpx has no property that keeps a row on the page of the next row, so typesetting cannot prevent this and only the render result shows it"""
    if not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return [TABLE_BREAK_SKIPPED]
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    groups = table_row_groups(path)
    lines = []
    try:
        for page in json.loads(res.stdout)["pages"]:
            for column in page["columns"]:
                for item in column["items"]:
                    n_rows, first_body, first_source, title = groups.get((page["section"], item["paraIndex"]), (0, 0, 0, ""))
                    if item["kind"] != "partialTable" or n_rows != item["table"]["rowCount"]:
                        continue   # tables that are not split and tables not found in the document structure are outside the check
                    where = f"WARN: table '{title}' has no body row on page {page['pageIndex'] + 1}, only"
                    if item["endRow"] <= first_body:
                        lines.append(f"{where} header rows (unit row included). Adjust the layout so that the header rows share a page with the first body row (cell fitting in the Typesetting section of SKILL.md)")
                    elif item["startRow"] >= first_source:
                        lines.append(f"{where} source rows (※ note rows included). Adjust the layout so that the source rows share a page with the last body row (cell fitting in the Typesetting section of SKILL.md)")
    except (json.JSONDecodeError, KeyError, TypeError):
        return [TABLE_BREAK_SKIPPED]
    return lines


# ── Page-end title check ─────────────────────────────────────────────────
PAGE_END_TITLE_CHARS = 30   # upper limit of the characters of a title text shown in a report line
# Elements in a paragraph run that are not objects (text, section settings, control marks). Any other element is an object such as a table or a figure
NON_OBJECT_RUN_TAGS = tuple(f"{HP}{name}" for name in ("t", "secPr", "ctrl"))
# Item kinds in the rhwp page layout output that stand for lines of a paragraph. Any other kind (table, partialTable and so on) is the place of an object
PAGE_ITEM_FULL_PARAGRAPH = "fullParagraph"
PAGE_ITEM_PARTIAL_PARAGRAPH = "partialParagraph"
PAGE_ITEM_PARAGRAPH_KINDS = (PAGE_ITEM_FULL_PARAGRAPH, PAGE_ITEM_PARTIAL_PARAGRAPH)
PAGE_END_TITLE_SKIPPED = (f"INFO: could not read the page layout output of rhwp {RHWP_PAGES_COMMAND}; the page-end title check is skipped. "
                          "Check the page PNGs for bands, titles and □ placed at the end of a page")


class BodyParagraph(NamedTuple):
    """Values the page-end title check reads from a body paragraph"""
    keep_next: bool    # the keep-with-next setting
    forced_break: bool   # a page break or a column break set by the manuscript
    own_text: str      # text of the paragraph itself (without the text inside objects the paragraph holds)
    has_object: bool   # the paragraph holds an object such as a table or a figure
    text_box: bool     # the paragraph holds a one-cell table with text only (a summary box). A box holds content, so it is not a title
    text: str          # text including the text inside objects
    unset_title: bool = False   # heading style paragraph with the keep-with-next setting turned off (build --keep-next off)
    widow: bool = False         # widow and orphan control (build --widow-orphan)


UNKNOWN_PARAGRAPH = BodyParagraph(False, False, "?", False, False, "")   # an item not found in the document structure counts as body text


def run_text(para) -> str:
    """Text in the runs of the paragraph itself"""
    return "".join("".join(t.itertext()) for t in para.findall(f"{HP}run/{HP}t")).strip()


def is_text_box(para) -> bool:
    """Whether the only object of the paragraph is a one-cell table with text only (a summary box). A band is a table of several cells, and a figure table holds a picture object in its cell"""
    objects = [child for run in para.findall(f"{HP}run") for child in run if child.tag not in NON_OBJECT_RUN_TAGS]
    if len(objects) != 1 or objects[0].tag != f"{HP}tbl" or len(objects[0].findall(f".//{HP}tc")) != 1:
        return False
    return all(child.tag in NON_OBJECT_RUN_TAGS for run in objects[0].iter(f"{HP}run") for child in run)


def body_paragraphs(path: str) -> dict[tuple[int, int], BodyParagraph]:
    """For each body paragraph of the document: (section index, paragraph index) → BodyParagraph"""
    import lxml.etree as ET
    paras = {}
    with zipfile.ZipFile(path) as z:
        keep, widow = set(), set()
        header = ET.fromstring(z.read("Contents/header.xml"))
        for para_pr in header.iter(f"{HH}paraPr"):
            setting = para_pr.find(f".//{HH}breakSetting")
            if setting is not None and setting.get("keepWithNext") == "1":
                keep.add(para_pr.get("id"))
            if setting is not None and setting.get("widowOrphan") == "1":
                widow.add(para_pr.get("id"))
        # Numbers of the heading styles that carry the keep-with-next setting in the default template. The basis for finding heading paragraphs in a document with the setting turned off
        title_styles = {st.get("id") for st in header.iter(f"{HH}style") if st.get("name") in KEEP_NEXT_STYLE_NAMES}
        sections = sorted((n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
                          key=lambda n: int(re.search(r"\d+", n).group()))
        for si, name in enumerate(sections):
            for pi, para in enumerate(ET.fromstring(z.read(name)).findall(f"{HP}p")):
                has_object = any(child.tag not in NON_OBJECT_RUN_TAGS for run in para.findall(f"{HP}run") for child in run)
                # a band is a title held in a table, so the text of the cell paragraphs is joined with spaces and used in the report line
                text = " ".join(part for part in (run_text(inner) for inner in para.iter(f"{HP}p")) if part)
                kept = para.get("paraPrIDRef") in keep
                paras[(si, pi)] = BodyParagraph(kept, "1" in (para.get("pageBreak"), para.get("columnBreak")),
                                                run_text(para), has_object, is_text_box(para), text,
                                                unset_title=not kept and para.get("styleIDRef") in title_styles,
                                                widow=para.get("paraPrIDRef") in widow)
    return paras


def drawn_here(item: dict, para: BodyParagraph) -> bool:
    """Whether a page layout item draws text or an object on its page.
    An empty paragraph draws nothing. A split line item of a paragraph that holds only an object marks the place of a paragraph whose object is on another page"""
    if item["kind"] not in PAGE_ITEM_PARAGRAPH_KINDS or para.own_text:
        return True
    return para.has_object and item["kind"] == PAGE_ITEM_FULL_PARAGRAPH


def page_end_title_warnings(path: str, rhwp: str) -> list[str]:
    """Lines that report the pages where paragraphs with the keep-with-next setting (bands, titles, □) sit at the end of the page and the content below starts on the next page. Based on the page layout of rhwp.
    Why: an approximate renderer may leave this setting out of its page layout, and the setting alone cannot prevent a layout where an empty paragraph without the setting sits between a title and an object.
    A heading style paragraph with the setting turned off (build --keep-next off) stays at the page end in 한/글 and Word too, so it is reported as an adjustment target (WARN)"""
    if not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return [PAGE_END_TITLE_SKIPPED]
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    paras = body_paragraphs(path)
    lines = []
    try:
        # items placed in each column of each page. Footnote and endnote items are not body layout and are left out
        frames = [(page, [item for item in column["items"] if not item.get("isEndnote")])
                  for page in json.loads(res.stdout)["pages"] for column in page["columns"]]
        last_frame = {(page["section"], item["paraIndex"]): fi for fi, (page, items) in enumerate(frames) for item in items}
        for fi, ((page, items), (next_page, next_items)) in enumerate(zip(frames, frames[1:])):
            if not next_items or next_page["section"] != page["section"]:
                continue   # the last page of a section has no content below and is left out
            section = page["section"]
            titles = []   # title items that run upward from the end of the page (lowest title first)
            for item in reversed(items):
                para = paras.get((section, item["paraIndex"]), UNKNOWN_PARAGRAPH)
                if not drawn_here(item, para):
                    continue
                if not (para.keep_next or para.unset_title) or para.text_box or last_frame[(section, item["paraIndex"])] != fi:
                    break   # stop at body text, a summary box, or a paragraph that continues on the next page
                titles.append(item)
            if not titles:
                continue
            after_titles = range(titles[0]["paraIndex"] + 1, next_items[0]["paraIndex"] + 1)
            if any(paras.get((section, pi), UNKNOWN_PARAGRAPH).forced_break for pi in after_titles):
                continue   # a page that ends at a page break set by the manuscript is left out
            shown = ", ".join("'" + (item.get("textPreview") or paras[(section, item["paraIndex"])].text).strip()[:PAGE_END_TITLE_CHARS] + "'"
                              for item in reversed(titles))
            if paras.get((section, titles[0]["paraIndex"]), UNKNOWN_PARAGRAPH).unset_title:   # a layout where the heading next to the content below has the setting turned off
                lines.append(f"WARN: page {page['pageIndex'] + 1} ends with only {shown} and the content below starts on the next page. "
                             "The keep-with-next setting is off for these paragraphs, so Hangul and Word also leave them at the end of the page. Adjust the layout so that bands, titles and □ lines share a page with the content below "
                             "(page-end titles in the Typesetting section of SKILL.md)")
                continue
            lines.append(f"INFO: page {page['pageIndex'] + 1} ends with only {shown} (rhwp approximate display). "
                         "These paragraphs have the keep-with-next setting, so Hangul and Word place them on the same page as the content below. Keep the manuscript as it is "
                         "(reference layout for page-end titles in the Typesetting section of SKILL.md)")
    except (json.JSONDecodeError, KeyError, TypeError):
        return [PAGE_END_TITLE_SKIPPED]
    return lines


def widow_line_notices(path: str, rhwp: str) -> list[str]:
    """Lines that report a page where a paragraph with widow and orphan control spans two pages with only its first or last line standing apart. Based on the page layout of rhwp.
    Why: an approximate renderer may leave this setting out of its page layout. 한/글 and Word move lines of the paragraph to the next page, so blank lines remain at the bottom of the first page and the layout of the later pages changes.
    An empty list for a document with no paragraph carrying the setting (the default) and when the page layout output cannot be read"""
    paras = body_paragraphs(path)
    if not any(para.widow for para in paras.values()) or not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return []
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    lines = []
    try:
        frames = [(page, [item for item in column["items"] if not item.get("isEndnote")])
                  for page in json.loads(res.stdout)["pages"] for column in page["columns"]]
        for (page, items), (next_page, next_items) in zip(frames, frames[1:]):
            if not items or not next_items or next_page["section"] != page["section"]:
                continue
            head, tail = items[-1], next_items[0]
            para = paras.get((page["section"], head["paraIndex"]), UNKNOWN_PARAGRAPH)
            if not para.widow or PAGE_ITEM_PARTIAL_PARAGRAPH not in (head["kind"], tail["kind"]) or head["paraIndex"] != tail["paraIndex"]:
                continue
            first_alone = head["startLine"] == 0 and head["endLine"] - head["startLine"] == 1
            last_alone = tail["endLine"] == tail["lineSegs"]["count"] and tail["endLine"] - tail["startLine"] == 1
            if first_alone or last_alone:
                lines.append(f"INFO: the paragraph '{para.text.strip()[:PAGE_END_TITLE_CHARS]}' spans pages {page['pageIndex'] + 1} and {next_page['pageIndex'] + 1} with only its "
                             f"{'first' if first_alone else 'last'} line apart (rhwp approximate display). The paragraph has widow and orphan control, so Hangul and Word move "
                             f"lines of the paragraph to the next page and leave blank lines at the bottom of page {page['pageIndex'] + 1}. Keep the manuscript as it is (widow and orphan control in the Typesetting section of SKILL.md)")
    except (json.JSONDecodeError, KeyError, TypeError):
        return []
    return lines


def cmd_render(a):
    src = a.input
    is_docx = src.lower().endswith(".docx")
    engine = "soffice" if is_docx else resolve_engine(a.engine, a.rhwp)  # docx uses only LibreOffice
    work = src if a.keep_soft_hyphen or is_docx else render_copy(src, strip_newnum=(engine == "soffice"))
    stem = os.path.join(writable_dir(src), os.path.splitext(os.path.basename(src))[0])
    outdir = a.outdir or stem + "_pages"
    os.makedirs(outdir, exist_ok=True)
    # Why: delete only page PNGs from a previous render. Emptying the whole folder deletes the source or other files when --outdir points to their folder
    for f in os.listdir(outdir):
        if PAGE_PNG_RE.fullmatch(f):
            os.remove(os.path.join(outdir, f))
    # Why: with --outdir, the PDF also goes to that folder, so an engine cross-check render does not overwrite the existing PDF
    pdf = os.path.join(outdir, os.path.basename(stem) + ".pdf") if a.outdir else stem + ".pdf"
    if a.png_mode and (is_docx or engine != ENGINE_RHWP):
        print(f"WARN: PNG mode applies only to the rhwp route. The {engine or 'missing renderer'} route renders with the PDF output command")
    used = to_pdf(work, pdf, engine, a.rhwp, png_mode=a.png_mode and not is_docx)
    breaks = []
    if used in (ENGINE_RHWP, ENGINE_RHWP_PNG):
        rhwp = a.rhwp or find_rhwp()
        breaks = table_break_warnings(work, rhwp) + page_end_title_warnings(work, rhwp) + widow_line_notices(work, rhwp)
    if work != src:
        os.remove(work)
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-png", "-r", str(a.dpi), pdf, os.path.join(outdir, "p")], check=True)
        n_png = len([f for f in os.listdir(outdir) if PAGE_PNG_RE.fullmatch(f)])
        print(f"OK[{used}]: {pdf} → {outdir}/ ({n_png} page(s))")
        if n_png > PART_REVIEW_PAGES:
            print(f"INFO: [Large document] The render has {n_png} pages, more than the part review threshold of {PART_REVIEW_PAGES}. Read references/segment-review.md "
                  "before opening the page PNGs and go on with the part review (when the part review is already in progress, continue its current step. For a copy of a designated form, review by rendering section by section)")
    else:
        print(f"OK[{used}]: {pdf} (PNG skipped because pdftoppm is missing)")
    for line in breaks:
        print(line)


def cmd_check(a):
    doc = hwpx_document_class().open(os.path.abspath(a.input))
    report = doc.validate()
    issues = list(getattr(report, "issues", []))
    with zipfile.ZipFile(a.input) as z:
        hpf = z.read("Contents/content.hpf").decode("utf-8")
        have = set(re.findall(r'<opf:item[^>]*href="BinData/([^"]+)"', hpf))
        binitems = set(re.findall(r'<hh:binItem[^>]*BinData="([^"]+)"', z.read("Contents/header.xml").decode("utf-8")))
        files = {n.split("/", 1)[1] for n in z.namelist() if n.startswith("BinData/")}
        sec = "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("Contents/section"))
    refs = set(re.findall(r'binaryItemIDRef="([^"]+)"', sec))
    stems = {os.path.splitext(f)[0] for f in files}
    if files - have:
        issues.append(f"images not registered in the manifest: {sorted(files - have)}")
    if binitems - files:
        issues.append(f"no BinData file for binItem: {sorted(binitems - files)}")
    if refs - stems:
        issues.append(f"no BinData for body references: {sorted(refs - stems)}")
    print(f"Images: BinData {len(files)}, binItem {len(binitems)}, manifest {len(have)}, body references {len(refs)}")
    print(f"Schema validation: {len(issues)} issues")
    for it in issues[:10]:
        print("   ", it)
    doc.close()
    rhwp = find_rhwp()
    if rhwp and a.expect and not rhwp_supports(rhwp, "verify"):
        print("rhwp verify skipped because this version lacks the command")
    elif rhwp and a.expect:
        import shlex
        cmd = [rhwp, "verify", a.input, "--json"] + shlex.split(a.expect)
        res = subprocess.run(cmd, capture_output=True, text=True)
        try:
            d = json.loads(res.stdout)
            print("rhwp verify:", d.get("verdict"), [(e["kind"], e.get("actual"), e["pass"]) for e in d["expectations"]])
        except json.JSONDecodeError:
            print("rhwp verify output could not be parsed:", res.stdout[:200], res.stderr[:200])
    sys.exit(1 if issues else 0)


# ═══════════════════════════════════════════════════════════════════════
# 6. Input adapters: DOCX and XLSX into Markdown manuscripts following the hierarchy norms (without retyping the body)
# ═══════════════════════════════════════════════════════════════════════
def _docx_para_key(p) -> str:
    """Level key of a paragraph: style name | left indent | automatic numbering | leading symbol."""
    pf = p.paragraph_format
    indent = int((pf.left_indent or 0) / 12700 * 10) if pf.left_indent is not None else 0
    numbered = p._p.pPr is not None and p._p.pPr.numPr is not None
    lead = p.text.lstrip()[:1] if p.text.strip() else ""
    lead = lead if lead in "□■○◦❍ㅇ-ㆍ·※*" else ""
    return f"{p.style.name}|{indent}|{'num' if numbered else ''}|{lead}"


def cmd_docx2md(a):
    import docx
    d = docx.Document(a.input)
    if not a.map:  # step 1: print the profile → settle the mapping with the user
        keys: dict[str, list[str]] = {}
        for p in d.paragraphs:
            if p.text.strip():
                keys.setdefault(_docx_para_key(p), []).append(p.text.strip()[:40])
        print("key = style name|indent(pt*10)|auto number|leading symbol  →  count, sample. Mapping JSON example: {\"본문|0||□\": \"square\"}")
        for k, v in sorted(keys.items(), key=lambda kv: -len(kv[1])):
            print(f"  {k!r}: {len(v)}  e.g.) {v[0]}")
        print("Roles: chapter section subsection ganada square circle dash dot note source skip")
        return
    mp = json.loads(pathlib.Path(a.map).read_text(encoding="utf-8"))
    md_of = {"chapter": "# ", "section": "## ", "subsection": "### ", "ganada": "#### ", "square": "□ ",
             "circle": "- ", "dash": "    + ", "dot": "        + ", "note": "※ ", "source": "> "}
    out = []
    body = d.element.body
    pi, ti = 0, 0
    for child in body.iterchildren():
        tag = child.tag.split("}")[1]
        if tag == "p":
            p = d.paragraphs[pi]
            pi += 1
            if not p.text.strip():
                continue
            role = mp.get(_docx_para_key(p), "circle")
            if role == "skip":
                continue
            out.append(md_of[role] + LEADING_MARK_RE.sub("", p.text.strip()))
        elif tag == "tbl":
            t = d.tables[ti]
            ti += 1
            rows = [[c.text.strip().replace("\n", "<br>") for c in r.cells] for r in t.rows]
            out.append("| " + " | ".join(rows[0]) + " |")
            out.append("|" + "---|" * len(rows[0]))
            out.extend("| " + " | ".join(r) + " |" for r in rows[1:])
            out.append("")
    o = a.output or os.path.splitext(a.input)[0] + ".md"
    pathlib.Path(o).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"OK: {o} (paragraphs {pi}, tables {ti}): add table caption <표> lines and figures in the manuscript")


def cmd_xlsx2md(a):
    import openpyxl
    wb = openpyxl.load_workbook(a.input, data_only=True)
    out = []
    for ws in wb.worksheets:
        rows = [[("" if v is None else (f"{v:,}" if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)).strip())
                 for v in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(r)]
        if not rows:
            continue
        ncol = max(len(r) for r in rows)
        if ncol > 6 and not a.allow_wide:
            print(f"WARN: sheet '{ws.title}' has {ncol} columns: ask the user about transposing or splitting the table (--allow-wide proceeds as is)")
        out.append(f"<표> {ws.title}")
        out.append("| " + " | ".join(rows[0]) + " |")
        out.append("|" + "---|" * len(rows[0]))
        out.extend("| " + " | ".join(r + [""] * (ncol - len(r))) + " |" for r in rows[1:])
        out.append("")
    o = a.output or os.path.splitext(a.input)[0] + ".md"
    pathlib.Path(o).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"OK: {o} (sheets {len(wb.worksheets)}): add caption titles, (단위: ) lines, and 자료: lines in the manuscript")


# ═══════════════════════════════════════════════════════════════════════
def main():
    ap = argparse.ArgumentParser(description="hwpx_report CLI", epilog=CLI_NOTICE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="manuscript.md → document.hwpx")
    b.add_argument("input")
    b.add_argument("output", nargs="?")
    b.add_argument("--profile", default="chapter", help="chapter | flat | profile JSON path")
    b.add_argument("--skeleton", help="skeleton hwpx (default assets/<profile>.hwpx)")
    b.add_argument("--page-break", default="chapter", choices=["chapter", "section", "none"],
                   help="new page unit: chapter=every # chapter (default), section=every # chapter and ## section, none=continuous (user's choice)")
    b.add_argument("--long-table", default="engine", choices=["engine", "split"],
                   help="tables over 25 rows: engine=한/글 engine split + header row repetition, split=physical split into chunk tables (user's choice)")
    b.add_argument("--toc", action="store_true", help="insert a TOC before the document (default OFF, on user request). Page numbers are recorded as bookmarks and page references when --page-number is also on")
    b.add_argument("--page-number", action="store_true", help="page number '- N -' centered in the footer (default OFF, prevents conflicts when combining)")
    b.add_argument("--toc-scope", help=f"TOC scope (comma-separated, default {','.join(TOC_SCOPE_DEFAULT)}). This command lists heading items only (chapter, section, subsection, ganada)")
    b.add_argument("--cover", help='cover (default OFF): "title=title;subtitle=subtitle;date=YYYY. M.;org=organization"')
    b.add_argument("--header", help='header (default OFF): "text;align=LEFT|CENTER|RIGHT"')
    b.add_argument("--merge", default="auto", choices=["auto", "explicit", "none"],
                   help="cell merges: auto=consecutive equal values in leading label columns + '^' (vertical) and '<' (horizontal) instructions (default), explicit=instructions only, none=no merges")
    b.add_argument("--source-layout", default=DEFAULT_SOURCE_LAYOUT, choices=list(SOURCE_LAYOUTS),
                   help="line layout of table and figure source rows (kickoff answer): auto=lines as written (default), break=one line per source, inline=joined into one line")
    b.add_argument("--numbered-square", action="store_true",
                   help="output □ lines that start with a number, like '□ 1. title', as numeric headings without bullets (for documents without chapters)")
    b.set_defaults(func=cmd_build)

    s = sub.add_parser("skeleton", help="reference.hwpx → empty template + draft profile")
    s.add_argument("input")
    s.add_argument("output")
    s.add_argument("--section", type=int, help="body section number (default: the last section)")
    s.set_defaults(func=cmd_skeleton)

    e = sub.add_parser("export", help="document.hwpx → manuscript.md")
    e.add_argument("input")
    e.add_argument("output", nargs="?")
    e.add_argument("--image-dir")
    e.add_argument("--profile", help="if set, reverse-map style names and restore Markdown following the hierarchy norms (chapter | flat | JSON)")
    e.set_defaults(func=cmd_export)

    f = sub.add_parser("fill", help='substitution JSON {"replace": {...}, "cells": {"label > right": "value"}}')
    f.add_argument("input")
    f.add_argument("mapping")
    f.add_argument("-o", "--output")
    f.set_defaults(func=cmd_fill)

    r = sub.add_parser("render", help="rhwp export-pdf + pdftoppm")
    r.add_argument("input")
    r.add_argument("--outdir")
    r.add_argument("--dpi", type=int, default=RENDER_DPI)
    r.add_argument("--rhwp")
    r.add_argument("--keep-soft-hyphen", action="store_true", help="render the original as is without the review copy substitutions")
    r.add_argument("--engine", default="auto", choices=["auto", "rhwp", "soffice"],
                   help="auto=rhwp first, LibreOffice+H2Orestart fallback if missing")
    r.add_argument("--png-mode", action="store_true", help="write a PDF that holds the page PNG output of rhwp in page order (applies only to the rhwp route of hwpx)")
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="schema validation + rhwp verify")
    c.add_argument("input")
    c.add_argument("--expect", default="", help='rhwp verify argument string, e.g. "--expect-min-tables 2 --expect-contains 목차"')
    c.set_defaults(func=cmd_check)

    d = sub.add_parser("docx2md", help="DOCX → manuscript.md (step 1: print the profile, step 2: convert with --map JSON)")
    d.add_argument("input")
    d.add_argument("output", nargs="?")
    d.add_argument("--map", help="level mapping JSON path")
    d.set_defaults(func=cmd_docx2md)

    x = sub.add_parser("xlsx2md", help="XLSX → manuscript.md (a pipe table per sheet)")
    x.add_argument("input")
    x.add_argument("output", nargs="?")
    x.add_argument("--allow-wide", action="store_true")
    x.set_defaults(func=cmd_xlsx2md)


    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
