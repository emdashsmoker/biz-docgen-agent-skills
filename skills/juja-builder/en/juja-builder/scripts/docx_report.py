#!/usr/bin/env python3
"""docx_report.py: a writer that records the results of the common typesetting layer as docx.

Composition: manuscript parsing, inline notation, table layout calculation (column widths, row heights, merges, alignment, rule sides), figure size, and cover and TOC order
use the format-agnostic functions of hwpx_report.py as is. This file only moves those results into Word document elements.
Template values (font, size, alignment, margins, line spacing, level symbols, page setup) are read only from the spec the caller passes.
Why python-docx: package parts, relationships, pictures, headers, and footers are left to the library, and only formatting without an API
(bullet definitions, cell rules and fills, cell margins, fields, footnote parts) is added as OOXML elements to reduce Word compatibility defects.
Verified environment: python-docx 1.2.0, lxml 6.x, LibreOffice 24.x (render review)
"""
from __future__ import annotations

import copy
import io
import math
import os
import sys
from datetime import datetime
from xml.sax.saxutils import escape

import hwpx_report as lib
import toc_refs

try:
    from docx import Document
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
    from docx.opc.constants import CONTENT_TYPE as CT, RELATIONSHIP_TYPE as RT
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Emu, Pt, RGBColor, Twips
except ImportError:  # needed only at typesetting time. The hwpx-only path runs without python-docx
    Document = None

# ═══════════════════════════════════════════════════════════════════════
# Settings: unit conversion and Word-specific corrections
# ═══════════════════════════════════════════════════════════════════════
HU_PER_TWIP = 5            # HWPUNIT(1/7200 inch) → twip(1/1440 inch)
EMU_PER_HU = 127           # HWPUNIT → EMU(1/914400 inch)
HU_PER_PT = 100
TWIP_PER_PT = 20
EIGHTHS_PER_MM = 8 * 72 / 25.4   # rule width unit of w:sz (1/8 pt)
SPACER_MIN_TWIP = 20       # minimum height of a spacing paragraph (1pt). Word merges two tables with no paragraph between them
JC = {"LEFT": WD_ALIGN_PARAGRAPH.LEFT, "CENTER": WD_ALIGN_PARAGRAPH.CENTER, "RIGHT": WD_ALIGN_PARAGRAPH.RIGHT,
      "JUSTIFY": WD_ALIGN_PARAGRAPH.JUSTIFY, "DISTRIBUTE": WD_ALIGN_PARAGRAPH.DISTRIBUTE} if Document else {}
FOOTNOTE_SUFFIX = ")"      # character after the footnote number. Same as the hwpx footnote number format (number and closing parenthesis)
TABLE_IN_MARGIN = (510, 510, 141, 141)          # default table cell margins left, right, top, bottom (same as the python-hwpx table default)
NOTE_BOOKMARK_PREFIX = "_RefNote"   # prefix of the bookmark name that wraps the first footnote reference in source footnote merging (followed by the footnote sequence number)
TOC_BOOKMARK_ID_BASE = 1000000      # first id of TOC bookmarks. A range that does not overlap the footnote-merging bookmark ids (footnote sequence numbers, from 1)
# Schema order of formatting elements. Word judges elements out of order as corruption
TCPR_ORDER = ("cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap", "tcMar",
              "textDirection", "tcFitText", "vAlign", "hideMark")
TBLPR_ORDER = ("tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize", "tblW",
               "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook")
RPR_ORDER = ("rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike", "outline", "shadow",
             "emboss", "imprint", "noProof", "snapToGrid", "vanish", "webHidden", "color", "spacing", "w", "kern",
             "position", "sz", "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs",
             "em", "lang", "eastAsianLayout", "specVanish", "oMath")
PPR_ORDER = ("pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr",
             "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct",
             "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
             "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment",
             "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange")
SPACE_SPLIT_RE = __import__("re").compile(r"( +)")
SECTPR_ORDER = ("headerReference", "footerReference", "footnotePr", "endnotePr", "type", "pgSz", "pgMar", "paperSrc",
                "pgBorders", "lnNumType", "pgNumType", "cols", "formProt", "vAlign", "noEndnote", "titlePg",
                "textDirection", "bidi", "rtlGutter", "docGrid", "printerSettings")
SECTION_NEXT = "nextPage"                 # w:type value of a section that starts on the next page
SECTION_ODD = toc_refs.DOCX_ODD_SECTION   # w:type value of a section that starts on an odd page (binding page alignment). Word inserts a blank page when the previous section ends on an odd page


def seq_name(kind: str) -> str:
    """Caption number field (SEQ) name. seq of the caption label, otherwise label. Word field names cannot hold spaces, so spaces become underscores"""
    cap = lib.label("caption.table" if kind == "TABLE" else "caption.figure")
    return "_".join((cap["seq"] or cap["label"]).split())


def tw(hu: float) -> int:
    return int(round(hu / HU_PER_TWIP))


def _insert_ordered(parent, child, order: tuple[str, ...]):
    """Insert child elements keeping schema order. An existing element of the same name is replaced"""
    name = child.tag.split("}")[1]
    old = parent.find(qn(f"w:{name}"))
    if old is not None:
        parent.replace(old, child)
        return child
    later = order[order.index(name) + 1:]
    for i, c in enumerate(parent):
        if c.tag.split("}")[-1] in later:
            parent.insert(i, child)
            return child
    parent.append(child)
    return child


def _w(tag: str, **attrs) -> "OxmlElement":
    el = OxmlElement(f"w:{tag}")
    for k, v in attrs.items():
        el.set(qn(f"w:{k}"), str(v))
    return el


def zero_picture_distance(shape):
    """Write zero outer distances for a picture. python-docx does not write these attributes, and without them LibreOffice adds
    0.125 inch on the left and right to the picture width, so the picture exceeds the inner cell width and its right side is cut
    (Word does not use these values for a picture placed as a character)"""
    for side in ("distT", "distB", "distL", "distR"):
        shape._inline.set(side, "0")


class DocxBuilder(lib.TocMarks):
    """Implements the same record functions as lib.Builder (hwpx) for docx. Judgment functions (table layout, inline, TOC order) call lib"""

    def __init__(self, spec: dict, profile: dict, page_break: str = "chapter"):
        if Document is None:
            sys.exit("ERROR: python-docx not installed. Run `pip install -U python-docx` and retry")
        self.doc = Document()
        self.spec, self.p, self.page_break = spec, profile, page_break
        self.n = {"chapter": 0, "section": 0, "subsection": 0, "ganada": 0, "table": 0, "figure": 0, "total_section": 0}
        self.toc_items: list[tuple[str, str, str | None]] = []   # items listed in the TOC (lib.TocMarks)
        self.toc_scope = lib.TOC_SCOPE_DEFAULT
        self.pending_break = False
        self.after_block = False
        self.toc, self.cover, self.page_number, self.header_spec = False, None, False, None
        self.merge_mode, self.long_table_mode = "auto", "engine"
        self.cell_break = False
        self.source_layout = lib.DEFAULT_SOURCE_LAYOUT
        self.fit = None   # adjustment of the element being typeset (manuscript adjustment line)
        self.last_para = None
        self._warned: set[str] = set()
        self._footnotes: list[tuple[int, str]] = []
        self.notes = lib.NoteRegistry(None)   # source footnote merging and the same-page footnote cleanup. The build command replaces it with a record that fits the options
        self.note_space = False       # footnote spacing (build --footnote-space): puts a space after the footnote number and aligns the second line with the text after the space
        self.one_line_count = 0       # number of paragraphs and cells with the one-line setting (adjustment lines of the manuscript)
        self.letter = None            # submission letter (build --letter). One page between the cover and the TOC
        self.binding = False          # binding page alignment (build --binding): the submission letter, TOC, body and chapters start as odd-page sections
        self.binding_sections = 0     # number of sections that start on an odd page
        self._section_start = SECTION_NEXT   # how the open body section starts (_front_matter sets it for the first body section)
        self._section_divider = False        # whether the open body section starts with a divider page (different first page)
        self._section_fresh = False          # right after a section break. The section break replaces the page break of the next paragraph
        self._body_closed = 0                # number of closed body sections
        self._front_sections = 0             # number of front sections (cover, submission letter, TOC)
        page = spec["page"]
        self.body_w = page["width"] - page["left"] - page["right"]
        self.table_max_w = self.body_w - lib.TABLE_INDENT_MARGIN
        self.rows = {r[0]: r for r in spec["styles"]}          # style name → definition row
        self.base_names = {r[1]: r[0] for r in spec["styles"]}  # role → style name (header, page number, footnote)
        self._clean_template()
        self._setup_page()
        self._setup_defaults()
        self._num_ids = self._setup_numbering()
        self._setup_styles()
        self.manual_symbol = {role: sym for role, sym in lib.MANUAL_SYMBOLS.items()
                              if self.p.get(role) and self.p[role] in self.rows and not self.rows[self.p[role]][11]}
        # put an empty line at the start of the body, same as the first paragraph of an hwpx section (an empty 바탕글 line holding section settings)
        self._new_para("body")

    # ── Template: page, defaults, bullets, styles (read from spec in one place) ────────────────
    def _clean_template(self):
        """Remove the preview picture, custom XML, and author information of the python-docx default template"""
        pkg = self.doc.part.package
        for rid, rel in list(pkg.rels.items()):
            if rel.reltype == RT.THUMBNAIL:
                del pkg.rels[rid]
        for rid, rel in list(self.doc.part.rels.items()):
            if rel.reltype == RT.CUSTOM_XML:
                self.doc.part.drop_rel(rid)
        settings = self.doc.settings.element
        zoom = settings.find(qn("w:zoom"))
        if zoom is not None:  # zoom in the default template lacks the schema-required attribute (percent)
            zoom.set(qn("w:percent"), "100")
        for tag in ("savePreviewPicture", "rsids", "attachedTemplate"):
            for el in settings.findall(qn(f"w:{tag}")):
                settings.remove(el)
        cp = self.doc.core_properties
        cp.author = cp.last_modified_by = cp.comments = cp.title = cp.subject = cp.keywords = ""
        cp.revision = 1
        cp.created = cp.modified = datetime.now().replace(microsecond=0)

    def _setup_page(self):
        pg = self.spec["page"]
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Twips(tw(pg["width"])), Twips(tw(pg["height"]))
        sec.left_margin, sec.right_margin = Twips(tw(pg["left"])), Twips(tw(pg["right"]))
        # the 한/글 top margin runs from the page edge to the header area, and the header margin is that area's height. Word's top margin runs from the page edge to the body
        sec.top_margin, sec.header_distance = Twips(tw(pg["top"] + pg["header"])), Twips(tw(pg["top"]))
        sec.bottom_margin, sec.footer_distance = Twips(tw(pg["bottom"] + pg["footer"])), Twips(tw(pg["bottom"]))
        grid = sec._sectPr.find(qn("w:docGrid"))
        if grid is not None:  # turn off the character grid (so line spacing does not stretch to the grid)
            sec._sectPr.remove(grid)

    def _font(self, key: str) -> str:
        return self.spec["fonts"][key]

    def _setup_defaults(self):
        body = self.rows[self.p["body"]]
        f = self._font(body[2])
        styles = self.doc.styles.element
        old = styles.find(qn("w:docDefaults"))
        new = parse_xml(
            f'<w:docDefaults {nsdecls("w")}><w:rPrDefault><w:rPr>'
            f'<w:rFonts w:ascii="{f}" w:eastAsia="{f}" w:hAnsi="{f}" w:cs="{f}"/>'
            f'<w:sz w:val="{int(body[3] * 2)}"/><w:szCs w:val="{int(body[3] * 2)}"/>'
            f'<w:lang w:val="{lib.label("language.latin")}" w:eastAsia="{lib.label("language.east_asia")}" w:bidi="ar-SA"/>'
            f'</w:rPr></w:rPrDefault>'
            # 한/글 does not insert spacing between Korean and Latin text automatically. Turn off Word's automatic spacing
            f'<w:pPrDefault><w:pPr><w:autoSpaceDE w:val="0"/><w:autoSpaceDN w:val="0"/>'
            f'<w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>')
        styles.replace(old, new) if old is not None else styles.insert(0, new)

    def _bullet_geometry(self, row) -> tuple[int, int]:
        """(text start position, hanging indent) of a bullet paragraph in HWPUNIT. 한/글 puts the symbol in the left margin and starts the text after the symbol width and gap"""
        glyph = self.spec["glyphs"][row[11]]
        gw = self.spec["glyph_em"].get(glyph, 1.0) * row[3] * HU_PER_PT
        hang = gw + self.spec["bullet_offset"]
        return row[6] + hang, hang

    def _setup_numbering(self) -> dict[str, int]:
        """Create one level symbol definition (bullet) per style. Symbols are shown as Word bullets, not as body text"""
        numbering = self.doc.part.numbering_part.element
        ids: dict[str, int] = {}
        first_num = numbering.find(qn("w:num"))
        # assign numbers after the existing maximum so they do not collide with numbers used by list styles of the default template (List Bullet, etc.)
        base_a = max([int(x.get(qn("w:abstractNumId"))) for x in numbering.findall(qn("w:abstractNum"))] or [0])
        base_n = max([int(x.get(qn("w:numId"))) for x in numbering.findall(qn("w:num"))] or [0])
        for i, row in enumerate(r for r in self.spec["styles"] if r[11]):
            aid, nid = base_a + i + 1, base_n + i + 1
            glyph = self.spec["glyphs"][row[11]].replace("­", "-")
            font = self._font(row[2])
            text_at, hang = self._bullet_geometry(row)
            absn = parse_xml(
                f'<w:abstractNum {nsdecls("w")} w:abstractNumId="{aid}"><w:multiLevelType w:val="singleLevel"/>'
                f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="{escape(glyph)}"/>'
                f'<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{tw(text_at)}" w:hanging="{tw(hang)}"/></w:pPr>'
                f'<w:rPr><w:rFonts w:ascii="{font}" w:eastAsia="{font}" w:hAnsi="{font}" w:hint="eastAsia"/></w:rPr>'
                f'</w:lvl></w:abstractNum>')
            num = parse_xml(f'<w:num {nsdecls("w")} w:numId="{nid}"><w:abstractNumId w:val="{aid}"/></w:num>')
            if first_num is not None:
                first_num.addprevious(absn)
            else:
                numbering.append(absn)
            numbering.append(num)
            ids[row[0]] = nid
        return ids

    def _style_line(self, row, pt: float | None = None) -> int:
        """Convert 한/글 percentage line spacing to fixed line spacing (font size × percentage). Removes renderer differences due to font height"""
        return int(round((pt or row[3]) * row[10] / 100 * TWIP_PER_PT))

    def _setup_styles(self):
        self.style_names: dict[str, str] = {}
        normal = self.doc.styles["Normal"]
        for row in self.spec["styles"]:
            name = row[0]
            if name == self.p["body"]:
                st = normal  # 바탕글 stays as Word's default style (Normal). Renaming it stops Word from recognizing it as the default style
            else:
                st = self.doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
                st.base_style = normal
                st.quick_style = True
            self.style_names[name] = st.name
            self._format_style(st, row)
            if st is normal:  # like 한/글, no automatic spacing between Korean and Latin text or numbers (LibreOffice reads the style value over the default)
                ppr = st.element.get_or_add_pPr()
                for tag in ("autoSpaceDE", "autoSpaceDN"):
                    _insert_ordered(ppr, _w(tag, val=0), PPR_ORDER)
        for name in ("Heading 1", "Heading 2", "Heading 3", "Title"):  # hide the default template's heading styles so their theme colors and fonts do not mix in
            try:
                self.doc.styles[name].hidden = True
            except KeyError:
                pass

    def _format_style(self, st, row):
        name, _role, fkey, pt, bold, align, left, indent, prev, nxt, ls, bullet, keep, widow = row
        font = self._font(fkey)
        st.font.name = font
        rfonts = st.element.get_or_add_rPr().get_or_add_rFonts()
        rfonts.set(qn("w:eastAsia"), font)
        rfonts.set(qn("w:cs"), font)
        st.font.size = Pt(pt)
        st.font.bold = bool(bold)
        st.font.color.rgb = RGBColor.from_string(self.spec["color"].lstrip("#"))
        pf = st.paragraph_format
        pf.alignment = JC[align]
        if bullet:
            text_at, hang = self._bullet_geometry(row)
            pf.left_indent, pf.first_line_indent = Twips(tw(text_at)), Twips(-tw(hang))
            numpr = st.element.get_or_add_pPr().get_or_add_numPr()
            numpr.get_or_add_ilvl().val = 0
            numpr.get_or_add_numId().val = self._num_ids[name]
        else:
            self._indent(pf, left, indent)
        pf.space_before, pf.space_after = Twips(tw(prev)), Twips(tw(nxt))
        pf.line_spacing = Twips(self._style_line(row))
        pf.keep_with_next = bool(keep)
        pf.widow_control = bool(widow)
        if name in (self.p.get("toc_chapter"), self.p.get("toc_section")):
            pf.tab_stops.add_tab_stop(Twips(tw(self.spec["toc_tab"])), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

    @staticmethod
    def _indent(pf, left: int, indent: int):
        """Convert 한/글 margins to Word indents. A negative 한/글 hanging indent puts the first line in the margin and indents from the second line"""
        if indent < 0:
            pf.left_indent, pf.first_line_indent = Twips(tw(left - indent)), Twips(tw(indent))
        else:
            pf.left_indent, pf.first_line_indent = Twips(tw(left)), Twips(tw(indent))

    # ── Basic elements ───────────────────────────────────────────────────────
    def _row(self, role: str):
        name = self.p.get(role)
        if name is None and role not in self._warned:
            self._warned.add(role)
            print(f"WARN: no '{role}' style in the profile → output as 바탕글")
        return self.rows[name or self.p["body"]]

    def _new_para(self, role: str, align: str | None = None):
        row = self._row(role)
        p = self.doc.add_paragraph(style=self.style_names[row[0]])
        if align:
            p.paragraph_format.alignment = JC[align]
        if self.pending_break:
            if not self._section_fresh:
                p.paragraph_format.page_break_before = True
            self.pending_break = self._section_fresh = False
        return p

    def _run(self, p, text: str, role: str, pt: float | None = None, bold: bool | None = None,
             color: str | None = None, font_key: str | None = None, fit: dict | None = None):
        """Text with a changed size (heading levels, bands, cover). Paragraph line spacing is recalculated from the changed size"""
        row = self._row(role)
        if pt is not None or (fit or {}).get("line"):
            p.paragraph_format.line_spacing = Twips(round(self._style_line(row, pt) * lib.fit_line_scale(row[10], fit)))
        return self._text(p, text, pt or row[3], bold=bold, color=color, font_key=font_key, size=pt, fit=fit)

    def _space_twips(self, pt: float) -> int:
        """Difference between the 한/글 fixed space width (half the font size) and the font's space width. Added to docx spaces as character spacing"""
        return int(round((self.spec["space_em"] - self.spec["glyph_em"][" "]) * pt * TWIP_PER_PT))

    def _text(self, p, text: str, pt: float, **fmt):
        """Record text split into space units. Space pieces get character spacing that matches the 한/글 space width
        fmt: bold, italic, script(sup|sub), color, font_key"""
        runs = []
        for part in SPACE_SPLIT_RE.split(text):
            if not part:
                continue
            r = p.add_run(part)
            if fmt.get("bold") is not None:
                r.font.bold = fmt["bold"]
            if fmt.get("italic"):
                r.font.italic = True
            if fmt.get("script") == "sup":
                r.font.superscript = True
            elif fmt.get("script") == "sub":
                r.font.subscript = True
            if fmt.get("color"):
                r.font.color.rgb = RGBColor.from_string(fmt["color"].lstrip("#"))
            if fmt.get("size"):
                r.font.size = Pt(fmt["size"])
            if fmt.get("font_key"):
                f = self._font(fmt["font_key"])
                r.font.name = f
                r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), f)
            fit = fmt.get("fit") or {}
            spacing = (self._space_twips(pt) if part[0] == " " else 0) + round(pt * fit.get("spacing", 0) / 100 * TWIP_PER_PT)
            if spacing:
                _insert_ordered(r._element.get_or_add_rPr(), _w("spacing", val=spacing), RPR_ORDER)
            if fit.get("ratio"):
                _insert_ordered(r._element.get_or_add_rPr(), _w("w", val=round(lib.fit_value("ratio", 100, fit))), RPR_ORDER)
            runs.append(r)
        return runs

    def _one_line_fit(self, text: str, pt: float, room: float, fit: dict | None) -> tuple[dict | None, float]:
        """Typesetting adjustment of a paragraph with the one-line setting. The ratio change that fits the text on one line of width room (HWPUNIT) is estimated from the glyph widths and added to the ratio of the adjustment.
        Returns: (the adjustment with the ratio change added, the ratio % with the change added).
        Why the ratio is written: LibreOffice does not show Word's fit-text settings, and they stretch short text to the width. A ratio in the character formatting is displayed the same by Word and LibreOffice and narrows only text that overflows.
        Why the ratio: it narrows every glyph by the same proportion, so glyphs do not overlap. LibreOffice does not apply a large negative letter spacing to the line width in full"""
        ratio, spacing = lib.fit_value("ratio", 100, fit), lib.fit_value("spacing", 0, fit)
        delta = lib.squeeze_ratio(text, pt * HU_PER_PT, ratio, spacing, room * (1 - lib.ONE_LINE_DOCX_SLACK))
        return lib.squeezed(fit, delta), ratio + delta

    def _text_start(self, role: str) -> float:
        """Where the body text of a paragraph starts (HWPUNIT). The left margin plus the bullet width and gap"""
        row = self._row(role)
        return self._bullet_geometry(row)[0] if row[11] else row[6]

    def _one_line_para(self, text: str, role: str, pt: float, room: float, fit: dict | None) -> dict | None:
        """Count one paragraph with the one-line setting and return its typesetting adjustment. Prints a WARN when the estimated ratio is below the notice threshold"""
        self.one_line_count += 1
        fit, ratio = self._one_line_fit(text, pt, room, fit)
        if ratio < lib.ONE_LINE_WARN_RATIO:
            print(lib.one_line_warning([(ratio, text)], None, "ratio", lib.ONE_LINE_WARN_RATIO))
        return fit

    def _fit_line(self, p, role: str, fit: dict | None):
        """Applies the line spacing adjustment to a paragraph"""
        row = self._row(role)
        if (fit or {}).get("line"):
            p.paragraph_format.line_spacing = Twips(round(self._style_line(row) * lib.fit_line_scale(row[10], fit)))

    def para(self, role: str, text: str, footnotes: dict | None = None, no_heading: bool = False, **_):
        p = self._new_para(role)
        if no_heading:  # the number is written in the body, so turn off the style's bullet
            numpr = p._p.get_or_add_pPr().get_or_add_numPr()
            numpr.get_or_add_numId().val = 0
        else:
            text = self.manual_symbol.get(role, "") + text
        pt = self._row(role)[3]
        self._fit_line(p, role, self.fit)
        fit = self.fit
        if (fit or {}).get(lib.FIT_ONE_LINE):   # adjustment with the ratio that fits the text on one line added
            fit = self._one_line_para(text, role, pt, self.body_w - self._text_start(role), fit)
        for kind, seg in lib.inline_segments(text):
            if kind == "footnote":
                if footnotes is not None:
                    self.add_footnote(p, footnotes.get(seg, ""))
                continue
            self._text(p, seg, pt, bold=True if kind == "bold" else None, italic=kind == "italic",
                       script=kind if kind in ("sup", "sub") else None, fit=fit)
        return p

    def add_footnote(self, p, text: str):
        """Footnote reference. The number is Word's automatic number, and the closing parenthesis after it is attached as text to match the hwpx footnote number format (1)).
        A repeated citation of source footnote merging and a target of the same-page footnote cleanup become a cross-reference to the number of an earlier footnote, or show nothing"""
        index = len(self.notes.keys)
        action, first = self.notes.resolve(text)
        if self.notes.probe:   # a typesetting pass that reads pages. A bookmark at the citation position lets the renderer report the page of that position
            p._p.append(_w("bookmarkStart", id=lib.NOTE_PROBE_ID_BASE + index, name=lib.NOTE_PROBE_BOOKMARK.format(n=index)))
            p._p.append(_w("bookmarkEnd", id=lib.NOTE_PROBE_ID_BASE + index))
        if action is lib.NoteAction.REF:
            self._note_crossref(p, *first)
        if action is not lib.NoteAction.NEW:
            return
        fid = len(self._footnotes) + 1
        r = p.add_run()
        r.font.superscript = True
        r._r.append(_w("footnoteReference", id=fid))
        p.add_run(FOOTNOTE_SUFFIX).font.superscript = True
        self._footnotes.append((fid, text))
        self.notes.remember((fid, r._r))

    def _note_crossref(self, p, fid: int, ref_run):
        """Cross-reference to a footnote number (Word NOTEREF field). Wraps the reference run of the first footnote in a bookmark and points to it
        The number is a stored value that Word renumbers when it updates the field. Footnotes are numbered continuously through the document, so the number equals the sequence number"""
        name = f"{NOTE_BOOKMARK_PREFIX}{fid}"
        if ref_run.getprevious() is None or ref_run.getprevious().tag != qn("w:bookmarkStart"):
            ref_run.addprevious(_w("bookmarkStart", id=fid, name=name))   # the footnote sequence number is the id. TOC bookmarks start at TOC_BOOKMARK_ID_BASE
            ref_run.addnext(_w("bookmarkEnd", id=fid))

        def sup_run(*children):
            r = OxmlElement("w:r")
            r.append(OxmlElement("w:rPr"))
            r[0].append(_w("vertAlign", val="superscript"))
            for c in children:
                r.append(c)
            p._p.append(r)

        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = f" NOTEREF {name} \\f \\h "
        result = OxmlElement("w:t")
        result.text = str(fid)
        suffix = OxmlElement("w:t")
        suffix.text = FOOTNOTE_SUFFIX
        sup_run(_w("fldChar", fldCharType="begin"))
        sup_run(instr)
        sup_run(_w("fldChar", fldCharType="separate"))
        sup_run(result)
        sup_run(_w("fldChar", fldCharType="end"))
        sup_run(suffix)

    def add_bookmark(self, p, text: str) -> str:
        """Wraps the whole paragraph in a bookmark and returns its name. The PAGEREF fields of TOC entries find the page through this bookmark
        p is a paragraph object or a paragraph element. Call it after all text of the paragraph is written"""
        pe = getattr(p, "_p", p)
        n = sum(1 for _, _, name in self.toc_items if name) + 1
        name = lib.docx_bookmark_name(n, text)
        start = _w("bookmarkStart", id=TOC_BOOKMARK_ID_BASE + n, name=name)
        ppr = pe.find(qn("w:pPr"))
        if ppr is None:
            pe.insert(0, start)
        else:
            ppr.addnext(start)
        pe.append(_w("bookmarkEnd", id=TOC_BOOKMARK_ID_BASE + n))
        return name

    def _page_ref(self, p, name: str, value: str):
        """Bookmark page reference (Word PAGEREF complex field). The result text is a placeholder that Word calculates with Ctrl+A then F9
        Why no TOC field: when Word updates a TOC field it deletes the typeset entries and rebuilds them from the heading styles
        Why no update-on-open setting (updateFields, the dirty flag of a field): Word updates the fields before it lays out the pages, so every page number becomes 1"""
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = f" PAGEREF {name} \\h "
        result = OxmlElement("w:t")
        result.text = value
        for child in (_w("fldChar", fldCharType="begin"), instr, _w("fldChar", fldCharType="separate"), result,
                      _w("fldChar", fldCharType="end")):
            p.add_run()._r.append(child)

    def gap(self):
        for _ in range(lib.BLOCK_GAP_LINES):
            self._new_para("body")

    def _spacer(self, role: str, which: str):
        """Convert the spacing before and after paragraphs holding tables and figures into empty paragraph heights. 한/글 places a table like a character inside a paragraph, but a Word table sits outside paragraphs"""
        row = self._row(role)
        height = row[8] if which == "before" else row[9]
        if which == "before" and self.pending_break:  # no top spacing at the head of a page right after a page break, as in 한/글
            height = 0
        p = self._new_para(role)
        pf = p.paragraph_format
        pf.space_before = pf.space_after = Twips(0)
        pf.line_spacing = Twips(max(tw(height), SPACER_MIN_TWIP))
        return p

    # ── Tables ──────────────────────────────────────────────────────────────
    def _cell_line_role(self, line: str) -> str | None:
        return lib.cell_line_role(line, self.p)

    def special_cell(self, val: str) -> str | None:
        return None

    def caption_label(self, kind: str, text: str) -> dict:
        cap = lib.label("caption.table" if kind == "TABLE" else "caption.figure")
        label = f"{cap['open']}{text}{cap['close']}"   # tables use <title>, figures use [title] (brackets of the caption labels)
        return {"open": label, "num": None, "close": "", "text": label}

    def _caption(self, kind: str, text: str, side: str):
        role = "table_title" if kind == "TABLE" else "fig_title"
        label = self.caption_label(kind, text)
        p = self._new_para(role)
        gap = Twips(tw(lib.CAPTION_GAP))
        if side == "TOP":
            p.paragraph_format.space_after = gap
            p.paragraph_format.keep_with_next = True
        else:
            p.paragraph_format.space_before = gap
        pt = self._row(role)[3]
        self._text(p, label["open"], pt)
        if label["num"] is not None:  # per-chapter numbers: reset the number to 1 at the first caption of a chapter
            reset = " \\r 1" if label["num"] == 1 else ""
            instr = f" SEQ {seq_name(kind)} \\* ARABIC{reset} "
            fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="{escape(instr)}"><w:r><w:t>{label["num"]}</w:t></w:r></w:fldSimple>')
            p._p.append(fld)
            self._text(p, label["close"], pt)
        self.mark_caption(kind, label, p)
        return p

    def _new_table(self, nrows: int, widths: list[int]):
        t = self.doc.add_table(rows=nrows, cols=len(widths))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        tblPr = t._tbl.tblPr
        _insert_ordered(tblPr, _w("tblW", w=tw(sum(widths)), type="dxa"), TBLPR_ORDER)
        mar = _w("tblCellMar")
        for side, v in zip(("top", "left", "bottom", "right"), (TABLE_IN_MARGIN[2], TABLE_IN_MARGIN[0], TABLE_IN_MARGIN[3], TABLE_IN_MARGIN[1])):
            mar.append(_w(side, w=tw(v), type="dxa"))
        _insert_ordered(tblPr, mar, TBLPR_ORDER)
        for ci, w in enumerate(widths):
            t.columns[ci].width = Twips(tw(w))
        for row in t.rows:
            for ci, cell in enumerate(row.cells):
                cell.width = Twips(tw(widths[ci]))
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        return t

    @staticmethod
    def _tc_style(tc, sides: list[str], fill: str | None, margin: tuple | None):
        tcPr = tc.get_or_add_tcPr()
        borders = _w("tcBorders")
        for side in ("top", "left", "bottom", "right"):
            if side in sides:
                borders.append(_w(side, val="single", sz=max(2, round(lib.BORDER_WIDTH_MM * EIGHTHS_PER_MM)),
                                  space=0, color=lib.BORDER_COLOR.lstrip("#")))
            else:
                borders.append(_w(side, val="nil"))
        _insert_ordered(tcPr, borders, TCPR_ORDER)
        if fill:
            _insert_ordered(tcPr, _w("shd", val="clear", color="auto", fill=fill.lstrip("#")), TCPR_ORDER)
        if margin:
            mar = _w("tcMar")
            for side, v in zip(("top", "left", "bottom", "right"), (margin[2], margin[0], margin[3], margin[1])):
                mar.append(_w(side, w=tw(v), type="dxa"))
            _insert_ordered(tcPr, mar, TCPR_ORDER)

    @staticmethod
    def _row_height(row, height: int, cant_split: bool = False, header: bool = False):
        row.height, row.height_rule = Twips(tw(height)), WD_ROW_HEIGHT_RULE.AT_LEAST
        trPr = row._tr.get_or_add_trPr()
        if cant_split:
            trPr.append(_w("cantSplit"))
        if header:
            trPr.append(_w("tblHeader"))

    def _cell_para(self, cell, text: str, role: str, align: str | None = None, bold: bool | None = None, first: bool = True,
                   fit: dict | None = None):
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        p.style = self.doc.styles[self.style_names[self._row(role)[0]]]
        if align:
            p.paragraph_format.alignment = JC[align]
        self._fit_line(p, role, fit)
        row = self._row(role)
        pt = lib.fit_value("size", row[3], fit) if (fit or {}).get("size") else row[3]   # the font size of a typesetting adjustment applies to table cells only
        if pt != row[3]:
            p.paragraph_format.line_spacing = Twips(round(self._style_line(row, pt) * lib.fit_line_scale(row[10], fit)))
        if text:
            self._text(p, text, pt, bold=bold, fit=fit, size=pt if pt != row[3] else None)
        return p

    def _transparent_row(self, t, ri: int, ncol: int, text: str, role: str, align: str, fit: dict | None = None, one_line_w: float | None = None):
        """Transparent merged rows inside a table (unit, source). They move with the table. The glyph ratio and letter spacing of an adjustment line apply as in the body cells, so line tidying uses the same means on transparent rows.
        one_line_w is the table width (HWPUNIT) of a row with the one-line setting. The ratio that fits the longest line (line break) of the row on one line is written for the whole row"""
        cell = t.cell(ri, 0).merge(t.cell(ri, ncol - 1)) if ncol > 1 else t.cell(ri, 0)
        if ncol > 1:
            cell.width = Emu(sum(c.width for c in t.columns))
        label, body = lib.row_label(text) if role == "source" else ("", text)
        char_fit = {k: v for k, v in (fit or {}).items() if k in ("ratio", "spacing")}   # line spacing keeps the style value to match the row height, which is computed from the style line spacing
        row = self._row(role)
        if one_line_w is not None:
            hang = lib.label_hang_hu(label, row[3] * 100, lib.fit_value("ratio", 100, char_fit), lib.fit_value("spacing", 0, char_fit)) if label else 0
            room = one_line_w - lib.CELL_MARGIN[0] - lib.CELL_MARGIN[1] - row[6] - hang
            ratio, line, char_fit = min(((squeezed[1], ln, squeezed[0]) for ln in body.split("\n")
                                         for squeezed in [self._one_line_fit(ln, row[3], room, char_fit)]), key=lambda found: found[0])
            self.one_line_count += 1
            if ratio < lib.ONE_LINE_WARN_RATIO:
                print(lib.one_line_warning([(ratio, line)], None, "ratio", lib.ONE_LINE_WARN_RATIO))
        p = self._cell_para(cell, f"{label}\t{body}" if label else text, role, align, fit=char_fit)
        if label:   # row that starts with a source label or the ※ mark: a tab and a hanging indent align the second and later lines (forced breaks and wrapped lines) with the start of the first-line text
            hang = tw(lib.label_hang_hu(label, row[3] * 100, lib.fit_value("ratio", 100, char_fit), lib.fit_value("spacing", 0, char_fit)))
            p.paragraph_format.left_indent = Twips(tw(row[6]) + hang)
            p.paragraph_format.first_line_indent = Twips(-hang)
        self._tc_style(cell._tc, [], None, None)
        line_h = row[3] * row[10]   # font size (pt) times line spacing (%) is the line height in HWPUNIT
        self._row_height(t.rows[ri], lib.source_row_height(text, line_h) if role == "source" else lib.ROW_BASE_H)

    def table(self, e: lib.Element):
        rows = [r + [""] * (max(len(x) for x in e.data["rows"]) - len(r)) for r in e.data["rows"]]
        nrow, ncol = len(rows), len(rows[0])
        widths = e.data.get("split_widths") or lib.calc_col_widths(rows, self.table_max_w)
        aligns = lib.col_aligns(rows, e.data["aligns"])
        hdr = lib.table_header_rows(e, rows)
        strong_cells = lib.emphasis_cells(e, nrow, ncol, hdr)
        if nrow > lib.LONG_TABLE_ROWS and self.long_table_mode == "split":
            for sub in lib.split_table(e, rows, widths):
                self.table(sub)
            return
        self.gap()
        unit, sources = e.data.get("unit"), e.data.get("sources", [])
        head = 1 if unit else 0
        long = nrow > lib.LONG_TABLE_ROWS and not e.data.get("split_done")
        # table divided at page boundaries: rows are released from the keep chain and the header row repeats
        page_split = lib.table_page_split(e, long, self.cell_break)
        pos_role = lib.table_pos_role(self.p, bool(e.text))   # a table without a caption takes the margins of the figure position style
        self._spacer(pos_role, "before")
        if e.text:
            self.caption_uncounted = bool(e.data.get("uncounted"))   # the caption of an uncounted table is written without a number and without a list entry
            self._caption("TABLE", e.text, "TOP")
            self.caption_uncounted = False
        t = self._new_table(nrow + head + len(sources), widths)
        vspans, hspans = lib.table_spans(rows, hdr, self.merge_mode)
        # merge area: anchor (row, column) → (end row, end column). Rows count manuscript rows including the header
        anchors: dict[tuple[int, int], tuple[int, int]] = {}
        covered: set[tuple[int, int]] = set()
        for r0, c0, r1, c1 in lib.merge_regions(vspans, hspans, hdr):   # vertical, horizontal and rectangular merges
            anchors[(r0, c0)] = (r1, c1)
            covered |= {(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)} - {(r0, c0)}
        for (r0, c0), (r1, c1) in anchors.items():
            t.cell(head + r0, c0).merge(t.cell(head + r1, c1)).width = Twips(tw(sum(widths[c0:c1 + 1])))
        attached, table_w = lib.one_line_attached(self.fit), sum(widths)   # kinds of attached rows that take the one-line setting
        if unit:
            self._transparent_row(t, 0, ncol, unit, "unit", "RIGHT", self.fit, table_w if "unit" in attached else None)
        for k, src in enumerate(sources):
            self._transparent_row(t, head + nrow + k, ncol, src, "source", "LEFT", self.fit, table_w if lib.attached_row_kind(src) in attached else None)
        line_scale = lib.fit_line_scale(self._row("table_cell")[10], self.fit)
        size_scale = lib.fit_size_scale(self._row("table_cell")[3], self.fit)
        height_scale = line_scale * size_scale
        one_line = lib.one_line_cells(self.fit, nrow, ncol)   # cells that take the one-line setting
        tight: list[tuple[float, str]] = []            # cells whose estimated ratio is below the notice threshold (ratio, text)
        heights = [round(h * height_scale) for h in lib.row_heights(rows, widths, hdr, vspans, hspans, lib.fit_char_scale(self.fit) * size_scale,
                                                                     lib.fit_cell_margin(self.fit), lib.fit_row_pad_scale(self.fit, height_scale), one_line)]
        for ri, row in enumerate(rows):
            self._row_height(t.rows[head + ri], heights[ri], cant_split=page_split != lib.PAGE_SPLIT_LINE,   # only the plain split breaks between lines inside a row
                             header=bool(page_split) and ri < hdr)
            for ci, raw in enumerate(row):
                if (ri, ci) in covered:
                    continue
                cell = t.cell(head + ri, ci)
                strong = (ri, ci) in strong_cells
                fill = self.special_cell(raw)
                val, roles = lib.cell_lines("" if fill else raw, self._cell_line_role)
                kind = lib.diagram_cell_kind(e, ri, ci, raw, hdr)
                is_head = ri < hdr if kind is None else kind == "title"   # in a box diagram table every title cell takes the header shape
                is_head = is_head or (ri, ci) in e.data.get("label_cells", set())   # item name cells of a headerless table
                role, align = lib.cell_role(lib.cell_align(aligns[ci], val), is_head)
                if kind == "gap":
                    align = "CENTER"
                r1, c1 = anchors.get((ri, ci), (ri, ci))
                squeeze = (ri, ci) in one_line and bool(val.strip())
                margin = lib.fit_cell_margin(self.fit)
                lowest = None
                for li, line in enumerate(val.split("\n")):
                    br = roles[li] if li < len(roles) and not is_head else None
                    line_fit = self.fit
                    if squeeze:   # adjustment with the ratio that fits each line on one line added
                        line_row = self._row(br or role)
                        line_pt = lib.fit_value("size", line_row[3], self.fit) if (self.fit or {}).get("size") else line_row[3]
                        room = sum(widths[ci:c1 + 1]) - margin[0] - margin[1] - self._text_start(br or role)
                        line_fit, ratio = self._one_line_fit(line, line_pt, room, self.fit)
                        lowest = min(lowest or (ratio, line), (ratio, line))
                    self._cell_para(cell, line, br or role, None if br else align, True if is_head or strong else None, first=li == 0,
                                    fit=line_fit)
                if squeeze:
                    self.one_line_count += 1
                    if lowest[0] < lib.ONE_LINE_WARN_RATIO:
                        tight.append(lowest)
                sides = lib.edge_sides(ci, c1, ncol)  # shaded cells also follow the table's outer left and right rule (same rules as hwpx)
                style_fill = fill or (lib.HEADER_FILL if is_head else lib.EMPHASIS_FILL if strong else None)
                if kind:   # box diagram table: box cells get borders on all four sides; empty cells and flow mark cells get no border and no fill
                    sides, style_fill = ([], None) if kind == "gap" else (lib.DIAGRAM_SIDES, style_fill)
                for rr in range(ri, r1 + 1):  # the same rules and fill for continued cells of a vertical merge
                    tc = t.rows[head + rr]._tr.tc_lst[self._tc_index(t.rows[head + rr]._tr, ci)]
                    self._tc_style(tc, sides, style_fill, lib.fit_cell_margin(self.fit))
        if tight:
            print(lib.one_line_warning(tight, e.text or rows[0][0], "ratio", lib.ONE_LINE_WARN_RATIO))
        if page_split and head:  # Word repeats only rows continuous from the first table row, so the unit row is included in repetition
            t.rows[0]._tr.get_or_add_trPr().append(_w("tblHeader"))
        if page_split:  # split table: the unit row and the header rows stay on the page of the first body row, and the last body row on the page of the source rows
            kept = set(range(head + hdr)) | (set(range(head + nrow - 1, len(t.rows) - 1)) if sources else set())
        else:  # like a 한/글 treat-as-character table, move the whole table to the next page instead of splitting it at a page boundary
            kept = set(range(len(t.rows) - 1))
        for ri in sorted(kept):
            for cell in t.rows[ri].cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True
        self._spacer(pos_role, "after")
        self.after_block = True

    @staticmethod
    def _tc_index(tr, grid_col: int) -> int:
        """Cell index in the row for a grid column position (reflects the span of horizontal merges)"""
        col = 0
        for i, tc in enumerate(tr.tc_lst):
            if col >= grid_col:
                return i
            col += tc.grid_span
        return len(tr.tc_lst) - 1

    # ── Figures ────────────────────────────────────────────────────────────
    def image(self, e: lib.Element):
        prepared = lib.prepare_image(e)
        if prepared is None:
            return
        data, _fmt, w_mm, h_mm = prepared
        self.gap()
        w_hu, h_hu, table_w = lib.fit_figure(round(w_mm * 7200 / 25.4), round(h_mm * 7200 / 25.4), self.body_w)
        sources = e.data.get("sources", [])
        self._spacer("fig_pos", "before")
        if e.text and lib.FIG_CAPTION_SIDE == "TOP":
            self._caption("PICTURE", e.text, "TOP")
        if not lib.FIGURE_IN_TABLE:
            p = self._new_para("fig_pos", "CENTER")
            p.paragraph_format.line_spacing = 1.0  # fixed line spacing clips pictures
            zero_picture_distance(p.add_run().add_picture(io.BytesIO(data), width=Emu(w_hu * EMU_PER_HU), height=Emu(h_hu * EMU_PER_HU)))
            if e.text and lib.FIG_CAPTION_SIDE != "TOP":
                self._caption("PICTURE", e.text, "BOTTOM")
            for src in sources:
                self.para("source", src)
        else:  # put the picture and the source row in a transparent one-column table (same composition as hwpx)
            # round the table width up to a twip. If rounding makes the inner cell width narrower than the figure, the fixed-width table cuts the right side of the figure
            t = self._new_table(1 + len(sources), [math.ceil(table_w / HU_PER_TWIP) * HU_PER_TWIP])
            cell = t.cell(0, 0)
            # the figure cell paragraph takes the body style with no paragraph margins. The blank paragraphs before and after the table (_spacer) give the spacing around the figure
            p = self._cell_para(cell, "", "body", "CENTER")
            p.paragraph_format.space_before = p.paragraph_format.space_after = Twips(0)
            p.paragraph_format.line_spacing = 1.0
            zero_picture_distance(p.add_run().add_picture(io.BytesIO(data), width=Emu(w_hu * EMU_PER_HU), height=Emu(h_hu * EMU_PER_HU)))
            # write the left and right margins used for the table width and the top and bottom figure cell margins into the cell (same values as the hwpx figure cell)
            self._tc_style(cell._tc, [], None, (lib.CELL_MARGIN[0], lib.CELL_MARGIN[1], lib.FIGURE_CELL_MARGIN_TB, lib.FIGURE_CELL_MARGIN_TB))
            # the minimum row height is the figure height + the top and bottom figure cell margins. The cell margins give the room inside the cell
            self._row_height(t.rows[0], h_hu + 2 * lib.FIGURE_CELL_MARGIN_TB, cant_split=True)
            attached = lib.one_line_attached(self.fit)   # kinds of attached rows that take the one-line setting
            for k, src in enumerate(sources):
                self._transparent_row(t, 1 + k, 1, src, "source", "LEFT", self.fit, table_w if lib.attached_row_kind(src) in attached else None)
            cap_below = bool(e.text) and lib.FIG_CAPTION_SIDE != "TOP"
            # Why: a caption below is a paragraph outside the table, so the last row must also keep with next, or the caption can fall away at a page boundary
            for row in (t.rows if cap_below else t.rows[:-1]):
                for p in row.cells[0].paragraphs:
                    p.paragraph_format.keep_with_next = True
            if cap_below:
                self._caption("PICTURE", e.text, "BOTTOM")
        self._spacer("fig_pos", "after")
        self.after_block = True

    # ── Bands ────────────────────────────────────────────────────────────
    def band_emit(self, spec: dict):
        """A one-row, three-cell table. Spacing before and after is an empty paragraph of the band position style value, and keep-with-next is handled by the style"""
        self.gap()
        first = self._spacer("band_pos", "before")
        t = self._new_table(1, spec["widths"])
        row = t.rows[0]
        self._row_height(row, spec["height"], cant_split=True)
        for ci, (text, pt, color, align, fill, border) in enumerate(spec["cells"]):
            cell = row.cells[ci]
            p = self._cell_para(cell, "", "band_cell", align)
            p.paragraph_format.keep_with_next = True
            self._run(p, text, "band_cell", pt=pt / HU_PER_PT, bold=True, color=color, font_key=self._row("chapter")[2])
            if ci == 0:
                self.band_host = p   # paragraph of the number cell. The TOC bookmark goes here so that it moves with the band
            sides = ["top", "bottom", "left", "right"] if border else []
            self._tc_style(cell._tc, sides, fill, None)
            if border:  # the band border has a different color and width from table rules
                for b in cell._tc.tcPr.find(qn("w:tcBorders")):
                    b.set(qn("w:color"), border.lstrip("#"))
                    b.set(qn("w:sz"), str(max(2, round(self.spec["band_border_mm"] * EIGHTHS_PER_MM))))
        self._spacer("band_pos", "after")
        return first

    def summary_emit(self, spec: dict):
        """Record one cell paragraph per summary line in a one-row, one-cell table. Spacing before and after is an empty paragraph of the band position style value"""
        self.gap()
        first = self._spacer("band_pos", "before")
        t = self._new_table(1, [spec["width"]])
        row = t.rows[0]
        self._row_height(row, lib.ROW_BASE_H * len(spec["lines"]), cant_split=True)
        cell = row.cells[0]
        for i, (line, fit) in enumerate(zip(spec["lines"], spec["fits"])):   # typesetting adjustments (ratio, letter spacing, line spacing, one-line setting) apply per summary line
            if (fit or {}).get(lib.FIT_ONE_LINE):
                room = spec["width"] - spec["margin"][0] - spec["margin"][1] - (spec.get("hang") or self._text_start(spec["role"]))
                fit = self._one_line_para(line, spec["role"], self._row(spec["role"])[3], room, fit)
            p = self._cell_para(cell, line, spec["role"], bold=True, first=i == 0, fit=fit)
            if spec.get("hang"):   # emphasis sentence: a tab after the symbol and a hanging indent start the sentence of the first line and the second line at the same position
                p.paragraph_format.alignment = JC["LEFT"]
                p.paragraph_format.left_indent = Twips(tw(self._row(spec["role"])[6]) + tw(spec["hang"]))
                p.paragraph_format.first_line_indent = Twips(-tw(spec["hang"]))
        self._tc_style(cell._tc, spec["sides"], spec["fill"], spec["margin"])
        for b in cell._tc.tcPr.find(qn("w:tcBorders")):   # the box rules use a color and weight different from table rules (the same values as band borders)
            if b.get(qn("w:val")) != "nil":
                b.set(qn("w:color"), spec["border"].lstrip("#"))
                b.set(qn("w:sz"), str(max(2, round(self.spec["band_border_mm"] * EIGHTHS_PER_MM))))
        self._spacer("band_pos", "after")
        return first

    def heading_para(self, role: str, label: str, pt: int | None):
        p = self._new_para(role)
        numpr = p._p.get_or_add_pPr().get_or_add_numPr()
        numpr.get_or_add_numId().val = 0
        self._run(p, label, role, pt=pt / HU_PER_PT if pt else None, bold=True if pt else None, fit=self.fit)
        return p

    def chapter_started(self, p):
        """The caption field (SEQ \\r 1) handles restarting caption numbers per chapter"""

    def after_table(self, e):
        """Cell fill and number counting are handled while recording tables"""

    def after_image(self, e):
        """Number counting is handled while recording captions"""

    # ── Front matter (cover, TOC), headers, page numbers ─────────────────────────────────
    def _people_table(self, rows: list[list[str]], pt: float):
        """People table of the submission letter: three borderless columns (role, name, rank). Returns the table element"""
        t = self._new_table(len(rows), [round(self.body_w * ratio) for ratio in lib.LETTER_PEOPLE_WIDTHS])
        for row, values in zip(t.rows, rows):
            self._row_height(row, lib.LETTER_PEOPLE_ROW_H)
            for cell, value in zip(row.cells, values):
                p = self._cell_para(cell, "", "body", "LEFT")
                if value:
                    self._run(p, value, "body", pt=pt, bold=False, font_key=self._row("chapter")[2])
                self._tc_style(cell._tc, [], None, None)
        return t._tbl

    def _front_matter(self, cover: dict | None):
        """Put the cover, submission letter and TOC in front sections and start page numbers of the body section from 1. Paragraph order is lib.front_matter_items
        Binding page alignment starts the submission letter, TOC and body as odd-page sections. Word inserts a blank page when the previous unit ends on an odd page"""
        body = self.doc.element.body
        anchor = body[0]
        body_sect = self.doc.sections[0]._sectPr   # first body section (with divider pages the body has several sections)
        made = [self._new_para("body")._p]   # empty 바탕글 line at the start of the front section (same as the first paragraph of an hwpx section)
        front_start = None         # how the open front section starts. None for the first section of the document
        body_start = SECTION_NEXT
        section_first = False      # the paragraph right after a section break. The section break replaces its page break

        def close_front(next_start: str | None):
            """Close the open front section at the last paragraph"""
            nonlocal front_start
            sect = copy.deepcopy(self._sect_template())
            if front_start:
                _insert_ordered(sect, _w("type", val=front_start), SECTPR_ORDER)
            made[-1].get_or_add_pPr().append(sect)
            front_start = next_start
            self._front_sections += 1
        for it in lib.front_matter_items(cover, self.toc, self.toc_items, self.toc_pages, self.letter, self.binding):
            kind = it["kind"]
            if kind == "odd_start":
                self.binding_sections += 1
                if it["key"] == "body":
                    body_start = SECTION_ODD
                else:
                    close_front(SECTION_ODD)
                    section_first = True
                continue
            page_break, section_first = bool(it.get("page_break")) and not section_first, False
            if kind in ("blank", "cover", "letter"):
                p = self._new_para("body", it.get("align", "CENTER"))
                p.paragraph_format.page_break_before = page_break or None
                if kind != "blank":
                    self._run(p, it["text"], "body", pt=it["pt"] / HU_PER_PT, bold=it["bold"],
                              font_key=self._row("chapter")[2])
            elif kind == "people":
                made.append(self._people_table(it["rows"], it["pt"] / HU_PER_PT))
                continue
            elif kind == "toc_title":
                p = self._new_para("chapter", "CENTER")
                p.paragraph_format.page_break_before = page_break
                self._text(p, it["text"], self._row("chapter")[3])
            else:  # toc_entry, list_entry
                item = it.get("item")
                role = "toc_chapter" if item == "chapter" else "toc_section"
                p = self._new_para(role)
                if kind == "list_entry":
                    p.paragraph_format.left_indent = Twips(tw(lib.TOC_LIST_INDENT))
                elif item not in ("chapter", "section"):   # chapters and sections keep the margin of the style
                    p.paragraph_format.left_indent = Twips(tw(lib.TOC_INDENT[item]))
                numbered = bool(it["name"]) or it["page"] is not None
                self._text(p, it["text"] + ("\t" if numbered else ""), self._row(role)[3])
                if it["page"] is not None:   # entry text, tab, page number, in this order. A renderer page number is plain text
                    self._text(p, str(it["page"]), self._row(role)[3])
                elif it["name"]:   # the bookmark method writes a page reference
                    self._page_ref(p, it["name"], toc_refs.PLACEHOLDER)
            made.append(p._p)
        for el in made:
            anchor.addprevious(el)
        close_front(None)
        _insert_ordered(body_sect, _w("type", val=body_start), SECTPR_ORDER)
        _insert_ordered(body_sect, _w("pgNumType", start=1), SECTPR_ORDER)

    def _sect_template(self):
        """Copy of section settings without header and footer references, page number start, and first page distinction (page size, margins, columns)"""
        sect = copy.deepcopy(self.doc.element.body.sectPr)
        for tag in ("headerReference", "footerReference", "pgNumType", "titlePg", "type"):
            for el in sect.findall(qn(f"w:{tag}")):
                sect.remove(el)
        return sect

    def _first_body_section(self):
        """The first body section that defines headers and footers. Later sections inherit the previous section's definitions by Word's rules"""
        return self.doc.sections[self._front_sections]

    def _end_section(self, next_start: str):
        """Close the open body section at the preceding paragraph and set how the next section starts. The start type and the different first page of the closed section are the values set when it was opened"""
        body = self.doc.element.body
        last = body[-2] if body[-1].tag == qn("w:sectPr") else body[-1]
        if last.tag != qn("w:p") or last.find(qn("w:pPr") + "/" + qn("w:sectPr")) is not None:
            self.pending_break = False   # no paragraph can hold the section settings here: an empty body line holds them
            last = self._new_para("body")._p
        sect = self._sect_template()
        if self._section_divider:
            _insert_ordered(sect, _w("titlePg"), SECTPR_ORDER)
        _insert_ordered(sect, _w("type", val=self._section_start), SECTPR_ORDER)
        last.get_or_add_pPr().append(sect)
        self._section_start, self._section_divider = next_start, False
        self._body_closed += 1
        self.binding_sections += next_start == SECTION_ODD

    def binding_chapter_start(self):
        """Binding page alignment: a chapter that starts a new page starts as an odd-page section"""
        self._end_section(SECTION_ODD)
        self.pending_break = self._section_fresh = True   # first paragraph of a page. The section break replaces the page break

    def binding_divider_end(self):
        """Binding page alignment: close the divider section and start the chapter body as an odd-page section. Word leaves the even page after the divider blank"""
        self.binding_chapter_start()

    def binding_anchor(self, p):
        """The first paragraph of a chapter is recorded for the hwpx page layout lookup. In docx the section break makes the odd-page start"""

    def _finish_sections(self):
        """Match the settings of the last section to the state of the open section (binding page alignment). The chapter body after a divider is a section of its own, so the last section does not start with a divider"""
        if not self.binding:
            return
        final = self.doc.element.body.sectPr
        for title in final.findall(qn("w:titlePg")):
            if not self._section_divider:
                final.remove(title)
        if self._body_closed:   # _front_matter sets how the first body section starts
            _insert_ordered(final, _w("type", val=self._section_start), SECTPR_ORDER)

    def divider_emit(self, spec: dict, new_page: bool):
        """Divider page: a divider band after an empty 바탕글 line. A divider page is the first page of a new section and hides the page number with an empty first-page header and footer
        Why a section: Word has no per-page hide feature, so a section's 'different first page' produces the same result as 한/글's hide feature"""
        body = self.doc.element.body
        if new_page:  # close the previous section at the preceding paragraph. The new section starts on the next page (on an odd page with binding page alignment)
            self._end_section(SECTION_ODD if self.binding else SECTION_NEXT)
        self._section_divider = True
        final = body.sectPr
        _insert_ordered(final, _w("titlePg"), SECTPR_ORDER)   # keep the first page distinction if the last section also starts with a divider page
        self.pending_break = False
        for _ in range(self.spec["divider_top_lines"]):
            self._new_para("body")
        return self.band_emit(spec)

    def set_header(self, spec: str | None):
        if not spec:
            return
        text, align = lib.parse_header_spec(spec)
        header = self._first_body_section().header
        header.is_linked_to_previous = False
        p = header.paragraphs[0]
        p.style = self.doc.styles[self.style_names[self.base_names["header_text"]]]
        p.paragraph_format.alignment = JC[align]
        self._text(p, text, self.rows[self.base_names["header_text"]][3])

    def set_page_number(self, on: bool):
        """'- N -' centered in the footer. The front section (cover, TOC) has no page numbers"""
        if not on:
            return
        footer = self._first_body_section().footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0]
        p.style = self.doc.styles[self.style_names[self.base_names["page_number"]]]
        p.paragraph_format.alignment = JC["CENTER"]
        pt = self.rows[self.base_names["page_number"]][3]
        self._text(p, "- ", pt)
        for kind, text in (("begin", None), (None, " PAGE "), ("separate", None), (None, "1"), ("end", None)):
            r = p.add_run()
            if kind:
                r._r.append(_w("fldChar", fldCharType=kind))
            elif text == " PAGE ":
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = text
                r._r.append(it)
            else:
                r.text = text
        self._text(p, " -", pt)

    # ── Save ────────────────────────────────────────────────────────────
    def _write_footnotes(self):
        """Footnote part (footnotes.xml) and the separator reference in settings. python-docx has no footnote API, so the part is registered directly"""
        if not self._footnotes:
            return
        style_id = self.doc.styles[self.style_names[self.base_names["footnote"]]].style_id
        sep = ('<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
               '<w:r><w:separator/></w:r></w:p></w:footnote>'
               '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
               '<w:r><w:continuationSeparator/></w:r></w:p></w:footnote>')
        pt = self.rows[self.base_names["footnote"]][3]
        gap = self._space_twips(pt)

        def runs(text: str) -> str:  # character spacing that matches the 한/글 space width in space pieces (same rule as the body _text)
            out = []
            for part in SPACE_SPLIT_RE.split(text):
                if part:
                    rpr = f'<w:rPr><w:spacing w:val="{gap}"/></w:rPr>' if part[0] == " " and gap else ""
                    out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
            return "".join(out)
        frame = getattr(self, "part_frame", None)
        offset = frame.notes if frame and frame.notes else 0   # a segment build uses the footnote numbers of the whole document

        def indent(fid: int) -> str:
            """Footnote spacing: hanging indent fitted to the digits of the number (width of the number, the character after it and the space). The second line starts where the text after the space starts"""
            if not self.note_space:
                return ""
            hang = tw(pt * HU_PER_PT * lib.note_prefix_em(str(offset + fid), FOOTNOTE_SUFFIX, self.spec["space_em"]))
            return f'<w:ind w:left="{hang}" w:hanging="{hang}"/>'
        gap_text = " " if self.note_space else ""   # by default the text follows the number with no space (same as hwpx)
        notes = "".join(
            f'<w:footnote w:id="{fid}"><w:p><w:pPr><w:pStyle w:val="{style_id}"/>{indent(fid)}</w:pPr>'
            f'<w:r><w:footnoteRef/></w:r>{runs(FOOTNOTE_SUFFIX + gap_text + text)}</w:p></w:footnote>'
            for fid, text in self._footnotes)
        blob = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:footnotes {nsdecls("w")}>{sep}{notes}</w:footnotes>'
        part = Part(PackURI("/word/footnotes.xml"), CT.WML_FOOTNOTES, blob.encode("utf-8"), self.doc.part.package)
        self.doc.part.relate_to(part, RT.FOOTNOTES)
        settings = self.doc.settings.element
        fpr = parse_xml(f'<w:footnotePr {nsdecls("w")}><w:footnote w:id="-1"/><w:footnote w:id="0"/></w:footnotePr>')
        compat = settings.find(qn("w:compat"))
        compat.addprevious(fpr) if compat is not None else settings.append(fpr)

    def _blank_divider_pages(self):
        """State empty first-page header and footer definitions for divider sections (first page distinction)
        Why: without a first-page definition, LibreOffice shows the previous section's default footer (page number) on the divider page"""
        for section in self.doc.sections:
            if section.different_first_page_header_footer:
                section.first_page_header.is_linked_to_previous = False
                section.first_page_footer.is_linked_to_previous = False

    def save(self, out: str):
        self._finish_sections()
        self._blank_divider_pages()
        self._write_footnotes()
        self.doc.save(os.path.abspath(out))
