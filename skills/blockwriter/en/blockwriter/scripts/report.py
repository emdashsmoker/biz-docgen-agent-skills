#!/usr/bin/env python3
"""blockwriter CLI: typesets one Markdown manuscript into an HWPX or DOCX report and checks it.

Commands
  build     manuscript.md → document.hwpx | document.docx   (format from the extension)
  form      save a built-in form (chapter, flat) as an empty HWPX file
  skeleton  user form.hwpx → skeleton.hwpx + draft profile
  export    document.hwpx → manuscript.md
  fill      document.hwpx + replacements.json → document
  memo      document.hwpx + memos.json → document with memos (without the JSON, prints the memos in the document)
  render    document (.hwpx, .docx) → PDF + page PNGs
  check     document structure validation
  docx2md   DOCX → manuscript.md (2 steps)
  xlsx2md   XLSX → manuscript.md
  fonts     check installation of the form fonts; --setup configures substitute fonts

본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.
(This product was developed with reference to Hancom's published HWP document file (.hwp) specification.)
Hangul, Hancom Office, and HWPX are trademarks of Hancom Inc. This tool is independent and not affiliated with Hancom Inc.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import os
import re
import sys
import warnings
import zipfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
# python-hwpx announces a name removal with a DeprecationWarning in the versions before the removal. Python hides this warning by default
# when it arises outside __main__, so warnings attributed to the skill scripts and the hwpx packages are shown. Some notices lack the word 'hwpx',
# so the filter matches the module a warning is attributed to. When the -W option is given, no filter is added so that option applies
if not sys.warnoptions:
    _own_modules = "|".join(re.escape(name[:-3]) for name in os.listdir(SCRIPT_DIR) if name.endswith(".py"))
    warnings.filterwarnings("default", category=DeprecationWarning,
                            module=rf"(__main__|hwpx(_automation)?(\..*)?|{_own_modules})$")

import config as C  # noqa: E402
import manuscript as M  # noqa: E402
from config import msg  # noqa: E402
from form import FORMS  # noqa: E402


def cmd_build(a):
    ext = os.path.splitext(a.output or "")[1].lower() if a.output else "." + a.format
    if ext not in (".hwpx", ".docx"):
        sys.exit(msg("err_format"))
    out = a.output or os.path.splitext(a.input)[0] + ext
    if a.labels:   # labels for documents in another language. Read before parsing because they add manuscript tokens
        C.set_labels(a.labels)
        M.compile_notation()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)   # avoid a missing-folder error at save time
    elems, footnotes = M.parse_markdown(a.input)
    a.part_frame = None   # conditions around a part build (M.PartFrame). None for a full build
    part_line = ""
    if a.part:
        elems, part_line = select_part(a, elems, footnotes)
        if elems is None:   # only the part list was printed
            return
        out = a.output or f"{os.path.splitext(a.input)[0]}.part{a.part.strip()}{ext}"   # a name that does not overwrite the default output of a full build
    for issue in M.lint(elems, footnotes):   # LINT is resolved by fixing the manuscript
        print("LINT:", issue)
    # HITL lines are typesetting choices for the user. Items already chosen by option are not reported. A part build follows the choices of the full build
    if not a.part:
        for notice in M.hitl_notices(elems, ask_page_break=a.page_break is None, ask_long_table=a.long_table is None):
            print("HITL:", notice)
    a.page_break = a.page_break or C.DEFAULT_PAGE_BREAK
    a.long_table = a.long_table or C.DEFAULT_LONG_TABLE
    if a.toc_scope and not a.toc:
        sys.exit(msg("err_toc_scope_alone"))
    a.toc_scope = M.parse_toc_kinds(a.toc_scope, C.TOC_SCOPE_KINDS, "--toc-scope") if a.toc_scope else C.TOC_SCOPE_DEFAULT
    if a.footnote_repeat and not a.footnote_merge:
        sys.exit(msg("err_note_repeat_alone"))
    a.footnote_repeat = a.footnote_repeat or C.DEFAULT_NOTE_REPEAT
    if a.toc_pages != C.DEFAULT_TOC_PAGES and not (a.toc and a.page_number):
        sys.exit(msg("err_toc_pages_alone"))
    if ext == ".docx" and (a.profile not in FORMS or a.skeleton):
        sys.exit(msg("err_docx_builtin_only"))
    if a.binding and a.page_break == "none":
        sys.exit(msg("err_binding_page_break"))
    if a.skeleton and (a.keep_next != C.DEFAULT_KEEP_NEXT or a.widow_orphan):
        print(msg("info_break_options_user_form"))
    if a.part:   # the cover and the TOC sit in another section and do not affect the body page layout. A part build takes the options of the full build as they are and leaves these out
        a.toc, a.cover, a.toc_pages, a.binding = False, None, C.DEFAULT_TOC_PAGES, False
    a.toc_page_values = None   # renderer page numbers. None with the bookmark method and in the typeset for page lookup
    a.binding_plan = None      # places of the blank pages that binding page alignment sets from a page layout lookup (HWPX). None in the typeset before the lookup
    page_drop, kept = plan_page_dedupe(a, elems, footnotes, out) if a.footnote_page_dedupe else ({}, 0)
    if a.binding and ext == ".hwpx":   # set before the TOC page lookup because a blank page shifts the page numbers after it
        a.binding_plan = plan_binding(a, elems, footnotes, out, page_drop)
    if a.toc_pages != C.DEFAULT_TOC_PAGES:
        a.toc_page_values = plan_toc_pages(a, elems, footnotes, out, page_drop)
    notes = M.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop)
    builder = typeset(a, elems, footnotes, out, notes)
    if a.binding:
        report_binding(a, builder, out)
    summary = ""
    boxes = sum(e.kind == "summary" for e in elems)
    if boxes:
        summary += msg("build_summary_boxes", n=boxes)
    if a.footnote_merge:
        summary += msg("build_notes_merged", merged=notes.count(M.NoteState.SCOPE_REPEAT))
    if a.footnote_page_dedupe:
        summary += msg("build_notes_dropped", dropped=notes.count(M.NoteState.PAGE_DROP))
    if builder.one_line_count:
        summary += msg("build_one_line", n=builder.one_line_count)
    print(msg("build_ok", out=out, n=len(elems), fn=count_footnotes(out), notes=summary))
    if part_line:
        print(part_line)
    if kept:
        print(msg("info_page_dedupe_kept", n=kept))


def select_part(a, elems: list, footnotes: dict) -> tuple[list | None, str]:
    """build --part: prints the part list or keeps only the elements of the given parts. Returns (elements to typeset or None, line to print after typesetting).
    The conditions around the part go into a.part_frame so that the writers match the heading numbers, footnote numbers and page-break conditions of the full document
    Why elements are selected: a part build is a small document that goes through the same writers and renderers, so no format or renderer needs its own handling"""
    page_break = a.page_break or C.DEFAULT_PAGE_BREAK
    parts = M.page_parts(elems, page_break)
    if a.part.strip() == C.PART_LIST:
        print(msg("part_list_head", n=len(parts), page_break=page_break))
        for no, part in enumerate(parts, 1):
            print(msg("part_list_row", no=no, count=part.end - part.start, title=part.title))
        return None, ""
    span = M.parse_part_spec(a.part, len(parts))
    if span is None:
        sys.exit(msg("err_part_spec", value=a.part, total=len(parts)))
    first, last = parts[span[0] - 1], parts[span[1] - 1]
    spec, has_lead, has_trail = a.part.strip(), first.start > 0, last.end < len(elems)
    notes = 0
    if has_lead:
        registry = M.NoteRegistry(a.footnote_merge, a.footnote_repeat or C.DEFAULT_NOTE_REPEAT)
        notes = M.notes_before(elems[:first.start], footnotes, registry, a.source_layout)
    a.part_frame = M.PartFrame(dict(first.counters) if has_lead else None, notes,
                               msg("part_lead", total=len(parts), spec=spec) if has_lead else None,
                               msg("part_trail", total=len(parts), spec=spec) if has_trail else None)
    pages = msg("part_pages_both" if has_lead and has_trail else "part_pages_lead" if has_lead else "part_pages_trail" if has_trail else "part_pages_none")
    return elems[first.start:last.end], msg("part_built", total=len(parts), spec=spec, title=first.title, note=notes + 1, pages=pages)


def typeset(a, elems, footnotes, out: str, notes: M.NoteRegistry):
    """Typesets the manuscript elements with the typesetter of the output format and saves the file. Returns: the typesetter after typesetting (listed TOC items, footnote citation positions of an HWPX)"""
    if out.lower().endswith(".hwpx"):
        import hwpx_writer
        builder = hwpx_writer.build_hwpx(a, elems, footnotes, out, notes)
    else:
        import docx_writer
        builder = docx_writer.build_docx(a, elems, footnotes, out, notes)
    M.release_escapes_in_file(out)
    return builder


def plan_binding(a, elems, footnotes, out: str, page_drop: dict[int, int]) -> M.BindingPlan | None:
    """Set the blank page places of binding page alignment (HWPX) by a typeset and a page lookup. When the pages cannot be looked up, print a notice and return None so that only the blank page after the cover is inserted.
    Why two typesets: the pages where the front section and the chapters end are known only after a renderer lays out the typeset document.
    The notices of the lookup typeset are dropped. The caller typesets once more and prints the notices once"""
    import render
    with contextlib.redirect_stdout(io.StringIO()):
        builder = typeset(a, elems, footnotes, out, M.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop))
    pages = render.hwpx_binding_pages(out, *builder.binding_pages)
    if pages is None:
        print(msg("info_binding_no_pages", why=msg("why_no_rhwp_pages", cmd=C.RHWP_PAGES_COMMAND)))
        return None
    return M.binding_plan(*pages)


def report_binding(a, builder, out: str):
    """Report the result of binding page alignment. For HWPX the page layout of the output document with the blank pages is looked up again to confirm the odd-page starts"""
    if not out.lower().endswith(".hwpx"):
        print(msg("binding_docx", sections=builder.binding_sections))
        return
    if a.binding_plan is None:   # a document whose page layout could not be looked up. plan_binding already printed the notice
        return
    import render
    pages = render.hwpx_binding_pages(out, *builder.binding_pages)
    starts = [pages[0], *pages[1]] if pages else [1]   # page indexes from 0. An odd index is an even page
    even = sum(page % 2 for page in starts)
    blanks = bool(builder.cover) + a.binding_plan.front_pad + len(a.binding_plan.chapters)
    print(msg("warn_binding_hwpx" if even else "binding_hwpx", blanks=blanks, chapters=len(builder.binding_starts), even=even))


def plan_toc_pages(a, elems, footnotes, out: str, page_drop: dict[int, int]) -> list[int] | None:
    """Sets the renderer page numbers by typesetting with the bookmark method and reading the pages. Returns: page numbers in TOC listing order (the first page of the body section is 1).
    When the pages cannot be read or an entry has no page, reports it and returns None so that the caller typesets the whole document with the bookmark method.
    Why two typesets: a page is fixed only when a renderer lays out the typeset document. The TOC sits in a section apart from the body, so the page number text does not change the body page layout.
    Notices of the typeset for page lookup are discarded. The caller typesets once more and prints the notices once"""
    import render
    with contextlib.redirect_stdout(io.StringIO()):
        builder = typeset(a, elems, footnotes, out, M.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop))
    names = [name for _, _, name in builder.toc_items if name]
    if not names:   # a document with no listed items, or one whose TOC was skipped for lack of TOC styles
        return None
    fmt = os.path.splitext(out)[1].lstrip(".").lower()
    pages, why = render.toc_pages(out, a.toc_pages)
    missing = [name for name in names if name not in (pages or {})]
    if pages is not None and missing:
        why = msg("why_toc_pages_missing", n=len(missing), items=", ".join(missing[:C.TOC_PAGES_MISSING_SHOWN]))
    if pages is None or missing:
        print(msg("info_toc_pages_fallback", fmt=fmt, why=why))
        return None
    return [pages[name] for name in names]


def plan_page_dedupe(a, elems, footnotes, out: str) -> tuple[dict[int, int], int]:
    """Settles the targets of the same-page footnote cleanup by repeating typesetting and page reading. Returns: (citation index → citation index of the footnote kept on the same page, number of footnotes kept).
    Why repeat: removing a footnote changes the page layout, so the cleaned document is read again and the targets are fixed when they stop changing.
    The notices of the page-reading passes are discarded. The caller typesets once more with the fixed targets and prints the notices once"""
    import render
    drop, pinned = {}, set()
    for round_no in range(C.PAGE_DEDUPE_MAX_ROUNDS):
        notes = M.NoteRegistry(a.footnote_merge, a.footnote_repeat, drop, probe=True)
        with contextlib.redirect_stdout(io.StringIO()):
            builder = typeset(a, elems, footnotes, out, notes)
        if out.lower().endswith(".hwpx"):
            pages, why = render.hwpx_note_pages(out, builder.note_positions), msg("why_no_rhwp_pages", cmd=C.RHWP_PAGES_COMMAND)
        else:
            pages, why = render.docx_note_pages(out, len(notes.keys)), msg("why_no_docx_pages")
        if pages is None:
            print(msg("info_page_dedupe_no_pages", why=why))
            return {}, 0
        plan = M.page_duplicate_plan(notes, pages, pinned)
        if plan == drop:
            return drop, len(pinned)
        if round_no >= C.PAGE_DEDUPE_FREE_ROUNDS:   # a citation that left the targets is never added again, which ends the rounds
            pinned |= drop.keys() - plan.keys()
        drop = plan
    print(msg("info_page_dedupe_unsettled", n=C.PAGE_DEDUPE_MAX_ROUNDS))
    return {}, 0


def count_footnotes(path: str) -> int:
    """Number of footnotes in the output file, counting both [^n] footnotes and footnotes moved from source lines."""
    with zipfile.ZipFile(path) as z:
        if path.lower().endswith(".hwpx"):
            return sum(len(re.findall(r"<hp:footNote\b", z.read(n).decode("utf-8")))
                       for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n))
        if "word/footnotes.xml" not in z.namelist():
            return 0
        # body footnotes, excluding separator footnotes (those with w:type)
        return len(re.findall(r"<w:footnote\b(?![^>]*w:type=)", z.read("word/footnotes.xml").decode("utf-8")))


def cmd_toc_static(a):
    """Post-build static conversion: removes bookmarks of the given kinds from the submitted file and turns the page references to them into plain text.
    Items whose page numbers were not updated (placeholder) are skipped and reported. Why: only Hangul and Word calculate the real pages"""
    import toc_refs
    style_kinds = static_style_kinds(a.profile, toc_refs.is_docx(a.input))
    items = toc_refs.scan(a.input, style_kinds)
    if not items:
        sys.exit(msg("err_static_no_refs"))
    for it in items:   # kind, stored page number, update state, bookmark name, text of the paragraph holding the bookmark
        print(f"{it.kind}\t{'|'.join(it.values)}\t{msg('static_state_' + it.state.value)}\t{it.name}\t{it.text}")
    kinds = (*toc_refs.KINDS, toc_refs.OTHER)
    counts = {k: sum(it.kind == k for it in items) for k in kinds}
    print(msg("static_counts", counts=", ".join(f"{k} {n}" for k, n in counts.items() if n)))
    if not a.scope:
        print(msg("static_need_scope", all=C.STATIC_SCOPE_ALL))
        return
    wanted = set(toc_refs.KINDS) if a.scope == C.STATIC_SCOPE_ALL else set(M.parse_toc_kinds(a.scope, kinds, "--scope"))
    chosen = [it for it in items if it.kind in wanted]
    targets = [it for it in chosen if it.state is toc_refs.RefState.UPDATED]
    skipped = [it for it in chosen if it.state is not toc_refs.RefState.UPDATED]
    if skipped:
        key = "warn_static_skipped_docx" if toc_refs.is_docx(a.input) else "warn_static_skipped_hwpx"
        print(msg(key, n=len(skipped), items=", ".join(it.name for it in skipped)))
    if not targets:
        print(msg("static_none"))
        return
    stem, ext = os.path.splitext(a.input)
    out = a.output or f"{stem}{C.STATIC_SUFFIX}{ext}"
    if os.path.abspath(out) == os.path.abspath(a.input):
        sys.exit(msg("err_static_same_path"))
    toc_refs.make_static(a.input, out, {it.name for it in targets})
    print(msg("static_ok", out=out, done=len(targets), skipped=len(skipped), kept=len(toc_refs.scan(out, style_kinds))))


def static_style_kinds(profile_spec: str, docx: bool) -> dict[str, str]:
    """Paragraph style name → TOC item kind. HWPX uses the style names of the profile; DOCX uses the Word style names the builder creates"""
    if not docx:
        import hwpx_writer
        profile = hwpx_writer.load_profile(profile_spec)
        kinds = {profile[role]: kind for role, kind in C.STATIC_STYLE_ROLES.items() if profile.get(role)}
        if profile_spec in FORMS:   # documents made with the earlier heading style names get the same item kinds
            kinds = {**{name: C.STATIC_STYLE_ROLES[role] for name, role in C.LEGACY_HEADING_STYLES.items()}, **kinds}
        return kinds
    import docx_writer
    return docx_writer.style_kinds(profile_spec)
def cmd_form(a):
    from hwpx_form import write_skeleton
    write_skeleton(FORMS[a.form], a.output)
    print(msg("builtin_ok", form=a.form, out=a.output))


def cmd_skeleton(a):
    import hwpx_writer
    hwpx_writer.skeleton_from_template(a.input, a.output, a.section)


def cmd_export(a):
    import convert
    convert.hwpx_to_md(a.input, a.output, a.profile, a.image_dir)


def cmd_fill(a):
    import hwpx_writer
    hwpx_writer.fill(a.input, a.mapping, a.output)


def cmd_memo(a):
    """Attaches a memo to the paragraph holding the phrase of each memo JSON entry, then reads the saved file again and prints its memos.
    Without the JSON, only prints the memos in the document.
    Why read again: the review renderers do not show memos, so this output is the check of what was saved"""
    if not a.input.lower().endswith(".hwpx"):
        sys.exit(msg("err_memo_format", path=a.input))
    import hwpx_memo
    import hwpx_writer
    document_class = hwpx_writer.hwpx_document_class()
    doc = document_class.open(os.path.abspath(a.input))
    if not a.spec:
        print_memos(hwpx_memo.memos(doc))
        return
    if not os.path.exists(a.spec):
        sys.exit(msg("err_no_input", path=a.spec))
    try:
        entries = hwpx_memo.load_spec(a.spec)
    except ValueError as ex:   # a JSON syntax error is a ValueError too
        sys.exit(msg("err_memo_spec", err=ex))
    before = len(hwpx_memo.memos(doc))
    outcomes = hwpx_memo.attach(doc, entries)
    for i, outcome in enumerate(outcomes, 1):
        print("\n".join(memo_outcome_lines(i, outcome)))
    failed = sum(outcome.result in hwpx_memo.PROBLEMS for outcome in outcomes)
    if failed:   # nothing is saved, so no file is left with only part of the entries
        sys.exit(msg("err_memo_unsaved", n=failed))
    added = sum(outcome.result is hwpx_memo.Result.ADDED for outcome in outcomes)
    if not added:
        print(msg("memo_unchanged"))
        return
    out = a.output or a.input
    hwpx_writer.save_hwpx(doc, out)
    saved = hwpx_memo.memos(document_class.open(os.path.abspath(out)))
    if len(saved) != before + added:
        sys.exit(msg("err_memo_verify", found=len(saved), expected=before + added, out=out))
    print_memos(saved)
    print(msg("memo_ok", added=added, skipped=len(outcomes) - added, out=out))


def memo_where(candidate) -> str:
    """Label of a paragraph's place. Table cell rows and columns count from 1"""
    if candidate.where == "cell" and candidate.row is not None:
        return msg("memo_where_cell", row=candidate.row + 1, col=candidate.col + 1)
    return msg("memo_where_body") if candidate.where == "body" else candidate.where


def memo_outcome_lines(i: int, outcome) -> list[str]:
    """Turns the outcome of one memo JSON entry into output lines"""
    import hwpx_memo
    result, entry = outcome.result, outcome.entry
    at = entry[hwpx_memo.KEY_AT]

    def place(candidate) -> dict:
        return {"where": memo_where(candidate), "para": hwpx_memo.excerpt(candidate.text)}

    if result is hwpx_memo.Result.ADDED:
        return [msg("memo_added", i=i, text=hwpx_memo.excerpt(entry[hwpx_memo.KEY_TEXT]), **place(outcome.target))]
    if result is hwpx_memo.Result.EXISTS:
        return [msg("memo_exists", i=i, **place(outcome.target))]
    if result is hwpx_memo.Result.NOT_FOUND:
        if outcome.elsewhere:
            return [msg("err_memo_elsewhere", i=i, at=at, places=", ".join(outcome.elsewhere))]
        return [msg("err_memo_not_found", i=i, at=at)]
    if result is hwpx_memo.Result.REFUSED:
        return [msg("err_memo_refused", i=i, detail=outcome.detail)]
    n = len(outcome.candidates)
    head = (msg("err_memo_ambiguous", i=i, at=at, n=n) if result is hwpx_memo.Result.AMBIGUOUS
            else msg("err_memo_nth_range", i=i, at=at, n=n, nth=entry[hwpx_memo.KEY_NTH]))
    return [head] + [msg("memo_candidate", k=k, **place(c)) for k, c in enumerate(outcome.candidates, 1)]


def print_memos(found: list):
    """Prints the memos in the document: text of the anchor paragraph, memo text, author"""
    import hwpx_memo
    print(msg("memo_list_head", n=len(found)))
    for k, memo in enumerate(found, 1):
        para = msg("memo_list_unanchored") if memo.paragraph_text is None else hwpx_memo.excerpt(memo.paragraph_text)
        author = msg("memo_list_author", author=memo.author) if memo.author else ""
        print(msg("memo_list_line", k=k, para=para, text=hwpx_memo.excerpt(memo.text), author=author))


def cmd_render(a):
    import render
    render.render(a.input, a.outdir, a.dpi, a.engine, a.rhwp, a.keep_soft_hyphen, png_mode=a.png_mode)


def cmd_check(a):
    if a.input.lower().endswith(".docx"):
        import docx_writer
        sys.exit(1 if docx_writer.check_docx(a.input) else 0)
    import hwpx_writer
    sys.exit(1 if hwpx_writer.check(a.input, a.expect) else 0)


def cmd_docx2md(a):
    import convert
    convert.docx_to_md(a.input, a.output, a.map)


def cmd_xlsx2md(a):
    import convert
    convert.xlsx_to_md(a.input, a.output, a.allow_wide)


def cmd_fonts(a):
    import render
    faces = sorted({f for form in FORMS.values() for st in form.styles for f in st.char.faces}
                   | {f for form in FORMS.values() for f in form.default_char.faces})
    if a.setup:
        render.fonts_setup()
    render.fonts_report(faces)


def main():
    ap = argparse.ArgumentParser(description="blockwriter CLI", epilog=C.NOTICE[C.LANG],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="manuscript.md → document.hwpx | document.docx")
    b.add_argument("input")
    b.add_argument("output", nargs="?")
    b.add_argument("--format", choices=["hwpx", "docx"], default="hwpx", help="format used when the output path is omitted")
    b.add_argument("--profile", required=True,
                   help="chapter | flat | profile JSON. The two forms differ in numbering and fonts, so there is no default")
    b.add_argument("--skeleton", help="skeleton hwpx extracted from a user form (HWPX only; by default the built-in form is generated)")
    b.add_argument("--page-break", choices=["chapter", "section", "none"],
                   help="new page unit: chapter=each chapter (default), section=each chapter and section, none=continuous")
    b.add_argument("--long-table", choices=["engine", "split"],
                   help=f"tables over {C.LONG_TABLE_ROWS} rows: engine=split at page boundaries with repeated title rows (default), split=physically split into chunk tables")
    b.add_argument("--cell-break", action="store_true",
                   help="split every table by cell at page boundaries (default OFF: the whole table stays on one page). A page boundary line changes it per table")
    b.add_argument("--footnote-merge", choices=list(C.NOTE_MERGE_SCOPES),
                   help="source footnote merging (default OFF): merges footnotes that repeat the same text inside the scope "
                        "into the first footnote. "
                        "Scope: square=□, section=section (##), chapter=chapter (#), document=whole document")
    b.add_argument("--footnote-repeat", choices=list(C.NOTE_REPEATS),
                   help="how a citation merged by source footnote merging is shown: number=cross-reference to the first footnote number (default), "
                        "omit=nothing. Pass it together with --footnote-merge")
    b.add_argument("--footnote-page-dedupe", action="store_true",
                   help="same-page footnote cleanup (default OFF): when two or more footnotes with the same text fall on one page, only the first is kept. "
                        "Pages are read from the page layout of the review renderer (rhwp for HWPX, LibreOffice and poppler for DOCX)")
    b.add_argument("--footnote-space", action="store_true",
                   help="footnote spacing (default OFF: the text follows the footnote number without a gap): one space after the footnote number, "
                        "with the second line aligned to the start of the text after the space")
    b.add_argument("--keep-next", choices=list(C.KEEP_NEXT_CHOICES), default=C.DEFAULT_KEEP_NEXT,
                   help="keep-with-next setting of headings and □: on=headings stay on the page of the content below (default), off=the setting is removed. "
                        "The review renderer does not apply this setting, so off makes the renderer and Hangul lay out the pages the same way. Applies to the built-in forms")
    b.add_argument("--widow-orphan", action="store_true",
                   help="widow and orphan control (default OFF): keeps a single first or last line of a heading or body-level paragraph from standing alone on another page. "
                        "Blank lines may remain at the bottom of a page, and the HWPX review renderer does not apply this setting. Applies to the built-in forms")
    b.add_argument("--source-layout", choices=list(C.SOURCE_LAYOUTS), default=C.DEFAULT_SOURCE_LAYOUT,
                   help="line layout of table and figure source rows: auto=lines as written (default), break=one line per source, inline=joined into one line")
    b.add_argument("--toc", action="store_true",
                   help="insert a table of contents at the front (default OFF). With --page-number, each listed item gets a bookmark and its page number is written as a page reference field")
    b.add_argument("--toc-pages", choices=list(C.TOC_PAGE_METHODS), default=C.DEFAULT_TOC_PAGES,
                   help="TOC page number method: bookmark=bookmarks and page reference fields (default), rhwp and soffice=page numbers calculated from "
                        "that renderer's page layout and written as plain text. rhwp applies to HWPX, soffice to HWPX (H2Orestart) and DOCX. "
                        "A DOCX is always calculated with LibreOffice. Pass together with --toc and --page-number")
    b.add_argument("--toc-scope", help=f"TOC scope (comma-separated, default {','.join(C.TOC_SCOPE_DEFAULT)}). "
                                       f"Items: {', '.join(C.TOC_SCOPE_KINDS)}. table and figure are tables and figures with numbered captions")
    b.add_argument("--page-number", action="store_true", help="footer page number '- N -' at center (default OFF)")
    b.add_argument("--cover", help='cover (default OFF): "title=title;subtitle=subtitle;date=date;org=organization"')
    b.add_argument("--binding", action="store_true",
                   help="binding page alignment (default OFF): the cover, TOC, body and chapters that start a new page start on odd pages and the even pages "
                        "between them are blank pages without a header, footer or page number. HWPX sets the blank pages from the rhwp page layout and DOCX uses odd-page section breaks")
    b.add_argument("--header", help='header (default OFF): "text;align=LEFT|CENTER|RIGHT"')
    b.add_argument("--merge", default="auto", choices=["auto", "explicit", "none"],
                   help="cell merge: auto=consecutive identical values in leading label columns plus '^' '<' directives (default), explicit=directives only, none=no merge")
    b.add_argument("--numbered-square", action="store_true", help="print '□ 1. title' lines as numbered headers without a bullet")
    b.add_argument("--part", help=f"part build: {C.PART_LIST} prints only the part list (a part starts on a new page), N or N-M typesets only those parts. "
                                  "Heading numbers continue as in the full document and the cover and the TOC are left out (for the review of large documents)")
    b.add_argument("--labels", help="label JSON for documents in another language: numbering, TOC title, caption labels, "
                                    "extra manuscript tokens, language tags (default: Korean labels)")
    b.set_defaults(func=cmd_build)

    ts = sub.add_parser("toc-static", help="post-build static conversion: makes a copy in which the bookmarks of the given items are removed and their TOC page numbers are plain text")
    ts.add_argument("input", help="hwpx or docx saved after updating page numbers in Hangul or Word")
    ts.add_argument("--scope", help=f"item kinds to make static (comma-separated or {C.STATIC_SCOPE_ALL}). Omit it to print the item status only")
    ts.add_argument("-o", "--output", help=f"output path (default: the source name with the {C.STATIC_SUFFIX} suffix)")
    ts.add_argument("--profile", default="chapter", help="profile used to identify item kinds from style names (chapter | flat | profile JSON)")
    ts.set_defaults(func=cmd_toc_static)

    f = sub.add_parser("form", help="save a built-in form as an empty HWPX file")
    f.add_argument("form", choices=sorted(FORMS))
    f.add_argument("output")
    f.set_defaults(func=cmd_form)

    s = sub.add_parser("skeleton", help="user form.hwpx → skeleton + draft profile")
    s.add_argument("input")
    s.add_argument("output")
    s.add_argument("--section", type=int, help="body section number (default: last section)")
    s.set_defaults(func=cmd_skeleton)

    e = sub.add_parser("export", help="document.hwpx → manuscript.md")
    e.add_argument("input")
    e.add_argument("output", nargs="?")
    e.add_argument("--image-dir")
    e.add_argument("--profile", help="if given, maps style names back to roles and restores a leveled manuscript (chapter | flat | JSON)")
    e.set_defaults(func=cmd_export)

    fl = sub.add_parser("fill", help='replacement JSON {"replace": {...}, "cells": {"label > right": "value"}}')
    fl.add_argument("input")
    fl.add_argument("mapping")
    fl.add_argument("-o", "--output")
    fl.set_defaults(func=cmd_fill)

    mm = sub.add_parser("memo", help='attach memos the user asked for (HWPX only). Memo JSON [{"at": "phrase in the paragraph", "text": "memo text"}]. '
                                     "Without the JSON, only prints the memos in the document")
    mm.add_argument("input")
    mm.add_argument("spec", nargs="?", help="memo JSON. Entry keys: at (phrase that finds the paragraph), text (memo text), "
                                            "match (characters to put the memo on; whole paragraph when omitted), "
                                            "nth (which paragraph when several hold the phrase, from 1), author")
    mm.add_argument("-o", "--output", help="output path (default: saved to the input file)")
    mm.set_defaults(func=cmd_memo)

    r = sub.add_parser("render", help="document → PDF + page PNGs")
    r.add_argument("input")
    r.add_argument("--outdir")
    r.add_argument("--dpi", type=int, default=C.RENDER_DPI)
    r.add_argument("--rhwp")
    r.add_argument("--keep-soft-hyphen", action="store_true", help="render the HWPX as is, without the review-copy substitutions")
    r.add_argument("--engine", default="auto", choices=["auto", "rhwp", "soffice"],
                   help="HWPX: auto=rhwp first, otherwise LibreOffice+H2Orestart. DOCX always uses LibreOffice")
    r.add_argument("--png-mode", action="store_true", help="write a PDF that holds the page PNG output of rhwp in page order (applies only to the rhwp route of HWPX)")
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="structure validation (HWPX: schema, image manifest, rhwp verify / DOCX: structure summary)")
    c.add_argument("input")
    c.add_argument("--expect", default="", help='rhwp verify arguments, e.g. "--expect-min-tables 2"')
    c.set_defaults(func=cmd_check)

    d = sub.add_parser("docx2md", help="DOCX → manuscript.md (step 1: print paragraph types, step 2: convert with a --map JSON)")
    d.add_argument("input")
    d.add_argument("output", nargs="?")
    d.add_argument("--map", help="path of the level mapping JSON")
    d.set_defaults(func=cmd_docx2md)

    x = sub.add_parser("xlsx2md", help="XLSX → manuscript.md (one pipe table per sheet)")
    x.add_argument("input")
    x.add_argument("output", nargs="?")
    x.add_argument("--allow-wide", action="store_true")
    x.set_defaults(func=cmd_xlsx2md)

    fo = sub.add_parser("fonts", help="form font installation status. --setup: download substitute fonts and write substitution rules")
    fo.add_argument("--setup", action="store_true")
    fo.set_defaults(func=cmd_fonts)

    a = ap.parse_args()
    # check the input file. If it is missing, later steps report a different error such as a conversion failure
    if getattr(a, "input", None) and not os.path.exists(a.input):
        sys.exit(msg("err_no_input", path=a.input))
    a.func(a)


if __name__ == "__main__":
    main()
