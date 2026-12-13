"""다른 입력(DOCX, XLSX, HWPX)을 계위 규범 Markdown 원고로 옮긴다. 본문을 다시 입력하지 않고 구조만 바꾼다."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import config as C
from config import msg

ROLE_MD = {"chapter": "# ", "section": "## ", "subsection": "### ", "ganada": "#### ", "square": "□ ",
           "circle": "- ", "dash": "    - ", "dot": "        - ", "note": "※ ", "source": "> ",
           "table_title": "<표> ", "fig_title": "[그림] "}
LEADING_MARK_RE = re.compile(r"^(제\s*\d+\s*장|\d+(?:\.\d+)*\.?|[가-힣]\.|[□■○❍◦ㅇ\-ㆍ·※*]|<표[^>]*>|\[그림[^\]]*\])\s*")
HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"


def _pipe_table(rows: list[list[str]]) -> list[str]:
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    return ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width] + ["| " + " | ".join(r) + " |" for r in rows[1:]] + [""]


def summary_box_lines(table, names: dict, summary_style: str | None) -> list[str] | None:
    """요약 상자(1행 1칸 표의 문단이 모두 요약 스타일이거나 요약 기호로 시작)의 요약 줄 원고. 요약 상자가 아니면 None"""
    cells = list(table.element.iter(f"{HP}tc"))
    if len(cells) != 1:
        return None
    paras = [(names.get(pe.get("styleIDRef"), ""), "".join(t.text or "" for t in pe.iter(f"{HP}t")).strip())
             for pe in cells[0].iter(f"{HP}p")]
    paras = [(style, text) for style, text in paras if text]
    if not paras or not all((summary_style and style == summary_style) or text.startswith(C.SUMMARY_MARK) for style, text in paras):
        return None
    token = C.label("notation.summary")[0]
    return [f"({token}: {text.removeprefix(C.SUMMARY_MARK).strip()})" for _, text in paras] + [""]


def guess_role(text: str) -> str | None:
    """스타일 이름으로 역할을 알 수 없는 문단(기호를 직접 입력한 문서)의 역할 추정"""
    for pat, role in ((r"^제\s*\d+\s*장\b", "chapter"), (r"^\d+\.\d+\.\d+\s", "subsection"), (r"^\d+\.\d+\s", "section"),
                      (r"^[가-힣]\.\s", "ganada"), (r"^[□■]", "square"), (r"^[○❍◦ㅇ]", "circle"),
                      (r"^-\s", "dash"), (r"^[ㆍ·•]", "dot"), (r"^[※*]", "note"), (r"^(자료|출처)\s*[:：]", "source"),
                      (r"^<표", "table_title"), (r"^\[그림", "fig_title")):
        if re.match(pat, text):
            return role
    return None


def hwpx_to_md(src: str, out: str | None, profile_spec: str | None, image_dir: str | None):
    """기존 HWPX 열람(서식 포함 Markdown 내보내기) 또는 계위 복원(--profile) 원고 생성.
    계위 복원은 스타일 이름을 역할로 역대응하고 실패분은 기호와 번호 패턴으로 추정한다. 그림, 각주, 첨자는 복원하지 않는다."""
    from hwpx_writer import hwpx_document_class, load_profile
    doc = hwpx_document_class().open(os.path.abspath(src))
    out = out or os.path.splitext(src)[0] + ".md"
    if not profile_spec:
        try:
            from hwpx_automation.markdown import to_markdown
        except ImportError as ex:
            sys.exit(msg("err_no_hwpx", err=ex))
        kw = {"image_dir": image_dir, "image_ref_prefix": os.path.basename(image_dir) + "/"} if image_dir else {}
        md = to_markdown(doc, rich=True, detect_headings=True, **kw)
        Path(out).write_text(md, encoding="utf-8")
        print(msg("export_ok", out=out, n=len(md), extra=""))
        return
    profile = load_profile(profile_spec)
    rev = {v: k for k, v in profile.items() if isinstance(v, str) and k in ROLE_MD}
    names = {sid: st.name for sid, st in doc.styles.items()}
    images = {it.item_id: it for it in doc.media.images}
    lines, img_n = [], 0
    if image_dir:
        os.makedirs(image_dir, exist_ok=True)
    for sec in doc.sections:
        for p in sec.paragraphs:
            pics = list(p.element.iter(f"{HP}pic"))
            if pics and image_dir:
                for pic in pics:
                    ref = next((x for x in pic.iter() if x.tag.endswith("}img")), None)
                    item = images.get(ref.get("binaryItemIDRef")) if ref is not None else None
                    if item is None:
                        continue
                    img_n += 1
                    fn = f"img{img_n:03d}.{item.format}"
                    Path(image_dir, fn).write_bytes(doc.package.read(item.href))
                    lines.append(f"![]({os.path.basename(image_dir)}/{fn})")
            if p.tables:
                for t in p.tables:
                    box = summary_box_lines(t, names, profile.get("summary"))
                    if box is not None:   # 요약 상자는 파이프 표 대신 요약 줄로 복원
                        lines.extend(box)
                        continue
                    grid, seen = [], set()
                    for row in t.cell_map:   # 병합 셀은 첫 위치에만 내용, 나머지는 빈 칸
                        line = []
                        for pos in row:
                            key = id(pos.cell.element)
                            line.append("" if key in seen else pos.cell.text.replace("\n", "<br>"))
                            seen.add(key)
                        grid.append(line)
                    # 표의 caption은 python-hwpx의 공개 이름 목록 밖의 속성. 목록에 표 객체에서 캡션을 읽는 다른 이름이 없어 유지
                    cap = t.caption.text.strip() if getattr(t, "caption", None) else ""
                    if cap:
                        lines.append("<표> " + LEADING_MARK_RE.sub("", cap))
                    lines.extend(_pipe_table(grid))
                continue
            text = p.text.strip()
            if not text:
                continue
            if profile.get("summary_title") and names.get(str(p.style_id_ref)) == profile["summary_title"]:   # 요약 상자 제목은 지시 줄로 복원
                lines.append(f"({C.label('notation.summary_title')[0]}: {text})")
                continue
            role = rev.get(names.get(str(p.style_id_ref), ""), None) or guess_role(text)
            lines.append(ROLE_MD[role] + LEADING_MARK_RE.sub("", text) if role else text)
    md = "\n".join(lines) + "\n"
    Path(out).write_text(md, encoding="utf-8")
    print(msg("export_ok", out=out, n=len(md), extra=msg("export_hier")))


def _docx_para_key(p) -> str:
    """문단의 계위 판별 키: 스타일명 | 왼쪽 들여쓰기 | 자동번호 여부 | 선두 기호"""
    pf = p.paragraph_format
    indent = int((pf.left_indent or 0) / 12700 * 10) if pf.left_indent is not None else 0
    numbered = p._p.pPr is not None and p._p.pPr.numPr is not None
    lead = p.text.lstrip()[:1] if p.text.strip() else ""
    lead = lead if lead in "□■○◦❍ㅇ-ㆍ·※*" else ""
    return f"{p.style.name}|{indent}|{'num' if numbered else ''}|{lead}"


def docx_to_md(src: str, out: str | None, mapping: str | None):
    """1단계(mapping 없음): 문단 유형별 건수와 표본 출력. 2단계: 유저와 확정한 대응 JSON으로 원고 생성."""
    import docx
    d = docx.Document(src)
    if not mapping:
        keys: dict[str, list[str]] = {}
        for p in d.paragraphs:
            if p.text.strip():
                keys.setdefault(_docx_para_key(p), []).append(p.text.strip()[:40])
        print(msg("docx2md_keys"))
        for k, v in sorted(keys.items(), key=lambda kv: -len(kv[1])):
            print(msg("docx2md_key_line", key=k, n=len(v), sample=v[0]))
        print(msg("docx2md_roles"))
        return
    mp = json.loads(Path(mapping).read_text(encoding="utf-8"))
    lines = []
    pi, ti = 0, 0
    for child in d.element.body.iterchildren():
        tag = child.tag.split("}")[1]
        if tag == "p":
            p = d.paragraphs[pi]
            pi += 1
            if not p.text.strip():
                continue
            role = mp.get(_docx_para_key(p), "circle")
            if role == "skip":
                continue
            lines.append(ROLE_MD[role] + LEADING_MARK_RE.sub("", p.text.strip()))
        elif tag == "tbl":
            t = d.tables[ti]
            ti += 1
            lines.extend(_pipe_table([[c.text.strip().replace("\n", "<br>") for c in r.cells] for r in t.rows]))
    o = out or os.path.splitext(src)[0] + ".md"
    Path(o).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(msg("docx2md_ok", out=o, paras=pi, tables=ti))


def xlsx_to_md(src: str, out: str | None, allow_wide: bool):
    """시트마다 <표> 캡션과 파이프 표를 만든다. 열이 많으면 행열 전환 또는 표 분할을 유저에게 묻도록 알린다."""
    import openpyxl
    wb = openpyxl.load_workbook(src, data_only=True)
    lines = []
    for ws in wb.worksheets:
        rows = [[("" if v is None else (f"{v:,}" if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)).strip())
                 for v in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(r)]
        if not rows:
            continue
        ncol = max(len(r) for r in rows)
        if ncol > C.XLSX_WIDE_COLS and not allow_wide:
            print(msg("xlsx2md_wide", sheet=ws.title, n=ncol))
        lines.append(f"<표> {ws.title}")
        lines.extend(_pipe_table(rows))
    o = out or os.path.splitext(src)[0] + ".md"
    Path(o).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(msg("xlsx2md_ok", out=o, n=len(wb.worksheets)))
