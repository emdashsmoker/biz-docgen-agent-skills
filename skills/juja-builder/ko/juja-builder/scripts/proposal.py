#!/usr/bin/env python3
"""juja-builder (scripts/proposal.py): 연구용역 제안서 작성 파이프라인의 단일 CLI.

명령
  rfp       RFP(hwpx|pdf|docx|md) → 01_RFP원문.md(변환 텍스트), 01_요구항목표.md와 01_배점표.md 빈 표 (모델이 원문을 읽고 채움)
  deck      제안 발표자료(pptx|pdf) → 발표자료/(기준본 PDF, 원문.md, 쪽 PNG, 축소판 모음, 내장 이미지)
  figure    발표자료의 쪽 전체 또는 일부를 삽입용 도식 PNG로 캡처 (--grid는 자르기 값을 읽는 눈금 PNG)
  init      작업폴더 생성 (--kind proposal|report|plan|rnd. state.json, _양식/proposal.hwpx 기본 스켈레톤. 제안서는 00_제안전략서.md, 회사자료.md, 원고/41 61 62 공통 파트 템플릿 추가. 사전진단보고서는 00_진단서.md, 기획보고서는 00_기획설계.md, 연구개발계획서는 00_과제설계.md 추가)
  ledger    01_배점표.md의 결정 섹션을 집계하여 02_섹션대장.md의 통제배점과 상태 갱신
  check     rfp | density | wording | tone | numbers | fill | volume | all (all은 산출 유형별 점검 목록. --skip은 지정 점검 생략)
  build     원고/*.md 합본 → 납품/{제안서|사전진단보고서|기획보고서|연구개발계획서}.hwpx, .docx (--format hwpx|docx|both. 스켈레톤은 실행마다 재생성.
            --labels는 문서 라벨 파일. 기본 라벨은 한국어)
  render    hwpx 또는 docx → PDF + 페이지 PNG (hwpx는 rhwp 우선, 부재 시 LibreOffice와 H2Orestart. docx는 LibreOffice)
  selftest  표본 원고 조판과 렌더링으로 렌더 경로 점검 (착수 관문. 결과는 state.json checks.render)
  skeleton  발주처 양식.hwpx → 스켈레톤.hwpx + 프로파일 초안

구성: hwpx_report.py는 형식 무관 조판 계층(원고 파서, 인라인 표기, 표 배치 산정, 그림 크기, 목차 순서)과 hwpx 작성기,
docx_report.py는 docx 작성기. 이 파일은 산출 유형별 판단(제목 번호, 밴드, 캡션 번호, 표 폭 지시)과 점검 규칙을 담당한다.
Why 분리: 내용 원천(MD 원고)과 양식 원천(설정부)을 하나로 두고 판단은 1회만 계산하여 hwpx와 docx가 같은 결과를 기록하게 한다.
동작 확인 환경: Python 3.13.18, python-hwpx 7.3.1, python-hwpx-automation 8.3.1, python-docx 1.2.0, lxml 6.2.1, pillow 13.0.0, poppler 24.02, LibreOffice 24.2(docx 렌더)

형식 고지: 본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.
상표 고지: 한/글, 한컴오피스, HWPX는 한글과컴퓨터의 상표
비제휴 고지: 이 도구는 한글과컴퓨터와 제휴 관계가 없는 독립 도구
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import copy
import zipfile
from dataclasses import dataclass
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "assets")
sys.path.insert(0, SCRIPT_DIR)
import hwpx_report as lib  # noqa: E402  파서, 표 배치 산정 같은 형식 무관 계층과 hwpx 작성기. 폐기 예고 경고의 표시 필터도 이 모듈이 설정
import docx_report as docx_lib  # noqa: E402  docx 작성기
import toc_refs  # noqa: E402  목차 책갈피와 쪽 참조의 조회와 정적화
import hwpx_memo  # noqa: E402  메모 삽입과 메모 읽기
from lxml import etree  # noqa: E402  python-hwpx 의존성으로 함께 설치됨

HP = lib.HP
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
ROMAN = ["Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ", "Ⅴ", "Ⅵ", "Ⅶ", "Ⅷ", "Ⅸ", "Ⅹ", "Ⅺ", "Ⅻ"]

# ═══════════════════════════════════════════════════════════════════════
# 설정부 1: 기본 스켈레톤과 제안서 프로파일
# ═══════════════════════════════════════════════════════════════════════
# 기본 스켈레톤은 init과 build가 python-hwpx의 빈 새 문서 위에 아래 정의를 얹어 작업폴더/_양식/에 생성한다.
# Why 코드 생성: 양식 파일을 스킬에 동봉하지 않고 모든 스타일 값을 이 설정부에서 재현 가능하게 둔다
SKELETON_FONT_BODY = "나눔바른고딕"   # fontface id 0: 본문, 표, 주석
# fontface id 1: 제목 계열. 굵은 글꼴이 같은 이름으로 묶인 글꼴을 써야 한/글과 근사 렌더러 모두에서 굵게가 표시됨
# (나눔스퀘어는 굵기별로 이름이 갈려 굵게 지정이 렌더러마다 다르게 표시됨)
SKELETON_FONT_HEAD = "나눔바른고딕"
SKELETON_TEXT_COLOR = "#000000"
SKELETON_BULLET_OFFSET_TYPE = "HWPUNIT"  # 기호와 본문 사이 간격 단위. PERCENT는 기호 폭 비례라 좁은 기호에서 간격이 사라짐
SKELETON_BULLET_OFFSET = "600"           # 기호와 본문 사이 간격 (6pt)
SKELETON_TOC_TAB_POS = 48100             # 목차 쪽번호 오른쪽 탭 위치 (본문 폭 48190에서 여유 90)
# 쪽 설정 (HWPUNIT, 1mm = 283.46)
SKELETON_PAGE_MARGIN = {"left": 5669, "right": 5669, "top": 4252, "bottom": 4252, "header": 2835, "footer": 2835}
# 계위 기호 (한/글 글머리 기능). 「행정업무의 운영 및 혁신에 관한 규정 시행규칙」 제2조의 특수기호 □, ○, -, · 체계
# 4계위(·)와 주석(※)도 글머리 기능으로 표시. 기호 뒤 간격(HWPUNIT 고정값)이 좁은 기호에도 같게 적용되고 둘째 줄이 첫 줄 본문 시작선에 맞춰짐
# (기호를 본문 글자로 넣던 방식은 rhwp 렌더링에서 ※ 뒤 빈칸 소실과 둘째 줄 시작선 어긋남을 보임)
SKELETON_GLYPHS = {"square": "□", "circle": "○", "dash": "-", "dot": "·", "note": "※", "cell_bullet": "·", "cell_dash": "-",
                   "summary": "◇"}
# 스타일 정의. 이 표가 스켈레톤 스타일과 PROFILES의 역할 → 스타일명 대응의 단일 원천
# font: body|head, pt: 글자 크기, align, left/indent/prev/next: HWPUNIT, ls: 줄 간격 %,
# bullet: 글머리 키(SKELETON_GLYPHS), keep: 다음 문단과 함께, widow: 외톨이줄 보호
# Why widow 0: 외톨이줄 보호는 쪽 경계의 문단 줄을 다음 쪽으로 밀어 쪽 아래에 빈 줄을 만들고 근사 렌더러와 한/글의 쪽 배치를 어긋나게 함.
# 다음 쪽으로 넘어간 한두 줄은 쪽 채움 기준(SKILL.md 조판 절)으로 앞 쪽에 배치
SKELETON_STYLES = [
    # 이름           역할 키          font    pt    bold   align      left  indent prev  next  ls   bullet         keep widow
    ("장 제목",      "chapter",       "head", 20.0, True,  "LEFT",    0,    0,     0,    0,    140, None,          1, 0),
    ("절",         "section",       "head", 15.0, True,  "LEFT",    0,    0,     2500, 300,  140, None,          1, 0),
    ("항",         "subsection",    "head", 14.0, True,  "LEFT",    0,    0,     2000, 200,  140, None,          1, 0),
    ("목",         "ganada",        "head", 13.0, True,  "LEFT",    300,  0,     1500, 100,  140, None,          1, 0),
    ("□ 논점",       "square",        "head", 13.0, True,  "JUSTIFY", 500,  0,     1500, 0,    140, "square",      1, 0),
    ("○ 주장",       "circle",        "body", 12.0, False, "JUSTIFY", 1000, 0,     1000, 0,    140, "circle",      0, 0),
    ("- 근거",       "dash",          "body", 12.0, False, "JUSTIFY", 2410, 0,     700,  0,    140, "dash",        0, 0),
    ("· 상세",       "dot",           "body", 12.0, False, "JUSTIFY", 3410, 0,     700,  0,    140, "dot",         0, 0),
    ("※ 주석",       "note",          "body", 10.0, False, "JUSTIFY", 3000, 0,     400,  0,    140, "note",        0, 0),
    ("표 위치",      "table_pos",     "body", 10.0, False, "CENTER",  0,    0,     800,  1000, 160, None,          0, 0),
    ("표 본문",      "table_cell",    "body", 10.0, False, "CENTER",  0,    0,     0,    0,    130, None,          0, 0),
    ("표 본문 왼쪽", "table_cell_left", "body", 10.0, False, "LEFT",  0,    0,     0,    0,    130, None,          0, 0),
    ("표 글머리",    "table_cell_bullet", "body", 10.0, False, "LEFT", 0,   0,     0,    150,  130, "cell_bullet", 0, 0),
    ("표 하이픈",    "table_cell_dash", "body", 10.0, False, "LEFT",  1000, 0,     0,    150,  130, "cell_dash",   0, 0),
    ("표 캡션",      "table_title",   "head", 10.5, True,  "CENTER",  0,    0,     0,    0,    150, None,          1, 0),
    ("그림 캡션",    "fig_title",     "head", 10.5, True,  "CENTER",  0,    0,     0,    0,    150, None,          1, 0),
    ("그림 위치",    "fig_pos",       "body", 10.0, False, "CENTER",  0,    0,     1000, 1000, 160, None,          0, 0),
    ("단위",         "unit",          "body", 9.0,  False, "RIGHT",   0,    0,     300,  0,    150, None,          0, 0),
    ("출처",         "source",        "body", 9.0,  False, "LEFT",    0,    0,     300,  0,    140, None,          0, 0),
    ("밴드 위치",    "band_pos",      "body", 10.0, False, "CENTER",  0,    0,     1200, 600,  160, None,          1, 0),   # 밴드를 담는 문단 (앞뒤 여백, 다음 문단과 함께)
    ("밴드 제목",     "band_cell",     "head", 12.0, True,  "LEFT",    0,    0,     0,    0,    130, None,          0, 0),   # 밴드 번호 칸과 제목 칸의 글자 스타일
    ("목차 장",      "toc_chapter",   "head", 14.0, True,  "LEFT",    0,    0,     1000, 0,    155, None,          0, 0),
    ("목차 절",      "toc_section",   "body", 12.0, False, "LEFT",    1500, 0,     500,  0,    155, None,          0, 0),
    ("문서 제목",    "doc_title",     "head", 20.0, True,  "CENTER",  0,    0,     0,    1500, 140, None,          1, 0),   # 기획보고서 첫 줄 (build --title)
    ("요약",         "summary",       "body", 12.0, True,  "JUSTIFY", 0,    0,     250,  250,  150, "summary",     0, 0),   # 요약 상자 안의 요약 줄 (◇ 글머리, 굵게). 표의 끝에 두어 기존 스타일의 번호를 유지
]
# 기본 스타일: python-hwpx 빈 새 문서에 이미 있는 스타일. 스켈레톤 생성 시 이 값으로 덮어써서 hwpx와 docx가 같은 값을 읽음
SKELETON_BASE_STYLES = [
    ("바탕글",       "body",          "body", 10.0, False, "JUSTIFY", 0,    0,     0,    0,    160, None,          0, 0),
    ("쪽 번호",      "page_number",   "body", 10.0, False, "JUSTIFY", 0,    0,     0,    0,    160, None,          0, 0),
    ("머리말",       "header_text",   "body", 9.0,  False, "JUSTIFY", 0,    0,     0,    0,    150, None,          0, 0),
    ("각주",         "footnote",      "body", 9.0,  False, "LEFT",    0,    -1310, 0,    0,    130, None,          0, 0),   # 출처 URL과 서지 표기의 자간 벌어짐 방지
]
# 스타일 목록의 앞자리 배치. 한/글은 스타일 목록의 1-10번째 스타일에 Ctrl+1부터 Ctrl+0까지의 단축키를 차례로 배정
# Why 이 순서: 한/글 기본 배치의 첫 자리(바탕글)를 유지. 장 제목을 담는 밴드 제목을 Ctrl+2에, 편집 중 적용 빈도가 높은 본문 계위를 Ctrl+3부터, 절 이하 제목을 그 뒤에 배치
SKELETON_SHORTCUT_KEEP = 1   # 자리를 유지하는 빈 새 문서의 앞쪽 기본 스타일 수 (바탕글)
SKELETON_SHORTCUT_ROLES = ("band_cell", "square", "circle", "dash", "dot", "note", "section", "subsection", "ganada")   # 그 뒤에 놓는 역할 순서
SKELETON_PAGE_SIZE = (59528, 84186)   # A4 폭, 높이 (HWPUNIT)
# 나눔바른고딕 글리프 폭(em). docx 글머리의 기호 폭 산정용. 한/글은 글꼴에서 직접 측정하므로 hwpx에는 쓰지 않음
SKELETON_GLYPH_EM = {"□": 0.892, "○": 0.892, "-": 0.583, "·": 0.446, "※": 0.892, "◇": 0.892, " ": 0.224}
# 빈칸 폭(em). 스켈레톤 글자 모양은 '글꼴에 어울리는 빈칸'을 끈 상태(useFontSpace=0)라 한/글이 빈칸을 글자 크기의 절반으로 고정
# docx는 빈칸에 자간을 더해 같은 폭을 맞춤
SKELETON_SPACE_EM = 0.5
# 강조 문장: ❍ 주장 하나를 회색 상자에 담는 전용 스타일. 기호는 기존 계위(□, ○, -, ·, ※)와 요약 줄(◇)의 기호와 겹치지 않는 ▷ 3개
# Why 본문 글자와 탭: 한/글 글머리 기능은 문자 1개만 받으므로 기호를 문장 첫머리의 본문 글자로 기입. 기호 뒤의 탭과 내어쓰기로 첫 줄의 문장과 둘째 줄을 같은 위치에서 시작
# (출처 행과 같은 방식. 글꼴과 렌더러마다 글자 폭이 달라도 두 줄의 시작 위치가 같음)
EMPHASIS_MARK = "▷▷▷"            # 강조 문장 첫머리에 기입하는 기호. 뒤에 탭을 붙임
EMPHASIS_ROLE = "emphasis"       # 강조 문장의 스타일 역할. 프로파일에 이 역할이 없는 발주처 양식은 SUMMARY_FALLBACK_ROLE 스타일에 기호를 기입
EMPHASIS_PT = 12.0               # 강조 문장의 글자 크기 (요약 줄과 같은 값)
EMPHASIS_GLYPH_EM = 1.0          # 기호 1개 폭의 상한 (전각, 글자 크기 배수). 렌더러마다 기호 폭이 달라도 기호가 탭 위치를 넘지 않게 상한으로 산정
EMPHASIS_GAP_EM = 0.4            # 기호와 문장 사이의 간격 (글자 크기 배수)
EMPHASIS_HANG = round((len(EMPHASIS_MARK) * EMPHASIS_GLYPH_EM + EMPHASIS_GAP_EM) * EMPHASIS_PT * 100)   # 내어쓰기 폭 (HWPUNIT). 기호 폭의 상한에 간격을 더한 값
SKELETON_STYLES.append(("강조", EMPHASIS_ROLE, "body", EMPHASIS_PT, True, "LEFT", 0, 0, 250, 250, 150, None, 0, 0))
# lib.Builder는 프로파일 값 전부를 스타일명으로 검증하므로 스타일명이 아닌 키는 조판기에 넘길 때 뺌 (_pt로 끝나는 키 포함)
PROFILE_EXTRA_KEYS = ("item_format", "chapter_label", "chapter_band")


# 제목 스타일 이름 앞에 붙이는 번호 표기의 기준. 프로파일의 번호 형식에 아래 예시 번호를 대입한 표기를 이름 앞에 둠 (1. 절, 1.1 절)
# Why 프로파일별 이름: 산출 유형마다 번호 형식이 다르므로 한/글 스타일 목록의 이름에서 그 계위의 번호 표기를 확인할 수 있게 함
HEADING_FORMAT_KEYS = {"section": "section_format", "subsection": "subsection_format", "ganada": "item_format"}
HEADING_SAMPLE_NUMBERS = {"n": 1, "r": ROMAN[0], "c": 1, "s": 1, "ss": 1, "i": 1}


def with_heading_names(profile: dict) -> dict:
    """제목 역할의 스타일 이름 앞에 번호 표기를 붙인 프로파일 사본을 반환"""
    named = dict(profile)
    for role, key in HEADING_FORMAT_KEYS.items():
        notation = profile[key].format(**HEADING_SAMPLE_NUMBERS, g=lib.letter_label(1), t="").strip()
        named[role] = f"{notation} {profile[role]}" if notation else profile[role]
    return named


def profile_styles(profile: dict) -> list:
    """SKELETON_STYLES의 스타일 이름을 프로파일의 역할별 이름으로 바꾼 표. hwpx 스켈레톤과 docx가 같은 이름을 사용"""
    return [(profile.get(role, name), role, *rest) for name, role, *rest in SKELETON_STYLES]


# 문단 나눔 설정 (build --keep-next, --widow-orphan). 기본값은 스타일 표의 keep과 widow 값
KEEP_NEXT_CHOICES = ("on", "off")
DEFAULT_KEEP_NEXT = "on"
# 다음 문단과 함께 설정을 끄는 역할 (--keep-next off). 쪽 끝 고립을 막는 제목 계위: 장, 절, 항, 목 제목과 □, 밴드, 문서 제목
# 표 캡션과 그림 캡션은 표와 그림에 묶는 설정이므로 유지
KEEP_NEXT_OFF_ROLES = ("chapter", "section", "subsection", "ganada", "square", "band_pos", "doc_title")
# 외톨이줄 보호를 켜는 역할 (--widow-orphan). 쪽 경계에서 줄 단위로 나뉘는 제목과 본문 계위
WIDOW_ROLES = ("chapter", "section", "subsection", "ganada", "square", "circle", "dash", "dot", "note", "doc_title")


def with_break_options(styles: list, keep_next: bool = True, widow: bool = False) -> list:
    """문단 나눔 설정을 바꾼 스타일 표. hwpx 스켈레톤과 docx 스타일이 같은 표에서 만들어지므로 두 형식의 설정이 같음.
    keep_next가 False이면 KEEP_NEXT_OFF_ROLES 스타일의 다음 문단과 함께 설정을 해제.
    Why: 근사 렌더러가 이 설정을 쪽 배치에 반영하지 않으므로 설정을 해제한 문서는 렌더러와 한/글의 쪽 배치가 같음.
    widow가 True이면 WIDOW_ROLES 스타일의 외톨이줄 보호를 켬"""
    out = []
    for *head, keep, widow_on in styles:
        role = head[1]
        out.append((*head, 0 if not keep_next and role in KEEP_NEXT_OFF_ROLES else keep, 1 if widow and role in WIDOW_ROLES else widow_on))
    return out


PROFILES = {
    "proposal": {
        **lib.PROFILES["chapter"],
        # 역할 → 스타일명은 SKELETON_STYLES에서 가져옴. 계위 기호, 글꼴, 문단 여백은 스켈레톤의 스타일이 정함
        **{role: name for name, role, *_ in SKELETON_STYLES},
        "body": "바탕글",                    # python-hwpx 빈 새 문서의 기본 스타일
        "chapter_format": "{r}. {t}",       # Ⅰ. 제안 개요
        "chapter_label": "{r}",             # 장 밴드 번호 칸
        "section_format": "{s}. {t}",       # 1. 제안 배경 및 필요성
        "subsection_format": "{g} {t}",     # 가. 항 ({g}는 letters 라벨의 글자 표기 "가.")
        "item_format": "{i}) {t}",          # 1) 목
        "caption_prefix": None,             # None=무번호 캡션 <제목> (제안서 관행). "{c}-"를 주면 <표 1-1> 자동번호
        "chapter_pt": 2000, "section_pt": 1600, "subsection_pt": 1400,  # 위계 확보용 크기. None이면 스켈레톤 크기
    },
}
# 기획보고서: 제안서와 같은 계위(Ⅰ., 1., 가., 1))와 무번호 캡션. 문서 제목은 build --title
PROFILES["plan"] = dict(PROFILES["proposal"])
# 사전진단보고서: 최종보고서 관행(제1장, 1.1, 1.1.1, 가.)과 장별 캡션 번호(<표 1-1>). 번호 캡션은 표 목차와 그림 목차의 수록 대상
PROFILES["report"] = {
    **PROFILES["proposal"],
    "chapter_format": "제{n}장 {t}", "chapter_label": "제{n}장",
    "section_format": "{c}.{s} {t}", "subsection_format": "{c}.{s}.{ss} {t}", "item_format": "{g} {t}",
    "caption_prefix": "{c}-",
    "chapter_band": {"label_w": 7600, "label_pt": 1800},   # "제10장"까지 한 줄. 폭은 Module 밴드와 같아 제목 시작선이 맞음
}
# 연구개발계획서: 연구개발계획서 서식의 본문 번호 관행(1., 1), (1), 가.)과 무번호 캡션. 지정 서식의 번호 체계가 다르면 라벨 파일의 formats로 지정
PROFILES["rnd"] = {
    **PROFILES["proposal"],
    "chapter_format": "{n}. {t}", "chapter_label": "{n}",
    "section_format": "{s}) {t}", "subsection_format": "({ss}) {t}", "item_format": "{g} {t}",
    # Why 작은 장 밴드: 서식의 대항목 제목이 길어 제안서의 장 제목 크기에서는 두 줄로 넘어감. 쪽 수 제한이 있는 문서이므로 밴드 높이도 함께 줄임
    # 밴드 글자 크기는 절과 항의 제목 크기(section_pt, subsection_pt)와 다른 값으로 둠. 같은 값이면 절 제목이 번호 칸의 흰 글자 모양을 함께 사용하게 됨
    "chapter_band": {"label_pt": 1700, "title_pt": 1700, "rows": 1.9},
}
# 기본 프로파일의 제목 스타일 이름에 번호 표기를 붙임. 번호 형식을 모두 정한 뒤에 적용
PROFILES = {key: with_heading_names(profile) for key, profile in PROFILES.items()}
# 다음 문단과 함께 설정을 끈 문서(build --keep-next off)에서 render가 쪽 끝 제목을 찾는 스타일 이름. 프로파일마다 제목 스타일 이름이 다르므로 모든 기본 프로파일의 이름을 모음
lib.KEEP_NEXT_STYLE_NAMES = frozenset(profile[role] for profile in PROFILES.values() for role in KEEP_NEXT_OFF_ROLES if profile.get(role))
# 산출 유형: init --kind로 state.json에 기록. build의 기본 프로파일을 정함. 납품 파일명은 라벨 output.<유형> (hwpx_report.py LABEL_DEFAULTS)
KINDS = {"proposal": {"profile": "proposal"},
         "report": {"profile": "report"},
         "plan": {"profile": "plan"},
         "rnd": {"profile": "rnd"}}
# 색 테마: 밴드와 요약 상자에만 적용. build --theme으로 선택. base는 장 번호 칸 채움, tint는 Module 라벨 칸 채움,
# dark는 라벨 글자, Task 라벨 테두리, 요약 상자의 위아래 선. pale은 요약 상자 채움
THEMES = {
    "navy": {"base": "#6B8EC2", "tint": "#E3E9F3", "dark": "#35578F", "pale": "#EDF1F8"},
    "mono": {"base": "#262626", "tint": "#D9D9D9", "dark": "#1A1A1A", "pale": "#EFEFEF"},
}
DEFAULT_THEME = "navy"
# 표 서식은 테마와 무관하게 조판기 기본값(검정 0.15mm 괘선, 회색 #D9D9D9 머리글)을 유지. Why: 편집자가 한/글에서 표를 고칠 때 관행 서식과 같아야 함
lib.CELL_MARGIN = (510, 510, 280, 280)   # 셀 위아래 여백 1mm. 글머리 셀 첫 줄이 괘선에 붙지 않게 함
lib.FIG_CAPTION_SIDE = "BOTTOM"          # 표 캡션은 위, 그림 캡션은 아래 (관행). 캡션은 투명 표에 붙으므로 출처 행 다음에 옴
lib.TOC_UNIT_W = (630, 540)              # 나눔바른고딕 14pt, 12pt의 반각 1자 폭 근사값
# 밴드: 번호 칸, 빈 칸, 제목 칸의 1행 구성. 무게는 채움(장), 옅은 채움(Module), 테두리(Task) 순으로 낮춤
# 색 값은 테마 키(base, tint, dark) 또는 "white". label_w: 번호 칸 폭(HWPUNIT). Module과 Task는 같은 폭이어서 제목 시작선이 맞음
# rows: 1줄 행 높이의 배수
BAND_STYLE = {
    "chapter": {"label_w": 4200, "fill": "base", "border": None, "label_color": "white", "label_pt": 2000,
                "title_pt": 2000, "rows": 2.2},
    "module":  {"label_w": 7600, "fill": "tint", "border": None, "label_color": "dark", "label_pt": 1150,
                "title_pt": 1350, "rows": 1.5},
    "task":    {"label_w": 7600, "fill": None, "border": "dark", "label_color": "dark", "label_pt": 1100,
                "title_pt": 1200, "rows": 1.3},
    # 간지: 장 밴드와 같은 구성을 키워 쪽 가운데 부근에 배치. "제10장"까지 한 줄
    "divider": {"label_w": 11000, "fill": "base", "border": None, "label_color": "white", "label_pt": 2600,
                "title_pt": 2600, "rows": 3.5},
}
DIVIDER_TOP_LINES = 18   # 간지 밴드 위 빈 바탕글 줄 수 (본문 높이 약 700pt 중 288pt). 밴드가 쪽 가운데보다 약간 위에 옴
BAND_GAP_W = 1000        # 번호 칸과 제목 칸 사이의 빈 칸 폭 (약 3.5mm). 셀 여백 대신 빈 칸을 두어 렌더러마다 간격이 같게 보임
BAND_BORDER_W_MM = 0.12
# 행 높이 추정의 1줄 추가분. 표 글자 10pt × 줄 간격 130% = 1300에 셀 글머리 문단 뒤 여백 150을 더한 값
lib.ROW_LINE_H = 1450
BAND_POS_ROLE = "band_pos"
# 요약 상자: 장이나 절의 요약 줄을 담는 1행 1칸 표. 채움은 옅은 테마 색, 선은 위아래에만 둠 (references/extras.md 요약 상자 절)
# Why 표: 밴드와 같이 표 셀 채움이 문단 음영보다 렌더러 간 표시가 일관되고 한/글에서 상자를 한 개체로 옮길 수 있음
# 원고 표기는 지시 줄 `(요약 상자: 문장)`. 이어진 지시 줄은 상자 하나에 담김
# Why 지시 줄: ◇ 등의 기호는 RFP 원문과 유저가 준 글의 항목 기호와 겹쳐 그 줄이 요약 상자로 조판됨. 괄호 지시 줄은 폭, 장표, 쪽 경계, 조판 조정 줄과 같은 형식
SUMMARY_LINE_RE = lib.SUMMARY_LINE_RE   # 정규식은 조판기에 둠. 출처 줄의 이어 읽기 판별(lib._is_source_tail)이 같은 정규식으로 지시 줄을 제외
SUMMARY_MARK = "◇"               # 요약 스타일이 없는 발주처 양식에서 요약 줄 첫머리에 본문 글자로 기입하는 기호. 기본 양식은 요약 스타일의 글머리로 표시
SUMMARY_ROLE = "summary"         # 요약 줄의 스타일 역할. 프로파일에 이 역할이 없는 발주처 양식은 SUMMARY_FALLBACK_ROLE 스타일에 기호를 본문 글자로 기입
SUMMARY_FALLBACK_ROLE = "circle"
SUMMARY_STYLE = {"fill": "pale", "border": "dark", "sides": ("top", "bottom")}   # 색 값은 테마 키
SUMMARY_CELL_MARGIN = (850, 850, 425, 425)   # 상자 안쪽 여백 좌, 우, 위, 아래 (HWPUNIT. 좌우 3mm, 위아래 1.5mm)
SUMMARY_LINES_DEFAULT = 3        # 요약 상자 하나의 기본 줄 수. 초과는 check volume 경고
# 표와 그림 아래 투명 행 부기의 ※는 본문 글자로 입력. 한/글에서 기호를 일반 글자처럼 삭제하거나 수정할 수 있어 부기 편집이 편리함
NOTE_PREFIX = "※ "       # 표와 그림 아래 부기 중 출처 줄이 아닌 줄의 표지
# 발주처 스켈레톤의 상세와 주석 스타일에 글머리 정의가 없을 때 조판기가 본문 글자로 넣는 기호. 기본 스켈레톤은 글머리 기능으로 표시
lib.MANUAL_SYMBOLS = {**lib.MANUAL_SYMBOLS, "dot": "· ", "note": "※ "}
TASK_BAND_RE = re.compile(r"^(Module|Task|Step)\s*([\d\-.]+)[.\s]+(.*)$", re.I)
LONG_SPEC_RE = re.compile(r"^\(\s*장표\s*[:：]\s*(engine|split)(?:\s+(\d+))?\s*\)$")   # 장표 지시 줄: (장표: engine) 글자취급 해제와 엔진 분할, (장표: split 10) 10행 단위 물리 분할
PAGE_SPLIT_SPEC_RE = re.compile(r"^\(\s*쪽\s*경계\s*[:：]\s*(.+?)\s*\)$")   # 쪽 경계 지시 줄: (쪽 경계: 셀 단위 나눔), (쪽 경계: 나눔), (쪽 경계: 나누지 않음)
EMPHASIS_LINE_RE = re.compile(r"^\(\s*강조\s*[:：]\s*(.+?)\s*\)$")   # 강조 지시 줄: (강조: 열 3) 본문 열 하나, (강조: 행 2) 본문 행 하나. 히어로 요소로 지정한 도식형 표에만 기입
EMPHASIS_SENTENCE_RE = lib.EMPHASIS_SENTENCE_RE
EMPHASIS_SENTENCE_NOTICE = 3        # 강조 문장 개수를 알리는 기준. 히어로 요소의 수가 30-50쪽 분량 기준 1-3개 등이기 때문
TABLE_PAGE_LINES = 30            # 표 추정 줄 수(단위 행, 출처 행, ※ 주석 행 포함)가 이 값 이상이면 한 쪽을 넘을 가능성으로 [장표 HITL] 경고 (본문 폭 표 기준의 근사값)
TABLE_LINE_UNITS = 80            # 표 한 줄의 가중 글자 폭 (한글 40자 근사). 열 폭 배분의 기준
HEADLESS_SPEC_RE = re.compile(r"^\(\s*머리글\s*[:：]\s*없음\s*\)$")   # 머리글 없는 표 지시 줄: (머리글: 없음). 첫 행도 본문 칸으로 조판하고 `# `로 시작하는 칸만 머리글 모양
UNCOUNTED_SPEC_RE = re.compile(r"^\(\s*표\s*번호\s*[:：]\s*제외\s*\)$")   # 번호 제외 표 지시 줄: (표 번호: 제외). 캡션은 번호 없이 유지하고 표 번호 집계와 표 목차에서 뺌 (표지, 요약문 같은 서식 표)
DIAGRAM_SPEC_RE = re.compile(r"^\(\s*도식\s*[:：]\s*상자\s*\)$")   # 상자 도식 지시 줄: (도식: 상자). 상자 제목 칸은 `# 제목`, 진행 기호 칸과 빈 칸은 테두리 없이 조판
WIDTH_SPEC_RE = re.compile(r"^\(\s*(?:폭|열폭)\s*[:：]\s*(.+?)\s*\)$")   # 표 폭 지시 줄: (폭: 실적) 그룹명 또는 (폭: 15, 20, 25) 열 폭 값
WIDTH_VALUE_SEP_RE = re.compile(r"[,，\s]+")      # 열 폭 값의 구분 (쉼표나 빈칸)
WIDTH_VALUE_RE = re.compile(r"\d+(?:\.\d+)?%?")   # 열 폭 값 하나. 끝에 %를 붙인 값은 이전 비율 표기의 표 폭이며 WARN 대상
WIDTH_PCT_MAX = 100              # 열 폭 값의 기준 (표 폭 상한 = 100). 합계가 이 값을 넘으면 표가 표 폭 상한 밖으로 나감
WIDTH_PCT_TOL = 0.01             # 열 폭 합계의 부동소수 오차 허용 (33.34 + 33.33 + 33.33 등)
WIDTH_PCT_DIGITS = 2             # build INFO 줄의 열 폭 % 소수 자릿수. 출력값을 지시 줄에 그대로 옮겨 쓰는 정밀도
WIDTH_ONE_CHAR_W = lib.CELL_MARGIN[0] + lib.CELL_MARGIN[1] + 2 * lib.CELL_UNIT_W   # 한글 1자가 담기는 열 폭. 이보다 좁은 값은 비율로 쓴 값으로 보고 WARN

# ═══════════════════════════════════════════════════════════════════════
# 설정부 2: 작업폴더 파일명과 점검 기준
# ═══════════════════════════════════════════════════════════════════════
F_STATE = "state.json"
F_STRATEGY = "00_제안전략서.md"
F_DIAGNOSIS = "00_진단서.md"   # 사전진단보고서의 설계 문서 (제안전략서에 대응)
F_PLAN_DESIGN = "00_기획설계.md"   # 기획보고서의 설계 문서
F_RND_DESIGN = "00_과제설계.md"    # 연구개발계획서의 설계 문서 (과제설계서)
# 산출 유형별 설계 문서 양식: 유형 → (assets 양식, 작업폴더 파일명). 제안서는 cmd_init의 전용 분기
DESIGN_TEMPLATES = {"report": ("diagnosis.md", F_DIAGNOSIS), "plan": ("plan-design.md", F_PLAN_DESIGN),
                    "rnd": ("rnd-design.md", F_RND_DESIGN)}
# 유형별 안내 참조 파일 (init 완료 안내). 제안서의 절차 원천은 SKILL.md
KIND_GUIDES = {"report": "references/report.md", "plan": "references/planning.md", "rnd": "references/rnd-plan.md"}
F_COMPANY = "회사자료.md"
F_RFP_TEXT = "01_RFP원문.md"
F_REQ = "01_요구항목표.md"
F_SCORE = "01_배점표.md"
F_LEDGER = "02_섹션대장.md"
F_STORYLINE = "02_스토리라인.md"
F_REPORT = "05_점검기록.md"
D_DECK = "발표자료"
D_MANUSCRIPT = "원고"
D_DELIVER = "납품"
D_SELFTEST = "_렌더시험"   # selftest 산출 폴더 (표본 원고, 표본 hwpx, PDF, PNG)
D_PART = "_구간조판"       # build --part의 기본 산출 폴더 (검수용 구간 문서). 납품 폴더와 분리
F_PART = "구간{spec}"      # 구간 문서의 기본 파일명. spec은 --part 값
PART_LIST = "list"         # build --part의 구간 목록 출력 값
PART_TITLE_CHARS = 40      # 구간 목록에 보일 구간 첫 요소 문구의 글자 수 상한
BODY_KINDS = ("square", "circle", "dash", "dot", "note")   # 조판기가 각주 인용을 처리하는 본문 문단
D_TEMPLATE = "_양식"       # 기본 스켈레톤 폴더. init과 build가 생성
F_SKELETON = "proposal.hwpx"
SELFTEST_MIN_PAGES = 1     # 렌더 시험 PASS 조건: PNG 1쪽 이상
# Why 표본에 장, 절, 밴드, □, ❍, 근거, 표를 모두 둠: 렌더러가 제안서 고유 요소를 그리지 못하는 결함을 착수 시점에 드러내기 위함
SELFTEST_SAMPLE = """# 렌더 시험

## 표본 절

Module 1. 표본 모듈

Task 1-1. 표본 과업

□ 표본 논점

- (표본) 계위와 글머리 표시 확인
    + 근거 줄 표시 확인
        + 상세 줄 표시 확인

<표> 표본 표

| 항목 | 내용 |
|---|---|
| 셀 | 한글 표시 확인 |
"""
COMMON_TEMPLATES = {"41_제안사일반현황.md": "overview.md", "61_수행조직.md": "organization.md", "62_관리부문.md": "management.md"}
PREFIX_DENSITY = "5"          # check density 대상 (수행부문)
PREFIX_FILL = ("4", "6")      # check fill 대상 (공통 파트)
PREFIX_VOLUME = ("3", "4", "5", "6")    # check volume 대상. □ 단독 점검은 전 원고, 구성 단위 하한은 오리지널 파트(3, 5)
PREFIX_ORIGINAL = ("3", "5")
# 순번 접두(선택). RFP 지정 목차의 장 순서가 기본 순서와 다를 때 `10-51_추진체계.md`처럼 붙인다.
# Why: 파일명 첫 숫자가 합본 순서와 점검 유형을 겸하면 지정 목차의 장 순서를 따를 수 없다. 순서는 순번 접두가, 유형은 그 뒤 첫 숫자가 맡는다
ORDER_PREFIX_RE = re.compile(r"^\d+-")

CONCRETE_MARK_RE = re.compile(r"\([^)]{0,6}(대상|자료|방법|기준|절차|범위|규모|구성|설계|산정|선정|편성|기록)[^)]{0,6}\)")
QUANTITY_MANY = 6   # Task 하나에 수치 표기가 이보다 많으면 나열 과다 경고
QUANTITY_RE = re.compile(r"\d[\d,]*\s*(건|명|회|개소|개|종|차|주|일|개월|기관|과제|표본|응답)")

# 분량 구성 단위 (정성제안서의 일반적 구성: □ 1개당 ❍ 2-3개, 근거 하이픈 또는 ※ 2개 이상, 시각자료 1개)
VOLUME_MIN_CIRCLE = 2       # □ 아래 ❍ 하한
VOLUME_MIN_EVIDENCE = 2     # □ 아래 하이픈+※ 합계 하한
VOLUME_MIN_BLOCK_PER_TASK = 1   # Task 1개당 표 또는 그림 하한
VOLUME_TASK_MIN_CHARS = 900     # Task 1개 본문 글자 수 하한 (약 1.5쪽). 통상 Task는 2-5쪽
VOLUME_SQUARE_MIN_CHARS = 350   # □ 1개 글자 수 하한 (약 0.5쪽)
# 계위 개수 상한 (SKILL.md 분량 구성 단위 절). 초과는 check volume 경고이며 결과에 반영하지 않음
YEAR_UNIT_RE = re.compile(r"\d+\s*(차\s*년도|년차)")   # 연구개발계획서의 연차 단위 제목("1단계 1년차", "2차년도" 등)
SQUARE_PER_SECTION_MAX = 4       # 절(##)이나 항(###) 안의 □. 5개 이상이면 항으로 묶음
CIRCLE_PER_SQUARE_MAX = 4        # □ 아래 ❍
DASH_PER_CIRCLE_MAX = 3          # ❍ 아래 하이픈. 4개 이상이면 표로 전환
# 아래 두 상한의 근거는 한/글의 화면과 PDF 내보내기다. 검수 렌더러의 동작은 업데이트에 따라 달라질 수 있으므로
# 특정 렌더러 버전의 결과를 근거로 적지 않는다. 검수 렌더의 줄바꿈 위치는 한/글과 다를 수 있다
SQUARE_TITLE_MAX = 40           # □ 제목 상한 (13pt 굵게, 본문 폭 기준 1줄)
LINE_MAX = {"circle": 86, "dash": 84, "dot": 82, "note": 50, "summary": 76}   # ❍ 하이픈 ․ 요약 줄은 2줄 상한, ※는 1줄 상한 (공백 포함 글자 수)
# 요약 줄 상한은 ❍ 상한에 줄 폭의 비(상자 안쪽 폭 ÷ ❍ 줄 폭, 약 0.95)를 곱한 81.8자에서 굵은 글자의 폭 증가를 고려하여 낮춘 값
SCHEDULE_MARK = "■"              # 추진일정표 기간 셀 표기. 조판 시 음영 셀로 전환
SCHEDULE_FILL = "#D9D9D9"      # 일정표 기간 셀 채움 (표 머리글과 같은 회색)

# 점검 기준 (check wording/tone)
FORBIDDEN_DEFAULT = ["가용가능", "할 수 있다", "할 수 있음", "고려하고 있", "검토할 예정", "노력하겠", "가능할 것으로", "필요시 검토"]
SENTENCE_WARN = [(r"—", "em dash"), (r"가 아닌 ", "대비 구문 'X가 아닌 Y'"), (r"이 아니라 ", "대비 구문 'X가 아니라 Y'"),
                 (r"(으며|하며|이며)\s", "연결어미 복문"), (r"(?<=[가-힣])(하고|되고)\s", "연결어미 복문 (-하고)"), (r"(그리고|그러나|그래서|하지만)\s", "접속부사"),
                 (r"(본 제안서|본 절에서|앞서 언급|다음과 같이|살펴보면|정리하면|요약하면)", "메타 서술 표지"),
                 (r"(MECE|피라미드 원칙|제1원칙|맥킨지식)", "사고 프레임워크명 노출")]
SENTENCE_WARN_SHOWN = 3   # 화면에 출력하는 문장 경고의 라벨별 위치 수. 나머지는 건수로 요약. 05_점검기록.md에는 전체 위치를 기록
FRAMEWORK_FAIL = [(r"\b(SCQA|SCR|SCQ|PREP|WWH)\b", "골격 명칭 노출"),
                  (r"\((S|C|Q|A|R)\s*(상황|전개(?:\(문제\))?|질문|답변?|해결(?:\(해소\))?)\)", "골격 단 이름 노출"),
                  (r"(상황|전개(?:\(문제\))?|질문|해결(?:\(해소\))?)\s*단계로\s*(구성|서술)", "골격 단 이름 노출")]
TONE_FAIL = [(r"(그간|그동안)[^.\n]{0,25}(소홀|미흡|부족|치중|그쳐|그친)", "발주처 정책 미비 시사"),
             (r"(형식적|관행적|소극적)[^.\n]{0,15}(운영|협의|추진|대응)", "발주처 관행 비판"),
             (r"(제안요청서|RFP)(에|의|가|는)[^.\n]{0,15}(더하여|보완하여|미비|흠결|불명확)", "RFP 교정"),
             # 역산(?!업): "지역산업연관표", "지역산업진흥원" 같은 합성어의 부분 일치 제외
             (r"(역산(?!업)|채점|평가위원|통제 ?배점|배점 귀속|완결조건|섹션 ?대장|적대적|채움본|미배치)", "내부 로직 어휘 노출 (심사와 작성 과정의 어휘. 그 자리에 들어갈 실제 내용을 서술. 역산은 일정 문맥에서도 체계적 일정 수립, 효율적 일정 편성으로 표현)"),
             (r"(?<![가-힣])(이면 ?니즈|표면 ?니즈|표면 ?목적|판단문|문형|구성 ?단위|변별력|결정 ?장소|지시 ?어휘|조판|치환|오리지널 ?파트|공통 ?파트|히어로|흐린 눈)", "지시 어휘 유출 (스킬 지침의 용어. 그 자리에 들어갈 실제 내용을 서술. references/lexicon.md 대체표)"),
             (r"(작업분해도|WBS|마일스톤|임계경로|워크 ?패키지|이터레이션|페인포인트|딜리버리|인사이트|온보딩)", "관리 외래어"),
             (r"(?<![가-힣])(포인트|세팅|케이스|니즈|픽스|컨펌|어필|메리트)(?=[\s,.)을를은는이가의로와과에별도]|$)", "준구어 어휘 (references/lexicon.md 대체표의 격식어로 교체)"),
             (r"(입력값|출력값|인계|게이트|관문|입력(이|으로|되| ?자료)|출력(이|으로|물)|연결을 확보|매핑|인터페이스|파이프라인|연계 구조|산출물 연계)", "소프트웨어 설계 어투 (아키텍처 설명이 아닌 수행계획에서는 '활용 자료', '~에 활용', '대응표'로 전환)"),
             (r"(과업의 답|답이 되|답을 제시|전제 ?조건|누락 ?없이|빠짐 ?없이|대응 관계|과업의 핵심 ?답|과업 ?방향|수행 ?여건|일정 ?정합|근거 ?누적|Task 배치|도달 ?상태|도달 ?시점|분석형|조사형|도출형|지원형|수행내용 구성|열 번호|행 번호|(?<![가-힣])열은 |주차 단위|N주 단위)", "골격 언어와 내부 판단의 노출 (스킬의 설계 어휘와 작성자의 점검 언어. 결과 내용을 직접 서술)"),
             (r"(Task|Module|모듈)\s*\d+(-\d+)?(\s*(의|에서|을|를|과|와|은|는|에|로|으로)\s|\s+[가-힣])|(?<![가-힣])(앞|위|이전|전술|후술|다음|아래|해당|상기|하기)\s*(절|장|항)(?=[\s.,)에의을를은는이가과와로도만까부]|$)|(앞|이전|전술|후술|해당|상기)\s*(모듈|Task|Module)|(을|를)\s*참조|참조하", "교차 참조 (다른 절과 모듈과 Task를 번호로 가리키지 않음. 필요한 내용을 그 자리에 다시 서술. 번호 참조는 총괄표·조견표·일정표·업무분장표 셀에만 허용)"),
             (r"\d+\s*개\s*(Module|Task|모듈|영역|축|전략|방안|과제|단계|원칙|방향|관점|부문|파트)", "숫자 선언 (자기 구조의 개수 선언. 항목 자체를 제시)"),
             (r"\d+\s*종(?!류|합|료|목|사)", "N종 선언 (자료명과 대상명을 실명으로 나열. 목록표가 같은 자리에 있을 때만 허용)"),
             (r"(쓰임새|쓰임|짜임새|얼개|뼈대|밑그림|출발점|손질|채비|매만지|다듬|목표 ?값|(일정|보고|회의|과업)[을를의]? ?동기화|일정[을를]? ?정렬)", "비관행 어휘 (references/lexicon.md 대체어 사용)"),
             (r"\d+\s*(대|가지)\s*(전략|방안|과제|핵심|원칙|방향)", "숫자 선언 (개수 선언 없이 항목 자체를 제시. 외부 계획의 원문 인용이면 오판 사유를 기록)"),
             (r"(?<![가-힣])본 (과업|연구|제안|사업|용역|제안서)", "본 과업 선언 (자기 지시 없이 내용으로 진입. 지칭이 필요하면 '과업' 또는 사업명 실명)"),
             (r"(발주처|주관기관|주관부처)[^.\n]{0,20}(협조|제공|지원)[^.\n]{0,12}(전제|조건)|(을|를)\s*전제로|(확보|제공)(되어야|돼야)\s*(수행|추진|착수)", "전제 서술 (발주처에 조건을 제시하는 문장. 자료 확보 방법을 제안사의 절차로 서술)"),
             (r"(범위|과업|연구)(에|에서)\s*(포함하지|포함되지|다루지)\s*않|제외\s*범위", "제외 선언 (발주처가 묻지 않은 제외 범위를 선언하지 않음. RFP 명시 제외만 범위 표에 반영)"),
             (r"(RFP|제안요청서|과업지시서|공고문?|작성요령)(가|는|이|에서)\s*(제시|요구|명시|규정|정)", "RFP 주어 서술 (RFP와 공고를 문장 주어로 두지 않음. 제시된 내용 자체를 서술)"),
             (r"(RFP|제안요청서|공고문?)의\s*[^.\n|]{0,14}(을|를)\s*(모두\s*)?(승계|상회|충족|준수|반영|수용)", "RFP 대응 선언 (공고의 요구를 따랐다는 서술. 요구한 내용 자체를 목표와 수치로 서술하고 요구 수준과의 비교는 표의 열로 제시)"),
             (r"(아래|위|다음|상기|하기|해당)\s*(표|그림|도표)(는|은|에서|와 같이|과 같이)", "표 지시 메타 서술 (표가 말하는 바를 ❍로 서술하고 표를 배치. '아래 표는'을 삭제)"),
             (r"(첫째|둘째|셋째|넷째|다섯째|여섯째|첫\s*번째|두\s*번째|세\s*번째|네\s*번째|다섯\s*번째|하나는|다른 하나는|마지막으로)", "순서 열거 서술 (첫째 둘째로 잇지 않음. 항목마다 ❍를 두거나 표로 전환)"),
             (r"(제안요청서|RFP|과업지시서|요구사항|요구항목|평가항목|평가기준)(의|에|에서)?\s*(요구|내용|취지|목적|기준)?(에|을|를|과|와)?\s*(대응|부합|충실|준수|맞추|맞게|따라|반영하여|고려하여)", "RFP 대응 선언 (요구항목 원문을 Task 명칭과 서술에 직접 사용)"),
             (r"것(임|이다|입니다|이었음)?[.)]?\s*$", "구어체 '것' 종결 ('남은 것', '해야 할 것', '과업의 포인트인 것'. 명사형 종결로 전환: '~ 잔존', '~ 필요', '~이 과업의 핵심')"),
             (r"(는데|은데|한데|인데|(?<!가)운데|더라|거든|잖아)[.)]?\s*$", "구어체 종결 ('-는데', '-인데'는 설명체 어미. 문장을 끊고 명사형으로 종결)"),
             (r"(는|은|을|를|할|될|된|인|한)\s*(게|거|걸|건)(?!\s*\d)(\s|$)", "구어 축약 ('~하는 게' → '~하는 것이' 또는 명사형, '~할 거' → '~ 예정', '~하는 건' → '~은')"),
             (r"\s(듯함|듯하다|듯|셈|편|만함|터)[.)]?\s*$|(로|고|다고)\s*(봄|보임|보여짐|여겨짐)[.)]?\s*$|(?<![가-힣])(식으로|쪽으로|쪽에서)\s", "전문어로 오인되는 구어체 ('~듯', '~인 셈', '~하는 편', '~로 봄', '~식으로', '~쪽'. 근거를 들어 결론짓거나 '~로 판단', '~로 확인'으로 전환)"),
             (r"(^|\s)(일단|약간|좀|꽤|딱|그냥|어쨌든|아무튼|나름)\s", "구어 부사 (삭제하거나 수치·기준으로 대체)"),
             (r"^```", "코드블록 펜스 (산식은 2열 표)")]
# 설계 파일 전용 표현. 사전진단보고서와 기획보고서의 설계 파일(00_진단서.md, 00_기획설계.md)과 스킬 지침에서만 쓰는 표현
# 대상 기준은 분석 방법의 설명이나 논문에서도 쓰지 않는 표현. 분석 방법의 이름이나 과업 분야의 용어로 쓰이는 낱말(가설, 진단, 핵심 질문, 이슈 트리 등)은
# 사용한 방법을 밝히는 자리에 필요하므로 대상 밖. 설계 파일의 행 번호(Q1, H1 등)는 분기 표기 등과 겹치므로 대상 밖 (자체 검토 항목)
DESIGN_TERM_FAIL = [(r"뿌리 ?질문|(지지|반증) ?조건|(목표 ?설정|갭 ?분석) ?계통", "설계 파일 전용 표현 (진단서와 기획 설계에서만 쓰는 표현. 그 자리에 질문의 내용, 확인한 자료, 분석 순서 등 실제 내용을 서술)")]
# 유형별로 추가하는 어조 점검 FAIL 목록. 목록이 없는 유형(제안서, 연구개발계획서)은 TONE_FAIL과 FRAMEWORK_FAIL만 적용
TONE_FAIL_BY_KIND = {"report": DESIGN_TERM_FAIL, "plan": DESIGN_TERM_FAIL}
# 계위 줄의 마침표. 계위 1개에 문장 1개. 마침표로 두 문장을 잇거나 줄 끝에 마침표를 붙이는 형태를 FAIL로 분류
# 점검 대상은 □, ❍(-), 근거(+), ※ 줄과 요약 상자 지시 줄. 표 셀, 각주, 출처 줄, 캡션은 날짜와 서지 표기에 마침표가 쓰이므로 제외
HIER_LINE_RE = re.compile(r"^\s*(□|[-+*]\s|※)")
PERIOD_EXEMPT_RE = re.compile(r"^\s*(\[\^|※\s*출처|출처\s*[:：]|<표>|!\[)")
PERIOD_MID_RE = re.compile(r"[가-힣)\]\"”'’%]\.\s+[가-힣(A-Za-z\d]")   # "확정. 이후" 형태. 소수점(3.5)과 URL은 제외됨
PERIOD_END_RE = re.compile(r"[가-힣)\]\"”'’%]\.\s*$")
# 구어 의존명사(듯, 셈, 편, 터, 만함)는 앞 공백을 요구. "개편", "재편", "데이터", "센터" 같은 명사형 종결과의 충돌 방지
TONE_WARN = [(r"(최대|최초|유일|최고|최상)의?\s", "최상급 단정. 비교 근거 확인"),
             (r"\bRFP\b|제안요청서|과업지시서", "RFP 언급. 요구항목 조견표의 머리글 외에는 과업 내용으로 서술. 기관 지칭이 필요하면 기관 실명"),
             (r"(획기적|혁신적|선도적|압도적|진정한)", "과장 수식어"),
             (r"판정", "판정. 검토, 확인, 결정 등 실제 행위로 교체")]
# 기관 호칭 점검. Why: '발주처'는 제안사 쪽에서 상대를 부르는 작업 용어. 원고에 옮겨지면 독자를 제3자로 세우는 공급자 시각의 문장이 되므로 실명으로 유도
CLIENT_TERM = r"발주\s?(처|기관|부서)"
CLIENT_SUBJECT_RE = re.compile(CLIENT_TERM + r"(는|은|가|이|에서는|께서는)(?![가-힣])")
CLIENT_TERM_RE = re.compile(CLIENT_TERM)
# 수행실적 표의 열 이름은 과거 과업의 계약 상대를 가리키는 관행 표기이므로 점검에서 제외
CLIENT_HEADER_CELL_RE = re.compile(r"\|\s*" + CLIENT_TERM + r"\s*(?=\|)")
CLIENT_SLOT_RE = re.compile(r"\[기관명\]")
CLIENT_SUBJECT_LABEL = "발주처 주어 서술 (주어를 지운 뒤 서술부에 대상과 상태를 기입. 지칭이 필요하면 00_제안전략서.md 기관 호칭 절의 실명)"
CLIENT_TERM_LABEL = "'발주처' 호칭 잔여. 기관 실명으로 기입 (00_제안전략서.md 기관 호칭 절)"
CLIENT_SLOT_LABEL = "기관 호칭 자리 잔여 (00_제안전략서.md 기관 호칭 절의 표기로 바꿔 씀)"
SUM_LABEL_RE = re.compile(r"^\s*(합\s*계|계|총\s*계|소\s*계)\s*$")
SUM_SUFFIX_RE = re.compile(r"^.*\s(합\s*계|계|총\s*계|소\s*계)\s*$")   # "1차년도 계", "단계 소계"처럼 앞말이 붙은 합계 이름. "자본 총계" 같은 항목 이름일 수 있어 불일치는 경고로 처리
NUM_CELL_RE = re.compile(r"^[\d,]+(\.\d+)?%?$")
# 비율 열의 머리글(도입률, 증가율, 구성비 등). Why: 합계 행의 비율은 합계 기준으로 다시 계산한 값이므로 항목 합과 비교하지 않음
RATIO_HEADER_RE = re.compile(r"(비율|비중|구성비|점유율|[률율]\s*(\(|$)|%)")
STAGES = ["strategy", "rfp", "ledger", "core", "common", "check", "build"]
CHECK_NAMES = ("rfp", "density", "volume", "wording", "tone", "numbers", "fill")   # check 개별 점검 이름 (check all --skip 대상)
# 유형별 check all 대상. 밀도(Task 단위)와 공통 파트 치환은 제안서 전용
# 워딩의 사전 용어 출현 점검은 핵심 워딩 사전을 둔 유형(제안서, 연구개발계획서)에만 적용. 사전이 없는 유형(사전진단보고서, 기획보고서)은 금지 표현과 문장 경고만 점검
CHECKS_BY_KIND = {"proposal": ("rfp", "density", "volume", "wording", "tone", "numbers", "fill"),
                  "report": ("rfp", "volume", "wording", "tone", "numbers", "fill"),
                  "plan": ("volume", "wording", "tone", "numbers", "fill"),
                  # 연구개발계획서: 요구항목 배치는 과제설계서의 절 번호와 대조. 분량은 기획보고서 방식(목표와 일정 절이 표 중심). 워딩과 어조는 과제설계서의 핵심 워딩 사전이 원천
                  "rnd": ("rfp", "volume", "wording", "tone", "numbers", "fill")}   # 제안서 밖 유형의 fill은 [확인] 잔여 경고만
# check tone 화이트리스트 원천. 핵심 워딩 사전(00_제안전략서.md)과 모듈총괄표(02_모듈총괄표.md)의 Module·Task 명칭.
# RFP 원문 용어와 유저가 확정한 골격 명칭은 어조 점검 대상이 아님. 최초 check tone 시 state.json에 고정하여 이후 임의 추가를 차단
# 모듈총괄표는 02_섹션대장, 02_스토리라인과 같은 2단계 설계 산출물이므로 작업폴더 루트에 둔다.
# Why: 원고/ 안의 번호 파일로 두면 표의 위치가 파일명 정렬에 묶여 지정 목차에서 앞 장(제안사 일반현황 등) 아래로 들어간다.
# 표의 위치는 원고의 삽입 지시 줄 `(삽입: 모듈총괄표)`가 정하고 build가 합본 시 표로 바꾼다. 표의 원본은 1곳
F_MODULE_TABLE = "02_모듈총괄표.md"
MODULE_TABLE_SUFFIX = "모듈총괄표.md"   # 구 방식(원고/50_모듈총괄표.md) 작업폴더 호환용 식별 접미
INSERT_MODULE_RE = re.compile(r"^\(\s*삽입\s*[:：]\s*모듈총괄표\s*\)$")
WHITELIST_MASK = "◇"
WHITELIST_MIN_LEN = 4   # 2-3자 일반명사("조사", "매핑")를 마스킹하면 "조사형" 같은 다른 점검을 가리므로 제외
# 인용 항목. 출처 줄과 각주 정의에 기재한 문헌의 기관명, 저자명, 자료명은 원문 표기를 유지하는 문구이므로 어조, 어휘, 수치 표기 점검 대상에서 제외
# 형식은 SKILL.md 원고 계위 절의 출처 표기 `기관명 또는 저자명(연도), 자료명`. 출처 구분 기호(lib.SOURCE_SEP)로 구분한 항목이 이 형식으로 시작하면 항목 전체가 인용
# Why 항목 단위: 출처 줄이나 각주 정의를 줄 단위로 제외하면 같은 줄에 기재한 해설 문장이 점검 대상에서 누락. 형식에 맞지 않는 항목은 해설에 해당하여 그대로 점검
CITATION_ENTRY_RE = re.compile(r"\s*\S.*?[(（]\s*\d{4}\s*[)）]\s*,\s*\S")
CITATION_MASK = "◆"
# 인용 항목에도 적용하는 문장 경고 (SENTENCE_WARN 라벨). 문장 부호는 문헌을 식별하는 단어를 변경하지 않고 교체 가능
CITATION_CHECKED = ("em dash",)
# 출처 줄과 각주 정의에서 나온 지적에 추가하는 안내. Why: 인용한 문헌의 표기를 축약하거나 변경하는 수정을 방지하고 형식 보완이나 해설 수정으로 유도
CITATION_HINT = " (출처 줄 또는 각주 정의. 문헌 인용이면 '기관명 또는 저자명(연도), 자료명' 형식으로 기재하고 기관명과 자료명은 원문 표기를 유지. 해설 문구이면 지적 항목을 수정)"
TABLE_SEP_RE = lib.TABLE_SEP_RE
Element = lib.Element


# ═══════════════════════════════════════════════════════════════════════
# 1. 원고 파싱: 조판기 파서 위에 Module/Task 밴드만 추가
# ═══════════════════════════════════════════════════════════════════════
def parse_markdown(path: str) -> tuple[list[Element], dict[str, str]]:
    """lib.parse_markdown 위에 제안서 표기를 얹는다.
    - `(폭: ...)`, `(장표: ...)`, `(쪽 경계: ...)`, `(강조: ...)`, `(도식: 상자)`, `(머리글: 없음)`, `(표 번호: 제외)` 지시 줄은 lib 파서에 넘기기 전에 걷어내고 다음 표의 순번에 기록 (캡션과 표 사이에 두어도 캡션 부착이 깨지지 않도록)
    - `Module 1. 제목` 줄과 `Task 1-1. 제목` 줄은 band 요소로 바꾼다
    - `(요약 상자: 문장)` 지시 줄은 summary 요소로 바꾸고 이어진 요약 줄을 한 요소에 모은다 (상자 하나)"""
    raw = pathlib.Path(path).read_text(encoding="utf-8").split("\n")
    kept, specs, longs, splits, emphs, diagrams, headless, uncounted, table_idx, in_table = [], {}, {}, {}, {}, set(), set(), set(), 0, False
    for ln in raw:
        st = ln.strip()
        if (m := WIDTH_SPEC_RE.match(st)):
            specs[table_idx] = m.group(1)
            continue
        if (m := LONG_SPEC_RE.match(st)):
            longs[table_idx] = (m.group(1), int(m.group(2)) if m.group(2) else None)
            continue
        if (m := PAGE_SPLIT_SPEC_RE.match(st)):
            splits[table_idx] = m.group(1)
            continue
        if (m := EMPHASIS_LINE_RE.match(st)):
            emphs[table_idx] = m.group(1)
            continue
        if DIAGRAM_SPEC_RE.match(st):
            diagrams.add(table_idx)
            continue
        if HEADLESS_SPEC_RE.match(st):
            headless.add(table_idx)
            continue
        if UNCOUNTED_SPEC_RE.match(st):
            uncounted.add(table_idx)
            continue
        is_row = st.startswith("|")
        if is_row and not in_table:
            table_idx += 1
        in_table = is_row
        kept.append(ln)
    src = path
    if specs or longs or splits or emphs or diagrams or headless or uncounted:  # 이미지 상대 경로가 원고 폴더 기준이므로 같은 폴더에 임시 사본을 둔다
        src = os.path.join(os.path.dirname(os.path.abspath(path)), f".{os.path.basename(path)}.tmp")
        pathlib.Path(src).write_text("\n".join(kept), encoding="utf-8")
    try:
        elems, footnotes = lib.parse_markdown(src)
    finally:
        if src != path and os.path.exists(src):
            os.remove(src)
    ti = 0
    for e in elems:
        if e.kind == "table":
            if ti in specs:
                e.data["width_spec"] = specs[ti]
            if ti in longs:
                e.data["long_spec"] = longs[ti]
            if ti in splits:
                e.data["pagesplit"] = splits[ti]
            if ti in emphs:
                e.data["emphasis"] = emphs[ti]
            if ti in diagrams:
                lib.mark_diagram(e)
            if ti in headless:
                lib.mark_headless(e)
            if ti in uncounted:
                e.data["uncounted"] = True
            ti += 1
        elif e.kind in ("circle", "square") and (m := TASK_BAND_RE.match(e.text)):
            e.kind = "band"
            e.data["kind"] = "module" if m.group(1).lower() == "module" else "task"
    return merge_summary_lines(elems), footnotes


def merge_summary_lines(elems: list[Element]) -> list[Element]:
    """요약 상자 지시 줄을 summary 요소로 바꾸고 이어진 요약 줄을 앞 요소의 lines에 더한다. 문장이 없는 지시 줄은 버린다.
    요약 줄마다 받은 조판 조정은 fits에 줄 순서대로 둔다 (요약 줄 하나가 조판 조정 줄의 요소 하나).
    Why 파서 뒤 전환: lib 파서는 이 지시 줄을 ○ 서술로 읽으므로 band와 같이 이 계층에서 요소 종류를 바꿈"""
    out: list[Element] = []
    for e in elems:
        if e.kind == "circle" and (m := EMPHASIS_SENTENCE_RE.match(e.text)):   # 강조 문장 지시 줄은 문장 하나를 담은 상자 하나. 이어진 요약 줄과 합치지 않음
            if m.group(1):
                e.kind, e.text = "summary", m.group(1)
                e.data["lines"], e.data["fits"], e.data["emphasis"] = [m.group(1)], [e.data.get("fit")], True
                out.append(e)
            continue
        if e.kind == "circle" and (m := SUMMARY_LINE_RE.match(e.text)):
            line = m.group(1)
            if not line:
                continue
            if out and out[-1].kind == "summary" and not out[-1].data.get("emphasis"):
                out[-1].data["lines"].append(line)
                out[-1].data["fits"].append(e.data.get("fit"))
                if e.data.get("fit_issues"):
                    out[-1].data.setdefault("fit_issues", []).extend(e.data["fit_issues"])
                continue
            e.kind, e.text = "summary", line
            e.data["lines"], e.data["fits"] = [line], [e.data.get("fit")]
        out.append(e)
    return out


def summary_plain(line: str) -> tuple[str, int]:
    """요약 줄에서 강조와 첨자 표기를 벗긴 글자와 각주 인용 수. 요약 상자는 표기 없는 글자만 담음"""
    segs = lib.inline_segments(line)
    return "".join(seg for kind, seg in segs if kind != "footnote"), sum(kind == "footnote" for kind, _ in segs)


def parse_for_check(path: str) -> tuple[list[Element], dict[str, str]]:
    """점검용 요소 목록. 요소 문구의 이스케이프 자리 표시 문자를 글자로 되돌려 점검 결과 문구에 남지 않게 한다 (점검은 조판하지 않음)"""
    elems, footnotes = parse_markdown(path)
    for e in elems:
        e.text = lib.release_escapes(e.text)
    return elems, footnotes


def table_title(e: Element) -> str:
    """WARN과 INFO 줄에서 표를 가리키는 이름 (캡션 문구, 캡션이 없으면 '-')"""
    return lib.release_escapes(e.text) or "-"


def width_spec_values(spec: str) -> list[str] | None:
    """표 폭 지시의 값이 열 폭 값 목록이면 값 문자열 목록, 그룹명이면 None"""
    parts = [x for x in WIDTH_VALUE_SEP_RE.split(spec.strip()) if x]
    return parts if parts and all(WIDTH_VALUE_RE.fullmatch(x) for x in parts) else None


def width_pct(w: float, max_w: int) -> float:
    """폭(HWPUNIT)을 열 폭 값과 같은 단위(표 폭 상한 대비 %)로 바꾼 값"""
    return round(w * WIDTH_PCT_MAX / max_w, WIDTH_PCT_DIGITS)


def pct_text(values: list[float]) -> str:
    """% 값 목록을 지시 줄에 그대로 옮겨 쓸 수 있는 문자열로 ('9.18, 12.98')"""
    return ", ".join(f"{v:.{WIDTH_PCT_DIGITS}f}" for v in values)


def one_char_width(fit: dict | None) -> int:
    """한글 1자가 담기는 칸 폭. 조판 조정의 글자 크기, 장평, 칸 여백을 둔 표는 그 값을 반영"""
    margin = lib.fit_cell_margin(fit)
    return round(margin[0] + margin[1] + 2 * lib.CELL_UNIT_W * lib.fit_char_scale(fit) * lib.fit_size_scale(10.0, fit))


def narrow_cell_pct(values: list[float], rows: list[list[str]], max_w: int, min_w: int = WIDTH_ONE_CHAR_W) -> float | None:
    """한글 1자가 담기는 폭보다 좁은 칸의 폭(%). 병합 칸은 합친 폭으로 본다. 없으면 None.
    Why: 서식을 옮긴 표는 칸의 경계를 맞추는 좁은 열을 두며 그 열은 병합 칸의 일부로만 사용됨. 열마다 검사하면 그런 표의 폭 지시를 읽지 못함"""
    for row in rows:
        c = 0
        while c < len(values):
            end = c
            while end + 1 < len(values) and end + 1 < len(row) and row[end + 1].strip() == "<":
                end += 1
            if not (c < len(row) and row[c].strip() == "^" and end > c):   # 직사각형 병합의 아래 행은 앵커 행에서 검사
                pct = sum(values[c:end + 1])
                if max_w * pct / WIDTH_PCT_MAX < min_w:
                    return pct
            c = end + 1
    return None


def spec_col_widths(parts: list[str], ncol: int, max_w: int, title: str, report=print, rows: list[list[str]] | None = None,
                    fit: dict | None = None) -> list[int] | None:
    """열 폭 값 지시((폭: 15, 20, 25))를 열 폭으로 바꾼다. 값 하나가 열 하나의 폭(표 폭 상한 대비 %)이고 값의 합계가 표 폭.
    Why: 지정한 값이 그대로 열의 크기가 되어야 같은 값을 쓴 열이 표가 달라도 같은 폭으로 조판된다. 표 폭 하한과 관계없이 지정한 값을 그대로 쓴다.
    값이 맞지 않으면 report로 WARN을 알리고 None을 돌려 표마다 산정으로 조판"""
    spec = ", ".join(parts)
    if any(x.endswith("%") for x in parts):
        report(f"WARN: 표 '{title}' (폭: {spec})의 % 값은 읽지 않는 표기. 열마다 폭을 표 폭 상한 대비 %로 기재. 표마다 산정으로 조판")
        return None
    values = [float(x) for x in parts]
    if len(values) != ncol:
        report(f"WARN: 표 '{title}' 열 폭 값 {len(values)}개가 열 수 {ncol}개와 달라 표마다 산정으로 조판")
        return None
    narrow_pct = narrow_cell_pct(values, rows, max_w, one_char_width(fit)) if rows else None
    narrow = [narrow_pct] if narrow_pct is not None else [] if rows else [v for v in values if max_w * v / WIDTH_PCT_MAX < WIDTH_ONE_CHAR_W]
    if narrow:
        report(f"WARN: 표 '{title}' 열 폭 값 {narrow[0]:g}%가 한글 1자가 담기는 폭 {pct_text([width_pct(WIDTH_ONE_CHAR_W, max_w)])}%보다 좁아 "
               "표마다 산정으로 조판. 값은 열 하나의 폭(표 폭 상한 대비 %)이며 값의 합계가 표 폭")
        return None
    total = sum(values)
    if total > WIDTH_PCT_MAX + WIDTH_PCT_TOL:
        report(f"WARN: 표 '{title}' 열 폭 합계 {total:g}%가 {WIDTH_PCT_MAX}%를 넘어 표마다 산정으로 조판")
        return None
    # 열마다 따로 반올림. 잔차를 한 열에 모으면 값이 같은 열의 폭이 달라짐. 합계의 오차는 열 수의 절반 HWPUNIT 이내
    return [round(max_w * v / WIDTH_PCT_MAX) for v in values]


def estimate_table_lines(rows: list[list[str]]) -> int:
    """표 높이를 줄 수로 근사. 열 폭은 열별 최대 가중 길이에 비례 배분하고 셀 줄 수는 <br> 분절마다 접힘 줄 수를 합산."""
    ncol = max(len(r) for r in rows)
    need = [0] * ncol
    for r in rows:
        for c, v in enumerate(r):
            need[c] = max(need[c], max((lib._weighted_len(s.strip()) for s in v.split("<br>")), default=0), 4)
    total = sum(need) or 1
    caps = [max(6, TABLE_LINE_UNITS * n // total) for n in need]
    lines = 0
    for r in rows:
        row_lines = 1
        for c, v in enumerate(r):
            segs = [s.strip() for s in v.split("<br>")] or [""]
            row_lines = max(row_lines, sum(max(1, -(-lib._weighted_len(s) // caps[c])) for s in segs))
        lines += row_lines
    return lines


def attached_row_lines(table: Element, after: list[Element], source_layout: str) -> int:
    """표에 붙는 투명 행(단위 행, 출처 행, ※ 주석 행)의 추정 줄 수. 표 직후의 단위, 출처, 주석 줄을 조판과 같은 범위로 센다.
    투명 행은 표 전체 폭을 쓰므로 한 줄 폭은 TABLE_LINE_UNITS. 출처 줄은 줄 나눔 방식(source_layout)에 맞춰 나눈 줄마다 접힘 줄 수를 더함.
    Why: 투명 행은 표와 한 개체로 배치되므로 한 쪽을 넘을 가능성을 판단할 때 표 높이에 포함"""
    has_unit = bool(table.data.get("unit"))
    texts = []
    for nx in after:
        if nx.kind in ("note", "source"):
            if nx.kind == "source" or lib.SOURCE_RE.match(nx.text):
                texts.append(lib.row_breaks(lib.source_text(nx.text, source_layout)))
            else:
                texts.append(NOTE_PREFIX + lib.row_breaks(nx.text))
        elif nx.kind == "unit" and not has_unit:   # 조판과 같이 단위 줄은 하나만 표에 붙음
            has_unit = True
        else:
            break
    folded = sum(max(1, -(-lib._weighted_len(ln.strip()) // TABLE_LINE_UNITS)) for t in texts for ln in t.split("\n"))
    return int(has_unit) + folded


def lint(elems: list[Element], long_table: str | None = None, cell_break: bool = False,
         source_layout: str = lib.DEFAULT_SOURCE_LAYOUT) -> list[str]:
    out = lib.lint(elems, long_table) + lib.lint_counts(elems) if hasattr(lib, "lint_counts") else lib.lint(elems, long_table)
    for e in elems:
        if e.kind == "summary" and (dropped := sum(summary_plain(ln)[1] for ln in e.data["lines"])):
            out.append(f"[요약 상자 각주] '{e.text[:24]}' 상자의 각주 인용 {dropped}건은 조판에서 제외. 출처는 요약 대상 본문의 근거 문단에 기재")
    strong = [e for e in elems if e.kind == "summary" and e.data.get("emphasis")]
    for e in strong:
        out.append("[강조 문장] '{text}' 강조 문장 적용. 강조 문장은 착수 질의에서 유저가 고른 작업에서 히어로 요소로 지정한 문장에만 사용".format(text=e.text[:24]))
    if len(strong) > EMPHASIS_SENTENCE_NOTICE:
        out.append("[강조 문장] 강조 문장 {n}개. 히어로 요소의 수(30-50쪽 분량 기준 1-3개 등)와 문서 분량에 맞는지 히어로 요소 표와 대조".format(n=len(strong)))
    for idx, e in enumerate(elems):
        if e.kind != "table" or e.data.get("long_spec"):
            continue
        if lib.table_page_split(e, False, cell_break):   # 쪽 경계에서 나누는 표는 한 쪽을 넘어도 나뉘어 배치되므로 알림 대상에서 제외
            continue
        rows = e.data.get("rows") or []
        est = estimate_table_lines(rows) + attached_row_lines(e, elems[idx + 1:], source_layout)
        if est >= TABLE_PAGE_LINES and len(rows) <= lib.LONG_TABLE_ROWS:
            out.append(f"[장표 HITL] '{e.text[:24]}' {len(rows)}행 추정 {est}줄: 한 쪽을 넘을 가능성. 유저에게 (장표: engine) 글자취급 해제 또는 (장표: split N) 물리 분할 택일을 질의")
    return [lib.release_escapes(s) for s in out]


# ═══════════════════════════════════════════════════════════════════════
# 2. 조판: 형식 무관 판단(ProposalLayout)과 형식별 작성기(ProposalBuilder는 hwpx, ProposalDocxBuilder는 docx)
# ═══════════════════════════════════════════════════════════════════════
def advance_heading(n: dict, page_break: str, level: int) -> bool:
    """제목 번호를 올리고 이 제목 앞에서 새 쪽을 시작할지 반환. 조판(ProposalLayout.heading)과 구간 분할(page_parts)이 함께 사용
    Why 함수 하나: 구간 목록의 경계와 조판 결과의 쪽 나눔이 같은 규칙에서 나오게 함"""
    if level == 1:
        n.update(chapter=n["chapter"] + 1, section=0, subsection=0, ganada=0)
        # 문서의 첫 장은 쪽 나눔 제외. 장 번호가 1이 아닌 부분 원고(--chapter-start)도 같음
        brk = page_break in ("chapter", "section") and n.get("chapters_done", 0) > 0
        n["chapters_done"] = n.get("chapters_done", 0) + 1
        return brk
    if level == 2:
        n.update(section=n["section"] + 1, subsection=0, ganada=0)
        brk = page_break == "section" and not (n["section"] == 1 and n["chapter"] > 0) and n["total_section"] > 0
        n["total_section"] += 1
        return brk
    if level == 3:
        n.update(subsection=n["subsection"] + 1, ganada=0)
    else:
        n["ganada"] += 1
    return False


@dataclass
class Part:
    """구간: 새 쪽에서 시작하여 다음 새 쪽 시작 앞에서 끝나는 요소 묶음. 쪽 배치가 앞뒤 구간과 독립적"""
    start: int        # 첫 요소 순번
    end: int          # 마지막 요소 다음 순번
    title: str        # 구간 목록에 보일 첫 요소의 원고 표기
    counters: dict    # 첫 요소 직전의 제목 번호 (조판기의 n)


def page_parts(elems: list[Element], page_break: str, divider: bool, chapter_start: int) -> list[Part]:
    """원고 요소를 구간으로 나눈다. 구간의 시작은 새 쪽을 정한 제목, 간지를 켠 문서의 장 제목, 쪽 나눔 줄의 다음 요소"""
    n = {"chapter": chapter_start - 1, "section": 0, "subsection": 0, "ganada": 0, "total_section": 0}
    parts, after_break = [], False
    for i, e in enumerate(elems):
        before = dict(n)
        heading_break = e.kind == "heading" and (advance_heading(n, page_break, e.level) or (divider and e.level == 1))
        if e.kind == "pagebreak":   # 쪽 나눔 줄은 앞 구간의 끝에 두고 다음 요소부터 새 구간
            after_break = bool(parts)
            continue
        if not parts or heading_break or after_break:
            if parts:
                parts[-1].end = i
            mark = "#" * e.level + " " if e.kind == "heading" else ""
            parts.append(Part(i, len(elems), (mark + (e.text or e.kind).split("\n")[0])[:PART_TITLE_CHARS], before))
        after_break = False
    return parts


@dataclass
class PartFrame:
    """구간 조판의 앞뒤 조건. 조판기가 구간을 전체 문서의 같은 위치와 같은 번호, 같은 쪽 나눔 조건으로 조판하는 데 사용
    Why 안내 쪽: 전체 문서에서 구간의 첫 요소는 쪽 나눔 바로 뒤에 놓이고 마지막 요소 뒤에는 다음 구간의 쪽 나눔이 옴
    문서 첫 문단과 문서 끝의 처리는 렌더러마다 다르므로 구간 앞뒤에 안내 문단만 둔 쪽을 두어 실제 쪽 나눔 사이에 구간을 둠"""
    span: tuple[int, int]   # 조판할 요소 범위 (첫 요소 순번, 마지막 요소 다음 순번)
    counters: dict | None   # 구간 첫 요소 직전의 제목 번호. 문서 첫 구간은 None
    notes: int              # 구간 앞 요소가 문서에 남기는 각주 수
    lead: str | None        # 구간 앞 안내 쪽의 문구. 문서 첫 구간은 None (전체 문서에서도 문서 첫머리)
    trail: str | None       # 구간 뒤 안내 쪽의 문구. 문서 마지막 구간은 None (전체 문서에서도 문서 끝)


def notes_before(elems: list[Element], footnotes: dict, notes: lib.NoteRegistry) -> int:
    """구간 앞 요소가 문서에 남기는 각주 수. 조판기의 요소 순회(ProposalLayout.build)와 같은 순서로 각주 인용을 NoteRegistry에 넣어 센다
    Why: 각주 번호의 자릿수가 줄바꿈 위치를 바꾸므로 구간 문서의 각주 번호를 전체 문서와 같은 수에서 시작
    쪽 중복 각주 정리로 생략되는 각주는 쪽 배치가 정하므로 세지 않음"""
    count, has_para, skip = 0, False, 0
    for idx, e in enumerate(elems):
        if skip:
            skip -= 1
            continue
        if e.kind in ("table", "image"):   # 직후의 부기, 출처, 단위 줄은 블록 하단 행으로 붙으므로 각주가 되지 않음
            has_unit = bool(e.data.get("unit"))
            for nx in elems[idx + 1:]:
                if nx.kind == "unit" and e.kind == "table" and not has_unit:
                    has_unit = True
                elif nx.kind not in ("note", "source"):
                    break
                skip += 1
        kind = "source" if e.kind == "note" and lib.SOURCE_RE.match(e.text) else e.kind
        notes.enter(kind, e.level)
        texts = []
        if kind in BODY_KINDS or (kind == "source" and not has_para):   # 본문 문단의 각주 인용. 앞 문단이 없는 출처 줄은 주석 문단
            texts = [footnotes.get(seg, "") for seg_kind, seg in lib.inline_segments(e.text) if seg_kind == "footnote"]
            has_para = has_para or kind in BODY_KINDS
        elif kind == "source":   # 본문 뒤 출처 줄은 직전 문단의 각주
            texts = [lib.source_label(" ".join(e.text.split("\n")))[1]]
        elif kind in ("heading", "band", "summary"):
            has_para = False
        for text in texts:
            if notes.resolve(text)[0] is lib.NoteAction.NEW:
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


class ProposalLayout:
    """제안서, 사전진단보고서, 기획보고서의 조판 판단. hwpx와 docx 작성기가 함께 상속하여 같은 결과를 기록
    판단 대상: 제목 번호와 쪽 나눔, 밴드 구성, 요약 상자 구성, 캡션 문구와 번호, 표 폭 지시와 장표 지시, 표 아래 부기, 요소 순회
    작성기가 구현할 기록 함수: para, heading_para, band_emit(번호 칸 문단을 band_host에 기록), summary_emit, chapter_started, add_footnote,
    add_bookmark, after_table, after_image, _front_matter, set_page_number, set_header, save,
    binding_chapter_start, binding_anchor, binding_divider_end(제본용 쪽 맞춤)"""
    caption_uncounted = False   # 기록 중인 표가 (표 번호: 제외) 표인지. 작성기가 표 캡션을 기록하는 동안만 켬

    def _cell_line_role(self, line: str) -> str | None:
        """기호 하나만 있는 셀 줄(비교 매트릭스의 ○ 등)은 글머리로 보지 않는다.
        Why: lib는 ○로 시작하는 줄을 셀 글머리로 인식해 기호를 지우고 글머리 스타일을 입힌다. ●, ◐와 크기와 정렬이 어긋났다."""
        if len(line.strip()) <= 1:
            return None
        return super()._cell_line_role(line)

    def heading(self, level: int, text: str):
        """로마자 장(Ⅰ.), 아라비아 절(1.), 가나다 항(가.), 목(1)). 번호는 본문에 기입하고 개요 번호는 끈다.
        보고서 프로파일은 제1장, 1.1, 1.1.1, 가. 체계. 서식 문자열은 프로파일이 정함"""
        text = lib.NUM_PREFIX_RE.sub("", text).strip()
        role = ("chapter", "section", "subsection", "ganada")[level - 1]
        pt = None
        if advance_heading(self.n, self.page_break, level):
            self.pending_break = True
        if level == 1:
            c = self.n["chapter"]
            label = self.p["chapter_format"].format(n=c, r=ROMAN[(c - 1) % len(ROMAN)], t=text)
            pt = self.p.get("chapter_pt")
        elif level == 2:
            label = self.p["section_format"].format(c=max(self.n["chapter"], 1), s=self.n["section"], t=text)
            pt = self.p.get("section_pt")
        elif level == 3:
            ss = self.n["subsection"]
            label = self.p["subsection_format"].format(c=max(self.n["chapter"], 1), s=max(self.n["section"], 1), ss=ss, g=lib.letter_label(ss), t=text)
            pt = self.p.get("subsection_pt")
        else:
            i = self.n["ganada"]
            label = self.p.get("item_format", "{g} {t}").format(i=i, g=lib.letter_label(i), t=text)
        if level == 1:  # 장 제목은 Module, Task와 같은 밴드. 목차 문구는 label 그대로 기록
            self.cap_n = {"TABLE": 0, "PICTURE": 0}
            band_label = self.p.get("chapter_label", "{r}").format(n=c, r=ROMAN[(c - 1) % len(ROMAN)])
            if getattr(self, "divider", False):  # 간지: 장 제목만 담은 쪽. 본문은 다음 쪽의 첫 절부터 시작
                self.pending_break = False
                p = self.divider_emit(self.band_spec(lib.Element("band", label, data={"kind": "divider", "label": band_label, "title": text})),
                                      new_page=self._body_started)
                self.toc_mark("chapter", label, self.band_host)
                self.after_block = True
                self.pending_break = True
                if self.binding:   # 제본용 쪽 맞춤: 간지 뒤의 짝수 쪽을 빈 쪽으로 두고 장 본문을 홀수 쪽에서 시작
                    self.binding_divider_end()
            else:
                aligned = self.binding and self.pending_break   # 제본용 쪽 맞춤: 새 쪽에서 시작하는 장을 홀수 쪽에서 시작
                if aligned:
                    self.binding_chapter_start()
                p = self.band(lib.Element("band", label, data={"kind": "chapter", "label": band_label, "title": text}))
                if aligned:
                    self.binding_anchor(p)
        else:
            p = self.heading_para(role, label, pt)
            self.toc_mark(role, label, p)
        if level == 1:
            self.chapter_started(p)

    def band_spec(self, e: Element) -> dict:
        """밴드 1행 3칸(번호 칸, 빈 칸, 제목 칸)의 폭, 높이, 칸별 (글자, 크기, 글자색, 정렬, 채움, 테두리)"""
        kind = e.data["kind"]
        label, title = e.data.get("label"), e.data.get("title")
        if label is None:  # Module, Task 원고 줄에서 번호와 제목을 분리
            m = TASK_BAND_RE.match(e.text)
            label, title = (f"{m.group(1)} {m.group(2).rstrip('.')}", m.group(3).strip()) if m else ("", e.text)
        st = {**BAND_STYLE[kind], **(self.p.get("chapter_band", {}) if kind == "chapter" else {})}
        color = {**THEMES[getattr(self, "theme", DEFAULT_THEME)], "white": "#FFFFFF"}.get
        return {"widths": [st["label_w"], BAND_GAP_W, self.table_max_w - st["label_w"] - BAND_GAP_W],
                "height": int(lib.ROW_BASE_H * st["rows"]),
                "cells": [(label, st["label_pt"], color(st["label_color"]), "CENTER",
                           color(st["fill"]) if st["fill"] else None, color(st["border"]) if st["border"] else None),
                          ("", st["title_pt"], "#000000", "LEFT", None, None),
                          (title, st["title_pt"], "#000000", "LEFT", None, None)]}

    def band(self, e: Element):
        """장, Module, Task 제목을 1행 3칸 표로 배치. 밴드가 담긴 문단(또는 첫 문단)을 돌려주어 장의 캡션 번호 재시작에 쓴다.
        목차 책갈피는 번호 칸 문단(band_host)에 둠. Why: 밴드 표를 담은 문단에 두면 밴드를 옮길 때 책갈피 조판부호를 따로 옮겨야 함"""
        p = self.band_emit(self.band_spec(e))
        self.toc_mark(e.data["kind"], e.text.strip(), self.band_host)
        self.after_block = True
        return p

    def summary_spec(self, e: Element) -> dict:
        """요약 상자 1행 1칸의 폭, 줄, 줄별 조판 조정, 채움, 선, 안쪽 여백, 스타일 역할"""
        theme = THEMES[getattr(self, "theme", DEFAULT_THEME)]
        role = SUMMARY_ROLE if self.p.get(SUMMARY_ROLE) else SUMMARY_FALLBACK_ROLE
        mark = "" if role == SUMMARY_ROLE else SUMMARY_MARK + " "   # 요약 스타일이 없는 양식은 기호를 본문 글자로 기입
        return {"width": self.table_max_w, "lines": [mark + summary_plain(ln)[0] for ln in e.data["lines"]], "role": role,
                "fits": e.data["fits"],
                "fill": theme[SUMMARY_STYLE["fill"]], "border": theme[SUMMARY_STYLE["border"]],
                "sides": list(SUMMARY_STYLE["sides"]), "margin": SUMMARY_CELL_MARGIN}

    def emphasis_spec(self, e: Element) -> dict:
        """강조 문장 상자: 결론 한 문장을 전용 기호와 굵은 글자로 옅은 회색 상자에 조판. 요약 상자와 같은 1행 1칸 표를 쓰고 기호, 채움, 선을 달리하여 요약 상자와 구분"""
        role = EMPHASIS_ROLE if self.p.get(EMPHASIS_ROLE) else SUMMARY_FALLBACK_ROLE
        return {"width": self.table_max_w, "lines": [EMPHASIS_MARK + "\t" + summary_plain(ln)[0] for ln in e.data["lines"]], "role": role,
                "fits": e.data["fits"], "fill": lib.EMPHASIS_FILL, "border": lib.EMPHASIS_FILL, "sides": [], "margin": SUMMARY_CELL_MARGIN,
                "hang": EMPHASIS_HANG}

    def summary(self, e: Element):
        """이어진 요약 줄을 1행 1칸 상자에 배치"""
        self.summary_emit(self.emphasis_spec(e) if e.data.get("emphasis") else self.summary_spec(e))
        self.after_block = True

    def caption_label(self, kind: str, text: str) -> dict:
        """캡션 문구. 번호 없는 프로파일은 표 <제목>, 그림 [제목]. 번호 있는 프로파일은 <표 1-3> 제목, [그림 1-3] 제목
        반환: open(번호 앞), num(번호, 없으면 None), close(번호 뒤), text(전체). 번호 캡션은 작성기가 mark_caption으로 표 목차와 그림 목차에 등록
        낱말과 괄호는 caption 라벨(hwpx_report.py LABEL_DEFAULTS)"""
        prefix = self.p.get("caption_prefix")
        cap = lib.label("caption.table" if kind == "TABLE" else "caption.figure")
        if prefix is None or self.caption_uncounted:   # (표 번호: 제외) 표는 번호 캡션 프로파일에서도 번호 없는 캡션
            label = f"{cap['open']}{text}{cap['close']}"
            return {"open": label, "num": None, "close": "", "text": label}
        self.cap_n[kind] = self.cap_n.get(kind, 0) + 1
        num = self.cap_n[kind]
        open_b, close_b = f"{cap['open']}{cap['label']} ", f"{cap['close']} "
        head = open_b + prefix.format(c=max(self.n["chapter"], 1))
        full = f"{head}{num}{close_b}{text}"
        return {"open": head, "num": num, "close": close_b + text, "text": full}

    def unify_table_widths(self, elems: list[Element]):
        """표 폭 지시를 열 폭으로 바꾼다. 지시는 원고의 `(폭: ...)` 줄이며 모델이 양식 반복 여부를 보고 정성적으로 지정한다.
        (폭: 그룹명) 같은 그룹명의 표는 그룹 전 행을 합쳐 1회 산정한 폭을 공유 (최대 필요폭 기준이므로 좁은 폭은 전파되지 않음)
        (폭: 15, 20, 25) 값 하나가 열 하나의 폭(표 폭 상한 대비 %). 값의 합계가 표 폭 (spec_col_widths)
        지시가 없는 표는 lib 규칙대로 표마다 산정. `--unify auto`일 때만 머리글 또는 첫 열 라벨이 같은 표를 자동 그룹으로 묶음
        Why 수동 우선: 어떤 표가 같은 양식인지는 문서 설계의 판단이며 기계 분류는 오인을 만든다."""
        tables = [e for e in elems if e.kind == "table" and e.data.get("rows")]
        report = self.width_report()
        groups: dict[tuple, list[Element]] = {}
        for e in tables:
            spec = e.data.get("width_spec")
            if not spec:
                continue
            parts = width_spec_values(spec)
            if parts:
                ncol = max(len(r) for r in e.data["rows"])
                widths = spec_col_widths(parts, ncol, self.table_max_w, table_title(e), report, e.data["rows"], e.data.get("fit"))
                if widths:
                    e.data["col_widths"] = widths
            else:
                groups.setdefault(("G", spec), []).append(e)
        if getattr(self, "unify_mode", "manual") == "auto":
            def header_key(e): return ("H", tuple(c.strip() for c in e.data["rows"][0]))
            def label_key(e): return ("L", len(e.data["rows"][0]), tuple(r[0].strip() for r in e.data["rows"] if r))
            from collections import Counter
            free = [e for e in tables if not e.data.get("width_spec")]
            hc, lc = Counter(header_key(e) for e in free), Counter(label_key(e) for e in free)
            for e in free:
                if hc[header_key(e)] >= 2:
                    groups.setdefault(header_key(e), []).append(e)
                elif lc[label_key(e)] >= 2:
                    groups.setdefault(label_key(e), []).append(e)
        for key, group in groups.items():
            # 열 수가 다른 표(Task 수가 다른 모듈 개요표 등)는 열 수가 같은 표끼리 묶어 통일
            by_ncol: dict[int, list] = {}
            for t in group:
                by_ncol.setdefault(len(t.data["rows"][0]), []).append(t)
            for sub in by_ncol.values():
                widths = lib.calc_col_widths([r for t in sub for r in t.data["rows"]], self.table_max_w)
                for t in sub:
                    t.data["col_widths"] = widths

    def width_report(self):
        """열 폭 WARN과 INFO 줄의 출력 함수. 열 폭은 산출 형식과 무관하므로 두 형식을 함께 산출하면 첫 형식에서만 출력"""
        return print if getattr(self, "report_widths", True) else (lambda *_: None)

    def report_table_widths(self, elems: list[Element]):
        """표 폭 지시가 있는 표와 셀이 접히는 표의 현재 폭과 줄바꿈 없는 폭을 INFO로 알린다 (표 폭 상한 대비 %).
        Why: 열 폭 값을 렌더링 PNG의 어림 대신 이 수치로 정하게 하여 필요 이상으로 넓힌 표를 줄인다.
        물리 분할한 표는 분할 전 표 전체의 열 폭을 공유하므로 조판 전에 표마다 1회 출력"""
        report = self.width_report()
        for e in elems:
            if e.kind != "table" or not e.data.get("rows"):
                continue
            rows, max_w = e.data["rows"], self.table_max_w
            widths = e.data.get("col_widths") or lib.calc_col_widths(rows, max_w)
            nowrap = lib.one_line_col_widths(rows)
            if e.data.get("width_spec") or any(w < n for w, n in zip(widths, nowrap)):
                report(f"INFO: 표 '{table_title(e)}' 표 폭 상한 대비 현재 폭 {pct_text([width_pct(sum(widths), max_w)])}% "
                       f"(열별 {pct_text([width_pct(w, max_w) for w in widths])}), "
                       f"줄바꿈 없는 폭 {pct_text([width_pct(sum(nowrap), max_w)])}% (열별 {pct_text([width_pct(w, max_w) for w in nowrap])})")

    def table(self, e: Element):
        """표 폭 지시와 장표 지시를 적용한 뒤 작성기의 표 기록을 호출"""
        forced = e.data.get("col_widths")
        original = lib.calc_col_widths
        if forced:
            lib.calc_col_widths = lambda rows, max_w: list(forced)  # 지시로 정한 폭(열 폭 값, 그룹 공통 폭)을 lib의 산정 대신 사용
        long_spec = e.data.get("long_spec")  # (장표: engine|split N) 지시: 행 수와 무관하게 이 표에만 장표 처리 적용
        saved_rows, saved_mode = lib.LONG_TABLE_ROWS, self.long_table_mode
        if long_spec:
            mode, chunk = long_spec
            self.long_table_mode = mode
            lib.LONG_TABLE_ROWS = 0 if mode == "engine" else (chunk or 12) + 1
        try:
            r = super().table(e)
        finally:
            lib.calc_col_widths = original
            lib.LONG_TABLE_ROWS, self.long_table_mode = saved_rows, saved_mode
        self.after_table(e)
        return r

    def image(self, e: Element):
        r = super().image(e)
        self.after_image(e)
        return r

    @staticmethod
    def special_cell(val: str) -> str | None:
        """셀 값이 ■ 하나뿐이면 추진일정표의 기간 셀. 글자 대신 채움으로 기간을 보이는 관행. 반환은 채움색"""
        return SCHEDULE_FILL if val.strip() == SCHEDULE_MARK else None

    def build(self, elems: list[Element], footnotes: dict, out: str):
        """요소 순회. 표와 그림 직후의 부기와 출처 줄은 블록 하단 행으로 붙이고 본문 뒤 출처 줄은 직전 문단의 각주로 옮김"""
        self.check_toc_styles()
        self.unify_table_widths(elems)   # 폭 그룹은 문서 전체의 표에서 산정. 구간 조판의 표 폭이 전체 조판과 같아짐
        frame = getattr(self, "part_frame", None)   # 구간 조판의 앞뒤 조건 (build --part, PartFrame). 전체 조판은 None
        if frame:
            elems = elems[frame.span[0]:frame.span[1]]
        self.report_table_widths(elems)
        self.last_para = None
        self._body_started = False   # 본문 첫 요소 기록 여부. 간지의 쪽 나눔 판단에 사용
        if frame and frame.lead:   # 구간 앞 안내 쪽. 구간의 첫 요소가 전체 문서와 같이 쪽 나눔 바로 뒤에 놓임
            self.n.update(frame.counters)
            self.para("body", frame.lead)
            self.pending_break = True
            self._body_started = True
        # 간지를 켜면 본문 첫 쪽이 1장 간지로 넘어가 제목 줄만 남은 쪽이 생김. 유저가 요청하지 않은 속표지이므로 생략. 문서 제목은 표지(--cover)가 담당
        if getattr(self, "doc_title", None) and not getattr(self, "divider", False) and not (frame and frame.lead):
            self.para("doc_title", self.doc_title)
            self._body_started = True
        skip = 0
        for idx, e in enumerate(elems):
            if skip:
                skip -= 1
                continue
            if e.kind in ("table", "image"):
                srcs, consumed = [], 0
                for nx in elems[idx + 1:]:
                    if nx.kind in ("note", "source"):  # 출처 줄은 그대로, 그 밖의 부기는 ※ 표지를 유지
                        text = lib.row_breaks(lib.source_text(inline_note_footnotes(nx.text, footnotes), self.source_layout))
                        srcs.append(text if nx.kind == "source" or lib.SOURCE_RE.match(text) else NOTE_PREFIX + text)
                    elif nx.kind == "unit" and e.kind == "table" and not e.data.get("unit"):
                        e.data["unit"] = nx.text
                    else:
                        break
                    consumed += 1
                e.data["sources"] = srcs
                skip = consumed
            if e.kind == "note" and lib.SOURCE_RE.match(e.text):
                e.kind = "source"   # 본문 뒤 `※ 출처:` 줄도 출처 줄. 본문 출처는 각주 원칙에 따라 `출처:` 줄과 같이 각주로 옮김
            self.notes.enter(e.kind, e.level)
            self.fit = e.data.get("fit")
            if e.kind == "source":   # 본문 뒤 출처 줄은 각주로 옮겨지므로 한 줄로 이음
                e.text = " ".join(e.text.split("\n"))
            if e.kind == "heading":
                self.heading(e.level, e.text)
                self.last_para = None   # 제목과 밴드 뒤 출처 줄이 앞 절 문단의 각주로 붙지 않게 연결을 끊음
            elif e.kind == "band":
                self.band(e)
                self.last_para = None
            elif e.kind == "summary":
                self.summary(e)
                self.last_para = None   # 상자 뒤 출처 줄이 상자 앞 문단의 각주로 붙지 않게 연결을 끊음
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                self.last_para = self.para(e.kind, e.text, footnotes)
            elif e.kind == "unit":
                self.para("unit", e.text)
            elif e.kind == "source":
                if self.last_para is not None:
                    self.add_footnote(self.last_para, lib.source_label(e.text)[1])   # 각주는 출처 표기(`출처:` 등) 없이 출처 문구만 담음. `[^n]` 각주와 문구가 같아 통합 대상이 됨
                else:
                    self.para("note", e.text, footnotes)
            elif e.kind == "table":
                self.table(e)
            elif e.kind == "image":
                self.image(e)
            elif e.kind == "pagebreak":
                self.pending_break = True
            if e.kind != "pagebreak":
                self._body_started = True
        self.fit = None
        if frame and frame.trail:   # 구간 뒤 안내 쪽. 구간의 마지막 요소 뒤에 전체 문서와 같이 쪽 나눔이 옴
            self.pending_break = True
            self.para("body", frame.trail)
        if self.toc or self.cover or self.letter:
            self._front_matter(self.cover)
        self.set_page_number(self.page_number)
        self.set_header(self.header_spec)
        self.save(out)


class ProposalBuilder(ProposalLayout, lib.Builder):
    """hwpx 작성기. 판단은 ProposalLayout, 기록은 python-hwpx"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cap_n = {"TABLE": 0, "PICTURE": 0}
        self.pending_caption = None   # 목차 등록을 기다리는 번호 캡션 (종류, caption_label 반환값, 개체)

    def _sized_char(self, height: int, bold: bool) -> str:
        """장 스타일 글꼴을 기준으로 크기와 굵기만 바꾼 charPr (헤더 위계, 밴드 글자)."""
        return self._cover_char(height, bold)

    def _border_fill(self, sides: list[str], fill: str | None = None) -> str:
        """lib의 테두리 정의에 hatchColor를 6자리로 정규화한다.
        Why: python-hwpx는 hatchColor를 8자리(#FF000000)로 쓰는데 한/글 저작 파일은 6자리만 쓴다. 채움색 오표시 예방."""
        bid = super()._border_fill(sides, fill)
        el = self.header.element.find(f".//{HH}borderFill[@id='{bid}']")
        if el is not None:
            HC = "{http://www.hancom.co.kr/hwpml/2011/core}"
            for wb in el.iter(f"{HC}winBrush"):
                if len(wb.get("hatchColor", "")) == 9:
                    wb.set("hatchColor", "#" + wb.get("hatchColor")[3:])
        return bid

    def attach_caption(self, holder, kind: str, text: str, side: str, width: int):
        """caption_prefix가 None이면 번호 없는 캡션 <제목>을 개체에 부착한다 (제안서 관행). 값이 있으면 lib의 자동번호 캡션."""
        label = self.caption_label(kind, text)
        if label["num"] is not None:
            self.pending_caption = (kind, label, holder)   # 목차 등록은 개체 기록이 끝난 뒤 (mark_pending_caption)
            return super().attach_caption(holder, kind, text, side, width)
        role = "table_title" if kind == "TABLE" else "fig_title"
        r = self.refs(role)
        # set_caption은 python-hwpx의 공개 이름 목록 밖의 메서드. 목록에 캡션을 만드는 다른 이름이 없어 유지
        cap = holder.set_caption("", side=side, width=width, gap=lib.CAPTION_GAP, char_pr_id_ref=r["char_pr_id_ref"])
        cp = cap.paragraphs[0]
        cp.element.set("paraPrIDRef", str(r["para_pr_id_ref"]))
        cp.element.set("styleIDRef", str(r["style"]))
        for run in [c for c in cp.element if c.tag == f"{HP}run"]:
            cp.element.remove(run)
        cp.add_run(label["text"], char_pr_id_ref=r["char_pr_id_ref"])

    def _band_char(self, height: int, color: str) -> str:
        """장 스타일 글꼴 기준으로 크기와 굵기와 글자색을 바꾼 charPr (밴드 전용. 흰 글자는 장 밴드)."""
        base = str(self.refs("chapter")["char_pr_id_ref"])

        def mod(e):
            e.set("height", str(height))
            e.set("textColor", color)
            if e.find(f"{HH}bold") is None:
                anchor = e.find(f"{HH}offset")
                e.insert(list(e).index(anchor) + 1, etree.Element(f"{HH}bold"))
        font = self.header.element.find(f".//{HH}charPr[@id='{base}']").find(f"{HH}fontRef").get("hangul")
        return self.header.ensure_char_property(
            predicate=lambda e: e.get("height") == str(height) and e.get("textColor") == color
            and e.find(f"{HH}fontRef").get("hangul") == font and e.find(f"{HH}bold") is not None,
            modifier=mod, base_char_pr_id=base).get("id")

    def heading_para(self, role: str, label: str, pt: int | None):
        p = self.para(role, label, no_heading=True)
        if pt:
            cp = self._fit_cp(self._sized_char(pt, True), self.fit)
            for run in p.element.iter(f"{HP}run"):
                run.set("charPrIDRef", cp)
        return p

    def chapter_started(self, p):
        if self.p.get("caption_prefix"):  # 장별 <표 N-1>부터 재시작
            p.add_number_restart(kind="TABLE", number=1)
            p.add_number_restart(kind="PICTURE", number=1)

    def band_emit(self, spec: dict):
        """1행 3칸 표를 밴드 위치 문단에 담음. Why 표: 문단 음영보다 표 셀 채움이 렌더러 간 표시가 일관됨"""
        self.gap()
        r = self._centered_refs(BAND_POS_ROLE)
        p = self.doc.add_paragraph("", **r)
        p.page_break = self._take_break()
        t = p.add_table(1, len(spec["cells"]), width=self.table_max_w)
        t.element.set("numberingType", "NONE")  # 밴드는 표 번호 집계에서 제외 (캡션 자동번호 오염 방지)
        t.set_column_widths(spec["widths"])
        ref = self.refs("band_cell")
        height = spec["height"]
        empty = self._band_fill(None, None)
        fills = [self._band_fill(fill, border) if (fill or border) or ci == 0 else empty
                 for ci, (_, _, _, _, fill, border) in enumerate(spec["cells"])]
        for ci, (text, pt, color, align, _, _) in enumerate(spec["cells"]):
            t.set_cell_text(0, ci, text)
            cell = t.cell(0, ci)
            cp = self._band_char(pt, color)
            for pe in cell.element.iter(f"{HP}p"):
                pe.set("paraPrIDRef", self._aligned_pp(str(ref["para_pr_id_ref"]), align))
                pe.set("styleIDRef", str(ref["style"]))
                for run in pe.iter(f"{HP}run"):
                    run.set("charPrIDRef", cp)
            cell.element.set("borderFillIDRef", fills[ci])
            cell.set_size(height=height)
            sub = cell.element.find(f"{HP}subList")
            if sub is not None:
                sub.set("vertAlign", "CENTER")
            if ci == 0:
                self.band_host = next(cell.element.iter(f"{HP}p"))   # 번호 칸 문단. 목차 책갈피를 여기에 두어 밴드를 옮기면 함께 이동
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(height))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        return p

    def summary_emit(self, spec: dict):
        """1행 1칸 표를 밴드 위치 문단에 담고 요약 줄마다 셀 문단 하나를 기록. 행 높이는 한/글이 내용에 맞춰 늘리므로 최소값만 둠"""
        self.gap()
        r = self._centered_refs(BAND_POS_ROLE)
        p = self.doc.add_paragraph("", **r)
        p.page_break = self._take_break()
        t = p.add_table(1, 1, width=spec["width"])
        t.element.set("numberingType", "NONE")  # 요약 상자는 표 번호 집계에서 제외 (캡션 자동번호 오염 방지)
        t.set_column_widths([spec["width"]])
        t.set_cell_text(0, 0, "\n".join(spec["lines"]), split_paragraphs=True)
        cell = t.cell(0, 0)
        ref = self.refs(spec["role"])
        pp = str(ref["para_pr_id_ref"])
        if spec["role"] not in (SUMMARY_ROLE, EMPHASIS_ROLE):   # 대신 쓰는 스타일의 글머리는 끔. 요약 줄 기호는 summary_spec이 본문 글자로 넣음
            pp = self._no_bullet_pp(pp)
        if spec.get("hang"):   # 강조 문장: 기호 뒤의 탭과 내어쓰기로 첫 줄의 문장과 둘째 줄을 같은 위치에서 시작
            pp = self._hanging_pp(pp, spec["hang"])
        cp = self._run_style(str(ref["char_pr_id_ref"]), bold=True)
        for pe, line, fit in zip(cell.element.iter(f"{HP}p"), spec["lines"], spec["fits"]):   # 조판 조정(장평, 자간, 줄 간격, 한 줄로 입력)은 요약 줄마다 적용
            line_pp, line_cp = self._fit_pp(pp, fit), self._fit_cp(cp, fit)
            if (fit or {}).get(lib.FIT_ONE_LINE):
                self._note_one_line(line, line_cp, spec["width"] - spec["margin"][0] - spec["margin"][1] - self._para_lead(line_pp, line_cp))
                line_pp = self._one_line_pp(line_pp)
            pe.set("paraPrIDRef", line_pp)
            pe.set("styleIDRef", str(ref["style"]))
            for run in pe.iter(f"{HP}run"):
                run.set("charPrIDRef", line_cp)
        cell.element.set("borderFillIDRef", self._band_fill(spec["fill"], spec["border"], spec["sides"]))
        cell.element.set("hasMargin", "1")  # cellMargin 값이 적용되려면 필요
        cm = cell.element.find(f"{HP}cellMargin")
        if cm is not None:
            for side, mv in zip(("left", "right", "top", "bottom"), spec["margin"]):
                cm.set(side, str(mv))
        height = lib.ROW_BASE_H * len(spec["lines"])
        cell.set_size(height=height)
        sub = cell.element.find(f"{HP}subList")
        if sub is not None:
            sub.set("vertAlign", "CENTER")
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(height))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        return p

    def divider_emit(self, spec: dict, new_page: bool):
        """간지 쪽: 빈 바탕글 줄 뒤에 간지 밴드. 이 쪽의 머리말, 꼬리말, 쪽번호는 감춤(한/글 감추기)"""
        body = self.refs("body")
        aligned = self.binding and new_page   # 제본용 쪽 맞춤: 새 쪽에서 시작하는 간지를 홀수 쪽에 둠
        if aligned:
            self.binding_chapter_start()
        first = None
        for i in range(DIVIDER_TOP_LINES):
            q = self.doc.add_paragraph("", **body)
            q.page_break = i == 0 and new_page
            first = first or q
        first.add_page_hiding(header=True, footer=True, page_num=True)
        if aligned:
            self.binding_anchor(first)
        return self.band_emit(spec)

    def binding_chapter_start(self):
        """제본용 쪽 맞춤: 앞 장이 홀수 쪽에서 끝나는 장 앞에 빈 쪽을 둠. 대상 장은 쪽 배치 조회가 정함"""
        if self._binding_blank(lib.BINDING_CHAPTER_KEY.format(n=self.n["chapter"])):
            self._blank_page()

    def binding_anchor(self, p):
        """장의 첫 문단(간지는 간지 쪽의 첫 문단)을 기록. 쪽 배치 조회가 이 문단의 쪽으로 빈 쪽의 자리를 정함"""
        self.binding_anchors[lib.BINDING_CHAPTER_KEY.format(n=self.n["chapter"])] = p.element

    def binding_divider_end(self):
        """제본용 쪽 맞춤: 간지 뒤의 짝수 쪽을 빈 쪽으로 둠. 간지는 한 쪽이므로 쪽 배치 조회 없이 항상 삽입"""
        self._blank_page()

    def _band_fill(self, fill: str | None, border: str | None, sides: list[str] | None = None) -> str:
        """밴드 칸과 요약 상자의 채움과 테두리. 테두리 색은 표 괘선과 별도로 지정한다. sides를 생략하면 네 변"""
        sides = (sides or ["top", "bottom", "left", "right"]) if border else []
        bid = str(self.doc.styles.ensure_border_fill(border_color=border or lib.BORDER_COLOR, border_width_mm=BAND_BORDER_W_MM,
                                                     active_borders=sides, fill_color=fill))
        el = self.header.element.find(f".//{HH}borderFill[@id='{bid}']")
        if el is not None:
            for side in ("left", "right", "top", "bottom"):
                b = el.find(f"{HH}{side}Border")
                if b is not None:
                    b.set("type", "SOLID" if side in sides else "NONE")
            HC = "{http://www.hancom.co.kr/hwpml/2011/core}"
            for wb in el.iter(f"{HC}winBrush"):
                if len(wb.get("hatchColor", "")) == 9:
                    wb.set("hatchColor", "#" + wb.get("hatchColor")[3:])
        return bid

    def mark_pending_caption(self):
        """번호 캡션이 붙은 표나 그림을 목차에 등록하고 책갈피를 개체 안에 둠
        Why 개체 기록 뒤: 셀 글자를 기록할 때 run을 다시 만들므로 그 전에 넣은 책갈피는 지워짐"""
        if self.pending_caption:
            kind, label, holder = self.pending_caption
            self.pending_caption = None
            self.mark_caption(kind, label, self.object_host(holder))

    def _last_tbl(self):
        tbls = list(self.doc.sections[-1].element.iter(f"{HP}tbl"))
        return tbls[-1] if tbls else None

    def after_table(self, e: Element):
        """■ 셀을 음영 셀로 바꾸고, 번호 캡션 프로파일의 캡션 없는 표와 (표 번호: 제외) 표는 번호 집계에서 뺌 (표 목차 번호와 한/글 자동번호 일치)"""
        self.mark_pending_caption()
        tbl = self._last_tbl()
        if tbl is None:
            return
        if (e.data.get("uncounted") or (self.p.get("caption_prefix") and not e.text)) and tbl.get("numberingType") == "TABLE":
            tbl.set("numberingType", "NONE")
        rows = e.data.get("rows") or []
        if not any(self.special_cell(c) for row in rows for c in row):
            return
        ncol = int(tbl.get("colCnt"))
        for tc in tbl.iter(f"{HP}tc"):
            texts = [t for t in tc.iter(f"{HP}t")]
            fill = self.special_cell("".join((t.text or "") for t in texts))
            if not fill:
                continue
            for t in texts:
                t.text = ""
            # Why: 음영 셀도 표 좌우 바깥선 규칙을 따라야 첫 열과 마지막 열에 세로선이 생기지 않음
            c0 = int(tc.find(f"{HP}cellAddr").get("colAddr"))
            c1 = c0 + int(tc.find(f"{HP}cellSpan").get("colSpan")) - 1
            tc.set("borderFillIDRef", self._border_fill(lib.edge_sides(c0, c1, ncol), fill))

    def after_image(self, e: Element):
        self.mark_pending_caption()
        tbl = self._last_tbl()
        if tbl is not None and self.p.get("caption_prefix") and not e.text and tbl.get("numberingType") == "PICTURE":
            tbl.set("numberingType", "NONE")

    def add_footnote(self, p, text: str, tail: bool = True):
        """구간 조판: 각주 번호 상호참조에 적는 번호를 전체 문서의 번호로 기록"""
        made = len(self.notes.handles)
        super().add_footnote(p, text, tail)
        frame = getattr(self, "part_frame", None)
        if frame and frame.notes and len(self.notes.handles) > made:   # 새 각주를 기록한 인용
            inst_id, _, suffix = self.notes.handles[len(self.notes.keys) - 1]
            self.notes.remember((inst_id, str(frame.notes + len(self.notes.handles)), suffix))

    def renumber_notes(self, start: int):
        """각주에 저장하는 번호를 start부터 문서 순서대로 다시 기록. 구간 조판 전용
        Why 저장 직전: python-hwpx가 각주를 추가할 때마다 앞 각주의 저장 번호를 1부터 다시 매김. 저장값을 그리는 렌더러가 전체 문서와 같은 자릿수로 조판"""
        for number, el in enumerate(self.doc.sections[-1].element.iter(f"{HP}footNote"), start):
            el.set("number", str(number))
            for auto in el.iter(f"{HP}autoNum"):
                auto.set("num", str(number))

    def save(self, out: str):
        frame = getattr(self, "part_frame", None)
        if frame and frame.notes:
            self.renumber_notes(frame.notes + 1)
        report = self.doc.validate()
        issues = getattr(report, "issues", [])
        if issues:
            print(f"WARN: 스키마 검증 이슈 {len(issues)}건")
            for it in list(issues)[:5]:
                print("   ", it)
        self.note_positions = self.find_note_positions()
        self.binding_positions = self.find_binding_positions()
        self.doc.save(os.path.abspath(out))
        self.doc.close()


class ProposalDocxBuilder(ProposalLayout, docx_lib.DocxBuilder):
    """docx 작성기. 판단은 ProposalLayout, 기록은 docx_report.DocxBuilder"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cap_n = {"TABLE": 0, "PICTURE": 0}

    def save(self, out: str):
        frame = getattr(self, "part_frame", None)
        if frame and frame.notes:   # 구간 조판: 각주 번호를 전체 문서의 번호에서 시작
            sect = self.doc.sections[0]._sectPr
            references = (docx_lib.qn("w:headerReference"), docx_lib.qn("w:footerReference"))
            start = docx_lib._w("footnotePr")
            start.append(docx_lib._w("numStart", val=frame.notes + 1))
            sect.insert(sum(child.tag in references for child in sect), start)
        super().save(out)


LETTER_KEYS = ("title", "to", "body", "date", "org", "rep", "people")   # 제출문 파일의 키. to와 body는 필수
LETTER_PERSON_KEYS = ("role", "name", "rank")                           # people 항목의 키. name은 필수


def load_letter(path: str) -> dict:
    """제출문 파일(JSON)을 읽어 조판에 넘길 값으로 정리. 형식 오류는 모아서 ERROR로 중단
    title: 제목(생략하면 라벨의 제목, 빈 문자열이면 제목 줄 생략), to: 수신인, body: 제출 문장(문자열 또는 문단 목록),
    date: 일자, org: 제출 기관, rep: 제출 기관 대표자의 직위와 성명, people: 참여 인력 목록(role 구분, name 성명, rank 직급). 연구책임자를 첫 항목에 둠"""
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        sys.exit(f"ERROR: 제출문 파일을 읽지 못함 {path} ({ex})")
    if not isinstance(data, dict):
        sys.exit(f"ERROR: 제출문 파일은 JSON 객체 필요 {path}")
    errors = [f"모르는 키 '{k}' (쓸 수 있는 키: {', '.join(LETTER_KEYS)})" for k in data if k not in LETTER_KEYS]
    body = data.get("body")
    body = [body] if isinstance(body, str) else body
    if not (isinstance(body, list) and body and all(isinstance(line, str) and line.strip() for line in body)):
        errors.append("body: 제출 문장을 문자열 또는 문자열 목록으로 지정")
    if not (isinstance(data.get("to"), str) and data["to"].strip()):
        errors.append("to: 수신인을 문자열로 지정")
    errors += [f"{k}: 문자열 필요" for k in ("title", "date", "org", "rep") if not isinstance(data.get(k, ""), str)]
    people = data.get("people", [])
    if not isinstance(people, list):
        errors.append("people: 목록 필요")
        people = []
    for no, person in enumerate(people, 1):
        if not isinstance(person, dict) or any(not isinstance(v, str) for v in person.values()):
            errors.append(f"people {no}번째: 문자열 값을 가진 JSON 객체 필요")
            continue
        errors += [f"people {no}번째: 모르는 키 '{k}' (쓸 수 있는 키: {', '.join(LETTER_PERSON_KEYS)})"
                   for k in person if k not in LETTER_PERSON_KEYS]
        if not person.get("name", "").strip():
            errors.append(f"people {no}번째: name(성명) 필요")
    if errors:
        sys.exit(f"ERROR: 제출문 파일 형식 오류 {path}\n  " + "\n  ".join(errors))
    return {**data, "body": body, "people": people}


def load_state(work: str) -> dict:
    path = os.path.join(work, F_STATE)
    if os.path.exists(path):
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    return {"created": datetime.now().isoformat(timespec="seconds"), "stages": {}, "checks": {}, "files": {}}


def save_state(work: str, st: dict):
    st["updated"] = datetime.now().isoformat(timespec="seconds")
    pathlib.Path(os.path.join(work, F_STATE)).write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def record(work: str, key: str, passed: bool, detail: dict):
    st = load_state(work)
    st["checks"][key] = {"pass": passed, "at": datetime.now().isoformat(timespec="seconds"), **detail}
    save_state(work, st)


LABELS_NONE = "none"   # --labels none: 작업폴더 state.json에 기록된 라벨 파일 해제


def use_labels(work: str | None, opt: str | None) -> str | None:
    """라벨 파일을 적용. --labels 값은 작업폴더 state.json에 기록하고, 값이 없으면 기록된 파일을 씀. none은 기록 해제
    Why 기록: check(원고 표기 인식)와 build(문서 라벨)가 같은 라벨로 원고를 읽어야 점검과 조판이 어긋나지 않음"""
    path = None
    if opt and opt != LABELS_NONE:
        path = os.path.abspath(opt)
        if not os.path.exists(path):
            sys.exit(f"ERROR: 라벨 파일 없음 {opt}")
    if work:
        st = load_state(work)
        if opt == LABELS_NONE and "labels" in st:
            st.pop("labels")
            save_state(work, st)
        elif path and st.get("labels") != path:
            st["labels"] = path
            save_state(work, st)
        elif not opt:
            path = st.get("labels")
            if path and not os.path.exists(path):
                sys.exit(f"ERROR: state.json에 기록된 라벨 파일 없음 {path}. --labels 경로로 다시 지정하거나 --labels none으로 해제")
    if path:
        changed = lib.load_labels(path)
        print(f"라벨: {path} (덮어쓴 키 {len(changed)}개)")
    return path


def manuscript_kind(path: str) -> str:
    """순번 접두를 뗀 파일명. 첫 글자가 점검 유형(3, 5 오리지널. 4, 6 공통)"""
    return ORDER_PREFIX_RE.sub("", os.path.basename(path))


def manuscript_files(work: str, prefix: str = "") -> list[str]:
    """합본 순서는 전체 파일명 순. prefix는 순번 접두를 뗀 이름에 적용"""
    files = sorted(glob.glob(os.path.join(work, D_MANUSCRIPT, "*.md")))
    return [f for f in files if manuscript_kind(f).startswith(prefix)]


def legacy_module_table(work: str) -> str | None:
    found = [f for f in manuscript_files(work) if manuscript_kind(f).endswith(MODULE_TABLE_SUFFIX)]
    return found[0] if found else None


def module_table_path(work: str) -> str:
    root = os.path.join(work, F_MODULE_TABLE)
    return root if os.path.exists(root) else (legacy_module_table(work) or root)


def caption_start(line: str) -> bool:
    """줄이 표 캡션 표기(<표> 제목)로 시작하는지. 표기 낱말은 notation.table 라벨 (기본 표에 라벨 파일의 추가 표기)"""
    st = line.strip()
    return any(st.startswith(f"<{t}>") for t in lib.label("notation.table"))


def module_table_block(work: str) -> str:
    """02_모듈총괄표.md에서 캡션(<표>)부터 표의 마지막 행까지를 꺼낸다. 캡션과 표 사이의 (장표: ), (폭: ) 지시 줄을 포함한다."""
    lines = pathlib.Path(os.path.join(work, F_MODULE_TABLE)).read_text(encoding="utf-8").split("\n")
    rows = [i for i, ln in enumerate(lines) if ln.strip().startswith("|")]
    if not rows:
        sys.exit(f"ERROR: {F_MODULE_TABLE}에 표가 없음")
    caps = [i for i, ln in enumerate(lines[:rows[0]]) if caption_start(ln)]
    return "\n".join(lines[(caps[-1] if caps else rows[0]):rows[-1] + 1])


def expand_module_table(work: str, text: str) -> tuple[str, int]:
    """원고의 삽입 지시 줄을 표로 바꾼다. 반환은 (바꾼 본문, 바꾼 횟수)"""
    out, count = [], 0
    for ln in text.split("\n"):
        if INSERT_MODULE_RE.match(ln.strip()):
            out += ["", module_table_block(work), ""]
            count += 1
        else:
            out.append(ln)
    return "\n".join(out), count


# ═══════════════════════════════════════════════════════════════════════
# 기본 스켈레톤 생성 (설정부 1의 SKELETON_* 정의를 python-hwpx 빈 새 문서에 적용)
# ═══════════════════════════════════════════════════════════════════════
SK_HC = "{http://www.hancom.co.kr/hwpml/2011/core}"


class SkeletonBaseError(Exception):
    """python-hwpx의 빈 새 문서가 없거나 구조가 예상과 다를 때 발생"""


def _skeleton_base_path() -> str:
    import hwpx
    return os.path.join(os.path.dirname(hwpx.__file__), "data", "Skeleton.hwpx")


def _sk_container(head, tag):
    el = head.find(f".//{HH}{tag}")
    if el is None:
        raise SkeletonBaseError(f"header.xml에 {tag} 없음")
    return el


def _sk_renumber(container):
    container.set("itemCnt", str(len(container)))


def _sk_set_fonts(head):
    """모든 언어의 글꼴 목록을 본문(0)과 제목(1) 두 글꼴로 교체. 기본 스타일(바탕글, 각주 등)은 본문 글꼴"""
    for ff in head.iter(f"{HH}fontface"):
        for f, face in zip(ff.findall(f"{HH}font"), (SKELETON_FONT_BODY, SKELETON_FONT_HEAD)):
            f.set("face", face)
            ti = f.find(f"{HH}typeInfo")
            if ti is not None:
                ti.set("familyType", "FCAT_GOTHIC")
    for cp in head.iter(f"{HH}charPr"):
        ref = cp.find(f"{HH}fontRef")
        for k in list(ref.attrib):
            ref.set(k, "0")


def _sk_add_char(head, template, font_id, pt, bold) -> str:
    cps = _sk_container(head, "charProperties")
    el = copy.deepcopy(template)
    el.set("id", str(len(cps)))
    el.set("height", str(int(round(pt * 100))))
    el.set("textColor", SKELETON_TEXT_COLOR)
    ref = el.find(f"{HH}fontRef")
    for k in list(ref.attrib):
        ref.set(k, str(font_id))
    for b in el.findall(f"{HH}bold"):
        el.remove(b)
    if bold:
        el.insert(list(el).index(el.find(f"{HH}offset")) + 1, etree.Element(f"{HH}bold"))
    cps.append(el)
    _sk_renumber(cps)
    return el.get("id")


def _sk_add_bullet(head, char) -> str:
    bullets = head.find(f".//{HH}bullets")
    if bullets is None:  # 빈 새 문서에는 글머리 목록이 없으므로 번호 목록 뒤에 만든다
        bullets = etree.Element(f"{HH}bullets", itemCnt="0")
        _sk_container(head, "numberings").addnext(bullets)
    el = etree.SubElement(bullets, f"{HH}bullet", id=str(len(bullets) + 1), char=char, useImage="0")
    etree.SubElement(el, f"{HH}paraHead", level="0", align="LEFT", useInstWidth="0", autoIndent="1",
                     widthAdjust="0", textOffsetType=SKELETON_BULLET_OFFSET_TYPE, textOffset=SKELETON_BULLET_OFFSET,
                     numFormat="DIGIT", charPrIDRef="4294967295", checkable="0")
    _sk_renumber(bullets)
    return el.get("id")


def _sk_add_toc_tab(head) -> str:
    """목차 문단의 오른쪽 정렬 점선 탭. 한/글이 쪽번호를 오른쪽 끝에 맞추는 기준"""
    tabs = _sk_container(head, "tabProperties")
    tp = etree.SubElement(tabs, f"{HH}tabPr", id=str(len(tabs)), autoTabLeft="0", autoTabRight="0")
    sw = etree.SubElement(tp, f"{HP}switch")
    case = etree.SubElement(sw, f"{HP}case")
    case.set(f"{HP}required-namespace", "http://www.hancom.co.kr/hwpml/2016/HwpUnitChar")
    etree.SubElement(case, f"{HH}tabItem", pos=str(SKELETON_TOC_TAB_POS), type="RIGHT", leader="DOT", unit="HWPUNIT")
    default = etree.SubElement(sw, f"{HP}default")
    etree.SubElement(default, f"{HH}tabItem", pos=str(SKELETON_TOC_TAB_POS * 2), type="RIGHT", leader="DOT")
    _sk_renumber(tabs)
    return tp.get("id")


def _sk_add_para(head, template, align, left, indent, prev, nxt, ls, bullet_id, keep, widow, tab_id=None) -> str:
    pps = _sk_container(head, "paraProperties")
    el = copy.deepcopy(template)
    el.set("id", str(len(pps)))
    if tab_id is not None:
        el.set("tabPrIDRef", tab_id)
    el.find(f"{HH}align").set("horizontal", align)
    hd = el.find(f"{HH}heading")
    hd.set("type", "BULLET" if bullet_id else "NONE")
    hd.set("idRef", bullet_id or "0")
    hd.set("level", "0")
    bs = el.find(f"{HH}breakSetting")
    bs.set("breakNonLatinWord", "KEEP_WORD")  # 어절 단위 줄바꿈
    bs.set("keepWithNext", str(keep))
    bs.set("widowOrphan", str(widow))
    for m in el.iter(f"{HH}margin"):
        for tag, val in (("intent", indent), ("left", left), ("prev", prev), ("next", nxt)):
            m.find(f"{SK_HC}{tag}").set("value", str(val))
    for s in el.iter(f"{HH}lineSpacing"):
        s.set("value", str(ls))
    pps.append(el)
    _sk_renumber(pps)
    return el.get("id")


def _sk_add_style(head, name, pp, cp):
    styles = _sk_container(head, "styles")
    sid = str(len(styles))
    etree.SubElement(styles, f"{HH}style", id=sid, type="PARA", name=name, engName="", paraPrIDRef=pp,
                     charPrIDRef=cp, nextStyleIDRef=sid, langID="1042", lockForm="0")
    _sk_renumber(styles)


def _sk_build_header(xml: bytes, styles: list) -> bytes:
    head = etree.fromstring(xml)
    _sk_set_fonts(head)
    char_tpl = head.find(f".//{HH}charPr[@id='0']")
    para_tpl = head.find(f".//{HH}paraPr[@id='0']")
    if char_tpl is None or para_tpl is None:
        raise SkeletonBaseError("header.xml에 id 0 글자 모양 또는 문단 모양 없음")
    char_tpl, para_tpl = copy.deepcopy(char_tpl), copy.deepcopy(para_tpl)
    toc_tab = _sk_add_toc_tab(head)
    for name, role, font, pt, bold, align, left, indent, prev, nxt, ls, bkey, keep, widow in styles:
        cp = _sk_add_char(head, char_tpl, 1 if font == "head" else 0, pt, bold)
        bullet_id = _sk_add_bullet(head, SKELETON_GLYPHS[bkey]) if bkey else None
        pp = _sk_add_para(head, para_tpl, align, left, indent, prev, nxt, ls, bullet_id, keep, widow,
                          toc_tab if role.startswith("toc_") else None)
        _sk_add_style(head, name, pp, cp)
    _sk_apply_base_styles(head)
    _sk_order_styles(head, styles)
    return etree.tostring(head, xml_declaration=True, encoding="UTF-8", standalone=True)


def _sk_order_styles(head, style_rows: list):
    """양식 스타일을 스타일 목록의 앞자리로 옮기고 스타일 번호를 목록 순서로 다시 부여. 단축키 역할의 스타일, 나머지 양식 스타일, 빈 새 문서의 기본 스타일 순
    Why 번호 재부여: 한/글은 스타일을 번호가 아닌 목록 안의 자리로 찾으므로 번호와 자리를 일치시킴"""
    styles = _sk_container(head, "styles")
    names = [name for role in SKELETON_SHORTCUT_ROLES for name, r, *_ in style_rows if r == role]
    names += [name for name, *_ in style_rows if name not in names]   # 나머지 양식 스타일은 정의 순서로 단축키 역할 뒤에 배치
    front = [styles.find(f"{HH}style[@name='{name}']") for name in names]
    rest = [st for st in styles if st not in front]
    ordered = rest[:SKELETON_SHORTCUT_KEEP] + front + rest[SKELETON_SHORTCUT_KEEP:]
    new_id = {st.get("id"): str(place) for place, st in enumerate(ordered)}
    for st in ordered:
        styles.append(st)   # lxml의 append는 이미 있는 자식을 끝으로 옮기므로 순서대로 호출하면 목록이 재배열됨
        st.set("id", new_id[st.get("id")])
        st.set("nextStyleIDRef", new_id[st.get("nextStyleIDRef")])


def _sk_apply_base_styles(head):
    """빈 새 문서의 기본 스타일(바탕글, 쪽 번호, 머리말, 각주)을 설정부 값으로 맞춤. 값이 같으면 XML은 그대로"""
    for name, _role, _font, pt, bold, align, left, indent, prev, nxt, ls, _b, keep, widow in SKELETON_BASE_STYLES:
        st = head.find(f".//{HH}style[@name='{name}']")
        if st is None:
            raise SkeletonBaseError(f"header.xml에 기본 스타일 {name} 없음")
        cp = head.find(f".//{HH}charPr[@id='{st.get('charPrIDRef')}']")
        pp = head.find(f".//{HH}paraPr[@id='{st.get('paraPrIDRef')}']")
        cp.set("height", str(int(round(pt * 100))))
        cp.set("textColor", SKELETON_TEXT_COLOR)
        for b in cp.findall(f"{HH}bold"):
            cp.remove(b)
        if bold:
            cp.insert(list(cp).index(cp.find(f"{HH}offset")) + 1, etree.Element(f"{HH}bold"))
        pp.find(f"{HH}align").set("horizontal", align)
        bs = pp.find(f"{HH}breakSetting")
        bs.set("keepWithNext", str(keep))
        bs.set("widowOrphan", str(widow))
        for m in pp.iter(f"{HH}margin"):
            # hp:switch의 default 분기는 구형 단위(HWPUNIT의 2배)로 기록. 한/글 저작 파일과 같은 방식
            scale = 2 if m.getparent().tag == f"{HP}default" else 1
            for tag, val in (("intent", indent), ("left", left), ("prev", prev), ("next", nxt)):
                m.find(f"{SK_HC}{tag}").set("value", str(val * scale))
        for sp in pp.iter(f"{HH}lineSpacing"):
            sp.set("value", str(ls))


def _sk_build_section(xml: bytes) -> bytes:
    s = xml.decode("utf-8")
    m = re.search(r"<hp:margin [^>]*/>", s)
    if m is None:
        raise SkeletonBaseError("section0.xml에 쪽 여백 요소 없음")
    new = ('<hp:margin header="{header}" footer="{footer}" gutter="0" left="{left}" right="{right}" '
           'top="{top}" bottom="{bottom}"/>').format(**SKELETON_PAGE_MARGIN)
    s = s.replace(m.group(0), new, 1)
    pm = re.search(r'<hp:pagePr [^>]*>', s)
    if pm is None:
        raise SkeletonBaseError("section0.xml에 쪽 크기 요소 없음")
    # 빈 새 문서의 문단이 자리를 유지하는 앞쪽 기본 스타일만 참조해야 스타일 순서 변경 뒤에도 같은 스타일을 가리킴
    if any(int(ref) >= SKELETON_SHORTCUT_KEEP for ref in re.findall(r'styleIDRef="(\d+)"', s)):
        raise SkeletonBaseError("section0.xml 문단이 자리를 유지하는 기본 스타일 밖의 스타일을 참조")
    sized = re.sub(r'width="\d+"', f'width="{SKELETON_PAGE_SIZE[0]}"', pm.group(0))
    sized = re.sub(r'height="\d+"', f'height="{SKELETON_PAGE_SIZE[1]}"', sized)
    s = s.replace(pm.group(0), sized, 1)
    # 첫 문단의 줄 배치 캐시(horzsize)는 빈 새 문서의 기본 여백(좌우 30mm) 기준 값으로 남아 있음
    # 한/글 저작 파일처럼 캐시를 실제 본문 폭과 일치시켜 여백 설정과 캐시가 어긋나지 않게 함
    text_width = SKELETON_PAGE_SIZE[0] - SKELETON_PAGE_MARGIN["left"] - SKELETON_PAGE_MARGIN["right"]
    s = re.sub(r'(<hp:lineseg [^>]*?horzsize=")\d+(")', rf'\g<1>{text_width}\g<2>', s)
    return s.encode("utf-8")


def default_skeleton_path(base_dir: str) -> str:
    return os.path.join(base_dir, D_TEMPLATE, F_SKELETON)


def write_default_skeleton(base_dir: str, profile: dict, keep_next: bool = True, widow: bool = False) -> str:
    """기본 스켈레톤을 base_dir/_양식/에 생성하고 경로를 반환. 호출마다 같은 내용으로 다시 씀. keep_next와 widow는 문단 나눔 설정 (build --keep-next, --widow-orphan)
    Why 매번 재생성: 스킬을 갱신해도 작업폴더의 양식이 설정부와 어긋나지 않게 함. 양식 변경은 설정부 수정이나 build --skeleton"""
    base = _skeleton_base_path()
    if not os.path.exists(base):
        sys.exit(f"ERROR: python-hwpx 빈 새 문서 없음 {base}. python-hwpx 설치 상태와 버전 확인 (`pip install {lib.HWPX_VERIFIED_PIP_SPEC}`로 동작 확인 버전 재설치)")
    out = default_skeleton_path(base_dir)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    try:
        with zipfile.ZipFile(base) as zin, zipfile.ZipFile(tmp, "w") as zout:
            for n in zin.namelist():
                d = zin.read(n)
                if n == "Contents/header.xml":
                    d = _sk_build_header(d, with_break_options(profile_styles(profile), keep_next, widow))
                elif n == "Contents/section0.xml":
                    d = _sk_build_section(d)
                elif n == "Contents/content.hpf":
                    d = lib.clear_author_metadata(d.decode("utf-8")).encode("utf-8")
                elif n == "Preview/PrvText.txt":
                    d = b""
                method = zipfile.ZIP_STORED if n == "mimetype" else zipfile.ZIP_DEFLATED
                zout.writestr(n, d, compress_type=method)
    # 구조 변경의 유형: 필수 요소 부재(SkeletonBaseError, AttributeError), 부품 누락(KeyError), 순서 불일치(ValueError), XML 손상
    except (SkeletonBaseError, AttributeError, KeyError, ValueError, etree.XMLSyntaxError) as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        sys.exit(f"ERROR: 기본 스켈레톤 생성 실패 ({e}). python-hwpx 빈 새 문서의 구조 변경 추정 (`pip install {lib.HWPX_VERIFIED_PIP_SPEC}`로 동작 확인 버전 재설치)")
    os.replace(tmp, out)
    return out


def cmd_init(a):
    work = a.work
    kind = a.kind
    st = load_state(work)
    if st.get("kind") and st["kind"] != kind:
        sys.exit(f"ERROR: 이 작업폴더의 산출 유형은 {st['kind']}. 유형을 바꾸려면 새 작업폴더에서 init")
    os.makedirs(os.path.join(work, D_MANUSCRIPT), exist_ok=True)
    os.makedirs(os.path.join(work, D_DELIVER), exist_ok=True)
    made = []
    if kind == "proposal":  # 제안전략서, 회사자료, 공통 파트 템플릿은 제안서 전용
        for src, dst in (("strategy.md", F_STRATEGY), ("company.md", F_COMPANY)):
            target = os.path.join(work, dst)
            if not os.path.exists(target):
                shutil.copy(os.path.join(ASSET_DIR, src), target)
                made.append(dst)
        for dst, src in COMMON_TEMPLATES.items():
            target = os.path.join(work, D_MANUSCRIPT, dst)
            if not os.path.exists(target):
                shutil.copy(os.path.join(ASSET_DIR, "common", src), target)
                made.append(f"{D_MANUSCRIPT}/{dst}")
    elif kind in DESIGN_TEMPLATES:  # 보고서의 진단서, 기획서의 기획 설계, 연구개발계획서의 과제설계서
        src, dst = DESIGN_TEMPLATES[kind]
        target = os.path.join(work, dst)
        if not os.path.exists(target):
            shutil.copy(os.path.join(ASSET_DIR, src), target)
            made.append(dst)
    made.append(os.path.relpath(write_default_skeleton(work, PROFILES[KINDS[kind]["profile"]]), work))
    st = load_state(work)
    st["kind"] = kind
    st["stages"]["init"] = datetime.now().isoformat(timespec="seconds")
    save_state(work, st)
    print(f"OK: {work} ({kind}) 생성 파일 {made}")
    if kind == "proposal":
        print("다음: `selftest`로 렌더 경로 PASS 확인 후 `rfp` 실행과 착수 질의. 00_제안전략서.md와 회사자료.md의 [확인] 항목은 유저 답변으로 채움")
    else:
        print(f"다음: `selftest`로 렌더 경로 PASS 확인 후 {KIND_GUIDES[kind]}의 절차로 진행")


# ═══════════════════════════════════════════════════════════════════════
# 5. RFP 변환: 원문 텍스트와 빈 표 템플릿 (추출은 모델이 수행)
# ═══════════════════════════════════════════════════════════════════════
MERGE_UP = "^"      # 원고 표기와 같은 병합 표지: 위 셀과 세로 병합
MERGE_LEFT = "<"    # 왼쪽 셀과 가로 병합


def _hwpx_paragraph_lines(p) -> list[str]:
    """문단 1개를 글자 줄과 표 줄로 변환. 표는 문단 안의 run에 들어 있으므로 글자 순서대로 끊어서 배출"""
    out, buf = [], []
    for run in p.findall(f"{HP}run"):
        for child in run:
            tag = etree.QName(child).localname
            if tag == "t":
                buf.append("".join(child.itertext()))
            elif tag == "tbl":
                if "".join(buf).strip():
                    out.append("".join(buf).strip())
                buf = []
                out += [""] + _hwpx_table_lines(child) + [""]
            else:  # 글상자 등 하위 문단을 가진 개체는 그 문단을 이어서 배출
                for sub in child.iter(f"{HP}subList"):
                    for sp in sub.findall(f"{HP}p"):
                        out += _hwpx_paragraph_lines(sp)
    if "".join(buf).strip():
        out.append("".join(buf).strip())
    return out


def _hwpx_cell_text(tc) -> str:
    """셀의 문단을 <br>로 이음. 셀 안의 표는 글자만 이어 붙임(표 안 표는 마크다운 표로 표현 불가)"""
    parts = []
    for sub in tc.findall(f"{HP}subList"):
        for sp in sub.findall(f"{HP}p"):
            text = " ".join(line for line in _hwpx_paragraph_lines(sp) if line and not line.startswith("|"))
            nested = [" ".join(t.itertext()).strip() for t in sp.iter(f"{HP}tbl")]
            parts.append(" ".join([text] + [n for n in nested if n]).strip())
    return "<br>".join(x for x in parts if x).replace("|", "/")


def _hwpx_table_lines(tbl) -> list[str]:
    """셀 주소와 병합 범위로 격자를 채우고 병합된 칸을 ^와 <로 표시. python-hwpx-automation의 Markdown 변환은 병합된 칸을 빈칸으로 내어 배점의 병합 범위를 알 수 없음"""
    rows, cols = int(tbl.get("rowCnt", "0")), int(tbl.get("colCnt", "0"))
    if not rows or not cols:
        return []
    grid = [["" for _ in range(cols)] for _ in range(rows)]
    for tr in tbl.findall(f"{HP}tr"):
        for tc in tr.findall(f"{HP}tc"):
            addr, span = tc.find(f"{HP}cellAddr"), tc.find(f"{HP}cellSpan")
            r, c = int(addr.get("rowAddr")), int(addr.get("colAddr"))
            rs = int(span.get("rowSpan", "1")) if span is not None else 1
            cs = int(span.get("colSpan", "1")) if span is not None else 1
            if r >= rows or c >= cols:
                continue
            grid[r][c] = _hwpx_cell_text(tc)
            for rr in range(r, min(r + rs, rows)):
                for cc in range(c, min(c + cs, cols)):
                    if (rr, cc) != (r, c):
                        grid[rr][cc] = MERGE_LEFT if rr == r else MERGE_UP
    if all(cell in ("", MERGE_UP, MERGE_LEFT) for row in grid for cell in row):
        return []  # 쪽 배치용 빈 표는 원문 정보가 없어 생략
    lines = ["| " + " | ".join(grid[0]) + " |", "|" + "---|" * cols]
    return lines + ["| " + " | ".join(row) + " |" for row in grid[1:]]


def hwpx_to_markdown(path: str) -> str:
    with zipfile.ZipFile(path) as z:
        names = sorted((n for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n)),
                       key=lambda n: int(re.search(r"\d+", os.path.basename(n)).group()))
        lines = []
        for n in names:
            root = etree.fromstring(z.read(n))
            for p in root.findall(f"{HP}p"):
                lines += _hwpx_paragraph_lines(p)
    return "\n".join(lines)


def read_document(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".hwpx":
        return hwpx_to_markdown(path)
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            sys.exit("ERROR: pdftotext 부재. poppler(pdftotext) 설치 후 재실행")
        return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
    if ext == ".docx":
        import docx
        d = docx.Document(path)
        out = [p.text for p in d.paragraphs]
        for t in d.tables:
            rows = [[c.text.strip().replace("\n", " ") for c in r.cells] for r in t.rows]
            if rows:
                out.append("| " + " | ".join(rows[0]) + " |")
                out.append("|" + "---|" * len(rows[0]))
                out.extend("| " + " | ".join(r) + " |" for r in rows[1:])
        return "\n".join(out)
    if ext in (".md", ".txt"):
        return pathlib.Path(path).read_text(encoding="utf-8")
    sys.exit(f"ERROR: 지원하지 않는 입력 형식 {ext} (hwpx, pdf, docx, md)")


REQ_TABLE_HEADER = ["번호", "상위 항목", "요구항목 원문", "배치 섹션", "비고"]
SCORE_TABLE_HEADER = ["평가항목", "세부평가항목", "평가기준 원문", "배점", "결정 섹션"]
# 요구항목표의 배치 섹션 열에 기입할 값의 안내 (유형별 대조 원천. 기획보고서는 rfp 점검 대상 밖)
RFP_PLACE_GUIDE = {"proposal": "02_섹션대장.md의 섹션 ID",
                   "report": "02_스토리라인.md 목차 설계 표의 절 번호(예시로 2.1)",
                   "rnd": f"{F_RND_DESIGN} 절 구성 표의 절 번호(예시로 2-1)"}
# 연구개발계획서의 요구항목표와 배점표 안내. 이관 규칙의 원천은 references/rnd-plan.md 공고 해부 절
RND_REQ_HEAD = "- 01_RFP원문.md와 공고 자료(공고문, 지정 서식의 작성요령)를 읽고 요구사항의 최하위 항목을 행 단위로 원문 그대로 이관. 요약과 재서술 금지"
RND_REQ_GUIDE = "- 이관 대상은 RFP의 목표, 연구내용, 성과지표, 특기사항의 최하위 항목과 지정 서식 작성요령의 지시 문장"
RND_SCORE_TABLE_HEADER = ["평가항목", "세부 평가항목 또는 평가표 문항", "평가기준 원문", "배점", "답하는 절"]
RND_SCORE_GUIDE = ["- 공고문, RFP, 평가표의 선정평가 평가항목과 배점을 원문 그대로 이관. 배점 열은 숫자만. 배점을 밝히지 않은 공고는 배점 열을 비우고 평가항목의 순서를 유지",
                   f"- 답하는 절 열에 {F_RND_DESIGN} 절 구성 표의 절 번호를 기입 (복수는 쉼표)"]
RND_SECTION_KEY = "절 이름"   # 과제설계서 절 구성 표에만 있는 머리글 낱말. 이 표의 첫 열(절 번호)이 요구항목 배치의 대조 원천


def _md_table(header: list[str], rows: list[list[str]]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return out


def cmd_rfp(a):
    """RFP를 텍스트로 변환하고 빈 표 템플릿을 배치한다.
    Why: RFP의 절 구성, 글머리, 표 사용 여부가 발주처마다 달라 정규식 추출은 표형 RFP에서 0건, PDF에서 줄 분절을 낸다.
    요구항목과 배점은 모델이 01_RFP원문.md를 읽고 표에 원문 그대로 옮겨 적는다. 후속 명령(ledger, check rfp)은 표만 읽는다."""
    work = a.work
    if not os.path.isfile(a.input):
        sys.exit(f"ERROR: RFP 파일 없음: {a.input}")
    os.makedirs(work, exist_ok=True)
    text = read_document(a.input)

    head = ["# RFP 원문", f"- 입력 파일 {os.path.basename(a.input)}", f"- 변환 문자 수 {len(text)}",
            f"- 표의 `{MERGE_UP}`는 위 셀, `{MERGE_LEFT}`는 왼쪽 셀과 병합된 칸", "", "## 원문 전체", "", text]
    pathlib.Path(os.path.join(work, F_RFP_TEXT)).write_text("\n".join(head), encoding="utf-8")

    kind = load_state(work).get("kind") or "proposal"
    place = RFP_PLACE_GUIDE.get(kind, RFP_PLACE_GUIDE["report"])
    req = ["# 요구항목 전수 추출표",
           RND_REQ_HEAD if kind == "rnd" else
           "- 01_RFP원문.md의 과업 내용(세부 수행내용, 과업 범위) 절을 읽고 최하위 항목을 행 단위로 원문 그대로 이관. 요약과 재서술 금지",
           "- 상위 항목 열에는 그 항목이 속한 상위 제목(예: 1. 현황 분석 > 가. 정책 동향)을 기입. 배치 섹션 판단의 근거",
           f"- 배치 섹션 열에 {place}를 기입 (복수는 쉼표). 전 행 기입 후 `check rfp`",
           "- 원문의 표 안 항목도 행으로 이관. 셀 안의 `|`는 `/`로 치환. 원문 표의 `^`는 위 셀, `<`는 왼쪽 셀과 병합된 칸",
           *([RND_REQ_GUIDE] if kind == "rnd" else []), "",
           *_md_table(REQ_TABLE_HEADER, [["R1", "", "", "", ""]])]
    pathlib.Path(os.path.join(work, F_REQ)).write_text("\n".join(req) + "\n", encoding="utf-8")

    sc = ["# 배점표",
          "- 01_RFP원문.md의 제안서 평가 절(평가항목, 배점, 평가기준)을 읽고 세부평가항목 단위로 전개표를 채움. 배점 열은 숫자만",
          "- 결정 섹션은 그 점수를 읽고 매기는 섹션 ID (복수는 쉼표, 균등 분할). 정량 항목(신용등급 등 별지 서식)은 `정량`",
          "- 사업 기본조건(사업명, 기간, 예산, 참가자격, 제출기한)과 작성 규정(모호 표현 금지, 계량화, 분량 상한, 참조표, 약어)은 원문에서 확인하여 00_제안전략서.md에 기입", "",
          "## 전개표", "", *_md_table(SCORE_TABLE_HEADER, [["", "", "", "", ""]])]
    if kind == "proposal":  # ledger가 읽는 배점표는 제안서 전용. 보고서의 배치 섹션은 절 번호
        pathlib.Path(os.path.join(work, F_SCORE)).write_text("\n".join(sc) + "\n", encoding="utf-8")
    elif kind == "rnd":  # 연구개발계획서의 배점표는 선정평가 항목의 원문 보관용. 절별 귀속 배점은 과제설계서에서 정리
        rnd_sc = ["# 배점표", *RND_SCORE_GUIDE, "", "## 전개표", "", *_md_table(RND_SCORE_TABLE_HEADER, [["", "", "", "", ""]])]
        pathlib.Path(os.path.join(work, F_SCORE)).write_text("\n".join(rnd_sc) + "\n", encoding="utf-8")

    st = load_state(work)
    st["stages"]["rfp"] = datetime.now().isoformat(timespec="seconds")
    st["files"]["rfp"] = os.path.abspath(a.input)
    save_state(work, st)
    if kind == "proposal":
        print(f"OK: {F_RFP_TEXT} ({len(text)}자), {F_REQ}와 {F_SCORE} 빈 표 배치")
        print("다음: 01_RFP원문.md를 읽고 01_요구항목표.md와 01_배점표.md 전개표를 채운 뒤 `ledger`")
    elif kind == "rnd":
        print(f"OK: {F_RFP_TEXT} ({len(text)}자), {F_REQ}와 {F_SCORE} 빈 표 배치")
        print(f"다음: 01_RFP원문.md와 공고 자료를 읽고 두 표와 {F_RND_DESIGN}의 요건 표를 작성 ({KIND_GUIDES['rnd']} 공고 해부 절)")
    else:
        print(f"OK: {F_RFP_TEXT} ({len(text)}자), {F_REQ} 빈 표 배치")
        print("다음: 01_RFP원문.md를 읽고 01_요구항목표.md를 채움. 배치 섹션 열은 2단계 목차의 절 번호")


# ═══════════════════════════════════════════════════════════════════════
# 5-1. 발표자료 입력: pptx와 pdf를 PDF 기준본으로 통일하여 원문을 변환 (본체는 deck_source.py)
# ═══════════════════════════════════════════════════════════════════════
def cmd_deck(a):
    """발표자료를 RFP와 같은 방식으로 다룸. 본문은 파일로 변환. 추출과 판단은 원문 전문을 읽은 모델이 수행"""
    import deck_source
    work = a.work
    os.makedirs(work, exist_ok=True)
    deck_source.parse(a.input, os.path.join(work, D_DECK), allow_garbled=a.allow_garbled)
    st = load_state(work)
    st["stages"]["deck"] = datetime.now().isoformat(timespec="seconds")
    st["files"]["deck"] = os.path.abspath(a.input)
    save_state(work, st)
    deck_source.say(f"다음: {D_DECK}/원문.md 전문 읽기 (01_RFP원문.md와 같은 방식). 도식은 {D_DECK}/sheets의 축소판 모음에서 확인")


def cmd_figure(a):
    import deck_source
    out_dir = os.path.join(a.work, D_DECK)
    if a.grid:
        deck_source.grid(out_dir, a.page)
    else:
        deck_source.figure(out_dir, a.page, a.crop, a.name, not a.no_trim, a.pdf)


# ═══════════════════════════════════════════════════════════════════════
# 6. 섹션대장
# ═══════════════════════════════════════════════════════════════════════
def parse_table_rows(md: str, header_key: str) -> list[list[str]]:
    """header_key를 포함한 파이프 표의 데이터 행을 반환 (구분선 제외)."""
    lines = md.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip().startswith("|") and header_key in ln:
            rows = []
            for ln2 in lines[i + 1:]:
                if not ln2.strip().startswith("|"):
                    break
                if TABLE_SEP_RE.match(ln2.strip()):
                    continue
                rows.append([c.strip() for c in ln2.strip().strip("|").split("|")])
            return rows
    return []


def score_by_section(work: str) -> tuple[dict[str, float], int]:
    rows = parse_table_rows(pathlib.Path(os.path.join(work, F_SCORE)).read_text(encoding="utf-8"), "결정 섹션")
    totals: dict[str, float] = {}
    n = 0
    for r in rows:
        if len(r) < 5 or not r[3].strip():
            continue
        try:
            pts = float(re.sub(r"[^\d.]", "", r[3]))
        except ValueError:
            continue
        ids = [x.strip() for x in re.split(r"[,，/]", r[4]) if x.strip()]
        if not ids:
            continue
        n += 1
        for sid in ids:
            totals[sid] = totals.get(sid, 0) + pts / len(ids)
    return totals, n


def section_sort_key(sid: str) -> tuple:
    """Ⅱ-1, Ⅲ-2 같은 섹션 ID를 장 번호와 절 번호 순으로 정렬."""
    m = re.match(r"([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]|[IVX]+|\d+)[-.]?(\d+)?", sid)
    if not m:
        return (99, 0, sid)
    ch = m.group(1)
    ci = ROMAN.index(ch) + 1 if ch in ROMAN else (["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"].index(ch) + 1
                                                  if ch in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X") else int(ch))
    return (ci, int(m.group(2) or 0), sid)


def cmd_ledger(a):
    work = a.work
    totals, n = score_by_section(work)
    path = os.path.join(work, F_LEDGER)
    st = load_state(work)
    existing = parse_table_rows(pathlib.Path(path).read_text(encoding="utf-8"), "섹션ID") if os.path.exists(path) else []
    by_id = {r[0]: r for r in existing if r and r[0]}
    ids = sorted(dict.fromkeys(list(by_id) + [k for k in totals if k != "정량"]), key=section_sort_key)
    out = ["# 섹션대장", f"- 배점표 전개 행 {n}건 집계. 통제배점은 결정 섹션 열에서 자동 산정, 유형은 오리지널 또는 공통",
           "- 원고파일은 원고/ 아래 파일명. 상태는 check 결과에서 갱신", "",
           "| 섹션ID | 섹션명 | 유형 | 통제배점 | 원고파일 | 상태 |", "|---|---|---|---|---|---|"]
    for sid in ids:
        r = by_id.get(sid, [sid, "", "", "", "", ""]) + [""] * 6
        pts = totals.get(sid)
        pts_s = f"{pts:g}" if pts is not None else r[3]
        status = []
        for key, val in st.get("checks", {}).items():
            if key.startswith("density:") and r[4] and r[4] in key:
                status.append("밀도 " + ("PASS" if val["pass"] else "FAIL"))
        out.append(f"| {sid} | {r[1]} | {r[2]} | {pts_s} | {r[4]} | {' '.join(status) or r[5]} |")
    unassigned = "정량 " + f"{totals['정량']:g}점" if "정량" in totals else ""
    pathlib.Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")
    st["stages"]["ledger"] = datetime.now().isoformat(timespec="seconds")
    save_state(work, st)
    print(f"OK: {F_LEDGER} 섹션 {len(ids)}개, 배점 합계 {sum(totals.values()):g}점 {unassigned}")
    if not existing:
        print("다음: 섹션명, 유형, 원고파일 열을 채운 뒤 다시 `ledger` (통제배점은 자동 유지)")


# ═══════════════════════════════════════════════════════════════════════
# 7. 점검 (check)
# ═══════════════════════════════════════════════════════════════════════
def _print_result(name: str, passed: bool, fails: list[str], warns: list[str] | None = None):
    print(f"[{name}] {'PASS' if passed else 'FAIL'}")
    for f in fails[:40]:
        print("   FAIL", f)
    if len(fails) > 40:
        print(f"   ... 외 {len(fails) - 40}건")
    for w in (warns or [])[:20]:
        print("   WARN", w)


OUT_OF_SCOPE = "범위 외"   # 사전진단보고서의 산출 범위 밖 요구항목 표기 (report.md 절차 절)
SECTION_NO_RE = re.compile(r"\d+\.\d+")


def rfp_place_ids(work: str) -> tuple[set[str], str, str]:
    """배치 섹션 열의 대조 원천. 제안서는 섹션대장의 섹션 ID, 사전진단보고서는 스토리라인 목차 설계 표의 절 번호, 연구개발계획서는 과제설계서 절 구성 표의 절 번호
    반환: (유효 값 집합, 원천 이름, 원천 부재 시 안내 문구)"""
    kind = load_state(work).get("kind") or "proposal"
    if kind == "report":
        path = os.path.join(work, F_STORYLINE)
        rows = parse_table_rows(pathlib.Path(path).read_text(encoding="utf-8"), "작성 방식") if os.path.exists(path) else []
        ids = {m.group() for r in rows if len(r) > 1 for m in SECTION_NO_RE.finditer(r[1])}
        return ids, "스토리라인 목차 설계 표", f"{F_STORYLINE} 목차 설계 표의 절 번호 부재."
    if kind == "rnd":   # 번호 표기는 서식마다 다르므로 형식을 검사하지 않고 표에 기입한 표기를 그대로 대조
        path = os.path.join(work, F_RND_DESIGN)
        rows = parse_table_rows(pathlib.Path(path).read_text(encoding="utf-8"), RND_SECTION_KEY) if os.path.exists(path) else []
        ids = {r[0] for r in rows if r and r[0] and "[확인]" not in r[0]}
        return ids, "과제설계서 절 구성 표", f"{F_RND_DESIGN} 절 구성 표의 절 번호 부재."
    path = os.path.join(work, F_LEDGER)
    ledger = parse_table_rows(pathlib.Path(path).read_text(encoding="utf-8"), "섹션ID") if os.path.exists(path) else []
    return {r[0] for r in ledger if r and r[0]}, "섹션대장", f"{F_LEDGER} 부재(2단계 ledger 전)."


def check_rfp(work: str) -> tuple[bool, list[str], list[str]]:
    if not os.path.exists(os.path.join(work, F_REQ)):
        return False, [f"{F_REQ} 부재. `rfp` 명령 미실행"], []
    rows = parse_table_rows(pathlib.Path(os.path.join(work, F_REQ)).read_text(encoding="utf-8"), "요구항목 원문")
    ids, source, missing = rfp_place_ids(work)
    fails, warns = [], []
    if not ids:
        warns.append(f"{missing} 배치 섹션 값의 대조 생략. 해당 파일 작성 후 재실행")
    for r in rows:
        if len(r) < 4 or not r[0]:
            continue
        if not r[3].strip():
            fails.append(f"{r[0]} 배치 섹션 미기입: {r[2][:40]}")
            continue
        for sid in re.split(r"[,，/]", r[3]):
            sid = sid.strip()
            if sid and ids and sid not in ids and sid != OUT_OF_SCOPE:
                fails.append(f"{r[0]} 배치 섹션 '{sid}'이 {source}에 없음")
    if not rows:
        fails.append("요구항목표에 행이 없음")
    return not fails, fails, warns


def _segments(lines: list[str]) -> list[tuple[str, list[str]]]:
    """Task 또는 Step 밴드 단위로 원고를 분할. Task 구간은 다음 Task, Module 밴드, 장절 제목(#) 앞에서 끝남.
    Why: 구간을 다음 Task에서만 끊으면 마지막 Task 뒤의 항이나 다음 Module 도입부가 그 Task에 합산되어 오판이 생김"""
    segs: list[tuple[str, list[str]]] = []
    cur_name, cur = None, []
    for ln in lines:
        s = ln.strip()
        m = TASK_BAND_RE.match(s)
        if m or re.match(r"#{1,6}\s", s):
            if cur_name is not None:
                segs.append((cur_name, cur))
            is_task = m is not None and m.group(1).lower() != "module"
            cur_name, cur = (s[:40] if is_task else None), []
        else:
            cur.append(ln)
    if cur_name is not None:
        segs.append((cur_name, cur))
    return segs


def check_density(path: str) -> tuple[bool, list[str], list[str]]:
    lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    fails, warns = [], []
    elems, _ = parse_for_check(path)
    for msg in lint(elems):
        if "□ 단독" in msg:
            fails.append(msg)
        elif "HITL" not in msg:
            warns.append(msg)
    segs = _segments(lines)
    for name, body in segs:
        text = "\n".join(body)
        miss = []
        if "(목적)" not in text:
            miss.append("(목적) 서술")
        # Why: 원본에서 채택한 그림도 Task의 근거 블록으로 인정 (check volume과 같은 기준)
        if not any(ln.strip().startswith(("|", "![")) for ln in body):
            miss.append("표 또는 그림 (분석 중심 Task는 분석 방법에 맞는 채움본, 도출 중심 Task는 기준표나 시안)")
        if "산출물" not in text:
            miss.append("(산출물) 서술")
        if not QUANTITY_RE.search(text) and not CONCRETE_MARK_RE.search(text):  # 수치 또는 대상·자료·방법·기준의 특정
            miss.append("구체성 근거 (규모 수치 또는 대상·자료·방법·기준·절차 서술)")
        n_num = len(QUANTITY_RE.findall("\n".join(mask_citations(body))))   # 인용한 문헌 제목의 차수와 연차('제5차')는 Task의 수치 표기가 아님
        if n_num > QUANTITY_MANY:
            warns.append(f"{name}: 수치 표기 {n_num}개. 셀 수 없는 업무에 수치를 붙였는지 확인")
        if miss:
            fails.append(f"{name}: {', '.join(miss)} 누락")
    if not segs and not any(ln.strip().startswith("|") for ln in lines):
        warns.append("표가 없는 원고. 근거 표 1개 이상 권장")
    return not fails, fails, warns


# 핵심 워딩 사전의 원천: (설계 파일, 사전 표의 머리글 낱말). 제안서는 제안전략서, 연구개발계획서는 과제설계서
WORDING_SOURCES = ((F_STRATEGY, "RFP 용어"), (F_RND_DESIGN, "공고 용어"))
APPROVAL_LINE_RE = re.compile(r"^\s*[-+*]\s*\(승인\)\s*(.*)$", re.M)   # 설계 파일 상단의 승인 줄


def design_approved(path: str) -> bool:
    """설계 파일의 (승인) 줄에 승인 기록이 있는지 반환. 확인 표지가 남은 줄은 미승인"""
    if not os.path.exists(path):
        return False
    m = APPROVAL_LINE_RE.search(pathlib.Path(path).read_text(encoding="utf-8"))
    return bool(m and m.group(1).strip() and "[확인]" not in m.group(1))


def _strategy_wording(work: str) -> tuple[list[list[str]], list[str]]:
    """핵심 워딩 사전의 행과 금지 표현 목록. 사전을 둔 설계 파일이 없는 작업폴더는 빈 목록"""
    source = next(((os.path.join(work, name), key) for name, key in WORDING_SOURCES
                   if os.path.exists(os.path.join(work, name))), None)
    if source is None:
        return [], []
    md = pathlib.Path(source[0]).read_text(encoding="utf-8")
    terms = parse_table_rows(md, source[1])
    forbidden = []
    m = re.search(r"^#+\s*금지 표현.*?$(.*?)(?=^#+\s|\Z)", md, re.S | re.M)
    if m:
        forbidden = [re.sub(r"^\s*[-+*]\s*", "", ln).strip() for ln in m.group(1).splitlines() if re.match(r"^\s*[-+*]\s+\S", ln)]
    return terms, forbidden


# 요구사항 고유번호의 원고 표기 점검
# Why: 평가위원은 고유번호로 요구사항의 반영 여부를 확인하므로 해당 절에 없는 고유번호는 요구사항의 누락으로 읽힘
REQ_ID_RE = re.compile(r"^[A-Za-z가-힣]{2,}[-_]\d+")   # 분류 약어나 분류명, 구분 기호, 번호로 구성한 고유번호(SFR-001, 기능-01)
REQ_ROW_ID_RE = re.compile(r"^[A-Z]\d+$")              # 설계 파일의 행 식별 표기(R1, W2). 원고에 표기하지 않는 번호
REQ_DETAIL_SUFFIX_RE = re.compile(r"^(.+\d)-\d+$")     # 세부내용 행의 일련번호(SFR-001-1). 일련번호 앞부분이 고유번호
REQ_NAME_SEP = ">"                                     # 상위 항목 열의 경로 구분(분류 > 명칭). 마지막 경로가 요구사항 명칭
REQ_LABEL = "(요구사항)"
REQ_ID_ABSENT_LABEL = "요구사항 고유번호 '{rid}' 원고 출현 0회 (요구항목표의 고유번호는 요구사항 명칭과 함께 원고에 표기)"
REQ_ID_SECTION_LABEL = "요구사항 고유번호 '{rid}'가 배치 섹션({sec})의 원고에 없음 (조견표 등 다른 원고의 표기만으로는 해당 절의 서술로 읽히지 않음. 배치 섹션의 (요구사항) 라벨에 명칭과 함께 표기)"
REQ_ROW_ID_LABEL = "행 식별 표기 '{rid}'가 (요구사항) 라벨에 표기됨 (설계 파일용 번호. RFP의 과업 항목 이름으로 표기) {where}"
REQ_NAME_LABEL = "요구사항 고유번호 '{rid}'와 명칭 '{name}'이 같은 줄에 표기된 위치 없음 (고유번호는 요구사항 명칭과 함께 표기)"
REQ_NAME_WARN_MAX = 5   # 명칭 병기 경고의 출력 상한. 초과분은 건수로 요약


def _requirement_id_findings(work: str, texts: dict[str, str]) -> tuple[list[str], list[str]]:
    """요구항목표의 요구사항 고유번호가 원고에 바르게 표기되었는지 점검. 반환은 (FAIL 목록, WARN 목록)
    FAIL: 배치 섹션의 원고에 없는 고유번호, (요구사항) 라벨에 표기된 행 식별 표기. WARN: 명칭과 같은 줄에 표기된 위치가 없는 고유번호
    세부내용 행(SFR-001-1)은 고유번호(SFR-001)로 합침. 섹션대장에 원고파일이 없는 섹션은 원고 전체의 출현만 점검"""
    req = os.path.join(work, F_REQ)
    if not os.path.exists(req):
        return [], []
    placed: dict[str, set[str]] = {}
    names: dict[str, str] = {}
    row_ids: list[str] = []
    for r in parse_table_rows(pathlib.Path(req).read_text(encoding="utf-8"), "요구항목 원문"):
        if len(r) < 4 or OUT_OF_SCOPE in r[3]:
            continue
        if REQ_ROW_ID_RE.match(r[0]):
            row_ids.append(r[0])
        if not REQ_ID_RE.match(r[0]):
            continue
        detail = REQ_DETAIL_SUFFIX_RE.match(r[0])
        rid = detail.group(1) if detail else r[0]
        placed.setdefault(rid, set()).update(x.strip() for x in re.split(r"[,，/]", r[3]) if x.strip())
        if REQ_NAME_SEP in r[1]:
            names.setdefault(rid, r[1].rsplit(REQ_NAME_SEP, 1)[1].strip())
    ledger = os.path.join(work, F_LEDGER)
    rows = parse_table_rows(pathlib.Path(ledger).read_text(encoding="utf-8"), "섹션ID") if os.path.exists(ledger) else []
    sec_files = {r[0]: [os.path.basename(x.strip()) for x in re.split(r"[,，]", r[4]) if x.strip()] for r in rows if len(r) > 4 and r[0]}
    lines = [(name, i, ln) for name, text in texts.items() for i, ln in enumerate(text.splitlines(), 1)]
    fails, name_warns = [], []
    for rid, sections in placed.items():
        pat = re.compile(rf"(?<![A-Za-z0-9]){re.escape(rid)}(?![0-9])")
        hits = [(name, ln) for name, _, ln in lines if pat.search(ln)]
        found = {name for name, _ in hits}
        if not found:
            fails.append(REQ_ID_ABSENT_LABEL.format(rid=rid))
            continue
        wanted = {f for s in sections for f in sec_files.get(s, [])}
        if wanted and not any(w in name for w in wanted for name in found):
            fails.append(REQ_ID_SECTION_LABEL.format(rid=rid, sec=", ".join(sorted(sections))))
        if names.get(rid) and not any(names[rid] in ln for _, ln in hits):
            name_warns.append(REQ_NAME_LABEL.format(rid=rid, name=names[rid]))
    if row_ids:
        row_pat = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(x) for x in dict.fromkeys(row_ids)) + r")(?![0-9A-Za-z-])")
        for name, i, ln in lines:
            if REQ_LABEL in ln and (m := row_pat.search(ln)):
                fails.append(REQ_ROW_ID_LABEL.format(rid=m.group(1), where=f"{name}:{i}"))
    if len(name_warns) > REQ_NAME_WARN_MAX:
        name_warns = name_warns[:REQ_NAME_WARN_MAX] + [f"명칭과 같은 줄에 표기된 위치가 없는 요구사항 고유번호 외 {len(name_warns) - REQ_NAME_WARN_MAX}건"]
    return fails, name_warns


def check_wording(work: str) -> tuple[bool, list[str], list[str], list[str]]:
    """반환은 (결과, FAIL 목록, 화면용 WARN 목록, 기록용 WARN 목록). 화면용은 문장 경고를 라벨마다 SENTENCE_WARN_SHOWN건과 나머지 건수로 요약하고 기록용은 전체 위치를 수록
    Why 기록용 분리: 요약한 목록으로는 조치할 위치를 알 수 없어 문장 경고의 전량 확인이 불가"""
    terms, forbidden = _strategy_wording(work)
    # 대응 섹션 열의 섹션 ID는 섹션대장의 원고파일로 바꿔 범위를 정함. 파일명 조각을 적은 경우는 그대로 대조
    ledger = os.path.join(work, F_LEDGER)
    sec_files = {r[0]: os.path.basename(r[4]) for r in parse_table_rows(pathlib.Path(ledger).read_text(encoding="utf-8"), "섹션ID")
                 if len(r) > 4 and r[0] and r[4]} if os.path.exists(ledger) else {}
    files = manuscript_files(work)
    texts = {os.path.basename(f): pathlib.Path(f).read_text(encoding="utf-8") for f in files}
    fails, warns = [], []
    if not files:
        return False, ["원고/ 에 파일이 없음"], [], []
    for r in terms:
        if len(r) < 2 or not r[0] or r[0].startswith("["):
            continue
        rfp_term, use_term = r[0], (r[1] or r[0])
        sec = r[2] if len(r) > 2 else ""
        wanted = {sec_files.get(x.strip(), x.strip()) for x in re.split(r"[,，/]", sec) if x.strip()}
        scope = {k: v for k, v in texts.items() if not wanted or any(w in k for w in wanted)} or texts
        hits = sum(v.count(use_term) for v in scope.values())
        if hits == 0:
            fails.append(f"워딩 '{use_term}' (RFP '{rfp_term}') 출현 0회 (범위 {sec or '전체'})")
        variants = {k for k, v in texts.items() if rfp_term != use_term and rfp_term in v}
        if variants:
            warns.append(f"RFP 원표기 '{rfp_term}'와 제안서 표기 '{use_term}' 혼용: {sorted(variants)}")
    if work_kind(work) == "proposal":   # 고유번호 표기는 제안서의 요건. 보고서와 계획서는 요구사항 번호를 본문에 표기하지 않음
        id_fails, id_warns = _requirement_id_findings(work, texts)
        fails += id_fails
        warns += id_warns
    raw_lines = {k: v.splitlines() for k, v in texts.items()}
    cite_starts = {k: citation_starts(v) for k, v in raw_lines.items()}
    # 인용한 문헌의 표기는 금지 표현과 문장 경고의 대상이 아니므로 인용 항목을 대체 문자로 치환한 줄로 점검
    cited_lines = {k: [mask_citation_entries(raw, start) for raw, start in zip(v, cite_starts[k])] for k, v in raw_lines.items()}
    for term in dict.fromkeys(FORBIDDEN_DEFAULT + forbidden):
        if not term:
            continue
        for k, lines in cited_lines.items():
            for i, (ln, start) in enumerate(zip(lines, cite_starts[k]), 1):
                if term in ln:
                    fails.append(f"금지 표현 '{term}' {k}:{i}{citation_hint(start)}")
    record_warns = list(warns)
    for pat, label in SENTENCE_WARN:
        found = []
        in_citation = label in CITATION_CHECKED   # 인용 항목에도 적용하는 경고는 치환하지 않은 원문 줄로 점검
        for k, lines in raw_lines.items():
            for i, (raw, cited, start) in enumerate(zip(lines, cited_lines[k], cite_starts[k]), 1):
                if raw.strip().startswith("|") or raw.strip().startswith(">"):
                    continue
                if re.search(pat, raw if in_citation else cited):
                    found.append(f"{label} {k}:{i} {raw.strip()[:50]}{'' if in_citation else citation_hint(start)}")
        warns += found[:SENTENCE_WARN_SHOWN]
        if len(found) > SENTENCE_WARN_SHOWN:
            warns.append(f"{label} 외 {len(found) - SENTENCE_WARN_SHOWN}건")
        record_warns += found
    return not fails, fails, warns, record_warns


def check_residual(work: str) -> tuple[bool, list[str], list[str]]:
    """사전진단보고서와 기획보고서의 [확인] 잔여 위치. 결과에는 반영하지 않고 5단계 유저 질의 목록으로 씀"""
    warns = []
    for f in manuscript_files(work):
        for i, ln in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if "[확인" in ln:
                warns.append(f"[확인] 잔여 {os.path.basename(f)}:{i} {ln.strip()[:60]} (납품 전 유저 질의로 해소)")
    return True, [], warns


MANUAL_HEADING = "## 수동 기록"   # 05_점검기록.md에서 check all 재실행 시 보존하는 절


def write_check_report(work: str, auto_lines: list[str]):
    """자동 점검 결과를 다시 쓰되 수동 기록 절 이하는 보존. 자체 검토, 렌더링 검수, 재량 조정 기록이 재실행으로 지워지지 않게 함"""
    path = os.path.join(work, F_REPORT)
    old = pathlib.Path(path).read_text(encoding="utf-8") if os.path.exists(path) else ""
    i = old.find(MANUAL_HEADING)
    manual = old[i:] if i >= 0 else f"{MANUAL_HEADING}\n\n- 자체 검토, 렌더링 검수, 재량 조정 기록. check all을 다시 실행해도 이 절 이하는 보존\n"
    pathlib.Path(path).write_text("\n".join(auto_lines).rstrip() + "\n\n" + manual, encoding="utf-8")


# 원고 파일별 자체 검토 기록 (사전진단보고서, 기획보고서). 수동 기록 절의 `- (검토) 파일명: 발견한 결함과 수정 내용` 줄
# Why: 문서 전체를 한 번에 보는 검토는 분량이 큰 문서에서 파일별 결함을 확인하기 어려움. 파일 단위 검토의 기록을 check all과 build의 조건에 반영
REVIEW_KINDS = ("report", "plan")
REVIEW_LINE_RE = re.compile(r"^\s*[-+*]\s*\(검토\)\s*(.+?\.md)\s*(?:[:：]|$)", re.M)
REVIEW_ABSENT_LABEL = ("검토 기록 없음 {name} (파일을 다시 읽고 삭제 테스트, 작성자 주어 확인, 명칭 확인을 수행한 뒤 "
                       "{report}의 `{heading}` 절 아래에 `- (검토) {name}: 발견한 결함과 수정 내용` 줄을 기록)")


def check_review(work: str) -> tuple[bool, list[str], list[str]]:
    """원고 파일마다 수동 기록 절에 검토 기록 줄이 있는지 점검. 기록은 파일명으로 식별
    기록 이후의 원고 수정은 판별하지 않음 (재검토 기준은 SKILL.md 점검 절)"""
    path = os.path.join(work, F_REPORT)
    text = pathlib.Path(path).read_text(encoding="utf-8") if os.path.exists(path) else ""
    i = text.find(MANUAL_HEADING)
    manual = text[i:] if i >= 0 else ""
    reviewed = {os.path.basename(m.group(1).strip().strip("`")) for m in REVIEW_LINE_RE.finditer(manual)}
    fails = [REVIEW_ABSENT_LABEL.format(name=os.path.basename(f), report=F_REPORT, heading=MANUAL_HEADING)
             for f in manuscript_files(work) if os.path.basename(f) not in reviewed]
    return not fails, fails, []


def manuscript_hash(work: str) -> str:
    """check all이 점검한 원고의 지문. build가 점검 이후의 원고 수정을 감지하는 기준. 모듈총괄표는 build가 원고에 삽입하므로 포함"""
    import hashlib
    h = hashlib.sha256()
    for f in manuscript_files(work) + [p for p in [module_table_path(work)] if os.path.exists(p)]:
        h.update(os.path.basename(f).encode("utf-8"))
        h.update(pathlib.Path(f).read_bytes())
    labels = load_state(work).get("labels")
    if labels and os.path.exists(labels):  # 라벨 파일은 원고 표기 인식을 바꾸므로 지문에 포함. 기록이 없으면 종전 지문과 같음
        h.update(b"labels")
        h.update(pathlib.Path(labels).read_bytes())
    return h.hexdigest()


def check_fill(work: str) -> tuple[bool, list[str], list[str]]:
    fails, warns = [], []
    for f in [x for pre in PREFIX_FILL for x in manuscript_files(work, pre)]:
        name = os.path.basename(f)
        for i, ln in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if "[확인" in ln:
                fails.append(f"치환 잔여 {name}:{i} {ln.strip()[:60]}")
        rows = parse_table_rows(pathlib.Path(f).read_text(encoding="utf-8"), "참여율")
        if rows:
            hdr_line = next(ln for ln in pathlib.Path(f).read_text(encoding="utf-8").split("\n") if "참여율" in ln and ln.strip().startswith("|"))
            cols = [c.strip() for c in hdr_line.strip().strip("|").split("|")]
            ci = next(i for i, c in enumerate(cols) if "참여율" in c)
            total = 0.0
            for r in rows:
                if len(r) > ci and re.search(r"\d", r[ci]):
                    v = float(re.sub(r"[^\d.]", "", r[ci]) or 0)
                    total += v
                    if v > 100:
                        fails.append(f"참여율 100% 초과 {name}: {r[0]} {v:g}%")
            warns.append(f"{name} 참여율 합계 {total:g}% (인월 산정과 대조)")
    # 오리지널 파트의 [확인]은 작성 중 임시 표지. 결과는 바꾸지 않고 잔여 위치만 알려 납품 전 유저 질의에 사용
    for f in [x for pre in PREFIX_ORIGINAL for x in manuscript_files(work, pre)]:
        name = os.path.basename(f)
        for i, ln in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if "[확인" in ln:
                warns.append(f"오리지널 파트 [확인] 잔여 {name}:{i} {ln.strip()[:60]} (납품 전 유저 질의로 해소)")
    return not fails, fails, warns


# 화이트리스트를 고정하는 유형과 미고정 안내. 고정 조건은 _whitelist_ready
WHITELIST_PENDING = {
    "proposal": "화이트리스트 미고정 (모듈총괄표 부재 또는 핵심 워딩 사전에 [확인] 잔여). 2단계 완료 후 첫 check tone에서 고정",
    "rnd": "화이트리스트 미고정 (과제설계서 미승인 또는 핵심 워딩 사전에 [확인] 잔여). 과제설계서 승인 후 첫 check tone에서 고정",
}
ACRONYM_RE = re.compile(r"[A-Z][A-Z0-9&]+")   # 영문 대문자 약어(RFP, ISP)는 짧아도 화이트리스트에 넣음. 한글 짧은 명사는 다른 점검을 가리므로 제외


def _whitelist_terms(work: str) -> list[str]:
    """핵심 워딩 사전(제안서, 연구개발계획서)이나 진단서 RFP 용어 표(사전진단보고서)의 용어, 모듈총괄표의 Module·Task 명칭을 수집한다."""
    terms: list[str] = []
    for r in _strategy_wording(work)[0]:
        terms += [c.strip() for c in r[:2] if c.strip() and "[확인]" not in c]
    diag = os.path.join(work, F_DIAGNOSIS)
    if os.path.exists(diag):  # 사전진단보고서: 진단서 RFP 용어 표의 원문 용어와 원고 표기 (R&D 평가 과업의 '평가위원' 같은 도메인 용어)
        for r in parse_table_rows(pathlib.Path(diag).read_text(encoding="utf-8"), "RFP 용어"):
            terms += [c.strip() for c in r[:2] if c.strip() and "[확인]" not in c]
    mod = module_table_path(work)
    if os.path.exists(mod):
        for r in parse_table_rows(pathlib.Path(mod).read_text(encoding="utf-8"), "Module"):
            for c in r[:2]:
                name = TASK_BAND_RE.sub(lambda m: m.group(3), c.strip())
                if name:
                    terms.append(name)
    terms = [t for t in dict.fromkeys(terms)
             if (len(t) >= WHITELIST_MIN_LEN or ACRONYM_RE.fullmatch(t)) and "[확인]" not in t]
    return sorted(terms, key=len, reverse=True)   # 긴 용어부터 마스킹하여 부분 일치 방지


def _whitelist_ready(work: str) -> bool:
    """고정 시점은 2단계 완료 이후. 모듈총괄표가 있고 핵심 워딩 사전에 [확인]이 남지 않은 상태.
    연구개발계획서는 모듈총괄표가 없으므로 과제설계서의 승인 기록을 조건으로 삼는다.
    Why: 골격 확정 전에 고정하면 정상적인 사전 채움과 모듈명 확정이 원천 변경 FAIL로 오판된다."""
    if work_kind(work) == "rnd":
        if not design_approved(os.path.join(work, F_RND_DESIGN)):
            return False
    elif not os.path.exists(module_table_path(work)):
        return False
    rows = _strategy_wording(work)[0]
    return bool(rows) and not any("[확인]" in c for r in rows for c in r[:2])


def _lock_whitelist(work: str, terms: list[str], reset: bool) -> tuple[str | None, str | None]:
    """고정 조건 충족 시 화이트리스트를 state.json에 고정. 이후 원천이 바뀌면 (FAIL 사유, None), 미고정이면 (None, WARN 사유)를 반환한다.
    Why: FAIL 회피 목적으로 사전이나 모듈명에 용어를 덧붙이는 행위를 차단. 해제는 유저 지시에 따른 --reset-whitelist만 허용."""
    st = load_state(work)
    locked = st.get("whitelist")
    if locked is None and not reset and not _whitelist_ready(work):
        return None, WHITELIST_PENDING[work_kind(work)]
    if locked is None or reset:
        st["whitelist"] = {"terms": terms, "locked_at": datetime.now().isoformat(timespec="seconds")}
        save_state(work, st)
        return None, None
    added = sorted(set(terms) - set(locked["terms"]))
    removed = sorted(set(locked["terms"]) - set(terms))
    if added or removed:
        return f"화이트리스트 원천 변경 (고정 {locked['locked_at']}). 추가 {added[:5]} 삭제 {removed[:5]}. 유저 지시가 있으면 `check tone --reset-whitelist`", None
    return None, None


# 화이트리스트로 어조 점검에서 제외된 색출 어휘의 용례 확인 안내
# Why: 사전에 등록한 용어(인터페이스, 게이트웨이, 평가위원회 등)는 어조 점검에서 제외되므로 사람과 조직의 서술에 사용된 용례가 점검 없이 남을 수 있음. 작성자가 원고에서 확인할 용어와 출현 횟수를 경고로 제시
WHITELIST_AUDIT_LABEL = "화이트리스트 용어 가운데 색출 어휘를 포함한 용어 {n}건: {items}. 용어마다 RFP 원문 용어, 확정한 명칭, 기술 대상(시스템, 데이터, 장비, 산출물 등)의 이름으로 사용되었는지 원고에서 확인"
WHITELIST_AUDIT_ITEM = "{term}({count}회)"


def tone_fail_patterns(kind: str) -> list[tuple[str, str]]:
    """어조 점검의 FAIL 목록. 공통 목록에 유형별 목록(TONE_FAIL_BY_KIND)을 추가"""
    return TONE_FAIL + FRAMEWORK_FAIL + TONE_FAIL_BY_KIND.get(kind, [])


def _masked_tone_terms(work: str, terms: list[str], kind: str) -> list[tuple[str, int]]:
    """화이트리스트 용어 가운데 어조 점검의 색출 어휘를 포함한 용어와 원고 출현 횟수. 출현 0회인 용어는 제외
    terms는 긴 용어부터 정렬된 목록. 집계한 용어를 대체 문자로 바꾼 본문에서 다음 용어를 집계하므로 긴 용어에 포함된 짧은 용어의 중복 집계가 없음"""
    tone_terms = {t for t in terms if any(re.search(pat, t) for pat, _ in tone_fail_patterns(kind))}
    if not tone_terms:
        return []
    body = "\n".join(pathlib.Path(f).read_text(encoding="utf-8") for f in manuscript_files(work))
    found = []
    for t in terms:
        count = body.count(t)
        if count:
            body = body.replace(t, WHITELIST_MASK * len(t))
            if t in tone_terms:
                found.append((t, count))
    return found


def _mask_whitelist(ln: str, terms: list[str]) -> str:
    for t in terms:
        if t in ln:
            ln = ln.replace(t, WHITELIST_MASK * len(t))
    return ln


def _source_body_start(raw: str) -> tuple[int, bool] | None:
    """출처 줄이면 (출처 표기 뒤 문구의 시작 위치, 다음 줄을 이어 읽는 줄인지), 아니면 None.
    판정 순서는 조판기 파서(lib.parse_markdown)와 같음: 인용 줄(>), 출처 표기로 시작하는 줄, ※ 부기 줄, 불릿 안의 ※ 부기"""
    st = raw.strip()
    reads_next = True
    if st.startswith(">"):
        text = st.lstrip("> ")
    elif lib.SOURCE_RE.match(st):
        text = st
    elif (note := lib._note_text(st)) is not None:
        text = note
    elif (m := lib.BULLET_RE.match(raw)) and (note := lib._note_text(m.group(2).strip())) is not None:
        text, reads_next = note, False   # 불릿 안의 ※ 출처 줄은 파서가 다음 줄을 이어 읽지 않음
    else:
        return None
    label = lib.SOURCE_RE.match(text)
    if not label:
        return None
    return len(raw.rstrip()) - len(text) + label.end(), reads_next


def citation_starts(lines: list[str]) -> list[int | None]:
    """줄마다 인용 항목이 놓이는 문구의 시작 위치. 출처 줄, 그 줄에 이어 읽는 줄, 각주 정의가 아닌 줄은 None.
    Why 파서 규칙 재사용: 점검이 인용 자리로 보는 줄과 조판기가 출처 행이나 각주로 조판하는 줄이 같아야 함"""
    starts: list[int | None] = []
    row_open = False   # 앞 출처 줄이 출처 구분 기호로 끝나 다음 줄을 같은 출처 행으로 이어 읽는 상태
    for raw in lines:
        st = raw.strip()
        start, reads_next = None, False
        if row_open and lib._is_source_tail(raw):
            start, reads_next = len(raw.rstrip()) - len(st.lstrip("> ")), True
        elif (m := lib.FOOTNOTE_DEF_RE.match(st)):
            start = len(raw.rstrip()) - len(st) + m.start(2)
        elif (found := _source_body_start(raw)) is not None:
            start, reads_next = found
        starts.append(start)
        row_open = reads_next and st.endswith(lib.SOURCE_SEP)
    return starts


def mask_citation_entries(raw: str, start: int | None) -> str:
    """인용 항목을 같은 길이의 대체 문자로 치환한 줄. start 뒤 문구를 출처 구분 기호로 구분하여 서지 형식 항목만 치환"""
    if start is None:
        return raw
    entries = [CITATION_MASK * len(e) if CITATION_ENTRY_RE.match(e) else e for e in raw[start:].split(lib.SOURCE_SEP)]
    return raw[:start] + lib.SOURCE_SEP.join(entries)


def mask_citations(lines: list[str]) -> list[str]:
    """원고 줄 목록에서 인용 항목을 대체 문자로 치환한 줄 목록 (줄 수와 글자 위치 유지)"""
    return [mask_citation_entries(raw, start) for raw, start in zip(lines, citation_starts(lines))]


def citation_hint(start: int | None) -> str:
    """출처 줄과 각주 정의에서 나온 지적 문구 뒤에 추가하는 안내. 그 밖의 줄은 빈 문자열"""
    return CITATION_HINT if start is not None else ""


def period_check_text(raw: str, cite_start: int | None) -> str | None:
    """마침표 점검 대상 문구. 요약 상자 지시 줄은 괄호 안의 요약 문장, 계위 줄은 인용 항목을 가린 줄, 그 밖의 줄은 None.
    Why 인용 항목 가림: 인용 항목의 마침표(p. 12, op. cit.)는 서지 표기. 같은 줄의 해설 문구는 그대로 점검"""
    if (m := SUMMARY_LINE_RE.match(raw.strip()) or EMPHASIS_SENTENCE_RE.match(raw.strip())):
        return m.group(1)
    if HIER_LINE_RE.match(raw) and not PERIOD_EXEMPT_RE.match(raw):
        return mask_citation_entries(raw, cite_start)
    return None


def _client_term_findings(ln: str) -> tuple[list[str], list[str]]:
    """기관 호칭 점검. 주어 자리의 '발주처'와 채우지 않은 호칭 자리는 FAIL, 그 밖의 '발주처'는 WARN.
    Why: '발주처 협의'처럼 관행상 남는 용례가 있어 전면 FAIL은 오탐이 많음. 주어 반복만 확실한 결함."""
    body = CLIENT_HEADER_CELL_RE.sub("|", ln)
    fails, warns = [], []
    if CLIENT_SLOT_RE.search(body):
        fails.append(CLIENT_SLOT_LABEL)
    if CLIENT_SUBJECT_RE.search(body):
        fails.append(CLIENT_SUBJECT_LABEL)
    elif CLIENT_TERM_RE.search(body):
        warns.append(CLIENT_TERM_LABEL)
    return fails, warns


def check_tone(work: str, reset_whitelist: bool = False, kind: str = "proposal") -> tuple[bool, list[str], list[str]]:
    fails, warns = [], []
    terms = _whitelist_terms(work)
    masked = _masked_tone_terms(work, terms, kind)
    if masked:
        warns.append(WHITELIST_AUDIT_LABEL.format(n=len(masked), items=", ".join(WHITELIST_AUDIT_ITEM.format(term=t, count=n) for t, n in masked)))
    # 화이트리스트 고정은 핵심 워딩 사전을 둔 유형(제안서, 연구개발계획서)에 적용. 보고서와 기획서는 수집한 용어의 점검 제외만 적용
    lock_fail, lock_warn = _lock_whitelist(work, terms, reset_whitelist) if kind in WHITELIST_PENDING else (None, None)
    if lock_fail:
        fails.append(lock_fail)
    if lock_warn:
        warns.append(lock_warn)
    for f in manuscript_files(work):
        name = os.path.basename(f)
        lines = pathlib.Path(f).read_text(encoding="utf-8").splitlines()
        for i, (raw, cite_start) in enumerate(zip(lines, citation_starts(lines)), 1):
            ln = _mask_whitelist(mask_citation_entries(raw, cite_start), terms)
            st = ln.strip()
            if lib.FIT_RE.match(st):   # 조판 조정 줄은 조판기가 읽는 표기이므로 문체 점검에서 제외
                continue
            in_cell = st.startswith("|")
            where = f"{name}:{i} {raw.strip()[:50]}{citation_hint(cite_start)}"
            for pat, label in tone_fail_patterns(kind):
                if in_cell and "교차 참조" in label:  # 표 셀의 Task·Module 번호는 총괄표·조견표·일정표의 정상 용법
                    continue
                if (TASK_BAND_RE.match(st) or st.startswith("<표>") or WIDTH_SPEC_RE.match(st)) and "교차 참조" in label:
                    continue
                if (hit := re.search(pat, ln)):
                    # Why 걸린 어휘 표시: 한 점검이 여러 어휘를 묶어 안내 문구만으로는 고칠 낱말을 알 수 없음
                    fails.append(f"{label} [{hit.group().strip()}] {where}")
            for pat, label in TONE_WARN:
                if re.search(pat, ln):
                    warns.append(f"{label} {where}")
            client_fail, client_warn = _client_term_findings(ln)
            fails += [f"{label} {where}" for label in client_fail]
            warns += [f"{label} {where}" for label in client_warn]
            if (sentence := period_check_text(raw, cite_start)) is not None:
                if PERIOD_MID_RE.search(sentence):
                    fails.append(f"계위 1개에 문장 2개 (마침표로 이어진 문장. 뒤 문장을 별도 계위로 분리) {where}")
                elif PERIOD_END_RE.search(sentence):
                    fails.append(f"줄 끝 마침표 (명사형 종결에 마침표를 붙이지 않음) {where}")
    return not fails, fails, warns


def _table_blocks(lines: list[str]) -> list[tuple[int, list[list[str]]]]:
    blocks, i = [], 0
    while i < len(lines):
        if lines[i].strip().startswith("|"):
            j = i
            rows = []
            while j < len(lines) and lines[j].strip().startswith("|"):
                if not TABLE_SEP_RE.match(lines[j].strip()):
                    rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            blocks.append((i + 1, rows))
            i = j
            continue
        i += 1
    return blocks


def _is_value_cell(cell: str) -> bool:
    text = cell.replace(" ", "")
    return bool(NUM_CELL_RE.match(text)) or text in ("-", "–")


def _resolved_labels(rows: list[list[str]]) -> list[list[str]]:
    """행마다 이름 칸의 목록. 병합 지시('^'는 위 칸, '<'는 왼쪽 칸)는 가리키는 칸의 글자로 바꾼다.
    이름 칸의 범위는 합계 이름이 있는 행에서 첫 값 칸 앞까지. 단계와 연차를 숫자로 적은 이름 칸을 값으로 읽지 않기 위함"""
    width = 0
    for r in rows:
        first_value = next((ci for ci, cell in enumerate(r) if _is_value_cell(cell)), len(r))
        if any(SUM_LABEL_RE.match(cell) or SUM_SUFFIX_RE.match(cell) for cell in r[:first_value]):
            width = max(width, first_value)
    out: list[list[str]] = []
    for r in rows:
        labels = []
        for ci, cell in enumerate(r[:width]):
            if cell == "^" and out and ci < len(out[-1]):
                cell = out[-1][ci]
            elif cell == "<" and labels:
                cell = labels[-1]
            labels.append(cell)
        out.append(labels)
    return out


def _cell_number(row: list[str], c: int) -> float | None:
    """합산에 쓰는 칸의 값. 숫자가 아닌 칸은 None"""
    if c >= len(row):
        return None
    text = row[c].replace(" ", "")
    return float(text.replace(",", "").rstrip("%")) if NUM_CELL_RE.match(text) else None


def _sum_tolerance(vals: list[float], shown: float) -> float:
    """합계 대조의 허용 오차. 정수만 있는 열은 반올림 누적분(값 1개당 0.5)만 허용하고 소수가 있는 열은 기존 기준(0.5%)을 유지.
    Why: 천원 단위 금액 표에 비율 기준을 쓰면 수십만 단위의 차이가 통과한다."""
    if all(float(v).is_integer() for v in [*vals, shown]):
        return 0.5 * len(vals)
    return max(0.05, abs(sum(vals)) * 0.005)


def check_numbers(work: str) -> tuple[bool, list[str], list[str]]:
    """표의 합계 행과 구성비 열을 재계산한다. 모델의 암산을 대체하는 자리.
    Why 구간 대조: 연차 계, 단계 소계, 총계처럼 합계 행이 여러 층인 표는 합계 행마다 더하는 범위가 다르다.
    합계 행의 값은 앞선 합계 행(또는 표의 처음) 뒤부터 그 행 앞까지의 세부 행 합 가운데 하나와 일치하면 통과로 본다.
    '총계 | 현금'처럼 합계 이름 옆에 구분 이름이 있는 행은 같은 구분 이름을 가진 세부 행의 합과도 대조한다."""
    fails, warns = [], []
    for f in manuscript_files(work):
        name = os.path.basename(f)
        lines = pathlib.Path(f).read_text(encoding="utf-8").splitlines()
        for start, rows in _table_blocks(lines):
            if len(rows) < 3:
                continue
            data = rows[1:]
            labels = _resolved_labels(data)
            exact = [any(SUM_LABEL_RE.match(cell) for cell in ls) for ls in labels]
            is_sum = [e or any(SUM_SUFFIX_RE.match(cell) for cell in ls) for e, ls in zip(exact, labels)]
            body = [r for r, s in zip(data, is_sum) if not s]
            bounds = [0] + [i + 1 for i, s in enumerate(is_sum) if s]   # 합산 구간이 시작할 수 있는 자리
            for i, tr in enumerate(data):
                if not is_sum[i]:
                    continue
                qualifiers = [cell for cell in labels[i] if cell and not SUM_LABEL_RE.match(cell) and not SUM_SUFFIX_RE.match(cell)]
                for c in range(len(labels[i]), min(len(tr), len(rows[0]))):
                    shown = _cell_number(tr, c)
                    if shown is None or RATIO_HEADER_RE.search(rows[0][c]) or tr[c].rstrip().endswith("%"):
                        continue   # 비율 열. 구성비 합계는 아래 구성비 경고가 확인
                    candidates = []
                    for b in (x for x in bounds if x < i):
                        window = [k for k in range(b, i) if not is_sum[k]]
                        groups = [window] + [[k for k in window if q in labels[k]] for q in qualifiers]
                        for group in groups:
                            vals = [v for k in group if (v := _cell_number(data[k], c)) is not None]
                            if vals:
                                candidates.append((sum(vals), _sum_tolerance(vals, shown)))
                    if not candidates:
                        continue
                    nearest, tolerance = min(candidates, key=lambda x: abs(x[0] - shown) - x[1])
                    if abs(shown - nearest) > tolerance:
                        row_name = " ".join(dict.fromkeys(x for x in labels[i] if x and x != "^"))
                        msg = f"합계 불일치 {name}:{start} 행 '{row_name}' 열 '{rows[0][c]}' 표기 {shown:,.10g} 계산 {nearest:,.10g}"
                        (fails if exact[i] else warns).append(msg if exact[i] else msg + " (합계 행으로 추정한 행. 항목 이름이면 조치 없음)")
            for c in range(1, len(rows[0])):
                if not re.search(r"(비율|비중|구성비|점유율|%)", rows[0][c]):
                    continue
                vals = [float(r[c].replace(",", "").rstrip("%")) for r in body
                        if c < len(r) and NUM_CELL_RE.match(r[c].replace(" ", ""))]
                if len(vals) >= 3 and 90 < sum(vals) < 110 and abs(sum(vals) - 100) > 0.5:
                    warns.append(f"구성비 합계 {sum(vals):.1f}% {name}:{start} 열 '{rows[0][c]}'")
    return not fails, fails, warns




# ═══════════════════════════════════════════════════════════════════════
# 7-2. 분량 구성 단위 점검 (check volume)
# ═══════════════════════════════════════════════════════════════════════
def count_warnings(elems: list[Element]) -> list[str]:
    """형제 항목 수가 계위별 상한을 넘는 지점을 경고로 반환. 그룹마다 상한을 처음 넘는 시점에 1회만 알림.
    Why: 형제 항목이 상한을 넘으면 논점이 흐려지므로 항 분할이나 표 전환의 신호로 사용"""
    out: list[str] = []
    squares = circles = dashes = 0
    sec_name = sq_name = ci_name = ""
    year_level = None   # 연차 단위 제목의 수준. 그 아래는 기관별 □를 연차마다 나열하는 구성이므로 □ 개수 경고에서 제외
    for e in elems:
        if e.kind in ("heading", "band"):
            squares = circles = dashes = 0
            sec_name, sq_name, ci_name = e.text[:24], "", ""
            if e.kind == "heading":
                if YEAR_UNIT_RE.search(e.text):
                    year_level = e.level
                elif year_level is not None and e.level <= year_level:
                    year_level = None
        elif e.kind == "square":
            squares += 1
            if squares == SQUARE_PER_SECTION_MAX + 1 and year_level is None:
                out.append(f"[계위 개수] '{sec_name}' 안의 □ {squares}개 이상 (상한 {SQUARE_PER_SECTION_MAX}). 항(###)으로 묶음")
            circles = dashes = 0
            sq_name, ci_name = e.text[:24], ""
        elif e.kind == "circle":
            circles += 1
            if sq_name and circles == CIRCLE_PER_SQUARE_MAX + 1:
                out.append(f"[계위 개수] □ '{sq_name}' 아래 ❍ {circles}개 이상 (상한 {CIRCLE_PER_SQUARE_MAX}). □를 나눔")
            dashes, ci_name = 0, e.text[:24]
        elif e.kind == "dash":
            dashes += 1
            if ci_name and dashes == DASH_PER_CIRCLE_MAX + 1:
                out.append(f"[계위 개수] ❍ '{ci_name}' 아래 하이픈 {dashes}개 이상 (상한 {DASH_PER_CIRCLE_MAX}). 표로 전환")
    return out


# 빈 계위 줄 경고의 대상. 계위 기호로 시작하는 문단 요소 종류와 기호 뒤 내용이 없을 때 남는 요소 문구
# (공백 없이 단독으로 쓴 하이픈 등은 파서가 일반 문단으로 읽어 기호가 문구로 남음)
BULLET_KINDS = ("square", "circle", "dash", "dot", "note")
BARE_BULLET_TEXTS = ("", "-", "*", "+")


def check_volume(path: str, original: bool | None = None, style: bool | None = None) -> tuple[bool, list[str], list[str]]:
    """□ 1개당 ❍ 2개 이상과 근거(하이픈, ※) 2개 이상, Task 1개당 표 또는 그림 1개 이상과 본문 글자 수 하한.
    Why: 잘 쓴 제안서는 문장을 늘리지 않고 구성 단위를 채워 분량을 만든다. 단문 규율과 분량을 동시에 지키는 유일한 경로."""
    elems, _ = parse_for_check(path)
    fails, warns = [], []
    squares: list[dict] = []
    tasks: list[dict] = []
    cur_sq = cur_task = None
    if original is None:
        original = manuscript_kind(path)[:1] in PREFIX_ORIGINAL
    if style is None:  # □ 제목 줄 상한과 계위 개수 경고. 기획보고서는 하한 없이 이 경고만 적용
        style = original
    prev_text = ""
    for e in elems:
        if e.kind in BULLET_KINDS and e.text.strip() in BARE_BULLET_TEXTS:   # Why: 기호만 있고 내용이 없는 줄은 빈 기호 문단으로 납품본에 실림
            warns.append(f"[빈 계위 줄] '{prev_text[:24]}' 다음 줄이 계위 기호만 있고 내용이 없어 빈 기호 문단으로 조판됨. 내용을 채우거나 줄을 삭제")
        elif e.text.strip():
            prev_text = e.text.strip()
        if e.kind == "band" and e.data.get("kind") == "task":
            cur_task = {"name": e.text[:30], "blocks": 0, "chars": 0}
            tasks.append(cur_task)
            cur_sq = None
        elif e.kind == "band" or e.kind == "heading":
            cur_sq = None
        elif e.kind == "square":
            cur_sq = {"name": e.text[:30], "title": e.text, "circle": 0, "evidence": 0, "chars": len(e.text), "block_first": False}
            squares.append(cur_sq)
        elif e.kind == "summary":   # 요약 상자는 □ 구성 단위와 글자 수 집계에서 제외하고 줄 수와 줄 길이만 점검
            if len(e.data["lines"]) > SUMMARY_LINES_DEFAULT:
                warns.append(f"요약 상자 {len(e.data['lines'])}줄 (기본 {SUMMARY_LINES_DEFAULT}줄). 유저가 줄 수를 따로 정하지 않았으면 {SUMMARY_LINES_DEFAULT}줄로 축약: {e.text[:24]}")
            for ln in e.data["lines"]:
                if len(ln) > LINE_MAX["summary"]:
                    warns.append(f"요약 줄 {len(ln)}자 (2줄 상한 {LINE_MAX['summary']}자). 수식어와 부연을 삭제하여 축약: {ln[:24]}")
        elif e.kind == "note" and lib.SOURCE_RE.match(e.text):
            continue   # `※ 출처:` 줄은 `출처:` 줄과 같이 서지 정보를 담은 출처 줄. ※ 부기의 줄 상한, 근거 줄 수, 글자 수에서 제외
        elif e.kind in ("circle", "dash", "dot", "note"):
            if len(e.text) > LINE_MAX[e.kind]:
                warns.append(f"{e.kind} 항목 {len(e.text)}자 ({'1줄' if e.kind == 'note' else '2줄'} 상한 {LINE_MAX[e.kind]}자). 문장을 나누어 계위를 더하거나 표로 전환: {e.text[:24]}")
            if cur_sq is not None:
                cur_sq["chars"] += len(e.text)
                if e.kind == "circle":
                    cur_sq["circle"] += 1
                else:
                    cur_sq["evidence"] += 1
        if cur_sq is not None and e.kind in ("table", "image") and cur_sq["circle"] == 0:
            cur_sq["block_first"] = True   # □ 바로 아래에 ❍ 없이 표나 그림이 옴
        if cur_task is not None:
            if e.kind in ("table", "image"):
                cur_task["blocks"] += 1
                cur_task["chars"] += sum(len(c) for row in e.data.get("rows", []) for c in row)
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                cur_task["chars"] += len(e.text)
    for s in squares:
        if s["circle"] == 0:
            fails.append(f"□ '{s['name']}' 단독. □는 논점이며 아래에 ❍ 서술 1개 이상 필요. 표만 이어지면 표가 말하는 바를 ❍로 먼저 서술")
        elif s["block_first"]:
            fails.append(f"□ '{s['name']}' 바로 아래에 ❍ 없이 표나 그림. 표 앞에 표의 내용을 말하는 ❍를 배치")
        elif original and s["circle"] < VOLUME_MIN_CIRCLE:
            fails.append(f"□ '{s['name']}' 아래 ❍ {s['circle']}개 (하한 {VOLUME_MIN_CIRCLE}). 주장을 나누거나 □를 합침")
        if style and len(s["title"]) > SQUARE_TITLE_MAX:
            warns.append(f"□ '{s['name']}' 제목 {len(s['title'])}자 (1줄 상한 {SQUARE_TITLE_MAX}자). 판단의 핵심어만 남기고 부연은 ❍로 이동")
        if not original:
            continue
        if s["evidence"] < VOLUME_MIN_EVIDENCE:
            warns.append(f"□ '{s['name']}' 근거 줄(하이픈, ※) {s['evidence']}개 (권장 {VOLUME_MIN_EVIDENCE} 이상). 수치, 자료명, 사례를 근거 계위에 추가")
        if s["chars"] < VOLUME_SQUARE_MIN_CHARS:
            warns.append(f"□ '{s['name']}' 글자 수 {s['chars']} (권장 {VOLUME_SQUARE_MIN_CHARS} 이상)")
    if style:
        warns += count_warnings(elems)
    for t in tasks:
        if t["blocks"] < VOLUME_MIN_BLOCK_PER_TASK:
            fails.append(f"{t['name']} 표 또는 그림 {t['blocks']}개. 분석 방법에 맞는 채움본 표나 기준표를 배치")
        if t["chars"] < VOLUME_TASK_MIN_CHARS:
            warns.append(f"{t['name']} 본문 글자 수 {t['chars']} (권장 {VOLUME_TASK_MIN_CHARS} 이상). 분석 대상 실명 목록, 사전조사 채움본, 진단 항목표, 비교 매트릭스로 보강")
    return not fails, fails, warns


def resolve_manuscript(work: str, name: str) -> str:
    """--file 경로 해석. 현재 폴더 기준, 작업폴더 기준, 원고 폴더 기준 순으로 찾음"""
    for cand in (name, os.path.join(work, name), os.path.join(work, D_MANUSCRIPT, os.path.basename(name))):
        if os.path.exists(cand):
            return cand
    sys.exit(f"ERROR: 원고 파일 없음 {name} (현재 폴더, 작업폴더, {D_MANUSCRIPT}/ 기준으로 찾지 못함)")


def cmd_check(a):
    work = a.work
    kind = work_kind(work)
    results = {}
    labels = use_labels(work, a.labels)
    # check all --skip: 지정한 점검을 빼고 실행. 생략과 사유는 05_점검기록.md와 state.json에 기록하고 build는 이 PASS 기록을 인정
    skips = [x.strip() for x in (a.skip or "").split(",") if x.strip()]
    if skips and a.what != "all":
        sys.exit("ERROR: --skip은 check all에만 사용")
    if (bad := [x for x in skips if x not in CHECK_NAMES]):
        sys.exit(f"ERROR: 모르는 점검 이름 {bad} (점검 이름: {', '.join(CHECK_NAMES)})")
    if (extra := [x for x in skips if x not in CHECKS_BY_KIND[kind]]):
        print(f"WARN: --skip {extra}는 {kind} 유형의 check all 목록에 없어 무시")
    skips = [x for x in CHECKS_BY_KIND[kind] if x in skips]
    reason = a.skip_reason or "사유 미기재 (--skip-reason으로 기재)"
    if skips:
        print(f"[생략] {', '.join(skips)} (사유: {reason})")

    def run(name: str) -> bool:
        """개별 지정은 유형과 무관하게 실행. all은 유형별 점검 목록(CHECKS_BY_KIND)에서 --skip 대상을 뺀 점검만 실행"""
        return a.what == name or (a.what == "all" and name in CHECKS_BY_KIND[kind] and name not in skips)
    if run("rfp"):
        ok, fails, warns = check_rfp(work)
        _print_result("요구항목 배치", ok, fails, warns)
        record(work, "rfp", ok, {"fails": fails})
        results["요구항목 배치"] = (ok, fails, warns)
    if run("density"):
        targets = [resolve_manuscript(work, a.file)] if a.file else manuscript_files(work, PREFIX_DENSITY)
        for f in targets:
            ok, fails, warns = check_density(f)
            _print_result(f"밀도 {os.path.basename(f)}", ok, fails, warns)
            record(work, f"density:{os.path.basename(f)}", ok, {"fails": fails})
            results[f"밀도 {os.path.basename(f)}"] = (ok, fails, warns)
    if run("volume"):
        if kind == "proposal":
            targets = [resolve_manuscript(work, a.file)] if a.file else [f for p in PREFIX_VOLUME for f in manuscript_files(work, p)]
        else:
            targets = [resolve_manuscript(work, a.file)] if a.file else manuscript_files(work)
        original = None if kind == "proposal" else kind == "report"   # 보고서는 전 원고에 구성 단위 하한 적용
        for f in targets:
            ok, fails, warns = check_volume(f, original, None if kind == "proposal" else True)
            _print_result(f"분량 구성 {os.path.basename(f)}", ok, fails, warns)
            record(work, f"volume:{os.path.basename(f)}", ok, {"fails": fails})
            results[f"분량 구성 {os.path.basename(f)}"] = (ok, fails, warns)
    if run("wording"):
        ok, fails, warns, record_warns = check_wording(work)
        _print_result("워딩", ok, fails, warns)
        record(work, "wording", ok, {"fails": fails})
        results["워딩"] = (ok, fails, record_warns)
    if run("tone"):
        ok, fails, warns = check_tone(work, a.reset_whitelist, kind)
        _print_result("어조와 어휘", ok, fails, warns)
        record(work, "tone", ok, {"fails": fails})
        results["어조와 어휘"] = (ok, fails, warns)
    if run("numbers"):
        ok, fails, warns = check_numbers(work)
        _print_result("수치 검산", ok, fails, warns)
        record(work, "numbers", ok, {"fails": fails})
        results["수치 검산"] = (ok, fails, warns)
    if run("fill"):
        name = "공통 파트 치환" if kind == "proposal" else "확인 표지 잔여"
        ok, fails, warns = check_fill(work) if kind == "proposal" else check_residual(work)
        _print_result(name, ok, fails, warns)
        record(work, "fill", ok, {"fails": fails})
        results[name] = (ok, fails, warns)
    if a.what == "all" and kind in REVIEW_KINDS:   # 검토 기록은 언어와 무관한 조건이므로 --skip 대상에 두지 않음
        ok, fails, warns = check_review(work)
        _print_result("검토 기록", ok, fails, warns)
        record(work, "review", ok, {"fails": fails})
        results["검토 기록"] = (ok, fails, warns)
    if a.what == "all":
        out = ["# 점검기록", f"- 실행 {datetime.now().isoformat(timespec='minutes')}"] + ([f"- 라벨 {labels}"] if labels else []) + [""]
        if skips:
            out += ["## 생략 점검", f"- (생략) {', '.join(skips)} (check all --skip)", f"- (사유) {reason}", ""]
        for name, (ok, fails, warns) in results.items():
            out.append(f"## {name} {'PASS' if ok else 'FAIL'}")
            out += [f"- (결함) {f}" for f in fails] + [f"- (경고) {w}" for w in warns] + [""]
        write_check_report(work, out)
        allok = all(v[0] for v in results.values())
        st = load_state(work)
        st["stages"]["check"] = datetime.now().isoformat(timespec="seconds")
        st["checks"]["all"] = {"pass": allok, "hash": manuscript_hash(work),
                               **({"skipped": skips, "skip_reason": reason} if skips else {})}
        save_state(work, st)
        print(f"{'OK' if allok else 'FAIL'}: {F_REPORT} 기록. {'build 진행 가능' if allok else '결함 수정 후 재실행'}")
        sys.exit(0 if allok else 1)


# ═══════════════════════════════════════════════════════════════════════
# 8. 조판·렌더·스켈레톤 명령 (조판기 본체는 hwpx_report.py)
# ═══════════════════════════════════════════════════════════════════════
def _profile_for_builder(profile: dict) -> dict:
    """lib.Builder는 프로파일 값 전부를 스타일명으로 검증하므로 스타일명이 아닌 키(크기, 서식 문자열, 밴드 설정)를 뺀 사본을 넘긴다."""
    return {k: v for k, v in profile.items() if not k.endswith("_pt") and k not in PROFILE_EXTRA_KEYS}


def docx_spec(profile: dict, keep_next: bool = True, widow: bool = False) -> dict:
    """docx 작성기에 넘기는 양식 정의. hwpx 스켈레톤과 같은 설정부 값(SKELETON_*)만 사용. keep_next와 widow는 문단 나눔 설정"""
    return {"fonts": {"body": SKELETON_FONT_BODY, "head": SKELETON_FONT_HEAD}, "color": SKELETON_TEXT_COLOR,
            "styles": SKELETON_BASE_STYLES + with_break_options(profile_styles(profile), keep_next, widow),
            "glyphs": SKELETON_GLYPHS, "glyph_em": SKELETON_GLYPH_EM,
            "bullet_offset": int(SKELETON_BULLET_OFFSET), "toc_tab": SKELETON_TOC_TAB_POS, "band_border_mm": BAND_BORDER_W_MM,
            "space_em": SKELETON_SPACE_EM, "divider_top_lines": DIVIDER_TOP_LINES,
            "page": {"width": SKELETON_PAGE_SIZE[0], "height": SKELETON_PAGE_SIZE[1], **SKELETON_PAGE_MARGIN}}


def work_kind(work: str | None) -> str:
    """작업폴더의 산출 유형 (init --kind). 기록이 없으면 제안서"""
    return (load_state(work).get("kind") if work else None) or "proposal"


def module_table_parent(files: list[str]) -> str | None:
    """모듈총괄표 표가 어느 파일의 제목(# 또는 ##) 아래에 놓이는지 반환. 총괄표 파일 안에서 표보다 앞에 제목이 있으면 그 파일 자신.
    Why: 총괄표 파일에 장 제목이나 절 제목이 없으면 표가 앞 파일의 마지막 절(기본 구성에서는 제안사 일반현황) 아래에 조판된다."""
    parent = None
    for f in files:
        is_table_file = manuscript_kind(f).endswith(MODULE_TABLE_SUFFIX)
        for ln in pathlib.Path(f).read_text(encoding="utf-8").split("\n"):
            st = ln.strip()
            if is_table_file and (st.startswith("|") or caption_start(st)):
                return parent
            if re.match(r"^#{1,2} ", st):
                parent = f
    return None


FOOTNOTE_REF_RE = re.compile(r"\[\^([^\]]+)\]")


def inline_note_footnotes(text: str, footnotes: dict) -> str:
    """표와 그림 하단 부기 행은 각주를 달 수 없는 투명 표 행이라 각주 표기가 글자 그대로 찍힘.
    각주 내용을 괄호로 풀어 적고 원고 수정을 경고"""
    def repl(m):
        body = footnotes.get(m.group(1), "")
        label = re.sub(r"^f\d+-", "", m.group(1))   # 합본 시 붙인 파일 범위 접두는 원고에 없으므로 빼고 안내
        print(f"WARN: 표 하단 부기 줄의 각주 [^{label}]를 괄호 출처로 조판. 원고에서 `※ 출처:` 줄로 옮김")
        return f" ({body})" if body else ""
    return FOOTNOTE_REF_RE.sub(repl, text)
FOOTNOTE_DEF_LINE_RE = re.compile(r"^\[\^([^\]]+)\]:", re.M)


def scope_footnotes(text: str, scope: str) -> tuple[str, list[str]]:
    """각주 라벨에 파일 범위 접두를 붙임. 합본 파서는 각주 정의를 라벨 하나의 사전으로 모으므로
    파일마다 [^1]을 쓰면 뒤 파일의 정의가 앞 파일 각주를 덮어씀. 반환: (변환 원고, 경고 목록)"""
    defs = FOOTNOTE_DEF_LINE_RE.findall(text)
    warns = [f"각주 정의 중복 [^{x}]" for x in sorted({d for d in defs if defs.count(d) > 1})]
    undefined = sorted(set(FOOTNOTE_REF_RE.findall(text)) - set(defs))
    warns += [f"정의 없는 각주 [^{x}] (빈 각주로 조판됨)" for x in undefined]
    return FOOTNOTE_REF_RE.sub(lambda m: f"[^{scope}-{m.group(1)}]", text), warns


def cmd_build(a):
    work = a.input if os.path.isdir(a.input) else None
    kind = work_kind(work)
    use_labels(work, a.labels)
    profile_key = a.profile or KINDS[kind]["profile"]
    profile = PROFILES.get(profile_key) if profile_key in PROFILES else json.loads(pathlib.Path(profile_key).read_text(encoding="utf-8"))
    profile = lib.apply_format_labels(profile)   # 라벨 formats.*가 있으면 제목 번호 서식을 덮어씀
    formats = ("hwpx", "docx") if a.format == "both" else (a.format,)
    if "docx" in formats and (a.skeleton or profile_key not in PROFILES):
        sys.exit("ERROR: docx는 기본 양식(설정부 정의)만 지원. 발주처 양식(--skeleton, 프로파일 JSON) 조판은 --format hwpx")
    skeleton = None
    keep_next, widow = a.keep_next == "on", a.widow_orphan   # 문단 나눔 설정. 기본 양식에 적용
    if "hwpx" in formats:
        if a.skeleton:
            skeleton = a.skeleton
            if not keep_next or widow:
                print("INFO: [문단 나눔 설정] 발주처 양식은 양식 스타일의 설정을 유지하므로 --keep-next와 --widow-orphan을 적용하지 않음")
        elif profile_key in PROFILES:  # 기본 프로파일: 작업폴더(단일 원고면 원고가 있는 폴더)의 _양식/에 생성
            skeleton = write_default_skeleton(work or os.path.dirname(os.path.abspath(a.input)), profile, keep_next, widow)
        else:
            sys.exit("ERROR: 프로파일 JSON을 쓰면 --skeleton으로 스켈레톤 hwpx를 함께 지정")
        if not os.path.exists(skeleton):
            sys.exit(f"ERROR: 스켈레톤 없음 {skeleton}")
    if work:  # 작업폴더: 원고/*.md를 파일명 순으로 합본
        files = manuscript_files(work)
        if not files:
            sys.exit(f"ERROR: {work}/{D_MANUSCRIPT}/ 에 원고 없음")
        merged = os.path.join(work, D_DELIVER, "_합본.md")
        os.makedirs(os.path.dirname(merged), exist_ok=True)
        has_design = os.path.exists(os.path.join(work, F_MODULE_TABLE))
        inserted = 0
        with open(merged, "w", encoding="utf-8") as fo:
            for i, f in enumerate(files, 1):
                text, fn_warns = scope_footnotes(pathlib.Path(f).read_text(encoding="utf-8"), f"f{i}")
                for w in fn_warns:
                    print(f"WARN: {os.path.basename(f)} {w}")
                if has_design:
                    text, n = expand_module_table(work, text)
                    inserted += n
                fo.write(text.rstrip() + "\n\n")
        # 제안서는 수행 방안 첫머리에 모듈총괄표 1회 필수. 보고서와 기획서는 선택(0회 또는 1회)
        need_one = kind == "proposal"
        if has_design and (inserted != 1 if need_one else inserted > 1) and not legacy_module_table(work):
            msg = (f"모듈총괄표 삽입 지시 줄 {inserted}개. 수행 방안이 시작되는 자리의 ❍ 서술 뒤에 "
                   "`(삽입: 모듈총괄표)` 줄을 1회 기입한 뒤 build")
            if not a.force:
                sys.exit("ERROR: " + msg)
            print("WARN: " + msg)
        src = merged
        out_base = os.path.splitext(a.output)[0] if a.output else os.path.join(work, D_DELIVER, lib.label(f"output.{kind}"))
        parent = module_table_parent(files)
        if kind == "proposal" and parent and manuscript_kind(parent)[:1] in PREFIX_FILL:  # --force는 시험 조판용이므로 중단 대신 경고
            msg = (f"모듈총괄표가 공통 파트 제목({os.path.basename(parent)}) 아래에 놓임. "
                   f"수행 방안이 시작되는 장 제목(#)이나 절 제목(##)을 모듈총괄표 파일 첫 줄로 옮긴 뒤 build")
            if not a.force:
                sys.exit("ERROR: " + msg)
            print("WARN: " + msg)
        st = load_state(work)
        rec = st.get("checks", {}).get("all", {})
        if not rec.get("pass") and not a.force:
            sys.exit("ERROR: `check all` PASS 기록 없음. 결함을 수정하고 check all을 통과한 뒤 build. 시험 조판만 --force")
        if rec.get("hash") and rec["hash"] != manuscript_hash(work) and not a.force:
            sys.exit("ERROR: check all 통과 이후 원고, 모듈총괄표 또는 라벨 파일이 바뀜. check all을 다시 실행한 뒤 build")
        if rec.get("pass") and rec.get("skipped"):
            print(f"NOTE: check all PASS 기록의 생략 점검 {', '.join(rec['skipped'])} (사유: {rec.get('skip_reason', '')})")
        print(f"합본 {len(files)}개 파일 → {merged}")
    else:
        src = a.input
        out_base = os.path.splitext(a.output or a.input)[0]
    if a.toc_scope and not a.toc:
        sys.exit("ERROR: --toc-scope는 --toc와 함께 지정")
    if a.toc_pages != lib.DEFAULT_TOC_PAGES and not (a.toc and a.page_number):
        sys.exit("ERROR: --toc-pages rhwp|soffice는 --toc, --page-number와 함께 지정")
    toc_scope = lib.parse_toc_scope(a.toc_scope)
    if a.toc_scope and profile.get("caption_prefix") is None and set(toc_scope) & set(lib.TOC_LIST_KINDS):
        print("NOTE: 이 프로파일은 캡션에 번호가 없어 표와 그림이 목차에 수록되지 않음 (수록 대상은 번호 캡션)")
    if a.binding and a.page_break == "none":
        sys.exit("ERROR: --binding은 장이 새 쪽에서 시작하는 문서에 적용. --page-break chapter 또는 section과 함께 지정")
    elems, footnotes = parse_markdown(src)
    divider = (a.divider or ("on" if "report" in (kind, profile_key) else "off")) == "on"   # 간지 기본값: 보고서 ON, 그 밖 OFF
    letter = load_letter(a.letter) if a.letter and not a.part else None   # 제출문과 제본용 쪽 맞춤은 표지, 목차와 같이 구간 조판에서 생략
    binding = a.binding and not a.part
    binding_plans: dict[str, frozenset | None] = {}   # 형식 → 앞에 빈 쪽을 둘 단위 (plan_binding). 조회 전의 조판은 빈 값
    part_frame, part_note = None, ""
    if a.part:   # 구간 조판: 같은 조판기와 렌더러를 그대로 쓰는 작은 문서. 형식과 렌더러마다 다른 처리가 필요 없음
        parts = page_parts(elems, a.page_break, divider, a.chapter_start)
        if a.part.strip() == PART_LIST:
            print(f"구간 {len(parts)}개 (쪽 나눔 {a.page_break}, 간지 {'on' if divider else 'off'}). "
                  "구간은 새 쪽에서 시작하는 단위이며 번호를 --part N 또는 --part N-M으로 지정")
            for no, part in enumerate(parts, 1):
                print(f"  {no:>3}  요소 {part.end - part.start:>4}  {part.title}")
            return
        span = parse_part_spec(a.part, len(parts))
        if span is None:
            sys.exit(f"ERROR: --part에 쓸 수 없는 값 '{a.part}'. 쓸 수 있는 값: {PART_LIST}, N, N-M (N과 M은 1부터 {len(parts)}까지의 구간 번호)")
        first, last = parts[span[0] - 1], parts[span[1] - 1]
        spec, has_lead, has_trail = a.part.strip(), first.start > 0, last.end < len(elems)
        notes_count = 0
        if has_lead:
            notes_count = notes_before(elems[:first.start], footnotes, lib.NoteRegistry(a.footnote_merge, a.footnote_repeat or lib.DEFAULT_NOTE_REPEAT))
        part_frame = PartFrame((first.start, last.end), dict(first.counters) if has_lead else None, notes_count,
                               f"[구간 조판] {len(parts)}개 구간 중 {spec}. 이 쪽은 구간 앞에 두는 안내 쪽이며 구간은 다음 쪽에서 시작" if has_lead else None,
                               f"[구간 조판] {len(parts)}개 구간 중 {spec}의 끝. 이 쪽은 구간 뒤에 두는 안내 쪽" if has_trail else None)
        pages = ("첫 쪽과 마지막 쪽은 안내 쪽이며 검수 대상은 그 사이의 쪽" if has_lead and has_trail else "첫 쪽은 안내 쪽이며 검수 대상은 2쪽부터" if has_lead
                 else "마지막 쪽은 안내 쪽이며 검수 대상은 그 앞 쪽까지" if has_trail else "안내 쪽 없음")
        part_note = (f"구간 조판: {len(parts)}개 구간 중 {spec} ({first.title}). {pages}. "
                     f"표지와 목차는 생략, 각주 번호는 {notes_count + 1}부터, 쪽번호와 캡션 번호는 이 파일 안에서 계산")
        spec_name = F_PART.format(spec=spec)
        if not a.output:   # 납품 파일을 덮어쓰지 않는 기본 경로
            out_base = os.path.join(work, D_PART, spec_name) if work else f"{os.path.splitext(a.input)[0]}.{spec_name}"
        os.makedirs(os.path.dirname(os.path.abspath(out_base)), exist_ok=True)
    part_elems = elems[part_frame.span[0]:part_frame.span[1]] if part_frame else elems
    msgs = lint(part_elems, a.long_table, a.cell_break, a.source_layout)
    for msg in msgs:
        print("LINT:", msg)
    if a.long_table is None and any("[장표 HITL]" in m for m in msgs):
        sys.exit("ERROR: 장표 대상 표가 있으나 --long-table 미지정. 착수 질의 답변(engine 또는 split)을 --long-table로 지정한 뒤 build")

    def make(fmt: str, out: str, notes: lib.NoteRegistry, toc_pages: list[int] | None = None) -> ProposalLayout:
        """조판 1회와 저장 파일의 후처리. 원고 요소는 조판 중에 변하므로 사본을 넘김
        toc_pages는 일반 글자로 기록할 렌더러 쪽번호(목차 수록 순서). 책갈피 방식과 쪽 조회용 조판은 None"""
        if fmt == "hwpx":
            b = ProposalBuilder(skeleton, _profile_for_builder(profile), page_break=a.page_break)
            b.p = profile
        else:
            b = ProposalDocxBuilder(docx_spec(profile, keep_next, widow), profile, page_break=a.page_break)
        b.numbered_square = False
        b.source_layout = a.source_layout
        b.toc = a.toc and not a.part   # 표지와 목차는 본문과 다른 구역이라 본문 쪽 배치와 무관. 구간 조판에서는 생략
        b.toc_pages = toc_pages
        b.page_number = a.page_number
        b.toc_scope = toc_scope
        b.cover = dict(kv.split("=", 1) for kv in a.cover.split(";") if "=" in kv) if a.cover and not a.part else None
        b.letter = letter
        b.binding = binding
        b.binding_blanks = binding_plans.get(fmt, frozenset())
        b.part_frame = part_frame
        b.header_spec = a.header
        b.merge_mode = a.merge
        b.long_table_mode = a.long_table or "split"
        b.cell_break = a.cell_break
        b.note_space = a.footnote_space
        b.notes = notes
        b.unify_mode = a.unify
        b.report_widths = fmt == formats[0]   # 열 폭 WARN과 INFO 줄은 형식과 무관하므로 첫 형식에서만 출력
        b.theme = a.theme
        b.doc_title = a.title
        b.divider = divider
        b.n["chapter"] = a.chapter_start - 1   # 부분 원고의 장 번호를 전체 목차에 맞춤
        b.build(copy.deepcopy(elems), footnotes, out)
        lib.release_escapes_in_file(out)
        if fmt == "hwpx":
            fixed = lib.repair_manifest(out)
            if fixed:
                print(f"WARN: 매니페스트 미등록 이미지 {fixed}건 자동 보정")
        return b

    def plan_page_dedupe(fmt: str, out: str) -> tuple[dict[int, int], int]:
        """쪽 중복 각주 정리의 대상을 조판과 쪽 판별의 반복으로 정함. 반환: (인용 순번 → 같은 쪽에 남길 각주의 인용 순번, 유지한 각주 수).
        Why 반복: 각주를 지우면 쪽 배치가 바뀌므로 정리한 문서를 다시 판별하여 대상이 바뀌지 않을 때 확정.
        판별용 조판의 알림은 버림. 호출부가 확정된 대상으로 한 번 더 조판하여 알림을 한 번만 출력"""
        drop, pinned = {}, set()
        for round_no in range(lib.PAGE_DEDUPE_MAX_ROUNDS):
            notes = lib.NoteRegistry(a.footnote_merge, a.footnote_repeat, drop, probe=True)
            with contextlib.redirect_stdout(io.StringIO()):
                b = make(fmt, out, notes)
            if fmt == "hwpx":
                pages, why = lib.hwpx_note_pages(out, b.note_positions), lib.PAGE_DEDUPE_NO_RHWP_PAGES
            else:
                pages, why = lib.docx_note_pages(out, len(notes.keys)), lib.PAGE_DEDUPE_NO_DOCX_PAGES
            if pages is None:
                print(f"INFO: [쪽 중복 각주 정리] {fmt}의 쪽 배치를 판별하지 못해 정리 생략 ({why}). 중복 각주는 그대로 조판")
                return {}, 0
            plan = lib.page_duplicate_plan(notes, pages, pinned)
            if plan == drop:
                return drop, len(pinned)
            if round_no >= lib.PAGE_DEDUPE_FREE_ROUNDS:   # 대상에서 빠진 인용을 다시 넣지 않아 반복을 끝냄
                pinned |= drop.keys() - plan.keys()
            drop = plan
        print(f"INFO: [쪽 중복 각주 정리] {fmt}의 조판과 쪽 판별을 {lib.PAGE_DEDUPE_MAX_ROUNDS}회 반복해도 정리 대상이 정해지지 않아 정리 생략. "
              "중복 각주는 그대로 조판")
        return {}, 0

    def plan_binding(out: str, page_drop: dict[int, int]) -> frozenset | None:
        """제본용 쪽 맞춤(hwpx)에서 앞에 빈 쪽을 둘 단위를 조판과 쪽 조회로 정함. 쪽을 조회하지 못하면 알리고 None을 돌려주어
        작성기가 한 쪽 단위(표지, 제출문) 뒤의 빈 쪽만 삽입. 간지 뒤의 빈 쪽은 조회와 관계없이 삽입
        Why 조판 두 번: 목차와 장이 끝나는 쪽은 조판한 문서를 렌더러가 배치해야 정해짐
        조회용 조판의 알림은 버림. 호출부가 한 번 더 조판하여 알림을 한 번만 출력"""
        with contextlib.redirect_stdout(io.StringIO()):
            b = make("hwpx", out, lib.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop))
        pages = lib.hwpx_binding_pages(out, b.binding_positions)
        if pages is None:
            print(f"INFO: [제본용 쪽 맞춤] hwpx의 쪽 배치를 조회하지 못해 표지, 제출문, 간지 뒤의 빈 쪽만 삽입 ({lib.PAGE_DEDUPE_NO_RHWP_PAGES}). "
                  "목차 뒤와 장 앞의 빈 쪽은 한/글에서 쪽 수를 확인하여 추가")
            return None
        return lib.binding_blanks(pages)

    def binding_notice(fmt: str, b: ProposalLayout, out: str) -> str:
        """제본용 쪽 맞춤의 결과 1줄. hwpx는 빈 쪽을 삽입한 산출 문서의 쪽 배치를 다시 조회하여 홀수 쪽 시작을 확인"""
        if fmt == "docx":
            return (f"제본용 쪽 맞춤 (docx): 홀수 쪽 구역 나눔 {b.binding_sections}개 적용. "
                    "빈 쪽은 Word가 인쇄와 PDF 저장에서 삽입하며 편집 화면에는 표시되지 않음")
        head = f"제본용 쪽 맞춤 (hwpx): 빈 쪽 {b.binding_blank_count}쪽 삽입"
        pages = lib.hwpx_binding_pages(out, b.binding_positions)
        if pages is None:
            return f"{head}. 쪽 배치를 조회하지 못해 홀수 쪽 시작은 한/글에서 확인"
        even = sorted(key for key, page in pages.items() if page % 2)   # 0부터 센 쪽 순번. 홀수 순번이 짝수 쪽
        if even:
            return (f"WARN: [제본용 쪽 맞춤] {head}. 홀수 쪽 시작을 확인하지 못한 단위 {len(even)}건 ({', '.join(even)}). "
                    "렌더링 PNG에서 해당 단위의 첫 쪽을 확인")
        return (f"{head}. 홀수 쪽에 두는 단위(제출문, 목차, 본문, 새 쪽에서 시작하는 장) {len(pages)}곳이 홀수 쪽에서 시작 (rhwp 쪽 배치 기준). "
                "한/글의 쪽 배치가 다른 문서는 한/글에서 빈 쪽을 추가하거나 삭제")

    def plan_toc_pages(fmt: str, out: str, page_drop: dict[int, int]) -> list[int] | None:
        """렌더러 쪽번호를 책갈피 방식의 조판과 쪽 조회로 정함. 반환: 목차 수록 순서의 쪽번호(본문 구역의 첫 쪽이 1)
        쪽을 조회하지 못하거나 쪽을 찾지 못한 항목이 있으면 알리고 None을 돌려주어 호출부가 문서 전체를 책갈피 방식으로 조판
        Why 조판 두 번: 쪽은 조판한 문서를 렌더러가 배치해야 정해짐. 목차는 본문과 다른 구역이므로 쪽번호 글자가 본문 쪽 배치를 바꾸지 않음
        조회용 조판의 알림은 버림. 호출부가 한 번 더 조판하여 알림을 한 번만 출력"""
        with contextlib.redirect_stdout(io.StringIO()):
            b = make(fmt, out, lib.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop))
        names = [name for _, _, name in b.toc_items if name]
        if not names:   # 수록 항목이 없거나 목차 스타일이 없어 목차를 생략한 문서
            return None
        pages, why = lib.toc_pages(out, a.toc_pages)
        missing = [name for name in names if name not in (pages or {})]
        if pages is not None and missing:
            why = f"쪽을 찾지 못한 항목 {len(missing)}건: {', '.join(missing[:lib.TOC_PAGES_MISSING_SHOWN])}"
        if pages is None or missing:
            print(f"INFO: [목차 쪽번호 방식] {fmt}의 쪽을 조회하지 못해 책갈피 방식으로 조판 ({why})")
            return None
        return [pages[name] for name in names]

    if a.footnote_repeat and not a.footnote_merge:
        sys.exit("ERROR: --footnote-repeat는 --footnote-merge와 함께 지정")
    a.footnote_repeat = a.footnote_repeat or lib.DEFAULT_NOTE_REPEAT
    parity = None
    if len(formats) == 2 and a.footnote_page_dedupe:
        # 쪽 중복 각주 정리는 형식마다 다른 렌더러의 쪽 배치로 판별하여 남는 각주가 형식마다 다름. 문단 글자 대조는 정리 전 조판으로 수행
        with contextlib.redirect_stdout(io.StringIO()):
            for fmt in formats:
                make(fmt, f"{out_base}.{fmt}", lib.NoteRegistry(a.footnote_merge, a.footnote_repeat))
        parity = check_parity(f"{out_base}.hwpx", f"{out_base}.docx")
    made = {}
    for fmt in formats:
        out = f"{out_base}.{fmt}"
        page_drop, kept = plan_page_dedupe(fmt, out) if a.footnote_page_dedupe else ({}, 0)
        if binding and fmt == "hwpx":   # 목차 쪽번호 조회보다 먼저 정함. 빈 쪽이 뒤 쪽의 쪽번호를 밀기 때문
            binding_plans[fmt] = plan_binding(out, page_drop)
        toc_pages = plan_toc_pages(fmt, out, page_drop) if a.toc_pages != lib.DEFAULT_TOC_PAGES and not a.part else None
        b = make(fmt, out, lib.NoteRegistry(a.footnote_merge, a.footnote_repeat, page_drop), toc_pages)
        if binding:
            print(binding_notice(fmt, b, out))
        if a.toc and not a.part:   # docx의 쪽은 --toc-pages 값과 관계없이 LibreOffice로 조회
            renderer = None if toc_pages is None else "soffice" if fmt == "docx" else a.toc_pages
            print(lib.toc_notice(b.toc_items, fmt, renderer))
        made[fmt] = out
        note_info = f", 각주 통합 {b.notes.count(lib.NoteState.SCOPE_REPEAT)}건" if a.footnote_merge else ""
        if a.footnote_page_dedupe:
            note_info += f", 쪽 중복 각주 정리 {b.notes.count(lib.NoteState.PAGE_DROP)}건"
        if b.one_line_count:
            note_info += f", 한 줄로 입력 {b.one_line_count}건"
        print(f"OK: {out} (요소 {len(part_elems)}, 각주 {len(footnotes)}{note_info})")
        if kept:
            print(f"INFO: [쪽 중복 각주 정리] 각주 {kept}건은 정리할 때마다 남긴 각주와 다른 쪽으로 옮겨져 유지")
    if len(made) == 2:  # 두 형식 동시 산출: 문단 글자 순서 대조
        diffs = check_parity(made["hwpx"], made["docx"]) if parity is None else parity
        if diffs:
            print(f"WARN: hwpx와 docx 문단 글자 불일치 {len(diffs)}건 (조판 코드 결함 신호)")
            for d in diffs[:5]:
                print("   ", d)
        else:
            print(f"OK: hwpx와 docx 문단 글자 일치 ({len(hwpx_paragraph_texts(made['hwpx'])[0])}문단, 목차 쪽번호 제외)")
    if part_note:
        print(part_note)
    if work and not a.part:   # 구간 문서는 검수용이므로 납품 기록(state.json)을 바꾸지 않음
        st = load_state(work)
        st["stages"]["build"] = datetime.now().isoformat(timespec="seconds")
        for fmt, out in made.items():
            st["files"][fmt] = os.path.abspath(out)
        save_state(work, st)


W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
TOC_NUM_RE = re.compile(r"\t[^\t]*$")   # 목차 쪽 참조의 저장값은 편집기가 계산하는 값이므로 대조에서 제외


HWPX_CAPTION_BELOW = "BOTTOM"   # 개체 아래에 놓이는 캡션의 side 값


def _hwpx_visual_paragraphs(el):
    """문단을 지면에 보이는 순서로 순회. Why: 아래쪽 캡션은 XML에서 개체의 행보다 앞에 저장되어, 문서 순서로 읽으면
    캡션 문단이 표 뒤에 오는 docx와 대조 순서가 어긋남. 위쪽 캡션과 나머지는 문서 순서 그대로"""
    if el.tag == f"{HP}p":
        yield el
    below = []
    for c in el:
        if c.tag == f"{HP}caption" and c.get("side") == HWPX_CAPTION_BELOW:
            below.append(c)
        else:
            yield from _hwpx_visual_paragraphs(c)
    for c in below:
        yield from _hwpx_visual_paragraphs(c)


def hwpx_paragraph_texts(path: str) -> tuple[list[str], list[str]]:
    """hwpx 본문 문단 글자(표 셀과 캡션 포함, 머리말 제외)와 각주 글자. 지면에 보이는 순서"""
    body, notes = [], []
    with zipfile.ZipFile(path) as z:
        for n in sorted(x for x in z.namelist() if re.match(r"Contents/section\d+\.xml$", x)):
            for p in _hwpx_visual_paragraphs(etree.fromstring(z.read(n))):
                anc = {a.tag for a in p.iterancestors()}
                if f"{HP}header" in anc or f"{HP}footer" in anc:
                    continue
                buf = []
                for t in p.iter(f"{HP}t"):
                    owner = next(a for a in t.iterancestors() if a.tag == f"{HP}p")
                    if owner is not p:
                        continue
                    buf.append(t.text or "")
                    buf += ["\t" + (c.tail or "") for c in t if c.tag == f"{HP}tab"]
                text = "".join(buf)
                if text.strip():
                    (notes if f"{HP}footNote" in anc else body).append(text)
    return body, notes


def docx_paragraph_texts(path: str) -> tuple[list[str], list[str]]:
    """docx 본문 문단 글자와 각주 글자. 캡션 번호 필드와 각주 번호 뒤 괄호는 hwpx 자동번호와 맞추려고 뺌"""
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
        fn = etree.fromstring(z.read("word/footnotes.xml")) if "word/footnotes.xml" in z.namelist() else None
    body = []
    for p in root.iter(f"{W_NS}p"):
        buf, after_ref = [], False
        for el in p.iter(f"{W_NS}t", f"{W_NS}tab", f"{W_NS}footnoteReference"):
            if el.tag == f"{W_NS}footnoteReference":
                after_ref = True
            elif any(a.tag == f"{W_NS}fldSimple" for a in el.iterancestors()):
                continue
            elif el.tag == f"{W_NS}tab":
                buf.append("\t")
            elif after_ref and el.text == docx_lib.FOOTNOTE_SUFFIX:
                after_ref = False
            else:
                buf.append(el.text or "")
        if "".join(buf).strip():
            body.append("".join(buf))
    notes = []
    for note in (fn.findall(f"{W_NS}footnote") if fn is not None else []):
        if not note.get(f"{W_NS}type"):
            text = "".join(t.text or "" for t in note.iter(f"{W_NS}t"))
            notes.append(text[len(docx_lib.FOOTNOTE_SUFFIX):].strip())
    return body, notes


def check_parity(hwpx_path: str, docx_path: str) -> list[str]:
    """같은 원고에서 나온 hwpx와 docx의 문단 글자 순서 대조. 차이 목록을 반환 (없으면 일치)"""
    hb, hn = hwpx_paragraph_texts(hwpx_path)
    db, dn = docx_paragraph_texts(docx_path)
    hb, db = [TOC_NUM_RE.sub("", t) for t in hb], [TOC_NUM_RE.sub("", t) for t in db]
    diffs = [f"{i + 1}번째 문단: hwpx '{a[:30]}' docx '{b[:30]}'" for i, (a, b) in enumerate(zip(hb, db)) if a != b]
    if len(hb) != len(db):
        diffs.append(f"문단 수 hwpx {len(hb)} docx {len(db)}")
    if [t.strip() for t in hn] != dn:
        diffs.append(f"각주 hwpx {len(hn)}건 docx {len(dn)}건 불일치")
    return diffs


STATIC_SUFFIX = "_static"   # 정적화 산출 파일명에 붙이는 접미. 제출 파일은 덮어쓰지 않음
STATIC_SCOPE_ALL = "all"    # 종류를 판별한 항목 전체
# 번호 표기를 붙이기 전의 제목 스타일 이름 (역할 → 이름). 이전 버전으로 만든 문서의 목차 정적화에서 항목 종류를 판별
LEGACY_HEADING_STYLES = {"section": "절 제목", "subsection": "항 제목", "ganada": "목 제목"}
STATIC_STYLE_ROLES = {"chapter": "chapter", "section": "section", "subsection": "subsection", "ganada": "ganada",
                      "table_title": "table", "fig_title": "figure", "fig_pos": "figure"}
# 캡션 스타일은 docx의 캡션 문단, 그림 위치 스타일은 표에 담지 않은 그림(lib.FIGURE_IN_TABLE 해제)을 담은 hwpx 문단
REF_STATE_TEXT = {toc_refs.RefState.UPDATED: "갱신됨", toc_refs.RefState.PLACEHOLDER: "자리 표시 값"}


def cmd_toc_static(a):
    """사후 정적화: 제출 파일에서 지정한 종류의 책갈피를 지우고 그 책갈피를 가리키는 쪽 참조를 일반 글자로 바꿈
    쪽번호를 갱신하지 않은 항목(자리 표시 값)은 건너뛰고 알림. Why: 실제 쪽은 한/글과 Word만 계산함"""
    if a.profile in PROFILES:
        # 기본 양식은 산출 유형마다 제목 스타일 이름이 다르므로 모든 기본 프로파일의 이름과 이전 버전의 이름으로 판별
        profiles = [LEGACY_HEADING_STYLES, *PROFILES.values()]
    else:
        profiles = [json.loads(pathlib.Path(a.profile).read_text(encoding="utf-8"))]
    style_kinds = {profile[role]: kind for profile in profiles for role, kind in STATIC_STYLE_ROLES.items() if profile.get(role)}
    items = toc_refs.scan(a.input, style_kinds)
    if not items:
        sys.exit("ERROR: 쪽 참조가 가리키는 책갈피 없음 (목차 쪽번호를 넣지 않았거나 이미 정적화한 파일)")
    for it in items:   # 종류, 쪽번호 저장값, 갱신 상태, 책갈피 이름, 책갈피가 놓인 문단의 글자
        print(f"{it.kind}\t{'|'.join(it.values)}\t{REF_STATE_TEXT[it.state]}\t{it.name}\t{it.text}")
    counts = {k: sum(it.kind == k for it in items) for k in (*toc_refs.KINDS, toc_refs.OTHER)}
    print("항목 종류별 건수: " + ", ".join(f"{k} {n}" for k, n in counts.items() if n))
    if not a.scope:
        print(f"정적화할 범위를 --scope로 지정 (쉼표 구분 또는 {STATIC_SCOPE_ALL}). 파일은 바꾸지 않음")
        return
    allowed = (*toc_refs.KINDS, toc_refs.OTHER)
    wanted = set(toc_refs.KINDS) if a.scope == STATIC_SCOPE_ALL else set(lib.parse_toc_kinds(a.scope, allowed, "--scope"))
    chosen = [it for it in items if it.kind in wanted]
    targets = [it for it in chosen if it.state is toc_refs.RefState.UPDATED]
    skipped = [it for it in chosen if it.state is not toc_refs.RefState.UPDATED]
    if skipped:
        how = "Word에서 Ctrl+A 후 F9로 갱신하여 저장" if toc_refs.is_docx(a.input) else "한/글에서 열어 저장"
        print(f"WARN: 쪽번호를 갱신하지 않은 {len(skipped)}건은 정적화하지 않음. {how}한 파일을 다시 제출: "
              + ", ".join(it.name for it in skipped))
    if not targets:
        print("정적화한 항목 없음. 파일은 바꾸지 않음")
        return
    stem, ext = os.path.splitext(a.input)
    out = a.output or f"{stem}{STATIC_SUFFIX}{ext}"
    if os.path.abspath(out) == os.path.abspath(a.input):
        sys.exit("ERROR: 제출 파일과 같은 경로에는 쓰지 않음. -o로 다른 경로 지정")
    toc_refs.make_static(a.input, out, {it.name for it in targets})
    kept = toc_refs.scan(out, style_kinds)
    print(f"OK: {out} (정적화 {len(targets)}건, 건너뜀 {len(skipped)}건, 책갈피와 쪽 참조 유지 {len(kept)}건)")


MEMO_WHERE_BODY = "본문"


def cmd_memo(a):
    """메모 JSON의 항목마다 문구가 든 문단에 메모를 삽입하고 저장한 파일의 메모를 다시 읽어 출력. JSON을 생략하면 문서의 메모만 출력
    Why 다시 읽기: 검수 렌더러는 메모를 표시하지 않으므로 저장 결과를 이 출력으로 확인함"""
    if not os.path.exists(a.input):
        sys.exit(f"ERROR: 입력 파일 없음 {a.input}")
    if not a.input.lower().endswith(".hwpx"):
        sys.exit(f"ERROR: memo는 hwpx 전용 ({a.input})")
    document_class = lib.hwpx_document_class()
    doc = document_class.open(os.path.abspath(a.input))
    if not a.spec:
        print_memos(hwpx_memo.memos(doc))
        return
    if not os.path.exists(a.spec):
        sys.exit(f"ERROR: 입력 파일 없음 {a.spec}")
    try:
        entries = hwpx_memo.load_spec(a.spec)
    except ValueError as ex:   # JSON 문법 오류도 ValueError
        sys.exit(f"ERROR: 메모 JSON 오류: {ex}")
    before = len(hwpx_memo.memos(doc))
    outcomes = hwpx_memo.attach(doc, entries)
    for i, outcome in enumerate(outcomes, 1):
        print("\n".join(memo_outcome_lines(i, outcome)))
    failed = sum(outcome.result in hwpx_memo.PROBLEMS for outcome in outcomes)
    if failed:   # 일부 항목만 든 파일을 남기지 않도록 저장하지 않음
        sys.exit(f"ERROR: 메모를 삽입하지 못한 항목 {failed}건. 파일은 바꾸지 않음. 메모 JSON을 고친 뒤 재실행")
    added = sum(outcome.result is hwpx_memo.Result.ADDED for outcome in outcomes)
    if not added:
        print("추가한 메모 없음. 파일은 바꾸지 않음")
        return
    out = a.output or a.input
    doc.save(os.path.abspath(out))
    saved = hwpx_memo.memos(document_class.open(os.path.abspath(out)))
    if len(saved) != before + added:
        sys.exit(f"ERROR: 저장한 파일의 메모 {len(saved)}건이 기대한 {before + added}건과 다름 ({out})")
    print_memos(saved)
    print(f"OK: 메모 추가 {added}건, 건너뜀 {len(outcomes) - added}건 → {out}")


def memo_place(candidate) -> str:
    """문단의 자리와 글자 표기. 표 셀의 행과 열은 1부터 센 값"""
    if candidate.where == "cell" and candidate.row is not None:
        where = f"표 셀 {candidate.row + 1}행 {candidate.col + 1}열"
    else:
        where = MEMO_WHERE_BODY if candidate.where == "body" else candidate.where
    return f"[{where}] {hwpx_memo.excerpt(candidate.text)}"


def memo_outcome_lines(i: int, outcome) -> list[str]:
    """메모 JSON 항목 하나의 처리 결과를 출력 줄로 바꿈"""
    result, entry = outcome.result, outcome.entry
    at = entry[hwpx_memo.KEY_AT]
    if result is hwpx_memo.Result.ADDED:
        return [f"메모 {i}: 추가 {memo_place(outcome.target)} ← {hwpx_memo.excerpt(entry[hwpx_memo.KEY_TEXT])}"]
    if result is hwpx_memo.Result.EXISTS:
        return [f"메모 {i}: 건너뜀 (같은 문단에 같은 내용의 메모가 있음) {memo_place(outcome.target)}"]
    if result is hwpx_memo.Result.NOT_FOUND:
        if outcome.elsewhere:
            return [f"ERROR: 메모 {i}: '{at}' 문구가 메모 대상 밖의 자리({', '.join(outcome.elsewhere)})에만 있음. 메모 대상은 본문 문단과 표 셀"]
        return [f"ERROR: 메모 {i}: '{at}' 문구가 든 본문 문단이나 표 셀이 없음"]
    if result is hwpx_memo.Result.REFUSED:
        return [f"ERROR: 메모 {i}: python-hwpx가 메모 삽입을 거부 ({outcome.detail}). match는 문단 안에서 글자 모양이 같은 한 구간에 든 글자로 지정"]
    n = len(outcome.candidates)
    if result is hwpx_memo.Result.AMBIGUOUS:
        head = f"ERROR: 메모 {i}: '{at}' 문구가 든 문단이 {n}개. at 문구를 한 문단에만 나오는 문구로 바꾸거나 nth에 아래 순번을 지정"
    else:
        head = f"ERROR: 메모 {i}: '{at}' 문구가 든 문단은 {n}개이며 nth {entry[hwpx_memo.KEY_NTH]}에 해당하는 문단이 없음"
    return [head] + [f"    {k}. {memo_place(c)}" for k, c in enumerate(outcome.candidates, 1)]


def print_memos(found: list):
    """문서의 메모 목록 출력: 메모가 삽입된 문단의 글자, 메모 내용, 작성자"""
    print(f"문서의 메모 {len(found)}건")
    for k, memo in enumerate(found, 1):
        para = "(문단에 연결되지 않은 메모)" if memo.paragraph_text is None else hwpx_memo.excerpt(memo.paragraph_text)
        author = f" (작성자 {memo.author})" if memo.author else ""
        print(f"  {k}. {para} ← {hwpx_memo.excerpt(memo.text)}{author}")


_ORIGINAL_COL_ALIGNS = lib.col_aligns


def _col_aligns_symbol_neutral(rows: list[list[str]], explicit: list[str | None]) -> list[str]:
    """기호 하나만 있는 셀(비교 매트릭스의 ○, 일정표의 ■)은 열 정렬 결정에서 글머리로 세지 않는다.
    Why: lib는 ○로 시작하는 셀이 있으면 열을 LEFT로 정한다. 기호 열이 ●, ◐와 함께 좌측으로 쏠렸다. 명시 마커는 종전대로 우선."""
    masked = [rows[0]] + [["" if v.strip() in lib.BULLET_PREFIXES else v for v in r] for r in rows[1:]]
    return _ORIGINAL_COL_ALIGNS(masked, explicit)


lib.col_aligns = _col_aligns_symbol_neutral

_ORIGINAL_RENDER_COPY = lib.render_copy


def _cell_bullet_paras(header_xml: str) -> dict[str, str]:
    """셀 안에 놓이는 글머리 스타일(스타일명에 '표' 또는 '요약' 포함, heading BULLET)의 paraPr id → 글머리 문자."""
    bullets = dict(re.findall(r'<hh:bullet id="(\d+)"[^>]*char="([^"]*)"', header_xml))
    out = {}
    for m in re.finditer(r'<hh:paraPr id="(\d+)".*?</hh:paraPr>', header_xml, re.S):
        pp_id, body = m.group(1), m.group(0)
        h = re.search(r'<hh:heading type="BULLET" idRef="(\d+)"', body)
        if h and re.search(rf'<hh:style [^>]*name="[^"]*(?:표|요약)[^"]*"[^>]*paraPrIDRef="{pp_id}"', header_xml):
            out[pp_id] = bullets.get(h.group(1), "◦").replace("\u00ad", "-")
    return out


def _render_copy_with_bullets(src: str, strip_newnum: bool = False) -> str:
    """검수 사본에서 글머리 정의(header.xml)의 소프트 하이픈을 하이픈으로 바꾸고 표 셀과 요약 상자의 글머리를 본문 글자로 넣는다.
    Why: 근사 렌더러는 소프트 하이픈 글머리와 표 셀 안의 글머리를 그리지 않아 계위와 셀 항목이 빈 자리로 보인다. 원본 hwpx는 무변경."""
    work = _ORIGINAL_RENDER_COPY(src, strip_newnum)
    tmp = work + ".tmp"
    with zipfile.ZipFile(work) as zin:
        cell_bullets = _cell_bullet_paras(zin.read("Contents/header.xml").decode("utf-8"))
    with zipfile.ZipFile(work) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            d = zin.read(it.filename)
            if it.filename == "Contents/header.xml":
                d = d.decode("utf-8").replace('char="\u00ad"', 'char="-"').encode("utf-8")
            # rhwp는 셀 글머리를 직접 그리므로 글자 삽입은 soffice 경로(strip_newnum)에만 적용하여 이중 표시를 막는다.
            # 렌더러의 동작은 업데이트에 따라 달라질 수 있으므로 확인한 버전을 적지 않는다. 검수 렌더에서 셀 글머리가 이중으로 보이거나 빠지면 이 분기를 다시 확인한다
            if it.filename.startswith("Contents/section") and it.filename.endswith(".xml") and cell_bullets and strip_newnum:
                t = d.decode("utf-8")
                for pp_id, ch in cell_bullets.items():
                    t = re.sub(rf'(<hp:p [^>]*paraPrIDRef="{pp_id}"[^>]*>.*?<hp:t>)', rf'\g<1>{ch} ', t, flags=re.S)
                d = t.encode("utf-8")
            if it.filename == "mimetype":
                zout.writestr(zipfile.ZipInfo("mimetype"), d, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(it.filename, d)
    os.replace(tmp, work)
    return work


def cmd_render(a):
    lib.render_copy = _render_copy_with_bullets
    return lib.cmd_render(a)


def _run_self(args: list[str]) -> subprocess.CompletedProcess:
    """이 CLI를 하위 프로세스로 실행. Why: build와 render의 sys.exit 오류를 잡아 시험 결과로 기록하기 위함"""
    return subprocess.run([sys.executable, os.path.abspath(__file__), *args], capture_output=True, text=True)


def cmd_selftest(a):
    """표본 원고를 조판하고 렌더링하여 렌더 경로의 동작을 점검. 결과는 state.json checks.render에 기록.
    Why: 렌더러 결함을 컨텍스트 여유가 큰 착수 시점에 발견하여 6단계의 확보 실패를 막음"""
    out_dir = os.path.abspath(os.path.join(a.work, D_SELFTEST))  # Why: state.json 기록 경로를 실행 위치와 무관하게 둠
    os.makedirs(out_dir, exist_ok=True)
    sample_md = os.path.join(out_dir, "표본.md")
    sample_hwpx = os.path.join(out_dir, "표본.hwpx")
    pathlib.Path(sample_md).write_text(SELFTEST_SAMPLE, encoding="utf-8")

    built = _run_self(["build", sample_md, sample_hwpx, "--skeleton", write_default_skeleton(a.work, PROFILES[KINDS[work_kind(None)]["profile"]])])
    if built.returncode != 0 or not os.path.exists(sample_hwpx):
        record(a.work, "render", False, {"stage": "build", "error": (built.stderr or built.stdout)[-400:]})
        sys.exit(f"FAIL[build]: 표본 조판 실패. 의존성 설치 상태 확인 (준비 절)\n{(built.stderr or built.stdout)[-400:]}")

    render_args = (["render", sample_hwpx, "--engine", a.engine] + (["--rhwp", a.rhwp] if a.rhwp else [])
                   + (["--png-mode"] if a.png_mode else []))
    rendered = _run_self(render_args)
    pages_dir = os.path.splitext(sample_hwpx)[0] + "_pages"
    pages = len(glob.glob(os.path.join(pages_dir, "*.png")))
    engine = m.group(1) if (m := re.search(r"OK\[([^\]]+)\]", rendered.stdout)) else ""
    passed = rendered.returncode == 0 and pages >= SELFTEST_MIN_PAGES
    detail = {"stage": "render", "engine": engine, "pages": pages, "png_dir": pages_dir}
    if not passed:
        detail["error"] = (rendered.stderr or rendered.stdout)[-400:]
    record(a.work, "render", passed, detail)
    if not passed:
        sys.exit(f"FAIL[render]: 엔진 {engine or '없음'}, PNG {pages}쪽. 준비 절의 남은 확보 경로나 대체 렌더러로 이동\n{detail['error']}")
    print(f"PASS[{engine}]: 표본 {pages}쪽 렌더링 → {pages_dir}/ (PNG를 열어 글머리, 밴드, 표 표시 확인)")
    # docx 경로: 같은 표본을 docx로 조판하고 LibreOffice로 렌더링. 결과는 checks.render_docx (docx 납품 시에만 관문)
    sample_docx = os.path.join(out_dir, "표본_docx.docx")   # PNG 폴더가 hwpx 표본과 겹치지 않게 이름을 나눔
    built = _run_self(["build", sample_md, sample_docx, "--format", "docx"])
    if built.returncode != 0 or not os.path.exists(sample_docx):
        record(a.work, "render_docx", False, {"stage": "build", "error": (built.stderr or built.stdout)[-400:]})
        print(f"WARN[docx]: 표본 docx 조판 실패. python-docx 설치 확인 (준비 절)\n{(built.stderr or built.stdout)[-400:]}")
        return
    if not lib.find_soffice():
        record(a.work, "render_docx", False, {"stage": "render", "error": "LibreOffice 없음"})
        print("WARN[docx]: LibreOffice 부재로 docx 렌더 검수 불가. docx 납품 시 준비 절의 LibreOffice 설치 수행")
        return
    rendered = _run_self(["render", sample_docx])
    docx_pages_dir = os.path.splitext(sample_docx)[0] + "_pages"
    n_docx = len(glob.glob(os.path.join(docx_pages_dir, "*.png")))
    ok = rendered.returncode == 0 and n_docx >= SELFTEST_MIN_PAGES
    record(a.work, "render_docx", ok, {"stage": "render", "pages": n_docx, "png_dir": docx_pages_dir})
    print(f"{'PASS' if ok else 'WARN'}[docx]: 표본 {n_docx}쪽 렌더링 → {docx_pages_dir}/")


def main():
    ap = argparse.ArgumentParser(description="juja-builder CLI", epilog=lib.CLI_NOTICE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="작업폴더 생성")
    p.add_argument("work")
    p.add_argument("--kind", default="proposal", choices=sorted(KINDS), help="산출 유형: proposal(제안서, 기본), report(사전진단보고서), plan(기획보고서), rnd(연구개발계획서)")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("rfp", help="RFP(hwpx|pdf|docx|md) → 01_RFP원문.md와 요구항목표, 배점표 빈 표")
    p.add_argument("input")
    p.add_argument("work")
    p.set_defaults(func=cmd_rfp)

    p = sub.add_parser("ledger", help="배점표 집계로 섹션대장 생성·갱신")
    p.add_argument("work")
    p.set_defaults(func=cmd_ledger)

    p = sub.add_parser("deck", help="제안 발표자료(pptx|pdf) → 발표자료/ 원문.md와 도식 캡처 재료")
    p.add_argument("input")
    p.add_argument("work")
    p.add_argument("--allow-garbled", action="store_true", help="텍스트 레이어 불완전 PDF를 쪽 PNG 판독 전제로 진행 (유저 결정 시에만)")
    p.set_defaults(func=cmd_deck)

    p = sub.add_parser("figure", help="발표자료 쪽 → 삽입용 도식 PNG (발표자료/figures)")
    p.add_argument("work")
    p.add_argument("page", type=int)
    p.add_argument("--grid", action="store_true", help="자르기 값을 읽기 위한 10%% 눈금 PNG만 생성")
    p.add_argument("--crop", help="좌,상,우,하 백분율 (예: 4,28,97,96)")
    p.add_argument("--name", help="파일명 접미")
    p.add_argument("--no-trim", action="store_true", help="바깥 여백 자동 제거를 끔")
    p.add_argument("--pdf", help="캡처 원천 PDF의 교체. pptx 변환본에서 글자가 넘친 도식을 PowerPoint 저장 PDF에서 캡처")
    p.set_defaults(func=cmd_figure)

    p = sub.add_parser("check", help="rfp | density | volume | wording | tone | numbers | fill | all")
    p.add_argument("what", choices=[*CHECK_NAMES, "all"])
    p.add_argument("work")
    p.add_argument("--file", help="density/volume 대상 원고 1개")
    p.add_argument("--reset-whitelist", action="store_true", help="tone 화이트리스트 재고정 (유저 지시 시에만)")
    p.add_argument("--skip", help="check all에서 뺄 점검 (쉼표 구분. 예: density,wording,tone,numbers). 한국어가 아닌 원고의 한국어 전용 점검에만 사용")
    p.add_argument("--skip-reason", help="--skip 사유. 05_점검기록.md와 state.json에 기록")
    p.add_argument("--labels", help="라벨 파일(JSON). 원고 표기 인식에 적용하고 state.json에 기록 (none은 기록 해제)")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("build", help="작업폴더(원고/*.md 합본) 또는 원고.md → hwpx, docx")
    p.add_argument("input")
    p.add_argument("output", nargs="?", help="산출 경로 (확장자는 --format이 정함)")
    p.add_argument("--profile", default=None, help="proposal | report | plan | 프로파일 JSON 경로 (기본은 작업폴더 산출 유형, 단일 원고는 proposal)")
    p.add_argument("--format", default="hwpx", choices=["hwpx", "docx", "both"], help="산출 형식 (착수 질의 답변). 두 형식은 같은 원고와 같은 양식 정의로 조판")
    p.add_argument("--title", help="본문 첫 줄 문서 제목 (기획보고서. --divider on이면 생략)")
    p.add_argument("--chapter-start", type=int, default=1, help="첫 장 번호 (전체 목차 중 일부 장만 산출할 때 전체 기준 번호)")
    p.add_argument("--divider", choices=["on", "off"], default=None, help="장 간지 (기본: 사전진단보고서 on, 그 밖의 유형 off)")
    p.add_argument("--skeleton", help="스켈레톤 hwpx (기본은 작업폴더/_양식/proposal.hwpx를 실행마다 생성)")
    p.add_argument("--page-break", default="chapter", choices=["chapter", "section", "none"])
    p.add_argument("--long-table", default=None, choices=["engine", "split"], help="긴 표의 기본 처리(착수 질의 답변). split=청크별 표로 분할하고 제목행 반복, engine=한/글 엔진 분할. 장표 대상 표가 있는데 미지정이면 build 중단")
    p.add_argument("--cell-break", action="store_true", help="모든 표를 쪽 경계에서 셀 단위로 나눔 (기본 OFF). 표마다 (쪽 경계: ) 지시 줄로 바꿀 수 있음")
    p.add_argument("--merge", default="auto", choices=["auto", "explicit", "none"])
    p.add_argument("--toc", action="store_true", help="목차 삽입 (기본 OFF). --page-number와 함께 켜면 수록 항목마다 책갈피를 붙이고 쪽번호를 쪽 참조 필드로 기록")
    p.add_argument("--toc-scope", help=f"목차 수록 범위(착수 질의 답변, 쉼표 구분). 기본 {','.join(lib.TOC_SCOPE_DEFAULT)}. "
                                       f"항목: {', '.join(toc_refs.KINDS)}. table과 figure는 번호 캡션만 수록")
    p.add_argument("--toc-pages", default=lib.DEFAULT_TOC_PAGES, choices=list(lib.TOC_PAGE_METHODS),
                   help="목차 쪽번호 방식(착수 질의 답변): bookmark=책갈피와 쪽 참조 필드(기본), rhwp와 soffice=그 렌더러의 쪽 배치로 계산한 쪽번호를 "
                        "일반 글자로 기록. rhwp는 hwpx, soffice는 hwpx(H2Orestart)와 docx. docx는 값과 관계없이 LibreOffice로 계산. "
                        "--toc, --page-number와 함께 지정")
    p.add_argument("--page-number", action="store_true", help="꼬리말 쪽번호 (기본 OFF)")
    p.add_argument("--cover", help='표지: "title=제목;subtitle=부제;date=YYYY. M.;org=기관"')
    p.add_argument("--letter", help="제출문 파일(JSON). 표지와 목차 사이에 제출문 한 쪽을 둠 (유저가 요청한 문서만). "
                                    "키: to 수신인, body 제출 문장, date 일자, org 제출 기관, rep 대표자, people 참여 인력(role, name, rank), title 제목")
    p.add_argument("--binding", action="store_true",
                   help="제본용 쪽 맞춤 (기본 OFF): 표지, 제출문, 목차, 본문, 간지, 새 쪽에서 시작하는 장을 홀수 쪽에서 시작하고 그 사이의 짝수 쪽은 "
                        "머리말, 꼬리말, 쪽번호가 없는 빈 쪽으로 둠. hwpx는 rhwp의 쪽 배치로 빈 쪽의 자리를 정하고 docx는 홀수 쪽 구역 나눔을 사용")
    p.add_argument("--header", help='머리말: "텍스트;align=LEFT|CENTER|RIGHT" (기본 RIGHT)')
    p.add_argument("--source-layout", default=lib.DEFAULT_SOURCE_LAYOUT, choices=list(lib.SOURCE_LAYOUTS),
                   help="표와 그림의 출처 행 줄 나눔(착수 질의 답변): auto=원고에 쓴 줄 그대로(기본), break=출처마다 줄 나눔, inline=한 줄로 이음")
    p.add_argument("--footnote-merge", default=None, choices=list(lib.NOTE_MERGE_SCOPES),
                   help="출처 각주 통합(착수 질의에서 통합이나 통합 생략을 고른 경우에만 지정, 기본 미적용). 범위 안에서 문구가 같은 각주를 첫 각주 하나로 합침. "
                        "범위: square=□, section=절(##), chapter=장(#), document=문서 전체")
    p.add_argument("--footnote-repeat", default=None, choices=list(lib.NOTE_REPEATS),
                   help="출처 각주 통합에서 합쳐진 인용 위치의 표시: number=첫 각주 번호의 상호참조(기본), omit=표시 생략(착수 질의에서 통합 생략을 고른 경우). "
                        "--footnote-merge와 함께 지정")
    p.add_argument("--footnote-space", action="store_true",
                   help="각주 띄어쓰기 (기본 OFF: 각주 번호 뒤에 문구를 붙여 씀): 각주 번호 뒤에 빈칸 1칸을 두고 둘째 줄을 빈칸 뒤 글자의 시작 위치에 맞춤")
    p.add_argument("--keep-next", default=DEFAULT_KEEP_NEXT, choices=list(KEEP_NEXT_CHOICES),
                   help="밴드, 제목, □의 다음 문단과 함께 설정: on=제목을 아래 내용과 같은 쪽에 둠(기본), off=설정 해제. "
                        "근사 렌더러가 이 설정을 반영하지 않으므로 off는 렌더러와 한/글의 쪽 배치를 같게 함. 기본 양식에 적용")
    p.add_argument("--widow-orphan", action="store_true",
                   help="외톨이줄 보호 (기본 OFF): 제목과 본문 계위 문단의 첫 줄이나 마지막 줄 하나만 다른 쪽에 놓이지 않게 함. "
                        "쪽 아래에 빈 줄이 남을 수 있고 hwpx 근사 렌더러는 이 설정을 반영하지 않음. 기본 양식에 적용")
    p.add_argument("--footnote-page-dedupe", action="store_true",
                   help="쪽 중복 각주 정리(착수 질의에서 적용을 고른 경우에만 지정, 기본 미적용). 같은 쪽에 문구가 같은 각주가 둘 이상이면 첫 각주만 남김. "
                        "쪽은 검수 렌더러의 쪽 배치로 판별 (hwpx는 rhwp, docx는 LibreOffice와 poppler)")
    p.add_argument("--unify", default="manual", choices=["manual", "auto"], help="표 폭 통일: manual=원고의 (폭: ...) 지시만 적용(기본), auto=같은 양식 표 자동 그룹 추가")
    p.add_argument("--theme", default=DEFAULT_THEME, choices=sorted(THEMES), help="밴드 색 테마: navy(기본), mono(검정과 회색). 표 서식은 테마와 무관")
    p.add_argument("--labels", help="라벨 파일(JSON). 문서의 고정 문자열, 원고 표기, 언어 태그, 납품 파일명을 덮어씀. 작업폴더면 state.json에 기록 (none은 기록 해제)")
    p.add_argument("--part", help=f"구간 조판: {PART_LIST}는 구간 목록(새 쪽에서 시작하는 단위)만 출력, N 또는 N-M은 그 구간만 조판. "
                                  f"제목 번호와 표 폭 그룹은 전체 문서와 같게 유지하고 표지와 목차는 생략. 산출 경로를 생략하면 작업폴더/{D_PART}/ (대형 문서의 검수용)")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("toc-static", help="산출 이후 정적화: 지정한 항목의 책갈피를 지우고 목차 쪽번호를 일반 글자로 바꾼 사본 생성")
    p.add_argument("input", help="한/글 또는 Word에서 쪽번호를 갱신하여 저장한 hwpx 또는 docx")
    p.add_argument("--scope", help=f"정적화할 항목 종류 (쉼표 구분 또는 {STATIC_SCOPE_ALL}). 생략하면 항목 현황만 출력")
    p.add_argument("-o", "--output", help=f"산출 경로 (기본: 원본 이름에 {STATIC_SUFFIX} 접미)")
    p.add_argument("--profile", default="proposal", help="스타일 이름으로 항목 종류를 판별할 프로파일 (기본 양식은 생략, 발주처 양식은 프로파일 JSON)")
    p.set_defaults(func=cmd_toc_static)

    p = sub.add_parser("memo", help='유저가 요청한 메모 삽입 (hwpx 전용). 메모 JSON [{"at": "문단에 든 문구", "text": "메모 내용"}]. '
                                    "JSON을 생략하면 문서의 메모만 출력")
    p.add_argument("input")
    p.add_argument("spec", nargs="?", help="메모 JSON. 항목 키: at(문단을 찾는 문구), text(메모 내용), match(메모 범위로 지정할 글자, 생략 시 문단 전체), "
                                           "nth(문구가 든 문단이 여럿일 때의 순번, 1부터), author(작성자)")
    p.add_argument("-o", "--output", help="산출 경로 (기본: 입력 파일에 저장)")
    p.set_defaults(func=cmd_memo)

    p = sub.add_parser("render", help="hwpx 또는 docx → PDF + PNG (hwpx_report.py render 위임. docx는 LibreOffice)")
    p.add_argument("input")
    p.add_argument("--outdir")
    p.add_argument("--dpi", type=int, default=lib.RENDER_DPI)
    p.add_argument("--rhwp")
    p.add_argument("--keep-soft-hyphen", action="store_true")
    p.add_argument("--engine", default="auto", choices=["auto", "rhwp", "soffice"])
    p.add_argument("--png-mode", action="store_true", help="rhwp의 쪽 PNG 출력을 쪽 순서대로 담은 PDF 산출 (hwpx의 rhwp 경로에만 적용)")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("selftest", help="표본 원고 조판과 렌더링으로 렌더 경로 점검 (착수 관문, state.json checks.render 기록)")
    p.add_argument("work")
    p.add_argument("--rhwp")
    p.add_argument("--engine", default="auto", choices=["auto", "rhwp", "soffice"])
    p.add_argument("--png-mode", action="store_true", help="rhwp의 쪽 PNG 출력을 쪽 순서대로 담은 PDF 산출 (hwpx의 rhwp 경로에만 적용)")
    p.set_defaults(func=cmd_selftest)

    p = sub.add_parser("skeleton", help="발주처 양식.hwpx → 스켈레톤 + 프로파일 초안 (hwpx_report.py skeleton 위임)")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--section", type=int)
    p.set_defaults(func=lib.cmd_skeleton)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
