"""검수용 렌더링(HWPX는 rhwp 또는 LibreOffice+H2Orestart, DOCX는 LibreOffice)과 대체 글꼴 설정.
렌더러와 글꼴은 스킬에 포함하지 않고 실행 환경에 설치된 것을 찾아 쓴다."""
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


# ── 렌더러 탐색 ────────────────────────────────────────────────────────────
def find_rhwp() -> str | None:
    # cargo install이 실행 파일을 두는 폴더. PATH에 이 폴더가 없는 실행 환경에서도 cargo로 설치한 rhwp를 찾기 위함
    cargo_bins = [os.path.join(root, "bin") for root in (os.environ.get("CARGO_INSTALL_ROOT"), os.environ.get("CARGO_HOME"),
                                                          os.path.expanduser("~/.cargo")) if root]
    for cand in (os.path.join(C.SCRIPT_DIR, "rhwp", "rhwp"), os.path.join(C.SCRIPT_DIR, "rhwp", "rhwp.exe"),
                 shutil.which("rhwp"), os.path.expanduser("~/.local/bin/rhwp"),
                 *(os.path.join(folder, name) for folder in cargo_bins for name in ("rhwp", "rhwp.exe"))):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def rhwp_supports(rhwp: str, command: str, flag: str | None = None) -> bool:
    """명령과 옵션의 존재를 도움말 출력으로 확인. 설정값은 스크립트 작성 시점의 이름이므로 설치된 버전과 대조한다."""
    res = subprocess.run([rhwp, command, "--help"], capture_output=True, text=True)
    text = res.stdout + res.stderr
    # 미지 명령에도 전체 사용법을 출력하는 버전이 있어 사용법 문구만으로는 존재를 확인할 수 없음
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
    """산출물을 둘 디렉터리. 원본 옆이 읽기 전용이면 현재 작업 디렉터리를 쓴다."""
    d = os.path.dirname(os.path.abspath(path))
    return d if os.access(d, os.W_OK) else os.getcwd()


def resolve_engine(engine: str, rhwp_opt: str | None, src: str = "") -> str:
    if src.lower().endswith(".docx"):
        return "soffice"
    if engine == "auto":
        return "rhwp" if (rhwp_opt or find_rhwp()) else ("soffice" if find_soffice() else "")
    return engine


def render_copy(src: str, strip_newnum: bool = False, dest_dir: str | None = None) -> str:
    """HWPX 검수 전용 사본. 근사 렌더러 한계 회피용 치환만 넣고 납품물은 바꾸지 않는다.
    - 소프트 하이픈 글머리를 하이픈으로. 본문과 글머리 정의 양쪽 치환
    - strip_newnum: 본문 중간 번호 새로 시작 컨트롤 제거 (H2Orestart가 첫 문단 밖의 것에서 변환 실패)"""
    # ASCII 파일명 (H2Orestart 로케일 문제 회피). 같은 폴더의 동시 렌더링이 겹치지 않도록 이름마다 고유 접미사.
    # dest_dir는 검수 파일을 두는 폴더 (render --outdir, build 목차 대조의 임시 폴더). 없으면 원본 옆
    fd, work = tempfile.mkstemp(prefix="_render_copy_", suffix=".hwpx", dir=dest_dir or writable_dir(src))
    os.close(fd)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(work, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            d = zin.read(it.filename)
            # - 계위 기호는 header.xml의 글머리 정의에 있음. 본문만 치환하면 기호가 사라진 채 렌더됨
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
    """내용을 바꾸지 않은 검수 사본. LibreOffice는 연 문서 옆에 잠금 파일을 만들므로 납품 폴더 밖의 사본을 연다"""
    fd, work = tempfile.mkstemp(prefix="_render_copy_", suffix=os.path.splitext(src)[1], dir=dest_dir)
    os.close(fd)
    shutil.copyfile(src, work)
    return work


def _soffice_pdf(src: str, pdf: str, export: str = C.SOFFICE_PDF_EXPORT) -> str:
    soffice = find_soffice()
    if not soffice:
        sys.exit(msg("err_no_soffice"))
    profile_dir = tempfile.mkdtemp(prefix="lo_profile_")   # 렌더링마다 전용 사용자 프로필을 쓰고 끝나면 삭제
    try:
        return _soffice_convert(soffice, src, pdf, "file://" + profile_dir.replace(os.sep, "/"), export)
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)


def _soffice_convert(soffice: str, src: str, pdf: str, profile: str, export: str = C.SOFFICE_PDF_EXPORT) -> str:
    """LibreOffice로 PDF 변환. DOCX의 PAGEREF 쪽 참조는 LibreOffice가 PDF로 내보낼 때 다시 계산하여 표시한다.
    export는 내보내기 필터와 옵션(--convert-to 인자)"""
    # 같은 폴더의 동시 렌더링이 겹치지 않도록 변환 폴더 이름마다 고유 접미사. PDF를 둘 폴더에 만들어 납품 폴더를 건드리지 않음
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
    """파일 이름의 숫자를 수로 비교하는 정렬 키. 쪽 번호의 자릿수가 달라도 쪽 순서를 유지"""
    return [int(token) if token.isdigit() else token for token in re.split(r"(\d+)", name)]


def rhwp_png_pages(rhwp: str, src: str, outdir: str, dpi: int = C.PNG_MODE_DPI, pages: list[int] | None = None) -> list[str]:
    """rhwp의 쪽 PNG 출력 명령을 실행하고 쪽 순서의 PNG 경로 목록을 반환. pages는 그릴 쪽번호(1부터, 오름차순)이며 None이면 모든 쪽"""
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
    try:   # 출력 목록(JSON)에 쪽 번호가 있으면 그 순서를 사용. 목록 형식이 다른 버전은 파일 이름의 번호 순서를 사용
        listed = [os.path.join(outdir, os.path.basename(page["path"]))
                  for page in sorted(json.loads(res.stdout)["pages"], key=lambda page: page["page"])]
        if listed and all(os.path.exists(path) for path in listed):
            pages = listed
    except (ValueError, KeyError, TypeError):
        pass
    return pages


def png_pages_to_pdf(pages: list[str], pdf: str) -> None:
    """쪽 PNG를 쪽 순서대로 한 쪽에 1장씩 담은 PDF를 저장. 쪽 크기는 PNG에 기록된 해상도로 정해짐."""
    try:
        from PIL import Image
    except ImportError:
        sys.exit(msg("err_no_pillow"))
    dpi = float(C.PNG_MODE_DPI)
    for index, path in enumerate(pages):
        with Image.open(path) as im:
            dpi = float(im.info.get("dpi", (dpi,))[0] or dpi)
            rgba = im.convert("RGBA")
        sheet = Image.new("RGB", rgba.size, "white")   # 투명한 바탕을 흰 종이로 채움. PDF의 JPEG 저장은 투명도를 담지 못함
        sheet.paste(rgba, mask=rgba.getchannel("A"))
        # Why: 쪽마다 파일에 이어 붙여 긴 문서의 메모리 사용을 한 쪽 분량으로 유지
        sheet.save(pdf, "PDF", append=index > 0, resolution=dpi, quality=C.PNG_MODE_JPEG_QUALITY)


def to_pdf(src: str, pdf: str, engine: str, rhwp_opt: str | None, png_mode: bool = False) -> str:
    """문서를 PDF로. 사용한 엔진명 반환. png_mode는 rhwp 경로에서 쪽 PNG 출력을 쪽 순서대로 담은 PDF를 산출."""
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
    """render가 만드는 쪽 PNG 파일 이름 (p-N.png)"""
    return [f for f in os.listdir(folder) if re.fullmatch(r"p-\d+\.png", f)]


def render(src: str, outdir: str | None, dpi: int, engine: str, rhwp_opt: str | None, keep_soft_hyphen: bool,
           png_mode: bool = False, pages: str | None = None, changed: bool = False):
    """문서를 PDF와 쪽 PNG로 렌더. pages(쪽 범위)나 changed(달라진 쪽)를 주면 대상 쪽의 PNG만 산출.
    Why 쪽 배치는 문서 전체 기준: 쪽 배치 계산은 짧고 쪽을 그리는 단계가 길어서 그리는 쪽만 줄여도 줄바꿈과 쪽 경계가 전체 렌더와 같음"""
    engine = resolve_engine(engine, rhwp_opt, src)
    is_hwpx = src.lower().endswith(".hwpx")
    base = os.path.splitext(os.path.basename(src))[0]
    stem = os.path.join(writable_dir(src), base)
    # --outdir를 주면 PDF와 검수 사본도 그 폴더에 둔다. 납품 폴더의 문서를 렌더링해도 검수 파일이 납품 폴더에 섞이지 않음
    copy_dir = outdir
    pdf = os.path.join(outdir, base + ".pdf") if outdir else stem + ".pdf"
    outdir = outdir or stem + "_pages"
    os.makedirs(outdir, exist_ok=True)
    wanted = parse_pages(pages) if pages else None   # 그릴 쪽번호. None이면 모든 쪽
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
        # 쪽 PNG 출력으로 바로 그리는 경로: 쪽 수를 아는 rhwp 렌더의 쪽 범위와 달라진 쪽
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
            if partial and wanted is None:   # 쪽 수를 모르는 경로에서 쪽 범위 없이 --changed만 준 렌더: 모든 쪽을 산출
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
    finally:   # 렌더링이 실패해도 검수 사본을 남기지 않음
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
        if drawn:   # 이 폴더의 첫 렌더는 모든 쪽이 새 쪽이므로 알리지 않음
            print(msg("info_fresh_pages", n=len(fresh), pages=page_list(fresh)) if fresh else msg("info_fresh_none"))
        if page_pngs(outdir):   # 쪽 PNG로 그린 쪽만 기록. PDF만 만든 렌더는 열람할 쪽 PNG가 없음
            save_drawn(outdir, drawn | {signatures[page - 1] for page in (wanted if partial else range(1, total + 1))})
    shown = set(wanted) if partial else None   # 쪽 범위 렌더는 그린 쪽의 알림만 출력
    hidden = sum(1 for page, _ in notices if shown is not None and page is not None and page not in shown)
    for page, line in notices:
        if shown is None or page is None or page in shown:
            print(line)
    if hidden:
        print(msg("info_warn_elsewhere", n=hidden))


def clear_page_pngs(outdir: str):
    """이전 렌더의 쪽 PNG만 지움. 같은 폴더의 PDF와 다른 파일은 유지"""
    for name in page_pngs(outdir):
        os.remove(os.path.join(outdir, name))


# ── 쪽 범위 렌더와 달라진 쪽 렌더 ────────────────────────────────────────────
def parse_pages(spec: str) -> list[int]:
    """쪽 범위 표기(`41-60,75`)를 오름차순 쪽번호 목록으로"""
    pages: set[int] = set()
    for token in spec.split(","):
        m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?", token)
        first, last = (int(m.group(1)), int(m.group(2) or m.group(1))) if m else (0, 0)
        if not 1 <= first <= last:
            sys.exit(msg("err_pages_spec", spec=spec))
        pages.update(range(first, last + 1))
    return sorted(pages)


def pages_in_document(wanted: list[int] | None, total: int | None) -> list[int] | None:
    """그릴 쪽 가운데 문서에 있는 쪽. 문서에 없는 쪽은 알리고 제외. 쪽 범위가 없으면(wanted None) 모든 쪽. 쪽 수를 모르면(total None) 그대로 둠"""
    if wanted is None:
        return list(range(1, total + 1)) if total is not None else None
    outside = [page for page in wanted if total is not None and page > total]
    if outside:
        print(msg("warn_pages_outside", pages=page_list(outside), total=total))
    return [page for page in wanted if page not in set(outside)]


def page_runs(pages: list[int]) -> list[tuple[int, int]]:
    """오름차순 쪽번호를 이어진 구간(첫 쪽, 끝 쪽)으로 묶음"""
    runs: list[tuple[int, int]] = []
    for page in pages:
        if runs and page == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], page)
        else:
            runs.append((page, page))
    return runs


def page_list(pages: list[int]) -> str:
    """쪽번호 목록의 표기 (예 41-43, 47)"""
    return ", ".join(str(first) if first == last else f"{first}-{last}" for first, last in page_runs(pages))


def pdf_page_count(pdf: str) -> int | None:
    """PDF의 쪽 수. 조회 명령이 없거나 출력을 읽지 못하면 None"""
    command = shutil.which(C.PAGE_COUNT_COMMAND[0])
    if not command:
        return None
    found = re.search(r"^Pages:\s*(\d+)", subprocess.run([command, *C.PAGE_COUNT_COMMAND[1:], pdf],
                                                        capture_output=True, text=True).stdout, re.M)
    return int(found.group(1)) if found else None


def draw_rhwp_pages(rhwp: str, src: str, outdir: str, dpi: int, pages: list[int], total: int):
    """rhwp의 쪽 PNG 출력으로 지정한 쪽을 그려 전체 렌더와 같은 이름(p-N.png)으로 저장.
    Why PDF를 거치지 않음: PDF 출력은 문서 전체를 그리므로 쪽 수에 비례하여 오래 걸림"""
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
    """rhwp의 쪽 배치 출력에서 읽은 쪽 목록. 명령이 없거나 출력을 읽지 못하면 None"""
    if not rhwp_supports(rhwp, C.RHWP_PAGES_COMMAND, C.RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, C.RHWP_PAGES_COMMAND, path, C.RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    try:
        pages = json.loads(res.stdout)["pages"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return None
    return pages if isinstance(pages, list) else None


def page_signatures(path: str, layout: list[dict]) -> list[str] | None:
    """쪽마다 놓인 항목의 문구, 모양(글자 모양, 문단 모양, 개체와 셀의 크기), 배치 값(줄 수, 높이, 표의 행 범위)으로 만든 쪽 지문.
    쪽 배치 출력의 형식이 다르면 None.
    Why 쪽번호와 문단 순번 제외: 앞 구간의 분량이 바뀌어 쪽이 밀려도 문구와 배치가 같은 쪽은 같은 지문이 됨.
    부분 조판의 쪽과 문서 전체 조판의 쪽도 같은 기준으로 대조"""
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
    """새 쪽에서 시작하는 구간의 첫 쪽번호. 구역의 첫 쪽과 원고가 정한 쪽 나눔 문단이 처음 놓인 쪽"""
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
    """이 폴더에서 이전에 그린 쪽의 지문. 기록이 없거나 읽지 못하면 빈 집합"""
    try:
        with open(os.path.join(outdir, C.RENDER_RECORD_FILE), encoding="utf-8") as fh:
            return set(json.load(fh)["signatures"])
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def save_drawn(outdir: str, signatures: set[str]):
    with open(os.path.join(outdir, C.RENDER_RECORD_FILE), "w", encoding="utf-8") as fh:
        json.dump({"signatures": sorted(signatures)}, fh)


# ── 나뉜 표의 행 배치 점검 ──────────────────────────────────────────────────
HWPX_NS = {"hp": "http://www.hancom.co.kr/hwpml/2011/paragraph", "hh": "http://www.hancom.co.kr/hwpml/2011/head"}
BORDER_TAGS = tuple(f"{{{HWPX_NS['hh']}}}{side}Border" for side in ("left", "right", "top", "bottom"))


def table_row_groups(path: str) -> dict[tuple[int, int], tuple[int, int, int, str]]:
    """문서의 표마다 (구역 순번, 문단 순번) → row_groups의 값"""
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
    """표의 (행 수, 첫 본문 행 순번, 첫 출처 행 순번, 캡션 문구).
    단위 행과 출처 행은 테두리 없는 병합 셀 하나로 된 행, 머리글 행은 제목 셀로만 된 행"""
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
    """표 캡션의 문구. 캡션 번호는 자동 번호 필드에 저장된 값"""
    text, number = f"{{{HWPX_NS['hp']}}}t", f"{{{HWPX_NS['hp']}}}autoNum"
    caption = tbl.find("hp:caption", HWPX_NS)
    if caption is None:
        return ""
    return "".join(el.get("num", "") if el.tag == number else el.text or ""
                   for el in caption.iter() if el.tag in (text, number))


# ── 쪽 중복 각주 정리의 쪽 판별 ────────────────────────────────────────────────
def hwpx_paragraph_pages(path: str, rhwp: str) -> dict[tuple[int, int], list[int]] | None:
    """(구역 순번, 문단 순번) → 문단이 놓인 쪽 순번(오름차순). rhwp의 쪽 배치 기준. 쪽 배치 출력을 읽지 못하면 None"""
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
    """각주 인용 위치(구역 순번, 문단 순번, 문단 끝 여부)마다 인용이 놓인 쪽 순번. 판별하지 못한 인용은 None.
    쪽 배치 출력을 쓸 수 없으면 목록 대신 None.
    Why XML과 쪽 배치 출력의 대조: 쪽 경계는 조판 엔진의 계산 결과이며 조판기가 만든 XML에는 없음"""
    rhwp = find_rhwp()
    placed = hwpx_paragraph_pages(path, rhwp) if rhwp else None
    if placed is None:
        return None
    pages = []
    for section, paragraph, tail in positions:
        on = placed.get((section, paragraph), [])
        # 두 쪽에 걸친 문단은 문단 끝의 인용만 마지막 쪽으로 판별. 문단 중간의 인용은 줄 위치를 알 수 없어 판별하지 않음
        pages.append(on[0] if len(on) == 1 else on[-1] if on and tail else None)
    return pages


def docx_note_pages(path: str, count: int) -> list[int | None] | None:
    """판별용 책갈피를 둔 DOCX에서 인용 순번(0부터 count 미만)마다 책갈피가 놓인 쪽. 책갈피를 찾지 못한 인용은 None.
    LibreOffice가 책갈피를 PDF 목적지로 내보내고 poppler가 목적지의 쪽을 조회. 변환이나 조회를 할 수 없으면 목록 대신 None"""
    lister = shutil.which(C.PDF_DESTS_COMMAND[0])
    if not find_soffice() or not lister:
        return None
    work = tempfile.mkdtemp(prefix="note_pages_")
    try:
        pdf = os.path.join(work, "probe.pdf")
        try:
            _soffice_pdf(path, pdf, C.SOFFICE_PDF_EXPORT_DESTS)
        except SystemExit:   # 변환 실패는 판별 불가로 돌려주어 조판이 정리 없이 계속되게 함
            return None
        listing = subprocess.run([lister, *C.PDF_DESTS_COMMAND[1:], pdf], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    name = re.escape(C.DOCX_NOTE_PROBE_BOOKMARK.format(n="0")).replace("0", r"(\d+)")
    found = {int(m.group(2)): int(m.group(1)) for m in re.finditer(rf'^\s*(\d+)\s.*"{name}"\s*$', listing, re.M)}
    if count and not found:   # 목적지 내보내기나 목적지 조회를 지원하지 않는 버전
        return None
    return [found.get(index) for index in range(count)]


# ── 목차 쪽번호 방식의 쪽 조회 (build --toc-pages rhwp|soffice) ─────────────────
FRONT_SECTION = 0   # 표지와 목차를 담은 앞 구역의 순번. 목차를 삽입한 문서는 본문이 다음 구역에서 시작


def toc_pages(path: str, engine: str) -> tuple[dict[str, int] | None, str]:
    """책갈피 방식으로 조판한 문서에서 목차 책갈피 이름 → 본문 구역의 첫 쪽을 1로 센 쪽번호. 조회 수단이 없으면 None.
    둘째 값은 조회하지 못한 경우의 사유. engine은 rhwp 또는 soffice이며 DOCX는 soffice만 지원"""
    if path.lower().endswith(".docx"):
        return docx_toc_pages(path), msg("why_no_docx_pages")
    if engine == "rhwp":
        return hwpx_toc_pages_rhwp(path), msg("why_no_rhwp_pages", cmd=C.RHWP_PAGES_COMMAND)
    return hwpx_toc_pages_soffice(path), msg("why_no_hwpx_marks")


def hwpx_toc_pages_rhwp(path: str) -> dict[str, int] | None:
    """rhwp의 쪽 배치 출력에서 책갈피가 놓인 쪽을 읽음. 문단 글자의 책갈피는 줄 항목, 표 안의 책갈피는 개체 항목이 놓인 첫 쪽.
    Why 항목 종류 구분: 개체만 담은 문단은 개체가 다음 쪽으로 넘어가도 앞 쪽에 줄 항목을 남길 수 있음.
    본문 앞의 쪽 수는 첫 구역(표지와 목차)에 속한 쪽의 수"""
    rhwp = find_rhwp()
    if not rhwp or not rhwp_supports(rhwp, C.RHWP_PAGES_COMMAND, C.RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, C.RHWP_PAGES_COMMAND, path, C.RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    first_page: dict[tuple[int, int, bool], int] = {}   # (구역 순번, 문단 순번, 개체 항목 여부) → 처음 놓인 쪽 순번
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
    """표식 글자를 넣은 조회용 사본을 LibreOffice(H2Orestart)로 PDF로 바꾸고 PDF 글자에서 표식이 놓인 쪽을 읽음.
    Why 표식 글자: H2Orestart는 HWPX의 책갈피를 PDF로 옮기지 않음"""
    reader = shutil.which(C.PDF_TEXT_COMMAND[0])
    if not find_soffice() or not reader:
        return None
    work = tempfile.mkdtemp(prefix="toc_pages_")
    try:
        probe, pdf = os.path.join(work, "probe.hwpx"), os.path.join(work, "probe.pdf")
        names = toc_refs.hwpx_probe_copy(path, probe)
        try:
            _soffice_pdf(render_copy(probe, strip_newnum=True, dest_dir=work), pdf)
        except SystemExit:   # 변환 실패는 조회 불가로 돌려주어 조판이 책갈피 방식으로 계속되게 함
            return None
        text = subprocess.run([reader, *C.PDF_TEXT_COMMAND[1:], pdf, "-"], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return toc_refs.body_page_numbers(names, toc_refs.mark_pages(text.split(C.PDF_PAGE_SEPARATOR)))


def docx_toc_pages(path: str) -> dict[str, int] | None:
    """책갈피 이름을 바꾼 조회용 사본을 LibreOffice로 PDF로 바꾸고 PDF 목적지에서 책갈피가 놓인 쪽을 읽음.
    목적지 내보내기나 목적지 조회를 지원하지 않는 버전은 None"""
    lister = shutil.which(C.PDF_DESTS_COMMAND[0])
    if not find_soffice() or not lister:
        return None
    work = tempfile.mkdtemp(prefix="toc_pages_")
    try:
        probe, pdf = os.path.join(work, "probe.docx"), os.path.join(work, "probe.pdf")
        names = toc_refs.docx_probe_copy(path, probe)
        try:
            _soffice_pdf(probe, pdf, C.SOFFICE_PDF_EXPORT_DESTS)
        except SystemExit:   # 변환 실패는 조회 불가로 돌려주어 조판이 책갈피 방식으로 계속되게 함
            return None
        listing = subprocess.run([lister, *C.PDF_DESTS_COMMAND[1:], pdf], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    pages = toc_refs.dest_pages(listing)
    return toc_refs.body_page_numbers(names, pages) if pages else None


def table_break_warnings(path: str, layout: list[dict]) -> list[tuple[int | None, str]]:
    """쪽 경계에서 나뉜 표 중 본문 행 없이 단위 행과 머리글 행만 놓인 쪽, 출처 행만 놓인 쪽을 알리는 (쪽번호, 줄). rhwp의 쪽 배치(layout) 기준.
    Why: HWPX는 행을 다음 행과 같은 쪽에 두는 속성이 없어 조판 단계에서 막을 수 없고 렌더 결과에서만 확인 가능"""
    groups = table_row_groups(path)
    lines = []
    try:
        for page in layout:
            for column in page["columns"]:
                for item in column["items"]:
                    n_rows, first_body, first_source, title = groups.get((page["section"], item["paraIndex"]), (0, 0, 0, ""))
                    if item["kind"] != "partialTable" or n_rows != item["table"]["rowCount"]:
                        continue   # 나뉘지 않은 표와 문서 구조에서 찾지 못한 표는 점검 대상에서 제외
                    number = page["pageIndex"] + 1
                    if item["endRow"] <= first_body:
                        lines.append((number, msg("warn_table_break_head", page=number, title=title)))
                    elif item["startRow"] >= first_source:
                        lines.append((number, msg("warn_table_break_source", page=number, title=title)))
    except (KeyError, TypeError):
        return [(None, msg("info_table_break_skipped", cmd=C.RHWP_PAGES_COMMAND))]
    return lines


# ── 쪽 끝 제목 점검 ────────────────────────────────────────────────────────
PARA_TAG = f"{{{HWPX_NS['hp']}}}p"
# 문단의 run에 놓이는 요소 중 개체가 아닌 요소 (글자, 구역 설정, 조판부호). 그 밖의 요소는 표, 그림 등 개체
NON_OBJECT_RUN_TAGS = tuple(f"{{{HWPX_NS['hp']}}}{name}" for name in ("t", "secPr", "ctrl"))
# rhwp 쪽 배치 출력에서 문단의 줄을 가리키는 항목 종류. 그 밖의 종류(table, partialTable 등)는 개체가 놓인 자리
PAGE_ITEM_FULL_PARAGRAPH = "fullParagraph"
PAGE_ITEM_PARAGRAPH_KINDS = (PAGE_ITEM_FULL_PARAGRAPH, "partialParagraph")


class BodyParagraph(NamedTuple):
    """쪽 끝 제목 점검이 본문 문단에서 읽는 값"""
    keep_next: bool    # 다음 문단과 같은 쪽에 두는 설정
    forced_break: bool   # 원고가 정한 쪽 나눔이나 단 나눔
    own_text: str      # 문단 자신의 글자 (문단에 담긴 개체 안의 글자 제외)
    has_object: bool   # 표, 그림 등 개체를 담은 문단
    text: str          # 개체 안의 글자를 포함한 문구
    form: str          # 문단에 쓰인 글자 모양과 문단 모양의 내용, 개체와 셀의 크기를 요약한 값 (쪽 지문에 사용)


UNKNOWN_PARAGRAPH = BodyParagraph(False, False, "?", False, "", "")   # 문서 구조에서 찾지 못한 항목은 본문 서술로 취급
# 쪽 지문에 넣는 크기 요소: 개체 크기, 셀 크기, 셀 병합 범위
SIZE_TAGS = tuple(f"{{{HWPX_NS['hp']}}}{name}" for name in ("sz", "cellSz", "cellSpan"))


def run_text(para) -> str:
    """문단 자신의 run에 든 글자"""
    return "".join("".join(t.itertext()) for t in para.findall("hp:run/hp:t", HWPX_NS)).strip()


def shape_contents(header, tag: str) -> dict[str, str]:
    """글자 모양이나 문단 모양의 id → id를 뺀 정의 내용.
    Why 내용으로 대조: id는 조판마다 달라질 수 있고, 장평과 자간처럼 줄 수를 바꾸지 않는 조정은 모양의 내용에만 나타남"""
    contents = {}
    for shape in header.iter(f"{{{HWPX_NS['hh']}}}{tag}"):
        ident = shape.attrib.pop("id", None)
        contents[ident] = ET.tostring(shape, encoding="unicode")
    return contents


def paragraph_form(para, char_shapes: dict[str, str], para_shapes: dict[str, str]) -> str:
    """문단과 문단에 담긴 개체에 쓰인 글자 모양, 문단 모양, 크기 값을 문서 순서대로 요약한 해시"""
    used = []
    for el in para.iter():
        # 모양을 참조하는 요소만 반영. 책갈피처럼 모양과 무관한 요소의 유무는 지문을 바꾸지 않음
        if el.get("paraPrIDRef") is not None:
            used.append(para_shapes.get(el.get("paraPrIDRef"), ""))
        if el.get("charPrIDRef") is not None:
            used.append(char_shapes.get(el.get("charPrIDRef"), ""))
        if el.tag in SIZE_TAGS:
            used.append(repr(sorted(el.attrib.items())))
    return hashlib.sha256("\n".join(used).encode("utf-8")).hexdigest()[:C.PAGE_SIGNATURE_CHARS]


def body_paragraphs(path: str) -> dict[tuple[int, int], BodyParagraph]:
    """문서의 본문 문단마다 (구역 순번, 문단 순번) → BodyParagraph"""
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
                # 밴드처럼 표에 담긴 제목은 셀 문단의 글자를 빈칸으로 이어 붙여 알림 줄의 문구로 사용
                text = " ".join(part for part in (run_text(inner) for inner in para.iter(PARA_TAG)) if part)
                paras[(si, pi)] = BodyParagraph(para.get("paraPrIDRef") in keep, "1" in (para.get("pageBreak"), para.get("columnBreak")),
                                                run_text(para), has_object, text, paragraph_form(para, char_shapes, para_shapes))
    return paras


def drawn_here(item: dict, para: BodyParagraph) -> bool:
    """쪽 배치 항목이 그 쪽에 글자나 개체를 그리는지.
    빈 문단은 그리는 내용이 없음. 개체만 담은 문단의 나뉜 줄 항목은 개체가 다른 쪽에 놓인 문단의 자리 표시"""
    if item["kind"] not in PAGE_ITEM_PARAGRAPH_KINDS or para.own_text:
        return True
    return para.has_object and item["kind"] == PAGE_ITEM_FULL_PARAGRAPH


def page_end_title_warnings(path: str, layout: list[dict]) -> list[tuple[int | None, str]]:
    """다음 문단과 같은 쪽에 두는 설정을 가진 문단(제목, □, 요약 상자 제목)이 쪽 끝에 놓이고 아래 내용이 다음 쪽에서 시작하는 쪽을 알리는 (쪽번호, 줄).
    rhwp의 쪽 배치(layout) 기준.
    Why: 검수 렌더러가 이 설정을 쪽 배치에 반영하지 않을 수 있고, 설정이 없는 빈 문단이 제목과 개체 사이에 놓인 배치는 설정만으로 막을 수 없음"""
    paras = body_paragraphs(path)
    lines = []
    try:
        # 쪽의 단마다 놓인 항목 목록. 각주와 미주 항목은 본문 배치가 아니므로 제외
        frames = [(page, [item for item in column["items"] if not item.get("isEndnote")])
                  for page in layout for column in page["columns"]]
        last_frame = {(page["section"], item["paraIndex"]): fi for fi, (page, items) in enumerate(frames) for item in items}
        for fi, ((page, items), (next_page, next_items)) in enumerate(zip(frames, frames[1:])):
            if not next_items or next_page["section"] != page["section"]:
                continue   # 구역의 마지막 쪽은 아래 내용이 없으므로 제외
            section = page["section"]
            titles = []   # 쪽 끝에서 위로 이어지는 제목 항목 (아래쪽 제목부터)
            for item in reversed(items):
                para = paras.get((section, item["paraIndex"]), UNKNOWN_PARAGRAPH)
                if not drawn_here(item, para):
                    continue
                if not para.keep_next or last_frame[(section, item["paraIndex"])] != fi:
                    break   # 본문 서술이나 다음 쪽으로 이어지는 문단에서 멈춤
                titles.append(item)
            if not titles:
                continue
            after_titles = range(titles[0]["paraIndex"] + 1, next_items[0]["paraIndex"] + 1)
            if any(paras.get((section, pi), UNKNOWN_PARAGRAPH).forced_break for pi in after_titles):
                continue   # 원고가 정한 쪽 나눔에서 끝난 쪽은 제외
            shown = [(item.get("textPreview") or paras[(section, item["paraIndex"])].text).strip()[:C.PAGE_END_TITLE_CHARS]
                     for item in reversed(titles)]
            number = page["pageIndex"] + 1
            lines.append((number, msg("warn_page_end_title", page=number, titles=", ".join(f"'{title}'" for title in shown))))
    except (KeyError, TypeError):
        return [(None, msg("info_page_end_title_skipped", cmd=C.RHWP_PAGES_COMMAND))]
    return lines


def rhwp_verify(path: str, expect: str) -> bool | None:
    """기대 조건 대조. 통과 True, 불일치나 출력 해석 실패 False, 대조하지 않았으면 None"""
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


# ── 글꼴 ───────────────────────────────────────────────────────────────────
def installed_families() -> set[str] | None:
    if not shutil.which("fc-list"):
        return None
    out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
    return {f.strip() for line in out.splitlines() for f in line.split(",")}


def ksx1001_hanja() -> list[int]:
    """KS X 1001 한자 중 통합 한자 4,620자의 코드 포인트"""
    first, last = C.CJK_UNIFIED_RANGE
    code_points = set()
    for lead in C.KSX1001_HANJA_LEAD:
        for trail in C.KSX1001_HANJA_TRAIL:
            ch = bytes((lead, trail)).decode("euc_kr", errors="ignore")
            if ch and first <= ord(ch) <= last:
                code_points.add(ord(ch))
    return sorted(code_points)


class FontLookup(Enum):
    """설치 글꼴을 찾는 방법"""
    FONTCONFIG = "fontconfig"   # Linux 등 fontconfig가 있는 환경
    FOLDERS = "folders"         # fontconfig가 없는 Windows와 macOS: 운영체제 글꼴 폴더를 이름표로 탐색
    NONE = "none"               # 찾을 수 없음 (fontTools 없음 또는 폴더 정보가 없는 운영체제)


def font_lookup() -> FontLookup:
    if shutil.which("fc-match"):
        return FontLookup.FONTCONFIG
    if sys.platform in C.FONT_DIRS and importlib.util.find_spec("fontTools") is not None:
        return FontLookup.FOLDERS
    return FontLookup.NONE


def fontconfig_file(face: str) -> tuple[str, int] | None:
    """fontconfig가 face에 쓰는 파일과 글꼴 번호. fc-match는 없는 이름에도 대체 글꼴을 돌려주므로 가족 이름을 대조한다."""
    escaped = re.sub(r"([\\\-:,])", r"\\\1", face)   # fontconfig 패턴의 특수 문자
    out = subprocess.run(["fc-match", "-f", "%{family}\n%{file}\n%{index}", escaped],
                         capture_output=True, text=True).stdout.split("\n")
    if len(out) < 3 or face not in (name.strip() for name in out[0].split(",")):
        return None
    return out[1], int(out[2] or 0)


def folder_file(face: str, dirs: list[str]) -> tuple[str, int] | None:
    """글꼴 폴더에서 가족 이름이 face인 파일과 글꼴 번호. 보통 굵기 파일을 우선한다."""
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
            except (OSError, TTLibError, KeyError):   # 읽을 수 없거나 이름표가 없는 파일은 건너뜀
                continue
    return min(found)[1:] if found else None


def has_ksx1001_hanja(path: str, index: int) -> bool | None:
    """글꼴 파일이 KS X 1001 통합 한자의 글자 모양을 모두 담았는지. fontTools가 없으면 None.
    문자 코드 등록만 보면 부족하다. Google 배포 나눔고딕은 한자 코드가 없고, 나눔스퀘어는 코드만 있고 모양이 비어 있다."""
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
        if pen.bounds is None:   # 코드는 있으나 모양이 빈 글자
            return False
    return True


def fonts_report(faces: list[str]):
    """양식 글꼴마다 설치 여부, 한자 포함 여부, 렌더링 대체 글꼴, 확보 경로를 출력한다.
    이 명령을 실행한 컴퓨터의 상태이므로 문서를 여는 컴퓨터에서 실행해야 그 컴퓨터의 설치 상태가 된다."""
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
        sub = "-" if located else C.FONT_SUBSTITUTES.get(face, "-")   # fonts_setup과 같은 기준
        print(msg("fonts_row", face=face, installed=state, hanja=hanja, sub=sub,
                  source=msg(C.FONT_SOURCES[face]) if face in C.FONT_SOURCES else "-"))


def fonts_setup():
    """양식 글꼴(SIL OFL 1.1) 중 저장소에 있는 것을 내려받고, 설치되지 않은 글꼴만 대체 글꼴로 잇는 fontconfig 규칙을 기록한다."""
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
        if face in fams:   # 설치된 글꼴은 대체하지 않는다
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
