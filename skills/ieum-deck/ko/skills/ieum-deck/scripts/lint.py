#!/usr/bin/env python3
"""lint.py: storyboard.json 검사. FAIL 0건이 빌드 착수 조건.
사용: python3 lint.py <storyboard.json> [--layout 16:9|A4|10.83|4:3] [--ledger ledger.json] [--report out.json] [--allow-warn "유지 사유"]
검사 항목
- 스키마: id 고유, template 유효, 필수 필드, 사용자 지정 테마 색(meta.themeColors 의 base 와 색 키) 6자리 색상 코드, 줄바꿈 단위(meta.lineBreak: word | char), 각주 표기(meta.footnoteStyle: number | mark), ※ 표기 덱 출처의 ※ (meta.footnoteSourceMark: true | false), 슬라이드 주석 이어 쓰기(footnoteInline: true | false) (FAIL)
- 덱 라벨: meta.labels 의 템플릿 또는 블록 이름, 슬롯 이름, 값 형식(문자열, 정해진 길이의 목록, 객체 키), 언어 태그 형식, em dash (FAIL). 형식 문자열에 {n} 이나 {t} 가 빠지면 WARN. 기본값과 키 목록은 assets/labels.json
- 테마 색 글자 대비: 직접 지정한 색 키가 그 위에 얹는 글자색(흰색 또는 본문 글자색)과 대비 하한 미달 (WARN, 규칙은 limits.json THEME_TEXT)
- 회사 사실 정보: 확인 표기와 자리 표기 잔존 (WARN, meta.final 이면 FAIL), 사실 정보 슬라이드의 factSource 부재 (WARN)
- 목차 항목 수: contents 항목이 12개를 넘으면 FAIL (번호 표기 Ⅰ-Ⅹ, XI, XII 의 범위. 장을 병합하여 12개 이하로 구성)
- 글자 수: 헤드라인 1줄 상한 50자(초과 WARN)와 2줄 상한 100자(초과 FAIL), 마커 30, 잔존 슬롯 {{ }} 와 [확인]. 판형(--layout 또는 meta.layout)의 1줄 상한(limits.json HEADLINE_LINE_CHARS, 16:9 상한을 헤드라인 폭 비율로 환산)이 50자보다 작으면 1줄 상한은 그 값, 2줄 상한은 그 2배
  글자 수는 빌드와 같은 폭 모델(text_metrics.py: 나눔고딕 실측 폭, 한글과 라틴 문자 사이 간격)로 잰 폭을 한글 1자 폭으로 나눈 한글 환산 글자 수 (한글만 쓴 문구는 글자 수와 같고 영문과 공백은 폭만큼 적게 셈). 추출 슬라이드 슬롯 분량 비교도 같은 기준
- 문체: 헤드라인 문체(meta.headlineStyle: noun | polite), 본문 명사형(존댓말 종결 금지). 한글이 없는 헤드라인(영문 발표자료)은 문체 검사를 건너뜀
- 문장 규범: em dash, 대비 구문, 숫자 선언, 의미 공백, 과장, 메타 서술, 내부 어휘, 연결어 (FAIL) / 비선호 어휘 (WARN)
  출처 문자열(source, factSource)은 문헌 제목을 인용하므로 em dash 를 뺀 문장 규범, 비선호 어휘, 문체, RFP 워딩, 제도 워딩 검사에서 제외
  RFP 등록 명칭(meta.rfp.wording 의 standard)과 정확히 일치하는 구간은 가린 뒤 문장 규범과 비선호 어휘를 검사 (명칭 밖 어휘는 기존 기준 적용)
- RFP 워딩: meta.rfp.wording[{standard, variants[]}] 변형 출현 FAIL
- 배점 귀속: meta.rfp.evalItems[{id, name, score, quantitative}] 비정량 전건 귀속 FAIL, 비중 편차 WARN
- 적용 범위: meta.kind 가 proposal 계열이거나 meta.rfp 가 있으면 제안 검사 전부 적용. 일반 기획 PPT 는 RFP·배점 검사를 건너뜀
- 모듈 미사용: meta.structure 가 plan 또는 sections 이면 모듈 개요와 Task 검사를 건너뛰고 RFP 항목 전수 대응만 검사
- Task 전수: meta.rfp.tasks 와 meta.rfp.moduleTasks 존재, RFP 과업 전건이 moduleTasks 에 배치, Task 전건이 슬라이드 1장 이상에 출현, 모듈마다 개요 슬라이드 1장과 Task 전건 표기 (FAIL). 모듈별 슬라이드 수와 Task 축약률 (WARN)
- Task 연번 결번: 모듈 안에서 슬라이드가 없는 Task 번호를 지목 (FAIL)
- 모듈 개요: 모듈당 고유 1장 (없거나 2장 이상이면 FAIL)
- Task 묶음: 한 슬라이드에 Task 5건 이상이면 FAIL, 3-4건이면 WARN
- 수행조직도(org)와 투입인력표(staff_card, 투입인력 표): 한쪽만 있으면 FAIL, 양방향 인력 일치, 모듈 상자 수와 설계 모듈 수 일치 (FAIL)
- 섹션대장 일치: ledger.slides[].id 와 storyboard 슬라이드 id 의 목록과 순서 일치 (FAIL). 나머지 필드는 대조하지 않음
- 제도 워딩: meta.track (rnd | mgmt | general) 과 다른 열의 용어 출현 WARN. 비R&D 에서 methods 예시 모듈명 문자 일치 WARN
- 번호와 기호 중복: section 이 secNo 를 반복하거나 불릿 슬롯 항목이 기호로 시작하면 WARN
- 추출 슬라이드 치환 분량: 빌더가 글꼴을 본문 하한(11pt)까지 줄이고 간격을 조정한 뒤에도 치환 문구가 상자를 넘치면 WARN (meta.ownDeck 등록 시. 상자 여백, 아이콘 겹침, 판형 배율을 반영한 줄 수와 높이)
- 배경과 목적 근거: 근거 항목에 줄바꿈이 있으면 WARN (근거는 note 슬롯으로 옮겨 ※ 를 붙임)
- 배경과 목적 분량: 리드 4개 초과이거나 리드와 근거 합계 12개 초과면 WARN
- 표 빈 셀: 앞쪽 분류 열에 빈 셀이 2개 이상이고 merged 지정이 없으면 WARN
- 접두 중복: steps title 에 STEP 접두, process 모듈명에 M/Module 접두가 있으면 WARN
- 번호 표기: 번호 뒤에 공백이 없으면 WARN ("1.목차" → "1. 목차"), secNo 에 마침표가 없으면 WARN
- 주석 표기: 본문 항목이 ※ 나 "출처:", "자료:", "Source:", "Note:" (meta.labels.notation.source 로 추가한 토큰 포함) 로 시작하면 WARN (note 계열 슬롯과 source 의 ※ 는 빌드가 붙이므로 검사하지 않음. 슬라이드 footnoteLabel 과 sourceLabel 은 meta.labels.common 과 같은 라벨 설정값이므로 검사하지 않음)
- 강조 지정: 헤드라인 키워드 강조(meta.headlineAccent: true | false)와 차트 강조 방식(meta.chartEmphasis: off | tone | contrast)의 값 형식 (FAIL). 빌드가 조판하지 않는 accent(강조를 켜지 않은 덱, 헤드라인에 없는 어구)와 highlight(단일 계열 막대 차트가 아닌 차트, 범위 밖 순번) (WARN)
- 출처 표시 위치: meta.sourcePlacement(bottom | element | elementInline)의 값 형식, 빌드가 조판하지 않는 자리에 쓴 source (FAIL). 요소 아래 표시 덱에서 한 슬라이드에 두 번 이상 쓴 같은 출처 (WARN). 요소 아래 표시 덱에서 하단 출처가 있는 슬라이드 목록은 INFO (검사 결과에 넣지 않음)
- 주석 이어 쓰기: footnoteInline 을 쓴 슬라이드 목록을 INFO 로 출력 (검사 결과에 넣지 않음. 사용자 확인용 보고)
- 주석 위첨자: meta.footnoteRef 의 값 형식, ※ 표기 덱의 footnoteRef true, 주석 위첨자 덱에서 대응하는 주석 항목이 없는 [^N] (FAIL). 본문 위첨자가 없는 주석 항목, 헤드라인과 절 제목과 출처 행과 주석 항목과 차트의 범주와 계열 이름에 쓴 [^N], 2항목 이상의 상자 아래 주석(note), roadmap 의 note 슬롯 (WARN). 주석 위첨자 덱이 아닌 덱의 [^N] 건수는 INFO (조판되지 않음)
- 대응 표기: meta.trace 의 kind 와 doc, 계획서 덱 등재 항목의 pages, 등재되지 않은 rfpTasks, tracePages 의 형식과 범위와 대응 항목 수, 요구사항 덱 traceTag 의 고유번호 누락 (FAIL). 대응 항목이 없는 본문 슬라이드와 meta.trace 없이 쓴 tracePages, traceTag 는 INFO (검사 결과에 넣지 않음)
- 모듈 표기: 절 제목과 목차 항목이 "Module N." 형식이면 WARN ([Module N] 권장)
- 대상 지칭어: 지칭어 혼용, 지칭어 변경 후 과업 잔존, 제안 외 산출물의 과업 라벨 잔존 시 WARN, "본 기획" 표기 시 WARN
- 리더 호칭: 총괄 리더와 품질 리더의 호칭이 한 발표자료 안에서 섞이면 WARN
- Key Point 밴드 형식: 라벨 칸 없는 틴트 상자 밴드와 라벨 칸 밴드가 한 발표자료 안에서 섞이면 WARN (라벨 해석 순서는 build.js 와 같음)
- 리듬: 같은 구조 4장 연속 WARN, free 8장 초과 WARN (composite 는 레시피나 블록 구성이 다르면 다른 구조로 셈)
- 덱 다양성: 본문 템플릿 종류가 본문 장수의 30% 미만이거나 한 템플릿이 40% 초과이거나 한 장이 단일 템플릿이면 WARN
- 불릿 편중: 불릿 패널 계열 템플릿이 본문의 50% 를 넘으면 WARN
- task_multi: meta.pageLimit 미지정 시 FAIL
- Task 다양성: 수행계획 슬라이드가 한 템플릿뿐이면 FAIL, 템플릿 종류가 슬라이드 수의 절반 미만이면 WARN
- 판형 전용 문구(byLayout): 판형(--layout 또는 meta.layout)과 일치하는 교체 값을 적용한 슬라이드를 검사. 판형 이름이나 경로 오류는 FAIL
"""
import copy
import json
import os
import re
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
import math
import sys
from pathlib import Path
from text_metrics import char_em, glyphs, span_em, wrap_lines  # 빌드와 같은 글 폭 모델 (같은 폴더의 공용 모듈)

HERE = Path(__file__).resolve().parent
LIMITS = json.load(open(HERE / "limits.json", encoding="utf-8")) if (HERE / "limits.json").exists() else {"LIMIT": {}}
L = LIMITS.get("LIMIT", {})
HL1, HL2 = L.get("headlineOneLine", 60), L.get("headlineTwoLine", 100)
BASE_LAYOUT = "16:9"  # 판형 미지정 시 기준 판형
LINE_BREAKS = ("word", "char")  # 줄바꿈 단위(meta.lineBreak). build.js 의 LINE_BREAKS 와 같은 목록
CHART_EMPHASES = ("off", "tone", "contrast")  # 차트 강조 방식(meta.chartEmphasis). 첫 값이 기본. atoms.js 의 CHART_EMPHASES 와 같은 목록
FOOTNOTE_STYLES = ("number", "mark")  # 각주 표기(meta.footnoteStyle). 첫 값이 기본. atoms.js 의 NOTE_STYLES 와 같은 목록
SOURCE_PLACEMENTS = ("bottom", "element", "elementInline")  # 출처 표시 위치(meta.sourcePlacement). 첫 값이 기본. atoms.js 의 SOURCE_PLACEMENTS 와 같은 목록
REF_RE = re.compile(r"\[\^(\d+)\]")  # 주석 위첨자 지정. N 은 슬라이드 footnotes 의 순번 (atoms.js 의 REF_MARK 와 같은 형식)
NOTE_LEAD_RE = re.compile(r"^(※|\*|\d+\))\s*")  # 작성자가 주석 앞에 붙인 표기 (atoms.js 의 NOTE_LEAD. 빌드가 떼고 번호를 붙임)
TRACE_KINDS = ("requirement", "plan")  # 대응 표기(meta.trace.kind). build.js 의 TRACE_KINDS 와 같은 목록
PAGES_RE = re.compile(r"(\d+)(?:-(\d+))?")  # 쪽 범위 형식 ("13" 또는 "13-22")
TRACE_KEYS = ("tracePages", "traceTag")  # 대응 표기의 슬라이드 필드
CONTENTS_ITEMS_MAX = 12  # 목차 항목 상한. templates.js CONTENTS_NUMERALS(Ⅰ-Ⅹ, XI, XII)의 개수와 같은 값
# 차트 계열 레이블 지정(series[].labelPos). 문자열은 위치, 객체는 위치(pos)와 pt 이동 거리(dx, dy). none 은 숨김
# 위치는 ECMA-376 과 MS-OI29500 의 차트 형식별 허용 값
# (누적 막대는 outEnd 불가, 영역형은 위치 지정 불가). 도넛은 빌더가 레이블을 그리지 않으므로 표에 없음
LABEL_HIDDEN = "none"
LABEL_POSITIONS = {
    "bar": ("outEnd", "inEnd", "ctr", "inBase"),
    "stacked": ("inEnd", "ctr", "inBase"),
    "line": ("t", "b", "l", "r", "ctr"),
    "pie": ("outEnd", "inEnd", "ctr", "bestFit"),
    "area": (),
}
LABEL_OBJECT_KEYS = ("pos", "dx", "dy")
HANGUL_RE = re.compile(r"[가-힣]")
# 추출 슬라이드 치환 문구의 상자 넘침 검사. 빌더(atoms.js 의 playOwn, shape, fitParas)가 정할 문단 간격과 글꼴 크기를 같은 규칙으로 계산한 뒤 렌더 높이로 잼
# 상자 조판 값은 빌드(atoms.js 의 shape, mgPt, playOwn, fitParas)와 tokens.js 의 값
# Why: 견본 30장의 16:9 빌드에서 추출한 추출 슬라이드에 길이(원문의 0.6-3배)와 문자 구성(한글, 섞인 문구, 영문)이 다른 치환 문구를 넣어
#      렌더한 2,052건(16:9, 4:3, 줄 간격 값을 지운 16:9)과 비교. 이전 추정(한글 1.0em, 그 외 0.55em, 상자 폭 - 0.5인치, 아이콘 장표 폭 x0.75,
#      줄 높이 1.15em, 상자 높이 125% 초과, 판형 배율 없음)은 넘친 306건 중 91건을 놓치고 넘치지 않은 100건을 경고함 (치환 문단 3,415개 중 693개의 줄 수가 렌더와 다름)
#      줄 높이를 고친 빌더(atoms.js paraLineIn, insetSlackIn)의 렌더에서 넘친 199건과 비교하면, 원문 글꼴 크기로 재는 추정은 놓친 넘침 1건,
#      넘치지 않았는데 경고한 213건 (213건 모두 빌더가 글꼴을 줄여 상자에 넣은 경우). 빌더의 간격 조정과 글꼴 축소까지 계산하면 놓친 넘침 8건, 경고 3건,
#      줄 수가 렌더와 다른 문단 3,446개 중 27개. 놓친 8건 중 4건은 렌더 넘침 0.021인치를 0.016인치로 잰 경계, 4건은 줄 수 차이
#      모든 문단의 줄 간격을 1.3배로 바꾼 같은 견본(684건)에서는 놓친 넘침 2건, 경고 1건 (간격 조정을 빼고 재면 경고 64건)
OWN_MG_DEFAULT_IN = (0.1, 0.05, 0.1, 0.05)  # 원문에 값이 없는 상자 여백 (좌, 상, 우, 하). atoms.js DEFAULT_MG_IN
OWN_SMALL_BOX_W = 0.6  # 이 폭보다 좁은 상자는 여백 0 (tokens.js PANEL.SMALL_BOX_W)
OWN_SHORT_CHEVRON = 1.6  # 폭이 높이의 이 배수보다 짧은 셰브론과 홈플레이트도 여백 0 (atoms.js shape)
# 아이콘 겹침 (atoms.js playOwn): OWN_ICON_MAX 보다 작은 그림은 아이콘 도형으로 바뀜. 그림과 OWN_ICON_OVERLAP_IN 넘게 겹치고
# 그림보다 OWN_ICON_LEFT_IN 넘게 왼쪽에서 시작하는 글 상자는 그림 왼쪽 OWN_ICON_GAP_IN 앞까지 좁아짐 (좁힌 폭이 원래 폭의 OWN_ICON_KEEP 이상일 때)
# 위 렌더에서 아이콘에 겹친 상자의 치환 문단 90개는 이 폭으로 잰 줄 수가 모두 렌더와 같음 (장표 전체 폭 x0.75 로는 55개, 좁히지 않으면 63개)
OWN_ICON_MAX, OWN_ICON_OVERLAP_IN, OWN_ICON_LEFT_IN, OWN_ICON_GAP_IN, OWN_ICON_KEEP = 0.95, 0.05, 0.2, 0.1, 0.5
BULLET_INDENT_IN = 0.18  # 불릿 문단 들여쓰기 기본값 (tokens.js PARA.bulletIndentIn)
OWN_BODY_PT = 12  # 글자 크기가 없는 문단의 크기 (tokens.js SIZE.body)
OWN_UNSET_LN_SPC = 1  # 원문에 줄 간격이 없는 문단의 줄 간격 배수 (OOXML 기본값 100%, atoms.js OWN_LN_SPC_UNSET)
# 빌더의 간격 조정 (atoms.js playOwn): 치환 문단의 줄 수를 원본 상자 폭(판형 배율 전, 아이콘과 겹치면 아이콘 앞 OWN_ICON_GAP_IN 까지이며 최소 OWN_ROUGH_MIN_W)에서
# OWN_ROUGH_PAD_IN 과 불릿 들여쓰기를 뺀 폭, 굵기 없이 세고 문단 사이마다 OWN_ROUGH_GAP_IN 을 더해 높이를 대략 추정
# 추정 높이가 상자 높이 x OWN_SPREAD_FILL 미만이면 둘째 문단부터 문단 간격을 (상자 높이 - OWN_SPREAD_PAD_IN - 추정 높이) / 문단 사이 수 x OWN_SPREAD_SHARE 로 넓힘 (OWN_SPREAD_PT 범위)
# 상자 높이 - OWN_COMPACT_IN 을 넘으면 둘째 문단부터 문단 간격을 OWN_COMPACT_GAP_PT 로, 줄 간격을 OWN_COMPACT_LN_SPC 이하로 줄임
OWN_ROUGH_PAD_IN, OWN_ROUGH_GAP_IN, OWN_ROUGH_MIN_W = 0.3, 0.075, 1
OWN_SPREAD_FILL, OWN_SPREAD_PAD_IN, OWN_SPREAD_SHARE, OWN_SPREAD_PT = 0.8, 0.12, 0.8, (2.5, 10)
OWN_COMPACT_IN, OWN_COMPACT_GAP_PT, OWN_COMPACT_LN_SPC = 0.08, 2, 1
# 빌더의 글꼴 축소 (atoms.js shape, fitParas): 치환 문구가 상자 안쪽 높이와 여백 허용치(insetSlackIn)를 넘으면 모든 문단 글꼴에 같은 배율을 곱해
# OWN_FIT_STEP 씩 낮추며 (OWN_FIT_MIN_SCALE 까지, 글꼴 하한 OWN_BODY_MIN) 하한에서도 넘치면 둘째 문단부터 문단 간격에 OWN_FIT_GAP_CUTS 를 차례로 곱함
# 줄바꿈 없는 문단 OWN_FIT_KEEP_PARAS 개 이하는 줄이지 않음. 원문 크기가 하한보다 작은 치환 문구는 하한 크기로 넘칠 때 하한 크기로 커짐
# 형제 상자 공통 축소율(atoms.js shrinkRatio)은 글꼴을 더 줄일 뿐 하한이 같으므로 넘침 검사에서 생략
# 위 렌더의 빌드 XML 과 대조: 치환 상자 1,845개의 문단 간격과 줄 간격이 모두 같고, 글꼴 크기는 147개가 형제 축소율로 더 작고 3개가 0.1pt 큼 (반올림 순서)
OWN_BODY_MIN = LIMITS.get("SIZE", {}).get("BODY_MIN", 11)  # 치환 문구의 글꼴 하한 (tokens.js SIZE.BODY_MIN)
OWN_FIT_STEP, OWN_FIT_MIN_SCALE, OWN_FIT_GAP_CUTS, OWN_FIT_KEEP_PARAS, OWN_FIT_MIN_W = 0.04, 0.6, (0.6, 0.3, 0), 3, 0.05
# 줄 높이(em): LibreOffice 24.2 에서 나눔고딕 줄 간격 100% 의 줄 높이. 위 렌더의 여러 줄 문단 135개가 1.199-1.202em 이고 줄 간격 0.8-1.5배에 비례
# 이 값으로 재면 놓친 넘침이 8건, 1.15em 으로 재면 32건. 빌더의 줄 높이(tokens.js METRIC.LINE_HEIGHT)와 같은 값
LINE_PITCH_EM = 1.2
# 글이 상자 가장자리를 이 폭(인치)보다 많이 벗어나면 넘침 (렌더 검사와 같은 기준)
# 0.01 이면 놓친 넘침이 4건 줄고 경고가 5건 늘며, 0.03 이면 놓친 넘침이 20건 늘어남
OWN_OVERFLOW_IN = 0.02
# 템플릿과 블록의 고정 라벨 기본값 (build.js 의 labels.js 와 같은 표). meta.labels 의 키 검증에 사용
LABEL_DEFAULTS = json.load(open(HERE.parent / "assets" / "labels.json", encoding="utf-8"))
LANG_TAG_RE = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*")  # 언어 태그 (예: en-US, ko-KR)


def han_len(txt, bold=True):
    """한글 환산 글자 수: 문구 폭을 한글 1자 폭으로 나눈 값. 폭은 빌드와 같은 모델(text_metrics)로 재며 줄바꿈으로 나뉜 문구는 줄별 폭의 합
    한글만 쓴 문구는 글자 수와 같고 영문과 숫자와 공백은 폭만큼 적게 셈
    글자 수 상한을 영문 발표자료에도 같은 폭 기준으로 적용하기 위함 (영문 글자와 공백은 한글보다 폭이 좁아 같은 폭에 더 많이 들어감)
    Why 계열 경계 간격 포함: LibreOffice 는 한글과 라틴 문자(영문, 숫자, 문장부호) 사이마다 0.227em 을 더함.
        18pt 굵은 글씨의 섞인 문구 1줄 문단 213개의 렌더 폭과 비교하면 간격을 넣은 폭은 0.8% 안에서 맞고 간격을 뺀 폭은 최대 9% 좁음.
        헤드라인 탐침 312개(4판형)가 2줄로 넘어가는 값은 간격을 넣으면 한글만 쓴 문구와 섞인 문구가 거의 같음 (16:9 53.3자와 53.6자, 헤드라인 폭 53.2자).
        간격을 빼면 섞인 문구가 16:9 49.4자에서 2줄이 되어 1줄 상한 50자 안에서 넘침을 놓침"""
    em = sum(span_em(glyphs([(line, 1, bold)], 1))[0] for line in str(txt).split("\n"))
    return em / char_em("가", bold)
# 인력 인식 직급 (자유 문장의 "성명 + 직급" 형식). 컨설팅사와 연구기관 직급의 한글 표기와 띄어쓰기 변형
# 일반 기업 직급과 학위는 목록에서 제외 ("서울대 박사" 의 학교명처럼 앞말을 성명으로 잡는 오탐 발생)
# 수행조직도의 인력 칸과 표의 성명 칸은 직급과 관계없이 앞의 성명을 읽음 (lint 의 lead_name)
STAFF_TITLES_KO = [
    "파트너", "시니어 파트너", "시니어파트너", "매니징 파트너", "매니징파트너", "어소시에이트 파트너", "어소시에이트파트너", "수석파트너",
    "디렉터", "매니징 디렉터", "매니징디렉터", "시니어 디렉터", "시니어디렉터", "어소시에이트 디렉터", "어소시에이트디렉터",
    "시니어 매니저", "시니어매니저", "매니저", "수석매니저", "책임매니저", "선임매니저", "인게이지먼트 매니저", "프로젝트 매니저",
    "수석컨설턴트", "수석 컨설턴트", "책임컨설턴트", "책임 컨설턴트", "선임컨설턴트", "선임 컨설턴트", "주임컨설턴트", "주임 컨설턴트", "전임컨설턴트", "전임 컨설턴트",
    "시니어 컨설턴트", "시니어컨설턴트", "컨설턴트", "어소시에이트", "시니어 어소시에이트", "애널리스트", "비즈니스 애널리스트", "리서치 애널리스트",
    "위원", "수석위원", "수석 위원", "책임위원", "책임 위원", "선임위원", "선임 위원", "주임위원", "주임 위원", "전임위원", "전임 위원",
    "전문위원", "수석전문위원", "책임전문위원", "자문위원",
    "수석연구원", "수석 연구원", "책임연구원", "책임 연구원", "선임연구원", "선임 연구원", "전임연구원", "전임 연구원", "주임연구원", "주임 연구원", "전문연구원", "연구원", "연구위원", "선임연구위원", "부연구위원", "초빙연구위원",
]
STAFF_TITLES_EN = [
    "Partner", "Senior Partner", "Managing Partner", "Associate Partner", "Principal",
    "Director", "Managing Director", "Senior Director", "Executive Director", "Associate Director",
    "Senior Manager", "Manager", "Engagement Manager", "Project Manager",
    "Senior Consultant", "Consultant", "Senior Associate", "Associate", "Analyst", "Business Analyst", "Research Analyst",
    "Senior Researcher", "Researcher", "Research Fellow",
]


def headline_limits(layout):
    """판형별 헤드라인 1줄과 2줄 글자 수 상한. 1줄 50자와 2줄 100자를 기본으로 두고 판형의 1줄 수용 글자 수가 더 작으면 그 값을 따름"""
    cap = LIMITS.get("HEADLINE_LINE_CHARS", {}).get(layout)
    if not cap:
        return HL1, HL2
    return min(HL1, cap), min(HL2, 2 * cap)


def _luminance(hex6):
    """WCAG 상대 휘도"""
    c = [int(hex6[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast(a, b):
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def theme_contrast_warns(theme_colors):
    """직접 지정한 테마 색 키의 글자 대비 검사 (WARN). 규칙은 tokens.js 의 THEME_TEXT_RULES 사본(limits.json).
    기준 색(base) 계산값은 규칙을 충족하도록 만들어지므로 직접 지정한 키만 검사.
    브랜드 색을 그대로 써야 하면 --allow-warn 에 유지 사유를 적어 통과"""
    spec = LIMITS.get("THEME_TEXT") or {}
    norm = lambda v: str(v).replace("#", "").upper()
    if not all(re.fullmatch(r"[0-9A-F]{6}", norm(v)) for val in theme_colors.values() for v in (val if isinstance(val, list) else [val])):
        return []  # 형식 오류는 별도 FAIL 로 보고
    text = {"white": "FFFFFF", "textDark": norm(theme_colors.get("textDark", spec.get("TEXT_DARK", "333333")))}
    out = []
    for rule in spec.get("RULES", []):
        key, _, idx = rule["key"].partition(".")
        val = theme_colors.get(key)
        if val is None:
            continue
        fill = norm(val[int(idx)]) if idx and isinstance(val, list) and int(idx) < len(val) else (norm(val) if not idx and not isinstance(val, list) else None)
        if not fill:
            continue
        r = _contrast(fill, text[rule["on"]])
        if r < rule["min"] and rule.get("as") == "text":
            out.append(f"meta.themeColors.{rule['key']} #{fill} 글자의 흰 바탕 대비 {r:.2f} < {rule['min']}. 더 짙은 색을 지정")
        elif r < rule["min"]:
            on = "흰" if rule["on"] == "white" else "본문"
            out.append(f"meta.themeColors.{rule['key']} #{fill} 위 {on} 글자 대비 {r:.2f} < {rule['min']}. {spec.get('HINT', '')}")
    return out


def path_parent(obj, p):
    """점 경로(배열은 0부터 번호)의 부모 객체와 마지막 키. 경로가 없으면 None"""
    segs = p.split(".")
    cur = obj
    for k in segs[:-1]:
        if isinstance(cur, list) and k.isdigit() and int(k) < len(cur): cur = cur[int(k)]
        elif isinstance(cur, dict) and k in cur: cur = cur[k]
        else: return None
    last = segs[-1]
    if isinstance(cur, list) and last.isdigit() and int(last) < len(cur): return cur, int(last)
    if isinstance(cur, dict): return cur, last
    return None


def apply_layout_patch(sl, layout, fails):
    """판형 전용 문구(byLayout)를 판형에 맞춰 적용한 슬라이드 사본 (build.js 와 같은 규칙)"""
    patches = sl.get("byLayout")
    if not patches: return sl
    out = copy.deepcopy(sl)
    out.pop("byLayout", None)
    known = LIMITS.get("LAYOUTS", {})
    for keys, patch in patches.items():
        lays = [k.strip() for k in keys.split(",")]
        bad = [k for k in lays if known and k not in known]
        if bad: fails.append(f"[{sl.get('id')}] byLayout 판형 {', '.join(bad)} 미정의")
        for p, v in patch.items():
            # 경로는 판형과 관계없이 모두 검사하여 다른 판형용 오기도 드러냄
            if path_parent(sl, p) is None:
                fails.append(f"[{sl.get('id')}] byLayout 경로 {p} 없음")
            elif layout in lays:
                parent, last = path_parent(out, p)
                parent[last] = v
    return out


TEMPLATES = {"cover", "contents", "divider", "end", "digest", "free", "purpose", "scope", "features", "strategy", "process", "module_overview", "task", "task_multi", "bullets", "table", "chart_text", "chart_two", "compare", "roadmap", "gantt", "org", "orgchart", "staff_card", "swot", "cards", "steps", "illustrative", "conclusion", "composite"}
BAND_TEMPLATES = {"cover", "contents", "divider", "end"}
OWN_ENV = "IEUM_DECK_OWN"  # 추출 슬라이드 경로 환경변수 (build.js 와 동일)
TEXT_BLOCKS = {"bullets", "text", "stack", "summary", "labeled"}  # 표, 차트, 도식이 없는 composite 블록
# composite 레시피 중 회사 사실 정보와 조직 인력 정보를 담는 레시피
FACT_RECIPES = {"company_profile", "finance_status", "record_cards", "infra_tiles", "pm_profile", "case_card"}
ORG_RECIPES = {"pm_profile", "collaboration_structure"}


def load_own(meta, story_path):
    """추출 슬라이드(own-deck.json). meta.ownDeck 또는 환경변수. 미등록이면 None"""
    p = meta.get("ownDeck") or os.environ.get(OWN_ENV)
    if not p:
        return None
    path = Path(p) if Path(p).is_absolute() else Path(story_path).resolve().parent / p
    return json.load(open(path, encoding="utf-8")) if path.exists() else None


def own_role(geo, role):
    """역할 이름에 대응하는 own 템플릿 이름 집합 (예: {'own:19'})"""
    return {f"own:{n}" for n in ((geo or {}).get("roles") or {}).get(role, [])}


def norm_ws(v):
    """공백을 모두 뺀 문구 (빌드 textKey 의 원문 비교 기준)"""
    return re.sub(r"\s+", "", str(v))


def atom_text(a):
    """원자의 문구. 문단은 줄바꿈으로 이음 (빌드 playOwn 의 원문 값)"""
    return "\n".join("".join(r["t"] for r in p["runs"]) for p in a["paras"])


def own_text_atoms(own_slide):
    """텍스트 슬롯 원자 [(슬롯 id, 원자)]. t{k} 는 종류가 shape 또는 graphic 이고 문단이 있는 원자의 출현 순서 (atoms.js playOwn, own_catalog.py 와 같은 번호)"""
    atoms = [a for a in own_slide.get("atoms", []) if a.get("kind") in ("shape", "graphic") and a.get("paras") is not None]
    return [(f"t{k}", a) for k, a in enumerate(atoms, 1)]


def own_slot_value(slots, slot_id, text):
    """원자에 들어갈 치환 문구. t{k} 키가 우선이고 없으면 공백을 뺀 원문이 키 문구로 시작하는 첫 원문 키 (atoms.js textKey). 치환이 없으면 None"""
    if slots.get(slot_id) is not None:
        return slots[slot_id]
    cur = norm_ws(text)
    if not cur:
        return None
    return next((v for k, v in slots.items() if k.startswith("~") and len(k) > 1 and cur.startswith(norm_ws(k[1:]))), None)


def layout_scale(layout, geo=None):
    """판형의 가로와 세로 배율 (추출 슬라이드 원본 판형 기준). 빌더는 추출 슬라이드 좌표에 이 배율을 곱해 재생
    원본 판형은 own-deck.json 의 slideW, slideH 이며 값이 없는 이전 추출본은 16:9 기준으로 간주 (atoms.js playOwn 과 같은 규칙)"""
    lays = LIMITS.get("LAYOUTS", {})
    base, cur = lays.get(BASE_LAYOUT), lays.get(layout)
    if not base or not cur:
        return 1.0, 1.0
    src_w = (geo or {}).get("slideW") or base["W"]
    src_h = (geo or {}).get("slideH") or base["H"]
    return cur["W"] / src_w, cur["H"] / src_h


def own_icon_width(atoms, a, slots):
    """아이콘 겹침으로 좁아진 글 상자 폭 (원본 좌표). 겹친 아이콘이 없으면 원래 폭. 이미지 슬롯(img{k})을 채운 그림과 로고는 아이콘으로 바뀌지 않음"""
    w = a["w"]
    for k, im in enumerate((x for x in atoms if x.get("kind") == "image"), 1):
        if im.get("identity") or slots.get(f"img{k}") or im["w"] >= OWN_ICON_MAX or im["h"] >= OWN_ICON_MAX:
            continue
        ox = min(a["x"] + a["w"], im["x"] + im["w"]) - max(a["x"], im["x"])
        oy = min(a["y"] + a["h"], im["y"] + im["h"]) - max(a["y"], im["y"])
        if ox <= OWN_ICON_OVERLAP_IN or oy <= OWN_ICON_OVERLAP_IN or a["x"] >= im["x"] - OWN_ICON_LEFT_IN:
            continue
        nw = im["x"] - OWN_ICON_GAP_IN - a["x"]
        if nw >= a["w"] * OWN_ICON_KEEP:
            w = min(w, nw)
    return w


def js_fixed1(x):
    """자바스크립트 Number.toFixed(1) 값 (이진 값 그대로 반올림하며 한가운데면 큰 쪽). 빌더가 글꼴 크기와 여백을 이 값으로 기록"""
    return float(Decimal(x).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def own_text_box(a, w, h):
    """치환 문구가 놓일 글 영역 (안쪽 폭, 상 여백, 하 여백). w, h 는 판형 배율을 곱한 상자 크기. atoms.js shape() 의 여백(0.1pt 단위로 기록)과 셰브론 꼭짓점 규칙"""
    mg = a.get("mg") if isinstance(a.get("mg"), list) and len(a["mg"]) == 4 else [None] * 4
    mg = [js_fixed1((OWN_MG_DEFAULT_IN[i] if v is None else v) * 72) / 72 for i, v in enumerate(mg)]
    chevron = a.get("preset") in ("chevron", "homePlate")
    point = min(w, h) * (a["adj"] / 100000 if a.get("adj") is not None else 0.5) if chevron else 0
    if w < OWN_SMALL_BOX_W or (chevron and w < OWN_SHORT_CHEVRON * h):
        mg = [0, 0, 0, 0]
    inner_w = w - mg[0] - mg[2] - (2 * point if a.get("preset") == "chevron" else point)
    return inner_w, mg[1], mg[3]


def own_paras(src_paras, value):
    """치환 문구의 문단. 원문 문단 속성(들여쓰기, 간격, 줄 간격)에 문구 t, 크기 sz(pt), 굵기 b 를 더한 사전
    줄바꿈마다 문단을 나누고 원문 문단 서식을 차례로 씀 (모자라면 마지막 서식 반복, atoms.js substitute)"""
    out = []
    for i, line in enumerate(str(value).split("\n")):
        p = src_paras[min(i, len(src_paras) - 1)]
        r0 = next((r for r in p.get("runs", []) if not r.get("br")), {})
        out.append({**{k: v for k, v in p.items() if k != "runs"}, "t": line, "sz": r0.get("sz") or OWN_BODY_PT, "b": bool(r0.get("b"))})
    return out


def own_spacing(atoms, a, w, paras):
    """빌더가 문단 간격과 줄 간격을 조정한 문단 (atoms.js playOwn). w 는 아이콘 겹침으로 좁아진 원본 폭"""
    icon = next((im for im in atoms if im.get("kind") == "image" and "x" in im and im["x"] < a["x"] + w and im["x"] + im["w"] > a["x"]
                 and im["y"] < a["y"] + a["h"] and im["y"] + im["h"] > a["y"]), None)
    eff_w = max(OWN_ROUGH_MIN_W, icon["x"] - a["x"] - OWN_ICON_GAP_IN) if icon else w
    wrap_w = eff_w - OWN_ROUGH_PAD_IN - BULLET_INDENT_IN
    need = sum(max(1, wrap_lines([(p["t"], p["sz"], False)], wrap_w)[0]) * p["sz"] * LINE_PITCH_EM * (p.get("lnSpc") or OWN_UNSET_LN_SPC) / 72 for p in paras)
    need += (len(paras) - 1) * OWN_ROUGH_GAP_IN
    if len(paras) > 1 and need < a["h"] * OWN_SPREAD_FILL:
        slack = (a["h"] - OWN_SPREAD_PAD_IN - need) / (len(paras) - 1) * 72
        gap = js_fixed1(max(OWN_SPREAD_PT[0], min(OWN_SPREAD_PT[1], slack * OWN_SPREAD_SHARE)))
        paras = [p if i == 0 else {**p, "spcBef": gap} for i, p in enumerate(paras)]
    if need > a["h"] - OWN_COMPACT_IN:
        paras = [{**p, "spcBef": p.get("spcBef") if i == 0 else OWN_COMPACT_GAP_PT, "lnSpc": min(p.get("lnSpc") or OWN_UNSET_LN_SPC, OWN_COMPACT_LN_SPC)}
                 for i, p in enumerate(paras)]
    return paras


def inset_slack(top, bottom, va):
    """글이 상자 밖으로 나가지 않고 여백 안으로 넘칠 수 있는 높이(인치). 위 정렬은 아래 여백, 아래 정렬은 위 여백, 가운데 정렬은 작은 여백의 2배 (atoms.js insetSlackIn)"""
    if va == "top":
        return bottom
    if va == "bottom":
        return top
    return 2 * min(top, bottom)


def own_fit(paras, inner_w, inner_h, tol):
    """빌더가 상자에 맞춘 문단 (atoms.js fitParas, 하한 OWN_BODY_MIN). 줄 높이는 1.2em x 줄 간격 배수이고 문단 간격은 모든 문단의 앞뒤 값을 더함"""
    if inner_w <= OWN_FIT_MIN_W:
        return paras

    def lines(p, pt):
        return wrap_lines([(p["t"], pt, p["b"])], inner_w - para_indent(p))[0]

    def height(ps, scale, floor):
        h = 0.0
        for p in ps:
            pt = max(floor, p["sz"] * scale)
            h += max(1, lines(p, pt)) * pt * LINE_PITCH_EM * (p.get("lnSpc") or OWN_UNSET_LN_SPC) / 72 + ((p.get("spcBef") or 0) + (p.get("spcAft") or 0)) / 72
        return h

    if len(paras) <= OWN_FIT_KEEP_PARAS and not any(lines(p, p["sz"]) > 1 for p in paras):
        return paras
    scale = 1.0
    while scale > OWN_FIT_MIN_SCALE and height(paras, scale, OWN_BODY_MIN) > inner_h + tol:
        scale -= OWN_FIT_STEP
    out = paras if scale >= 0.999 else [{**p, "sz": max(OWN_BODY_MIN, js_fixed1(p["sz"] * scale))} for p in paras]
    for cut in OWN_FIT_GAP_CUTS:
        if height(out, 1.0, 0) <= inner_h + tol:
            break
        out = [p if i == 0 else {**p, "spcBef": math.floor((p.get("spcBef") or 0) * cut * 10 + 0.5) / 10} for i, p in enumerate(out)]
    return out


def para_indent(p):
    """문단 들여쓰기(인치). 불릿 문단은 내어쓰기 폭, 그 외는 왼쪽 여백 (atoms.js fitParas 와 같은 규칙)"""
    if p.get("bullet"):
        return abs(p["indent"]) if p.get("indent") is not None else BULLET_INDENT_IN
    return p.get("marL") or 0


def own_text_height(paras, inner_w):
    """빌더가 조판한 문단 묶음의 렌더 높이(인치)와 줄 수. 줄 수는 text_metrics.wrap_lines (빌드 estimateLines 와 같은 어절 단위 줄바꿈)
    문단 간격은 문단 사이에만 셈 (LibreOffice 는 첫 문단 앞 간격과 끝 문단 뒤 간격을 글 상자 안에 두지 않음. 렌더로 확인)"""
    height, lines = 0.0, 0
    for i, p in enumerate(paras):
        n = wrap_lines([(p["t"], p["sz"], p["b"])], max(0.1, inner_w - para_indent(p)))[0]
        gap = (p.get("spcBef") or 0) + (paras[i - 1].get("spcAft") or 0) if i else 0
        height += n * p["sz"] * LINE_PITCH_EM * (p.get("lnSpc") or OWN_UNSET_LN_SPC) / 72 + gap / 72
        lines += n
    return height, lines


def overflow_in(need, h, top, bottom, va):
    """글 묶음이 상자 가장자리를 벗어나는 폭(인치). 위 정렬은 아래로, 아래 정렬은 위로, 가운데 정렬은 위아래로 나뉘어 넘침"""
    if va == "top":
        return top + need - h
    if va == "bottom":
        return bottom + need - h
    return (need - (h - top - bottom)) / 2 - min(top, bottom)


def own_overflows(own_slide, slots, layout, geo=None):
    """치환 문구가 상자를 넘치는 원자 [(원문, 줄 수)]. 빌더와 같은 슬롯 대응, 상자 여백, 아이콘 겹침, 판형 배율, 간격 조정, 글꼴 축소로 잼 (세로 쓰기 상자는 제외)
    geo 는 own-deck.json 전체 (원본 판형 slideW, slideH 를 배율 계산에 씀)"""
    sx, sy = layout_scale(layout, geo)
    atoms = own_slide.get("atoms", [])
    out = []
    for slot_id, a in own_text_atoms(own_slide):
        text = atom_text(a)
        value = own_slot_value(slots, slot_id, text)
        if not isinstance(value, str) or not value or not a.get("paras") or a.get("vert") or "w" not in a:
            continue
        w, h, va = own_icon_width(atoms, a, slots), a["h"] * sy, a.get("va") or "middle"
        inner_w, top, bottom = own_text_box(a, w * sx, h)
        paras = own_spacing(atoms, a, w, own_paras(a["paras"], value))
        need, lines = own_text_height(own_fit(paras, inner_w, h - top - bottom, inset_slack(top, bottom, va)), inner_w)
        if overflow_in(need, h, top, bottom, va) > OWN_OVERFLOW_IN:
            out.append((text, lines))
    return out


def chart_specs(v):
    """슬라이드 안의 차트 지정. series 배열을 가진 객체 (chart 슬롯, chart 블록, 추출 슬라이드의 차트 슬롯)"""
    if isinstance(v, dict):
        if isinstance(v.get("series"), list):
            yield v
        for x in v.values():
            yield from chart_specs(x)
    elif isinstance(v, list):
        for x in v:
            yield from chart_specs(x)


def label_kind(spec):
    """labelPos 허용 값의 차트 형식. 정의되지 않은 type 은 빌더(atoms.chart)와 같이 막대로 취급"""
    t = spec.get("type")
    if t in ("line", "pie", "doughnut", "area"):
        return t
    return "stacked" if spec.get("grouping") in ("stacked", "percentStacked") else "bar"


def label_point_problem(p, allowed):
    """labelPos 항목 1개의 오류 내용. 오류가 없으면 None (null 은 빌더 기본 레이블 유지)"""
    if p is None:
        return None
    if not isinstance(p, dict):
        return None if p in allowed else str(p)
    extra = sorted(set(p) - set(LABEL_OBJECT_KEYS))
    if extra:
        return f"키 {', '.join(extra)}"
    if p.get("pos") is not None and p["pos"] not in allowed:
        return f"pos {p['pos']}"
    not_number = [k for k in ("dx", "dy") if k in p and (isinstance(p[k], bool) or not isinstance(p[k], (int, float)))]
    return f"숫자가 아닌 {', '.join(not_number)}" if not_number else None


def label_pos_checks(sid, spec):
    """series[].labelPos 검사. 허용 값 밖의 값과 values 와 길이가 다른 배열은 FAIL, 무시되는 지정은 WARN"""
    fails, warns = [], []
    if "labelPos" in spec:
        warns.append(f"[{sid}] 차트 단위 labelPos 는 무시됨. series 항목마다 labelPos 지정")
    kind = label_kind(spec)
    for s in spec.get("series") or []:
        if not isinstance(s, dict) or "labelPos" not in s:
            continue
        pos, name = s["labelPos"], s.get("name", "")
        if kind == "doughnut":
            warns.append(f"[{sid}] 계열 {name} labelPos 는 무시됨 (도넛은 데이터 레이블 없이 중앙 수치로 표시)")
            continue
        allowed = (LABEL_HIDDEN,) + LABEL_POSITIONS[kind]
        n_values = len(s.get("values") or [])
        if isinstance(pos, list) and len(pos) != n_values:
            fails.append(f"[{sid}] 계열 {name} labelPos 배열 {len(pos)}개가 values {n_values}개와 다름")
        bad = sorted({e for e in (label_point_problem(p, allowed) for p in (pos if isinstance(pos, list) else [pos])) if e})
        if bad:
            fails.append(f"[{sid}] 계열 {name} labelPos 오류 ({'; '.join(bad)}). {kind} 차트 허용 위치: {', '.join(allowed)}. 객체 키: pos, dx, dy (dx, dy 는 pt 숫자)")
    return fails, warns


def accent_warns(sid, sl, enabled):
    """헤드라인 강조 어구(accent) 검사 (WARN). 빌드가 조판하지 않는 지정을 보고
    enabled 는 덱의 헤드라인 키워드 강조 사용 여부 (meta.headlineAccent)"""
    acc = sl.get("accent")
    if acc is None:
        return []
    phrases = acc if isinstance(acc, list) else [acc]
    if not phrases or not all(isinstance(p, str) and p for p in phrases):
        return [f"[{sid}] accent 는 강조 어구 문자열이나 강조 어구 배열. 입력값: {acc}"]
    if not enabled:
        return [f"[{sid}] accent 는 조판되지 않음 (meta.headlineAccent 가 true 인 덱에서만 강조). accent 를 삭제하거나 meta.headlineAccent 를 지정"]
    missing = [p for p in phrases if p not in (sl.get("headline") or "")]
    return [f"[{sid}] accent 어구가 헤드라인에 없음: {', '.join(missing)}"] if missing else []


def highlight_warns(sid, spec, mode):
    """차트 강조 막대(highlight) 검사 (WARN). 빌드가 조판하지 않는 지정을 보고
    mode 는 덱의 차트 강조 방식 (meta.chartEmphasis). off 이면 빌드가 highlight 를 조판하지 않으므로 검사를 생략"""
    if mode == CHART_EMPHASES[0] or spec.get("highlight") is None:
        return []
    series = spec.get("series") or []
    if label_kind(spec) not in ("bar", "stacked") or len(series) != 1:
        return [f"[{sid}] highlight 는 조판되지 않음 (단일 계열 막대 차트에만 적용)"]
    marks = spec["highlight"] if isinstance(spec["highlight"], list) else [spec["highlight"]]
    n_values = len((series[0] or {}).get("values") or [])
    bad = [m for m in marks if not (isinstance(m, int) and not isinstance(m, bool) and 0 <= m < n_values)]
    return [f"[{sid}] highlight 순번 오류: {bad} (categories 순번 0-{n_values - 1} 의 정수나 정수 배열)"] if bad else []


def ref_plain(txt, ref_on):
    """[^N] 을 빌드가 조판할 글자로 바꾼 문구. 주석 위첨자 덱은 \"N)\", 그 밖의 덱은 빈 문자열 (atoms.js 의 refPlain)"""
    return REF_RE.sub((lambda m: m.group(1) + ")") if ref_on else "", txt)


def ref_sites(sl):
    """슬라이드의 [^N] 기재 위치. 반환: (본문 영역의 N 목록, 대상 밖 자리의 (자리 이름, N) 목록)
    대상 밖 자리는 헤드라인, 절 제목, 장 추적기, 출처, 주석 항목, 차트의 범주와 계열 이름
    Why: 헤드라인은 강조 어구 조판과 글자 수 검사를 따로 수행하고 차트 글자는 차트 XML 로 조판되어 위첨자 조판 경로를 거치지 않음"""
    body, off = [], []
    def walk(v, where):
        if isinstance(v, str):
            for n in REF_RE.findall(v): (off.append((where, int(n))) if where else body.append(int(n)))
        elif isinstance(v, list):
            for x in v: walk(x, where)
        elif isinstance(v, dict):
            chart = isinstance(v.get("series"), list)
            for k, x in v.items():
                if k in CITATION_KEYS: walk(x, "출처")
                elif chart and k == "categories": walk(x, "차트 범주")
                elif chart and k == "series": walk([s.get("name") for s in x if isinstance(s, dict)], "차트 계열 이름")
                else: walk(x, where)
    for k, v in sl.items():
        walk(v, {"headline": "헤드라인", "section": "절 제목", "chapter": "장 추적기", "tracker": "장 추적기", "footnotes": "주석 항목", "source": "출처", "factSource": "출처"}.get(k))
    return body, off


def note_items(v):
    """주석 값(문자열 또는 배열)의 내용 있는 항목 수. 빌드가 번호를 붙이는 항목과 같은 기준 (atoms.js noteBlock)"""
    return sum(1 for t in (v if isinstance(v, list) else [v]) if isinstance(t, str) and NOTE_LEAD_RE.sub("", t.strip()))


def box_notes(v):
    """슬라이드 안의 상자 아래 주석(note 슬롯) 값 목록"""
    if isinstance(v, dict):
        for k, x in v.items():
            if k == "note" and isinstance(x, (str, list)): yield x
            else: yield from box_notes(x)
    elif isinstance(v, list):
        for x in v: yield from box_notes(x)


def ref_checks(sid, sl, ref_on):
    """주석 위첨자 덱의 슬라이드 검사. 반환: (fails, warns)"""
    fails, warns = [], []
    if not ref_on:
        return fails, warns
    body, off = ref_sites(sl)
    n_notes = note_items(sl.get("footnotes") or [])
    bad = sorted({n for n in body if not 1 <= n <= n_notes})
    if bad:
        fails.append(f"[{sid}] 주석 위첨자 {', '.join(f'[^{n}]' for n in bad)} 에 대응하는 주석 항목 없음 (footnotes {n_notes}항목. 주석을 추가하거나 번호를 수정)")
    missing = [n for n in range(1, n_notes + 1) if n not in body]
    if missing:
        warns.append(f"[{sid}] 주석 {', '.join(f'{n})' for n in missing)} 에 대응하는 본문 위첨자 없음 (보충 대상 뒤에 [^N] 을 기재)")
    for where in sorted({w for w, _ in off}):
        warns.append(f"[{sid}] {where}의 주석 위첨자 지정 (기재 대상은 마커, 칸 제목, 본문 항목, 표의 머리글과 셀 등 본문 영역의 글)")
    if any(note_items(v) >= 2 for v in box_notes(sl.get("slots") or {})) or any(note_items(v) >= 2 for v in box_notes(sl.get("blocks") or [])):
        warns.append(f"[{sid}] 상자 아래 주석(note) 2항목 이상 (번호 목록이 둘이면 위첨자가 가리키는 주석이 둘로 읽힘. 슬라이드 footnotes 로 옮겨 위첨자로 연결)")
    if (sl.get("template") or "") == "roadmap" and (sl.get("slots") or {}).get("note"):
        warns.append(f"[{sid}] roadmap 의 note 슬롯은 각주의 첫 항목으로 조판되어 footnotes 항목의 조판 번호가 1씩 커짐 (내용을 footnotes 에 기재)")
    return fails, warns


def as_dict(v):
    return v if isinstance(v, dict) else {}


# 요소별 출처(source)를 지정하는 자리. 템플릿 이름별로 출처를 인용하는 요소의 목록을 반환 (templates.js 의 SOURCE_ELEMENTS 와 같은 목록)
SOURCE_ELEMENTS = {
    "composite": lambda s: s.get("regions") or [],
    "chart_text": lambda s: [s.get("chart")],
    "chart_two": lambda s: [as_dict(s.get(k)).get("chart") for k in ("left", "right")],
    "purpose": lambda s: s.get("leads") or [],
}
# 출처 비교용으로 떼는 앞 표기 (※, 출처 표기). 빌드는 조판할 때 같은 표기를 떼고 덱 표기를 붙임 (atoms.js 의 splitSource)
SOURCE_LEAD_RE = re.compile(r"^\s*(?:※\s*)?(?:(?:출처|자료|[Ss]ources?)\s*[:：)])?\s*")


def source_elements(sl):
    """요소별 출처를 지정할 수 있는 요소의 목록. 대상 밖 템플릿은 빈 목록"""
    pick = SOURCE_ELEMENTS.get(sl.get("template") or sl.get("type") or "")
    return [el for el in pick(as_dict(sl.get("slots"))) if isinstance(el, dict)] if pick else []


def source_items(v):
    """출처 값(문자열 또는 배열)을 세미콜론 경계로 나눈 출처 목록 (앞 표기 제외)"""
    parts = [t for x in (v if isinstance(v, list) else [v]) if isinstance(x, str) for t in x.split(";")]
    return [t for t in (SOURCE_LEAD_RE.sub("", x).strip() for x in parts) if t]


def source_checks(sid, sl, placement):
    """요소별 출처의 자리와 중복 검사. 반환: (fails, warns)
    Why: 대상 밖 자리의 source 는 조판되지 않아 출처가 표시 없이 누락됨"""
    fails, warns = [], []
    elements = source_elements(sl)
    allowed = {id(el) for el in elements}
    stray = []
    def walk(v):
        if isinstance(v, dict):
            if v.get("source") and id(v) not in allowed: stray.extend(source_items(v["source"]) or [str(v["source"])])
            for x in v.values(): walk(x)
        elif isinstance(v, list):
            for x in v: walk(x)
    for k in ("slots", "panels", "blocks"): walk(sl.get(k))
    if stray:
        fails.append(f"[{sid}] 조판되지 않는 자리의 source ('{stray[0][:20]}') → 요소별 출처의 자리(composite 의 regions[], chart_text 의 chart, chart_two 의 left.chart 와 right.chart, purpose 의 leads[])나 슬라이드 source 로 이동")
    if placement != SOURCE_PLACEMENTS[0]:
        count = Counter(t for v in [sl.get("source")] + [el.get("source") for el in elements] for t in set(source_items(v)))
        for t in [t for t, n in count.items() if n > 1]:
            warns.append(f"[{sid}] 같은 출처를 {count[t]}곳에 기재 ('{t[:20]}') → 슬라이드 source 에만 기재 (여러 요소가 함께 인용하는 출처는 하단에 한 번 표기)")
    return fails, warns


def bottom_source_slides(story):
    """요소 아래 표시 덱에서 요소별 출처를 지정할 수 있는데도 하단 출처가 있는 슬라이드. 슬라이드 번호(id) 목록"""
    if (story.get("meta") or {}).get("sourcePlacement", SOURCE_PLACEMENTS[0]) == SOURCE_PLACEMENTS[0]:
        return []
    return [f"{i}({s.get('id') or '-'})" for i, s in enumerate(story.get("slides", []), 1) if s.get("source") and source_elements(s)]


def ref_ignored(story):
    """주석 위첨자 덱이 아닌 덱에 쓴 [^N] 건수 (빌드가 조판하지 않는 지정). 주석 위첨자 덱은 0"""
    meta = story.get("meta") or {}
    if meta.get("footnoteRef") is True and meta.get("footnoteStyle", FOOTNOTE_STYLES[0]) == FOOTNOTE_STYLES[0]:
        return 0
    return sum(len(body) + len(off) for body, off in (ref_sites(s) for s in story.get("slides", [])))


def parse_pages(v):
    """쪽 범위 문자열의 (첫 쪽, 끝 쪽). 형식이 다르거나 첫 쪽이 끝 쪽보다 크면 None"""
    m = PAGES_RE.fullmatch(v.strip()) if isinstance(v, str) else None
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2) or m.group(1))
    return (a, b) if a <= b else None


def tag_covers(tag, rid):
    """직접 지정 문구(traceTag)가 고유번호 rid 를 포함하는지 여부
    고유번호를 그대로 쓰거나 같은 머리글의 범위 표기(SFR-003~014, SFR-003~SFR-014)가 그 번호를 포함하면 참"""
    if re.search(r"(?<![A-Za-z0-9])" + re.escape(rid) + r"(?!\d)", tag):
        return True
    m = re.fullmatch(r"(.*?)(\d+)", rid)
    if not m:
        return False
    head, num = re.escape(m.group(1)), int(m.group(2))
    return any(int(a) <= num <= int(b) for a, b in re.findall(r"(?<![A-Za-z0-9])" + head + r"(\d+)\s*[~∼～]\s*(?:" + head + r")?(\d+)", tag))


def trace_items(sl, rfp):
    """슬라이드의 대응 항목 id 목록. rfpTasks 가 기준이며 없으면 moduleTasks 의 Task 가 대응하는 RFP 항목 (build.js 의 traceItems 와 같은 규칙)"""
    own = sl.get("rfpTasks") or []
    if own:
        return list(own)
    mine = set(sl.get("moduleTasks") or [])
    return [t for m in rfp.get("moduleTasks", []) if m.get("id") in mine for t in m.get("rfp", [])]


def trace_body(sl, own_n):
    """밴드를 그리는 슬라이드 여부 (대응 표기가 놓이는 슬라이드). 밴드 없는 템플릿과 bandMode blank, 밴드 없는 추출 슬라이드는 제외"""
    tpl = sl.get("template") or sl.get("type") or ""
    if tpl in BAND_TEMPLATES or sl.get("bandMode") == "blank":
        return False
    m = re.fullmatch(r"own:(\d+)", tpl)
    return not (m and not sl.get("bandMode") and (own_n.get(int(m.group(1))) or {}).get("mode") == "blank")


def trace_checks(meta, slides, own_n):
    """대응 표기 검사. 반환: (fails, infos). infos 는 사용자 확인용 보고 (검사 결과에 넣지 않음)"""
    fails, infos = [], []
    tr = meta.get("trace")
    if tr is None:
        used = [f"{i}({s.get('id') or '-'})" for i, s in enumerate(slides, 1) if any(k in s for k in TRACE_KEYS)]
        if used: infos.append(f"대응 표기 필드(tracePages, traceTag)를 쓴 슬라이드 {len(used)}장은 조판되지 않음: {', '.join(used)} (meta.trace 를 지정한 덱에서만 조판)")
        return fails, infos
    kind = tr.get("kind") if isinstance(tr, dict) else None
    if kind not in TRACE_KINDS:
        return [f"meta.trace.kind 는 {' 또는 '.join(TRACE_KINDS)}. 입력값: {str(tr)[:40]}"], infos
    rfp = meta.get("rfp") or {}
    reg = {t.get("id"): t for t in rfp.get("tasks", []) if isinstance(t, dict)}
    if not reg:
        fails.append("meta.trace 를 지정한 덱에 meta.rfp.tasks 없음 (요구사항이나 계획서 목차 항목을 등재)")
    pages = {}
    if kind == "plan":
        if not (isinstance(tr.get("doc"), str) and tr["doc"].strip()):
            fails.append("meta.trace.doc 없음 (계획서 대응 표기는 원본의 문서 이름을 지정. 예: 연구개발계획서)")
        for tid, t in reg.items():
            pages[tid] = parse_pages(t.get("pages"))
            if pages[tid] is None:
                fails.append(f"meta.rfp.tasks {tid} 의 pages 는 쪽 범위 (예: \"13\" 또는 \"13-22\"). 입력값: {t.get('pages')}")
    blank = []
    for i, sl in enumerate(slides, 1):
        sid = sl.get("id", "?")
        unknown = [t for t in (sl.get("rfpTasks") or []) if t not in reg]
        if unknown and reg:
            fails.append(f"[{sid}] rfpTasks 의 {', '.join(map(str, unknown))} 은 meta.rfp.tasks 에 없는 항목 (대응 표기에 조판되지 않음. 원문의 표기로 등재하거나 id 를 수정)")
        ids = [t for t in trace_items(sl, rfp) if t in reg]
        tag, tp = sl.get("traceTag"), sl.get("tracePages")
        if tag is not None and not (isinstance(tag, str) and tag.strip()):
            fails.append(f"[{sid}] traceTag 는 빈 값이 아닌 문자열. 입력값: {str(tag)[:30]}")
            tag = None
        if tp is not None:
            span = parse_pages(tp)
            if kind != "plan":
                infos.append(f"[{sid}] tracePages 는 계획서 대응 표기 덱에서만 조판")
            elif span is None:
                fails.append(f"[{sid}] tracePages 는 쪽 범위 (예: \"13\" 또는 \"13-17\"). 입력값: {tp}")
            elif len(ids) != 1:
                fails.append(f"[{sid}] tracePages 는 대응 항목이 1건인 슬라이드에 지정 (대응 항목 {len(ids)}건. 항목별 쪽 범위는 traceTag 에 기재)")
            elif pages.get(ids[0]) and not (pages[ids[0]][0] <= span[0] and span[1] <= pages[ids[0]][1]):
                fails.append(f"[{sid}] tracePages {tp} 가 {ids[0]} 의 pages {reg[ids[0]].get('pages')} 범위 밖")
        if kind == "requirement" and tag:
            lost = [t for t in ids if not tag_covers(tag, str(t))]
            if lost:
                fails.append(f"[{sid}] traceTag 에 대응 요구사항 {', '.join(map(str, lost))} 누락 (고유번호를 직접 쓰거나 범위 표기에 포함)")
        if trace_body(sl, own_n) and not ids and not tag:
            blank.append(f"{i}({sid})")
    if blank:
        infos.append(f"대응 표기 없는 본문 슬라이드 {len(blank)}장: {', '.join(blank)} (대응 원문이 없는 슬라이드. 보고에 포함하여 사용자 확인)")
    return fails, infos


def blocks_of(sl):
    regs = ((sl.get("slots") or {}).get("regions")) or []
    return [b for r in regs for b in (r.get("blocks") or ([r["block"]] if r.get("block") else []))]


def tpl_key(sl):
    """다양성 검사의 구조 단위. composite 는 레시피 이름, 없으면 격자와 블록 구성으로 구분"""
    tpl = sl.get("template") or sl.get("type") or ""
    if tpl != "composite":
        return tpl
    sd = sl.get("slots") or {}
    if sd.get("recipe"):
        return "composite:" + sd["recipe"]
    rows = sd.get("rows") or [{"cols": sd.get("cols") or []}]
    grid = "/".join(str(len(r.get("cols") or [1])) for r in rows)
    return "composite:" + grid + ":" + "+".join(b.get("kind", "?") for b in blocks_of(sl))


def text_only(sl):
    tpl = sl.get("template") or ""
    if tpl in ("bullets", "cards", "task_multi", "conclusion"):
        return True
    if tpl == "composite":
        kinds = {b.get("kind") for b in blocks_of(sl)}
        return bool(kinds) and kinds <= TEXT_BLOCKS
    return False

FAIL_PATTERNS = [
    (r"—|–", "em dash 사용"),
    (r"[가-힣A-Za-z]+(가|이) 아닌 ", "대비 구문(X가 아닌 Y)"),
    (r"(?<![\d~\-])\d+\s?대 (전략|방안|과제|축|원칙|목표|영역)", "숫자 선언(N대 X)"),
    (r"이러한 맥락에서|시사하는 바가 큼|주지하다시피|말할 것도 없이", "의미 공백 표현"),
    (r"획기적|혁신적인|압도적|매우 |매우$|탁월한", "과장 수식어"),
    (r"본 절에서는|앞서 제시한|앞에서 살펴본|다음 슬라이드에서", "메타 서술"),
    (r"배점|채점|방어 논리|결정 장소|귀속", "평가 내부 어휘"),
    (r"(?<![가-힣])히어로|흐린 눈", "스킬 내부 어휘 (설계 단계의 용어. 그 자리에 들어갈 실제 내용을 서술)"),
    (r"누락 없이 반영|빠짐없이 반영", "대응 선언"),
    (r"그리고 |그러나 |하지만 |그러므로 |그렇기 때문에|(?:^|\s)이는 ", "연결어"),  # "줄이는 ", "높이는 " 같은 어미는 제외
    (r"(하는|되는|인) 것을 목적$|것을 목표$|것으로 함$", "서술어를 자른 명사형 (문법 오류. '수립을 목적으로 추진' 형태로 재작성)"),
]
WARN_WORDS = ["맥락", "패러다임", "인사이트", "함의", "축", "층위", "정립", "선제", "선점", "게이트", "매핑", "컨틴전시", "딥다이브", "판정"]
POLITE_END = re.compile(r"(합니다|입니다|됩니다|습니다|십시오)\s*$")
# 회사 사실 정보 자리 표기. 사용자 확인 전에는 이 표기를 유지
FACT_PLACEHOLDERS = ["[회사 확인]", "[실적 확인]", "[인력 확인]", "[전문분야]", "[대표 실적]", "[N]명", "[기관명]", "[발주기관]", "[발주처]", "[과제명]", "[금액]"]
# 제도 워딩 표 (references/wording.md 와 동일). 열 밖 용어 출현 시 WARN
TRACK_TERMS = {
    "rnd": ["전략계획서", "중간평가 자체평가", "특정평가", "종료평가", "자체점검위원회", "성과관리·활용계획", "성과관리 활용계획", "대표성과 소개서", "효과성 분석", "사업기획점검", "사업추진심사", "설계적합성심사", "실태점검"],
    "mgmt": ["경영실적보고서", "경영평가단", "계량지표", "비계량지표", "경영평가 편람"],
    "general": [],
}
# 출처 문자열은 외부 문헌 제목과 자료명을 그대로 인용하므로 문체와 어휘 검사에서 제외 (자리 표기 검사는 유지)
CITATION_KEYS = ("source", "factSource")
# 출처 문자열에도 적용하는 문장 규범. 문장 부호는 인용 뜻을 바꾸지 않고 교체할 수 있음
CITATION_CHECKED = ("em dash 사용",)
# RFP 등록 명칭(meta.rfp.wording 의 standard) 구간을 문장 규범과 비선호 어휘 검사 전에 바꿔 넣는 문자
# Why: RFP 성과품명처럼 바꿀 수 없는 명칭 안의 어휘("귀속" 등)는 오탐. 글자와 공백이 아닌 문자로 가려 명칭 앞뒤 글자가 이어져 새 어휘로 읽히지 않게 함
STANDARD_MASK = "\ufffc"


def mask_standards(tx, standards):
    """RFP 등록 명칭과 정확히 일치하는 구간을 가린 문구. standards 는 긴 명칭부터 정렬 (다른 명칭을 품은 명칭 전체를 가림)"""
    for std in standards:
        tx = tx.replace(std, STANDARD_MASK)
    return tx
# 비R&D 트랙에서 그대로 복제하면 결함인 methods 예시 모듈명
METHODS_EXAMPLE_MODULES = ["대내외 환경분석", "내부현황 및 사례분석", "시사점 및 전략체계 도출", "실행계획 수립", "정책 및 환경 분석", "기존 사업 및 사례 분석", "목표체계 및 논리모형 수립", "타당성 확보", "현황 진단", "갭 분석", "개선안 도출", "환경분석", "현황분석", "정보화 비전 및 전략 수립", "목표모델 설계", "통합 이행계획 수립"]


def texts_of(sl):
    """슬라이드의 모든 문자열 (헤드라인 제외 본문)"""
    out = []
    def walk(v, key=None):
        if isinstance(v, str):
            out.append((key, v))
        elif isinstance(v, list):
            for x in v: walk(x, key)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k in ("id", "template", "type", "chapter", "section", "secNo", "tracker", "notes", "digest", "rfpTasks", "moduleTasks", "evalItems", "bandMode", "kind", "dir", "src", "image", "logo", "photo", "fill", "line", "color", "align", "accent") + TRACE_KEYS:  # 대응 표기 문구는 원문 명칭이므로 문장 검사에서 제외
                    continue
                walk(x, k)
    walk({k: v for k, v in sl.items() if k != "headline"})
    return out


def label_checks(labels):
    """meta.labels 검사. 반환: (fails, warns). 기본값 표(assets/labels.json)에 없는 이름과 형식 오류는 라벨이 적용되지 않으므로 FAIL"""
    fails, warns = [], []
    if labels is None:
        return fails, warns
    if not isinstance(labels, dict):
        return [f"meta.labels 는 {{템플릿 또는 블록: {{슬롯: 라벨}}}} 형식의 객체. 입력값: {str(labels)[:40]}"], warns
    groups = ", ".join(LABEL_DEFAULTS)
    for g, slots in labels.items():
        if g not in LABEL_DEFAULTS:
            why = "라벨 슬롯이 없는 템플릿" if g in TEMPLATES else "알 수 없는 템플릿 또는 블록 이름"
            fails.append(f"meta.labels.{g}: {why}. 지정 가능한 이름: {groups}")
            continue
        known = LABEL_DEFAULTS[g]
        if not isinstance(slots, dict):
            fails.append(f"meta.labels.{g} 는 {{슬롯: 라벨}} 형식의 객체. 슬롯: {', '.join(known)}")
            continue
        for k, v in slots.items():
            path = f"meta.labels.{g}.{k}"
            if k not in known:
                nested = [x for x in known if x.startswith(k + ".")]
                hint = f" (하위 슬롯은 점 경로 키로 지정: {', '.join(nested)})" if nested else ""
                fails.append(f"{path}: 알 수 없는 슬롯{hint}. {g} 의 슬롯: {', '.join(known)}")
                continue
            d = known[k]
            texts = []
            if g == "notation":
                if not (isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)):
                    fails.append(f"{path} 는 문자열 목록 (예: [\"Fuente\", \"Nota\"])")
                    continue
                texts = v
                for x in v:
                    if re.search(r"[:：]\s*$", x): warns.append(f"{path}: 토큰 '{x}' 끝의 콜론 제거 (빌드가 '토큰:' 형태로 인식)")
            elif isinstance(d, list):
                if not (isinstance(v, list) and len(v) == len(d) and all(isinstance(x, str) and x.strip() for x in v)):
                    fails.append(f"{path} 는 문자열 {len(d)}개의 목록 (기본값 {d})")
                    continue
                texts = v
            elif isinstance(d, dict):
                if not isinstance(v, dict):
                    fails.append(f"{path} 는 {{키: 라벨}} 형식의 객체. 키: {', '.join(d)}")
                    continue
                for sk, sv in v.items():
                    if sk not in d: fails.append(f"{path}.{sk}: 알 수 없는 키. 키: {', '.join(d)}")
                    elif not isinstance(sv, str) or not sv.strip(): fails.append(f"{path}.{sk} 는 빈 값이 아닌 문자열")
                    else: texts.append(sv)
            elif not isinstance(v, str):
                fails.append(f"{path} 는 문자열. 입력값: {str(v)[:30]}")
                continue
            elif g == "language":
                if not LANG_TAG_RE.fullmatch(v): fails.append(f"{path} 는 언어 태그 (예: en-US, ko-KR). 입력값: {v}")
                continue
            elif not v.strip() and not (g == "steps" and k == "stepLabel"):
                fails.append(f"{path}: 빈 라벨 (기본값을 쓰려면 키를 생략, 접두어 생략은 steps.stepLabel 만 빈 문자열 허용)")
                continue
            else:
                texts = [v]
                for tok in ("{n}", "{t}", "{p}"):
                    if tok in d and tok not in v: warns.append(f"{path}: 형식 문자열에 {tok} 없음 (기본값 '{d}', 번호나 제목이나 쪽이 빠짐)")
            for tx in texts:
                if re.search(r"—|–", tx): fails.append(f"{path}: em dash 사용 ({tx[:30]})")
    return fails, warns


def point_band_formats(meta, slides):
    """Key Point 밴드의 형식별 슬라이드 id 목록. 반환: (틴트 상자 형식, 라벨 칸 형식)
    라벨 해석 순서는 build.js 와 같음 (free callout 블록 label, 슬라이드 pointLabel, meta.pointLabel, meta.labels.common.pointLabel, 기본값)
    빈 라벨은 틴트 상자 형식, 라벨이 있으면 라벨 칸 형식"""
    labels = meta.get("labels")
    common = labels.get("common") if isinstance(labels, dict) else None
    deck = meta.get("pointLabel") or (common.get("pointLabel") if isinstance(common, dict) else None) or LABEL_DEFAULTS["common"]["pointLabel"]
    tint, labeled = [], []
    for sl in slides:
        own = sl.get("pointLabel") or deck
        names = [own] if sl.get("point") or (sl.get("slots") or {}).get("point") else []
        if (sl.get("template") or sl.get("type") or "free") == "free":
            blocks = sl.get("blocks") or (sl.get("slots") or {}).get("blocks") or []
            names += [b.get("label") or own for b in blocks if isinstance(b, dict) and b.get("kind") == "callout"]
        for name in names:
            (labeled if name else tint).append(sl.get("id"))
    return tint, labeled


def lint(story, ledger=None, story_path=".", layout=None):
    fails, warns = [], []
    meta = story.get("meta", {})
    # 판형은 build.js 와 같이 --layout 인자를 meta.layout 보다 우선
    layout = layout or meta.get("layout") or BASE_LAYOUT
    hl1, hl2 = headline_limits(layout)
    geo = load_own(meta, story_path)
    if (meta.get("ownDeck") or os.environ.get(OWN_ENV)) and geo is None:
        fails.append("추출 슬라이드 경로가 지정되었으나 파일 없음 (meta.ownDeck 또는 IEUM_DECK_OWN 확인)")
    own_n = {s["n"]: s for s in (geo or {}).get("slides", [])}
    # 사용자 지정 테마 색은 build.js 가 색상 코드로 읽으므로 형식을 먼저 확인 (base 는 테마 키 전체의 계산 입력)
    for key, val in (meta.get("themeColors") or {}).items():
        for v in (val if isinstance(val, list) else [val]):
            if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", str(v)):
                fails.append(f"meta.themeColors.{key} 는 6자리 색상 코드 (예: 1B4332). 입력값: {v}")
    warns.extend(theme_contrast_warns(meta.get("themeColors") or {}))
    if meta.get("lineBreak", LINE_BREAKS[0]) not in LINE_BREAKS:
        fails.append(f"meta.lineBreak 는 {' 또는 '.join(LINE_BREAKS)}. 입력값: {meta.get('lineBreak')}")
    if meta.get("footnoteStyle", FOOTNOTE_STYLES[0]) not in FOOTNOTE_STYLES:
        fails.append(f"meta.footnoteStyle 는 {' 또는 '.join(FOOTNOTE_STYLES)}. 입력값: {meta.get('footnoteStyle')}")
    if "footnoteRef" in meta and not isinstance(meta["footnoteRef"], bool):
        fails.append(f"meta.footnoteRef 는 true 또는 false. 입력값: {meta['footnoteRef']}")
    if meta.get("footnoteRef") is True and meta.get("footnoteStyle", FOOTNOTE_STYLES[0]) != FOOTNOTE_STYLES[0]:
        fails.append(f"meta.footnoteRef true 는 번호 표기 덱(meta.footnoteStyle {FOOTNOTE_STYLES[0]})에 지정. 입력값: footnoteStyle {meta.get('footnoteStyle')}")
    # 주석 위첨자 덱 여부 (빌드가 본문의 [^N] 을 위첨자로 조판하는 덱)
    ref_on = meta.get("footnoteRef") is True and meta.get("footnoteStyle", FOOTNOTE_STYLES[0]) == FOOTNOTE_STYLES[0]
    placement = meta.get("sourcePlacement", SOURCE_PLACEMENTS[0])
    if placement not in SOURCE_PLACEMENTS:
        fails.append(f"meta.sourcePlacement 는 {' 또는 '.join(SOURCE_PLACEMENTS)}. 입력값: {placement}")
    if "headlineAccent" in meta and not isinstance(meta["headlineAccent"], bool):
        fails.append(f"meta.headlineAccent 는 true 또는 false. 입력값: {meta['headlineAccent']}")
    emphasis = meta.get("chartEmphasis", CHART_EMPHASES[0])
    if emphasis not in CHART_EMPHASES:
        fails.append(f"meta.chartEmphasis 는 {' 또는 '.join(CHART_EMPHASES)}. 입력값: {emphasis}")
    if "footnoteSourceMark" in meta and not isinstance(meta["footnoteSourceMark"], bool):
        fails.append(f"meta.footnoteSourceMark 는 true 또는 false. 입력값: {meta['footnoteSourceMark']}")
    for s in story.get("slides", []):
        if "footnoteInline" in s and not isinstance(s["footnoteInline"], bool):
            fails.append(f"[{s.get('id')}] footnoteInline 은 true 또는 false. 입력값: {s['footnoteInline']}")
    lf, lw = label_checks(meta.get("labels"))
    fails.extend(lf); warns.extend(lw)
    slides = [apply_layout_patch(s, layout, fails) for s in story.get("slides", [])]
    style = meta.get("headlineStyle", "noun")
    track = meta.get("track", "general")
    rfp = meta.get("rfp", {})
    standards = sorted({wd.get("standard") for wd in rfp.get("wording", []) if isinstance(wd.get("standard"), str) and wd.get("standard")}, key=len, reverse=True)
    ids = [s.get("id") for s in slides]
    for i in ids:
        if ids.count(i) > 1: fails.append(f"[{i}] id 중복")
    run_tpl, run_n = None, 0
    free_n = 0
    for s in slides:
        sid = s.get("id", "?")
        tpl = s.get("template") or s.get("type") or ""
        if not (tpl in TEMPLATES or re.match(r"^own:\d+$", tpl)):
            fails.append(f"[{sid}] 템플릿 {tpl} 미정의")
        elif tpl.startswith("own:") and int(tpl[4:]) not in own_n:
            fails.append(f"[{sid}] {tpl} 사용: 추출 슬라이드에 해당 번호 없음 (추출 슬라이드 미등록이면 파라메트릭 템플릿이나 composite 레시피로 교체)")
        key = tpl_key(s)
        if key == run_tpl: run_n += 1
        else: run_tpl, run_n = key, 1
        if run_n == L.get("sameTemplateRun", 3) + 1: warns.append(f"[{sid}] 같은 구조 {key} {run_n}장 연속 (리듬 단조)")
        if tpl == "free": free_n += 1
        if tpl == "contents":
            n_items = len((s.get("slots") or {}).get("items") or s.get("items") or [])
            if n_items > CONTENTS_ITEMS_MAX:
                fails.append(f"[{sid}] 목차 항목 {n_items}개 > 상한 {CONTENTS_ITEMS_MAX}개 (번호 표기 Ⅰ-Ⅹ, XI, XII 의 범위. 장을 병합하여 {CONTENTS_ITEMS_MAX}개 이하로 구성)")
        for spec in chart_specs(s):
            cf, cw = label_pos_checks(sid, spec)
            fails.extend(cf); warns.extend(cw)
            warns.extend(highlight_warns(sid, spec, emphasis))
        warns.extend(accent_warns(sid, s, meta.get("headlineAccent") is True))
        hl = s.get("headline", "")
        # bandMode blank 는 밴드를 그리지 않으므로 헤드라인 자리가 없음
        if tpl not in BAND_TEMPLATES and not tpl.startswith("own:") and s.get("bandMode") != "blank" and not hl:
            fails.append(f"[{sid}] 헤드라인 없음")
        if tpl.startswith("own:") and not hl and (own_n.get(int(tpl[4:])) or {}).get("mode", "full") != "blank":
            warns.append(f"[{sid}] {tpl} 추출 슬라이드 헤드라인 원문 그대로 사용. headline 지정 권장")
        rf, rw = ref_checks(sid, s, ref_on)
        fails.extend(rf); warns.extend(rw)
        sf, sw = source_checks(sid, s, placement)
        fails.extend(sf); warns.extend(sw)
        if hl:
            n_hl = han_len(ref_plain(hl, ref_on))  # [^N] 은 조판될 글자의 폭으로 셈
            if n_hl > hl2: fails.append(f"[{sid}] 헤드라인 {n_hl:.1f}자(한글 환산) > 2줄 상한 {hl2}자")
            elif n_hl > hl1: warns.append(f"[{sid}] 헤드라인 {n_hl:.1f}자(한글 환산) > 1줄 상한 {hl1}자")
            polite = bool(POLITE_END.search(hl))
            if style == "noun" and polite: fails.append(f"[{sid}] 헤드라인 존댓말 종결 (문체 설정 noun)")
            if style == "polite" and not polite and HANGUL_RE.search(hl): fails.append(f"[{sid}] 헤드라인 명사형 종결 (문체 설정 polite)")
            if re.fullmatch(r"[가-힣A-Za-z ]{2,12}", hl.strip()) and " " not in hl.strip():
                warns.append(f"[{sid}] 헤드라인이 주제 라벨로 보임: {hl}")
        mk = s.get("marker")
        if isinstance(mk, str) and han_len(ref_plain(mk, ref_on)) > L.get("markerTitle", 30): fails.append(f"[{sid}] 마커 {han_len(ref_plain(mk, ref_on)):.1f}자(한글 환산) > {L.get('markerTitle', 30)}")
        for key, tx in texts_of(s) + [("headline", hl)]:
            if not isinstance(tx, str): continue
            if "{{" in tx: fails.append(f"[{sid}] 잔존 슬롯: {tx[:30]}")
            if "[확인" in tx:
                # 미확인 항목은 빌드 후에도 확인 표기를 남겨 두되 완료 보고 전에 해소
                # [회사 확인] 같은 사실 정보 자리 표기는 아래 FACT_PLACEHOLDERS 검사가 1건으로 집계
                (fails if meta.get("final") else warns).append(f"[{sid}] 확인 표기 잔존: {tx[:30]}")
            for ph in FACT_PLACEHOLDERS:
                if ph in tx:
                    (fails if meta.get("final") else warns).append(f"[{sid}] 사용자 확인 대기 항목 '{ph}': {tx[:30]}")
            cited = key in CITATION_KEYS
            norm_tx = mask_standards(REF_RE.sub("", tx), standards)  # 문장 규범과 비선호 어휘는 주석 위첨자 지정을 빼고 RFP 등록 명칭을 가린 문구로 검사 (보고 문구는 원문)
            for pat, name in FAIL_PATTERNS:
                if cited and name not in CITATION_CHECKED: continue
                if name.startswith("숫자 선언") and s.get("allowCount"): continue  # RFP 지정 개수는 allowCount: true 로 예외
                if re.search(pat, norm_tx): fails.append(f"[{sid}] {name}: {tx[:40]}")
            if cited: continue
            for w in WARN_WORDS:
                if re.search(r"(?<![가-힣])" + w + r"(?![가-힣])", norm_tx): warns.append(f"[{sid}] 비선호 어휘 '{w}': {tx[:30]}")
            if key != "headline" and tpl not in BAND_TEMPLATES and POLITE_END.search(REF_RE.sub("", tx)): fails.append(f"[{sid}] 본문 존댓말 종결: {tx[:30]}")
            for wd in rfp.get("wording", []):
                for v in wd.get("variants", []):
                    if v and v in tx: fails.append(f"[{sid}] RFP 워딩 변형 '{v}' (표준 '{wd.get('standard')}')")
            for tr, terms in TRACK_TERMS.items():
                if tr != track:
                    for term in terms:
                        if term in tx: warns.append(f"[{sid}] 트랙 {track} 밖 제도 용어 '{term}': {tx[:30]}")
    # own 슬롯 텍스트 길이: 원문 대비 1.4배 초과는 형제 상자 전체가 축소되므로 경고
    for s in slides:
        tpl = s.get("template") or ""
        if not tpl.startswith("own:") or not isinstance(s.get("slots"), dict): continue
        if not geo: break
        n = int(tpl[4:])
        if n not in own_n: continue
        texts = [atom_text(a) for _, a in own_text_atoms(own_n[n])]
        for k, v in s["slots"].items():
            if not isinstance(v, str) or not v: continue
            orig = None
            if k.startswith("~"): orig = next((t for t in texts if norm_ws(t).startswith(norm_ws(k[1:]))), None)
            elif re.fullmatch(r"t\d+", k) and int(k[1:]) <= len(texts): orig = texts[int(k[1:]) - 1]
            if orig is None:
                if k.startswith("~"): warns.append(f"[{s.get('id')}] {tpl} 슬롯 키 '{k}' 에 맞는 원문 없음")
                continue
            n_o, n_v = han_len(orig, False), han_len(ref_plain(v, ref_on), False)
            if n_o >= 6 and n_v > max(n_o * 1.4, n_o + 6): warns.append(f"[{s.get('id')}] {tpl} 슬롯 '{k}' {n_v:.0f}자 > 원문 {n_o:.0f}자 x1.4 (한글 환산, 형제 상자 축소 유발)")
    if free_n > L.get("freeSlidesMax", 8): warns.append(f"free 슬라이드 {free_n}장 > {L.get('freeSlidesMax', 8)}")
    # 배점 귀속
    items = rfp.get("evalItems", [])
    covered = {}
    for s in slides:
        for e in s.get("evalItems", []): covered.setdefault(e, []).append(s.get("id"))
    body_n = sum(1 for s in slides if (s.get("template") or "") not in BAND_TEMPLATES)
    total = sum(float(it.get("score", 0)) for it in items if not it.get("quantitative")) or 0
    for it in items:
        if it.get("quantitative"): continue
        sl = covered.get(it["id"], [])
        if not sl: fails.append(f"평가항목 {it['id']} {it.get('name', '')} 귀속 슬라이드 0장")
        elif total and body_n:
            sr, wr = float(it.get("score", 0)) / total, len(sl) / body_n
            if wr <= sr / 2 or wr >= sr * 2: warns.append(f"평가항목 {it['id']} 배점 비중 {sr:.0%} 대비 슬라이드 비중 {wr:.0%}")
    # Task 전수 대응
    tasks = rfp.get("tasks", [])
    mtasks = rfp.get("moduleTasks", [])
    proposal = str(meta.get("kind") or "").startswith("proposal") or bool(rfp)
    # 계획서와 RFP 장 구조를 그대로 쓰는 유형은 모듈과 Task 검사를 적용하지 않음
    module_free = str(meta.get("structure") or "") in ("plan", "sections") or str(meta.get("taskType") or "") in ("rnd_plan", "nonrnd_bid")
    if proposal and not tasks: fails.append("meta.rfp.tasks 없음: RFP 과업 세부내용 전건을 T1..Tn 으로 등재할 것")
    if proposal and not mtasks and not module_free:
        fails.append("meta.rfp.moduleTasks 없음: 모듈과 Task 설계를 M{n}-T{m} 으로 등재할 것")
    placed = set(t for m in mtasks for t in m.get("rfp", []))
    if module_free:
        # 모듈을 쓰지 않는 유형은 슬라이드의 rfpTasks 로 전수 대응을 확인
        on_slides = set(t for s in slides for t in s.get("rfpTasks", []))
        for t in tasks:
            if t["id"] not in on_slides:
                fails.append(f"RFP 항목 {t['id']} 대응 슬라이드 없음: {t.get('text', '')[:30]}")
    else:
        for t in tasks:
            if t["id"] not in placed: fails.append(f"RFP 과업 {t['id']} 모듈 Task 미배치: {t.get('text', '')[:30]}")
    OVERVIEW_TPL = {"module_overview"} | own_role(geo, "module_overview")
    appear, appear_all = {}, {}
    for s in slides:
        for t in s.get("moduleTasks", []):
            appear_all.setdefault(t, []).append(s.get("id"))
            # 모듈 개요 슬라이드는 Task 나열이므로 수행계획 슬라이드로 세지 않음
            if (s.get("template") or "") not in OVERVIEW_TPL: appear.setdefault(t, []).append(s.get("id"))
    mods = {}
    for m in mtasks:
        if m["id"] not in appear:
            where = " (모듈 개요에만 나열)" if m["id"] in appear_all else ""
            fails.append(f"Task {m['id']} {m.get('title', '')} 수행계획 슬라이드 미출현{where}")
        if track != "rnd" and any(m.get("title", "") == ex for ex in METHODS_EXAMPLE_MODULES) and not m.get("rfpNamed"):
            warns.append(f"비R&D 트랙에서 methods 예시 모듈명 '{m.get('title')}' 문자 일치 (RFP 명칭이면 rfpNamed: true)")
        mods.setdefault(str(m["id"]).split("-")[0], []).append(m)
    # 모듈 개요와 모듈별 분량
    for mod, items in (sorted(mods.items()) if not module_free else []):
        ov = [s for s in slides if (s.get("template") in OVERVIEW_TPL) and any(str(t).startswith(mod + "-") for t in s.get("moduleTasks", []))]
        if not ov: fails.append(f"모듈 {mod} 개요 슬라이드 없음 (module_overview 로 1장 배치)")
        elif len(ov) > 1: fails.append(f"모듈 {mod} 개요 슬라이드 {len(ov)}장 (모듈당 고유 1장)")
        elif len(ov[0].get("moduleTasks", [])) < len(items):
            fails.append(f"모듈 {mod} 개요 슬라이드에 Task {len(ov[0].get('moduleTasks', []))}건만 표기 (설계 {len(items)}건 전건 표기)")
        n_sl = len({sid for m in items for sid in appear.get(m["id"], [])})
        if n_sl < L.get("moduleSlidesMin", 2): warns.append(f"모듈 {mod} 슬라이드 {n_sl}장 (권장 하한 {L.get('moduleSlidesMin', 2)}장)")
        if n_sl > L.get("moduleSlidesMax", 8): warns.append(f"모듈 {mod} 슬라이드 {n_sl}장 (권장 상한 {L.get('moduleSlidesMax', 8)}장)")
    # 번호와 기호 중복: 밴드가 붙이는 번호를 텍스트에서 반복하면 두 번 표시됨
    for sl in slides:
        sec = str(sl.get("section") or "").strip()
        no = str(sl.get("secNo") or "").strip()
        if no and sec.startswith(no):
            warns.append(f"[{sl.get('id')}] 절 번호 중복 (secNo '{no}' 와 section '{sec[:16]}')")
        elif re.match(r"^\d+[.)]\s", sec) and no:
            warns.append(f"[{sl.get('id')}] 절 번호 중복 (section 이 번호로 시작: '{sec[:16]}')")
        for k, v in ((sl.get("slots") or {}).items() if isinstance(sl.get("slots"), dict) else []):
            items = v if isinstance(v, list) else None
            if not items: continue
            lead = [x for x in items if isinstance(x, str) and re.match(r"^\s*([-·•▪○□※*]|\d+[.)])\s", x)]
            if lead:
                warns.append(f"[{sl.get('id')}] 불릿 기호 중복 (슬롯 '{k}' 항목이 기호로 시작: '{lead[0][:16]}')")
                break

    # 모듈 절 제목 표기: 절 번호 뒤 마침표와 중복되지 않도록 [Module N] 형식
    for sl in slides:
        sec = str(sl.get("section") or "")
        if re.match(r"^Module\s*\d+\s*[.·]", sec):
            warns.append(f"[{sl.get('id')}] 모듈 절 제목 '{sec[:20]}' (권장 표기 [Module N] 모듈명)")
        for it in ((sl.get("slots") or {}).get("items") or []):
            if isinstance(it, str) and re.match(r"^Module\s*\d+\s*[.·]", it):
                warns.append(f"[{sl.get('id')}] 목차·간지 모듈 항목 '{it[:20]}' (권장 표기 [Module N] 모듈명)")
                break

    # 대상 지칭어 혼용: 한 발표자료 안에서는 하나로 통일
    SUBJ = ["본 과업", "본 연구", "본 과제", "본 사업", "본 프로젝트", "본 보고서"]
    found = Counter()
    for sl in slides:
        pool = [sl.get("headline") or ""] + [v for _, v in texts_of(sl)]
        for tx in pool:
            for w in SUBJ:
                if w in tx: found[w] += 1
    if len(found) > 1:
        warns.append(f"대상 지칭어 혼용 {dict(found)} (하나로 통일할 것)")
    # 리더 호칭 혼용: 과업마다 부르는 이름이 다르므로 한 발표자료 안에서는 하나로 통일
    LEADER = {
        "총괄": ["총괄책임자", "연구책임자", "과제책임자", "사업책임자", "총괄PM"],
        "품질": ["품질관리자", "품질책임자", "품질담당자"],
    }
    # 추출 슬라이드 원문에는 조사 대상 의미의 "연구책임자" 가 있으므로 수행조직과 책임자 프로필 슬라이드만 본다
    ORG_T = {"org", "orgchart", "staff_card"} | own_role(geo, "org_project") | own_role(geo, "people_table") | own_role(geo, "pm_profile") | own_role(geo, "collaboration")
    org_slides = [sl for sl in slides if (sl.get("template") or "") in ORG_T or ((sl.get("slots") or {}).get("recipe") in ORG_RECIPES)]
    for kind, names in LEADER.items():
        hit = Counter()
        for sl in org_slides:
            pool = [sl.get("headline") or "", sl.get("section") or "", sl.get("marker") or ""] + [v for _, v in texts_of(sl)]
            for tx in pool:
                for w2 in names:
                    if w2 in tx: hit[w2] += 1
        if len(hit) > 1:
            warns.append(f"{kind} 리더 호칭 혼용 {dict(hit)} (RFP 표기로 하나를 골라 통일할 것)")
    # Key Point 밴드 형식 혼용: 슬라이드마다 요약 문장 자리의 모양이 달라지므로 한 발표자료 안에서는 하나로 통일
    tint, labeled = point_band_formats(meta, slides)
    if tint and labeled:
        warns.append(f"Key Point 밴드 형식 혼용 {{'틴트 상자': {tint}, '라벨 칸': {labeled}}} (덱 전체를 한 형식으로 통일)")
    # 제안 외 산출물에 추출 슬라이드의 과업 라벨이 남은 경우
    if not proposal:
        for sl in slides:
            for k, v in texts_of(sl):
                if isinstance(v, str) and re.search(r"과업(의|\s|$)", v) and not re.search(r"과업지시서|과업 세부내용|과업 내용", v):
                    warns.append(f"[{sl.get('id')}] 제안 외 산출물에 '과업' 라벨 잔존 ('{v[:14]}') → 대상 지칭어로 치환")
                    break

    # 지칭어를 바꿨는데 본문 라벨에 과업이 남은 경우
    main = found.most_common(1)[0][0] if found else None
    if main and main != "본 과업":
        word = main.replace("본 ", "")
        for sl in slides:
            for k, v in texts_of(sl):
                if isinstance(v, str) and re.search(r"과업(의|\s|$)", v) and not re.search(r"과업지시서|과업 세부내용|과업 내용", v):
                    warns.append(f"[{sl.get('id')}] 본문 라벨에 '과업' 잔존 ('{v[:14]}') → '{word}' 로 치환 검토")
                    break

    for sl in slides:
        if "본 기획" in (sl.get("headline") or ""):
            warns.append(f"[{sl.get('id')}] '본 기획' 표기 (기획연구도 본 연구 또는 본 과업으로 지칭)")

    # 주석을 불릿 항목으로 넣은 경우: 주석 슬롯이나 source 로 옮길 것
    # meta.labels.notation.source 로 추가한 토큰("토큰:")도 주석 표기로 봄 (build.js 와 같은 규칙)
    lab = meta.get("labels") if isinstance(meta.get("labels"), dict) else {}
    src = lab["notation"].get("source") if isinstance(lab.get("notation"), dict) else None
    extra = [str(t).strip() for t in src if str(t).strip()] if isinstance(src, list) else []
    extra_note = re.compile(r"^\s*(?:" + "|".join(re.escape(t) for t in extra) + r")\s*[:：]") if extra else None
    for sl in slides:
        for k, v in texts_of(sl):
            # 슬라이드 footnoteLabel, sourceLabel 은 meta.labels.common 과 같은 라벨 설정값이므로 이 검사에서만 제외
            # texts_of() 에서 빼지 않는 이유: em dash 와 자리 표기 검사는 라벨에도 적용 (label_checks 의 meta.labels em dash 검사와 같은 기준)
            if k in ("note", "notes", "source", "caption", "footnotes", "footnoteLabel", "sourceLabel"): continue  # 주석 슬롯은 정상
            if isinstance(v, str) and (re.match(r"^\s*(※|출처\s*:|자료\s*:|[Ss]ources?\s*:|[Nn]otes?\s*:)", v) or (extra_note and extra_note.match(v))):
                warns.append(f"[{sl.get('id')}] 본문 항목에 주석 표기 ('{v[:16]}') → note 슬롯이나 source 로 이동 권장")
                break

    # 표의 빈 셀: 병합 의도로 보이는 빈 셀이 merged 지정 없이 남으면 표가 깨져 보임
    for sl in slides:
        sd = sl.get("slots") or {}
        for key in ("rows", "table"):
            tb = sd.get(key)
            rows = tb.get("rows") if isinstance(tb, dict) else tb
            if not isinstance(rows, list) or len(rows) < 2: continue
            if sd.get("merged") or (isinstance(tb, dict) and tb.get("merged")): continue
            ncol = max((len(r) for r in rows if isinstance(r, list)), default=0)
            hit = False
            for c in range(min(ncol, 2)):  # 앞쪽 분류 열만 검사
                blanks = 0
                for r in rows:
                    if not isinstance(r, list) or c >= len(r): continue
                    if str(r[c]).strip() == "": blanks += 1
                if blanks >= 2:
                    warns.append(f"[{sl.get('id')}] 표 {c + 1}열에 빈 셀 {blanks}개 (병합 의도면 merged 로 지정, 아니면 값을 채울 것)")
                    hit = True
                    break
            if hit: break

    # 배경과 목적의 분량: 리드와 근거가 많으면 좌측 셰브론 안에서 넘침
    for sl in slides:
        if (sl.get("template") or "") != "purpose": continue
        leads = ((sl.get("slots") or {}).get("leads") or [])
        subs = sum(len([x for x in (l or {}).get("sub", []) if x]) for l in leads)
        if len(leads) > 4:
            warns.append(f"[{sl.get('id')}] 배경과 목적 리드 {len(leads)}개 (3-4개 권장)")
        elif len(leads) + subs > 12:
            warns.append(f"[{sl.get('id')}] 배경과 목적 항목 {len(leads) + subs}개 (리드와 근거 합계 12개 이하 권장)")

    # 추출 슬라이드 슬롯 치환 분량: 치환 문구가 상자를 넘침 (원문보다 크게 길어진 경우가 대부분)
    if geo:
        for sl in slides:
            tpl = str(sl.get("template") or "")
            if not tpl.startswith("own:") or not isinstance(sl.get("slots"), dict): continue
            own = own_n.get(int(tpl.split(":")[1]))
            if not own: continue
            plain_slots = {k: ref_plain(v, ref_on) if isinstance(v, str) else v for k, v in sl["slots"].items()}  # [^N] 은 조판될 글자의 폭으로 잼
            over = [f"{t.replace(chr(10), ' ')[:10]}→{n}줄" for t, n in own_overflows(own, plain_slots, layout, geo)]
            if over:
                warns.append(f"[{sl.get('id')}] {tpl} 치환 문구가 상자 용량 초과 {over[:3]} (글자 수를 줄이거나 항목 수를 줄일 것. 글꼴 축소로 대응하지 않음)")

    # 배경과 목적 장표의 근거 항목 줄바꿈: 근거가 항목 본문에 붙어 ※ 없이 조판됨 (시각 확인은 SKILL.md 시각 검수 절차가 담당)
    for sl in slides:
        if (sl.get("template") or "") != "purpose": continue
        leads = (sl.get("slots") or {}).get("leads") or []
        if any("\n" in str(x) for l in leads for x in ((l or {}).get("sub") or []) if isinstance(x, str)):
            warns.append(f"[{sl.get('id')}] 배경과 목적의 근거 항목에 줄바꿈 (근거는 note 슬롯으로 옮겨 ※ 를 붙일 것)")

    # 자동 접두 중복: steps 의 title 과 process 의 모듈명에 빌더가 붙이는 접두를 다시 쓰면 두 번 표시됨
    for sl in slides:
        sd = (sl.get("slots") or {})
        if sd.get("stepLabel") == "":
            pass  # 접두를 끈 경우 title 에 자체 번호를 쓸 수 있음
        else:
          for x in (sd.get("steps") or []):
            t = str((x or {}).get("title") or "")
            if re.match(r"^\s*(STEP|Step)\s*\d*[.)]?\s", t) or re.match(r"^\s*\d+[.)]\s", t):
                warns.append(f"[{sl.get('id')}] steps title 에 접두 중복 ('{t[:16]}') → 접두 없이 제목만 기재하거나 stepLabel 을 \"\" 로 지정")
                break
        for x in (sd.get("modules") or [] if (sl.get("template") or "") == "process" else []):
            t = str((x or {}).get("title") or "")
            if re.match(r"^\s*(M\d+|Module\s*\d+)[-.\s]", t):
                warns.append(f"[{sl.get('id')}] process 모듈명에 접두 중복 ('{t[:16]}') → id 필드로 분리")
                break

    # 절 번호 표기: 마침표 없이 숫자만 쓰면 제목과 붙어 보임
    for sl in slides:
        no = str(sl.get("secNo") or "").strip()
        if no and re.fullmatch(r"[0-9IVXivx①-⑮]+", no):
            warns.append(f"[{sl.get('id')}] 절 번호 '{no}' 에 마침표 없음 (빌더가 '{no.lstrip('0') or no}.' 로 보정)")

    # 번호와 제목 사이 공백 누락: "1.목차" 처럼 붙여 쓰면 읽기 나쁨
    for sl in slides:
        cands = [sl.get("section"), sl.get("marker"), sl.get("headline")]
        cands += [v for _, v in texts_of(sl) if isinstance(v, str)]
        for v in cands:
            # 날짜("2023. 2.)"), 소수, 버전 표기는 제외 (번호 뒤 닫는 괄호와 문장부호는 붙여 씀)
            m = re.search(r"(^|\s)(\d{1,2}|[IVX]+|[①-⑮])[.)](?![\d\s)\]}」』,.])\S", v.strip()) if isinstance(v, str) else None
            if m and not re.search(r"\d{4}\.\d|\d\.\d", v):
                # 검사에 걸린 위치 앞뒤를 보여 주어 긴 문구에서도 고칠 곳을 찾게 함
                s = v.strip()
                warns.append(f"[{sl.get('id')}] 번호 뒤 공백 없음 ('{s[max(0, m.start(2) - 8):m.end() + 8]}')")
                break

    # task_multi 는 분량 제한을 선언한 경우에만 허용 (묶음 카드 반복은 변별력 결함)
    for sl in slides:
        if (sl.get("template") or "") != "task_multi": continue
        if not meta.get("pageLimit"):
            fails.append(f"[{sl.get('id')}] task_multi 는 분량 제한 과업에서만 사용 (meta.pageLimit 를 지정하거나 Task 마다 개별 슬라이드로 분리)")

    # 본문 슬라이드 전체 다양성: 밴드 슬라이드를 뺀 본문에서 템플릿 종류가 적으면 단조로움
    BAND_TPL = ("cover", "contents", "divider", "end", "digest")
    body_slides = [s for s in slides if (s.get("template") or "") not in BAND_TPL]
    if len(body_slides) >= 8:
        kinds_all = len({tpl_key(s) for s in body_slides})
        need_all = max(3, int(len(body_slides) * L.get("deckVarietyRatio", 0.3)))
        if kinds_all < need_all:
            warns.append(f"본문 슬라이드 {len(body_slides)}장에 템플릿 {kinds_all}종 < 권장 {need_all}종 (같은 구조 반복은 단조로움)")
        top = Counter(tpl_key(s) for s in body_slides).most_common(1)[0]
        if top[1] > len(body_slides) * L.get("deckTemplateShareMax", 0.4):
            warns.append(f"템플릿 '{top[0]}' 이 본문 {top[1]}/{len(body_slides)}장 사용 (한 템플릿 편중)")
        # 불릿만으로 채운 슬라이드 비중: 표와 차트와 도식이 없는 장표가 절반을 넘으면 경고
        text_only_n = [s for s in body_slides if text_only(s)]
        if len(text_only_n) > len(body_slides) * L.get("bulletOnlyShareMax", 0.5):
            warns.append(f"불릿 패널만 쓴 슬라이드 {len(text_only_n)}/{len(body_slides)}장 (표, 차트, 도식으로 전환할 내용을 검토)")
        for ch in {s.get("chapter") for s in body_slides if s.get("chapter")}:
            cs = [s for s in body_slides if s.get("chapter") == ch]
            if len(cs) >= 5 and len({tpl_key(s) for s in cs}) <= 1:
                warns.append(f"장 '{ch}' 의 {len(cs)}장이 한 템플릿 (장 안에서도 구조를 바꿀 것)")

    # Task 슬라이드 다양성: 수행계획 슬라이드가 한 템플릿으로 반복되면 변별력 결함
    task_slides = [s for s in slides if s.get("moduleTasks") and (s.get("template") or "") not in OVERVIEW_TPL]
    if len(task_slides) >= 3:
        tpls = [tpl_key(s) for s in task_slides]
        kinds = len(set(tpls))
        need = max(2, int(len(task_slides) * L.get("taskVarietyRatio", 0.5)))
        if kinds == 1:
            fails.append(f"Task 슬라이드 {len(task_slides)}장이 모두 '{tpls[0]}' 한 구조 (Task 마다 내용에 맞는 템플릿이나 composite 레시피를 선택할 것)")
        elif kinds < need:
            warns.append(f"Task 슬라이드 템플릿 {kinds}종 < 권장 {need}종 (같은 구조 반복은 변별력 저하)")
        for mod, items in sorted(mods.items()):
            ms = [s for s in task_slides if any(str(t).startswith(mod + "-") for t in s.get("moduleTasks", []))]
            if len(ms) >= 3 and len({tpl_key(s) for s in ms}) == 1:
                warns.append(f"모듈 {mod} 의 Task 슬라이드 {len(ms)}장이 같은 템플릿 (모듈 안에서도 구조를 바꿀 것)")

    # Task 슬라이드 묶음 상한: 1장에 Task 1개가 기본, 분량 제한 시 3개까지
    for sl in slides:
        if (sl.get("template") or "") in OVERVIEW_TPL: continue
        n = len(sl.get("moduleTasks", []))
        if n > L.get("tasksPerSlideMax", 4):
            fails.append(f"[{sl.get('id')}] 한 슬라이드에 Task {n}건 (상한 {L.get('tasksPerSlideMax', 4)}건. 슬라이드를 분리할 것)")
        elif n >= 3:
            warns.append(f"[{sl.get('id')}] 한 슬라이드에 Task {n}건 (분량 여유가 있으면 Task 1건 단위로 분리 권장)")
    # Task 연번 결번: 같은 모듈 안에서 T1..Tn 중 슬라이드가 없는 번호를 지목
    for mod, items in sorted(mods.items()):
        nums = []
        for m in items:
            mm = re.search(r"-T(\d+)$", str(m["id"]))
            if mm: nums.append((int(mm.group(1)), m))
        nums.sort()
        for n, m in nums:
            if m["id"] not in appear:
                fails.append(f"{mod}-T{n} '{m.get('title', '')}' 수행계획 슬라이드 결번 (앞뒤 Task 는 존재)")
        seq = [n for n, _ in nums]
        if seq and sorted(seq) != list(range(1, len(seq) + 1)):
            warns.append(f"모듈 {mod} Task 번호 불연속 {seq} (T1 부터 연속 부여 권장)")
    # RFP 과업 대비 Task 축약률
    if tasks and mtasks and len(mtasks) < len(tasks) * 0.6:
        warns.append(f"RFP 과업 {len(tasks)}건 대비 설계 Task {len(mtasks)}건 (통합 사유를 00_strategy.md 에 기록)")
    # 회사 사실 정보 슬라이드는 사용자 확인 근거를 기록
    FACT_TPL = {"staff_card", "features"} | own_role(geo, "company_fact") | own_role(geo, "people_table") | own_role(geo, "pm_profile")
    for sl in slides:
        tpl = sl.get("template") or ""
        if tpl not in FACT_TPL and (sl.get("slots") or {}).get("recipe") not in FACT_RECIPES: continue
        if not sl.get("factSource"):
            warns.append(f"[{sl.get('id')}] 회사 사실 정보 슬라이드에 factSource 없음 (사용자 제공 자료명이나 확인 일자를 기재)")

    # 수행조직도(org)와 투입인력표(staff_card, 투입인력 표)의 정합
    # 인력 인식 형식 1 (인력 칸): 수행조직도의 pm, qa, 팀원 칸, 머리 행에 성명 열이 있는 표의 성명 칸, 라벨이 성명인 행, staff_card 의 name
    #   칸 값 앞의 성명을 직급과 관계없이 읽음 ("김수연 부사장" → 김수연). 두 슬라이드가 같은 기준으로 성명을 읽어야 명단 비교가 성립
    # 인력 인식 형식 2 (자유 문장): "[인력A]" 와 "성명 + 컨설팅 직급" 문자열
    # 영문 성명: 대문자로 시작하는 2-3어절("Jane Kim"). 인력 칸은 앞 성명, 자유 문장은 "Jane Kim, Senior Consultant" 처럼 쉼표 뒤 직급이 붙은 경우만 읽음
    NOT_NAME = r"(?!총괄|품질|자문|담당|참여|연구|프로젝|분야|전문|외부|내부|전담|현장|미정)"
    ROLE_EN = "|".join(map(re.escape, sorted(STAFF_TITLES_EN, key=len, reverse=True)))
    ROLE = "|".join(map(re.escape, sorted(STAFF_TITLES_KO, key=len, reverse=True))) + "|(?i:" + ROLE_EN + ")"
    LATIN_NAME = r"[A-Z][A-Za-z'’.-]+(?:\s[A-Z][A-Za-z'’.-]+){1,2}?"
    NAME = re.compile(r"\[인력[A-Z0-9]*\]|(?<![가-힣])" + NOT_NAME + r"[가-힣]{2,4}(?=\s+(?:" + ROLE + r")(?![가-힣A-Za-z]))"
                      + r"|(?<![A-Za-z])" + LATIN_NAME + r"(?=,\s*(?:" + ROLE_EN + r")\b)")
    LEAD_NAME = re.compile(r"^\s*(\[인력[A-Z0-9]*\]|" + NOT_NAME + r"[가-힣]{2,4})(?=\s|\(|$)")
    LEAD_NAME_EN = re.compile(r"^\s*(" + LATIN_NAME + r")(?=\s*(?:,|\(|$)|\s+(?:" + ROLE_EN + r")\b)")
    # 영문 직급 자체나 직급 낱말로 끝나는 문구("Business Analyst")는 성명으로 보지 않음
    EN_TITLE_TAIL = re.compile(r"\b(?:" + "|".join(sorted({t.split()[-1] for t in STAFF_TITLES_EN})) + r")$")
    NAME_HEAD = re.compile(r"^(성명|이름|name)$", re.I)
    # 띄어 쓴 직급의 앞말(선임 컨설턴트의 선임, 고문 컨설턴트의 고문)이 성명으로 잡히지 않도록 제외
    TITLE_WORDS = {w for t in STAFF_TITLES_KO for w in t.split()} | {"선임", "수석", "책임", "주임", "전임", "시니어", "초빙", "겸임", "고문"}

    def lead_name(v):
        """인력 칸 값의 앞 성명. 병합 정보가 있는 표 셀 사전은 text 를 읽음. 성명이 없으면 None"""
        text = v.get("text") if isinstance(v, dict) else v
        m = (LEAD_NAME.match(text) or LEAD_NAME_EN.match(text)) if isinstance(text, str) else None
        return m.group(1) if m else None

    def names_of(sl):
        out = set()
        def walk(v):
            if isinstance(v, str):
                out.update(NAME.findall(v))
            elif isinstance(v, list):
                for x in v: walk(x)
            elif isinstance(v, dict):
                head, rows = v.get("head"), v.get("rows")
                if isinstance(head, list) and isinstance(rows, list):
                    cols = [i for i, h in enumerate(head) if NAME_HEAD.match(str(h).strip())]
                    for r in rows:
                        for i in cols:
                            if isinstance(r, list) and i < len(r): out.add(lead_name(r[i]))
                if "role" in v: out.add(lead_name(v.get("name")))  # staff_card 인력
                if NAME_HEAD.match(str(v.get("label", "")).strip()): out.add(lead_name(v.get("text")))  # labeled 블록의 성명 행
                for x in v.values(): walk(x)
        slots = sl.get("slots") or {}
        if (sl.get("template") or "") == "org":
            members = [m for t in (slots.get("teams") or []) for m in (t.get("members") or [])]
            out.update(lead_name(x) for x in [slots.get("pm"), slots.get("qa"), *members])
        walk(slots)
        walk(sl.get("blocks") or [])
        return {x for x in out if x and not ROLE_LABEL.match(x) and x not in TITLE_WORDS and not EN_TITLE_TAIL.search(x)}

    ROLE_LABEL = re.compile(r"^(총괄책임자|품질관리자|자문위원회|품질관리|발주기관|발주처|프로젝트)")

    PEOPLE_OWN = own_role(geo, "people_table")

    def is_staff(sl):
        tpl = sl.get("template") or ""
        if tpl == "staff_card" or tpl in PEOPLE_OWN: return True
        txt = str(sl.get("marker", "")) + str(sl.get("section", "")) + str(sl.get("headline", ""))
        return tpl in ("table", "composite") and re.search(r"투입\s?인력|인력 계획|참여인력|(?i:staffing|project staff|key staff|staff plan)", txt)

    org_sl = [s for s in slides if (s.get("template") or "") in ({"org"} | own_role(geo, "org_project"))]
    staff_sl = [s for s in slides if is_staff(s)]
    if org_sl and not staff_sl: fails.append("수행조직도만 있고 투입인력 슬라이드 없음 (조직도와 투입인력표는 한 세트)")
    if staff_sl and not org_sl: fails.append("투입인력 슬라이드만 있고 수행조직도 없음 (조직도와 투입인력표는 한 세트)")
    if org_sl and staff_sl:
        org_names = set().union(*[names_of(s) for s in org_sl])
        staff_names = set().union(*[names_of(s) for s in staff_sl])
        if org_names and staff_names:
            # 두 슬라이드의 인력 집합은 같은 정보의 다른 표현이므로 완전 일치
            miss = staff_names - org_names
            if miss: fails.append(f"투입인력표의 {sorted(miss)} 이(가) 수행조직도에 미표기 (두 슬라이드의 인력은 완전 일치)")
            extra = org_names - staff_names
            if extra: fails.append(f"수행조직도의 {sorted(extra)} 이(가) 투입인력표에 미표기 (두 슬라이드의 인력은 완전 일치)")
        elif not staff_names:
            warns.append("투입인력 슬라이드에서 인력 항목을 찾지 못함 ([인력A] 형식이나 성명과 직급 형식으로 기재)")
        for st in staff_sl:
            if (st.get("template") or "") not in PEOPLE_OWN: continue
            filled = {int(m.group(1)) for k in (st.get("slots") or {}) for m in [re.match(r"tb1\.r(\d+)c\d+$", k)] if m and str((st.get("slots") or {})[k]).strip()}
            if filled and max(filled) < 11 and len(filled) < max(filled):
                warns.append(f"[{st.get('id')}] 투입인력 표에 중간 빈 행 존재 (행 {sorted(set(range(1, max(filled) + 1)) - filled)})")
        teams = [t for s in org_sl for t in ((s.get("slots") or {}).get("teams") or [])]
        org_mod = set()
        for s in org_sl:
            for t in ((s.get("slots") or {}).get("teams") or []): org_mod.add(str(t.get("name", "")))
            for k, v in (s.get("slots") or {}).items():
                if isinstance(v, str) and re.match(r"^\s*Module\s*\d", v): org_mod.add(v.strip())
        if org_mod and len(org_mod) < len(mods):
            fails.append(f"수행조직도 모듈 상자 {len(org_mod)}개 < 설계 모듈 {len(mods)}개 (모듈 전건을 상자로 표기)")
        if teams and len(teams) > 8: warns.append(f"수행조직도 모듈 상자 {len(teams)}개 (2행 배치 상한 8개)")
    # 대응 표기 (INFO 는 main 이 trace_checks 로 다시 구해 출력)
    fails.extend(trace_checks(meta, slides, own_n)[0])
    # 섹션대장
    if ledger is not None:
        lids = [x.get("id") for x in ledger.get("slides", [])]
        if lids != ids:
            fails.append(f"섹션대장 슬라이드 목록 불일치: 대장 {len(lids)}장, storyboard {len(ids)}장, 차이 {sorted(set(lids) ^ set(ids))[:6]}")
    return fails, warns


def inline_slides(story):
    """주석과 출처 행을 이어 쓴 슬라이드 (footnoteInline). 슬라이드 번호(id) 목록
    WHY: 이어 쓰기는 줄 나눔 형태의 예외이므로 작성 모델이 고른 슬라이드를 사용자가 확인할 수 있게 보고"""
    return [f"{i}({s.get('id') or '-'})" for i, s in enumerate(story.get("slides", []), 1) if s.get("footnoteInline") is True]


def info_lines(story, story_path="."):
    """사용자 확인용 보고 문구 (검사 결과에 넣지 않음). 대응 표기 없는 본문 슬라이드, 조판되지 않는 대응 표기 필드와 주석 위첨자 지정, 요소 아래 표시 덱의 하단 출처"""
    meta = story.get("meta") or {}
    own_n = {s["n"]: s for s in (load_own(meta, story_path) or {}).get("slides", [])}
    out = trace_checks(meta, story.get("slides", []), own_n)[1]
    kept = bottom_source_slides(story)
    if kept: out.append(f"하단에 출처가 있는 슬라이드 {len(kept)}장: {', '.join(kept)} (요소 아래 표시 덱. 헤드라인이나 여러 요소가 함께 인용하는 출처인지 확인)")
    n_ref = ref_ignored(story)
    if n_ref: out.append(f"주석 위첨자 지정 [^N] {n_ref}건은 조판되지 않음 (meta.footnoteRef 가 true 인 번호 표기 덱에서만 조판)")
    return out


def main():
    args = sys.argv[1:]
    if not args: raise SystemExit(__doc__)
    story = json.load(open(args[0], encoding="utf-8"))
    ledger = json.load(open(args[args.index("--ledger") + 1], encoding="utf-8")) if "--ledger" in args else None
    layout = args[args.index("--layout") + 1] if "--layout" in args else None
    fails, warns = lint(story, ledger, args[0], layout)
    for f in fails: print("FAIL", f)
    for w in warns: print("WARN", w)
    inline = inline_slides(story)
    if inline: print(f"INFO 주석 이어 쓰기 슬라이드 {len(inline)}장: {', '.join(inline)} (footnoteInline. 보고에 포함하여 사용자 확인)")
    infos = info_lines(story, args[0])
    for x in infos: print("INFO", x)
    print(f"lint: FAIL {len(fails)} WARN {len(warns)} slides {len(story.get('slides', []))}")
    if "--report" in args:
        json.dump({"fails": fails, "warns": warns, "footnoteInline": inline, "infos": infos}, open(args[args.index("--report") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 경고도 기본은 실패로 처리. 사유를 적어 통과시키려면 --allow-warn "사유" 를 붙임
    allow = args[args.index("--allow-warn") + 1] if "--allow-warn" in args else None
    if fails:
        sys.exit(1)
    if warns and not allow:
        print("lint: WARN 이 남아 실패로 처리. 조치하거나 --allow-warn \"유지 사유\" 를 붙여 통과시킬 것")
        sys.exit(1)
    if warns and allow:
        print(f"lint: WARN {len(warns)}건 유지 (사유: {allow})")
    sys.exit(0)


if __name__ == "__main__":
    main()
