#!/usr/bin/env python3
"""hwpx_report.py: Markdown 원고를 참조 양식에서 추출한 스켈레톤 위에 조판하는 단일 CLI.

명령
  build     원고.md → 문서.hwpx          (python-hwpx, 스켈레톤 스타일 참조)
  skeleton  참조.hwpx → 스켈레톤.hwpx     (header.xml + 본문 구역 secPr만 남긴 빈 양식)
  export    문서.hwpx → 원고.md           (python-hwpx-automation to_markdown(rich=True))
  fill      문서.hwpx + 치환.json → 문서   (플레이스홀더 치환, 표 라벨 경로 채우기)
  render    문서.hwpx → PDF + PNG         (rhwp export-pdf + pdftoppm. --png-mode는 rhwp export-png로 PDF 구성)
  check     문서.hwpx 스키마 검증 + rhwp verify 기대값

동작 확인 환경: python-hwpx 7.3.1, python-hwpx-automation 8.3.1, lxml 6.2.1, pillow 13.0.0, python-docx 1.2.0, openpyxl 3.1.5,
Python 3.13.18, poppler 24.02. 설치는 HWPX_PIP_SPEC의 범위와 나머지 패키지의 최신 버전을 먼저 시도하며 위 기록은 회귀 원인 추적용.

형식 고지: 본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.
상표 고지: 한/글, 한컴오피스, HWPX는 한글과컴퓨터의 상표
비제휴 고지: 이 도구는 한글과컴퓨터와 제휴 관계가 없는 독립 도구

Why: 입력 종류마다 조판기를 두면 규범 수정이 N곳에 번지므로 조판기는 이 파일 하나로 두고
     다른 입력(DOCX, XLSX, HWPX)은 Markdown 원고로 먼저 수렴시킨다.
     출력 형식별 차이는 기록 단계에만 둔다. 파서, 인라인 표기, 표 배치 산정, 그림 크기, 목차 순서는 형식 무관 함수로 두고
     docx_report.py(docx 작성기)가 같은 함수를 호출한다.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import uuid
import warnings
import zipfile
from dataclasses import dataclass, field
from enum import Enum
from typing import NamedTuple

import toc_refs

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# python-hwpx는 이름을 삭제하기 전의 버전에서 DeprecationWarning으로 예고한다. 파이썬은 __main__ 밖에서 발생한 이 경고를
# 기본으로 숨기므로 스킬 스크립트와 hwpx 패키지에 귀속된 경고를 표시한다. 예고 문구에 'hwpx' 낱말이 없는 경고가 있어
# 문구 대신 경고가 귀속된 모듈 이름으로 고른다. 실행 옵션 -W가 지정되면 그 지정을 따르도록 필터를 추가하지 않는다.
# proposal.py와 docx_report.py는 이 모듈을 불러오므로 필터는 여기에서 한 번만 설정
if not sys.warnoptions:
    _own_modules = "|".join(re.escape(name[:-3]) for name in os.listdir(SCRIPT_DIR) if name.endswith(".py"))
    warnings.filterwarnings("default", category=DeprecationWarning,
                            module=rf"(__main__|hwpx(_automation)?(\..*)?|{_own_modules})$")

# ═══════════════════════════════════════════════════════════════════════
# 설정부: 조판 수치와 역할·스타일 대응은 모두 여기서만 조정한다
# ═══════════════════════════════════════════════════════════════════════
# Why: 한컴 HWP·OWPML 공개 문서의 이용 조건은 결과물의 유저인터페이스, 매뉴얼, 도움말, 소스에 이 문구 기재를 요구함.
# 문구는 한컴 다운로드 센터(https://www.hancom.com/support/downloadCenter/hwpOwpml) 원문 그대로 유지. CLI --help 하단에 출력
HANCOM_FORMAT_NOTICE = "본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다."
# Why: 상표의 귀속과 비제휴 사실을 밝혀 한글과컴퓨터의 공식 도구로 오인되지 않게 함
HANCOM_TRADEMARK_NOTICE = "한/글, 한컴오피스, HWPX는 한글과컴퓨터의 상표"
HANCOM_AFFILIATION_NOTICE = "이 도구는 한글과컴퓨터와 제휴 관계가 없는 독립 도구"
# CLI --help 하단 출력용. 고지마다 1줄 (RawDescriptionHelpFormatter로 줄바꿈 유지)
CLI_NOTICE = "\n".join((HANCOM_FORMAT_NOTICE, HANCOM_TRADEMARK_NOTICE, HANCOM_AFFILIATION_NOTICE))
# python-hwpx와 python-hwpx-automation의 지원 범위 (하한 이상, 상한 미만).
# Why 범위: 두 패키지는 공개 이름을 major 경계에서만 삭제하므로 상한은 다음 major. 하한은 이 스크립트의 동작을 확인한 버전
HWPX_VERSION_RANGE = ("7.3.1", "8")
HWPX_AUTOMATION_VERSION_RANGE = ("8.3.1", "9")
HWPX_PIP_SPEC = '"python-hwpx>={},<{}" "python-hwpx-automation>={},<{}"'.format(*HWPX_VERSION_RANGE, *HWPX_AUTOMATION_VERSION_RANGE)
# 범위 안의 새 버전에서 실패할 때 재설치하는 동작 확인 버전
HWPX_VERIFIED_PIP_SPEC = f'"python-hwpx=={HWPX_VERSION_RANGE[0]}" "python-hwpx-automation=={HWPX_AUTOMATION_VERSION_RANGE[0]}"'
ASSET_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "assets")

# 역할(role) → 스켈레톤 스타일명. numbering: manual=번호를 본문에 기입, auto=개요번호가 붙음
PROFILES = {
    "chapter": {  # 장 체계 문서 (제N장 / N.N / N.N.N / 가. / □ / ❍ / - / ․ / ※)
        "numbering": "manual",
        "chapter_format": "제{n}장 {t}",
        "section_format": "{c}.{s} {t}",          # 1.1 제목
        "subsection_format": "{c}.{s}.{ss} {t}",  # 1.1.1 제목
        "caption_prefix": "{c}-",  # <표 1-3>, [그림 1-3]. 장마다 번호 재시작
        "chapter": "장 제목", "section": "절 제목", "subsection": "항 제목", "ganada": "목 제목",
        "square": "논점", "circle": "주장", "dash": "근거", "dot": "상세", "note": "주석",
        "table_pos": "표 위치", "table_cell": "표 본문", "table_cell_left": "표 본문 왼쪽",
        "table_title": "표 캡션", "unit": "단위", "source": "출처",
        "fig_pos": "그림 위치", "fig_title": "그림 캡션", "body": "바탕글",
        "toc_chapter": "목차 장", "toc_section": "목차 절",  # 선택: --toc 목차
        "table_cell_bullet": "표 글머리", "table_cell_dash": "표 하이픈",  # 선택: 셀 글머리 줄
    },
    "flat": {  # 장 구분 없는 문서 (N.N / N.N.N / 가. / □ / ◦ / - / ․ / *)
        "numbering": "manual",           # 단독 문서: 1. 2. 단독 숫자와 가나다 (개요 번호 대신 본문 기입)
        "chapter_format": "{t}",
        "section_format": "{s}. {t}",              # 1. 제목
        "subsection_format": "{s}.{ss} {t}",       # 1.1 제목
        "caption_prefix": "",  # <표 3>, [그림 3]
        "chapter": "제목",  # 장 구분 없는 문서: # 은 문서 제목 (가운데, 20pt 굵게)
        "section": "1.1", "subsection": "1.1.1", "ganada": "가. 제목",
        "square": "□ 내용", "circle": "◦ 내용", "dash": "- 내용", "dot": "․ 내용", "note": "* 내용",
        "table_pos": "표 위치", "table_cell": "표 내용", "table_cell_left": "표 내용",
        "table_title": "표 제목", "unit": "단위", "source": "출처",
        "fig_pos": "그림위치", "fig_title": "그림 제목", "body": "바탕글",
    },
}

# 표 조판 규범 (HWPUNIT). Why: ○ 계위 본문 시작선보다 표 좌측이 돌출하면 계위와 어긋나 보인다
TABLE_INDENT_MARGIN = 1500      # 본문 폭에서 뺄 계위 들여쓰기 (표 폭 상한 = 본문 폭 - 이 값)
TABLE_MIN_RATIO = 0.5           # 표 폭 하한 (상한 대비). 라벨 2-3열 표의 과소 폭 방지
COL_MIN_W = 3000                # 열 최소 폭 (약 10.6mm)
COL_UNIT_W = 500                # 가중 1단위(반각 1자) 폭, 표 글자 10pt 기준 (한글 1자 = 2단위)
COL_PAD_W = 1800                # 열별 좌우 여백 + 글리프 오차 여유
COL_SEARCH_STEPS = 40           # 열 폭 기준선 이분 탐색 횟수 (HWPUNIT 1 미만까지 수렴)
CELL_MARGIN = (510, 510, 141, 141)  # 셀 안쪽 여백 좌, 우, 위, 아래 (HWPUNIT)
FIGURE_CELL_MARGIN_TB = 510     # 그림 셀 안쪽 위아래 여백 (HWPUNIT). 좌우 여백과 같은 값. 그림과 출처 행 사이의 간격을 확보하도록 표 기본값보다 넓게 둠
CELL_UNIT_W = 500               # 행 높이 추정용 가중 1단위 폭 (표 글자 10pt)
FIG_CAPTION_SIDE = "BOTTOM"    # 그림 캡션 위치 (TOP | BOTTOM)
MERGE_LABEL_COLS = 2            # 선행 라벨 열 중 세로 병합 대상 최대 열 수 (연속 동일값 병합 관행)
LONG_TABLE_ROWS = 25            # 초과 시 글자취급 해제 + 엔진 분할 + 제목행 반복
# 표의 쪽 경계 나눔 방식. 한/글 표 속성 '쪽 경계에서'의 세 선택지와 같음
PAGE_SPLIT_CELL = "cell"        # 셀 단위로 나눔: 행 사이에서만 나눔
PAGE_SPLIT_LINE = "line"        # 나눔: 셀 안의 줄 사이에서도 나눔
PAGE_SPLIT_NONE = "none"        # 나누지 않음: 표 전체를 한 쪽에 둠
# 쪽 경계 지시 줄의 값 → 나눔 방식. 값은 빈칸을 뺀 뒤 대조
PAGE_SPLIT_WORDS = {"셀단위나눔": PAGE_SPLIT_CELL, "셀단위로나눔": PAGE_SPLIT_CELL, "cell": PAGE_SPLIT_CELL,
                    "나눔": PAGE_SPLIT_LINE, "line": PAGE_SPLIT_LINE,
                    "나누지않음": PAGE_SPLIT_NONE, "none": PAGE_SPLIT_NONE}
# HWPX 표의 pageBreak 값. TABLE이 행 사이에서만 나누는 값이고 CELL이 셀 안의 줄 사이에서도 나누는 값 (이름과 뜻이 엇갈림)
HWPX_PAGE_BREAK = {PAGE_SPLIT_CELL: "TABLE", PAGE_SPLIT_LINE: "CELL"}
# 장표(engine)에 기록해 온 나눔 방식. 쪽 경계 지시 줄과 --cell-break가 없는 장표의 산출물을 그대로 유지하기 위한 값
LONG_TABLE_PAGE_SPLIT = PAGE_SPLIT_LINE
HEADER_FILL = "#D9D9D9"         # 표 머리글 배경 (정책보고서 관행 값)
# 강조 셀: 표의 (강조: 열 N) 또는 (강조: 행 N) 지시 줄이 지정한 본문 열이나 본문 행 하나. 옅은 회색 채움과 굵은 글자로 조판
# Why 열이나 행 하나: 강조한 셀이 많으면 강조 효과가 사라지므로 표마다 결론을 담은 열이나 행 하나로 제한
EMPHASIS_FILL = "#F2F2F2"       # 강조 셀 채움 (표 머리글보다 옅은 회색)
DIAGRAM_TITLE_MARK = "# "       # 상자 도식 표에서 상자 제목 칸의 첫머리에 기입하는 표기
DIAGRAM_FLOW_SYMBOLS = "▶◀▲▼"   # 상자 사이의 진행 기호. 이 기호만 있는 칸과 빈 칸은 테두리 없이 조판
DIAGRAM_SIDES = ["top", "bottom", "left", "right"]   # 상자 칸은 표 바깥선 규칙과 관계없이 사방 테두리
EMPHASIS_AXES = {"열": "col", "행": "row"}   # 강조 지시 줄의 값: 열 N 또는 행 N (N은 1부터. 행은 머리글 행을 뺀 본문 행 번호)
EMPHASIS_VALUE_RE = re.compile(r"^(열|행)\s*(\d+)$")
BORDER_WIDTH_MM = 0.15          # 셀 선 굵기 (정책보고서 관행 값)
BORDER_COLOR = "#000000"
# Why: 표 좌우 바깥선을 비우는 것이 정책보고서 관행. 좌측 끝 셀은 왼선, 우측 끝 셀은 오른선 없음
EDGE_OPEN_SIDES = True
FIGURE_IN_TABLE = True          # 그림을 투명 1열 표에 넣고 표의 번호 유형을 그림으로 지정 (수동 편집 관행)
ROW_BASE_H = 2000               # 1줄 행 높이 (한/글은 내용에 맞춰 자동 확장하므로 최소값 성격)
ROW_LINE_H = 1400               # 접힘·개행 1줄 추가분
NUMERIC_CELL = re.compile(r"^[-+±(]?[\d,]+(?:\.\d+)?%?\)?$")
BULLET_PREFIXES = ("·", "•", "ㆍ", "∙", "○", "◦", "❍", "□", "■", "※", "- ", "▪")
NULL_CELL_MARKS = ("-",)       # 값이 없는 셀의 표기. 열 정렬과 관계없이 가운데 정렬 (cell_align)

# 그림 크기 규범 (mm, 본문 폭 약 170mm 기준). Why: 좌우를 가득 채운 그림은 본문 계위와 어긋나 보이고
# 세로형은 한 쪽을 넘긴다. 가로형은 폭, 정사각형은 폭, 세로형은 높이로 상한을 둔다
IMG_LANDSCAPE_W_MM = 140.0      # 비율 1.4 이상
IMG_SQUARE_W_MM = 90.0          # 비율 0.8 초과 1.4 미만
IMG_PORTRAIT_H_MM = 110.0       # 비율 0.8 이하
IMG_DEFAULT_DPI = 96.0
IMG_URL_TIMEOUT = 20
COVER_TOP_LINES = 8             # 표지 제목 위 빈 줄 수
COVER_TITLE_PT = 2400           # 표지 제목 24pt
COVER_SUB_PT = 1600             # 부제 16pt
COVER_DATE_PT = 1400            # 일자 14pt
COVER_ORG_PT = 1600             # 기관 16pt
COVER_GAP_LINES = 14            # 일자와 기관 사이 빈 줄 수
# 제출문 (build --letter): 표지와 목차 사이의 한 쪽. 제목, 수신인, 제출 문장, 일자, 기관, 참여 인력 표 순서
LETTER_TOP_LINES = 3            # 제출문 제목 위 빈 줄 수
LETTER_GAP_LINES = 3            # 제목, 수신인, 제출 문장, 일자, 참여 인력 표 사이 빈 줄 수
LETTER_TITLE_PT = 2000          # 제출문 제목 20pt
LETTER_TO_PT = 1500             # 수신인 15pt
LETTER_BODY_PT = 1400           # 제출 문장 14pt
LETTER_DATE_PT = 1400           # 일자 14pt
LETTER_ORG_PT = 1600            # 기관 16pt
LETTER_REP_PT = 1300            # 대표자 13pt. 기관명보다 작은 보통 굵기
LETTER_PEOPLE_PT = 1300         # 참여 인력 13pt
LETTER_PEOPLE_WIDTHS = (0.26, 0.22, 0.34)   # 참여 인력 표의 열 폭(구분, 성명, 직급). 본문 폭에 대한 비율
LETTER_PEOPLE_ROW_H = 2600      # 참여 인력 표의 행 높이
BINDING_CHAPTER_KEY = "chapter{n}"   # 제본용 쪽 맞춤에서 새 쪽에서 시작하는 장의 이름 (n은 장 번호). 앞부분 단위의 이름은 letter, toc, body
HEADER_ALIGNS = ("LEFT", "CENTER", "RIGHT")   # 머리말 정렬값 (build --header의 align)
TOC_TAB_POS = 48100             # 목차 스타일의 오른쪽 점선 탭 위치 (스켈레톤 tabPr 값)
TOC_SUB_INDENT = 3000           # 목차 소절 들여쓰기 (절 1500의 2배, 정책보고서 관행 값)
TOC_UNIT_W = (700, 600)         # 목차 탭 폭 추정용 가중 1단위 폭 (장, 절). 한/글은 탭을 다시 계산하므로 근사 렌더러 표시용
TOC_LIST_INDENT = 0             # 표 목차와 그림 목차 항목의 왼쪽 여백 (목차 절 스타일 여백을 덮어씀)
# 목차 수록 범위 (build --toc-scope). 종류는 제목 4수준, 밴드 2종, 번호 캡션이 붙은 표와 그림. 값은 toc_refs.KINDS와 같은 순서
TOC_SCOPE_DEFAULT = ("chapter", "section", "table", "figure")
TOC_LIST_KINDS = {"table": "toc.tables", "figure": "toc.figures"}   # 별도 목차로 싣는 종류 → 목차 제목 라벨 키
# 목차 항목의 왼쪽 여백 (HWPUNIT). 장은 목차 장 스타일, 그 밖은 목차 절 스타일에 이 여백을 적용
TOC_INDENT = {"chapter": 0, "section": 1500, "subsection": TOC_SUB_INDENT, "ganada": 4500, "module": TOC_SUB_INDENT, "task": 4500}
# 목차 쪽번호 방식 (build --toc-pages). bookmark는 책갈피와 쪽 참조 필드로 기록. rhwp와 soffice는 그 렌더러의 쪽 배치로 계산한 쪽번호를 일반 글자로 기록
TOC_PAGE_METHODS = ("bookmark", "rhwp", "soffice")
DEFAULT_TOC_PAGES = "bookmark"
TOC_PAGE_RENDERERS = {"rhwp": "rhwp", "soffice": "LibreOffice"}   # build 출력 줄에 쓰는 렌더러 표기
TOC_PAGES_MISSING_SHOWN = 5     # 쪽을 찾지 못한 항목을 알릴 때 이름을 보이는 항목 수
BOOKMARK_DROP_CHARS = ";?#"     # HWPX 책갈피 이름에서 지우는 문자. 쪽 참조의 경로 값에서 구분 문자와 표식으로 쓰는 문자
DOCX_BOOKMARK_MAX = 40          # Word 책갈피 이름 길이 상한
DOCX_BOOKMARK_NAME = "toc_{n:03d}_{slug}"   # 밑줄로 시작하는 이름은 Word가 숨은 책갈피로 다루므로 쓰지 않음
CAPTION_GAP = 850               # 캡션과 표 사이 간격 (python-hwpx 기본값, 실코퍼스 다수 값)
BLOCK_GAP_LINES = 0             # 표·그림 블록 앞뒤 빈 문단 수. 간격은 표위치·그림위치 스타일의 문단 여백이 담당
# 글자취급을 해제한 장표 앞뒤의 바탕글 빈 문단 수. 해제된 표는 본문과 따로 배치되어 표위치 문단 여백만으로는 앞뒤 문단과 붙어 보임
LONG_TABLE_GAP_LINES = 1
# 출처 각주 통합 범위 (build --footnote-merge): □, 절(##), 장(#), 문서 전체
NOTE_MERGE_SCOPES = ("square", "section", "chapter", "document")
NOTE_SCOPE_HEADING_LEVEL = {"section": 2, "chapter": 1}   # 이 수준 이상의 제목에서 범위가 바뀜
# 출처 각주 통합 범위 안 반복 인용의 표시 (build --footnote-repeat): number는 첫 각주 번호의 상호참조, omit은 표시 생략
NOTE_REPEATS = ("number", "omit")
DEFAULT_NOTE_REPEAT = "number"
# 쪽 중복 각주 정리 (build --footnote-page-dedupe)의 조판과 쪽 판별 반복 횟수.
# 각주를 지우면 뒤쪽 쪽 배치가 바뀌므로 대상은 문서 앞쪽부터 차례로 정해짐. 자유 반복은 매번 대상을 처음부터 다시 정하는 구간.
# 자유 반복 안에 정해지지 않으면 대상에서 빠진 인용을 다시 넣지 않는 방식으로 바꾸어 반복을 끝냄. 상한은 그 뒤에도 정해지지 않는 경우의 안전값
PAGE_DEDUPE_FREE_ROUNDS = 12
PAGE_DEDUPE_MAX_ROUNDS = 30
# 쪽 중복 각주 정리의 docx 쪽 판별용 책갈피 (n은 인용 순번). 판별용 조판에만 기록하고 납품 문서에는 남기지 않음
# 이름은 글자와 숫자로만 구성. PDF 목적지 이름으로 옮겨질 때 밑줄 등의 문자는 다른 표기로 바뀜
NOTE_PROBE_BOOKMARK = "jujanoteprobe{n}"
NOTE_PROBE_ID_BASE = 2000000    # 판별용 책갈피 id 시작값. 목차 책갈피, 각주 책갈피 id와 겹치지 않는 범위
# 아래는 스크립트 작성 시점의 LibreOffice PDF 내보내기 옵션과 poppler 명령 이름. 책갈피를 PDF 목적지로 기록하고 목적지의 쪽을 조회.
# 설치된 버전에서 판별 생략 알림이 나오면 같은 기능의 옵션과 명령을 찾아 값만 교체
SOFFICE_PDF_EXPORT = "pdf:writer_pdf_Export"
SOFFICE_PDF_EXPORT_DESTS = 'pdf:writer_pdf_Export:{"ExportBookmarksToPDFDestination":{"type":"boolean","value":"true"}}'
# 홀수 쪽 구역 나눔(build --binding의 docx)으로 생긴 빈 쪽을 PDF에 포함하는 내보내기 옵션. 내보내기 옵션 묶음에 더함
SOFFICE_PDF_KEEP_BLANK = '"IsSkipEmptyPages":{"type":"boolean","value":"false"}'
PDF_DESTS_COMMAND = ("pdfinfo", "-dests")
PDF_TEXT_COMMAND = ("pdftotext",)   # PDF 글자를 쪽 구분 문자와 함께 출력하는 poppler 명령. 목차 쪽번호 방식이 hwpx 조회용 사본의 표식 글자를 찾는 데 사용
PDF_PAGE_SEPARATOR = "\f"           # PDF_TEXT_COMMAND 출력의 쪽 구분 문자
CROSSREF_FIELD_ID = "628650598"  # 한/글 상호참조 필드의 종류 id (제어 id "%xrf"의 정수 표기)

# 라벨: 문서에 찍히는 고정 문자열, 원고에서 인식하는 표기, docx 언어 태그. 기본값은 현행 한국어 표기
# 라벨 파일(JSON, proposal.py `build --labels`)이 일부 키를 덮어씀. 빠진 키는 기본값, 모르는 키는 ERROR
# Why 표 1곳과 접근 함수(label): 언어별 분기 없이 라벨 파일만으로 다른 언어 문서를 만들고, 덮어쓰기가 없으면 종전과 같은 문서를 만듦
LABEL_DEFAULTS = {
    # 제목 번호 서식. None은 활성 프로파일 값(chapter_format, chapter_label, section_format, subsection_format, item_format)
    "formats": {"chapter": None, "chapter_label": None, "section": None, "subsection": None, "item": None},
    "letters": {"items": "가나다라마바사아자차카타파하", "format": "{x}."},   # 가나다 계위의 글자 순서와 표기. 서식의 {g}
    "toc": {"title": "목  차", "tables": "표 목차", "figures": "그림 목차"},
    "letter": {"title": "제 출 문"},   # 제출문 제목 (build --letter). 제출문 파일의 title이 덮어씀
    # 캡션: 번호 캡션 <표 1-1>의 낱말(label)과 괄호(open, close), Word 번호 필드 이름(seq, None이면 label)
    "caption": {"table": {"label": "표", "open": "<", "close": ">", "seq": None},
                "figure": {"label": "그림", "open": "[", "close": "]", "seq": None}},
    # 원고 표기: 출처 줄(출처:, (출처)), 단위 줄((단위: )), 표 캡션(<표>), 그림 캡션([그림]). 덮어쓰기는 기본 표기에 추가만 함
    "notation": {"source": ["출처", "자료", "주"], "unit": ["단위"], "table": ["표"], "figure": ["그림"]},
    # docx 기본 글자 언어 (w:lang). 라틴 ko-KR은 LibreOffice가 영문 낱말과 숫자 중간(3,|456)에서 줄을 바꾸므로 en-US
    "language": {"latin": "en-US", "east_asia": "ko-KR"},
    "output": {"proposal": "제안서", "report": "사전진단보고서", "plan": "기획보고서", "rnd": "연구개발계획서"},   # 산출 유형별 납품 파일명
}
FORMAT_PROFILE_KEYS = {"chapter": "chapter_format", "chapter_label": "chapter_label", "section": "section_format",
                       "subsection": "subsection_format", "item": "item_format"}
# 서식별 자리 표시. n 장 번호, r 로마자 장 번호, c 장, s 절, ss 항, g 가나다 글자(letters.format 적용), i 목 번호, t 제목
FORMAT_FIELDS = {"chapter": ("n", "r", "t"), "chapter_label": ("n", "r"), "section": ("c", "s", "t"),
                 "subsection": ("c", "s", "ss", "g", "t"), "item": ("i", "g", "t")}
# 출처 행의 줄 나눔. 원고에서 출처 구분 기호로 끝낸 출처 줄은 다음 줄과 같은 출처 행을 이룸
SOURCE_SEP = ";"
SOURCE_LAYOUTS = ("auto", "break", "inline")   # auto=원고에 쓴 줄 그대로, break=출처마다 줄 나눔, inline=한 줄로 이음
DEFAULT_SOURCE_LAYOUT = "auto"
SOURCE_SPLIT_RE = re.compile(rf"(?<={re.escape(SOURCE_SEP)})\s+")   # 출처 구분 기호 뒤의 빈칸과 줄 경계
# 출처 표기 폭의 상한 계산에 쓰는 글자 폭 (글자 크기 배수). 한글, 한자, 주석 표지는 전각, 그 밖은 반각
FULLWIDTH_EM = 1.0
HALFWIDTH_EM = 0.5
SOURCE_LABEL_GAP_EM = 0.25      # 출처 행에서 출처 표기 폭의 상한에 더하는 간격 (글자 크기 배수)
# 표와 그림 아래 투명 행에서 주석 줄을 출처 줄과 구별하는 표지. 유니코드 동아시아 폭 분류는 모호(A)이나 한글 글꼴에서 한글과 같은 전각 폭으로 그려짐
NOTE_ROW_MARKS = ("※",)
# 조판 조정 줄. 값은 스타일 값 대비 증감(%p)이므로 양식의 글자 모양과 줄 간격이 달라도 같은 표기를 씀
FIT_RE = re.compile(r"^\(\s*조판\s*조정\s*(시작|끝|begin|end)?\s*(?:[:：]\s*(.*))?\)$")
DIRECTIVE_LINE_RE = re.compile(r"^\([^()]*[:：][^()]*\)$")   # 괄호 지시 줄 ((단위: ), (폭: ), (장표: ), (삽입: ) 등). 괄호 한 쌍이 줄 전체를 감싸고 안에 쌍점이 있는 줄
# 요약 상자 지시 줄 '(요약 상자: 문장)'. 닫는 괄호는 줄의 마지막 글자. 요약 문장 안에 괄호가 올 수 있어 DIRECTIVE_LINE_RE와 따로 판별. 요약 상자 요소로의 전환은 proposal.py
SUMMARY_LINE_RE = re.compile(r"^\(\s*요약\s*상자\s*[:：]\s*(.*?)\s*\)$")
EMPHASIS_SENTENCE_RE = re.compile(r"^\(\s*강조\s*문장\s*[:：]\s*(.*?)\s*\)$")   # 강조 문장 지시 줄 '(강조 문장: 문장)'. 요약 상자 지시 줄과 같은 형태의 독립 요소이며 결론 한 문장을 회색 상자에 담음
FIT_ITEM_RE = re.compile(r"^(.+?)\s*([+-]?\d+(?:\.\d+)?)\s*(?:%p|%)?$")   # 조판 조정 줄의 항목 하나 ('장평 -3')
FIT_KEYS = {"장평": "ratio", "자간": "spacing", "줄간격": "line", "ratio": "ratio", "spacing": "spacing", "line": "line",
            "글자크기": "size", "size": "size", "칸여백": "margin", "margin": "margin",   # 글자 크기와 칸 여백은 표의 칸에만 적용
            "그림크기": "figure", "figuresize": "figure"}   # 그림 크기는 그림에만 적용
FIT_RANGE_WORDS = {"시작": "begin", "끝": "end", "begin": "begin", "end": "end"}
FIT_BOUNDS = {"ratio": (50, 200), "spacing": (-50, 50), "line": (50, 500),   # 한/글이 받는 값의 범위 (%)
              "size": (7, 20), "margin": (10, 200),   # 표 글자 크기(pt)와 칸 안쪽 여백(기준 여백 대비 %)의 범위
              "figure": (50, 200)}   # 그림의 기준 크기 대비 범위 (%). 확대는 본문 폭에서 한 번 더 제한 (fit_figure)
# 조판 조정 줄의 한 줄로 입력 항목. 값 없이 항목 이름만 쓰고 표는 뒤에 열 번호, 행 번호, 부속 행 이름을 붙일 수 있음 ('한 줄', '한 줄 3-6열', '한 줄 2-4행', '한 줄 출처')
FIT_ONE_LINE = "oneline"                                  # 조판 조정에 담는 키. 값은 항목마다의 대상(OneLine)을 담은 튜플
FIT_ONE_LINE_WORDS = ("한 줄로 입력", "한 줄", "one line")   # 항목 이름. 낱말 사이 빈칸은 유무와 관계없이 일치 (긴 이름부터 대조)
FIT_COLUMN_WORDS = ("열", "cols", "col", "columns")        # 열 번호에 붙여 쓰거나 띄어 쓸 수 있는 낱말
FIT_ROW_WORDS = ("행", "rows", "row")                      # 행 번호에 붙여 쓰거나 띄어 쓸 수 있는 낱말
# 표와 그림에 붙는 부속 행의 이름. 부속 행은 표의 전체 폭에 걸친 한 칸이므로 번호 대신 이름으로 지정 ('한 줄 출처')
FIT_ATTACHED_WORDS = {"단위": "unit", "unit": "unit", "출처": "source", "source": "source", "주석": "note", "note": "note"}
FIT_ATTACHED_KINDS = ("unit", "source", "note")
ONE_LINE_RE = re.compile(r"^(?:%s)(?![A-Za-z])\s*(.*)$" % "|".join(r"\s*".join(map(re.escape, w.split())) for w in FIT_ONE_LINE_WORDS),
                         re.IGNORECASE)
ONE_LINE_SPAN_RE = re.compile(r"^(\d+)(?:-(\d+))?(\D*)$")   # 번호 하나('3') 또는 구간('3-6')과 뒤에 붙여 쓴 낱말('3-6열')
HWPX_LINE_WRAP_SQUEEZE = "SQUEEZE"   # 한 줄로 입력의 저장값 (문단 모양과 셀의 lineWrap). 한/글이 자간을 줄여 글자를 한 줄에 담음
# 한 줄로 입력의 알림 기준. 글자를 한 줄에 담는 데 필요한 압축 폭의 추정값이 기준을 넘으면 build가 WARN으로 알림
# Why 자간 -6: 나눔바른고딕 한글은 글자 폭 0.892em에 글자 모양의 평균 폭이 0.83em이므로 자간 -6% 부근부터 이웃 글자가 맞닿음 (글꼴 파일의 글자 폭과 윤곽선 폭 기준)
ONE_LINE_WARN_SPACING = -6      # hwpx: 한/글이 줄이는 자간의 추정값 (%)
# Why 장평 90: 이보다 좁은 글자는 주변 문단과 글자 폭이 구별됨
ONE_LINE_WARN_RATIO = 90        # docx: build가 계산하여 기록하는 장평 (%)
ONE_LINE_DOCX_SLACK = 0.02      # docx의 한 줄로 입력이 장평을 계산할 때 줄 폭에서 남기는 여유 (줄 폭 대비 비율). 글자 폭 추정의 오차로 글자가 다음 줄로 넘어가지 않게 함
ONE_LINE_SAMPLE_CHARS = 20      # 한 줄로 입력 알림 줄에 표시하는 문구의 글자 수 상한
# 글자 폭 추정용 나눔바른고딕 글자 폭 (글자 크기 배수). 한 줄로 입력의 압축 폭과 각주 내어쓰기 폭 계산에 사용. 굵은 글꼴도 같은 폭
# 표에 없는 글자는 동아시아 전각과 모호 폭 문자(한글, 한자, 기호)는 한글 폭, 그 밖은 반각 폭으로 셈
GLYPH_EM = {
    '!': 0.446, '"': 0.297, '#': 0.583, '$': 0.583, '%': 0.892, '&': 0.892, "'": 0.297, '(': 0.446, ')': 0.446,
    '*': 0.446, '+': 0.583, ',': 0.297, '-': 0.583, '.': 0.297, '/': 0.446, '0': 0.583, '1': 0.583, '2': 0.583,
    '3': 0.583, '4': 0.583, '5': 0.583, '6': 0.583, '7': 0.583, '8': 0.583, '9': 0.583, ':': 0.297, ';': 0.297,
    '<': 0.446, '=': 0.583, '>': 0.446, '?': 0.669, '@': 1.052, 'A': 0.644, 'B': 0.627, 'C': 0.639, 'D': 0.721,
    'E': 0.596, 'F': 0.554, 'G': 0.71, 'H': 0.718, 'I': 0.247, 'J': 0.41, 'K': 0.626, 'L': 0.529, 'M': 0.884, 'N': 0.71,
    'O': 0.752, 'P': 0.586, 'Q': 0.752, 'R': 0.61, 'S': 0.592, 'T': 0.621, 'U': 0.696, 'V': 0.635, 'W': 0.961,
    'X': 0.617, 'Y': 0.611, 'Z': 0.594, '[': 0.446, '\\': 0.961, ']': 0.446, '^': 0.434, '_': 0.446, '`': 0.297,
    'a': 0.56, 'b': 0.588, 'c': 0.49, 'd': 0.588, 'e': 0.559, 'f': 0.34, 'g': 0.588, 'h': 0.592, 'i': 0.244, 'j': 0.301,
    'k': 0.53, 'l': 0.244, 'm': 0.892, 'n': 0.592, 'o': 0.577, 'p': 0.588, 'q': 0.588, 'r': 0.383, 's': 0.475,
    't': 0.357, 'u': 0.592, 'v': 0.53, 'w': 0.788, 'x': 0.528, 'y': 0.53, 'z': 0.473, '{': 0.446, '|': 0.446, '}': 0.446,
    '~': 0.669, '·': 0.446, '‘': 0.303, '’': 0.303, '“': 0.446, '”': 0.446,
}
HANGUL_EM = 0.892               # 한글 1자 폭 (글자 크기 배수)
SPACE_GLYPH_EM = 0.224          # 글꼴의 빈칸 폭 (글자 크기 배수). Word가 그리는 빈칸 폭
SPACE_EM = 0.5                  # 한/글의 빈칸 폭 (글자 크기 배수). 스켈레톤 글자 모양이 글꼴 빈칸 폭을 쓰지 않아 글자 크기의 절반. docx는 빈칸에 자간을 더해 같은 폭으로 맞춤
KEEP_NEXT_STYLE_NAMES: frozenset = frozenset()   # 기본 양식에서 다음 문단과 함께 설정을 가지는 제목 스타일의 이름. 설정을 끈 문서의 쪽 끝 제목 점검에 쓰며 proposal.py가 설정부의 스타일 표로 채움
LINE_PERCENT_FALLBACK = 100     # 줄 간격이 글자 크기 대비 %가 아닌 스타일의 줄 높이 추정에 쓰는 값 (%)
SOURCE_PAREN_EXCLUDE = ("주",)   # 괄호형 출처 표지에서 뺄 표기. (주)는 주식회사 약칭이므로 출처 줄로 보지 않음
LANG_TAG_RE = re.compile(r"[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*")
_labels: dict = json.loads(json.dumps(LABEL_DEFAULTS))   # 현재 라벨 (기본값 사본에 load_labels의 덮어쓰기 반영)

# rhwp 렌더러
RHWP_RELEASE_PAGE = "https://github.com/edwardkim/rhwp/releases/latest"
RENDER_DPI = 80
PART_REVIEW_PAGES = 50   # render가 구간 검수 안내 줄을 출력하는 쪽 수 기준 (이 값을 넘는 렌더)

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
MANUAL_SYMBOLS = {"square": "□ ", "circle": "○ ", "dash": "- ", "dot": "ㆍ ", "note": "※ "}


# ═══════════════════════════════════════════════════════════════════════
# 1. Markdown 파서: 원고를 (kind, payload) 요소 목록으로 정규화
# ═══════════════════════════════════════════════════════════════════════
@dataclass
class Element:
    kind: str                # heading square circle dash dot note table image pagebreak
    text: str = ""
    level: int = 0           # heading: 1-4, bullet: 들여쓰기 순위
    data: dict = field(default_factory=dict)


HEADING_RE = re.compile(r"^(#{1,4})\s+(.*)$")
BULLET_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
IMAGE_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
IMAGE_TEXT_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")   # 본문 글자 안에 남은 그림 표기 (그림으로 읽지 못한 줄의 린트)
TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
FOOTNOTE_DEF_RE = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
NUM_PREFIX_RE = re.compile(r"^(제\s*\d+\s*장|\d+(?:\.\d+)*\.?|[가-힣]\.)\s+")
SQUARE_MARK = ("□", "■", "☐")
CIRCLE_MARK = ("○", "❍", "◦", "ㅇ")
NOTE_MARK = ("※", "*")


def label(key: str):
    """라벨 값. key는 점 경로 ("toc.title", "caption.table", "notation.source")"""
    v = _labels
    for k in key.split("."):
        v = v[k]
    return v


def letter_label(i: int) -> str:
    """가나다 계위의 i번째 글자 표기 (기본 "가.")"""
    items = label("letters.items")
    return label("letters.format").format(x=items[(i - 1) % len(items)])


def apply_format_labels(profile: dict) -> dict:
    """formats.* 덮어쓰기를 프로파일 사본에 반영. 값이 None인 키는 프로파일 값을 유지"""
    out = dict(profile)
    for k, pk in FORMAT_PROFILE_KEYS.items():
        if _labels["formats"][k] is not None:
            out[pk] = _labels["formats"][k]
    return out


def _alt(tokens: list[str]) -> str:
    """표기 목록을 정규식 택일로 바꿈. 긴 표기를 앞에 두어 앞부분 일치를 막음"""
    return "|".join(re.escape(t) for t in sorted(tokens, key=len, reverse=True))


def _compile_notation():
    """원고 표기 정규식을 현재 라벨로 다시 만듦. 기본 라벨이면 종전 정규식과 같은 결과"""
    global CAPTION_RE, FIG_CAPTION_RE, UNIT_RE, SOURCE_RE, SOURCE_PAREN_RE
    n = _labels["notation"]
    paren = _alt([t for t in n["source"] if t not in SOURCE_PAREN_EXCLUDE])
    CAPTION_RE = re.compile(rf"^[<＜]\s*(?:{_alt(n['table'])})\s*[^>＞]*[>＞]\s*(.*)$")
    FIG_CAPTION_RE = re.compile(rf"^\[\s*(?:{_alt(n['figure'])})\s*[^\]]*\]\s*(.*)$")
    UNIT_RE = re.compile(rf"^\(\s*(?:{_alt(n['unit'])})\s*[:：].*\)$")
    SOURCE_RE = re.compile(rf"^(?:[(（]\s*(?:{paren})\s*[)）]|(?:{_alt(n['source'])})\s*[:：])")
    SOURCE_PAREN_RE = re.compile(rf"^[(（]\s*({paren})\s*[)）]\s*")   # (출처) 표기를 "출처: "로 바꾸는 자리


_compile_notation()


def load_labels(path: str) -> list[str]:
    """라벨 파일(JSON)을 기본값 위에 덮어씀. 빠진 키는 기본값. 모르는 키와 형식 오류는 모아서 ERROR로 중단
    notation.*는 기본 표기에 추가만 함(기본 표기는 계속 인식). 반환: 덮어쓴 키 목록"""
    global _labels
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        sys.exit(f"ERROR: 라벨 파일을 읽지 못함 {path} ({ex})")
    merged = json.loads(json.dumps(LABEL_DEFAULTS))
    errors: list[str] = []
    changed: list[str] = []

    def walk(src, dst: dict, base: dict, prefix: str):
        if not isinstance(src, dict):
            errors.append(f"{prefix or '최상위'}: JSON 객체 필요")
            return
        for k, v in src.items():
            key = f"{prefix}.{k}" if prefix else k
            if k not in base:
                errors.append(f"모르는 키 '{key}' (이 자리의 키: {', '.join(base)})")
            elif isinstance(base[k], dict):
                walk(v, dst[k], base[k], key)
            elif isinstance(base[k], list):  # 원고 표기: 기본 표기 뒤에 추가
                vals = [v] if isinstance(v, str) else v
                if not isinstance(vals, list) or not all(isinstance(x, str) and x.strip() for x in vals):
                    errors.append(f"{key}: 문자열 또는 문자열 목록 필요")
                    continue
                dst[k] = list(dict.fromkeys(base[k] + [x.strip() for x in vals]))
                changed.append(key)
            elif key == "letters.items" and isinstance(v, list) and v and all(isinstance(x, str) and x for x in v):
                dst[k] = v
                changed.append(key)
            elif not isinstance(v, str):
                errors.append(f"{key}: 문자열 필요")
            else:
                dst[k] = v
                changed.append(key)
    walk(data, merged, LABEL_DEFAULTS, "")
    sample = {"n": 1, "r": "Ⅰ", "t": "T", "c": 1, "s": 1, "ss": 1, "g": "g", "i": 1}
    for k, fields in FORMAT_FIELDS.items():
        fmt = merged["formats"][k]
        if fmt is None:
            continue
        try:
            fmt.format(**{f: sample[f] for f in fields})
        except (KeyError, IndexError, ValueError):
            errors.append(f"formats.{k}: 쓸 수 있는 자리 표시는 {', '.join('{' + f + '}' for f in fields)}")
    try:
        merged["letters"]["format"].format(x="g")
    except (KeyError, IndexError, ValueError):
        errors.append("letters.format: 쓸 수 있는 자리 표시는 {x}")
    if not merged["letters"]["items"]:
        errors.append("letters.items: 글자 1개 이상 필요")
    for kind, cap in merged["caption"].items():
        if not (cap["seq"] or cap["label"]).strip():
            errors.append(f"caption.{kind}: label이 빈 문자열이면 seq(Word 번호 필드 이름) 필요")
    for k, v in merged["language"].items():
        if not LANG_TAG_RE.fullmatch(v):
            errors.append(f"language.{k}: 언어 태그 형식(예: ko-KR) 필요 '{v}'")
    for k, v in merged["output"].items():
        if not v.strip() or re.search(r"[\\/]", v):
            errors.append(f"output.{k}: 경로 구분자 없는 파일명 필요 '{v}'")
    if errors:
        sys.exit(f"ERROR: 라벨 파일 {path} 오류 {len(errors)}건\n" + "\n".join(f"   {e}" for e in errors))
    _labels = merged
    _compile_notation()
    return changed


def _strip_marker(text: str, marks: tuple[str, ...]) -> str | None:
    for m in marks:
        if text.startswith(m):
            return text[len(m):].lstrip()
    return None


def _note_text(text: str) -> str | None:
    """주석 기호(※, *)를 뗀 주석 문구. 주석 줄이 아니면 None.
    Why: '*'는 주석 기호와 강조 표기에 함께 쓰이므로 강조 표기(**굵게**, *기울임*)로 시작하는 줄은 서술로 읽음"""
    if text.startswith("**") or ((m := INLINE_RE.match(text)) and m.group().startswith("*")):
        return None
    return _strip_marker(text, NOTE_MARK)


def parse_markdown(path: str) -> tuple[list[Element], dict[str, str]]:
    lines = hold_escapes(pathlib.Path(path).read_text(encoding="utf-8")).splitlines()
    footnotes: dict[str, str] = {}
    indents = sorted({len(m.group(1).expandtabs(4)) for ln in lines
                      if (m := BULLET_RE.match(ln))})
    elems: list[Element] = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()
        i += 1
        if not stripped:
            continue
        if m := FOOTNOTE_DEF_RE.match(stripped):
            footnotes[m.group(1)] = m.group(2)
            continue
        if stripped == "---":
            elems.append(Element("pagebreak"))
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
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and UNIT_RE.match(lines[i].strip()) and not tbl.data.get("unit"):
                tbl.data["unit"] = lines[i].strip()  # 표 뒤에 쓴 단위 줄도 표 위 단위 행으로
                i += 1
            elems.append(tbl)
            continue
        if m := IMAGE_RE.match(stripped):
            elems.append(Element("image", m.group(1).strip(),
                                 data={"path": release_escapes(m.group(2).strip()), "base": os.path.dirname(path)}))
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
        if m := FIT_RE.match(stripped):
            elems.append(Element("fit", stripped, data={"range": FIT_RANGE_WORDS.get(m.group(1)), "spec": m.group(2) or ""}))
            continue
        if stripped.startswith(">"):  # 인용 줄은 내용으로 역할 분류 (출처 표기면 출처, 아니면 주석)
            body = stripped.lstrip("> ").strip()
            kind = "source" if SOURCE_RE.match(body) else "note"
            if kind == "source":
                body, i = _read_source(lines, i, body)
            elems.append(Element(kind, SOURCE_PAREN_RE.sub(r"\1: ", body)))
            continue
        if SOURCE_RE.match(stripped):
            stripped, i = _read_source(lines, i, stripped)
            elems.append(Element("source", SOURCE_PAREN_RE.sub(r"\1: ", stripped)))
            continue
        if (t := _strip_marker(stripped, SQUARE_MARK)) is not None:
            elems.append(Element("square", t))
            continue
        if (t := _note_text(stripped)) is not None:
            if SOURCE_RE.match(t):
                t, i = _read_source(lines, i, t)
            elems.append(Element("note", t))
            continue
        if m := BULLET_RE.match(raw):
            indent = len(m.group(1).expandtabs(4))
            rank = indents.index(indent) if indent in indents else len(indents)
            body = m.group(2).strip()
            if (t := _strip_marker(body, CIRCLE_MARK)) is not None:
                elems.append(Element("circle", t))
            elif (t := _strip_marker(body, SQUARE_MARK)) is not None:
                elems.append(Element("square", t))
            elif (t := _note_text(body)) is not None:
                elems.append(Element("note", t))
            else:
                kind = ("circle", "dash", "dot")[min(rank, 2)]
                elems.append(Element(kind, body))
            continue
        if (t := _strip_marker(stripped, CIRCLE_MARK)) is not None:
            elems.append(Element("circle", t))
            continue
        elems.append(Element("circle", stripped))  # 일반 문단은 ○ 서술로 처리
    return _apply_fit(elems), footnotes


def _read_source(lines: list[str], i: int, first: str) -> tuple[str, int]:
    """출처 구분 기호로 끝난 출처 줄의 다음 줄을 같은 출처 행의 줄로 이어 읽는다. 줄 경계는 '\\n'으로 남긴다"""
    parts = [first]
    while parts[-1].endswith(SOURCE_SEP) and i < len(lines) and _is_source_tail(lines[i]):
        parts.append(lines[i].strip().lstrip("> ").strip())
        i += 1
    return "\n".join(parts), i


def _is_source_tail(line: str) -> bool:
    """출처 행에 이어 붙일 수 있는 줄. 빈 줄과 다른 원고 표기로 시작하는 줄은 제외"""
    s = line.strip().lstrip("> ").strip()
    if not s or s == "---" or s.startswith(("|", "#", "!")) or BULLET_RE.match(line):
        return False
    if DIRECTIVE_LINE_RE.match(s) or FIT_RE.match(s) or SUMMARY_LINE_RE.match(s) or EMPHASIS_SENTENCE_RE.match(s):
        return False
    if _strip_marker(s, SQUARE_MARK + CIRCLE_MARK + NOTE_MARK) is not None:
        return False
    return not any(rx.match(s) for rx in (SOURCE_RE, CAPTION_RE, FIG_CAPTION_RE, FOOTNOTE_DEF_RE))


def source_lines(text: str, layout: str) -> list[str]:
    """출처 행의 조판 줄. auto는 원고에 쓴 줄 그대로, break는 출처마다 한 줄, inline은 한 줄로 이음"""
    if layout == "break":
        return SOURCE_SPLIT_RE.split(text)
    lines = text.split("\n")
    return lines if layout == "auto" else [" ".join(lines)]


ROW_BREAK_RE = re.compile(r"[ \t]*<br>[ \t]*")   # 출처 행과 ※ 주석 행의 강제 줄바꿈 표기. 앞뒤 빈칸은 줄 끝과 줄 머리에 남지 않게 함께 제거


def row_breaks(text: str) -> str:
    """투명 행 문구의 <br> 표기를 강제 줄바꿈('\\n')으로 바꾼다. 출처 줄 나눔 방식을 적용한 뒤에 바꾸므로 이어쓰기 고정에서도 유지됨.
    Why: 줄 정리의 줄바꿈 처리. 1-2글자만 넘어간 줄을 의미 단위의 앞에서 나누어 명칭이 어색하게 갈라지지 않게 함"""
    return ROW_BREAK_RE.sub("\n", text)


def source_text(text: str, layout: str) -> str:
    """출처 표기로 시작하는 문구를 줄 나눔 방식에 맞춘 문구로 바꾼다 (줄 경계는 '\\n'). 그 밖의 부기는 그대로 둔다"""
    return "\n".join(source_lines(text, layout)) if SOURCE_RE.match(text) else text


def source_label(text: str) -> tuple[str, str]:
    """출처 행 문구를 출처 표기('자료:')와 뒤 문구로 나눈다. 출처 표기가 없는 문구는 표기를 빈 문자열로 돌려준다"""
    m = SOURCE_RE.match(text)
    return (m.group(0), text[m.end():].lstrip(" ")) if m else ("", text)


def row_label(text: str) -> tuple[str, str]:
    """투명 행 문구를 앞 표기(출처 표기 '자료:' 또는 주석 표지 '※')와 뒤 문구로 나눈다. 표기가 없는 문구는 표기를 빈 문자열로 돌려준다.
    Why: 두 표기 모두 뒤에 탭을 두고 내어쓰기하여 둘째 줄을 첫 줄 문구의 시작 위치에 맞춤. 표지는 본문 글자로 남아 한/글에서 일반 글자처럼 수정 가능"""
    label, body = source_label(text)
    mark = "" if label else next((m for m in NOTE_ROW_MARKS if text.startswith(m)), "")
    return (mark, text[len(mark):].lstrip(" ")) if mark else (label, body)


def label_hang_hu(label: str, size_hu: float, ratio: float = 100, spacing: float = 0) -> int:
    """출처 표기나 주석 표지 폭의 상한에 간격을 더한 내어쓰기 폭 (HWPUNIT). 투명 행의 둘째 줄을 첫 줄 문구의 시작 위치에 맞춘다.
    첫 줄 문구는 탭으로 같은 위치에 놓이므로 글꼴마다 다른 글자 폭은 표기 뒤 간격이 흡수한다"""
    em = sum(FULLWIDTH_EM if _weighted_len(ch) == 2 or ch in NOTE_ROW_MARKS else HALFWIDTH_EM for ch in label)
    return math.ceil(size_hu * (em * ratio + len(label) * spacing) / 100 + size_hu * SOURCE_LABEL_GAP_EM)


def source_row_height(text: str, line_h: float) -> int:
    """출처 행의 최소 높이 (HWPUNIT). 줄을 나눈 출처 행은 둘째 줄부터 스타일의 줄 높이만큼 높인다"""
    return round(ROW_BASE_H + line_h * text.count("\n"))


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
        word_axis = "cols" if token in FIT_COLUMN_WORDS else "rows" if token in FIT_ROW_WORDS else None
        if word_axis:
            if pending:   # '3-6 열'처럼 번호 뒤에 띄어 쓴 낱말
                picked[word_axis].update(pending)
                pending = []
            elif not (after_name and word_axis == "rows"):   # '출처 행'의 '행'은 부속 행 이름에 속한 낱말
                axis = word_axis
            after_name = False
            continue
        after_name = False
        name = next((token[:-len(w)] for w in FIT_ROW_WORDS if token.endswith(w) and token[:-len(w)] in FIT_ATTACHED_WORDS), token)
        if name in FIT_ATTACHED_WORDS:
            attached.add(FIT_ATTACHED_WORDS[name])
            after_name = True
            continue
        span = ONE_LINE_SPAN_RE.match(token)
        if span is None or int(span.group(1)) < 1 or int(span.group(2) or span.group(1)) < int(span.group(1)):
            return None
        numbers = range(int(span.group(1)), int(span.group(2) or span.group(1)) + 1)
        suffix = span.group(3)
        suffix_axis = "cols" if suffix in FIT_COLUMN_WORDS else "rows" if suffix in FIT_ROW_WORDS else None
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
        key = FIT_KEYS.get(re.sub(r"\s+", "", m.group(1)).lower()) if m else None
        if key is None:
            bad.append(piece)
        else:
            vals[key] = float(m.group(2))
    if specs:
        vals[FIT_ONE_LINE] = tuple(parse_one_line(s) for s in specs)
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
                issues.append(f"[조판 조정 값] '{once_text}'의 그림 크기 항목은 바로 다음 요소가 그림이 아니어서 적용되지 않음. 대상 그림 줄 바로 앞에 기재")
            if issues:
                e.data["fit_issues"], issues = issues, []
            once = None
            out.append(e)
            continue
        vals, bad = parse_fit(e.data["spec"])
        issues += [f"[조판 조정 값] '{e.text}'의 '{p}'를 읽지 못함. 항목(장평, 자간, 줄 간격, 그림 크기)과 증감 값을 '장평 -3, 자간 -2' 형식으로 기재. "
                   "한 줄로 입력은 '한 줄', '한 줄 3-6열', '한 줄 2-4행', '한 줄 출처' 형식으로 기재" for p in bad]
        if e.data["range"] == "end":
            if ranged is None:
                issues.append(f"[조판 조정 구간] '{e.text}' 앞에 시작 줄이 없음")
            ranged = None
        elif e.data["range"] == "begin":
            ranged = vals
        else:
            once, once_text = vals, e.text
    if ranged is not None:
        issues.append("[조판 조정 구간] 끝 줄이 없어 시작 줄의 조정이 문서 끝까지 적용됨. 구간 뒤에 끝 줄 추가 필요")
    if issues and out:
        out[-1].data.setdefault("fit_issues", []).extend(issues)
    return out


def fit_value(key: str, base: float, fit: dict | None) -> float:
    """스타일 값에 조판 조정의 증감을 더한 값 (장평, 자간, 줄 간격). 한/글이 받는 범위 안으로 제한"""
    low, high = FIT_BOUNDS[key]
    return min(high, max(low, base + (fit or {}).get(key, 0)))


def fit_char_scale(fit: dict | None) -> float:
    """조판 조정의 장평과 자간 증감이 글자 폭에 주는 배율 (스켈레톤 기준값 장평 100%, 자간 0%). 표 행의 줄 수 추정에 곱한다"""
    return (fit_value("ratio", 100, fit) + fit_value("spacing", 0, fit)) / 100


def fit_size_scale(base_pt: float, fit: dict | None) -> float:
    """조판 조정의 글자 크기 증감(pt)이 표 글자 크기에 주는 배율. 칸의 줄 수와 행 높이 추정에 곱한다"""
    return fit_value("size", base_pt, fit) / base_pt if base_pt and (fit or {}).get("size") else 1.0


def fit_cell_margin(fit: dict | None) -> tuple:
    """조판 조정의 칸 여백 증감(%p)을 반영한 칸 안쪽 여백 (좌, 우, 위, 아래)"""
    if not (fit or {}).get("margin"):
        return CELL_MARGIN
    scale = fit_value("margin", 100, fit) / 100
    return tuple(round(v * scale) for v in CELL_MARGIN)


def fit_row_pad_scale(fit: dict | None, height_scale: float) -> float:
    """조판 조정의 칸 여백 증감(%p)이 행의 위아래 여유에 주는 배율. 행 높이에 곱하는 배율(height_scale)로 나누어 여유에는 칸 여백 증감만 남긴다"""
    if not (fit or {}).get("margin") or not height_scale:
        return 1.0
    return fit_value("margin", 100, fit) / 100 / height_scale


def fit_line_scale(base: float | None, fit: dict | None) -> float:
    """조판 조정의 줄 간격 증감이 줄 높이에 주는 배율. 표 행의 최소 높이에 곱한다"""
    return fit_value("line", base, fit) / base if base and (fit or {}).get("line") else 1.0


def one_line_cells(fit: dict | None, nrow: int, ncol: int) -> frozenset:
    """한 줄로 입력을 적용할 표의 칸 (행, 열, 0부터). 행 번호는 머리글 행을 포함한 표의 행.
    항목 하나에 열과 행을 함께 지정하면 겹치는 칸, 한쪽만 지정하면 그 열이나 행의 모든 칸, 지정이 없으면 모든 칸. 여러 항목의 대상은 모두 적용.
    병합한 칸은 병합의 첫 칸(왼쪽 위)의 위치로 판단"""
    cells: set[tuple[int, int]] = set()
    for item in (fit or {}).get(FIT_ONE_LINE) or ():
        if not item.picks_cells:
            continue
        rows = range(nrow) if item.rows is None else [r - 1 for r in item.rows if r <= nrow]
        cols = range(ncol) if item.cols is None else [c - 1 for c in item.cols if c <= ncol]
        cells.update((r, c) for r in rows for c in cols)
    return frozenset(cells)


def one_line_attached(fit: dict | None) -> frozenset:
    """한 줄로 입력을 적용할 부속 행의 종류 (unit, source, note). 이름을 적은 종류와 대상 지정이 없는 항목의 모든 종류"""
    kinds: set[str] = set()
    for item in (fit or {}).get(FIT_ONE_LINE) or ():
        kinds.update(FIT_ATTACHED_KINDS if item.whole else item.attached)
    return frozenset(kinds)


def attached_row_kind(text: str) -> str:
    """표와 그림 아래 투명 행의 종류. 주석 표지로 시작하는 행은 note, 그 밖의 행은 source"""
    return "note" if not source_label(text)[0] and any(text.startswith(m) for m in NOTE_ROW_MARKS) else "source"


def chunk_fit(fit: dict | None, start: int, count: int) -> dict | None:
    """물리 분할한 청크 표의 조판 조정. 한 줄로 입력의 행 번호를 청크의 행 번호로 옮긴다.
    청크는 머리글 행(1행) 뒤에 원래 표의 start행(0부터)부터 count개 행을 둔 표. 청크 밖의 행 번호는 뺀다"""
    items = (fit or {}).get(FIT_ONE_LINE)
    if not items:
        return fit
    moved = tuple(item if item.rows is None else OneLine(
        item.cols, frozenset(1 if r == 1 else r - start + 1 for r in item.rows if r == 1 or start < r <= start + count), item.attached) for item in items)
    return {**fit, FIT_ONE_LINE: moved}


def glyph_em(ch: str, space_em: float) -> float:
    """글자 1자의 폭 (글자 크기 배수, 장평 100% 기준). 빈칸은 형식별 폭(space_em), 그 밖은 나눔바른고딕 글자 폭"""
    if ch == " ":
        return space_em
    if ch in GLYPH_EM:
        return GLYPH_EM[ch]
    return HANGUL_EM if unicodedata.east_asian_width(ch) in ("W", "F", "A") else HALFWIDTH_EM


def text_width(text: str, size_hu: float, ratio: float = 100, spacing: float = 0, space_em: float = SPACE_EM) -> float:
    """글자를 한 줄로 늘어놓은 폭의 추정값 (HWPUNIT). 글자 폭은 글자 크기 x (글꼴 폭 x 장평 + 자간).
    빈칸은 장평과 관계없이 space_em 폭으로 셈 (한/글의 고정 빈칸과 docx가 자간으로 맞춘 빈칸)"""
    shown = "".join(seg for kind, seg in inline_segments(text) if kind != "footnote")
    return sum(size_hu * ((space_em if ch == " " else glyph_em(ch, space_em) * ratio / 100) + spacing / 100) for ch in shown)


def squeeze_spacing(text: str, size_hu: float, ratio: float, spacing: float, room: float) -> float:
    """글자를 폭 room의 한 줄에 담는 데 필요한 자간 증감의 추정값 (%p, 0 이하). 이미 한 줄에 담기는 글자는 0.
    한/글의 한 줄로 입력은 자간을 줄여 글자를 한 줄에 담으므로 이 값으로 압축의 정도를 추정.
    넘친 폭을 글자 수와 글자 크기로 나눈 값이 글자마다 줄일 자간"""
    count = len("".join(seg for kind, seg in inline_segments(text) if kind != "footnote"))
    over = text_width(text, size_hu, ratio, spacing) - room
    return -over * 100 / (count * size_hu) if count and over > 0 else 0.0


def squeeze_ratio(text: str, size_hu: float, ratio: float, spacing: float, room: float) -> float:
    """글자를 폭 room의 한 줄에 담는 데 필요한 장평 증감의 추정값 (%p, 0 이하의 정수). 이미 한 줄에 담기는 글자는 0.
    글자 폭의 합에서 장평에 비례하는 부분(글꼴 폭 x 장평)만 줄어들므로 빈칸과 자간이 차지하는 폭을 뺀 나머지 폭의 비율로 계산.
    장평은 정수 %로 기록하므로 내림"""
    total = text_width(text, size_hu, ratio, spacing)
    scaled = text_width(text.replace(" ", ""), size_hu, ratio, 0)   # 장평에 비례하는 폭 (빈칸과 자간 제외)
    if total <= room or scaled <= 0:
        return 0.0
    return min(0.0, math.floor(ratio * (room - (total - scaled)) / scaled) - ratio)


def squeezed(fit: dict | None, delta: float) -> dict | None:
    """장평 증감 delta를 더한 조판 조정. 한 줄로 입력을 장평으로 옮겨 적는 형식(docx)이 조판 조정의 장평과 같은 경로로 기록"""
    return {**(fit or {}), "ratio": (fit or {}).get("ratio", 0) + delta} if delta else fit


def note_prefix_em(number: str, suffix: str, space_em: float) -> float:
    """각주 번호, 번호 뒤 문자, 빈칸 1칸의 폭 (글자 크기 배수). 각주 번호 뒤에 빈칸을 둔 각주의 둘째 줄을 빈칸 뒤 글자에 맞추는 내어쓰기 폭"""
    return sum(glyph_em(ch, space_em) for ch in number + suffix) + space_em


def one_line_warning(found: list[tuple[float, str]], title: str | None, item: str, limit: float) -> str:
    """한 줄로 입력의 압축 폭이 알림 기준을 넘은 대상의 WARN 줄. found는 (추정값, 문구) 목록, title은 표 제목(문단은 None), item은 자간 또는 장평"""
    value, sample = min(found)
    sample = "".join(seg for kind, seg in inline_segments(sample) if kind != "footnote")[:ONE_LINE_SAMPLE_CHARS]
    tail = ("압축 폭이 크므로 렌더링 PNG에서 글자의 겹침과 폭을 확인하고 압축이 부자연스러우면 줄 정리에서 고른 단계의 수단이나 열 폭 조정으로 대체 "
            "(SKILL.md 조판 절의 한 줄로 입력)")
    if title is None:
        return f"WARN: [한 줄로 입력] '{sample}' 추정 {item} {value:.0f}% (알림 기준 {limit}% 미만). {tail}"
    return (f"WARN: [한 줄로 입력] 표 '{title}'의 칸 {len(found)}개가 알림 기준 {limit}% 미만의 {item} 필요 "
            f"(최저 추정 {item} {value:.0f}%, '{sample}'). {tail}")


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
    caption, unit = None, None
    for k in range(len(elems) - 1, max(len(elems) - 3, -1), -1):  # 표 앞 2줄 안의 캡션과 (단위) 줄을 순서 무관하게 흡수
        if elems[k].kind == "unit" and unit is None:
            unit = elems.pop(k).text
        elif elems[k].kind == "table_caption" and caption is None:
            caption = elems.pop(k).text
        else:
            break
    return Element("table", caption or "", data={"rows": cells, "aligns": aligns, "unit": unit})


# ═══════════════════════════════════════════════════════════════════════
# 2. 원고 린트: 조판 전에 원고 결함을 알린다 (변환은 계속 진행)
# ═══════════════════════════════════════════════════════════════════════
SHORT_SECTION_ELEMS = 8  # 절(##)당 요소 수가 이 값 미만이면 쪽 나눔 시 여백만 남을 가능성


def lint(elems: list[Element], long_table: str | None = None) -> list[str]:
    """원고 린트. long_table은 build에 지정한 --long-table 값 (지정하면 장표 알림이 질의 대신 적용 결과 보고)"""
    issues = []
    prev_level = 0
    sec_sizes, cur = [], None
    for e in elems:
        issues += e.data.get("fit_issues", [])
        if e.kind == "heading" and e.level <= 2:
            if cur is not None:
                sec_sizes.append(cur)
            cur = 0
        elif cur is not None:
            cur += 1
    if cur is not None:
        sec_sizes.append(cur)
    if sec_sizes:
        short = sum(1 for n in sec_sizes if n < SHORT_SECTION_ELEMS)
        issues.append(f"[쪽 나눔 HITL] 장과 절 {len(sec_sizes)}개 중 짧은 절 {short}개 (요소 {SHORT_SECTION_ELEMS}개 미만): "
                      f"기본값 chapter 유지. 유저가 쪽 나눔 변경을 요청하면 --page-break section|none")
    for idx, e in enumerate(elems):
        if e.kind == "heading":
            if e.level > prev_level + 1 and prev_level:
                issues.append(f"[헤더 건너뜀] '{e.text[:30]}' (#{prev_level} 다음에 #{e.level})")
            prev_level = e.level
        if e.kind in ("square", "circle", "dash", "dot", "note"):
            if any(kind != "code" and IMAGE_TEXT_RE.search(seg) for kind, seg in inline_segments(e.text)):
                issues.append(f"[그림 표기] '{e.text[:40]}' 줄을 그림으로 읽지 못해 표기가 글자로 출력됨. 한 줄에 `![캡션](경로)` 하나만 기재. "
                              "크기는 그림 앞의 `(조판 조정: 그림 크기 -10)` 형식의 줄로 지정하고 괄호가 든 파일 이름은 변경")
        if e.kind == "square":
            nxt = next((x.kind for x in elems[idx + 1:] if x.kind != "summary"), None)   # 요약 상자와 강조 문장 상자는 계위 줄이 아니므로 건너뛰고 다음 요소를 봄
            if nxt not in ("circle", "dash", "dot", "note"):
                issues.append(f"[□ 단독] '{e.text[:30]}' 아래에 ○ 또는 - 서술이 없음")
        # (장표: ) 지시 줄로 처리 방식을 정한 표(proposal.py의 long_spec)는 다시 묻지 않음
        if e.kind == "table" and len(e.data["rows"]) > LONG_TABLE_ROWS and not e.data.get("long_spec"):
            if long_table:   # 착수 질의 답변으로 정한 방식은 다시 묻지 않고 적용 결과를 보고 대상으로 알림
                issues.append(f"[장표 HITL] {len(e.data['rows'])}행 표: --long-table {long_table} 적용. 적용 방식을 유저에게 보고"
                              " (다른 방식이 나은 표는 (장표: ) 지시 줄로 지정)")
            else:
                issues.append(f"[장표 HITL] {len(e.data['rows'])}행 표: 유저에게 --long-table engine|split 택일을 질의")
        if e.kind == "table" and e.data.get("pagesplit") and page_split_word(e.data["pagesplit"]) is None:
            issues.append(f"[쪽 경계 값] '{e.data['pagesplit'][:30]}'를 읽지 못함. 값은 '셀 단위 나눔', '나눔', '나누지 않음' 중 하나로 기재")
        if e.kind == "table" and e.data.get("emphasis"):
            issues.append(emphasis_lint(e))
        if e.kind == "table" and not e.text:
            issues.append("[표 캡션 없음] 표 앞 줄에 '<표> 제목' 형식 캡션 권장")
        for item in (e.data.get("fit", {}).get(FIT_ONE_LINE) or ()) if e.kind == "table" and not e.data.get("split_done") else ():
            nrow, ncol = len(e.data["rows"]), max(len(r) for r in e.data["rows"])
            if over := sorted(c for c in item.cols or () if c > ncol):
                issues.append(f"[조판 조정 값] 표 '{e.text[:30] or '-'}'의 한 줄로 입력 열 번호({', '.join(map(str, over))})가 표의 열 수({ncol})를 넘음. "
                              f"열 번호는 1부터 {ncol}까지")
            if over := sorted(r for r in item.rows or () if r > nrow):
                issues.append(f"[조판 조정 값] 표 '{e.text[:30] or '-'}'의 한 줄로 입력 행 번호({', '.join(map(str, over))})가 표의 행 수({nrow})를 넘음. "
                              f"행 번호는 머리글 행을 포함하여 1부터 {nrow}까지")
    return [release_escapes(s) for s in issues + lint_source_position(elems)]


def lint_source_position(elems: list[Element]) -> list[str]:
    """표와 그림에 붙지 않은 출처 줄 가운데 같은 제목이나 밴드 아래에 앞 문단이 없는 줄.
    조판기는 이 줄을 각주로 옮기지 못하고 ※ 주석 문단으로 출력.
    표와 그림 직후의 부기, 출처, 단위 줄은 블록 하단 행으로 붙으므로 점검에서 제외"""
    issues, has_para, after_block = [], False, False
    for e in elems:
        if after_block and e.kind in ("note", "source", "unit"):
            continue
        after_block = e.kind in ("table", "image")
        if e.kind in ("heading", "band"):   # 조판기는 제목과 밴드에서 직전 문단 연결을 끊음
            has_para = False
        elif e.kind == "source" or (e.kind == "note" and SOURCE_RE.match(e.text)):
            if not has_para:
                issues.append(f"[출처 줄 위치] '{e.text[:30]}' 앞에 같은 제목이나 밴드 아래의 본문 문단이 없어 ※ 주석 문단으로 출력. "
                              "근거 문단 바로 뒤에 둠")
        elif e.kind in ("square", "circle", "dash", "dot", "note"):
            has_para = True
    return issues


# ═══════════════════════════════════════════════════════════════════════
# 3. 조판기: python-hwpx로 스켈레톤 위에 요소를 배치
# ═══════════════════════════════════════════════════════════════════════
def _weighted_len(text: str) -> int:
    return sum(2 if ("\uac00" <= ch <= "\ud7a3" or "\u4e00" <= ch <= "\u9fff") else 1 for ch in text)


def _line_units(cell: str) -> int:
    """셀의 가장 긴 줄의 가중 길이 (한 줄에 모두 넣을 때의 필요 단위)."""
    return max((_weighted_len(ln.strip()) for ln in cell.split("\n")), default=0)


def _word_units(cell: str) -> int:
    """셀의 가장 긴 어절의 가중 길이 (어절이 잘리지 않을 최소 단위)."""
    return max((_weighted_len(w) for ln in cell.split("\n") for w in ln.split()), default=0)


def one_line_col_widths(rows: list[list[str]]) -> list[int]:
    """열마다 가장 긴 줄이 한 줄에 담기는 폭 (줄바꿈 없는 폭). 열 폭이 이 값보다 좁은 열은 셀이 접힌다"""
    ncol = max(len(r) for r in rows)
    cols = [[r[c] if c < len(r) else "" for r in rows] for c in range(ncol)]
    return [max(COL_MIN_W, max(map(_line_units, col)) * COL_UNIT_W + COL_PAD_W) for col in cols]


def calc_col_widths(rows: list[list[str]], max_w: int) -> list[int]:
    """열 폭 배분. 합계가 표의 실폭이다.
    모든 열이 한 줄에 들어가면 열마다 한 줄 폭을 쓴다(표가 하한보다 좁으면 비례 확대).
    넘치면 표 폭을 상한으로 두고 '열 폭 = min(한 줄 폭, 기준선)'의 합이 상한과 같아지는 기준선을 이분 탐색으로 찾는다.
    Why: 짧은 열은 한 줄 폭을 그대로 받고 긴 열만 기준선에서 접힌다. 어절 폭은 모든 열에 보장하여 낱말 중간 줄바꿈을 막는다."""
    ncol = max(len(r) for r in rows)
    cols = [[r[c] if c < len(r) else "" for r in rows] for c in range(ncol)]
    one_line = one_line_col_widths(rows)
    floor = [max(COL_MIN_W, max(map(_word_units, col)) * COL_UNIT_W + COL_PAD_W) for col in cols]
    if sum(one_line) <= max_w:
        target = max(sum(one_line), int(max_w * TABLE_MIN_RATIO))
        widths = [w * target / sum(one_line) for w in one_line]
    elif sum(floor) >= max_w:
        target = max_w
        widths = [w * target / sum(floor) for w in floor]
    else:
        target = max_w
        lo, hi = 0.0, float(max(one_line))
        for _ in range(COL_SEARCH_STEPS):
            cap = (lo + hi) / 2
            if sum(max(f, min(o, cap)) for o, f in zip(one_line, floor)) < target:
                lo = cap
            else:
                hi = cap
        widths = [max(f, min(o, hi)) for o, f in zip(one_line, floor)]
    out = [int(w) for w in widths]
    out[out.index(max(out))] += target - sum(out)  # 반올림 잔여는 가장 넓은 열이 흡수
    return out


def header_rows(rows: list[list[str]]) -> int:
    """머리글 행 수. 첫 행 다음에 '^'로 위 머리글과 병합하는 행이 이어지면 다단 머리글."""
    n = 1
    while n < len(rows) and any(v.strip() == "^" for v in rows[n]) and not any(
            NUMERIC_CELL.match(v.replace(" ", "")) for v in rows[n] if v.strip() and v.strip() not in ("^", "<")):
        n += 1
    return n


def table_header_rows(e: "Element", rows: list[list[str]]) -> int:
    """표의 머리글 행 수. '(머리글: 없음)' 지시 줄을 둔 표는 0 (항목 이름과 기재 칸이 한 행에 놓이는 서식 표)"""
    return 0 if e.data.get("headless") else header_rows(rows)


def merge_spans(rows: list[list[str]], mode: str, hdr: int = 1) -> list[tuple[int, int, int]]:
    """세로 병합 구간 (col, start_row, end_row). 본문 행 기준(머리글 제외).
    mode auto: 선행 라벨 열(첫 숫자 열 앞, 최대 MERGE_LABEL_COLS)에서 연속 동일값을 병합.
    상위 열 병합 구간 안에서만 하위 열을 병합하여 MECE 유지. 셀 값 '^'는 위 셀과 병합 지시."""
    body = rows[hdr:]
    ncol = len(rows[0])
    spans: list[tuple[int, int, int]] = []
    for c in range(ncol):  # 다단 머리글의 세로 병합 (행 0 기준, 음수 오프셋으로 표기)
        k = 0
        while k + 1 < hdr and rows[k + 1][c].strip() == "^":
            k += 1
        if k:
            spans.append((c, -hdr, -hdr + k))
    if not body:
        return spans
    label_cols = []
    if mode == "auto":
        for c in range(min(ncol, MERGE_LABEL_COLS)):
            vals = [r[c].strip() for r in body if r[c].strip() and r[c].strip() not in ("^", "<")]
            if vals and all(NUMERIC_CELL.match(v.replace(" ", "")) for v in vals):
                break
            label_cols.append(c)
    parent_bounds = [(0, len(body) - 1)]
    for c in range(ncol):
        explicit = any(r[c].strip() == "^" for r in body)
        if c not in label_cols and not explicit:
            continue
        new_bounds = []
        for lo, hi in parent_bounds:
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
        parent_bounds = new_bounds
    return _with_explicit_spans(spans, body)


def _with_explicit_spans(spans: list[tuple[int, int, int]], body: list[list[str]]) -> list[tuple[int, int, int]]:
    """'^' 지시를 상위 열의 병합 구간과 관계없이 위 셀과 병합한 구간으로 보강.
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


def col_aligns(rows: list[list[str]], explicit: list[str | None]) -> list[str]:
    """정렬 결정 단위는 열. 명시 마커 > 글머리 포함 LEFT > CENTER.
    Why: 열 정렬은 표 안에서 열이 하는 역할로 정해짐. 셀 글자의 숫자 모양(연도 2005, 금액 2,005)과 글자 수로는 역할을 구분할 수 없음.
    수량 열의 RIGHT와 서술형 설명 열의 LEFT는 표 전체를 보는 원고 작성자가 마커로 지정"""
    ncol = max(len(r) for r in rows)
    out = []
    for c in range(ncol):
        body = [r[c] for r in rows[1:] if c < len(r) and r[c].strip()]
        if c < len(explicit) and explicit[c]:
            out.append(explicit[c])
        elif any(v.lstrip().startswith(BULLET_PREFIXES) for v in body):
            out.append("LEFT")
        else:
            out.append("CENTER")
    return out


# ── 형식 무관 조판 판단 (hwpx와 docx 작성기가 함께 사용) ─────────────────────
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


def inline_segments(text: str) -> list[tuple[str, str]]:
    """인라인 표기를 (종류, 글자) 목록으로 분해. 종류는 text, bold, italic, code, sup, sub, footnote(각주 키)"""
    out = []
    for i, seg in enumerate(INLINE_RE.split(text)):
        if not seg:
            continue
        if i % 2 == 0:   # split 결과의 짝수 번째는 표기 밖 글자. 표기 문자로 시작해도 글자 그대로 둠
            out.append(("text", seg))
        elif seg.startswith("***"):   # 굵은 기울임 표기는 굵게로 출력
            out.append(("bold", seg[3:-3]))
        elif seg.startswith("**"):
            out.append(("bold", seg[2:-2]))
        elif seg.startswith("*"):
            out.append(("italic", seg[1:-1]))
        elif seg.startswith("`"):
            out.append(("code", seg[1:-1]))
        elif seg.startswith("<sup>") or seg.startswith("^"):
            out.append(("sup", seg[5:-6] if seg.startswith("<") else seg[1:-1]))
        elif seg.startswith("<sub>"):
            out.append(("sub", seg[5:-6]))
        else:   # [^key]
            out.append(("footnote", seg[2:-1]))
    return [(kind, release_escapes(seg)) for kind, seg in out]


def edge_sides(c0: int, c1: int, ncol: int) -> list[str]:
    """셀 괘선 4변 중 그릴 변. 표 좌우 바깥선은 비움(EDGE_OPEN_SIDES)"""
    sides = ["top", "bottom", "left", "right"]
    if EDGE_OPEN_SIDES and c0 == 0:
        sides.remove("left")
    if EDGE_OPEN_SIDES and c1 == ncol - 1:
        sides.remove("right")
    return sides


def cell_line_count(val: str, width: int, char_scale: float = 1.0, margin: tuple = CELL_MARGIN) -> int:
    """셀 글자 폭과 셀 폭으로 추정한 접힘 줄 수"""
    inner = max(width - margin[0] - margin[1], 1)
    return max(1, val.count("\n") + 1,
               sum(math.ceil(_weighted_len(ln) * CELL_UNIT_W * char_scale / inner) for ln in val.split("\n")))


def lines_to_height(lines: int, pad_scale: float = 1.0) -> int:
    """줄 수에 맞는 행의 최소 높이. 줄 높이의 합에 위아래 여유(1줄 행 높이와 줄 높이의 차)를 더한다"""
    return round(ROW_LINE_H * lines + (ROW_BASE_H - ROW_LINE_H) * pad_scale)


def row_heights(rows: list[list[str]], widths: list[int], hdr: int, vspans: list, hspans: list,
                char_scale: float = 1.0, margin: tuple = CELL_MARGIN, pad_scale: float = 1.0, one_line: frozenset = frozenset()) -> list[int]:
    """병합을 반영한 행별 최소 높이. 셀 글자 폭과 열 폭으로 접힘 줄 수를 추정 (한/글과 Word는 내용에 맞춰 확장).
    행 인덱스는 머리글 포함 원고 행 기준.
    Why: 자동 세로 병합 구간의 라벨을 행마다 세면 병합된 모든 행이 라벨 줄 수만큼 커짐.
    세로 병합 라벨은 행 높이 산정에서 빼고, 구간 행 높이 합이 라벨 높이보다 작을 때만 부족분을 구간 행에 고르게 더함.
    one_line은 한 줄로 입력을 적용한 칸(행, 열, 0부터). 그 칸은 접히지 않으므로 개행 단위 줄 수로 셈"""

    def count(ri: int, ci: int) -> int:
        if (ri, ci) in one_line:
            return rows[ri][ci].count("\n") + 1
        return cell_line_count(rows[ri][ci], span_w.get((ri, ci), widths[ci]), char_scale, margin)

    anchors_v = {(hdr + r0, c): hdr + r1 for c, r0, r1 in vspans}
    covered = {(r, c) for (a, c), b in anchors_v.items() for r in range(a + 1, b + 1)}
    span_w = {}
    for ri, c0, c1 in hspans:
        span_w[(ri, c0)] = sum(widths[c0:c1 + 1])
        covered |= {(r, c) for r in range(ri, anchors_v.get((ri, c0), ri) + 1) for c in range(c0 + 1, c1 + 1)}   # 직사각형 병합은 아래 행의 칸도 제외
    heights = []
    for ri, row in enumerate(rows):
        lines = [count(ri, ci) for ci, v in enumerate(row)
                 if (ri, ci) not in covered and (ri, ci) not in anchors_v]
        heights.append(lines_to_height(max(lines, default=1), pad_scale))
    for (a, c), b in anchors_v.items():
        need = lines_to_height(count(a, c), pad_scale)
        short = need - sum(heights[a:b + 1])
        if short > 0:
            n = b - a + 1
            for k in range(n):
                heights[a + k] += short // n + (1 if k < short % n else 0)
    return heights


def cell_lines(val: str, role_fn) -> tuple[str, list[str | None]]:
    """셀 값의 줄별 글머리 역할과 글머리 기호를 뗀 값. '^', '<' 병합 지시 셀은 빈 값"""
    lines_txt = val.split("\n")
    roles = [role_fn(ln) for ln in lines_txt]
    if any(roles):
        val = "\n".join(re.sub(r"^\s*[◦○ㅇ·•ㆍ-]\s*", "", ln) if br else ln for ln, br in zip(lines_txt, roles))
    return ("" if val.strip() in ("^", "<") else val), roles


def cell_align(col_align: str, text: str) -> str:
    """본문 셀 하나의 가로 정렬. 값이 없어 - 하나만 기재한 셀은 열 정렬과 관계없이 가운데.
    Why: 빈 값 표기를 셀 가운데에 두어 좌측 열의 글머리 및 우측 열의 음수 부호와 구분"""
    return "CENTER" if text.strip() in NULL_CELL_MARKS else col_align


def cell_role(align: str, is_head: bool) -> tuple[str, str | None]:
    """셀 문단의 역할과 정렬 덮어쓰기. 좌측 열(글머리 열, 좌측 마커 열)은 왼쪽 스타일, 우측 마커 열(수량 열)은 오른쪽 정렬, 머리글은 가운데"""
    role = "table_cell_left" if align == "LEFT" and not is_head else "table_cell"
    return role, ("RIGHT" if not is_head and align == "RIGHT" else None)


def table_spans(rows: list[list[str]], hdr: int, merge_mode: str) -> tuple[list, list]:
    """세로 병합 (col, r0, r1)과 가로 병합 (row, c0, c1). 세로 병합과 겹치는 가로 병합은 생략하고 알림"""
    if merge_mode == "none":
        return [], []
    vspans = merge_spans(rows, merge_mode, hdr)
    vcells = {(r, c) for c, r0, r1 in vspans for r in range(r0, r1 + 1)}
    hall = hmerge_spans(rows)
    hset = set(hall)
    rect_rows = {}   # 직사각형 병합의 (행, 시작 열) -> 앵커 행 여부. 세로 병합 구간의 모든 행이 같은 열 범위로 가로 병합된 경우
    for c, r0, r1 in vspans:
        top = next((s for s in hall if s[0] == hdr + r0 and s[1] == c), None)
        if top and all((hdr + r, c, top[2]) in hset for r in range(r0, r1 + 1)):
            rect_rows.update({(hdr + r, c): r == r0 for r in range(r0, r1 + 1)})
    hspans = []
    for ri, c0, c1 in hall:
        if (ri, c0) in rect_rows:
            if rect_rows[(ri, c0)]:   # 앵커 행의 가로 병합만 남김. merge_regions가 세로 병합과 합쳐 직사각형 영역으로 만듦
                hspans.append((ri, c0, c1))
            continue
        if any((ri - hdr, c) in vcells for c in range(c0, c1 + 1)):
            print(f"WARN: 표 {ri}행 {c0}-{c1}열 가로 병합이 세로 병합과 겹쳐 생략")
            continue
        hspans.append((ri, c0, c1))
    return vspans, hspans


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


def folded_widths(widths: list, kept: list[int]) -> list:
    """kept에 없는 열의 폭을 왼쪽에 남은 열에 합친 폭 목록"""
    bounds = kept[1:] + [len(widths)]
    return [sum(widths[a:b]) for a, b in zip(kept, bounds)]


def parse_header_spec(spec: str) -> tuple[str, str]:
    """머리말 문구와 정렬값 (build --header "텍스트;align=LEFT|CENTER|RIGHT", 기본 RIGHT).
    Why 정렬값 검증: 문서에 없는 값의 처리가 형식마다 달라서(HWPX는 다른 정렬로 대체, DOCX는 트레이스백) 두 형식 모두 같은 오류로 중단"""
    parts = spec.split(";")
    align = next((kv.split("=", 1)[1].strip().upper() for kv in parts[1:] if kv.strip().lower().startswith("align=")), "RIGHT")
    if align not in HEADER_ALIGNS:
        sys.exit(f"ERROR: --header의 align에 쓸 수 없는 값 '{align}'. 쓸 수 있는 값: {'|'.join(HEADER_ALIGNS)}")
    return parts[0].strip(), align


def page_split_word(spec: str | None) -> str | None:
    """쪽 경계 지시 줄의 값을 나눔 방식(PAGE_SPLIT_*)으로 읽는다. 지시 줄이 없거나 읽지 못한 값은 None"""
    return PAGE_SPLIT_WORDS.get(re.sub(r"\s+", "", spec or "").lower())


def table_page_split(e: Element, long: bool, cell_break: bool) -> str | None:
    """표가 쪽 경계에서 나뉘는 방식. 반환: PAGE_SPLIT_CELL, PAGE_SPLIT_LINE 또는 None(표 전체를 한 쪽에 둠).
    우선순위는 표의 쪽 경계 지시 줄, --cell-break의 셀 단위 나눔, 장표(long)의 기존 방식 순.
    표마다 정한 값이 문서 전체 옵션보다 구체적인 지시이기 때문"""
    word = page_split_word(e.data.get("pagesplit"))
    if word:
        return None if word == PAGE_SPLIT_NONE else word
    if cell_break:
        return PAGE_SPLIT_CELL
    return LONG_TABLE_PAGE_SPLIT if long else None


def mark_diagram(e: Element):
    """상자 도식 지시 줄 '(도식: 상자)'를 둔 표의 제목 칸 표기를 걷어내고 칸 위치를 기록한다.
    Why: 도식형 표는 상자마다 제목 칸이 있어 첫 행만 머리글로 조판하면 나머지 상자의 제목이 내용 칸과 같은 모양이 됨"""
    e.data["diagram_titles"] = strip_title_marks(e)


def strip_title_marks(e: Element) -> set[tuple[int, int]]:
    """칸 첫머리의 제목 표기('# ')를 걷어내고 그 칸의 위치(행, 열)를 돌려준다. 글자 없이 표기만 둔 칸도 포함"""
    marked = set()
    for ri, row in enumerate(e.data["rows"]):
        for ci, val in enumerate(row):
            text = val.strip()
            if text == DIAGRAM_TITLE_MARK.strip() or text.startswith(DIAGRAM_TITLE_MARK):
                row[ci] = text[len(DIAGRAM_TITLE_MARK):].strip()
                marked.add((ri, ci))
    return marked


def mark_headless(e: Element):
    """'(머리글: 없음)' 지시 줄을 둔 표: 첫 행을 머리글로 조판하지 않고 '# '로 시작하는 칸만 머리글 모양으로 조판한다.
    Why: 서식 표는 항목 이름 칸과 기재 칸이 한 행에 나란히 놓여 첫 행 전체를 머리글로 조판하면 기재 칸까지 채움이 들어감"""
    e.data["headless"] = True
    e.data["label_cells"] = strip_title_marks(e)


def diagram_cell_kind(e: Element, ri: int, ci: int, raw: str, hdr: int) -> str | None:
    """상자 도식 표의 칸 종류. gap은 빈 칸과 진행 기호 칸, title은 상자 제목 칸, box는 상자 내용 칸. 상자 도식 표가 아니면 None"""
    titles = e.data.get("diagram_titles")
    if titles is None:
        return None
    text = raw.strip()
    if not text or all(ch in DIAGRAM_FLOW_SYMBOLS for ch in text):
        return "gap"
    return "title" if ri < hdr or (ri, ci) in titles else "box"


def parse_emphasis(spec: str | None) -> tuple[str, int] | None:
    """강조 지시 줄의 값을 (축, 번호)로 읽는다. 축은 col 또는 row. 읽지 못한 값은 None"""
    m = EMPHASIS_VALUE_RE.match((spec or "").strip())
    return (EMPHASIS_AXES[m.group(1)], int(m.group(2))) if m else None


def emphasis_cells(e: Element, nrow: int, ncol: int, hdr: int) -> set[tuple[int, int]]:
    """강조 셀의 (행, 열) 집합. 행은 rows 순번(머리글 포함), 열은 0부터. 범위 밖 번호는 빈 집합.
    물리 분할한 표는 emphasis_offset(앞 청크의 본문 행 수)으로 행 번호를 청크 안의 순번으로 옮긴다"""
    target = parse_emphasis(e.data.get("emphasis"))
    if not target:
        return set()
    axis, n = target
    if axis == "col":
        return {(ri, n - 1) for ri in range(hdr, nrow)} if 1 <= n <= ncol else set()
    ri = hdr + n - 1 - e.data.get("emphasis_offset", 0)
    return {(ri, ci) for ci in range(ncol)} if hdr <= ri < nrow else set()


def emphasis_lint(e: Element) -> str:
    """강조 지시 줄의 린트 문구. 읽지 못한 값과 범위 밖 번호는 값 오류, 그 밖에는 적용 대상의 확인 안내"""
    rows, spec = e.data["rows"], e.data["emphasis"]
    ncol, body = max(len(r) for r in rows), len(rows) - header_rows(rows)
    target = parse_emphasis(spec)
    if not target or not 1 <= target[1] <= {"col": ncol, "row": body}[target[0]]:
        return "[강조 값] '{spec}'를 적용하지 못함. 값은 '열 N' 또는 '행 N' 하나로 기재 (N은 1부터. 열은 {ncol} 이하, 행은 머리글 행을 뺀 본문 행 {body} 이하)".format(spec=spec[:30], ncol=ncol, body=body)
    return "[강조 셀] 표 '{title}'의 {spec}에 강조 적용. 강조 셀은 착수 질의에서 유저가 고른 작업에서 히어로 요소로 지정한 도식형 표의 결론 열이나 행 하나에만 사용".format(spec=spec, title=e.text[:30])


def split_table(e: Element, rows: list[list[str]], widths: list[int]) -> list[Element]:
    """장표 물리 분할. 청크마다 제목행을 다시 붙이고 캡션에 (순번)을 덧붙임.
    widths는 분할 전 표 전체로 산정한 열 폭. 청크마다 다시 산정하면 청크 사이의 열 경계가 어긋나므로 모든 청크가 공유"""
    step = LONG_TABLE_ROWS - 1
    return [Element("table", f"{e.text} ({k})" if e.text else "",
                    data={**e.data, "rows": [rows[0]] + rows[i:i + step], "split_done": True, "split_widths": widths,
                          "emphasis_offset": (k - 1) * step, "fit": chunk_fit(e.data.get("fit"), i, step)})
            for k, i in enumerate(range(1, len(rows), step), 1)]


def parse_toc_kinds(spec: str, allowed: tuple[str, ...], option: str) -> tuple[str, ...]:
    """항목 종류 목록(쉼표 구분)을 검증하여 돌려줌. option은 오류 안내에 쓸 옵션 이름"""
    kinds = tuple(k.strip() for k in spec.split(",") if k.strip())
    unknown = [k for k in kinds if k not in allowed]
    if unknown or not kinds:
        sys.exit(f"ERROR: {option}에 쓸 수 없는 항목 {unknown}. 쓸 수 있는 항목: {', '.join(allowed)}")
    return kinds


def parse_toc_scope(spec: str | None) -> tuple[str, ...]:
    """build --toc-scope 값. 생략하면 기본 범위"""
    return parse_toc_kinds(spec, toc_refs.KINDS, "--toc-scope") if spec else TOC_SCOPE_DEFAULT


def toc_bookmark_name(text: str) -> str:
    """HWPX 책갈피 이름. 목차 항목 문구에서 쪽 참조 경로의 구분 문자만 지움"""
    return "".join(ch for ch in release_escapes(text) if ch not in BOOKMARK_DROP_CHARS).strip()


def docx_bookmark_name(n: int, text: str) -> str:
    """Word 책갈피 이름 (글자로 시작, 글자와 숫자와 밑줄, 길이 상한). 순번이 이름을 유일하게 함"""
    slug = re.sub(r"[^0-9A-Za-z가-힣]+", "_", text).strip("_")
    return DOCX_BOOKMARK_NAME.format(n=n, slug=slug)[:DOCX_BOOKMARK_MAX].rstrip("_")


class BookmarkNames:
    """HWPX 책갈피 이름 발급. 한/글은 같은 이름의 책갈피를 둘 이상 등록하지 않으므로 같은 문구가 다시 나오면 (2)부터 순번을 붙임"""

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
    """목차 수록 항목의 등록. hwpx와 docx 작성기가 함께 상속하고 책갈피 기록(add_bookmark)만 작성기가 구현
    toc_items: (종류, 목차 문구, 책갈피 이름) 목록 (문서 순서). 쪽번호를 싣지 않는 목차는 책갈피 이름이 None
    toc_pages: 렌더러 쪽번호 (build --toc-pages rhwp|soffice). toc_items와 같은 순서의 쪽번호이며 책갈피 방식은 None"""
    toc_pages: list[int] | None = None

    def toc_mark(self, kind: str, text: str, host):
        """수록 범위에 든 항목을 목차에 등록하고 쪽 참조가 가리킬 책갈피를 host 문단에 붙임
        Why 쪽번호 조건: 책갈피는 쪽 참조의 대상으로만 쓰이므로 쪽번호 없는 목차에는 붙이지 않음
        렌더러 쪽번호는 일반 글자로 기록하므로 책갈피를 붙이지 않음"""
        if not self.toc or kind not in self.toc_scope:
            return
        name = self.add_bookmark(host, text) if self.page_number and self.toc_pages is None else None
        self.toc_items.append((kind, text, name))

    def check_toc_styles(self):
        """목차 스타일이 없는 양식은 목차를 생략. 본문 기록 전에 확인하여 쓰이지 않을 책갈피를 붙이지 않음"""
        if self.toc and not (self.p.get("toc_chapter") and self.p.get("toc_section")):
            print("WARN: 프로파일에 목차 스타일(toc_chapter, toc_section)이 없어 --toc 생략")
            self.toc = False

    def mark_caption(self, kind: str, label: dict, host):
        """번호 캡션을 표 목차나 그림 목차에 등록 (label은 caption_label 반환값). 번호 없는 캡션은 수록하지 않음"""
        if label["num"] is not None:
            self.toc_mark("table" if kind == "TABLE" else "figure", label["text"], host)


def letter_items(letter: dict, page_break: bool) -> list[dict]:
    """제출문 한 쪽의 문단 순서: 제목, 수신인, 제출 문장, 일자, 기관, 대표자, 참여 인력 표. letter는 제출문 파일의 내용(proposal.load_letter)
    title을 생략하면 라벨의 제목을 쓰고 빈 문자열이면 제목 줄을 싣지 않음"""
    def text(value: str, pt: int, bold: bool, align: str = "CENTER") -> dict:
        return {"kind": "letter", "text": value, "pt": pt, "bold": bold, "align": align}
    gap = [{"kind": "blank"}] * LETTER_GAP_LINES
    items = [{"kind": "blank", "page_break": page_break}] + [{"kind": "blank"}] * (LETTER_TOP_LINES - 1)
    title = letter.get("title", label("letter.title"))
    if title:
        items += [text(title, LETTER_TITLE_PT, True)] + gap
    items += [text(letter["to"], LETTER_TO_PT, True, "LEFT")] + gap
    items += [text(line, LETTER_BODY_PT, False) for line in letter["body"]] + gap
    if letter.get("date"):
        items.append(text(letter["date"], LETTER_DATE_PT, False))
    signer = [text(letter[key], pt, bold) for key, pt, bold in (("org", LETTER_ORG_PT, True), ("rep", LETTER_REP_PT, False)) if letter.get(key)]
    if signer:
        items += [{"kind": "blank"}] + signer
    if letter.get("people"):
        rows = [[person.get("role", ""), person["name"], person.get("rank", "")] for person in letter["people"]]
        items += gap + [{"kind": "people", "rows": rows, "pt": LETTER_PEOPLE_PT}]
    return items + [{"kind": "blank"}]


def front_matter_items(cover: dict | None, toc: bool, toc_items: list[tuple[str, str, str | None]],
                       toc_pages: list[int] | None = None, letter: dict | None = None, binding: bool = False) -> list[dict]:
    """표지, 제출문, 목차(표 목차, 그림 목차 포함)의 문단 순서. 작성기는 이 목록을 순서대로 기록만 함
    kind: blank(page_break), cover(text, pt, bold), letter(text, pt, bold, align), people(rows, pt), toc_title(text, page_break),
    toc_entry(item, text, name, page), list_entry(text, name, page), odd_start(key, after_single)
    item은 수록 항목의 종류, name은 쪽 참조가 가리킬 책갈피 이름(쪽번호 없는 목차는 None)
    page는 일반 글자로 기록할 렌더러 쪽번호이며 책갈피 방식은 None
    odd_start는 제본용 쪽 맞춤의 표지: 다음 단위(key: 제출문, 목차, 본문)가 홀수 쪽에서 시작. after_single은 앞 단위가 한 쪽인지"""
    items: list[dict] = []

    def unit_start(key: str, after_single: bool):
        if binding and items:   # 문서의 첫 단위는 1쪽에서 시작하므로 표지 없이 둠
            items.append({"kind": "odd_start", "key": key, "after_single": after_single})
    if cover:
        items += [{"kind": "blank"}] * COVER_TOP_LINES
        items.append({"kind": "cover", "text": cover.get("title", ""), "pt": COVER_TITLE_PT, "bold": True})
        if cover.get("subtitle"):
            items += [{"kind": "blank"}, {"kind": "cover", "text": cover["subtitle"], "pt": COVER_SUB_PT, "bold": False}]
        items += [{"kind": "blank"}] * 2
        if cover.get("date"):
            items.append({"kind": "cover", "text": cover["date"], "pt": COVER_DATE_PT, "bold": False})
        items += [{"kind": "blank"}] * COVER_GAP_LINES
        if cover.get("org"):
            items.append({"kind": "cover", "text": cover["org"], "pt": COVER_ORG_PT, "bold": True})
    if letter:
        unit_start("letter", True)
        items += letter_items(letter, page_break=bool(cover))
    if toc:
        unit_start("toc", True)
        # 항목 없는 목차는 싣지 않음. 수록 범위가 표와 그림뿐이면 목차 제목만 있는 빈 쪽이 생기므로 첫 목차가 첫 쪽을 씀.
        # 수록 항목이 하나도 없으면 목차 제목만 남겨 앞부분 구역을 유지
        rows = [(kind, text, name, page) for (kind, text, name), page in zip(toc_items, toc_pages or [None] * len(toc_items))]
        lists = [("toc.title", [{"kind": "toc_entry", "item": kind, "text": text, "name": name, "page": page}
                                for kind, text, name, page in rows if kind not in TOC_LIST_KINDS])]
        lists += [(title_key, [{"kind": "list_entry", "text": text, "name": name, "page": page}
                               for kind, text, name, page in rows if kind == list_kind])
                  for list_kind, title_key in TOC_LIST_KINDS.items()]
        for n, (title_key, entries) in enumerate([x for x in lists if x[1]] or lists[:1]):
            items.append({"kind": "toc_title", "text": label(title_key), "page_break": n > 0 or bool(cover or letter)})
            items += entries
    unit_start("body", not toc)
    return items


def binding_blanks(pages: dict[str, int]) -> frozenset:
    """제본용 쪽 맞춤에서 앞에 빈 쪽을 둘 단위의 이름. pages는 빈 쪽을 두기 전의 문서에서 단위마다 첫 쪽의 순번(문서 전체에서 0부터)
    Why 누적: 앞에 둔 빈 쪽이 뒤 단위를 한 쪽씩 밀기 때문에 앞 단위부터 차례로 정함"""
    blanks, shift = set(), 0
    for key, page in sorted(pages.items(), key=lambda kv: kv[1]):
        if (page + shift) % 2:   # 순번이 홀수인 쪽은 짝수 쪽
            blanks.add(key)
            shift += 1
    return frozenset(blanks)


def prepare_image(e: Element) -> tuple[bytes, str, float, float] | None:
    """그림 요소의 (바이트, 형식, 폭 mm, 높이 mm). 파일이 없으면 알리고 None. 한/글 미지원 webp는 jpg로 변환"""
    path = e.data["path"]
    if path.startswith(("http://", "https://")):
        import urllib.request
        req = urllib.request.Request(path, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=IMG_URL_TIMEOUT) as resp:
            data = resp.read()
            ctype = resp.headers.get("Content-Type", "")
        fmt = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/bmp": "bmp",
               "image/webp": "webp"}.get(ctype.split(";")[0].strip(), os.path.splitext(path)[1].lstrip(".").lower() or "png")
    else:
        if not os.path.isabs(path):
            path = os.path.join(e.data["base"], path)
        if not os.path.exists(path):
            print(f"WARN: 이미지 없음 {path}")
            return None
        data = pathlib.Path(path).read_bytes()
        fmt = os.path.splitext(path)[1].lstrip(".").lower() or "png"
    if fmt == "jpeg":
        fmt = "jpg"
    w_mm, h_mm = image_mm(data)
    if fmt == "webp":
        from PIL import Image
        import io
        buf = io.BytesIO()
        Image.open(io.BytesIO(data)).convert("RGB").save(buf, "JPEG", quality=90)
        data, fmt = buf.getvalue(), "jpg"
    return data, fmt, w_mm, h_mm


def image_mm(data: bytes) -> tuple[float, float]:
    """그림 크기 규범 적용 (가로형 폭, 정사각형 근방 폭, 세로형 높이 상한)"""
    try:
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(data))
        px_w, px_h = im.size
        dpi = im.info.get("dpi", (IMG_DEFAULT_DPI, IMG_DEFAULT_DPI))[0] or IMG_DEFAULT_DPI
    except Exception:
        px_w, px_h, dpi = 800, 600, IMG_DEFAULT_DPI
    w_mm, h_mm = px_w / dpi * 25.4, px_h / dpi * 25.4
    ratio = w_mm / h_mm
    if ratio >= 1.4:
        scale = IMG_LANDSCAPE_W_MM / w_mm
    elif ratio > 0.8:
        scale = IMG_SQUARE_W_MM / w_mm
    else:
        scale = IMG_PORTRAIT_H_MM / h_mm
    return round(w_mm * scale, 1), round(h_mm * scale, 1)


def fit_figure(w_hu: int, h_hu: int, body_w: int) -> tuple[int, int, int]:
    """그림 크기와 그림을 담는 투명 표의 폭 (HWPUNIT). 반환: (그림 폭, 그림 높이, 표 폭)
    그림이 놓이는 줄의 폭은 셀 폭에서 셀 좌우 여백을 뺀 값이므로 표 폭은 그림 폭 + 셀 좌우 여백.
    여백을 더하지 않으면 여백만큼 그림 오른쪽이 잘리고, 더 넓게 두면 수동 편집 때 표와 그림이 어긋남.
    표가 본문 폭을 넘으면 쪽 밖으로 나가므로 그림을 비율대로 줄임"""
    pad = CELL_MARGIN[0] + CELL_MARGIN[1]
    max_w = body_w - pad
    if w_hu > max_w:
        w_hu, h_hu = max_w, round(h_hu * max_w / w_hu)
    return w_hu, h_hu, w_hu + pad


def figure_size(e: Element, w_mm: float, h_mm: float, body_w: int) -> tuple[int, int, int]:
    """그림 요소 하나의 조판 크기. 기준 크기(mm)에 조판 조정의 그림 크기 증감을 곱하고 본문 폭으로 제한. 반환은 fit_figure와 같음.
    크기를 조정한 그림은 렌더링 검수의 확인 대상이므로 최종 크기를 INFO 줄로 알림"""
    fit = e.data.get("fit")
    scale = fit_value("figure", 100, fit) / 100
    w_hu, h_hu, table_w = fit_figure(round(w_mm * scale * 7200 / 25.4), round(h_mm * scale * 7200 / 25.4), body_w)
    if change := (fit or {}).get("figure"):
        final_w, final_h = w_hu * 25.4 / 7200, h_hu * 25.4 / 7200
        pct, requested = final_w / w_mm * 100, 100 + change
        note = f", 지정한 {requested:g}%를 허용 범위로 제한" if abs(pct - requested) >= 1 else ""
        title = release_escapes(e.text or os.path.basename(e.data["path"]))
        print(f"INFO: [그림 크기] 그림 '{title}' 폭 {final_w:.1f}mm, 높이 {final_h:.1f}mm (기준 크기의 {pct:.0f}%{note}). "
              "렌더링 PNG에서 그림이 자연스러운지 확인")
    return w_hu, h_hu, table_w


def table_pos_role(profile: dict, has_caption: bool) -> str:
    """표를 담는 문단의 역할. 표위치 스타일은 표 위의 캡션을 전제로 위 여백을 작게 둠.
    캡션 없는 표는 위 문단에 붙으므로 위 여백이 있는 그림위치 스타일을 씀 (프로파일에 그림위치가 없으면 표위치)"""
    return "table_pos" if has_caption or not profile.get("fig_pos") else "fig_pos"


def crossref_begin(field_id: str, command: str, ref_path: str, ref_type: str, content_type: str):
    """상호참조 필드 시작 컨트롤(hp:ctrl). 한/글이 저장하는 구조와 같게 기록
    매개변수 이름과 값은 한/글 저장 파일 그대로 ("Fiexde" 철자 포함). Command의 뒤 숫자는 참조 내용을 뜻하는 저장값"""
    import lxml.etree as ET
    ctrl = ET.Element(f"{HP}ctrl")
    begin = ET.SubElement(ctrl, f"{HP}fieldBegin", id=field_id, type="CROSSREF",
                          name="", editable="0", dirty="0", zorder="-1", fieldid=CROSSREF_FIELD_ID)
    params = (("booleanParam", "Fiexde", "1"), ("integerParam", "Prop", "0"),
              ("stringParam", "Command", command), ("stringParam", "RefPath", ref_path),
              ("stringParam", "RefType", ref_type), ("stringParam", "RefContentType", content_type),
              ("booleanParam", "RefHyperLink", "false"), ("stringParam", "RefOpenType", "HWPHYPERLINK_JUMP_CURRENTTAB"))
    holder = ET.SubElement(begin, f"{HP}parameters", cnt=str(len(params)), name="")
    for tag, name, value in params:
        ET.SubElement(holder, f"{HP}{tag}", name=name).text = value
    return ctrl


def toc_page_ref(run, name: str, value: str):
    """책갈피 쪽 번호 상호참조를 run에 기록 (필드 시작, 저장값 글자, 필드 끝 순서)
    저장값은 한/글이 문서를 불러올 때 책갈피 위치의 쪽번호로 다시 계산함"""
    import lxml.etree as ET
    field_id = new_object_id()
    run.append(crossref_begin(field_id, f"?{name};6;0;0;0;", f"?{name};", "TARGET_BOOKMARK", "OBJECT_TYPE_PAGE"))
    ET.SubElement(run, f"{HP}t").text = value
    ET.SubElement(ET.SubElement(run, f"{HP}ctrl"), f"{HP}fieldEnd", beginIDRef=field_id, fieldid=CROSSREF_FIELD_ID)


def new_object_id() -> str:
    """개체와 필드의 인스턴스 id (python-hwpx가 표와 각주에 쓰는 범위와 같은 31비트 난수)"""
    return str(uuid.uuid4().int & 0x7FFFFFFF)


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
    """출처 각주 통합과 쪽 중복 각주 정리의 판단과 인용 기록. hwpx와 docx 작성기가 같은 판단을 쓰도록 형식 무관으로 둠.
    범위 안에서 문구가 같은 각주가 다시 나오면 작성기가 새 각주 대신 첫 각주 번호의 상호참조를 기록하거나 표시를 생략.
    인용 순번은 원고의 각주 인용을 조판 순서대로 0부터 센 값이며 조판을 다시 해도 같은 인용을 가리킴"""

    def __init__(self, scope: str | None, repeat: str = DEFAULT_NOTE_REPEAT, page_drop: dict[int, int] | None = None,
                 probe: bool = False):
        self.scope = scope            # None이면 통합하지 않음
        self.repeat = repeat          # 범위 안 반복 인용의 표시: number(첫 각주 번호), omit(생략)
        self.page_drop = page_drop or {}   # 쪽 중복 각주 정리: 인용 순번 → 같은 쪽에 남길 각주의 인용 순번
        self.probe = probe            # 쪽 판별용 조판. 작성기가 인용 위치를 찾을 표지를 문서에 남김
        self.first: dict[str, object] = {}
        self.keys: list[str] = []            # 인용 순번 → 통합 판단용 문구
        self.states: list[NoteState] = []    # 인용 순번 → 처리 결과
        self.anchors: list[object] = []      # 인용 순번 → 쪽 판별에 쓸 인용 위치 (작성기별 값)
        self.handles: dict[int, object] = {}   # 각주로 기록한 인용 순번 → 상호참조가 가리킬 각주 정보

    @staticmethod
    def _key(text: str) -> str:
        return " ".join(text.split())

    def enter(self, kind: str, level: int = 0):
        """요소를 기록하기 전에 호출. 범위 경계를 넘으면 첫 각주 기록을 비움"""
        if self.scope == "square":
            edge = kind in ("heading", "band", "square")
        else:
            edge = kind == "heading" and level <= NOTE_SCOPE_HEADING_LEVEL.get(self.scope, 0)
        if edge:
            self.first.clear()

    def resolve(self, text: str, anchor=None) -> tuple[NoteAction, object]:
        """각주 인용 하나의 조판 방식과 상호참조 대상 각주 정보. 새 각주는 기록 뒤 remember로 각주 정보를 등록"""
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
        """방금 resolve한 인용을 각주로 기록한 뒤 호출. handle은 작성기가 상호참조를 만들 때 쓰는 각주 정보"""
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


def cell_line_role(line: str, profile: dict) -> str | None:
    """셀 안의 ◦, - 줄에 셀 글머리 역할을 대응 (프로파일에 역할이 있을 때만)."""
    st = line.lstrip()
    if st.startswith(("◦", "○", "ㅇ", "·", "•", "ㆍ")) and profile.get("table_cell_bullet"):
        return "table_cell_bullet"
    if st.startswith("- ") and profile.get("table_cell_dash"):
        return "table_cell_dash"
    return None


def _version_numbers(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split("+")[0].split(".") if n.isdigit())


def hwpx_version_supported(version: str) -> bool:
    """python-hwpx 버전이 HWPX_VERSION_RANGE 안인지 확인. 번호를 읽을 수 없는 버전 문자열은 판별하지 않고 통과"""
    found = _version_numbers(version)
    low, high = (_version_numbers(v) for v in HWPX_VERSION_RANGE)
    return len(found) < 2 or low <= found < high


def hwpx_document_class():
    """python-hwpx의 문서 클래스. 설치 버전이 지원 범위 밖이면 설치 명령을 안내하고 중단한다.
    Why: 범위 밖 버전은 메서드와 인자 이름이 달라 조판 도중의 오류로 끝나므로 원인을 불러오는 지점에서 알림"""
    try:
        import hwpx
    except ImportError as ex:
        sys.exit(f"ERROR: python-hwpx 미설치 ({ex}). `pip install {HWPX_PIP_SPEC}` 후 재실행")
    if not hwpx_version_supported(hwpx.__version__):
        sys.exit(f"ERROR: 설치된 python-hwpx {hwpx.__version__}은 지원 범위 밖. "
                 f"`pip install {HWPX_PIP_SPEC}` 후 재실행")
    return hwpx.HwpxDocument


def hwpx_automation(module: str):
    """python-hwpx-automation의 하위 모듈(markdown, forms). 미설치이면 설치 명령을 안내하고 중단한다"""
    import importlib
    try:
        return importlib.import_module(f"hwpx_automation.{module}")
    except ImportError as ex:
        sys.exit(f"ERROR: python-hwpx-automation 미설치 ({ex}). `pip install {HWPX_PIP_SPEC}` 후 재실행")


class Builder(TocMarks):
    def __init__(self, skeleton: str, profile: dict, page_break: str = "chapter"):
        HwpxDocument = hwpx_document_class()
        try:
            with zipfile.ZipFile(skeleton) as z:
                bad = z.testzip()
            if bad:
                sys.exit(f"ERROR: 스켈레톤 zip 손상 항목 {bad}. 스킬 패키지를 다시 설치")
            self.doc = HwpxDocument.open(os.path.abspath(skeleton))
        except SystemExit:
            raise
        except Exception as ex:
            sys.exit(f"ERROR: 스켈레톤 로드 실패 ({type(ex).__name__}: {ex}). "
                     "스켈레톤 파일은 정상이므로 python-hwpx 버전 문제 가능성. `pip show python-hwpx` 확인 후 "
                     f"`pip install {HWPX_VERIFIED_PIP_SPEC}`로 동작 확인 버전 재설치. "
                     "python-hwpx API를 직접 호출하여 문서를 새로 조립하지 말고 이 스크립트의 실패 호출부를 수정할 것")
        self.p = profile
        self.page_break = page_break  # chapter | section | none
        self.styles = {s.name: (sid, s) for sid, s in self.doc.styles.items()}
        missing = [v for k, v in profile.items()
                   if k not in ("numbering", "chapter_format", "section_format", "subsection_format", "caption_prefix") and v is not None and v not in self.styles]
        self.toc_items: list[tuple[str, str, str | None]] = []   # 목차 수록 항목 (TocMarks)
        self.toc_scope = TOC_SCOPE_DEFAULT
        self.bookmark_names = BookmarkNames()
        if missing:
            sys.exit(f"ERROR: 스켈레톤에 없는 스타일 {missing}: profile 수정 또는 `skeleton` 명령으로 목록 확인")
        self.n = {"chapter": 0, "section": 0, "subsection": 0, "ganada": 0, "table": 0, "figure": 0,
                  "total_section": 0}
        self.header = self.doc.parts.headers[0]
        self.body_w = self._body_width()
        self.table_max_w = self.body_w - TABLE_INDENT_MARGIN
        self._align_pp: dict[tuple[str, str], str] = {}
        self._bold_cp: dict[str, str] = {}
        self.pending_break = False
        self.manual_symbol = self._manual_symbols()
        self._warned: set[str] = set()
        self.numbered_square = False
        self.source_layout = DEFAULT_SOURCE_LAYOUT
        self.fit = None   # 조판 중인 요소의 조판 조정 (원고의 조판 조정 줄)
        self._fit_cp_cache: dict[tuple, str] = {}
        self.toc = False
        self.page_number = False
        self.long_table_mode = "engine"
        self.cell_break = False
        self.after_block = False
        self.note_space = False       # 각주 띄어쓰기 (build --footnote-space): 각주 번호 뒤에 빈칸을 두고 둘째 줄을 빈칸 뒤 글자에 맞춤
        self.one_line_count = 0       # 한 줄로 입력을 적용한 문단과 셀의 수 (원고의 조판 조정 줄)
        self.notes = NoteRegistry(None)   # 출처 각주 통합과 쪽 중복 각주 정리. 조판 명령이 옵션에 맞는 기록으로 교체
        self.note_positions: list[tuple[int, int, bool]] = []   # 인용 순번 → (구역 순번, 문단 순번, 문단 끝 여부). 저장 전에 기록
        self.letter = None            # 제출문 (build --letter). 표지와 목차 사이의 한 쪽
        self.binding = False          # 제본용 쪽 맞춤 (build --binding): 제출문, 목차, 본문, 장을 홀수 쪽에서 시작하고 사이의 짝수 쪽은 빈 쪽
        self.binding_blanks: frozenset | None = frozenset()   # 쪽 배치 조회로 정한 단위(앞에 빈 쪽을 둘 단위의 이름). None은 조회하지 못한 문서
        self.binding_anchors: dict = {}                       # 단위 이름 → 단위의 첫 문단 요소
        self.binding_positions: dict[str, tuple[int, int]] = {}   # 단위 이름 → (구역 순번, 문단 순번). 저장 전에 기록
        self.binding_blank_count = 0                          # 삽입한 빈 쪽 수

    def _manual_symbols(self) -> dict[str, str]:
        """스타일의 heading이 BULLET이면 한/글이 기호를 그리고, NONE이면 본문에 기호를 넣어야 한다."""
        out = {}
        for role, sym in MANUAL_SYMBOLS.items():
            if self.p.get(role) is None:
                continue
            pp_id = str(self.styles[self.p[role]][1].para_pr_id_ref)
            pp = self.header.paragraph_property(pp_id)
            htype = getattr(getattr(pp, "heading", None), "type", None) or getattr(pp, "heading_type", None)
            if htype is None:  # 객체 속성이 없으면 XML에서 직접 읽는다
                el = self.header.element.find(f".//{{http://www.hancom.co.kr/hwpml/2011/head}}paraPr[@id='{pp_id}']")
                hd = el.find("{http://www.hancom.co.kr/hwpml/2011/head}heading") if el is not None else None
                htype = hd.get("type") if hd is not None else "NONE"
            if str(htype).upper() != "BULLET":
                out[role] = sym
        return out

    # ── 기본 요소 ───────────────────────────────────────────────────────
    def _body_width(self) -> int:
        sp = self.doc.sections[0].properties
        return sp.page_size.width - sp.page_margins.left - sp.page_margins.right

    def refs(self, role: str) -> dict:
        if self.p.get(role) is None and role not in self._warned:
            self._warned.add(role)
            print(f"WARN: 프로파일에 '{role}' 스타일 없음 → 바탕글로 출력. 파생, 스켈레톤 추가, 기존 계위 흡수 중 유저 택일 필요")
        sid, s = self.styles[self.p[role] or self.p["body"]]
        # add_paragraph, add_table, add_picture의 인자 이름과 같은 키. style은 스타일 번호(숫자 문자열)이며 스타일 이름과 섞이지 않음
        return {"style": sid, "para_pr_id_ref": s.para_pr_id_ref, "char_pr_id_ref": s.char_pr_id_ref}

    INLINE_RE = INLINE_RE

    def _run_style(self, base_cp: str, **fmt) -> str:
        """기준 charPr을 복제하고 굵게·기울임·첨자 요소만 더한다.
        Why: 라이브러리 ensure_run은 굵게 여부만 맞는 기존 charPr(크기 상이)을 반환하여 머리글 글씨가 커진다."""
        key = (base_cp,) + tuple(sorted(fmt.items()))
        if key in self._bold_cp:
            return self._bold_cp[key]
        HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
        base = self.header.element.find(f".//{HH}charPr[@id='{base_cp}']")
        tags = {"bold": "bold", "italic": "italic", "sup": "supscript", "sub": "subscript"}
        wanted = [tags[k] for k, v in (("bold", fmt.get("bold")), ("italic", fmt.get("italic")),
                                       (fmt.get("script"), True)) if v and k in tags]

        def same(e):
            if e.get("height") != base.get("height") or e.get("textColor") != base.get("textColor"):
                return False
            fr, br = e.find(f"{HH}fontRef"), base.find(f"{HH}fontRef")
            if fr is None or br is None or fr.get("hangul") != br.get("hangul"):
                return False
            has = {c.tag.split("}")[1] for c in e}
            return all(t in has for t in wanted) and not ({"bold", "italic", "supscript", "subscript"} & has) - set(wanted)

        def add(e):
            import lxml.etree as ET
            anchor = e.find(f"{HH}offset")
            idx = list(e).index(anchor) + 1 if anchor is not None else len(e)
            for t in wanted:
                e.insert(idx, ET.Element(f"{HH}{t}"))
                idx += 1

        # 머리 파트의 ensure_char_property는 python-hwpx의 공개 이름 목록 밖의 메서드. 목록 안의 doc.styles.ensure_run은
        # 정해진 서식 인자만 받아 글자 모양 요소를 직접 비교하고 고치는 predicate와 modifier를 대신하지 못하므로 유지
        el = self.header.ensure_char_property(predicate=same, modifier=add, base_char_pr_id=base_cp)
        self._bold_cp[key] = el.get("id")
        return self._bold_cp[key]

    def para(self, role: str, text: str, footnotes: dict | None = None, no_heading: bool = False):
        """스타일, 문단 모양, 글자 모양 참조 3종을 함께 지정한다.
        Why: style만 주면 스타일의 기본 모양이 적용되어 조판 조정과 번호 처리로 파생한 문단 모양과 글자 모양이 반영되지 않음.
        인라인: **굵게** *기울임* ^윗첨자^ <sup></sup> <sub></sub> `그대로` [^n]각주(해당 위치)."""
        r = self.refs(role)
        if role == "square" and self.numbered_square and re.match(r"^\d+\.\s", text):
            r["para_pr_id_ref"] = self._no_bullet_pp(str(r["para_pr_id_ref"]))  # 1. 2. 3. 숫자 헤더
        elif no_heading:  # 번호를 본문에 기입하므로 스타일의 자동 개요 번호를 끈다
            r["para_pr_id_ref"] = self._no_bullet_pp(str(r["para_pr_id_ref"]))
        else:
            text = self.manual_symbol.get(role, "") + text
        r["para_pr_id_ref"] = self._fit_pp(r["para_pr_id_ref"], self.fit)
        r["char_pr_id_ref"] = self._fit_cp(r["char_pr_id_ref"], self.fit)
        if (self.fit or {}).get(FIT_ONE_LINE):
            self._note_one_line(text, r["char_pr_id_ref"], self.body_w - self._para_lead(r["para_pr_id_ref"], r["char_pr_id_ref"]))
            r["para_pr_id_ref"] = self._one_line_pp(r["para_pr_id_ref"])

        p = self.doc.add_paragraph("", **r)
        p.page_break = self._take_break()
        cp = str(r["char_pr_id_ref"])
        segments = inline_segments(text)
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
                    self.add_footnote(p, footnotes.get(seg, ""), tail)
            else:  # text, code
                p.add_run(seg, char_pr_id_ref=cp)
        return p

    def _take_break(self) -> bool:
        """대기 중인 쪽 나눔을 꺼낸다. 호출한 쪽이 다음 문단의 page_break에 적용"""
        pending, self.pending_break = self.pending_break, False
        return pending

    def _break_before_block(self, host):
        """대기 중인 쪽 나눔을 표나 그림을 담은 문단에 적용.
        Why: 표와 그림은 para()를 거치지 않으므로 쪽 나눔 줄 바로 뒤의 표와 그림에서 쪽 나눔이 빠졌음"""
        if self.pending_break:
            host.page_break = self._take_break()

    def _blank_page(self, p=None):
        """머리말, 꼬리말, 쪽번호를 감춘 빈 쪽 (제본용 쪽 맞춤). 쪽 나눔 문단 하나가 쪽 전체를 차지하며 쪽 수에는 포함.
        p를 주면 그 문단을 빈 쪽의 문단으로 삼음"""
        if p is None:
            p = self.doc.add_paragraph("", **self.refs("body"))
        p.page_break = True
        p.add_page_hiding(header=True, footer=True, page_num=True)
        self.binding_blank_count += 1
        return p

    def _binding_blank(self, key: str, after_single: bool = False) -> bool:
        """단위 앞에 빈 쪽을 둘지. 쪽 배치를 조회한 문서는 조회 결과, 조회하지 못한 문서는 앞 단위가 한 쪽인 자리만"""
        return key in self.binding_blanks if self.binding_blanks is not None else after_single

    def find_binding_positions(self) -> dict[str, tuple[int, int]]:
        """홀수 쪽에 두는 단위마다 첫 문단의 (구역 순번, 구역 안 문단 순번). 렌더러의 쪽 배치 출력과 대조. 저장 직전에 호출"""
        where = {pe: (si, pi) for si, section in enumerate(self.doc.sections)
                 for pi, pe in enumerate(section.element.findall(f"{HP}p"))}
        return {key: where[pe] for key, pe in self.binding_anchors.items()}

    def add_bookmark(self, p, text: str) -> str:
        """책갈피를 문단 첫 run의 첫 컨트롤로 기록하고 이름을 돌려줌. 표를 담은 문단에서는 표보다 앞에 놓임
        p는 문단 객체 또는 문단 요소 (표 셀과 캡션의 문단은 요소로 받음)"""
        import lxml.etree as ET
        pe = getattr(p, "element", p)
        name = self.bookmark_names.issue(text)
        run = pe.find(f"{HP}run")
        if run is None:   # 글자가 없는 문단. 줄 배치 저장값보다 앞에 run을 둠
            run = ET.Element(f"{HP}run", charPrIDRef=str(self.refs("body")["char_pr_id_ref"]))
            pe.insert(0, run)
        ctrl = ET.Element(f"{HP}ctrl")
        ET.SubElement(ctrl, f"{HP}bookmark", name=name)
        run.insert(0, ctrl)
        return name

    def object_host(self, holder):
        """표나 그림 개체의 목차 책갈피를 둘 문단. 개체가 표이면 첫 셀의 첫 문단, 그 밖은 개체를 담은 문단
        Why 첫 셀: 책갈피가 표 개체 안에 있어 표를 옮기면 함께 이동. 캡션 문단 안에 두면 rhwp가 캡션을 표와 겹쳐 그림
        셀 글자를 모두 기록한 뒤에 호출 (셀 글자를 기록할 때 run을 다시 만듦)"""
        cell = next(holder.element.iter(f"{HP}tc"), None)
        if cell is not None:
            return next(cell.iter(f"{HP}p"))
        return next(a for a in holder.element.iterancestors() if a.tag == f"{HP}p")

    def add_footnote(self, p, text: str, tail: bool = True):
        """각주를 문단의 현재 끝에 붙임. 출처 각주 통합의 반복 인용과 쪽 중복 각주 정리의 대상은 앞 각주 번호의 상호참조로 대체하거나
        표시를 생략. tail은 인용 뒤에 문단 글자가 없는지 여부"""
        action, first = self.notes.resolve(text, (p.element, tail))
        if action is NoteAction.REF:
            self._note_crossref(p, *first)
        if action is not NoteAction.NEW:
            return
        el = p.add_footnote(text).element
        if not el.get("instId"):   # 상호참조가 가리킬 id. 구버전 라이브러리는 기록하지 않음
            el.set("instId", new_object_id())
        if self.note_space:
            self._space_note(el)
        self.notes.remember((el.get("instId"), el.get("number"), chr(int(el.get("suffixChar", "41")))))

    def find_note_positions(self) -> list[tuple[int, int, bool]]:
        """각주 인용 위치마다 (구역 순번, 구역 안 문단 순번, 문단 끝 여부). 쪽 중복 각주 정리가 렌더러의 쪽 배치 출력과 대조.
        표지와 목차가 구역을 나눈 뒤, 저장 직전에 호출"""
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

    def _note_crossref(self, p, inst_id: str, number: str, suffix: str):
        """각주 번호 상호참조. 한/글이 저장하는 구조(필드 시작 run, 위첨자 run 안의 번호와 필드 끝과 번호 뒤 글자)와 같게 기록.
        번호는 저장값이며 한/글이 상호참조를 갱신할 때 다시 매김"""
        import lxml.etree as ET
        pe = p.element
        style = self.header.element.find(f".//{HH}style[@id='{pe.get('styleIDRef')}']")
        base_cp = style.get("charPrIDRef") if style is not None else "0"
        runs = pe.findall(f"{HP}run")
        at = list(pe).index(runs[-1]) + 1 if runs else len(pe)   # 줄 배치 저장값보다 앞, 마지막 run 뒤
        field_id = new_object_id()
        begin_run = ET.Element(f"{HP}run", charPrIDRef=base_cp)
        begin_run.append(crossref_begin(field_id, f"?#{inst_id};3;1;0;0;", f"?#{inst_id};", "TARGET_FOOTNOTE", "OBJECT_TYPE_NUMBER"))
        sup_run = ET.Element(f"{HP}run", charPrIDRef=self._run_style(base_cp, script="sup"))
        ET.SubElement(sup_run, f"{HP}t").text = number
        ET.SubElement(ET.SubElement(sup_run, f"{HP}ctrl"), f"{HP}fieldEnd", beginIDRef=field_id, fieldid=CROSSREF_FIELD_ID)
        ET.SubElement(sup_run, f"{HP}t").text = suffix
        pe.insert(at, begin_run)
        pe.insert(at + 1, sup_run)
        pe.set("paraPrIDRef", self._bullet_shape_pp(pe.get("paraPrIDRef"), base_cp))

    def _bullet_shape_pp(self, base_pp: str, cp: str) -> str:
        """글머리표의 글자 모양을 cp로 지정한 문단 모양. 글머리표 없는 문단 모양은 그대로 반환.
        Why: 글머리표 글자 모양이 '본문 따름'이면 한/글이 문단 안 위첨자 run을 따라 글머리표까지 줄여 그림"""
        import copy
        key = (str(base_pp), "BULLETSHAPE", str(cp))
        if key in self._align_pp:
            return self._align_pp[key]
        root = self.header.element
        pp = root.find(f".//{HH}paraPr[@id='{base_pp}']")
        hd = pp.find(f"{HH}heading") if pp is not None else None
        src = root.find(f".//{HH}bullet[@id='{hd.get('idRef')}']") if hd is not None and hd.get("type") == "BULLET" else None
        head = src.find(f"{HH}paraHead") if src is not None else None
        if head is None or head.get("charPrIDRef") == str(cp):
            self._align_pp[key] = str(base_pp)
            return self._align_pp[key]
        bullets = src.getparent()
        fixed = copy.deepcopy(src)
        fixed.set("id", str(max(int(b.get("id")) for b in bullets) + 1))
        fixed.find(f"{HH}paraHead").set("charPrIDRef", str(cp))
        bullets.append(fixed)
        bullets.set("itemCnt", str(len(bullets)))
        self._align_pp[key] = self.doc.styles.ensure_paragraph_format(
            base_para_pr_id_ref=base_pp, heading={"type": "BULLET", "idRef": fixed.get("id"), "level": hd.get("level", "0")})
        return self._align_pp[key]

    def _flush_pp(self, base_pp: str) -> str:
        """좌우와 위아래 여백, 첫 줄 들여쓰기가 0인 문단 모양. 그림을 담는 셀 문단용.
        발주처 양식의 바탕글 스타일에 좌우 여백이 있으면 그 폭만큼 줄이 좁아져 그림이 잘림. 위아래 여백이 있으면 셀 안에 간격이 생김"""
        key = (str(base_pp), "FLUSH")
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=base_pp, margins={"left": 0, "right": 0, "intent": 0, "prev": 0, "next": 0})
        return self._align_pp[key]

    def _centered_refs(self, role: str) -> dict:
        """표·그림 문단은 스타일 정렬과 무관하게 가운데. 커스텀 양식의 표위치 스타일이 좌측이어도 표가 좌측에 붙지 않음."""
        r = self.refs(role)
        HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
        el = self.header.element.find(f".//{HH}paraPr[@id='{r['para_pr_id_ref']}']")
        al = el.find(f"{HH}align") if el is not None else None
        if al is None or al.get("horizontal") != "CENTER":
            r["para_pr_id_ref"] = self._aligned_pp(str(r["para_pr_id_ref"]), "CENTER")
        return r

    def _aligned_pp(self, base_pp: str, align: str) -> str:
        key = (str(base_pp), align)
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=base_pp, alignment=align)
        return self._align_pp[key]

    def _hanging_pp(self, base_pp: str, hang: int) -> str:
        """왼쪽 정렬 내어쓰기 문단 모양. 내어쓰기용 자동 탭을 켜서 첫 줄의 탭 뒤 글자를 둘째 줄의 시작 위치에 맞춘다.
        양쪽 정렬은 강제 줄 나눔으로 끝난 줄의 빈칸을 늘리므로 왼쪽 정렬"""
        key = (str(base_pp), "HANG", hang)
        if key not in self._align_pp:
            tab = self.doc.styles.ensure_tab_definition(auto_tab_left=True)
            pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=base_pp, alignment="LEFT",
                                                         margins={"intent": -hang}, tab_pr_id_ref=str(tab))
            node = self.header.element.find(f".//{HH}paraPr[@id='{pp}']")
            for intent in node.iterfind(f".//{HP}default//*"):   # 구형 한/글용 저장값(hp:default)은 새 값의 2배로 기록
                if intent.tag.endswith("}intent"):
                    intent.set("value", str(-2 * hang))
            self._align_pp[key] = pp
        return self._align_pp[key]

    def _char_metrics(self, cp) -> tuple[int, int, int]:
        """글자 모양의 글자 크기(HWPUNIT), 장평(%), 자간(%)"""
        node = self.header.element.find(f".//{HH}charPr[@id='{cp}']")
        ratio, spacing = node.find(f"{HH}ratio"), node.find(f"{HH}spacing")
        return (int(node.get("height")), int(ratio.get("hangul")) if ratio is not None else 100,
                int(spacing.get("hangul")) if spacing is not None else 0)

    def _line_percent(self, pp) -> int | None:
        """문단 모양의 줄 간격 (글자 크기 대비 %). 줄 간격 종류가 다르면 None"""
        ls = self.header.element.find(f".//{HH}paraPr[@id='{pp}']//{HH}lineSpacing")
        return int(ls.get("value")) if ls is not None and ls.get("type") == "PERCENT" else None

    def _source_row_h(self, text: str) -> int:
        """출처 행의 최소 높이 (HWPUNIT). 줄 높이는 출처 스타일의 글자 크기와 줄 간격으로 구한다"""
        u = self.refs("source")
        line = self._line_percent(u["para_pr_id_ref"]) or LINE_PERCENT_FALLBACK
        return source_row_height(text, self._char_metrics(u["char_pr_id_ref"])[0] * line / 100)

    def _char_pt(self, cp) -> float:
        """글자 모양의 글자 크기(pt)"""
        el = self.header.element.find(f".//{HH}charPr[@id='{cp}']")
        return int(el.get("height")) / 100 if el is not None and el.get("height", "").isdigit() else 10.0

    def _one_line_pp(self, pp) -> str:
        """한 줄로 입력을 켠 문단 모양. 한/글이 문단의 글자를 자간 조정으로 한 줄에 담음 (문단 모양의 한 줄로 입력 설정)"""
        key = (str(pp), "ONELINE")
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, break_setting={"line_wrap": HWPX_LINE_WRAP_SQUEEZE})
        return self._align_pp[key]

    def _para_lead(self, pp, cp) -> float:
        """문단의 좌우 여백과 글머리가 줄 폭에서 차지하는 폭 (HWPUNIT). 여백은 새 한/글 값(hp:case), 없으면 구형 값(hp:default)의 절반"""
        node = self.header.element.find(f".//{HH}paraPr[@id='{pp}']")
        case = node.find(f".//{HP}case/{HH}margin")
        margin, scale = (case, 1) if case is not None else (node.find(f".//{HP}default/{HH}margin"), 0.5)
        side = sum(int(v.get("value")) * scale for v in margin if v.tag.rsplit("}", 1)[-1] in ("left", "right")) if margin is not None else 0
        head = node.find(f"{HH}heading")
        bullet = self.header.element.find(f".//{HH}bullet[@id='{head.get('idRef')}']") if head is not None and head.get("type") == "BULLET" else None
        para_head = bullet.find(f"{HH}paraHead") if bullet is not None else None
        if para_head is None:
            return side
        size = self._char_metrics(cp)[0]
        offset = int(para_head.get("textOffset", "0"))
        if para_head.get("textOffsetType", "PERCENT") == "PERCENT":
            offset = size * offset / 100
        return side + size * glyph_em(bullet.get("char", "-"), SPACE_EM) + offset

    def _note_one_line(self, text: str, cp, room: float):
        """한 줄로 입력을 적용한 문단 하나를 집계하고 추정 자간이 알림 기준보다 작으면 WARN으로 알린다.
        Why: 한/글은 한 줄로 입력의 압축 폭에 하한을 두지 않으므로 넘친 폭이 큰 글자는 서로 겹쳐 표시됨"""
        self.one_line_count += 1
        size, ratio, spacing = self._char_metrics(cp)
        squeezed_spacing = spacing + squeeze_spacing(text, size, ratio, spacing, room)
        if squeezed_spacing < ONE_LINE_WARN_SPACING:
            print(one_line_warning([(squeezed_spacing, text)], None, "자간", ONE_LINE_WARN_SPACING))

    def _space_note(self, note):
        """각주 번호 뒤에 빈칸 1칸을 두고 각주 문단의 내어쓰기 폭을 번호, 번호 뒤 문자, 빈칸의 폭으로 지정. 둘째 줄이 빈칸 뒤 글자의 시작 위치에서 시작.
        번호 자릿수마다 폭이 다르므로 각주마다 그 각주의 번호로 계산. 구간 조판은 전체 문서의 번호"""
        para = note.find(f".//{HP}subList/{HP}p")
        texts = [t for t in para.iter(f"{HP}t")] if para is not None else []
        if not texts:
            return
        texts[0].text = " " + (texts[0].text or "")
        frame = getattr(self, "part_frame", None)
        number = str(int(note.get("number")) + (frame.notes if frame and frame.notes else 0))
        size, ratio, spacing = self._char_metrics(texts[0].getparent().get("charPrIDRef"))
        hang = round(size * (note_prefix_em(number, chr(int(note.get("suffixChar", "41"))), SPACE_EM) * ratio / 100
                             + (len(number) + 2) * spacing / 100))
        key = (para.get("paraPrIDRef"), "NOTESPACE", hang)
        if key not in self._align_pp:
            pp = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=para.get("paraPrIDRef"), margins={"intent": -hang})
            node = self.header.element.find(f".//{HH}paraPr[@id='{pp}']")
            for intent in node.iterfind(f".//{HP}default//*"):   # 구형 한/글용 저장값(hp:default)은 새 값의 2배로 기록
                if intent.tag.endswith("}intent"):
                    intent.set("value", str(-2 * hang))
            self._align_pp[key] = pp
        para.set("paraPrIDRef", self._align_pp[key])

    def _fit_pp(self, pp, fit: dict | None) -> str:
        """조판 조정의 줄 간격 증감을 더한 문단 모양. 줄 간격이 글자 크기 대비 %가 아닌 문단 모양은 그대로 둔다"""
        base = self._line_percent(pp)
        if not (fit or {}).get("line") or base is None:
            return str(pp)
        key = (str(pp), "FIT", fit["line"])
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=pp, line_spacing=round(fit_value("line", base, fit)))
        return self._align_pp[key]

    def _fit_cp(self, cp, fit: dict | None, sized: bool = False) -> str:
        """조판 조정의 장평과 자간 증감을 더한 글자 모양. sized는 표의 칸: 글자 크기 증감도 더한다"""
        fit = fit or {}
        size = fit.get("size", 0) if sized else 0
        if not (fit.get("ratio") or fit.get("spacing") or size):
            return str(cp)
        key = (str(cp), fit.get("ratio", 0), fit.get("spacing", 0), size)
        if key not in self._fit_cp_cache:
            def shift(e):
                if size and e.get("height", "").isdigit():
                    e.set("height", str(round(fit_value("size", int(e.get("height")) / 100, fit) * 100)))
                for tag in ("ratio", "spacing"):
                    node = e.find(f"{HH}{tag}")
                    if node is not None:
                        for lang, val in node.attrib.items():
                            node.set(lang, str(round(fit_value(tag, int(val), fit))))
            self._fit_cp_cache[key] = self.header.ensure_char_property(modifier=shift, base_char_pr_id=cp).get("id")
        return self._fit_cp_cache[key]

    def _no_bullet_pp(self, base_pp: str) -> str:
        key = (base_pp, "NOBULLET")
        if key not in self._align_pp:
            self._align_pp[key] = self.doc.styles.ensure_paragraph_format(
                base_para_pr_id_ref=base_pp, heading={"type": "NONE", "idRef": "0", "level": "0"})
        return self._align_pp[key]


    def gap(self):
        for _ in range(BLOCK_GAP_LINES):
            self.doc.add_paragraph("", **self.refs("body"))


    def _cover_char(self, height: int, bold: bool) -> str:
        base = str(self.refs("chapter")["char_pr_id_ref"])
        HH = "{http://www.hancom.co.kr/hwpml/2011/head}"

        def mod(e):
            import lxml.etree as ET
            e.set("height", str(height))
            b = e.find(f"{HH}bold")
            if bold and b is None:
                anchor = e.find(f"{HH}offset")
                e.insert(list(e).index(anchor) + 1, ET.Element(f"{HH}bold"))
            if not bold and b is not None:
                e.remove(b)
        font = self.header.element.find(f".//{HH}charPr[@id='{base}']").find(f"{HH}fontRef").get("hangul")
        return self.header.ensure_char_property(
            predicate=lambda e: e.get("height") == str(height) and e.find(f"{HH}fontRef").get("hangul") == font
            and (e.find(f"{HH}bold") is not None) == bold, modifier=mod, base_char_pr_id=base).get("id")

    def _people_table(self, rows: list[list[str]], pt: int):
        """제출문의 참여 인력 표: 테두리 없는 3열(구분, 성명, 직급). 표를 담은 가운데 정렬 문단을 돌려줌
        Why 표: 탭이나 빈칸으로 맞춘 열은 글꼴과 렌더러에 따라 어긋남"""
        body_ref = self.refs("body")
        p = self.doc.add_paragraph("", **body_ref)
        p.element.set("paraPrIDRef", self._aligned_pp(str(body_ref["para_pr_id_ref"]), "CENTER"))
        widths = [round(self.body_w * ratio) for ratio in LETTER_PEOPLE_WIDTHS]
        t = p.add_table(len(rows), len(widths), width=sum(widths))
        t.element.set("numberingType", "NONE")   # 표 번호 집계에서 제외
        t.set_column_widths(widths)
        no_border = self._border_fill([])
        cp = self._cover_char(pt, False)
        left = self._aligned_pp(str(body_ref["para_pr_id_ref"]), "LEFT")
        for ri, row in enumerate(rows):
            for ci, value in enumerate(row):
                t.set_cell_text(ri, ci, value)
                cell = t.cell(ri, ci)
                for pe in cell.element.iter(f"{HP}p"):
                    pe.set("paraPrIDRef", left)
                    pe.set("styleIDRef", str(body_ref["style"]))
                    for run in pe.iter(f"{HP}run"):
                        run.set("charPrIDRef", cp)
                cell.element.set("borderFillIDRef", no_border)
                cell.set_size(height=LETTER_PEOPLE_ROW_H)
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        return p

    def _front_matter(self, cover: dict | None):
        """표지, 제출문, 목차를 앞부분 구역(section0)에 두고 본문을 새 구역으로 옮긴다. 본문 쪽번호는 1부터 시작."""
        import copy
        import lxml.etree as ET
        s0 = self.doc.sections[0]
        s1 = self.doc.add_section(after=0)
        old = s1.paragraphs[0].element
        old.getparent().replace(old, copy.deepcopy(s0.paragraphs[0].element))
        for p in list(s0.element)[1:]:
            s0.element.remove(p)
            s1.element.append(p)
        self.body_section = s1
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
            s0.element.append(p.element)  # add_paragraph는 마지막 구역에 붙이므로 앞부분 구역으로 이동
            return p
        indent_pp: dict[int, str] = {}   # 왼쪽 여백 → 목차 절 스타일에서 파생한 문단 모양
        starting = None   # 제본용 쪽 맞춤: 다음 문단에서 시작하는 단위의 이름
        for it in front_matter_items(cover, self.toc, self.toc_items, self.toc_pages, self.letter, self.binding):
            kind = it["kind"]
            if kind == "odd_start":   # 다음 단위를 홀수 쪽에서 시작. 빈 쪽이 필요한 자리는 쪽 배치 조회가 정함
                if self._binding_blank(it["key"], it["after_single"]):
                    self._blank_page(front())
                starting = it["key"]
                continue
            if kind == "blank":
                p = front(page_break=it.get("page_break", False))
            elif kind == "cover":
                p = front(it["text"], self._cover_char(it["pt"], it["bold"]))
            elif kind == "letter":
                p = front(it["text"], self._cover_char(it["pt"], it["bold"]),
                          self._aligned_pp(str(body_ref["para_pr_id_ref"]), it["align"]))
            elif kind == "people":
                p = self._people_table(it["rows"], it["pt"])
                s0.element.append(p.element)
            elif kind == "toc_title":
                ch = self.refs("chapter")
                p = front(it["text"], str(ch["char_pr_id_ref"]), self._aligned_pp(str(ch["para_pr_id_ref"]), "CENTER"),
                          page_break=bool(it["page_break"]))
            else:  # toc_entry, list_entry
                item = it.get("item")
                text = it["text"]
                r = self.refs("toc_chapter" if item == "chapter" else "toc_section")
                pp, cp = str(r["para_pr_id_ref"]), str(r["char_pr_id_ref"])
                left = TOC_LIST_INDENT if kind == "list_entry" else TOC_INDENT[item]
                if kind == "list_entry" or item not in ("chapter", "section"):   # 장과 절은 스타일의 여백 그대로
                    if left not in indent_pp:
                        indent_pp[left] = self.doc.styles.ensure_paragraph_format(base_para_pr_id_ref=pp, margins={"left": left})
                    pp = indent_pp[left]
                p = front(text, cp, pp)
                p.element.set("styleIDRef", str(r["style"]))
                if it["name"] or it["page"] is not None:   # 항목 문구, 오른쪽 점선 탭, 쪽번호(쪽 참조 또는 일반 글자) 순서
                    tnode = [t for t in p.element.iter(f"{HP}t") if t.text][-1]
                    unit = TOC_UNIT_W[0] if item == "chapter" else TOC_UNIT_W[1]
                    value = toc_refs.PLACEHOLDER if it["page"] is None else str(it["page"])
                    width = max(TOC_TAB_POS - left - _weighted_len(text) * unit - len(value) * unit, 1000)
                    ET.SubElement(tnode, f"{HP}tab", width=str(width), leader="3", type="2")
                    runs = p.element.findall(f"{HP}run")
                    ref_run = ET.Element(f"{HP}run", charPrIDRef=cp)
                    runs[-1].addnext(ref_run)
                    if it["page"] is None:
                        toc_page_ref(ref_run, it["name"], value)
                    else:
                        ET.SubElement(ref_run, f"{HP}t").text = value
            if starting:
                self.binding_anchors[starting], starting = p.element, None
        if starting:   # 본문: 본문 구역의 첫 문단
            self.binding_anchors[starting] = s1.paragraphs[0].element

    def set_header(self, spec: str | None):
        """머리말 (기본 OFF). "텍스트;align=LEFT|CENTER|RIGHT". 본문 구역에만 적용.
        python-hwpx는 머리말을 첫 문단의 ctrl 한 곳에 쓴다. 6.x로 만든 양식은 secPr 안에 머리말 사본과 headerApply를
        함께 두었고 이 둘은 OWPML 스키마에 없는 구조이므로 양식에 남은 것을 제거한 뒤 ctrl 쪽 문단의 정렬을 지정."""
        if not spec:
            return
        text, align = parse_header_spec(spec)
        sec = self.doc.sections[-1]
        self.doc.page.set_header(text=text, section=sec)
        body_pp = str(self.refs("body")["para_pr_id_ref"])
        pp = self._aligned_pp(body_pp, align)
        HPH = f"{HP}header"
        first = sec.paragraphs[0].element
        sec_pr = first.find(f".//{HP}secPr")
        if sec_pr is not None:
            for h in [el for tag in ("header", "headerApply") for el in sec_pr.iter(f"{HP}{tag}")]:
                h.getparent().remove(h)
        for h in first.iter(HPH):
            for pe in h.iter(f"{HP}p"):
                pe.set("paraPrIDRef", pp)

    def set_page_number(self, on: bool):
        """꼬리말 쪽번호. 기본 OFF (취합 시 번호 충돌 방지). ON이면 가운데 아래 '- N -'."""
        for sec in self.doc.sections:  # 앞부분 구역은 항상 제거, 본문 구역만 on에 따라 삽입
            fp = sec.paragraphs[0].element
            for ctrl in list(fp.iter(f"{HP}ctrl")):
                if ctrl.find(f"{HP}pageNum") is not None:
                    ctrl.getparent().remove(ctrl)
        first = self.doc.sections[-1].paragraphs[0].element
        for ctrl in list(first.iter(f"{HP}ctrl")):
            if ctrl.find(f"{HP}pageNum") is not None:
                ctrl.getparent().remove(ctrl)
        if on:
            import lxml.etree as ET
            run = first.find(f"{HP}run")
            ctrl = ET.Element(f"{HP}ctrl")
            ET.SubElement(ctrl, f"{HP}pageNum", pos="BOTTOM_CENTER", formatType="DIGIT", sideChar="-")
            # 한/글 저작 순서(구역 정의, 단 정의, 쪽번호)를 따름. 쪽번호를 단 정의 앞에 두면 한/글이
            # 첫 구역의 여백을 기본값(좌우 30mm)으로 읽어 본문 폭이 150mm로 줄고 표가 인쇄 영역을 넘음
            anchor = next((c for c in run.findall(f"{HP}ctrl") if c.find(f"{HP}colPr") is not None),
                          run.find(f"{HP}secPr"))
            run.insert(list(run).index(anchor) + 1 if anchor is not None else 0, ctrl)

    def _cell_line_role(self, line: str) -> str | None:
        return cell_line_role(line, self.p)

    def _border_fill(self, sides: list[str], fill: str | None = None) -> str:
        """테두리 정의를 만들고 4변 상태를 요소에서 직접 확인·강제한다.
        Why: 라이브러리 버전에 따라 active_borders 해석이 달라 투명 행에 선이 남는 사례가 있었다."""
        HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
        bid = self.doc.styles.ensure_border_fill(border_color=BORDER_COLOR, border_width_mm=BORDER_WIDTH_MM,
                                                 active_borders=sides, fill_color=fill)
        el = self.header.element.find(f".//{HH}borderFill[@id='{bid}']")
        if el is not None:
            for side in ("left", "right", "top", "bottom"):
                b = el.find(f"{HH}{side}Border")
                if b is not None:
                    b.set("type", "SOLID" if side in sides else "NONE")
        return str(bid)

    def _transparent_row(self, t, ri: int, ncol: int, text: str, role: str, align: str, fit: dict | None = None, one_line_w: float | None = None):
        """표 안의 투명 병합 행 (단위, 자료). 수동 편집 때 표와 함께 이동하도록 표 내부에 둔다. 조판 조정의 장평과 자간은 본문 셀과 같이 적용하여 투명 행도 같은 수단으로 줄 정리.
        one_line_w는 한 줄로 입력을 적용한 행의 표 폭 (HWPUNIT). 행의 줄(개행)마다 한 줄에 담김"""
        no_border = self._border_fill([])
        u = self.refs(role)
        cp = self._fit_cp(u["char_pr_id_ref"], fit)
        pp = self._aligned_pp(str(u["para_pr_id_ref"]), align)
        label, body = row_label(text) if role == "source" else ("", text)
        if label:   # 출처 표기나 ※ 표지로 시작하는 행: 탭과 내어쓰기로 둘째 줄부터 첫 줄 문구의 시작 위치에 맞춤 (나눈 줄과 폭을 넘어 접힌 줄 모두)
            text = f"{label}\t{body}"
            pp = self._hanging_pp(pp, label_hang_hu(label, *self._char_metrics(cp)))
        t.set_cell_text(ri, 0, text)
        if one_line_w is not None:   # 셀의 한 줄로 입력 설정으로 기록하고 가장 많이 압축되는 줄로 알림 여부를 판단
            sub_list = t.cell(ri, 0).element.find(f"{HP}subList")
            if sub_list is not None:
                sub_list.set("lineWrap", HWPX_LINE_WRAP_SQUEEZE)
            metrics = self._char_metrics(cp)
            room = one_line_w - CELL_MARGIN[0] - CELL_MARGIN[1] - (label_hang_hu(label, *metrics) if label else 0)
            self._note_one_line(min(body.split("\n"), key=lambda ln: squeeze_spacing(ln, *metrics, room)), cp, room)
        for pe in t.cell(ri, 0).element.iter(f"{HP}p"):
            pe.set("paraPrIDRef", pp)
            pe.set("styleIDRef", str(u["style"]))
            for run in pe.iter(f"{HP}run"):
                run.set("charPrIDRef", cp)
        for ci in range(ncol):
            t.cell(ri, ci).element.set("borderFillIDRef", str(no_border))
            t.cell(ri, ci).set_size(height=self._source_row_h(text) if role == "source" else ROW_BASE_H)
        if ncol > 1:
            t.merge_cells(ri, 0, ri, ncol - 1)

    def attach_caption(self, holder, kind: str, text: str, side: str, width: int):
        """개체 부착 캡션(한/글 캡션 기능). 번호는 autoNum 필드이며 장 시작 시 재시작. 캡션 문단을 돌려줌"""
        role = "table_title" if kind == "TABLE" else "fig_title"
        r = self.refs(role)
        # set_caption은 python-hwpx의 공개 이름 목록 밖의 메서드. 목록에 캡션을 만드는 다른 이름이 없어 유지
        cap = holder.set_caption("", side=side, width=width, gap=CAPTION_GAP, char_pr_id_ref=r["char_pr_id_ref"])
        cp = cap.paragraphs[0]
        cp.element.set("paraPrIDRef", str(r["para_pr_id_ref"]))
        cp.element.set("styleIDRef", str(r["style"]))
        for run in [c for c in cp.element if c.tag == f"{HP}run"]:
            cp.element.remove(run)
        cap = label("caption.table" if kind == "TABLE" else "caption.figure")
        open_b, close_b = f"{cap['open']}{cap['label']} ", f"{cap['close']} "
        prefix = self.p.get("caption_prefix", "").format(c=max(self.n["chapter"], 1))
        run = cp.add_run(open_b + prefix, char_pr_id_ref=r["char_pr_id_ref"])
        import lxml.etree as ET
        an = ET.SubElement(ET.SubElement(run.element, f"{HP}ctrl"), f"{HP}autoNum", num="1", numType=kind)
        ET.SubElement(an, f"{HP}autoNumFormat", type="DIGIT", userChar="", prefixChar="", suffixChar="", supscript="0")
        cp.add_run(close_b + text, char_pr_id_ref=r["char_pr_id_ref"])
        return cp

    # ── 헤더 계위 ───────────────────────────────────────────────────────
    def heading(self, level: int, text: str):
        text = NUM_PREFIX_RE.sub("", text).strip()
        role = ("chapter", "section", "subsection", "ganada")[level - 1]
        manual = self.p["numbering"] == "manual"
        if level == 1:
            self.n.update(chapter=self.n["chapter"] + 1, section=0, subsection=0, ganada=0)
            if self.page_break in ("chapter", "section") and self.n["chapter"] > 1:
                self.pending_break = True
            label = self.p["chapter_format"].format(n=self.n["chapter"], t=text)
        elif level == 2:
            self.n.update(section=self.n["section"] + 1, subsection=0, ganada=0)
            label = (self.p.get("section_format", "{c}.{s} {t}").format(c=max(self.n["chapter"], 1), s=self.n["section"], t=text)
                     if manual else text)
            # 절 단위 나눔: 장 직후 첫 절과 문서 첫 절은 이미 새 쪽이므로 제외
            if self.page_break == "section" and not (self.n["section"] == 1 and self.n["chapter"] > 0) \
                    and self.n["total_section"] > 0:
                self.pending_break = True
            self.n["total_section"] += 1
        elif level == 3:
            self.n.update(subsection=self.n["subsection"] + 1, ganada=0)
            label = (self.p.get("subsection_format", "{c}.{s}.{ss} {t}").format(
                c=max(self.n["chapter"], 1), s=max(self.n["section"], 1), ss=self.n["subsection"], t=text) if manual else text)
        else:
            self.n["ganada"] += 1
            label = f"{letter_label(self.n['ganada'])} {text}"
        p = self.para(role, label, no_heading=manual and level in (2, 3))
        self.toc_mark(role, label, p)
        if level == 1 and self.p.get("caption_prefix"):  # 장별 <표 N-1>부터 재시작
            p.add_number_restart(kind="TABLE", number=1)
            p.add_number_restart(kind="PICTURE", number=1)

    # ── 표 ──────────────────────────────────────────────────────────────
    def table(self, e: Element):
        rows = [r + [""] * (max(len(x) for x in e.data["rows"]) - len(r)) for r in e.data["rows"]]
        nrow, ncol = len(rows), len(rows[0])
        widths = e.data.get("split_widths") or calc_col_widths(rows, self.table_max_w)
        aligns = col_aligns(rows, e.data["aligns"])
        hdr = table_header_rows(e, rows)
        labels = e.data.get("label_cells", set())
        strong_cells = emphasis_cells(e, nrow, ncol, hdr)
        table_w = sum(widths)
        if nrow > LONG_TABLE_ROWS and self.long_table_mode == "split":  # 물리 분할: 청크마다 제목행 재부착
            for sub in split_table(e, rows, widths):
                self.table(sub)
            return
        self.gap()
        r = self._centered_refs(table_pos_role(self.p, bool(e.text)))
        unit = e.data.get("unit")
        sources = e.data.get("sources", [])
        head = 1 if unit else 0  # 단위 행: 머리글 위 투명 병합 셀 (수동 편집 관행, 표 우측 끝 정렬)
        engine_long = nrow > LONG_TABLE_ROWS and not e.data.get("split_done")   # 장표: 글자취급 해제 대상
        # 쪽 경계에서 나누는 표: 글자취급 해제 대상
        page_split = table_page_split(e, engine_long, self.cell_break)
        if page_split:
            self._long_table_gap()
        t = self.doc.add_table(nrow + head + len(sources), ncol, width=table_w, **r)
        self._break_before_block(t.paragraph)
        if e.text:
            self.caption_uncounted = bool(e.data.get("uncounted"))   # 번호 제외 표의 캡션은 번호와 목차 등록 없이 기록
            self.attach_caption(t, "TABLE", e.text, "TOP", table_w)
            self.caption_uncounted = False
        t.set_column_widths(widths)
        bf = {}
        fit = e.data.get("fit")
        attached, table_w = one_line_attached(fit), sum(widths)   # 한 줄로 입력을 적용할 부속 행의 종류
        if unit:
            self._transparent_row(t, 0, ncol, unit, "unit", "RIGHT", fit, table_w if "unit" in attached else None)
        for k, src in enumerate(sources):  # 자료 행: 표 아래 투명 병합 셀, 좌측 정렬
            self._transparent_row(t, head + nrow + k, ncol, src, "source", "LEFT", fit, table_w if attached_row_kind(src) in attached else None)
        for ci in range(ncol):
            sides = edge_sides(ci, ci, ncol)
            bf[(ci, True)] = self._border_fill(sides, HEADER_FILL)
            bf[(ci, False)] = self._border_fill(sides)
        cell_cp = str(self.refs("table_cell")["char_pr_id_ref"])
        vspans, hspans = table_spans(rows, hdr, self.merge_mode)
        line_scale = fit_line_scale(self._line_percent(self.refs("table_cell")["para_pr_id_ref"]), fit)
        size_scale = fit_size_scale(self._char_pt(cell_cp), fit)
        height_scale = line_scale * size_scale
        one_line = one_line_cells(fit, nrow, ncol)   # 한 줄로 입력을 적용할 칸. 셀의 한 줄로 입력 설정으로 기록
        tight: list[tuple[float, str]] = []   # 추정 자간이 알림 기준보다 작은 칸 (자간, 문구)
        heights = [round(h * height_scale) for h in row_heights(rows, widths, hdr, vspans, hspans, fit_char_scale(fit) * size_scale,
                                                                 fit_cell_margin(fit), fit_row_pad_scale(fit, height_scale), one_line)]
        total_h = sum(heights)
        span_end = {(ri, c0): c1 for ri, c0, c1 in hspans}   # 가로 병합 칸의 끝 열 (칸 폭 계산)
        for ri, row in enumerate(rows):
            row_h = heights[ri]
            for ci, val in enumerate(row):
                squeeze = (ri, ci) in one_line and val.strip() not in ("", "^", "<")
                val, bullet_roles = cell_lines(val, self._cell_line_role)
                t.set_cell_text(ri + head, ci, val, split_paragraphs=True)
                cell = t.cell(ri + head, ci)
                cell.set_size(height=row_h)
                kind = diagram_cell_kind(e, ri, ci, val, hdr)
                is_head = ri < hdr if kind is None else kind == "title"   # 상자 도식 표는 제목 칸마다 머리글 모양
                is_head = is_head or (ri, ci) in labels   # 머리글 없는 표의 항목 이름 칸
                strong = (ri, ci) in strong_cells
                role, align = cell_role(cell_align(aligns[ci], val), is_head)
                if kind == "gap":
                    align = "CENTER"
                ref = self.refs(role)
                pp = str(ref["para_pr_id_ref"])
                if align:
                    pp = self._aligned_pp(pp, align)
                cp = self._run_style(cell_cp, bold=True) if is_head else str(ref["char_pr_id_ref"])
                for li, pe in enumerate(cell.element.iter(f"{HP}p")):
                    br = bullet_roles[li] if li < len(bullet_roles) and not is_head else None
                    bref = self.refs(br) if br else None
                    pe.set("paraPrIDRef", self._fit_pp(str(bref["para_pr_id_ref"]) if bref else pp, fit))
                    pe.set("styleIDRef", str(bref["style"] if bref else ref["style"]))
                    for run in pe.iter(f"{HP}run"):
                        run_cp = str(bref["char_pr_id_ref"]) if bref else cp
                        if strong:
                            run_cp = self._run_style(run_cp, bold=True)
                        run.set("charPrIDRef", self._fit_cp(run_cp, fit, sized=True))
                if squeeze:
                    sub_list = cell.element.find(f"{HP}subList")
                    if sub_list is not None:
                        sub_list.set("lineWrap", HWPX_LINE_WRAP_SQUEEZE)
                    self.one_line_count += 1
                    margin = fit_cell_margin(fit)
                    room = sum(widths[ci:span_end.get((ri, ci), ci) + 1]) - margin[0] - margin[1]
                    size, ratio, spacing = self._char_metrics(self._fit_cp(cp, fit, sized=True))
                    lowest = min((spacing + squeeze_spacing(ln, size, ratio, spacing, room), ln) for ln in val.split("\n"))
                    if lowest[0] < ONE_LINE_WARN_SPACING:
                        tight.append(lowest)
                cell.element.set("borderFillIDRef", str(bf[(ci, is_head)]))
                cell.element.set("hasMargin", "1")  # cellMargin 값이 적용되려면 필요
                cm = cell.element.find(f"{HP}cellMargin")
                if cm is not None:
                    for side, mv in zip(("left", "right", "top", "bottom"), fit_cell_margin(fit)):
                        cm.set(side, str(mv))
                if ri < hdr:
                    cell.element.set("header", "1")
        sz = t.element.find(f"{HP}sz")
        if sz is not None:  # 표 높이가 행 높이 합보다 크면 렌더러가 마지막 행을 늘여 그린다
            sz.set("height", str(total_h + ROW_BASE_H * head + sum(map(self._source_row_h, sources))))
        pos = t.element.find(f"{HP}pos")
        if pos is not None:  # 글자취급 표는 문단 정렬을 따르므로 pos 정렬도 CENTER로 맞춰 해석 충돌 제거
            pos.set("horzAlign", "CENTER")
        if tight:
            print(one_line_warning(tight, e.text or rows[0][0], "자간", ONE_LINE_WARN_SPACING))
        regions = merge_regions(vspans, hspans, hdr)
        # 모든 행에서 왼쪽 칸에 병합된 열은 라이브러리가 병합할 때 격자에서 지움. 남은 열의 원고 열 번호를 kept에 기록
        kept = kept_columns(regions, nrow, ncol)
        if len(kept) < ncol:
            # 열이 지워지면 그 오른쪽 칸의 열 번호가 당겨지므로 오른쪽 영역부터 병합하여 남은 영역의 열 번호를 유지
            regions = sorted(regions, key=lambda reg: -reg[1])
        for r0, c0, r1, c1 in regions:  # 세로 병합(연속 동일 라벨, '^' 지시), 가로 병합('<' 지시), 두 방향이 겹친 직사각형 병합
            for rr in range(r0, r1 + 1):
                for cc in range(c0, c1 + 1):
                    if (rr, cc) != (r0, c0):
                        t.set_cell_text(head + rr, cc, "")
            t.merge_cells(head + r0, c0, head + r1, c1)
        if len(kept) != t.column_count:   # 라이브러리의 격자 정리 방식이 달라진 경우. 원고 열 번호를 그대로 사용
            kept = list(range(ncol))
        elif len(kept) < ncol:
            gone = ", ".join(str(ci + 1) for ci in range(ncol) if ci not in kept)
            print(f"LINT: 표 '{e.text or rows[0][0]}'의 {gone}번째 열은 모든 행에서 왼쪽 칸에 병합됨. 해당 열의 폭을 왼쪽 열에 합쳐 조판")
        sz_w = t.element.find(f"{HP}sz")
        if sz_w is not None and sz_w.get("width") != str(table_w) and len(kept) == t.column_count:
            # 라이브러리는 한 열짜리 칸의 여백을 기준으로 열 폭의 하한을 두어 표를 넓힘. 병합 전에는 모든 칸이 한 열짜리이므로
            # 병합 칸의 일부로만 쓰이는 좁은 열까지 넓어짐. 병합을 마친 뒤 지정한 폭으로 다시 배분
            sz_w.set("width", str(table_w))
            t.set_column_widths(folded_widths(widths, kept))
        # 병합 뒤 실제 스팬 기준으로 좌우 바깥선 재지정 (병합 셀이 표 끝까지 닿으면 그 쪽 선을 비운다)
        for tc in t.element.iter(f"{HP}tc"):
            addr = tc.find(f"{HP}cellAddr")
            span = tc.find(f"{HP}cellSpan")
            if addr is None or span is None:
                continue
            c0 = int(addr.get("colAddr")); r0 = int(addr.get("rowAddr"))
            c1 = c0 + int(span.get("colSpan")) - 1
            if r0 < head or r0 >= head + nrow:
                continue  # 단위 행과 출처 행은 투명 (nrow는 머리글 포함 행 수)
            # 격자 열 번호를 원고 열 번호로 환산 (지워진 열이 없으면 같은 값)
            c0, c1 = kept[c0], (kept[c1 + 1] - 1 if c1 + 1 < len(kept) else ncol - 1)
            is_head = r0 < head + hdr or (r0 - head, c0) in labels
            fill = HEADER_FILL if is_head else EMPHASIS_FILL if (r0 - head, c0) in strong_cells else None
            sides = edge_sides(c0, c1, ncol)
            kind = diagram_cell_kind(e, r0 - head, c0, rows[r0 - head][c0], hdr)
            if kind:   # 상자 도식 표: 상자 칸은 사방 테두리, 빈 칸과 진행 기호 칸은 테두리와 채움 없음
                sides, fill = ([], None) if kind == "gap" else (DIAGRAM_SIDES, HEADER_FILL if kind == "title" else None)
            tc.set("borderFillIDRef", self._border_fill(sides, fill))
        if page_split:  # 글자취급 해제, 한/글이 쪽 경계에서 표를 나누고 제목행 반복
            t.element.set("repeatHeader", "1")
            t.element.set("pageBreak", HWPX_PAGE_BREAK[page_split])
            if head:  # 한/글은 표 맨 위부터 이어진 제목 셀 행만 반복하므로 단위 행도 제목 셀로 지정
                for tc in t.element.iter(f"{HP}tc"):
                    addr = tc.find(f"{HP}cellAddr")
                    if addr is not None and addr.get("rowAddr") == "0":
                        tc.set("header", "1")
            if pos is not None:
                pos.set("treatAsChar", "0")
                pos.set("flowWithText", "1")
        if page_split:
            self._long_table_gap()
        self.after_block = True

    def _long_table_gap(self):
        """글자취급을 해제한 표의 앞뒤에 두는 바탕글 빈 문단. 대기 중인 쪽 나눔은 첫 빈 문단에 적용하여 빈 문단과 표가 함께 새 쪽에서 시작"""
        for _ in range(LONG_TABLE_GAP_LINES):
            self._break_before_block(self.doc.add_paragraph("", **self.refs("body")))

    # ── 그림 ────────────────────────────────────────────────────────────
    def image(self, e: Element):
        prepared = prepare_image(e)
        if prepared is None:
            return
        data, fmt, w_mm, h_mm = prepared
        self.gap()
        r = self._centered_refs("fig_pos")
        w_hu, h_hu, table_w = figure_size(e, w_mm, h_mm, self.body_w)
        sources = e.data.get("sources", [])
        if not FIGURE_IN_TABLE:
            pic = self.doc.add_picture(data, fmt, width_mm=w_hu * 25.4 / 7200, height_mm=h_hu * 25.4 / 7200, **r)
            if e.text:
                self.attach_caption(pic, "PICTURE", e.text, "BOTTOM", w_hu)
            for src in sources:
                self.para("source", src)
            self.after_block = True
            return
        # 투명 1열 표에 그림을 넣고 표를 그림 번호 유형으로 지정. 내부 그림은 번호 집계에서 제외
        t = self.doc.add_table(1 + len(sources), 1, width=table_w, **r)
        self._break_before_block(t.paragraph)
        item = self.doc.media.add_image(data, fmt)
        cell = t.cell(0, 0)
        # 그림 셀 문단은 바탕글 스타일. 그림 앞뒤 간격은 표를 담은 문단의 그림 위치 스타일 여백이 담당하므로 셀 안에는 문단 여백을 두지 않음
        inner = self._centered_refs("body")
        pic = cell.paragraphs[0].add_picture(item, width=w_hu, height=h_hu, char_pr_id_ref=inner["char_pr_id_ref"])
        img = next((el for el in pic.element.iter() if el.tag.endswith("}img")), None)
        if img is None or not img.get("binaryItemIDRef"):
            sys.exit(f"ERROR: 그림 바이너리 참조 누락 ({e.data['path']}). python-hwpx media.add_image 반환값 확인 필요")
        pic.element.set("numberingType", "NONE")
        for pe in cell.element.iter(f"{HP}p"):
            pe.set("paraPrIDRef", self._flush_pp(str(inner["para_pr_id_ref"])))
            pe.set("styleIDRef", str(inner["style"]))
        cell.element.set("borderFillIDRef", self._border_fill([]))
        # 표 폭과 셀 높이 산정에 쓴 여백을 셀에 직접 기록. 라이브러리의 표 기본 여백이 바뀌어도 그림 크기와 셀 안 크기가 같음
        cell.element.set("hasMargin", "1")
        cm = cell.element.find(f"{HP}cellMargin")
        if cm is not None:
            cm.set("left", str(CELL_MARGIN[0]))
            cm.set("right", str(CELL_MARGIN[1]))
            cm.set("top", str(FIGURE_CELL_MARGIN_TB))
            cm.set("bottom", str(FIGURE_CELL_MARGIN_TB))
        cell_h = h_hu + 2 * FIGURE_CELL_MARGIN_TB   # 행의 최소 높이는 그림 높이 + 그림 셀 위아래 여백. 셀 안의 여유는 셀 여백이 담당
        cell.set_size(height=cell_h)
        attached = one_line_attached(e.data.get("fit"))   # 한 줄로 입력을 적용할 부속 행의 종류
        for k, src in enumerate(sources):
            self._transparent_row(t, 1 + k, 1, src, "source", "LEFT", e.data.get("fit"), table_w if attached_row_kind(src) in attached else None)
        t.element.set("numberingType", "PICTURE")
        pos = t.element.find(f"{HP}pos")
        if pos is not None:
            pos.set("horzAlign", "CENTER")
        sz = t.element.find(f"{HP}sz")
        if sz is not None:
            sz.set("height", str(cell_h + sum(map(self._source_row_h, sources))))
        if e.text:
            self.attach_caption(t, "PICTURE", e.text, FIG_CAPTION_SIDE, table_w)
        self.after_block = True

    @staticmethod
    def _image_mm(data: bytes, fmt: str) -> tuple[float, float]:
        return image_mm(data)

    # ── 실행 ────────────────────────────────────────────────────────────
    def build(self, elems: list[Element], footnotes: dict, out: str):
        self.check_toc_styles()
        skip = 0
        for idx, e in enumerate(elems):
            if skip:
                skip -= 1
                continue
            if e.kind in ("table", "image"):  # 직후의 ※, *, 자료: 줄은 블록 하단 투명 행으로 부착
                srcs, consumed = [], 0
                for nx in elems[idx + 1:]:
                    if nx.kind in ("note", "source"):
                        srcs.append(row_breaks(source_text(nx.text, self.source_layout)))
                    elif nx.kind == "unit" and e.kind == "table" and not e.data.get("unit"):
                        e.data["unit"] = nx.text  # 표 뒤에 적힌 단위 줄도 표 위 단위 행으로 끌어올림
                    else:
                        break
                    consumed += 1
                e.data["sources"] = srcs
                skip = consumed
            if e.kind == "note" and SOURCE_RE.match(e.text):
                e.kind = "source"   # 본문 뒤 `※ 출처:` 줄도 출처 줄. 본문 출처는 각주 원칙에 따라 `출처:` 줄과 같이 각주로 옮김
            self.notes.enter(e.kind, e.level)
            self.fit = e.data.get("fit")
            if e.kind == "source":   # 본문 뒤 출처 줄은 각주로 옮겨지므로 한 줄로 이음
                e.text = " ".join(e.text.split("\n"))
            if e.kind == "heading":
                self.heading(e.level, e.text)
                self.last_para = None   # 제목 뒤 출처 줄이 앞 절 문단의 각주로 붙지 않게 연결을 끊음
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                self.last_para = self.para(e.kind, e.text, footnotes)
            elif e.kind == "unit":
                self.para("unit", e.text)
            elif e.kind == "source":  # 표·그림에 붙지 않은 출처 줄은 직전 문단의 각주로 이동
                if self.last_para is not None:
                    self.add_footnote(self.last_para, source_label(e.text)[1])   # 각주는 출처 표기(`출처:` 등) 없이 출처 문구만 담음. `[^n]` 각주와 문구가 같아 통합 대상이 됨
                else:
                    self.para("note", e.text, footnotes)
            elif e.kind == "table":
                self.table(e)
            elif e.kind == "image":
                self.image(e)
            elif e.kind == "pagebreak":
                self.pending_break = True
        if self.toc or self.cover:
            self._front_matter(self.cover)
        self.set_page_number(self.page_number)
        self.set_header(self.header_spec)
        report = self.doc.validate()
        issues = getattr(report, "issues", [])
        if issues:
            print(f"WARN: 스키마 검증 이슈 {len(issues)}건")
            for it in list(issues)[:5]:
                print("   ", it)
        self.note_positions = self.find_note_positions()
        self.doc.save(os.path.abspath(out))
        self.doc.close()


def repair_manifest(path: str) -> int:
    """content.hpf의 opf:item을 header.xml의 binItem 및 BinData 파일과 대조하고 누락분을 등록한다.
    Why: 라이브러리 버전에 따라 다중 이미지 삽입 시 첫 항목만 매니페스트에 등록되는 사례가 있고,
    이 경우 한/글이 나머지 그림을 열지 못한다. 정합하면 파일을 건드리지 않는다."""
    MEDIA = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif",
             "bmp": "image/bmp", "tif": "image/tiff", "tiff": "image/tiff", "svg": "image/svg+xml"}
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        data = {n: z.read(n) for n in names}
    hpf = data["Contents/content.hpf"].decode("utf-8")
    header = data.get("Contents/header.xml", b"").decode("utf-8")
    have = set(re.findall(r'<opf:item[^>]*href="BinData/([^"]+)"', hpf))
    wanted: list[str] = []
    for f in re.findall(r'<hh:binItem[^>]*BinData="([^"]+)"', header):  # 1순위: header.xml binItem
        if f not in wanted:
            wanted.append(f)
    for n in names:  # 2순위: 실제 BinData 파일 (binItem에 없는 파일까지 포괄)
        if n.startswith("BinData/") and n.split("/", 1)[1] not in wanted:
            wanted.append(n.split("/", 1)[1])
    missing = [f for f in wanted if f not in have and f"BinData/{f}" in names]
    if not missing:
        return 0
    items = "".join(
        f'<opf:item id="{os.path.splitext(f)[0]}" href="BinData/{f}" '
        f'media-type="{MEDIA.get(os.path.splitext(f)[1].lstrip(".").lower(), "application/octet-stream")}" '
        f'isEmbeded="1"/>' for f in missing)
    hpf = hpf.replace("</opf:manifest>", items + "</opf:manifest>", 1)
    data["Contents/content.hpf"] = hpf.encode("utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo("mimetype"), data["mimetype"], compress_type=zipfile.ZIP_STORED)
        for n in names:
            if n != "mimetype":
                z.writestr(n, data[n])
    return len(missing)


def cmd_build(a):
    profile = PROFILES.get(a.profile) if a.profile in PROFILES else json.loads(pathlib.Path(a.profile).read_text(encoding="utf-8"))
    skeleton = a.skeleton or os.path.join(ASSET_DIR, f"{a.profile}.hwpx")
    if not os.path.exists(skeleton):
        sys.exit(f"ERROR: 스켈레톤 없음 {skeleton}")
    elems, footnotes = parse_markdown(a.input)
    for msg in lint(elems):
        print("LINT:", msg)
    out = a.output or os.path.splitext(a.input)[0] + ".hwpx"
    b = Builder(skeleton, profile, page_break=a.page_break)
    b.numbered_square = a.numbered_square
    b.source_layout = a.source_layout
    b.toc = a.toc
    b.page_number = a.page_number
    b.toc_scope = parse_toc_scope(a.toc_scope)
    b.cover = dict(kv.split("=", 1) for kv in a.cover.split(";") if "=" in kv) if a.cover else None
    b.header_spec = a.header
    b.merge_mode = a.merge
    b.long_table_mode = a.long_table
    b.build(elems, footnotes, out)
    release_escapes_in_file(out)
    fixed = repair_manifest(out)
    if fixed:
        print(f"WARN: 매니페스트 미등록 이미지 {fixed}건 자동 보정 (python-hwpx 버전 확인 권장)")
    print(toc_notice(b.toc_items, "hwpx"))
    print(f"OK: {out} (요소 {len(elems)}, 각주 {len(footnotes)})")


def toc_notice(toc_items: list[tuple[str, str, str | None]], fmt: str, renderer: str | None = None) -> str:
    """build가 출력하는 목차 쪽번호 안내 1줄. renderer는 렌더러 쪽번호를 기록한 문서의 쪽 조회 렌더러(rhwp 또는 soffice)"""
    if renderer:
        return (f"목차 항목 {len(toc_items)}건, 렌더러 쪽번호 {len(toc_items)}건 ({fmt}, {TOC_PAGE_RENDERERS[renderer]}). "
                "쪽번호는 일반 글자이며 한/글과 Word가 다시 계산하지 않음")
    refs = sum(1 for _, _, name in toc_items if name)
    if not refs:
        return f"목차 항목 {len(toc_items)}건 ({fmt}, 쪽번호 없음)" if toc_items else f"목차 없음 ({fmt})"
    head = f"목차 항목 {len(toc_items)}건, 책갈피와 쪽 참조 {refs}건 ({fmt}). 쪽번호는 자리 표시 값 '{toc_refs.PLACEHOLDER}'이며"
    if fmt == "hwpx":
        return f"{head} 한/글이 문서를 불러올 때 실제 쪽으로 계산"
    return f"{head} Word에서 Ctrl+A 후 F9로 실제 쪽을 계산"


# ═══════════════════════════════════════════════════════════════════════
# 4. skeleton: 참조 hwpx에서 스타일 시트와 본문 구역 설정만 남긴 빈 양식 추출
# ═══════════════════════════════════════════════════════════════════════
AUTHOR_META_RE = re.compile(r'(<opf:meta name="(creator|lastsaveby|date|CreatedDate|ModifiedDate)"[^>]*>)[^<]*(</opf:meta>)')


def clear_author_metadata(hpf: str) -> str:
    """content.hpf의 작성자와 일시 메타데이터를 비움. 참조 양식과 python-hwpx 빈 새 문서의 작성 정보가 납품본에 남지 않게 함"""
    return AUTHOR_META_RE.sub(r"\1\3", hpf)


def cmd_skeleton(a):
    src = zipfile.ZipFile(a.input)
    secs = sorted(n for n in src.namelist() if re.match(r"Contents/section\d+\.xml", n))
    sec_name = f"Contents/section{a.section}.xml" if a.section is not None else secs[-1]
    s = src.read(sec_name).decode("utf-8")
    # Why 깊이 계산: 첫 문단이 머리말, 꼬리말, 글상자를 담으면 그 안의 문단 끝 태그가 먼저 나오므로 여는 태그와 짝이 맞는 끝 태그를 찾음
    depth = 0
    for tag in re.finditer(r"<hp:p\b[^>]*>|</hp:p>", s):
        depth += -1 if tag.group().startswith("</") else (0 if tag.group().endswith("/>") else 1)
        if depth == 0:
            break
    first = s[: tag.end()]
    first = re.sub(r"<hp:t\b[^>]*>.*?</hp:t>", "<hp:t/>", first, flags=re.S)
    first = re.sub(r"<hp:t\b[^>]*/>", "<hp:t/>", first)
    first = re.sub(r'(<hp:p\b[^>]*?)paraPrIDRef="\d+"', r'\1paraPrIDRef="0"', first, count=1)
    first = re.sub(r'(<hp:p\b[^>]*?)pageBreak="1"', r'\1pageBreak="0"', first, count=1)
    hpf = src.read("Contents/content.hpf").decode("utf-8")
    hpf = re.sub(r'<opf:item id="section[1-9]\d*"[^>]*/>', "", hpf)
    hpf = re.sub(r'<opf:itemref idref="section[1-9]\d*"[^>]*/>', "", hpf)
    hpf = re.sub(r'<opf:item [^>]*href="BinData/[^"]*"[^>]*/>', "", hpf)
    hpf = clear_author_metadata(hpf)
    with zipfile.ZipFile(a.output, "w", zipfile.ZIP_DEFLATED) as z:
        for it in src.infolist():
            n = it.filename
            if n.startswith("BinData/") or re.match(r"Contents/section[1-9]", n) or n == "Preview/PrvImage.png":
                continue
            data = src.read(n)
            if n == "Contents/section0.xml":
                data = (first + "</hs:sec>").encode("utf-8")
            elif n == "Preview/PrvText.txt":
                data = b""  # 원본 미리보기 텍스트 제거
            elif n == "Contents/content.hpf":
                data = hpf.encode("utf-8")
            elif n == "Contents/header.xml":
                data = re.sub(rb'secCnt="\d+"', b'secCnt="1"', data)
            if n == "mimetype":
                z.writestr(zipfile.ZipInfo("mimetype"), data, compress_type=zipfile.ZIP_STORED)
            else:
                z.writestr(it, data)
    doc = hwpx_document_class().open(os.path.abspath(a.output))
    names = [s.name for s in doc.styles.values()]
    bullets = {bid: b.char for bid, b in doc.styles.bullets.items()} if hasattr(doc.styles, "bullets") else {}
    doc.close()
    profile = {"numbering": "manual", "chapter_format": "제{n}장 {t}"}
    guess = {"chapter": ("장 제목", "장"), "section": ("절 제목", "1.1", "절"), "subsection": ("1.1.1",), "ganada": ("가.", "가. 제목"),
             "square": ("□", "□ 내용"), "circle": ("❍ 내용1", "◦ 내용", "○"), "dash": ("- 내용2", "- 내용"),
             "dot": ("․ 내용3", "․ 내용"), "note": ("※ 내용4", "* 내용"), "table_pos": ("표위치", "표 위치"),
             "table_cell": ("표내용", "표 내용"), "table_cell_left": ("표내용(양쪽정렬)", "표내용", "표 내용"),
             "table_title": ("표 제목",), "unit": ("표,그림의 단위", "표 제목"), "source": ("표.그림의 자료및주", "출처", "* 내용"),
             "fig_pos": ("그림위치",), "fig_title": ("그림 제목",), "body": ("바탕글",)}
    for role, cands in guess.items():
        profile[role] = next((c for c in cands if c in names), None)
    prof_path = os.path.splitext(a.output)[0] + ".profile.json"
    pathlib.Path(prof_path).write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {a.output} ({os.path.getsize(a.output)} bytes, 구역 {sec_name})")
    print("스타일:", names)
    print("글머리:", bullets)
    print(f"프로파일 초안: {prof_path}: None 항목은 스타일명을 직접 지정한 뒤 build --profile 로 전달")


# ═══════════════════════════════════════════════════════════════════════
# 5. export / fill / render / check
# ═══════════════════════════════════════════════════════════════════════
ROLE_MD = {"chapter": "# ", "section": "## ", "subsection": "### ", "ganada": "#### ", "square": "□ ",
           "circle": "- ", "dash": "    + ", "dot": "        + ", "note": "※ ", "source": "> ",
           "table_title": "<표> ", "fig_title": "[그림] "}  # source 역할은 "> " 접두
LEADING_MARK_RE = re.compile(r"^(제\s*\d+\s*장|\d+(?:\.\d+)*\.?|[가-힣]\.|[□■○❍◦ㅇ\-ㆍ·※*]|<표[^>]*>|\[그림[^\]]*\])\s*")


def guess_role(text: str) -> str | None:
    """스타일명이 없는 문서(수동 기호 타이핑)용 역할 추정."""
    for pat, role in ((r"^제\s*\d+\s*장\b", "chapter"), (r"^\d+\.\d+\.\d+\s", "subsection"), (r"^\d+\.\d+\s", "section"),
                      (r"^[가-힣]\.\s", "ganada"), (r"^[□■]", "square"), (r"^[○❍◦ㅇ]", "circle"),
                      (r"^-\s", "dash"), (r"^[ㆍ·•]", "dot"), (r"^[※*]", "note"), (r"^(자료|출처)\s*[:：]", "source"),
                      (r"^<표", "table_title"), (r"^\[그림", "fig_title")):
        if re.match(pat, text):
            return role
    return None


SYMBOL_ROLE = {"□": "square", "■": "square", "○": "circle", "❍": "circle", "◦": "circle", "ㅇ": "circle",
               "-": "dash", "\u00ad": "dash", "ㆍ": "dot", "·": "dot", "․": "dot", "※": "note", "*": "note"}
TEXT_ROLE_RE = [(re.compile(r"^제\s*\d+\s*장\s"), "chapter"), (re.compile(r"^\d+\.\d+\.\d+\s"), "subsection"),
                (re.compile(r"^\d+\.\d+\s"), "section"), (re.compile(r"^[가-힣]\.\s"), "ganada"),
                (re.compile(r"^[<＜]\s*표"), "table_title"), (re.compile(r"^\[\s*그림"), "fig_title"),
                (re.compile(r"^(자료|출처)\s*[:：]"), "source")]


def _guess_role(text: str, bullet_char: str | None) -> str | None:
    """스타일명이 규범과 다른 문서(참조 보고서류)용: 글머리 문자 → 선행 기호 → 번호 패턴 순으로 계위 추정."""
    if bullet_char and bullet_char in SYMBOL_ROLE:
        return SYMBOL_ROLE[bullet_char]
    if text and text[0] in SYMBOL_ROLE and (len(text) == 1 or text[1] == " "):
        return SYMBOL_ROLE[text[0]]
    for rx, role in TEXT_ROLE_RE:
        if rx.match(text):
            return role
    return None


def export_hierarchy(doc, profile: dict, image_dir: str | None) -> str:
    """스타일명 역대응 후 실패분은 기호·번호 패턴으로 추정하여 계위 규범 Markdown으로 복원 (재편집 후 build 왕복용)."""
    rev = {v: k for k, v in profile.items() if isinstance(v, str) and k in ROLE_MD}
    names = {sid: st.name for sid, st in doc.styles.items()}
    HH = "{http://www.hancom.co.kr/hwpml/2011/head}"
    hx = doc.parts.headers[0].element
    bullet_char = {b.get("id"): b.get("char") for b in hx.iter(f"{HH}bullet")}
    pp_bullet = {}
    for pp in hx.iter(f"{HH}paraPr"):
        hd = pp.find(f"{HH}heading")
        if hd is not None and hd.get("type") == "BULLET":
            pp_bullet[pp.get("id")] = bullet_char.get(hd.get("idRef"))
    images = {it.item_id: it for it in doc.media.images}
    out, img_n = [], 0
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
                    pathlib.Path(os.path.join(image_dir, fn)).write_bytes(doc.package.read(item.href))
                    out.append(f"![]({os.path.basename(image_dir)}/{fn})")
            if p.tables:
                for t in p.tables:
                    grid, seen = [], set()
                    for row in t.cell_map:  # 병합 셀은 첫 위치에만 내용, 나머지는 빈 칸
                        line = []
                        for pos in row:
                            key = id(pos.cell.element)
                            line.append("" if key in seen else pos.cell.text.replace("\n", "<br>"))
                            seen.add(key)
                        grid.append(line)
                    cap = t.caption.text.strip() if getattr(t, "caption", None) else ""
                    if cap:
                        out.append("<표> " + LEADING_MARK_RE.sub("", cap))
                    out.append("| " + " | ".join(grid[0]) + " |")
                    out.append("|" + "---|" * len(grid[0]))
                    out.extend("| " + " | ".join(r) + " |" for r in grid[1:])
                    out.append("")
                continue
            text = p.text.strip()
            if not text:
                continue
            role = rev.get(names.get(str(p.style_id_ref), ""), None) or guess_role(text)
            if role:
                out.append(ROLE_MD[role] + LEADING_MARK_RE.sub("", text))
            else:
                out.append(text)
    return "\n".join(out) + "\n"


def cmd_export(a):
    doc = hwpx_document_class().open(os.path.abspath(a.input))
    if a.profile:
        profile = PROFILES.get(a.profile) if a.profile in PROFILES else json.loads(pathlib.Path(a.profile).read_text(encoding="utf-8"))
        md = export_hierarchy(doc, profile, a.image_dir)
        out = a.output or os.path.splitext(a.input)[0] + ".md"
        pathlib.Path(out).write_text(md, encoding="utf-8")
        print(f"OK: {out} ({len(md)}자, 계위 복원)")
        return
    kw = {"image_dir": a.image_dir, "image_ref_prefix": os.path.basename(a.image_dir) + "/"} if a.image_dir else {}
    md = hwpx_automation("markdown").to_markdown(doc, rich=True, detect_headings=True, **kw)
    out = a.output or os.path.splitext(a.input)[0] + ".md"
    pathlib.Path(out).write_text(md, encoding="utf-8")
    print(f"OK: {out} ({len(md)}자)")


def cmd_fill(a):
    spec = json.loads(pathlib.Path(a.mapping).read_text(encoding="utf-8"))
    doc = hwpx_document_class().open(os.path.abspath(a.input))
    total = 0
    for old, new in spec.get("replace", {}).items():
        total += doc.text.replace(old, new) or 0
    if spec.get("cells"):  # "라벨 > right" 경로로 표 셀 채우기
        res = hwpx_automation("forms").fill_by_path(doc, spec["cells"])
        print(f"표 셀: 적용 {res['applied_count']} 실패 {res['failed_count']}")
    doc.save(os.path.abspath(a.output or a.input))
    print(f"OK: 텍스트 치환 {total}건 → {a.output or a.input}")


def find_rhwp() -> str | None:
    # cargo install이 실행 파일을 두는 폴더. PATH에 이 폴더가 없는 실행 환경에서도 cargo로 설치한 rhwp를 찾기 위함
    cargo_bins = [os.path.join(root, "bin") for root in (os.environ.get("CARGO_INSTALL_ROOT"), os.environ.get("CARGO_HOME"),
                                                          os.path.expanduser("~/.cargo")) if root]
    for cand in (os.path.join(SCRIPT_DIR, "rhwp", "rhwp"), os.path.join(SCRIPT_DIR, "rhwp", "rhwp.exe"),
                 shutil.which("rhwp"), os.path.expanduser("~/.local/bin/rhwp"),
                 *(os.path.join(folder, name) for folder in cargo_bins for name in ("rhwp", "rhwp.exe"))):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def rhwp_supports(rhwp: str, command: str, flag: str | None = None) -> bool:
    """명령·플래그 존재를 help 출력으로 확인. 스크립트의 명령 이름은 작성 시점의 이름이므로 설치된 버전과 대조한다."""
    res = subprocess.run([rhwp, command, "--help"], capture_output=True, text=True)
    text = res.stdout + res.stderr
    if res.returncode != 0 and "Usage" not in text and "사용법" not in text:
        return False
    return flag is None or flag in text


def writable_dir(path: str) -> str:
    """산출물을 둘 디렉터리. 원본 옆이 읽기 전용(/mnt/skills, uploads)이면 현재 작업 디렉터리를 쓴다."""
    d = os.path.dirname(os.path.abspath(path))
    return d if os.access(d, os.W_OK) else os.getcwd()


def render_copy(src: str, strip_newnum: bool = False) -> str:
    """검수 전용 사본. 근사 렌더러 한계 회피용 치환만 넣고 납품물은 무변경.
    - 소프트 하이픈 글머리 → 하이픈 (근사 렌더러가 그리지 않음)
    - strip_newnum: 본문 중간 newNum 컨트롤 제거 (H2Orestart 전용. 첫 문단 밖의 newNum에서 변환 실패)"""
    work = os.path.join(writable_dir(src), "_render_copy.hwpx")  # ASCII 파일명 (H2Orestart 로케일 문제 회피)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(work, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            d = zin.read(it.filename)
            if it.filename.startswith("Contents/section") and it.filename.endswith(".xml"):
                t = d.decode("utf-8").replace("\u00ad", "-")
                if strip_newnum:
                    t = re.sub(r'<hp:run charPrIDRef="\d+"><hp:ctrl><hp:newNum[^>]*/></hp:ctrl></hp:run>', "", t)
                d = t.encode("utf-8")
            if it.filename == "mimetype":
                zout.writestr(zipfile.ZipInfo("mimetype"), d, compress_type=zipfile.ZIP_STORED)
            else:
                zout.writestr(it.filename, d)
    return work


def find_soffice() -> str | None:
    return shutil.which("soffice") or shutil.which("libreoffice")


def resolve_engine(engine: str, rhwp_opt: str | None) -> str:
    rhwp = rhwp_opt or find_rhwp()
    if engine == "auto":
        return "rhwp" if rhwp else ("soffice" if find_soffice() else "")
    return engine


def to_pdf(src: str, pdf: str, engine: str, rhwp_opt: str | None, png_mode: bool = False,
           soffice_export: str = SOFFICE_PDF_EXPORT) -> str:
    """hwpx → PDF. engine: rhwp | soffice (auto는 resolve_engine으로 사전 확정). 사용한 엔진명을 반환.
    png_mode: rhwp 경로에서 쪽 PNG 출력을 쪽 순서대로 담은 PDF를 산출. soffice_export: LibreOffice의 내보내기 필터와 옵션."""
    rhwp = rhwp_opt or find_rhwp()
    soffice = find_soffice()
    engine = resolve_engine(engine, rhwp_opt)
    if engine == "rhwp":
        if not rhwp:
            sys.exit("ERROR: rhwp 미확보: SKILL.md 준비 절의 절차로 확보 후 --rhwp 경로 지정 또는 scripts/rhwp/ 에 배치")
        if png_mode:
            png_dir = tempfile.mkdtemp(prefix="rhwp-png-")
            try:
                png_pages_to_pdf(rhwp_png_pages(rhwp, src, png_dir), pdf)
            finally:
                shutil.rmtree(png_dir, ignore_errors=True)
            return ENGINE_RHWP_PNG
        if not rhwp_supports(rhwp, "export-pdf"):
            sys.exit("ERROR: 이 rhwp 버전에 export-pdf 명령이 없음: `rhwp --help`로 PDF 출력 명령을 확인하여 수동 실행")
        cmd = [rhwp, "export-pdf", src, "-o", pdf]
        if rhwp_supports(rhwp, "export-pdf", "--text-as-paths"):
            cmd.append("--text-as-paths")
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(pdf):
            sys.exit(f"ERROR: rhwp 변환 실패 (문서 결함 신호일 수 있음): {(res.stderr or res.stdout)[-400:]}")
        return ENGINE_RHWP
    if engine == "soffice":
        if not soffice:
            sys.exit("ERROR: LibreOffice 미확보: SKILL.md 준비 절의 폴백 설치 절차 참조")
        outdir = os.path.join(writable_dir(src), "_lo_out")
        shutil.rmtree(outdir, ignore_errors=True)
        env = {**os.environ, "LANG": os.environ.get("LANG") or "C.UTF-8"}
        # 호출마다 별도 프로필 사용: 고정 프로필은 동시 실행되는 다른 조판 세션과 잠금이 충돌
        profile = tempfile.mkdtemp(prefix="lo-profile-")
        if src.lower().endswith(".docx") and toc_refs.docx_has_odd_sections(src):
            # 홀수 쪽에서 시작하는 구역 앞의 빈 쪽을 PDF에 포함. Why: LibreOffice의 기본 내보내기는 자동으로 삽입한 빈 쪽을 생략
            soffice_export = (f"{soffice_export[:-1]},{SOFFICE_PDF_KEEP_BLANK}}}" if soffice_export.endswith("}")
                              else f"{soffice_export}:{{{SOFFICE_PDF_KEEP_BLANK}}}")
        cmd = [soffice, f"-env:UserInstallation={pathlib.Path(profile).as_uri()}", "--headless",
               "--convert-to", soffice_export, "--outdir", outdir, src]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=600)
        finally:
            shutil.rmtree(profile, ignore_errors=True)
        made = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + ".pdf")
        is_hwpx = src.lower().endswith(".hwpx")
        if not os.path.exists(made):
            sys.exit(("ERROR: LibreOffice(H2Orestart) 변환 실패: H2Orestart 확장 미설치이거나 문서 결함(요소 순서, 참조 ID) 신호: "
                      if is_hwpx else "ERROR: LibreOffice 변환 실패 (문서 결함 신호일 수 있음): ") + (res.stdout + res.stderr)[-300:])
        shutil.move(made, pdf)
        shutil.rmtree(outdir, ignore_errors=True)
        return "soffice(H2Orestart)" if is_hwpx else "soffice"
    sys.exit("ERROR: 렌더러 없음: rhwp 또는 LibreOffice+H2Orestart 확보 후 재실행 (SKILL.md 준비 절)")


PAGE_PNG_RE = re.compile(r"p-\d+\.png")   # pdftoppm 쪽 PNG 이름(접두 p). render가 지우고 세는 대상

# ── PNG 모드 (rhwp의 쪽 PNG 출력으로 PDF 구성) ───────────────────────────────
# 아래 명령과 옵션은 스크립트 작성 시점의 이름. 설치된 버전의 `rhwp --help`와 다르면 값만 교체
RHWP_PNG_COMMAND = "export-png"     # 쪽마다 PNG 1장 출력
RHWP_PNG_DPI_FLAG = "--dpi"
RHWP_PNG_JSON_FLAG = "--json"       # 쪽 PNG 경로 목록을 stdout에 JSON으로 출력
PNG_MODE_DPI = 200                  # PDF에 담는 쪽 이미지의 해상도. 인쇄한 글자의 판독에 필요한 수준
PNG_MODE_JPEG_QUALITY = 95          # Pillow는 RGB 쪽 이미지를 PDF에 JPEG로 저장. 글자 가장자리의 압축 흔적을 줄이는 값
ENGINE_RHWP = "rhwp"
ENGINE_RHWP_PNG = "rhwp-png"        # PNG 모드로 렌더한 결과의 엔진 표기


def _natural_key(name: str) -> list:
    """파일 이름의 숫자를 수로 비교하는 정렬 키. 쪽 번호의 자릿수가 달라도 쪽 순서를 유지"""
    return [int(token) if token.isdigit() else token for token in re.split(r"(\d+)", name)]


def rhwp_png_pages(rhwp: str, src: str, outdir: str) -> list[str]:
    """rhwp의 쪽 PNG 출력 명령을 실행하고 쪽 순서의 PNG 경로 목록을 반환."""
    cmd = [rhwp, RHWP_PNG_COMMAND, src, "-o", outdir]
    if rhwp_supports(rhwp, RHWP_PNG_COMMAND, RHWP_PNG_DPI_FLAG):
        cmd += [RHWP_PNG_DPI_FLAG, str(PNG_MODE_DPI)]
    if rhwp_supports(rhwp, RHWP_PNG_COMMAND, RHWP_PNG_JSON_FLAG):
        cmd.append(RHWP_PNG_JSON_FLAG)
    res = subprocess.run(cmd, capture_output=True, text=True)
    pages = sorted((os.path.join(outdir, f) for f in os.listdir(outdir) if f.lower().endswith(".png")),
                   key=lambda path: _natural_key(os.path.basename(path)))
    if res.returncode != 0 or not pages:
        sys.exit("ERROR: rhwp 쪽 PNG 출력 실패: 쪽 PNG 출력 기능 없이 빌드된 실행 파일일 수 있음. "
                 f"SKILL.md 준비 절의 PNG 모드 항목에 따라 해당 기능을 갖춘 실행 파일을 확보: {(res.stderr or res.stdout)[-400:]}")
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
        sys.exit("ERROR: pillow 미설치: PNG 모드의 PDF 구성에 필요. SKILL.md 준비 절의 의존성 설치 후 재실행")
    dpi = float(PNG_MODE_DPI)
    for index, path in enumerate(pages):
        with Image.open(path) as im:
            dpi = float(im.info.get("dpi", (dpi,))[0] or dpi)
            rgba = im.convert("RGBA")
        sheet = Image.new("RGB", rgba.size, "white")   # 투명한 바탕을 흰 종이로 채움. PDF의 JPEG 저장은 투명도를 담지 못함
        sheet.paste(rgba, mask=rgba.getchannel("A"))
        # Why: 쪽마다 파일에 이어 붙여 긴 문서의 메모리 사용을 한 쪽 분량으로 유지
        sheet.save(pdf, "PDF", append=index > 0, resolution=dpi, quality=PNG_MODE_JPEG_QUALITY)


# ── 나뉜 표의 행 배치 점검 ──────────────────────────────────────────────────
RHWP_PAGES_COMMAND = "dump-pages"   # 쪽마다 놓인 문단과 표 행의 목록 출력
RHWP_PAGES_JSON_FLAG = "--json"
BORDER_TAGS = tuple(f"{HH}{side}Border" for side in ("left", "right", "top", "bottom"))
TABLE_BREAK_SKIPPED = (f"INFO: rhwp {RHWP_PAGES_COMMAND} 명령의 쪽 배치 출력을 읽지 못해 나뉜 표의 행 배치 점검 생략. "
                       "쪽 PNG에서 머리글 행만 놓인 쪽과 출처 행만 놓인 쪽을 확인")


def table_row_groups(path: str) -> dict[tuple[int, int], tuple[int, int, int, str]]:
    """문서의 표마다 (구역 순번, 문단 순번) → row_groups의 값"""
    import lxml.etree as ET
    groups = {}
    with zipfile.ZipFile(path) as z:
        fills = ET.fromstring(z.read("Contents/header.xml")).iter(f"{HH}borderFill")
        borderless = {bf.get("id") for bf in fills
                      if [b.get("type") for b in bf if b.tag in BORDER_TAGS] == ["NONE"] * len(BORDER_TAGS)}
        sections = sorted((n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
                          key=lambda n: int(re.search(r"\d+", n).group()))
        for si, name in enumerate(sections):
            for pi, para in enumerate(ET.fromstring(z.read(name)).findall(f"{HP}p")):
                tbl = para.find(f"{HP}run/{HP}tbl")
                if tbl is not None:
                    groups[(si, pi)] = row_groups(tbl, borderless)
    return groups


def row_groups(tbl, borderless: set[str]) -> tuple[int, int, int, str]:
    """표의 (행 수, 첫 본문 행 순번, 첫 출처 행 순번, 캡션 문구).
    단위 행과 출처 행은 테두리 없는 병합 셀 하나로 된 행, 머리글 행은 제목 셀로만 된 행"""
    rows = [row.findall(f"{HP}tc") for row in tbl.findall(f"{HP}tr")]
    spans = [cells[0].find(f"{HP}cellSpan") if len(cells) == 1 else None for cells in rows]
    clear = [span is not None and span.get("colSpan") == tbl.get("colCnt") and cells[0].get("borderFillIDRef") in borderless
             for cells, span in zip(rows, spans)]
    head = [all(tc.get("header") == "1" for tc in cells) for cells in rows]
    first_body = next((i for i in range(len(rows)) if not (clear[i] or head[i])), len(rows))
    first_source = len(rows)
    while first_source > first_body and clear[first_source - 1]:
        first_source -= 1
    caption = tbl.find(f"{HP}caption")
    title = "".join(t.text or "" for t in caption.iter(f"{HP}t")) if caption is not None else ""
    return len(rows), first_body, first_source, title


# ── 쪽 중복 각주 정리의 쪽 판별 ────────────────────────────────────────────────
PAGE_DEDUPE_NO_RHWP_PAGES = f"rhwp {RHWP_PAGES_COMMAND} 명령의 쪽 배치 출력 없음"
PAGE_DEDUPE_NO_DOCX_PAGES = "LibreOffice와 poppler의 책갈피 쪽 조회 불가"


def hwpx_paragraph_pages(path: str, rhwp: str) -> dict[tuple[int, int], list[int]] | None:
    """(구역 순번, 문단 순번) → 문단이 놓인 쪽 순번(오름차순). rhwp의 쪽 배치 기준. 쪽 배치 출력을 읽지 못하면 None"""
    if not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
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
    Why XML과 쪽 배치 출력의 대조: 쪽 경계는 조판 엔진의 계산 결과이며 작성기가 만든 XML에는 없음"""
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


def hwpx_binding_pages(path: str, positions: dict[str, tuple[int, int]]) -> dict[str, int] | None:
    """제본용 쪽 맞춤의 쪽 조회: 단위 이름 → 단위의 첫 문단이 놓인 첫 쪽의 순번(문서 전체에서 0부터). rhwp의 쪽 배치 기준.
    쪽 배치 출력을 쓸 수 없거나 쪽을 찾지 못한 문단이 있으면 None"""
    rhwp = find_rhwp()
    placed = hwpx_paragraph_pages(path, rhwp) if rhwp else None
    if placed is None or any(position not in placed for position in positions.values()):
        return None
    return {key: placed[position][0] for key, position in positions.items()}


def docx_note_pages(path: str, count: int) -> list[int | None] | None:
    """판별용 책갈피를 둔 docx에서 인용 순번(0부터 count 미만)마다 책갈피가 놓인 쪽. 책갈피를 찾지 못한 인용은 None.
    LibreOffice가 책갈피를 PDF 목적지로 내보내고 poppler가 목적지의 쪽을 조회. 변환이나 조회를 할 수 없으면 목록 대신 None"""
    lister = shutil.which(PDF_DESTS_COMMAND[0])
    if not find_soffice() or not lister:
        return None
    work = tempfile.mkdtemp(prefix="note_pages_")
    try:
        probe = shutil.copy(path, os.path.join(work, "probe.docx"))   # 변환 중간 폴더를 납품 폴더 밖에 둠
        pdf = os.path.join(work, "probe.pdf")
        try:
            to_pdf(probe, pdf, "soffice", None, soffice_export=SOFFICE_PDF_EXPORT_DESTS)
        except SystemExit:   # 변환 실패는 판별 불가로 돌려주어 조판이 정리 없이 계속되게 함
            return None
        listing = subprocess.run([lister, *PDF_DESTS_COMMAND[1:], pdf], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    name = re.escape(NOTE_PROBE_BOOKMARK.format(n="0")).replace("0", r"(\d+)")
    found = {int(m.group(2)): int(m.group(1)) for m in re.finditer(rf'^\s*(\d+)\s.*"{name}"\s*$', listing, re.M)}
    if count and not found:   # 목적지 내보내기나 목적지 조회를 지원하지 않는 버전
        return None
    return [found.get(index) for index in range(count)]


# ── 목차 쪽번호 방식의 쪽 조회 (build --toc-pages rhwp|soffice) ─────────────────
FRONT_SECTION = 0   # 표지와 목차를 담은 앞 구역의 순번. 목차를 삽입한 문서는 본문이 다음 구역에서 시작
TOC_PAGES_NO_HWPX_MARKS = "LibreOffice(H2Orestart)와 poppler의 표식 쪽 조회 불가"


def toc_pages(path: str, engine: str) -> tuple[dict[str, int] | None, str]:
    """책갈피 방식으로 조판한 문서에서 목차 책갈피 이름 → 본문 구역의 첫 쪽을 1로 센 쪽번호. 조회 수단이 없으면 None
    둘째 값은 조회하지 못한 경우의 사유. engine은 rhwp 또는 soffice이며 docx는 soffice만 지원"""
    if path.lower().endswith(".docx"):
        return docx_toc_pages(path), PAGE_DEDUPE_NO_DOCX_PAGES
    if engine == "rhwp":
        return hwpx_toc_pages_rhwp(path), PAGE_DEDUPE_NO_RHWP_PAGES
    return hwpx_toc_pages_soffice(path), TOC_PAGES_NO_HWPX_MARKS


def hwpx_toc_pages_rhwp(path: str) -> dict[str, int] | None:
    """rhwp의 쪽 배치 출력에서 책갈피가 놓인 쪽을 읽음. 문단 글자의 책갈피는 줄 항목, 표와 밴드 안의 책갈피는 개체 항목이 놓인 첫 쪽
    Why 항목 종류 구분: 개체만 담은 문단은 개체가 다음 쪽으로 넘어가도 앞 쪽에 줄 항목을 남길 수 있음
    본문 앞의 쪽 수는 첫 구역(표지와 목차)에 속한 쪽의 수. 간지 쪽은 쪽번호를 감추지만 쪽수에 포함"""
    rhwp = find_rhwp()
    if not rhwp or not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return None
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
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
    """표식 글자를 넣은 조회용 사본을 LibreOffice(H2Orestart)로 PDF로 바꾸고 PDF 글자에서 표식이 놓인 쪽을 읽음
    Why 표식 글자: H2Orestart는 hwpx의 책갈피를 PDF로 옮기지 않음"""
    reader = shutil.which(PDF_TEXT_COMMAND[0])
    if not find_soffice() or not reader:
        return None
    work = tempfile.mkdtemp(prefix="toc_pages_")
    try:
        probe, pdf = os.path.join(work, "probe.hwpx"), os.path.join(work, "probe.pdf")
        names = toc_refs.hwpx_probe_copy(path, probe)
        try:
            to_pdf(render_copy(probe, strip_newnum=True), pdf, "soffice", None)
        except SystemExit:   # 변환 실패는 조회 불가로 돌려주어 조판이 책갈피 방식으로 계속되게 함
            return None
        text = subprocess.run([reader, *PDF_TEXT_COMMAND[1:], pdf, "-"], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return toc_refs.body_page_numbers(names, toc_refs.mark_pages(text.split(PDF_PAGE_SEPARATOR)))


def docx_toc_pages(path: str) -> dict[str, int] | None:
    """책갈피 이름을 바꾼 조회용 사본을 LibreOffice로 PDF로 바꾸고 PDF 목적지에서 책갈피가 놓인 쪽을 읽음
    본문 앞의 쪽 수는 문서의 첫 구역 나눔 문단이 놓인 쪽 (간지를 쓰면 본문이 여러 구역). 목적지 내보내기나 목적지 조회를 지원하지 않는 버전은 None"""
    lister = shutil.which(PDF_DESTS_COMMAND[0])
    if not find_soffice() or not lister:
        return None
    work = tempfile.mkdtemp(prefix="toc_pages_")
    try:
        probe, pdf = os.path.join(work, "probe.docx"), os.path.join(work, "probe.pdf")
        names = toc_refs.docx_probe_copy(path, probe)
        try:
            to_pdf(probe, pdf, "soffice", None, soffice_export=SOFFICE_PDF_EXPORT_DESTS)
        except SystemExit:   # 변환 실패는 조회 불가로 돌려주어 조판이 책갈피 방식으로 계속되게 함
            return None
        listing = subprocess.run([lister, *PDF_DESTS_COMMAND[1:], pdf], capture_output=True, text=True).stdout
    finally:
        shutil.rmtree(work, ignore_errors=True)
    pages = toc_refs.dest_pages(listing)
    return toc_refs.body_page_numbers(names, pages, odd_start=toc_refs.docx_has_odd_sections(path)) if pages else None


def table_break_warnings(path: str, rhwp: str) -> list[str]:
    """쪽 경계에서 나뉜 표 중 본문 행 없이 단위 행과 머리글 행만 놓인 쪽, 출처 행만 놓인 쪽을 알리는 줄. rhwp의 쪽 배치 기준.
    Why: hwpx는 행을 다음 행과 같은 쪽에 두는 속성이 없어 조판 단계에서 막을 수 없고 렌더 결과에서만 확인 가능"""
    if not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return [TABLE_BREAK_SKIPPED]
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    groups = table_row_groups(path)
    lines = []
    try:
        for page in json.loads(res.stdout)["pages"]:
            for column in page["columns"]:
                for item in column["items"]:
                    n_rows, first_body, first_source, title = groups.get((page["section"], item["paraIndex"]), (0, 0, 0, ""))
                    if item["kind"] != "partialTable" or n_rows != item["table"]["rowCount"]:
                        continue   # 나뉘지 않은 표와 문서 구조에서 찾지 못한 표는 점검 대상에서 제외
                    where = f"WARN: 표 '{title}' {page['pageIndex'] + 1}쪽에 본문 행 없이"
                    if item["endRow"] <= first_body:
                        lines.append(f"{where} 머리글 행만 놓임(단위 행 포함). 머리글 행이 첫 본문 행과 같은 쪽에 놓이도록 조정 (SKILL.md 조판 절의 셀 맞춤)")
                    elif item["startRow"] >= first_source:
                        lines.append(f"{where} 출처 행만 놓임(※ 주석 행 포함). 출처 행이 마지막 본문 행과 같은 쪽에 놓이도록 조정 (SKILL.md 조판 절의 셀 맞춤)")
    except (json.JSONDecodeError, KeyError, TypeError):
        return [TABLE_BREAK_SKIPPED]
    return lines


# ── 쪽 끝 제목 점검 ────────────────────────────────────────────────────────
PAGE_END_TITLE_CHARS = 30   # 알림 줄에 표시하는 제목 문구의 글자 수 상한
# 문단의 run에 놓이는 요소 중 개체가 아닌 요소 (글자, 구역 설정, 조판부호). 그 밖의 요소는 표, 그림 등 개체
NON_OBJECT_RUN_TAGS = tuple(f"{HP}{name}" for name in ("t", "secPr", "ctrl"))
# rhwp 쪽 배치 출력에서 문단의 줄을 가리키는 항목 종류. 그 밖의 종류(table, partialTable 등)는 개체가 놓인 자리
PAGE_ITEM_FULL_PARAGRAPH = "fullParagraph"
PAGE_ITEM_PARTIAL_PARAGRAPH = "partialParagraph"
PAGE_ITEM_PARAGRAPH_KINDS = (PAGE_ITEM_FULL_PARAGRAPH, PAGE_ITEM_PARTIAL_PARAGRAPH)
PAGE_END_TITLE_SKIPPED = (f"INFO: rhwp {RHWP_PAGES_COMMAND} 명령의 쪽 배치 출력을 읽지 못해 쪽 끝 제목 점검 생략. "
                          "쪽 PNG에서 쪽 끝에 놓인 밴드와 제목과 □를 확인")


class BodyParagraph(NamedTuple):
    """쪽 끝 제목 점검이 본문 문단에서 읽는 값"""
    keep_next: bool    # 다음 문단과 함께 설정
    forced_break: bool   # 원고가 정한 쪽 나눔이나 단 나눔
    own_text: str      # 문단 자신의 글자 (문단에 담긴 개체 안의 글자 제외)
    has_object: bool   # 표, 그림 등 개체를 담은 문단
    text_box: bool     # 글자만 담은 1칸 표를 담은 문단 (요약 상자). 내용을 담은 상자이므로 제목에서 제외
    text: str          # 개체 안의 글자를 포함한 문구
    unset_title: bool = False   # 다음 문단과 함께 설정이 꺼진 제목 스타일 문단 (build --keep-next off)
    widow: bool = False         # 외톨이줄 보호 설정 (build --widow-orphan)


UNKNOWN_PARAGRAPH = BodyParagraph(False, False, "?", False, False, "")   # 문서 구조에서 찾지 못한 항목은 본문 서술로 취급


def run_text(para) -> str:
    """문단 자신의 run에 든 글자"""
    return "".join("".join(t.itertext()) for t in para.findall(f"{HP}run/{HP}t")).strip()


def is_text_box(para) -> bool:
    """글자만 담은 1칸 표 하나가 문단의 개체 전부인지 (요약 상자). 밴드는 여러 칸으로 된 표이고 그림 표는 칸에 그림 개체를 담음"""
    objects = [child for run in para.findall(f"{HP}run") for child in run if child.tag not in NON_OBJECT_RUN_TAGS]
    if len(objects) != 1 or objects[0].tag != f"{HP}tbl" or len(objects[0].findall(f".//{HP}tc")) != 1:
        return False
    return all(child.tag in NON_OBJECT_RUN_TAGS for run in objects[0].iter(f"{HP}run") for child in run)


def body_paragraphs(path: str) -> dict[tuple[int, int], BodyParagraph]:
    """문서의 본문 문단마다 (구역 순번, 문단 순번) → BodyParagraph"""
    import lxml.etree as ET
    paras = {}
    with zipfile.ZipFile(path) as z:
        keep, widow = set(), set()
        header = ET.fromstring(z.read("Contents/header.xml"))
        for para_pr in header.iter(f"{HH}paraPr"):
            setting = para_pr.find(f".//{HH}breakSetting")
            if setting is not None and setting.get("keepWithNext") == "1":
                keep.add(para_pr.get("id"))
            if setting is not None and setting.get("widowOrphan") == "1":
                widow.add(para_pr.get("id"))
        # 기본 양식에서 다음 문단과 함께 설정을 가지는 제목 스타일의 번호. 설정이 꺼진 문서에서 제목 문단을 찾는 기준
        title_styles = {st.get("id") for st in header.iter(f"{HH}style") if st.get("name") in KEEP_NEXT_STYLE_NAMES}
        sections = sorted((n for n in z.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n)),
                          key=lambda n: int(re.search(r"\d+", n).group()))
        for si, name in enumerate(sections):
            for pi, para in enumerate(ET.fromstring(z.read(name)).findall(f"{HP}p")):
                has_object = any(child.tag not in NON_OBJECT_RUN_TAGS for run in para.findall(f"{HP}run") for child in run)
                # 밴드는 표에 담긴 제목이므로 셀 문단의 글자를 빈칸으로 이어 붙여 알림 줄의 문구로 사용
                text = " ".join(part for part in (run_text(inner) for inner in para.iter(f"{HP}p")) if part)
                kept = para.get("paraPrIDRef") in keep
                paras[(si, pi)] = BodyParagraph(kept, "1" in (para.get("pageBreak"), para.get("columnBreak")),
                                                run_text(para), has_object, is_text_box(para), text,
                                                unset_title=not kept and para.get("styleIDRef") in title_styles,
                                                widow=para.get("paraPrIDRef") in widow)
    return paras


def drawn_here(item: dict, para: BodyParagraph) -> bool:
    """쪽 배치 항목이 그 쪽에 글자나 개체를 그리는지.
    빈 문단은 그리는 내용이 없음. 개체만 담은 문단의 나뉜 줄 항목은 개체가 다른 쪽에 놓인 문단의 자리 표시"""
    if item["kind"] not in PAGE_ITEM_PARAGRAPH_KINDS or para.own_text:
        return True
    return para.has_object and item["kind"] == PAGE_ITEM_FULL_PARAGRAPH


def page_end_title_warnings(path: str, rhwp: str) -> list[str]:
    """다음 문단과 함께 설정을 가진 문단(밴드, 제목, □)이 쪽 끝에 놓이고 아래 내용이 다음 쪽에서 시작하는 쪽을 알리는 줄. rhwp의 쪽 배치 기준.
    Why: 근사 렌더러가 이 설정을 쪽 배치에 반영하지 않을 수 있고, 설정이 없는 빈 문단이 제목과 개체 사이에 놓인 배치는 설정만으로 막을 수 없음.
    설정이 꺼진 제목 스타일 문단(build --keep-next off)은 한/글과 Word도 쪽 끝에 그대로 두므로 조정 대상(WARN)으로 알림"""
    if not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return [PAGE_END_TITLE_SKIPPED]
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    paras = body_paragraphs(path)
    lines = []
    try:
        # 쪽의 단마다 놓인 항목 목록. 각주와 미주 항목은 본문 배치가 아니므로 제외
        frames = [(page, [item for item in column["items"] if not item.get("isEndnote")])
                  for page in json.loads(res.stdout)["pages"] for column in page["columns"]]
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
                if not (para.keep_next or para.unset_title) or para.text_box or last_frame[(section, item["paraIndex"])] != fi:
                    break   # 본문 서술, 요약 상자, 다음 쪽으로 이어지는 문단에서 멈춤
                titles.append(item)
            if not titles:
                continue
            after_titles = range(titles[0]["paraIndex"] + 1, next_items[0]["paraIndex"] + 1)
            if any(paras.get((section, pi), UNKNOWN_PARAGRAPH).forced_break for pi in after_titles):
                continue   # 원고가 정한 쪽 나눔에서 끝난 쪽은 제외
            shown = ", ".join("'" + (item.get("textPreview") or paras[(section, item["paraIndex"])].text).strip()[:PAGE_END_TITLE_CHARS] + "'"
                              for item in reversed(titles))
            if paras.get((section, titles[0]["paraIndex"]), UNKNOWN_PARAGRAPH).unset_title:   # 아래 내용과 맞닿은 제목의 설정이 꺼진 배치
                lines.append(f"WARN: {page['pageIndex'] + 1}쪽 끝에 {shown}만 놓이고 아래 내용이 다음 쪽에서 시작. "
                             "이 문단은 다음 문단과 함께 설정이 꺼져 있어 한/글과 Word에서도 쪽 끝에 남음. 밴드와 제목과 □가 아래 내용과 같은 쪽에 놓이도록 조정 "
                             "(SKILL.md 조판 절의 쪽 끝 제목)")
                continue
            lines.append(f"INFO: {page['pageIndex'] + 1}쪽 끝에 {shown}만 놓임(rhwp 근사 표시). "
                         "이 문단은 다음 문단과 함께 설정이 있어 한/글과 Word에서 아래 내용과 같은 쪽에 배치됨. 원고 유지 "
                         "(SKILL.md 조판 절의 쪽 끝 제목의 기준 배치)")
    except (json.JSONDecodeError, KeyError, TypeError):
        return [PAGE_END_TITLE_SKIPPED]
    return lines


def widow_line_notices(path: str, rhwp: str) -> list[str]:
    """외톨이줄 보호 설정을 가진 문단이 두 쪽에 걸치고 첫 줄이나 마지막 줄 하나만 떨어져 놓인 쪽을 알리는 줄. rhwp의 쪽 배치 기준.
    Why: 근사 렌더러가 이 설정을 쪽 배치에 반영하지 않을 수 있음. 한/글과 Word는 이 문단의 줄을 다음 쪽으로 옮기므로 앞 쪽 아래에 빈 줄이 남고 뒤 쪽의 배치가 달라짐.
    설정을 가진 문단이 없는 문서(기본)와 쪽 배치 출력을 읽지 못한 경우는 빈 목록"""
    paras = body_paragraphs(path)
    if not any(para.widow for para in paras.values()) or not rhwp_supports(rhwp, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG):
        return []
    res = subprocess.run([rhwp, RHWP_PAGES_COMMAND, path, RHWP_PAGES_JSON_FLAG], capture_output=True, text=True)
    lines = []
    try:
        frames = [(page, [item for item in column["items"] if not item.get("isEndnote")])
                  for page in json.loads(res.stdout)["pages"] for column in page["columns"]]
        for (page, items), (next_page, next_items) in zip(frames, frames[1:]):
            if not items or not next_items or next_page["section"] != page["section"]:
                continue
            head, tail = items[-1], next_items[0]
            para = paras.get((page["section"], head["paraIndex"]), UNKNOWN_PARAGRAPH)
            if not para.widow or PAGE_ITEM_PARTIAL_PARAGRAPH not in (head["kind"], tail["kind"]) or head["paraIndex"] != tail["paraIndex"]:
                continue
            first_alone = head["startLine"] == 0 and head["endLine"] - head["startLine"] == 1
            last_alone = tail["endLine"] == tail["lineSegs"]["count"] and tail["endLine"] - tail["startLine"] == 1
            if first_alone or last_alone:
                lines.append(f"INFO: {page['pageIndex'] + 1}쪽과 {next_page['pageIndex'] + 1}쪽에 걸친 문단 '{para.text.strip()[:PAGE_END_TITLE_CHARS]}'의 "
                             f"{'첫' if first_alone else '마지막'} 한 줄만 떨어져 놓임(rhwp 근사 표시). 이 문단은 외톨이줄 보호 설정이 있어 한/글과 Word에서 "
                             f"문단의 줄이 다음 쪽으로 옮겨지고 {page['pageIndex'] + 1}쪽 아래에 빈 줄이 남음. 원고 유지 (SKILL.md 조판 절의 외톨이줄 보호)")
    except (json.JSONDecodeError, KeyError, TypeError):
        return []
    return lines


def cmd_render(a):
    src = a.input
    is_docx = src.lower().endswith(".docx")
    engine = "soffice" if is_docx else resolve_engine(a.engine, a.rhwp)  # docx는 LibreOffice만 사용
    work = src if a.keep_soft_hyphen or is_docx else render_copy(src, strip_newnum=(engine == "soffice"))
    stem = os.path.join(writable_dir(src), os.path.splitext(os.path.basename(src))[0])
    outdir = a.outdir or stem + "_pages"
    os.makedirs(outdir, exist_ok=True)
    # Why: 이전 렌더의 쪽 PNG만 지움. 폴더 전체를 비우면 --outdir로 원본이나 다른 파일이 있는 폴더를 줄 때 그 파일까지 삭제됨
    for f in os.listdir(outdir):
        if PAGE_PNG_RE.fullmatch(f):
            os.remove(os.path.join(outdir, f))
    # Why: --outdir 지정 시 PDF도 그 폴더에 둠. 엔진 교차 확인 렌더가 기존 PDF를 덮어쓰지 않게 함
    pdf = os.path.join(outdir, os.path.basename(stem) + ".pdf") if a.outdir else stem + ".pdf"
    if a.png_mode and (is_docx or engine != ENGINE_RHWP):
        print(f"WARN: PNG 모드는 rhwp 경로에만 적용. {engine or '렌더러 없음'} 경로는 PDF 출력 명령으로 렌더")
    used = to_pdf(work, pdf, engine, a.rhwp, png_mode=a.png_mode and not is_docx)
    breaks = []
    if used in (ENGINE_RHWP, ENGINE_RHWP_PNG):
        rhwp = a.rhwp or find_rhwp()
        breaks = table_break_warnings(work, rhwp) + page_end_title_warnings(work, rhwp) + widow_line_notices(work, rhwp)
    if work != src:
        os.remove(work)
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-png", "-r", str(a.dpi), pdf, os.path.join(outdir, "p")], check=True)
        n_png = len([f for f in os.listdir(outdir) if PAGE_PNG_RE.fullmatch(f)])
        print(f"OK[{used}]: {pdf} → {outdir}/ ({n_png}쪽)")
        if n_png > PART_REVIEW_PAGES:
            print(f"INFO: [대형 문서] 렌더 {n_png}쪽이 구간 검수의 기준 {PART_REVIEW_PAGES}쪽을 넘음. 쪽 PNG를 열람하기 전에 references/segment-review.md를 읽고 구간 검수로 진행 "
                  "(구간 검수를 이미 적용 중이면 그 절차의 현재 단계를 계속 수행. 지정 서식의 사본은 절 단위 렌더링 확인으로 수행)")
    else:
        print(f"OK[{used}]: {pdf} (pdftoppm 부재로 PNG 생략)")
    for line in breaks:
        print(line)


def cmd_check(a):
    doc = hwpx_document_class().open(os.path.abspath(a.input))
    report = doc.validate()
    issues = list(getattr(report, "issues", []))
    with zipfile.ZipFile(a.input) as z:
        hpf = z.read("Contents/content.hpf").decode("utf-8")
        have = set(re.findall(r'<opf:item[^>]*href="BinData/([^"]+)"', hpf))
        binitems = set(re.findall(r'<hh:binItem[^>]*BinData="([^"]+)"', z.read("Contents/header.xml").decode("utf-8")))
        files = {n.split("/", 1)[1] for n in z.namelist() if n.startswith("BinData/")}
        sec = "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("Contents/section"))
    refs = set(re.findall(r'binaryItemIDRef="([^"]+)"', sec))
    stems = {os.path.splitext(f)[0] for f in files}
    if files - have:
        issues.append(f"매니페스트 미등록 이미지: {sorted(files - have)}")
    if binitems - files:
        issues.append(f"binItem에 대응하는 BinData 파일 없음: {sorted(binitems - files)}")
    if refs - stems:
        issues.append(f"본문 참조에 대응하는 BinData 없음: {sorted(refs - stems)}")
    print(f"이미지: BinData {len(files)}, binItem {len(binitems)}, 매니페스트 {len(have)}, 본문 참조 {len(refs)}")
    print(f"스키마 검증: 이슈 {len(issues)}건")
    for it in issues[:10]:
        print("   ", it)
    doc.close()
    rhwp = find_rhwp()
    if rhwp and a.expect and not rhwp_supports(rhwp, "verify"):
        print("rhwp verify 명령이 이 버전에 없어 생략")
    elif rhwp and a.expect:
        import shlex
        cmd = [rhwp, "verify", a.input, "--json"] + shlex.split(a.expect)
        res = subprocess.run(cmd, capture_output=True, text=True)
        try:
            d = json.loads(res.stdout)
            print("rhwp verify:", d.get("verdict"), [(e["kind"], e.get("actual"), e["pass"]) for e in d["expectations"]])
        except json.JSONDecodeError:
            print("rhwp verify 출력 해석 실패:", res.stdout[:200], res.stderr[:200])
    sys.exit(1 if issues else 0)


# ═══════════════════════════════════════════════════════════════════════
# 6. 입력 어댑터: DOCX, XLSX를 계위 규범 Markdown 원고로 (본문 재타이핑 없이)
# ═══════════════════════════════════════════════════════════════════════
def _docx_para_key(p) -> str:
    """문단의 계위 판별 키: 스타일명 | 왼쪽 들여쓰기 | 자동번호 여부 | 선두 기호."""
    pf = p.paragraph_format
    indent = int((pf.left_indent or 0) / 12700 * 10) if pf.left_indent is not None else 0
    numbered = p._p.pPr is not None and p._p.pPr.numPr is not None
    lead = p.text.lstrip()[:1] if p.text.strip() else ""
    lead = lead if lead in "□■○◦❍ㅇ-ㆍ·※*" else ""
    return f"{p.style.name}|{indent}|{'num' if numbered else ''}|{lead}"


def cmd_docx2md(a):
    import docx
    d = docx.Document(a.input)
    if not a.map:  # 1단계: 프로파일 출력 → 유저와 대응 확정
        keys: dict[str, list[str]] = {}
        for p in d.paragraphs:
            if p.text.strip():
                keys.setdefault(_docx_para_key(p), []).append(p.text.strip()[:40])
        print("키 = 스타일명|들여쓰기(pt*10)|자동번호|선두기호  →  건수, 표본. 대응 JSON 예: {\"본문|0||□\": \"square\"}")
        for k, v in sorted(keys.items(), key=lambda kv: -len(kv[1])):
            print(f"  {k!r}: {len(v)}건  예) {v[0]}")
        print("역할: chapter section subsection ganada square circle dash dot note source skip")
        return
    mp = json.loads(pathlib.Path(a.map).read_text(encoding="utf-8"))
    md_of = {"chapter": "# ", "section": "## ", "subsection": "### ", "ganada": "#### ", "square": "□ ",
             "circle": "- ", "dash": "    + ", "dot": "        + ", "note": "※ ", "source": "> "}
    out = []
    body = d.element.body
    pi, ti = 0, 0
    for child in body.iterchildren():
        tag = child.tag.split("}")[1]
        if tag == "p":
            p = d.paragraphs[pi]
            pi += 1
            if not p.text.strip():
                continue
            role = mp.get(_docx_para_key(p), "circle")
            if role == "skip":
                continue
            out.append(md_of[role] + LEADING_MARK_RE.sub("", p.text.strip()))
        elif tag == "tbl":
            t = d.tables[ti]
            ti += 1
            rows = [[c.text.strip().replace("\n", "<br>") for c in r.cells] for r in t.rows]
            out.append("| " + " | ".join(rows[0]) + " |")
            out.append("|" + "---|" * len(rows[0]))
            out.extend("| " + " | ".join(r) + " |" for r in rows[1:])
            out.append("")
    o = a.output or os.path.splitext(a.input)[0] + ".md"
    pathlib.Path(o).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"OK: {o} (문단 {pi}, 표 {ti}): 표 캡션 <표> 줄과 그림은 원고에서 보완")


def cmd_xlsx2md(a):
    import openpyxl
    wb = openpyxl.load_workbook(a.input, data_only=True)
    out = []
    for ws in wb.worksheets:
        rows = [[("" if v is None else (f"{v:,}" if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)).strip())
                 for v in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(r)]
        if not rows:
            continue
        ncol = max(len(r) for r in rows)
        if ncol > 6 and not a.allow_wide:
            print(f"WARN: 시트 '{ws.title}' 열 {ncol}개: 행열 전환 또는 표 분할을 유저에게 질의 (--allow-wide 로 그대로 진행)")
        out.append(f"<표> {ws.title}")
        out.append("| " + " | ".join(rows[0]) + " |")
        out.append("|" + "---|" * len(rows[0]))
        out.extend("| " + " | ".join(r + [""] * (ncol - len(r))) + " |" for r in rows[1:])
        out.append("")
    o = a.output or os.path.splitext(a.input)[0] + ".md"
    pathlib.Path(o).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"OK: {o} (시트 {len(wb.worksheets)}): 캡션 제목, (단위: ) 줄, 자료: 줄은 원고에서 보완")


# ═══════════════════════════════════════════════════════════════════════
def main():
    ap = argparse.ArgumentParser(description="hwpx_report CLI", epilog=CLI_NOTICE,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="원고.md → 문서.hwpx")
    b.add_argument("input")
    b.add_argument("output", nargs="?")
    b.add_argument("--profile", default="chapter", help="chapter | flat | 프로파일 JSON 경로")
    b.add_argument("--skeleton", help="스켈레톤 hwpx (기본 assets/<profile>.hwpx)")
    b.add_argument("--page-break", default="chapter", choices=["chapter", "section", "none"],
                   help="새 쪽 시작 단위: chapter=# 장마다(기본), section=# 장과 ## 절마다, none=붙여쓰기 (유저 택일)")
    b.add_argument("--long-table", default="engine", choices=["engine", "split"],
                   help="25행 초과 표: engine=한/글 엔진 분할+제목행 반복, split=청크별 표로 물리 분할 (유저 택일)")
    b.add_argument("--toc", action="store_true", help="문서 앞에 목차 삽입 (기본 OFF, 유저 요청 시). 쪽번호는 --page-number와 함께 켠 경우 책갈피와 쪽 참조로 기록")
    b.add_argument("--page-number", action="store_true", help="꼬리말 가운데 쪽번호 '- N -' (기본 OFF, 취합 시 충돌 방지)")
    b.add_argument("--toc-scope", help=f"목차 수록 범위 (쉼표 구분, 기본 {','.join(TOC_SCOPE_DEFAULT)}). 이 명령은 제목 항목(chapter, section, subsection, ganada)만 수록")
    b.add_argument("--cover", help='표지 (기본 OFF): "title=제목;subtitle=부제;date=YYYY. M.;org=기관명"')
    b.add_argument("--header", help='머리말 (기본 OFF): "텍스트;align=LEFT|CENTER|RIGHT"')
    b.add_argument("--merge", default="auto", choices=["auto", "explicit", "none"],
                   help="셀 병합: auto=선행 라벨 열 연속 동일값 + '^'(세로)·'<'(가로) 지시(기본), explicit=지시만, none=병합 없음")
    b.add_argument("--source-layout", default=DEFAULT_SOURCE_LAYOUT, choices=list(SOURCE_LAYOUTS),
                   help="표와 그림의 출처 행 줄 나눔(착수 질의 답변): auto=원고에 쓴 줄 그대로(기본), break=출처마다 줄 나눔, inline=한 줄로 이음")
    b.add_argument("--numbered-square", action="store_true",
                   help="'□ 1. 제목' 처럼 숫자로 시작하는 □ 줄을 글머리 없는 숫자 헤더로 출력 (장 없는 문서용)")
    b.set_defaults(func=cmd_build)

    s = sub.add_parser("skeleton", help="참조.hwpx → 빈 양식 + 프로파일 초안")
    s.add_argument("input")
    s.add_argument("output")
    s.add_argument("--section", type=int, help="본문 구역 번호 (기본 마지막 구역)")
    s.set_defaults(func=cmd_skeleton)

    e = sub.add_parser("export", help="문서.hwpx → 원고.md")
    e.add_argument("input")
    e.add_argument("output", nargs="?")
    e.add_argument("--image-dir")
    e.add_argument("--profile", help="지정 시 스타일명을 역대응하여 계위 규범 Markdown으로 복원 (chapter | flat | JSON)")
    e.set_defaults(func=cmd_export)

    f = sub.add_parser("fill", help='치환 JSON {"replace": {...}, "cells": {"라벨 > right": "값"}}')
    f.add_argument("input")
    f.add_argument("mapping")
    f.add_argument("-o", "--output")
    f.set_defaults(func=cmd_fill)

    r = sub.add_parser("render", help="rhwp export-pdf + pdftoppm")
    r.add_argument("input")
    r.add_argument("--outdir")
    r.add_argument("--dpi", type=int, default=RENDER_DPI)
    r.add_argument("--rhwp")
    r.add_argument("--keep-soft-hyphen", action="store_true", help="검수 사본 치환 없이 원본 그대로 렌더")
    r.add_argument("--engine", default="auto", choices=["auto", "rhwp", "soffice"],
                   help="auto=rhwp 우선, 없으면 LibreOffice+H2Orestart 폴백")
    r.add_argument("--png-mode", action="store_true", help="rhwp의 쪽 PNG 출력을 쪽 순서대로 담은 PDF 산출 (hwpx의 rhwp 경로에만 적용)")
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="스키마 검증 + rhwp verify")
    c.add_argument("input")
    c.add_argument("--expect", default="", help='rhwp verify 인자 문자열 예: "--expect-min-tables 2 --expect-contains 목차"')
    c.set_defaults(func=cmd_check)

    d = sub.add_parser("docx2md", help="DOCX → 원고.md (1단계: 프로파일 출력, 2단계: --map JSON으로 변환)")
    d.add_argument("input")
    d.add_argument("output", nargs="?")
    d.add_argument("--map", help="계위 대응 JSON 경로")
    d.set_defaults(func=cmd_docx2md)

    x = sub.add_parser("xlsx2md", help="XLSX → 원고.md (시트마다 파이프 표)")
    x.add_argument("input")
    x.add_argument("output", nargs="?")
    x.add_argument("--allow-wide", action="store_true")
    x.set_defaults(func=cmd_xlsx2md)


    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
