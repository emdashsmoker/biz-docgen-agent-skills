"""HWPX 메모: 문구로 찾은 문단에 메모를 삽입하고 문서에 든 메모를 읽는다.

- python-hwpx의 공개 이름(doc.text.iter_paragraphs, doc.notes.add_memo, doc.notes.memos)만 쓴다
- 문서 열기, 저장, 메시지 출력은 호출하는 명령이 맡는다. 이 모듈은 열린 문서를 받아 결과만 돌려준다
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

# ── 설정부 ─────────────────────────────────────────────────────────────────
# 메모를 삽입할 수 있는 문단의 자리 (python-hwpx ParagraphPlace.where 값): 본문 문단, 표 셀, 각주
# Why 한정: 캡션과 머리말은 문서 검토 관행에서 메모를 삽입하지 않는 자리이며 이 자리의 메모가 검수 렌더러의 배치를 바꾼 사례가 있음
MEMO_PLACES = ("body", "cell", "footnote")
KEY_AT, KEY_TEXT, KEY_MATCH, KEY_NTH, KEY_AUTHOR = "at", "text", "match", "nth", "author"
REQUIRED_KEYS = (KEY_AT, KEY_TEXT)                    # 문단을 찾는 문구, 메모 내용
OPTIONAL_KEYS = (KEY_MATCH, KEY_NTH, KEY_AUTHOR)      # 메모 범위로 지정할 글자, 후보 문단의 순번(1부터), 작성자
EXCERPT_CHARS = 40                                    # 결과에 싣는 문단 글자의 길이


class Result(Enum):
    ADDED = "added"            # 메모를 삽입했음
    EXISTS = "exists"          # 같은 문단에 같은 내용의 메모가 이미 있어 삽입하지 않음
    NOT_FOUND = "not_found"    # 문구가 든 문단이 메모를 삽입할 수 있는 자리에 없음
    AMBIGUOUS = "ambiguous"    # 문구가 든 문단이 여럿이고 순번 지정이 없음
    NTH_RANGE = "nth_range"    # 순번이 후보 문단의 수를 넘음
    REFUSED = "refused"        # python-hwpx가 메모 삽입을 거부 (메모 범위로 지정할 글자가 글자 모양이 같은 한 구간 안에 없는 경우 등)


PROBLEMS = (Result.NOT_FOUND, Result.AMBIGUOUS, Result.NTH_RANGE, Result.REFUSED)


@dataclass
class Candidate:
    """문구가 든 문단 하나. row와 col은 표 셀의 행과 열(0부터), note_number는 각주 번호"""
    paragraph: object
    where: str
    row: int | None
    col: int | None
    text: str
    note_number: int | None = None


@dataclass
class Outcome:
    """메모 JSON 항목 하나의 처리 결과"""
    entry: dict
    result: Result
    target: Candidate | None = None                              # 메모를 삽입했거나 이미 메모가 있는 문단
    candidates: list[Candidate] = field(default_factory=list)    # AMBIGUOUS, NTH_RANGE의 후보 문단
    elsewhere: list[str] = field(default_factory=list)           # NOT_FOUND에서 문구가 든 대상 밖 자리의 종류
    detail: str = ""                                             # REFUSED의 사유 (python-hwpx 오류 문구)


@dataclass
class MemoInfo:
    """문서에 든 메모 하나"""
    text: str
    author: str
    paragraph_text: str | None    # 메모가 삽입된 문단의 글자. 문단에 연결되지 않은 메모는 None


def excerpt(text: str) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= EXCERPT_CHARS else flat[:EXCERPT_CHARS] + "…"


def load_spec(path: str) -> list[dict]:
    """메모 JSON을 읽고 항목의 키와 값을 확인한다. 잘못된 항목이 있으면 문제 전체를 담은 ValueError.
    Why: 키 이름이 틀린 항목을 건너뛰면 유저가 요청한 메모가 알림 없이 빠짐"""
    entries = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError("최상위 값은 항목이 하나 이상 든 목록이어야 함")
    issues = []
    for i, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            issues.append(f"{i}번 항목: 객체가 아님")
            continue
        unknown = sorted(set(entry) - set(REQUIRED_KEYS) - set(OPTIONAL_KEYS))
        if unknown:
            issues.append(f"{i}번 항목: 알 수 없는 키 {', '.join(unknown)}")
        for key in (*REQUIRED_KEYS, KEY_MATCH, KEY_AUTHOR):
            required = key in REQUIRED_KEYS
            if (required or key in entry) and not (isinstance(entry.get(key), str) and entry[key].strip()):
                issues.append(f"{i}번 항목: {key} 값은 비어 있지 않은 문자열이어야 함")
        nth = entry.get(KEY_NTH)
        if KEY_NTH in entry and not (isinstance(nth, int) and not isinstance(nth, bool) and nth >= 1):
            issues.append(f"{i}번 항목: {KEY_NTH} 값은 1 이상의 정수여야 함")
    if issues:
        raise ValueError("; ".join(issues))
    return entries


def attach(doc, entries: list[dict]) -> list[Outcome]:
    """항목마다 문구가 든 문단을 찾아 메모를 삽입한다. 문서를 저장하지 않으며 결과를 항목 순서로 돌려준다.
    호출하는 명령은 문제(PROBLEMS)가 하나라도 있으면 저장하지 않는다.
    Why: 일부만 저장된 파일에 같은 JSON을 다시 실행하는 상황을 만들지 않기 위함"""
    from hwpx import HwpxError
    # 문단 목록은 메모를 삽입하기 전에 한 번 읽는다. Why: 순번(nth)의 기준을 명령 실행 전의 문서 순서로 고정
    # 각주 문단의 각주 번호. Why: 같은 출처를 적은 각주는 글자가 같아 후보 목록에서 번호로만 구분됨
    note_numbers = {paragraph: note.number for note in doc.notes.footnotes for paragraph in note.paragraphs}
    places = [Candidate(pl.paragraph, pl.where, pl.row, pl.col, pl.paragraph.text, note_numbers.get(pl.paragraph))
              for pl in doc.text.iter_paragraphs()]
    held = {(memo.paragraph, memo.text) for memo in doc.notes.memos if memo.paragraph is not None}
    outcomes = []
    for entry in entries:
        holders = [c for c in places if entry[KEY_AT] in c.text]
        targets = [c for c in holders if c.where in MEMO_PLACES]
        nth = entry.get(KEY_NTH)
        if not targets:
            elsewhere = sorted({c.where for c in holders})
            outcomes.append(Outcome(entry, Result.NOT_FOUND, elsewhere=elsewhere))
        elif nth is None and len(targets) > 1:
            outcomes.append(Outcome(entry, Result.AMBIGUOUS, candidates=targets))
        elif nth is not None and nth > len(targets):
            outcomes.append(Outcome(entry, Result.NTH_RANGE, candidates=targets))
        else:
            target = targets[(nth or 1) - 1]
            if (target.paragraph, entry[KEY_TEXT]) in held:
                outcomes.append(Outcome(entry, Result.EXISTS, target=target))
                continue
            try:
                doc.notes.add_memo(entry[KEY_TEXT], paragraph=target.paragraph, match=entry.get(KEY_MATCH),
                                   author=entry.get(KEY_AUTHOR))
            except HwpxError as ex:
                outcomes.append(Outcome(entry, Result.REFUSED, target=target, detail=str(ex)))
                continue
            held.add((target.paragraph, entry[KEY_TEXT]))
            outcomes.append(Outcome(entry, Result.ADDED, target=target))
    return outcomes


def memos(doc) -> list[MemoInfo]:
    """문서에 든 메모를 문서 순서로 돌려준다"""
    found = []
    for memo in doc.notes.memos:
        attrs = memo.attributes
        # 작성자 이름의 키는 한/글 2024 저장 형식(Author)과 python-hwpx 6.x 저장 형식(author)이 다름
        author = attrs.get("Author") or attrs.get("author") or ""
        found.append(MemoInfo(memo.text, author, memo.paragraph.text if memo.paragraph is not None else None))
    return found
