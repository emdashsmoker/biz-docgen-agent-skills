"""Settings: typesetting values, renderers, font mapping, messages.
To change values, edit only this file (typesetting rules) and form.py (form appearance)."""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

LANG = "en"   # CLI message language: ko | en

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# Supported range of python-hwpx and python-hwpx-automation (lower bound inclusive, upper bound exclusive).
# Both packages remove public names only at major boundaries, so the upper bound is the next major. The lower bound is the version on which this script's behavior was verified
HWPX_VERSION_RANGE = ("7.3.1", "8")
HWPX_AUTOMATION_VERSION_RANGE = ("8.3.1", "9")
HWPX_PIP_SPEC = '"python-hwpx>={},<{}" "python-hwpx-automation>={},<{}"'.format(*HWPX_VERSION_RANGE, *HWPX_AUTOMATION_VERSION_RANGE)
# Verified versions to reinstall when a newer version within the range fails
HWPX_VERIFIED_PIP_SPEC = f'"python-hwpx=={HWPX_VERSION_RANGE[0]}" "python-hwpx-automation=={HWPX_AUTOMATION_VERSION_RANGE[0]}"'

# ── Numbering per form. Style names are defined in form.py ─────────────────────────
# numbering: manual writes numbers into the text, auto leaves them to Hangul outline numbering
PROFILE_FORMATS = {
    "chapter": {"numbering": "manual", "chapter_format": "제{n}장 {t}", "section_format": "{c}.{s} {t}",
                "subsection_format": "{c}.{s}.{ss} {t}", "caption_prefix": "{c}-"},
    "flat": {"numbering": "manual", "chapter_format": "{t}", "section_format": "{s}. {t}",
             "subsection_format": "{s}.{ss} {t}", "caption_prefix": ""},
}
PROFILE_DEFAULTS = {"numbering": "manual", "chapter_format": "제{n}장 {t}", "section_format": "{c}.{s} {t}",
                    "subsection_format": "{c}.{s}.{ss} {t}", "caption_prefix": ""}
NON_ROLE_KEYS = tuple(PROFILE_DEFAULTS)

# ── Labels: fixed strings that build prints into documents, and the language tags written into files ──────
# The defaults are the Korean values. build --labels FILE.json overrides any part with a nested JSON of the same keys; omitted keys keep the defaults
LABEL_DEFAULTS = {
    # heading number formats. None keeps the active profile's format (PROFILE_FORMATS or the profile JSON)
    "formats": {"chapter": None, "section": None, "subsection": None},
    "letters": {"items": "가나다라마바사아자차카타파하", "format": "{x}."},   # 가나다 level: letter sequence and number format ({x} is the letter)
    "toc": {"title": "목  차", "tables": "표 목차", "figures": "그림 목차"},
    # caption number part = open + label + space + number + close + space. seq is the Word SEQ field name (None uses the label)
    "caption": {"table": {"label": "표", "open": "<", "close": ">", "seq": None},
                "figure": {"label": "그림", "open": "[", "close": "]", "seq": None}},
    # manuscript tokens the parser recognizes. Tokens in a label file are added to these and never replace them
    "notation": {"source": ["출처", "자료", "주"], "unit": ["단위"], "table": ["표"], "figure": ["그림"], "colwidth": ["열 폭"],
                 "fit": ["조판 조정"], "pagesplit": ["쪽 경계"], "summary": ["요약 상자"], "summary_title": ["요약 상자 제목"]},
    # DOCX document default language (w:lang). HWPX content.hpf language and style langID (Windows LCID) of the built-in forms
    "language": {"latin": "en-US", "east_asia": "ko-KR", "hwpx_package": "ko", "hwpx_style_lcid": 1042},
}
# built-in source tokens that are also written in parentheses ('(출처)'). '(주)' abbreviates 주식회사 (Inc.), so it does not start a source line
SOURCE_PAREN_TOKENS = ("출처", "자료")
# Line layout of source rows. A manuscript source line that ends with the source separator shares one source row with the next line
SOURCE_SEP = ";"
SOURCE_LAYOUTS = ("auto", "break", "inline")   # auto=lines as written, break=one line per source, inline=joined into one line
DEFAULT_SOURCE_LAYOUT = "auto"
SOURCE_LABEL_GAP_EM = 0.5       # gap between the source label and the first source in a source row (multiple of the font size)
# Typesetting adjustment lines. Values are changes (%p) against the style values, so one notation works with any form
FIT_KEYS = {"장평": "ratio", "자간": "spacing", "줄간격": "line", "ratio": "ratio", "spacing": "spacing", "line": "line",
            "그림크기": "figure", "figuresize": "figure"}   # figure size applies to figures only
FIT_RANGE_WORDS = {"시작": "begin", "끝": "end", "begin": "begin", "end": "end"}
FIT_BOUNDS = {"ratio": (50, 200), "spacing": (-50, 50), "line": (50, 500),   # value range Hangul accepts (%)
              "figure": (50, 200)}   # range against the base figure size (%). The body width limits enlargement once more (manuscript.fit_figure)
# One-line item of an adjustment line. It takes the item name without a value, and a table may add column numbers, row numbers and attached row names after it ('one line', 'one line cols 3-6', 'one line rows 2-4', 'one line source')
FIT_ONE_LINE = "oneline"                                  # key kept in the adjustment. The value is a tuple holding the target of each item (manuscript.OneLine)
FIT_ONE_LINE_WORDS = ("한 줄로 입력", "한 줄", "one line")   # item names. Spaces between the words match with or without them (longer names are matched first)
FIT_COLUMN_WORDS = ("열", "cols", "col", "columns")        # words that may be attached to or written apart from the column numbers
FIT_ROW_WORDS = ("행", "rows", "row")                      # words that may be attached to or written apart from the row numbers
# Names of the rows attached to a table or figure. An attached row is one cell across the whole table width, so it is named and not numbered ('one line source')
FIT_ATTACHED_WORDS = {"단위": "unit", "unit": "unit", "출처": "source", "source": "source", "주석": "note", "note": "note"}
FIT_ATTACHED_KINDS = ("unit", "source", "note")
# Notice threshold of the one-line setting (letter spacing %). build prints a WARN when the estimated letter spacing needed to fit the text on one line is below this value
# Why -10: a NanumGothic Hangul glyph has an advance of 0.94em and an average outline width of 0.83em, so neighbouring glyphs touch from about -11% (advance and outline widths of the font file)
ONE_LINE_WARN_SPACING = -10
# The one-line setting in DOCX is written as a character width that build computes. build prints a WARN when the estimated character width needed to fit the text on one line is below this value
# Why 90: one step narrower than the 95% character width of the table cell style of the form. Narrower text stands out from the surrounding paragraphs
ONE_LINE_WARN_RATIO = 90
ONE_LINE_DOCX_SLACK = 0.02      # slack left in the line width when the DOCX one-line setting computes the character width (share of the line width). It keeps the estimation error from pushing text to the next line
ONE_LINE_SAMPLE_CHARS = 20      # maximum number of characters of text shown in a one-line notice
# Paragraph break settings (build --keep-next, --widow-orphan). The defaults equal the form definition (form.py)
KEEP_NEXT_CHOICES = ("on", "off")
DEFAULT_KEEP_NEXT = "on"        # keep-with-next setting of headings and □. off removes the setting so that the review renderer and Hangul lay out the pages the same way
# How a table is divided at a page boundary. Same as the three choices of the Hangul table property 'at page boundary'
PAGE_SPLIT_CELL = "cell"        # split by cell: the table breaks only between rows
PAGE_SPLIT_LINE = "line"        # split: the table also breaks between lines inside a cell
PAGE_SPLIT_NONE = "none"        # no split: the whole table stays on one page
# value of a page boundary line → division. The value is compared after spaces are removed
PAGE_SPLIT_WORDS = {"셀단위나눔": PAGE_SPLIT_CELL, "셀단위로나눔": PAGE_SPLIT_CELL, "cell": PAGE_SPLIT_CELL,
                    "나눔": PAGE_SPLIT_LINE, "line": PAGE_SPLIT_LINE,
                    "나누지않음": PAGE_SPLIT_NONE, "none": PAGE_SPLIT_NONE}
# pageBreak value of an HWPX table. TABLE breaks only between rows and CELL also breaks between lines inside a cell (the names run against the meanings)
HWPX_PAGE_BREAK = {PAGE_SPLIT_CELL: "TABLE", PAGE_SPLIT_LINE: "CELL"}
HWPX_LINE_WRAP_SQUEEZE = "SQUEEZE"   # stored value of the one-line setting (lineWrap of a paragraph shape and of a cell). Hangul narrows the letter spacing to fit the text on one line
# Division that long tables (engine) have been given. It differs by format and keeps the output of a long table that has no page boundary line and no --cell-break unchanged
LONG_TABLE_PAGE_SPLIT = {"hwpx": PAGE_SPLIT_LINE, "docx": PAGE_SPLIT_CELL}
LINE_PERCENT_FALLBACK = 100     # value (%) used to estimate the line height of a style whose line spacing is not a % of the font size
# placeholders each format may use, and the one it must contain
LABEL_FORMAT_FIELDS = {"formats.chapter": (("n", "t"), "t"), "formats.section": (("c", "s", "t"), "t"),
                       "formats.subsection": (("c", "s", "ss", "t"), "t"), "letters.format": (("x",), "x")}
CAPTION_KINDS = {"TABLE": "table", "PICTURE": "figure"}   # writers' caption kind → caption label key
LABELS = copy.deepcopy(LABEL_DEFAULTS)   # active labels. set_labels replaces them

XLSX_WIDE_COLS = 6              # if a sheet has more columns than this, ask the user whether to transpose or split the table

# ── Manuscript lint ────────────────────────────────────────────────────────
SHORT_SECTION_ELEMS = 8   # a section with fewer elements than this may leave mostly blank space when it starts a new page

# ── Tables (HWPUNIT). A table is subordinate information under a ○ statement, so column widths fit the text and keep it inside the ○ level; only tables with much information widen up to the cap ──
TABLE_INDENT_MARGIN = 1500      # level indent subtracted from the body width (table width cap = body width - this value)
TABLE_MIN_RATIO = 0.5           # table width floor (ratio of the cap). Prevents 2-3 column label tables from being too narrow
COL_MIN_W = 3000                # minimum column width (about 10.6mm)
COL_PAD_W = 1800                # per-column left/right padding plus allowance for glyph width error
COL_ONE_LINE_W = 12000          # one-line width (about 42mm, 10 Hangul characters at 12pt). Columns whose longest line is wider are reduced assuming a 2-line wrap
COL_WRAP_RATIO = 0.6            # narrowing ratio for columns assumed to wrap
COL_WIDTH_PCT_MAX = 100         # basis of the manuscript column width line (table width cap = 100%). A sum above it would push the table outside the ○ level
COL_WIDTH_PCT_TOL = 0.01        # floating-point tolerance for the column width sum (33.34 + 33.33 + 33.33 and the like)
COL_WIDTH_PCT_DIGITS = 2        # decimal places of the column width % that build prints. Precision at which printed values can be copied into a column width line
COL_WIDTH_NOWRAP_TOL = 2        # WARN when the column width line sum exceeds the no-wrap width sum by this value (percentage points) or more. Width beyond it does not reduce line count
MERGE_LABEL_COLS = 2            # maximum number of leading label columns eligible for vertical merge
LONG_TABLE_ROWS = 25            # above this, long-table handling applies (split at page boundaries, repeat header rows)
# the weighted-length unit is half a Hangul character width (half of CELL_HANGUL_EM). Column widths and row line counts are measured in this unit
WIDE_UNITS = 2                  # weighted width of full-width characters such as Hangul and Hanja
OTHER_UNITS = 1                 # weighted width of any other character not in the width table (GLYPH_EM)
WIDE_MARKS = "※"                # marks whose Unicode East Asian width is ambiguous (A) but that Korean fonts draw full width like Hangul. Used for the hanging indent width of note marks in transparent rows
# NanumGothic width per character (multiples of the font size). Counting Latin letters, digits, and symbols by their real widths fits names that mix narrow (i, l, t) and wide (m, w) letters.
# generated by dev/gen_glyph_em.py; each value is the wider of regular and bold (headers are bold)
GLYPH_EM = {
    '!': 0.424, '"': 0.43, '#': 0.606, '$': 0.606, '%': 1.09, '&': 0.727, "'": 0.303, '(': 0.363, ')': 0.363, '*': 0.606,
    '+': 0.654, ',': 0.303, '-': 0.363, '.': 0.303, '/': 0.375, '0': 0.606, '1': 0.606, '2': 0.606, '3': 0.606, '4': 0.606,
    '5': 0.606, '6': 0.606, '7': 0.606, '8': 0.606, '9': 0.606, ':': 0.303, ';': 0.303, '<': 0.547, '=': 0.654, '>': 0.547,
    '?': 0.545, '@': 0.872, 'A': 0.727, 'B': 0.606, 'C': 0.672, 'D': 0.727, 'E': 0.576, 'F': 0.503, 'G': 0.797, 'H': 0.727,
    'I': 0.242, 'J': 0.363, 'K': 0.641, 'L': 0.484, 'M': 0.969, 'N': 0.727, 'O': 0.787, 'P': 0.577, 'Q': 0.787, 'R': 0.622,
    'S': 0.545, 'T': 0.545, 'U': 0.727, 'V': 0.666, 'W': 1.029, 'X': 0.666, 'Y': 0.666, 'Z': 0.545, '[': 0.363, '\\': 0.966,
    ']': 0.363, '^': 0.654, '_': 0.545, '`': 0.242, 'a': 0.545, 'b': 0.606, 'c': 0.484, 'd': 0.606, 'e': 0.545, 'f': 0.363,
    'g': 0.606, 'h': 0.606, 'i': 0.242, 'j': 0.269, 'k': 0.52, 'l': 0.242, 'm': 0.908, 'n': 0.606, 'o': 0.606, 'p': 0.606,
    'q': 0.606, 'r': 0.363, 's': 0.424, 't': 0.363, 'u': 0.606, 'v': 0.484, 'w': 0.848, 'x': 0.51, 'y': 0.464, 'z': 0.484,
    '{': 0.303, '|': 0.242, '}': 0.303, '~': 0.654, '¡': 0.302, '¢': 0.94, '£': 0.94, '¤': 0.838, '¥': 0.94, '§': 0.346,
    '¨': 0.54, '©': 0.855, 'ª': 0.541, '«': 0.94, '¬': 0.94, '®': 0.94, '°': 0.446, '±': 0.567, '²': 0.41, '³': 0.428,
    '´': 0.324, '¶': 0.605, '·': 0.29, '¸': 0.317, '¹': 0.405, 'º': 0.541, '»': 0.94, '¼': 0.737, '½': 0.705, '¾': 0.746,
    '¿': 0.54, 'À': 0.672, 'Á': 0.672, 'Â': 0.672, 'Æ': 0.865, 'Ç': 0.571, 'È': 0.527, 'É': 0.527, 'Ê': 0.527, 'Ë': 0.527,
    'Í': 0.412, 'Î': 0.413, 'Ï': 0.412, 'Ð': 0.794, 'Ñ': 0.727, 'Ó': 0.7, 'Ô': 0.7, '×': 0.592, 'Ø': 0.78, 'Ù': 0.651,
    'Ú': 0.651, 'Û': 0.651, 'Ü': 0.651, 'Þ': 0.53, 'ß': 0.657, 'à': 0.532, 'á': 0.532, 'â': 0.532, 'ä': 0.532, 'æ': 0.915,
    'ç': 0.51, 'è': 0.557, 'é': 0.557, 'ê': 0.557, 'ë': 0.557, 'í': 0.418, 'î': 0.413, 'ï': 0.412, 'ð': 0.592, 'ñ': 0.606,
    'ó': 0.622, 'ô': 0.622, 'ö': 0.622, '÷': 0.65, 'ø': 0.612, 'ù': 0.558, 'ú': 0.558, 'û': 0.558, 'ü': 0.558, 'þ': 0.599,
    '‐': 0.438, '–': 0.41, '—': 0.864, '―': 0.864, '‖': 0.94, '‘': 0.185, '’': 0.185, '‛': 0.185, '“': 0.35, '”': 0.35,
    '‟': 0.35, '†': 0.552, '‡': 0.552, '•': 0.94, '‥': 0.94, '…': 0.94,
}
SPACE_EM_HWPX = 0.5             # Hangul space width. The form's character shapes do not use the font's space width, so it is half the font size (same as measured in rhwp)
SPACE_EM_DOCX = 0.28            # Word space width. The space glyph width of NanumGothic
DEFAULT_PAGE_BREAK = "chapter"  # new-page unit for a build without --page-break
PART_LIST = "list"              # the build --part value that prints the part list
PART_TITLE_CHARS = 40           # character cap of the first element text shown in the part list
PART_REVIEW_PAGES = 50          # page threshold above which render prints the part review notice
DEFAULT_LONG_TABLE = "engine"   # long-table handling for a build without --long-table
HEADER_FILL = "#D9D9D9"         # table header background
BORDER_WIDTH_MM = 0.15          # cell border width
BORDER_COLOR = "#000000"
EDGE_OPEN_SIDES = True          # leave the table's left and right outer borders open: no left border on the leftmost cell, no right border on the rightmost cell
FIGURE_IN_TABLE = True          # put a figure in a transparent one-column table so the figure and source move together (the caption is an HWPX caption object or a DOCX paragraph after the table)
ROW_BASE_H = 2000               # one-line row height (minimum; grows with content)
ROW_LINE_H = 1400               # added height per extra line from wrapping or line breaks
CELL_MARGIN_LR = 510            # cell left/right padding (same as the typesetting library default, also applied to DOCX)
CELL_MARGIN_TB = 141            # cell top/bottom padding
FIGURE_CELL_MARGIN_TB = 510     # figure cell top/bottom padding. Same value as the left/right padding. Wider than the table default to keep room between the figure and the source row
CELL_HANGUL_EM = 0.94           # Hangul character width / font size. Measured on NanumGothic; used for the weighted-length unit and for estimating row line counts
CAPTION_GAP = 850               # gap between caption and table

# ── Summary box: a one-row, one-cell table that holds the summary lines of a document, chapter or section (the Summary box section of references/manuscript.md) ──
# The manuscript notation is the directive lines '(요약 상자: sentence)' and '(요약 상자 제목: text)'. Why directive lines: a symbol such as ◇ collides with the item symbols of text the user provides
# Why a table: a table cell fill shows more consistently across renderers than paragraph shading, and the box moves as one object in Hangul
SUMMARY_MARK = "◇"              # symbol typed as body text at the start of a summary line in a user form without the summary style. Also the mark export uses to recognize a summary box
SUMMARY_FILL = "#EFEFEF"        # box fill. A paler gray than the table header background (HEADER_FILL)
SUMMARY_BORDER_SIDES = ("top", "bottom")   # sides that get a rule. The left and right stay open to set the box apart from body tables
SUMMARY_BORDER_WIDTH_MM = 0.4   # width of the top and bottom rules. Thicker than the table cell line (BORDER_WIDTH_MM) to mark the edge of the box
SUMMARY_CELL_MARGIN = {"left": 850, "right": 850, "top": 425, "bottom": 425}   # inner margins of the box (HWPUNIT. 3mm left and right, 1.5mm top and bottom)
SUMMARY_FALLBACK_ROLE = "circle"   # role used for summary lines in a user form without the summary style. The symbol is typed as body text
SUMMARY_TITLE_FALLBACK_ROLE = "section"   # role used for the box title in a user form without the summary title style. Printed centered without a number
SUMMARY_TITLED_GAP_LINES = 1    # number of empty body-style paragraphs between a summary box with a title and the elements around it. Before the box when it follows a body element, after it when an element follows
SUMMARY_TITLED_GAP_KINDS_NONE = ("heading", "pagebreak")   # a titled box right after one of these gets no empty paragraph before it (under a heading line, at the start of a new page)

# ── Figures (mm, for a body width of about 170mm). Full-width figures break the level alignment and portrait figures overflow a page
IMG_LANDSCAPE_RATIO = 1.4       # width/height ratio at or above this is landscape
IMG_PORTRAIT_RATIO = 0.8        # at or below this is portrait; in between is near-square
IMG_LANDSCAPE_W_MM = 140.0
IMG_SQUARE_W_MM = 90.0
IMG_PORTRAIT_H_MM = 110.0
IMG_DEFAULT_DPI = 96.0
IMG_FALLBACK_PX = (800, 600)    # assumed size for figures whose size cannot be read
IMG_URL_TIMEOUT = 20
IMAGE_MIME_EXT = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/bmp": "bmp", "image/webp": "webp"}
IMAGE_CONVERT_TO_JPG = ("webp",)
JPEG_QUALITY = 90
HTTP_USER_AGENT = "blockwriter (image fetch for document typesetting)"

# ── Cover and table of contents ────────────────────────────────────────────
COVER_TOP_LINES = 8             # blank lines above the cover title
COVER_TITLE_PT = 24
COVER_SUB_PT = 16
COVER_DATE_PT = 14
COVER_ORG_PT = 16
COVER_GAP_LINES = 14            # blank lines between the date and the organization
HEADER_ALIGNS = ("LEFT", "CENTER", "RIGHT")   # header alignment values (align in build --header)
from form import TOC_TAB_POS  # noqa: E402  TOC page-number right dotted tab position (the form definition is the source)
TOC_SECTION_INDENT = 1500       # TOC section indent
TOC_SUB_INDENT = 3000           # TOC subsection indent
# TOC scope (build --toc-scope): four heading levels plus tables and figures with numbered captions. Each listed item gets a bookmark and its page number is written as a page reference field
TOC_SCOPE_KINDS = ("chapter", "section", "subsection", "ganada", "table", "figure")
TOC_SCOPE_DEFAULT = ("chapter", "section", "table", "figure")
TOC_LIST_KINDS = {"table": "toc.tables", "figure": "toc.figures"}   # kinds listed in a separate list → label key of the list title
TOC_LIST_INDENT = 0             # left margin of entries in the list of tables and the list of figures
# left margin of TOC entries. Chapters use the TOC chapter style; the others use the TOC section style with this margin
TOC_INDENT = {"chapter": 0, "section": TOC_SECTION_INDENT, "subsection": TOC_SUB_INDENT, "ganada": 4500}
TOC_UNIT_W = {"chapter": 700}   # width of one character for estimating the TOC tab width (chapter, 14pt). Others use TOC_UNIT_W_DEFAULT. Hangul recalculates the tab, so this only affects approximate renderers
TOC_UNIT_W_DEFAULT = 600        # estimated width of one 12pt section character
# TOC page number method (build --toc-pages). bookmark writes bookmarks and page reference fields. rhwp and soffice write, as plain text, the page numbers calculated from that renderer's page layout
TOC_PAGE_METHODS = ("bookmark", "rhwp", "soffice")
DEFAULT_TOC_PAGES = "bookmark"
TOC_PAGE_RENDERERS = {"rhwp": "rhwp", "soffice": "LibreOffice"}   # renderer names used in build output lines
TOC_PAGES_MISSING_SHOWN = 5     # number of entry names shown when reporting entries without a page
BOOKMARK_DROP_CHARS = ";?#"     # characters removed from HWPX bookmark names. The page reference path uses them as separators and markers
STATIC_SUFFIX = "_static"       # suffix added to the file name of the static copy. The submitted file is never overwritten
STATIC_SCOPE_ALL = "all"        # toc-static --scope value: every item whose kind was identified
# style role → TOC item kind, used by static conversion to identify the kind of a bookmark
# caption styles are DOCX caption paragraphs; the figure position style is the HWPX paragraph holding a figure that is not placed in a table (FIGURE_IN_TABLE off)
# Heading style names of the built-in forms before the number notation was added → role. Used by TOC staticizing to classify the items of documents made with an earlier version
LEGACY_HEADING_STYLES = {"장 제목": "chapter", "절 제목": "section", "소절 제목": "subsection", "가나다 제목": "ganada"}
STATIC_STYLE_ROLES = {"chapter": "chapter", "section": "section", "subsection": "subsection", "ganada": "ganada",
                      "table_title": "table", "fig_title": "figure", "fig_pos": "figure"}
BLOCK_GAP_LINES = 0             # blank paragraphs before and after table/figure blocks. Spacing is handled by the table/figure position style margins
# empty body-style paragraphs before and after a long table with treat-as-character off (HWPX engine).
# Such a table is placed apart from the text flow, so the table position paragraph margins alone leave it touching the neighboring paragraphs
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
HWPX_CROSSREF_FIELD_ID = "628650598"   # field kind id of Hangul cross-reference fields (control id "%xrf" as an integer)

# ── HWPX renderer (rhwp) ───────────────────────────────────────────────────
RHWP_REPO = "https://github.com/edwardkim/rhwp"
# The names below are the rhwp command names at the time this script was written. If the installed version has no such name, find the command with the same function in `rhwp --help` and replace only the value
RHWP_PDF_COMMAND = "export-pdf"          # export the document to PDF
RHWP_VERIFY_COMMAND = "verify"           # check expectations
RHWP_PAGES_COMMAND = "dump-pages"        # list the paragraphs and table rows placed on each page. Used by the row placement check of split tables, the page-end heading check, the same-page footnote cleanup and the TOC page number method
RHWP_PAGES_JSON_FLAG = "--json"
PAGE_END_TITLE_CHARS = 30                # upper limit of the characters of a heading text shown in a report line of the page-end heading check
RHWP_UNKNOWN_COMMAND_MARKERS = ("알 수 없는 명령", "unknown command", "unrecognized")
RHWP_PDF_OUTLINE_FLAG = "--text-as-paths"   # draw glyphs as outlines when fonts are not installed
RHWP_FONT_PATH_FLAG = "--font-path"
# PNG mode: build the PDF from the page PNG output of rhwp. The rule for replacing command and option names is the same as above
RHWP_PNG_COMMAND = "export-png"          # write one PNG per page
RHWP_PNG_DPI_FLAG = "--dpi"
RHWP_PNG_JSON_FLAG = "--json"            # print the list of page PNG paths to stdout as JSON
PNG_MODE_DPI = 200                       # resolution of the page images in the PDF. The level needed to read printed text
PNG_MODE_JPEG_QUALITY = 95               # Pillow stores RGB page images in a PDF as JPEG. A value that reduces compression marks at glyph edges
ENGINE_RHWP = "rhwp"
ENGINE_RHWP_PNG = "rhwp-png"             # engine label of a result rendered in PNG mode
RENDER_DPI = 80
# glyph that replaces soft hyphen (U+00AD) bullets in the review copy. Approximate renderers do not draw U+00AD, so the - level symbol looks blank
SOFT_HYPHEN_GLYPH = "-"
LIBREOFFICE_TIMEOUT = 600

# ── Fonts ──────────────────────────────────────────────────────────────────
# Documents record the form font names as they are. The table below lists substitutes used only for review rendering where that font is not installed
# 나눔바른고딕 (NanumBarunGothic) is a built-in form font (flat headings); the rest are Windows and Hancom Office fonts common in user HWPX forms
FONT_SUBSTITUTES = {
    "나눔바른고딕": "NanumGothic",
    "맑은 고딕": "NanumGothic", "Malgun Gothic": "NanumGothic",
    "한컴돋움": "NanumGothic", "돋움": "NanumGothic", "굴림": "NanumGothic", "함초롬돋움": "NanumGothic",
    "한양중고딕": "NanumGothic", "HCI Hollyhock": "NanumGothic",
    "휴먼명조": "NanumMyeongjo", "바탕": "NanumMyeongjo", "함초롬바탕": "NanumMyeongjo",
    "한양신명조": "NanumMyeongjo", "명조": "NanumMyeongjo", "HCI Poppy": "NanumMyeongjo",
    "HY헤드라인M": "NanumGothic ExtraBold",
    "Arial": "Liberation Sans",
}
# Download location of the free-license (SIL OFL 1.1) fonts (official Google Fonts repository)
# NanumGothic and NanumMyeongjo in this repository have no Hanja. NanumMyeongjo is used only as a rendering substitute for serif fonts of user forms
FREE_FONT_BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl"
FREE_FONTS = {
    "NanumGothic": ("nanumgothic", ["NanumGothic-Regular.ttf", "NanumGothic-Bold.ttf", "NanumGothic-ExtraBold.ttf"]),
    "NanumMyeongjo": ("nanummyeongjo", ["NanumMyeongjo-Regular.ttf", "NanumMyeongjo-Bold.ttf", "NanumMyeongjo-ExtraBold.ttf"]),
}
FREE_FONT_LICENSE_FILE = "OFL.txt"
USER_FONT_DIR = os.path.expanduser("~/.local/share/fonts/blockwriter")
FONTCONFIG_FILE = os.path.expanduser("~/.config/fontconfig/conf.d/60-blockwriter.conf")
# KS X 1001 Hanja area (EUC-KR lead byte 0xCA-0xFD, trail byte 0xA1-0xFE, 4,888 characters). The fonts command judges Hanja coverage by whether
# all 4,620 unified ideographs among them are present. The other 268 are compatibility codes for the same Hanja with other readings
KSX1001_HANJA_LEAD = range(0xCA, 0xFE)
KSX1001_HANJA_TRAIL = range(0xA1, 0xFF)
CJK_UNIFIED_RANGE = (0x4E00, 0x9FFF)   # CJK Unified Ideographs basic block
# Folders where the fonts command looks for installed fonts on systems without fontconfig (on Windows, the all-users and per-user font folders)
FONT_DIRS = {
    "win32": ["%WINDIR%\\Fonts", "%LOCALAPPDATA%\\Microsoft\\Windows\\Fonts"],
    "darwin": ["/Library/Fonts", "~/Library/Fonts", "/System/Library/Fonts"],
}
FONT_FILE_EXTS = (".ttf", ".otf", ".ttc")
REGULAR_WEIGHT = 400   # when several files share the name, Hanja are judged on the regular-weight file
# Where to obtain each form font
FONT_SOURCES = {"나눔고딕": "src_nanum_auto", "나눔바른고딕": "src_nanum_manual"}   # values are MESSAGES keys

# ── DOCX ───────────────────────────────────────────────────────────────────
DOCX_HEADING_STYLES = {   # heading role → Word built-in heading style (the styles that the navigation pane recognizes)
    "chapter": {"chapter": "Heading 1", "section": "Heading 2", "subsection": "Heading 3", "ganada": "Heading 4"},
    "flat": {"chapter": "Title", "section": "Heading 1", "subsection": "Heading 2", "ganada": "Heading 3"},
}
DOCX_FULLWIDTH_BULLET = 1.0     # full-width bullet symbol width (ratio of font size)
DOCX_HALFWIDTH_BULLET = 0.5     # half-width bullet symbol width
DOCX_SPACER_PT = 1              # line height of the empty paragraph used as spacing below tables
# TOC bookmark name (sequence number and entry text). The PAGEREF fields of TOC entries find pages through these bookmarks
# names starting with an underscore are not used because Word treats them as hidden bookmarks. Word requires a leading letter, only letters, digits and underscores, and a length limit
DOCX_TOC_BOOKMARK = "toc_{n:03d}_{slug}"
DOCX_BOOKMARK_MAX = 40
DOCX_NOTE_BOOKMARK = "_RefNote{n}"      # name of the bookmark that wraps the first footnote reference in source footnote merging (n is the footnote sequence number)
DOCX_NOTE_BOOKMARK_ID_BASE = 1000000    # first id of footnote bookmarks. A range that does not overlap the TOC bookmark ids (from 1)
# bookmark for reading pages in the same-page footnote cleanup (n is the citation index). Written only in the typesetting pass that reads pages, never left in the output document
# The name uses letters and digits only. Characters such as the underscore change to another notation when the name becomes a PDF destination name
DOCX_NOTE_PROBE_BOOKMARK = "bwnoteprobe{n}"
DOCX_NOTE_PROBE_ID_BASE = 2000000       # first id of the page-reading bookmarks. A range that does not overlap the TOC bookmark ids and the footnote bookmark ids
# The LibreOffice PDF export option and the poppler command below are the names at the time this script was written. They write bookmarks as PDF destinations and list the page of each destination.
# If the installed version prints the notice that the cleanup was skipped, find the option and command with the same function and replace only the values
SOFFICE_PDF_EXPORT = "pdf:writer_pdf_Export"
SOFFICE_PDF_EXPORT_DESTS = 'pdf:writer_pdf_Export:{"ExportBookmarksToPDFDestination":{"type":"boolean","value":"true"}}'
# Export option that keeps the blank pages of odd-page section breaks (DOCX of build --binding) in the PDF. Added to the export option set
SOFFICE_PDF_KEEP_BLANK = '"IsSkipEmptyPages":{"type":"boolean","value":"false"}'
PDF_DESTS_COMMAND = ("pdfinfo", "-dests")
PDF_TEXT_COMMAND = ("pdftotext",)   # poppler command that prints PDF text with page separators. The TOC page number method uses it to find the marker text of the HWPX lookup copy
PDF_PAGE_SEPARATOR = "\f"           # page separator in the output of PDF_TEXT_COMMAND
# values written to the font table (fontTable). When a document font is missing, Word uses this information to pick a substitute of the same family
# Recorded as roman (serif family) when the English name contains Myeongjo, otherwise swiss (sans-serif family). Character set is Hangul (charset 81)
DOCX_FONT_ALT_NAMES = {"나눔고딕": "NanumGothic", "나눔바른고딕": "NanumBarunGothic"}

# ── Messages ───────────────────────────────────────────────────────────────
MESSAGES = {
    "hitl_page_break": {
        "ko": "[쪽 나눔] 장과 절 {total}개 중 짧은 절 {short}개 (요소 {limit}개 미만): --page-break chapter|section|none 택일을 유저에게 질의",
        "en": "[page-break] {short} of {total} chapters/sections are short (fewer than {limit} elements): ask the user to choose --page-break chapter|section|none"},
    "lint_heading_skip": {
        "ko": "[헤더 건너뜀] '{text}' (#{prev} 다음에 #{cur})",
        "en": "[heading skip] '{text}' (#{cur} right after #{prev})"},
    "lint_square_alone": {
        "ko": "[□ 단독] '{text}' 아래에 ○ 또는 - 서술이 없음",
        "en": "[□ alone] '{text}' has no ○ or - statement under it"},
    "lint_empty_bullet": {
        "ko": "[빈 계위 줄] '{text}' 다음 줄이 계위 기호만 있고 내용이 없어 빈 기호 문단으로 조판됨. 내용을 채우거나 줄을 삭제",
        "en": "[empty level line] the line after '{text}' has only a level mark and no content, so it is typeset as an empty bullet paragraph. "
              "Fill in the content or delete the line"},
    "hitl_long_table": {
        "ko": "[장표] '{title}' {rows}행 표: 유저에게 --long-table engine|split 택일을 질의",
        "en": "[long table] '{title}' {rows}-row table: ask the user to choose --long-table engine|split"},
    "lint_no_caption": {
        "ko": "[표 캡션 없음] 표 앞 줄에 '<표> 제목' 형식 캡션 권장",
        "en": "[no table caption] add a '<표> title' caption line before the table"},
    "lint_footnote_undefined": {
        "ko": "[각주 정의 없음] [^{key}] 참조에 맞는 '[^{key}]: 내용' 정의가 없어 빈 각주로 출력",
        "en": "[footnote undefined] [^{key}] has no '[^{key}]: text' definition and prints as an empty footnote"},
    "lint_footnote_unused": {
        "ko": "[각주 참조 없음] '[^{key}]:' 정의를 참조하는 본문 문단이 없어 출력 안 됨",
        "en": "[footnote unused] no body paragraph references the '[^{key}]:' definition, so it is not printed"},
    "lint_source_no_para": {
        "ko": "[출처 줄 위치] '{text}' 앞에 같은 절의 본문 문단이 없어 ※ 주석 문단으로 출력. 근거 문단 바로 뒤에 둠",
        "en": "[source line position] '{text}' has no body paragraph before it in the same section and prints as a ※ note paragraph. Put it right after the paragraph it supports"},
    "lint_colwidth_alone": {
        "ko": "[열 폭 줄 위치] '{text}' 바로 뒤에 표가 없어 적용 안 됨. 캡션과 표 사이에 둠",
        "en": "[column width line] '{text}' is not followed by a table and is ignored. Put it between the caption and the table"},
    "lint_pagesplit_alone": {
        "ko": "[쪽 경계 줄 위치] '{text}' 바로 뒤에 표가 없어 적용 안 됨. 캡션과 표 사이에 둠",
        "en": "[page boundary line] '{text}' is not followed by a table and is ignored. Put it between the caption and the table"},
    "lint_pagesplit_value": {
        "ko": "[쪽 경계 값] '{text}'를 읽지 못함. 값은 '셀 단위 나눔', '나눔', '나누지 않음' 중 하나로 기재",
        "en": "[page boundary value] cannot read '{text}'. Write one of 'cell', 'line' and 'none'"},
    "lint_summary_title_alone": {
        "ko": "[요약 상자 제목 위치] '{text}' 바로 뒤에 요약 줄이 없어 적용 안 됨. 요약 상자의 첫 요약 줄 바로 앞에 둠",
        "en": "[summary box title position] '{text}' has no summary line right after it and is ignored. Put it right before the first summary line of a summary box"},
    "lint_summary_footnote": {
        "ko": "[요약 상자 각주] '{text}' 상자의 각주 인용 {n}건은 조판에서 제외. 출처는 요약 대상 본문의 근거 문단에 기재",
        "en": "[summary box footnote] {n} footnote reference(s) in the box '{text}' are left out of the typeset document. Put the source on the body paragraph the summary draws on"},
    "lint_fit_value": {
        "ko": "[조판 조정 값] '{text}'의 '{piece}'를 읽지 못함. 항목(장평, 자간, 줄 간격, 그림 크기)과 증감 값을 '장평 -3, 자간 -2' 형식으로 기재. "
              "한 줄로 입력은 '한 줄', '한 줄 3-6열', '한 줄 2-4행', '한 줄 출처' 형식으로 기재",
        "en": "[adjustment value] cannot read '{piece}' in '{text}'. Write an item (ratio, spacing, line, figure size) and a change, as in 'ratio -3, spacing -2'. "
              "Write the one-line item as 'one line', 'one line cols 3-6', 'one line rows 2-4' or 'one line source'"},
    "lint_fit_one_line_cols": {
        "ko": "[조판 조정 값] 표 '{title}'의 한 줄로 입력 열 번호({cols})가 표의 열 수({ncol})를 넘음. 열 번호는 1부터 {ncol}까지",
        "en": "[adjustment value] one-line column number(s) {cols} of table '{title}' exceed its {ncol} columns. Column numbers run from 1 to {ncol}"},
    "lint_fit_one_line_rows": {
        "ko": "[조판 조정 값] 표 '{title}'의 한 줄로 입력 행 번호({rows})가 표의 행 수({nrow})를 넘음. 행 번호는 머리글 행을 포함하여 1부터 {nrow}까지",
        "en": "[adjustment value] one-line row number(s) {rows} of table '{title}' exceed its {nrow} rows. Row numbers run from 1 to {nrow}, header rows included"},
    "lint_fit_figure_target": {
        "ko": "[조판 조정 값] '{text}'의 그림 크기 항목은 바로 다음 요소가 그림이 아니어서 적용되지 않음. 대상 그림 줄 바로 앞에 기재",
        "en": "[adjustment value] the figure size item of '{text}' has no effect because the next element is not a figure. Put the line right before the figure line"},
    "lint_image_text": {
        "ko": "[그림 표기] '{text}' 줄을 그림으로 읽지 못해 표기가 글자로 출력됨. 한 줄에 `![캡션](경로)` 하나만 기재. "
              "크기는 그림 앞의 `(조판 조정: 그림 크기 -10)` 형식의 줄로 지정하고 괄호가 든 파일 이름은 변경",
        "en": "[figure notation] the line '{text}' was not read as a figure, so the notation prints as text. Write one `![caption](path)` alone on its line. "
              "Set the size with a line such as `(조판 조정: 그림 크기 -10)` before the figure, and rename a file whose name has parentheses"},
    "lint_fit_no_begin": {
        "ko": "[조판 조정 구간] '{text}' 앞에 시작 줄이 없음",
        "en": "[adjustment range] '{text}' has no begin line before it"},
    "lint_fit_no_end": {
        "ko": "[조판 조정 구간] 끝 줄이 없어 시작 줄의 조정이 문서 끝까지 적용됨. 구간 뒤에 끝 줄 추가 필요",
        "en": "[adjustment range] no end line, so the begin line applies to the end of the document. Put an end line after the range"},
    "warn_colwidth_value": {
        "ko": "WARN: 표 '{title}' 열 폭 줄 '{spec}'이 양수 목록이 아니어서 자동 산정으로 조판",
        "en": "WARN: table '{title}' column width line '{spec}' is not a list of positive numbers; automatic sizing used"},
    "warn_colwidth_count": {
        "ko": "WARN: 표 '{title}' 열 폭 값 {n}개가 열 수 {ncol}개와 달라 자동 산정으로 조판",
        "en": "WARN: table '{title}' has {n} column width values for {ncol} columns; automatic sizing used"},
    "warn_colwidth_over": {
        "ko": "WARN: 표 '{title}' 열 폭 합계 {total}%가 {limit}%를 넘어 자동 산정으로 조판",
        "en": "WARN: table '{title}' column widths sum to {total}%, over {limit}%; automatic sizing used"},
    "warn_colwidth_nowrap": {
        "ko": "WARN: 표 '{title}' 열 폭 합계 {total}%가 줄바꿈 없는 폭 {nowrap}%를 {tol}%p 이상 넘음. 넘는 폭은 줄 수를 줄이지 않음. 결함 수정용 열 폭 줄이면 합계를 {nowrap}% 이하로 조정. 지정값으로 조판",
        "en": "WARN: table '{title}' column widths sum to {total}%, {tol} percentage points or more above the no-wrap width {nowrap}%. Width beyond it does not reduce line count. For a column width line that fixes a defect, lower the sum to {nowrap}% or less. Typeset with the given values"},
    "info_colwidth": {
        "ko": "INFO: 표 '{title}' ○ 계위 폭 대비 현재 폭 {cur}% (열별 {cur_cols}), 줄바꿈 없는 폭 {nowrap}% (열별 {nowrap_cols})",
        "en": "INFO: table '{title}' as % of the ○ level width: current {cur}% (columns {cur_cols}), no-wrap {nowrap}% (columns {nowrap_cols})"},
    "info_figure_size": {
        "ko": "INFO: [그림 크기] 그림 '{title}' 폭 {w}mm, 높이 {h}mm (기준 크기의 {pct}%{note}). 렌더 PNG에서 그림이 자연스러운지 확인",
        "en": "INFO: [figure size] figure '{title}' is {w}mm wide and {h}mm high ({pct}% of the base size{note}). Check in the rendered PNGs that the figure looks natural"},
    "figure_size_limited": {"ko": ", 지정한 {req}%를 허용 범위로 제한", "en": ", limited from the {req}% written"},
    "warn_image_missing": {"ko": "WARN: 이미지 없음 {path}", "en": "WARN: image not found {path}"},
    "err_no_hwpx": {
        "ko": f"ERROR: python-hwpx 또는 python-hwpx-automation 미설치 ({{err}}). `pip install {HWPX_PIP_SPEC}` 후 재실행",
        "en": f"ERROR: python-hwpx or python-hwpx-automation is not installed ({{err}}). Run `pip install {HWPX_PIP_SPEC}` and retry"},
    "err_hwpx_version": {
        "ko": f"ERROR: 설치된 python-hwpx {{found}}은 지원 범위 밖. `pip install {HWPX_PIP_SPEC}` 후 재실행",
        "en": f"ERROR: the installed python-hwpx {{found}} is outside the supported range. Run `pip install {HWPX_PIP_SPEC}` and retry"},
    "err_no_docx": {
        "ko": "ERROR: python-docx 미설치. `pip install -U python-docx` 후 재실행",
        "en": "ERROR: python-docx is not installed. Run `pip install -U python-docx` and retry"},
    "err_skeleton_zip": {
        "ko": "ERROR: 스켈레톤 zip 손상 항목 {item}. 양식 파일을 다시 확인",
        "en": "ERROR: skeleton zip has a corrupt entry {item}. Check the form file"},
    "err_skeleton_load": {
        "ko": "ERROR: 스켈레톤 로드 실패 ({err}). python-hwpx 버전 문제 가능성. `pip show python-hwpx` 확인 후 "
              f"`pip install {HWPX_VERIFIED_PIP_SPEC}`로 동작 확인 버전 재설치. "
              "이후에도 실패하면 이 스크립트의 실패 호출부를 수정 (python-hwpx API로 문서를 새로 조립하는 우회는 결함)",
        "en": "ERROR: failed to load the skeleton ({err}). Likely a python-hwpx version issue: check `pip show python-hwpx` "
              f"and reinstall the verified version with `pip install {HWPX_VERIFIED_PIP_SPEC}`. "
              "If it still fails, fix the failing call site in this script (assembling the document directly with the python-hwpx API is a defect)"},
    "err_missing_styles": {
        "ko": "ERROR: 스켈레톤에 없는 스타일 {names}: 프로파일 수정 또는 `skeleton` 명령으로 스타일 목록 확인",
        "en": "ERROR: styles missing from the skeleton {names}: fix the profile or list the styles with the `skeleton` command"},
    "err_no_skeleton": {"ko": "ERROR: 스켈레톤 없음 {path}", "en": "ERROR: skeleton not found {path}"},
    "warn_no_style": {
        "ko": "WARN: 프로파일에 '{role}' 스타일 없음 → 바탕글로 출력. 파생, 스켈레톤 추가, 기존 계위 흡수 중 유저 택일 필요",
        "en": "WARN: profile has no '{role}' style, using the body style. Ask the user to derive, add to the skeleton, or merge into an existing level"},
    "warn_no_toc_style": {
        "ko": "WARN: 프로파일에 목차 스타일(toc_chapter, toc_section)이 없어 --toc 생략",
        "en": "WARN: the profile has no TOC styles (toc_chapter, toc_section); --toc skipped"},
    "warn_hmerge_overlap": {
        "ko": "WARN: 표 {row}행 {c0}-{c1}열 가로 병합이 세로 병합과 겹쳐 생략",
        "en": "WARN: horizontal merge at row {row}, columns {c0}-{c1} overlaps a vertical merge; skipped"},
    "info_column_merged": {
        "ko": "INFO: 표 '{title}'의 {cols}번째 열은 모든 행에서 왼쪽 칸에 병합됨. 해당 열의 폭을 왼쪽 열에 합쳐 조판",
        "en": "INFO: column(s) {cols} of table '{title}' are merged into the left cell in every row. Typeset with their widths added to the left column"},
    "err_image_ref": {
        "ko": "ERROR: 그림 바이너리 참조 누락 ({path}). python-hwpx media.add_image 반환값 확인 필요",
        "en": "ERROR: picture binary reference missing ({path}). Check the python-hwpx media.add_image return value"},
    "warn_schema": {"ko": "WARN: 스키마 검증 이슈 {n}건", "en": "WARN: {n} schema validation issues"},
    "manifest_fixed": {
        "ko": "이미지 매니페스트 누락 {n}건 등록",
        "en": "Registered {n} image(s) missing from the manifest"},
    "toc_no_numbers": {
        "ko": "목차 항목 {n}건 ({fmt}, 쪽번호 없음)", "en": "{n} TOC entries ({fmt}, no page numbers)"},
    "toc_hwpx": {
        "ko": "목차 항목 {n}건, 책갈피와 쪽 참조 {refs}건 (hwpx). 쪽번호는 자리 표시 값 '{mark}'이며 한/글이 문서를 불러올 때 실제 쪽으로 계산",
        "en": "{n} TOC entries, {refs} bookmarks and page references (hwpx). Page numbers hold the placeholder '{mark}'; Hangul computes the real pages when it loads the document"},
    "toc_docx": {
        "ko": "목차 항목 {n}건, 책갈피와 쪽 참조 {refs}건 (docx). 쪽번호는 자리 표시 값 '{mark}'이며 Word에서 Ctrl+A 후 F9로 실제 쪽을 계산",
        "en": "{n} TOC entries, {refs} bookmarks and page references (docx). Page numbers hold the placeholder '{mark}'; Word computes the real pages with Ctrl+A then F9"},
    "toc_renderer": {
        "ko": "목차 항목 {n}건, 렌더러 쪽번호 {n}건 ({fmt}, {renderer}). 쪽번호는 일반 글자이며 한/글과 Word가 다시 계산하지 않음",
        "en": "{n} TOC entries, {n} renderer page numbers ({fmt}, {renderer}). The page numbers are plain text; Hangul and Word do not recalculate them"},
    "err_toc_pages_alone": {
        "ko": "ERROR: --toc-pages rhwp|soffice는 --toc, --page-number와 함께 지정",
        "en": "ERROR: pass --toc-pages rhwp|soffice together with --toc and --page-number"},
    "info_toc_pages_fallback": {
        "ko": "INFO: [목차 쪽번호 방식] {fmt}의 쪽을 조회하지 못해 책갈피 방식으로 조판 ({why})",
        "en": "INFO: [TOC page number method] the pages of the {fmt} could not be read, so the document is typeset with the bookmark method ({why})"},
    "why_no_hwpx_marks": {
        "ko": "LibreOffice(H2Orestart)와 poppler의 표식 쪽 조회 불가",
        "en": "LibreOffice (H2Orestart) and poppler could not report the marker pages"},
    "why_toc_pages_missing": {
        "ko": "쪽을 찾지 못한 항목 {n}건: {items}", "en": "{n} entries without a page: {items}"},
    "err_toc_scope": {
        "ko": "ERROR: {option}에 쓸 수 없는 항목 {items}. 쓸 수 있는 항목: {allowed}",
        "en": "ERROR: {option} does not accept {items}. Allowed items: {allowed}"},
    "err_toc_scope_alone": {
        "ko": "ERROR: --toc-scope는 --toc와 함께 지정", "en": "ERROR: pass --toc-scope together with --toc"},
    "err_header_align": {
        "ko": "ERROR: --header의 align에 쓸 수 없는 값 '{value}'. 쓸 수 있는 값: {allowed}",
        "en": "ERROR: align in --header does not accept '{value}'. Allowed values: {allowed}"},
    "static_state_updated": {"ko": "갱신됨", "en": "updated"},
    "static_state_placeholder": {"ko": "자리 표시 값", "en": "placeholder"},
    "static_counts": {"ko": "항목 종류별 건수: {counts}", "en": "Items by kind: {counts}"},
    "static_need_scope": {
        "ko": "정적화할 범위를 --scope로 지정 (쉼표 구분 또는 {all}). 파일은 바꾸지 않음",
        "en": "Pass the scope to make static with --scope (comma-separated or {all}). The file is unchanged"},
    "err_static_no_refs": {
        "ko": "ERROR: 쪽 참조가 가리키는 책갈피 없음 (목차 쪽번호를 넣지 않았거나 이미 정적화한 파일)",
        "en": "ERROR: no bookmark is targeted by a page reference (no TOC page numbers, or the file is already static)"},
    "warn_static_skipped_hwpx": {
        "ko": "WARN: 쪽번호를 갱신하지 않은 {n}건은 정적화하지 않음. 한/글에서 열어 저장한 파일을 다시 제출: {items}",
        "en": "WARN: {n} items whose page numbers were not updated are left as they are. Open the file in Hangul, save it and submit it again: {items}"},
    "warn_static_skipped_docx": {
        "ko": "WARN: 쪽번호를 갱신하지 않은 {n}건은 정적화하지 않음. Word에서 Ctrl+A 후 F9로 갱신하여 저장한 파일을 다시 제출: {items}",
        "en": "WARN: {n} items whose page numbers were not updated are left as they are. Update them in Word with Ctrl+A then F9, save and submit the file again: {items}"},
    "static_none": {
        "ko": "정적화한 항목 없음. 파일은 바꾸지 않음", "en": "Nothing was made static. The file is unchanged"},
    "err_static_same_path": {
        "ko": "ERROR: 제출 파일과 같은 경로에는 쓰지 않음. -o로 다른 경로 지정",
        "en": "ERROR: the output must not overwrite the submitted file. Pass another path with -o"},
    "static_ok": {
        "ko": "OK: {out} (정적화 {done}건, 건너뜀 {skipped}건, 책갈피와 쪽 참조 유지 {kept}건)",
        "en": "OK: {out} ({done} made static, {skipped} skipped, {kept} bookmarks and page references kept)"},
    "build_ok": {"ko": "OK: {out} (요소 {n}, 각주 {fn}{notes})", "en": "OK: {out} ({n} elements, {fn} footnotes{notes})"},
    "part_list_head": {
        "ko": "구간 {n}개 (쪽 나눔 {page_break}). 구간은 새 쪽에서 시작하는 단위이며 번호를 --part N 또는 --part N-M으로 지정",
        "en": "{n} parts (page break {page_break}). A part starts on a new page; pass its number as --part N or --part N-M"},
    "part_list_row": {"ko": "  {no:>3}  요소 {count:>4}  {title}", "en": "  {no:>3}  {count:>4} elements  {title}"},
    "part_built": {
        "ko": "구간 조판: {total}개 구간 중 {spec} ({title}). {pages}. 표지와 목차는 생략, 각주 번호는 {note}부터, 쪽번호와 캡션 번호는 이 파일 안에서 계산",
        "en": "Part build: {spec} of {total} parts ({title}). {pages}. The cover and the table of contents are left out; "
              "footnote numbers start at {note}; page and caption numbers are counted within this file"},
    "part_pages_both": {"ko": "첫 쪽과 마지막 쪽은 안내 쪽이며 검수 대상은 그 사이의 쪽",
                        "en": "The first and the last page are guide pages; review the pages between them"},
    "part_pages_lead": {"ko": "첫 쪽은 안내 쪽이며 검수 대상은 2쪽부터", "en": "The first page is a guide page; review from page 2"},
    "part_pages_trail": {"ko": "마지막 쪽은 안내 쪽이며 검수 대상은 그 앞 쪽까지", "en": "The last page is a guide page; review up to the page before it"},
    "part_pages_none": {"ko": "안내 쪽 없음", "en": "No guide pages"},
    "part_lead": {
        "ko": "[구간 조판] {total}개 구간 중 {spec}. 이 쪽은 구간 앞에 두는 안내 쪽이며 구간은 다음 쪽에서 시작",
        "en": "[Part build] {spec} of {total} parts. This guide page comes before the part; the part starts on the next page"},
    "part_trail": {
        "ko": "[구간 조판] {total}개 구간 중 {spec}의 끝. 이 쪽은 구간 뒤에 두는 안내 쪽",
        "en": "[Part build] End of {spec} of {total} parts. This guide page comes after the part"},
    "err_part_spec": {
        "ko": "ERROR: --part에 쓸 수 없는 값 '{value}'. 쓸 수 있는 값: list, N, N-M (N과 M은 1부터 {total}까지의 구간 번호)",
        "en": "ERROR: --part does not accept '{value}'. Allowed values: list, N, N-M (N and M are part numbers from 1 to {total})"},
    "build_notes_merged": {"ko": ", 각주 통합 {merged}건", "en": ", {merged} merged footnote references"},
    "build_summary_boxes": {"ko": ", 요약 상자 {n}개", "en": ", {n} summary boxes"},
    "build_one_line": {"ko": ", 한 줄로 입력 {n}건", "en": ", {n} one-line settings"},
    "warn_one_line_para": {
        "ko": "WARN: [한 줄로 입력] '{text}' 추정 {item} {value}% (알림 기준 {limit}% 미만). 압축 폭이 크므로 렌더 PNG에서 글자의 겹침과 폭을 확인하고 "
              "압축이 부자연스러우면 줄 정리에서 고른 단계의 수단으로 대체 (references/layout.md 조판 조정 절)",
        "en": "WARN: [one line] '{text}' needs an estimated {item} of {value}% (below the notice threshold of {limit}%). The squeeze is large, "
              "so check the render PNG for overlapping or narrow glyphs and switch to the means of the level chosen for line tidying when the squeeze looks unnatural "
              "(Typesetting adjustment section of references/layout.md)"},
    "warn_one_line_table": {
        "ko": "WARN: [한 줄로 입력] 표 '{title}'의 칸 {n}개가 알림 기준 {limit}% 미만의 {item} 필요 (최저 추정 {item} {value}%, '{text}'). 압축 폭이 크므로 "
              "렌더 PNG에서 글자의 겹침과 폭을 확인하고 압축이 부자연스러우면 줄 정리에서 고른 단계의 수단이나 열 폭 조정으로 대체 (references/layout.md 조판 조정 절)",
        "en": "WARN: [one line] {n} cell(s) of table '{title}' need a {item} below the notice threshold of {limit}% (lowest estimate {value}%, '{text}'). "
              "The squeeze is large, so check the render PNG for overlapping or narrow glyphs and switch to the means of the level chosen for line tidying or a column width change "
              "when the squeeze looks unnatural (Typesetting adjustment section of references/layout.md)"},
    "one_line_item_spacing": {"ko": "자간", "en": "letter spacing"},
    "one_line_item_ratio": {"ko": "장평", "en": "character width"},
    "info_break_options_user_form": {
        "ko": "INFO: [문단 나눔 설정] 유저 양식은 양식 스타일의 설정을 유지하므로 --keep-next와 --widow-orphan을 적용하지 않음",
        "en": "INFO: [paragraph break settings] a user form keeps the settings of its own styles, so --keep-next and --widow-orphan are not applied"},
    "build_notes_dropped": {"ko": ", 쪽 중복 각주 정리 {dropped}건", "en": ", {dropped} same-page duplicate footnotes removed"},
    "err_note_repeat_alone": {
        "ko": "ERROR: --footnote-repeat는 --footnote-merge와 함께 지정",
        "en": "ERROR: pass --footnote-repeat together with --footnote-merge"},
    "info_page_dedupe_kept": {
        "ko": "INFO: [쪽 중복 각주 정리] 각주 {n}건은 정리할 때마다 남긴 각주와 다른 쪽으로 옮겨져 유지",
        "en": "INFO: [same-page footnote cleanup] {n} footnotes were kept because each cleanup moved them to a different page from the remaining footnote"},
    "info_page_dedupe_no_pages": {
        "ko": "INFO: [쪽 중복 각주 정리] 쪽 배치를 판별하지 못해 정리 생략 ({why}). 중복 각주는 그대로 조판",
        "en": "INFO: [same-page footnote cleanup] skipped because the page layout could not be read ({why}). Duplicate footnotes are typeset as they are"},
    "info_page_dedupe_unsettled": {
        "ko": "INFO: [쪽 중복 각주 정리] 조판과 쪽 판별을 {n}회 반복해도 정리 대상이 정해지지 않아 정리 생략. 중복 각주는 그대로 조판",
        "en": "INFO: [same-page footnote cleanup] skipped because the targets did not settle after {n} rounds of typesetting and page reading. Duplicate footnotes are typeset as they are"},
    "err_binding_page_break": {
        "ko": "ERROR: --binding은 장이 새 쪽에서 시작하는 문서에 적용. --page-break chapter 또는 section과 함께 지정",
        "en": "ERROR: --binding applies to documents whose chapters start on a new page; pass it with --page-break chapter or section"},
    "info_binding_no_pages": {
        "ko": "INFO: [제본용 쪽 맞춤] hwpx의 쪽 배치를 조회하지 못해 표지 뒤의 빈 쪽만 삽입 ({why}). "
              "본문 앞과 장 앞의 빈 쪽은 한/글에서 쪽 수를 확인하여 추가",
        "en": "INFO: [binding page alignment] the page layout of the hwpx could not be read, so only the blank page after the cover "
              "is inserted ({why}). Add the blank pages before the body and before chapters in Hangul after checking the page count"},
    "binding_hwpx": {
        "ko": "제본용 쪽 맞춤 (hwpx): 빈 쪽 {blanks}쪽 삽입. 본문과 새 쪽에서 시작하는 장 {chapters}개가 홀수 쪽에서 시작 (rhwp 쪽 배치 기준). "
              "한/글의 쪽 배치가 다른 문서는 한/글에서 빈 쪽을 추가하거나 삭제",
        "en": "Binding page alignment (hwpx): {blanks} blank pages inserted. The body and the {chapters} chapters that start on a new page "
              "begin on odd pages (by the rhwp page layout). Where Hangul lays out pages differently, add or delete blank pages in Hangul"},
    "warn_binding_hwpx": {
        "ko": "WARN: [제본용 쪽 맞춤] 빈 쪽 {blanks}쪽을 삽입한 hwpx에서 홀수 쪽 시작을 확인하지 못한 자리 {even}건. "
              "렌더링 PNG에서 본문과 장의 첫 쪽을 확인",
        "en": "WARN: [binding page alignment] after inserting {blanks} blank pages into the hwpx, {even} starts could not be confirmed on odd pages. "
              "Check the first page of the body and of each chapter in the rendered PNGs"},
    "binding_docx": {
        "ko": "제본용 쪽 맞춤 (docx): 홀수 쪽 구역 나눔 {sections}개 적용. 빈 쪽은 Word가 인쇄와 PDF 저장에서 삽입하며 편집 화면에는 표시되지 않음",
        "en": "Binding page alignment (docx): {sections} odd-page section breaks applied. Word inserts the blank pages when printing and saving as PDF; "
              "the editing view does not show them"},
    "why_no_rhwp_pages": {
        "ko": "rhwp {cmd} 명령의 쪽 배치 출력 없음", "en": "no page layout output from rhwp {cmd}"},
    "why_no_docx_pages": {
        "ko": "LibreOffice와 poppler의 책갈피 쪽 조회 불가", "en": "LibreOffice and poppler could not report the bookmark pages"},
    "err_docx_builtin_only": {
        "ko": "ERROR: DOCX는 내장 양식(chapter, flat)만 지원. 유저 HWPX 양식은 HWPX 산출에만 사용",
        "en": "ERROR: DOCX supports the built-in forms (chapter, flat) only. User HWPX forms apply to HWPX output"},
    "err_format": {
        "ko": "ERROR: 산출 파일 확장자는 .hwpx 또는 .docx",
        "en": "ERROR: the output file extension must be .hwpx or .docx"},
    "err_no_input": {"ko": "ERROR: 입력 파일 없음: {path}", "en": "ERROR: input file not found: {path}"},
    "skeleton_ok": {
        "ko": "OK: {out} ({size} bytes, 구역 {sec})", "en": "OK: {out} ({size} bytes, section {sec})"},
    "skeleton_styles": {"ko": "스타일: {names}", "en": "Styles: {names}"},
    "skeleton_bullets": {"ko": "글머리: {bullets}", "en": "Bullets: {bullets}"},
    "skeleton_profile": {
        "ko": "프로파일 초안: {path}: null 항목은 스타일명을 직접 지정한 뒤 build --profile 로 전달",
        "en": "Profile draft: {path}: fill the null entries with style names, then pass it to build --profile"},
    "builtin_ok": {"ko": "OK: 내장 양식 {form} → {out}", "en": "OK: built-in form {form} -> {out}"},
    "export_ok": {"ko": "OK: {out} ({n}자{extra})", "en": "OK: {out} ({n} chars{extra})"},
    "export_hier": {"ko": ", 계위 복원", "en": ", levels restored"},
    "fill_cells": {"ko": "표 셀: 적용 {ok} 실패 {fail}", "en": "Table cells: applied {ok}, failed {fail}"},
    "fill_cell_failed": {"ko": "  실패: {path} ({reason})", "en": "  failed: {path} ({reason})"},
    "fill_ok": {"ko": "OK: 텍스트 치환 {n}건 → {out}", "en": "OK: {n} text replacements -> {out}"},
    "err_memo_format": {"ko": "ERROR: memo는 HWPX 전용 ({path})", "en": "ERROR: memo is HWPX only ({path})"},
    "err_memo_spec": {"ko": "ERROR: 메모 JSON 오류: {err}", "en": "ERROR: memo JSON error: {err}"},
    "memo_where_body": {"ko": "본문", "en": "body"},
    "memo_where_cell": {"ko": "표 셀 {row}행 {col}열", "en": "table cell row {row} col {col}"},
    "memo_added": {"ko": "메모 {i}: 추가 [{where}] {para} ← {text}", "en": "memo {i}: added [{where}] {para} <- {text}"},
    "memo_exists": {
        "ko": "메모 {i}: 건너뜀 (같은 문단에 같은 내용의 메모가 있음) [{where}] {para}",
        "en": "memo {i}: skipped (the paragraph already has a memo with the same text) [{where}] {para}"},
    "err_memo_not_found": {
        "ko": "ERROR: 메모 {i}: '{at}' 문구가 든 본문 문단이나 표 셀이 없음",
        "en": "ERROR: memo {i}: no body paragraph or table cell holds the phrase '{at}'"},
    "err_memo_elsewhere": {
        "ko": "ERROR: 메모 {i}: '{at}' 문구가 메모 대상 밖의 자리({places})에만 있음. 메모 대상은 본문 문단과 표 셀",
        "en": "ERROR: memo {i}: the phrase '{at}' is only in places outside the memo targets ({places}). "
              "Memo targets are body paragraphs and table cells"},
    "err_memo_ambiguous": {
        "ko": "ERROR: 메모 {i}: '{at}' 문구가 든 문단이 {n}개. at 문구를 한 문단에만 나오는 문구로 바꾸거나 nth에 아래 순번을 지정",
        "en": "ERROR: memo {i}: {n} paragraphs hold the phrase '{at}'. Change at to a phrase found in one paragraph only, "
              "or set nth to one of the numbers below"},
    "err_memo_nth_range": {
        "ko": "ERROR: 메모 {i}: '{at}' 문구가 든 문단은 {n}개이며 nth {nth}에 해당하는 문단이 없음",
        "en": "ERROR: memo {i}: nth {nth} is beyond the {n} paragraphs that hold the phrase '{at}'"},
    "memo_candidate": {"ko": "    {k}. [{where}] {para}", "en": "    {k}. [{where}] {para}"},
    "err_memo_refused": {
        "ko": "ERROR: 메모 {i}: python-hwpx가 메모 삽입을 거부 ({detail}). match는 문단 안에서 글자 모양이 같은 한 구간에 든 글자로 지정",
        "en": "ERROR: memo {i}: python-hwpx refused the memo ({detail}). Set match to characters that lie within one stretch "
              "of the same character shape in the paragraph"},
    "err_memo_unsaved": {
        "ko": "ERROR: 메모를 삽입하지 못한 항목 {n}건. 파일은 바꾸지 않음. 메모 JSON을 고친 뒤 재실행",
        "en": "ERROR: {n} entries could not be attached. The file is unchanged. Fix the memo JSON and run again"},
    "err_memo_verify": {
        "ko": "ERROR: 저장한 파일의 메모 {found}건이 기대한 {expected}건과 다름 ({out})",
        "en": "ERROR: the saved file holds {found} memos, not the expected {expected} ({out})"},
    "memo_list_head": {"ko": "문서의 메모 {n}건", "en": "Memos in the document: {n}"},
    "memo_list_line": {"ko": "  {k}. {para} ← {text}{author}", "en": "  {k}. {para} <- {text}{author}"},
    "memo_list_author": {"ko": " (작성자 {author})", "en": " (author {author})"},
    "memo_list_unanchored": {"ko": "(문단에 연결되지 않은 메모)", "en": "(memo not anchored to a paragraph)"},
    "memo_unchanged": {"ko": "추가한 메모 없음. 파일은 바꾸지 않음", "en": "No memo added. The file is unchanged"},
    "memo_ok": {
        "ko": "OK: 메모 추가 {added}건, 건너뜀 {skipped}건 → {out}",
        "en": "OK: {added} memos added, {skipped} skipped -> {out}"},
    "err_no_rhwp": {
        "ko": "ERROR: rhwp 미확보: references/renderers.md 절차로 확보 후 --rhwp 경로 지정 또는 scripts/rhwp/ 에 배치",
        "en": "ERROR: rhwp not available: obtain it per references/renderers.md, then pass --rhwp or place it in scripts/rhwp/"},
    "err_rhwp_command": {
        "ko": "ERROR: 이 rhwp 버전에 {cmd} 명령이 없음: `rhwp --help`에서 같은 기능의 명령을 찾아 config.py의 값을 교체 "
              "(인자 형식이 다르면 render.py의 호출부도 수정)",
        "en": "ERROR: this rhwp version has no {cmd} command: find the command with the same function in `rhwp --help` "
              "and replace the value in config.py (update the call in render.py if the arguments differ)"},
    "err_rhwp_failed": {
        "ko": "ERROR: rhwp 변환 실패 (문서 결함 신호일 수 있음): {detail}",
        "en": "ERROR: rhwp conversion failed (may signal a document defect): {detail}"},
    "err_rhwp_png_failed": {
        "ko": "ERROR: rhwp 쪽 PNG 출력 실패: 쪽 PNG 출력 기능 없이 빌드된 실행 파일일 수 있음. "
              "references/renderers.md의 PNG 모드 절에 따라 해당 기능을 갖춘 실행 파일을 확보: {detail}",
        "en": "ERROR: rhwp page PNG output failed: the executable may be built without the page PNG output feature. "
              "Obtain an executable that has the feature per the PNG mode section of references/renderers.md: {detail}"},
    "err_no_pillow": {
        "ko": "ERROR: pillow 미설치: PNG 모드의 PDF 구성에 필요. SKILL.md 준비 절의 의존성 설치 후 재실행",
        "en": "ERROR: pillow is not installed: PNG mode needs it to build the PDF. Install the dependencies in the SKILL.md Preparation section and retry"},
    "warn_png_mode_engine": {
        "ko": "WARN: PNG 모드는 HWPX의 rhwp 경로에만 적용. {engine} 경로는 PDF 출력 명령으로 렌더",
        "en": "WARN: PNG mode applies only to the rhwp route of HWPX. The {engine} route renders with the PDF output command"},
    "err_no_soffice": {
        "ko": "ERROR: LibreOffice 미확보: references/renderers.md의 설치 절차 참조",
        "en": "ERROR: LibreOffice not available: see the install steps in references/renderers.md"},
    "err_soffice_failed": {
        "ko": "ERROR: LibreOffice 변환 실패: H2Orestart 확장 미설치(HWPX)이거나 문서 결함(요소 순서, 참조 ID) 신호: {detail}",
        "en": "ERROR: LibreOffice conversion failed: H2Orestart extension missing (HWPX) or a document defect (element order, reference IDs): {detail}"},
    "err_no_renderer": {
        "ko": "ERROR: 렌더러 없음: rhwp 또는 LibreOffice(+H2Orestart) 확보 후 재실행 (references/renderers.md)",
        "en": "ERROR: no renderer: obtain rhwp or LibreOffice (+H2Orestart) and retry (references/renderers.md)"},
    "render_ok": {"ko": "OK[{engine}]: {pdf} → {outdir}/ ({n}쪽)", "en": "OK[{engine}]: {pdf} -> {outdir}/ ({n} pages)"},
    "info_part_review": {
        "ko": "INFO: [대형 문서] 렌더 {n}쪽이 구간 검수의 기준 {limit}쪽을 넘음. 쪽 PNG를 열람하기 전에 references/segment-review.md를 읽고 구간 검수로 진행 "
              "(구간 검수를 이미 적용 중이면 그 절차의 현재 단계를 계속 수행)",
        "en": "INFO: [Large document] The render has {n} pages, more than the part review threshold of {limit}. Read references/segment-review.md "
              "before opening the page PNGs and go on with the part review (when the part review is already in progress, continue its current step)"},
    "render_pdf_only": {
        "ko": "OK[{engine}]: {pdf} (pdftoppm 부재로 PNG 생략)", "en": "OK[{engine}]: {pdf} (pdftoppm missing, PNG skipped)"},
    "check_images": {
        "ko": "이미지: BinData {files}, binItem {items}, 매니페스트 {manifest}, 본문 참조 {refs}",
        "en": "Images: BinData {files}, binItem {items}, manifest {manifest}, body references {refs}"},
    "check_schema": {"ko": "스키마 검증: 이슈 {n}건", "en": "Schema validation: {n} issues"},
    "check_manifest_missing": {"ko": "매니페스트 미등록 이미지: {items}", "en": "Images missing from the manifest: {items}"},
    "check_bin_missing": {"ko": "binItem에 대응하는 BinData 파일 없음: {items}", "en": "No BinData file for binItem: {items}"},
    "check_ref_missing": {"ko": "본문 참조에 대응하는 BinData 없음: {items}", "en": "No BinData for body reference: {items}"},
    "warn_verify_missing": {
        "ko": "WARN: rhwp {cmd} 명령이 이 버전에 없어 생략: `rhwp --help`에서 기대 조건 검증 기능의 명령을 찾아 config.py의 값을 교체",
        "en": "WARN: rhwp has no {cmd} command in this version; skipped. Find the expectation-check command in `rhwp --help` and update config.py"},
    "warn_table_break_head": {
        "ko": "WARN: 표 '{title}' {page}쪽에 본문 행 없이 머리글 행만 놓임(단위 행 포함). 머리글 행이 첫 본문 행과 같은 쪽에 놓이도록 조정 (references/layout.md 조판 조정 절의 셀 맞춤)",
        "en": "WARN: table '{title}' has only header rows (unit row included) and no body row on page {page}. Adjust the layout so that the header rows share a page with the first body row (cell fitting in the Typesetting adjustment section of references/layout.md)"},
    "warn_table_break_source": {
        "ko": "WARN: 표 '{title}' {page}쪽에 본문 행 없이 출처 행만 놓임(※ 주석 행 포함). 출처 행이 마지막 본문 행과 같은 쪽에 놓이도록 조정 (references/layout.md 조판 조정 절의 셀 맞춤)",
        "en": "WARN: table '{title}' has only source rows (※ note rows included) and no body row on page {page}. Adjust the layout so that the source rows share a page with the last body row (cell fitting in the Typesetting adjustment section of references/layout.md)"},
    "info_table_break_skipped": {
        "ko": "INFO: rhwp {cmd} 명령의 쪽 배치 출력을 읽지 못해 나뉜 표의 행 배치 점검 생략. 쪽 PNG에서 머리글 행만 놓인 쪽과 출처 행만 놓인 쪽을 확인",
        "en": "INFO: could not read the page layout output of rhwp {cmd}; the row placement check of split tables is skipped. Check the page PNGs for pages that hold only header rows or only source rows"},
    "warn_page_end_title": {
        "ko": "WARN: {page}쪽 끝에 {titles}만 놓이고 아래 내용이 다음 쪽에서 시작. 제목과 □가 아래 내용과 같은 쪽에 놓이도록 조정 (references/layout.md 쪽 채움 절)",
        "en": "WARN: page {page} ends with {titles} and the content below starts on the next page. Adjust the layout so that headings and □ lines share a page with the content below (Page fill section of references/layout.md)"},
    "info_page_end_title": {
        "ko": "INFO: {page}쪽 끝에 {titles}만 놓임(rhwp 근사 표시). 이 문단은 다음 문단과 같은 쪽에 두는 설정이 있어 한/글에서 아래 내용과 같은 쪽에 배치됨. "
              "원고 유지 (references/layout.md 쪽 채움 절)",
        "en": "INFO: page {page} ends with only {titles} (rhwp approximate display). These paragraphs have the keep-with-next setting, so Hangul places them "
              "on the same page as the content below. Keep the manuscript as it is (Page fill section of references/layout.md)"},
    "warn_page_end_title_unset": {
        "ko": "WARN: {page}쪽 끝에 {titles}만 놓이고 아래 내용이 다음 쪽에서 시작. 이 문단은 다음 문단과 같은 쪽에 두는 설정이 꺼져 있어 한/글에서도 쪽 끝에 남음. "
              "제목과 □가 아래 내용과 같은 쪽에 놓이도록 조정 (references/layout.md 쪽 채움 절)",
        "en": "WARN: page {page} ends with {titles} and the content below starts on the next page. The keep-with-next setting is off for these paragraphs, "
              "so Hangul also leaves them at the end of the page. Adjust the layout so that headings and □ lines share a page with the content below "
              "(Page fill section of references/layout.md)"},
    "info_widow_line": {
        "ko": "INFO: {page}쪽과 {next_page}쪽에 걸친 문단 '{text}'의 {side} 한 줄만 떨어져 놓임(rhwp 근사 표시). 이 문단은 외톨이줄 보호 설정이 있어 "
              "한/글에서 문단의 줄이 다음 쪽으로 옮겨지고 {page}쪽 아래에 빈 줄이 남음. 원고 유지 (references/layout.md 쪽 채움 절)",
        "en": "INFO: the paragraph '{text}' spans pages {page} and {next_page} with only its {side} line apart (rhwp approximate display). The paragraph has widow and orphan "
              "control, so Hangul moves lines of the paragraph to the next page and leaves blank lines at the bottom of page {page}. Keep the manuscript as it is "
              "(Page fill section of references/layout.md)"},
    "widow_side_first": {"ko": "첫", "en": "first"},
    "widow_side_last": {"ko": "마지막", "en": "last"},
    "info_page_end_title_skipped": {
        "ko": "INFO: rhwp {cmd} 명령의 쪽 배치 출력을 읽지 못해 쪽 끝 제목 점검 생략. 쪽 PNG에서 쪽 끝에 놓인 제목과 □를 확인",
        "en": "INFO: could not read the page layout output of rhwp {cmd}; the page-end heading check is skipped. Check the page PNGs for headings and □ lines placed at the end of a page"},
    "verify_result": {"ko": "rhwp verify: {verdict} {items}", "en": "rhwp verify: {verdict} {items}"},
    "verify_parse_fail": {"ko": "rhwp verify 출력 해석 실패: {out}", "en": "Could not parse rhwp verify output: {out}"},
    "docx_check_parts": {
        "ko": "DOCX 구성: 문단 {paras}, 표 {tables}, 그림 {images}, 각주 {notes}, 목차 쪽 참조 {toc}",
        "en": "DOCX parts: {paras} paragraphs, {tables} tables, {images} images, {notes} footnotes, TOC page references {toc}"},
    "docx2md_keys": {
        "ko": "키 = 스타일명|들여쓰기(pt*10)|자동번호|선두기호  →  건수, 표본. 대응 JSON 예: {{\"본문|0||□\": \"square\"}}",
        "en": "key = style|indent(pt*10)|autonumber|leading symbol  ->  count, sample. Mapping JSON example: {{\"Body|0||□\": \"square\"}}"},
    "docx2md_key_line": {"ko": "  {key!r}: {n}건  예) {sample}", "en": "  {key!r}: {n}  e.g. {sample}"},
    "docx2md_roles": {
        "ko": "역할: chapter section subsection ganada square circle dash dot note source skip",
        "en": "Roles: chapter section subsection ganada square circle dash dot note source skip"},
    "docx2md_ok": {
        "ko": "OK: {out} (문단 {paras}, 표 {tables}): 표 캡션 <표> 줄과 그림은 원고에서 보완",
        "en": "OK: {out} ({paras} paragraphs, {tables} tables): add <표> caption lines and figures in the manuscript"},
    "xlsx2md_wide": {
        "ko": "WARN: 시트 '{sheet}' 열 {n}개: 행열 전환 또는 표 분할을 유저에게 질의 (--allow-wide 로 그대로 진행)",
        "en": "WARN: sheet '{sheet}' has {n} columns: ask the user to transpose or split (--allow-wide to keep as is)"},
    "xlsx2md_ok": {
        "ko": "OK: {out} (시트 {n}): 캡션 제목, (단위: ) 줄, 자료: 줄은 원고에서 보완",
        "en": "OK: {out} ({n} sheets): add caption titles, (단위: ) lines and source lines in the manuscript"},
    "fonts_header": {
        "ko": "글꼴 | 설치 여부 | KS X 1001 한자 4,620자 | 렌더링 대체 글꼴 | 확보 경로",
        "en": "Font | installed | KS X 1001 Hanja (4,620) | rendering substitute | where to get it"},
    "fonts_row": {"ko": "{face} | {installed} | {hanja} | {sub} | {source}", "en": "{face} | {installed} | {hanja} | {sub} | {source}"},
    "fonts_hanja_yes": {"ko": "모두 있음", "en": "all present"},
    "fonts_hanja_no": {"ko": "빠짐 (한자가 다른 글꼴이나 빈칸으로 표시됨)", "en": "incomplete (Hanja appear in another font or as blanks)"},
    "src_nanum_auto": {
        "ko": "SIL OFL 1.1 무료 글꼴. 한자가 든 네이버 배포본은 공유마당 안심글꼴 또는 운영체제 패키지(fonts-nanum)로 설치. fonts --setup은 한자 없는 Google Fonts 배포본을 내려받음",
        "en": "free font under SIL OFL 1.1; install the NAVER release with Hanja from the Korea Copyright Commission safe-font service (공유마당 안심글꼴) or an OS package (fonts-nanum). fonts --setup downloads the Google Fonts release, which has no Hanja"},
    "src_nanum_manual": {
        "ko": "SIL OFL 1.1 무료 글꼴. 네이버 배포본을 공유마당 안심글꼴 또는 운영체제 패키지(fonts-nanum)로 설치. Google Fonts 저장소에 없어 fonts --setup이 내려받지 않음",
        "en": "free font under SIL OFL 1.1; install the NAVER release from the Korea Copyright Commission safe-font service (공유마당 안심글꼴) or an OS package (fonts-nanum). It is not in the Google Fonts repository, so fonts --setup does not download it"},
    "fonts_yes": {"ko": "설치됨", "en": "installed"},
    "fonts_no": {"ko": "없음", "en": "missing"},
    "fonts_download": {
        "ko": "내려받기: {name} (SIL Open Font License 1.1, {url})",
        "en": "Downloading: {name} (SIL Open Font License 1.1, {url})"},
    "fonts_download_fail": {
        "ko": "WARN: {name} 내려받기 실패 ({err}). 운영체제 패키지(예: fonts-nanum) 설치로 대체 가능",
        "en": "WARN: failed to download {name} ({err}). Installing an OS package (e.g. fonts-nanum) also works"},
    "fonts_config": {
        "ko": "OK: 대체 글꼴 규칙 {path} 기록 (LibreOffice 렌더링에 적용)",
        "en": "OK: wrote substitution rules to {path} (applies to LibreOffice rendering)"},
    "fonts_no_fc": {
        "ko": "WARN: fontconfig 없는 환경. 대체 글꼴 규칙 생략 (Windows와 macOS는 설치된 원래 글꼴 사용)",
        "en": "WARN: no fontconfig on this system; substitution rules skipped (Windows and macOS use the installed original fonts)"},
    "err_labels_read": {
        "ko": "ERROR: 라벨 파일을 읽지 못함 {path} ({err})",
        "en": "ERROR: cannot read the label file {path} ({err})"},
    "err_labels": {
        "ko": "ERROR: 라벨 파일 {path} 오류 {n}건: {items}. 키와 기본값은 references/layout.md의 라벨 절",
        "en": "ERROR: label file {path} has {n} problem(s): {items}. Keys and defaults are in the Labels section of references/layout.md"},
    "label_unknown": {"ko": "알 수 없는 키 {key}", "en": "unknown key {key}"},
    "label_type": {"ko": "{key} 값은 {kind}", "en": "{key} must be {kind}"},
    "label_kind_str": {"ko": "문자열", "en": "a string"},
    "label_kind_list": {"ko": "빈칸 아닌 문자열의 목록", "en": "a list of non-empty strings"},
    "label_kind_int": {"ko": "정수", "en": "an integer"},
    "label_kind_dict": {"ko": "객체", "en": "an object"},
    "label_format": {
        "ko": "{key} 형식 오류 ({err}). 쓸 수 있는 자리표시 {fields}",
        "en": "{key} is not a valid format ({err}); allowed placeholders {fields}"},
    "label_format_missing": {"ko": "{key}에 {field} 자리표시가 없음", "en": "{key} has no {field} placeholder"},
    "label_empty": {"ko": "{key} 값이 비어 있음", "en": "{key} is empty"},
    "label_seq": {
        "ko": "{key} 값 '{value}'은 Word SEQ 필드 이름으로 쓸 수 없음 (빈칸과 공백 불가). caption 아래 seq를 따로 지정",
        "en": "{key} value '{value}' cannot be a Word SEQ field name (no blanks or spaces); set seq under caption"},
}


# notice for using Hancom's published documents (shown in CLI help and source headers)
NOTICE = {
    "ko": ("본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.\n"
           "한/글, 한컴오피스, HWPX는 한글과컴퓨터의 상표이며 이 도구는 한글과컴퓨터와 제휴 관계가 없는 독립 도구임"),
    "en": ("본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.\n"
           "(This product was developed with reference to Hancom's published HWP document file (.hwp) specification.)\n"
           "Hangul, Hancom Office, and HWPX are trademarks of Hancom Inc. This tool is independent and not affiliated with Hancom Inc."),
}


def _version_numbers(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split("+")[0].split(".") if n.isdigit())


def hwpx_version_supported(version: str) -> bool:
    """Checks whether a python-hwpx version is within HWPX_VERSION_RANGE. A version string whose numbers cannot be read passes without a check"""
    found = _version_numbers(version)
    low, high = (_version_numbers(v) for v in HWPX_VERSION_RANGE)
    return len(found) < 2 or low <= found < high


def msg(msg_key: str, /, **kw) -> str:
    entry = MESSAGES[msg_key]
    return (entry.get(LANG) or entry["ko"]).format(**kw)


# ── Labels ─────────────────────────────────────────────────────────────────
def label(key: str):
    """Active label value of a dotted key (for example 'toc.title')"""
    node = LABELS
    for part in key.split("."):
        node = node[part]
    return node


def caption_marks(kind: str) -> tuple[str, str]:
    """Characters before and after the caption number ('<표 ', '> ')"""
    cap = label(f"caption.{CAPTION_KINDS[kind]}")
    return f"{cap['open']}{cap['label']} ", f"{cap['close']} "


def caption_seq(kind: str) -> str:
    """Word SEQ field name of a caption kind. Without a seq value, the caption label"""
    cap = label(f"caption.{CAPTION_KINDS[kind]}")
    return cap["seq"] or cap["label"]


def set_labels(path: str):
    """Reads a label file and merges it over the defaults. Unknown keys and invalid values stop build with the list of all problems"""
    global LABELS
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        sys.exit(msg("err_labels_read", path=path, err=ex))
    merged = copy.deepcopy(LABEL_DEFAULTS)
    problems = _merge_labels(merged, data, "")
    for key, (fields, required) in LABEL_FORMAT_FIELDS.items():
        fmt = merged[key.split(".")[0]][key.split(".")[1]]
        if fmt is None:
            continue
        try:
            fmt.format(**{f: 1 for f in fields})
        except (KeyError, IndexError, ValueError) as ex:
            problems.append(msg("label_format", key=key, err=ex, fields=" ".join(f"{{{f}}}" for f in fields)))
            continue
        if f"{{{required}}}" not in fmt:
            problems.append(msg("label_format_missing", key=key, field=f"{{{required}}}"))
    if not merged["letters"]["items"]:
        problems.append(msg("label_empty", key="letters.items"))
    for kind, cap in merged["caption"].items():
        seq = cap["seq"] or cap["label"]
        if not seq or any(ch.isspace() for ch in seq):
            problems.append(msg("label_seq", key=f"caption.{kind}." + ("seq" if cap["seq"] else "label"), value=seq))
    if problems:
        sys.exit(msg("err_labels", path=path, n=len(problems), items="; ".join(problems)))
    LABELS = merged


def _merge_labels(base: dict, over, prefix: str) -> list[str]:
    """Merges over into base in place. Lists (notation tokens) are extended, other values replaced. Returns the problems found"""
    if not isinstance(over, dict):
        return [msg("label_type", key=prefix.rstrip(".") or "/", kind=msg("label_kind_dict"))]
    problems = []
    for k, v in over.items():
        key, cur = prefix + k, base.get(k)
        if k not in base:
            problems.append(msg("label_unknown", key=key))
        elif isinstance(cur, dict):
            problems += _merge_labels(cur, v, key + ".")
        elif isinstance(cur, list):
            if isinstance(v, list) and all(isinstance(t, str) and t.strip() for t in v):
                cur += [t for t in v if t not in cur]
            else:
                problems.append(msg("label_type", key=key, kind=msg("label_kind_list")))
        elif isinstance(cur, int) and not isinstance(cur, bool):
            if isinstance(v, int) and not isinstance(v, bool):
                base[k] = v
            else:
                problems.append(msg("label_type", key=key, kind=msg("label_kind_int")))
        elif isinstance(v, str):   # string values; None defaults (formats, seq) also take a string
            base[k] = v
        else:
            problems.append(msg("label_type", key=key, kind=msg("label_kind_str")))
    return problems
