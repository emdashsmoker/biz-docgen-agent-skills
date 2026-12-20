#!/usr/bin/env python3
"""docx_report.py: 공통 조판 계층의 결과를 docx로 기록하는 작성기.

구성: 원고 파싱, 인라인 표기, 표 배치 산정(열 폭, 행 높이, 병합, 정렬, 괘선 변), 그림 크기, 표지와 목차 순서는
hwpx_report.py의 형식 무관 함수를 그대로 쓴다. 이 파일은 그 결과를 Word 문서 요소로 옮기는 일만 담당한다.
양식 수치(글꼴, 크기, 정렬, 여백, 줄 간격, 계위 기호, 쪽 설정)는 호출부가 넘기는 spec에서만 읽는다.
Why python-docx: 패키지 부품, 관계, 그림, 머리말과 꼬리말은 라이브러리에 맡기고 API가 없는 서식
(글머리 정의, 셀 괘선과 채움, 셀 여백, 필드, 각주 부품)만 OOXML 요소로 보강하여 Word 호환 결함을 줄인다.
동작 확인 환경: python-docx 1.2.0, lxml 6.x, LibreOffice 24.x(렌더 검수)
"""
from __future__ import annotations

import copy
import io
import math
import os
import sys
from datetime import datetime
from xml.sax.saxutils import escape

import hwpx_report as lib
import toc_refs

try:
    from docx import Document
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
    from docx.opc.constants import CONTENT_TYPE as CT, RELATIONSHIP_TYPE as RT
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Emu, Pt, RGBColor, Twips
except ImportError:  # 조판 시점에만 필요. hwpx 전용 경로는 python-docx 없이 동작
    Document = None

# ═══════════════════════════════════════════════════════════════════════
# 설정부: 단위 환산과 Word 전용 보정값
# ═══════════════════════════════════════════════════════════════════════
HU_PER_TWIP = 5            # HWPUNIT(1/7200 inch) → twip(1/1440 inch)
EMU_PER_HU = 127           # HWPUNIT → EMU(1/914400 inch)
HU_PER_PT = 100
TWIP_PER_PT = 20
EIGHTHS_PER_MM = 8 * 72 / 25.4   # 괘선 굵기 w:sz 단위(1/8 pt)
SPACER_MIN_TWIP = 20       # 간격 문단 최소 높이(1pt). Word는 두 표 사이에 문단이 없으면 표를 합침
JC = {"LEFT": WD_ALIGN_PARAGRAPH.LEFT, "CENTER": WD_ALIGN_PARAGRAPH.CENTER, "RIGHT": WD_ALIGN_PARAGRAPH.RIGHT,
      "JUSTIFY": WD_ALIGN_PARAGRAPH.JUSTIFY, "DISTRIBUTE": WD_ALIGN_PARAGRAPH.DISTRIBUTE} if Document else {}
FOOTNOTE_SUFFIX = ")"      # 각주 번호 뒤 글자. hwpx 각주 번호 형식(숫자와 닫는 괄호)과 같게 둠
TABLE_IN_MARGIN = (510, 510, 141, 141)          # 표 기본 셀 여백 좌, 우, 위, 아래 (python-hwpx 표 기본값과 같음)
NOTE_BOOKMARK_PREFIX = "_RefNote"   # 출처 각주 통합에서 첫 각주 참조를 감싸는 책갈피 이름의 접두 (뒤에 각주 순번)
TOC_BOOKMARK_ID_BASE = 1000000      # 목차 책갈피 id 시작값. 각주 통합용 책갈피 id(각주 순번, 1부터)와 겹치지 않는 범위
# 서식 요소의 스키마 순서. Word는 순서가 어긋난 요소를 손상으로 인식함
TCPR_ORDER = ("cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap", "tcMar",
              "textDirection", "tcFitText", "vAlign", "hideMark")
TBLPR_ORDER = ("tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize", "tblW",
               "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook")
RPR_ORDER = ("rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike", "outline", "shadow",
             "emboss", "imprint", "noProof", "snapToGrid", "vanish", "webHidden", "color", "spacing", "w", "kern",
             "position", "sz", "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs",
             "em", "lang", "eastAsianLayout", "specVanish", "oMath")
PPR_ORDER = ("pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr",
             "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct",
             "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
             "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment",
             "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange")
SPACE_SPLIT_RE = __import__("re").compile(r"( +)")
SECTPR_ORDER = ("headerReference", "footerReference", "footnotePr", "endnotePr", "type", "pgSz", "pgMar", "paperSrc",
                "pgBorders", "lnNumType", "pgNumType", "cols", "formProt", "vAlign", "noEndnote", "titlePg",
                "textDirection", "bidi", "rtlGutter", "docGrid", "printerSettings")
SECTION_NEXT = "nextPage"                 # 다음 쪽에서 시작하는 구역의 w:type 값
SECTION_ODD = toc_refs.DOCX_ODD_SECTION   # 홀수 쪽에서 시작하는 구역의 w:type 값 (제본용 쪽 맞춤). 앞 구역이 홀수 쪽에서 끝나면 Word가 빈 쪽을 삽입


def seq_name(kind: str) -> str:
    """캡션 번호 필드(SEQ) 이름. caption 라벨의 seq, 없으면 label. Word 필드 이름에 빈칸을 쓸 수 없어 밑줄로 바꿈"""
    cap = lib.label("caption.table" if kind == "TABLE" else "caption.figure")
    return "_".join((cap["seq"] or cap["label"]).split())


def tw(hu: float) -> int:
    return int(round(hu / HU_PER_TWIP))


def _insert_ordered(parent, child, order: tuple[str, ...]):
    """스키마 순서를 지켜 자식 요소를 넣는다. 같은 이름의 기존 요소는 교체"""
    name = child.tag.split("}")[1]
    old = parent.find(qn(f"w:{name}"))
    if old is not None:
        parent.replace(old, child)
        return child
    later = order[order.index(name) + 1:]
    for i, c in enumerate(parent):
        if c.tag.split("}")[-1] in later:
            parent.insert(i, child)
            return child
    parent.append(child)
    return child


def _w(tag: str, **attrs) -> "OxmlElement":
    el = OxmlElement(f"w:{tag}")
    for k, v in attrs.items():
        el.set(qn(f"w:{k}"), str(v))
    return el


def zero_picture_distance(shape):
    """그림 바깥 여백을 0으로 기록. python-docx는 이 속성을 쓰지 않으며, 속성이 없으면 LibreOffice가
    좌우 0.125인치를 그림 폭에 더해 그림이 셀 안 폭을 넘고 오른쪽이 잘림 (Word는 글자처럼 놓인 그림의 이 값을 쓰지 않음)"""
    for side in ("distT", "distB", "distL", "distR"):
        shape._inline.set(side, "0")


class DocxBuilder(lib.TocMarks):
    """lib.Builder(hwpx)와 같은 기록 함수를 docx로 구현. 판단 함수(표 배치, 인라인, 목차 순서)는 lib를 호출"""

    def __init__(self, spec: dict, profile: dict, page_break: str = "chapter"):
        if Document is None:
            sys.exit("ERROR: python-docx 미설치. `pip install -U python-docx` 후 재실행")
        self.doc = Document()
        self.spec, self.p, self.page_break = spec, profile, page_break
        self.n = {"chapter": 0, "section": 0, "subsection": 0, "ganada": 0, "table": 0, "figure": 0, "total_section": 0}
        self.toc_items: list[tuple[str, str, str | None]] = []   # 목차 수록 항목 (lib.TocMarks)
        self.toc_scope = lib.TOC_SCOPE_DEFAULT
        self.pending_break = False
        self.after_block = False
        self.toc, self.cover, self.page_number, self.header_spec = False, None, False, None
        self.merge_mode, self.long_table_mode = "auto", "engine"
        self.cell_break = False
        self.source_layout = lib.DEFAULT_SOURCE_LAYOUT
        self.fit = None   # 조판 중인 요소의 조판 조정 (원고의 조판 조정 줄)
        self.last_para = None
        self._warned: set[str] = set()
        self._footnotes: list[tuple[int, str]] = []
        self.notes = lib.NoteRegistry(None)   # 출처 각주 통합과 쪽 중복 각주 정리. 조판 명령이 옵션에 맞는 기록으로 교체
        self.note_space = False       # 각주 띄어쓰기 (build --footnote-space): 각주 번호 뒤에 빈칸을 두고 둘째 줄을 빈칸 뒤 글자에 맞춤
        self.one_line_count = 0       # 한 줄로 입력을 적용한 문단과 셀의 수 (원고의 조판 조정 줄)
        self.letter = None            # 제출문 (build --letter). 표지와 목차 사이의 한 쪽
        self.binding = False          # 제본용 쪽 맞춤 (build --binding): 제출문, 목차, 본문, 장을 홀수 쪽 구역으로 시작
        self.binding_sections = 0     # 홀수 쪽에서 시작하는 구역 수
        self._section_start = SECTION_NEXT   # 열린 본문 구역의 시작 방식 (본문 첫 구역은 _front_matter가 정함)
        self._section_divider = False        # 열린 본문 구역이 간지로 시작하는지 (첫 쪽 구분)
        self._section_fresh = False          # 구역 나눔 바로 뒤. 다음 문단의 쪽 나눔을 구역 나눔이 대신함
        self._body_closed = 0                # 닫은 본문 구역 수
        self._front_sections = 0             # 앞 구역 수 (표지, 제출문, 목차)
        page = spec["page"]
        self.body_w = page["width"] - page["left"] - page["right"]
        self.table_max_w = self.body_w - lib.TABLE_INDENT_MARGIN
        self.rows = {r[0]: r for r in spec["styles"]}          # 스타일명 → 정의 행
        self.base_names = {r[1]: r[0] for r in spec["styles"]}  # 역할 → 스타일명 (머리말, 쪽 번호, 각주)
        self._clean_template()
        self._setup_page()
        self._setup_defaults()
        self._num_ids = self._setup_numbering()
        self._setup_styles()
        self.manual_symbol = {role: sym for role, sym in lib.MANUAL_SYMBOLS.items()
                              if self.p.get(role) and self.p[role] in self.rows and not self.rows[self.p[role]][11]}
        # hwpx 구역의 첫 문단(구역 설정을 담는 빈 바탕글 줄)과 같은 빈 줄을 본문 첫머리에 둠
        self._new_para("body")

    # ── 양식: 쪽, 기본값, 글머리, 스타일 (spec 한 곳에서 읽음) ────────────────
    def _clean_template(self):
        """python-docx 기본 템플릿의 미리보기 그림, 사용자 정의 XML, 작성자 정보를 지움"""
        pkg = self.doc.part.package
        for rid, rel in list(pkg.rels.items()):
            if rel.reltype == RT.THUMBNAIL:
                del pkg.rels[rid]
        for rid, rel in list(self.doc.part.rels.items()):
            if rel.reltype == RT.CUSTOM_XML:
                self.doc.part.drop_rel(rid)
        settings = self.doc.settings.element
        zoom = settings.find(qn("w:zoom"))
        if zoom is not None:  # 기본 템플릿의 zoom에 스키마 필수 속성(percent)이 빠져 있음
            zoom.set(qn("w:percent"), "100")
        for tag in ("savePreviewPicture", "rsids", "attachedTemplate"):
            for el in settings.findall(qn(f"w:{tag}")):
                settings.remove(el)
        cp = self.doc.core_properties
        cp.author = cp.last_modified_by = cp.comments = cp.title = cp.subject = cp.keywords = ""
        cp.revision = 1
        cp.created = cp.modified = datetime.now().replace(microsecond=0)

    def _setup_page(self):
        pg = self.spec["page"]
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Twips(tw(pg["width"])), Twips(tw(pg["height"]))
        sec.left_margin, sec.right_margin = Twips(tw(pg["left"])), Twips(tw(pg["right"]))
        # 한/글의 위쪽 여백은 쪽 끝에서 머리말 영역까지, 머리말 여백은 그 영역 높이. Word의 위쪽 여백은 쪽 끝에서 본문까지
        sec.top_margin, sec.header_distance = Twips(tw(pg["top"] + pg["header"])), Twips(tw(pg["top"]))
        sec.bottom_margin, sec.footer_distance = Twips(tw(pg["bottom"] + pg["footer"])), Twips(tw(pg["bottom"]))
        grid = sec._sectPr.find(qn("w:docGrid"))
        if grid is not None:  # 문자 격자 해제 (줄 간격이 격자에 맞춰 늘어나지 않게 함)
            sec._sectPr.remove(grid)

    def _font(self, key: str) -> str:
        return self.spec["fonts"][key]

    def _setup_defaults(self):
        body = self.rows[self.p["body"]]
        f = self._font(body[2])
        styles = self.doc.styles.element
        old = styles.find(qn("w:docDefaults"))
        new = parse_xml(
            f'<w:docDefaults {nsdecls("w")}><w:rPrDefault><w:rPr>'
            f'<w:rFonts w:ascii="{f}" w:eastAsia="{f}" w:hAnsi="{f}" w:cs="{f}"/>'
            f'<w:sz w:val="{int(body[3] * 2)}"/><w:szCs w:val="{int(body[3] * 2)}"/>'
            f'<w:lang w:val="{lib.label("language.latin")}" w:eastAsia="{lib.label("language.east_asia")}" w:bidi="ar-SA"/>'
            f'</w:rPr></w:rPrDefault>'
            # 한/글은 한글과 영문 사이 간격을 자동으로 넣지 않음. Word의 자동 간격을 끔
            f'<w:pPrDefault><w:pPr><w:autoSpaceDE w:val="0"/><w:autoSpaceDN w:val="0"/>'
            f'<w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>')
        styles.replace(old, new) if old is not None else styles.insert(0, new)

    def _bullet_geometry(self, row) -> tuple[int, int]:
        """글머리 문단의 (본문 시작 위치, 내어쓰기) HWPUNIT. 한/글은 기호를 왼쪽 여백에 두고 기호 폭과 간격 뒤에서 본문을 시작"""
        glyph = self.spec["glyphs"][row[11]]
        gw = self.spec["glyph_em"].get(glyph, 1.0) * row[3] * HU_PER_PT
        hang = gw + self.spec["bullet_offset"]
        return row[6] + hang, hang

    def _setup_numbering(self) -> dict[str, int]:
        """계위 기호 정의(글머리)를 스타일마다 1개씩 만든다. 기호는 본문 글자가 아닌 Word 글머리로 표시"""
        numbering = self.doc.part.numbering_part.element
        ids: dict[str, int] = {}
        first_num = numbering.find(qn("w:num"))
        # 기본 템플릿의 목록 스타일(List Bullet 등)이 쓰는 번호와 겹치지 않게 기존 최대 번호 뒤부터 부여
        base_a = max([int(x.get(qn("w:abstractNumId"))) for x in numbering.findall(qn("w:abstractNum"))] or [0])
        base_n = max([int(x.get(qn("w:numId"))) for x in numbering.findall(qn("w:num"))] or [0])
        for i, row in enumerate(r for r in self.spec["styles"] if r[11]):
            aid, nid = base_a + i + 1, base_n + i + 1
            glyph = self.spec["glyphs"][row[11]].replace("­", "-")
            font = self._font(row[2])
            text_at, hang = self._bullet_geometry(row)
            absn = parse_xml(
                f'<w:abstractNum {nsdecls("w")} w:abstractNumId="{aid}"><w:multiLevelType w:val="singleLevel"/>'
                f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="{escape(glyph)}"/>'
                f'<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{tw(text_at)}" w:hanging="{tw(hang)}"/></w:pPr>'
                f'<w:rPr><w:rFonts w:ascii="{font}" w:eastAsia="{font}" w:hAnsi="{font}" w:hint="eastAsia"/></w:rPr>'
                f'</w:lvl></w:abstractNum>')
            num = parse_xml(f'<w:num {nsdecls("w")} w:numId="{nid}"><w:abstractNumId w:val="{aid}"/></w:num>')
            if first_num is not None:
                first_num.addprevious(absn)
            else:
                numbering.append(absn)
            numbering.append(num)
            ids[row[0]] = nid
        return ids

    def _style_line(self, row, pt: float | None = None) -> int:
        """한/글 퍼센트 줄 간격을 고정 줄 간격으로 옮김 (글자 크기 × 퍼센트). 글꼴 높이에 따른 렌더러 차이를 없앰"""
        return int(round((pt or row[3]) * row[10] / 100 * TWIP_PER_PT))

    def _setup_styles(self):
        self.style_names: dict[str, str] = {}
        normal = self.doc.styles["Normal"]
        for row in self.spec["styles"]:
            name = row[0]
            if name == self.p["body"]:
                st = normal  # 바탕글은 Word 기본 스타일(Normal)로 둠. 이름을 바꾸면 Word가 기본 스타일로 인식하지 못함
            else:
                st = self.doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
                st.base_style = normal
                st.quick_style = True
            self.style_names[name] = st.name
            self._format_style(st, row)
            if st is normal:  # 한/글처럼 한글과 영문, 숫자 사이에 자동 간격을 넣지 않음 (LibreOffice는 기본값보다 스타일 값을 읽음)
                ppr = st.element.get_or_add_pPr()
                for tag in ("autoSpaceDE", "autoSpaceDN"):
                    _insert_ordered(ppr, _w(tag, val=0), PPR_ORDER)
        for name in ("Heading 1", "Heading 2", "Heading 3", "Title"):  # 기본 템플릿 제목 스타일의 테마 색과 글꼴이 섞이지 않게 숨김
            try:
                self.doc.styles[name].hidden = True
            except KeyError:
                pass

    def _format_style(self, st, row):
        name, _role, fkey, pt, bold, align, left, indent, prev, nxt, ls, bullet, keep, widow = row
        font = self._font(fkey)
        st.font.name = font
        rfonts = st.element.get_or_add_rPr().get_or_add_rFonts()
        rfonts.set(qn("w:eastAsia"), font)
        rfonts.set(qn("w:cs"), font)
        st.font.size = Pt(pt)
        st.font.bold = bool(bold)
        st.font.color.rgb = RGBColor.from_string(self.spec["color"].lstrip("#"))
        pf = st.paragraph_format
        pf.alignment = JC[align]
        if bullet:
            text_at, hang = self._bullet_geometry(row)
            pf.left_indent, pf.first_line_indent = Twips(tw(text_at)), Twips(-tw(hang))
            numpr = st.element.get_or_add_pPr().get_or_add_numPr()
            numpr.get_or_add_ilvl().val = 0
            numpr.get_or_add_numId().val = self._num_ids[name]
        else:
            self._indent(pf, left, indent)
        pf.space_before, pf.space_after = Twips(tw(prev)), Twips(tw(nxt))
        pf.line_spacing = Twips(self._style_line(row))
        pf.keep_with_next = bool(keep)
        pf.widow_control = bool(widow)
        if name in (self.p.get("toc_chapter"), self.p.get("toc_section")):
            pf.tab_stops.add_tab_stop(Twips(tw(self.spec["toc_tab"])), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

    @staticmethod
    def _indent(pf, left: int, indent: int):
        """한/글 여백을 Word 들여쓰기로 옮김. 한/글 내어쓰기(음수)는 첫 줄을 여백에 두고 둘째 줄부터 안으로 들임"""
        if indent < 0:
            pf.left_indent, pf.first_line_indent = Twips(tw(left - indent)), Twips(tw(indent))
        else:
            pf.left_indent, pf.first_line_indent = Twips(tw(left)), Twips(tw(indent))

    # ── 기본 요소 ───────────────────────────────────────────────────────
    def _row(self, role: str):
        name = self.p.get(role)
        if name is None and role not in self._warned:
            self._warned.add(role)
            print(f"WARN: 프로파일에 '{role}' 스타일 없음 → 바탕글로 출력")
        return self.rows[name or self.p["body"]]

    def _new_para(self, role: str, align: str | None = None):
        row = self._row(role)
        p = self.doc.add_paragraph(style=self.style_names[row[0]])
        if align:
            p.paragraph_format.alignment = JC[align]
        if self.pending_break:
            if not self._section_fresh:
                p.paragraph_format.page_break_before = True
            self.pending_break = self._section_fresh = False
        return p

    def _run(self, p, text: str, role: str, pt: float | None = None, bold: bool | None = None,
             color: str | None = None, font_key: str | None = None, fit: dict | None = None):
        """크기를 바꾼 글자(제목 위계, 밴드, 표지). 문단 줄 간격도 바뀐 크기 기준으로 다시 계산"""
        row = self._row(role)
        if pt is not None or (fit or {}).get("line"):
            p.paragraph_format.line_spacing = Twips(round(self._style_line(row, pt) * lib.fit_line_scale(row[10], fit)))
        return self._text(p, text, pt or row[3], bold=bold, color=color, font_key=font_key, size=pt, fit=fit)

    def _space_twips(self, pt: float) -> int:
        """한/글 고정 빈칸 폭(글자 크기의 절반)과 글꼴 빈칸 폭의 차이. docx 빈칸에 자간으로 더함"""
        return int(round((self.spec["space_em"] - self.spec["glyph_em"][" "]) * pt * TWIP_PER_PT))

    def _text(self, p, text: str, pt: float, **fmt):
        """글자를 빈칸 단위로 나누어 기록. 빈칸 조각에는 한/글 빈칸 폭을 맞추는 자간을 붙임
        fmt: bold, italic, script(sup|sub), color, font_key"""
        runs = []
        for part in SPACE_SPLIT_RE.split(text):
            if not part:
                continue
            r = p.add_run(part)
            if fmt.get("bold") is not None:
                r.font.bold = fmt["bold"]
            if fmt.get("italic"):
                r.font.italic = True
            if fmt.get("script") == "sup":
                r.font.superscript = True
            elif fmt.get("script") == "sub":
                r.font.subscript = True
            if fmt.get("color"):
                r.font.color.rgb = RGBColor.from_string(fmt["color"].lstrip("#"))
            if fmt.get("size"):
                r.font.size = Pt(fmt["size"])
            if fmt.get("font_key"):
                f = self._font(fmt["font_key"])
                r.font.name = f
                r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), f)
            fit = fmt.get("fit") or {}
            spacing = (self._space_twips(pt) if part[0] == " " else 0) + round(pt * fit.get("spacing", 0) / 100 * TWIP_PER_PT)
            if spacing:
                _insert_ordered(r._element.get_or_add_rPr(), _w("spacing", val=spacing), RPR_ORDER)
            if fit.get("ratio"):
                _insert_ordered(r._element.get_or_add_rPr(), _w("w", val=round(lib.fit_value("ratio", 100, fit))), RPR_ORDER)
            runs.append(r)
        return runs

    def _one_line_fit(self, text: str, pt: float, room: float, fit: dict | None) -> tuple[dict | None, float]:
        """한 줄로 입력을 적용한 문단의 조판 조정. 글자를 폭 room(HWPUNIT)의 한 줄에 담는 장평 증감을 글자 폭 추정으로 계산하여 조판 조정의 장평에 더한다.
        반환: (장평 증감을 더한 조판 조정, 증감을 더한 장평 %).
        Why 장평 기록: Word의 글자 맞춤 설정은 LibreOffice가 표시하지 않고 짧은 글자를 폭에 맞춰 늘림. 글자 모양의 장평은 Word와 LibreOffice가 같게 표시하고 넘치는 글자만 줄임.
        Why 장평: 장평은 글자를 같은 비율로 좁혀 글자가 겹치지 않음. LibreOffice는 큰 음수 자간을 줄 폭에 모두 반영하지 않음"""
        ratio, spacing = lib.fit_value("ratio", 100, fit), lib.fit_value("spacing", 0, fit)
        delta = lib.squeeze_ratio(text, pt * HU_PER_PT, ratio, spacing, room * (1 - lib.ONE_LINE_DOCX_SLACK))
        return lib.squeezed(fit, delta), ratio + delta

    def _text_start(self, role: str) -> float:
        """문단의 본문이 시작하는 위치 (HWPUNIT). 왼쪽 여백에 글머리 폭과 간격을 더한 값"""
        row = self._row(role)
        return self._bullet_geometry(row)[0] if row[11] else row[6]

    def _one_line_para(self, text: str, role: str, pt: float, room: float, fit: dict | None) -> dict | None:
        """한 줄로 입력을 적용한 문단 하나를 집계하고 그 문단의 조판 조정을 돌려준다. 추정 장평이 알림 기준보다 작으면 WARN으로 알림"""
        self.one_line_count += 1
        fit, ratio = self._one_line_fit(text, pt, room, fit)
        if ratio < lib.ONE_LINE_WARN_RATIO:
            print(lib.one_line_warning([(ratio, text)], None, "장평", lib.ONE_LINE_WARN_RATIO))
        return fit

    def _fit_line(self, p, role: str, fit: dict | None):
        """조판 조정의 줄 간격 증감을 문단에 적용"""
        row = self._row(role)
        if (fit or {}).get("line"):
            p.paragraph_format.line_spacing = Twips(round(self._style_line(row) * lib.fit_line_scale(row[10], fit)))

    def para(self, role: str, text: str, footnotes: dict | None = None, no_heading: bool = False, **_):
        p = self._new_para(role)
        if no_heading:  # 번호를 본문에 기입하므로 스타일의 글머리를 끈다
            numpr = p._p.get_or_add_pPr().get_or_add_numPr()
            numpr.get_or_add_numId().val = 0
        else:
            text = self.manual_symbol.get(role, "") + text
        pt = self._row(role)[3]
        self._fit_line(p, role, self.fit)
        fit = self.fit
        if (fit or {}).get(lib.FIT_ONE_LINE):   # 한 줄에 담는 장평을 더한 조판 조정
            fit = self._one_line_para(text, role, pt, self.body_w - self._text_start(role), fit)
        for kind, seg in lib.inline_segments(text):
            if kind == "footnote":
                if footnotes is not None:
                    self.add_footnote(p, footnotes.get(seg, ""))
                continue
            self._text(p, seg, pt, bold=True if kind == "bold" else None, italic=kind == "italic",
                       script=kind if kind in ("sup", "sub") else None, fit=fit)
        return p

    def add_footnote(self, p, text: str):
        """각주 참조. 번호는 Word 자동 번호, 뒤의 닫는 괄호는 글자로 붙여 hwpx 각주 번호 형식(1))과 맞춤
        출처 각주 통합의 반복 인용과 쪽 중복 각주 정리의 대상은 앞 각주 번호의 상호참조로 대체하거나 표시를 생략"""
        index = len(self.notes.keys)
        action, first = self.notes.resolve(text)
        if self.notes.probe:   # 쪽 판별용 조판. 인용 위치에 책갈피를 두어 렌더러가 그 위치의 쪽을 알리게 함
            p._p.append(_w("bookmarkStart", id=lib.NOTE_PROBE_ID_BASE + index, name=lib.NOTE_PROBE_BOOKMARK.format(n=index)))
            p._p.append(_w("bookmarkEnd", id=lib.NOTE_PROBE_ID_BASE + index))
        if action is lib.NoteAction.REF:
            self._note_crossref(p, *first)
        if action is not lib.NoteAction.NEW:
            return
        fid = len(self._footnotes) + 1
        r = p.add_run()
        r.font.superscript = True
        r._r.append(_w("footnoteReference", id=fid))
        p.add_run(FOOTNOTE_SUFFIX).font.superscript = True
        self._footnotes.append((fid, text))
        self.notes.remember((fid, r._r))

    def _note_crossref(self, p, fid: int, ref_run):
        """각주 번호 상호참조(Word NOTEREF 필드). 첫 각주의 참조 run을 책갈피로 감싸고 그 책갈피를 가리킴
        번호는 저장값이며 Word가 필드를 갱신할 때 다시 매김. 각주 번호는 문서 전체에서 이어지므로 순번과 같음"""
        name = f"{NOTE_BOOKMARK_PREFIX}{fid}"
        if ref_run.getprevious() is None or ref_run.getprevious().tag != qn("w:bookmarkStart"):
            ref_run.addprevious(_w("bookmarkStart", id=fid, name=name))   # 각주 순번이 id. 목차 책갈피는 TOC_BOOKMARK_ID_BASE부터
            ref_run.addnext(_w("bookmarkEnd", id=fid))

        def sup_run(*children):
            r = OxmlElement("w:r")
            r.append(OxmlElement("w:rPr"))
            r[0].append(_w("vertAlign", val="superscript"))
            for c in children:
                r.append(c)
            p._p.append(r)

        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = f" NOTEREF {name} \\f \\h "
        result = OxmlElement("w:t")
        result.text = str(fid)
        suffix = OxmlElement("w:t")
        suffix.text = FOOTNOTE_SUFFIX
        sup_run(_w("fldChar", fldCharType="begin"))
        sup_run(instr)
        sup_run(_w("fldChar", fldCharType="separate"))
        sup_run(result)
        sup_run(_w("fldChar", fldCharType="end"))
        sup_run(suffix)

    def add_bookmark(self, p, text: str) -> str:
        """문단 전체를 책갈피로 감싸고 이름을 돌려줌. 목차 항목의 PAGEREF 필드가 이 책갈피로 쪽을 찾음
        p는 문단 객체 또는 문단 요소. 문단의 글자를 모두 기록한 뒤에 호출"""
        pe = getattr(p, "_p", p)
        n = sum(1 for _, _, name in self.toc_items if name) + 1
        name = lib.docx_bookmark_name(n, text)
        start = _w("bookmarkStart", id=TOC_BOOKMARK_ID_BASE + n, name=name)
        ppr = pe.find(qn("w:pPr"))
        if ppr is None:
            pe.insert(0, start)
        else:
            ppr.addnext(start)
        pe.append(_w("bookmarkEnd", id=TOC_BOOKMARK_ID_BASE + n))
        return name

    def _page_ref(self, p, name: str, value: str):
        """책갈피 쪽 참조(Word PAGEREF 복합 필드). 결과 글자는 자리 표시 값이며 Word에서 Ctrl+A 후 F9로 계산
        Why 목차 필드(TOC)를 쓰지 않음: Word가 TOC 필드를 갱신하면 조판한 항목을 지우고 제목 스타일에서 항목을 다시 만듦
        Why 열 때 갱신 설정(updateFields, 필드의 dirty 표시)을 쓰지 않음: Word가 쪽 배치 전에 필드를 갱신하여 쪽번호가 모두 1이 됨"""
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = f" PAGEREF {name} \\h "
        result = OxmlElement("w:t")
        result.text = value
        for child in (_w("fldChar", fldCharType="begin"), instr, _w("fldChar", fldCharType="separate"), result,
                      _w("fldChar", fldCharType="end")):
            p.add_run()._r.append(child)

    def gap(self):
        for _ in range(lib.BLOCK_GAP_LINES):
            self._new_para("body")

    def _spacer(self, role: str, which: str):
        """표와 그림을 담는 문단의 앞뒤 여백을 빈 문단 높이로 옮김. 한/글은 표를 문단 안 글자처럼 두지만 Word 표는 문단 밖에 놓임"""
        row = self._row(role)
        height = row[8] if which == "before" else row[9]
        if which == "before" and self.pending_break:  # 쪽 나눔 직후 쪽 첫머리의 위 여백은 한/글처럼 두지 않음
            height = 0
        p = self._new_para(role)
        pf = p.paragraph_format
        pf.space_before = pf.space_after = Twips(0)
        pf.line_spacing = Twips(max(tw(height), SPACER_MIN_TWIP))
        return p

    # ── 표 ──────────────────────────────────────────────────────────────
    def _cell_line_role(self, line: str) -> str | None:
        return lib.cell_line_role(line, self.p)

    def special_cell(self, val: str) -> str | None:
        return None

    def caption_label(self, kind: str, text: str) -> dict:
        cap = lib.label("caption.table" if kind == "TABLE" else "caption.figure")
        label = f"{cap['open']}{text}{cap['close']}"   # 표는 <제목>, 그림은 [제목] (caption 라벨의 괄호)
        return {"open": label, "num": None, "close": "", "text": label}

    def _caption(self, kind: str, text: str, side: str):
        role = "table_title" if kind == "TABLE" else "fig_title"
        label = self.caption_label(kind, text)
        p = self._new_para(role)
        gap = Twips(tw(lib.CAPTION_GAP))
        if side == "TOP":
            p.paragraph_format.space_after = gap
            p.paragraph_format.keep_with_next = True
        else:
            p.paragraph_format.space_before = gap
        pt = self._row(role)[3]
        self._text(p, label["open"], pt)
        if label["num"] is not None:  # 장별 번호: 장의 첫 캡션에서 번호를 1로 되돌림
            reset = " \\r 1" if label["num"] == 1 else ""
            instr = f" SEQ {seq_name(kind)} \\* ARABIC{reset} "
            fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="{escape(instr)}"><w:r><w:t>{label["num"]}</w:t></w:r></w:fldSimple>')
            p._p.append(fld)
            self._text(p, label["close"], pt)
        self.mark_caption(kind, label, p)
        return p

    def _new_table(self, nrows: int, widths: list[int]):
        t = self.doc.add_table(rows=nrows, cols=len(widths))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        tblPr = t._tbl.tblPr
        _insert_ordered(tblPr, _w("tblW", w=tw(sum(widths)), type="dxa"), TBLPR_ORDER)
        mar = _w("tblCellMar")
        for side, v in zip(("top", "left", "bottom", "right"), (TABLE_IN_MARGIN[2], TABLE_IN_MARGIN[0], TABLE_IN_MARGIN[3], TABLE_IN_MARGIN[1])):
            mar.append(_w(side, w=tw(v), type="dxa"))
        _insert_ordered(tblPr, mar, TBLPR_ORDER)
        for ci, w in enumerate(widths):
            t.columns[ci].width = Twips(tw(w))
        for row in t.rows:
            for ci, cell in enumerate(row.cells):
                cell.width = Twips(tw(widths[ci]))
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        return t

    @staticmethod
    def _tc_style(tc, sides: list[str], fill: str | None, margin: tuple | None):
        tcPr = tc.get_or_add_tcPr()
        borders = _w("tcBorders")
        for side in ("top", "left", "bottom", "right"):
            if side in sides:
                borders.append(_w(side, val="single", sz=max(2, round(lib.BORDER_WIDTH_MM * EIGHTHS_PER_MM)),
                                  space=0, color=lib.BORDER_COLOR.lstrip("#")))
            else:
                borders.append(_w(side, val="nil"))
        _insert_ordered(tcPr, borders, TCPR_ORDER)
        if fill:
            _insert_ordered(tcPr, _w("shd", val="clear", color="auto", fill=fill.lstrip("#")), TCPR_ORDER)
        if margin:
            mar = _w("tcMar")
            for side, v in zip(("top", "left", "bottom", "right"), (margin[2], margin[0], margin[3], margin[1])):
                mar.append(_w(side, w=tw(v), type="dxa"))
            _insert_ordered(tcPr, mar, TCPR_ORDER)

    @staticmethod
    def _row_height(row, height: int, cant_split: bool = False, header: bool = False):
        row.height, row.height_rule = Twips(tw(height)), WD_ROW_HEIGHT_RULE.AT_LEAST
        trPr = row._tr.get_or_add_trPr()
        if cant_split:
            trPr.append(_w("cantSplit"))
        if header:
            trPr.append(_w("tblHeader"))

    def _cell_para(self, cell, text: str, role: str, align: str | None = None, bold: bool | None = None, first: bool = True,
                   fit: dict | None = None):
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        p.style = self.doc.styles[self.style_names[self._row(role)[0]]]
        if align:
            p.paragraph_format.alignment = JC[align]
        self._fit_line(p, role, fit)
        row = self._row(role)
        pt = lib.fit_value("size", row[3], fit) if (fit or {}).get("size") else row[3]   # 조판 조정의 글자 크기는 표의 칸에만 적용
        if pt != row[3]:
            p.paragraph_format.line_spacing = Twips(round(self._style_line(row, pt) * lib.fit_line_scale(row[10], fit)))
        if text:
            self._text(p, text, pt, bold=bold, fit=fit, size=pt if pt != row[3] else None)
        return p

    def _transparent_row(self, t, ri: int, ncol: int, text: str, role: str, align: str, fit: dict | None = None, one_line_w: float | None = None):
        """표 안의 투명 병합 행 (단위, 자료). 표와 함께 이동. 조판 조정의 장평과 자간은 본문 셀과 같이 적용하여 투명 행도 같은 수단으로 줄 정리.
        one_line_w는 한 줄로 입력을 적용한 행의 표 폭 (HWPUNIT). 행의 줄(개행) 가운데 가장 긴 줄이 한 줄에 담기는 장평을 행 전체에 기록"""
        cell = t.cell(ri, 0).merge(t.cell(ri, ncol - 1)) if ncol > 1 else t.cell(ri, 0)
        if ncol > 1:
            cell.width = Emu(sum(c.width for c in t.columns))
        label, body = lib.row_label(text) if role == "source" else ("", text)
        char_fit = {k: v for k, v in (fit or {}).items() if k in ("ratio", "spacing")}   # 줄 간격은 행 높이 산정(스타일 줄 간격 기준)과 맞추어 스타일 값 유지
        row = self._row(role)
        if one_line_w is not None:
            hang = lib.label_hang_hu(label, row[3] * 100, lib.fit_value("ratio", 100, char_fit), lib.fit_value("spacing", 0, char_fit)) if label else 0
            room = one_line_w - lib.CELL_MARGIN[0] - lib.CELL_MARGIN[1] - row[6] - hang
            ratio, line, char_fit = min(((squeezed[1], ln, squeezed[0]) for ln in body.split("\n")
                                         for squeezed in [self._one_line_fit(ln, row[3], room, char_fit)]), key=lambda found: found[0])
            self.one_line_count += 1
            if ratio < lib.ONE_LINE_WARN_RATIO:
                print(lib.one_line_warning([(ratio, line)], None, "장평", lib.ONE_LINE_WARN_RATIO))
        p = self._cell_para(cell, f"{label}\t{body}" if label else text, role, align, fit=char_fit)
        if label:   # 출처 표기나 ※ 표지로 시작하는 행: 탭과 내어쓰기로 둘째 줄부터 첫 줄 문구의 시작 위치에 맞춤 (나눈 줄과 폭을 넘어 접힌 줄 모두)
            hang = tw(lib.label_hang_hu(label, row[3] * 100, lib.fit_value("ratio", 100, char_fit), lib.fit_value("spacing", 0, char_fit)))
            p.paragraph_format.left_indent = Twips(tw(row[6]) + hang)
            p.paragraph_format.first_line_indent = Twips(-hang)
        self._tc_style(cell._tc, [], None, None)
        line_h = row[3] * row[10]   # 글자 크기(pt)와 줄 간격(%)의 곱이 HWPUNIT 줄 높이
        self._row_height(t.rows[ri], lib.source_row_height(text, line_h) if role == "source" else lib.ROW_BASE_H)

    def table(self, e: lib.Element):
        rows = [r + [""] * (max(len(x) for x in e.data["rows"]) - len(r)) for r in e.data["rows"]]
        nrow, ncol = len(rows), len(rows[0])
        widths = e.data.get("split_widths") or lib.calc_col_widths(rows, self.table_max_w)
        aligns = lib.col_aligns(rows, e.data["aligns"])
        hdr = lib.table_header_rows(e, rows)
        strong_cells = lib.emphasis_cells(e, nrow, ncol, hdr)
        if nrow > lib.LONG_TABLE_ROWS and self.long_table_mode == "split":
            for sub in lib.split_table(e, rows, widths):
                self.table(sub)
            return
        self.gap()
        unit, sources = e.data.get("unit"), e.data.get("sources", [])
        head = 1 if unit else 0
        long = nrow > lib.LONG_TABLE_ROWS and not e.data.get("split_done")
        # 쪽 경계에서 나누는 표: 행 묶음 해제와 제목행 반복 대상
        page_split = lib.table_page_split(e, long, self.cell_break)
        pos_role = lib.table_pos_role(self.p, bool(e.text))   # 캡션 없는 표는 그림위치 스타일의 여백
        self._spacer(pos_role, "before")
        if e.text:
            self.caption_uncounted = bool(e.data.get("uncounted"))   # 번호 제외 표의 캡션은 번호와 목차 등록 없이 기록
            self._caption("TABLE", e.text, "TOP")
            self.caption_uncounted = False
        t = self._new_table(nrow + head + len(sources), widths)
        vspans, hspans = lib.table_spans(rows, hdr, self.merge_mode)
        # 병합 영역: 앵커(행, 열) → (끝 행, 끝 열). 행은 머리글 포함 원고 행 기준
        anchors: dict[tuple[int, int], tuple[int, int]] = {}
        covered: set[tuple[int, int]] = set()
        for r0, c0, r1, c1 in lib.merge_regions(vspans, hspans, hdr):   # 세로, 가로, 직사각형 병합
            anchors[(r0, c0)] = (r1, c1)
            covered |= {(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)} - {(r0, c0)}
        for (r0, c0), (r1, c1) in anchors.items():
            t.cell(head + r0, c0).merge(t.cell(head + r1, c1)).width = Twips(tw(sum(widths[c0:c1 + 1])))
        attached, table_w = lib.one_line_attached(self.fit), sum(widths)   # 한 줄로 입력을 적용할 부속 행의 종류
        if unit:
            self._transparent_row(t, 0, ncol, unit, "unit", "RIGHT", self.fit, table_w if "unit" in attached else None)
        for k, src in enumerate(sources):
            self._transparent_row(t, head + nrow + k, ncol, src, "source", "LEFT", self.fit, table_w if lib.attached_row_kind(src) in attached else None)
        line_scale = lib.fit_line_scale(self._row("table_cell")[10], self.fit)
        size_scale = lib.fit_size_scale(self._row("table_cell")[3], self.fit)
        height_scale = line_scale * size_scale
        one_line = lib.one_line_cells(self.fit, nrow, ncol)   # 한 줄로 입력을 적용할 칸
        tight: list[tuple[float, str]] = []            # 추정 장평이 알림 기준보다 작은 칸 (장평, 문구)
        heights = [round(h * height_scale) for h in lib.row_heights(rows, widths, hdr, vspans, hspans, lib.fit_char_scale(self.fit) * size_scale,
                                                                     lib.fit_cell_margin(self.fit), lib.fit_row_pad_scale(self.fit, height_scale), one_line)]
        for ri, row in enumerate(rows):
            self._row_height(t.rows[head + ri], heights[ri], cant_split=page_split != lib.PAGE_SPLIT_LINE,   # 나눔만 행 안의 줄 사이에서 나뉨
                             header=bool(page_split) and ri < hdr)
            for ci, raw in enumerate(row):
                if (ri, ci) in covered:
                    continue
                cell = t.cell(head + ri, ci)
                strong = (ri, ci) in strong_cells
                fill = self.special_cell(raw)
                val, roles = lib.cell_lines("" if fill else raw, self._cell_line_role)
                kind = lib.diagram_cell_kind(e, ri, ci, raw, hdr)
                is_head = ri < hdr if kind is None else kind == "title"   # 상자 도식 표는 제목 칸마다 머리글 모양
                is_head = is_head or (ri, ci) in e.data.get("label_cells", set())   # 머리글 없는 표의 항목 이름 칸
                role, align = lib.cell_role(lib.cell_align(aligns[ci], val), is_head)
                if kind == "gap":
                    align = "CENTER"
                r1, c1 = anchors.get((ri, ci), (ri, ci))
                squeeze = (ri, ci) in one_line and bool(val.strip())
                margin = lib.fit_cell_margin(self.fit)
                lowest = None
                for li, line in enumerate(val.split("\n")):
                    br = roles[li] if li < len(roles) and not is_head else None
                    line_fit = self.fit
                    if squeeze:   # 줄마다 한 줄에 담는 장평을 더한 조판 조정
                        line_row = self._row(br or role)
                        line_pt = lib.fit_value("size", line_row[3], self.fit) if (self.fit or {}).get("size") else line_row[3]
                        room = sum(widths[ci:c1 + 1]) - margin[0] - margin[1] - self._text_start(br or role)
                        line_fit, ratio = self._one_line_fit(line, line_pt, room, self.fit)
                        lowest = min(lowest or (ratio, line), (ratio, line))
                    self._cell_para(cell, line, br or role, None if br else align, True if is_head or strong else None, first=li == 0,
                                    fit=line_fit)
                if squeeze:
                    self.one_line_count += 1
                    if lowest[0] < lib.ONE_LINE_WARN_RATIO:
                        tight.append(lowest)
                sides = lib.edge_sides(ci, c1, ncol)  # 음영 셀도 표 좌우 바깥선 규칙을 따름 (hwpx와 같은 괘선)
                style_fill = fill or (lib.HEADER_FILL if is_head else lib.EMPHASIS_FILL if strong else None)
                if kind:   # 상자 도식 표: 상자 칸은 사방 테두리, 빈 칸과 진행 기호 칸은 테두리와 채움 없음
                    sides, style_fill = ([], None) if kind == "gap" else (lib.DIAGRAM_SIDES, style_fill)
                for rr in range(ri, r1 + 1):  # 세로 병합의 이어진 칸에도 같은 괘선과 채움
                    tc = t.rows[head + rr]._tr.tc_lst[self._tc_index(t.rows[head + rr]._tr, ci)]
                    self._tc_style(tc, sides, style_fill, lib.fit_cell_margin(self.fit))
        if tight:
            print(lib.one_line_warning(tight, e.text or rows[0][0], "장평", lib.ONE_LINE_WARN_RATIO))
        if page_split and head:  # Word는 표 첫 행부터 이어진 행만 반복하므로 단위 행도 반복 대상에 넣음
            t.rows[0]._tr.get_or_add_trPr().append(_w("tblHeader"))
        if page_split:  # 나누는 표: 단위 행과 머리글 행은 첫 본문 행과, 마지막 본문 행은 출처 행과 같은 쪽에 둠
            kept = set(range(head + hdr)) | (set(range(head + nrow - 1, len(t.rows) - 1)) if sources else set())
        else:  # 한/글 글자취급 표처럼 쪽 경계에서 나누지 않고 표 전체를 다음 쪽으로 이동
            kept = set(range(len(t.rows) - 1))
        for ri in sorted(kept):
            for cell in t.rows[ri].cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True
        self._spacer(pos_role, "after")
        self.after_block = True

    @staticmethod
    def _tc_index(tr, grid_col: int) -> int:
        """행 안에서 격자 열 위치에 해당하는 셀 순번 (가로 병합 칸 수 반영)"""
        col = 0
        for i, tc in enumerate(tr.tc_lst):
            if col >= grid_col:
                return i
            col += tc.grid_span
        return len(tr.tc_lst) - 1

    # ── 그림 ────────────────────────────────────────────────────────────
    def image(self, e: lib.Element):
        prepared = lib.prepare_image(e)
        if prepared is None:
            return
        data, _fmt, w_mm, h_mm = prepared
        self.gap()
        w_hu, h_hu, table_w = lib.fit_figure(round(w_mm * 7200 / 25.4), round(h_mm * 7200 / 25.4), self.body_w)
        sources = e.data.get("sources", [])
        self._spacer("fig_pos", "before")
        if e.text and lib.FIG_CAPTION_SIDE == "TOP":
            self._caption("PICTURE", e.text, "TOP")
        if not lib.FIGURE_IN_TABLE:
            p = self._new_para("fig_pos", "CENTER")
            p.paragraph_format.line_spacing = 1.0  # 고정 줄 간격은 그림을 잘라 표시함
            zero_picture_distance(p.add_run().add_picture(io.BytesIO(data), width=Emu(w_hu * EMU_PER_HU), height=Emu(h_hu * EMU_PER_HU)))
            if e.text and lib.FIG_CAPTION_SIDE != "TOP":
                self._caption("PICTURE", e.text, "BOTTOM")
            for src in sources:
                self.para("source", src)
        else:  # 투명 1열 표에 그림과 자료 행을 담음 (hwpx와 같은 구성)
            # 표 폭은 twip 단위로 올림. 반올림으로 셀 안 폭이 그림 폭보다 좁아지면 고정 폭 표가 그림 오른쪽을 자름
            t = self._new_table(1 + len(sources), [math.ceil(table_w / HU_PER_TWIP) * HU_PER_TWIP])
            cell = t.cell(0, 0)
            # 그림 셀 문단은 바탕글 스타일이며 문단 여백 없음. 그림 앞뒤 간격은 표 앞뒤의 빈 문단(_spacer)이 담당
            p = self._cell_para(cell, "", "body", "CENTER")
            p.paragraph_format.space_before = p.paragraph_format.space_after = Twips(0)
            p.paragraph_format.line_spacing = 1.0
            zero_picture_distance(p.add_run().add_picture(io.BytesIO(data), width=Emu(w_hu * EMU_PER_HU), height=Emu(h_hu * EMU_PER_HU)))
            # 표 폭 산정에 쓴 좌우 여백과 그림 셀 위아래 여백을 셀에 직접 기록 (hwpx 그림 셀과 같은 값)
            self._tc_style(cell._tc, [], None, (lib.CELL_MARGIN[0], lib.CELL_MARGIN[1], lib.FIGURE_CELL_MARGIN_TB, lib.FIGURE_CELL_MARGIN_TB))
            # 행의 최소 높이는 그림 높이 + 그림 셀 위아래 여백. 셀 안의 여유는 셀 여백이 담당
            self._row_height(t.rows[0], h_hu + 2 * lib.FIGURE_CELL_MARGIN_TB, cant_split=True)
            attached = lib.one_line_attached(self.fit)   # 한 줄로 입력을 적용할 부속 행의 종류
            for k, src in enumerate(sources):
                self._transparent_row(t, 1 + k, 1, src, "source", "LEFT", self.fit, table_w if lib.attached_row_kind(src) in attached else None)
            cap_below = bool(e.text) and lib.FIG_CAPTION_SIDE != "TOP"
            # Why: 아래 캡션은 표 밖의 문단이므로 마지막 행까지 다음 문단과 묶어야 쪽 경계에서 캡션이 떨어지지 않음
            for row in (t.rows if cap_below else t.rows[:-1]):
                for p in row.cells[0].paragraphs:
                    p.paragraph_format.keep_with_next = True
            if cap_below:
                self._caption("PICTURE", e.text, "BOTTOM")
        self._spacer("fig_pos", "after")
        self.after_block = True

    # ── 밴드 ────────────────────────────────────────────────────────────
    def band_emit(self, spec: dict):
        """1행 3칸 표. 앞뒤 여백은 밴드 위치 스타일 값의 빈 문단, 다음 문단과 함께 두기는 스타일이 담당"""
        self.gap()
        first = self._spacer("band_pos", "before")
        t = self._new_table(1, spec["widths"])
        row = t.rows[0]
        self._row_height(row, spec["height"], cant_split=True)
        for ci, (text, pt, color, align, fill, border) in enumerate(spec["cells"]):
            cell = row.cells[ci]
            p = self._cell_para(cell, "", "band_cell", align)
            p.paragraph_format.keep_with_next = True
            self._run(p, text, "band_cell", pt=pt / HU_PER_PT, bold=True, color=color, font_key=self._row("chapter")[2])
            if ci == 0:
                self.band_host = p   # 번호 칸 문단. 목차 책갈피를 여기에 두어 밴드를 옮기면 함께 이동
            sides = ["top", "bottom", "left", "right"] if border else []
            self._tc_style(cell._tc, sides, fill, None)
            if border:  # 밴드 테두리는 표 괘선과 다른 색과 굵기
                for b in cell._tc.tcPr.find(qn("w:tcBorders")):
                    b.set(qn("w:color"), border.lstrip("#"))
                    b.set(qn("w:sz"), str(max(2, round(self.spec["band_border_mm"] * EIGHTHS_PER_MM))))
        self._spacer("band_pos", "after")
        return first

    def summary_emit(self, spec: dict):
        """1행 1칸 표에 요약 줄마다 셀 문단 하나를 기록. 앞뒤 여백은 밴드 위치 스타일 값의 빈 문단"""
        self.gap()
        first = self._spacer("band_pos", "before")
        t = self._new_table(1, [spec["width"]])
        row = t.rows[0]
        self._row_height(row, lib.ROW_BASE_H * len(spec["lines"]), cant_split=True)
        cell = row.cells[0]
        for i, (line, fit) in enumerate(zip(spec["lines"], spec["fits"])):   # 조판 조정(장평, 자간, 줄 간격, 한 줄로 입력)은 요약 줄마다 적용
            if (fit or {}).get(lib.FIT_ONE_LINE):
                room = spec["width"] - spec["margin"][0] - spec["margin"][1] - (spec.get("hang") or self._text_start(spec["role"]))
                fit = self._one_line_para(line, spec["role"], self._row(spec["role"])[3], room, fit)
            p = self._cell_para(cell, line, spec["role"], bold=True, first=i == 0, fit=fit)
            if spec.get("hang"):   # 강조 문장: 기호 뒤의 탭과 내어쓰기로 첫 줄의 문장과 둘째 줄을 같은 위치에서 시작
                p.paragraph_format.alignment = JC["LEFT"]
                p.paragraph_format.left_indent = Twips(tw(self._row(spec["role"])[6]) + tw(spec["hang"]))
                p.paragraph_format.first_line_indent = Twips(-tw(spec["hang"]))
        self._tc_style(cell._tc, spec["sides"], spec["fill"], spec["margin"])
        for b in cell._tc.tcPr.find(qn("w:tcBorders")):   # 상자 선은 표 괘선과 다른 색과 굵기 (밴드 테두리와 같은 값)
            if b.get(qn("w:val")) != "nil":
                b.set(qn("w:color"), spec["border"].lstrip("#"))
                b.set(qn("w:sz"), str(max(2, round(self.spec["band_border_mm"] * EIGHTHS_PER_MM))))
        self._spacer("band_pos", "after")
        return first

    def heading_para(self, role: str, label: str, pt: int | None):
        p = self._new_para(role)
        numpr = p._p.get_or_add_pPr().get_or_add_numPr()
        numpr.get_or_add_numId().val = 0
        self._run(p, label, role, pt=pt / HU_PER_PT if pt else None, bold=True if pt else None, fit=self.fit)
        return p

    def chapter_started(self, p):
        """장의 캡션 번호 재시작은 캡션 필드(SEQ \\r 1)가 담당"""

    def after_table(self, e):
        """셀 채움과 번호 집계는 표 기록 중에 처리"""

    def after_image(self, e):
        """번호 집계는 캡션 기록 중에 처리"""

    # ── 앞부분(표지, 목차), 머리말, 쪽번호 ─────────────────────────────────
    def _people_table(self, rows: list[list[str]], pt: float):
        """제출문의 참여 인력 표: 테두리 없는 3열(구분, 성명, 직급). 표 요소를 돌려줌"""
        t = self._new_table(len(rows), [round(self.body_w * ratio) for ratio in lib.LETTER_PEOPLE_WIDTHS])
        for row, values in zip(t.rows, rows):
            self._row_height(row, lib.LETTER_PEOPLE_ROW_H)
            for cell, value in zip(row.cells, values):
                p = self._cell_para(cell, "", "body", "LEFT")
                if value:
                    self._run(p, value, "body", pt=pt, bold=False, font_key=self._row("chapter")[2])
                self._tc_style(cell._tc, [], None, None)
        return t._tbl

    def _front_matter(self, cover: dict | None):
        """표지, 제출문, 목차를 앞 구역에 두고 본문 구역의 쪽번호를 1부터 시작. 문단 순서는 lib.front_matter_items
        제본용 쪽 맞춤은 제출문, 목차, 본문을 홀수 쪽 구역으로 시작. 앞 단위가 홀수 쪽에서 끝나면 Word가 빈 쪽을 삽입"""
        body = self.doc.element.body
        anchor = body[0]
        body_sect = self.doc.sections[0]._sectPr   # 본문 첫 구역 (간지를 쓰면 본문이 여러 구역)
        made = [self._new_para("body")._p]   # 앞 구역 첫머리의 빈 바탕글 줄 (hwpx 구역 첫 문단과 같음)
        front_start = None         # 열린 앞 구역의 시작 방식. 문서의 첫 구역은 None
        body_start = SECTION_NEXT
        section_first = False      # 구역 나눔 바로 뒤의 문단. 쪽 나눔을 구역 나눔이 대신함

        def close_front(next_start: str | None):
            """열린 앞 구역을 마지막 문단에서 닫음"""
            nonlocal front_start
            sect = copy.deepcopy(self._sect_template())
            if front_start:
                _insert_ordered(sect, _w("type", val=front_start), SECTPR_ORDER)
            made[-1].get_or_add_pPr().append(sect)
            front_start = next_start
            self._front_sections += 1
        for it in lib.front_matter_items(cover, self.toc, self.toc_items, self.toc_pages, self.letter, self.binding):
            kind = it["kind"]
            if kind == "odd_start":
                self.binding_sections += 1
                if it["key"] == "body":
                    body_start = SECTION_ODD
                else:
                    close_front(SECTION_ODD)
                    section_first = True
                continue
            page_break, section_first = bool(it.get("page_break")) and not section_first, False
            if kind in ("blank", "cover", "letter"):
                p = self._new_para("body", it.get("align", "CENTER"))
                p.paragraph_format.page_break_before = page_break or None
                if kind != "blank":
                    self._run(p, it["text"], "body", pt=it["pt"] / HU_PER_PT, bold=it["bold"],
                              font_key=self._row("chapter")[2])
            elif kind == "people":
                made.append(self._people_table(it["rows"], it["pt"] / HU_PER_PT))
                continue
            elif kind == "toc_title":
                p = self._new_para("chapter", "CENTER")
                p.paragraph_format.page_break_before = page_break
                self._text(p, it["text"], self._row("chapter")[3])
            else:  # toc_entry, list_entry
                item = it.get("item")
                role = "toc_chapter" if item == "chapter" else "toc_section"
                p = self._new_para(role)
                if kind == "list_entry":
                    p.paragraph_format.left_indent = Twips(tw(lib.TOC_LIST_INDENT))
                elif item not in ("chapter", "section"):   # 장과 절은 스타일의 여백 그대로
                    p.paragraph_format.left_indent = Twips(tw(lib.TOC_INDENT[item]))
                numbered = bool(it["name"]) or it["page"] is not None
                self._text(p, it["text"] + ("\t" if numbered else ""), self._row(role)[3])
                if it["page"] is not None:   # 항목 문구, 탭, 쪽번호 순서. 렌더러 쪽번호는 일반 글자
                    self._text(p, str(it["page"]), self._row(role)[3])
                elif it["name"]:   # 책갈피 방식은 쪽 참조
                    self._page_ref(p, it["name"], toc_refs.PLACEHOLDER)
            made.append(p._p)
        for el in made:
            anchor.addprevious(el)
        close_front(None)
        _insert_ordered(body_sect, _w("type", val=body_start), SECTPR_ORDER)
        _insert_ordered(body_sect, _w("pgNumType", start=1), SECTPR_ORDER)

    def _sect_template(self):
        """머리말과 꼬리말 참조, 쪽번호 시작, 첫 쪽 구분을 뺀 구역 설정 사본 (쪽 크기, 여백, 단)"""
        sect = copy.deepcopy(self.doc.element.body.sectPr)
        for tag in ("headerReference", "footerReference", "pgNumType", "titlePg", "type"):
            for el in sect.findall(qn(f"w:{tag}")):
                sect.remove(el)
        return sect

    def _first_body_section(self):
        """머리말, 꼬리말을 정의할 본문 첫 구역. 이후 구역은 Word 규칙대로 앞 구역의 정의를 이어 씀"""
        return self.doc.sections[self._front_sections]

    def _end_section(self, next_start: str):
        """열린 본문 구역을 직전 문단에서 닫고 다음 구역의 시작 방식을 정함. 닫는 구역의 시작 방식과 첫 쪽 구분은 구역을 열 때 정한 값"""
        body = self.doc.element.body
        last = body[-2] if body[-1].tag == qn("w:sectPr") else body[-1]
        if last.tag != qn("w:p") or last.find(qn("w:pPr") + "/" + qn("w:sectPr")) is not None:
            self.pending_break = False   # 구역 설정을 담을 문단이 없는 자리: 빈 바탕글 줄에 담음
            last = self._new_para("body")._p
        sect = self._sect_template()
        if self._section_divider:
            _insert_ordered(sect, _w("titlePg"), SECTPR_ORDER)
        _insert_ordered(sect, _w("type", val=self._section_start), SECTPR_ORDER)
        last.get_or_add_pPr().append(sect)
        self._section_start, self._section_divider = next_start, False
        self._body_closed += 1
        self.binding_sections += next_start == SECTION_ODD

    def binding_chapter_start(self):
        """제본용 쪽 맞춤: 새 쪽에서 시작하는 장을 홀수 쪽 구역으로 시작"""
        self._end_section(SECTION_ODD)
        self.pending_break = self._section_fresh = True   # 쪽 첫머리 문단. 쪽 나눔은 구역 나눔이 대신함

    def binding_divider_end(self):
        """제본용 쪽 맞춤: 간지 구역을 닫고 장 본문을 홀수 쪽 구역으로 시작. 간지 뒤의 짝수 쪽은 Word가 빈 쪽으로 둠"""
        self.binding_chapter_start()

    def binding_anchor(self, p):
        """장의 첫 문단 기록은 hwpx의 쪽 배치 조회용. docx는 구역 나눔이 홀수 쪽 시작을 담당"""

    def _finish_sections(self):
        """마지막 구역의 설정을 열린 구역의 상태에 맞춤 (제본용 쪽 맞춤). 간지 뒤에 장 본문 구역을 따로 두므로 마지막 구역이 간지로 시작하지 않음"""
        if not self.binding:
            return
        final = self.doc.element.body.sectPr
        for title in final.findall(qn("w:titlePg")):
            if not self._section_divider:
                final.remove(title)
        if self._body_closed:   # 본문 첫 구역의 시작 방식은 _front_matter가 정함
            _insert_ordered(final, _w("type", val=self._section_start), SECTPR_ORDER)

    def divider_emit(self, spec: dict, new_page: bool):
        """간지 쪽: 빈 바탕글 줄 뒤에 간지 밴드. 간지는 새 구역의 첫 쪽이며 첫 쪽 머리말과 꼬리말을 비워 쪽번호를 감춤
        Why 구역: Word는 쪽 단위 감추기 기능이 없어 구역의 '첫 쪽 다르게'로 한/글의 감추기와 같은 결과를 만듦"""
        body = self.doc.element.body
        if new_page:  # 앞 구역을 직전 문단에서 닫음. 새 구역은 다음 쪽에서 시작 (제본용 쪽 맞춤은 홀수 쪽)
            self._end_section(SECTION_ODD if self.binding else SECTION_NEXT)
        self._section_divider = True
        final = body.sectPr
        _insert_ordered(final, _w("titlePg"), SECTPR_ORDER)   # 마지막 구역도 간지로 시작하면 첫 쪽 구분 유지
        self.pending_break = False
        for _ in range(self.spec["divider_top_lines"]):
            self._new_para("body")
        return self.band_emit(spec)

    def set_header(self, spec: str | None):
        if not spec:
            return
        text, align = lib.parse_header_spec(spec)
        header = self._first_body_section().header
        header.is_linked_to_previous = False
        p = header.paragraphs[0]
        p.style = self.doc.styles[self.style_names[self.base_names["header_text"]]]
        p.paragraph_format.alignment = JC[align]
        self._text(p, text, self.rows[self.base_names["header_text"]][3])

    def set_page_number(self, on: bool):
        """꼬리말 가운데 '- N -'. 앞 구역(표지, 목차)은 쪽번호 없음"""
        if not on:
            return
        footer = self._first_body_section().footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0]
        p.style = self.doc.styles[self.style_names[self.base_names["page_number"]]]
        p.paragraph_format.alignment = JC["CENTER"]
        pt = self.rows[self.base_names["page_number"]][3]
        self._text(p, "- ", pt)
        for kind, text in (("begin", None), (None, " PAGE "), ("separate", None), (None, "1"), ("end", None)):
            r = p.add_run()
            if kind:
                r._r.append(_w("fldChar", fldCharType=kind))
            elif text == " PAGE ":
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = text
                r._r.append(it)
            else:
                r.text = text
        self._text(p, " -", pt)

    # ── 저장 ────────────────────────────────────────────────────────────
    def _write_footnotes(self):
        """각주 부품(footnotes.xml)과 설정의 구분선 참조. python-docx에 각주 API가 없어 부품을 직접 등록"""
        if not self._footnotes:
            return
        style_id = self.doc.styles[self.style_names[self.base_names["footnote"]]].style_id
        sep = ('<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
               '<w:r><w:separator/></w:r></w:p></w:footnote>'
               '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
               '<w:r><w:continuationSeparator/></w:r></w:p></w:footnote>')
        pt = self.rows[self.base_names["footnote"]][3]
        gap = self._space_twips(pt)

        def runs(text: str) -> str:  # 빈칸 조각에 한/글 빈칸 폭을 맞추는 자간 (본문 _text와 같은 규칙)
            out = []
            for part in SPACE_SPLIT_RE.split(text):
                if part:
                    rpr = f'<w:rPr><w:spacing w:val="{gap}"/></w:rPr>' if part[0] == " " and gap else ""
                    out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
            return "".join(out)
        frame = getattr(self, "part_frame", None)
        offset = frame.notes if frame and frame.notes else 0   # 구간 조판은 전체 문서의 각주 번호

        def indent(fid: int) -> str:
            """각주 띄어쓰기: 번호 자릿수에 맞춘 내어쓰기(번호, 번호 뒤 글자, 빈칸의 폭). 둘째 줄이 빈칸 뒤 글자의 시작 위치에서 시작"""
            if not self.note_space:
                return ""
            hang = tw(pt * HU_PER_PT * lib.note_prefix_em(str(offset + fid), FOOTNOTE_SUFFIX, self.spec["space_em"]))
            return f'<w:ind w:left="{hang}" w:hanging="{hang}"/>'
        gap_text = " " if self.note_space else ""   # 기본은 번호 뒤에 문구를 붙여 씀 (hwpx와 같게)
        notes = "".join(
            f'<w:footnote w:id="{fid}"><w:p><w:pPr><w:pStyle w:val="{style_id}"/>{indent(fid)}</w:pPr>'
            f'<w:r><w:footnoteRef/></w:r>{runs(FOOTNOTE_SUFFIX + gap_text + text)}</w:p></w:footnote>'
            for fid, text in self._footnotes)
        blob = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:footnotes {nsdecls("w")}>{sep}{notes}</w:footnotes>'
        part = Part(PackURI("/word/footnotes.xml"), CT.WML_FOOTNOTES, blob.encode("utf-8"), self.doc.part.package)
        self.doc.part.relate_to(part, RT.FOOTNOTES)
        settings = self.doc.settings.element
        fpr = parse_xml(f'<w:footnotePr {nsdecls("w")}><w:footnote w:id="-1"/><w:footnote w:id="0"/></w:footnotePr>')
        compat = settings.find(qn("w:compat"))
        compat.addprevious(fpr) if compat is not None else settings.append(fpr)

    def _blank_divider_pages(self):
        """간지 구역(첫 쪽 구분)의 첫 쪽 머리말과 꼬리말을 빈 정의로 명시
        Why: 첫 쪽 정의가 없으면 LibreOffice는 앞 구역의 기본 꼬리말(쪽번호)을 간지 쪽에 표시함"""
        for section in self.doc.sections:
            if section.different_first_page_header_footer:
                section.first_page_header.is_linked_to_previous = False
                section.first_page_footer.is_linked_to_previous = False

    def save(self, out: str):
        self._finish_sections()
        self._blank_divider_pages()
        self._write_footnotes()
        self.doc.save(os.path.abspath(out))
