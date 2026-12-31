"""TOC bookmarks and page references: finding them in output files (HWPX, DOCX), static conversion, and lookup copies for reading the pages of renderer page numbers.

- Files saved again by Hangul and Word differ from build output in run splitting and attributes, so everything is found by element kind and reference relation only
- Uses only zipfile and lxml, no typesetting library, so that only the target elements are removed from a submitted file and the rest is not rebuilt
- Prints no messages. The calling command receives the results and reports them
"""
from __future__ import annotations

import os
import re
import zipfile
from dataclasses import dataclass, field
from enum import Enum

from lxml import etree as ET

# ── Settings ───────────────────────────────────────────────────────────────
# placeholder of a page reference. The text shown until Hangul or Word calculates the page number
# Why no approximation: pages calculated by another layout engine differ from Word, and readers would take them for real page numbers (LibreOffice values differed from Word in 11 of 16 entries)
PLACEHOLDER = "?"
KINDS = ("chapter", "section", "subsection", "ganada", "module", "task", "table", "figure")   # kinds of items listed in the TOC
OTHER = "other"          # bookmark whose kind was not identified
BAND_KIND_RE = re.compile(r"^\s*(Module|Task|Step)\b", re.I)   # text of a band number cell. A band that does not match is a chapter
DOCX_REF_RE = re.compile(r"^\s*(PAGEREF|REF)\s+(\S+)")           # Word fields that target a bookmark (page reference, text reference)
HWPX_SECTION_RE = re.compile(r"Contents/section(\d+)\.xml$")
HWPX_HEADER = "Contents/header.xml"
DOCX_BODY = "word/document.xml"
DOCX_STYLES = "word/styles.xml"
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DOCX_ODD_SECTION = "oddPage"               # w:type value of a section that starts on an odd page (build --binding)
# Page lookup (build --toc-pages rhwp|soffice). Values for reading, with a renderer, the pages of the listed items in a document typeset with the bookmark method
PROBE_BASE = 0                             # number of the base marker and base bookmark that give the page count before the body. Listed items start at 1
PROBE_MARK = "qxz{n}zxq"                   # marker text of the HWPX lookup copy. Why: H2Orestart does not carry HWPX bookmarks into the PDF, so pages are found by text
PROBE_MARK_RE = re.compile(r"qxz(\d+)zxq")
PROBE_MARK_HEIGHT = "100"                  # marker text size (HWPUNIT, 1pt). A size that changes neither line height nor line breaks
PROBE_BOOKMARK = "tocpage{n}"              # bookmark name of the DOCX lookup copy. Why letters and digits only: LibreOffice encodes other characters in PDF destination names
PROBE_DEST_RE = re.compile(r'^\s*(\d+)\s.*"tocpage(\d+)"\s*$', re.M)   # one line of the PDF destination list (page, destination name)
PROBE_BOOKMARK_ID = "3000000"              # id of the base bookmark. A range apart from the ids of TOC bookmarks, footnote bookmarks and footnote page-reading bookmarks


class RefState(Enum):
    """State of the stored value of a page reference"""
    UPDATED = "updated"            # page number calculated by Hangul or Word
    PLACEHOLDER = "placeholder"    # the placeholder remains (a file not updated in the editor)


@dataclass
class TocItem:
    """One bookmark targeted by page references"""
    name: str
    kind: str                                          # one of KINDS, or OTHER
    text: str                                          # text of the paragraph holding the bookmark
    values: list[str] = field(default_factory=list)    # stored values of the page references targeting this bookmark

    @property
    def state(self) -> RefState:
        if all(v.strip().isdigit() for v in self.values):
            return RefState.UPDATED
        return RefState.PLACEHOLDER   # the placeholder and non-numeric values (such as an editor's reference error text)


def is_docx(path: str) -> bool:
    return path.lower().endswith(".docx")


# ── Shared helpers ─────────────────────────────────────────────────────────
def _local(el) -> str:
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def _drop(el):
    """Removes an element but keeps the text that follows it (tail)"""
    parent, tail = el.getparent(), el.tail
    if tail:
        prev = el.getprevious()
        if prev is not None:
            prev.tail = (prev.tail or "") + tail
        else:
            parent.text = (parent.text or "") + tail
    parent.remove(el)


def _serialize(root, original: bytes) -> bytes:
    """Keeps the XML declaration of the original and serializes only the body again"""
    head = re.match(rb"\s*<\?xml[^>]*\?>\s*", original)
    return (head.group(0) if head else b"") + ET.tostring(root, encoding="UTF-8", xml_declaration=False)


def _rewrite(src: str, out: str, replaced: dict[str, bytes]):
    """Rewrites the archive with only some entries replaced. The other entries keep their order and compression
    Hangul recognizes an HWPX as a document only when the mimetype entry comes first and is stored uncompressed"""
    tmp = out + ".tmp"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        infos = sorted(zin.infolist(), key=lambda it: it.filename != "mimetype")   # stable sort: only mimetype moves to the front
        for it in infos:
            data = replaced.get(it.filename, zin.read(it.filename))
            if it.filename == "mimetype":
                zout.writestr(zipfile.ZipInfo("mimetype"), data, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(it, data)
    os.replace(tmp, out)


def _band_kind(text: str) -> str:
    m = BAND_KIND_RE.match(text)
    if not m:
        return "chapter"
    return "module" if m.group(1).lower() == "module" else "task"


# ── HWPX ──────────────────────────────────────────────────────────────────
def _hwpx_parts(path: str) -> tuple[dict[str, bytes], dict[str, str]]:
    """Section XML (in section number order) and style id → style name"""
    with zipfile.ZipFile(path) as z:
        names = sorted((n for n in z.namelist() if HWPX_SECTION_RE.search(n)),
                       key=lambda n: int(HWPX_SECTION_RE.search(n).group(1)))
        sections = {n: z.read(n) for n in names}
        header = ET.fromstring(z.read(HWPX_HEADER))
    return sections, {s.get("id"): s.get("name") for s in header.iter(f"{HH}style")}


def _hwpx_target(begin) -> tuple[str, str] | None:
    """(bookmark name, content type) of a cross-reference that targets a bookmark. None for other fields such as footnote number references
    Why RefType: a footnote number cross-reference is the same CROSSREF field with different values"""
    if begin.get("type") != "CROSSREF":
        return None
    params = {p.get("name"): p.text or "" for p in begin.iter() if p.get("name")}
    if params.get("RefType") != "TARGET_BOOKMARK":
        return None
    path = params.get("RefPath") or params.get("Command", "")   # "?name;" or "?name;6;0;0;0;"
    return path.lstrip("?").split(";", 1)[0], params.get("RefContentType", "")


def _hwpx_value(begin) -> str:
    """Stored value text between the field begin and end. Found within the same paragraph even when begin and end are in different runs"""
    para = next(a for a in begin.iterancestors() if a.tag == f"{HP}p")
    out, inside = [], False
    for el in para.iter():
        if el is begin:
            inside = True
        elif inside and el.tag == f"{HP}fieldEnd" and el.get("beginIDRef") == begin.get("id"):
            break
        elif inside and el.tag == f"{HP}t":
            out.append("".join(el.itertext()))
    return "".join(out)


def _hwpx_para_text(para) -> str:
    return "".join("".join(t.itertext()) for t in para.findall(f"{HP}run/{HP}t"))


def _hwpx_kind(mark, style_kinds: dict[str, str], styles: dict[str, str]) -> str:
    """Identifies the item kind from where the bookmark sits
    Inside a captioned object (cell paragraph, caption paragraph): the numbering type of the object. Inside a cell of a table without a caption: a band. Otherwise: the role of the paragraph style"""
    para = next(a for a in mark.iterancestors() if a.tag == f"{HP}p")
    for a in para.iterancestors():
        tag = _local(a)
        if tag in ("tbl", "pic"):
            if a.find(f"{HP}caption") is None:
                return _band_kind(_hwpx_para_text(para)) if tag == "tbl" else OTHER
            return "figure" if tag == "pic" or a.get("numberingType") == "PICTURE" else "table"
        if tag in ("footNote", "endNote", "header", "footer"):
            return OTHER
    return style_kinds.get(styles.get(para.get("styleIDRef"), ""), OTHER)


def _scan_hwpx(path: str, style_kinds: dict[str, str]) -> list[TocItem]:
    sections, styles = _hwpx_parts(path)
    marks: dict[str, TocItem] = {}
    values: dict[str, list[str]] = {}
    for data in sections.values():
        root = ET.fromstring(data)
        for mark in root.iter(f"{HP}bookmark"):
            para = next(a for a in mark.iterancestors() if a.tag == f"{HP}p")
            marks.setdefault(mark.get("name"), TocItem(mark.get("name"), _hwpx_kind(mark, style_kinds, styles),
                                                       _hwpx_para_text(para)))
        for begin in root.iter(f"{HP}fieldBegin"):
            target = _hwpx_target(begin)
            if target and target[1] == "OBJECT_TYPE_PAGE":
                values.setdefault(target[0], []).append(_hwpx_value(begin))
    for name, item in marks.items():
        item.values = values.get(name, [])
    return [it for it in marks.values() if it.values]   # a bookmark without a page reference is not a TOC item


def _drop_ctrl(el):
    """Removes a control element. Removes the wrapping hp:ctrl as well when it holds no other control"""
    parent = el.getparent()
    _drop(parent if parent.tag == f"{HP}ctrl" and len(parent) == 1 else el)


def _static_hwpx(src: str, out: str, names: set[str]):
    """Removes the field begin and end of cross-references (page number, bookmark name) that target the given bookmarks and keeps the stored value text. Removes the target bookmarks
    Why the line layout values (linesegarray) are kept: removing them changes the page layout in renderers that recalculate line breaks"""
    sections, _ = _hwpx_parts(src)
    replaced = {}
    for part, data in sections.items():
        root = ET.fromstring(data)
        begins = [b for b in root.iter(f"{HP}fieldBegin") if (_hwpx_target(b) or ("",))[0] in names]
        ids = {b.get("id") for b in begins}
        doomed = begins + [e for e in root.iter(f"{HP}fieldEnd") if e.get("beginIDRef") in ids] \
            + [m for m in root.iter(f"{HP}bookmark") if m.get("name") in names]
        for el in doomed:
            _drop_ctrl(el)
        if doomed:
            replaced[part] = _serialize(root, data)
    _rewrite(src, out, replaced)


# ── DOCX ──────────────────────────────────────────────────────────────────
def _docx_fields(root) -> list[dict]:
    """List of fields (document order). instr: instruction, parts: the fldChar and instrText elements of the field, result: result text elements, simple: fldSimple element
    Why a traversal: Word and LibreOffice save field elements split across runs, so begin and end are paired by fldChar order without relying on the run structure"""
    done, open_fields = [], []
    for el in root.iter(f"{W}fldSimple", f"{W}fldChar", f"{W}instrText", f"{W}t"):
        tag = _local(el)
        if tag == "fldSimple":
            done.append({"instr": el.get(f"{W}instr", ""), "parts": [], "result": list(el.iter(f"{W}t")), "simple": el})
        elif tag == "fldChar":
            kind = el.get(f"{W}fldCharType")
            if kind == "begin":
                open_fields.append({"instr": "", "parts": [el], "result": [], "simple": None, "separated": False})
            elif open_fields and kind == "separate":
                open_fields[-1]["separated"] = True
                open_fields[-1]["parts"].append(el)
            elif open_fields and kind == "end":
                open_fields[-1]["parts"].append(el)
                done.append(open_fields.pop())
        elif open_fields and tag == "instrText" and not open_fields[-1]["separated"]:
            open_fields[-1]["instr"] += el.text or ""
            open_fields[-1]["parts"].append(el)
        elif open_fields and tag == "t" and open_fields[-1]["separated"]:
            open_fields[-1]["result"].append(el)
    return done


def _docx_refs(root) -> list[tuple[str, bool, dict]]:
    """(bookmark name, whether it is a page reference, field) of fields that target a bookmark. Footnote number references (NOTEREF) are not included"""
    out = []
    for f in _docx_fields(root):
        m = DOCX_REF_RE.match(f["instr"])
        if m:
            out.append((m.group(2), m.group(1) == "PAGEREF", f))
    return out


def _docx_roots(path: str) -> tuple[bytes, "ET._Element", dict[str, str]]:
    """Raw body XML, body root, style id → lower-case style name"""
    with zipfile.ZipFile(path) as z:
        data = z.read(DOCX_BODY)
        styles = ET.fromstring(z.read(DOCX_STYLES))
    names = {}
    for st in styles.iter(f"{W}style"):
        name = st.find(f"{W}name")
        if name is not None:
            names[st.get(f"{W}styleId")] = name.get(f"{W}val", "").lower()
    return data, ET.fromstring(data), names


def _docx_host(mark):
    """Paragraph holding the bookmark. A bookmark placed between paragraphs belongs to the next paragraph"""
    for a in mark.iterancestors():
        if a.tag == f"{W}p":
            return a
    nxt = mark.getnext()
    while nxt is not None and nxt.tag != f"{W}p":
        nxt = nxt.getnext()
    return nxt


def _docx_kind(para, style_kinds: dict[str, str], styles: dict[str, str]) -> str:
    """Inside a table cell: a band. Otherwise: the role of the paragraph style (heading, table caption, figure caption)"""
    if para is None:
        return OTHER
    text = "".join(t.text or "" for t in para.iter(f"{W}t"))
    if any(a.tag == f"{W}tc" for a in para.iterancestors()):
        return _band_kind(text)
    style = para.find(f"{W}pPr/{W}pStyle")
    return style_kinds.get(styles.get(style.get(f"{W}val"), "") if style is not None else "", OTHER)


def _scan_docx(path: str, style_kinds: dict[str, str]) -> list[TocItem]:
    _, root, styles = _docx_roots(path)
    kinds = {k.lower(): v for k, v in style_kinds.items()}   # Word and LibreOffice save built-in style names with different letter case
    marks: dict[str, TocItem] = {}
    for mark in root.iter(f"{W}bookmarkStart"):
        para = _docx_host(mark)
        text = "".join(t.text or "" for t in para.iter(f"{W}t")) if para is not None else ""
        marks.setdefault(mark.get(f"{W}name"), TocItem(mark.get(f"{W}name"), _docx_kind(para, kinds, styles), text))
    for name, is_page, f in _docx_refs(root):
        if is_page and name in marks:
            marks[name].values.append("".join(t.text or "" for t in f["result"]))
    return [it for it in marks.values() if it.values]


def _static_docx(src: str, out: str, names: set[str]):
    """Removes the fldChar and instrText of PAGEREF and REF fields that target the given bookmarks and keeps the result text. A fldSimple is only unwrapped
    Removes the bookmarkStart of each target bookmark and the bookmarkEnd with the same id"""
    data, root, _ = _docx_roots(src)
    for name, _, f in _docx_refs(root):
        if name not in names:
            continue
        for el in f["parts"]:
            run = el.getparent()
            _drop(el)
            if all(c.tag == f"{W}rPr" for c in run):   # a run that held only field elements
                _drop(run)
        if f["simple"] is not None:
            for child in list(f["simple"]):
                f["simple"].addprevious(child)
            _drop(f["simple"])
    ids = set()
    for mark in list(root.iter(f"{W}bookmarkStart")):
        if mark.get(f"{W}name") in names:
            ids.add(mark.get(f"{W}id"))
            _drop(mark)
    for end in list(root.iter(f"{W}bookmarkEnd")):
        if end.get(f"{W}id") in ids:
            _drop(end)
    _rewrite(src, out, {DOCX_BODY: _serialize(root, data)})


def docx_page_values(path: str) -> dict[str, str]:
    """Bookmark name → PAGEREF result text"""
    _, root, _ = _docx_roots(path)
    return {name: "".join(t.text or "" for t in f["result"]) for name, is_page, f in _docx_refs(root) if is_page}


# ── Lookup copies for page reading (renderer page numbers) ───────────────────
def _hwpx_page_targets(roots: list) -> set[str]:
    """Names of the bookmarks targeted by page references"""
    targets = (_hwpx_target(begin) for root in roots for begin in root.iter(f"{HP}fieldBegin"))
    return {target[0] for target in targets if target and target[1] == "OBJECT_TYPE_PAGE"}


def hwpx_bookmark_places(path: str) -> dict[str, tuple[int, int, bool]]:
    """Name of a bookmark targeted by a page reference → (section index, paragraph index in the section, inside an object).
    The place to match against the items of the page layout output.
    Inside an object tells whether the bookmark sits in a cell paragraph of a table held by the section paragraph (captioned tables and figures, bands)"""
    sections, _ = _hwpx_parts(path)
    roots = [ET.fromstring(data) for data in sections.values()]
    targets = _hwpx_page_targets(roots)
    places = {}
    for si, root in enumerate(roots):
        for pi, top in enumerate(root.findall(f"{HP}p")):
            for mark in top.iter(f"{HP}bookmark"):
                if mark.get("name") in targets:
                    own = next(a for a in mark.iterancestors() if a.tag == f"{HP}p")
                    places.setdefault(mark.get("name"), (si, pi, own is not top))
    return places


def _hwpx_mark_host(mark):
    """Paragraph that takes the marker text. The bookmark paragraph when it has text; otherwise the first paragraph with text,
    in row order, of the table that holds the bookmark.
    Why a paragraph with text: text added to a paragraph without text, or to one that holds only a picture, changes the line height and so the page layout.
    None when no paragraph with text is found (a figure without a source row, for example)"""
    para = next(a for a in mark.iterancestors() if a.tag == f"{HP}p")
    if _hwpx_para_text(para).strip():
        return para
    table = next((a for a in para.iterancestors() if a.tag == f"{HP}tbl"), None)
    rows = table.findall(f"{HP}tr") if table is not None else []
    return next((p for row in rows for p in row.iter(f"{HP}p") if _hwpx_para_text(p).strip()), None)


def _hwpx_add_mark(para, n: int, char_id: str):
    """Puts a marker text run after the last run of the paragraph (before the stored line layout)"""
    run = ET.Element(f"{HP}run", charPrIDRef=char_id)
    ET.SubElement(run, f"{HP}t").text = PROBE_MARK.format(n=n)
    para.findall(f"{HP}run")[-1].addnext(run)


def hwpx_probe_copy(src: str, out: str) -> list[str]:
    """Writes a lookup copy with marker text to out. Returns: names of the bookmarks that got a marker (marker order, numbers from 1).
    The base marker (PROBE_BASE) goes into the last paragraph with text of the front section (cover and TOC), or into the last blank page paragraph when one follows it.
    The page of that paragraph is the page count before the body"""
    sections, _ = _hwpx_parts(src)
    with zipfile.ZipFile(src) as z:
        header_data = z.read(HWPX_HEADER)
    header = ET.fromstring(header_data)
    shapes = header.find(f".//{HH}charProperties")
    tiny = ET.fromstring(ET.tostring(shapes[0]))   # a copy of the first character shape with only the size reduced
    tiny.set("id", str(max(int(shape.get("id")) for shape in shapes) + 1))
    tiny.set("height", PROBE_MARK_HEIGHT)
    shapes.append(tiny)
    shapes.set("itemCnt", str(len(shapes)))
    roots = {part: ET.fromstring(data) for part, data in sections.items()}
    targets = _hwpx_page_targets(list(roots.values()))
    names = []
    for si, root in enumerate(roots.values()):
        # a blank page paragraph (no text, starts with a page break) is a page that binding page alignment puts at the end of the front section. It counts toward the pages before the body
        front_end = [p for p in root.findall(f"{HP}p") if _hwpx_para_text(p).strip() or p.get("pageBreak") == "1"] if si == 0 else []
        if front_end:
            _hwpx_add_mark(front_end[-1], PROBE_BASE, tiny.get("id"))
        for mark in root.iter(f"{HP}bookmark"):
            host = _hwpx_mark_host(mark) if mark.get("name") in targets else None
            if host is not None:
                names.append(mark.get("name"))
                _hwpx_add_mark(host, len(names), tiny.get("id"))
    replaced = {part: _serialize(root, sections[part]) for part, root in roots.items()}
    _rewrite(src, out, {**replaced, HWPX_HEADER: _serialize(header, header_data)})
    return names


def mark_pages(page_texts: list[str]) -> dict[int, int]:
    """Marker number → page where the marker first appears (from 1). page_texts holds the PDF text of each page in page order.
    Why whitespace is removed: PDF text extraction tools put spaces between small characters"""
    pages: dict[int, int] = {}
    for page, text in enumerate(page_texts, 1):
        for m in PROBE_MARK_RE.finditer(re.sub(r"\s+", "", text)):
            pages.setdefault(int(m.group(1)), page)
    return pages


def docx_probe_copy(src: str, out: str) -> list[str]:
    """Writes to out a lookup copy in which the bookmarks targeted by page references are renamed to PROBE_BOOKMARK.
    Returns: the original bookmark names (in order, numbers from 1).
    The base bookmark (PROBE_BASE) goes into the first section break paragraph of the document (the end of the front section).
    The page of that paragraph is the page count before the body.
    Why right after the paragraph properties: LibreOffice does not export a bookmark at the end of that paragraph as a PDF destination"""
    data, root, _ = _docx_roots(src)
    targets = {name for name, is_page, _ in _docx_refs(root) if is_page}
    names = []
    for mark in root.iter(f"{W}bookmarkStart"):
        if mark.get(f"{W}name") in targets:
            names.append(mark.get(f"{W}name"))
            mark.set(f"{W}name", PROBE_BOOKMARK.format(n=len(names)))
    renamed = {old: PROBE_BOOKMARK.format(n=n) for n, old in enumerate(names, 1)}
    for instr in root.iter(f"{W}instrText"):   # page references follow the new names so that no reference error text is printed in the TOC
        m = DOCX_REF_RE.match(instr.text or "")
        if m and m.group(2) in renamed:
            instr.text = instr.text.replace(m.group(2), renamed[m.group(2)], 1)
    front_end = docx_front_end(root)
    if front_end is not None:
        start, end = ET.Element(f"{W}bookmarkStart"), ET.Element(f"{W}bookmarkEnd")
        start.set(f"{W}id", PROBE_BOOKMARK_ID)
        start.set(f"{W}name", PROBE_BOOKMARK.format(n=PROBE_BASE))
        end.set(f"{W}id", PROBE_BOOKMARK_ID)
        front_end.find(f"{W}pPr").addnext(start)
        start.addnext(end)
    _rewrite(src, out, {DOCX_BODY: _serialize(root, data)})
    return names


def docx_front_end(root):
    """End paragraph of the front section: the section break paragraph just before the section that restarts page numbering (the first body section).
    The first section break paragraph of the document when no section restarts page numbering.
    Why page number restart: binding page alignment also splits the cover and the TOC into sections, so the first section break paragraph may not end the front section"""
    breaks = [p for p in root.iter(f"{W}p") if p.find(f"{W}pPr/{W}sectPr") is not None]
    starts = [_restarts_page_number(p.find(f"{W}pPr/{W}sectPr")) for p in breaks]
    if True in starts:
        return breaks[starts.index(True) - 1] if starts.index(True) else None
    if breaks and _restarts_page_number(root.find(f"{W}body/{W}sectPr")):
        return breaks[-1]
    return breaks[0] if breaks else None


def _restarts_page_number(sect) -> bool:
    """Whether the section settings restart page numbering"""
    num = sect.find(f"{W}pgNumType") if sect is not None else None
    return num is not None and num.get(f"{W}start") is not None


def docx_has_odd_sections(path: str) -> bool:
    """Whether the DOCX has a section that starts on an odd page (output of build --binding). A renderer inserts a blank page before such a section"""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read(DOCX_BODY))
    return any(t.get(f"{W}val") == DOCX_ODD_SECTION for t in root.iter(f"{W}type"))


def dest_pages(listing: str) -> dict[int, int]:
    """Lookup bookmark number → page (from 1). listing is the output of the PDF destination list"""
    return {int(m.group(2)): int(m.group(1)) for m in PROBE_DEST_RE.finditer(listing)}


def body_page_numbers(names: list[str], pages: dict[int, int], odd_start: bool = False) -> dict[str, int]:
    """Bookmark name → page number counted from the first page of the body section as 1.
    names are the names returned by a lookup copy, pages maps a number to a page of the whole document.
    Empty when the page of the base number is not found. A name without a page is left out of the result.
    odd_start marks a document whose body starts on an odd page. One more blank page precedes the body when the front section ends on an odd page"""
    front = pages.get(PROBE_BASE)
    if front is None:
        return {}
    if odd_start:
        front += front % 2
    return {name: pages[n] - front for n, name in enumerate(names, 1) if pages.get(n, 0) > front}


# ── Entry points for both formats ──────────────────────────────────────────
def scan(path: str, style_kinds: dict[str, str]) -> list[TocItem]:
    """List of bookmarks targeted by page references (document order). style_kinds: paragraph style name → item kind"""
    return (_scan_docx if is_docx(path) else _scan_hwpx)(path, style_kinds)


def make_static(src: str, out: str, names: set[str]):
    """Writes to out a copy in which the bookmarks named in names and the references to them are turned into plain text"""
    (_static_docx if is_docx(src) else _static_hwpx)(src, out, names)
