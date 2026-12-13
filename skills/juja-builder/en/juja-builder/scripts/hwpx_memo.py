"""HWPX memos: attaches memos to paragraphs found by a phrase and reads the memos in a document.

- Uses only public names of python-hwpx (doc.text.iter_paragraphs, doc.notes.add_memo, doc.notes.memos)
- Opening, saving and printing messages belong to the calling command. This module takes an open document and returns results only
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

# ── Settings ───────────────────────────────────────────────────────────────
# Places of paragraphs that can take a memo (python-hwpx ParagraphPlace.where values): body paragraphs, table cells and footnotes
# Why limited: by convention, review memos are not put on captions and headers, and memos there changed the layout of a review render in some cases
MEMO_PLACES = ("body", "cell", "footnote")
KEY_AT, KEY_TEXT, KEY_MATCH, KEY_NTH, KEY_AUTHOR = "at", "text", "match", "nth", "author"
REQUIRED_KEYS = (KEY_AT, KEY_TEXT)                    # phrase that finds the paragraph, memo text
OPTIONAL_KEYS = (KEY_MATCH, KEY_NTH, KEY_AUTHOR)      # characters to put the memo on, number of the candidate paragraph (from 1), author
EXCERPT_CHARS = 40                                    # length of paragraph text carried in results


class Result(Enum):
    ADDED = "added"            # the memo was attached
    EXISTS = "exists"          # the paragraph already has a memo with the same text, so none was attached
    NOT_FOUND = "not_found"    # no paragraph holding the phrase is in a place that can take a memo
    AMBIGUOUS = "ambiguous"    # several paragraphs hold the phrase and no number was given
    NTH_RANGE = "nth_range"    # the number is beyond the count of candidate paragraphs
    REFUSED = "refused"        # python-hwpx refused the memo (for example, the characters do not lie within one stretch of the same character shape)


PROBLEMS = (Result.NOT_FOUND, Result.AMBIGUOUS, Result.NTH_RANGE, Result.REFUSED)


@dataclass
class Candidate:
    """One paragraph holding the phrase. row and col are the row and column of a table cell (from 0), note_number is the footnote number"""
    paragraph: object
    where: str
    row: int | None
    col: int | None
    text: str
    note_number: int | None = None


@dataclass
class Outcome:
    """Outcome of one memo JSON entry"""
    entry: dict
    result: Result
    target: Candidate | None = None                              # paragraph that took the memo or already has it
    candidates: list[Candidate] = field(default_factory=list)    # candidate paragraphs of AMBIGUOUS and NTH_RANGE
    elsewhere: list[str] = field(default_factory=list)           # for NOT_FOUND, kinds of places outside the targets that hold the phrase
    detail: str = ""                                             # reason of REFUSED (python-hwpx error text)


@dataclass
class MemoInfo:
    """One memo in the document"""
    text: str
    author: str
    paragraph_text: str | None    # text of the paragraph the memo is anchored to. None for a memo anchored to no paragraph


def excerpt(text: str) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= EXCERPT_CHARS else flat[:EXCERPT_CHARS] + "…"


def load_spec(path: str) -> list[dict]:
    """Reads the memo JSON and checks the keys and values of its entries. Raises ValueError carrying every issue when an entry is wrong.
    Why: skipping an entry with a misspelled key would drop a memo the user asked for without notice"""
    entries = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError("the top level must be a list with at least one entry")
    issues = []
    for i, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            issues.append(f"entry {i}: not an object")
            continue
        unknown = sorted(set(entry) - set(REQUIRED_KEYS) - set(OPTIONAL_KEYS))
        if unknown:
            issues.append(f"entry {i}: unknown key {', '.join(unknown)}")
        for key in (*REQUIRED_KEYS, KEY_MATCH, KEY_AUTHOR):
            required = key in REQUIRED_KEYS
            if (required or key in entry) and not (isinstance(entry.get(key), str) and entry[key].strip()):
                issues.append(f"entry {i}: {key} must be a non-empty string")
        nth = entry.get(KEY_NTH)
        if KEY_NTH in entry and not (isinstance(nth, int) and not isinstance(nth, bool) and nth >= 1):
            issues.append(f"entry {i}: {KEY_NTH} must be an integer of 1 or more")
    if issues:
        raise ValueError("; ".join(issues))
    return entries


def attach(doc, entries: list[dict]) -> list[Outcome]:
    """Finds the paragraph holding the phrase of each entry and attaches the memo. Does not save; returns the outcomes in entry order.
    The calling command does not save when any outcome is a problem (PROBLEMS).
    Why: so that the same JSON is never run again on a file saved with only part of the entries"""
    from hwpx import HwpxError
    # The paragraph list is read once before any memo is attached. Why: the number (nth) counts in the document order before the command ran
    # Footnote number of each footnote paragraph. Why: footnotes citing the same source have the same text, so only the number tells the candidates apart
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
    """Returns the memos in the document in document order"""
    found = []
    for memo in doc.notes.memos:
        attrs = memo.attributes
        # The key of the author name differs between the form Hangul 2024 saves (Author) and the form python-hwpx 6.x saved (author)
        author = attrs.get("Author") or attrs.get("author") or ""
        found.append(MemoInfo(memo.text, author, memo.paragraph.text if memo.paragraph is not None else None))
    return found
