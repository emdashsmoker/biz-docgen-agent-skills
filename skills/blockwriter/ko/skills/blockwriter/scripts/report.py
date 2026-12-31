#!/usr/bin/env python3
"""blockwriter CLI: Markdown 원고 1개를 HWPX 또는 DOCX 보고서로 조판하고 검수한다.

명령
  build     원고.md → 문서.hwpx | 문서.docx   (확장자로 형식 결정)
  form      내장 양식(chapter, flat)을 빈 HWPX 파일로 저장
  skeleton  유저 양식.hwpx → 스켈레톤.hwpx + 프로파일 초안
  export    문서.hwpx → 원고.md
  fill      문서.hwpx + 치환.json → 문서
  memo      문서.hwpx + 메모.json → 메모를 삽입한 문서 (JSON 생략 시 문서의 메모 출력)
  render    문서(.hwpx, .docx) → PDF + 쪽 PNG
  check     문서 구조 검증
  docx2md   DOCX → 원고.md (2단계)
  xlsx2md   XLSX → 원고.md
  fonts     양식 글꼴의 설치 상태 확인, --setup 시 대체 글꼴 설정

본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.
한/글, 한컴오피스, HWPX는 한글과컴퓨터의 상표이며 이 도구는 한글과컴퓨터와 제휴 관계가 없는 독립 도구임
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
# python-hwpx는 이름을 삭제하기 전의 버전에서 DeprecationWarning으로 예고한다. 파이썬은 __main__ 밖에서 발생한 이 경고를
# 기본으로 숨기므로 스킬 스크립트와 hwpx 패키지에 귀속된 경고를 표시한다. 예고 문구에 'hwpx' 낱말이 없는 경고가 있어
# 문구 대신 경고가 귀속된 모듈 이름으로 고른다. 실행 옵션 -W가 지정되면 그 지정을 따르도록 필터를 추가하지 않는다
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
    if a.labels:   # 다른 언어 문서의 라벨. 원고 표기 토큰을 추가하므로 원고 해석 전에 읽음
        C.set_labels(a.labels)
        M.compile_notation()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)   # 저장 시점의 폴더 없음 오류 방지
    elems, footnotes = M.parse_markdown(a.input)
    a.part_frame = None   # 구간 조판의 앞뒤 조건 (M.PartFrame). 전체 조판은 None
    part_line = ""
    if a.part:
        elems, part_line = select_part(a, elems, footnotes)
        if elems is None:   # 구간 목록만 출력
            return
        out = a.output or f"{os.path.splitext(a.input)[0]}.part{a.part.strip()}{ext}"   # 전체 조판의 기본 산출 파일을 덮어쓰지 않는 이름
    for issue in M.lint(elems, footnotes):   # LINT는 원고를 고쳐 해소
        print("LINT:", issue)
    # HITL은 유저가 고르는 조판 선택지. 옵션으로 이미 고른 항목은 알리지 않음. 구간 조판은 전체 조판에서 정한 선택지를 따름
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
    if a.part:   # 표지와 목차는 본문과 다른 구역이라 본문 쪽 배치와 무관. 전체 조판과 같은 옵션을 그대로 받되 구간 조판에서는 생략
        a.toc, a.cover, a.toc_pages, a.binding = False, None, C.DEFAULT_TOC_PAGES, False
    a.toc_page_values = None   # 렌더러 쪽번호. 책갈피 방식과 쪽 조회용 조판은 None
    a.binding_plan = None      # 제본용 쪽 맞춤에서 쪽 배치 조회로 정하는 빈 쪽의 자리 (HWPX). 조회 전의 조판은 None
    page_drop, kept = plan_page_dedupe(a, elems, footnotes, out) if a.footnote_page_dedupe else ({}, 0)
    if a.binding and ext == ".hwpx":   # 목차 쪽번호 조회보다 먼저 정함. 빈 쪽이 뒤 쪽의 쪽번호를 밀기 때문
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
    """build --part: 구간 목록을 출력하거나 지정한 구간의 요소만 남긴다. 반환: (조판할 요소 또는 None, 조판 뒤에 알릴 줄).
    구간의 앞뒤 조건은 a.part_frame에 기록하여 조판기가 제목 번호, 각주 번호, 쪽 나눔 조건을 전체 문서와 같게 맞추게 함
    Why 요소 단위 선택: 구간 조판은 같은 조판기와 렌더러를 그대로 쓰는 작은 문서이므로 형식과 렌더러마다 다른 처리가 필요 없음"""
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
    """원고 요소를 산출 형식의 조판기로 조판하여 저장. 반환: 조판을 마친 조판기 (목차 수록 항목, HWPX의 각주 인용 위치)"""
    if out.lower().endswith(".hwpx"):
        import hwpx_writer
        builder = hwpx_writer.build_hwpx(a, elems, footnotes, out, notes)
    else:
        import docx_writer
        builder = docx_writer.build_docx(a, elems, footnotes, out, notes)
    M.release_escapes_in_file(out)
    return builder


def plan_binding(a, elems, footnotes, out: str, page_drop: dict[int, int]) -> M.BindingPlan | None:
    """제본용 쪽 맞춤(HWPX)의 빈 쪽 자리를 조판과 쪽 조회로 정한다. 쪽을 조회하지 못하면 알리고 None을 돌려주어 표지 뒤의 빈 쪽만 삽입.
    Why 조판 두 번: 앞 구역과 장이 끝나는 쪽은 조판한 문서를 렌더러가 배치해야 정해짐.
    조회용 조판의 알림은 버림. 호출자가 한 번 더 조판하여 알림을 한 번만 출력"""
    import render
    with contextlib.redirect_stdout(io.StringIO()):
        builder = typeset(a, elems, footnotes, out, M.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop))
    pages = render.hwpx_binding_pages(out, *builder.binding_pages)
    if pages is None:
        print(msg("info_binding_no_pages", why=msg("why_no_rhwp_pages", cmd=C.RHWP_PAGES_COMMAND)))
        return None
    return M.binding_plan(*pages)


def report_binding(a, builder, out: str):
    """제본용 쪽 맞춤의 결과를 알린다. HWPX는 빈 쪽을 삽입한 산출 문서의 쪽 배치를 다시 조회하여 홀수 쪽 시작을 확인"""
    if not out.lower().endswith(".hwpx"):
        print(msg("binding_docx", sections=builder.binding_sections))
        return
    if a.binding_plan is None:   # 쪽 배치를 조회하지 못한 문서. plan_binding이 이미 알림
        return
    import render
    pages = render.hwpx_binding_pages(out, *builder.binding_pages)
    starts = [pages[0], *pages[1]] if pages else [1]   # 0부터 센 쪽 순번. 홀수 순번이 짝수 쪽
    even = sum(page % 2 for page in starts)
    blanks = bool(builder.cover) + a.binding_plan.front_pad + len(a.binding_plan.chapters)
    print(msg("warn_binding_hwpx" if even else "binding_hwpx", blanks=blanks, chapters=len(builder.binding_starts), even=even))


def plan_toc_pages(a, elems, footnotes, out: str, page_drop: dict[int, int]) -> list[int] | None:
    """렌더러 쪽번호를 책갈피 방식의 조판과 쪽 조회로 정한다. 반환: 목차 수록 순서의 쪽번호(본문 구역의 첫 쪽이 1).
    쪽을 조회하지 못하거나 쪽을 찾지 못한 항목이 있으면 알리고 None을 돌려주어 호출자가 문서 전체를 책갈피 방식으로 조판.
    Why 조판 두 번: 쪽은 조판한 문서를 렌더러가 배치해야 정해짐. 목차는 본문과 다른 구역이므로 쪽번호 글자가 본문 쪽 배치를 바꾸지 않음.
    조회용 조판의 알림은 버림. 호출자가 한 번 더 조판하여 알림을 한 번만 출력"""
    import render
    with contextlib.redirect_stdout(io.StringIO()):
        builder = typeset(a, elems, footnotes, out, M.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop))
    names = [name for _, _, name in builder.toc_items if name]
    if not names:   # 수록 항목이 없거나 목차 스타일이 없어 목차를 생략한 문서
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
    """쪽 중복 각주 정리의 대상을 조판과 쪽 판별의 반복으로 정한다. 반환: (인용 순번 → 같은 쪽에 남길 각주의 인용 순번, 유지한 각주 수).
    Why 반복: 각주를 지우면 쪽 배치가 바뀌므로 정리한 문서를 다시 판별하여 대상이 바뀌지 않을 때 확정.
    판별용 조판의 알림은 버림. 호출자가 확정된 대상으로 한 번 더 조판하여 알림을 한 번만 출력"""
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
        if round_no >= C.PAGE_DEDUPE_FREE_ROUNDS:   # 대상에서 빠진 인용을 다시 넣지 않아 반복을 끝냄
            pinned |= drop.keys() - plan.keys()
        drop = plan
    print(msg("info_page_dedupe_unsettled", n=C.PAGE_DEDUPE_MAX_ROUNDS))
    return {}, 0


def count_footnotes(path: str) -> int:
    """산출 파일에 들어간 각주 수. 원고의 [^n] 각주와 출처 줄에서 옮긴 각주를 모두 센다."""
    with zipfile.ZipFile(path) as z:
        if path.lower().endswith(".hwpx"):
            return sum(len(re.findall(r"<hp:footNote\b", z.read(n).decode("utf-8")))
                       for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n))
        if "word/footnotes.xml" not in z.namelist():
            return 0
        # 구분선용 각주(w:type 지정)를 뺀 본문 각주
        return len(re.findall(r"<w:footnote\b(?![^>]*w:type=)", z.read("word/footnotes.xml").decode("utf-8")))


def cmd_toc_static(a):
    """사후 정적화: 제출 파일에서 지정한 종류의 책갈피를 지우고 그 책갈피를 가리키는 쪽 참조를 일반 글자로 바꾼다.
    쪽번호를 갱신하지 않은 항목(자리 표시 값)은 건너뛰고 알린다. Why: 실제 쪽은 한/글과 Word만 계산함"""
    import toc_refs
    style_kinds = static_style_kinds(a.profile, toc_refs.is_docx(a.input))
    items = toc_refs.scan(a.input, style_kinds)
    if not items:
        sys.exit(msg("err_static_no_refs"))
    for it in items:   # 종류, 쪽번호 저장값, 갱신 상태, 책갈피 이름, 책갈피가 놓인 문단의 글자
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
    """문단 스타일 이름 → 목차 항목 종류. HWPX는 프로파일의 스타일 이름, DOCX는 조판기가 만든 Word 스타일 이름"""
    if not docx:
        import hwpx_writer
        profile = hwpx_writer.load_profile(profile_spec)
        kinds = {profile[role]: kind for role, kind in C.STATIC_STYLE_ROLES.items() if profile.get(role)}
        if profile_spec in FORMS:   # 이전 이름의 제목 스타일로 만든 문서도 같은 항목 종류로 판별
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
    """메모 JSON의 항목마다 문구가 든 문단에 메모를 삽입하고 저장한 파일의 메모를 다시 읽어 출력한다. JSON을 생략하면 문서의 메모만 출력한다.
    Why 다시 읽기: 검수 렌더러는 메모를 표시하지 않으므로 저장 결과를 이 출력으로 확인함"""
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
    except ValueError as ex:   # JSON 문법 오류도 ValueError
        sys.exit(msg("err_memo_spec", err=ex))
    before = len(hwpx_memo.memos(doc))
    outcomes = hwpx_memo.attach(doc, entries)
    for i, outcome in enumerate(outcomes, 1):
        print("\n".join(memo_outcome_lines(i, outcome)))
    failed = sum(outcome.result in hwpx_memo.PROBLEMS for outcome in outcomes)
    if failed:   # 일부 항목만 든 파일을 남기지 않도록 저장하지 않음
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
    """문단의 자리 표기. 표 셀의 행과 열은 1부터 센 값"""
    if candidate.where == "cell" and candidate.row is not None:
        return msg("memo_where_cell", row=candidate.row + 1, col=candidate.col + 1)
    return msg("memo_where_body") if candidate.where == "body" else candidate.where


def memo_outcome_lines(i: int, outcome) -> list[str]:
    """메모 JSON 항목 하나의 처리 결과를 출력 줄로 바꾼다"""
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
    """문서의 메모 목록 출력: 메모가 삽입된 문단의 글자, 메모 내용, 작성자"""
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

    b = sub.add_parser("build", help="원고.md → 문서.hwpx | 문서.docx")
    b.add_argument("input")
    b.add_argument("output", nargs="?")
    b.add_argument("--format", choices=["hwpx", "docx"], default="hwpx", help="산출 경로를 생략할 때의 형식")
    b.add_argument("--profile", required=True,
                   help="chapter | flat | 프로파일 JSON. 두 양식은 번호와 글꼴 체계가 달라 기본값을 두지 않음")
    b.add_argument("--skeleton", help="유저 양식에서 추출한 스켈레톤 hwpx (HWPX 전용, 기본은 내장 양식 생성)")
    b.add_argument("--page-break", choices=["chapter", "section", "none"],
                   help="새 쪽 시작 단위: chapter=장마다(기본), section=장과 절마다, none=이어 쓰기")
    b.add_argument("--long-table", choices=["engine", "split"],
                   help=f"{C.LONG_TABLE_ROWS}행 초과 표: engine=쪽 경계 분할과 제목행 반복(기본), split=청크별 표로 물리 분할")
    b.add_argument("--cell-break", action="store_true",
                   help="모든 표를 쪽 경계에서 셀 단위로 나눔 (기본 OFF: 표 전체를 한 쪽에 둠). 표마다 쪽 경계 줄로 바꿀 수 있음")
    b.add_argument("--footnote-merge", choices=list(C.NOTE_MERGE_SCOPES),
                   help="출처 각주 통합 (기본 OFF): 범위 안에서 문구가 같은 각주를 첫 각주 하나로 합침. "
                        "범위: square=□, section=절(##), chapter=장(#), document=문서 전체")
    b.add_argument("--footnote-repeat", choices=list(C.NOTE_REPEATS),
                   help="출처 각주 통합에서 합쳐진 인용 위치의 표시: number=첫 각주 번호의 상호참조(기본), omit=표시 생략. "
                        "--footnote-merge와 함께 지정")
    b.add_argument("--footnote-page-dedupe", action="store_true",
                   help="쪽 중복 각주 정리 (기본 OFF): 같은 쪽에 문구가 같은 각주가 둘 이상이면 첫 각주만 남김. "
                        "쪽은 검수 렌더러의 쪽 배치로 판별 (HWPX는 rhwp, DOCX는 LibreOffice와 poppler)")
    b.add_argument("--footnote-space", action="store_true",
                   help="각주 1칸 띄어쓰기 (기본 OFF: 각주 번호 뒤에 문구를 붙여 씀): 각주 번호 뒤에 빈칸 1칸을 두고 "
                        "둘째 줄을 빈칸 뒤 글자의 시작 위치에 맞춤")
    b.add_argument("--keep-next", choices=list(C.KEEP_NEXT_CHOICES), default=C.DEFAULT_KEEP_NEXT,
                   help="제목과 □의 다음 문단과 함께 설정: on=제목을 아래 내용과 같은 쪽에 둠(기본), off=설정 해제. "
                        "검수 렌더러가 이 설정을 반영하지 않으므로 off는 렌더러와 한/글의 쪽 배치를 같게 함. 내장 양식에 적용")
    b.add_argument("--widow-orphan", action="store_true",
                   help="외톨이줄 보호 (기본 OFF): 제목과 본문 계위 문단의 첫 줄이나 마지막 줄 하나만 다른 쪽에 놓이지 않게 함. "
                        "쪽 아래에 빈 줄이 남을 수 있고 HWPX 검수 렌더러는 이 설정을 반영하지 않음. 내장 양식에 적용")
    b.add_argument("--source-layout", choices=list(C.SOURCE_LAYOUTS), default=C.DEFAULT_SOURCE_LAYOUT,
                   help="표와 그림의 출처 행 줄 나눔: auto=원고에 쓴 줄 그대로(기본), break=출처마다 줄 나눔, inline=한 줄로 이음")
    b.add_argument("--toc", action="store_true",
                   help="문서 앞에 목차 삽입 (기본 OFF). --page-number와 함께 켜면 수록 항목마다 책갈피를 붙이고 쪽번호를 쪽 참조 필드로 기록")
    b.add_argument("--toc-pages", choices=list(C.TOC_PAGE_METHODS), default=C.DEFAULT_TOC_PAGES,
                   help="목차 쪽번호 방식: bookmark=책갈피와 쪽 참조 필드(기본), rhwp와 soffice=그 렌더러의 쪽 배치로 계산한 쪽번호를 "
                        "일반 글자로 기록. rhwp는 HWPX, soffice는 HWPX(H2Orestart)와 DOCX. DOCX는 값과 관계없이 LibreOffice로 계산. "
                        "--toc, --page-number와 함께 지정")
    b.add_argument("--toc-scope", help=f"목차 수록 범위 (쉼표 구분, 기본 {','.join(C.TOC_SCOPE_DEFAULT)}). "
                                       f"항목: {', '.join(C.TOC_SCOPE_KINDS)}. table과 figure는 번호 캡션이 붙은 표와 그림")
    b.add_argument("--page-number", action="store_true", help="꼬리말 가운데 쪽번호 '- N -' (기본 OFF)")
    b.add_argument("--cover", help='표지 (기본 OFF): "title=제목;subtitle=부제;date=작성 연월;org=기관명"')
    b.add_argument("--binding", action="store_true",
                   help="제본용 쪽 맞춤 (기본 OFF): 표지, 목차, 본문, 새 쪽에서 시작하는 장을 홀수 쪽에서 시작하고 그 사이의 짝수 쪽은 "
                        "머리말, 꼬리말, 쪽번호가 없는 빈 쪽으로 둠. HWPX는 rhwp의 쪽 배치로 빈 쪽의 자리를 정하고 DOCX는 홀수 쪽 구역 나눔을 사용")
    b.add_argument("--header", help='머리말 (기본 OFF): "텍스트;align=LEFT|CENTER|RIGHT"')
    b.add_argument("--merge", default="auto", choices=["auto", "explicit", "none"],
                   help="셀 병합: auto=선행 라벨 열 연속 동일값과 '^' '<' 지시(기본), explicit=지시만, none=병합 없음")
    b.add_argument("--numbered-square", action="store_true", help="'□ 1. 제목' 줄을 글머리 없는 숫자 헤더로 출력")
    b.add_argument("--part", help=f"구간 조판: {C.PART_LIST}는 구간 목록(새 쪽에서 시작하는 단위)만 출력, N 또는 N-M은 그 구간만 조판. "
                                  "제목 번호는 전체 문서와 같게 이어 가고 표지와 목차는 생략 (대형 문서의 검수용)")
    b.add_argument("--labels", help="다른 언어 문서용 라벨 JSON: 번호 형식, 목차 제목, 캡션 라벨, 추가 원고 표기 토큰, "
                                    "언어 태그 (기본: 한국어 라벨)")
    b.set_defaults(func=cmd_build)

    ts = sub.add_parser("toc-static", help="산출 이후 정적화: 지정한 항목의 책갈피를 지우고 목차 쪽번호를 일반 글자로 바꾼 사본 생성")
    ts.add_argument("input", help="한/글 또는 Word에서 쪽번호를 갱신하여 저장한 hwpx 또는 docx")
    ts.add_argument("--scope", help=f"정적화할 항목 종류 (쉼표 구분 또는 {C.STATIC_SCOPE_ALL}). 생략하면 항목 현황만 출력")
    ts.add_argument("-o", "--output", help=f"산출 경로 (기본: 원본 이름에 {C.STATIC_SUFFIX} 접미)")
    ts.add_argument("--profile", default="chapter", help="스타일 이름으로 항목 종류를 판별할 프로파일 (chapter | flat | 프로파일 JSON)")
    ts.set_defaults(func=cmd_toc_static)

    f = sub.add_parser("form", help="내장 양식을 빈 HWPX 파일로 저장")
    f.add_argument("form", choices=sorted(FORMS))
    f.add_argument("output")
    f.set_defaults(func=cmd_form)

    s = sub.add_parser("skeleton", help="유저 양식.hwpx → 스켈레톤 + 프로파일 초안")
    s.add_argument("input")
    s.add_argument("output")
    s.add_argument("--section", type=int, help="본문 구역 번호 (기본 마지막 구역)")
    s.set_defaults(func=cmd_skeleton)

    e = sub.add_parser("export", help="문서.hwpx → 원고.md")
    e.add_argument("input")
    e.add_argument("output", nargs="?")
    e.add_argument("--image-dir")
    e.add_argument("--profile", help="지정 시 스타일 이름을 역할로 역대응하여 계위 원고로 복원 (chapter | flat | JSON)")
    e.set_defaults(func=cmd_export)

    fl = sub.add_parser("fill", help='치환 JSON {"replace": {...}, "cells": {"라벨 > right": "값"}}')
    fl.add_argument("input")
    fl.add_argument("mapping")
    fl.add_argument("-o", "--output")
    fl.set_defaults(func=cmd_fill)

    mm = sub.add_parser("memo", help='유저가 요청한 메모 삽입 (HWPX 전용). 메모 JSON [{"at": "문단에 든 문구", "text": "메모 내용"}]. '
                                     "JSON을 생략하면 문서의 메모만 출력")
    mm.add_argument("input")
    mm.add_argument("spec", nargs="?", help="메모 JSON. 항목 키: at(문단을 찾는 문구), text(메모 내용), match(메모 범위로 지정할 글자, 생략 시 문단 전체), "
                                            "nth(문구가 든 문단이 여럿일 때의 순번, 1부터), author(작성자)")
    mm.add_argument("-o", "--output", help="산출 경로 (기본: 입력 파일에 저장)")
    mm.set_defaults(func=cmd_memo)

    r = sub.add_parser("render", help="문서 → PDF + 쪽 PNG")
    r.add_argument("input")
    r.add_argument("--outdir")
    r.add_argument("--dpi", type=int, default=C.RENDER_DPI)
    r.add_argument("--rhwp")
    r.add_argument("--keep-soft-hyphen", action="store_true", help="HWPX 검수 사본 치환 없이 원본 그대로 렌더")
    r.add_argument("--engine", default="auto", choices=["auto", "rhwp", "soffice"],
                   help="HWPX: auto=rhwp 우선, 없으면 LibreOffice+H2Orestart. DOCX는 항상 LibreOffice")
    r.add_argument("--png-mode", action="store_true", help="rhwp의 쪽 PNG 출력을 쪽 순서대로 담은 PDF 산출 (HWPX의 rhwp 경로에만 적용)")
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="구조 검증 (HWPX: 스키마, 이미지 매니페스트, rhwp verify / DOCX: 구성 요약)")
    c.add_argument("input")
    c.add_argument("--expect", default="", help='rhwp verify 인자 예: "--expect-min-tables 2"')
    c.set_defaults(func=cmd_check)

    d = sub.add_parser("docx2md", help="DOCX → 원고.md (1단계: 문단 유형 출력, 2단계: --map JSON으로 변환)")
    d.add_argument("input")
    d.add_argument("output", nargs="?")
    d.add_argument("--map", help="계위 대응 JSON 경로")
    d.set_defaults(func=cmd_docx2md)

    x = sub.add_parser("xlsx2md", help="XLSX → 원고.md (시트마다 파이프 표)")
    x.add_argument("input")
    x.add_argument("output", nargs="?")
    x.add_argument("--allow-wide", action="store_true")
    x.set_defaults(func=cmd_xlsx2md)

    fo = sub.add_parser("fonts", help="양식 글꼴 설치 상태. --setup: 대체 글꼴 내려받기와 대체 규칙 기록")
    fo.add_argument("--setup", action="store_true")
    fo.set_defaults(func=cmd_fonts)

    a = ap.parse_args()
    # 입력 파일 확인. 없으면 이후 단계가 변환 실패 등 원인과 다른 오류를 냄
    if getattr(a, "input", None) and not os.path.exists(a.input):
        sys.exit(msg("err_no_input", path=a.input))
    a.func(a)


if __name__ == "__main__":
    main()
