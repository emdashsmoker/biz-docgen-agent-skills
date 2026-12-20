"""HWPX typesetter: places manuscript elements on the skeleton with python-hwpx.
The skeleton is generated from a built-in form (form.py) or extracted from a user form."""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path

import lxml.etree as ET

import config as C
import manuscript as M
import toc_refs
from config import msg
from form import FORMS, with_break_options
from hwpx_form import write_skeleton

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
HC = "{http://www.hancom.co.kr/hwpml/2011/core}"
# character shape changes per inline format kind (_run_style arguments)
INLINE_STYLE = {"bold": {"bold": True}, "italic": {"italic": True}, "sup": {"script": "sup"}, "sub": {"script": "sub"}}
MANUAL_SYMBOLS = {"square": "□ ", "circle": "○ ", "dash": "- ", "dot": "ㆍ ", "note": "※ "}
ROLE_KEYS = ("body", "chapter", "section", "subsection", "ganada", "square", "circle", "dash", "dot", "note",
             "table_pos", "table_cell", "table_cell_left", "table_title", "unit", "source", "fig_pos", "fig_title",
             "toc_chapter", "toc_section", "table_cell_bullet", "table_cell_dash", "summary", "summary_title")
FORMAT_FLAGS = ("bold", "italic", "supscript", "subscript")


def load_profile(spec: str) -> dict:
    """Builds a profile: for a built-in form name, from the form.py style names and numbering; for a JSON path, from its content."""
    if spec in FORMS:
        names = {st.role: st.name for st in FORMS[spec].styles}
        prof = dict(C.PROFILE_FORMATS[spec])
        for role in ROLE_KEYS:
            if role in names:
                prof[role] = names[role]
        prof.setdefault("table_cell_left", names["table_cell"])   # forms without a left-aligned table content style
    else:
        prof = {**C.PROFILE_DEFAULTS, **json.loads(Path(spec).read_text(encoding="utf-8"))}
    for level in ("chapter", "section", "subsection"):   # number formats of a label file override the active profile's formats
        if C.label(f"formats.{level}") is not None:
            prof[f"{level}_format"] = C.label(f"formats.{level}")
    return prof


def hwpx_document_class():
    """The python-hwpx document class. If the installed version is outside the supported range, prints the install command and stops.
    Why: a version outside the range has different method and argument names and ends in an error midway through typesetting, so the cause is reported where the library is loaded"""
    try:
        import hwpx
    except ImportError as ex:
        sys.exit(msg("err_no_hwpx", err=ex))
    if not C.hwpx_version_supported(hwpx.__version__):
        sys.exit(msg("err_hwpx_version", found=hwpx.__version__))
    return hwpx.HwpxDocument


def builtin_skeleton(form_name: str, workdir: str, keep_next: bool = True, widow: bool = False) -> str:
    """Skeleton of a built-in form. keep_next and widow are the paragraph break settings (build --keep-next, --widow-orphan)"""
    path = os.path.join(workdir, f"_skeleton_{form_name}.hwpx")
    return write_skeleton(with_break_options(FORMS[form_name], keep_next, widow), path)


class Builder(M.TocMarks):
    def __init__(self, skeleton: str, profile: dict, page_break: str = "chapter"):
        HwpxDocument = hwpx_document_class()
        try:
            with zipfile.ZipFile(skeleton) as z:
                bad = z.testzip()
            if bad:
                sys.exit(msg("err_skeleton_zip", item=bad))
            self.doc = HwpxDocument.open(os.path.abspath(skeleton))
        except SystemExit:
            raise
        except Exception as ex:
            sys.exit(msg("err_skeleton_load", err=f"{type(ex).__name__}: {ex}"))
        self.p = profile
        self.numbering = M.Numbering(page_break)
        self.styles = {s.name: (sid, s) for sid, s in self.doc.styles.items()}
        missing = [v for k, v in profile.items() if k not in C.NON_ROLE_KEYS and v is not None and v not in self.styles]
        if missing:
            sys.exit(msg("err_missing_styles", names=missing))
        self.toc_items: list[tuple[str, str, str | None]] = []   # items listed in the TOC (M.TocMarks)
        self.bookmark_names = M.BookmarkNames()
        self.header = self.doc.parts.headers[0]
        self.body_w = self._body_width()
        self.table_max_w = self.body_w - C.TABLE_INDENT_MARGIN
        self._pp_cache: dict = {}
        self._cp_cache: dict = {}
        self.pending_break = False
        self.part_frame = None      # conditions around a part build (build --part, M.PartFrame). Heading and footnote numbers continue and guide pages go before and after the part
        self.note_count = 0         # footnotes written to this document (footnote numbers of a part build)
        self.manual_symbol = self._manual_symbols()
        self._warned: set[str] = set()
        self.last_para = None
        self.last_cp = None   # base character shape of the previous paragraph (used for the reference run of a footnote made from a source line)
        self.caption_counts = {"TABLE": 0, "PICTURE": 0}   # numbers stored in the caption number fields
        self.pending_caption = None   # caption waiting to be registered in the TOC (kind, TOC text, object)
        # typesetting options (set in cmd_build)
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
        self.note_space = False     # footnote spacing (build --footnote-space): a space after the footnote number, with the second line aligned to the text after the space
        self.one_line_count = 0     # number of paragraphs and cells that got the one-line setting (adjustment lines of the manuscript)
        self.notes = M.NoteRegistry(None)   # source footnote merging and the same-page footnote cleanup (build --footnote-merge, --footnote-page-dedupe)
        self.note_positions: list[tuple[int, int, bool]] = []   # citation index → (section index, paragraph index, at paragraph end). build records it before saving
        self.binding = False        # binding page alignment (build --binding): the cover, TOC, body and chapters start on odd pages and the even pages between them are blank
        self.binding_plan = None    # places of the blank pages set from a page layout lookup (M.BindingPlan). None in the typeset before the lookup
        self.binding_starts: list = []   # first paragraph elements of the chapters that start a new page
        self.binding_pages: tuple[int, list[tuple[int, int]]] = (0, [])   # (body section index, (section index, paragraph index) of each chapter's first paragraph). Recorded by build before saving

    def _manual_symbols(self) -> dict[str, str]:
        """If the style's heading is BULLET, Hangul draws the symbol; otherwise the symbol is written into the text."""
        out = {}
        for role, sym in MANUAL_SYMBOLS.items():
            if self.p.get(role) is None:
                continue
            pp_id = str(self.styles[self.p[role]][1].para_pr_id_ref)
            el = self.header.element.find(f".//{HH}paraPr[@id='{pp_id}']")
            hd = el.find(f"{HH}heading") if el is not None else None
            if (hd.get("type") if hd is not None else "NONE").upper() != "BULLET":
                out[role] = sym
        return out

    # ── Basic elements ─────────────────────────────────────────────────────
    def _body_width(self) -> int:
        sp = self.doc.sections[0].properties
        return sp.page_size.width - sp.page_margins.left - sp.page_margins.right

    def refs(self, role: str) -> dict:
        if self.p.get(role) is None and role not in self._warned:
            self._warned.add(role)
            print(msg("warn_no_style", role=role))
        sid, s = self.styles[self.p.get(role) or self.p["body"]]
        # Keys match the argument names of add_paragraph, add_table and add_picture. style is the style number (a numeric string) and is never mixed up with a style name
        return {"style": sid, "para_pr_id_ref": s.para_pr_id_ref, "char_pr_id_ref": s.char_pr_id_ref}

    def _run_style(self, base_cp: str, **fmt) -> str:
        """Clones the base character shape and adds only bold, italic, or super/subscript.
        When reusing an existing character shape, checks that every attribute except these format flags equals the base.
        Comparing only some attributes would reuse a character shape with different spacing or width ratio."""
        key = (base_cp,) + tuple(sorted(fmt.items()))
        if key in self._cp_cache:
            return self._cp_cache[key]
        base = self.header.element.find(f".//{HH}charPr[@id='{base_cp}']")
        wanted = [t for t, on in (("bold", fmt.get("bold")), ("italic", fmt.get("italic")),
                                  ({"sup": "supscript", "sub": "subscript"}.get(fmt.get("script")), True)) if on and t]

        def signature(e):
            attrs = tuple(sorted((k, v) for k, v in e.attrib.items() if k != "id"))
            kids = tuple(ET.tostring(c) for c in e if c.tag.split("}")[1] not in FORMAT_FLAGS)
            return attrs, kids

        def flags(e):
            return {c.tag.split("}")[1] for c in e} & set(FORMAT_FLAGS)

        base_sig = signature(base)

        def same(e):
            return signature(e) == base_sig and flags(e) == set(wanted) | flags(base)

        def add(e):
            anchor = e.find(f"{HH}offset")
            idx = list(e).index(anchor) + 1 if anchor is not None else len(e)
            for t in wanted:
                if e.find(f"{HH}{t}") is None:
                    e.insert(idx, ET.Element(f"{HH}{t}"))
                    idx += 1

        # The header part's ensure_char_property is a method outside python-hwpx's list of public names. doc.styles.ensure_run in the list
        # accepts only fixed formatting arguments and cannot replace a predicate and modifier that compare and edit character shape elements directly, so it is kept
        el = self.header.ensure_char_property(predicate=same, modifier=add, base_char_pr_id=base_cp)
        self._cp_cache[key] = el.get("id")
        return self._cp_cache[key]

    def para(self, role: str, text: str, footnotes: dict | None = None, no_heading: bool = False):
        """Sets all three references (style, paragraph shape, character shape) together.
        Why: with style alone the style's default shapes apply, and the paragraph and character shapes derived by typesetting adjustments and numbering are lost"""
        r = self.refs(role)
        if role == "square" and self.numbered_square and M.NUMBERED_SQUARE_RE.match(text):   # 1. 2. 3. numbered headers
            r["para_pr_id_ref"] = self._numbered_pp(str(r["para_pr_id_ref"]), str(r["char_pr_id_ref"]), text)
        elif no_heading:   # numbers are written into the text, so the style's automatic outline number is turned off
            r["para_pr_id_ref"] = self._no_bullet_pp(str(r["para_pr_id_ref"]))
        else:
            text = self.manual_symbol.get(role, "") + text
        r["para_pr_id_ref"] = self._fit_pp(r["para_pr_id_ref"], self.fit)
        r["char_pr_id_ref"] = self._fit_cp(r["char_pr_id_ref"], self.fit)
        if (self.fit or {}).get(C.FIT_ONE_LINE):
            r["para_pr_id_ref"] = self._one_line_pp(r["para_pr_id_ref"])
            self._note_one_line(text, self._line_style(role).fitted(self.fit), self.body_w)
        p = self.doc.add_paragraph("", **r)
        p.page_break = self._take_break()
        cp = str(r["char_pr_id_ref"])
        segments = M.inline_segments(text)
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
                    self._add_footnote(p, footnotes.get(seg, ""), cp, tail)
            else:
                p.add_run(seg, char_pr_id_ref=cp)
        return p

    def add_bookmark(self, p, text: str) -> str:
        """Writes a bookmark as the first control of the first run of the paragraph and returns its name. In a paragraph that holds a table it comes before the table.
        p is a paragraph object or a paragraph element (caption paragraphs are passed as elements)"""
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

    def _add_footnote(self, p, text: str, body_cp: str, tail: bool = True):
        """Places the footnote reference in a run with the paragraph's base character shape and applies the same inline formatting as body text to the footnote text.
        The library puts the reference in the paragraph's last run (subscript, bold, etc.) and builds the footnote text with a single character shape.
        A repeated citation of source footnote merging and a target of the same-page footnote cleanup become a cross-reference to the number of an earlier footnote, or show nothing.
        tail tells whether no paragraph text follows the citation"""
        action, first = self.notes.resolve(text, (p.element, tail))
        if action is M.NoteAction.REF:
            self._note_crossref(p, str(body_cp), *first)
        if action is not M.NoteAction.NEW:
            return
        note = p.add_footnote("", run_attributes={"charPrIDRef": str(body_cp)})
        self.note_count += 1
        if not note.element.get("instId"):   # the id a cross-reference points to. Older library versions do not write it
            note.element.set("instId", new_object_id())
        # the number written in cross-references. A part build uses the number of the full document (_renumber_notes writes the stored numbers of the footnotes right before saving)
        number = str(self.part_frame.notes + self.note_count) if self.part_frame and self.part_frame.notes else note.element.get("number")
        self.notes.remember((note.element.get("instId"), number, chr(int(note.element.get("suffixChar", str(ord(")")))))))
        run = note.element.find(f".//{HP}subList/{HP}p/{HP}run")   # the run holding the footnote number
        base_cp = run.get("charPrIDRef")
        empty_t = run.find(f"{HP}t")
        if empty_t is not None:
            run.remove(empty_t)
        if self.note_space:   # one space after the number. A hanging indent sized to the digits of the number starts the second line at the text after the space
            note_p = run.getparent()
            note_p.set("paraPrIDRef", self._note_space_pp(note_p.get("paraPrIDRef"), base_cp, number, chr(int(note.element.get("suffixChar", str(ord(")")))))))
            text = " " + text
        for kind, seg in M.inline_segments(text):
            if kind == "footnote":   # footnote references inside a footnote are not used
                continue
            cp = self._run_style(base_cp, **INLINE_STYLE[kind]) if kind in INLINE_STYLE else base_cp
            new_run = ET.SubElement(run.getparent(), f"{HP}run", charPrIDRef=str(cp))
            ET.SubElement(new_run, f"{HP}t").text = seg

    def _note_crossref(self, p, base_cp: str, inst_id: str, number: str, suffix: str):
        """Cross-reference to a footnote number. Written in the structure Hangul saves (a field-begin run, then a superscript run holding
        the number, the field end and the character after the number). The number is a stored value that Hangul renumbers when it updates cross-references"""
        pe = p.element
        runs = pe.findall(f"{HP}run")
        at = list(pe).index(runs[-1]) + 1 if runs else len(pe)   # before the stored line layout, after the last run
        field_id = new_object_id()
        begin_run = ET.Element(f"{HP}run", charPrIDRef=base_cp)
        begin_run.append(crossref_begin(field_id, f"?#{inst_id};3;1;0;0;", f"?#{inst_id};", "TARGET_FOOTNOTE", "OBJECT_TYPE_NUMBER"))
        sup_run = ET.Element(f"{HP}run", charPrIDRef=self._run_style(base_cp, script="sup"))
        ET.SubElement(sup_run, f"{HP}t").text = number
        ET.SubElement(ET.SubElement(sup_run, f"{HP}ctrl"), f"{HP}fieldEnd", beginIDRef=field_id,
                      fieldid=C.HWPX_CROSSREF_FIELD_ID)
        ET.SubElement(sup_run, f"{HP}t").text = suffix
        pe.insert(at, begin_run)
        pe.insert(at + 1, sup_run)
        pe.set("paraPrIDRef", self._bullet_shape_pp(pe.get("paraPrIDRef"), base_cp))

    def _note_positions(self) -> list[tuple[int, int, bool]]:
        """(section index, paragraph index in the section, at paragraph end) for each footnote citation position. The same-page footnote cleanup compares them with the page layout output of the renderer"""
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

    def _bullet_shape_pp(self, base_pp: str, cp: str) -> str:
        """Paragraph shape whose bullet uses the character shape cp. A paragraph shape without a bullet is returned as is.
        When the bullet character shape follows the text, Hangul shrinks the bullet along with a superscript run in the paragraph"""
        key = (str(base_pp), "BULLETSHAPE", str(cp))
        if key in self._pp_cache:
            return self._pp_cache[key]
        root = self.header.element
        pp = root.find(f".//{HH}paraPr[@id='{base_pp}']")
        hd = pp.find(f"{HH}heading") if pp is not None else None
        src = root.find(f".//{HH}bullet[@id='{hd.get('idRef')}']") if hd is not None and hd.get("type") == "BULLET" else None
        head = src.find(f"{HH}paraHead") if src is not None else None
        if head is None or head.get("charPrIDRef") == str(cp):
            self._pp_cache[key] = str(base_pp)
            return self._pp_cache[key]
        bullets = src.getparent()
        fixed = copy.deepcopy(src)
        fixed.set("id", str(max(int(b.get("id")) for b in bullets) + 1))
        fixed.find(f"{HH}paraHead").set("charPrIDRef", str(cp))
        bullets.append(fixed)
        bullets.set("itemCnt", str(len(bullets)))
        self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(
            base_para_pr_id_ref=base_pp, heading={"type": "BULLET", "idRef": fixed.get("id"), "level": hd.get("level", "0")})
        return self._pp_cache[key]

    def _flush_pp(self, base_pp: str) -> str:
        """Paragraph shape with zero left, right, top and bottom margins and zero first-line indent, for the cell paragraph that holds a figure.
        When the body style of a user form has left or right margins, the line narrows by that amount and the figure is cut. Top or bottom margins add spacing inside the cell"""
        key = (str(base_pp), "FLUSH")
        if key not in self._pp_cache:
            self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=base_pp, margins={"left": 0, "right": 0, "intent": 0, "prev": 0, "next": 0})
        return self._pp_cache[key]
    def _inline_runs(self, pe, base_cp: str):
        """Splits inline format markup (bold, italic, super/subscript) in a cell paragraph into runs with different character shapes.
        Footnote references in cells are not supported, so their markup stays as written"""
        runs = pe.findall(f"{HP}run")
        if not runs:
            return
        text = "".join(t.text or "" for r in runs for t in r.findall(f"{HP}t"))
        segs = M.inline_segments(text)
        if all(kind == "plain" for kind, _ in segs):
            return
        idx = list(pe).index(runs[0])   # put back at the original run position (before other elements in the paragraph)
        for r in runs:
            pe.remove(r)
        for kind, seg in segs:
            if kind == "footnote":
                kind, seg = "plain", f"[^{seg}]"
            cp = self._run_style(base_cp, **INLINE_STYLE[kind]) if kind in INLINE_STYLE else base_cp
            new_run = ET.Element(f"{HP}run", charPrIDRef=str(cp))
            ET.SubElement(new_run, f"{HP}t").text = seg
            pe.insert(idx, new_run)
            idx += 1

    def _renumber_notes(self, start: int):
        """Rewrites the stored footnote numbers in document order from start. Part builds only.
        Why after typesetting: python-hwpx renumbers the stored numbers of earlier footnotes from 1 whenever a footnote is added.
        A renderer that draws the stored values then typesets with the same digit count as the full document"""
        for number, note in enumerate(self.doc.sections[-1].element.iter(f"{HP}footNote"), start):
            note.set("number", str(number))
            for auto in note.iter(f"{HP}autoNum"):
                auto.set("num", str(number))

    def _guide_paragraph(self, text: str):
        """A body-style paragraph on a guide page of a part build"""
        r = self.refs("body")
        p = self.doc.add_paragraph("", **r)
        p.add_run(text, char_pr_id_ref=str(r["char_pr_id_ref"]))
        return p

    def _blank_page(self, p=None):
        """Blank page with the header, footer and page number hidden (binding page alignment). One page-break paragraph takes the whole page and counts as a page.
        When p is given, that paragraph becomes the paragraph of the blank page"""
        if p is None:
            p = self.doc.add_paragraph("", **self.refs("body"))
        p.page_break = True
        p.add_page_hiding(header=True, footer=True, page_num=True)
        return p

    def _binding_positions(self) -> tuple[int, list[tuple[int, int]]]:
        """(body section index, (section index, paragraph index in the section) for the first paragraph of each chapter that starts a new page). Matched against the page layout output of the renderer"""
        where = {pe: (si, pi) for si, section in enumerate(self.doc.sections)
                 for pi, pe in enumerate(section.element.findall(f"{HP}p"))}
        return len(self.doc.sections) - 1, [where[pe] for pe in self.binding_starts]

    def _take_break(self) -> bool:
        """Takes the pending '---' page break. The caller applies it to page_break of the next paragraph or of the paragraph holding a table or figure"""
        pending, self.pending_break = self.pending_break, False
        return pending

    def _object_paragraph(self):
        """The paragraph holding the object that add_table or add_picture has just created. Both methods append the object paragraph to the end of the last section"""
        return self.doc.sections[-1].paragraphs[-1]

    def _centered_refs(self, role: str) -> dict:
        """Table and figure paragraphs are centered regardless of style alignment, so a table does not stick to the left even if a user form's table position style is left-aligned."""
        r = self.refs(role)
        if self._pp_align(r["para_pr_id_ref"]) != "CENTER":
            r["para_pr_id_ref"] = self._aligned_pp(str(r["para_pr_id_ref"]), "CENTER")
        return r

    def _pp_align(self, pp_id) -> str | None:
        el = self.header.element.find(f".//{HH}paraPr[@id='{pp_id}']")
        al = el.find(f"{HH}align") if el is not None else None
        return al.get("horizontal") if al is not None else None

    def _aligned_pp(self, base_pp: str, align: str) -> str:
        key = (str(base_pp), align)
        if key not in self._pp_cache:
            self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=base_pp, alignment=align)
        return self._pp_cache[key]

    def _hanging_pp(self, base_pp: str, hang: int) -> str:
        """Left-aligned hanging indent paragraph shape. The automatic tab for hanging indents puts the text after the first-line tab at the start position of the second line.
        Justified alignment stretches the spaces of a line that ends with a forced line break, so the shape is left-aligned"""
        key = (str(base_pp), "HANG", hang)
        if key not in self._pp_cache:
            tab = self.doc.styles.ensure_tab_definition(auto_tab_left=True)
            pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=base_pp, alignment="LEFT",
                                                         margins={"intent": -hang}, tab_pr_id_ref=str(tab))
            legacy = self.header.element.find(f".//{HH}paraPr[@id='{pp}']//{HP}default/{HH}margin/{HC}intent")
            if legacy is not None:   # the value stored for older Hangul versions (hp:default) is twice the new value (same rule as form generation)
                legacy.set("value", str(-2 * hang))
            self._pp_cache[key] = pp
        return self._pp_cache[key]

    def _line_percent(self, pp) -> int | None:
        """Line spacing of a paragraph shape (% of the font size). None for another line spacing type"""
        ls = self.header.element.find(f".//{HH}paraPr[@id='{pp}']//{HH}lineSpacing")
        return int(ls.get("value")) if ls is not None and ls.get("type") == "PERCENT" else None

    def _one_line_pp(self, pp) -> str:
        """Paragraph shape with the one-line setting on. Hangul fits the text of the paragraph on one line by adjusting the letter spacing (the one-line setting of the paragraph shape)"""
        key = (str(pp), "ONELINE")
        if key not in self._pp_cache:
            self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, break_setting={"line_wrap": C.HWPX_LINE_WRAP_SQUEEZE})
        return self._pp_cache[key]

    def _note_one_line(self, text: str, style: M.LineStyle, inner_w: float) -> float:
        """Counts one paragraph with the one-line setting and prints a WARN when its estimated letter spacing is below the notice threshold.
        Returns the letter spacing (%) of the style plus the estimated change.
        Why: Hangul sets no lower bound on the squeeze of the one-line setting, so glyphs of text that overflows widely are drawn over each other"""
        self.one_line_count += 1
        spacing = style.spacing + M.squeeze_spacing(text, style, inner_w, C.SPACE_EM_HWPX)
        if spacing < C.ONE_LINE_WARN_SPACING:
            print(msg("warn_one_line_para", text=M.shown_text(text)[:C.ONE_LINE_SAMPLE_CHARS], item=msg("one_line_item_spacing"),
                      value=f"{spacing:.0f}", limit=C.ONE_LINE_WARN_SPACING))
        return spacing

    def _note_space_pp(self, pp, cp, number: str, suffix: str) -> str:
        """Paragraph shape of a footnote with a space after its number. The hanging indent equals the width of the number, the character after it and the space,
        so the second line starts at the text after the space. The width differs with the digits of the number, so it is computed from the footnote number"""
        char = self.header.element.find(f".//{HH}charPr[@id='{cp}']")
        ratio, spacing = char.find(f"{HH}ratio"), char.find(f"{HH}spacing")
        # digits and the character after the number follow the character width and letter spacing of the Latin font slot
        hang = round(int(char.get("height")) * M.note_prefix_em(number, suffix, C.SPACE_EM_HWPX,
                                                                int(ratio.get("latin")) if ratio is not None else 100,
                                                                int(spacing.get("latin")) if spacing is not None else 0))
        key = (str(pp), "NOTESPACE", hang)
        if key not in self._pp_cache:
            new_pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, margins={"intent": -hang})
            legacy = self.header.element.find(f".//{HH}paraPr[@id='{new_pp}']//{HP}default/{HH}margin/{HC}intent")
            if legacy is not None:   # the value stored for legacy Hangul (hp:default) is twice the new value (same as the form generation rule)
                legacy.set("value", str(-2 * hang))
            self._pp_cache[key] = new_pp
        return self._pp_cache[key]

    def _fit_pp(self, pp, fit: dict | None) -> str:
        """Paragraph shape with the line spacing adjustment added. A shape whose line spacing is not a % of the font size is left as it is"""
        base = self._line_percent(pp)
        if not (fit or {}).get("line") or base is None:
            return str(pp)
        key = (str(pp), "FIT", fit["line"])
        if key not in self._pp_cache:
            self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=pp, line_spacing=round(M.fit_value("line", base, fit)))
        return self._pp_cache[key]

    def _fit_cp(self, cp, fit: dict | None) -> str:
        """Character shape with the ratio and spacing adjustment added"""
        fit = fit or {}
        if not (fit.get("ratio") or fit.get("spacing")):
            return str(cp)
        key = (str(cp), "FIT", fit.get("ratio", 0), fit.get("spacing", 0))
        if key not in self._cp_cache:
            def shift(e):
                for tag in ("ratio", "spacing"):
                    node = e.find(f"{HH}{tag}")
                    if node is not None:
                        for lang, val in node.attrib.items():
                            node.set(lang, str(round(M.fit_value(tag, int(val), fit))))
            self._cp_cache[key] = self.header.ensure_char_property(modifier=shift, base_char_pr_id=cp).get("id")
        return self._cp_cache[key]

    def _no_bullet_pp(self, base_pp: str) -> str:
        key = (base_pp, "NOBULLET")
        if key not in self._pp_cache:
            self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=base_pp, heading={"type": "NONE", "idRef": "0", "level": "0"})
        return self._pp_cache[key]

    def _numbered_pp(self, base_pp: str, cp: str, text: str) -> str:
        """Paragraph shape for numbered headings. Turns off the bullet and hangs by the number width so the second line aligns with the text after the number.
        Justified alignment stretches the spaces of a wrapped first line and shifts the text after the number, so the alignment is left"""
        height = int(self.header.element.find(f".//{HH}charPr[@id='{cp}']").get("height"))
        hang = round(height * M.number_prefix_em(text, C.SPACE_EM_HWPX))
        key = (base_pp, "NUMBERED", hang)
        if key not in self._pp_cache:
            # Hangul hanging indent keeps the first line at the left margin and starts later lines indented by the hanging width (negative intent)
            pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=self._no_bullet_pp(base_pp), alignment="LEFT",
                                                         margins={"intent": -hang})
            # the stored value for older Hangul versions (hp:default) is written as twice the new value (same rule as form generation)
            legacy = self.header.element.find(f".//{HH}paraPr[@id='{pp}']//{HP}default/{HH}margin/{HC}intent")
            if legacy is not None:
                legacy.set("value", str(-2 * hang))
            self._pp_cache[key] = pp
        return self._pp_cache[key]

    def gap(self):
        for _ in range(C.BLOCK_GAP_LINES):
            self.doc.add_paragraph("", **self.refs("body"))

    def _cover_char(self, size_pt: float, bold: bool) -> str:
        base = str(self.refs("chapter")["char_pr_id_ref"])
        height = str(round(size_pt * 100))

        def mod(e):
            e.set("height", height)
            b = e.find(f"{HH}bold")
            if bold and b is None:
                anchor = e.find(f"{HH}offset")
                e.insert(list(e).index(anchor) + 1, ET.Element(f"{HH}bold"))
            if not bold and b is not None:
                e.remove(b)
        font = self.header.element.find(f".//{HH}charPr[@id='{base}']").find(f"{HH}fontRef").get("hangul")
        return self.header.ensure_char_property(
            predicate=lambda e: e.get("height") == height and e.find(f"{HH}fontRef").get("hangul") == font
            and (e.find(f"{HH}bold") is not None) == bold, modifier=mod, base_char_pr_id=base).get("id")

    def _front_matter(self, cover: dict | None):
        """Places the cover and TOC in the front section and moves the body to a new section. Body page numbers start at 1."""
        s0 = self.doc.sections[0]
        s1 = self.doc.add_section(after=0)
        old = s1.paragraphs[0].element
        old.getparent().replace(old, copy.deepcopy(s0.paragraphs[0].element))
        for p in list(s0.element)[1:]:
            s0.element.remove(p)
            s1.element.append(p)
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
            s0.element.append(p.element)   # add_paragraph appends to the last section, so move to the front section
            return p
        if cover:
            for _ in range(C.COVER_TOP_LINES):
                front()
            front(cover.get("title", ""), self._cover_char(C.COVER_TITLE_PT, True))
            if cover.get("subtitle"):
                front()
                front(cover["subtitle"], self._cover_char(C.COVER_SUB_PT, False))
            front()
            front()
            if cover.get("date"):
                front(cover["date"], self._cover_char(C.COVER_DATE_PT, False))
            for _ in range(C.COVER_GAP_LINES):
                front()
            if cover.get("org"):
                front(cover["org"], self._cover_char(C.COVER_ORG_PT, True))
            if self.binding:   # the even page after the cover
                self._blank_page(front())
        if self.toc:
            ch = self.refs("chapter")
            indent_pp: dict[int, str] = {}   # left margin → paragraph shape derived from the TOC section style
            for it in M.toc_layout(self.toc_items, self.toc_pages):
                if it["kind"] == "title":
                    front(it["text"], str(ch["char_pr_id_ref"]), self._aligned_pp(str(ch["para_pr_id_ref"]), "CENTER"),
                          page_break=bool(cover or not it["first"]))
                    continue
                item, text, left = it["item"], it["text"], it["indent"]
                r = self.refs("toc_chapter" if item == "chapter" else "toc_section")
                pp, cp = str(r["para_pr_id_ref"]), str(r["char_pr_id_ref"])
                if item not in ("chapter", "section"):   # chapters and sections keep the margin of the style
                    if left not in indent_pp:
                        indent_pp[left] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, margins={"left": left})
                    pp = indent_pp[left]
                p = front(text, cp, pp)
                p.element.set("styleIDRef", str(r["style"]))
                if it["name"] or it["page"] is not None:   # entry text, right dotted tab, page number (page reference or plain text), in this order
                    tnode = [t for t in p.element.iter(f"{HP}t") if t.text][-1]
                    unit = C.TOC_UNIT_W.get(item, C.TOC_UNIT_W_DEFAULT)
                    value = toc_refs.PLACEHOLDER if it["page"] is None else str(it["page"])
                    width = max(C.TOC_TAB_POS - left - M.weighted_len(text) * unit - len(value) * unit, 1000)
                    ET.SubElement(tnode, f"{HP}tab", width=str(width), leader="3", type="2")
                    ref_run = ET.Element(f"{HP}run", charPrIDRef=cp)
                    p.element.findall(f"{HP}run")[-1].addnext(ref_run)
                    if it["page"] is None:
                        toc_page_ref(ref_run, it["name"], value)
                    else:
                        ET.SubElement(ref_run, f"{HP}t").text = value
        if self.binding_plan and self.binding_plan.front_pad:   # a document whose front section ends on an odd page: the body starts on an odd page
            self._blank_page(front())

    def set_header(self, spec: str | None):
        """Header (default OFF). "text;align=LEFT|CENTER|RIGHT". Applies only to the body section.
        python-hwpx writes the header in one place, a ctrl in the first paragraph. Forms made with 6.x also hold a header copy and headerApply inside secPr.
        Neither structure exists in the OWPML schema, so any left in the form are removed and the ctrl paragraph gets the alignment."""
        if not spec:
            return
        text, align = parse_header_spec(spec)
        sec = self.doc.sections[-1]
        self.doc.page.set_header(text=text, section=sec)
        pp = self._aligned_pp(str(self.refs("body")["para_pr_id_ref"]), align)
        first = sec.paragraphs[0].element
        sec_pr = first.find(f".//{HP}secPr")
        if sec_pr is not None:
            for h in [el for tag in ("header", "headerApply") for el in sec_pr.iter(f"{HP}{tag}")]:
                h.getparent().remove(h)
        for h in first.iter(f"{HP}header"):
            for pe in h.iter(f"{HP}p"):
                pe.set("paraPrIDRef", pp)

    def set_page_number(self, on: bool):
        """Footer page number. Default OFF (avoids number clashes when documents are combined). When ON, '- N -' at bottom center."""
        for sec in self.doc.sections:
            fp = sec.paragraphs[0].element
            for ctrl in list(fp.iter(f"{HP}ctrl")):
                if ctrl.find(f"{HP}pageNum") is not None:
                    ctrl.getparent().remove(ctrl)
        if on:
            first = self.doc.sections[-1].paragraphs[0].element
            run = first.find(f"{HP}run")
            ctrl = ET.Element(f"{HP}ctrl")
            ET.SubElement(ctrl, f"{HP}pageNum", pos="BOTTOM_CENTER", formatType="DIGIT", sideChar="-")
            # Follow the Hangul authoring order (section definition secPr, column definition colPr, page number)
            # and place it after the colPr control. Placed right after secPr (before colPr) it works on the
            # freshly built file because everything sits in one run, but when Hangul re-saves it splits secPr into
            # its own run and pushes colPr into the next run; on reopen Hangul then ignores the section settings
            # and applies the default page setup (30mm left/right, 20mm top, 15mm header), shrinking the body
            # width from 170mm to 150mm. The form puts newNum (restart page numbering) after colPr, so insert past
            # that too. secPr is the anchor only when there is no colPr. A user form (skeleton) saved by Hangul keeps
            # secPr and colPr in different runs, so the search covers the whole first paragraph, not just the first run.
            anchor = next((c for c in reversed(first.findall(f"{HP}run/{HP}ctrl"))
                           if c.find(f"{HP}colPr") is not None or c.find(f"{HP}newNum") is not None), None)
            if anchor is None:
                anchor = run.find(f"{HP}secPr")
            host = anchor.getparent() if anchor is not None else run
            host.insert(list(host).index(anchor) + 1 if anchor is not None else 0, ctrl)

    def _cell_line_role(self, line: str) -> str | None:
        """Maps ○ and - lines inside cells to the form's cell bullet styles (only when the profile has them)."""
        st = line.lstrip()
        if st.startswith(M.CELL_BULLET_MARKS) and self.p.get("table_cell_bullet"):
            return "table_cell_bullet"
        if st.startswith("- ") and self.p.get("table_cell_dash"):
            return "table_cell_dash"
        return None

    def _border_fill(self, sides: list[str], fill: str | None = None, width_mm: float = C.BORDER_WIDTH_MM) -> str:
        """Creates a border definition and checks/forces the state of all 4 sides directly on the element.
        Depending on the library version, active_borders was interpreted differently and lines remained on transparent rows."""
        bid = self.doc.styles.ensure_border_fill(border_color=C.BORDER_COLOR, border_width_mm=width_mm,
                                                 active_borders=sides, fill_color=fill)
        el = self.header.element.find(f".//{HH}borderFill[@id='{bid}']")
        if el is not None:
            for side in ("left", "right", "top", "bottom"):
                b = el.find(f"{HH}{side}Border")
                if b is not None:
                    b.set("type", "SOLID" if side in sides else "NONE")
        return str(bid)

    def _transparent_row(self, t, ri: int, ncol: int, text: str, role: str, align: str, fit: dict | None = None, one_line_w: float | None = None):
        """Transparent merged row inside a table (unit, source). Kept inside the table so it moves with the table during manual editing. The glyph ratio and letter spacing of an adjustment line apply as in the body cells, so line tidying uses the same means on transparent rows.
        one_line_w is the table width (HWPUNIT) of a row with the one-line setting. Each line (line break) of the row is fitted on one line"""
        no_border = self._border_fill([])
        u = self.refs(role)
        cp = self._fit_cp(u["char_pr_id_ref"], fit)
        pp = self._aligned_pp(str(u["para_pr_id_ref"]), align)
        label, body = M.row_label(text) if role == "source" else ("", text)
        if label:   # row that starts with a source label or a note mark: a tab and a hanging indent align the second and later lines (forced breaks and wrapped lines) with the start of the first-line text
            text = f"{label}\t{body}"
            pp = self._hanging_pp(pp, self._line_style(role).fitted(fit).label_hang_hu(label, C.SPACE_EM_HWPX))
        t.set_cell_text(ri, 0, text)
        if one_line_w is not None:   # written as the one-line setting of the cell; the line squeezed most decides the notice
            sub_list = t.cell(ri, 0).element.find(f"{HP}subList")
            if sub_list is not None:
                sub_list.set("lineWrap", C.HWPX_LINE_WRAP_SQUEEZE)
            style = self._line_style(role).fitted(fit)
            inner_w = one_line_w - 2 * C.CELL_MARGIN_LR - (style.label_hang_hu(label, C.SPACE_EM_HWPX) if label else 0)
            self._note_one_line(min(body.split("\n"), key=lambda ln: M.squeeze_spacing(ln, style, inner_w, C.SPACE_EM_HWPX)), style, inner_w)
        for pe in t.cell(ri, 0).element.iter(f"{HP}p"):
            pe.set("paraPrIDRef", pp)
            pe.set("styleIDRef", str(u["style"]))
            for run in pe.iter(f"{HP}run"):
                run.set("charPrIDRef", cp)
        for ci in range(ncol):
            t.cell(ri, ci).element.set("borderFillIDRef", str(no_border))
            t.cell(ri, ci).set_size(height=self._source_row_h(text) if role == "source" else C.ROW_BASE_H)
        if ncol > 1:
            t.merge_cells(ri, 0, ri, ncol - 1)

    def _source_row_h(self, text: str) -> int:
        """Minimum height of a source row (HWPUNIT). The line height comes from the font size and line spacing of the source style"""
        line = self._line_percent(self.refs("source")["para_pr_id_ref"]) or C.LINE_PERCENT_FALLBACK
        return M.source_row_height(text.count("\n") + 1, self._line_style("source").size_hu * line / 100)

    def _cell_font(self, fit: dict | None = None) -> M.CellFont:
        """Line styles of table cells (for column widths and row line counts)"""
        bullet = self._line_style("table_cell_bullet").fitted(fit) if self.p.get("table_cell_bullet") else None
        dash = self._line_style("table_cell_dash").fitted(fit) if self.p.get("table_cell_dash") else None
        return M.CellFont(C.SPACE_EM_HWPX, (self._line_style("table_cell").fitted(fit), self._line_style("table_cell_left").fitted(fit)),
                          bullet, dash)

    def _line_style(self, role: str) -> M.LineStyle:
        """Font size, width ratio, letter spacing, and in-cell line lead of a role style"""
        r = self.refs(role)
        cp = self.header.element.find(f".//{HH}charPr[@id='{r['char_pr_id_ref']}']")
        ratio, spacing = cp.find(f"{HH}ratio"), cp.find(f"{HH}spacing")
        size = int(cp.get("height"))
        return M.LineStyle(size, int(ratio.get("hangul")) if ratio is not None else 100,
                           int(spacing.get("hangul")) if spacing is not None else 0,
                           self._cell_lead(str(r["para_pr_id_ref"]), size))

    def _para_gap(self, pp_id: str) -> float:
        """Sum of the margins above and below a paragraph (HWPUNIT). Margins use the new Hangul value (hp:case), or half the legacy value (hp:default) when it is missing"""
        pp = self.header.element.find(f".//{HH}paraPr[@id='{pp_id}']")
        case = pp.find(f".//{HP}case/{HH}margin")
        margin, scale = (case, 1) if case is not None else (pp.find(f".//{HP}default/{HH}margin"), 0.5)
        return sum(int(margin.find(f"{HC}{k}").get("value")) * scale for k in ("prev", "next")) if margin is not None else 0

    def _cell_lead(self, pp_id: str, size: int) -> float:
        """Left and right margins and bullet width of a paragraph inside a cell (HWPUNIT). Margins use the new Hangul value (hp:case), or half the legacy value (hp:default) when it is missing"""
        pp = self.header.element.find(f".//{HH}paraPr[@id='{pp_id}']")
        case = pp.find(f".//{HP}case/{HH}margin")
        margin, scale = (case, 1) if case is not None else (pp.find(f".//{HP}default/{HH}margin"), 0.5)
        side = sum(int(margin.find(f"{HC}{k}").get("value")) * scale for k in ("left", "right")) if margin is not None else 0
        head = pp.find(f"{HH}heading")
        if head is None or head.get("type") != "BULLET":
            return side
        b = self.header.element.find(f".//{HH}bullet[@id='{head.get('idRef')}']")
        ph = b.find(f"{HH}paraHead") if b is not None else None
        if ph is None:
            return side
        offset = int(ph.get("textOffset", "0"))
        offset_pct = offset if ph.get("textOffsetType", "PERCENT") == "PERCENT" else offset * 100 / size
        return side + M.bullet_head_hu(b.get("char", "-"), size, offset_pct, int(ph.get("widthAdjust", "0")))

    def attach_caption(self, holder, kind: str, text: str, side: str, width: int):
        """Attached caption object (Hangul caption feature). The number is an automatic number field and restarts at each chapter."""
        r = self.refs("table_title" if kind == "TABLE" else "fig_title")
        # set_caption is a method outside python-hwpx's list of public names. It is kept because the list has no other name that creates a caption
        cap = holder.set_caption("", side=side, width=width, char_pr_id_ref=r["char_pr_id_ref"])
        cp = cap.paragraphs[0]
        cp.element.set("paraPrIDRef", str(r["para_pr_id_ref"]))
        cp.element.set("styleIDRef", str(r["style"]))
        for run in [c for c in cp.element if c.tag == f"{HP}run"]:
            cp.element.remove(run)
        open_b, close_b = C.caption_marks(kind)
        prefix = self.p.get("caption_prefix", "").format(c=max(self.numbering.n["chapter"], 1))
        run = cp.add_run(open_b + prefix, char_pr_id_ref=r["char_pr_id_ref"])
        # number stored in the field. Hangul renumbers on open, and renderers that draw the stored value also show the right number
        self.caption_counts[kind] += 1
        an = ET.SubElement(ET.SubElement(run.element, f"{HP}ctrl"), f"{HP}autoNum",
                           num=str(self.caption_counts[kind]), numType=kind)
        ET.SubElement(an, f"{HP}autoNumFormat", type="DIGIT", userChar="", prefixChar="", suffixChar="", supscript="0")
        cp.add_run(close_b + text, char_pr_id_ref=r["char_pr_id_ref"])
        # the TOC registration happens after the object is written (_mark_pending_caption)
        self.pending_caption = (C.CAPTION_KINDS[kind], f"{open_b}{prefix}{self.caption_counts[kind]}{close_b}{text}", holder)

    def _mark_pending_caption(self):
        """Registers a captioned table or figure in the TOC and puts the bookmark inside the object. For a table object it is the first paragraph of the first cell; otherwise the paragraph holding the object.
        Why the first cell: the bookmark sits inside the table object, so it moves with the table. A bookmark inside the caption paragraph makes rhwp draw the caption over the table.
        Why after the object is written: writing cell text rebuilds the runs, which would delete a bookmark inserted earlier"""
        if not self.pending_caption:
            return
        kind, text, holder = self.pending_caption
        self.pending_caption = None
        cell = next(holder.element.iter(f"{HP}tc"), None)
        host = next(cell.iter(f"{HP}p")) if cell is not None else next(
            a for a in holder.element.iterancestors() if a.tag == f"{HP}p")
        self.toc_mark(kind, text, host)

    # ── Heading levels ─────────────────────────────────────────────────────
    def heading(self, level: int, text: str):
        text = M.NUM_PREFIX_RE.sub("", text).strip()
        role = ("chapter", "section", "subsection", "ganada")[level - 1]
        if self.numbering.advance(level):
            self.pending_break = True
        aligned = self.binding and level == 1 and self.pending_break   # binding page alignment: a chapter that starts a new page
        if aligned and self.binding_plan and len(self.binding_starts) + 1 in self.binding_plan.chapters:
            self._blank_page()   # a chapter whose previous chapter ends on an odd page: starts on the odd page after a blank page
        label = M.heading_label(self.p, self.numbering.n, level, text)
        manual = self.p["numbering"] == "manual"
        p = self.para(role, label, no_heading=manual and level in (2, 3))
        if aligned:
            self.binding_starts.append(p.element)
        self.toc_mark(role, label, p)
        if level == 1 and self.p.get("caption_prefix"):   # restart from <표 N-1> in each chapter
            p.add_number_restart(kind="TABLE", number=1)
            p.add_number_restart(kind="PICTURE", number=1)
            self.caption_counts = {"TABLE": 0, "PICTURE": 0}

    # ── Tables ─────────────────────────────────────────────────────────────
    def table(self, e: M.Element):
        plan = M.table_plan(e, self.merge_mode)
        rows, hdr, aligns = plan["rows"], plan["hdr"], plan["aligns"]
        nrow, ncol = len(rows), len(rows[0])
        fit = e.data.get("fit")
        font = self._cell_font(fit)
        widths = e.data.get("split_widths") or M.table_col_widths(rows, e.data.get("colwidth"), self.table_max_w, font, e.text)
        if len(e.data["rows"]) > C.LONG_TABLE_ROWS and self.long_table_mode == "split" and not e.data.get("split_done"):
            for sub in M.split_long_table(e, widths):   # physical split: reattach the header row to each chunk, widths from the whole table
                self.table(sub)
            return
        table_w = sum(widths)
        self.gap()
        r = self._centered_refs(M.table_pos_role(bool(e.text), bool(self.p.get("fig_pos"))))
        unit = e.data.get("unit")
        sources = e.data.get("sources", [])
        head = 1 if unit else 0   # unit row: transparent merged cell above the header (right-aligned at the table's right edge)
        engine_long = nrow > C.LONG_TABLE_ROWS and not e.data.get("split_done")   # long table: treat-as-character goes off
        # table divided at page boundaries: treat-as-character goes off
        page_split = M.table_page_split(e, C.LONG_TABLE_PAGE_SPLIT["hwpx"] if engine_long else None, self.cell_break)
        break_before = self._take_break()   # the page break applies to the paragraph that holds the table (the empty paragraph before it stays at the end of the previous page)
        if page_split:
            self._long_table_gap()
        t = self.doc.add_table(nrow + head + len(sources), ncol, width=table_w, **r)
        self._object_paragraph().page_break = break_before
        if e.text:
            self.attach_caption(t, "TABLE", e.text, "TOP", table_w)
        t.set_column_widths(widths)
        cell_ref = self.refs("table_cell")
        left_ref = self.refs("table_cell_left")
        left_pp = str(left_ref["para_pr_id_ref"])
        if self._pp_align(left_pp) not in ("LEFT", "JUSTIFY"):   # forms without a left-aligned style derive a left-aligned version of the table content style
            left_pp = self._aligned_pp(left_pp, "LEFT")
        attached = M.one_line_attached(fit)   # kinds of attached rows that get the one-line setting
        if unit:
            self._transparent_row(t, 0, ncol, unit, "unit", "RIGHT", fit, table_w if "unit" in attached else None)
        for k, src in enumerate(sources):   # source row: transparent merged cell below the table, left-aligned
            self._transparent_row(t, head + nrow + k, ncol, src, "source", "LEFT", fit, table_w if M.attached_row_kind(src) in attached else None)
        total_h = 0
        one_line = M.one_line_cells(fit, nrow, ncol)   # cells that get the one-line setting. Written as the one-line setting of the cell
        tight: list[tuple[float, str]] = []     # cells whose estimated letter spacing is below the notice threshold (letter spacing, text)
        line_counts = M.row_line_counts(rows, widths, font, plan["vspans"], hdr, one_line)
        line_scale = M.fit_line_scale(self._line_percent(cell_ref["para_pr_id_ref"]), fit)
        for ri, row in enumerate(rows):
            row_h = M.row_height(line_counts[ri], line_scale)
            total_h += row_h
            for ci, val in enumerate(row):
                lines_txt = val.split("\n")
                bullet_roles = [self._cell_line_role(ln) for ln in lines_txt]
                if any(bullet_roles):
                    val = "\n".join(M.CELL_MARK_RE.sub("", ln) if br else ln
                                    for ln, br in zip(lines_txt, bullet_roles))
                t.set_cell_text(ri + head, ci, "" if val.strip() in ("^", "<") else val, split_paragraphs=True)
                cell = t.cell(ri + head, ci)
                cell.set_size(height=row_h)
                is_head = ri < hdr
                align = M.cell_align(aligns[ci], val)
                is_left = align == "LEFT" and not is_head
                ref = left_ref if is_left else cell_ref
                pp = left_pp if is_left else str(ref["para_pr_id_ref"])
                if not is_head and align == "RIGHT":
                    pp = self._aligned_pp(pp, "RIGHT")
                cp = self._run_style(str(cell_ref["char_pr_id_ref"]), bold=True) if is_head else str(ref["char_pr_id_ref"])
                for li, pe in enumerate(cell.element.iter(f"{HP}p")):
                    br = bullet_roles[li] if li < len(bullet_roles) and not is_head else None
                    bref = self.refs(br) if br else None
                    pe.set("paraPrIDRef", self._fit_pp(str(bref["para_pr_id_ref"]) if bref else pp, fit))
                    pe.set("styleIDRef", str(bref["style"] if bref else ref["style"]))
                    line_cp = self._fit_cp(str(bref["char_pr_id_ref"]) if bref else cp, fit)
                    for run in pe.iter(f"{HP}run"):
                        run.set("charPrIDRef", line_cp)
                    self._inline_runs(pe, line_cp)
                cell.element.set("hasMargin", "1")   # needed for cellMargin values to apply
                if is_head:
                    cell.element.set("header", "1")
                if (ri, ci) in one_line and val.strip() not in M.MERGE_MARKS:
                    sub_list = cell.element.find(f"{HP}subList")
                    if sub_list is not None:
                        sub_list.set("lineWrap", C.HWPX_LINE_WRAP_SQUEEZE)
                    self.one_line_count += 1
                    tight += M.tight_cell_lines(row, ci, widths, font)
        sz = t.element.find(f"{HP}sz")
        if sz is not None:   # if the table height exceeds the sum of row heights, renderers stretch the last row
            sz.set("height", str(total_h + C.ROW_BASE_H * head + sum(map(self._source_row_h, sources))))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:   # a table treated as a character follows paragraph alignment, so pos alignment is also centered to remove conflicting interpretations
            pos.set("horzAlign", "CENTER")
        for ri, c0, c1 in plan["skipped"]:
            print(msg("warn_hmerge_overlap", row=ri, c0=c0, c1=c1))
        if tight:
            spacing, sample = min(tight)
            print(msg("warn_one_line_table", title=e.text or rows[0][0], n=len(tight), limit=C.ONE_LINE_WARN_SPACING,
                      item=msg("one_line_item_spacing"), value=f"{spacing:.0f}", text=M.shown_text(sample)[:C.ONE_LINE_SAMPLE_CHARS]))
        regions = plan["regions"]
        # the library removes from the grid a column merged into the left cell in every row. kept records the manuscript column numbers of the remaining columns
        kept = M.kept_columns(regions, nrow, ncol)
        if len(kept) < ncol:
            # when a column is removed, the column numbers of the cells on its right shift left, so regions are merged from the right to keep the column numbers of the remaining regions
            regions = sorted(regions, key=lambda reg: -reg[1])
        for r0, c0, r1, c1 in regions:   # vertical merges (consecutive equal labels, '^' marks), horizontal merges ('<' marks), and rectangular merges where both overlap
            for rr in range(r0, r1 + 1):
                for cc in range(c0, c1 + 1):
                    if (rr, cc) != (r0, c0):
                        t.set_cell_text(head + rr, cc, "")
            t.merge_cells(head + r0, c0, head + r1, c1)
        if len(kept) != t.column_count:   # the case where the library tidies the grid differently. Manuscript column numbers are used as they are
            kept = list(range(ncol))
        elif len(kept) < ncol:
            gone = ", ".join(str(ci + 1) for ci in range(ncol) if ci not in kept)
            print(msg("info_column_merged", title=e.text or rows[0][0], cols=gone))
        # set borders from the actual span after merging (if a merged cell reaches the table edge, that outer border stays open)
        for tc in t.element.iter(f"{HP}tc"):
            addr, span = tc.find(f"{HP}cellAddr"), tc.find(f"{HP}cellSpan")
            if addr is None or span is None:
                continue
            c0, r0 = int(addr.get("colAddr")), int(addr.get("rowAddr"))
            c1 = c0 + int(span.get("colSpan")) - 1
            if r0 < head or r0 >= head + nrow:
                continue   # unit and source rows are transparent
            # convert grid column numbers to manuscript column numbers (the same values when no column was removed)
            c0, c1 = kept[c0], (kept[c1 + 1] - 1 if c1 + 1 < len(kept) else ncol - 1)
            sides = cell_sides(c0, c1, ncol)
            tc.set("borderFillIDRef", self._border_fill(sides, C.HEADER_FILL if r0 < head + hdr else None))
        if page_split:   # Hangul divides the table at page boundaries and repeats the header row
            t.element.set("repeatHeader", "1")
            t.element.set("pageBreak", C.HWPX_PAGE_BREAK[page_split])
            if head:   # Hangul repeats only title-cell rows that run contiguously from the top of the table, so the unit row is marked as title cells too
                for tc in t.element.iter(f"{HP}tc"):
                    addr = tc.find(f"{HP}cellAddr")
                    if addr is not None and addr.get("rowAddr") == "0":
                        tc.set("header", "1")
            if pos is not None:
                pos.set("treatAsChar", "0")
                pos.set("flowWithText", "1")
        self._mark_pending_caption()
        if page_split:
            self._long_table_gap()

    def _long_table_gap(self):
        """Empty body-style paragraphs before and after a table with treat-as-character off"""
        for _ in range(C.LONG_TABLE_GAP_LINES):
            self.doc.add_paragraph("", **self.refs("body"))

    # ── Summary box ────────────────────────────────────────────────────────
    def summary_title(self, text: str):
        """Title paragraph above a summary box. A user form without the summary title style prints the style used instead centered and without a number"""
        if self.p.get("summary_title"):
            return self.para("summary_title", text)
        p = self.para(C.SUMMARY_TITLE_FALLBACK_ROLE, text, no_heading=True)
        p.element.set("paraPrIDRef", self._aligned_pp(p.element.get("paraPrIDRef"), "CENTER"))
        return p

    def summary(self, e: M.Element):
        """Writes consecutive summary lines into a one-row, one-cell table as wide as the table width cap. One cell paragraph per summary line, and adjustments apply line by line.
        A user form without the summary style turns off the bullet of the style used instead and types the summary marker as body text"""
        if e.data.get("title"):
            for _ in range(C.SUMMARY_TITLED_GAP_LINES if e.data.get("gap_before") else 0):   # empty paragraphs before a box with a title (a box that follows a body element)
                self.doc.add_paragraph("", **self.refs("body"))
            self.summary_title(e.data["title"])
        role = "summary" if self.p.get("summary") else C.SUMMARY_FALLBACK_ROLE
        mark = "" if role == "summary" else C.SUMMARY_MARK + " "
        lines = [mark + M.summary_line(ln)[0] for ln in e.data["lines"]]
        ref = self.refs(role)
        pp = str(ref["para_pr_id_ref"]) if role == "summary" else self._no_bullet_pp(str(ref["para_pr_id_ref"]))
        cp = self._run_style(str(ref["char_pr_id_ref"]), bold=True)
        self.gap()
        r = self._centered_refs(M.table_pos_role(False, bool(self.p.get("fig_pos"))))
        break_before = self._take_break()
        t = self.doc.add_table(1, 1, width=self.table_max_w, **r)
        self._object_paragraph().page_break = break_before
        t.element.set("numberingType", "NONE")   # left out of the table number count (so caption auto numbers do not shift)
        t.set_column_widths([self.table_max_w])
        t.set_cell_text(0, 0, "\n".join(lines), split_paragraphs=True)
        cell = t.cell(0, 0)
        style, heights = self._line_style(role), []
        inner_w = self.table_max_w - C.SUMMARY_CELL_MARGIN["left"] - C.SUMMARY_CELL_MARGIN["right"]
        for pe, text, fit in zip(cell.element.iter(f"{HP}p"), lines, e.data["fits"]):
            line_pp, line_cp = self._fit_pp(pp, fit), self._fit_cp(cp, fit)
            one_line = bool((fit or {}).get(C.FIT_ONE_LINE))
            if one_line:
                line_pp = self._one_line_pp(line_pp)
                self._note_one_line(text, style.fitted(fit), inner_w)
            pe.set("paraPrIDRef", line_pp)
            pe.set("styleIDRef", str(ref["style"]))
            for run in pe.iter(f"{HP}run"):
                run.set("charPrIDRef", line_cp)
            self._inline_runs(pe, line_cp)
            heights.append((1 if one_line else M.wrapped_lines(text, style.fitted(fit), inner_w, C.SPACE_EM_HWPX))
                           * style.size_hu * (self._line_percent(line_pp) or C.LINE_PERCENT_FALLBACK) / 100)
        cell.element.set("borderFillIDRef", self._border_fill(list(C.SUMMARY_BORDER_SIDES), C.SUMMARY_FILL,
                                                              C.SUMMARY_BORDER_WIDTH_MM))
        cell.element.set("hasMargin", "1")   # needed for the cellMargin values to apply
        cm = cell.element.find(f"{HP}cellMargin")
        if cm is not None:
            for side, value in C.SUMMARY_CELL_MARGIN.items():
                cm.set(side, str(value))
        height = M.summary_box_height(heights, self._para_gap(pp))   # minimum height. Hangul grows the row when the content overflows
        cell.set_size(height=height)
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(height))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        for _ in range(C.SUMMARY_TITLED_GAP_LINES if e.data.get("gap_after") else 0):   # empty paragraphs after a box with a title (a box that an element follows)
            self.doc.add_paragraph("", **self.refs("body"))

    # ── Figures ────────────────────────────────────────────────────────────
    def image(self, e: M.Element):
        loaded = M.load_image(e)
        if loaded is None:
            return
        data, fmt, (w_mm, h_mm) = loaded
        self.gap()
        r = self._centered_refs("fig_pos")
        w_hu, h_hu, table_w = M.fit_figure(round(w_mm * 7200 / 25.4), round(h_mm * 7200 / 25.4), self.body_w)
        sources = e.data.get("sources", [])
        if not C.FIGURE_IN_TABLE:
            pic = self.doc.add_picture(data, fmt, width_mm=w_hu * 25.4 / 7200, height_mm=h_hu * 25.4 / 7200, **r)
            self._object_paragraph().page_break = self._take_break()
            if e.text:
                self.attach_caption(pic, "PICTURE", e.text, "BOTTOM", w_hu)
            self._mark_pending_caption()
            for src in sources:
                self.para("source", src)
            return
        # put the figure in a transparent one-column table and set the table's numbering type to figure. The inner picture is excluded from numbering
        t = self.doc.add_table(1 + len(sources), 1, width=table_w, **r)
        self._object_paragraph().page_break = self._take_break()
        item = self.doc.media.add_image(data, fmt)
        cell = t.cell(0, 0)
        # the figure cell paragraph takes the body style. The figure position style of the paragraph that holds the table gives the spacing before and after the figure, so the cell carries no paragraph margins
        inner = self._centered_refs("body")
        pic = cell.paragraphs[0].add_picture(item, width=w_hu, height=h_hu, char_pr_id_ref=inner["char_pr_id_ref"])
        img = next((el for el in pic.element.iter() if el.tag.endswith("}img")), None)
        if img is None or not img.get("binaryItemIDRef"):
            sys.exit(msg("err_image_ref", path=e.data["path"]))
        pic.element.set("numberingType", "NONE")
        for pe in cell.element.iter(f"{HP}p"):
            pe.set("paraPrIDRef", self._flush_pp(str(inner["para_pr_id_ref"])))
            pe.set("styleIDRef", str(inner["style"]))
        cell.element.set("borderFillIDRef", self._border_fill([]))
        # write the margins used for the table width and the cell height into the cell. The figure size equals the inner cell size even if the library's default table margins change
        cell.element.set("hasMargin", "1")
        cm = cell.element.find(f"{HP}cellMargin")
        if cm is not None:
            cm.set("left", str(C.CELL_MARGIN_LR))
            cm.set("right", str(C.CELL_MARGIN_LR))
            cm.set("top", str(C.FIGURE_CELL_MARGIN_TB))
            cm.set("bottom", str(C.FIGURE_CELL_MARGIN_TB))
        cell_h = h_hu + 2 * C.FIGURE_CELL_MARGIN_TB   # figure height + top and bottom figure cell margins. The cell margins give the room inside the cell
        cell.set_size(height=cell_h)
        attached = M.one_line_attached(e.data.get("fit"))   # kinds of attached rows that get the one-line setting
        for k, src in enumerate(sources):
            self._transparent_row(t, 1 + k, 1, src, "source", "LEFT", e.data.get("fit"), table_w if M.attached_row_kind(src) in attached else None)
        t.element.set("numberingType", "PICTURE")
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(cell_h + sum(map(self._source_row_h, sources))))
        if e.text:
            self.attach_caption(t, "PICTURE", e.text, "BOTTOM", table_w)
        self._mark_pending_caption()

    # ── Run ────────────────────────────────────────────────────────────────
    def build(self, elems: list[M.Element], footnotes: dict, out: str):
        # forms without TOC styles skip the TOC. Decide before writing the body so that no unused bookmarks are attached
        if self.toc and not (self.p.get("toc_chapter") and self.p.get("toc_section")):
            print(msg("warn_no_toc_style"))
            self.toc = False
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
                self.last_cp = str(self.refs(e.kind)["char_pr_id_ref"])
            elif e.kind == "summary":
                self.summary(e)
                self.last_para = None   # cut the link so a source line after the box does not become a footnote of the paragraph before the box
            elif e.kind == "unit":
                self.para("unit", e.text)
            elif e.kind == "source":   # a source line not attached to a table or figure becomes a footnote of the previous paragraph
                if self.last_para is not None:
                    self._add_footnote(self.last_para, M.source_label(e.text)[1], self.last_cp)   # the footnote holds the source text without the source label (such as `출처:`), so it matches a `[^n]` footnote of the same source for merging
                else:
                    self.para("note", e.text, footnotes)
            elif e.kind == "table":
                self.table(e)
            elif e.kind == "image":
                self.image(e)
            elif e.kind == "pagebreak":
                self.pending_break = True
        self.fit = None
        if frame and frame.trail:   # guide page after the part. A page break follows the last element of the part, as in the full document
            self._guide_paragraph(frame.trail).page_break = True
        if frame and frame.notes:
            self._renumber_notes(frame.notes + 1)
        if self.toc or self.cover:
            self._front_matter(self.cover)
        self.set_page_number(self.page_number)
        # create the page header after the margins are final. python-hwpx computes the header area width only once, from the margins at creation time
        self.set_header(self.header_spec)
        report = self.doc.validate()
        issues = getattr(report, "issues", [])
        if issues:
            print(msg("warn_schema", n=len(issues)))
            for it in list(issues)[:5]:
                print("   ", it)
        self.note_positions = self._note_positions()   # final positions, after the cover and the table of contents split the sections
        self.binding_pages = self._binding_positions()
        save_hwpx(self.doc, out)
        self.doc.close()


def crossref_begin(field_id: str, command: str, ref_path: str, ref_type: str, content_type: str):
    """Begin control of a cross-reference field (hp:ctrl). Written in the structure Hangul saves.
    Parameter names and values are exactly as in files saved by Hangul (including the "Fiexde" spelling). The trailing numbers of Command are stored values that denote the referenced content"""
    ctrl = ET.Element(f"{HP}ctrl")
    begin = ET.SubElement(ctrl, f"{HP}fieldBegin", id=field_id, type="CROSSREF",
                          name="", editable="0", dirty="0", zorder="-1", fieldid=C.HWPX_CROSSREF_FIELD_ID)
    params = (("booleanParam", "Fiexde", "1"), ("integerParam", "Prop", "0"),
              ("stringParam", "Command", command), ("stringParam", "RefPath", ref_path),
              ("stringParam", "RefType", ref_type), ("stringParam", "RefContentType", content_type),
              ("booleanParam", "RefHyperLink", "false"), ("stringParam", "RefOpenType", "HWPHYPERLINK_JUMP_CURRENTTAB"))
    holder = ET.SubElement(begin, f"{HP}parameters", cnt=str(len(params)), name="")
    for tag, name, value in params:
        ET.SubElement(holder, f"{HP}{tag}", name=name).text = value
    return ctrl


def toc_page_ref(run, name: str, value: str):
    """Writes a bookmark page-number cross-reference into the run (field begin, stored value text, field end, in this order).
    Hangul recalculates the stored value to the page of the bookmark when it loads the document"""
    field_id = new_object_id()
    run.append(crossref_begin(field_id, f"?{name};6;0;0;0;", f"?{name};", "TARGET_BOOKMARK", "OBJECT_TYPE_PAGE"))
    ET.SubElement(run, f"{HP}t").text = value
    ET.SubElement(ET.SubElement(run, f"{HP}ctrl"), f"{HP}fieldEnd", beginIDRef=field_id, fieldid=C.HWPX_CROSSREF_FIELD_ID)


def new_object_id() -> str:
    """Instance id for objects and fields (a 31-bit random number, the range python-hwpx uses for tables and footnotes)"""
    return str(uuid.uuid4().int & 0x7FFFFFFF)
def save_hwpx(doc, path: str):
    """The library saves by moving a temporary file (mode 0600), so restore normal file permissions after saving"""
    doc.save(os.path.abspath(path))
    umask = os.umask(0)
    os.umask(umask)
    os.chmod(path, 0o666 & ~umask)


def cell_sides(c0: int, c1: int, ncol: int) -> list[str]:
    """Sides of the 4 cell sides to draw. Sides touching the table's left or right edge stay open."""
    sides = ["top", "bottom", "left", "right"]
    if C.EDGE_OPEN_SIDES and c0 == 0:
        sides.remove("left")
    if C.EDGE_OPEN_SIDES and c1 == ncol - 1:
        sides.remove("right")
    return sides


def parse_header_spec(spec: str) -> tuple[str, str]:
    """Header text and alignment. Why the alignment check: HWPX takes an undocumented value as another alignment
    and DOCX stops with a traceback, so both formats stop with the same error"""
    parts = spec.split(";")
    align = next((kv.split("=", 1)[1].strip().upper() for kv in parts[1:] if kv.strip().lower().startswith("align=")), "RIGHT")
    if align not in C.HEADER_ALIGNS:
        sys.exit(msg("err_header_align", value=align, allowed="|".join(C.HEADER_ALIGNS)))
    return parts[0].strip(), align


def parse_cover(spec: str | None) -> dict | None:
    return dict(kv.split("=", 1) for kv in spec.split(";") if "=" in kv) if spec else None


def repair_manifest(path: str) -> int:
    """Check content.hpf opf:item entries against header.xml binItem entries and BinData files and register the missing ones.
    python-hwpx 6.5.0 registers only the first of several images in the manifest when a document has a TOC or cover,
    and Hangul then cannot open the other pictures. The file is left untouched when everything matches."""
    media = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif",
             "bmp": "image/bmp", "tif": "image/tiff", "tiff": "image/tiff", "svg": "image/svg+xml"}
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        data = {n: z.read(n) for n in names}
    hpf = data["Contents/content.hpf"].decode("utf-8")
    header = data.get("Contents/header.xml", b"").decode("utf-8")
    have = set(re.findall(r'<opf:item[^>]*href="BinData/([^"]+)"', hpf))
    wanted: list[str] = []
    for f in re.findall(r'<hh:binItem[^>]*BinData="([^"]+)"', header):
        if f not in wanted:
            wanted.append(f)
    for n in names:
        if n.startswith("BinData/") and n.split("/", 1)[1] not in wanted:
            wanted.append(n.split("/", 1)[1])
    missing = [f for f in wanted if f not in have and f"BinData/{f}" in names]
    if not missing:
        return 0
    items = "".join(
        f'<opf:item id="{os.path.splitext(f)[0]}" href="BinData/{f}" '
        f'media-type="{media.get(os.path.splitext(f)[1].lstrip(".").lower(), "application/octet-stream")}" '
        f'isEmbeded="1"/>' for f in missing)
    data["Contents/content.hpf"] = hpf.replace("</opf:manifest>", items + "</opf:manifest>", 1).encode("utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo("mimetype"), data["mimetype"], compress_type=zipfile.ZIP_STORED)
        for n in names:
            if n != "mimetype":
                z.writestr(n, data[n])
    return len(missing)


def build_hwpx(a, elems, footnotes, out: str, notes: M.NoteRegistry) -> Builder:
    """HWPX path of the build command. Returns the Builder after typesetting (with the footnote citation records)"""
    workdir = tempfile.mkdtemp(prefix="blockwriter_")   # holds the built-in form skeleton; deleted when typesetting ends
    try:
        return _build_hwpx(a, elems, footnotes, out, workdir, notes)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def _build_hwpx(a, elems, footnotes, out: str, workdir: str, notes: M.NoteRegistry) -> Builder:
    profile = load_profile(a.profile)
    skeleton = a.skeleton or (builtin_skeleton(a.profile, workdir, a.keep_next == "on", a.widow_orphan) if a.profile in FORMS else None)
    if not skeleton or not os.path.exists(skeleton):
        sys.exit(msg("err_no_skeleton", path=skeleton))
    b = Builder(skeleton, profile, page_break=a.page_break)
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
    b.binding, b.binding_plan = a.binding, a.binding_plan
    b.build(elems, footnotes, out)
    fixed = repair_manifest(out)
    if fixed:
        print(msg("manifest_fixed", n=fixed))
    refs = sum(1 for _, _, name in b.toc_items if name)
    if b.toc_pages is not None:
        print(msg("toc_renderer", n=len(b.toc_items), fmt="hwpx", renderer=C.TOC_PAGE_RENDERERS[a.toc_pages]))
    elif refs:   # Hangul recalculates page references when it loads the document, so the stored value stays a placeholder
        print(msg("toc_hwpx", n=len(b.toc_items), refs=refs, mark=toc_refs.PLACEHOLDER))
    elif b.toc_items:
        print(msg("toc_no_numbers", n=len(b.toc_items), fmt="hwpx"))
    return b


# ── Skeleton extraction from a user form ────────────────────────────────────────
# candidate style names per role. Built-in form names come first, then short names common in report forms
SKELETON_GUESS = {
    "chapter": ("장 제목", "문서 제목", "장"), "section": ("1.1 절", "1. 절", "절 제목", "1.1", "절"),
    "subsection": ("1.1.1 소절", "1.1 소절", "소절 제목", "1.1.1"),
    "ganada": ("가. 가나다", "가나다 제목", "가.", "가. 제목"), "square": ("□ 내용", "□"),
    "circle": ("○ 내용", "○"), "dash": ("- 내용", "-"),
    "dot": ("ㆍ 내용", "ㆍ"), "note": ("※ 내용", "※"),
    "table_pos": ("표 위치", "표위치"), "table_cell": ("표 내용", "표내용"),
    "table_cell_left": ("표 내용 왼쪽", "표 내용", "표내용"), "table_title": ("표 제목",),
    "unit": ("단위",), "source": ("출처",),
    "fig_pos": ("그림 위치", "그림위치"), "fig_title": ("그림 제목",), "body": ("바탕글",),
}


def skeleton_from_template(src_path: str, out_path: str, section: int | None):
    """Creates an empty form that keeps only header.xml and the body section page settings of a user form, plus a draft profile."""
    src = zipfile.ZipFile(src_path)
    secs = sorted(n for n in src.namelist() if re.match(r"Contents/section\d+\.xml", n))
    sec_name = f"Contents/section{section}.xml" if section is not None else secs[-1]
    s = src.read(sec_name).decode("utf-8")
    first = s[: s.find("</hp:p>") + 7]
    first = re.sub(r"<hp:t\b[^>]*>.*?</hp:t>", "<hp:t/>", first, flags=re.S)
    first = re.sub(r"<hp:t\b[^>]*/>", "<hp:t/>", first)
    first = re.sub(r'(<hp:p\b[^>]*?)paraPrIDRef="\d+"', r'\1paraPrIDRef="0"', first, count=1)
    first = re.sub(r'(<hp:p\b[^>]*?)pageBreak="1"', r'\1pageBreak="0"', first, count=1)
    hpf = src.read("Contents/content.hpf").decode("utf-8")
    hpf = re.sub(r'<opf:item id="section[1-9]\d*"[^>]*/>', "", hpf)
    hpf = re.sub(r'<opf:itemref idref="section[1-9]\d*"[^>]*/>', "", hpf)
    hpf = re.sub(r'<opf:item [^>]*href="BinData/[^"]*"[^>]*/>', "", hpf)
    hpf = re.sub(r'(<opf:meta name="(creator|lastsaveby|date|CreatedDate|ModifiedDate)"[^>]*>)[^<]*(</opf:meta>)',
                 r"\1\3", hpf)   # remove author and date metadata
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for it in src.infolist():
            n = it.filename
            if n.startswith("BinData/") or re.match(r"Contents/section[1-9]", n) or n == "Preview/PrvImage.png":
                continue
            data = src.read(n)
            if n == "Contents/section0.xml":
                data = (first + "</hs:sec>").encode("utf-8")
            elif n == "Preview/PrvText.txt":
                data = b""   # remove the original preview text
            elif n == "Contents/content.hpf":
                data = hpf.encode("utf-8")
            elif n == "Contents/header.xml":
                data = re.sub(rb'secCnt="\d+"', b'secCnt="1"', data)
            if n == "mimetype":
                z.writestr(zipfile.ZipInfo("mimetype"), data, compress_type=zipfile.ZIP_STORED)
            else:
                z.writestr(it, data)
    doc = hwpx_document_class().open(os.path.abspath(out_path))
    names = [st.name for st in doc.styles.values()]
    bullets = {bid: b.char for bid, b in doc.styles.bullets.items()} if hasattr(doc.styles, "bullets") else {}
    doc.close()
    profile = {"numbering": "manual", "chapter_format": C.PROFILE_DEFAULTS["chapter_format"]}
    for role, cands in SKELETON_GUESS.items():
        profile[role] = next((c for c in cands if c in names), None)
    prof_path = os.path.splitext(out_path)[0] + ".profile.json"
    Path(prof_path).write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    print(msg("skeleton_ok", out=out_path, size=os.path.getsize(out_path), sec=sec_name))
    print(msg("skeleton_styles", names=names))
    print(msg("skeleton_bullets", bullets=bullets))
    print(msg("skeleton_profile", path=prof_path))


def fill(src: str, mapping: str, out: str | None):
    spec = json.loads(Path(mapping).read_text(encoding="utf-8"))
    doc = hwpx_document_class().open(os.path.abspath(src))
    total = 0
    for old, new in spec.get("replace", {}).items():
        total += doc.text.replace(old, new) or 0
    if spec.get("cells"):   # fill table cells by "label > right" paths
        try:
            from hwpx_automation.forms import fill_by_path
        except ImportError as ex:
            sys.exit(msg("err_no_hwpx", err=ex))
        res = fill_by_path(doc, spec["cells"])
        print(msg("fill_cells", ok=res["applied_count"], fail=res["failed_count"]))
        for f in res.get("failed", []):   # example failure reason: the label appears more than once in the document (ambiguous label)
            print(msg("fill_cell_failed", path=f.get("path"), reason=f.get("reason")))
    save_hwpx(doc, out or src)
    print(msg("fill_ok", n=total, out=out or src))


def check(path: str, expect: str) -> int:
    """Schema validation, image manifest consistency, rhwp expectation check. Returns the issue count, including failed expectations."""
    import render
    doc = hwpx_document_class().open(os.path.abspath(path))
    report = doc.validate()
    issues = list(getattr(report, "issues", []))
    with zipfile.ZipFile(path) as z:
        hpf = z.read("Contents/content.hpf").decode("utf-8")
        have = set(re.findall(r'<opf:item[^>]*href="BinData/([^"]+)"', hpf))
        binitems = set(re.findall(r'<hh:binItem[^>]*BinData="([^"]+)"', z.read("Contents/header.xml").decode("utf-8")))
        files = {n.split("/", 1)[1] for n in z.namelist() if n.startswith("BinData/")}
        sec = "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("Contents/section"))
    refs = set(re.findall(r'binaryItemIDRef="([^"]+)"', sec))
    stems = {os.path.splitext(f)[0] for f in files}
    if files - have:
        issues.append(msg("check_manifest_missing", items=sorted(files - have)))
    if binitems - files:
        issues.append(msg("check_bin_missing", items=sorted(binitems - files)))
    if refs - stems:
        issues.append(msg("check_ref_missing", items=sorted(refs - stems)))
    print(msg("check_images", files=len(files), items=len(binitems), manifest=len(have), refs=len(refs)))
    print(msg("check_schema", n=len(issues)))
    for it in issues[:10]:
        print("   ", it)
    doc.close()
    verified = render.rhwp_verify(path, expect)
    return len(issues) + (verified is False)
