"""DOCX typesetter: builds a Word document from the same manuscript elements and the same form definition (form.py) as HWPX.

Form mapping principles
- Style values (font, size, bold, character width ratio, character spacing, alignment, margins, line spacing) are taken from form.py with only the units converted
- Chapter, section, and subsection headings use Word built-in heading styles so the navigation pane recognizes them
- Bullets are Word bullet lists so that wrapped second lines align with the text start line
- Table numbers are SEQ fields; field results are prefilled so viewers that do not update fields still show them
- The TOC is made of ordinary paragraphs (entry text, tab, PAGEREF page reference) and each listed item gets a bookmark. The Word TOC field is not used
"""
from __future__ import annotations

import copy
import datetime as dt
import io
import math
import re
import sys

import config as C
import manuscript as M
import toc_refs
from config import msg
from form import FORMS, Char, Para, with_break_options
from hwpx_writer import MANUAL_SYMBOLS, cell_sides, load_profile, parse_cover, parse_header_spec

try:
    from docx import Document
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.opc.packuri import PackURI
    from docx.opc.part import XmlPart
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Emu
    from lxml import etree
except ImportError:   # pragma: no cover
    sys.exit(msg("err_no_docx"))

ALIGN = {"JUSTIFY": "both", "LEFT": "left", "CENTER": "center", "RIGHT": "right", "DISTRIBUTE": "distribute"}
FOOTNOTES_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"
EMU_PER_HWPUNIT = 127             # 914400 EMU / 7200 HWPUNIT
HWPUNIT_PER_TWIP = 5              # 7200 HWPUNIT / 1440 twip


def tw(hwpunit: float) -> int:
    """HWPUNIT(1/7200 in) → twip(1/1440 in)"""
    return round(hwpunit / HWPUNIT_PER_TWIP)


def el(tag: str, **attrs) -> "OxmlElement":
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn(k.replace("__", ":")), str(v))
    return e


def sub(parent, tag: str, **attrs):
    e = el(tag, **attrs)
    parent.append(e)
    return e


def bullet_hanging_pt(head: tuple, size: float) -> float:
    """Bullet symbol width + gap after the symbol + width adjustment. Aligns the second line where Hangul's automatic bullet hanging indent puts it."""
    _, char, offset, adjust = head
    return M.bullet_head_hu(char, size * 100, offset, adjust) / 100


def rpr_xml(char: Char, bold: bool | None = None) -> "OxmlElement":
    """Character shape → w:rPr. Word has one East Asian font slot, so the Hangul slot values are used."""
    faces, ratio, spacing = char.faces, char.ratios[0], char.spacings[0]
    r = el("w:rPr")
    sub(r, "w:rFonts", w__ascii=faces[1], w__hAnsi=faces[1], w__eastAsia=faces[0], w__cs=faces[0])
    b = char.bold if bold is None else bold
    sub(r, "w:b", w__val=int(b))
    sub(r, "w:bCs", w__val=int(b))
    sub(r, "w:color", w__val="000000")
    if spacing:
        sub(r, "w:spacing", w__val=round(char.size * spacing / 100 * 20))
    if ratio != 100:
        sub(r, "w:w", w__val=ratio)
    sub(r, "w:sz", w__val=round(char.size * 2))
    sub(r, "w:szCs", w__val=round(char.size * 2))
    return r


def ppr_xml(para: Para, char: Char, num_id: int | None = None, align: str | None = None,
            before_extra: int = 0, after_extra: int = 0, exact_line: int | None = None) -> "OxmlElement":
    """Paragraph shape → w:pPr. Line spacing is a percentage of font size, so it becomes a minimum line height."""
    intent, left, right, prev, nxt = para.margin
    p = el("w:pPr")
    if para.keep_next:
        sub(p, "w:keepNext")
    if para.widow:   # widow and orphan control (same as widowOrphan of the HWPX paragraph shape). Off in the document defaults
        sub(p, "w:widowControl", w__val=1)
    if num_id is not None:
        numpr = sub(p, "w:numPr")
        sub(numpr, "w:ilvl", w__val=0)
        sub(numpr, "w:numId", w__val=num_id)
    sub(p, "w:snapToGrid", w__val=0)
    if exact_line is not None:
        sub(p, "w:spacing", w__before=tw(prev + before_extra), w__after=tw(nxt + after_extra),
            w__line=exact_line, w__lineRule="exact")
    else:
        sub(p, "w:spacing", w__before=tw(prev + before_extra), w__after=tw(nxt + after_extra),
            w__line=round(char.size * para.line / 100 * 20), w__lineRule="atLeast")
    head = para.head if isinstance(para.head, tuple) and para.head[0] == "BULLET" else None
    if head and num_id is not None:
        hang = round(bullet_hanging_pt(head, char.size) * 20)
        sub(p, "w:ind", w__left=tw(left) + hang, w__right=tw(right), w__hanging=hang)
    elif intent < 0:
        sub(p, "w:ind", w__left=tw(left - intent), w__right=tw(right), w__hanging=tw(-intent))
    else:
        sub(p, "w:ind", w__left=tw(left), w__right=tw(right), w__firstLine=tw(intent))
    sub(p, "w:jc", w__val=ALIGN[align or para.align])
    return p


# Schema order of the child elements of section settings (w:sectPr)
SECT_CHILD_ORDER = ["headerReference", "footerReference", "footnotePr", "endnotePr", "type", "pgSz", "pgMar",
                    "paperSrc", "pgBorders", "lnNumType", "pgNumType", "cols", "formProt", "vAlign",
                    "noEndnote", "titlePg", "textDirection", "bidi", "rtlGutter", "docGrid", "printerSettings"]


class DocxBuilder(M.TocMarks):
    def __init__(self, form_name: str, page_break: str, keep_next: bool = True, widow: bool = False):
        self.form = with_break_options(FORMS[form_name], keep_next, widow)   # paragraph break settings (build --keep-next, --widow-orphan)
        self.form_name = form_name
        self.p = load_profile(form_name)
        self.doc = Document()
        self.numbering = M.Numbering(page_break)
        self.style_ids: dict[str, str] = {}
        self.num_ids: dict[str, int] = {}
        self.pending_break = False
        self.part_frame = None      # conditions around a part build (build --part, M.PartFrame). Heading and footnote numbers continue and guide pages go before and after the part
        self.toc_items: list[tuple[str, str, str | None]] = []   # items listed in the TOC (M.TocMarks)
        self.caption_n = {"TABLE": 0, "PICTURE": 0}
        self.fn_part = None
        self.fn_count = 0
        self.notes = M.NoteRegistry(None)   # source footnote merging and the same-page footnote cleanup (build --footnote-merge, --footnote-page-dedupe)
        self.last_para = None
        self.body_w = self.form.page.width - self.form.page.left - self.form.page.right
        self.table_max_w = self.body_w - C.TABLE_INDENT_MARGIN
        self.numbered_square = False
        self.source_layout = C.DEFAULT_SOURCE_LAYOUT
        self.fit = None   # adjustment of the element being typeset (manuscript adjustment line)
        self.toc = False
        self.toc_scope = C.TOC_SCOPE_DEFAULT
        self.toc_pages = None   # renderer page numbers (M.TocMarks)
        self.cover = None
        self.page_number = False
        self.header_spec = None
        self.merge_mode = "auto"
        self.long_table_mode = "engine"
        self.cell_break = False
        self.note_space = False            # footnote spacing (build --footnote-space): a space after the footnote number, with the second line aligned to the text after the space
        self.one_line_count = 0            # number of paragraphs and cells that got the one-line setting (adjustment lines of the manuscript)
        self.binding = False               # binding page alignment (build --binding): the unit after the cover, the body and the chapters start as odd-page sections
        self.section_ends: list = []       # section settings elements placed at chapter ends (binding page alignment). _finish fills them with the body section settings
        self.binding_sections = 0          # number of sections set to start on an odd page (result notice of binding page alignment)
        self._setup_styles()
        self._font_table()

    # ── Font table ─────────────────────────────────────────────────────────
    def _font_table(self):
        """Writes each form font's English name, character set, and family to the font table. The font names themselves are not changed."""
        part = next(r.target_part for r in self.doc.part.rels.values() if r.reltype == RT.FONT_TABLE)
        root = parse_xml(part.blob)
        known = {f.get(qn("w:name")) for f in root.findall(qn("w:font"))}
        faces = {f for st in self.form.styles for f in st.char.faces} | set(self.form.default_char.faces)
        for face in sorted(faces - known):
            font = sub(root, "w:font", w__name=face)
            if face in C.DOCX_FONT_ALT_NAMES:
                sub(font, "w:altName", w__val=C.DOCX_FONT_ALT_NAMES[face])
            sub(font, "w:charset", w__val="81")
            family = "roman" if "Myeongjo" in C.DOCX_FONT_ALT_NAMES.get(face, "") else "swiss"
            sub(font, "w:family", w__val=family)
            sub(font, "w:pitch", w__val="variable")
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    # ── Styles ─────────────────────────────────────────────────────────────
    def _style_el(self, style_id: str, name: str, kind: str = "paragraph"):
        styles = self.doc.styles.element
        st = next((s for s in styles.findall(qn("w:style")) if s.get(qn("w:styleId")) == style_id), None)
        if st is None:
            st = el("w:style", w__type=kind, w__styleId=style_id)
            sub(st, "w:name", w__val=name)
            sub(st, "w:qFormat")
            styles.append(st)
        for tag in ("w:pPr", "w:rPr", "w:link", "w:basedOn", "w:next"):
            for old in st.findall(qn(tag)):
                st.remove(old)
        return st

    def _setup_styles(self):
        form = self.form
        body = form.style("body")
        # document defaults: the form's body font, Korean language setting, no space after paragraphs
        defaults = self.doc.styles.element.find(qn("w:docDefaults"))
        rpr_def = defaults.find(qn("w:rPrDefault")).find(qn("w:rPr"))
        rpr_def.clear()
        for child in rpr_xml(body.char):
            rpr_def.append(child)
        # with the Latin language set to ko-KR, LibreOffice breaks lines inside numbers (3,|456). The defaults are the same pair as the default of Korean Word documents
        sub(rpr_def, "w:lang", w__val=C.label("language.latin"), w__eastAsia=C.label("language.east_asia"), w__bidi="ar-SA")
        ppr_def = defaults.find(qn("w:pPrDefault")).find(qn("w:pPr"))
        ppr_def.clear()
        # widow and orphan control off (same as widowOrphan of the HWPX paragraph shapes). Why: when on, Word pushes paragraph lines at a page boundary to the next page and leaves blank lines at the page bottom
        sub(ppr_def, "w:widowControl", w__val=0)
        # turn off automatic spacing between Hangul and Latin text and between Hangul and numbers (same as autoSpacing in the HWPX paragraph shapes)
        sub(ppr_def, "w:autoSpaceDE", w__val=0)
        sub(ppr_def, "w:autoSpaceDN", w__val=0)
        sub(ppr_def, "w:spacing", w__after=0, w__line=240, w__lineRule="auto")
        self._define_bullets()
        heading_map = C.DOCX_HEADING_STYLES[self.form_name]
        for st in form.styles:
            if st.kind != "PARA":
                continue
            if st.role == "body":
                sid = "Normal"
            elif st.role in heading_map:
                sid = heading_map[st.role].replace(" ", "")
            elif st.role == "footnote":
                sid = "FootnoteText"
            elif st.role == "toc_chapter":
                sid = "TOC1"
            elif st.role == "toc_section":
                sid = "TOC2"
            else:
                sid = "RB" + "".join(w.capitalize() for w in st.role.split("_"))
            self.style_ids[st.role] = sid
            builtin_name = {"Normal": "Normal", "FootnoteText": "footnote text", "TOC1": "toc 1", "TOC2": "toc 2"}.get(sid)
            if sid.startswith("Heading"):
                builtin_name = "heading " + sid[-1]
            elif sid == "Title":
                builtin_name = "Title"
            el_ = self._style_el(sid, builtin_name or st.name)
            if builtin_name is None:
                el_.find(qn("w:name")).set(qn("w:val"), st.name)
            if sid != "Normal":
                el_.insert(1, el("w:basedOn", w__val="Normal"))
                el_.insert(2, el("w:next", w__val=sid if st.next_self else "Normal"))
            outline = None
            if sid.startswith("Heading"):
                outline = int(sid[-1]) - 1
            ppr = ppr_xml(st.para, st.char, self.num_ids.get(st.role))
            if st.role in ("toc_chapter", "toc_section"):
                tabs = el("w:tabs")
                sub(tabs, "w:tab", w__val="right", w__leader="dot", w__pos=tw(C.TOC_TAB_POS))
                ppr.insert(2, tabs)
            if outline is not None:
                ppr.append(el("w:outlineLvl", w__val=outline))
            el_.append(ppr)
            el_.append(rpr_xml(st.char))
        ref = self._style_el("FootnoteReference", "footnote reference", "character")
        rpr = el("w:rPr")
        sub(rpr, "w:vertAlign", w__val="superscript")
        ref.append(rpr)
        self._fix_style_order()

    def _fix_style_order(self):
        """Sorts the children of pPr into schema order (Word treats out-of-order documents as corrupt)"""
        order = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "widowControl", "numPr", "pBdr", "shd", "tabs",
                 "suppressAutoHyphens", "autoSpaceDE", "autoSpaceDN", "snapToGrid", "spacing", "ind", "jc", "outlineLvl",
                 "sectPr"]
        for ppr in self.doc.styles.element.iter(qn("w:pPr")):
            sort_children(ppr, order)

    def _define_bullets(self):
        """Creates a Word bullet list definition for each bullet role (single level)"""
        numbering = self.doc.part.numbering_part.element
        next_abs = max([int(a.get(qn("w:abstractNumId"))) for a in numbering.findall(qn("w:abstractNum"))] + [-1]) + 1
        next_num = max([int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))] + [0]) + 1
        for st in self.form.styles:
            head = st.para.head
            if not (isinstance(head, tuple) and head[0] == "BULLET"):
                continue
            abstract = el("w:abstractNum", w__abstractNumId=next_abs)
            sub(abstract, "w:multiLevelType", w__val="singleLevel")
            lvl = sub(abstract, "w:lvl", w__ilvl=0)
            sub(lvl, "w:start", w__val=1)
            sub(lvl, "w:numFmt", w__val="bullet")
            sub(lvl, "w:lvlText", w__val=head[1])
            sub(lvl, "w:lvlJc", w__val="left")
            hang = round(bullet_hanging_pt(head, st.char.size) * 20)
            lppr = sub(lvl, "w:pPr")
            sub(lppr, "w:ind", w__left=tw(st.para.margin[1]) + hang, w__hanging=hang)
            lrpr = sub(lvl, "w:rPr")
            face = st.char.faces[0]
            sub(lrpr, "w:rFonts", w__ascii=face, w__hAnsi=face, w__eastAsia=face, w__cs=face, w__hint="eastAsia")
            sub(lrpr, "w:b", w__val=int(st.char.bold))
            sub(lrpr, "w:sz", w__val=round(st.char.size * 2))
            # abstractNum must come before num
            first_num = numbering.find(qn("w:num"))
            if first_num is not None:
                first_num.addprevious(abstract)
            else:
                numbering.append(abstract)
            num = sub(numbering, "w:num", w__numId=next_num)
            sub(num, "w:abstractNumId", w__val=next_abs)
            self.num_ids[st.role] = next_num
            next_abs += 1
            next_num += 1

    # ── Paragraphs ─────────────────────────────────────────────────────────
    def _body_append(self, element):
        """Appends an element at the end of the body (before the document section settings)"""
        body = self.doc.element.body
        body.insert(len(body) - 1, element)
        return element

    def _new_p(self, role: str | None, ppr_extra=None):
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        if role:
            sub(ppr, "w:pStyle", w__val=self.style_ids.get(role, "Normal"))
        if ppr_extra is not None:
            for child in list(ppr_extra):
                ppr.append(child)
        if self.pending_break and role is not None:
            ppr.append(el("w:pageBreakBefore"))
            self.pending_break = False
        sort_children(ppr, ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "widowControl", "numPr", "pBdr",
                            "shd", "tabs", "suppressAutoHyphens", "snapToGrid", "spacing", "ind", "jc", "outlineLvl"])
        return p

    def _run(self, text: str, rpr=None):
        r = el("w:r")
        if rpr is not None:
            r.append(rpr)
        for token in re.split(r"([\t\n])", text):   # a tab becomes w:tab and a line boundary becomes w:br
            if token == "\t":
                sub(r, "w:tab")
            elif token == "\n":
                sub(r, "w:br")
            elif token:
                t = sub(r, "w:t")
                t.text = token
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        return r

    def _line_style(self, role: str) -> M.LineStyle | None:
        """Font size, character width and letter spacing of a role style and its line lead (left and right paragraph margins and the bullet width). None for a role the form lacks"""
        st = self.form.style(role)
        if st is None:
            return None
        head = st.para.head if isinstance(st.para.head, tuple) and st.para.head[0] == "BULLET" else None
        lead = st.para.margin[1] + st.para.margin[2] + (bullet_hanging_pt(head, st.char.size) * 100 if head else 0)
        return M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0], lead)

    def _one_line_fit(self, text: str, style: M.LineStyle, inner_w: float, fit: dict | None) -> tuple[dict | None, float]:
        """Adjustment of a paragraph with the one-line setting. Computes, from estimated glyph widths, the character width change that fits the text on one line
        of inner width inner_w and adds it to the ratio of the adjustment.
        Returns (adjustment with the character width change added, character width % of the style plus the change).
        Why write a character width: the fit-text settings of Word are not drawn by LibreOffice and stretch short text to the width. A character width in the run properties
        is drawn the same way by Word and LibreOffice and narrows only text that overflows.
        Why the character width: a Word space is as narrow as 0.28 of the font size, so narrowing the letter spacing removes the gaps between words first, and LibreOffice
        does not apply a large negative letter spacing to the line width in full. The character width narrows glyphs and spaces by the same share"""
        style = style.fitted(fit)
        delta = M.squeeze_ratio(text, style, inner_w, C.SPACE_EM_DOCX, C.ONE_LINE_DOCX_SLACK)
        return M.squeezed(fit, delta), style.ratio + delta

    def _one_line_para(self, text: str, role: str, inner_w: float, fit: dict | None) -> dict | None:
        """Counts one paragraph with the one-line setting and returns its adjustment. Prints a WARN when the estimated character width is below the notice threshold"""
        self.one_line_count += 1
        fit, ratio = self._one_line_fit(text, self._line_style(role) or self._line_style("body"), inner_w, fit)
        if ratio < C.ONE_LINE_WARN_RATIO:
            print(msg("warn_one_line_para", text=M.shown_text(text)[:C.ONE_LINE_SAMPLE_CHARS], item=msg("one_line_item_ratio"),
                      value=f"{ratio:.0f}", limit=C.ONE_LINE_WARN_RATIO))
        return fit

    def _fit_ppr(self, st, extra):
        """Adds the line spacing adjustment to the paragraph properties. Without an adjustment, returns the properties as given"""
        if not (self.fit or {}).get("line"):
            return extra
        extra = el("w:pPr") if extra is None else extra
        line = M.fit_value("line", st.para.line, self.fit)
        sub(extra, "w:spacing", w__line=round(st.char.size * line / 100 * 20), w__lineRule="atLeast")
        return extra

    def _fit_rpr(self, rpr, char):
        """Adds the ratio and spacing adjustment to the run properties. Without an adjustment, returns the properties as given"""
        fit = self.fit or {}
        if char is None or not (fit.get("ratio") or fit.get("spacing")):
            return rpr
        rpr = el("w:rPr") if rpr is None else rpr
        sub(rpr, "w:spacing", w__val=round(char.size * M.fit_value("spacing", char.spacings[0], fit) / 100 * 20))
        sub(rpr, "w:w", w__val=round(M.fit_value("ratio", char.ratios[0], fit)))
        sort_children(rpr, ["b", "bCs", "i", "iCs", "spacing", "w", "vertAlign"])
        return rpr

    def _fmt_rpr(self, kind: str, bold: bool = False):
        rpr = el("w:rPr")
        if bold or kind == "bold":   # header cells add bold to every run
            sub(rpr, "w:b")
            sub(rpr, "w:bCs")
        if kind == "italic":
            sub(rpr, "w:i")
            sub(rpr, "w:iCs")
        elif kind in ("sup", "sub"):
            sub(rpr, "w:vertAlign", w__val="superscript" if kind == "sup" else "subscript")
        return rpr

    def para(self, role: str, text: str, footnotes: dict | None = None, no_bullet: bool = False):
        st = self.form.style(role) or self.form.style("body")
        head = st.para.head
        is_bullet = isinstance(head, tuple) and head[0] == "BULLET"
        extra = None
        numbered = role == "square" and self.numbered_square and M.NUMBERED_SQUARE_RE.match(text)
        if no_bullet or numbered:
            # numbered heading: turn off the bullet and keep the left margin. Hang by the number width so the second line aligns with the text after the number
            hang = round(st.char.size * 100 * M.number_prefix_em(text, C.SPACE_EM_DOCX)) if numbered else 0
            extra = el("w:pPr")
            numpr = sub(extra, "w:numPr")
            sub(numpr, "w:ilvl", w__val=0)
            sub(numpr, "w:numId", w__val=0)
            sub(extra, "w:ind", w__left=tw(st.para.margin[1] + hang), w__hanging=tw(hang))
            if numbered:   # justified alignment stretches the spaces of a wrapped first line and shifts the text after the number, so use left alignment
                sub(extra, "w:jc", w__val="left")
        elif not is_bullet and role in MANUAL_SYMBOLS:
            text = MANUAL_SYMBOLS[role] + text
        elem_fit = self.fit
        if (elem_fit or {}).get(C.FIT_ONE_LINE):   # set the adjustment that _fit_rpr reads to the value with the character width that fits one line
            self.fit = self._one_line_para(text, role, self.body_w, elem_fit)
        p = self._new_p(role, self._fit_ppr(st, extra))
        self._append_inline(p, text, footnotes, st.char)
        self.fit = elem_fit
        return self._body_append(p)

    def _append_inline(self, p, text: str, footnotes: dict | None = None, char=None):
        """Splits inline formatting (bold, italic, super/subscript) into runs and appends them. Footnote references are handled only when footnotes is given"""
        for kind, seg in M.inline_segments(text):
            if kind == "footnote":
                if footnotes is not None:
                    self._footnote_ref(p, footnotes.get(seg, ""))
            elif kind in ("bold", "italic", "sup", "sub"):
                p.append(self._run(seg, self._fit_rpr(self._fmt_rpr(kind), char)))
            else:
                p.append(self._run(seg, self._fit_rpr(None, char)))

    # ── Footnotes ──────────────────────────────────────────────────────────
    def _footnotes(self):
        if self.fn_part is None:
            xml = (f'<w:footnotes {nsdecls("w", "r")}>'
                   '<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
                   '<w:r><w:separator/></w:r></w:p></w:footnote>'
                   '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
                   '<w:r><w:continuationSeparator/></w:r></w:p></w:footnote></w:footnotes>')
            self.fn_part = XmlPart(PackURI("/word/footnotes.xml"), FOOTNOTES_CT, parse_xml(xml), self.doc.part.package)
            self.doc.part.relate_to(self.fn_part, RT.FOOTNOTES)
            settings = self.doc.settings.element
            fpr = el("w:footnotePr")
            sub(fpr, "w:footnote", w__id=-1)
            sub(fpr, "w:footnote", w__id=0)
            insert_settings_child(settings, fpr)
        return self.fn_part.element

    def _footnote_ref(self, p, text: str):
        """The body footnote number is superscript; the character after the number (')' as in Hangul footnote shape) gets the same superscript.
        A repeated citation of source footnote merging and a target of the same-page footnote cleanup become a cross-reference to the number of an earlier footnote, or show nothing"""
        index = len(self.notes.keys)
        action, first = self.notes.resolve(text)
        if self.notes.probe:   # a typesetting pass that reads pages. A bookmark at the citation position lets the renderer report the page of that position
            mark_id = C.DOCX_NOTE_PROBE_ID_BASE + index
            p.append(el("w:bookmarkStart", w__id=mark_id, w__name=C.DOCX_NOTE_PROBE_BOOKMARK.format(n=index)))
            p.append(el("w:bookmarkEnd", w__id=mark_id))
        if action is M.NoteAction.REF:
            self._note_crossref(p, *first)
        if action is not M.NoteAction.NEW:
            return
        notes = self._footnotes()
        self.fn_count += 1
        nid = self.fn_count
        r = el("w:r")
        rpr = sub(r, "w:rPr")
        sub(rpr, "w:rStyle", w__val="FootnoteReference")
        sub(r, "w:footnoteReference", w__id=nid)
        p.append(r)
        self.notes.remember((nid, r))
        sup = el("w:rPr")
        sub(sup, "w:vertAlign", w__val="superscript")
        p.append(self._run(self.form.page.note_suffix, sup))
        note = sub(notes, "w:footnote", w__id=nid)
        np_ = sub(note, "w:p")
        ppr = sub(np_, "w:pPr")
        sub(ppr, "w:pStyle", w__val="FootnoteText")
        fr = sub(np_, "w:r")
        frpr = sub(fr, "w:rPr")
        sub(frpr, "w:vertAlign", w__val="baseline")   # numbers in the footnote area use the body size (same as the Hangul footnote shape)
        sub(fr, "w:footnoteRef")
        suffix = self.form.page.note_suffix
        if self.note_space:
            # one space after the number. A hanging indent sized to the digits of the number (width of the number, the character after it and the space) starts the second line at the text after the space
            # Why a space: LibreOffice does not draw the first tab after a footnote number, so a gap made with a tab does not show in the review render
            st = self.form.style("footnote")
            number = str((self.part_frame.notes if self.part_frame else 0) + nid)   # a part build uses the number of the whole document
            hang = tw(st.char.size * 100 * M.note_prefix_em(number, suffix, C.SPACE_EM_DOCX, st.char.ratios[1], st.char.spacings[1]))
            sub(ppr, "w:ind", w__left=tw(st.para.margin[1]) + hang, w__hanging=hang)
            suffix += " "
        np_.append(self._run(suffix))   # by default the text follows the number without a gap (same as HWPX)
        self._append_inline(np_, text)   # footnote text gets the same inline formatting as body text

    def _note_crossref(self, p, nid: int, ref_run):
        """Cross-reference to a footnote number (Word NOTEREF field). Wraps the reference run of the first footnote in a bookmark and points to it.
        The number is a stored value that Word renumbers when it updates the field. Footnotes are numbered continuously through the document, so the number equals the sequence number"""
        name = C.DOCX_NOTE_BOOKMARK.format(n=nid)
        prev = ref_run.getprevious()
        if prev is None or prev.tag != qn("w:bookmarkStart"):
            mark_id = C.DOCX_NOTE_BOOKMARK_ID_BASE + nid
            ref_run.addprevious(el("w:bookmarkStart", w__id=mark_id, w__name=name))
            ref_run.addnext(el("w:bookmarkEnd", w__id=mark_id))

        def ref_rpr():   # the same character style as a footnote reference (superscript)
            rpr = el("w:rPr")
            sub(rpr, "w:rStyle", w__val="FootnoteReference")
            return rpr
        for r in field_runs(f" NOTEREF {name} \\f \\h ", str(nid), ref_rpr):
            p.append(r)
        sup = el("w:rPr")
        sub(sup, "w:vertAlign", w__val="superscript")
        p.append(self._run(self.form.page.note_suffix, sup))
    # ── Heading levels ─────────────────────────────────────────────────────
    def heading(self, level: int, text: str):
        text = M.NUM_PREFIX_RE.sub("", text).strip()
        role = ("chapter", "section", "subsection", "ganada")[level - 1]
        if self.numbering.advance(level):
            self.pending_break = True
        if self.binding and level == 1 and self.pending_break:   # binding page alignment: a chapter that starts a new page starts as an odd-page section
            self._end_section()
        label = M.heading_label(self.p, self.numbering.n, level, text)
        p = self.para(role, label)
        self.toc_mark(role, label, p)
        if level == 1 and self.p.get("caption_prefix"):
            self.caption_n = {"TABLE": 0, "PICTURE": 0}

    # ── Captions ───────────────────────────────────────────────────────────
    def _caption(self, kind: str, text: str, before: int, after: int, obj_w: int):
        """<표 1-3> title. The number is a SEQ field, and the chapter form restarts numbering at each Heading 1 style (\\s 1). The first caption of each chapter also carries \\r 1.
        obj_w is the width of the table or figure table the caption belongs to. Both sides are indented so the caption wraps within this width, like the HWPX caption object"""
        self.caption_n[kind] += 1
        role = "table_title" if kind == "TABLE" else "fig_title"
        st = self.form.style(role)
        extra = el("w:pPr")
        if kind == "TABLE":   # table captions sit above the table and move with it
            sub(extra, "w:keepNext")
        intent, left, right, prev, nxt = st.para.margin
        sub(extra, "w:spacing", w__before=tw(prev + before), w__after=tw(nxt + after),
            w__line=round(st.char.size * st.para.line / 100 * 20), w__lineRule="atLeast")
        side = max((self.body_w - obj_w) // 2, 0)   # tables and figures sit at the center of the body width
        if intent < 0:
            sub(extra, "w:ind", w__left=tw(left + side - intent), w__right=tw(right + side), w__hanging=tw(-intent))
        else:
            sub(extra, "w:ind", w__left=tw(left + side), w__right=tw(right + side), w__firstLine=tw(intent))
        p = self._new_p(role, extra)
        open_b, close_b = C.caption_marks(kind)
        prefix = self.p.get("caption_prefix", "").format(c=max(self.numbering.n["chapter"], 1))
        p.append(self._run(open_b + prefix))
        seq = C.caption_seq(kind)
        reset = ""
        if self.p.get("caption_prefix"):
            # Why \r 1: LibreOffice does not restart on \s 1, so review and bundled PDFs carried numbers across chapters. Fix the first caption of each chapter at 1. Keep \s 1 for Word
            reset = " \\r 1 \\s 1" if self.caption_n[kind] == 1 else " \\s 1"
        instr = f" SEQ {seq} \\* ARABIC{reset} "
        for r in field_runs(instr, str(self.caption_n[kind])):
            p.append(r)
        p.append(self._run(close_b + text))
        self.toc_mark(C.CAPTION_KINDS[kind], f"{open_b}{prefix}{self.caption_n[kind]}{close_b}{text}", p)
        return self._body_append(p)

    # ── Tables ─────────────────────────────────────────────────────────────
    def table(self, e: M.Element):
        plan = M.table_plan(e, self.merge_mode)
        rows, hdr, aligns = plan["rows"], plan["hdr"], plan["aligns"]
        nrow, ncol = len(rows), len(rows[0])
        font = self._cell_font(self.fit)
        widths = e.data.get("split_widths") or M.table_col_widths(rows, e.data.get("colwidth"), self.table_max_w, font, e.text)
        if len(e.data["rows"]) > C.LONG_TABLE_ROWS and self.long_table_mode == "split" and not e.data.get("split_done"):
            for sub_e in M.split_long_table(e, widths):
                self.table(sub_e)
            return
        unit = e.data.get("unit")
        sources = e.data.get("sources", [])
        pos = self.form.style(M.table_pos_role(bool(e.text), self.form.style("fig_pos") is not None))
        long_table = nrow > C.LONG_TABLE_ROWS and not e.data.get("split_done")
        # table divided at page boundaries: rows are released from the keep chain and the header row repeats
        page_split = M.table_page_split(e, C.LONG_TABLE_PAGE_SPLIT["docx"] if long_table else None, self.cell_break)
        if e.text:
            self._caption("TABLE", e.text, before=pos.para.margin[3], after=C.CAPTION_GAP, obj_w=sum(widths))
        elif not self.pending_break:   # table without a caption: the top margin of the figure position style moves into an empty paragraph (not at the top of a page)
            self._spacer(pos.para.margin[3])
        for ri, c0, c1 in plan["skipped"]:
            print(msg("warn_hmerge_overlap", row=ri, c0=c0, c1=c1))
        # grid: (row, column) → cell info. Cells hidden by merging are None
        grid = [[{"text": v, "span": 1, "vmerge": None} for v in row] for row in rows]
        for r0, c0, r1, c1 in plan["regions"]:   # vertical, horizontal and rectangular merges
            span = c1 - c0 + 1
            grid[r0][c0]["span"] = span
            if r1 > r0:
                grid[r0][c0]["vmerge"] = "restart"
            for rr in range(r0, r1 + 1):
                if rr > r0:
                    grid[rr][c0] = {"text": "", "span": span, "vmerge": "continue"}
                for cc in range(c0 + 1, c1 + 1):
                    grid[rr][cc] = None
        tbl = self._tbl(widths)
        if self.pending_break:   # a page break before a table without a caption moves to an empty paragraph
            self._page_break_para()
        cell_style = self.form.style("table_cell")
        header_repeat = bool(page_split)
        attached = M.one_line_attached(self.fit)   # kinds of attached rows that get the one-line setting
        if unit:
            self._transparent_row(tbl, widths, unit, "unit", "right", header=header_repeat, one_line="unit" in attached)
        one_line = M.one_line_cells(self.fit, nrow, ncol)   # cells that get the one-line setting
        tight: list[tuple[float, str]] = []          # cells whose estimated character width is below the notice threshold (character width, text)
        line_counts = M.row_line_counts(rows, widths, font, plan["vspans"], hdr, one_line)
        line_scale = M.fit_line_scale(cell_style.para.line, self.fit)
        for ri, row in enumerate(rows):
            is_head = ri < hdr
            # in a split table the header rows still stay on the page of the first body row and the last body row on the page of the source rows. _transparent_row ties the unit row and the source rows to the next row
            keep = not page_split or is_head or (bool(sources) and ri == nrow - 1)
            row_h = M.row_height(line_counts[ri], line_scale)
            tr = sub(tbl, "w:tr")
            trpr = sub(tr, "w:trPr")
            if page_split != C.PAGE_SPLIT_LINE:   # only the plain split breaks between lines inside a row
                sub(trpr, "w:cantSplit")
            sub(trpr, "w:trHeight", w__val=tw(row_h), w__hRule="atLeast")
            if is_head and header_repeat:
                sub(trpr, "w:tblHeader")
            c = 0
            while c < ncol:
                cell = grid[ri][c]
                if cell is None:
                    c += 1
                    continue
                span = cell["span"]
                tc = sub(tr, "w:tc")
                tcpr = sub(tc, "w:tcPr")
                sub(tcpr, "w:tcW", w__w=tw(sum(widths[c:c + span])), w__type="dxa")
                if span > 1:
                    sub(tcpr, "w:gridSpan", w__val=span)
                if cell["vmerge"]:
                    sub(tcpr, "w:vMerge", w__val=cell["vmerge"])
                self._cell_borders(tcpr, cell_sides(c, c + span - 1, ncol))
                if is_head:
                    sub(tcpr, "w:shd", w__val="clear", w__color="auto", w__fill=C.HEADER_FILL.lstrip("#"))
                sub(tcpr, "w:vAlign", w__val="center")
                text = "" if cell["vmerge"] == "continue" or cell["text"].strip() in ("^", "<") else cell["text"]
                squeeze_w = sum(widths[c:c + span]) - 2 * C.CELL_MARGIN_LR if (ri, c) in one_line and text.strip() else None
                lowest = self._cell_paragraphs(tc, text, M.cell_align(aligns[c], text), is_head, cell_style, keep=keep, one_line_w=squeeze_w)
                if squeeze_w is not None:
                    self.one_line_count += 1
                    if lowest[0] < C.ONE_LINE_WARN_RATIO:
                        tight.append(lowest)
                c += span
        if tight:
            ratio, sample = min(tight)
            print(msg("warn_one_line_table", title=e.text or rows[0][0], n=len(tight), limit=C.ONE_LINE_WARN_RATIO,
                      item=msg("one_line_item_ratio"), value=f"{ratio:.0f}", text=M.shown_text(sample)[:C.ONE_LINE_SAMPLE_CHARS]))
        for k, src in enumerate(sources):
            self._transparent_row(tbl, widths, src, "source", "left", one_line=M.attached_row_kind(src) in attached)
        self._body_append(tbl)
        self._spacer(pos.para.margin[4])

    def _tbl(self, widths: list[int]):
        tbl = el("w:tbl")
        tblpr = sub(tbl, "w:tblPr")
        sub(tblpr, "w:tblW", w__w=tw(sum(widths)), w__type="dxa")
        sub(tblpr, "w:jc", w__val="center")
        sub(tblpr, "w:tblLayout", w__type="fixed")
        mar = sub(tblpr, "w:tblCellMar")
        sub(mar, "w:top", w__w=tw(C.CELL_MARGIN_TB), w__type="dxa")
        sub(mar, "w:left", w__w=tw(C.CELL_MARGIN_LR), w__type="dxa")
        sub(mar, "w:bottom", w__w=tw(C.CELL_MARGIN_TB), w__type="dxa")
        sub(mar, "w:right", w__w=tw(C.CELL_MARGIN_LR), w__type="dxa")
        sub(tblpr, "w:tblLook", w__val="0000", w__firstRow=0, w__lastRow=0, w__firstColumn=0, w__lastColumn=0,
            w__noHBand=1, w__noVBand=1)
        grid = sub(tbl, "w:tblGrid")
        for w in widths:
            sub(grid, "w:gridCol", w__w=tw(w))
        return tbl

    @staticmethod
    def _cell_borders(tcpr, sides: list[str], width_mm: float = C.BORDER_WIDTH_MM):
        b = sub(tcpr, "w:tcBorders")
        size = round(width_mm / 25.4 * 72 * 8)   # in 1/8 pt units
        for side in ("top", "left", "bottom", "right"):
            if side in sides:
                sub(b, f"w:{side}", w__val="single", w__sz=size, w__space=0, w__color=C.BORDER_COLOR.lstrip("#"))
            else:
                sub(b, f"w:{side}", w__val="nil")

    def _cell_font(self, fit: dict | None = None) -> M.CellFont:
        """Line styles of table cells (for column widths and row line counts)"""
        def line_style(role: str) -> M.LineStyle | None:   # None when the form has no cell bullet style
            st = self.form.style(role)
            if st is None:
                return None
            head = st.para.head if isinstance(st.para.head, tuple) and st.para.head[0] == "BULLET" else None
            lead = st.para.margin[1] + st.para.margin[2] + (bullet_hanging_pt(head, st.char.size) * 100 if head else 0)
            return M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0], lead).fitted(fit)
        plain = tuple(s for s in (line_style("table_cell"), line_style("table_cell_left")) if s)
        return M.CellFont(C.SPACE_EM_DOCX, plain, line_style("table_cell_bullet"), line_style("table_cell_dash"))

    def _cell_paragraphs(self, tc, text: str, align: str, is_head: bool, cell_style, keep: bool, one_line_w: float | None = None):
        """Writes one paragraph for each line (line break) of a cell. one_line_w is the inner width (HWPUNIT) of a cell with the one-line setting.
        Returns (character width %, text) of the line with the lowest estimated character width in a cell with the one-line setting, None otherwise"""
        lines = text.split("\n")
        cell_fit, lowest = self.fit, None
        for ln in lines:
            role = "table_cell"
            body = ln
            if not is_head:
                st = ln.lstrip()
                if st.startswith(M.CELL_BULLET_MARKS) and self.form.style("table_cell_bullet"):
                    role, body = "table_cell_bullet", M.CELL_MARK_RE.sub("", ln)
                elif st.startswith("- ") and self.form.style("table_cell_dash"):
                    role, body = "table_cell_dash", M.CELL_MARK_RE.sub("", ln)
                elif align == "LEFT":
                    role = "table_cell_left" if self.form.style("table_cell_left") else "table_cell"
            if one_line_w is not None:   # set the adjustment that _fit_rpr reads to the value with the character width that fits this line on one line
                self.fit, ratio = self._one_line_fit(body, self._line_style(role), one_line_w, cell_fit)
                lowest = min(lowest or (ratio, body), (ratio, body))
            extra = self._fit_ppr(self.form.style(role), el("w:pPr"))
            if keep:
                sub(extra, "w:keepNext")
            if role in ("table_cell", "table_cell_left"):
                st_ = self.form.style(role)
                if align == "LEFT" and not is_head and st_.para.align not in ("LEFT", "JUSTIFY"):
                    sub(extra, "w:jc", w__val="left")
                elif align == "RIGHT" and not is_head:
                    sub(extra, "w:jc", w__val="right")
                elif is_head:
                    sub(extra, "w:jc", w__val=ALIGN[cell_style.para.align])
            p = el("w:p")
            ppr = sub(p, "w:pPr")
            sub(ppr, "w:pStyle", w__val=self.style_ids[role])
            for child in list(extra):
                ppr.append(child)
            sort_children(ppr, ["pStyle", "keepNext", "numPr", "spacing", "ind", "jc"])
            for kind, seg in M.inline_segments(body):
                if kind == "footnote":   # footnote references in cells are not supported, so the markup stays as written
                    kind, seg = "plain", f"[^{seg}]"
                rpr = self._fit_rpr(self._fmt_rpr(kind, bold=is_head), self.form.style(role).char)
                p.append(self._run(seg, rpr if len(rpr) else None))
            tc.append(p)
        self.fit = cell_fit
        return lowest

    def _transparent_row(self, tbl, widths, text: str, role: str, align: str, header: bool = False, one_line: bool = False):
        """Transparent merged row inside a table (unit, source). Moves with the table. The glyph ratio and letter spacing of an adjustment line apply as in the body cells, so line tidying uses the same means on transparent rows.
        one_line says whether the one-line setting applies. The ratio that fits the longest line (line break) of the row on one line is written for the whole row"""
        tr = sub(tbl, "w:tr")
        trpr = sub(tr, "w:trPr")
        sub(trpr, "w:cantSplit")
        st = self.form.style(role)
        row_h = M.source_row_height(text.count("\n") + 1, st.char.size * st.para.line)   # font size (pt) times line spacing (%) is the line height in HWPUNIT
        sub(trpr, "w:trHeight", w__val=tw(row_h), w__hRule="atLeast")
        if header:
            sub(trpr, "w:tblHeader")
        tc = sub(tr, "w:tc")
        tcpr = sub(tc, "w:tcPr")
        sub(tcpr, "w:tcW", w__w=tw(sum(widths)), w__type="dxa")
        if len(widths) > 1:
            sub(tcpr, "w:gridSpan", w__val=len(widths))
        self._cell_borders(tcpr, [])
        sub(tcpr, "w:vAlign", w__val="center")
        p = sub(tc, "w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:pStyle", w__val=self.style_ids[role])
        sub(ppr, "w:keepNext")
        label, body = M.row_label(text) if role == "source" else ("", text)
        row_fit = self.fit
        if one_line:   # set the adjustment that _fit_rpr reads to the value with the ratio that fits the longest line on one line added
            style = M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0])
            hang = style.fitted(row_fit).label_hang_hu(label, C.SPACE_EM_DOCX) if label else 0
            inner_w = sum(widths) - 2 * C.CELL_MARGIN_LR - st.para.margin[1] - hang
            line = min(body.split("\n"), key=lambda ln: M.squeeze_ratio(ln, style.fitted(row_fit), inner_w, C.SPACE_EM_DOCX, C.ONE_LINE_DOCX_SLACK))
            self.fit, ratio = self._one_line_fit(line, style, inner_w, row_fit)
            self.one_line_count += 1
            if ratio < C.ONE_LINE_WARN_RATIO:
                print(msg("warn_one_line_para", text=M.shown_text(line)[:C.ONE_LINE_SAMPLE_CHARS], item=msg("one_line_item_ratio"),
                          value=f"{ratio:.0f}", limit=C.ONE_LINE_WARN_RATIO))
        if label:   # row that starts with a source label or a note mark: a tab and a hanging indent align the second and later lines (forced breaks and wrapped lines) with the start of the first-line text
            style = M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0]).fitted(self.fit)
            hang = tw(style.label_hang_hu(label, C.SPACE_EM_DOCX))
            sub(ppr, "w:ind", w__left=tw(st.para.margin[1]) + hang, w__hanging=hang)
            text = f"{label}\t{body}"
        sub(ppr, "w:jc", w__val=align)
        p.append(self._run(text, self._fit_rpr(None, st.char)))
        self.fit = row_fit

    def _end_section(self):
        """Place a section break on the last body paragraph so that the next element starts a new section (binding page alignment). Replaces the pending page break.
        _finish fills the section settings. When the last element is a table or a paragraph that already holds a section break, the break goes on an empty paragraph of minimum height"""
        body = self.doc.element.body
        last = body[-2] if len(body) > 1 else None
        if last is None or last.tag != qn("w:p") or last.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is not None:
            last = el("w:p")
            ppr = sub(last, "w:pPr")
            sub(ppr, "w:snapToGrid", w__val=0)
            sub(ppr, "w:spacing", w__before=0, w__after=0, w__line=C.DOCX_SPACER_PT * 20, w__lineRule="exact")
            self._body_append(last)
        ppr = last.find(qn("w:pPr"))
        if ppr is None:
            ppr = el("w:pPr")
            last.insert(0, ppr)
        self.section_ends.append(sub(ppr, "w:sectPr"))
        self.pending_break = False

    def _binding_sections(self, last):
        """Binding page alignment: fill the section settings at chapter ends with the body section settings (last) and make each section start on an odd page.
        Only the first body section restarts page numbering. The header and footer are made on the first body section and later sections inherit them"""
        if not self.binding:
            return
        for sect in self.section_ends:
            for child in last:
                sect.append(copy.deepcopy(child))
        for i, sect in enumerate([*self.section_ends, last]):
            if i:
                for num in sect.findall(qn("w:pgNumType")):
                    sect.remove(num)
            if i or self.cover or self.toc:   # the first body section starts on an odd page when a front section (cover and TOC) exists
                set_section_start(sect, toc_refs.DOCX_ODD_SECTION)
                self.binding_sections += 1

    def _page_break_para(self):
        """Page break before a table or figure. The break goes on a minimum-height empty paragraph so it does not take the first line of the new page."""
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:pageBreakBefore")
        sub(ppr, "w:snapToGrid", w__val=0)
        sub(ppr, "w:spacing", w__before=0, w__after=0, w__line=C.DOCX_SPACER_PT * 20, w__lineRule="exact")
        rpr = sub(ppr, "w:rPr")
        sub(rpr, "w:sz", w__val=C.DOCX_SPACER_PT * 2)
        self._body_append(p)
        self.pending_break = False

    def _spacer(self, after_hwpunit: int, keep_next: bool = False):
        """Spacing below a table. In Hangul the bottom margin of the paragraph holding the table provides this spacing; here it becomes an empty paragraph.
        keep_next keeps the empty paragraph on the same page as the table after it (so the keep-with-next setting of a heading carries through the empty paragraph to the table)"""
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        if keep_next:
            sub(ppr, "w:keepNext")
        sub(ppr, "w:snapToGrid", w__val=0)
        sub(ppr, "w:spacing", w__before=0, w__after=tw(after_hwpunit), w__line=C.DOCX_SPACER_PT * 20, w__lineRule="exact")
        rpr = sub(ppr, "w:rPr")
        sub(rpr, "w:sz", w__val=C.DOCX_SPACER_PT * 2)
        self._body_append(p)

    # ── Summary box ────────────────────────────────────────────────────────
    def summary(self, e: M.Element):
        """Writes consecutive summary lines into a one-row, one-cell table as wide as the table width cap. One cell paragraph per summary line, and adjustments apply line by line.
        The spacing before and after moves the margins of the figure position style into empty paragraphs, as for a table without a caption"""
        if e.data.get("title"):
            for _ in range(C.SUMMARY_TITLED_GAP_LINES if e.data.get("gap_before") else 0):   # empty paragraphs before a box with a title (a box that follows a body element)
                self._body_append(self._new_p("body"))
            self.para("summary_title", e.data["title"])
        st = self.form.style("summary")
        pos = self.form.style(M.table_pos_role(False, self.form.style("fig_pos") is not None))
        if self.pending_break:
            self._page_break_para()
        else:
            self._spacer(pos.para.margin[3], keep_next=True)
        tbl = self._tbl([self.table_max_w])
        tr = sub(tbl, "w:tr")
        trpr = sub(tr, "w:trPr")
        sub(trpr, "w:cantSplit")
        tc = sub(tr, "w:tc")
        tcpr = sub(tc, "w:tcPr")
        sub(tcpr, "w:tcW", w__w=tw(self.table_max_w), w__type="dxa")
        self._cell_borders(tcpr, list(C.SUMMARY_BORDER_SIDES), C.SUMMARY_BORDER_WIDTH_MM)
        sub(tcpr, "w:shd", w__val="clear", w__color="auto", w__fill=C.SUMMARY_FILL.lstrip("#"))
        mar = sub(tcpr, "w:tcMar")
        for side in ("top", "left", "bottom", "right"):
            sub(mar, f"w:{side}", w__w=tw(C.SUMMARY_CELL_MARGIN[side]), w__type="dxa")
        sub(tcpr, "w:vAlign", w__val="center")
        head = st.para.head if isinstance(st.para.head, tuple) and st.para.head[0] == "BULLET" else None
        lead = st.para.margin[1] + st.para.margin[2] + (bullet_hanging_pt(head, st.char.size) * 100 if head else 0)
        style = M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0], lead)
        inner_w = self.table_max_w - C.SUMMARY_CELL_MARGIN["left"] - C.SUMMARY_CELL_MARGIN["right"]
        box_fit, heights = self.fit, []
        for line, fit in zip(e.data["lines"], e.data["fits"]):
            text = M.summary_line(line)[0]
            one_line = bool((fit or {}).get(C.FIT_ONE_LINE))
            if one_line:   # adjustment with the character width that fits one line
                fit = self._one_line_para(text, "summary", inner_w, fit)
            self.fit = fit   # set the adjustment that _fit_ppr and _fit_rpr read to the value of this summary line
            p = el("w:p")
            ppr = sub(p, "w:pPr")
            sub(ppr, "w:pStyle", w__val=self.style_ids["summary"])
            for child in list(self._fit_ppr(st, el("w:pPr"))):
                ppr.append(child)
            for kind, seg in M.inline_segments(text):
                rpr = self._fit_rpr(self._fmt_rpr(kind), st.char)
                p.append(self._run(seg, rpr if len(rpr) else None))
            tc.append(p)
            # the font size (pt) times the line spacing (%) is the line height in HWPUNIT
            heights.append((1 if one_line else M.wrapped_lines(text, style.fitted(fit), inner_w, C.SPACE_EM_DOCX))
                           * st.char.size * M.fit_value("line", st.para.line, fit))
        self.fit = box_fit
        height = M.summary_box_height(heights, st.para.margin[3] + st.para.margin[4])   # minimum height. Word grows the row when the content overflows
        sub(trpr, "w:trHeight", w__val=tw(height), w__hRule="atLeast")
        self._body_append(tbl)
        self._spacer(pos.para.margin[4])
        for _ in range(C.SUMMARY_TITLED_GAP_LINES if e.data.get("gap_after") else 0):   # empty paragraphs after a box with a title (a box that an element follows)
            self._body_append(self._new_p("body"))

    # ── Figures ────────────────────────────────────────────────────────────
    def image(self, e: M.Element):
        loaded = M.load_image(e)
        if loaded is None:
            return
        data, fmt, (w_mm, h_mm) = loaded
        w_hu, h_hu, table_w = M.fit_figure(round(w_mm * 7200 / 25.4), round(h_mm * 7200 / 25.4), self.body_w)
        pos = self.form.style("fig_pos")
        sources = e.data.get("sources", [])
        # figure paragraph: insert the picture with python-docx, then move it into a table cell (the relationship stays in the document part)
        holder = self.doc.add_paragraph()
        shape = holder.add_run().add_picture(io.BytesIO(data), width=Emu(w_hu * EMU_PER_HWPUNIT),
                                             height=Emu(h_hu * EMU_PER_HWPUNIT))
        zero_picture_distance(shape)
        pic_p = holder._p
        pic_p.getparent().remove(pic_p)
        ppr = pic_p.get_or_add_pPr()
        sub(ppr, "w:pStyle", w__val=self.style_ids["fig_pos"])
        sub(ppr, "w:keepNext")
        sub(ppr, "w:spacing", w__before=tw(pos.para.margin[3]), w__after=0, w__line=240, w__lineRule="auto")
        sub(ppr, "w:jc", w__val="center")
        sort_children(ppr, ["pStyle", "keepNext", "spacing", "jc"])
        if self.pending_break:
            self._page_break_para()
        if not C.FIGURE_IN_TABLE:
            self._body_append(pic_p)
            for src in sources:
                self.para("source", src)
        else:
            # round the table width up to a twip. If rounding makes the inner cell width narrower than the figure, the fixed-width table cuts the right side of the figure
            cell_w = math.ceil(table_w / HWPUNIT_PER_TWIP) * HWPUNIT_PER_TWIP
            tbl = self._tbl([cell_w])
            tr = sub(tbl, "w:tr")
            trpr = sub(tr, "w:trPr")
            sub(trpr, "w:cantSplit")
            tc = sub(tr, "w:tc")
            tcpr = sub(tc, "w:tcPr")
            sub(tcpr, "w:tcW", w__w=tw(cell_w), w__type="dxa")
            self._cell_borders(tcpr, [])
            mar = sub(tcpr, "w:tcMar")   # write the left and right margins used for the table width and the top and bottom figure cell margins into the cell (same values as the HWPX figure cell)
            sub(mar, "w:top", w__w=tw(C.FIGURE_CELL_MARGIN_TB), w__type="dxa")
            sub(mar, "w:left", w__w=tw(C.CELL_MARGIN_LR), w__type="dxa")
            sub(mar, "w:bottom", w__w=tw(C.FIGURE_CELL_MARGIN_TB), w__type="dxa")
            sub(mar, "w:right", w__w=tw(C.CELL_MARGIN_LR), w__type="dxa")
            tc.append(pic_p)
            attached = M.one_line_attached(self.fit)   # kinds of attached rows that get the one-line setting
            for src in sources:
                self._transparent_row(tbl, [cell_w], src, "source", "left", one_line=M.attached_row_kind(src) in attached)
            self._body_append(tbl)
        if e.text:
            fig_w = table_w if C.FIGURE_IN_TABLE else w_hu   # same as the HWPX caption object width
            self._caption("PICTURE", e.text, before=C.CAPTION_GAP, after=pos.para.margin[4], obj_w=fig_w)
        else:
            self._spacer(pos.para.margin[4])

    # ── Front section, header, page numbers ─────────────────────────────────
    def _first_line(self):
        """Empty paragraph with the same height as the Hangul section-settings paragraph (the first empty paragraph of the document). Height = stored line height + line spacing"""
        _, height, _, _, gap, _, _ = self.form.first_line
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:snapToGrid", w__val=0)
        sub(ppr, "w:spacing", w__before=0, w__after=0, w__line=tw(height + gap), w__lineRule="exact")
        return p

    def _page_setup(self, sect, body: bool):
        pg = self.form.page
        for tag in ("w:pgSz", "w:pgMar", "w:pgNumType", "w:titlePg"):
            for old in sect.findall(qn(tag)):
                sect.remove(old)
        pgsz = el("w:pgSz", w__w=tw(pg.width), w__h=tw(pg.height))
        # Hangul puts a header area inside the top margin, so the Word text start = top margin + header
        pgmar = el("w:pgMar", w__top=tw(pg.top + pg.header), w__right=tw(pg.right), w__bottom=tw(pg.bottom + pg.footer),
                   w__left=tw(pg.left), w__header=tw(pg.top), w__footer=tw(pg.bottom), w__gutter=0)
        anchor = sect.find(qn("w:cols"))
        for node in (pgsz, pgmar):
            if anchor is not None:
                anchor.addprevious(node)
            else:
                sect.append(node)
        if body and (self.cover or self.toc):
            pgnum = el("w:pgNumType", w__start=1)
            pgmar.addnext(pgnum)
        sort_children(sect, SECT_CHILD_ORDER)

    def _header_footer(self):
        section = self.doc.sections[0]
        if self.header_spec:
            text, align = parse_header_spec(self.header_spec)
            hdr = section.header
            hdr.is_linked_to_previous = False
            p = hdr.paragraphs[0]._p
            for child in list(p):
                p.remove(child)
            body = self.form.style("body")
            ppr = ppr_xml(body.para, self.form.default_char, align=align)
            p.append(ppr)
            p.append(self._run(text, rpr_xml(self.form.default_char)))
        if self.page_number:
            ftr = section.footer
            ftr.is_linked_to_previous = False
            p = ftr.paragraphs[0]._p
            for child in list(p):
                p.remove(child)
            body = self.form.style("body")
            p.append(ppr_xml(body.para, self.form.default_char, align="CENTER"))
            num_style = self.form.style("page_number")
            rpr = lambda: rpr_xml(num_style.char if num_style else self.form.default_char)
            p.append(self._run("- ", rpr()))
            for r in field_runs(" PAGE ", "1", rpr):
                p.append(r)
            p.append(self._run(" -", rpr()))

    def _front_matter(self):
        """Places the cover and TOC in the front section. Page numbers and the header apply only to the body section."""
        body_el = self.doc.element.body
        front: list = [self._first_line()]
        body = self.form.style("body")
        chapter = self.form.style("chapter")

        def line(text="", char=None, para=None, page_break=False):
            p = el("w:p")
            ppr = ppr_xml(para or body.para, char or body.char, align="CENTER")
            if page_break:
                ppr.insert(0, el("w:pageBreakBefore"))
            p.append(ppr)
            if text:
                p.append(self._run(text, rpr_xml(char)))
            front.append(p)
        if self.cover:
            cover_char = lambda size, bold: Char(chapter.char.face, size, bold=bold)
            for _ in range(C.COVER_TOP_LINES):
                line()
            line(self.cover.get("title", ""), cover_char(C.COVER_TITLE_PT, True))
            if self.cover.get("subtitle"):
                line()
                line(self.cover["subtitle"], cover_char(C.COVER_SUB_PT, False))
            line()
            line()
            if self.cover.get("date"):
                line(self.cover["date"], cover_char(C.COVER_DATE_PT, False))
            for _ in range(C.COVER_GAP_LINES):
                line()
            if self.cover.get("org"):
                line(self.cover["org"], cover_char(C.COVER_ORG_PT, True))
        # binding page alignment: the cover becomes a section of its own and the TOC starts as an odd-page section
        split = bool(self.binding and self.cover and self.toc)
        if split:
            self._front_section_end(front[-1], "nextPage")
        if self.toc:
            for it in M.toc_layout(self.toc_items, self.toc_pages):
                if it["kind"] == "title":
                    line(it["text"], chapter.char, chapter.para, page_break=(bool(self.cover) and not split) or not it["first"])
                else:
                    front.append(self._toc_paragraph(it))
        self._front_section_end(front[-1], toc_refs.DOCX_ODD_SECTION if split else "nextPage")
        self.binding_sections += split
        for i, p in enumerate(front):
            body_el.insert(i, p)

    def _front_section_end(self, last, start: str):
        """End of a front section: a section break with page settings only (no header, footer, or page number). start is how this section starts"""
        ppr = last.find(qn("w:pPr"))
        if ppr is None:
            ppr = el("w:pPr")
            last.insert(0, ppr)
        sect = el("w:sectPr")
        sub(sect, "w:type", w__val=start)
        sub(sect, "w:cols", w__space=720)
        sub(sect, "w:docGrid", w__linePitch=360)
        self._page_setup(sect, body=False)
        ppr.append(sect)

    def add_bookmark(self, p, text: str) -> str:
        """Wraps the whole paragraph in a bookmark and returns its name. The PAGEREF fields of TOC entries find the page through this bookmark.
        Call it after all text of the paragraph is written"""
        bid = sum(1 for _, _, name in self.toc_items if name) + 1
        name = M.docx_bookmark_name(bid, text)
        start = el("w:bookmarkStart", w__id=bid, w__name=name)
        ppr = p.find(qn("w:pPr"))
        if ppr is None:
            p.insert(0, start)
        else:
            ppr.addnext(start)
        p.append(el("w:bookmarkEnd", w__id=bid))
        return name

    def _toc_paragraph(self, it: dict):
        """TOC entry paragraph: an ordinary paragraph with the entry text, a tab and a PAGEREF page reference, in this order. A renderer page number is written as plain text in place of the page reference.
        Why no TOC field: when Word updates a TOC field it deletes the typeset entries and rebuilds them from the heading styles.
        The PAGEREF result text is a placeholder that Word calculates with Ctrl+A then F9.
        Why no update-on-open setting (updateFields, the dirty flag of a field): Word updates the fields before it lays out the pages, so every page number becomes 1"""
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:pStyle", w__val="TOC1" if it["item"] == "chapter" else "TOC2")
        if it["item"] not in ("chapter", "section"):   # chapters and sections keep the margin of the style
            sub(ppr, "w:ind", w__left=tw(it["indent"]))
        p.append(self._run(it["text"]))
        if it["page"] is not None:
            sub(sub(p, "w:r"), "w:tab")
            p.append(self._run(str(it["page"])))
        elif it["name"]:
            sub(sub(p, "w:r"), "w:tab")
            p.extend(field_runs(f" PAGEREF {it['name']} \\h ", toc_refs.PLACEHOLDER))
        return p

    def _guide_paragraph(self, text: str):
        """A body-style paragraph on a guide page of a part build"""
        body = self.form.style("body")
        p = el("w:p")
        p.append(ppr_xml(body.para, body.char))
        p.append(self._run(text, rpr_xml(body.char)))
        return self._body_append(p)

    def _finish(self, out: str):
        sect = self.doc.element.body.find(qn("w:sectPr"))
        self._page_setup(sect, body=True)
        self._binding_sections(sect)   # settle the sections before the header and footer are made. python-docx makes the header and footer on the first section
        self._header_footer()
        if self.part_frame and self.part_frame.notes:   # part build: footnote numbers start at the number of the full document
            references = (qn("w:headerReference"), qn("w:footerReference"))
            start = el("w:footnotePr")
            sub(start, "w:numStart", w__val=self.part_frame.notes + 1)
            sect.insert(sum(child.tag in references for child in sect), start)
        if self.cover or self.toc:
            self._front_matter()
        cp = self.doc.core_properties
        cp.author = cp.last_modified_by = cp.comments = ""
        cp.title = (self.cover or {}).get("title", "")
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0, tzinfo=None)
        cp.created = cp.modified = now
        cp.revision = 1
        drop_thumbnail(self.doc)
        self.doc.save(out)

    def build(self, elems: list[M.Element], footnotes: dict, out: str):
        # forms without TOC styles skip the TOC. Decide before writing the body so that no unused bookmarks are attached
        if self.toc and not (self.form.style("toc_chapter") and self.form.style("toc_section")):
            print(msg("warn_no_toc_style"))
            self.toc = False
        self.doc.element.body.insert(0, self._first_line())
        frame = self.part_frame
        if frame and frame.lead:   # guide page before the part. The first element of the part comes right after a page break, as in the full document (M.PartFrame)
            self.numbering.n.update(frame.counters)
            self._guide_paragraph(frame.lead)
            self.pending_break = True
        for e in M.attach_block_notes(elems, self.source_layout):
            self.notes.enter(e.kind, e.level)
            self.fit = e.data.get("fit")
            if e.kind == "heading":
                self.heading(e.level, e.text)
                self.last_para = None   # cut the link so a source line after a heading does not become a footnote of the previous section's paragraph
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                self.last_para = self.para(e.kind, e.text, footnotes)
            elif e.kind == "summary":
                self.summary(e)
                self.last_para = None   # cut the link so a source line after the box does not become a footnote of the paragraph before the box
            elif e.kind == "unit":
                self.para("unit", e.text)
            elif e.kind == "source":   # a source line not attached to a table or figure becomes a footnote of the previous paragraph
                if self.last_para is not None:
                    self._footnote_ref(self.last_para, M.source_label(e.text)[1])   # the footnote holds the source text without the source label (such as `출처:`), so it matches a `[^n]` footnote of the same source for merging
                else:
                    self.para("note", e.text, footnotes)
            elif e.kind == "table":
                self.table(e)
            elif e.kind == "image":
                self.image(e)
            elif e.kind == "pagebreak":
                self.pending_break = True
        if frame and frame.trail:   # guide page after the part. A page break follows the last element of the part, as in the full document
            self._guide_paragraph(frame.trail).find(qn("w:pPr")).insert(0, el("w:pageBreakBefore"))
        self._finish(out)


# ── Helpers ─────────────────────────────────────────────────────────────────
def zero_picture_distance(shape):
    """Write zero outer distances for a picture. python-docx does not write these attributes, and without them LibreOffice adds
    0.125 inch on the left and right to the picture width, so the picture exceeds the inner cell width and its right side is cut
    (Word does not use these values for a picture placed as a character)"""
    for side in ("distT", "distB", "distL", "distR"):
        shape._inline.set(side, "0")
def field_runs(instr: str, result: str, rpr_factory=None) -> list:
    """Runs of a complex field (begin, instruction, separate, result, end)"""
    def run():
        r = el("w:r")
        if rpr_factory:
            r.append(rpr_factory())
        return r
    begin = run()
    sub(begin, "w:fldChar", w__fldCharType="begin")
    ins = run()
    t = sub(ins, "w:instrText")
    t.text = instr
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    sep = run()
    sub(sep, "w:fldChar", w__fldCharType="separate")
    res = run()
    rt = sub(res, "w:t")
    rt.text = result
    end = run()
    sub(end, "w:fldChar", w__fldCharType="end")
    return [begin, ins, sep, res, end]


def set_section_start(sect, start: str):
    """Set how a section starts (w:type)"""
    for old in sect.findall(qn("w:type")):
        sect.remove(old)
    sub(sect, "w:type", w__val=start)
    sort_children(sect, SECT_CHILD_ORDER)


def sort_children(parent, order: list[str]):
    rank = {name: i for i, name in enumerate(order)}
    kids = list(parent)
    kids.sort(key=lambda k: rank.get(k.tag.split("}")[1], len(order)))
    for k in kids:
        parent.remove(k)
        parent.append(k)


SETTINGS_ORDER = ["writeProtection", "view", "zoom", "removePersonalInformation", "removeDateAndTime", "doNotDisplayPageBoundaries",
                  "displayBackgroundShape", "printPostScriptOverText", "printFractionalCharacterWidth", "printFormsData",
                  "embedTrueTypeFonts", "embedSystemFonts", "saveSubsetFonts", "saveFormsData", "mirrorMargins",
                  "alignBordersAndEdges", "bordersDoNotSurroundHeader", "bordersDoNotSurroundFooter", "gutterAtTop",
                  "hideSpellingErrors", "hideGrammaticalErrors", "activeWritingStyle", "proofState", "formsDesign",
                  "attachedTemplate", "linkStyles", "stylePaneFormatFilter", "stylePaneSortMethod", "documentType",
                  "mailMerge", "revisionView", "trackRevisions", "doNotTrackMoves", "doNotTrackFormatting",
                  "documentProtection", "autoFormatOverride", "styleLockTheme", "styleLockQFSet", "defaultTabStop",
                  "autoHyphenation", "consecutiveHyphenLimit", "hyphenationZone", "doNotHyphenateCaps", "showEnvelope",
                  "summaryLength", "clickAndTypeStyle", "defaultTableStyle", "evenAndOddHeaders", "bookFoldRevPrinting",
                  "bookFoldPrinting", "bookFoldPrintingSheets", "drawingGridHorizontalSpacing", "drawingGridVerticalSpacing",
                  "displayHorizontalDrawingGridEvery", "displayVerticalDrawingGridEvery", "doNotUseMarginsForDrawingGridOrigin",
                  "drawingGridHorizontalOrigin", "drawingGridVerticalOrigin", "doNotShadeFormData", "noPunctuationKerning",
                  "characterSpacingControl", "printTwoOnOne", "strictFirstAndLastChars", "noLineBreaksAfter",
                  "noLineBreaksBefore", "savePreviewPicture", "doNotValidateAgainstSchema", "saveInvalidXml",
                  "ignoreMixedContent", "alwaysShowPlaceholderText", "doNotDemarcateInvalidXml", "saveXmlDataOnly",
                  "useXSLTWhenSaving", "saveThroughXslt", "showXMLTags", "alwaysMergeEmptyNamespace", "updateFields",
                  "hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr",
                  "attachedSchema", "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats",
                  "doNotAutoCompressPictures", "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType",
                  "schemaLibrary", "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator"]


def insert_settings_child(settings, child):
    """Children of w:settings must follow schema order for Word to open the document"""
    for old in settings.findall(child.tag):
        settings.remove(old)
    settings.append(child)
    sort_children(settings, SETTINGS_ORDER)


def drop_thumbnail(doc):
    """Removes the preview image attached to the default template, since it is unrelated to the document content"""
    rels = doc.part.package.rels
    for rid, rel in list(rels.items()):
        if rel.reltype.endswith("/thumbnail"):
            rels.pop(rid)
            getattr(rels, "_target_parts_by_rId", {}).pop(rid, None)


def build_docx(a, elems, footnotes, out: str, notes: M.NoteRegistry) -> DocxBuilder:
    """DOCX path of the build command. Returns the DocxBuilder after typesetting (with the footnote citation records)"""
    b = DocxBuilder(a.profile, a.page_break, a.keep_next == "on", a.widow_orphan)
    b.numbered_square = a.numbered_square
    b.source_layout = a.source_layout
    b.toc, b.toc_scope = a.toc, a.toc_scope
    b.toc_pages = a.toc_page_values
    b.page_number = a.page_number
    b.cover = parse_cover(a.cover)
    b.header_spec = a.header
    b.merge_mode = a.merge
    b.long_table_mode = a.long_table
    b.cell_break = a.cell_break
    b.note_space = a.footnote_space
    b.notes = notes
    b.part_frame = getattr(a, "part_frame", None)
    b.binding = a.binding
    b.build(elems, footnotes, out)
    refs = sum(1 for _, _, name in b.toc_items if name)
    if b.toc_pages is not None:   # the pages of a DOCX are read with LibreOffice whatever the --toc-pages value
        print(msg("toc_renderer", n=len(b.toc_items), fmt="docx", renderer=C.TOC_PAGE_RENDERERS["soffice"]))
    elif refs:   # Word does not recalculate PAGEREF when it opens a document, so the user updates with Ctrl+A then F9
        print(msg("toc_docx", n=len(b.toc_items), refs=refs, mark=toc_refs.PLACEHOLDER))
    elif b.toc_items:
        print(msg("toc_no_numbers", n=len(b.toc_items), fmt="docx"))
    return b


def style_kinds(form_name: str) -> dict[str, str]:
    """Word style name → TOC item kind. Static conversion uses it to identify the kind of a bookmark in a submitted file"""
    if form_name not in FORMS:
        sys.exit(msg("err_docx_builtin_only"))
    form, heading_map = FORMS[form_name], C.DOCX_HEADING_STYLES[form_name]
    return {(heading_map[role] if role in heading_map else form.style(role).name): kind
            for role, kind in C.STATIC_STYLE_ROLES.items() if form.style(role)}


def check_docx(path: str) -> int:
    """DOCX structure summary. Checks that the document opens and counts each element."""
    import zipfile
    doc = Document(path)
    body = doc.element.body
    with zipfile.ZipFile(path) as z:
        notes = z.read("word/footnotes.xml").decode("utf-8").count("<w:footnote ") - 2 if "word/footnotes.xml" in z.namelist() else 0
        images = sum(1 for n in z.namelist() if n.startswith("word/media/"))
    toc = len(toc_refs.docx_page_values(path))
    print(msg("docx_check_parts", paras=len(body.findall(qn("w:p"))), tables=len(body.findall(qn("w:tbl"))),
              images=images, notes=max(notes, 0), toc=toc))
    return 0
