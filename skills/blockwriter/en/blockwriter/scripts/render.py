"""Review rendering (HWPX: rhwp or LibreOffice+H2Orestart, DOCX: LibreOffice) and substitute font setup.
Renderers and fonts are not bundled with the skill; installed ones are located and used."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from enum import Enum
from typing import NamedTuple

import config as C
import toc_refs
from config import msg


# ── Renderer lookup ────────────────────────────────────────────────────────
def find_rhwp() -> str | None:
    # Folders where cargo install places executables. They let rhwp installed with cargo be found where PATH lacks these folders
    cargo_bins = [os.path.join(root, "bin") for root in (os.environ.get("CARGO_INSTALL_ROOT"), os.environ.get("CARGO_HOME"),
                                                          os.path.expanduser("~/.cargo")) if root]
    for cand in (os.path.join(C.SCRIPT_DIR, "rhwp", "rhwp"), os.path.join(C.SCRIPT_DIR, "rhwp", "rhwp.exe"),
                 shutil.which("rhwp"), os.path.expanduser("~/.local/bin/rhwp"),
                 *(os.path.join(folder, name) for folder in cargo_bins for name in ("rhwp", "rhwp.exe"))):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def rhwp_supports(rhwp: str, command: str, flag: str | None = None) -> bool:
    """Checks that a command and option exist from the help output. The configured names date from when this script was written, so they are compared with the installed version."""
    res = subprocess.run([rhwp, command, "--help"], capture_output=True, text=True)
    text = res.stdout + res.stderr
    # some versions print the full usage even for unknown commands, so usage text alone cannot decide existence
    unknown = any(m in text.lower() for m in C.RHWP_UNKNOWN_COMMAND_MARKERS)
    if res.returncode != 0 and (unknown or ("Usage" not in text and "사용법" not in text)):
        return False
    return flag is None or flag in text


def find_soffice() -> str | None:
    for cand in (shutil.which("soffice"), shutil.which("libreoffice"),
                 r"C:\Program Files\LibreOffice\program\soffice.exe",
                 "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if cand and os.path.isfile(cand):
            return cand
    return None


def writable_dir(path: str) -> str:
    """Directory for outputs. If the source folder is read-only, uses the current working directory."""
    d = os.path.dirname(os.path.abspath(path))
    return d if os.access(d, os.W_OK) else os.getcwd()


def resolve_engine(engine: str, rhwp_opt: str | None, src: str = "") -> str:
    if src.lower().endswith(".docx"):
        return "soffice"
    if engine == "auto":
        return "rhwp" if (rhwp_opt or find_rhwp()) else ("soffice" if find_soffice() else "")
    return engine


def render_copy(src: str, strip_newnum: bool = False, dest_dir: str | None = None) -> str:
    """Review-only HWPX copy. Contains only substitutions that work around approximate renderer limits; the delivered file is not changed.
    - soft hyphen bullets become hyphens, in both the body and the bullet definitions
    - strip_newnum: remove number-restart controls in the middle of the body (H2Orestart fails on those outside the first paragraph)"""
    # ASCII file name (avoids the H2Orestart locale problem). A unique suffix per name so concurrent renders in one folder do not collide.
    # dest_dir is the folder for review files (render --outdir, or the build TOC check's temporary folder); without it, next to the source
    fd, work = tempfile.mkstemp(prefix="_render_copy_", suffix=".hwpx", dir=dest_dir or writable_dir(src))
    os.close(fd)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(work, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            d = zin.read(it.filename)
            # - the level symbol is in the header.xml bullet definition. Replacing only the body renders without the symbol
            if it.filename == "Contents/header.xml":
                d = re.sub(r'(<hh:bullet\b[^>]*\bchar=")\u00ad(")', rf'\g<1>{C.SOFT_HYPHEN_GLYPH}\g<2>',
                           d.decode("utf-8")).encode("utf-8")
            if it.filename.startswith("Contents/section") and it.filename.endswith(".xml"):
                t = d.decode("utf-8").replace("\u00ad", C.SOFT_HYPHEN_GLYPH)
                if strip_newnum:
                    t = re.sub(r'<hp:run charPrIDRef="\d+"><hp:ctrl><hp:newNum[^>]*/></hp:ctrl></hp:run>', "", t)
                d = t.encode("utf-8")
            if it.filename == "mimetype":
                zout.writestr(zipfile.ZipInfo("mimetype"), d, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(it.filename, d)
    return work


def plain_copy(src: str, dest_dir: str) -> str:
    """A review copy with unchanged content. LibreOffice creates a lock file next to the document it opens, so a copy outside the delivery folder is opened"""
    fd, work = tempfile.mkstemp(prefix="_render_copy_", suffix=os.path.splitext(src)[1], dir=dest_dir)
    os.close(fd)
    shutil.copyfile(src, work)
    return work


def _soffice_pdf(src: str, pdf: str, export: str = C.SOFFICE_PDF_EXPORT) -> str:
    soffice = find_soffice()
    if not soffice:
        sys.exit(msg("err_no_soffice"))
    profile_dir = tempfile.mkdtemp(prefix="lo_profile_")   # a dedicated user profile per render, deleted afterwards
    try:
        return _soffice_convert(soffice, src, pdf, "file://" + profile_dir.replace(os.sep, "/"), export)
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)


def _soffice_convert(soffice: str, src: str, pdf: str, profile: str, export: str = C.SOFFICE_PDF_EXPORT) -> str:
    """Convert to PDF with LibreOffice. LibreOffice recalculates the PAGEREF page references of a DOCX when it exports to PDF.
    export is the export filter with its options (the --convert-to argument)"""
    # a unique suffix per conversion folder so concurrent renders in one folder do not collide; made in the PDF folder so the delivery folder is left alone
    outdir = tempfile.mkdtemp(prefix="_lo_out_", dir=os.path.dirname(os.path.abspath(pdf)))
    try:
        env = {**os.environ, "LANG": os.environ.get("LANG") or "C.UTF-8"}
        cmd = [soffice, f"-env:UserInstallation={profile}", "--headless", "--convert-to", export,
               "--outdir", outdir, src]
        res = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=C.LIBREOFFICE_TIMEOUT)
        made = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + ".pdf")
        if not os.path.exists(made):
            sys.exit(msg("err_soffice_failed", detail=(res.stdout + res.stderr)[-300:]))
        shutil.move(made, pdf)
    finally:
        shutil.rmtree(outdir, ignore_errors=True)
    return "soffice"


def _natural_key(name: str) -> list:
    """Sort key that compares the digits in a file name as numbers. Keeps the page order when page numbers differ in width"""
    return [int(token) if token.isdigit() else token for token in re.split(r"(\d+)", name)]


def rhwp_png_pages(rhwp: str, src: str, outdir: str, dpi: int = C.PNG_MODE_DPI, pages: list[int] | None = None) -> list[str]:
    """Run the page PNG output command of rhwp and return the PNG paths in page order. pages holds the page numbers to draw (from 1, ascending); None draws every page"""
    cmd = [rhwp, C.RHWP_PNG_COMMAND, src, "-o", outdir]
    if rhwp_supports(rhwp, C.RHWP_PNG_COMMAND, C.RHWP_PNG_DPI_FLAG):
        cmd += [C.RHWP_PNG_DPI_FLAG, str(dpi)]
    for page in pages or []:
        cmd += [C.RHWP_PNG_PAGE_FLAG, str(page - 1)]
    if os.path.isdir(C.USER_FONT_DIR) and rhwp_supports(rhwp, C.RHWP_PNG_COMMAND, C.RHWP_FONT_PATH_FLAG):
        cmd += [C.RHWP_FONT_PATH_FLAG, C.USER_FONT_DIR]
    if rhwp_supports(rhwp, C.RHWP_PNG_COMMAND, C.RHWP_PNG_JSON_FLAG):
        cmd.append(C.RHWP_PNG_JSON_FLAG)
    res = subprocess.run(cmd, capture_output=True, text=True)
    pages = sorted((os.path.join(outdir, f) for f in os.listdir(outdir) if f.lower().endswith(".png")),
                   key=lambda path: _natural_key(os.path.basename(path)))
    if res.returncode != 0 or not pages:
        sys.exit(msg("err_rhwp_png_failed", detail=(res.stderr or res.stdout)[-400:]))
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
        sys.exit(msg("err_no_pillow"))
    dpi = float(C.PNG_MODE_DPI)
    for index, path in enumerate(pages):
        with Image.open(path) as im:
            dpi = float(im.info.get("dpi", (dpi,))[0] or dpi)
            rgba = im.convert("RGBA")
        sheet = Image.new("RGB", rgba.size, "white")   # fill the transparent background with white paper. JPEG storage in a PDF cannot hold transparency
        sheet.paste(rgba, mask=rgba.getchannel("A"))
        # Why: append page by page to the file so that a long document uses the memory of one page
        sheet.save(pdf, "PDF", append=index > 0, resolution=dpi, quality=C.PNG_MODE_JPEG_QUALITY)


def to_pdf(src: str, pdf: str, engine: str, rhwp_opt: str | None, png_mode: bool = False) -> str:
    """Document to PDF. Returns the engine name used. png_mode writes, on the rhwp route, a PDF that holds the page PNG output in page order."""
    engine = resolve_engine(engine, rhwp_opt, src)
    if engine == "rhwp":
        rhwp = rhwp_opt or find_rhwp()
        if not rhwp:
            sys.exit(msg("err_no_rhwp"))
        if png_mode:
            png_dir = tempfile.mkdtemp(prefix="rhwp-png-")
            try:
                png_pages_to_pdf(rhwp_png_pages(rhwp, src, png_dir), pdf)
            finally:
                shutil.rmtree(png_dir, ignore_errors=True)
            return C.ENGINE_RHWP_PNG
        if not rhwp_supports(rhwp, C.RHWP_PDF_COMMAND):
            sys.exit(msg("err_rhwp_command", cmd=C.RHWP_PDF_COMMAND))
        cmd = [rhwp, C.RHWP_PDF_COMMAND, src, "-o", pdf]
        if os.path.isdir(C.USER_FONT_DIR) and rhwp_supports(rhwp, C.RHWP_PDF_COMMAND, C.RHWP_FONT_PATH_FLAG):
            cmd += [C.RHWP_FONT_PATH_FLAG, C.USER_FONT_DIR]
        if rhwp_supports(rhwp, C.RHWP_PDF_COMMAND, C.RHWP_PDF_OUTLINE_FLAG):
            cmd.append(C.RHWP_PDF_OUTLINE_FLAG)
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(pdf):
            sys.exit(msg("err_rhwp_failed", detail=(res.stderr or res.stdout)[-400:]))
        return C.ENGINE_RHWP
    if engine == "soffice":
        _soffice_pdf(src, pdf)
        return "soffice" if src.lower().endswith(".docx") else "soffice(H2Orestart)"
    sys.exit(msg("err_no_renderer"))


def page_pngs(folder: str) -> list[str]:
    """Names of the page PNG files that render creates (p-N.png)"""
    return [f for f in os.listdir(folder) if re.fullmatch(r"p-\d+\.png", f)]


def render(src: str, outdir: str | None, dpi: int, engine: str, rhwp_opt: str | None, keep_soft_hyphen: bool,
           png_mode: bool = False, pages: str | None = None, changed: bool = False):
    """Renders the document to a PDF and page PNGs. With pages (a page range) or changed (changed pages) only the PNGs of the target pages are written.
    Why the page layout is that of the whole document: computing the layout is short and drawing the pages is long, so drawing fewer pages keeps the line breaks and page boundaries of a whole render"""
    engine = resolve_engine(engine, rhwp_opt, src)
    is_hwpx = src.lower().endswith(".hwpx")
    base = os.path.splitext(os.path.basename(src))[0]
    stem = os.path.join(writable_dir(src), base)
    # with --outdir, the PDF and the review copy go in that folder too, so rendering a document in the delivery folder does not mix review files into it
    copy_dir = outdir
    pdf = os.path.join(outdir, base + ".pdf") if outdir else stem + ".pdf"
    outdir = outdir or stem + "_pages"
    os.makedirs(outdir, exist_ok=True)
    wanted = parse_pages(pages) if pages else None   # page numbers to draw. None draws every page
    partial = wanted is not None or changed
    if is_hwpx and not keep_soft_hyphen:
        work = render_copy(src, strip_newnum=(engine == "soffice"), dest_dir=copy_dir)
    else:
        work = plain_copy(src, copy_dir) if copy_dir else src
    notices, starts, fresh, total, pdf_made = [], [], [], None, True
    try:
        if png_mode and not (is_hwpx and engine == C.ENGINE_RHWP):
            print(msg("warn_png_mode_engine", engine=engine or "-"))
        rhwp = (rhwp_opt or find_rhwp()) if is_hwpx and engine == C.ENGINE_RHWP else None
        layout = rhwp_layout(work, rhwp) if rhwp else None
        signatures = page_signatures(work, layout) if layout is not None else None
        drawn = load_drawn(outdir)
        if signatures is not None:
            total = len(signatures)
            fresh = [number for number, signature in enumerate(signatures, 1) if signature not in drawn]
            wanted = pages_in_document(wanted, total)
        if changed and signatures is None:
            print(msg("info_changed_unsupported"))
        elif changed:
            wanted = sorted(set(wanted) & set(fresh))
        # route that draws straight from the page PNG output: page ranges and changed pages of an rhwp render whose page count is known
        direct = bool(partial and signatures is not None and rhwp_supports(rhwp, C.RHWP_PNG_COMMAND, C.RHWP_PNG_PAGE_FLAG))
        if direct or (partial and wanted == []):
            used, pdf_made = engine, False
            clear_page_pngs(outdir)
            if wanted:
                draw_rhwp_pages(rhwp, work, outdir, dpi, wanted, total)
        else:
            if partial and not shutil.which("pdftoppm"):
                sys.exit(msg("err_pages_no_png"))
            used = to_pdf(work, pdf, engine, rhwp_opt, png_mode=png_mode and is_hwpx)
            clear_page_pngs(outdir)
            if partial and wanted is None:   # a render with --changed alone on a route with an unknown page count: every page is written
                subprocess.run(["pdftoppm", "-png", "-r", str(dpi), pdf, os.path.join(outdir, "p")], check=True)
                total = len(page_pngs(outdir))
                wanted = list(range(1, total + 1))
            elif partial:
                total = total or pdf_page_count(pdf)
                wanted = pages_in_document(wanted, total)
                for first, last in page_runs(wanted):
                    subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", str(first), "-l", str(last), pdf,
                                    os.path.join(outdir, "p")], check=True)
            elif shutil.which("pdftoppm"):
                subprocess.run(["pdftoppm", "-png", "-r", str(dpi), pdf, os.path.join(outdir, "p")], check=True)
        if layout is not None:
            notices = table_break_warnings(work, layout) + page_end_title_warnings(work, layout)
            starts = part_start_pages(work, layout)
        elif rhwp:
            notices = [(None, msg("info_table_break_skipped", cmd=C.RHWP_PAGES_COMMAND)),
                       (None, msg("info_page_end_title_skipped", cmd=C.RHWP_PAGES_COMMAND))]
    finally:   # remove the review copy even when rendering fails
        if work != src and os.path.exists(work):
            os.remove(work)
    if not partial:
        if shutil.which("pdftoppm"):
            print(msg("render_ok", engine=used, pdf=pdf, outdir=outdir, n=len(page_pngs(outdir))))
        else:
            print(msg("render_pdf_only", engine=used, pdf=pdf))
    elif wanted:
        print(msg("render_pages_ok", engine=used, outdir=outdir, n=len(page_pngs(outdir)), pages=page_list(wanted),
                  total=total or "?", pdf=pdf if pdf_made else msg("render_pages_no_pdf")))
    else:
        print(msg("render_pages_none", engine=used, total=total or "?"))
    if len(starts) > 1:
        print(msg("info_page_starts", pages=", ".join(map(str, starts))))
    if signatures is not None:
        if drawn:   # in the first render of this folder every page is new, so nothing is reported
            print(msg("info_fresh_pages", n=len(fresh), pages=page_list(fresh)) if fresh else msg("info_fresh_none"))
        if page_pngs(outdir):   # only pages drawn as page PNGs are recorded. A render that made only a PDF has no page PNG to view
            save_drawn(outdir, drawn | {signatures[page - 1] for page in (wanted if partial else range(1, total + 1))})
    shown = set(wanted) if partial else None   # a page range render prints only the notices of the pages drawn
    hidden = sum(1 for page, _ in notices if shown is not None and page is not None and page not in shown)
    for page, line in notices:
        if shown is None or page is None or page in shown:
            print(line)
    if hidden:
        print(msg("info_warn_elsewhere", n=hidden))


def clear_page_pngs(outdir: str):
    """Removes only page PNGs from the previous render; the PDF and other files in the folder stay"""
    for name in page_pngs(outdir):
        os.remove(os.path.join(outdir, name))


# ── Page range render and changed-page render ──────────────────────────────
def parse_pages(spec: str) -> list[int]:
    """Turns a page range value (`41-60,75`) into ascending page numbers"""
    pages: set[int] = set()
    for token in spec.split(","):
        m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?", token)
        first, last = (int(m.group(1)), int(m.group(2) or m.group(1))) if m else (0, 0)
        if not 1 <= first <= last:
            sys.exit(msg("err_pages_spec", spec=spec))
        pages.update(range(first, last + 1))
    return sorted(pages)


def pages_in_document(wanted: list[int] | None, total: int | None) -> list[int] | None:
    """The pages to draw that are in the document. Pages outside the document are reported and left out. Without a page range (wanted None) every page. Left as is when the page count is unknown (total None)"""
    if wanted is None:
        return list(range(1, total + 1)) if total is not None else None
    outside = [page for page in wanted if total is not None and page > total]
    if outside:
        print(msg("warn_pages_outside", pages=page_list(outside), total=total))
    return [page for page in wanted if page not in set(outside)]


def page_runs(pages: list[int]) -> list[tuple[int, int]]:
    """Groups ascending page numbers into consecutive runs (first page, last page)"""
    runs: list[tuple[int, int]] = []
    for page in pages:
        if runs and page == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], page)
        else:
            runs.append((page, page))
    return runs


def page_list(pages: list[int]) -> str:
    """How a list of page numbers is shown (for example 41-43, 47)"""
    return ", ".join(str(first) if first == last else f"{first}-{last}" for first, last in page_runs(pages))


def pdf_page_count(pdf: str) -> int | None:
    """Page count of a PDF. None when the lookup command is missing or its output cannot be read"""
    command = shutil.which(C.PAGE_COUNT_COMMAND[0])
    if not command:
        return None
    found = re.search(r"^Pages:\s*(\d+)", subprocess.run([command, *C.PAGE_COUNT_COMMAND[1:], pdf],
                                                        capture_output=True, text=True).stdout, re.M)
    return int(found.group(1)) if found else None


def draw_rhwp_pages(rhwp: str, src: str, outdir: str, dpi: int, pages: list[int], total: int):
    """Draws the given pages with the page PNG output of rhwp and saves them under the names of a whole render (p-N.png).
    Why not through a PDF: the PDF output draws the whole document, so its time grows with the page count"""
    png_dir = tempfile.mkdtemp(prefix="rhwp-png-", dir=outdir)
    try:
        made = rhwp_png_pages(rhwp, src, png_dir, dpi, None if len(pages) == total else pages)
        if len(made) != len(pages):
            sys.exit(msg("err_rhwp_png_failed", detail=f"{len(made)} != {len(pages)}"))
        for page, path in zip(pages, made):
            shutil.move(path, os.path.join(outdir, f"p-{page:0{len(str(total))}d}.png"))
    finally:
        shutil.rmtree(png_dir, ignore_errors=True)


def rhwp_layout(path: str, rhwp: str) -> list[dict] | None:
    """The page list read from the page layout output of rhwp. None when the command is missing or its output cannot be read"""
    if not rhwp_supports(rhwp, C.RHWP_PAGES_COMMAND, C.RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, C.RHWP_PAGES_COMMAND, path, C.RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    try:
        pages = json.loads(res.stdout)["pages"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return None
    return pages if isinstance(pages, list) else None


def page_signatures(path: str, layout: list[dict]) -> list[str] | None:
    """Page signatures made from the text, shapes (character shapes, paragraph shapes, object and cell sizes) and layout values (line count, height, table row range) of the items on each page.
    None when the page layout output has another format.
    Why page numbers and paragraph indexes are left out: a page with the same text and layout keeps its signature when the parts before it change length and push it to another page.
    Pages of a partial build and pages of a whole-document build are compared by the same rule"""
    paras = body_paragraphs(path)
    signatures = []
    try:
        for page in layout:
            columns = []
            for column in page["columns"]:
                items = []
                for item in column["items"]:
                    para = paras.get((page["section"], item["paraIndex"]), UNKNOWN_PARAGRAPH)
                    kept = {key: value for key, value in item.items() if key not in C.PAGE_SIGNATURE_SKIP_KEYS}
                    items.append({**kept, "text": para.text, "form": para.form})
                columns.append({"usedHeight": column.get("usedHeight"), "items": items})
            packed = json.dumps(columns, ensure_ascii=False, sort_keys=True)
            signatures.append(hashlib.sha256(packed.encode("utf-8")).hexdigest()[:C.PAGE_SIGNATURE_CHARS])
    except (KeyError, TypeError):
        return None
    return signatures


def part_start_pages(path: str, layout: list[dict]) -> list[int]:
    """First page numbers of the parts that start on a new page: the first page of a section and the page where a paragraph with a page break set by the manuscript first appears"""
    paras = body_paragraphs(path)
    starts, seen, section = [], set(), None
    try:
        for page in layout:
            items = [item for column in page["columns"] for item in column["items"] if not item.get("isEndnote")]
            first = (page["section"], items[0]["paraIndex"]) if items else None
            forced = first is not None and first not in seen and paras.get(first, UNKNOWN_PARAGRAPH).forced_break
            if page["section"] != section or forced:
                starts.append(page["pageIndex"] + 1)
            section = page["section"]
            seen.update((page["section"], item["paraIndex"]) for item in items)
    except (KeyError, TypeError):
        return []
    return starts


def load_drawn(outdir: str) -> set[str]:
    """Signatures of the pages drawn before in this folder. An empty set when there is no record or it cannot be read"""
    try:
        with open(os.path.join(outdir, C.RENDER_RECORD_FILE), encoding="utf-8") as fh:
            return set(json.load(fh)["signatures"])
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def save_drawn(outdir: str, signatures: set[str]):
    with open(os.path.join(outdir, C.RENDER_RECORD_FILE), "w", encoding="utf-8") as fh:
        json.dump({"signatures": sorted(signatures)}, fh)


# ── Row placement check of split tables ────────────────────────────────────
HWPX_NS = {"hp": "http://www.hancom.co.kr/hwpml/2011/paragraph", "hh": "http://www.hancom.co.kr/hwpml/2011/head"}
BORDER_TAGS = tuple(f"{{{HWPX_NS['hh']}}}{side}Border" for side in ("left", "right", "top", "bottom"))


def table_row_groups(path: str) -> dict[tuple[int, int], tuple[int, int, int, str]]:
    """For each table of the document: (section index, paragraph index) → the value of row_groups"""
    groups = {}
    with zipfile.ZipFile(path) as z:
        fills = ET.fromstring(z.read("Contents/header.xml")).iter(f"{{{HWPX_NS['hh']}}}borderFill")
        borderless = {bf.get("id") for bf in fills
                      if [b.get("type") for b in bf if b.tag in BORDER_TAGS] == ["NONE"] * len(BORDER_TAGS)}
        sections = sorted((n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
                          key=lambda n: int(re.search(r"\d+", n).group()))
        for si, name in enumerate(sections):
            for pi, para in enumerate(ET.fromstring(z.read(name)).findall("hp:p", HWPX_NS)):
                tbl = para.find("hp:run/hp:tbl", HWPX_NS)
                if tbl is not None:
                    groups[(si, pi)] = row_groups(tbl, borderless)
    return groups


def row_groups(tbl, borderless: set[str]) -> tuple[int, int, int, str]:
    """(row count, index of the first body row, index of the first source row, caption text) of a table.
    A unit row or a source row is a row made of one merged cell without borders, and a header row is a row made of header cells only"""
    rows = [row.findall("hp:tc", HWPX_NS) for row in tbl.findall("hp:tr", HWPX_NS)]
    spans = [cells[0].find("hp:cellSpan", HWPX_NS) if len(cells) == 1 else None for cells in rows]
    clear = [span is not None and span.get("colSpan") == tbl.get("colCnt") and cells[0].get("borderFillIDRef") in borderless
             for cells, span in zip(rows, spans)]
    head = [all(tc.get("header") == "1" for tc in cells) for cells in rows]
    first_body = next((i for i in range(len(rows)) if not (clear[i] or head[i])), len(rows))
    first_source = len(rows)
    while first_source > first_body and clear[first_source - 1]:
        first_source -= 1
    return len(rows), first_body, first_source, caption_text(tbl)


def caption_text(tbl) -> str:
    """Caption text of a table. The caption number is the value stored in the automatic number field"""
    text, number = f"{{{HWPX_NS['hp']}}}t", f"{{{HWPX_NS['hp']}}}autoNum"
    caption = tbl.find("hp:caption", HWPX_NS)
    if caption is None:
        return ""
    return "".join(el.get("num", "") if el.tag == number else el.text or ""
                   for el in caption.iter() if el.tag in (text, number))


# ── Page reading for the same-page footnote cleanup ────────────────────────────────────────────────
def hwpx_paragraph_pages(path: str, rhwp: str) -> dict[tuple[int, int], list[int]] | None:
    """(section index, paragraph index) → page indexes the paragraph is placed on (ascending). Based on the rhwp page layout. None when the page layout output cannot be read"""
    if not rhwp_supports(rhwp, C.RHWP_PAGES_COMMAND, C.RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, C.RHWP_PAGES_COMMAND, path, C.RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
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
    Why the XML is compared with the page layout output: page boundaries are a result of the layout engine and are not in the XML the typesetter writes"""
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


def docx_note_pages(path: str, count: int) -> list[int | None] | None:
    """Page of the bookmark of each citation index (0 up to count) in a DOCX that holds the page-reading bookmarks. None for a citation whose bookmark was not found.
    LibreOffice exports the bookmarks as PDF destinations and poppler lists the page of each destination. None instead of the list when the conversion or the listing is not possible"""
    lister = shutil.which(C.PDF_DESTS_COMMAND[0])
    if not find_soffice() or not lister:
        return None
    work = tempfile.mkdtemp(prefix="note_pages_")
    try:
        pdf = os.path.join(work, "probe.pdf")
        try:
            _soffice_pdf(path, pdf, C.SOFFICE_PDF_EXPORT_DESTS)
        except SystemExit:   # a failed conversion is returned as unreadable pages so typesetting goes on without the cleanup
            return None
        listing = subprocess.run([lister, *C.PDF_DESTS_COMMAND[1:], pdf], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    name = re.escape(C.DOCX_NOTE_PROBE_BOOKMARK.format(n="0")).replace("0", r"(\d+)")
    found = {int(m.group(2)): int(m.group(1)) for m in re.finditer(rf'^\s*(\d+)\s.*"{name}"\s*$', listing, re.M)}
    if count and not found:   # a version without the destination export or the destination listing
        return None
    return [found.get(index) for index in range(count)]


# ── Page lookup of the TOC page number method (build --toc-pages rhwp|soffice) ───
FRONT_SECTION = 0   # index of the front section that holds the cover and the TOC. In a document with a TOC the body starts in the next section


def toc_pages(path: str, engine: str) -> tuple[dict[str, int] | None, str]:
    """TOC bookmark name → page number counted from the first page of the body section as 1, read from a document typeset with the bookmark method.
    None when no lookup means is available. The second value is the reason to report when the pages could not be read.
    engine is rhwp or soffice; a DOCX supports soffice only"""
    if path.lower().endswith(".docx"):
        return docx_toc_pages(path), msg("why_no_docx_pages")
    if engine == "rhwp":
        return hwpx_toc_pages_rhwp(path), msg("why_no_rhwp_pages", cmd=C.RHWP_PAGES_COMMAND)
    return hwpx_toc_pages_soffice(path), msg("why_no_hwpx_marks")


def hwpx_toc_pages_rhwp(path: str) -> dict[str, int] | None:
    """Reads the pages of the bookmarks from the rhwp page layout output. A bookmark in paragraph text uses the first page of a line item,
    a bookmark inside a table the first page of an object item.
    Why item kinds are told apart: a paragraph that holds only an object can leave a line item on the previous page when the object moves to the next page.
    The page count before the body is the number of pages in the first section (cover and TOC)"""
    rhwp = find_rhwp()
    if not rhwp or not rhwp_supports(rhwp, C.RHWP_PAGES_COMMAND, C.RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, C.RHWP_PAGES_COMMAND, path, C.RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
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
    """Converts a lookup copy with marker text to PDF with LibreOffice (H2Orestart) and reads the pages of the markers from the PDF text.
    Why marker text: H2Orestart does not carry HWPX bookmarks into the PDF"""
    reader = shutil.which(C.PDF_TEXT_COMMAND[0])
    if not find_soffice() or not reader:
        return None
    work = tempfile.mkdtemp(prefix="toc_pages_")
    try:
        probe, pdf = os.path.join(work, "probe.hwpx"), os.path.join(work, "probe.pdf")
        names = toc_refs.hwpx_probe_copy(path, probe)
        try:
            _soffice_pdf(render_copy(probe, strip_newnum=True, dest_dir=work), pdf)
        except SystemExit:   # a failed conversion is returned as unreadable so that typesetting goes on with the bookmark method
            return None
        text = subprocess.run([reader, *C.PDF_TEXT_COMMAND[1:], pdf, "-"], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return toc_refs.body_page_numbers(names, toc_refs.mark_pages(text.split(C.PDF_PAGE_SEPARATOR)))


def docx_toc_pages(path: str) -> dict[str, int] | None:
    """Converts a lookup copy with renamed bookmarks to PDF with LibreOffice and reads the pages of the bookmarks from the PDF destinations.
    None for versions that support neither the destination export nor the destination listing"""
    lister = shutil.which(C.PDF_DESTS_COMMAND[0])
    if not find_soffice() or not lister:
        return None
    work = tempfile.mkdtemp(prefix="toc_pages_")
    try:
        probe, pdf = os.path.join(work, "probe.docx"), os.path.join(work, "probe.pdf")
        names = toc_refs.docx_probe_copy(path, probe)
        try:
            _soffice_pdf(probe, pdf, C.SOFFICE_PDF_EXPORT_DESTS)
        except SystemExit:   # a failed conversion is returned as unreadable so that typesetting goes on with the bookmark method
            return None
        listing = subprocess.run([lister, *C.PDF_DESTS_COMMAND[1:], pdf], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    pages = toc_refs.dest_pages(listing)
    return toc_refs.body_page_numbers(names, pages) if pages else None


def table_break_warnings(path: str, layout: list[dict]) -> list[tuple[int | None, str]]:
    """(page number, line) pairs that report, for tables split at a page boundary, the pages that hold only the unit row and header rows or only source rows without a body row. Based on the page layout of rhwp (layout).
    Why: HWPX has no property that keeps a row on the page of the next row, so typesetting cannot prevent this and only the render result shows it"""
    groups = table_row_groups(path)
    lines = []
    try:
        for page in layout:
            for column in page["columns"]:
                for item in column["items"]:
                    n_rows, first_body, first_source, title = groups.get((page["section"], item["paraIndex"]), (0, 0, 0, ""))
                    if item["kind"] != "partialTable" or n_rows != item["table"]["rowCount"]:
                        continue   # tables that are not split and tables not found in the document structure are outside the check
                    number = page["pageIndex"] + 1
                    if item["endRow"] <= first_body:
                        lines.append((number, msg("warn_table_break_head", page=number, title=title)))
                    elif item["startRow"] >= first_source:
                        lines.append((number, msg("warn_table_break_source", page=number, title=title)))
    except (KeyError, TypeError):
        return [(None, msg("info_table_break_skipped", cmd=C.RHWP_PAGES_COMMAND))]
    return lines


# ── Page-end heading check ─────────────────────────────────────────────────
PARA_TAG = f"{{{HWPX_NS['hp']}}}p"
# Elements in a paragraph run that are not objects (text, section settings, control marks). Any other element is an object such as a table or a figure
NON_OBJECT_RUN_TAGS = tuple(f"{{{HWPX_NS['hp']}}}{name}" for name in ("t", "secPr", "ctrl"))
# Item kinds in the rhwp page layout output that stand for lines of a paragraph. Any other kind (table, partialTable and so on) is the place of an object
PAGE_ITEM_FULL_PARAGRAPH = "fullParagraph"
PAGE_ITEM_PARAGRAPH_KINDS = (PAGE_ITEM_FULL_PARAGRAPH, "partialParagraph")


class BodyParagraph(NamedTuple):
    """Values the page-end heading check reads from a body paragraph"""
    keep_next: bool    # the keep-with-next setting
    forced_break: bool   # a page break or a column break set by the manuscript
    own_text: str      # text of the paragraph itself (without the text inside objects the paragraph holds)
    has_object: bool   # the paragraph holds an object such as a table or a figure
    text: str          # text including the text inside objects
    form: str          # digest of the contents of the character and paragraph shapes used in the paragraph and of the object and cell sizes (used in the page signature)


UNKNOWN_PARAGRAPH = BodyParagraph(False, False, "?", False, "", "")   # an item not found in the document structure counts as body text
# Size elements that go into the page signature: object size, cell size, cell span
SIZE_TAGS = tuple(f"{{{HWPX_NS['hp']}}}{name}" for name in ("sz", "cellSz", "cellSpan"))


def run_text(para) -> str:
    """Text in the runs of the paragraph itself"""
    return "".join("".join(t.itertext()) for t in para.findall("hp:run/hp:t", HWPX_NS)).strip()


def shape_contents(header, tag: str) -> dict[str, str]:
    """Character shape or paragraph shape id → the contents of its definition without the id.
    Why compare by contents: ids can differ between builds, and an adjustment that keeps the line count, such as character width or spacing, shows only in the contents of the shape"""
    contents = {}
    for shape in header.iter(f"{{{HWPX_NS['hh']}}}{tag}"):
        ident = shape.attrib.pop("id", None)
        contents[ident] = ET.tostring(shape, encoding="unicode")
    return contents


def paragraph_form(para, char_shapes: dict[str, str], para_shapes: dict[str, str]) -> str:
    """Hash that digests, in document order, the character shapes, paragraph shapes and size values used in the paragraph and in the objects it holds"""
    used = []
    for el in para.iter():
        # only elements that refer to a shape count. An element unrelated to shapes, such as a bookmark, does not change the signature
        if el.get("paraPrIDRef") is not None:
            used.append(para_shapes.get(el.get("paraPrIDRef"), ""))
        if el.get("charPrIDRef") is not None:
            used.append(char_shapes.get(el.get("charPrIDRef"), ""))
        if el.tag in SIZE_TAGS:
            used.append(repr(sorted(el.attrib.items())))
    return hashlib.sha256("\n".join(used).encode("utf-8")).hexdigest()[:C.PAGE_SIGNATURE_CHARS]


def body_paragraphs(path: str) -> dict[tuple[int, int], BodyParagraph]:
    """For each body paragraph of the document: (section index, paragraph index) → BodyParagraph"""
    paras = {}
    with zipfile.ZipFile(path) as z:
        keep = set()
        header = ET.fromstring(z.read("Contents/header.xml"))
        for para_pr in header.iter(f"{{{HWPX_NS['hh']}}}paraPr"):
            setting = para_pr.find(".//hh:breakSetting", HWPX_NS)
            if setting is not None and setting.get("keepWithNext") == "1":
                keep.add(para_pr.get("id"))
        char_shapes, para_shapes = shape_contents(header, "charPr"), shape_contents(header, "paraPr")
        sections = sorted((n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
                          key=lambda n: int(re.search(r"\d+", n).group()))
        for si, name in enumerate(sections):
            for pi, para in enumerate(ET.fromstring(z.read(name)).findall("hp:p", HWPX_NS)):
                has_object = any(child.tag not in NON_OBJECT_RUN_TAGS for run in para.findall("hp:run", HWPX_NS) for child in run)
                # for a heading held in a table, the text of the cell paragraphs is joined with spaces and used in the report line
                text = " ".join(part for part in (run_text(inner) for inner in para.iter(PARA_TAG)) if part)
                paras[(si, pi)] = BodyParagraph(para.get("paraPrIDRef") in keep, "1" in (para.get("pageBreak"), para.get("columnBreak")),
                                                run_text(para), has_object, text, paragraph_form(para, char_shapes, para_shapes))
    return paras


def drawn_here(item: dict, para: BodyParagraph) -> bool:
    """Whether a page layout item draws text or an object on its page.
    An empty paragraph draws nothing. A split line item of a paragraph that holds only an object marks the place of a paragraph whose object is on another page"""
    if item["kind"] not in PAGE_ITEM_PARAGRAPH_KINDS or para.own_text:
        return True
    return para.has_object and item["kind"] == PAGE_ITEM_FULL_PARAGRAPH


def page_end_title_warnings(path: str, layout: list[dict]) -> list[tuple[int | None, str]]:
    """(page number, line) pairs that report the pages where paragraphs with the keep-with-next setting (headings, □ lines, summary box titles) sit at the end of the page and the content below starts on the next page.
    Based on the page layout of rhwp (layout).
    Why: the review renderer may leave this setting out of its page layout, and the setting alone cannot prevent a layout where an empty paragraph without the setting sits between a heading and an object"""
    paras = body_paragraphs(path)
    lines = []
    try:
        # items placed in each column of each page. Footnote and endnote items are not body layout and are left out
        frames = [(page, [item for item in column["items"] if not item.get("isEndnote")])
                  for page in layout for column in page["columns"]]
        last_frame = {(page["section"], item["paraIndex"]): fi for fi, (page, items) in enumerate(frames) for item in items}
        for fi, ((page, items), (next_page, next_items)) in enumerate(zip(frames, frames[1:])):
            if not next_items or next_page["section"] != page["section"]:
                continue   # the last page of a section has no content below and is left out
            section = page["section"]
            titles = []   # heading items that run upward from the end of the page (lowest heading first)
            for item in reversed(items):
                para = paras.get((section, item["paraIndex"]), UNKNOWN_PARAGRAPH)
                if not drawn_here(item, para):
                    continue
                if not para.keep_next or last_frame[(section, item["paraIndex"])] != fi:
                    break   # stop at body text or at a paragraph that continues on the next page
                titles.append(item)
            if not titles:
                continue
            after_titles = range(titles[0]["paraIndex"] + 1, next_items[0]["paraIndex"] + 1)
            if any(paras.get((section, pi), UNKNOWN_PARAGRAPH).forced_break for pi in after_titles):
                continue   # a page that ends at a page break set by the manuscript is left out
            shown = [(item.get("textPreview") or paras[(section, item["paraIndex"])].text).strip()[:C.PAGE_END_TITLE_CHARS]
                     for item in reversed(titles)]
            number = page["pageIndex"] + 1
            lines.append((number, msg("warn_page_end_title", page=number, titles=", ".join(f"'{title}'" for title in shown))))
    except (KeyError, TypeError):
        return [(None, msg("info_page_end_title_skipped", cmd=C.RHWP_PAGES_COMMAND))]
    return lines


def rhwp_verify(path: str, expect: str) -> bool | None:
    """Expectation check. True if passed, False on a mismatch or unreadable output, None if not checked"""
    rhwp = find_rhwp()
    if not (rhwp and expect):
        return None
    if not rhwp_supports(rhwp, C.RHWP_VERIFY_COMMAND):
        print(msg("warn_verify_missing", cmd=C.RHWP_VERIFY_COMMAND))
        return None
    res = subprocess.run([rhwp, C.RHWP_VERIFY_COMMAND, path, "--json"] + shlex.split(expect), capture_output=True, text=True)
    try:
        d = json.loads(res.stdout)
        items = [(e["kind"], e.get("actual"), e["pass"]) for e in d["expectations"]]
    except (json.JSONDecodeError, KeyError):
        print(msg("verify_parse_fail", out=(res.stdout[:200], res.stderr[:200])))
        return False
    print(msg("verify_result", verdict=d.get("verdict"), items=items))
    return all(ok for _, _, ok in items)


# ── Fonts ──────────────────────────────────────────────────────────────────
def installed_families() -> set[str] | None:
    if not shutil.which("fc-list"):
        return None
    out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
    return {f.strip() for line in out.splitlines() for f in line.split(",")}


def ksx1001_hanja() -> list[int]:
    """Code points of the 4,620 unified ideographs among the KS X 1001 Hanja"""
    first, last = C.CJK_UNIFIED_RANGE
    code_points = set()
    for lead in C.KSX1001_HANJA_LEAD:
        for trail in C.KSX1001_HANJA_TRAIL:
            ch = bytes((lead, trail)).decode("euc_kr", errors="ignore")
            if ch and first <= ord(ch) <= last:
                code_points.add(ord(ch))
    return sorted(code_points)


class FontLookup(Enum):
    """How installed fonts are looked up"""
    FONTCONFIG = "fontconfig"   # systems with fontconfig, such as Linux
    FOLDERS = "folders"         # Windows and macOS without fontconfig: search the OS font folders by the name table
    NONE = "none"               # cannot look up (no fontTools, or an OS without folder information)


def font_lookup() -> FontLookup:
    if shutil.which("fc-match"):
        return FontLookup.FONTCONFIG
    if sys.platform in C.FONT_DIRS and importlib.util.find_spec("fontTools") is not None:
        return FontLookup.FOLDERS
    return FontLookup.NONE


def fontconfig_file(face: str) -> tuple[str, int] | None:
    """The file and font index fontconfig uses for face. fc-match returns a substitute even for a missing name, so the family name is compared."""
    escaped = re.sub(r"([\\\-:,])", r"\\\1", face)   # special characters of fontconfig patterns
    out = subprocess.run(["fc-match", "-f", "%{family}\n%{file}\n%{index}", escaped],
                         capture_output=True, text=True).stdout.split("\n")
    if len(out) < 3 or face not in (name.strip() for name in out[0].split(",")):
        return None
    return out[1], int(out[2] or 0)


def folder_file(face: str, dirs: list[str]) -> tuple[str, int] | None:
    """The file and font index whose family name is face in the font folders. The regular-weight file is preferred."""
    from fontTools.ttLib import TTCollection, TTFont, TTLibError
    found = []
    for folder in (os.path.expanduser(os.path.expandvars(d)) for d in dirs):
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if not name.lower().endswith(C.FONT_FILE_EXTS):
                continue
            path = os.path.join(folder, name)
            try:
                fonts = TTCollection(path, lazy=True).fonts if name.lower().endswith(".ttc") else [TTFont(path, lazy=True)]
                for index, font in enumerate(fonts):
                    families = {r.toUnicode(errors="ignore") for r in font["name"].names if r.nameID in (1, 16)}
                    if face in families:
                        found.append((font["OS/2"].usWeightClass != C.REGULAR_WEIGHT, path, index))
            except (OSError, TTLibError, KeyError):   # skip files that cannot be read or have no name table
                continue
    return min(found)[1:] if found else None


def has_ksx1001_hanja(path: str, index: int) -> bool | None:
    """Whether the font file has outlines for all KS X 1001 unified Hanja. None when fontTools is missing.
    Checking the character codes alone is not enough: the Google release of NanumGothic has no Hanja codes, and NanumSquare has the codes with empty glyphs."""
    try:
        from fontTools.pens.boundsPen import ControlBoundsPen
        from fontTools.ttLib import TTFont
    except ImportError:
        return None
    font = TTFont(path, fontNumber=index, lazy=True)
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    for cp in ksx1001_hanja():
        if cp not in cmap:
            return False
        pen = ControlBoundsPen(glyphs)
        glyphs[cmap[cp]].draw(pen)
        if pen.bounds is None:   # the code exists but the glyph is empty
            return False
    return True


def fonts_report(faces: list[str]):
    """Prints, for each form font, whether it is installed, Hanja coverage, the rendering substitute, and where to get it.
    It reports the computer where the command runs, so run it on the computer that opens the documents to learn that computer's state."""
    lookup = font_lookup()
    print(msg("fonts_header"))
    for face in faces:
        if lookup is FontLookup.NONE:
            located, state, hanja = None, "?", "?"
        else:
            located = fontconfig_file(face) if lookup is FontLookup.FONTCONFIG else folder_file(face, C.FONT_DIRS[sys.platform])
            state = msg("fonts_yes" if located else "fonts_no")
            found = has_ksx1001_hanja(*located) if located else None
            hanja = "-" if not located else "?" if found is None else msg("fonts_hanja_yes" if found else "fonts_hanja_no")
        sub = "-" if located else C.FONT_SUBSTITUTES.get(face, "-")   # same criterion as fonts_setup
        print(msg("fonts_row", face=face, installed=state, hanja=hanja, sub=sub,
                  source=msg(C.FONT_SOURCES[face]) if face in C.FONT_SOURCES else "-"))


def fonts_setup():
    """Downloads the form fonts (SIL OFL 1.1) available in the repository and writes fontconfig rules that map only the fonts not installed to substitutes."""
    fams = installed_families()
    if fams is None:
        print(msg("fonts_no_fc"))
        return
    os.makedirs(C.USER_FONT_DIR, exist_ok=True)
    for family, (folder, files) in C.FREE_FONTS.items():
        if family in fams:
            continue
        for name in files + [C.FREE_FONT_LICENSE_FILE]:
            url = f"{C.FREE_FONT_BASE}/{folder}/{name}"
            dest = os.path.join(C.USER_FONT_DIR, f"{family}-{name}" if name == C.FREE_FONT_LICENSE_FILE else name)
            print(msg("fonts_download", name=name, url=url))
            try:
                with urllib.request.urlopen(url, timeout=C.IMG_URL_TIMEOUT) as resp, open(dest, "wb") as fh:
                    fh.write(resp.read())
            except Exception as ex:
                print(msg("fonts_download_fail", name=name, err=ex))
                break
    rules = []
    for face, sub in C.FONT_SUBSTITUTES.items():
        if face in fams:   # installed fonts are not substituted
            continue
        family = sub.partition(" ExtraBold")[0]
        edit = f'<edit name="family" mode="assign" binding="same"><string>{family}</string></edit>'
        if sub.endswith("ExtraBold"):
            edit += '<edit name="weight" mode="assign" binding="same"><const>extrabold</const></edit>'
        rules.append(f'<match target="pattern"><test name="family"><string>{face}</string></test>{edit}</match>')
    os.makedirs(os.path.dirname(C.FONTCONFIG_FILE), exist_ok=True)
    with open(C.FONTCONFIG_FILE, "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
                 f"<dir>{C.USER_FONT_DIR}</dir>\n" + "\n".join(rules) + "\n</fontconfig>\n")
    subprocess.run(["fc-cache", "-f"], capture_output=True)
    print(msg("fonts_config", path=C.FONTCONFIG_FILE))
