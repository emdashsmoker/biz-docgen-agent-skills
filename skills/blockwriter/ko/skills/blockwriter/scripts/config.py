"""설정부: 조판 수치, 렌더러, 글꼴 대응, 메시지.
수치를 바꿀 때는 이 파일(조판 규범)과 form.py(양식 모양)만 고친다."""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

LANG = "ko"   # CLI 메시지 언어: ko | en

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# python-hwpx와 python-hwpx-automation의 지원 범위 (하한 이상, 상한 미만).
# 두 패키지는 공개 이름을 major 경계에서만 삭제하므로 상한은 다음 major. 하한은 이 스크립트의 동작을 확인한 버전
HWPX_VERSION_RANGE = ("7.3.1", "8")
HWPX_AUTOMATION_VERSION_RANGE = ("8.3.1", "9")
HWPX_PIP_SPEC = '"python-hwpx>={},<{}" "python-hwpx-automation>={},<{}"'.format(*HWPX_VERSION_RANGE, *HWPX_AUTOMATION_VERSION_RANGE)
# 범위 안의 새 버전에서 실패할 때 재설치하는 동작 확인 버전
HWPX_VERIFIED_PIP_SPEC = f'"python-hwpx=={HWPX_VERSION_RANGE[0]}" "python-hwpx-automation=={HWPX_AUTOMATION_VERSION_RANGE[0]}"'

# ── 양식별 번호 체계. 스타일 이름은 form.py가 정한다 ─────────────────────────
# numbering: manual은 번호를 본문에 직접 기입, auto는 한/글 개요 번호에 맡김
PROFILE_FORMATS = {
    "chapter": {"numbering": "manual", "chapter_format": "제{n}장 {t}", "section_format": "{c}.{s} {t}",
                "subsection_format": "{c}.{s}.{ss} {t}", "caption_prefix": "{c}-"},
    "flat": {"numbering": "manual", "chapter_format": "{t}", "section_format": "{s}. {t}",
             "subsection_format": "{s}.{ss} {t}", "caption_prefix": ""},
}
PROFILE_DEFAULTS = {"numbering": "manual", "chapter_format": "제{n}장 {t}", "section_format": "{c}.{s} {t}",
                    "subsection_format": "{c}.{s}.{ss} {t}", "caption_prefix": ""}
NON_ROLE_KEYS = tuple(PROFILE_DEFAULTS)

# ── 라벨: build가 문서에 찍는 고정 문구와 파일에 기록하는 언어 태그 ──────────────────
# 기본값은 한국어 값. build --labels 파일.json이 같은 키의 중첩 JSON으로 일부를 덮어쓰며 빠진 키는 기본값 유지
LABEL_DEFAULTS = {
    # 제목 번호 형식. None이면 현재 프로파일의 형식(PROFILE_FORMATS 또는 프로파일 JSON) 유지
    "formats": {"chapter": None, "section": None, "subsection": None},
    "letters": {"items": "가나다라마바사아자차카타파하", "format": "{x}."},   # 가나다 계위: 글자 순서와 번호 형식({x}가 글자)
    "toc": {"title": "목  차", "tables": "표 목차", "figures": "그림 목차"},
    # 캡션 번호부 = open + label + 공백 + 번호 + close + 공백. seq는 Word SEQ 필드 이름 (None이면 label 사용)
    "caption": {"table": {"label": "표", "open": "<", "close": ">", "seq": None},
                "figure": {"label": "그림", "open": "[", "close": "]", "seq": None}},
    # 원고 해석기가 인식하는 표기 토큰. 라벨 파일의 토큰은 여기에 추가되며 기본 토큰을 대체하지 않음
    "notation": {"source": ["출처", "자료", "주"], "unit": ["단위"], "table": ["표"], "figure": ["그림"], "colwidth": ["열 폭"],
                 "fit": ["조판 조정"], "pagesplit": ["쪽 경계"], "summary": ["요약 상자"], "summary_title": ["요약 상자 제목"]},
    # DOCX 문서 기본 언어(w:lang). 내장 양식 HWPX의 content.hpf 언어와 스타일 langID(Windows LCID)
    "language": {"latin": "en-US", "east_asia": "ko-KR", "hwpx_package": "ko", "hwpx_style_lcid": 1042},
}
# 괄호로도 쓰는 기본 출처 토큰('(출처)'). '(주)'는 주식회사의 약어이므로 출처 줄로 보지 않음
SOURCE_PAREN_TOKENS = ("출처", "자료")
# 출처 행의 줄 나눔. 원고에서 출처 구분 기호로 끝낸 출처 줄은 다음 줄과 같은 출처 행을 이룸
SOURCE_SEP = ";"
SOURCE_LAYOUTS = ("auto", "break", "inline")   # auto=원고에 쓴 줄 그대로, break=출처마다 줄 나눔, inline=한 줄로 이음
DEFAULT_SOURCE_LAYOUT = "auto"
SOURCE_LABEL_GAP_EM = 0.5       # 출처 행에서 출처 표기와 첫 출처 사이의 간격 (글자 크기 배수)
# 조판 조정 줄. 값은 스타일 값 대비 증감(%p)이므로 양식의 글자 모양과 줄 간격이 달라도 같은 표기를 씀
FIT_KEYS = {"장평": "ratio", "자간": "spacing", "줄간격": "line", "ratio": "ratio", "spacing": "spacing", "line": "line",
            "그림크기": "figure", "figuresize": "figure"}   # 그림 크기는 그림에만 적용
FIT_RANGE_WORDS = {"시작": "begin", "끝": "end", "begin": "begin", "end": "end"}
FIT_BOUNDS = {"ratio": (50, 200), "spacing": (-50, 50), "line": (50, 500),   # 한/글이 받는 값의 범위 (%)
              "figure": (50, 200)}   # 그림의 기준 크기 대비 범위 (%). 확대는 본문 폭에서 한 번 더 제한 (manuscript.fit_figure)
# 조판 조정 줄의 한 줄로 입력 항목. 값 없이 항목 이름만 쓰고 표는 뒤에 열 번호, 행 번호, 부속 행 이름을 붙일 수 있음 ('한 줄', '한 줄 3-6열', '한 줄 2-4행', '한 줄 출처')
FIT_ONE_LINE = "oneline"                                  # 조판 조정에 담는 키. 값은 항목마다의 대상(manuscript.OneLine)을 담은 튜플
FIT_ONE_LINE_WORDS = ("한 줄로 입력", "한 줄", "one line")   # 항목 이름. 낱말 사이 빈칸은 유무와 관계없이 일치 (긴 이름부터 대조)
FIT_COLUMN_WORDS = ("열", "cols", "col", "columns")        # 열 번호에 붙여 쓰거나 띄어 쓸 수 있는 낱말
FIT_ROW_WORDS = ("행", "rows", "row")                      # 행 번호에 붙여 쓰거나 띄어 쓸 수 있는 낱말
# 표와 그림에 붙는 부속 행의 이름. 부속 행은 표의 전체 폭에 걸친 한 칸이므로 번호 대신 이름으로 지정 ('한 줄 출처')
FIT_ATTACHED_WORDS = {"단위": "unit", "unit": "unit", "출처": "source", "source": "source", "주석": "note", "note": "note"}
FIT_ATTACHED_KINDS = ("unit", "source", "note")
# 한 줄로 입력의 알림 기준 (자간 %). 글자를 한 줄에 담는 데 필요한 자간의 추정값이 이 값보다 작으면 build가 WARN으로 알림
# Why -10: 나눔고딕 한글은 글자 폭 0.94em에 글자 모양의 평균 폭이 0.83em이므로 자간 -11% 부근부터 이웃 글자가 맞닿음 (글꼴 파일의 글자 폭과 윤곽선 폭 기준)
ONE_LINE_WARN_SPACING = -10
# DOCX의 한 줄로 입력은 build가 계산한 장평으로 기록. 글자를 한 줄에 담는 장평의 추정값이 이 값보다 작으면 build가 WARN으로 알림
# Why 90: 양식의 표 내용 스타일이 쓰는 장평 95%보다 한 단계 좁은 값. 이보다 좁은 글자는 주변 문단과 글자 폭이 구별됨
ONE_LINE_WARN_RATIO = 90
ONE_LINE_DOCX_SLACK = 0.02      # DOCX의 한 줄로 입력이 장평을 계산할 때 줄 폭에서 남기는 여유 (줄 폭 대비 비율). 글자 폭 추정의 오차로 글자가 다음 줄로 넘어가지 않게 함
ONE_LINE_SAMPLE_CHARS = 20      # 한 줄로 입력 알림 줄에 표시하는 문구의 글자 수 상한
# 문단 나눔 설정 (build --keep-next, --widow-orphan). 기본값은 양식 정의(form.py)와 같음
KEEP_NEXT_CHOICES = ("on", "off")
DEFAULT_KEEP_NEXT = "on"        # 제목과 □의 다음 문단과 함께 설정. off는 설정을 해제하여 검수 렌더러와 한/글의 쪽 배치를 같게 함
# 표의 쪽 경계 나눔 방식. 한/글 표 속성 '쪽 경계에서'의 세 선택지와 같음
PAGE_SPLIT_CELL = "cell"        # 셀 단위로 나눔: 행 사이에서만 나눔
PAGE_SPLIT_LINE = "line"        # 나눔: 셀 안의 줄 사이에서도 나눔
PAGE_SPLIT_NONE = "none"        # 나누지 않음: 표 전체를 한 쪽에 둠
# 쪽 경계 줄의 값 → 나눔 방식. 값은 빈칸을 뺀 뒤 대조
PAGE_SPLIT_WORDS = {"셀단위나눔": PAGE_SPLIT_CELL, "셀단위로나눔": PAGE_SPLIT_CELL, "cell": PAGE_SPLIT_CELL,
                    "나눔": PAGE_SPLIT_LINE, "line": PAGE_SPLIT_LINE,
                    "나누지않음": PAGE_SPLIT_NONE, "none": PAGE_SPLIT_NONE}
# HWPX 표의 pageBreak 값. TABLE이 행 사이에서만 나누는 값이고 CELL이 셀 안의 줄 사이에서도 나누는 값 (이름과 뜻이 엇갈림)
HWPX_PAGE_BREAK = {PAGE_SPLIT_CELL: "TABLE", PAGE_SPLIT_LINE: "CELL"}
HWPX_LINE_WRAP_SQUEEZE = "SQUEEZE"   # 한 줄로 입력의 저장값 (문단 모양과 셀의 lineWrap). 한/글이 자간을 줄여 글자를 한 줄에 담음
# 장표(engine)에 기록해 온 나눔 방식. 형식마다 다르며 쪽 경계 줄과 --cell-break가 없는 장표의 산출물을 그대로 유지하기 위한 값
LONG_TABLE_PAGE_SPLIT = {"hwpx": PAGE_SPLIT_LINE, "docx": PAGE_SPLIT_CELL}
LINE_PERCENT_FALLBACK = 100     # 줄 간격이 글자 크기 대비 %가 아닌 스타일의 줄 높이 추정에 쓰는 값 (%)
# 형식별로 쓸 수 있는 자리표시와 반드시 들어갈 자리표시
LABEL_FORMAT_FIELDS = {"formats.chapter": (("n", "t"), "t"), "formats.section": (("c", "s", "t"), "t"),
                       "formats.subsection": (("c", "s", "ss", "t"), "t"), "letters.format": (("x",), "x")}
CAPTION_KINDS = {"TABLE": "table", "PICTURE": "figure"}   # 조판기의 캡션 종류 → 캡션 라벨 키
LABELS = copy.deepcopy(LABEL_DEFAULTS)   # 현재 라벨. set_labels가 교체

XLSX_WIDE_COLS = 6              # 시트 열이 이 값을 넘으면 행열 전환 또는 표 분할을 유저에게 질의

# ── 원고 린트 ──────────────────────────────────────────────────────────────
SHORT_SECTION_ELEMS = 8   # 절당 요소 수가 이 값 미만이면 쪽 나눔 시 여백만 남을 가능성

# ── 표 (HWPUNIT). 표는 ○ 서술의 하위 정보이므로 열 폭을 글자에 맞춰 ○ 계위 안쪽에 두고 정보가 많은 표만 상한까지 넓힘 ──
TABLE_INDENT_MARGIN = 1500      # 본문 폭에서 뺄 계위 들여쓰기 (표 폭 상한 = 본문 폭 - 이 값)
TABLE_MIN_RATIO = 0.5           # 표 폭 하한 (상한 대비). 라벨 2-3열 표의 과소 폭 방지
COL_MIN_W = 3000                # 열 최소 폭 (약 10.6mm)
COL_PAD_W = 1800                # 열별 좌우 여백과 글자 폭 오차 여유
COL_ONE_LINE_W = 12000          # 1줄 보장 폭 (약 42mm, 12pt 한글 10자). 가장 긴 줄이 이 폭을 넘는 열은 2줄 접힘 전제로 축소
COL_WRAP_RATIO = 0.6            # 접힘 전제 축소율
COL_WIDTH_PCT_MAX = 100         # 원고 열 폭 줄의 기준 (표 폭 상한 = 100%). 합계가 이를 넘으면 표가 ○ 계위 밖으로 나감
COL_WIDTH_PCT_TOL = 0.01        # 열 폭 합계의 부동소수 오차 허용 (33.34 + 33.33 + 33.33 등)
COL_WIDTH_PCT_DIGITS = 2        # build가 출력하는 열 폭 %의 소수 자릿수. 출력값을 열 폭 줄에 그대로 옮겨 쓰는 정밀도
COL_WIDTH_NOWRAP_TOL = 2        # 열 폭 줄 합계가 줄바꿈 없는 폭 합계를 이 값(%p) 이상 넘으면 WARN. 넘는 폭은 줄 수를 줄이지 않음
MERGE_LABEL_COLS = 2            # 선행 라벨 열 중 세로 병합 대상 최대 열 수
LONG_TABLE_ROWS = 25            # 초과 시 장표 처리 (쪽 경계 분할과 제목행 반복)
# 가중 길이 단위는 한글 반 자 폭 (CELL_HANGUL_EM의 절반). 글자 폭을 이 단위로 세어 열 폭과 행 줄 수를 산정
WIDE_UNITS = 2                  # 한글, 한자 등 전각 문자의 가중 폭
OTHER_UNITS = 1                 # 폭 표(GLYPH_EM)에 없는 그 밖의 글자의 가중 폭
WIDE_MARKS = "※"                # 유니코드 동아시아 폭 분류는 모호(A)이나 한글 글꼴에서 한글과 같은 전각 폭으로 그려지는 기호. 투명 행 주석 기호의 내어쓰기 폭 계산에 사용
# 나눔고딕 글자별 폭 (글자 크기 배수). 영문, 숫자, 기호의 실제 폭으로 세어야 좁은 글자(i, l, t)와 넓은 글자(m, w)가 섞인 이름의 폭이 맞음.
# dev/gen_glyph_em.py로 생성하며 값은 보통과 굵게 중 넓은 쪽 (머리글은 굵게)
GLYPH_EM = {
    '!': 0.424, '"': 0.43, '#': 0.606, '$': 0.606, '%': 1.09, '&': 0.727, "'": 0.303, '(': 0.363, ')': 0.363, '*': 0.606,
    '+': 0.654, ',': 0.303, '-': 0.363, '.': 0.303, '/': 0.375, '0': 0.606, '1': 0.606, '2': 0.606, '3': 0.606, '4': 0.606,
    '5': 0.606, '6': 0.606, '7': 0.606, '8': 0.606, '9': 0.606, ':': 0.303, ';': 0.303, '<': 0.547, '=': 0.654, '>': 0.547,
    '?': 0.545, '@': 0.872, 'A': 0.727, 'B': 0.606, 'C': 0.672, 'D': 0.727, 'E': 0.576, 'F': 0.503, 'G': 0.797, 'H': 0.727,
    'I': 0.242, 'J': 0.363, 'K': 0.641, 'L': 0.484, 'M': 0.969, 'N': 0.727, 'O': 0.787, 'P': 0.577, 'Q': 0.787, 'R': 0.622,
    'S': 0.545, 'T': 0.545, 'U': 0.727, 'V': 0.666, 'W': 1.029, 'X': 0.666, 'Y': 0.666, 'Z': 0.545, '[': 0.363, '\\': 0.966,
    ']': 0.363, '^': 0.654, '_': 0.545, '`': 0.242, 'a': 0.545, 'b': 0.606, 'c': 0.484, 'd': 0.606, 'e': 0.545, 'f': 0.363,
    'g': 0.606, 'h': 0.606, 'i': 0.242, 'j': 0.269, 'k': 0.52, 'l': 0.242, 'm': 0.908, 'n': 0.606, 'o': 0.606, 'p': 0.606,
    'q': 0.606, 'r': 0.363, 's': 0.424, 't': 0.363, 'u': 0.606, 'v': 0.484, 'w': 0.848, 'x': 0.51, 'y': 0.464, 'z': 0.484,
    '{': 0.303, '|': 0.242, '}': 0.303, '~': 0.654, '¡': 0.302, '¢': 0.94, '£': 0.94, '¤': 0.838, '¥': 0.94, '§': 0.346,
    '¨': 0.54, '©': 0.855, 'ª': 0.541, '«': 0.94, '¬': 0.94, '®': 0.94, '°': 0.446, '±': 0.567, '²': 0.41, '³': 0.428,
    '´': 0.324, '¶': 0.605, '·': 0.29, '¸': 0.317, '¹': 0.405, 'º': 0.541, '»': 0.94, '¼': 0.737, '½': 0.705, '¾': 0.746,
    '¿': 0.54, 'À': 0.672, 'Á': 0.672, 'Â': 0.672, 'Æ': 0.865, 'Ç': 0.571, 'È': 0.527, 'É': 0.527, 'Ê': 0.527, 'Ë': 0.527,
    'Í': 0.412, 'Î': 0.413, 'Ï': 0.412, 'Ð': 0.794, 'Ñ': 0.727, 'Ó': 0.7, 'Ô': 0.7, '×': 0.592, 'Ø': 0.78, 'Ù': 0.651,
    'Ú': 0.651, 'Û': 0.651, 'Ü': 0.651, 'Þ': 0.53, 'ß': 0.657, 'à': 0.532, 'á': 0.532, 'â': 0.532, 'ä': 0.532, 'æ': 0.915,
    'ç': 0.51, 'è': 0.557, 'é': 0.557, 'ê': 0.557, 'ë': 0.557, 'í': 0.418, 'î': 0.413, 'ï': 0.412, 'ð': 0.592, 'ñ': 0.606,
    'ó': 0.622, 'ô': 0.622, 'ö': 0.622, '÷': 0.65, 'ø': 0.612, 'ù': 0.558, 'ú': 0.558, 'û': 0.558, 'ü': 0.558, 'þ': 0.599,
    '‐': 0.438, '–': 0.41, '—': 0.864, '―': 0.864, '‖': 0.94, '‘': 0.185, '’': 0.185, '‛': 0.185, '“': 0.35, '”': 0.35,
    '‟': 0.35, '†': 0.552, '‡': 0.552, '•': 0.94, '‥': 0.94, '…': 0.94,
}
SPACE_EM_HWPX = 0.5             # 한/글 빈칸 폭. 양식 글자 모양이 글꼴 빈칸 폭을 쓰지 않아 글자 크기의 절반 (rhwp 실측 동일)
SPACE_EM_DOCX = 0.28            # Word 빈칸 폭. 나눔고딕 빈칸 글자 폭
DEFAULT_PAGE_BREAK = "chapter"  # --page-break를 지정하지 않은 build의 새 쪽 시작 단위
PART_LIST = "list"              # build --part의 구간 목록 출력 값
PART_TITLE_CHARS = 40           # 구간 목록에 보일 구간 첫 요소 문구의 글자 수 상한
PART_REVIEW_PAGES = 50          # render가 구간 검수 안내 줄을 출력하는 쪽 수 기준 (이 값을 넘는 렌더)
DEFAULT_LONG_TABLE = "engine"   # --long-table을 지정하지 않은 build의 장표 처리 방식
HEADER_FILL = "#D9D9D9"         # 표 머리글 배경
BORDER_WIDTH_MM = 0.15          # 셀 선 굵기
BORDER_COLOR = "#000000"
EDGE_OPEN_SIDES = True          # 표 좌우 바깥선을 비움. 좌측 끝 셀은 왼선, 우측 끝 셀은 오른선 없음
FIGURE_IN_TABLE = True          # 그림을 투명 1열 표에 넣어 그림과 출처가 함께 이동 (캡션은 HWPX 캡션 개체, DOCX 표 뒤 문단)
ROW_BASE_H = 2000               # 1줄 행 높이 (내용에 맞춰 늘어나는 최소값)
ROW_LINE_H = 1400               # 접힘·개행 1줄 추가분
CELL_MARGIN_LR = 510            # 셀 안 좌우 여백 (조판 라이브러리 기본값과 같게 DOCX에도 적용)
CELL_MARGIN_TB = 141            # 셀 안 위아래 여백
FIGURE_CELL_MARGIN_TB = 510     # 그림 셀 안 위아래 여백. 좌우 여백과 같은 값. 그림과 출처 행 사이의 간격을 확보하도록 표 기본값보다 넓게 둠
CELL_HANGUL_EM = 0.94           # 한글 1자 폭 / 글자 크기. 나눔고딕 실측값이며 가중 길이 단위와 행 높이의 줄 수 추정에 사용
CAPTION_GAP = 850               # 캡션과 표 사이 간격

# ── 요약 상자: 문서, 장, 절의 요약 줄을 담는 1행 1칸 표 (references/manuscript.md의 요약 상자 절) ─────────────
# 원고 표기는 지시 줄 '(요약 상자: 문장)'과 '(요약 상자 제목: 문구)'. Why 지시 줄: ◇ 등의 기호는 유저가 준 글의 항목 기호와 겹침
# Why 표: 표 셀의 채움은 문단 음영보다 렌더러 간 표시가 일관되고 한/글에서 상자를 한 개체로 옮길 수 있음
SUMMARY_MARK = "◇"              # 요약 스타일이 없는 유저 양식에서 요약 줄 첫머리에 본문 글자로 기입하는 기호. export가 요약 상자를 판별하는 표지
SUMMARY_FILL = "#EFEFEF"        # 상자 채움. 표 머리글 배경(HEADER_FILL)보다 옅은 회색
SUMMARY_BORDER_SIDES = ("top", "bottom")   # 선을 긋는 변. 좌우를 비워 본문 표와 구별
SUMMARY_BORDER_WIDTH_MM = 0.4   # 상자 위아래 선 굵기. 표 셀 선(BORDER_WIDTH_MM)보다 굵게 두어 상자의 경계를 표시
SUMMARY_CELL_MARGIN = {"left": 850, "right": 850, "top": 425, "bottom": 425}   # 상자 안쪽 여백 (HWPUNIT. 좌우 3mm, 위아래 1.5mm)
SUMMARY_FALLBACK_ROLE = "circle"   # 요약 스타일이 없는 유저 양식에서 요약 줄에 쓰는 역할. 기호는 본문 글자로 기입
SUMMARY_TITLE_FALLBACK_ROLE = "section"   # 요약 제목 스타일이 없는 유저 양식에서 상자 제목에 쓰는 역할. 번호 없이 가운데 정렬로 출력
SUMMARY_TITLED_GAP_LINES = 1    # 제목을 둔 요약 상자와 앞뒤 요소 사이의 바탕글 빈 문단 수. 앞은 본문 요소 뒤에 놓인 상자, 뒤는 요소가 이어지는 상자에 둠
SUMMARY_TITLED_GAP_KINDS_NONE = ("heading", "pagebreak")   # 이 요소 바로 뒤의 제목 둔 상자는 앞에 빈 문단을 두지 않음 (제목 줄 아래와 새 쪽 첫머리)

# ── 그림 (mm, 본문 폭 약 170mm 기준). 좌우를 가득 채운 그림은 본문 계위와 어긋나고 세로형은 한 쪽을 넘긴다
IMG_LANDSCAPE_RATIO = 1.4       # 폭/높이 비율이 이 값 이상이면 가로형
IMG_PORTRAIT_RATIO = 0.8        # 이 값 이하면 세로형, 사이는 정사각형 근방
IMG_LANDSCAPE_W_MM = 140.0
IMG_SQUARE_W_MM = 90.0
IMG_PORTRAIT_H_MM = 110.0
IMG_DEFAULT_DPI = 96.0
IMG_FALLBACK_PX = (800, 600)    # 크기를 읽지 못한 그림의 가정 크기
IMG_URL_TIMEOUT = 20
IMAGE_MIME_EXT = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/bmp": "bmp", "image/webp": "webp"}
IMAGE_CONVERT_TO_JPG = ("webp",)
JPEG_QUALITY = 90
HTTP_USER_AGENT = "blockwriter (image fetch for document typesetting)"

# ── 표지와 목차 ────────────────────────────────────────────────────────────
COVER_TOP_LINES = 8             # 표지 제목 위 빈 줄 수
COVER_TITLE_PT = 24
COVER_SUB_PT = 16
COVER_DATE_PT = 14
COVER_ORG_PT = 16
COVER_GAP_LINES = 14            # 일자와 기관 사이 빈 줄 수
HEADER_ALIGNS = ("LEFT", "CENTER", "RIGHT")   # 머리말 정렬값 (build --header의 align)
from form import TOC_TAB_POS  # noqa: E402  목차 쪽번호 오른쪽 점선 탭 위치 (양식 정의가 기준)
TOC_SECTION_INDENT = 1500       # 목차 절 들여쓰기
TOC_SUB_INDENT = 3000           # 목차 소절 들여쓰기
# 목차 수록 범위 (build --toc-scope). 제목 4수준과 번호 캡션이 붙은 표와 그림. 수록 항목마다 책갈피를 붙이고 쪽번호를 쪽 참조 필드로 기록
TOC_SCOPE_KINDS = ("chapter", "section", "subsection", "ganada", "table", "figure")
TOC_SCOPE_DEFAULT = ("chapter", "section", "table", "figure")
TOC_LIST_KINDS = {"table": "toc.tables", "figure": "toc.figures"}   # 별도 목차로 싣는 종류 → 목차 제목 라벨 키
TOC_LIST_INDENT = 0             # 표 목차와 그림 목차 항목의 왼쪽 여백
# 목차 항목의 왼쪽 여백. 장은 목차 장 스타일, 그 밖은 목차 절 스타일에 이 여백을 적용
TOC_INDENT = {"chapter": 0, "section": TOC_SECTION_INDENT, "subsection": TOC_SUB_INDENT, "ganada": 4500}
TOC_UNIT_W = {"chapter": 700}   # 목차 탭 폭 추정용 글자 1자 폭 (장 14pt). 그 밖은 TOC_UNIT_W_DEFAULT. 한/글은 탭을 다시 계산하므로 근사 렌더러 표시용
TOC_UNIT_W_DEFAULT = 600        # 절 12pt 글자 1자 폭 추정
# 목차 쪽번호 방식 (build --toc-pages). bookmark는 책갈피와 쪽 참조 필드로 기록. rhwp와 soffice는 그 렌더러의 쪽 배치로 계산한 쪽번호를 일반 글자로 기록
TOC_PAGE_METHODS = ("bookmark", "rhwp", "soffice")
DEFAULT_TOC_PAGES = "bookmark"
TOC_PAGE_RENDERERS = {"rhwp": "rhwp", "soffice": "LibreOffice"}   # build 출력 줄에 쓰는 렌더러 표기
TOC_PAGES_MISSING_SHOWN = 5     # 쪽을 찾지 못한 항목을 알릴 때 이름을 보이는 항목 수
BOOKMARK_DROP_CHARS = ";?#"     # HWPX 책갈피 이름에서 지우는 문자. 쪽 참조의 경로 값에서 구분 문자와 표식으로 쓰는 문자
STATIC_SUFFIX = "_static"       # 정적화 산출 파일명에 붙이는 접미. 제출 파일은 덮어쓰지 않음
STATIC_SCOPE_ALL = "all"        # toc-static --scope 값: 종류를 판별한 항목 전체
# 정적화가 책갈피의 종류를 판별할 때 쓰는 스타일 역할 → 목차 항목 종류
# 캡션 스타일은 DOCX의 캡션 문단, 그림 위치 스타일은 표에 담지 않은 그림(FIGURE_IN_TABLE 해제)을 담은 HWPX 문단
# 번호 표기를 붙이기 전의 내장 양식 제목 스타일 이름 → 역할. 이전 버전으로 만든 문서의 목차 정적화에서 항목 종류를 판별
LEGACY_HEADING_STYLES = {"장 제목": "chapter", "절 제목": "section", "소절 제목": "subsection", "가나다 제목": "ganada"}
STATIC_STYLE_ROLES = {"chapter": "chapter", "section": "section", "subsection": "subsection", "ganada": "ganada",
                      "table_title": "table", "fig_title": "figure", "fig_pos": "figure"}
BLOCK_GAP_LINES = 0             # 표·그림 블록 앞뒤 빈 문단 수. 간격은 표 위치·그림 위치 스타일 여백이 담당
# 글자처럼 취급을 해제한 장표(HWPX engine) 앞뒤의 바탕글 빈 문단 수.
# 해제된 표는 본문과 따로 배치되어 표 위치 문단 여백만으로는 앞뒤 문단과 붙어 보임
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
HWPX_CROSSREF_FIELD_ID = "628650598"   # 한/글 상호참조 필드의 종류 id (제어 id "%xrf"의 정수 표기)

# ── HWPX 렌더러 (rhwp) ─────────────────────────────────────────────────────
RHWP_REPO = "https://github.com/edwardkim/rhwp"
# 아래는 스크립트 작성 시점의 rhwp 명령 이름. 설치된 버전에 같은 이름이 없으면 `rhwp --help`에서 같은 기능의 명령을 찾아 값만 교체
RHWP_PDF_COMMAND = "export-pdf"          # 문서를 PDF로 출력
RHWP_VERIFY_COMMAND = "verify"           # 기대 조건 대조
RHWP_PAGES_COMMAND = "dump-pages"        # 쪽마다 놓인 문단과 표 행의 목록 출력. 나뉜 표의 행 배치 점검, 쪽 끝 제목 점검, 쪽 중복 각주 정리, 목차 쪽번호 방식에 사용
RHWP_PAGES_JSON_FLAG = "--json"
PAGE_END_TITLE_CHARS = 30                # 쪽 끝 제목 점검의 알림 줄에 표시하는 제목 문구의 글자 수 상한
RHWP_UNKNOWN_COMMAND_MARKERS = ("알 수 없는 명령", "unknown command", "unrecognized")
RHWP_PDF_OUTLINE_FLAG = "--text-as-paths"   # 글꼴 미설치 환경에서 글자를 윤곽선으로 출력
RHWP_FONT_PATH_FLAG = "--font-path"
# PNG 모드: rhwp의 쪽 PNG 출력으로 PDF를 구성. 명령과 옵션 이름의 교체 기준은 위와 같음
RHWP_PNG_COMMAND = "export-png"          # 쪽마다 PNG 1장 출력
RHWP_PNG_DPI_FLAG = "--dpi"
RHWP_PNG_JSON_FLAG = "--json"            # 쪽 PNG 경로 목록을 stdout에 JSON으로 출력
PNG_MODE_DPI = 200                       # PDF에 담는 쪽 이미지의 해상도. 인쇄한 글자의 판독에 필요한 수준
PNG_MODE_JPEG_QUALITY = 95               # Pillow는 RGB 쪽 이미지를 PDF에 JPEG로 저장. 글자 가장자리의 압축 흔적을 줄이는 값
ENGINE_RHWP = "rhwp"
ENGINE_RHWP_PNG = "rhwp-png"             # PNG 모드로 렌더한 결과의 엔진 표기
RENDER_DPI = 80
# 검수 사본에서 소프트 하이픈(U+00AD) 글머리를 대체할 글리프. 근사 렌더러가 U+00AD를 그리지 않아 - 계위 기호가 빈칸으로 보인다
SOFT_HYPHEN_GLYPH = "-"
LIBREOFFICE_TIMEOUT = 600

# ── 글꼴 ───────────────────────────────────────────────────────────────────
# 문서에는 양식 글꼴 이름을 그대로 기록한다. 아래 표는 그 글꼴이 설치되지 않은 환경에서 검수 렌더링할 때만 쓰는 대체 글꼴
# 나눔바른고딕은 내장 양식(flat 제목) 글꼴이고 나머지는 유저 HWPX 양식에 흔한 Windows·한컴오피스 글꼴
FONT_SUBSTITUTES = {
    "나눔바른고딕": "NanumGothic",
    "맑은 고딕": "NanumGothic", "Malgun Gothic": "NanumGothic",
    "한컴돋움": "NanumGothic", "돋움": "NanumGothic", "굴림": "NanumGothic", "함초롬돋움": "NanumGothic",
    "한양중고딕": "NanumGothic", "HCI Hollyhock": "NanumGothic",
    "휴먼명조": "NanumMyeongjo", "바탕": "NanumMyeongjo", "함초롬바탕": "NanumMyeongjo",
    "한양신명조": "NanumMyeongjo", "명조": "NanumMyeongjo", "HCI Poppy": "NanumMyeongjo",
    "HY헤드라인M": "NanumGothic ExtraBold",
    "Arial": "Liberation Sans",
}
# 자유 글꼴 라이선스(SIL OFL 1.1) 글꼴의 내려받기 경로 (Google Fonts 공식 저장소)
# 이 저장소의 나눔고딕과 나눔명조에는 한자가 없음. 나눔명조는 유저 양식의 명조 계열 글꼴을 대신하는 렌더링 대체 글꼴로만 씀
FREE_FONT_BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl"
FREE_FONTS = {
    "NanumGothic": ("nanumgothic", ["NanumGothic-Regular.ttf", "NanumGothic-Bold.ttf", "NanumGothic-ExtraBold.ttf"]),
    "NanumMyeongjo": ("nanummyeongjo", ["NanumMyeongjo-Regular.ttf", "NanumMyeongjo-Bold.ttf", "NanumMyeongjo-ExtraBold.ttf"]),
}
FREE_FONT_LICENSE_FILE = "OFL.txt"
USER_FONT_DIR = os.path.expanduser("~/.local/share/fonts/blockwriter")
FONTCONFIG_FILE = os.path.expanduser("~/.config/fontconfig/conf.d/60-blockwriter.conf")
# KS X 1001 한자 영역(EUC-KR 첫 바이트 0xCA-0xFD, 둘째 바이트 0xA1-0xFE, 4,888자). fonts는 이 중 통합 한자 4,620자가
# 모두 있는지로 글꼴의 한자 포함 여부를 확인. 나머지 268자는 같은 한자의 음이 다른 호환 코드
KSX1001_HANJA_LEAD = range(0xCA, 0xFE)
KSX1001_HANJA_TRAIL = range(0xA1, 0xFF)
CJK_UNIFIED_RANGE = (0x4E00, 0x9FFF)   # 한중일 통합 한자 기본 영역
# fontconfig가 없는 운영체제에서 fonts가 설치 글꼴을 찾는 폴더 (Windows는 모든 사용자용과 사용자별 설치 폴더)
FONT_DIRS = {
    "win32": ["%WINDIR%\\Fonts", "%LOCALAPPDATA%\\Microsoft\\Windows\\Fonts"],
    "darwin": ["/Library/Fonts", "~/Library/Fonts", "/System/Library/Fonts"],
}
FONT_FILE_EXTS = (".ttf", ".otf", ".ttc")
REGULAR_WEIGHT = 400   # 같은 이름의 파일이 여럿이면 보통 굵기 파일로 한자를 확인
# 양식 글꼴의 확보 경로
FONT_SOURCES = {"나눔고딕": "src_nanum_auto", "나눔바른고딕": "src_nanum_manual"}   # 값은 MESSAGES 키

# ── DOCX ───────────────────────────────────────────────────────────────────
DOCX_HEADING_STYLES = {   # 제목 역할 → Word 기본 제목 스타일 (탐색 창이 인식하는 스타일)
    "chapter": {"chapter": "Heading 1", "section": "Heading 2", "subsection": "Heading 3", "ganada": "Heading 4"},
    "flat": {"chapter": "Title", "section": "Heading 1", "subsection": "Heading 2", "ganada": "Heading 3"},
}
DOCX_FULLWIDTH_BULLET = 1.0     # 전각 글머리 기호 폭 (글자 크기 대비)
DOCX_HALFWIDTH_BULLET = 0.5     # 반각 글머리 기호 폭
DOCX_SPACER_PT = 1              # 표 아래 간격용 빈 문단의 줄 높이
# 목차 책갈피 이름 (순번과 항목 문구). 목차 항목의 PAGEREF 필드가 이 책갈피로 쪽을 찾음
# 밑줄로 시작하는 이름은 Word가 숨은 책갈피로 다루므로 쓰지 않음. Word 규칙은 글자로 시작, 글자와 숫자와 밑줄, 길이 상한
DOCX_TOC_BOOKMARK = "toc_{n:03d}_{slug}"
DOCX_BOOKMARK_MAX = 40
DOCX_NOTE_BOOKMARK = "_RefNote{n}"      # 출처 각주 통합에서 첫 각주 참조를 감싸는 책갈피 이름 (n은 각주 순번)
DOCX_NOTE_BOOKMARK_ID_BASE = 1000000    # 각주 책갈피 id 시작값. 목차 책갈피 id(1부터)와 겹치지 않는 범위
# 쪽 중복 각주 정리의 쪽 판별용 책갈피 (n은 인용 순번). 판별용 조판에만 기록하고 산출 문서에는 남기지 않음
# 이름은 글자와 숫자로만 구성. PDF 목적지 이름으로 옮겨질 때 밑줄 등의 문자는 다른 표기로 바뀜
DOCX_NOTE_PROBE_BOOKMARK = "bwnoteprobe{n}"
DOCX_NOTE_PROBE_ID_BASE = 2000000       # 판별용 책갈피 id 시작값. 목차 책갈피, 각주 책갈피 id와 겹치지 않는 범위
# 아래는 스크립트 작성 시점의 LibreOffice PDF 내보내기 옵션과 poppler 명령 이름. 책갈피를 PDF 목적지로 기록하고 목적지의 쪽을 조회.
# 설치된 버전에서 판별 생략 알림이 나오면 같은 기능의 옵션과 명령을 찾아 값만 교체
SOFFICE_PDF_EXPORT = "pdf:writer_pdf_Export"
SOFFICE_PDF_EXPORT_DESTS = 'pdf:writer_pdf_Export:{"ExportBookmarksToPDFDestination":{"type":"boolean","value":"true"}}'
# 홀수 쪽 구역 나눔(build --binding의 DOCX)으로 생긴 빈 쪽을 PDF에 포함하는 내보내기 옵션. 내보내기 옵션 묶음에 더함
SOFFICE_PDF_KEEP_BLANK = '"IsSkipEmptyPages":{"type":"boolean","value":"false"}'
PDF_DESTS_COMMAND = ("pdfinfo", "-dests")
PDF_TEXT_COMMAND = ("pdftotext",)   # PDF 글자를 쪽 구분 문자와 함께 출력하는 poppler 명령. 목차 쪽번호 방식이 HWPX 조회용 사본의 표식 글자를 찾는 데 사용
PDF_PAGE_SEPARATOR = "\f"           # PDF_TEXT_COMMAND 출력의 쪽 구분 문자
# 글꼴 표(fontTable) 기록값. Word는 문서 글꼴이 없는 환경에서 이 정보로 같은 계열의 대체 글꼴을 고른다
# 영문 이름에 Myeongjo가 있으면 roman(명조 계열), 그 외 swiss(고딕 계열)로 기록. 문자 집합은 한글(charset 81)
DOCX_FONT_ALT_NAMES = {"나눔고딕": "NanumGothic", "나눔바른고딕": "NanumBarunGothic"}

# ── 메시지 ─────────────────────────────────────────────────────────────────
MESSAGES = {
    "hitl_page_break": {
        "ko": "[쪽 나눔] 장과 절 {total}개 중 짧은 절 {short}개 (요소 {limit}개 미만): --page-break chapter|section|none 택일을 유저에게 질의",
        "en": "[page-break] {short} of {total} chapters/sections are short (fewer than {limit} elements): ask the user to choose --page-break chapter|section|none"},
    "lint_heading_skip": {
        "ko": "[헤더 건너뜀] '{text}' (#{prev} 다음에 #{cur})",
        "en": "[heading skip] '{text}' (#{cur} right after #{prev})"},
    "lint_square_alone": {
        "ko": "[□ 단독] '{text}' 아래에 ○ 또는 - 서술이 없음",
        "en": "[□ alone] '{text}' has no ○ or - statement under it"},
    "lint_empty_bullet": {
        "ko": "[빈 계위 줄] '{text}' 다음 줄이 계위 기호만 있고 내용이 없어 빈 기호 문단으로 조판됨. 내용을 채우거나 줄을 삭제",
        "en": "[empty level line] the line after '{text}' has only a level mark and no content, so it is typeset as an empty bullet paragraph. "
              "Fill in the content or delete the line"},
    "hitl_long_table": {
        "ko": "[장표] '{title}' {rows}행 표: 유저에게 --long-table engine|split 택일을 질의",
        "en": "[long table] '{title}' {rows}-row table: ask the user to choose --long-table engine|split"},
    "lint_no_caption": {
        "ko": "[표 캡션 없음] 표 앞 줄에 '<표> 제목' 형식 캡션 권장",
        "en": "[no table caption] add a '<표> title' caption line before the table"},
    "lint_footnote_undefined": {
        "ko": "[각주 정의 없음] [^{key}] 참조에 맞는 '[^{key}]: 내용' 정의가 없어 빈 각주로 출력",
        "en": "[footnote undefined] [^{key}] has no '[^{key}]: text' definition and prints as an empty footnote"},
    "lint_footnote_unused": {
        "ko": "[각주 참조 없음] '[^{key}]:' 정의를 참조하는 본문 문단이 없어 출력 안 됨",
        "en": "[footnote unused] no body paragraph references the '[^{key}]:' definition, so it is not printed"},
    "lint_source_no_para": {
        "ko": "[출처 줄 위치] '{text}' 앞에 같은 절의 본문 문단이 없어 ※ 주석 문단으로 출력. 근거 문단 바로 뒤에 둠",
        "en": "[source line position] '{text}' has no body paragraph before it in the same section and prints as a ※ note paragraph. Put it right after the paragraph it supports"},
    "lint_colwidth_alone": {
        "ko": "[열 폭 줄 위치] '{text}' 바로 뒤에 표가 없어 적용 안 됨. 캡션과 표 사이에 둠",
        "en": "[column width line] '{text}' is not followed by a table and is ignored. Put it between the caption and the table"},
    "lint_pagesplit_alone": {
        "ko": "[쪽 경계 줄 위치] '{text}' 바로 뒤에 표가 없어 적용 안 됨. 캡션과 표 사이에 둠",
        "en": "[page boundary line] '{text}' is not followed by a table and is ignored. Put it between the caption and the table"},
    "lint_pagesplit_value": {
        "ko": "[쪽 경계 값] '{text}'를 읽지 못함. 값은 '셀 단위 나눔', '나눔', '나누지 않음' 중 하나로 기재",
        "en": "[page boundary value] cannot read '{text}'. Write one of 'cell', 'line' and 'none'"},
    "lint_summary_title_alone": {
        "ko": "[요약 상자 제목 위치] '{text}' 바로 뒤에 요약 줄이 없어 적용 안 됨. 요약 상자의 첫 요약 줄 바로 앞에 둠",
        "en": "[summary box title position] '{text}' has no summary line right after it and is ignored. Put it right before the first summary line of a summary box"},
    "lint_summary_footnote": {
        "ko": "[요약 상자 각주] '{text}' 상자의 각주 인용 {n}건은 조판에서 제외. 출처는 요약 대상 본문의 근거 문단에 기재",
        "en": "[summary box footnote] {n} footnote reference(s) in the box '{text}' are left out of the typeset document. Put the source on the body paragraph the summary draws on"},
    "lint_fit_value": {
        "ko": "[조판 조정 값] '{text}'의 '{piece}'를 읽지 못함. 항목(장평, 자간, 줄 간격, 그림 크기)과 증감 값을 '장평 -3, 자간 -2' 형식으로 기재. "
              "한 줄로 입력은 '한 줄', '한 줄 3-6열', '한 줄 2-4행', '한 줄 출처' 형식으로 기재",
        "en": "[adjustment value] cannot read '{piece}' in '{text}'. Write an item (ratio, spacing, line, figure size) and a change, as in 'ratio -3, spacing -2'. "
              "Write the one-line item as 'one line', 'one line cols 3-6', 'one line rows 2-4' or 'one line source'"},
    "lint_fit_one_line_cols": {
        "ko": "[조판 조정 값] 표 '{title}'의 한 줄로 입력 열 번호({cols})가 표의 열 수({ncol})를 넘음. 열 번호는 1부터 {ncol}까지",
        "en": "[adjustment value] one-line column number(s) {cols} of table '{title}' exceed its {ncol} columns. Column numbers run from 1 to {ncol}"},
    "lint_fit_one_line_rows": {
        "ko": "[조판 조정 값] 표 '{title}'의 한 줄로 입력 행 번호({rows})가 표의 행 수({nrow})를 넘음. 행 번호는 머리글 행을 포함하여 1부터 {nrow}까지",
        "en": "[adjustment value] one-line row number(s) {rows} of table '{title}' exceed its {nrow} rows. Row numbers run from 1 to {nrow}, header rows included"},
    "lint_fit_figure_target": {
        "ko": "[조판 조정 값] '{text}'의 그림 크기 항목은 바로 다음 요소가 그림이 아니어서 적용되지 않음. 대상 그림 줄 바로 앞에 기재",
        "en": "[adjustment value] the figure size item of '{text}' has no effect because the next element is not a figure. Put the line right before the figure line"},
    "lint_image_text": {
        "ko": "[그림 표기] '{text}' 줄을 그림으로 읽지 못해 표기가 글자로 출력됨. 한 줄에 `![캡션](경로)` 하나만 기재. "
              "크기는 그림 앞의 `(조판 조정: 그림 크기 -10)` 형식의 줄로 지정하고 괄호가 든 파일 이름은 변경",
        "en": "[figure notation] the line '{text}' was not read as a figure, so the notation prints as text. Write one `![caption](path)` alone on its line. "
              "Set the size with a line such as `(조판 조정: 그림 크기 -10)` before the figure, and rename a file whose name has parentheses"},
    "lint_fit_no_begin": {
        "ko": "[조판 조정 구간] '{text}' 앞에 시작 줄이 없음",
        "en": "[adjustment range] '{text}' has no begin line before it"},
    "lint_fit_no_end": {
        "ko": "[조판 조정 구간] 끝 줄이 없어 시작 줄의 조정이 문서 끝까지 적용됨. 구간 뒤에 끝 줄 추가 필요",
        "en": "[adjustment range] no end line, so the begin line applies to the end of the document. Put an end line after the range"},
    "warn_colwidth_value": {
        "ko": "WARN: 표 '{title}' 열 폭 줄 '{spec}'이 양수 목록이 아니어서 자동 산정으로 조판",
        "en": "WARN: table '{title}' column width line '{spec}' is not a list of positive numbers; automatic sizing used"},
    "warn_colwidth_count": {
        "ko": "WARN: 표 '{title}' 열 폭 값 {n}개가 열 수 {ncol}개와 달라 자동 산정으로 조판",
        "en": "WARN: table '{title}' has {n} column width values for {ncol} columns; automatic sizing used"},
    "warn_colwidth_over": {
        "ko": "WARN: 표 '{title}' 열 폭 합계 {total}%가 {limit}%를 넘어 자동 산정으로 조판",
        "en": "WARN: table '{title}' column widths sum to {total}%, over {limit}%; automatic sizing used"},
    "warn_colwidth_nowrap": {
        "ko": "WARN: 표 '{title}' 열 폭 합계 {total}%가 줄바꿈 없는 폭 {nowrap}%를 {tol}%p 이상 넘음. 넘는 폭은 줄 수를 줄이지 않음. 결함 수정용 열 폭 줄이면 합계를 {nowrap}% 이하로 조정. 지정값으로 조판",
        "en": "WARN: table '{title}' column widths sum to {total}%, {tol} percentage points or more above the no-wrap width {nowrap}%. Width beyond it does not reduce line count. For a column width line that fixes a defect, lower the sum to {nowrap}% or less. Typeset with the given values"},
    "info_colwidth": {
        "ko": "INFO: 표 '{title}' ○ 계위 폭 대비 현재 폭 {cur}% (열별 {cur_cols}), 줄바꿈 없는 폭 {nowrap}% (열별 {nowrap_cols})",
        "en": "INFO: table '{title}' as % of the ○ level width: current {cur}% (columns {cur_cols}), no-wrap {nowrap}% (columns {nowrap_cols})"},
    "info_figure_size": {
        "ko": "INFO: [그림 크기] 그림 '{title}' 폭 {w}mm, 높이 {h}mm (기준 크기의 {pct}%{note}). 렌더 PNG에서 그림이 자연스러운지 확인",
        "en": "INFO: [figure size] figure '{title}' is {w}mm wide and {h}mm high ({pct}% of the base size{note}). Check in the rendered PNGs that the figure looks natural"},
    "figure_size_limited": {"ko": ", 지정한 {req}%를 허용 범위로 제한", "en": ", limited from the {req}% written"},
    "warn_image_missing": {"ko": "WARN: 이미지 없음 {path}", "en": "WARN: image not found {path}"},
    "err_no_hwpx": {
        "ko": f"ERROR: python-hwpx 또는 python-hwpx-automation 미설치 ({{err}}). `pip install {HWPX_PIP_SPEC}` 후 재실행",
        "en": f"ERROR: python-hwpx or python-hwpx-automation is not installed ({{err}}). Run `pip install {HWPX_PIP_SPEC}` and retry"},
    "err_hwpx_version": {
        "ko": f"ERROR: 설치된 python-hwpx {{found}}은 지원 범위 밖. `pip install {HWPX_PIP_SPEC}` 후 재실행",
        "en": f"ERROR: the installed python-hwpx {{found}} is outside the supported range. Run `pip install {HWPX_PIP_SPEC}` and retry"},
    "err_no_docx": {
        "ko": "ERROR: python-docx 미설치. `pip install -U python-docx` 후 재실행",
        "en": "ERROR: python-docx is not installed. Run `pip install -U python-docx` and retry"},
    "err_skeleton_zip": {
        "ko": "ERROR: 스켈레톤 zip 손상 항목 {item}. 양식 파일을 다시 확인",
        "en": "ERROR: skeleton zip has a corrupt entry {item}. Check the form file"},
    "err_skeleton_load": {
        "ko": "ERROR: 스켈레톤 로드 실패 ({err}). python-hwpx 버전 문제 가능성. `pip show python-hwpx` 확인 후 "
              f"`pip install {HWPX_VERIFIED_PIP_SPEC}`로 동작 확인 버전 재설치. "
              "이후에도 실패하면 이 스크립트의 실패 호출부를 수정 (python-hwpx API로 문서를 새로 조립하는 우회는 결함)",
        "en": "ERROR: failed to load the skeleton ({err}). Likely a python-hwpx version issue: check `pip show python-hwpx` "
              f"and reinstall the verified version with `pip install {HWPX_VERIFIED_PIP_SPEC}`. "
              "If it still fails, fix the failing call site in this script (assembling the document directly with the python-hwpx API is a defect)"},
    "err_missing_styles": {
        "ko": "ERROR: 스켈레톤에 없는 스타일 {names}: 프로파일 수정 또는 `skeleton` 명령으로 스타일 목록 확인",
        "en": "ERROR: styles missing from the skeleton {names}: fix the profile or list the styles with the `skeleton` command"},
    "err_no_skeleton": {"ko": "ERROR: 스켈레톤 없음 {path}", "en": "ERROR: skeleton not found {path}"},
    "warn_no_style": {
        "ko": "WARN: 프로파일에 '{role}' 스타일 없음 → 바탕글로 출력. 파생, 스켈레톤 추가, 기존 계위 흡수 중 유저 택일 필요",
        "en": "WARN: profile has no '{role}' style, using the body style. Ask the user to derive, add to the skeleton, or merge into an existing level"},
    "warn_no_toc_style": {
        "ko": "WARN: 프로파일에 목차 스타일(toc_chapter, toc_section)이 없어 --toc 생략",
        "en": "WARN: the profile has no TOC styles (toc_chapter, toc_section); --toc skipped"},
    "warn_hmerge_overlap": {
        "ko": "WARN: 표 {row}행 {c0}-{c1}열 가로 병합이 세로 병합과 겹쳐 생략",
        "en": "WARN: horizontal merge at row {row}, columns {c0}-{c1} overlaps a vertical merge; skipped"},
    "info_column_merged": {
        "ko": "INFO: 표 '{title}'의 {cols}번째 열은 모든 행에서 왼쪽 칸에 병합됨. 해당 열의 폭을 왼쪽 열에 합쳐 조판",
        "en": "INFO: column(s) {cols} of table '{title}' are merged into the left cell in every row. Typeset with their widths added to the left column"},
    "err_image_ref": {
        "ko": "ERROR: 그림 바이너리 참조 누락 ({path}). python-hwpx media.add_image 반환값 확인 필요",
        "en": "ERROR: picture binary reference missing ({path}). Check the python-hwpx media.add_image return value"},
    "warn_schema": {"ko": "WARN: 스키마 검증 이슈 {n}건", "en": "WARN: {n} schema validation issues"},
    "manifest_fixed": {
        "ko": "이미지 매니페스트 누락 {n}건 등록",
        "en": "Registered {n} image(s) missing from the manifest"},
    "toc_no_numbers": {
        "ko": "목차 항목 {n}건 ({fmt}, 쪽번호 없음)", "en": "{n} TOC entries ({fmt}, no page numbers)"},
    "toc_hwpx": {
        "ko": "목차 항목 {n}건, 책갈피와 쪽 참조 {refs}건 (hwpx). 쪽번호는 자리 표시 값 '{mark}'이며 한/글이 문서를 불러올 때 실제 쪽으로 계산",
        "en": "{n} TOC entries, {refs} bookmarks and page references (hwpx). Page numbers hold the placeholder '{mark}'; Hangul computes the real pages when it loads the document"},
    "toc_docx": {
        "ko": "목차 항목 {n}건, 책갈피와 쪽 참조 {refs}건 (docx). 쪽번호는 자리 표시 값 '{mark}'이며 Word에서 Ctrl+A 후 F9로 실제 쪽을 계산",
        "en": "{n} TOC entries, {refs} bookmarks and page references (docx). Page numbers hold the placeholder '{mark}'; Word computes the real pages with Ctrl+A then F9"},
    "toc_renderer": {
        "ko": "목차 항목 {n}건, 렌더러 쪽번호 {n}건 ({fmt}, {renderer}). 쪽번호는 일반 글자이며 한/글과 Word가 다시 계산하지 않음",
        "en": "{n} TOC entries, {n} renderer page numbers ({fmt}, {renderer}). The page numbers are plain text; Hangul and Word do not recalculate them"},
    "err_toc_pages_alone": {
        "ko": "ERROR: --toc-pages rhwp|soffice는 --toc, --page-number와 함께 지정",
        "en": "ERROR: pass --toc-pages rhwp|soffice together with --toc and --page-number"},
    "info_toc_pages_fallback": {
        "ko": "INFO: [목차 쪽번호 방식] {fmt}의 쪽을 조회하지 못해 책갈피 방식으로 조판 ({why})",
        "en": "INFO: [TOC page number method] the pages of the {fmt} could not be read, so the document is typeset with the bookmark method ({why})"},
    "why_no_hwpx_marks": {
        "ko": "LibreOffice(H2Orestart)와 poppler의 표식 쪽 조회 불가",
        "en": "LibreOffice (H2Orestart) and poppler could not report the marker pages"},
    "why_toc_pages_missing": {
        "ko": "쪽을 찾지 못한 항목 {n}건: {items}", "en": "{n} entries without a page: {items}"},
    "err_toc_scope": {
        "ko": "ERROR: {option}에 쓸 수 없는 항목 {items}. 쓸 수 있는 항목: {allowed}",
        "en": "ERROR: {option} does not accept {items}. Allowed items: {allowed}"},
    "err_toc_scope_alone": {
        "ko": "ERROR: --toc-scope는 --toc와 함께 지정", "en": "ERROR: pass --toc-scope together with --toc"},
    "err_header_align": {
        "ko": "ERROR: --header의 align에 쓸 수 없는 값 '{value}'. 쓸 수 있는 값: {allowed}",
        "en": "ERROR: align in --header does not accept '{value}'. Allowed values: {allowed}"},
    "static_state_updated": {"ko": "갱신됨", "en": "updated"},
    "static_state_placeholder": {"ko": "자리 표시 값", "en": "placeholder"},
    "static_counts": {"ko": "항목 종류별 건수: {counts}", "en": "Items by kind: {counts}"},
    "static_need_scope": {
        "ko": "정적화할 범위를 --scope로 지정 (쉼표 구분 또는 {all}). 파일은 바꾸지 않음",
        "en": "Pass the scope to make static with --scope (comma-separated or {all}). The file is unchanged"},
    "err_static_no_refs": {
        "ko": "ERROR: 쪽 참조가 가리키는 책갈피 없음 (목차 쪽번호를 넣지 않았거나 이미 정적화한 파일)",
        "en": "ERROR: no bookmark is targeted by a page reference (no TOC page numbers, or the file is already static)"},
    "warn_static_skipped_hwpx": {
        "ko": "WARN: 쪽번호를 갱신하지 않은 {n}건은 정적화하지 않음. 한/글에서 열어 저장한 파일을 다시 제출: {items}",
        "en": "WARN: {n} items whose page numbers were not updated are left as they are. Open the file in Hangul, save it and submit it again: {items}"},
    "warn_static_skipped_docx": {
        "ko": "WARN: 쪽번호를 갱신하지 않은 {n}건은 정적화하지 않음. Word에서 Ctrl+A 후 F9로 갱신하여 저장한 파일을 다시 제출: {items}",
        "en": "WARN: {n} items whose page numbers were not updated are left as they are. Update them in Word with Ctrl+A then F9, save and submit the file again: {items}"},
    "static_none": {
        "ko": "정적화한 항목 없음. 파일은 바꾸지 않음", "en": "Nothing was made static. The file is unchanged"},
    "err_static_same_path": {
        "ko": "ERROR: 제출 파일과 같은 경로에는 쓰지 않음. -o로 다른 경로 지정",
        "en": "ERROR: the output must not overwrite the submitted file. Pass another path with -o"},
    "static_ok": {
        "ko": "OK: {out} (정적화 {done}건, 건너뜀 {skipped}건, 책갈피와 쪽 참조 유지 {kept}건)",
        "en": "OK: {out} ({done} made static, {skipped} skipped, {kept} bookmarks and page references kept)"},
    "build_ok": {"ko": "OK: {out} (요소 {n}, 각주 {fn}{notes})", "en": "OK: {out} ({n} elements, {fn} footnotes{notes})"},
    "part_list_head": {
        "ko": "구간 {n}개 (쪽 나눔 {page_break}). 구간은 새 쪽에서 시작하는 단위이며 번호를 --part N 또는 --part N-M으로 지정",
        "en": "{n} parts (page break {page_break}). A part starts on a new page; pass its number as --part N or --part N-M"},
    "part_list_row": {"ko": "  {no:>3}  요소 {count:>4}  {title}", "en": "  {no:>3}  {count:>4} elements  {title}"},
    "part_built": {
        "ko": "구간 조판: {total}개 구간 중 {spec} ({title}). {pages}. 표지와 목차는 생략, 각주 번호는 {note}부터, 쪽번호와 캡션 번호는 이 파일 안에서 계산",
        "en": "Part build: {spec} of {total} parts ({title}). {pages}. The cover and the table of contents are left out; "
              "footnote numbers start at {note}; page and caption numbers are counted within this file"},
    "part_pages_both": {"ko": "첫 쪽과 마지막 쪽은 안내 쪽이며 검수 대상은 그 사이의 쪽",
                        "en": "The first and the last page are guide pages; review the pages between them"},
    "part_pages_lead": {"ko": "첫 쪽은 안내 쪽이며 검수 대상은 2쪽부터", "en": "The first page is a guide page; review from page 2"},
    "part_pages_trail": {"ko": "마지막 쪽은 안내 쪽이며 검수 대상은 그 앞 쪽까지", "en": "The last page is a guide page; review up to the page before it"},
    "part_pages_none": {"ko": "안내 쪽 없음", "en": "No guide pages"},
    "part_lead": {
        "ko": "[구간 조판] {total}개 구간 중 {spec}. 이 쪽은 구간 앞에 두는 안내 쪽이며 구간은 다음 쪽에서 시작",
        "en": "[Part build] {spec} of {total} parts. This guide page comes before the part; the part starts on the next page"},
    "part_trail": {
        "ko": "[구간 조판] {total}개 구간 중 {spec}의 끝. 이 쪽은 구간 뒤에 두는 안내 쪽",
        "en": "[Part build] End of {spec} of {total} parts. This guide page comes after the part"},
    "err_part_spec": {
        "ko": "ERROR: --part에 쓸 수 없는 값 '{value}'. 쓸 수 있는 값: list, N, N-M (N과 M은 1부터 {total}까지의 구간 번호)",
        "en": "ERROR: --part does not accept '{value}'. Allowed values: list, N, N-M (N and M are part numbers from 1 to {total})"},
    "build_notes_merged": {"ko": ", 각주 통합 {merged}건", "en": ", {merged} merged footnote references"},
    "build_summary_boxes": {"ko": ", 요약 상자 {n}개", "en": ", {n} summary boxes"},
    "build_one_line": {"ko": ", 한 줄로 입력 {n}건", "en": ", {n} one-line settings"},
    "warn_one_line_para": {
        "ko": "WARN: [한 줄로 입력] '{text}' 추정 {item} {value}% (알림 기준 {limit}% 미만). 압축 폭이 크므로 렌더 PNG에서 글자의 겹침과 폭을 확인하고 "
              "압축이 부자연스러우면 줄 정리에서 고른 단계의 수단으로 대체 (references/layout.md 조판 조정 절)",
        "en": "WARN: [one line] '{text}' needs an estimated {item} of {value}% (below the notice threshold of {limit}%). The squeeze is large, "
              "so check the render PNG for overlapping or narrow glyphs and switch to the means of the level chosen for line tidying when the squeeze looks unnatural "
              "(Typesetting adjustment section of references/layout.md)"},
    "warn_one_line_table": {
        "ko": "WARN: [한 줄로 입력] 표 '{title}'의 칸 {n}개가 알림 기준 {limit}% 미만의 {item} 필요 (최저 추정 {item} {value}%, '{text}'). 압축 폭이 크므로 "
              "렌더 PNG에서 글자의 겹침과 폭을 확인하고 압축이 부자연스러우면 줄 정리에서 고른 단계의 수단이나 열 폭 조정으로 대체 (references/layout.md 조판 조정 절)",
        "en": "WARN: [one line] {n} cell(s) of table '{title}' need a {item} below the notice threshold of {limit}% (lowest estimate {value}%, '{text}'). "
              "The squeeze is large, so check the render PNG for overlapping or narrow glyphs and switch to the means of the level chosen for line tidying or a column width change "
              "when the squeeze looks unnatural (Typesetting adjustment section of references/layout.md)"},
    "one_line_item_spacing": {"ko": "자간", "en": "letter spacing"},
    "one_line_item_ratio": {"ko": "장평", "en": "character width"},
    "info_break_options_user_form": {
        "ko": "INFO: [문단 나눔 설정] 유저 양식은 양식 스타일의 설정을 유지하므로 --keep-next와 --widow-orphan을 적용하지 않음",
        "en": "INFO: [paragraph break settings] a user form keeps the settings of its own styles, so --keep-next and --widow-orphan are not applied"},
    "build_notes_dropped": {"ko": ", 쪽 중복 각주 정리 {dropped}건", "en": ", {dropped} same-page duplicate footnotes removed"},
    "err_note_repeat_alone": {
        "ko": "ERROR: --footnote-repeat는 --footnote-merge와 함께 지정",
        "en": "ERROR: pass --footnote-repeat together with --footnote-merge"},
    "info_page_dedupe_kept": {
        "ko": "INFO: [쪽 중복 각주 정리] 각주 {n}건은 정리할 때마다 남긴 각주와 다른 쪽으로 옮겨져 유지",
        "en": "INFO: [same-page footnote cleanup] {n} footnotes were kept because each cleanup moved them to a different page from the remaining footnote"},
    "info_page_dedupe_no_pages": {
        "ko": "INFO: [쪽 중복 각주 정리] 쪽 배치를 판별하지 못해 정리 생략 ({why}). 중복 각주는 그대로 조판",
        "en": "INFO: [same-page footnote cleanup] skipped because the page layout could not be read ({why}). Duplicate footnotes are typeset as they are"},
    "info_page_dedupe_unsettled": {
        "ko": "INFO: [쪽 중복 각주 정리] 조판과 쪽 판별을 {n}회 반복해도 정리 대상이 정해지지 않아 정리 생략. 중복 각주는 그대로 조판",
        "en": "INFO: [same-page footnote cleanup] skipped because the targets did not settle after {n} rounds of typesetting and page reading. Duplicate footnotes are typeset as they are"},
    "err_binding_page_break": {
        "ko": "ERROR: --binding은 장이 새 쪽에서 시작하는 문서에 적용. --page-break chapter 또는 section과 함께 지정",
        "en": "ERROR: --binding applies to documents whose chapters start on a new page; pass it with --page-break chapter or section"},
    "info_binding_no_pages": {
        "ko": "INFO: [제본용 쪽 맞춤] hwpx의 쪽 배치를 조회하지 못해 표지 뒤의 빈 쪽만 삽입 ({why}). "
              "본문 앞과 장 앞의 빈 쪽은 한/글에서 쪽 수를 확인하여 추가",
        "en": "INFO: [binding page alignment] the page layout of the hwpx could not be read, so only the blank page after the cover "
              "is inserted ({why}). Add the blank pages before the body and before chapters in Hangul after checking the page count"},
    "binding_hwpx": {
        "ko": "제본용 쪽 맞춤 (hwpx): 빈 쪽 {blanks}쪽 삽입. 본문과 새 쪽에서 시작하는 장 {chapters}개가 홀수 쪽에서 시작 (rhwp 쪽 배치 기준). "
              "한/글의 쪽 배치가 다른 문서는 한/글에서 빈 쪽을 추가하거나 삭제",
        "en": "Binding page alignment (hwpx): {blanks} blank pages inserted. The body and the {chapters} chapters that start on a new page "
              "begin on odd pages (by the rhwp page layout). Where Hangul lays out pages differently, add or delete blank pages in Hangul"},
    "warn_binding_hwpx": {
        "ko": "WARN: [제본용 쪽 맞춤] 빈 쪽 {blanks}쪽을 삽입한 hwpx에서 홀수 쪽 시작을 확인하지 못한 자리 {even}건. "
              "렌더링 PNG에서 본문과 장의 첫 쪽을 확인",
        "en": "WARN: [binding page alignment] after inserting {blanks} blank pages into the hwpx, {even} starts could not be confirmed on odd pages. "
              "Check the first page of the body and of each chapter in the rendered PNGs"},
    "binding_docx": {
        "ko": "제본용 쪽 맞춤 (docx): 홀수 쪽 구역 나눔 {sections}개 적용. 빈 쪽은 Word가 인쇄와 PDF 저장에서 삽입하며 편집 화면에는 표시되지 않음",
        "en": "Binding page alignment (docx): {sections} odd-page section breaks applied. Word inserts the blank pages when printing and saving as PDF; "
              "the editing view does not show them"},
    "why_no_rhwp_pages": {
        "ko": "rhwp {cmd} 명령의 쪽 배치 출력 없음", "en": "no page layout output from rhwp {cmd}"},
    "why_no_docx_pages": {
        "ko": "LibreOffice와 poppler의 책갈피 쪽 조회 불가", "en": "LibreOffice and poppler could not report the bookmark pages"},
    "err_docx_builtin_only": {
        "ko": "ERROR: DOCX는 내장 양식(chapter, flat)만 지원. 유저 HWPX 양식은 HWPX 산출에만 사용",
        "en": "ERROR: DOCX supports the built-in forms (chapter, flat) only. User HWPX forms apply to HWPX output"},
    "err_format": {
        "ko": "ERROR: 산출 파일 확장자는 .hwpx 또는 .docx",
        "en": "ERROR: the output file extension must be .hwpx or .docx"},
    "err_no_input": {"ko": "ERROR: 입력 파일 없음: {path}", "en": "ERROR: input file not found: {path}"},
    "skeleton_ok": {
        "ko": "OK: {out} ({size} bytes, 구역 {sec})", "en": "OK: {out} ({size} bytes, section {sec})"},
    "skeleton_styles": {"ko": "스타일: {names}", "en": "Styles: {names}"},
    "skeleton_bullets": {"ko": "글머리: {bullets}", "en": "Bullets: {bullets}"},
    "skeleton_profile": {
        "ko": "프로파일 초안: {path}: null 항목은 스타일명을 직접 지정한 뒤 build --profile 로 전달",
        "en": "Profile draft: {path}: fill the null entries with style names, then pass it to build --profile"},
    "builtin_ok": {"ko": "OK: 내장 양식 {form} → {out}", "en": "OK: built-in form {form} -> {out}"},
    "export_ok": {"ko": "OK: {out} ({n}자{extra})", "en": "OK: {out} ({n} chars{extra})"},
    "export_hier": {"ko": ", 계위 복원", "en": ", levels restored"},
    "fill_cells": {"ko": "표 셀: 적용 {ok} 실패 {fail}", "en": "Table cells: applied {ok}, failed {fail}"},
    "fill_cell_failed": {"ko": "  실패: {path} ({reason})", "en": "  failed: {path} ({reason})"},
    "fill_ok": {"ko": "OK: 텍스트 치환 {n}건 → {out}", "en": "OK: {n} text replacements -> {out}"},
    "err_memo_format": {"ko": "ERROR: memo는 HWPX 전용 ({path})", "en": "ERROR: memo is HWPX only ({path})"},
    "err_memo_spec": {"ko": "ERROR: 메모 JSON 오류: {err}", "en": "ERROR: memo JSON error: {err}"},
    "memo_where_body": {"ko": "본문", "en": "body"},
    "memo_where_cell": {"ko": "표 셀 {row}행 {col}열", "en": "table cell row {row} col {col}"},
    "memo_added": {"ko": "메모 {i}: 추가 [{where}] {para} ← {text}", "en": "memo {i}: added [{where}] {para} <- {text}"},
    "memo_exists": {
        "ko": "메모 {i}: 건너뜀 (같은 문단에 같은 내용의 메모가 있음) [{where}] {para}",
        "en": "memo {i}: skipped (the paragraph already has a memo with the same text) [{where}] {para}"},
    "err_memo_not_found": {
        "ko": "ERROR: 메모 {i}: '{at}' 문구가 든 본문 문단이나 표 셀이 없음",
        "en": "ERROR: memo {i}: no body paragraph or table cell holds the phrase '{at}'"},
    "err_memo_elsewhere": {
        "ko": "ERROR: 메모 {i}: '{at}' 문구가 메모 대상 밖의 자리({places})에만 있음. 메모 대상은 본문 문단과 표 셀",
        "en": "ERROR: memo {i}: the phrase '{at}' is only in places outside the memo targets ({places}). "
              "Memo targets are body paragraphs and table cells"},
    "err_memo_ambiguous": {
        "ko": "ERROR: 메모 {i}: '{at}' 문구가 든 문단이 {n}개. at 문구를 한 문단에만 나오는 문구로 바꾸거나 nth에 아래 순번을 지정",
        "en": "ERROR: memo {i}: {n} paragraphs hold the phrase '{at}'. Change at to a phrase found in one paragraph only, "
              "or set nth to one of the numbers below"},
    "err_memo_nth_range": {
        "ko": "ERROR: 메모 {i}: '{at}' 문구가 든 문단은 {n}개이며 nth {nth}에 해당하는 문단이 없음",
        "en": "ERROR: memo {i}: nth {nth} is beyond the {n} paragraphs that hold the phrase '{at}'"},
    "memo_candidate": {"ko": "    {k}. [{where}] {para}", "en": "    {k}. [{where}] {para}"},
    "err_memo_refused": {
        "ko": "ERROR: 메모 {i}: python-hwpx가 메모 삽입을 거부 ({detail}). match는 문단 안에서 글자 모양이 같은 한 구간에 든 글자로 지정",
        "en": "ERROR: memo {i}: python-hwpx refused the memo ({detail}). Set match to characters that lie within one stretch "
              "of the same character shape in the paragraph"},
    "err_memo_unsaved": {
        "ko": "ERROR: 메모를 삽입하지 못한 항목 {n}건. 파일은 바꾸지 않음. 메모 JSON을 고친 뒤 재실행",
        "en": "ERROR: {n} entries could not be attached. The file is unchanged. Fix the memo JSON and run again"},
    "err_memo_verify": {
        "ko": "ERROR: 저장한 파일의 메모 {found}건이 기대한 {expected}건과 다름 ({out})",
        "en": "ERROR: the saved file holds {found} memos, not the expected {expected} ({out})"},
    "memo_list_head": {"ko": "문서의 메모 {n}건", "en": "Memos in the document: {n}"},
    "memo_list_line": {"ko": "  {k}. {para} ← {text}{author}", "en": "  {k}. {para} <- {text}{author}"},
    "memo_list_author": {"ko": " (작성자 {author})", "en": " (author {author})"},
    "memo_list_unanchored": {"ko": "(문단에 연결되지 않은 메모)", "en": "(memo not anchored to a paragraph)"},
    "memo_unchanged": {"ko": "추가한 메모 없음. 파일은 바꾸지 않음", "en": "No memo added. The file is unchanged"},
    "memo_ok": {
        "ko": "OK: 메모 추가 {added}건, 건너뜀 {skipped}건 → {out}",
        "en": "OK: {added} memos added, {skipped} skipped -> {out}"},
    "err_no_rhwp": {
        "ko": "ERROR: rhwp 미확보: references/renderers.md 절차로 확보 후 --rhwp 경로 지정 또는 scripts/rhwp/ 에 배치",
        "en": "ERROR: rhwp not available: obtain it per references/renderers.md, then pass --rhwp or place it in scripts/rhwp/"},
    "err_rhwp_command": {
        "ko": "ERROR: 이 rhwp 버전에 {cmd} 명령이 없음: `rhwp --help`에서 같은 기능의 명령을 찾아 config.py의 값을 교체 "
              "(인자 형식이 다르면 render.py의 호출부도 수정)",
        "en": "ERROR: this rhwp version has no {cmd} command: find the command with the same function in `rhwp --help` "
              "and replace the value in config.py (update the call in render.py if the arguments differ)"},
    "err_rhwp_failed": {
        "ko": "ERROR: rhwp 변환 실패 (문서 결함 신호일 수 있음): {detail}",
        "en": "ERROR: rhwp conversion failed (may signal a document defect): {detail}"},
    "err_rhwp_png_failed": {
        "ko": "ERROR: rhwp 쪽 PNG 출력 실패: 쪽 PNG 출력 기능 없이 빌드된 실행 파일일 수 있음. "
              "references/renderers.md의 PNG 모드 절에 따라 해당 기능을 갖춘 실행 파일을 확보: {detail}",
        "en": "ERROR: rhwp page PNG output failed: the executable may be built without the page PNG output feature. "
              "Obtain an executable that has the feature per the PNG mode section of references/renderers.md: {detail}"},
    "err_no_pillow": {
        "ko": "ERROR: pillow 미설치: PNG 모드의 PDF 구성에 필요. SKILL.md 준비 절의 의존성 설치 후 재실행",
        "en": "ERROR: pillow is not installed: PNG mode needs it to build the PDF. Install the dependencies in the SKILL.md Preparation section and retry"},
    "warn_png_mode_engine": {
        "ko": "WARN: PNG 모드는 HWPX의 rhwp 경로에만 적용. {engine} 경로는 PDF 출력 명령으로 렌더",
        "en": "WARN: PNG mode applies only to the rhwp route of HWPX. The {engine} route renders with the PDF output command"},
    "err_no_soffice": {
        "ko": "ERROR: LibreOffice 미확보: references/renderers.md의 설치 절차 참조",
        "en": "ERROR: LibreOffice not available: see the install steps in references/renderers.md"},
    "err_soffice_failed": {
        "ko": "ERROR: LibreOffice 변환 실패: H2Orestart 확장 미설치(HWPX)이거나 문서 결함(요소 순서, 참조 ID) 신호: {detail}",
        "en": "ERROR: LibreOffice conversion failed: H2Orestart extension missing (HWPX) or a document defect (element order, reference IDs): {detail}"},
    "err_no_renderer": {
        "ko": "ERROR: 렌더러 없음: rhwp 또는 LibreOffice(+H2Orestart) 확보 후 재실행 (references/renderers.md)",
        "en": "ERROR: no renderer: obtain rhwp or LibreOffice (+H2Orestart) and retry (references/renderers.md)"},
    "render_ok": {"ko": "OK[{engine}]: {pdf} → {outdir}/ ({n}쪽)", "en": "OK[{engine}]: {pdf} -> {outdir}/ ({n} pages)"},
    "info_part_review": {
        "ko": "INFO: [대형 문서] 렌더 {n}쪽이 구간 검수의 기준 {limit}쪽을 넘음. 쪽 PNG를 열람하기 전에 references/segment-review.md를 읽고 구간 검수로 진행 "
              "(구간 검수를 이미 적용 중이면 그 절차의 현재 단계를 계속 수행)",
        "en": "INFO: [Large document] The render has {n} pages, more than the part review threshold of {limit}. Read references/segment-review.md "
              "before opening the page PNGs and go on with the part review (when the part review is already in progress, continue its current step)"},
    "render_pdf_only": {
        "ko": "OK[{engine}]: {pdf} (pdftoppm 부재로 PNG 생략)", "en": "OK[{engine}]: {pdf} (pdftoppm missing, PNG skipped)"},
    "check_images": {
        "ko": "이미지: BinData {files}, binItem {items}, 매니페스트 {manifest}, 본문 참조 {refs}",
        "en": "Images: BinData {files}, binItem {items}, manifest {manifest}, body references {refs}"},
    "check_schema": {"ko": "스키마 검증: 이슈 {n}건", "en": "Schema validation: {n} issues"},
    "check_manifest_missing": {"ko": "매니페스트 미등록 이미지: {items}", "en": "Images missing from the manifest: {items}"},
    "check_bin_missing": {"ko": "binItem에 대응하는 BinData 파일 없음: {items}", "en": "No BinData file for binItem: {items}"},
    "check_ref_missing": {"ko": "본문 참조에 대응하는 BinData 없음: {items}", "en": "No BinData for body reference: {items}"},
    "warn_verify_missing": {
        "ko": "WARN: rhwp {cmd} 명령이 이 버전에 없어 생략: `rhwp --help`에서 기대 조건 검증 기능의 명령을 찾아 config.py의 값을 교체",
        "en": "WARN: rhwp has no {cmd} command in this version; skipped. Find the expectation-check command in `rhwp --help` and update config.py"},
    "warn_table_break_head": {
        "ko": "WARN: 표 '{title}' {page}쪽에 본문 행 없이 머리글 행만 놓임(단위 행 포함). 머리글 행이 첫 본문 행과 같은 쪽에 놓이도록 조정 (references/layout.md 조판 조정 절의 셀 맞춤)",
        "en": "WARN: table '{title}' has only header rows (unit row included) and no body row on page {page}. Adjust the layout so that the header rows share a page with the first body row (cell fitting in the Typesetting adjustment section of references/layout.md)"},
    "warn_table_break_source": {
        "ko": "WARN: 표 '{title}' {page}쪽에 본문 행 없이 출처 행만 놓임(※ 주석 행 포함). 출처 행이 마지막 본문 행과 같은 쪽에 놓이도록 조정 (references/layout.md 조판 조정 절의 셀 맞춤)",
        "en": "WARN: table '{title}' has only source rows (※ note rows included) and no body row on page {page}. Adjust the layout so that the source rows share a page with the last body row (cell fitting in the Typesetting adjustment section of references/layout.md)"},
    "info_table_break_skipped": {
        "ko": "INFO: rhwp {cmd} 명령의 쪽 배치 출력을 읽지 못해 나뉜 표의 행 배치 점검 생략. 쪽 PNG에서 머리글 행만 놓인 쪽과 출처 행만 놓인 쪽을 확인",
        "en": "INFO: could not read the page layout output of rhwp {cmd}; the row placement check of split tables is skipped. Check the page PNGs for pages that hold only header rows or only source rows"},
    "warn_page_end_title": {
        "ko": "WARN: {page}쪽 끝에 {titles}만 놓이고 아래 내용이 다음 쪽에서 시작. 제목과 □가 아래 내용과 같은 쪽에 놓이도록 조정 (references/layout.md 쪽 채움 절)",
        "en": "WARN: page {page} ends with {titles} and the content below starts on the next page. Adjust the layout so that headings and □ lines share a page with the content below (Page fill section of references/layout.md)"},
    "info_page_end_title": {
        "ko": "INFO: {page}쪽 끝에 {titles}만 놓임(rhwp 근사 표시). 이 문단은 다음 문단과 같은 쪽에 두는 설정이 있어 한/글에서 아래 내용과 같은 쪽에 배치됨. "
              "원고 유지 (references/layout.md 쪽 채움 절)",
        "en": "INFO: page {page} ends with only {titles} (rhwp approximate display). These paragraphs have the keep-with-next setting, so Hangul places them "
              "on the same page as the content below. Keep the manuscript as it is (Page fill section of references/layout.md)"},
    "warn_page_end_title_unset": {
        "ko": "WARN: {page}쪽 끝에 {titles}만 놓이고 아래 내용이 다음 쪽에서 시작. 이 문단은 다음 문단과 같은 쪽에 두는 설정이 꺼져 있어 한/글에서도 쪽 끝에 남음. "
              "제목과 □가 아래 내용과 같은 쪽에 놓이도록 조정 (references/layout.md 쪽 채움 절)",
        "en": "WARN: page {page} ends with {titles} and the content below starts on the next page. The keep-with-next setting is off for these paragraphs, "
              "so Hangul also leaves them at the end of the page. Adjust the layout so that headings and □ lines share a page with the content below "
              "(Page fill section of references/layout.md)"},
    "info_widow_line": {
        "ko": "INFO: {page}쪽과 {next_page}쪽에 걸친 문단 '{text}'의 {side} 한 줄만 떨어져 놓임(rhwp 근사 표시). 이 문단은 외톨이줄 보호 설정이 있어 "
              "한/글에서 문단의 줄이 다음 쪽으로 옮겨지고 {page}쪽 아래에 빈 줄이 남음. 원고 유지 (references/layout.md 쪽 채움 절)",
        "en": "INFO: the paragraph '{text}' spans pages {page} and {next_page} with only its {side} line apart (rhwp approximate display). The paragraph has widow and orphan "
              "control, so Hangul moves lines of the paragraph to the next page and leaves blank lines at the bottom of page {page}. Keep the manuscript as it is "
              "(Page fill section of references/layout.md)"},
    "widow_side_first": {"ko": "첫", "en": "first"},
    "widow_side_last": {"ko": "마지막", "en": "last"},
    "info_page_end_title_skipped": {
        "ko": "INFO: rhwp {cmd} 명령의 쪽 배치 출력을 읽지 못해 쪽 끝 제목 점검 생략. 쪽 PNG에서 쪽 끝에 놓인 제목과 □를 확인",
        "en": "INFO: could not read the page layout output of rhwp {cmd}; the page-end heading check is skipped. Check the page PNGs for headings and □ lines placed at the end of a page"},
    "verify_result": {"ko": "rhwp verify: {verdict} {items}", "en": "rhwp verify: {verdict} {items}"},
    "verify_parse_fail": {"ko": "rhwp verify 출력 해석 실패: {out}", "en": "Could not parse rhwp verify output: {out}"},
    "docx_check_parts": {
        "ko": "DOCX 구성: 문단 {paras}, 표 {tables}, 그림 {images}, 각주 {notes}, 목차 쪽 참조 {toc}",
        "en": "DOCX parts: {paras} paragraphs, {tables} tables, {images} images, {notes} footnotes, TOC page references {toc}"},
    "docx2md_keys": {
        "ko": "키 = 스타일명|들여쓰기(pt*10)|자동번호|선두기호  →  건수, 표본. 대응 JSON 예: {{\"본문|0||□\": \"square\"}}",
        "en": "key = style|indent(pt*10)|autonumber|leading symbol  ->  count, sample. Mapping JSON example: {{\"Body|0||□\": \"square\"}}"},
    "docx2md_key_line": {"ko": "  {key!r}: {n}건  예) {sample}", "en": "  {key!r}: {n}  e.g. {sample}"},
    "docx2md_roles": {
        "ko": "역할: chapter section subsection ganada square circle dash dot note source skip",
        "en": "Roles: chapter section subsection ganada square circle dash dot note source skip"},
    "docx2md_ok": {
        "ko": "OK: {out} (문단 {paras}, 표 {tables}): 표 캡션 <표> 줄과 그림은 원고에서 보완",
        "en": "OK: {out} ({paras} paragraphs, {tables} tables): add <표> caption lines and figures in the manuscript"},
    "xlsx2md_wide": {
        "ko": "WARN: 시트 '{sheet}' 열 {n}개: 행열 전환 또는 표 분할을 유저에게 질의 (--allow-wide 로 그대로 진행)",
        "en": "WARN: sheet '{sheet}' has {n} columns: ask the user to transpose or split (--allow-wide to keep as is)"},
    "xlsx2md_ok": {
        "ko": "OK: {out} (시트 {n}): 캡션 제목, (단위: ) 줄, 자료: 줄은 원고에서 보완",
        "en": "OK: {out} ({n} sheets): add caption titles, (단위: ) lines and source lines in the manuscript"},
    "fonts_header": {
        "ko": "글꼴 | 설치 여부 | KS X 1001 한자 4,620자 | 렌더링 대체 글꼴 | 확보 경로",
        "en": "Font | installed | KS X 1001 Hanja (4,620) | rendering substitute | where to get it"},
    "fonts_row": {"ko": "{face} | {installed} | {hanja} | {sub} | {source}", "en": "{face} | {installed} | {hanja} | {sub} | {source}"},
    "fonts_hanja_yes": {"ko": "모두 있음", "en": "all present"},
    "fonts_hanja_no": {"ko": "빠짐 (한자가 다른 글꼴이나 빈칸으로 표시됨)", "en": "incomplete (Hanja appear in another font or as blanks)"},
    "src_nanum_auto": {
        "ko": "SIL OFL 1.1 무료 글꼴. 한자가 든 네이버 배포본은 공유마당 안심글꼴 또는 운영체제 패키지(fonts-nanum)로 설치. fonts --setup은 한자 없는 Google Fonts 배포본을 내려받음",
        "en": "free font under SIL OFL 1.1; install the NAVER release with Hanja from the Korea Copyright Commission safe-font service (공유마당 안심글꼴) or an OS package (fonts-nanum). fonts --setup downloads the Google Fonts release, which has no Hanja"},
    "src_nanum_manual": {
        "ko": "SIL OFL 1.1 무료 글꼴. 네이버 배포본을 공유마당 안심글꼴 또는 운영체제 패키지(fonts-nanum)로 설치. Google Fonts 저장소에 없어 fonts --setup이 내려받지 않음",
        "en": "free font under SIL OFL 1.1; install the NAVER release from the Korea Copyright Commission safe-font service (공유마당 안심글꼴) or an OS package (fonts-nanum). It is not in the Google Fonts repository, so fonts --setup does not download it"},
    "fonts_yes": {"ko": "설치됨", "en": "installed"},
    "fonts_no": {"ko": "없음", "en": "missing"},
    "fonts_download": {
        "ko": "내려받기: {name} (SIL Open Font License 1.1, {url})",
        "en": "Downloading: {name} (SIL Open Font License 1.1, {url})"},
    "fonts_download_fail": {
        "ko": "WARN: {name} 내려받기 실패 ({err}). 운영체제 패키지(예: fonts-nanum) 설치로 대체 가능",
        "en": "WARN: failed to download {name} ({err}). Installing an OS package (e.g. fonts-nanum) also works"},
    "fonts_config": {
        "ko": "OK: 대체 글꼴 규칙 {path} 기록 (LibreOffice 렌더링에 적용)",
        "en": "OK: wrote substitution rules to {path} (applies to LibreOffice rendering)"},
    "fonts_no_fc": {
        "ko": "WARN: fontconfig 없는 환경. 대체 글꼴 규칙 생략 (Windows와 macOS는 설치된 원래 글꼴 사용)",
        "en": "WARN: no fontconfig on this system; substitution rules skipped (Windows and macOS use the installed original fonts)"},
    "err_labels_read": {
        "ko": "ERROR: 라벨 파일을 읽지 못함 {path} ({err})",
        "en": "ERROR: cannot read the label file {path} ({err})"},
    "err_labels": {
        "ko": "ERROR: 라벨 파일 {path} 오류 {n}건: {items}. 키와 기본값은 references/layout.md의 라벨 절",
        "en": "ERROR: label file {path} has {n} problem(s): {items}. Keys and defaults are in the Labels section of references/layout.md"},
    "label_unknown": {"ko": "알 수 없는 키 {key}", "en": "unknown key {key}"},
    "label_type": {"ko": "{key} 값은 {kind}", "en": "{key} must be {kind}"},
    "label_kind_str": {"ko": "문자열", "en": "a string"},
    "label_kind_list": {"ko": "빈칸 아닌 문자열의 목록", "en": "a list of non-empty strings"},
    "label_kind_int": {"ko": "정수", "en": "an integer"},
    "label_kind_dict": {"ko": "객체", "en": "an object"},
    "label_format": {
        "ko": "{key} 형식 오류 ({err}). 쓸 수 있는 자리표시 {fields}",
        "en": "{key} is not a valid format ({err}); allowed placeholders {fields}"},
    "label_format_missing": {"ko": "{key}에 {field} 자리표시가 없음", "en": "{key} has no {field} placeholder"},
    "label_empty": {"ko": "{key} 값이 비어 있음", "en": "{key} is empty"},
    "label_seq": {
        "ko": "{key} 값 '{value}'은 Word SEQ 필드 이름으로 쓸 수 없음 (빈칸과 공백 불가). caption 아래 seq를 따로 지정",
        "en": "{key} value '{value}' cannot be a Word SEQ field name (no blanks or spaces); set seq under caption"},
}


# 한글과컴퓨터 공개 문서 이용 고지 (CLI 도움말과 소스 머리에 표기)
NOTICE = {
    "ko": ("본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.\n"
           "한/글, 한컴오피스, HWPX는 한글과컴퓨터의 상표이며 이 도구는 한글과컴퓨터와 제휴 관계가 없는 독립 도구임"),
    "en": ("본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.\n"
           "(This product was developed with reference to Hancom's published HWP document file (.hwp) specification.)\n"
           "Hangul, Hancom Office, and HWPX are trademarks of Hancom Inc. This tool is independent and not affiliated with Hancom Inc."),
}


def _version_numbers(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split("+")[0].split(".") if n.isdigit())


def hwpx_version_supported(version: str) -> bool:
    """python-hwpx 버전이 HWPX_VERSION_RANGE 안인지 확인. 번호를 읽을 수 없는 버전 문자열은 판별하지 않고 통과"""
    found = _version_numbers(version)
    low, high = (_version_numbers(v) for v in HWPX_VERSION_RANGE)
    return len(found) < 2 or low <= found < high


def msg(msg_key: str, /, **kw) -> str:
    entry = MESSAGES[msg_key]
    return (entry.get(LANG) or entry["ko"]).format(**kw)


# ── 라벨 ───────────────────────────────────────────────────────────────────
def label(key: str):
    """점으로 이은 키(예 'toc.title')의 현재 라벨 값"""
    node = LABELS
    for part in key.split("."):
        node = node[part]
    return node


def caption_marks(kind: str) -> tuple[str, str]:
    """캡션 번호 앞뒤 문자 ('<표 ', '> ')"""
    cap = label(f"caption.{CAPTION_KINDS[kind]}")
    return f"{cap['open']}{cap['label']} ", f"{cap['close']} "


def caption_seq(kind: str) -> str:
    """캡션 종류의 Word SEQ 필드 이름. seq 값이 없으면 캡션 라벨"""
    cap = label(f"caption.{CAPTION_KINDS[kind]}")
    return cap["seq"] or cap["label"]


def set_labels(path: str):
    """라벨 파일을 읽어 기본값 위에 병합. 알 수 없는 키와 잘못된 값은 문제 목록 전체를 출력하고 build를 중단"""
    global LABELS
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        sys.exit(msg("err_labels_read", path=path, err=ex))
    merged = copy.deepcopy(LABEL_DEFAULTS)
    problems = _merge_labels(merged, data, "")
    for key, (fields, required) in LABEL_FORMAT_FIELDS.items():
        fmt = merged[key.split(".")[0]][key.split(".")[1]]
        if fmt is None:
            continue
        try:
            fmt.format(**{f: 1 for f in fields})
        except (KeyError, IndexError, ValueError) as ex:
            problems.append(msg("label_format", key=key, err=ex, fields=" ".join(f"{{{f}}}" for f in fields)))
            continue
        if f"{{{required}}}" not in fmt:
            problems.append(msg("label_format_missing", key=key, field=f"{{{required}}}"))
    if not merged["letters"]["items"]:
        problems.append(msg("label_empty", key="letters.items"))
    for kind, cap in merged["caption"].items():
        seq = cap["seq"] or cap["label"]
        if not seq or any(ch.isspace() for ch in seq):
            problems.append(msg("label_seq", key=f"caption.{kind}." + ("seq" if cap["seq"] else "label"), value=seq))
    if problems:
        sys.exit(msg("err_labels", path=path, n=len(problems), items="; ".join(problems)))
    LABELS = merged


def _merge_labels(base: dict, over, prefix: str) -> list[str]:
    """over를 base에 제자리 병합. 목록(표기 토큰)은 덧붙이고 그 밖의 값은 교체. 발견한 문제 목록을 반환"""
    if not isinstance(over, dict):
        return [msg("label_type", key=prefix.rstrip(".") or "/", kind=msg("label_kind_dict"))]
    problems = []
    for k, v in over.items():
        key, cur = prefix + k, base.get(k)
        if k not in base:
            problems.append(msg("label_unknown", key=key))
        elif isinstance(cur, dict):
            problems += _merge_labels(cur, v, key + ".")
        elif isinstance(cur, list):
            if isinstance(v, list) and all(isinstance(t, str) and t.strip() for t in v):
                cur += [t for t in v if t not in cur]
            else:
                problems.append(msg("label_type", key=key, kind=msg("label_kind_list")))
        elif isinstance(cur, int) and not isinstance(cur, bool):
            if isinstance(v, int) and not isinstance(v, bool):
                base[k] = v
            else:
                problems.append(msg("label_type", key=key, kind=msg("label_kind_int")))
        elif isinstance(v, str):   # 문자열 값. 기본값이 None인 키(formats, seq)도 문자열을 받음
            base[k] = v
        else:
            problems.append(msg("label_type", key=key, kind=msg("label_kind_str")))
    return problems
