"""Markdown 원고를 요소 목록으로 바꾸고, 형식과 무관한 조판 계산(표 열 폭, 정렬, 병합, 그림 크기)을 한다.
HWPX와 DOCX 조판기는 모두 이 모듈의 결과를 쓴다."""
from __future__ import annotations

import copy
import dataclasses
import io
import math
import os
import re
import sys
import unicodedata
import urllib.request
import zipfile
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

import config as C
from config import msg


@dataclass
class Element:
    kind: str                # heading square circle dash dot note summary summary_title unit colwidth pagesplit source table table_caption image pagebreak fit
    text: str = ""
    level: int = 0           # heading: 1-4
    data: dict = field(default_factory=dict)


HEADING_RE = re.compile(r"^(#{1,4})\s+(.*)$")
BULLET_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
IMAGE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
IMAGE_TEXT_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")   # 본문 글자 안에 남은 그림 표기 (그림으로 읽지 못한 줄의 린트)
TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
COL_WIDTH_SEP_RE = re.compile(r"[,，\s]+")
FOOTNOTE_DEF_RE = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
FOOTNOTE_REF_RE = re.compile(r"\[\^[^\]]+\]")   # 본문 안의 각주 인용 표기
# 강조 표기는 별표 안쪽 양끝이 빈칸이 아닌 글자이고 바깥쪽에 별표가 이어지지 않는 경우에만 인식
# Why: 유의수준 범례('*p<0.05, **p<0.01') 등 글자 그대로 쓴 별표를 강조 표기와 구분
EMPHASIS_RE = r"(?<!\*){mark}[^*\s](?:[^*]*[^*\s])?{mark}(?!\*)"
INLINE_RE = re.compile("(" + "|".join(EMPHASIS_RE.format(mark=m) for m in (r"\*{3}", r"\*\*", r"\*"))
                       + r"|`[^`]+`|<sup>.*?</sup>|<sub>.*?</sub>|\^[^^\s]+\^|\[\^[^\]]+\])")
# 백슬래시 이스케이프. 백슬래시 뒤의 ASCII 문장부호는 표기 역할 없이 글자 그대로 출력 (CommonMark와 같은 대상 문자). 백틱 구간 안은 제외
# How: 원고를 읽을 때 이스케이프한 글자를 유니코드 비문자(U+FDD0부터 32자)로 바꿔 두고 문서를 저장한 뒤 글자로 되돌림
# Why: 원고 해석과 조판의 모든 경로가 이스케이프한 글자를 표기로 읽지 않게 함. 비문자는 문서에 쓰이지 않는 코드 값
ESCAPABLE = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"
ESCAPE_RE = re.compile(r"(`[^`\n]+`)|\\([" + re.escape(ESCAPABLE) + "])")
ESCAPE_HOLD = {ch: chr(0xFDD0 + i) for i, ch in enumerate(ESCAPABLE)}
ESCAPE_RELEASE = {ord(hold): ch for ch, hold in ESCAPE_HOLD.items()}
XML_ENTITIES = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;"}
ESCAPE_RELEASE_XML = {code: XML_ENTITIES.get(ch, ch) for code, ch in ESCAPE_RELEASE.items()}
ESCAPE_HOLD_BYTES = b"\xef\xb7"            # 자리 표시 문자의 UTF-8 앞 2바이트 (저장 파일에서 대상 항목을 찾는 용도)
ESCAPE_XML_SUFFIXES = (".xml", ".hpf")     # 글자를 담는 압축 항목


def hold_escapes(text: str) -> str:
    """이스케이프한 글자를 자리 표시 문자로 바꾼다. 백틱 구간은 그대로 둔다"""
    return ESCAPE_RE.sub(lambda m: m.group(1) or ESCAPE_HOLD[m.group(2)], text)


def release_escapes(text: str) -> str:
    """자리 표시 문자를 이스케이프한 글자로 되돌린다"""
    return text.translate(ESCAPE_RELEASE)


def release_escapes_in_file(path: str) -> None:
    """저장한 문서(zip)의 XML 항목에 남은 자리 표시 문자를 글자로 되돌린다. 항목 순서와 압축 방식은 유지한다.
    Why 저장 뒤: 글자를 문서에 기록하는 경로(문단, 셀, 캡션, 목차, 책갈피 이름 등)가 여럿이므로 저장 파일에서 한 번에 처리"""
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
SQUARE_MARK = ("□", "■", "☐")
CIRCLE_MARK = ("○", "❍", "◦", "ㅇ")
NOTE_MARK = ("※", "* ")   # '*' 주석은 뒤에 공백이 있을 때만. '*기울임*'과 '**굵게**'로 시작하는 줄은 서술
MERGE_MARKS = ("^", "<")  # 병합 지시 셀. 내용이 없으므로 폭, 줄 수, 정렬 결정에서 제외
NULL_CELL_MARKS = ("-",)  # 값이 없는 셀의 표기. 열 정렬과 관계없이 가운데 정렬 (cell_align)
NUMERIC_CELL = re.compile(r"^[-+±(]?[\d,]+(?:\.\d+)?%?\)?$")
BULLET_PREFIXES = ("·", "•", "ㆍ", "∙", "○", "◦", "❍", "□", "■", "※", "- ", "▪")
CELL_BULLET_MARKS = ("◦", "○", "ㅇ", "·", "•", "ㆍ")   # 셀 ◦ 글머리 스타일로 바꾸는 줄 머리 기호
CELL_MARK_RE = re.compile(r"^\s*[◦○ㅇ·•ㆍ-]\s*")        # 셀 글머리 줄에서 지우는 머리 기호와 뒤 빈칸


def _alt(tokens) -> str:
    """원고 표기 토큰의 정규식 선택지. 토큰 안의 공백은 빈칸 유무와 관계없이 일치 ('열 폭'은 '열폭'과도 일치)"""
    return "|".join(r"\s*".join(re.escape(w) for w in t.split()) for t in tokens)


def _format_re(fmt: str, fields: dict[str, str]) -> str | None:
    """라벨 형식이 쓰는 번호의 정규식 ('Chapter {n}. ' → 'Chapter\\s*\\d+\\s*\\.'). 형식에 번호가 없으면 None"""
    parts = re.split(r"\{(\w+)\}", fmt)   # 글자, 자리표시, 글자, 자리표시, ...
    if not any(parts[1::2]):
        return None
    words = [p for i, part in enumerate(parts)
             for p in ([fields[part]] if i % 2 else [re.escape(w) for w in part.split()])]
    return r"\s*".join(words)


def compile_notation():
    """현재 라벨(기본 토큰과 라벨 파일이 추가한 토큰)로 원고 표기 정규식을 만듦.
    build는 라벨 파일을 읽은 뒤 다시 호출. 라벨 파일의 번호 형식으로 쓴 헤더 번호도 제N장, 가.와 같이 제거"""
    global CAPTION_RE, FIG_CAPTION_RE, UNIT_RE, COL_WIDTH_RE, SOURCE_RE, SOURCE_PAREN_RE, NUM_PREFIX_RE, FIT_RE, PAGE_SPLIT_RE
    global SUMMARY_RE, SUMMARY_TITLE_RE
    src = C.label("notation.source")
    paren = [t for t in src if t in C.SOURCE_PAREN_TOKENS or t not in C.LABEL_DEFAULTS["notation"]["source"]]
    CAPTION_RE = re.compile(rf"^[<＜]\s*(?:{_alt(C.label('notation.table'))})\s*[^>＞]*[>＞]\s*(.*)$")
    FIG_CAPTION_RE = re.compile(rf"^\[\s*(?:{_alt(C.label('notation.figure'))})\s*[^\]]*\]\s*(.*)$")
    UNIT_RE = re.compile(rf"^\(\s*(?:{_alt(C.label('notation.unit'))})\s*[:：].*\)$")
    COL_WIDTH_RE = re.compile(rf"^\(\s*(?:{_alt(C.label('notation.colwidth'))})\s*[:：]\s*(.*)\)$")
    FIT_RE = re.compile(rf"^\(\s*(?:{_alt(C.label('notation.fit'))})\s*({_alt(C.FIT_RANGE_WORDS)})?\s*(?:[:：]\s*(.*))?\)$")
    PAGE_SPLIT_RE = re.compile(rf"^\(\s*(?:{_alt(C.label('notation.pagesplit'))})\s*[:：]\s*(.*)\)$")
    SUMMARY_RE = re.compile(rf"^\(\s*(?:{_alt(C.label('notation.summary'))})\s*[:：]\s*(.*)\)$")
    SUMMARY_TITLE_RE = re.compile(rf"^\(\s*(?:{_alt(C.label('notation.summary_title'))})\s*[:：]\s*(.*)\)$")
    SOURCE_RE = re.compile(rf"^(?:[(（]\s*(?:{_alt(paren)})\s*[)）]|(?:{_alt(src)})\s*[:：])")
    SOURCE_PAREN_RE = re.compile(rf"^[(（]\s*({_alt(paren)})\s*[)）]\s*")
    extra = [_format_re(C.label(f"formats.{lv}").split("{t}")[0], dict.fromkeys(("n", "c", "s", "ss"), r"\d+"))
             for lv in ("chapter", "section", "subsection") if C.label(f"formats.{lv}") is not None]
    if C.label("letters") != C.LABEL_DEFAULTS["letters"]:
        extra.append(_format_re(C.label("letters.format"), {"x": "[" + "".join(map(re.escape, C.label("letters.items"))) + "]"}))
    NUM_PREFIX_RE = re.compile(r"^(제\s*\d+\s*장|\d+(?:\.\d+)*\.?|[가-힣]\.%s)\s+" % "".join("|" + p for p in extra if p))


compile_notation()


def _strip_marker(text: str, marks: tuple) -> str | None:
    for m in marks:
        if text.startswith(m):
            return text[len(m):].lstrip()
    return None


def parse_markdown(path: str) -> tuple[list[Element], dict[str, str]]:
    lines = hold_escapes(Path(path).read_text(encoding="utf-8")).splitlines()
    footnotes: dict[str, str] = {}
    # 불릿 계위는 들여쓰기 폭의 순위로 결정 (폭 값 자체는 원고마다 다름)
    indents = sorted({len(m.group(1).expandtabs(4)) for ln in lines if (m := BULLET_RE.match(ln))})
    elems: list[Element] = []
    i = 0
    blank = False   # 직전 줄이 빈 줄인지. 표·그림 뒤 ※ 줄은 빈 줄로 띄우면 블록에 붙지 않는다
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        i += 1
        if not stripped:
            blank = True
            continue
        gap, blank = blank, False
        if m := FOOTNOTE_DEF_RE.match(stripped):
            footnotes[m.group(1)] = m.group(2)
            continue
        if stripped == "---":
            elems.append(Element("pagebreak"))
            continue
        if m := FIT_RE.match(stripped):
            elems.append(Element("fit", stripped, data={"range": C.FIT_RANGE_WORDS.get(m.group(1)), "spec": m.group(2) or ""}))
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
            k = i
            while i < len(lines) and not lines[i].strip():
                i += 1
            blank = i > k
            # 빈 줄 뒤 다음 표 캡션 바로 위에 쓴 단위 줄은 다음 표의 캡션 앞 단위 줄이므로 남겨 두어 다음 표가 흡수
            opens_next = blank and i + 1 < len(lines) and _opens_table(lines[i + 1])
            if i < len(lines) and UNIT_RE.match(lines[i].strip()) and not tbl.data.get("unit") and not opens_next:
                tbl.data["unit"] = lines[i].strip()   # 표 뒤에 쓴 단위 줄도 표 위 단위 행으로
                i += 1
                blank = False
            elems.append(tbl)
            continue
        if m := IMAGE_RE.match(stripped):
            elems.append(Element("image", m.group(1).strip(),
                                 data={"path": release_escapes(m.group(2).strip()), "base": os.path.dirname(os.path.abspath(path))}))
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
        if m := COL_WIDTH_RE.match(stripped):
            elems.append(Element("colwidth", m.group(1).strip()))
            continue
        if m := PAGE_SPLIT_RE.match(stripped):
            elems.append(Element("pagesplit", m.group(1).strip()))
            continue
        if m := SUMMARY_TITLE_RE.match(stripped):
            elems.append(Element("summary_title", m.group(1).strip()))
            continue
        if m := SUMMARY_RE.match(stripped):   # 요약 줄. 문구 없는 줄은 버림
            if text := m.group(1).strip():
                elems.append(Element("summary", text))
            continue
        if stripped.startswith(">"):   # 인용 줄은 내용으로 역할 결정 (출처 표기면 출처, 아니면 주석)
            body = stripped.lstrip("> ").strip()
            if SOURCE_RE.match(body):
                body, i = _read_source(lines, i, body)
                elems.append(Element("source", SOURCE_PAREN_RE.sub(r"\1: ", body), data={"gap": gap}))
            else:   # '> ※ 내용'도 '※ 내용'과 같게 기호를 떼어 저장 (본문 주석에서 기호 중복 방지)
                t = _strip_marker(body, NOTE_MARK)
                elems.append(Element("note", body if t is None else t,
                                     data={"gap": gap, "mark": "※" if t is None else body[0]}))
            continue
        if SOURCE_RE.match(stripped):
            stripped, i = _read_source(lines, i, stripped)
            elems.append(Element("source", SOURCE_PAREN_RE.sub(r"\1: ", stripped)))
            continue
        if (t := _strip_marker(stripped, SQUARE_MARK)) is not None:
            elems.append(Element("square", t))
            continue
        if (t := _strip_marker(stripped, NOTE_MARK)) is not None:
            if SOURCE_RE.match(t):
                t, i = _read_source(lines, i, t)
            elems.append(Element("note", t, data={"gap": gap, "mark": stripped[0]}))
            continue
        if m := BULLET_RE.match(raw):
            indent = len(m.group(1).expandtabs(4))
            rank = indents.index(indent) if indent in indents else len(indents)
            body = m.group(2).strip()
            if (t := _strip_marker(body, CIRCLE_MARK)) is not None:
                elems.append(Element("circle", t))
            elif (t := _strip_marker(body, SQUARE_MARK)) is not None:
                elems.append(Element("square", t))
            elif (t := _strip_marker(body, NOTE_MARK)) is not None:
                elems.append(Element("note", t, data={"gap": gap, "mark": body[0]}))
            else:
                elems.append(Element(("circle", "dash", "dot")[min(rank, 2)], body))
            continue
        if (t := _strip_marker(stripped, CIRCLE_MARK)) is not None:
            elems.append(Element("circle", t))
            continue
        elems.append(Element("circle", stripped))   # 기호 없는 일반 문단은 ○ 서술
    return _merge_summary(_apply_fit(elems)), footnotes


def _merge_summary(elems: list[Element]) -> list[Element]:
    """이어진 요약 줄을 요약 상자 하나(summary 요소)로 모은다. 줄은 data['lines'], 줄마다 받은 조판 조정은 data['fits']에 줄 순서대로 둔다.
    요약 상자 제목 줄은 바로 뒤 상자의 data['title']로 옮긴다. 상자가 뒤따르지 않는 제목 줄은 남겨 lint가 알린다.
    제목을 둔 상자는 앞뒤 요소와의 간격 여부를 data['gap_before'], data['gap_after']에 둔다 (본문 요소 뒤에 놓이면 앞, 요소가 이어지면 뒤).
    Why 조판 조정 적용 뒤: 요약 줄 하나가 조판 조정 줄의 요소 하나이며 줄 사이의 조판 조정 줄이 상자를 나누지 않음"""
    out: list[Element] = []
    title = None
    for e in elems:
        if e.kind != "summary":
            if title is not None:
                out.append(title)
            title = e if e.kind == "summary_title" else None
            if title is None:
                out.append(e)
            continue
        box = out[-1] if out and out[-1].kind == "summary" and title is None else None
        if box is None:
            box = Element("summary", e.text, data={"lines": [], "fits": [], "title": title.text if title else ""})
            box.data["gap_before"] = bool(title and out and out[-1].kind not in C.SUMMARY_TITLED_GAP_KINDS_NONE)
            if title is not None and title.data.get("fit_issues"):
                box.data["fit_issues"] = list(title.data["fit_issues"])
            title = None
            out.append(box)
        box.data["lines"].append(e.text)
        box.data["fits"].append(e.data.get("fit"))
        if e.data.get("fit_issues"):
            box.data.setdefault("fit_issues", []).extend(e.data["fit_issues"])
    if title is not None:
        out.append(title)
    for i, e in enumerate(out):
        if e.kind == "summary":
            e.data["gap_after"] = bool(e.data["title"]) and i < len(out) - 1
    return out


def summary_line(text: str) -> tuple[str, int]:
    """요약 줄에서 각주 인용 표기를 뺀 문구와 뺀 인용 수. 요약 상자는 각주 없이 조판하며 출처는 요약 대상 본문에 둠"""
    kept, dropped = FOOTNOTE_REF_RE.subn("", text)
    return kept.strip(), dropped


def _read_source(lines: list[str], i: int, first: str) -> tuple[str, int]:
    """출처 구분 기호로 끝난 출처 줄의 다음 줄을 같은 출처 행의 줄로 이어 읽는다. 줄 경계는 '\\n'으로 남긴다"""
    parts = [first]
    while parts[-1].endswith(C.SOURCE_SEP) and i < len(lines) and _is_source_tail(lines[i]):
        parts.append(lines[i].strip().lstrip("> ").strip())
        i += 1
    return "\n".join(parts), i


def _is_source_tail(line: str) -> bool:
    """출처 행에 이어 붙일 수 있는 줄. 빈 줄과 다른 원고 표기로 시작하는 줄은 제외"""
    s = line.strip().lstrip("> ").strip()
    if not s or s == "---" or s.startswith(("|", "#", "!")) or BULLET_RE.match(line):
        return False
    if _strip_marker(s, SQUARE_MARK + CIRCLE_MARK + NOTE_MARK) is not None:
        return False
    return not any(rx.match(s) for rx in (SOURCE_RE, UNIT_RE, CAPTION_RE, FIG_CAPTION_RE, COL_WIDTH_RE, PAGE_SPLIT_RE, FIT_RE,
                                          SUMMARY_RE, SUMMARY_TITLE_RE, FOOTNOTE_DEF_RE))


SOURCE_SPLIT_RE = re.compile(rf"(?<={re.escape(C.SOURCE_SEP)})\s+")   # 출처 구분 기호 뒤의 빈칸과 줄 경계


ROW_BREAK_RE = re.compile(r"[ \t]*<br>[ \t]*")   # 출처 행과 ※ 주석 행의 강제 줄바꿈 표기. 앞뒤 빈칸은 줄 끝과 줄 머리에 남지 않게 함께 제거


def row_breaks(text: str) -> str:
    """투명 행 문구의 <br> 표기를 강제 줄바꿈('\\n')으로 바꾼다. 출처 줄 나눔 방식을 적용한 뒤에 바꾸므로 이어쓰기 고정에서도 유지됨.
    Why: 줄 정리의 줄바꿈 처리. 1-2글자만 넘어간 줄을 의미 단위의 앞에서 나누어 명칭이 어색하게 갈라지지 않게 함"""
    return ROW_BREAK_RE.sub("\n", text)


def source_lines(text: str, layout: str) -> list[str]:
    """출처 행의 조판 줄. auto는 원고에 쓴 줄 그대로, break는 출처마다 한 줄, inline은 한 줄로 이음"""
    if layout == "break":
        return SOURCE_SPLIT_RE.split(text)
    lines = text.split("\n")
    return lines if layout == "auto" else [" ".join(lines)]


def source_label(text: str) -> tuple[str, str]:
    """출처 행 문구를 출처 표기('자료:')와 뒤 문구로 나눈다. 출처 표기가 없으면 표기는 빈 문자열"""
    m = SOURCE_RE.match(text)
    return (m.group(0), text[m.end():].lstrip(" ")) if m else ("", text)


def row_label(text: str) -> tuple[str, str]:
    """투명 출처 행 문구를 앞 표기(출처 표기 '자료:' 또는 주석 기호 '※', '*')와 뒤 문구로 나눈다. 표기가 없으면 표기는 빈 문자열.
    Why: 두 표기 모두 뒤에 탭을 두고 내어쓰기하여 둘째 줄을 첫 줄 문구의 시작 위치에 맞춤. 기호는 본문 글자로 남아 한/글에서 일반 글자처럼 수정 가능"""
    label, body = source_label(text)
    if label:
        return label, body
    mark = next((m.strip() for m in NOTE_MARK if text.startswith(m)), "")
    return (mark, text[len(mark):].lstrip(" ")) if mark else ("", text)


FIT_ITEM_RE = re.compile(r"^(.+?)\s*([+-]?\d+(?:\.\d+)?)\s*(?:%p|%)?$")   # 조판 조정 줄의 항목 하나 ('장평 -3')
# 조판 조정 줄의 한 줄로 입력 항목 ('한 줄', '한 줄 3-6열'). 항목 이름의 낱말 사이 빈칸은 유무와 관계없이 일치하고 뒤의 글자는 대상 지정
ONE_LINE_RE = re.compile(r"^(?:%s)(?![A-Za-z])\s*(.*)$" % "|".join(r"\s*".join(map(re.escape, w.split())) for w in C.FIT_ONE_LINE_WORDS),
                         re.IGNORECASE)
ONE_LINE_SPAN_RE = re.compile(r"^(\d+)(?:-(\d+))?(\D*)$")   # 번호 하나('3') 또는 구간('3-6')과 뒤에 붙여 쓴 낱말('3-6열')


@dataclass(frozen=True)
class OneLine:
    """한 줄로 입력 항목 하나의 대상. cols와 rows는 표의 열 번호와 행 번호 (1부터, None은 지정 없음), attached는 부속 행의 종류.
    열과 행을 함께 지정한 항목은 겹치는 칸, 한쪽만 지정한 항목은 그 열이나 행의 모든 칸이 대상"""
    cols: frozenset | None = None
    rows: frozenset | None = None
    attached: frozenset = frozenset()

    @property
    def whole(self) -> bool:
        """대상 지정이 없는 항목. 표의 모든 칸과 부속 행이 대상"""
        return self.cols is None and self.rows is None and not self.attached

    @property
    def picks_cells(self) -> bool:
        """표의 칸을 고르는 항목. 부속 행 이름만 적은 항목은 칸을 고르지 않음"""
        return self.cols is not None or self.rows is not None or not self.attached


def parse_one_line(spec: str) -> OneLine | None:
    """한 줄로 입력 항목의 대상 지정 글자('3-6열', '2-4행', '3-6열 2-4행', '출처', 'cols 3-6 rows 2-4')를 읽는다. 읽지 못하면 None.
    번호 뒤에 붙여 쓴 낱말('3-6열')과 번호 앞에 띄어 쓴 낱말('cols 3-6')이 번호의 종류를 정하고 낱말이 없는 번호는 열 번호"""
    picked: dict[str, set[int]] = {"cols": set(), "rows": set()}
    attached: set[str] = set()
    pending: list[int] = []   # 종류가 아직 정해지지 않은 번호 ('2 4-6열'의 2)
    axis, after_name = None, False
    for token in spec.lower().split():
        word_axis = "cols" if token in C.FIT_COLUMN_WORDS else "rows" if token in C.FIT_ROW_WORDS else None
        if word_axis:
            if pending:   # '3-6 열'처럼 번호 뒤에 띄어 쓴 낱말
                picked[word_axis].update(pending)
                pending = []
            elif not (after_name and word_axis == "rows"):   # '출처 행'의 '행'은 부속 행 이름에 속한 낱말
                axis = word_axis
            after_name = False
            continue
        after_name = False
        name = next((token[:-len(w)] for w in C.FIT_ROW_WORDS if token.endswith(w) and token[:-len(w)] in C.FIT_ATTACHED_WORDS), token)
        if name in C.FIT_ATTACHED_WORDS:
            attached.add(C.FIT_ATTACHED_WORDS[name])
            after_name = True
            continue
        span = ONE_LINE_SPAN_RE.match(token)
        if span is None or int(span.group(1)) < 1 or int(span.group(2) or span.group(1)) < int(span.group(1)):
            return None
        numbers = range(int(span.group(1)), int(span.group(2) or span.group(1)) + 1)
        suffix = span.group(3)
        suffix_axis = "cols" if suffix in C.FIT_COLUMN_WORDS else "rows" if suffix in C.FIT_ROW_WORDS else None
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
    """조판 조정 줄의 값을 {항목: 증감}으로 읽는다. 한 줄로 입력 항목은 {FIT_ONE_LINE: 항목마다의 대상(OneLine)을 담은 튜플}.
    읽지 못한 조각은 따로 돌려준다"""
    vals: dict[str, float] = {}
    bad: list[str] = []
    specs: list[str] = []   # 한 줄로 입력 항목마다의 대상 지정 글자
    open_spec = False       # 직전 조각이 대상을 지정한 한 줄로 입력 항목. 쉼표로 이어 쓴 지정('한 줄 2, 4-6열')을 같은 항목으로 읽음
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
        key = C.FIT_KEYS.get(re.sub(r"\s+", "", m.group(1)).lower()) if m else None
        if key is None:
            bad.append(piece)
        else:
            vals[key] = float(m.group(2))
    if specs:
        vals[C.FIT_ONE_LINE] = tuple(parse_one_line(s) for s in specs)
    return vals, bad


def _apply_fit(elems: list[Element]) -> list[Element]:
    """조판 조정 줄을 대상 요소의 data['fit']으로 옮기고 요소 목록에서 뺀다. 단독 줄의 대상은 바로 다음 요소, 시작 줄의 대상은 끝 줄 앞까지의 요소.
    읽지 못한 값, 끝 줄이 없는 시작 줄, 시작 줄이 없는 끝 줄은 뒤 요소의 data['fit_issues']에 남겨 lint가 알린다"""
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
                issues.append(msg("lint_fit_figure_target", text=once_text))
            if issues:
                e.data["fit_issues"], issues = issues, []
            once = None
            out.append(e)
            continue
        vals, bad = parse_fit(e.data["spec"])
        issues += [msg("lint_fit_value", text=e.text, piece=p) for p in bad]
        if e.data["range"] == "end":
            if ranged is None:
                issues.append(msg("lint_fit_no_begin", text=e.text))
            ranged = None
        elif e.data["range"] == "begin":
            ranged = vals
        else:
            once, once_text = vals, e.text
    if ranged is not None:
        issues.append(msg("lint_fit_no_end"))
    if issues and out:
        out[-1].data.setdefault("fit_issues", []).extend(issues)
    return out


def fit_value(key: str, base: float, fit: dict | None) -> float:
    """스타일 값에 조판 조정의 증감을 더한 값 (장평, 자간, 줄 간격). 한/글이 받는 범위 안으로 제한"""
    low, high = C.FIT_BOUNDS[key]
    return min(high, max(low, base + (fit or {}).get(key, 0)))


def fit_line_scale(base: float | None, fit: dict | None) -> float:
    """조판 조정의 줄 간격 증감이 줄 높이에 주는 배율. 표 행의 최소 높이에 곱한다"""
    return fit_value("line", base, fit) / base if base and (fit or {}).get("line") else 1.0


def one_line_cells(fit: dict | None, nrow: int, ncol: int) -> frozenset:
    """한 줄로 입력을 적용할 표의 칸 (행, 열, 0부터). 행 번호는 머리글 행을 포함한 표의 행.
    항목 하나에 열과 행을 함께 지정하면 겹치는 칸, 한쪽만 지정하면 그 열이나 행의 모든 칸, 지정이 없으면 모든 칸. 여러 항목의 대상은 모두 적용.
    병합한 칸은 병합의 첫 칸(왼쪽 위)의 위치로 판단"""
    cells: set[tuple[int, int]] = set()
    for item in (fit or {}).get(C.FIT_ONE_LINE) or ():
        if not item.picks_cells:
            continue
        rows = range(nrow) if item.rows is None else [r - 1 for r in item.rows if r <= nrow]
        cols = range(ncol) if item.cols is None else [c - 1 for c in item.cols if c <= ncol]
        cells.update((r, c) for r in rows for c in cols)
    return frozenset(cells)


def one_line_attached(fit: dict | None) -> frozenset:
    """한 줄로 입력을 적용할 부속 행의 종류 (unit, source, note). 이름을 적은 종류와 대상 지정이 없는 항목의 모든 종류"""
    kinds: set[str] = set()
    for item in (fit or {}).get(C.FIT_ONE_LINE) or ():
        kinds.update(C.FIT_ATTACHED_KINDS if item.whole else item.attached)
    return frozenset(kinds)


def attached_row_kind(text: str) -> str:
    """표와 그림 아래 투명 행의 종류. 주석 기호로 시작하는 행은 note, 그 밖의 행은 source"""
    return "note" if not source_label(text)[0] and any(text.startswith(m) for m in NOTE_MARK) else "source"


def chunk_fit(fit: dict | None, start: int, count: int) -> dict | None:
    """물리 분할한 청크 표의 조판 조정. 한 줄로 입력의 행 번호를 청크의 행 번호로 옮긴다.
    청크는 머리글 행(1행) 뒤에 원래 표의 start행(0부터)부터 count개 행을 둔 표. 청크 밖의 행 번호는 뺀다"""
    items = (fit or {}).get(C.FIT_ONE_LINE)
    if not items:
        return fit
    moved = tuple(item if item.rows is None else dataclasses.replace(
        item, rows=frozenset(1 if r == 1 else r - start + 1 for r in item.rows if r == 1 or start < r <= start + count)) for item in items)
    return {**fit, C.FIT_ONE_LINE: moved}


def squeeze_spacing(text: str, style: "LineStyle", inner_w: float, space_em: float, slack: float = 0.0) -> float:
    """글자를 안쪽 폭 inner_w의 한 줄에 담는 데 필요한 자간 증감의 추정값 (%p, 0 이하). 이미 한 줄에 담기는 글자는 0.
    한/글의 한 줄로 입력은 자간을 줄여 글자를 한 줄에 담으므로 이 값으로 압축의 정도를 추정.
    글자 폭의 합은 글자 크기 x (글꼴 폭 x 장평 + 자간)의 합이므로 넘친 폭을 글자 수와 글자 크기로 나눈 값이 글자마다 줄일 자간"""
    count = len(shown_text(text))
    over = style.text_hu(text, space_em) - inner_w
    return -over * 100 / (count * style.size_hu) if count and over > 0 else 0.0


def squeeze_ratio(text: str, style: "LineStyle", inner_w: float, space_em: float, slack: float = 0.0) -> float:
    """글자를 안쪽 폭 inner_w의 한 줄에 담는 데 필요한 장평 증감의 추정값 (%p, 0 이하의 정수). 이미 한 줄에 담기는 글자는 0.
    글자 폭의 합에서 장평에 비례하는 부분(글꼴 폭 x 장평)만 줄어들므로 자간이 차지하는 폭을 뺀 나머지 폭의 비율로 계산.
    slack은 줄 폭에서 남기는 여유(줄 폭 대비 비율). 장평은 정수 %로 기록하므로 내림"""
    text_w = style.text_hu(text, space_em) - style.lead_hu
    room = inner_w * (1 - slack) - style.lead_hu
    spacing_w = len(shown_text(text)) * style.size_hu * style.spacing / 100
    if text_w <= room or text_w - spacing_w <= 0:
        return 0.0
    return min(0.0, math.floor(style.ratio * (room - spacing_w) / (text_w - spacing_w)) - style.ratio)


def squeezed(fit: dict | None, delta: float) -> dict | None:
    """장평 증감 delta를 더한 조판 조정. 한 줄로 입력을 장평으로 옮겨 적는 형식(DOCX)이 조판 조정의 장평과 같은 경로로 기록"""
    return {**(fit or {}), "ratio": (fit or {}).get("ratio", 0) + delta} if delta else fit


def _opens_table(line: str) -> bool:
    """표 블록을 여는 줄 (캡션 줄, 열 폭 줄, 쪽 경계 줄, 표 행)"""
    s = line.strip()
    return bool(CAPTION_RE.match(s) or COL_WIDTH_RE.match(s) or PAGE_SPLIT_RE.match(s) or s.startswith("|"))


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
    # 표 바로 앞 네 요소 안의 캡션, 단위 줄, 열 폭 줄, 쪽 경계 줄을 순서와 무관하게 흡수
    found = {"table_caption": None, "unit": None, "colwidth": None, "pagesplit": None}
    for k in range(len(elems) - 1, max(len(elems) - 1 - len(found), -1), -1):
        kind = elems[k].kind
        if kind in found and found[kind] is None:
            found[kind] = elems.pop(k).text
        else:
            break
    return Element("table", found["table_caption"] or "",
                   data={"rows": cells, "aligns": aligns, "unit": found["unit"], "colwidth": found["colwidth"],
                         "pagesplit": found["pagesplit"]})


def attach_block_notes(elems: list[Element], source_layout: str = C.DEFAULT_SOURCE_LAYOUT) -> list[Element]:
    """표와 그림 바로 뒤의 ※, *, 출처 줄을 블록 하단 출처 행으로 붙이고 표 뒤 단위 줄을 단위 행으로 올린다.
    빈 줄을 두고 쓴 ※, * 줄은 블록에 붙이지 않고 본문 주석으로 둔다."""
    out: list[Element] = []
    skip = 0
    for idx, e in enumerate(elems):
        if skip:
            skip -= 1
            continue
        if e.kind in ("table", "image"):
            srcs, consumed = [], 0
            for nx in elems[idx + 1:]:
                if nx.kind == "note" and nx.data.get("gap"):
                    break
                if nx.kind == "note":   # 출처 행에서도 주석 기호를 남겨 출처 줄과 구별. '※ 출처:' 표기는 출처 줄 그대로
                    srcs.append("\n".join(source_lines(nx.text, source_layout)) if SOURCE_RE.match(nx.text)
                                else f"{nx.data.get('mark', '※')} {nx.text}")
                elif nx.kind == "source":
                    srcs.append("\n".join(source_lines(nx.text, source_layout)))
                elif nx.kind == "unit" and e.kind == "table" and not e.data.get("unit"):
                    e.data["unit"] = nx.text
                else:
                    break
                consumed += 1
            e.data["sources"] = [row_breaks(t) for t in srcs]
            skip = consumed
        elif e.kind == "source":   # 본문 뒤 출처 줄은 각주로 옮겨지므로 한 줄로 이음
            e.text = " ".join(e.text.split("\n"))
        out.append(e)
    return out


# ── 원고 린트: 조판 전에 원고 결함을 알린다 (변환은 계속 진행) ─────────────────
GANADA_LEVEL = 4   # 가나다는 선택적 묶음이라 절이나 소절 바로 아래에 올 수 있음
BODY_KINDS = ("square", "circle", "dash", "dot", "note")   # 조판기가 각주 참조를 처리하는 본문 문단
# 계위 기호 뒤에 내용이 없을 때 남는 요소 문구 (공백 없이 단독으로 쓴 하이픈 등은 일반 문단으로 읽혀 기호가 문구로 남음)
BARE_BULLET_TEXTS = ("", "-", "*", "+")


def lint(elems: list[Element], footnotes: dict | None = None) -> list[str]:
    """원고를 고쳐야 해소되는 결함"""
    issues = []
    prev_level = 0
    prev_text = ""
    for idx, e in enumerate(elems):
        issues += e.data.get("fit_issues", [])
        if e.kind in BODY_KINDS and e.text.strip() in BARE_BULLET_TEXTS:   # Why: 기호만 있고 내용이 없는 줄은 빈 기호 문단으로 산출 파일에 실림
            issues.append(msg("lint_empty_bullet", text=prev_text[:24]))
        elif e.text.strip():
            prev_text = e.text.strip()
        if e.kind in BODY_KINDS and any(kind != "code" and IMAGE_TEXT_RE.search(seg) for kind, seg in inline_segments(e.text)):
            issues.append(msg("lint_image_text", text=e.text[:40]))
        if e.kind == "heading":
            skipped = e.level > prev_level + 1 and prev_level
            if skipped and not (e.level == GANADA_LEVEL and prev_level >= 2):
                issues.append(msg("lint_heading_skip", text=e.text[:30], prev=prev_level, cur=e.level))
            prev_level = e.level
        if e.kind == "square":
            nxt = elems[idx + 1].kind if idx + 1 < len(elems) else None
            if nxt not in ("circle", "dash", "dot", "note"):
                issues.append(msg("lint_square_alone", text=e.text[:30]))
        if e.kind == "summary" and (dropped := sum(summary_line(ln)[1] for ln in e.data["lines"])):
            issues.append(msg("lint_summary_footnote", text=e.text[:24], n=dropped))
        if e.kind == "summary_title":
            issues.append(msg("lint_summary_title_alone", text=e.text[:30]))
        if e.kind == "table" and not e.text:
            issues.append(msg("lint_no_caption"))
        for item in (e.data.get("fit", {}).get(C.FIT_ONE_LINE) or ()) if e.kind == "table" and not e.data.get("split_done") else ():
            nrow, ncol = len(e.data["rows"]), max(len(r) for r in e.data["rows"])
            if over := sorted(c for c in item.cols or () if c > ncol):
                issues.append(msg("lint_fit_one_line_cols", title=e.text[:30] or "-", cols=", ".join(map(str, over)), ncol=ncol))
            if over := sorted(r for r in item.rows or () if r > nrow):
                issues.append(msg("lint_fit_one_line_rows", title=e.text[:30] or "-", rows=", ".join(map(str, over)), nrow=nrow))
        if e.kind == "colwidth":   # 표에 흡수되지 않은 열 폭 줄은 조판에 쓰이지 않음
            issues.append(msg("lint_colwidth_alone", text=e.text[:30]))
        if e.kind == "pagesplit":
            issues.append(msg("lint_pagesplit_alone", text=e.text[:30]))
        if e.kind == "table" and e.data.get("pagesplit") and page_split_word(e.data["pagesplit"]) is None:
            issues.append(msg("lint_pagesplit_value", text=e.data["pagesplit"][:30]))
    return [release_escapes(s) for s in issues + _lint_attached(elems, footnotes or {})]


def _lint_attached(elems: list[Element], footnotes: dict) -> list[str]:
    """표와 그림에 부착한 뒤의 요소 순서로 점검하는 결함 (각주 참조, 출처 줄 위치).
    attach_block_notes는 요소를 고치므로 사본에 적용하여 조판기가 받을 원고를 바꾸지 않음"""
    issues, refs, has_para = [], [], False
    for e in attach_block_notes(copy.deepcopy(elems)):
        if e.kind == "heading":   # 조판기는 제목에서 직전 문단 연결을 끊음
            has_para = False
        elif e.kind in BODY_KINDS:
            has_para = True
            refs += [seg for kind, seg in inline_segments(e.text) if kind == "footnote"]
        elif e.kind == "source" and not has_para:
            issues.append(msg("lint_source_no_para", text=e.text[:30]))
    issues += [msg("lint_footnote_undefined", key=k) for k in dict.fromkeys(refs) if k not in footnotes]
    issues += [msg("lint_footnote_unused", key=k) for k in footnotes if k not in refs]
    return issues


def hitl_notices(elems: list[Element], ask_page_break: bool = True, ask_long_table: bool = True) -> list[str]:
    """원고와 무관하게 유저가 고를 조판 선택지(쪽 나눔, 장표)를 알린다. 옵션으로 이미 고른 항목은 제외"""
    notices = []
    sec_sizes, cur, cur_level = [], None, 0
    for e in elems:
        if e.kind == "heading" and e.level <= 2:
            # 곧바로 하위 제목이 이어지는 장 제목과 문서 제목은 하위 절과 같은 쪽에 놓이므로 집계에서 제외
            if cur is not None and not (cur == 0 and e.level > cur_level):
                sec_sizes.append(cur)
            cur, cur_level = 0, e.level
        elif cur is not None:
            cur += 1
    if cur is not None:
        sec_sizes.append(cur)
    short = sum(1 for n in sec_sizes if n < C.SHORT_SECTION_ELEMS)
    if short and ask_page_break:
        notices.append(msg("hitl_page_break", total=len(sec_sizes), short=short, limit=C.SHORT_SECTION_ELEMS))
    for e in elems:
        if ask_long_table and e.kind == "table" and len(e.data["rows"]) > C.LONG_TABLE_ROWS:
            notices.append(msg("hitl_long_table", rows=len(e.data["rows"]), title=e.text or "-"))
    return [release_escapes(s) for s in notices]


# ── 표 계산 (단위 HWPUNIT, DOCX 조판기는 변환하여 사용) ─────────────────────────
def shown_text(text: str) -> str:
    """인라인 서식 표기(굵게, 기울임, 첨자 기호)와 각주 참조를 뺀 출력 글자"""
    return "".join(seg for kind, seg in inline_segments(text) if kind != "footnote")


def is_numeric_cell(text: str) -> bool:
    """출력 글자 기준 숫자 셀 여부. `**5**`처럼 서식을 입힌 숫자도 숫자로 본다"""
    return bool(NUMERIC_CELL.match(shown_text(text).replace(" ", "")))


def char_units(ch: str, space_em: float, ratio: float, spacing: float) -> float:
    """글자 1자의 폭 (한글 반 자 = 1). 빈칸은 형식별 폭, 영문과 숫자와 기호는 나눔고딕 글자별 폭(GLYPH_EM)으로 센다.
    빈칸 폭은 한/글과 Word가 달라(HWPX 0.5em, DOCX 0.28em) 호출하는 형식이 넘긴다.
    장평(%)은 글자 폭에 곱하고 자간(%)은 글자마다 더하므로 좁은 영문 글자일수록 한글 반 자 대비 폭이 더 줄어든다"""
    if ch == " ":
        em = space_em
    elif ch in C.GLYPH_EM:
        em = C.GLYPH_EM[ch]
    elif unicodedata.east_asian_width(ch) in ("W", "F"):
        return C.WIDE_UNITS
    else:
        return C.OTHER_UNITS
    return (em * ratio + spacing) / ((C.CELL_HANGUL_EM * ratio + spacing) / 2)


NUMBERED_SQUARE_RE = re.compile(r"^(\d+)\.(\s+)")   # --numbered-square의 '1. 제목' 줄


def number_prefix_em(text: str, space_em: float) -> float:
    """'1. 제목' 줄의 번호, 마침표, 뒤 빈칸의 폭 (글자 크기 배수). 둘째 줄을 번호 뒤 글자에 맞추는 내어쓰기 폭"""
    m = NUMBERED_SQUARE_RE.match(text)
    if m is None:
        return 0.0
    return sum(C.GLYPH_EM[d] for d in m.group(1)) + C.GLYPH_EM["."] + len(m.group(2)) * space_em


def note_prefix_em(number: str, suffix: str, space_em: float, ratio: float = 100, spacing: float = 0) -> float:
    """각주 번호, 번호 뒤 문자, 빈칸 1칸의 폭 (글자 크기 배수). 각주 번호 뒤에 빈칸을 둔 각주의 둘째 줄을 빈칸 뒤 글자에 맞추는 내어쓰기 폭.
    장평(%)은 글자 폭에 곱하고 자간(%)은 글자마다 더한다. 폭 표에 없는 글자는 숫자 폭으로 셈"""
    widths = [C.GLYPH_EM.get(ch, C.GLYPH_EM["0"]) for ch in number + suffix] + [space_em]
    return sum(em * ratio / 100 + spacing / 100 for em in widths)


def text_units(text: str, space_em: float = C.SPACE_EM_HWPX, ratio: float = 100, spacing: float = 0) -> float:
    """출력되는 글자 폭의 합 (한글 반 자 단위, 인라인 서식 표기는 제외)"""
    return sum(char_units(ch, space_em, ratio, spacing) for ch in shown_text(text))


def weighted_len(text: str, space_em: float = C.SPACE_EM_HWPX, ratio: float = 100, spacing: float = 0) -> int:
    """글자 폭 합의 올림값. 줄 수와 정렬 결정처럼 글자가 넘치면 안 되는 계산에 사용"""
    return math.ceil(round(text_units(text, space_em, ratio, spacing), 6))   # 소수 누적 오차로 1이 더 올라가지 않게 반올림


def pad_rows(rows: list[list[str]]) -> list[list[str]]:
    width = max(len(r) for r in rows)
    return [r + [""] * (width - len(r)) for r in rows]


def col_line_widths(rows: list[list[str]], font: CellFont) -> list[float]:
    """열마다 가장 긴 줄의 폭 (HWPUNIT). 자동 산정과 줄바꿈 없는 폭이 같은 글자 폭을 쓰도록 한곳에서 계산"""
    ncol = max(len(r) for r in rows)
    line_w = [0.0] * ncol   # 올림하지 않아 빈칸 하나의 소수 초과분이 열을 넓히지 않음
    for r in rows:
        for c, cell in enumerate(r):
            if cell.strip() in MERGE_MARKS:
                continue
            span = h_span(r, c)   # '<'로 가로 병합한 셀의 글자는 병합한 열들이 나누어 담음
            for ln in cell.split("\n"):
                share = font.line_units(ln.strip()) * font.unit_w / span
                for k in range(c, c + span):
                    line_w[k] = max(line_w[k], share)
    return line_w


def col_need_widths(line_w: list[float]) -> list[int]:
    """줄 폭에 열 여유를 더하고 최소 폭을 보장한 열 필요폭 (HWPUNIT).
    가장 긴 줄의 폭을 그대로 넣으면 그 열의 모든 줄이 한 줄에 담기는 줄바꿈 없는 폭"""
    return [max(round(w) + C.COL_PAD_W, C.COL_MIN_W) for w in line_w]


def calc_col_widths(rows: list[list[str]], max_w: int, font: CellFont) -> list[int]:
    """열 필요폭을 표 내용 스타일의 실제 글자 폭으로 산정하고 상한과 하한 안에 맞춘다. 합계가 표의 실폭이다.
    글자 폭을 고정값으로 크게 잡으면 열마다 여유가 쌓여 정보가 적은 표도 상한까지 넓어지고 ○ 계위 밖으로 나감"""
    ncol = max(len(r) for r in rows)
    line_w = col_line_widths(rows, font)
    # 1줄 보장 폭은 글자 크기와 관계없는 실제 폭. 이 폭 안의 이름과 짧은 문구는 접지 않고 넘는 열만 2줄로 접음
    eff = [w if w <= C.COL_ONE_LINE_W else max(C.COL_ONE_LINE_W, w * C.COL_WRAP_RATIO) for w in line_w]
    need = col_need_widths(eff)
    total = sum(need)
    floor_w = int(max_w * C.TABLE_MIN_RATIO)
    if total > max_w:
        # 균등 몫 이하인 짧은 라벨 열은 필요폭을 보장하고 나머지 열은 필요폭 비율로 줄임.
        # 비율로 줄이면 나머지 열의 접힘 비율이 비슷해져 행 높이가 고름. 몫을 반복해 다시 구하면 중간 열이 몫 안에 들어
        # 필요폭을 다 받고 가장 긴 열만 크게 줄어 그 열의 셀이 여러 줄로 접힘
        share = max_w / ncol
        short = [need[i] <= share for i in range(ncol)]
        remaining = max_w - sum(n for n, sh in zip(need, short) if sh)
        psum = sum(n for n, sh in zip(need, short) if not sh) or 1
        widths = [n if sh else max(int(remaining * n / psum), C.COL_MIN_W) for n, sh in zip(need, short)]
        widths[-1] += max_w - sum(widths)
    elif total < floor_w:
        extra, usum = floor_w - total, sum(eff) or 1
        widths = [need[c] + int(extra * eff[c] / usum) for c in range(ncol)]
        widths[-1] += floor_w - sum(widths)
    else:
        widths = need
    return widths


def fixed_col_widths(spec: str | None, ncol: int, max_w: int, title: str, nowrap_pct: float) -> list[int] | None:
    """원고의 열 폭 줄(열별 표 폭 상한 대비 %)을 열 폭으로 바꾼다. 값의 합계가 표 폭.
    자동 산정이 맞지 않는 표에 쓰는 수동 지정이므로 하한 보정 없이 지정값을 따름.
    지정이 없으면 None. 값이 맞지 않으면 WARN을 출력하고 None을 돌려 자동 산정으로 조판.
    합계가 줄바꿈 없는 폭(nowrap_pct, %)을 허용 차이 이상 넘으면 WARN만 출력하고 지정값으로 조판"""
    if not spec:
        return None
    try:
        values = [float(v) for v in COL_WIDTH_SEP_RE.split(spec.strip()) if v]
    except ValueError:
        values = []
    if not values or min(values) <= 0:
        print(msg("warn_colwidth_value", title=title or "-", spec=spec))
        return None
    if len(values) != ncol:
        print(msg("warn_colwidth_count", title=title or "-", n=len(values), ncol=ncol))
        return None
    total = sum(values)
    if total > C.COL_WIDTH_PCT_MAX + C.COL_WIDTH_PCT_TOL:
        print(msg("warn_colwidth_over", title=title or "-", total=f"{total:g}", limit=C.COL_WIDTH_PCT_MAX))
        return None
    # 줄바꿈 없는 폭을 넘는 폭은 줄 수를 줄이지 않고 표만 넓힘. 유저가 요청한 폭일 수 있으므로 지정값은 그대로 따름
    if round(total - nowrap_pct, C.COL_WIDTH_PCT_DIGITS) >= C.COL_WIDTH_NOWRAP_TOL:
        print(msg("warn_colwidth_nowrap", title=title or "-", total=f"{total:g}",
                  nowrap=pct_text([nowrap_pct]), tol=C.COL_WIDTH_NOWRAP_TOL))
    widths = [int(max_w * v / C.COL_WIDTH_PCT_MAX) for v in values]
    widths[-1] += round(max_w * total / C.COL_WIDTH_PCT_MAX) - sum(widths)   # 반올림 잔차는 마지막 열에
    return widths


def width_pct(w: float, max_w: int) -> float:
    """폭(HWPUNIT)을 열 폭 줄과 같은 단위(표 폭 상한 대비 %)로 바꾼 값. 출력 자릿수로 반올림하여 출력값으로 비교"""
    return round(w * C.COL_WIDTH_PCT_MAX / max_w, C.COL_WIDTH_PCT_DIGITS)


def pct_text(values: list[float]) -> str:
    """% 값 목록을 열 폭 줄에 그대로 옮겨 쓸 수 있는 문자열로 ('9.18, 12.98')"""
    return ", ".join(f"{v:.{C.COL_WIDTH_PCT_DIGITS}f}" for v in values)


def table_col_widths(rows: list[list[str]], spec: str | None, max_w: int, font: CellFont, title: str) -> list[int]:
    """표의 열 폭. 열 폭 줄이 있으면 그 값, 없거나 맞지 않으면 자동 산정.
    셀이 접히는 표와 열 폭 줄이 있는 표는 현재 폭과 줄바꿈 없는 폭을 INFO로 출력.
    열 폭 줄의 값을 렌더 PNG의 눈대중 대신 이 수치로 정하게 하여 필요 이상으로 넓힌 표를 막음"""
    nowrap = col_need_widths(col_line_widths(rows, font))   # 열마다 가장 긴 줄이 한 줄에 담기는 폭
    nowrap_pct = width_pct(sum(nowrap), max_w)
    widths = (fixed_col_widths(spec, len(nowrap), max_w, title, nowrap_pct)
              or calc_col_widths(rows, max_w, font))
    if spec or any(w < n for w, n in zip(widths, nowrap)):
        print(msg("info_colwidth", title=title or "-",
                  cur=pct_text([width_pct(sum(widths), max_w)]), cur_cols=pct_text([width_pct(w, max_w) for w in widths]),
                  nowrap=pct_text([nowrap_pct]), nowrap_cols=pct_text([width_pct(w, max_w) for w in nowrap])))
    return widths


def h_span(row: list[str], c: int) -> int:
    """c열 셀이 오른쪽 '<' 셀과 가로 병합하는 열 수 (병합이 없으면 1)"""
    n = 1
    while c + n < len(row) and row[c + n].strip() == "<":
        n += 1
    return n


def bullet_head_hu(char: str, size_hu: float, offset_pct: float, adjust_hu: float) -> float:
    """글머리 기호 폭 + 기호 뒤 간격 + 폭 조정 (HWPUNIT). 반각 문자(하이픈 등)만 반각 폭으로 셈"""
    half = unicodedata.east_asian_width(char) in ("Na", "H")
    width = C.DOCX_HALFWIDTH_BULLET if half else C.DOCX_FULLWIDTH_BULLET
    return size_hu * width + size_hu * offset_pct / 100 + adjust_hu


@dataclass(frozen=True)
class LineStyle:
    """셀 안 문단 스타일의 글자 모양과 줄 앞 폭. 크기와 줄 앞 폭은 HWPUNIT, 장평과 자간은 %.
    줄 앞 폭은 문단의 좌우 여백과 글머리 기호가 차지하는 폭"""
    size_hu: float
    ratio: float
    spacing: float
    lead_hu: float = 0

    @property
    def unit_w(self) -> float:
        """셀 글자의 가중 1단위(한글 반 자) 폭. 한글 1자 폭은 글자 크기 x 글꼴 한글 폭 비율 x 장평에 자간을 더한 값"""
        return self.size_hu * (C.CELL_HANGUL_EM * self.ratio + self.spacing) / 100 / 2

    def fitted(self, fit: dict | None) -> "LineStyle":
        """조판 조정의 장평과 자간 증감을 더한 줄 스타일 (열 폭과 줄 수 산정용)"""
        if not fit:
            return self
        return dataclasses.replace(self, ratio=fit_value("ratio", self.ratio, fit), spacing=fit_value("spacing", self.spacing, fit))

    def label_hang_hu(self, label: str, space_em: float) -> int:
        """출처 표기나 주석 기호의 폭에 표기 뒤 간격을 더한 내어쓰기 폭 (HWPUNIT). 투명 행의 둘째 줄을 첫 줄 문구의 시작 위치에 맞춘다.
        첫 줄 문구는 탭으로 같은 위치에 놓이므로 글꼴마다 다른 글자 폭은 표기 뒤 간격이 흡수한다.
        표기는 서식 표기가 아니므로 글자마다 폭을 세고, ※는 전각 폭(WIDE_MARKS)으로 셈"""
        units = sum(C.WIDE_UNITS if ch in C.WIDE_MARKS else char_units(ch, space_em, self.ratio, self.spacing) for ch in label)
        return math.ceil(units * self.unit_w + self.size_hu * C.SOURCE_LABEL_GAP_EM)

    def text_hu(self, text: str, space_em: float) -> float:
        """이 스타일로 출력한 글자와 줄 앞 폭의 합 (HWPUNIT)"""
        return text_units(text, space_em, self.ratio, self.spacing) * self.unit_w + self.lead_hu


def wrapped_lines(text: str, style: LineStyle, inner_w: float, space_em: float) -> int:
    """문단 하나가 안쪽 폭 inner_w에서 접히는 예상 줄 수. 줄 앞 폭(문단 여백과 글머리)은 줄마다 차지하는 폭으로 셈"""
    room = max(inner_w - style.lead_hu, style.unit_w)
    return max(1, math.ceil(round((style.text_hu(text, space_em) - style.lead_hu) / room, 6)))


def summary_box_height(line_heights: list[float], para_gap: float) -> int:
    """요약 상자의 최소 높이 (HWPUNIT). 요약 줄마다의 높이(예상 줄 수 x 줄 높이)와 문단 위아래 여백의 합에 상자 위아래 안쪽 여백을 더한 값.
    Why 접힘 반영: 내용에 맞춰 행을 늘리지 않는 렌더러에서 접힌 줄이 상자 밖으로 잘리지 않게 함"""
    return round(sum(line_heights) + para_gap * len(line_heights)) + C.SUMMARY_CELL_MARGIN["top"] + C.SUMMARY_CELL_MARGIN["bottom"]


@dataclass(frozen=True)
class CellFont:
    """표 셀의 줄 스타일 (열 폭과 행 줄 수 산정용). 가중 1단위는 표 내용 스타일 기준. 빈칸 폭은 글자 크기 배수.
    일반 줄은 표 내용과 표 내용 왼쪽 스타일 중 넓은 쪽, 셀 글머리 스타일이 없는 양식은 글머리 줄을 일반 줄로 셈"""
    space_em: float
    plain: tuple[LineStyle, ...]
    bullet: LineStyle | None = None
    dash: LineStyle | None = None

    @property
    def unit_w(self) -> float:
        return self.plain[0].unit_w

    def line_style(self, line: str) -> tuple[LineStyle, str]:
        """셀 한 줄에 쓰는 줄 스타일과 머리 기호를 지운 글자. 일반 줄은 표 내용과 표 내용 왼쪽 스타일 중 글자 폭이 넓은 쪽"""
        st = line.lstrip()
        if self.bullet is not None and st.startswith(CELL_BULLET_MARKS):
            return self.bullet, CELL_MARK_RE.sub("", line)
        if self.dash is not None and st.startswith("- "):
            return self.dash, CELL_MARK_RE.sub("", line)
        return max(self.plain, key=lambda s: s.text_hu(line, self.space_em)), line

    def line_units(self, line: str) -> float:
        """셀 한 줄이 차지하는 폭 (한글 반 자 단위). 글머리 줄은 머리 기호를 지운 글자에 기호 폭과 여백을 더함.
        글자만 세면 셀 글머리의 들여쓰기와 셀 안 문단 여백이 빠져 열이 좁게 잡히고 글자가 셀 경계에 닿음"""
        style, body = self.line_style(line)
        return style.text_hu(body, self.space_em) / self.unit_w


def cell_inner_w(row: list[str], ci: int, widths: list[int]) -> float:
    """셀 안 폭 (HWPUNIT). 셀이 걸친 열 폭의 합에서 좌우 셀 여백을 뺀 값"""
    return sum(widths[ci:ci + h_span(row, ci)]) - 2 * C.CELL_MARGIN_LR


def cell_lines(row: list[str], ci: int, widths: list[int], font: CellFont, one_line: bool = False) -> int:
    """셀의 예상 줄 수. 줄(개행)마다 셀 안 폭에 담기는 글자 수로 접힘을 센다.
    실제 줄 수보다 적게 세면 한/글과 Word가 행을 늘려 맞추고 많게 세면 빈 줄 높이가 남으므로 실제 글자 폭으로 센다.
    한 줄로 입력을 적용한 셀(one_line)은 접히지 않으므로 개행 단위 줄 수"""
    if one_line:
        return row[ci].count("\n") + 1
    inner = cell_inner_w(row, ci, widths)
    per_line = max(inner / font.unit_w, 1)
    return sum(max(1, math.ceil(round(font.line_units(ln.strip()), 6) / int(per_line))) for ln in row[ci].split("\n"))


def tight_cell_lines(row: list[str], ci: int, widths: list[int], font: CellFont) -> list[tuple[float, str]]:
    """한 줄로 입력을 적용한 셀의 추정 자간이 알림 기준보다 작으면 (자간 %, 문구) 하나를 담은 목록, 그 밖에는 빈 목록.
    셀의 줄(개행)마다 추정하고 자간이 가장 작은 줄을 돌려준다 (HWPX)"""
    inner = cell_inner_w(row, ci, widths)
    found = []
    for ln in row[ci].split("\n"):
        style, body = font.line_style(ln.strip())
        found.append((style.spacing + squeeze_spacing(body, style, inner, font.space_em), body))
    lowest = min(found)
    return [lowest] if lowest[0] < C.ONE_LINE_WARN_SPACING else []


def row_height(lines: int, scale: float = 1.0) -> int:
    """예상 줄 수에 맞는 행 최소 높이 (HWPUNIT)"""
    return round((C.ROW_BASE_H + C.ROW_LINE_H * (lines - 1)) * scale)


def source_row_height(lines: int, line_h: float) -> int:
    """출처 행과 단위 행의 최소 높이 (HWPUNIT). 줄을 나눈 출처 행은 둘째 줄부터 스타일의 줄 높이만큼 높인다"""
    return round(C.ROW_BASE_H + line_h * (lines - 1))


def row_line_counts(rows: list[list[str]], widths: list[int], font: CellFont,
                    vspans: list[tuple[int, int, int]], hdr: int, one_line: frozenset = frozenset()) -> list[int]:
    """행마다 예상 줄 수. 행의 줄 수는 세로 병합에 속하지 않은 셀 가운데 가장 많은 줄 수.
    세로 병합 셀은 병합 구간 행 높이의 합으로 담고 모자라는 줄만 구간 행에 번갈아 더한다.
    병합 셀의 줄을 첫 행에 모두 더하면 구간 행 높이가 필요 이상으로 커지고 고르지 않게 됨.
    one_line은 한 줄로 입력을 적용한 칸 (행, 열, 0부터)"""
    tops, covered = {}, set()
    for c, r0, r1 in vspans:   # 행 번호는 본문 기준이므로 머리글 행 수를 더해 절대 행으로 바꿈
        a, b = hdr + r0, hdr + r1
        tops[(a, c)] = b
        covered.update((r, c) for r in range(a + 1, b + 1))
    counts = [max((cell_lines(row, ci, widths, font, (ri, ci) in one_line) for ci, v in enumerate(row)
                   if v.strip() not in MERGE_MARKS and (ri, ci) not in tops and (ri, ci) not in covered), default=1)
              for ri, row in enumerate(rows)]
    for (a, c), b in tops.items():
        need = row_height(cell_lines(rows[a], c, widths, font, (a, c) in one_line))
        span = range(a, b + 1)
        k = 0
        while sum(row_height(counts[r]) for r in span) < need:
            counts[span[k % len(span)]] += 1
            k += 1
    return counts


def header_rows(rows: list[list[str]]) -> int:
    """머리글 행 수. 첫 행 다음에 '^'로 위 머리글과 병합하는 행이 이어지면 다단 머리글."""
    n = 1
    while n < len(rows) and any(v.strip() == "^" for v in rows[n]) and not any(
            is_numeric_cell(v) for v in rows[n] if v.strip() and v.strip() not in ("^", "<")):
        n += 1
    return n


def merge_spans(rows: list[list[str]], mode: str, hdr: int = 1) -> list[tuple[int, int, int]]:
    """세로 병합 구간 (col, start_row, end_row). 본문 행 기준이며 머리글 행은 음수 오프셋으로 표기.
    auto: 선행 라벨 열(첫 숫자 열 앞, 최대 MERGE_LABEL_COLS)의 연속 동일값 병합.
    라벨 열은 상위 라벨 열의 병합 구간 안에서만 병합한다. 셀 값 '^'는 모든 열에서 위 셀과 병합 지시."""
    body = rows[hdr:]
    ncol = len(rows[0])
    spans: list[tuple[int, int, int]] = []
    for c in range(ncol):
        k = 0
        while k + 1 < hdr and rows[k + 1][c].strip() == "^":
            k += 1
        if k:
            spans.append((c, -hdr, -hdr + k))
    if not body:
        return spans
    label_cols = []
    if mode == "auto":
        for c in range(min(ncol, C.MERGE_LABEL_COLS)):
            vals = [r[c].strip() for r in body if r[c].strip() and r[c].strip() not in ("^", "<")]
            if vals and all(is_numeric_cell(v) for v in vals):
                break
            label_cols.append(c)
    whole = [(0, len(body) - 1)]
    parent_bounds = whole
    for c in range(ncol):
        explicit = any(r[c].strip() == "^" for r in body)
        if c not in label_cols and not explicit:
            continue
        # 라벨 열은 상위 라벨 열의 구간 안에서만 병합. 라벨 열 밖의 '^'는 원고가 지시한 병합이므로 표 전체 범위에서 적용
        bounds = parent_bounds if c in label_cols else whole
        new_bounds = []
        for lo, hi in bounds:
            start = lo
            for i in range(lo + 1, hi + 2):
                same = i <= hi and (body[i][c].strip() == "^" or
                                    (c in label_cols and body[i][c].strip() == body[start][c].strip()
                                     and body[start][c].strip() not in ("", "<")))   # '<'는 가로 병합 지시이므로 같은 값의 병합 대상 밖
                if not same:
                    if i - 1 > start:
                        spans.append((c, start, i - 1))
                    new_bounds.append((start, i - 1))
                    start = i
        if c in label_cols:
            parent_bounds = new_bounds
    return _with_explicit_spans(spans, body)


def _with_explicit_spans(spans: list[tuple[int, int, int]], body: list[list[str]]) -> list[tuple[int, int, int]]:
    """'^' 지시를 상위 라벨 열의 병합 구간과 관계없이 위 셀과 병합한 구간으로 보강.
    Why: 상위 열 구간 제한은 같은 값의 자동 병합에 적용하는 규칙. 작성자가 기입한 지시에 같은 제한을 적용하면 지시가 알림 없이 빈 칸으로 조판됨"""
    joined = {(c, r) for c, r0, r1 in spans if r0 >= 0 for r in range(r0 + 1, r1 + 1)}   # (열, 위 행과 병합되는 행)
    joined |= {(c, r) for r in range(1, len(body)) for c, v in enumerate(body[r]) if v.strip() == "^"}
    out = [s for s in spans if s[1] < 0]   # 머리글 구간은 그대로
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
    """가로 병합 구간 (row, start_col, end_col). 셀 값 '<'는 왼쪽 셀과 병합 지시. 머리글 행 포함."""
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


def col_aligns(rows: list[list[str]], explicit: list, hdr: int = 1) -> list[str]:
    """정렬 결정 단위는 열. 명시 마커 > 글머리 포함 LEFT > CENTER.
    결정 대상은 머리글 행(hdr개)을 뺀 본문 셀이며 병합 지시 셀은 내용이 없으므로 제외.
    Why: 열 정렬은 표 안에서 열이 하는 역할로 정해짐. 셀 글자의 숫자 모양(연도 2005, 금액 2,005)과 글자 수로는 역할을 구분할 수 없음.
    수량 열의 RIGHT와 서술형 설명 열의 LEFT는 표 전체를 보는 원고 작성자가 마커로 지정"""
    ncol = max(len(r) for r in rows)
    out = []
    for c in range(ncol):
        body = [r[c] for r in rows[hdr:] if c < len(r) and r[c].strip() and r[c].strip() not in MERGE_MARKS]
        if c < len(explicit) and explicit[c]:
            out.append(explicit[c])
        elif any(v.lstrip().startswith(BULLET_PREFIXES) for v in body):
            out.append("LEFT")
        else:
            out.append("CENTER")
    return out


def cell_align(col_align: str, text: str) -> str:
    """본문 셀 하나의 가로 정렬. 값이 없어 - 하나만 기재한 셀은 열 정렬과 관계없이 가운데.
    Why: 빈 값 표기를 셀 가운데에 두어 좌측 열의 글머리 및 우측 열의 음수 부호와 구분"""
    return "CENTER" if text.strip() in NULL_CELL_MARKS else col_align


def table_plan(e: Element, merge_mode: str) -> dict:
    """표 하나의 조판 계획. HWPX와 DOCX가 같은 병합, 정렬, 머리글 결정을 쓰도록 한곳에서 계산."""
    rows = pad_rows(e.data["rows"])
    hdr = header_rows(rows)
    vspans = merge_spans(rows, merge_mode, hdr) if merge_mode != "none" else []
    vcells = {(r, c) for c, r0, r1 in vspans for r in range(r0, r1 + 1)}
    hspans, skipped = [], []
    if merge_mode != "none":
        hall = hmerge_spans(rows)
        hset = set(hall)
        rect_rows = {}   # 직사각형 병합의 (행, 시작 열) -> 앵커 행 여부. 세로 병합 구간의 모든 행이 같은 열 범위로 가로 병합된 경우
        for c, r0, r1 in vspans:
            top = next((s for s in hall if s[0] == hdr + r0 and s[1] == c), None)
            if top and all((hdr + r, c, top[2]) in hset for r in range(r0, r1 + 1)):
                rect_rows.update({(hdr + r, c): r == r0 for r in range(r0, r1 + 1)})
        for ri, c0, c1 in hall:
            if (ri, c0) in rect_rows:
                if rect_rows[(ri, c0)]:   # 앵커 행의 가로 병합만 남김. merge_regions가 세로 병합과 합쳐 직사각형 영역으로 만듦
                    hspans.append((ri, c0, c1))
            elif any((ri - hdr, c) in vcells for c in range(c0, c1 + 1)):
                skipped.append((ri, c0, c1))
            else:
                hspans.append((ri, c0, c1))
    return {"rows": rows, "hdr": hdr, "aligns": col_aligns(rows, e.data["aligns"], hdr),
            "vspans": vspans, "hspans": hspans, "skipped": skipped, "regions": merge_regions(vspans, hspans, hdr)}


def merge_regions(vspans: list, hspans: list, hdr: int) -> list[tuple[int, int, int, int]]:
    """병합 영역 (r0, c0, r1, c1). 행은 머리글 포함 원고 행 기준.
    세로 병합의 앵커 칸에서 시작하는 가로 병합은 세로 병합과 합쳐 직사각형 영역 하나로 만든다"""
    h_end = {(ri, c0): c1 for ri, c0, c1 in hspans}
    regions = [(hdr + r0, c, hdr + r1, h_end.pop((hdr + r0, c), c)) for c, r0, r1 in vspans]
    return regions + [(ri, c0, ri, c1) for (ri, c0), c1 in h_end.items()]


def kept_columns(regions: list[tuple[int, int, int, int]], nrow: int, ncol: int) -> list[int]:
    """병합 뒤에도 칸이 시작하는 열의 원고 열 번호. 모든 행에서 왼쪽 칸에 병합된 열은 제외"""
    covered = {(rr, cc) for r0, c0, r1, c1 in regions for rr in range(r0, r1 + 1) for cc in range(c0 + 1, c1 + 1)}
    return [ci for ci in range(ncol) if not all((rr, ci) in covered for rr in range(nrow))]


def page_split_word(spec: str | None) -> str | None:
    """쪽 경계 줄의 값을 나눔 방식(C.PAGE_SPLIT_*)으로 읽는다. 줄이 없거나 읽지 못한 값은 None"""
    return C.PAGE_SPLIT_WORDS.get(re.sub(r"\s+", "", spec or "").lower())


def table_page_split(e: Element, default: str | None, cell_break: bool) -> str | None:
    """표가 쪽 경계에서 나뉘는 방식. 반환: C.PAGE_SPLIT_CELL, C.PAGE_SPLIT_LINE 또는 None(표 전체를 한 쪽에 둠).
    default는 지정이 없는 표의 방식(장표는 C.LONG_TABLE_PAGE_SPLIT, 그 밖의 표는 None).
    우선순위는 표의 쪽 경계 줄, --cell-break의 셀 단위 나눔, default 순. 표마다 정한 값이 문서 전체 옵션보다 구체적인 지시이기 때문"""
    word = page_split_word(e.data.get("pagesplit"))
    if word:
        return None if word == C.PAGE_SPLIT_NONE else word
    return C.PAGE_SPLIT_CELL if cell_break else default


def split_long_table(e: Element, widths: list[int]) -> list[Element]:
    """장표를 제목행을 반복한 청크 표로 나눈다 (--long-table split).
    widths는 분할 전 표 전체로 산정한 열 폭. 청크마다 다시 산정하면 청크 사이의 열 경계가 어긋나므로 모든 청크가 공유"""
    rows = pad_rows(e.data["rows"])
    step = C.LONG_TABLE_ROWS - 1
    starts = range(1, len(rows), step)
    return [Element("table", f"{e.text} ({k})" if e.text else "",
                    data={**e.data, "rows": [rows[0]] + rows[i:i + step], "split_done": True, "split_widths": widths,
                          "fit": chunk_fit(e.data.get("fit"), i, step)})
            for k, i in enumerate(starts, 1)]


# ── 그림 ──────────────────────────────────────────────────────────────────────
def load_image(e: Element) -> tuple[bytes, str, tuple[float, float]] | None:
    """그림 원본을 읽는다. URL이면 내려받는다.
    반환: (바이트, 형식, 조판 크기 mm) 또는 None(파일 없음). 크기는 형식 변환 전 원본 기준"""
    path = e.data["path"]
    if path.startswith(("http://", "https://")):
        req = urllib.request.Request(path, headers={"User-Agent": C.HTTP_USER_AGENT})
        with urllib.request.urlopen(req, timeout=C.IMG_URL_TIMEOUT) as resp:
            data = resp.read()
            ctype = resp.headers.get("Content-Type", "").split(";")[0].strip()
        fmt = C.IMAGE_MIME_EXT.get(ctype) or os.path.splitext(path)[1].lstrip(".").lower() or "png"
    else:
        if not os.path.isabs(path):
            path = os.path.join(e.data["base"], path)
        if not os.path.exists(path):
            print(msg("warn_image_missing", path=path))
            return None
        data = Path(path).read_bytes()
        fmt = os.path.splitext(path)[1].lstrip(".").lower() or "png"
    if fmt == "jpeg":
        fmt = "jpg"
    size = image_size_mm(data)
    if fmt in C.IMAGE_CONVERT_TO_JPG:   # 한/글과 Word가 열지 못하는 형식은 JPG로 변환
        from PIL import Image
        buf = io.BytesIO()
        Image.open(io.BytesIO(data)).convert("RGB").save(buf, "JPEG", quality=C.JPEG_QUALITY)
        data, fmt = buf.getvalue(), "jpg"
    return data, fmt, size


def image_size_mm(data: bytes) -> tuple[float, float]:
    """그림 크기 규범: 가로형은 폭, 정사각형 근방은 폭, 세로형은 높이로 상한을 둔다"""
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        px_w, px_h = im.size
        dpi = im.info.get("dpi", (C.IMG_DEFAULT_DPI, C.IMG_DEFAULT_DPI))[0] or C.IMG_DEFAULT_DPI
    except Exception:
        px_w, px_h, dpi = C.IMG_FALLBACK_PX[0], C.IMG_FALLBACK_PX[1], C.IMG_DEFAULT_DPI
    w_mm, h_mm = px_w / dpi * 25.4, px_h / dpi * 25.4
    ratio = w_mm / h_mm
    if ratio >= C.IMG_LANDSCAPE_RATIO:
        scale = C.IMG_LANDSCAPE_W_MM / w_mm
    elif ratio > C.IMG_PORTRAIT_RATIO:
        scale = C.IMG_SQUARE_W_MM / w_mm
    else:
        scale = C.IMG_PORTRAIT_H_MM / h_mm
    return round(w_mm * scale, 1), round(h_mm * scale, 1)


def fit_figure(w_hu: int, h_hu: int, body_w: int) -> tuple[int, int, int]:
    """그림 크기와 그림을 담는 투명 표의 폭 (HWPUNIT). 반환: (그림 폭, 그림 높이, 표 폭)
    그림이 놓이는 줄의 폭은 셀 폭에서 셀 좌우 여백을 뺀 값이므로 표 폭은 그림 폭 + 셀 좌우 여백.
    여백을 더하지 않으면 여백만큼 그림 오른쪽이 잘리고, 더 넓게 두면 수동 편집 때 표와 그림이 어긋남.
    표가 본문 폭을 넘으면 쪽 밖으로 나가므로 그림을 비율대로 줄임"""
    pad = 2 * C.CELL_MARGIN_LR
    max_w = body_w - pad
    if w_hu > max_w:
        w_hu, h_hu = max_w, round(h_hu * max_w / w_hu)
    return w_hu, h_hu, w_hu + pad


def figure_size(e: Element, w_mm: float, h_mm: float, body_w: int) -> tuple[int, int, int]:
    """그림 요소 하나의 조판 크기. 기준 크기(mm)에 조판 조정의 그림 크기 증감을 곱하고 본문 폭으로 제한. 반환은 fit_figure와 같음.
    크기를 조정한 그림은 렌더 검수의 확인 대상이므로 최종 크기를 INFO 줄로 알림"""
    fit = e.data.get("fit")
    scale = fit_value("figure", 100, fit) / 100
    w_hu, h_hu, table_w = fit_figure(round(w_mm * scale * 7200 / 25.4), round(h_mm * scale * 7200 / 25.4), body_w)
    if change := (fit or {}).get("figure"):
        final_w, final_h = w_hu * 25.4 / 7200, h_hu * 25.4 / 7200
        pct, requested = final_w / w_mm * 100, 100 + change
        print(msg("info_figure_size", title=release_escapes(e.text or os.path.basename(e.data["path"])), w=f"{final_w:.1f}", h=f"{final_h:.1f}", pct=round(pct),
                  note=msg("figure_size_limited", req=f"{requested:g}") if abs(pct - requested) >= 1 else ""))
    return w_hu, h_hu, table_w


def table_pos_role(has_caption: bool, has_fig_pos: bool) -> str:
    """표를 담는 문단의 역할. 표 위치 스타일은 표 위의 캡션을 전제로 위 여백을 두지 않음.
    캡션 없는 표는 위 문단에 붙으므로 위 여백이 있는 그림 위치 스타일을 씀 (양식에 그림 위치가 없으면 표 위치)"""
    return "table_pos" if has_caption or not has_fig_pos else "fig_pos"


# ── 출처 각주 통합 ────────────────────────────────────────────────────────────
class NoteAction(Enum):
    """각주 인용 하나의 조판 방식"""
    NEW = "new"       # 새 각주
    REF = "ref"       # 앞 각주 번호의 상호참조
    OMIT = "omit"     # 각주와 번호 표시 생략


class NoteState(Enum):
    """각주 인용 하나가 조판에서 처리된 결과"""
    EMITTED = "emitted"            # 각주로 기록
    SCOPE_REPEAT = "scope_repeat"  # 출처 각주 통합의 범위 안 반복 인용
    PAGE_DROP = "page_drop"        # 쪽 중복 각주 정리로 같은 쪽의 앞 각주에 합침


class NoteRegistry:
    """출처 각주 통합과 쪽 중복 각주 정리의 판단과 인용 기록. HWPX와 DOCX 조판기가 같은 판단을 쓰도록 형식 무관으로 둠.
    범위 안에서 문구가 같은 각주가 다시 나오면 조판기가 새 각주 대신 첫 각주 번호의 상호참조를 기록하거나 표시를 생략.
    인용 순번은 원고의 각주 인용을 조판 순서대로 0부터 센 값이며 조판을 다시 해도 같은 인용을 가리킴"""

    def __init__(self, scope: str | None, repeat: str = C.DEFAULT_NOTE_REPEAT, page_drop: dict[int, int] | None = None,
                 probe: bool = False):
        self.scope = scope            # None이면 통합하지 않음
        self.repeat = repeat          # 범위 안 반복 인용의 표시: number(첫 각주 번호), omit(생략)
        self.page_drop = page_drop or {}   # 쪽 중복 각주 정리: 인용 순번 → 같은 쪽에 남길 각주의 인용 순번
        self.probe = probe            # 쪽 판별용 조판. 조판기가 인용 위치를 찾을 표지를 문서에 남김
        self.first: dict[str, object] = {}
        self.keys: list[str] = []            # 인용 순번 → 통합 판단용 문구
        self.states: list[NoteState] = []    # 인용 순번 → 처리 결과
        self.anchors: list[object] = []      # 인용 순번 → 쪽 판별에 쓸 인용 위치 (조판기별 값)
        self.handles: dict[int, object] = {}   # 각주로 기록한 인용 순번 → 상호참조가 가리킬 각주 정보

    @staticmethod
    def _key(text: str) -> str:
        return " ".join(text.split())

    def enter(self, kind: str, level: int = 0):
        """요소를 조판하기 전에 호출. 범위 경계를 넘으면 첫 각주 기록을 비움"""
        if self.scope == "square":
            edge = kind in ("heading", "square")
        else:
            edge = kind == "heading" and level <= C.NOTE_SCOPE_HEADING_LEVEL.get(self.scope, 0)
        if edge:
            self.first.clear()

    def resolve(self, text: str, anchor=None) -> tuple[NoteAction, object]:
        """각주 인용 하나의 조판 방식과 상호참조 대상 각주 정보. 새 각주는 조판 뒤 remember로 각주 정보를 등록"""
        key, index = self._key(text), len(self.keys)
        self.keys.append(key)
        self.anchors.append(anchor)
        kept = self.page_drop.get(index)
        if kept in self.handles:   # 같은 쪽의 앞 각주가 이 인용을 대신함
            self.states.append(NoteState.PAGE_DROP)
            if self.scope and key:   # 범위 안의 이후 반복 인용도 남긴 각주를 가리킴
                self.first[key] = self.handles[kept]
            shown = self.scope and self.repeat == "number"   # 번호 재표시를 고른 문서는 쪽 정리에서도 번호를 표시
            return (NoteAction.REF if shown else NoteAction.OMIT), self.handles[kept]
        first = self.first.get(key) if self.scope else None
        if first is not None:
            self.states.append(NoteState.SCOPE_REPEAT)
            return (NoteAction.REF if self.repeat == "number" else NoteAction.OMIT), first
        self.states.append(NoteState.EMITTED)
        return NoteAction.NEW, None

    def remember(self, handle):
        """방금 resolve한 인용을 각주로 기록한 뒤 호출. handle은 조판기가 상호참조를 만들 때 쓰는 각주 정보"""
        index = len(self.keys) - 1
        self.handles[index] = handle
        if self.scope and self.keys[index]:
            self.first[self.keys[index]] = handle

    def count(self, state: NoteState) -> int:
        return self.states.count(state)


def page_duplicate_plan(notes: NoteRegistry, pages: list[int | None], pinned: set[int]) -> dict[int, int]:
    """쪽 중복 각주 정리의 다음 조판 대상. 반환: 인용 순번 → 같은 쪽에 남길 각주의 인용 순번.
    notes는 직전 조판의 기록, pages는 그 조판 결과에서 인용 순번마다 판별한 쪽(판별하지 못한 인용은 None), pinned는 대상에서 제외할 인용.
    쪽마다 문구가 같은 인용 중 첫 인용을 남기고 나머지를 대상으로 정함. 직전 조판에서 정리한 인용도 그 위치의 쪽으로 다시 판별하므로
    각주를 지운 뒤 쪽 배치가 바뀌어 남긴 각주와 다른 쪽에 놓인 인용은 대상에서 빠짐"""
    drop: dict[int, int] = {}
    first_on_page: dict[tuple[int, str], int] = {}
    for index, key in enumerate(notes.keys):
        if notes.states[index] is NoteState.SCOPE_REPEAT or pages[index] is None or not key:
            continue
        kept = first_on_page.setdefault((pages[index], key), index)
        if kept != index and index not in pinned:
            drop[index] = kept
    return drop


# ── 인라인 서식 ───────────────────────────────────────────────────────────────
def inline_segments(text: str) -> list[tuple[str, str]]:
    """인라인 서식을 (종류, 문자열) 목록으로 나눈다.
    종류: plain, bold, italic, code, sup, sub, footnote(각주 키)"""
    out = []
    for i, seg in enumerate(INLINE_RE.split(text)):
        if not seg:
            continue
        if i % 2 == 0:   # split 결과의 짝수 번째는 표기 밖 글자. 표기 문자로 시작해도 글자 그대로 둠
            out.append(("plain", seg))
        elif seg.startswith("***"):   # 굵은 기울임 표기는 굵게로 출력
            out.append(("bold", seg[3:-3]))
        elif seg.startswith("**"):
            out.append(("bold", seg[2:-2]))
        elif seg.startswith("*"):
            out.append(("italic", seg[1:-1]))
        elif seg.startswith("`"):
            out.append(("code", seg[1:-1]))
        elif seg.startswith("<sup>"):
            out.append(("sup", seg[5:-6]))
        elif seg.startswith("^"):
            out.append(("sup", seg[1:-1]))
        elif seg.startswith("<sub>"):
            out.append(("sub", seg[5:-6]))
        else:   # [^key]
            out.append(("footnote", seg[2:-1]))
    return [(kind, release_escapes(seg)) for kind, seg in out]


def parse_toc_kinds(spec: str, allowed: tuple[str, ...], option: str) -> tuple[str, ...]:
    """항목 종류 목록(쉼표 구분)을 검증하여 돌려준다. option은 오류 안내에 쓸 옵션 이름"""
    kinds = tuple(k.strip() for k in spec.split(",") if k.strip())
    unknown = [k for k in kinds if k not in allowed]
    if unknown or not kinds:
        sys.exit(msg("err_toc_scope", option=option, items=unknown, allowed=", ".join(allowed)))
    return kinds


def toc_bookmark_name(text: str) -> str:
    """HWPX 책갈피 이름. 목차 항목 문구에서 쪽 참조 경로의 구분 문자만 지운다"""
    return "".join(ch for ch in release_escapes(text) if ch not in C.BOOKMARK_DROP_CHARS).strip()


def docx_bookmark_name(n: int, text: str) -> str:
    """Word 책갈피 이름 (글자로 시작, 글자와 숫자와 밑줄, 길이 상한). 순번이 이름을 유일하게 한다"""
    slug = re.sub(r"[^0-9A-Za-z가-힣]+", "_", text).strip("_")
    return C.DOCX_TOC_BOOKMARK.format(n=n, slug=slug)[:C.DOCX_BOOKMARK_MAX].rstrip("_")


class BookmarkNames:
    """HWPX 책갈피 이름 발급. 한/글은 같은 이름의 책갈피를 둘 이상 등록하지 않으므로 같은 문구가 다시 나오면 (2)부터 순번을 붙인다"""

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
    """목차 수록 항목의 등록. HWPX와 DOCX 조판기가 함께 상속하고 책갈피 기록(add_bookmark)만 조판기가 구현한다.
    toc_items: (종류, 목차 문구, 책갈피 이름) 목록 (문서 순서). 쪽번호를 싣지 않는 목차는 책갈피 이름이 None.
    toc_pages: 렌더러 쪽번호 (build --toc-pages rhwp|soffice). toc_items와 같은 순서의 쪽번호이며 책갈피 방식은 None"""

    def toc_mark(self, kind: str, text: str, host):
        """수록 범위에 든 항목을 목차에 등록하고 쪽 참조가 가리킬 책갈피를 host 문단에 붙인다.
        Why 쪽번호 조건: 책갈피는 쪽 참조의 대상으로만 쓰이므로 쪽번호 없는 목차에는 붙이지 않음.
        렌더러 쪽번호는 일반 글자로 기록하므로 책갈피를 붙이지 않음"""
        if not self.toc or kind not in self.toc_scope:
            return
        name = self.add_bookmark(host, text) if self.page_number and self.toc_pages is None else None
        self.toc_items.append((kind, text, name))


def toc_layout(toc_items: list[tuple[str, str, str | None]], toc_pages: list[int] | None = None) -> list[dict]:
    """목차 문단의 순서 (목차, 표 목차, 그림 목차). 조판기는 이 목록을 순서대로 기록만 한다.
    kind: title(text, first), entry(item, text, name, page, indent). first는 첫 목차 제목인지 여부이며 그 밖의 제목은 새 쪽에서 시작.
    page는 일반 글자로 기록할 렌더러 쪽번호이며 책갈피 방식은 None.
    Why 항목 없는 목차 생략: 수록 범위가 표와 그림뿐이면 목차 제목만 있는 빈 쪽이 생기므로 항목이 있는 목차만 싣고 첫 목차가 첫 쪽을 씀.
    수록 항목이 하나도 없으면 목차 제목만 남겨 앞부분 구역을 유지"""
    rows = [(kind, text, name, page) for (kind, text, name), page in zip(toc_items, toc_pages or [None] * len(toc_items))]
    lists = [("toc.title", [(kind, text, name, page, C.TOC_INDENT[kind])
                            for kind, text, name, page in rows if kind not in C.TOC_LIST_KINDS])]
    lists += [(title_key, [(kind, text, name, page, C.TOC_LIST_INDENT) for kind, text, name, page in rows if kind == list_kind])
              for list_kind, title_key in C.TOC_LIST_KINDS.items()]
    out = []
    for title_key, entries in [x for x in lists if x[1]] or lists[:1]:
        out.append({"kind": "title", "text": C.label(title_key), "first": not out})
        out += [{"kind": "entry", "item": kind, "text": text, "name": name, "page": page, "indent": indent}
                for kind, text, name, page, indent in entries]
    return out


def heading_label(profile: dict, counters: dict, level: int, text: str) -> str:
    """헤더 문구에 번호를 붙인다. 번호는 Numbering이 갱신한다."""
    manual = profile["numbering"] == "manual"
    ch = max(counters["chapter"], 1)
    if level == 1:
        return profile["chapter_format"].format(n=counters["chapter"], t=text)
    if level == 2:
        return profile["section_format"].format(c=ch, s=counters["section"], t=text) if manual else text
    if level == 3:
        return profile["subsection_format"].format(c=ch, s=max(counters["section"], 1),
                                                   ss=counters["subsection"], t=text) if manual else text
    letters = C.label("letters.items")
    return f"{C.label('letters.format').format(x=letters[(counters['ganada'] - 1) % len(letters)])} {text}"


class Numbering:
    """장, 절, 소절, 가나다 번호와 쪽 나눔 결정. HWPX와 DOCX가 같은 규칙을 쓴다."""

    def __init__(self, page_break: str):
        self.page_break = page_break   # chapter | section | none
        self.n = {"chapter": 0, "section": 0, "subsection": 0, "ganada": 0, "total_section": 0}

    def advance(self, level: int) -> bool:
        """번호를 올리고 이 헤더 앞에서 새 쪽을 시작할지 반환"""
        n = self.n
        brk = False
        if level == 1:
            n.update(chapter=n["chapter"] + 1, section=0, subsection=0, ganada=0)
            brk = self.page_break in ("chapter", "section") and n["chapter"] > 1
        elif level == 2:
            n.update(section=n["section"] + 1, subsection=0, ganada=0)
            # 절 단위 나눔: 장 직후 첫 절과 문서 첫 절은 이미 새 쪽이므로 제외
            brk = self.page_break == "section" and not (n["section"] == 1 and n["chapter"] > 0) and n["total_section"] > 0
            n["total_section"] += 1
        elif level == 3:
            n.update(subsection=n["subsection"] + 1, ganada=0)
        else:
            n["ganada"] += 1
        return brk


# ── 제본용 쪽 맞춤 (build --binding) ─────────────────────────────────────────
@dataclass(frozen=True)
class BindingPlan:
    """HWPX에서 쪽 배치 조회로 정하는 빈 쪽의 자리. 표지 뒤의 빈 쪽은 쪽 배치와 무관하므로 이 계획 없이 항상 삽입"""
    front_pad: bool = False              # 앞 구역(표지와 목차)의 끝에 빈 쪽을 두어 본문을 홀수 쪽에서 시작
    chapters: frozenset = frozenset()    # 앞에 빈 쪽을 둘 장의 순번 (새 쪽에서 시작하는 장을 1부터 셈)


def binding_plan(body_first: int, chapter_pages: list[int]) -> BindingPlan:
    """빈 쪽을 삽입하기 전 문서의 쪽 순번(0부터, 짝수 순번이 홀수 쪽)으로 빈 쪽의 자리를 정한다.
    body_first는 본문의 첫 쪽, chapter_pages는 새 쪽에서 시작하는 장마다의 첫 쪽.
    Why 조회 한 번: 빈 쪽은 새 쪽에서 시작하는 단위의 앞에만 들어가 단위 안의 쪽 배치를 바꾸지 않으므로 뒤 단위는 앞에 삽입한 빈 쪽 수만큼만 밀림"""
    shift = body_first % 2
    chapters = set()
    for ordinal, page in enumerate(chapter_pages, 1):
        if (page + shift) % 2:
            chapters.add(ordinal)
            shift += 1
    return BindingPlan(bool(body_first % 2), frozenset(chapters))


# ── 구간 (build --part) ──────────────────────────────────────────────────────
@dataclass
class Part:
    """구간: 새 쪽에서 시작하여 다음 새 쪽 시작 앞에서 끝나는 요소 묶음. 쪽 배치가 앞뒤 구간과 독립적"""
    start: int        # 첫 요소 순번
    end: int          # 마지막 요소 다음 순번
    title: str        # 구간 목록에 보일 첫 요소의 원고 표기
    counters: dict    # 첫 요소 직전의 제목 번호 (Numbering.n)


@dataclass
class PartFrame:
    """구간 조판의 앞뒤 조건. 조판기가 구간을 전체 문서의 같은 위치와 같은 번호, 같은 쪽 나눔 조건으로 조판하는 데 사용.
    Why 안내 쪽: 전체 문서에서 구간의 첫 요소는 쪽 나눔 바로 뒤에 놓이고 마지막 요소 뒤에는 다음 구간의 쪽 나눔이 옴.
    문서 첫 문단과 문서 끝의 처리는 렌더러마다 다르므로 구간 앞뒤에 안내 문단만 둔 쪽을 두어 실제 쪽 나눔 사이에 구간을 둠"""
    counters: dict | None   # 구간 첫 요소 직전의 제목 번호 (Numbering.n). 문서 첫 구간은 None
    notes: int              # 구간 앞 요소가 문서에 남기는 각주 수
    lead: str | None        # 구간 앞 안내 쪽의 문구. 문서 첫 구간은 None (전체 문서에서도 문서 첫머리)
    trail: str | None       # 구간 뒤 안내 쪽의 문구. 문서 마지막 구간은 None (전체 문서에서도 문서 끝)


def page_parts(elems: list[Element], page_break: str) -> list[Part]:
    """원고 요소를 구간으로 나눈다. 구간의 시작은 Numbering이 새 쪽을 정한 헤더와 '---' 줄의 다음 요소.
    Why Numbering 재사용: 조판기와 같은 규칙으로 경계를 정하여 구간 목록과 조판 결과의 쪽 나눔이 어긋나지 않게 함"""
    numbering, parts, after_break = Numbering(page_break), [], False
    for i, e in enumerate(elems):
        before = dict(numbering.n)
        heading_break = e.kind == "heading" and numbering.advance(e.level)
        if e.kind == "pagebreak":   # '---' 줄은 앞 구간의 끝에 두고 다음 요소부터 새 구간
            after_break = bool(parts)
            continue
        if not parts or heading_break or after_break:
            if parts:
                parts[-1].end = i
            mark = "#" * e.level + " " if e.kind == "heading" else ""
            text = e.text or (" | ".join(e.data["rows"][0]) if e.kind == "table" and e.data.get("rows") else e.kind)   # 캡션 없는 표는 머리글 행
            parts.append(Part(i, len(elems), (mark + shown_text(text))[:C.PART_TITLE_CHARS], before))
        after_break = False
    return parts


def notes_before(elems: list[Element], footnotes: dict, notes: "NoteRegistry", source_layout: str) -> int:
    """구간 앞 요소가 문서에 남기는 각주 수. 조판기의 요소 순회(build)와 같은 순서로 각주 인용을 NoteRegistry에 넣어 센다.
    Why: 각주 번호의 자릿수가 줄바꿈 위치를 바꾸므로 구간 문서의 각주 번호를 전체 문서와 같은 수에서 시작.
    쪽 중복 각주 정리로 생략되는 각주는 쪽 배치가 정하므로 세지 않음"""
    count, has_para = 0, False
    for e in attach_block_notes(copy.deepcopy(elems), source_layout):
        notes.enter(e.kind, e.level)
        texts = []
        if e.kind in BODY_KINDS or (e.kind == "source" and not has_para):   # 본문 문단의 각주 인용. 앞 문단이 없는 출처 줄은 주석 문단
            texts = [footnotes.get(seg, "") for kind, seg in inline_segments(e.text) if kind == "footnote"]
            has_para = has_para or e.kind in BODY_KINDS
        elif e.kind == "source":   # 본문 뒤 출처 줄은 직전 문단의 각주
            texts = [source_label(e.text)[1]]
        elif e.kind in ("heading", "summary"):
            has_para = False
        for text in texts:
            if notes.resolve(text)[0] is NoteAction.NEW:
                notes.remember(True)
                count += 1
    return count


def parse_part_spec(spec: str, total: int) -> tuple[int, int] | None:
    """--part 값 'N' 또는 'N-M'을 (첫 구간 번호, 마지막 구간 번호)로 바꾼다. 번호는 1부터. 범위를 벗어난 값은 None"""
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", spec.strip())
    if not m:
        return None
    first, last = int(m.group(1)), int(m.group(2) or m.group(1))
    return (first, last) if 1 <= first <= last <= total else None
