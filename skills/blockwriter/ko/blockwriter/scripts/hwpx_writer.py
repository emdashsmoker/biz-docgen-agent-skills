"""HWPX 조판기: 원고 요소를 python-hwpx로 스켈레톤 위에 배치한다.
스켈레톤은 내장 양식(form.py)에서 생성하거나 유저 양식에서 추출한다."""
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
# 인라인 서식 종류별 글자 모양 변경값 (_run_style 인자)
INLINE_STYLE = {"bold": {"bold": True}, "italic": {"italic": True}, "sup": {"script": "sup"}, "sub": {"script": "sub"}}
MANUAL_SYMBOLS = {"square": "□ ", "circle": "○ ", "dash": "- ", "dot": "ㆍ ", "note": "※ "}
ROLE_KEYS = ("body", "chapter", "section", "subsection", "ganada", "square", "circle", "dash", "dot", "note",
             "table_pos", "table_cell", "table_cell_left", "table_title", "unit", "source", "fig_pos", "fig_title",
             "toc_chapter", "toc_section", "table_cell_bullet", "table_cell_dash", "summary", "summary_title")
FORMAT_FLAGS = ("bold", "italic", "supscript", "subscript")


def load_profile(spec: str) -> dict:
    """내장 양식 이름이면 form.py의 스타일 이름과 번호 체계로, JSON 경로면 그 내용으로 프로파일을 만든다."""
    if spec in FORMS:
        names = {st.role: st.name for st in FORMS[spec].styles}
        prof = dict(C.PROFILE_FORMATS[spec])
        for role in ROLE_KEYS:
            if role in names:
                prof[role] = names[role]
        prof.setdefault("table_cell_left", names["table_cell"])   # 왼쪽 정렬 표 내용 스타일이 없는 양식
    else:
        prof = {**C.PROFILE_DEFAULTS, **json.loads(Path(spec).read_text(encoding="utf-8"))}
    for level in ("chapter", "section", "subsection"):   # 라벨 파일의 번호 형식이 현재 프로파일의 형식을 덮어씀
        if C.label(f"formats.{level}") is not None:
            prof[f"{level}_format"] = C.label(f"formats.{level}")
    return prof


def hwpx_document_class():
    """python-hwpx의 문서 클래스. 설치 버전이 지원 범위 밖이면 설치 명령을 안내하고 중단한다.
    Why: 범위 밖 버전은 메서드와 인자 이름이 달라 조판 도중의 오류로 끝나므로 원인을 불러오는 지점에서 알림"""
    try:
        import hwpx
    except ImportError as ex:
        sys.exit(msg("err_no_hwpx", err=ex))
    if not C.hwpx_version_supported(hwpx.__version__):
        sys.exit(msg("err_hwpx_version", found=hwpx.__version__))
    return hwpx.HwpxDocument


def builtin_skeleton(form_name: str, workdir: str, keep_next: bool = True, widow: bool = False) -> str:
    """내장 양식의 스켈레톤. keep_next와 widow는 문단 나눔 설정 (build --keep-next, --widow-orphan)"""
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
        self.toc_items: list[tuple[str, str, str | None]] = []   # 목차 수록 항목 (M.TocMarks)
        self.bookmark_names = M.BookmarkNames()
        self.header = self.doc.parts.headers[0]
        self.body_w = self._body_width()
        self.table_max_w = self.body_w - C.TABLE_INDENT_MARGIN
        self._pp_cache: dict = {}
        self._cp_cache: dict = {}
        self.pending_break = False
        self.part_frame = None      # 구간 조판의 앞뒤 조건 (build --part, M.PartFrame). 제목 번호와 각주 번호를 이어 가고 구간 앞뒤에 안내 쪽을 둠
        self.note_count = 0         # 이 문서에 기록한 각주 수 (구간 조판의 각주 번호 계산)
        self.manual_symbol = self._manual_symbols()
        self._warned: set[str] = set()
        self.last_para = None
        self.last_cp = None   # 직전 문단의 기본 글자 모양 (출처 줄을 옮긴 각주의 참조 run에 사용)
        self.caption_counts = {"TABLE": 0, "PICTURE": 0}   # 캡션 번호 필드에 저장할 번호
        self.pending_caption = None   # 목차 등록을 기다리는 캡션 (종류, 목차 문구, 개체)
        # 조판 옵션 (cmd_build에서 지정)
        self.numbered_square = False
        self.source_layout = C.DEFAULT_SOURCE_LAYOUT
        self.fit = None   # 조판 중인 요소의 조판 조정 (원고의 조판 조정 줄)
        self.toc = False
        self.toc_scope = C.TOC_SCOPE_DEFAULT
        self.toc_pages = None   # 렌더러 쪽번호 (M.TocMarks)
        self.cover = None
        self.page_number = False
        self.header_spec = None
        self.merge_mode = "auto"
        self.long_table_mode = "engine"
        self.cell_break = False
        self.note_space = False     # 각주 1칸 띄어쓰기 (build --footnote-space): 각주 번호 뒤에 빈칸을 두고 둘째 줄을 빈칸 뒤 글자에 맞춤
        self.one_line_count = 0     # 한 줄로 입력을 적용한 문단과 셀의 수 (원고의 조판 조정 줄)
        self.notes = M.NoteRegistry(None)   # 출처 각주 통합과 쪽 중복 각주 정리 (build --footnote-merge, --footnote-page-dedupe)
        self.note_positions: list[tuple[int, int, bool]] = []   # 인용 순번 → (구역 순번, 문단 순번, 문단 끝 여부). build가 저장 전에 기록
        self.binding = False        # 제본용 쪽 맞춤 (build --binding): 표지, 목차, 본문, 장을 홀수 쪽에서 시작하고 사이의 짝수 쪽은 빈 쪽
        self.binding_plan = None    # 쪽 배치 조회로 정한 빈 쪽의 자리 (M.BindingPlan). 조회 전의 조판은 None
        self.binding_starts: list = []   # 새 쪽에서 시작하는 장의 첫 문단 요소
        self.binding_pages: tuple[int, list[tuple[int, int]]] = (0, [])   # (본문 구역 순번, 장 첫 문단의 (구역 순번, 문단 순번)). build가 저장 전에 기록

    def _manual_symbols(self) -> dict[str, str]:
        """스타일의 heading이 BULLET이면 한/글이 기호를 그리고, 아니면 본문에 기호를 넣는다."""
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

    # ── 기본 요소 ───────────────────────────────────────────────────────
    def _body_width(self) -> int:
        sp = self.doc.sections[0].properties
        return sp.page_size.width - sp.page_margins.left - sp.page_margins.right

    def refs(self, role: str) -> dict:
        if self.p.get(role) is None and role not in self._warned:
            self._warned.add(role)
            print(msg("warn_no_style", role=role))
        sid, s = self.styles[self.p.get(role) or self.p["body"]]
        # add_paragraph, add_table, add_picture의 인자 이름과 같은 키. style은 스타일 번호(숫자 문자열)이며 스타일 이름과 섞이지 않음
        return {"style": sid, "para_pr_id_ref": s.para_pr_id_ref, "char_pr_id_ref": s.char_pr_id_ref}

    def _run_style(self, base_cp: str, **fmt) -> str:
        """기준 글자 모양을 복제하고 굵게·기울임·첨자만 더한다.
        기존 글자 모양을 재사용할 때는 서식 표시 외 모든 속성이 기준과 같은지 확인한다.
        일부 속성만 비교하면 자간이나 장평이 다른 글자 모양이 재사용된다."""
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

        # 머리 파트의 ensure_char_property는 python-hwpx의 공개 이름 목록 밖의 메서드. 목록 안의 doc.styles.ensure_run은
        # 정해진 서식 인자만 받아 글자 모양 요소를 직접 비교하고 고치는 predicate와 modifier를 대신하지 못하므로 유지
        el = self.header.ensure_char_property(predicate=same, modifier=add, base_char_pr_id=base_cp)
        self._cp_cache[key] = el.get("id")
        return self._cp_cache[key]

    def para(self, role: str, text: str, footnotes: dict | None = None, no_heading: bool = False):
        """스타일, 문단 모양, 글자 모양 참조 3종을 함께 지정한다.
        Why: style만 주면 스타일의 기본 모양이 적용되어 조판 조정과 번호 처리로 파생한 문단 모양과 글자 모양이 반영되지 않음"""
        r = self.refs(role)
        if role == "square" and self.numbered_square and M.NUMBERED_SQUARE_RE.match(text):   # 1. 2. 3. 숫자 헤더
            r["para_pr_id_ref"] = self._numbered_pp(str(r["para_pr_id_ref"]), str(r["char_pr_id_ref"]), text)
        elif no_heading:   # 번호를 본문에 기입하므로 스타일의 자동 개요 번호를 끈다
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
                    # 뒤에 글자가 없는 인용은 문단의 마지막 줄에 놓임. 두 쪽에 걸친 문단에서 인용의 쪽을 정하는 근거
                    tail = all(k == "footnote" or not s.strip() for k, s in segments[i + 1:])
                    self._add_footnote(p, footnotes.get(seg, ""), cp, tail)
            else:
                p.add_run(seg, char_pr_id_ref=cp)
        return p

    def add_bookmark(self, p, text: str) -> str:
        """책갈피를 문단 첫 run의 첫 컨트롤로 기록하고 이름을 돌려준다. 표를 담은 문단에서는 표보다 앞에 놓인다.
        p는 문단 객체 또는 문단 요소 (캡션 문단은 요소로 받음)"""
        pe = getattr(p, "element", p)
        name = self.bookmark_names.issue(text)
        run = pe.find(f"{HP}run")
        if run is None:   # 글자가 없는 문단. 줄 배치 저장값보다 앞에 run을 둔다
            run = ET.Element(f"{HP}run", charPrIDRef=str(self.refs("body")["char_pr_id_ref"]))
            pe.insert(0, run)
        ctrl = ET.Element(f"{HP}ctrl")
        ET.SubElement(ctrl, f"{HP}bookmark", name=name)
        run.insert(0, ctrl)
        return name

    def _add_footnote(self, p, text: str, body_cp: str, tail: bool = True):
        """각주 참조를 문단 기본 글자 모양의 run에 두고 각주 본문에도 본문과 같은 인라인 서식을 적용한다.
        라이브러리는 참조를 문단의 마지막 run(첨자, 굵게 등)에 두고 각주 본문을 run 하나의 글자 모양으로만 만든다.
        출처 각주 통합의 반복 인용과 쪽 중복 각주 정리의 대상은 앞 각주 번호의 상호참조로 대체하거나 표시를 생략한다.
        tail은 인용 뒤에 문단 글자가 없는지 여부"""
        action, first = self.notes.resolve(text, (p.element, tail))
        if action is M.NoteAction.REF:
            self._note_crossref(p, str(body_cp), *first)
        if action is not M.NoteAction.NEW:
            return
        note = p.add_footnote("", run_attributes={"charPrIDRef": str(body_cp)})
        self.note_count += 1
        if not note.element.get("instId"):   # 상호참조가 가리킬 id. 구버전 라이브러리는 기록하지 않음
            note.element.set("instId", new_object_id())
        # 상호참조에 적는 번호. 구간 조판은 전체 문서의 번호 (각주의 저장 번호는 _renumber_notes가 저장 직전에 기록)
        number = str(self.part_frame.notes + self.note_count) if self.part_frame and self.part_frame.notes else note.element.get("number")
        self.notes.remember((note.element.get("instId"), number, chr(int(note.element.get("suffixChar", str(ord(")")))))))
        run = note.element.find(f".//{HP}subList/{HP}p/{HP}run")   # 각주 번호가 든 run
        base_cp = run.get("charPrIDRef")
        empty_t = run.find(f"{HP}t")
        if empty_t is not None:
            run.remove(empty_t)
        if self.note_space:   # 번호 뒤 빈칸 1칸. 둘째 줄은 번호 자릿수에 맞춘 내어쓰기로 빈칸 뒤 글자의 시작 위치에 맞춤
            note_p = run.getparent()
            note_p.set("paraPrIDRef", self._note_space_pp(note_p.get("paraPrIDRef"), base_cp, number, chr(int(note.element.get("suffixChar", str(ord(")")))))))
            text = " " + text
        for kind, seg in M.inline_segments(text):
            if kind == "footnote":   # 각주 안의 각주 참조는 쓰지 않음
                continue
            cp = self._run_style(base_cp, **INLINE_STYLE[kind]) if kind in INLINE_STYLE else base_cp
            new_run = ET.SubElement(run.getparent(), f"{HP}run", charPrIDRef=str(cp))
            ET.SubElement(new_run, f"{HP}t").text = seg

    def _note_crossref(self, p, base_cp: str, inst_id: str, number: str, suffix: str):
        """각주 번호 상호참조. 한/글이 저장하는 구조(필드 시작 run, 위 첨자 run 안의 번호와 필드 끝과 번호 뒤 문자)와 같게 기록한다.
        번호는 저장값이며 한/글이 상호참조를 갱신할 때 다시 매긴다"""
        pe = p.element
        runs = pe.findall(f"{HP}run")
        at = list(pe).index(runs[-1]) + 1 if runs else len(pe)   # 줄 배치 저장값보다 앞, 마지막 run 뒤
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
        """각주 인용 위치마다 (구역 순번, 구역 안 문단 순번, 문단 끝 여부). 쪽 중복 각주 정리가 렌더러의 쪽 배치 출력과 대조"""
        where = {}
        for si, section in enumerate(self.doc.sections):
            for pi, pe in enumerate(section.element.findall(f"{HP}p")):
                where[pe] = (si, pi)
        positions = []
        for pe, tail in self.notes.anchors:
            top = pe
            while top not in where:   # 표 셀 안의 문단은 표를 담은 문단의 위치로 판별
                top = top.getparent()
            positions.append((*where[top], tail and top is pe))
        return positions

    def _bullet_shape_pp(self, base_pp: str, cp: str) -> str:
        """글머리표의 글자 모양을 cp로 지정한 문단 모양. 글머리표 없는 문단 모양은 그대로 돌려준다.
        글머리표 글자 모양이 '본문 따름'이면 한/글이 문단 안 위 첨자 run을 따라 글머리표까지 줄여 그린다"""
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
        """좌우와 위아래 여백, 첫 줄 들여쓰기가 0인 문단 모양. 그림을 담는 셀 문단용.
        유저 양식의 바탕글 스타일에 좌우 여백이 있으면 그 폭만큼 줄이 좁아져 그림이 잘린다. 위아래 여백이 있으면 셀 안에 간격이 생긴다"""
        key = (str(base_pp), "FLUSH")
        if key not in self._pp_cache:
            self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=base_pp, margins={"left": 0, "right": 0, "intent": 0, "prev": 0, "next": 0})
        return self._pp_cache[key]

    def _inline_runs(self, pe, base_cp: str):
        """셀 문단의 인라인 서식 표기(굵게, 기울임, 첨자)를 글자 모양이 다른 run으로 나눈다.
        셀 안의 각주 참조는 지원하지 않아 표기 그대로 둔다"""
        runs = pe.findall(f"{HP}run")
        if not runs:
            return
        text = "".join(t.text or "" for r in runs for t in r.findall(f"{HP}t"))
        segs = M.inline_segments(text)
        if all(kind == "plain" for kind, _ in segs):
            return
        idx = list(pe).index(runs[0])   # 원래 run이 있던 위치에 다시 배치 (문단 안 다른 요소보다 앞)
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
        """각주에 저장하는 번호를 start부터 문서 순서대로 다시 기록한다. 구간 조판 전용.
        Why 조판 뒤: python-hwpx가 각주를 추가할 때마다 앞 각주의 저장 번호를 1부터 다시 매김. 저장값을 그리는 렌더러가 전체 문서와 같은 자릿수로 조판"""
        for number, note in enumerate(self.doc.sections[-1].element.iter(f"{HP}footNote"), start):
            note.set("number", str(number))
            for auto in note.iter(f"{HP}autoNum"):
                auto.set("num", str(number))

    def _guide_paragraph(self, text: str):
        """구간 조판의 안내 쪽에 두는 바탕글 문단"""
        r = self.refs("body")
        p = self.doc.add_paragraph("", **r)
        p.add_run(text, char_pr_id_ref=str(r["char_pr_id_ref"]))
        return p

    def _blank_page(self, p=None):
        """머리말, 꼬리말, 쪽번호를 감춘 빈 쪽 (제본용 쪽 맞춤). 쪽 나눔 문단 하나가 쪽 전체를 차지하며 쪽 수에는 포함.
        p를 주면 그 문단을 빈 쪽의 문단으로 삼음"""
        if p is None:
            p = self.doc.add_paragraph("", **self.refs("body"))
        p.page_break = True
        p.add_page_hiding(header=True, footer=True, page_num=True)
        return p

    def _binding_positions(self) -> tuple[int, list[tuple[int, int]]]:
        """(본문 구역 순번, 새 쪽에서 시작하는 장의 첫 문단마다 (구역 순번, 구역 안 문단 순번)). 렌더러의 쪽 배치 출력과 대조"""
        where = {pe: (si, pi) for si, section in enumerate(self.doc.sections)
                 for pi, pe in enumerate(section.element.findall(f"{HP}p"))}
        return len(self.doc.sections) - 1, [where[pe] for pe in self.binding_starts]

    def _take_break(self) -> bool:
        """대기 중인 '---' 쪽 나눔을 꺼낸다. 호출한 쪽이 다음 문단 또는 표·그림을 담은 문단의 page_break에 적용"""
        pending, self.pending_break = self.pending_break, False
        return pending

    def _object_paragraph(self):
        """add_table, add_picture가 방금 만든 개체를 담은 문단. 두 메서드는 개체 문단을 마지막 구역 끝에 추가한다"""
        return self.doc.sections[-1].paragraphs[-1]

    def _centered_refs(self, role: str) -> dict:
        """표·그림 문단은 스타일 정렬과 무관하게 가운데. 유저 양식의 표 위치 스타일이 왼쪽이어도 표가 왼쪽에 붙지 않음."""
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
        """왼쪽 정렬 내어쓰기 문단 모양. 내어쓰기용 자동 탭을 켜서 첫 줄의 탭 뒤 글자를 둘째 줄의 시작 위치에 맞춘다.
        양쪽 정렬은 강제 줄 나눔으로 끝난 줄의 빈칸을 늘리므로 왼쪽 정렬"""
        key = (str(base_pp), "HANG", hang)
        if key not in self._pp_cache:
            tab = self.doc.styles.ensure_tab_definition(auto_tab_left=True)
            pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=base_pp, alignment="LEFT",
                                                         margins={"intent": -hang}, tab_pr_id_ref=str(tab))
            legacy = self.header.element.find(f".//{HH}paraPr[@id='{pp}']//{HP}default/{HH}margin/{HC}intent")
            if legacy is not None:   # 구형 한/글용 저장값(hp:default)은 새 값의 2배로 기록 (양식 생성 규칙과 동일)
                legacy.set("value", str(-2 * hang))
            self._pp_cache[key] = pp
        return self._pp_cache[key]

    def _line_percent(self, pp) -> int | None:
        """문단 모양의 줄 간격 (글자 크기 대비 %). 줄 간격 종류가 다르면 None"""
        ls = self.header.element.find(f".//{HH}paraPr[@id='{pp}']//{HH}lineSpacing")
        return int(ls.get("value")) if ls is not None and ls.get("type") == "PERCENT" else None

    def _one_line_pp(self, pp) -> str:
        """한 줄로 입력을 켠 문단 모양. 한/글이 문단의 글자를 자간 조정으로 한 줄에 담음 (문단 모양의 한 줄로 입력 설정)"""
        key = (str(pp), "ONELINE")
        if key not in self._pp_cache:
            self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, break_setting={"line_wrap": C.HWPX_LINE_WRAP_SQUEEZE})
        return self._pp_cache[key]

    def _note_one_line(self, text: str, style: M.LineStyle, inner_w: float) -> float:
        """한 줄로 입력을 적용한 문단 하나를 집계하고 추정 자간이 알림 기준보다 작으면 WARN으로 알린다. 반환: 스타일 자간에 추정 증감을 더한 자간 (%).
        Why: 한/글은 한 줄로 입력의 압축 폭에 하한을 두지 않으므로 넘친 폭이 큰 글자는 서로 겹쳐 표시됨"""
        self.one_line_count += 1
        spacing = style.spacing + M.squeeze_spacing(text, style, inner_w, C.SPACE_EM_HWPX)
        if spacing < C.ONE_LINE_WARN_SPACING:
            print(msg("warn_one_line_para", text=M.shown_text(text)[:C.ONE_LINE_SAMPLE_CHARS], item=msg("one_line_item_spacing"),
                      value=f"{spacing:.0f}", limit=C.ONE_LINE_WARN_SPACING))
        return spacing

    def _note_space_pp(self, pp, cp, number: str, suffix: str) -> str:
        """각주 번호 뒤에 빈칸을 둔 각주의 문단 모양. 내어쓰기 폭을 번호, 번호 뒤 문자, 빈칸의 폭으로 두어 둘째 줄을 빈칸 뒤 글자에 맞춘다.
        번호 자릿수마다 폭이 다르므로 각주 번호로 계산"""
        char = self.header.element.find(f".//{HH}charPr[@id='{cp}']")
        ratio, spacing = char.find(f"{HH}ratio"), char.find(f"{HH}spacing")
        # 숫자와 번호 뒤 문자는 영문 글꼴 칸의 장평과 자간을 따름
        hang = round(int(char.get("height")) * M.note_prefix_em(number, suffix, C.SPACE_EM_HWPX,
                                                                int(ratio.get("latin")) if ratio is not None else 100,
                                                                int(spacing.get("latin")) if spacing is not None else 0))
        key = (str(pp), "NOTESPACE", hang)
        if key not in self._pp_cache:
            new_pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, margins={"intent": -hang})
            legacy = self.header.element.find(f".//{HH}paraPr[@id='{new_pp}']//{HP}default/{HH}margin/{HC}intent")
            if legacy is not None:   # 구형 한/글용 저장값(hp:default)은 새 값의 2배로 기록 (양식 생성 규칙과 동일)
                legacy.set("value", str(-2 * hang))
            self._pp_cache[key] = new_pp
        return self._pp_cache[key]

    def _fit_pp(self, pp, fit: dict | None) -> str:
        """조판 조정의 줄 간격 증감을 더한 문단 모양. 줄 간격이 글자 크기 대비 %가 아닌 문단 모양은 그대로 둔다"""
        base = self._line_percent(pp)
        if not (fit or {}).get("line") or base is None:
            return str(pp)
        key = (str(pp), "FIT", fit["line"])
        if key not in self._pp_cache:
            self._pp_cache[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=pp, line_spacing=round(M.fit_value("line", base, fit)))
        return self._pp_cache[key]

    def _fit_cp(self, cp, fit: dict | None) -> str:
        """조판 조정의 장평과 자간 증감을 더한 글자 모양"""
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
        """숫자 헤더 문단 모양. 글머리를 끄고 번호 폭만큼 내어써서 둘째 줄을 번호 뒤 글자에 맞춘다.
        양쪽 정렬은 접힌 첫 줄의 빈칸을 늘려 번호 뒤 글자 위치를 옮기므로 왼쪽 정렬"""
        height = int(self.header.element.find(f".//{HH}charPr[@id='{cp}']").get("height"))
        hang = round(height * M.number_prefix_em(text, C.SPACE_EM_HWPX))
        key = (base_pp, "NUMBERED", hang)
        if key not in self._pp_cache:
            # 한/글 내어쓰기는 첫 줄을 왼쪽 여백에 두고 둘째 줄부터 내어쓰기 폭만큼 들여 시작 (음수 intent)
            pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=self._no_bullet_pp(base_pp), alignment="LEFT",
                                                         margins={"intent": -hang})
            # 구형 한/글용 저장값(hp:default)은 새 값의 2배로 기록 (양식 생성 규칙과 동일)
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
        """표지와 목차를 앞부분 구역에 두고 본문을 새 구역으로 옮긴다. 본문 쪽번호는 1부터 시작."""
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
            s0.element.append(p.element)   # add_paragraph는 마지막 구역에 붙이므로 앞부분 구역으로 이동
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
            if self.binding:   # 표지 뒤의 짝수 쪽
                self._blank_page(front())
        if self.toc:
            ch = self.refs("chapter")
            indent_pp: dict[int, str] = {}   # 왼쪽 여백 → 목차 절 스타일에서 파생한 문단 모양
            for it in M.toc_layout(self.toc_items, self.toc_pages):
                if it["kind"] == "title":
                    front(it["text"], str(ch["char_pr_id_ref"]), self._aligned_pp(str(ch["para_pr_id_ref"]), "CENTER"),
                          page_break=bool(cover or not it["first"]))
                    continue
                item, text, left = it["item"], it["text"], it["indent"]
                r = self.refs("toc_chapter" if item == "chapter" else "toc_section")
                pp, cp = str(r["para_pr_id_ref"]), str(r["char_pr_id_ref"])
                if item not in ("chapter", "section"):   # 장과 절은 스타일의 여백 그대로
                    if left not in indent_pp:
                        indent_pp[left] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, margins={"left": left})
                    pp = indent_pp[left]
                p = front(text, cp, pp)
                p.element.set("styleIDRef", str(r["style"]))
                if it["name"] or it["page"] is not None:   # 항목 문구, 오른쪽 점선 탭, 쪽번호(쪽 참조 또는 일반 글자) 순서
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
        if self.binding_plan and self.binding_plan.front_pad:   # 앞 구역이 홀수 쪽에서 끝나는 문서: 본문을 홀수 쪽에서 시작
            self._blank_page(front())

    def set_header(self, spec: str | None):
        """머리말 (기본 OFF). "텍스트;align=LEFT|CENTER|RIGHT". 본문 구역에만 적용.
        python-hwpx는 머리말을 첫 문단의 ctrl 한 곳에 쓴다. 6.x로 만든 양식은 secPr 안에 머리말 사본과 headerApply를
        함께 두었고 이 둘은 OWPML 스키마에 없는 구조이므로 양식에 남은 것을 제거한 뒤 ctrl 쪽 문단의 정렬을 지정."""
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
        """꼬리말 쪽번호. 기본 OFF (취합 시 번호 충돌 방지). ON이면 가운데 아래 '- N -'."""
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
            # 한/글 저작 순서(구역 정의 secPr, 단 정의 colPr, 쪽번호)를 따라 colPr 컨트롤 뒤에 둔다.
            # secPr 바로 뒤(colPr 앞)에 두면 생성 직후에는 한 run에 모여 있어 한/글이 읽지만, 한/글이
            # 재저장하면 secPr가 단독 run으로 분리되고 colPr가 다음 run으로 밀려 재오픈 시 구역 설정 대신
            # 기본 편집 용지(좌우 30mm, 위 20mm, 머리말 15mm)가 적용되어 본문 폭이 170mm에서 150mm로 줄었다.
            # 양식이 newNum(쪽번호 새로 시작)을 colPr 뒤에 두므로 그 뒤까지 지나 삽입한다. colPr가 없을 때만 secPr 기준.
            # 한/글이 저장한 유저 양식(스켈레톤)은 secPr와 colPr가 서로 다른 run에 있으므로 첫 run이 아닌 첫 문단 전체에서 찾는다.
            anchor = next((c for c in reversed(first.findall(f"{HP}run/{HP}ctrl"))
                           if c.find(f"{HP}colPr") is not None or c.find(f"{HP}newNum") is not None), None)
            if anchor is None:
                anchor = run.find(f"{HP}secPr")
            host = anchor.getparent() if anchor is not None else run
            host.insert(list(host).index(anchor) + 1 if anchor is not None else 0, ctrl)

    def _cell_line_role(self, line: str) -> str | None:
        """셀 안의 ○, - 줄에 양식의 셀 글머리 스타일을 대응 (프로파일에 있을 때만)."""
        st = line.lstrip()
        if st.startswith(M.CELL_BULLET_MARKS) and self.p.get("table_cell_bullet"):
            return "table_cell_bullet"
        if st.startswith("- ") and self.p.get("table_cell_dash"):
            return "table_cell_dash"
        return None

    def _border_fill(self, sides: list[str], fill: str | None = None, width_mm: float = C.BORDER_WIDTH_MM) -> str:
        """테두리 정의를 만들고 4변 상태를 요소에서 직접 확인·강제한다.
        라이브러리 버전에 따라 active_borders 해석이 달라 투명 행에 선이 남는 사례가 있었다."""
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
        """표 안의 투명 병합 행 (단위, 출처). 수동 편집 때 표와 함께 이동하도록 표 내부에 둔다. 조판 조정의 장평과 자간은 본문 셀과 같이 적용하여 투명 행도 같은 수단으로 줄 정리.
        one_line_w는 한 줄로 입력을 적용한 행의 표 폭 (HWPUNIT). 행의 줄(개행)마다 한 줄에 담김"""
        no_border = self._border_fill([])
        u = self.refs(role)
        cp = self._fit_cp(u["char_pr_id_ref"], fit)
        pp = self._aligned_pp(str(u["para_pr_id_ref"]), align)
        label, body = M.row_label(text) if role == "source" else ("", text)
        if label:   # 출처 표기나 주석 기호로 시작하는 행: 탭과 내어쓰기로 둘째 줄부터 첫 줄 문구의 시작 위치에 맞춤 (나눈 줄과 폭을 넘어 접힌 줄 모두)
            text = f"{label}\t{body}"
            pp = self._hanging_pp(pp, self._line_style(role).fitted(fit).label_hang_hu(label, C.SPACE_EM_HWPX))
        t.set_cell_text(ri, 0, text)
        if one_line_w is not None:   # 셀의 한 줄로 입력 설정으로 기록하고 가장 많이 압축되는 줄로 알림 여부를 판단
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
        """출처 행의 최소 높이 (HWPUNIT). 줄 높이는 출처 스타일의 글자 크기와 줄 간격으로 구한다"""
        line = self._line_percent(self.refs("source")["para_pr_id_ref"]) or C.LINE_PERCENT_FALLBACK
        return M.source_row_height(text.count("\n") + 1, self._line_style("source").size_hu * line / 100)

    def _cell_font(self, fit: dict | None = None) -> M.CellFont:
        """표 셀 줄 스타일 (열 폭과 행 줄 수 산정용)"""
        bullet = self._line_style("table_cell_bullet").fitted(fit) if self.p.get("table_cell_bullet") else None
        dash = self._line_style("table_cell_dash").fitted(fit) if self.p.get("table_cell_dash") else None
        return M.CellFont(C.SPACE_EM_HWPX, (self._line_style("table_cell").fitted(fit), self._line_style("table_cell_left").fitted(fit)),
                          bullet, dash)

    def _line_style(self, role: str) -> M.LineStyle:
        """역할 스타일의 글자 크기, 장평, 자간과 셀 안 줄 앞 폭"""
        r = self.refs(role)
        cp = self.header.element.find(f".//{HH}charPr[@id='{r['char_pr_id_ref']}']")
        ratio, spacing = cp.find(f"{HH}ratio"), cp.find(f"{HH}spacing")
        size = int(cp.get("height"))
        return M.LineStyle(size, int(ratio.get("hangul")) if ratio is not None else 100,
                           int(spacing.get("hangul")) if spacing is not None else 0,
                           self._cell_lead(str(r["para_pr_id_ref"]), size))

    def _para_gap(self, pp_id: str) -> float:
        """문단 위아래 여백의 합 (HWPUNIT). 여백은 새 한/글 값(hp:case), 없으면 구형 값(hp:default)의 절반"""
        pp = self.header.element.find(f".//{HH}paraPr[@id='{pp_id}']")
        case = pp.find(f".//{HP}case/{HH}margin")
        margin, scale = (case, 1) if case is not None else (pp.find(f".//{HP}default/{HH}margin"), 0.5)
        return sum(int(margin.find(f"{HC}{k}").get("value")) * scale for k in ("prev", "next")) if margin is not None else 0

    def _cell_lead(self, pp_id: str, size: int) -> float:
        """셀 안 문단의 좌우 여백과 글머리 폭 (HWPUNIT). 여백은 새 한/글 값(hp:case), 없으면 구형 값(hp:default)의 절반"""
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
        """개체 부착 캡션(한/글 캡션 기능). 번호는 자동 번호 필드이며 장 시작 시 재시작."""
        r = self.refs("table_title" if kind == "TABLE" else "fig_title")
        # set_caption은 python-hwpx의 공개 이름 목록 밖의 메서드. 목록에 캡션을 만드는 다른 이름이 없어 유지
        cap = holder.set_caption("", side=side, width=width, char_pr_id_ref=r["char_pr_id_ref"])
        cp = cap.paragraphs[0]
        cp.element.set("paraPrIDRef", str(r["para_pr_id_ref"]))
        cp.element.set("styleIDRef", str(r["style"]))
        for run in [c for c in cp.element if c.tag == f"{HP}run"]:
            cp.element.remove(run)
        open_b, close_b = C.caption_marks(kind)
        prefix = self.p.get("caption_prefix", "").format(c=max(self.numbering.n["chapter"], 1))
        run = cp.add_run(open_b + prefix, char_pr_id_ref=r["char_pr_id_ref"])
        # 필드에 저장하는 번호. 한/글은 열 때 다시 매기며 저장값을 그대로 그리는 렌더러도 올바른 번호를 보이게 함
        self.caption_counts[kind] += 1
        an = ET.SubElement(ET.SubElement(run.element, f"{HP}ctrl"), f"{HP}autoNum",
                           num=str(self.caption_counts[kind]), numType=kind)
        ET.SubElement(an, f"{HP}autoNumFormat", type="DIGIT", userChar="", prefixChar="", suffixChar="", supscript="0")
        cp.add_run(close_b + text, char_pr_id_ref=r["char_pr_id_ref"])
        # 목차 등록은 개체 기록이 끝난 뒤 (_mark_pending_caption)
        self.pending_caption = (C.CAPTION_KINDS[kind], f"{open_b}{prefix}{self.caption_counts[kind]}{close_b}{text}", holder)

    def _mark_pending_caption(self):
        """캡션이 붙은 표나 그림을 목차에 등록하고 책갈피를 개체 안에 둔다. 개체가 표이면 첫 셀의 첫 문단, 그 밖은 개체를 담은 문단.
        Why 첫 셀: 책갈피가 표 개체 안에 있어 표를 옮기면 함께 이동. 캡션 문단 안에 두면 rhwp가 캡션을 표와 겹쳐 그림.
        Why 개체 기록 뒤: 셀 글자를 기록할 때 run을 다시 만들므로 그 전에 넣은 책갈피는 지워짐"""
        if not self.pending_caption:
            return
        kind, text, holder = self.pending_caption
        self.pending_caption = None
        cell = next(holder.element.iter(f"{HP}tc"), None)
        host = next(cell.iter(f"{HP}p")) if cell is not None else next(
            a for a in holder.element.iterancestors() if a.tag == f"{HP}p")
        self.toc_mark(kind, text, host)

    # ── 헤더 계위 ───────────────────────────────────────────────────────
    def heading(self, level: int, text: str):
        text = M.NUM_PREFIX_RE.sub("", text).strip()
        role = ("chapter", "section", "subsection", "ganada")[level - 1]
        if self.numbering.advance(level):
            self.pending_break = True
        aligned = self.binding and level == 1 and self.pending_break   # 제본용 쪽 맞춤: 새 쪽에서 시작하는 장
        if aligned and self.binding_plan and len(self.binding_starts) + 1 in self.binding_plan.chapters:
            self._blank_page()   # 앞 장이 홀수 쪽에서 끝나는 장: 빈 쪽 뒤의 홀수 쪽에서 시작
        label = M.heading_label(self.p, self.numbering.n, level, text)
        manual = self.p["numbering"] == "manual"
        p = self.para(role, label, no_heading=manual and level in (2, 3))
        if aligned:
            self.binding_starts.append(p.element)
        self.toc_mark(role, label, p)
        if level == 1 and self.p.get("caption_prefix"):   # 장별 <표 N-1>부터 재시작
            p.add_number_restart(kind="TABLE", number=1)
            p.add_number_restart(kind="PICTURE", number=1)
            self.caption_counts = {"TABLE": 0, "PICTURE": 0}

    # ── 표 ──────────────────────────────────────────────────────────────
    def table(self, e: M.Element):
        plan = M.table_plan(e, self.merge_mode)
        rows, hdr, aligns = plan["rows"], plan["hdr"], plan["aligns"]
        nrow, ncol = len(rows), len(rows[0])
        fit = e.data.get("fit")
        font = self._cell_font(fit)
        widths = e.data.get("split_widths") or M.table_col_widths(rows, e.data.get("colwidth"), self.table_max_w, font, e.text)
        if len(e.data["rows"]) > C.LONG_TABLE_ROWS and self.long_table_mode == "split" and not e.data.get("split_done"):
            for sub in M.split_long_table(e, widths):   # 물리 분할: 청크마다 제목행 재부착, 열 폭은 표 전체 기준
                self.table(sub)
            return
        table_w = sum(widths)
        self.gap()
        r = self._centered_refs(M.table_pos_role(bool(e.text), bool(self.p.get("fig_pos"))))
        unit = e.data.get("unit")
        sources = e.data.get("sources", [])
        head = 1 if unit else 0   # 단위 행: 머리글 위 투명 병합 셀 (표 우측 끝 정렬)
        engine_long = nrow > C.LONG_TABLE_ROWS and not e.data.get("split_done")   # 장표: 글자처럼 취급 해제 대상
        # 쪽 경계에서 나누는 표: 글자처럼 취급 해제 대상
        page_split = M.table_page_split(e, C.LONG_TABLE_PAGE_SPLIT["hwpx"] if engine_long else None, self.cell_break)
        break_before = self._take_break()   # 쪽 나눔은 표를 담은 문단에 적용 (앞의 빈 문단은 앞 쪽 끝에 남음)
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
        if self._pp_align(left_pp) not in ("LEFT", "JUSTIFY"):   # 왼쪽 정렬 스타일이 없는 양식은 표 내용 스타일을 왼쪽으로 파생
            left_pp = self._aligned_pp(left_pp, "LEFT")
        attached = M.one_line_attached(fit)   # 한 줄로 입력을 적용할 부속 행의 종류
        if unit:
            self._transparent_row(t, 0, ncol, unit, "unit", "RIGHT", fit, table_w if "unit" in attached else None)
        for k, src in enumerate(sources):   # 출처 행: 표 아래 투명 병합 셀, 왼쪽 정렬
            self._transparent_row(t, head + nrow + k, ncol, src, "source", "LEFT", fit, table_w if M.attached_row_kind(src) in attached else None)
        total_h = 0
        one_line = M.one_line_cells(fit, nrow, ncol)   # 한 줄로 입력을 적용할 칸. 셀의 한 줄로 입력 설정으로 기록
        tight: list[tuple[float, str]] = []     # 추정 자간이 알림 기준보다 작은 칸 (자간, 문구)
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
                cell.element.set("hasMargin", "1")   # cellMargin 값이 적용되려면 필요
                if is_head:
                    cell.element.set("header", "1")
                if (ri, ci) in one_line and val.strip() not in M.MERGE_MARKS:
                    sub_list = cell.element.find(f"{HP}subList")
                    if sub_list is not None:
                        sub_list.set("lineWrap", C.HWPX_LINE_WRAP_SQUEEZE)
                    self.one_line_count += 1
                    tight += M.tight_cell_lines(row, ci, widths, font)
        sz = t.element.find(f"{HP}sz")
        if sz is not None:   # 표 높이가 행 높이 합보다 크면 렌더러가 마지막 행을 늘여 그린다
            sz.set("height", str(total_h + C.ROW_BASE_H * head + sum(map(self._source_row_h, sources))))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:   # 글자처럼 취급하는 표는 문단 정렬을 따르므로 pos 정렬도 가운데로 맞춰 해석 충돌 제거
            pos.set("horzAlign", "CENTER")
        for ri, c0, c1 in plan["skipped"]:
            print(msg("warn_hmerge_overlap", row=ri, c0=c0, c1=c1))
        if tight:
            spacing, sample = min(tight)
            print(msg("warn_one_line_table", title=e.text or rows[0][0], n=len(tight), limit=C.ONE_LINE_WARN_SPACING,
                      item=msg("one_line_item_spacing"), value=f"{spacing:.0f}", text=M.shown_text(sample)[:C.ONE_LINE_SAMPLE_CHARS]))
        regions = plan["regions"]
        # 모든 행에서 왼쪽 칸에 병합된 열은 라이브러리가 병합할 때 격자에서 지움. 남은 열의 원고 열 번호를 kept에 기록
        kept = M.kept_columns(regions, nrow, ncol)
        if len(kept) < ncol:
            # 열이 지워지면 그 오른쪽 칸의 열 번호가 당겨지므로 오른쪽 영역부터 병합하여 남은 영역의 열 번호를 유지
            regions = sorted(regions, key=lambda reg: -reg[1])
        for r0, c0, r1, c1 in regions:   # 세로 병합(연속 동일 라벨, '^' 지시), 가로 병합('<' 지시), 두 방향이 겹친 직사각형 병합
            for rr in range(r0, r1 + 1):
                for cc in range(c0, c1 + 1):
                    if (rr, cc) != (r0, c0):
                        t.set_cell_text(head + rr, cc, "")
            t.merge_cells(head + r0, c0, head + r1, c1)
        if len(kept) != t.column_count:   # 라이브러리의 격자 정리 방식이 달라진 경우. 원고 열 번호를 그대로 사용
            kept = list(range(ncol))
        elif len(kept) < ncol:
            gone = ", ".join(str(ci + 1) for ci in range(ncol) if ci not in kept)
            print(msg("info_column_merged", title=e.text or rows[0][0], cols=gone))
        # 병합 뒤 실제 스팬 기준으로 선을 지정 (병합 셀이 표 끝까지 닿으면 그쪽 바깥선을 비운다)
        for tc in t.element.iter(f"{HP}tc"):
            addr, span = tc.find(f"{HP}cellAddr"), tc.find(f"{HP}cellSpan")
            if addr is None or span is None:
                continue
            c0, r0 = int(addr.get("colAddr")), int(addr.get("rowAddr"))
            c1 = c0 + int(span.get("colSpan")) - 1
            if r0 < head or r0 >= head + nrow:
                continue   # 단위 행과 출처 행은 투명
            # 격자 열 번호를 원고 열 번호로 환산 (지워진 열이 없으면 같은 값)
            c0, c1 = kept[c0], (kept[c1 + 1] - 1 if c1 + 1 < len(kept) else ncol - 1)
            sides = cell_sides(c0, c1, ncol)
            tc.set("borderFillIDRef", self._border_fill(sides, C.HEADER_FILL if r0 < head + hdr else None))
        if page_split:   # 한/글이 쪽 경계에서 표를 나누고 제목행 반복
            t.element.set("repeatHeader", "1")
            t.element.set("pageBreak", C.HWPX_PAGE_BREAK[page_split])
            if head:   # 한/글은 표 맨 위부터 이어진 제목 셀 행만 반복하므로 단위 행도 제목 셀로 지정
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
        """글자처럼 취급을 해제한 표의 앞뒤에 두는 바탕글 빈 문단"""
        for _ in range(C.LONG_TABLE_GAP_LINES):
            self.doc.add_paragraph("", **self.refs("body"))

    # ── 요약 상자 ───────────────────────────────────────────────────────
    def summary_title(self, text: str):
        """요약 상자 위의 제목 문단. 요약 제목 스타일이 없는 유저 양식은 대신 쓰는 스타일을 번호 없이 가운데 정렬로 출력"""
        if self.p.get("summary_title"):
            return self.para("summary_title", text)
        p = self.para(C.SUMMARY_TITLE_FALLBACK_ROLE, text, no_heading=True)
        p.element.set("paraPrIDRef", self._aligned_pp(p.element.get("paraPrIDRef"), "CENTER"))
        return p

    def summary(self, e: M.Element):
        """이어진 요약 줄을 표 폭 상한의 1행 1칸 표에 기록한다. 요약 줄마다 셀 문단 하나이며 조판 조정은 줄마다 적용.
        요약 스타일이 없는 유저 양식은 대신 쓰는 스타일의 글머리를 끄고 요약 표지를 본문 글자로 기입"""
        if e.data.get("title"):
            for _ in range(C.SUMMARY_TITLED_GAP_LINES if e.data.get("gap_before") else 0):   # 제목을 둔 상자 앞의 빈 문단 (본문 요소 뒤에 놓인 상자)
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
        t.element.set("numberingType", "NONE")   # 표 번호 집계에서 제외 (캡션 자동번호가 밀리지 않게 함)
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
        cell.element.set("hasMargin", "1")   # cellMargin 값이 적용되려면 필요
        cm = cell.element.find(f"{HP}cellMargin")
        if cm is not None:
            for side, value in C.SUMMARY_CELL_MARGIN.items():
                cm.set(side, str(value))
        height = M.summary_box_height(heights, self._para_gap(pp))   # 최소 높이. 내용이 넘치면 한/글이 행을 늘림
        cell.set_size(height=height)
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(height))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        for _ in range(C.SUMMARY_TITLED_GAP_LINES if e.data.get("gap_after") else 0):   # 제목을 둔 상자 뒤의 빈 문단 (요소가 이어지는 상자)
            self.doc.add_paragraph("", **self.refs("body"))

    # ── 그림 ────────────────────────────────────────────────────────────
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
        # 투명 1열 표에 그림을 넣고 표를 그림 번호 유형으로 지정. 내부 그림은 번호 집계에서 제외
        t = self.doc.add_table(1 + len(sources), 1, width=table_w, **r)
        self._object_paragraph().page_break = self._take_break()
        item = self.doc.media.add_image(data, fmt)
        cell = t.cell(0, 0)
        # 그림 셀 문단은 바탕글 스타일. 그림 앞뒤 간격은 표를 담은 문단의 그림 위치 스타일 여백이 담당하므로 셀 안에는 문단 여백을 두지 않음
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
        # 표 폭과 셀 높이 산정에 쓴 여백을 셀에 직접 기록. 라이브러리의 표 기본 여백이 바뀌어도 그림 크기와 셀 안 크기가 같음
        cell.element.set("hasMargin", "1")
        cm = cell.element.find(f"{HP}cellMargin")
        if cm is not None:
            cm.set("left", str(C.CELL_MARGIN_LR))
            cm.set("right", str(C.CELL_MARGIN_LR))
            cm.set("top", str(C.FIGURE_CELL_MARGIN_TB))
            cm.set("bottom", str(C.FIGURE_CELL_MARGIN_TB))
        cell_h = h_hu + 2 * C.FIGURE_CELL_MARGIN_TB   # 그림 높이 + 그림 셀 위아래 여백. 셀 안의 여유는 셀 여백이 담당
        cell.set_size(height=cell_h)
        attached = M.one_line_attached(e.data.get("fit"))   # 한 줄로 입력을 적용할 부속 행의 종류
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

    # ── 실행 ────────────────────────────────────────────────────────────
    def build(self, elems: list[M.Element], footnotes: dict, out: str):
        # 목차 스타일이 없는 양식은 목차를 생략. 본문 기록 전에 확인하여 쓰이지 않을 책갈피를 붙이지 않음
        if self.toc and not (self.p.get("toc_chapter") and self.p.get("toc_section")):
            print(msg("warn_no_toc_style"))
            self.toc = False
        frame = self.part_frame
        if frame and frame.lead:   # 구간 앞 안내 쪽. 구간의 첫 요소가 전체 문서와 같이 쪽 나눔 바로 뒤에 놓임 (M.PartFrame)
            self.numbering.n.update(frame.counters)
            self._guide_paragraph(frame.lead)
            self.pending_break = True
        for e in M.attach_block_notes(elems, self.source_layout):
            self.notes.enter(e.kind, e.level)
            self.fit = e.data.get("fit")
            if e.kind == "heading":
                self.heading(e.level, e.text)
                self.last_para = None   # 제목 뒤 출처 줄이 앞 절 문단의 각주로 붙지 않게 연결을 끊음
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                self.last_para = self.para(e.kind, e.text, footnotes)
                self.last_cp = str(self.refs(e.kind)["char_pr_id_ref"])
            elif e.kind == "summary":
                self.summary(e)
                self.last_para = None   # 상자 뒤 출처 줄이 상자 앞 문단의 각주로 붙지 않게 연결을 끊음
            elif e.kind == "unit":
                self.para("unit", e.text)
            elif e.kind == "source":   # 표·그림에 붙지 않은 출처 줄은 직전 문단의 각주로 이동
                if self.last_para is not None:
                    self._add_footnote(self.last_para, M.source_label(e.text)[1], self.last_cp)   # 각주는 출처 표기(`출처:` 등) 없이 출처 문구만 담음. `[^n]` 각주와 문구가 같아 통합 대상이 됨
                else:
                    self.para("note", e.text, footnotes)
            elif e.kind == "table":
                self.table(e)
            elif e.kind == "image":
                self.image(e)
            elif e.kind == "pagebreak":
                self.pending_break = True
        self.fit = None
        if frame and frame.trail:   # 구간 뒤 안내 쪽. 구간의 마지막 요소 뒤에 전체 문서와 같이 쪽 나눔이 옴
            self._guide_paragraph(frame.trail).page_break = True
        if frame and frame.notes:
            self._renumber_notes(frame.notes + 1)
        if self.toc or self.cover:
            self._front_matter(self.cover)
        self.set_page_number(self.page_number)
        # 머리말은 여백 확정 뒤에 생성. python-hwpx가 머리말 영역 폭을 생성 시점의 여백으로 한 번만 계산함
        self.set_header(self.header_spec)
        report = self.doc.validate()
        issues = getattr(report, "issues", [])
        if issues:
            print(msg("warn_schema", n=len(issues)))
            for it in list(issues)[:5]:
                print("   ", it)
        self.note_positions = self._note_positions()   # 표지와 목차가 구역을 나눈 뒤의 최종 위치
        self.binding_pages = self._binding_positions()
        save_hwpx(self.doc, out)
        self.doc.close()


def crossref_begin(field_id: str, command: str, ref_path: str, ref_type: str, content_type: str):
    """상호참조 필드 시작 컨트롤(hp:ctrl). 한/글이 저장하는 구조와 같게 기록한다.
    매개변수 이름과 값은 한/글 저장 파일 그대로 ("Fiexde" 철자 포함). Command의 뒤 숫자는 참조 내용을 뜻하는 저장값"""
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
    """책갈피 쪽 번호 상호참조를 run에 기록한다 (필드 시작, 저장값 글자, 필드 끝 순서).
    저장값은 한/글이 문서를 불러올 때 책갈피 위치의 쪽번호로 다시 계산한다"""
    field_id = new_object_id()
    run.append(crossref_begin(field_id, f"?{name};6;0;0;0;", f"?{name};", "TARGET_BOOKMARK", "OBJECT_TYPE_PAGE"))
    ET.SubElement(run, f"{HP}t").text = value
    ET.SubElement(ET.SubElement(run, f"{HP}ctrl"), f"{HP}fieldEnd", beginIDRef=field_id, fieldid=C.HWPX_CROSSREF_FIELD_ID)


def new_object_id() -> str:
    """개체와 필드의 인스턴스 id (python-hwpx가 표와 각주에 쓰는 범위와 같은 31비트 난수)"""
    return str(uuid.uuid4().int & 0x7FFFFFFF)


def save_hwpx(doc, path: str):
    """라이브러리는 임시 파일(권한 0600)을 옮겨 저장하므로 저장 뒤 일반 파일과 같은 권한으로 되돌린다"""
    doc.save(os.path.abspath(path))
    umask = os.umask(0)
    os.umask(umask)
    os.chmod(path, 0o666 & ~umask)


def cell_sides(c0: int, c1: int, ncol: int) -> list[str]:
    """셀 4변 중 선을 그을 변. 표 좌우 끝에 닿는 변은 비운다."""
    sides = ["top", "bottom", "left", "right"]
    if C.EDGE_OPEN_SIDES and c0 == 0:
        sides.remove("left")
    if C.EDGE_OPEN_SIDES and c1 == ncol - 1:
        sides.remove("right")
    return sides


def parse_header_spec(spec: str) -> tuple[str, str]:
    """머리말 문구와 정렬값. Why 정렬값 검증: 문서에 없는 값의 처리가 형식마다 달라서(HWPX는 다른 정렬로 대체, DOCX는 트레이스백) 두 형식 모두 같은 오류로 중단"""
    parts = spec.split(";")
    align = next((kv.split("=", 1)[1].strip().upper() for kv in parts[1:] if kv.strip().lower().startswith("align=")), "RIGHT")
    if align not in C.HEADER_ALIGNS:
        sys.exit(msg("err_header_align", value=align, allowed="|".join(C.HEADER_ALIGNS)))
    return parts[0].strip(), align


def parse_cover(spec: str | None) -> dict | None:
    return dict(kv.split("=", 1) for kv in spec.split(";") if "=" in kv) if spec else None


def repair_manifest(path: str) -> int:
    """content.hpf의 opf:item을 header.xml의 binItem 및 BinData 파일과 대조하고 누락분을 등록한다.
    python-hwpx 6.5.0은 목차나 표지를 넣은 문서에서 이미지 여러 개 중 첫 항목만 매니페스트에 등록하며,
    이 경우 한/글이 나머지 그림을 열지 못한다. 정합하면 파일을 건드리지 않는다."""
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
    """build 명령의 HWPX 경로. 조판을 마친 Builder(각주 인용 기록 포함)를 돌려준다"""
    workdir = tempfile.mkdtemp(prefix="blockwriter_")   # 내장 양식 스켈레톤 보관. 조판이 끝나면 삭제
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
    elif refs:   # 한/글은 문서를 불러올 때 쪽 참조를 다시 계산하므로 저장값은 자리 표시 값으로 둔다
        print(msg("toc_hwpx", n=len(b.toc_items), refs=refs, mark=toc_refs.PLACEHOLDER))
    elif b.toc_items:
        print(msg("toc_no_numbers", n=len(b.toc_items), fmt="hwpx"))
    return b


# ── 유저 양식에서 스켈레톤 추출 ────────────────────────────────────────────────
# 역할별 후보 스타일 이름. 내장 양식 이름을 먼저 두고 보고서 양식에 흔한 짧은 이름을 뒤에 둔다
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
    """유저 양식에서 header.xml과 본문 구역의 쪽 설정만 남긴 빈 양식과 프로파일 초안을 만든다."""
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
                 r"\1\3", hpf)   # 작성자와 일시 메타데이터 제거
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for it in src.infolist():
            n = it.filename
            if n.startswith("BinData/") or re.match(r"Contents/section[1-9]", n) or n == "Preview/PrvImage.png":
                continue
            data = src.read(n)
            if n == "Contents/section0.xml":
                data = (first + "</hs:sec>").encode("utf-8")
            elif n == "Preview/PrvText.txt":
                data = b""   # 원본 미리보기 텍스트 제거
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
    if spec.get("cells"):   # "라벨 > right" 경로로 표 셀 채우기
        try:
            from hwpx_automation.forms import fill_by_path
        except ImportError as ex:
            sys.exit(msg("err_no_hwpx", err=ex))
        res = fill_by_path(doc, spec["cells"])
        print(msg("fill_cells", ok=res["applied_count"], fail=res["failed_count"]))
        for f in res.get("failed", []):   # 실패 사유 예: 라벨이 문서에 여러 번 나옴(ambiguous label)
            print(msg("fill_cell_failed", path=f.get("path"), reason=f.get("reason")))
    save_hwpx(doc, out or src)
    print(msg("fill_ok", n=total, out=out or src))


def check(path: str, expect: str) -> int:
    """스키마 검증, 이미지 매니페스트 정합, rhwp 기대 조건 대조. 기대 조건 불일치를 포함한 이슈 수를 반환."""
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
