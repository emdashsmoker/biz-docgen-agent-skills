"""DOCX 조판기: HWPX와 같은 원고 요소와 같은 양식 정의(form.py)로 Word 문서를 만든다.

양식 대응 원칙
- 스타일 수치(글꼴, 크기, 굵기, 장평, 자간, 정렬, 여백, 줄 간격)는 form.py 값을 단위만 바꿔 옮긴다
- 장·절·소절 제목은 Word 기본 제목 스타일에 입혀 탐색 창이 인식하게 한다
- 글머리 기호는 Word 글머리 목록으로 만들어 줄바꿈 시 둘째 줄이 본문 시작선에 맞게 한다
- 표 번호는 SEQ 필드로 넣고 필드 결과값을 미리 채워 필드를 갱신하지 않는 뷰어에서도 보이게 한다
- 목차는 일반 문단(항목 문구, 탭, PAGEREF 쪽 참조)으로 넣고 수록 항목마다 책갈피를 둔다. Word 목차 필드(TOC)는 쓰지 않는다
"""
from __future__ import annotations

import copy
import datetime as dt
import io
import math
import re
import sys

import config as C
import manuscript as M
import toc_refs
from config import msg
from form import FORMS, Char, Para, with_break_options
from hwpx_writer import MANUAL_SYMBOLS, cell_sides, load_profile, parse_cover, parse_header_spec

try:
    from docx import Document
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.opc.packuri import PackURI
    from docx.opc.part import XmlPart
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Emu
    from lxml import etree
except ImportError:   # pragma: no cover
    sys.exit(msg("err_no_docx"))

ALIGN = {"JUSTIFY": "both", "LEFT": "left", "CENTER": "center", "RIGHT": "right", "DISTRIBUTE": "distribute"}
FOOTNOTES_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"
EMU_PER_HWPUNIT = 127             # 914400 EMU / 7200 HWPUNIT
HWPUNIT_PER_TWIP = 5              # 7200 HWPUNIT / 1440 twip


def tw(hwpunit: float) -> int:
    """HWPUNIT(1/7200 in) → twip(1/1440 in)"""
    return round(hwpunit / HWPUNIT_PER_TWIP)


def el(tag: str, **attrs) -> "OxmlElement":
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn(k.replace("__", ":")), str(v))
    return e


def sub(parent, tag: str, **attrs):
    e = el(tag, **attrs)
    parent.append(e)
    return e


def bullet_hanging_pt(head: tuple, size: float) -> float:
    """글머리 기호 폭 + 기호 뒤 간격 + 폭 조정. 한/글 글머리 자동 내어쓰기와 같은 위치에 둘째 줄을 맞춘다."""
    _, char, offset, adjust = head
    return M.bullet_head_hu(char, size * 100, offset, adjust) / 100


def rpr_xml(char: Char, bold: bool | None = None) -> "OxmlElement":
    """글자 모양 → w:rPr. Word는 동아시아 글꼴 칸이 하나이므로 한글 슬롯 값을 쓴다."""
    faces, ratio, spacing = char.faces, char.ratios[0], char.spacings[0]
    r = el("w:rPr")
    sub(r, "w:rFonts", w__ascii=faces[1], w__hAnsi=faces[1], w__eastAsia=faces[0], w__cs=faces[0])
    b = char.bold if bold is None else bold
    sub(r, "w:b", w__val=int(b))
    sub(r, "w:bCs", w__val=int(b))
    sub(r, "w:color", w__val="000000")
    if spacing:
        sub(r, "w:spacing", w__val=round(char.size * spacing / 100 * 20))
    if ratio != 100:
        sub(r, "w:w", w__val=ratio)
    sub(r, "w:sz", w__val=round(char.size * 2))
    sub(r, "w:szCs", w__val=round(char.size * 2))
    return r


def ppr_xml(para: Para, char: Char, num_id: int | None = None, align: str | None = None,
            before_extra: int = 0, after_extra: int = 0, exact_line: int | None = None) -> "OxmlElement":
    """문단 모양 → w:pPr. 줄 간격은 글자 크기 대비 %이므로 최소 줄 높이로 옮긴다."""
    intent, left, right, prev, nxt = para.margin
    p = el("w:pPr")
    if para.keep_next:
        sub(p, "w:keepNext")
    if para.widow:   # 외톨이줄 보호 (HWPX 문단 모양의 widowOrphan과 같게). 문서 기본값은 끔
        sub(p, "w:widowControl", w__val=1)
    if num_id is not None:
        numpr = sub(p, "w:numPr")
        sub(numpr, "w:ilvl", w__val=0)
        sub(numpr, "w:numId", w__val=num_id)
    sub(p, "w:snapToGrid", w__val=0)
    if exact_line is not None:
        sub(p, "w:spacing", w__before=tw(prev + before_extra), w__after=tw(nxt + after_extra),
            w__line=exact_line, w__lineRule="exact")
    else:
        sub(p, "w:spacing", w__before=tw(prev + before_extra), w__after=tw(nxt + after_extra),
            w__line=round(char.size * para.line / 100 * 20), w__lineRule="atLeast")
    head = para.head if isinstance(para.head, tuple) and para.head[0] == "BULLET" else None
    if head and num_id is not None:
        hang = round(bullet_hanging_pt(head, char.size) * 20)
        sub(p, "w:ind", w__left=tw(left) + hang, w__right=tw(right), w__hanging=hang)
    elif intent < 0:
        sub(p, "w:ind", w__left=tw(left - intent), w__right=tw(right), w__hanging=tw(-intent))
    else:
        sub(p, "w:ind", w__left=tw(left), w__right=tw(right), w__firstLine=tw(intent))
    sub(p, "w:jc", w__val=ALIGN[align or para.align])
    return p


# 구역 설정(w:sectPr) 자식 요소의 스키마 순서
SECT_CHILD_ORDER = ["headerReference", "footerReference", "footnotePr", "endnotePr", "type", "pgSz", "pgMar",
                    "paperSrc", "pgBorders", "lnNumType", "pgNumType", "cols", "formProt", "vAlign",
                    "noEndnote", "titlePg", "textDirection", "bidi", "rtlGutter", "docGrid", "printerSettings"]


class DocxBuilder(M.TocMarks):
    def __init__(self, form_name: str, page_break: str, keep_next: bool = True, widow: bool = False):
        self.form = with_break_options(FORMS[form_name], keep_next, widow)   # 문단 나눔 설정 (build --keep-next, --widow-orphan)
        self.form_name = form_name
        self.p = load_profile(form_name)
        self.doc = Document()
        self.numbering = M.Numbering(page_break)
        self.style_ids: dict[str, str] = {}
        self.num_ids: dict[str, int] = {}
        self.pending_break = False
        self.part_frame = None      # 구간 조판의 앞뒤 조건 (build --part, M.PartFrame). 제목 번호와 각주 번호를 이어 가고 구간 앞뒤에 안내 쪽을 둠
        self.toc_items: list[tuple[str, str, str | None]] = []   # 목차 수록 항목 (M.TocMarks)
        self.caption_n = {"TABLE": 0, "PICTURE": 0}
        self.fn_part = None
        self.fn_count = 0
        self.notes = M.NoteRegistry(None)   # 출처 각주 통합과 쪽 중복 각주 정리 (build --footnote-merge, --footnote-page-dedupe)
        self.last_para = None
        self.body_w = self.form.page.width - self.form.page.left - self.form.page.right
        self.table_max_w = self.body_w - C.TABLE_INDENT_MARGIN
        self.numbered_square = False
        self.source_layout = C.DEFAULT_SOURCE_LAYOUT
        self.fit = None   # 조판 중인 요소의 조판 조정 (원고의 조판 조정 줄)
        self.toc = False
        self.toc_scope = C.TOC_SCOPE_DEFAULT
        self.toc_pages = None   # 렌더러 쪽번호 (M.TocMarks)
        self.cover = None
        self.page_number = False
        self.header_spec = None
        self.merge_mode = "auto"
        self.long_table_mode = "engine"
        self.cell_break = False
        self.note_space = False            # 각주 1칸 띄어쓰기 (build --footnote-space): 각주 번호 뒤에 빈칸을 두고 둘째 줄을 빈칸 뒤 글자에 맞춤
        self.one_line_count = 0            # 한 줄로 입력을 적용한 문단과 셀의 수 (원고의 조판 조정 줄)
        self.binding = False               # 제본용 쪽 맞춤 (build --binding): 표지 다음 단위, 본문, 장을 홀수 쪽 구역으로 시작
        self.section_ends: list = []       # 장 끝에 둔 구역 설정 요소 (제본용 쪽 맞춤). _finish가 본문 구역 설정으로 채움
        self.binding_sections = 0          # 홀수 쪽에서 시작하게 한 구역 수 (제본용 쪽 맞춤의 결과 알림)
        self._setup_styles()
        self._font_table()

    # ── 글꼴 표 ────────────────────────────────────────────────────────
    def _font_table(self):
        """양식 글꼴마다 영문 이름, 문자 집합, 계열을 글꼴 표에 기록한다. 글꼴 이름 자체는 바꾸지 않는다."""
        part = next(r.target_part for r in self.doc.part.rels.values() if r.reltype == RT.FONT_TABLE)
        root = parse_xml(part.blob)
        known = {f.get(qn("w:name")) for f in root.findall(qn("w:font"))}
        faces = {f for st in self.form.styles for f in st.char.faces} | set(self.form.default_char.faces)
        for face in sorted(faces - known):
            font = sub(root, "w:font", w__name=face)
            if face in C.DOCX_FONT_ALT_NAMES:
                sub(font, "w:altName", w__val=C.DOCX_FONT_ALT_NAMES[face])
            sub(font, "w:charset", w__val="81")
            family = "roman" if "Myeongjo" in C.DOCX_FONT_ALT_NAMES.get(face, "") else "swiss"
            sub(font, "w:family", w__val=family)
            sub(font, "w:pitch", w__val="variable")
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    # ── 스타일 ─────────────────────────────────────────────────────────
    def _style_el(self, style_id: str, name: str, kind: str = "paragraph"):
        styles = self.doc.styles.element
        st = next((s for s in styles.findall(qn("w:style")) if s.get(qn("w:styleId")) == style_id), None)
        if st is None:
            st = el("w:style", w__type=kind, w__styleId=style_id)
            sub(st, "w:name", w__val=name)
            sub(st, "w:qFormat")
            styles.append(st)
        for tag in ("w:pPr", "w:rPr", "w:link", "w:basedOn", "w:next"):
            for old in st.findall(qn(tag)):
                st.remove(old)
        return st

    def _setup_styles(self):
        form = self.form
        body = form.style("body")
        # 문서 기본값: 양식 바탕글 글꼴, 한국어 언어 설정, 문단 뒤 간격 없음
        defaults = self.doc.styles.element.find(qn("w:docDefaults"))
        rpr_def = defaults.find(qn("w:rPrDefault")).find(qn("w:rPr"))
        rpr_def.clear()
        for child in rpr_xml(body.char):
            rpr_def.append(child)
        # 라틴 언어를 ko-KR로 두면 LibreOffice가 숫자 중간(3,|456)에서 줄을 바꾼다. 기본값은 Word 한국어판 기본 문서와 같은 조합
        sub(rpr_def, "w:lang", w__val=C.label("language.latin"), w__eastAsia=C.label("language.east_asia"), w__bidi="ar-SA")
        ppr_def = defaults.find(qn("w:pPrDefault")).find(qn("w:pPr"))
        ppr_def.clear()
        # 외톨이줄 보호 끔 (HWPX 문단 모양의 widowOrphan과 같게). Why: 켜 두면 Word가 쪽 경계의 문단 줄을 다음 쪽으로 밀어 쪽 아래에 빈 줄이 생김
        sub(ppr_def, "w:widowControl", w__val=0)
        # 한글과 영문, 한글과 숫자 사이 자동 간격 끔 (HWPX 문단 모양의 autoSpacing과 같게)
        sub(ppr_def, "w:autoSpaceDE", w__val=0)
        sub(ppr_def, "w:autoSpaceDN", w__val=0)
        sub(ppr_def, "w:spacing", w__after=0, w__line=240, w__lineRule="auto")
        self._define_bullets()
        heading_map = C.DOCX_HEADING_STYLES[self.form_name]
        for st in form.styles:
            if st.kind != "PARA":
                continue
            if st.role == "body":
                sid = "Normal"
            elif st.role in heading_map:
                sid = heading_map[st.role].replace(" ", "")
            elif st.role == "footnote":
                sid = "FootnoteText"
            elif st.role == "toc_chapter":
                sid = "TOC1"
            elif st.role == "toc_section":
                sid = "TOC2"
            else:
                sid = "RB" + "".join(w.capitalize() for w in st.role.split("_"))
            self.style_ids[st.role] = sid
            builtin_name = {"Normal": "Normal", "FootnoteText": "footnote text", "TOC1": "toc 1", "TOC2": "toc 2"}.get(sid)
            if sid.startswith("Heading"):
                builtin_name = "heading " + sid[-1]
            elif sid == "Title":
                builtin_name = "Title"
            el_ = self._style_el(sid, builtin_name or st.name)
            if builtin_name is None:
                el_.find(qn("w:name")).set(qn("w:val"), st.name)
            if sid != "Normal":
                el_.insert(1, el("w:basedOn", w__val="Normal"))
                el_.insert(2, el("w:next", w__val=sid if st.next_self else "Normal"))
            outline = None
            if sid.startswith("Heading"):
                outline = int(sid[-1]) - 1
            ppr = ppr_xml(st.para, st.char, self.num_ids.get(st.role))
            if st.role in ("toc_chapter", "toc_section"):
                tabs = el("w:tabs")
                sub(tabs, "w:tab", w__val="right", w__leader="dot", w__pos=tw(C.TOC_TAB_POS))
                ppr.insert(2, tabs)
            if outline is not None:
                ppr.append(el("w:outlineLvl", w__val=outline))
            el_.append(ppr)
            el_.append(rpr_xml(st.char))
        ref = self._style_el("FootnoteReference", "footnote reference", "character")
        rpr = el("w:rPr")
        sub(rpr, "w:vertAlign", w__val="superscript")
        ref.append(rpr)
        self._fix_style_order()

    def _fix_style_order(self):
        """pPr 안 자식 순서를 스키마 순서로 정렬 (Word는 순서가 어긋난 문서를 손상으로 인식)"""
        order = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "widowControl", "numPr", "pBdr", "shd", "tabs",
                 "suppressAutoHyphens", "autoSpaceDE", "autoSpaceDN", "snapToGrid", "spacing", "ind", "jc", "outlineLvl",
                 "sectPr"]
        for ppr in self.doc.styles.element.iter(qn("w:pPr")):
            sort_children(ppr, order)

    def _define_bullets(self):
        """글머리 역할마다 Word 글머리 목록 정의를 만든다 (단일 수준)"""
        numbering = self.doc.part.numbering_part.element
        next_abs = max([int(a.get(qn("w:abstractNumId"))) for a in numbering.findall(qn("w:abstractNum"))] + [-1]) + 1
        next_num = max([int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))] + [0]) + 1
        for st in self.form.styles:
            head = st.para.head
            if not (isinstance(head, tuple) and head[0] == "BULLET"):
                continue
            abstract = el("w:abstractNum", w__abstractNumId=next_abs)
            sub(abstract, "w:multiLevelType", w__val="singleLevel")
            lvl = sub(abstract, "w:lvl", w__ilvl=0)
            sub(lvl, "w:start", w__val=1)
            sub(lvl, "w:numFmt", w__val="bullet")
            sub(lvl, "w:lvlText", w__val=head[1])
            sub(lvl, "w:lvlJc", w__val="left")
            hang = round(bullet_hanging_pt(head, st.char.size) * 20)
            lppr = sub(lvl, "w:pPr")
            sub(lppr, "w:ind", w__left=tw(st.para.margin[1]) + hang, w__hanging=hang)
            lrpr = sub(lvl, "w:rPr")
            face = st.char.faces[0]
            sub(lrpr, "w:rFonts", w__ascii=face, w__hAnsi=face, w__eastAsia=face, w__cs=face, w__hint="eastAsia")
            sub(lrpr, "w:b", w__val=int(st.char.bold))
            sub(lrpr, "w:sz", w__val=round(st.char.size * 2))
            # abstractNum은 num보다 앞에 와야 한다
            first_num = numbering.find(qn("w:num"))
            if first_num is not None:
                first_num.addprevious(abstract)
            else:
                numbering.append(abstract)
            num = sub(numbering, "w:num", w__numId=next_num)
            sub(num, "w:abstractNumId", w__val=next_abs)
            self.num_ids[st.role] = next_num
            next_abs += 1
            next_num += 1

    # ── 문단 ───────────────────────────────────────────────────────────
    def _body_append(self, element):
        """본문 끝(문서 구역 설정 앞)에 요소를 붙인다"""
        body = self.doc.element.body
        body.insert(len(body) - 1, element)
        return element

    def _new_p(self, role: str | None, ppr_extra=None):
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        if role:
            sub(ppr, "w:pStyle", w__val=self.style_ids.get(role, "Normal"))
        if ppr_extra is not None:
            for child in list(ppr_extra):
                ppr.append(child)
        if self.pending_break and role is not None:
            ppr.append(el("w:pageBreakBefore"))
            self.pending_break = False
        sort_children(ppr, ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "widowControl", "numPr", "pBdr",
                            "shd", "tabs", "suppressAutoHyphens", "snapToGrid", "spacing", "ind", "jc", "outlineLvl"])
        return p

    def _run(self, text: str, rpr=None):
        r = el("w:r")
        if rpr is not None:
            r.append(rpr)
        for token in re.split(r"([\t\n])", text):   # 탭은 w:tab, 줄 경계는 w:br
            if token == "\t":
                sub(r, "w:tab")
            elif token == "\n":
                sub(r, "w:br")
            elif token:
                t = sub(r, "w:t")
                t.text = token
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        return r

    def _line_style(self, role: str) -> M.LineStyle | None:
        """역할 스타일의 글자 크기, 장평, 자간과 줄 앞 폭(문단의 좌우 여백과 글머리 폭). 양식에 없는 역할은 None"""
        st = self.form.style(role)
        if st is None:
            return None
        head = st.para.head if isinstance(st.para.head, tuple) and st.para.head[0] == "BULLET" else None
        lead = st.para.margin[1] + st.para.margin[2] + (bullet_hanging_pt(head, st.char.size) * 100 if head else 0)
        return M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0], lead)

    def _one_line_fit(self, text: str, style: M.LineStyle, inner_w: float, fit: dict | None) -> tuple[dict | None, float]:
        """한 줄로 입력을 적용한 문단의 조판 조정. 글자를 안쪽 폭 inner_w의 한 줄에 담는 장평 증감을 글자 폭 추정으로 계산하여 조판 조정의 장평에 더한다.
        반환: (장평 증감을 더한 조판 조정, 스타일 장평에 증감을 더한 장평 %).
        Why 장평 기록: Word의 글자 맞춤 설정은 LibreOffice가 표시하지 않고 짧은 글자를 폭에 맞춰 늘림. 글자 모양의 장평은 Word와 LibreOffice가 같게 표시하고 넘치는 글자만 줄임.
        Why 장평: Word의 빈칸은 글자 크기의 0.28배로 좁아 자간을 줄이면 어절 사이 간격이 먼저 사라지고 LibreOffice는 큰 음수 자간을 줄 폭에 모두 반영하지 않음. 장평은 글자와 빈칸을 같은 비율로 줄임"""
        style = style.fitted(fit)
        delta = M.squeeze_ratio(text, style, inner_w, C.SPACE_EM_DOCX, C.ONE_LINE_DOCX_SLACK)
        return M.squeezed(fit, delta), style.ratio + delta

    def _one_line_para(self, text: str, role: str, inner_w: float, fit: dict | None) -> dict | None:
        """한 줄로 입력을 적용한 문단 하나를 집계하고 그 문단의 조판 조정을 돌려준다. 추정 장평이 알림 기준보다 작으면 WARN으로 알림"""
        self.one_line_count += 1
        fit, ratio = self._one_line_fit(text, self._line_style(role) or self._line_style("body"), inner_w, fit)
        if ratio < C.ONE_LINE_WARN_RATIO:
            print(msg("warn_one_line_para", text=M.shown_text(text)[:C.ONE_LINE_SAMPLE_CHARS], item=msg("one_line_item_ratio"),
                      value=f"{ratio:.0f}", limit=C.ONE_LINE_WARN_RATIO))
        return fit

    def _fit_ppr(self, st, extra):
        """조판 조정의 줄 간격 증감을 문단 속성에 더한다. 조정이 없으면 받은 속성을 그대로 돌려준다"""
        if not (self.fit or {}).get("line"):
            return extra
        extra = el("w:pPr") if extra is None else extra
        line = M.fit_value("line", st.para.line, self.fit)
        sub(extra, "w:spacing", w__line=round(st.char.size * line / 100 * 20), w__lineRule="atLeast")
        return extra

    def _fit_rpr(self, rpr, char):
        """조판 조정의 장평과 자간 증감을 run 속성에 더한다. 조정이 없으면 받은 속성을 그대로 돌려준다"""
        fit = self.fit or {}
        if char is None or not (fit.get("ratio") or fit.get("spacing")):
            return rpr
        rpr = el("w:rPr") if rpr is None else rpr
        sub(rpr, "w:spacing", w__val=round(char.size * M.fit_value("spacing", char.spacings[0], fit) / 100 * 20))
        sub(rpr, "w:w", w__val=round(M.fit_value("ratio", char.ratios[0], fit)))
        sort_children(rpr, ["b", "bCs", "i", "iCs", "spacing", "w", "vertAlign"])
        return rpr

    def _fmt_rpr(self, kind: str, bold: bool = False):
        rpr = el("w:rPr")
        if bold or kind == "bold":   # 머리글 셀은 모든 run에 굵게를 더함
            sub(rpr, "w:b")
            sub(rpr, "w:bCs")
        if kind == "italic":
            sub(rpr, "w:i")
            sub(rpr, "w:iCs")
        elif kind in ("sup", "sub"):
            sub(rpr, "w:vertAlign", w__val="superscript" if kind == "sup" else "subscript")
        return rpr

    def para(self, role: str, text: str, footnotes: dict | None = None, no_bullet: bool = False):
        st = self.form.style(role) or self.form.style("body")
        head = st.para.head
        is_bullet = isinstance(head, tuple) and head[0] == "BULLET"
        extra = None
        numbered = role == "square" and self.numbered_square and M.NUMBERED_SQUARE_RE.match(text)
        if no_bullet or numbered:
            # 숫자 헤더: 글머리를 끄고 왼쪽 여백 유지. 번호 폭만큼 내어써서 둘째 줄을 번호 뒤 글자에 맞춘다
            hang = round(st.char.size * 100 * M.number_prefix_em(text, C.SPACE_EM_DOCX)) if numbered else 0
            extra = el("w:pPr")
            numpr = sub(extra, "w:numPr")
            sub(numpr, "w:ilvl", w__val=0)
            sub(numpr, "w:numId", w__val=0)
            sub(extra, "w:ind", w__left=tw(st.para.margin[1] + hang), w__hanging=tw(hang))
            if numbered:   # 양쪽 정렬은 접힌 첫 줄의 빈칸을 늘려 번호 뒤 글자 위치를 옮기므로 왼쪽 정렬
                sub(extra, "w:jc", w__val="left")
        elif not is_bullet and role in MANUAL_SYMBOLS:
            text = MANUAL_SYMBOLS[role] + text
        elem_fit = self.fit
        if (elem_fit or {}).get(C.FIT_ONE_LINE):   # _fit_rpr가 읽는 조판 조정을 한 줄에 담는 장평을 더한 값으로 둠
            self.fit = self._one_line_para(text, role, self.body_w, elem_fit)
        p = self._new_p(role, self._fit_ppr(st, extra))
        self._append_inline(p, text, footnotes, st.char)
        self.fit = elem_fit
        return self._body_append(p)

    def _append_inline(self, p, text: str, footnotes: dict | None = None, char=None):
        """인라인 서식(굵게, 기울임, 첨자)을 run으로 나누어 붙인다. 각주 참조는 footnotes가 있을 때만 처리"""
        for kind, seg in M.inline_segments(text):
            if kind == "footnote":
                if footnotes is not None:
                    self._footnote_ref(p, footnotes.get(seg, ""))
            elif kind in ("bold", "italic", "sup", "sub"):
                p.append(self._run(seg, self._fit_rpr(self._fmt_rpr(kind), char)))
            else:
                p.append(self._run(seg, self._fit_rpr(None, char)))

    # ── 각주 ───────────────────────────────────────────────────────────
    def _footnotes(self):
        if self.fn_part is None:
            xml = (f'<w:footnotes {nsdecls("w", "r")}>'
                   '<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
                   '<w:r><w:separator/></w:r></w:p></w:footnote>'
                   '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
                   '<w:r><w:continuationSeparator/></w:r></w:p></w:footnote></w:footnotes>')
            self.fn_part = XmlPart(PackURI("/word/footnotes.xml"), FOOTNOTES_CT, parse_xml(xml), self.doc.part.package)
            self.doc.part.relate_to(self.fn_part, RT.FOOTNOTES)
            settings = self.doc.settings.element
            fpr = el("w:footnotePr")
            sub(fpr, "w:footnote", w__id=-1)
            sub(fpr, "w:footnote", w__id=0)
            insert_settings_child(settings, fpr)
        return self.fn_part.element

    def _footnote_ref(self, p, text: str):
        """본문 각주 번호는 위 첨자, 번호 뒤 문자(한/글 각주 모양의 ')')를 같은 첨자로 붙인다.
        출처 각주 통합의 반복 인용과 쪽 중복 각주 정리의 대상은 앞 각주 번호의 상호참조로 대체하거나 표시를 생략한다"""
        index = len(self.notes.keys)
        action, first = self.notes.resolve(text)
        if self.notes.probe:   # 쪽 판별용 조판. 인용 위치에 책갈피를 두어 렌더러가 그 위치의 쪽을 알리게 함
            mark_id = C.DOCX_NOTE_PROBE_ID_BASE + index
            p.append(el("w:bookmarkStart", w__id=mark_id, w__name=C.DOCX_NOTE_PROBE_BOOKMARK.format(n=index)))
            p.append(el("w:bookmarkEnd", w__id=mark_id))
        if action is M.NoteAction.REF:
            self._note_crossref(p, *first)
        if action is not M.NoteAction.NEW:
            return
        notes = self._footnotes()
        self.fn_count += 1
        nid = self.fn_count
        r = el("w:r")
        rpr = sub(r, "w:rPr")
        sub(rpr, "w:rStyle", w__val="FootnoteReference")
        sub(r, "w:footnoteReference", w__id=nid)
        p.append(r)
        self.notes.remember((nid, r))
        sup = el("w:rPr")
        sub(sup, "w:vertAlign", w__val="superscript")
        p.append(self._run(self.form.page.note_suffix, sup))
        note = sub(notes, "w:footnote", w__id=nid)
        np_ = sub(note, "w:p")
        ppr = sub(np_, "w:pPr")
        sub(ppr, "w:pStyle", w__val="FootnoteText")
        fr = sub(np_, "w:r")
        frpr = sub(fr, "w:rPr")
        sub(frpr, "w:vertAlign", w__val="baseline")   # 각주 영역의 번호는 본문 크기 (한/글 각주 모양과 같게)
        sub(fr, "w:footnoteRef")
        suffix = self.form.page.note_suffix
        if self.note_space:
            # 번호 뒤 빈칸 1칸. 둘째 줄은 번호 자릿수에 맞춘 내어쓰기(번호, 번호 뒤 문자, 빈칸의 폭)로 빈칸 뒤 글자의 시작 위치에 맞춤
            # Why 빈칸: LibreOffice는 각주 번호 뒤의 첫 탭을 그리지 않으므로 탭으로 띄운 간격은 검수 렌더에 보이지 않음
            st = self.form.style("footnote")
            number = str((self.part_frame.notes if self.part_frame else 0) + nid)   # 구간 조판은 전체 문서의 번호
            hang = tw(st.char.size * 100 * M.note_prefix_em(number, suffix, C.SPACE_EM_DOCX, st.char.ratios[1], st.char.spacings[1]))
            sub(ppr, "w:ind", w__left=tw(st.para.margin[1]) + hang, w__hanging=hang)
            suffix += " "
        np_.append(self._run(suffix))   # 기본은 번호 뒤에 문구를 붙여 씀 (HWPX와 같게)
        self._append_inline(np_, text)   # 각주 본문도 본문과 같은 인라인 서식 적용

    def _note_crossref(self, p, nid: int, ref_run):
        """각주 번호 상호참조(Word NOTEREF 필드). 첫 각주의 참조 run을 책갈피로 감싸고 그 책갈피를 가리킨다.
        번호는 저장값이며 Word가 필드를 갱신할 때 다시 매긴다. 각주 번호는 문서 전체에서 이어지므로 순번과 같음"""
        name = C.DOCX_NOTE_BOOKMARK.format(n=nid)
        prev = ref_run.getprevious()
        if prev is None or prev.tag != qn("w:bookmarkStart"):
            mark_id = C.DOCX_NOTE_BOOKMARK_ID_BASE + nid
            ref_run.addprevious(el("w:bookmarkStart", w__id=mark_id, w__name=name))
            ref_run.addnext(el("w:bookmarkEnd", w__id=mark_id))

        def ref_rpr():   # 각주 참조와 같은 글자 스타일(위 첨자)
            rpr = el("w:rPr")
            sub(rpr, "w:rStyle", w__val="FootnoteReference")
            return rpr
        for r in field_runs(f" NOTEREF {name} \\f \\h ", str(nid), ref_rpr):
            p.append(r)
        sup = el("w:rPr")
        sub(sup, "w:vertAlign", w__val="superscript")
        p.append(self._run(self.form.page.note_suffix, sup))

    # ── 헤더 계위 ───────────────────────────────────────────────────────
    def heading(self, level: int, text: str):
        text = M.NUM_PREFIX_RE.sub("", text).strip()
        role = ("chapter", "section", "subsection", "ganada")[level - 1]
        if self.numbering.advance(level):
            self.pending_break = True
        if self.binding and level == 1 and self.pending_break:   # 제본용 쪽 맞춤: 새 쪽에서 시작하는 장은 홀수 쪽 구역으로 시작
            self._end_section()
        label = M.heading_label(self.p, self.numbering.n, level, text)
        p = self.para(role, label)
        self.toc_mark(role, label, p)
        if level == 1 and self.p.get("caption_prefix"):
            self.caption_n = {"TABLE": 0, "PICTURE": 0}

    # ── 캡션 ───────────────────────────────────────────────────────────
    def _caption(self, kind: str, text: str, before: int, after: int, obj_w: int):
        """<표 1-3> 제목. 번호는 SEQ 필드이며 장 체계 양식은 제목 1 스타일마다 번호를 새로 시작(\\s 1). 장 첫 캡션에는 \\r 1을 함께 둠.
        obj_w는 캡션이 속한 표나 그림 표의 폭. HWPX 캡션 개체처럼 이 폭 안에서 줄을 바꾸도록 양쪽을 들여씀"""
        self.caption_n[kind] += 1
        role = "table_title" if kind == "TABLE" else "fig_title"
        st = self.form.style(role)
        extra = el("w:pPr")
        if kind == "TABLE":   # 표 캡션은 표 위에 붙어 함께 이동
            sub(extra, "w:keepNext")
        intent, left, right, prev, nxt = st.para.margin
        sub(extra, "w:spacing", w__before=tw(prev + before), w__after=tw(nxt + after),
            w__line=round(st.char.size * st.para.line / 100 * 20), w__lineRule="atLeast")
        side = max((self.body_w - obj_w) // 2, 0)   # 표와 그림은 본문 폭 가운데에 놓임
        if intent < 0:
            sub(extra, "w:ind", w__left=tw(left + side - intent), w__right=tw(right + side), w__hanging=tw(-intent))
        else:
            sub(extra, "w:ind", w__left=tw(left + side), w__right=tw(right + side), w__firstLine=tw(intent))
        p = self._new_p(role, extra)
        open_b, close_b = C.caption_marks(kind)
        prefix = self.p.get("caption_prefix", "").format(c=max(self.numbering.n["chapter"], 1))
        p.append(self._run(open_b + prefix))
        seq = C.caption_seq(kind)
        reset = ""
        if self.p.get("caption_prefix"):
            # Why \r 1: LibreOffice는 \s 1로 번호를 다시 세지 않아 검수 PDF와 동봉 PDF의 번호가 장을 넘어 이어짐. 장 첫 캡션을 1로 고정. \s 1은 Word 동작을 위해 유지
            reset = " \\r 1 \\s 1" if self.caption_n[kind] == 1 else " \\s 1"
        instr = f" SEQ {seq} \\* ARABIC{reset} "
        for r in field_runs(instr, str(self.caption_n[kind])):
            p.append(r)
        p.append(self._run(close_b + text))
        self.toc_mark(C.CAPTION_KINDS[kind], f"{open_b}{prefix}{self.caption_n[kind]}{close_b}{text}", p)
        return self._body_append(p)

    # ── 표 ──────────────────────────────────────────────────────────────
    def table(self, e: M.Element):
        plan = M.table_plan(e, self.merge_mode)
        rows, hdr, aligns = plan["rows"], plan["hdr"], plan["aligns"]
        nrow, ncol = len(rows), len(rows[0])
        font = self._cell_font(self.fit)
        widths = e.data.get("split_widths") or M.table_col_widths(rows, e.data.get("colwidth"), self.table_max_w, font, e.text)
        if len(e.data["rows"]) > C.LONG_TABLE_ROWS and self.long_table_mode == "split" and not e.data.get("split_done"):
            for sub_e in M.split_long_table(e, widths):
                self.table(sub_e)
            return
        unit = e.data.get("unit")
        sources = e.data.get("sources", [])
        pos = self.form.style(M.table_pos_role(bool(e.text), self.form.style("fig_pos") is not None))
        long_table = nrow > C.LONG_TABLE_ROWS and not e.data.get("split_done")
        # 쪽 경계에서 나누는 표: 행 묶음 해제와 제목 행 반복 대상
        page_split = M.table_page_split(e, C.LONG_TABLE_PAGE_SPLIT["docx"] if long_table else None, self.cell_break)
        if e.text:
            self._caption("TABLE", e.text, before=pos.para.margin[3], after=C.CAPTION_GAP, obj_w=sum(widths))
        elif not self.pending_break:   # 캡션 없는 표: 그림 위치 스타일의 위 여백을 빈 문단으로 옮김 (쪽 첫머리는 제외)
            self._spacer(pos.para.margin[3])
        for ri, c0, c1 in plan["skipped"]:
            print(msg("warn_hmerge_overlap", row=ri, c0=c0, c1=c1))
        # 격자: (행, 열) → 셀 정보. 병합으로 가려지는 칸은 None
        grid = [[{"text": v, "span": 1, "vmerge": None} for v in row] for row in rows]
        for r0, c0, r1, c1 in plan["regions"]:   # 세로, 가로, 직사각형 병합
            span = c1 - c0 + 1
            grid[r0][c0]["span"] = span
            if r1 > r0:
                grid[r0][c0]["vmerge"] = "restart"
            for rr in range(r0, r1 + 1):
                if rr > r0:
                    grid[rr][c0] = {"text": "", "span": span, "vmerge": "continue"}
                for cc in range(c0 + 1, c1 + 1):
                    grid[rr][cc] = None
        tbl = self._tbl(widths)
        if self.pending_break:   # 캡션 없는 표 앞의 쪽 나눔은 빈 문단으로 옮긴다
            self._page_break_para()
        cell_style = self.form.style("table_cell")
        header_repeat = bool(page_split)
        attached = M.one_line_attached(self.fit)   # 한 줄로 입력을 적용할 부속 행의 종류
        if unit:
            self._transparent_row(tbl, widths, unit, "unit", "right", header=header_repeat, one_line="unit" in attached)
        one_line = M.one_line_cells(self.fit, nrow, ncol)   # 한 줄로 입력을 적용할 칸
        tight: list[tuple[float, str]] = []          # 추정 장평이 알림 기준보다 작은 칸 (장평, 문구)
        line_counts = M.row_line_counts(rows, widths, font, plan["vspans"], hdr, one_line)
        line_scale = M.fit_line_scale(cell_style.para.line, self.fit)
        for ri, row in enumerate(rows):
            is_head = ri < hdr
            # 나누는 표에서도 머리글 행은 첫 본문 행과, 마지막 본문 행은 출처 행과 같은 쪽에 둠. 단위 행과 출처 행은 _transparent_row가 다음 행에 연결
            keep = not page_split or is_head or (bool(sources) and ri == nrow - 1)
            row_h = M.row_height(line_counts[ri], line_scale)
            tr = sub(tbl, "w:tr")
            trpr = sub(tr, "w:trPr")
            if page_split != C.PAGE_SPLIT_LINE:   # 나눔만 행 안의 줄 사이에서 나뉨
                sub(trpr, "w:cantSplit")
            sub(trpr, "w:trHeight", w__val=tw(row_h), w__hRule="atLeast")
            if is_head and header_repeat:
                sub(trpr, "w:tblHeader")
            c = 0
            while c < ncol:
                cell = grid[ri][c]
                if cell is None:
                    c += 1
                    continue
                span = cell["span"]
                tc = sub(tr, "w:tc")
                tcpr = sub(tc, "w:tcPr")
                sub(tcpr, "w:tcW", w__w=tw(sum(widths[c:c + span])), w__type="dxa")
                if span > 1:
                    sub(tcpr, "w:gridSpan", w__val=span)
                if cell["vmerge"]:
                    sub(tcpr, "w:vMerge", w__val=cell["vmerge"])
                self._cell_borders(tcpr, cell_sides(c, c + span - 1, ncol))
                if is_head:
                    sub(tcpr, "w:shd", w__val="clear", w__color="auto", w__fill=C.HEADER_FILL.lstrip("#"))
                sub(tcpr, "w:vAlign", w__val="center")
                text = "" if cell["vmerge"] == "continue" or cell["text"].strip() in ("^", "<") else cell["text"]
                squeeze_w = sum(widths[c:c + span]) - 2 * C.CELL_MARGIN_LR if (ri, c) in one_line and text.strip() else None
                lowest = self._cell_paragraphs(tc, text, M.cell_align(aligns[c], text), is_head, cell_style, keep=keep, one_line_w=squeeze_w)
                if squeeze_w is not None:
                    self.one_line_count += 1
                    if lowest[0] < C.ONE_LINE_WARN_RATIO:
                        tight.append(lowest)
                c += span
        if tight:
            ratio, sample = min(tight)
            print(msg("warn_one_line_table", title=e.text or rows[0][0], n=len(tight), limit=C.ONE_LINE_WARN_RATIO,
                      item=msg("one_line_item_ratio"), value=f"{ratio:.0f}", text=M.shown_text(sample)[:C.ONE_LINE_SAMPLE_CHARS]))
        for k, src in enumerate(sources):
            self._transparent_row(tbl, widths, src, "source", "left", one_line=M.attached_row_kind(src) in attached)
        self._body_append(tbl)
        self._spacer(pos.para.margin[4])

    def _tbl(self, widths: list[int]):
        tbl = el("w:tbl")
        tblpr = sub(tbl, "w:tblPr")
        sub(tblpr, "w:tblW", w__w=tw(sum(widths)), w__type="dxa")
        sub(tblpr, "w:jc", w__val="center")
        sub(tblpr, "w:tblLayout", w__type="fixed")
        mar = sub(tblpr, "w:tblCellMar")
        sub(mar, "w:top", w__w=tw(C.CELL_MARGIN_TB), w__type="dxa")
        sub(mar, "w:left", w__w=tw(C.CELL_MARGIN_LR), w__type="dxa")
        sub(mar, "w:bottom", w__w=tw(C.CELL_MARGIN_TB), w__type="dxa")
        sub(mar, "w:right", w__w=tw(C.CELL_MARGIN_LR), w__type="dxa")
        sub(tblpr, "w:tblLook", w__val="0000", w__firstRow=0, w__lastRow=0, w__firstColumn=0, w__lastColumn=0,
            w__noHBand=1, w__noVBand=1)
        grid = sub(tbl, "w:tblGrid")
        for w in widths:
            sub(grid, "w:gridCol", w__w=tw(w))
        return tbl

    @staticmethod
    def _cell_borders(tcpr, sides: list[str], width_mm: float = C.BORDER_WIDTH_MM):
        b = sub(tcpr, "w:tcBorders")
        size = round(width_mm / 25.4 * 72 * 8)   # 1/8pt 단위
        for side in ("top", "left", "bottom", "right"):
            if side in sides:
                sub(b, f"w:{side}", w__val="single", w__sz=size, w__space=0, w__color=C.BORDER_COLOR.lstrip("#"))
            else:
                sub(b, f"w:{side}", w__val="nil")

    def _cell_font(self, fit: dict | None = None) -> M.CellFont:
        """표 셀 줄 스타일 (열 폭과 행 줄 수 산정용)"""
        def line_style(role: str) -> M.LineStyle | None:   # 셀 글머리 스타일이 없는 양식은 None
            st = self.form.style(role)
            if st is None:
                return None
            head = st.para.head if isinstance(st.para.head, tuple) and st.para.head[0] == "BULLET" else None
            lead = st.para.margin[1] + st.para.margin[2] + (bullet_hanging_pt(head, st.char.size) * 100 if head else 0)
            return M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0], lead).fitted(fit)
        plain = tuple(s for s in (line_style("table_cell"), line_style("table_cell_left")) if s)
        return M.CellFont(C.SPACE_EM_DOCX, plain, line_style("table_cell_bullet"), line_style("table_cell_dash"))

    def _cell_paragraphs(self, tc, text: str, align: str, is_head: bool, cell_style, keep: bool, one_line_w: float | None = None):
        """셀의 줄(개행)마다 문단 하나를 기록한다. one_line_w는 한 줄로 입력을 적용한 셀의 안쪽 폭 (HWPUNIT).
        반환: 한 줄로 입력을 적용한 셀에서 추정 장평이 가장 작은 줄의 (장평 %, 문구), 그 밖에는 None"""
        lines = text.split("\n")
        cell_fit, lowest = self.fit, None
        for ln in lines:
            role = "table_cell"
            body = ln
            if not is_head:
                st = ln.lstrip()
                if st.startswith(M.CELL_BULLET_MARKS) and self.form.style("table_cell_bullet"):
                    role, body = "table_cell_bullet", M.CELL_MARK_RE.sub("", ln)
                elif st.startswith("- ") and self.form.style("table_cell_dash"):
                    role, body = "table_cell_dash", M.CELL_MARK_RE.sub("", ln)
                elif align == "LEFT":
                    role = "table_cell_left" if self.form.style("table_cell_left") else "table_cell"
            if one_line_w is not None:   # _fit_rpr가 읽는 조판 조정을 이 줄을 한 줄에 담는 장평을 더한 값으로 둠
                self.fit, ratio = self._one_line_fit(body, self._line_style(role), one_line_w, cell_fit)
                lowest = min(lowest or (ratio, body), (ratio, body))
            extra = self._fit_ppr(self.form.style(role), el("w:pPr"))
            if keep:
                sub(extra, "w:keepNext")
            if role in ("table_cell", "table_cell_left"):
                st_ = self.form.style(role)
                if align == "LEFT" and not is_head and st_.para.align not in ("LEFT", "JUSTIFY"):
                    sub(extra, "w:jc", w__val="left")
                elif align == "RIGHT" and not is_head:
                    sub(extra, "w:jc", w__val="right")
                elif is_head:
                    sub(extra, "w:jc", w__val=ALIGN[cell_style.para.align])
            p = el("w:p")
            ppr = sub(p, "w:pPr")
            sub(ppr, "w:pStyle", w__val=self.style_ids[role])
            for child in list(extra):
                ppr.append(child)
            sort_children(ppr, ["pStyle", "keepNext", "numPr", "spacing", "ind", "jc"])
            for kind, seg in M.inline_segments(body):
                if kind == "footnote":   # 셀 안의 각주 참조는 지원하지 않아 표기 그대로 둠
                    kind, seg = "plain", f"[^{seg}]"
                rpr = self._fit_rpr(self._fmt_rpr(kind, bold=is_head), self.form.style(role).char)
                p.append(self._run(seg, rpr if len(rpr) else None))
            tc.append(p)
        self.fit = cell_fit
        return lowest

    def _transparent_row(self, tbl, widths, text: str, role: str, align: str, header: bool = False, one_line: bool = False):
        """표 안의 투명 병합 행 (단위, 출처). 표와 함께 이동한다. 조판 조정의 장평과 자간은 본문 셀과 같이 적용하여 투명 행도 같은 수단으로 줄 정리.
        one_line은 한 줄로 입력의 적용 여부. 행의 줄(개행) 가운데 가장 긴 줄이 한 줄에 담기는 장평을 행 전체에 기록"""
        tr = sub(tbl, "w:tr")
        trpr = sub(tr, "w:trPr")
        sub(trpr, "w:cantSplit")
        st = self.form.style(role)
        row_h = M.source_row_height(text.count("\n") + 1, st.char.size * st.para.line)   # 글자 크기(pt)와 줄 간격(%)의 곱이 HWPUNIT 줄 높이
        sub(trpr, "w:trHeight", w__val=tw(row_h), w__hRule="atLeast")
        if header:
            sub(trpr, "w:tblHeader")
        tc = sub(tr, "w:tc")
        tcpr = sub(tc, "w:tcPr")
        sub(tcpr, "w:tcW", w__w=tw(sum(widths)), w__type="dxa")
        if len(widths) > 1:
            sub(tcpr, "w:gridSpan", w__val=len(widths))
        self._cell_borders(tcpr, [])
        sub(tcpr, "w:vAlign", w__val="center")
        p = sub(tc, "w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:pStyle", w__val=self.style_ids[role])
        sub(ppr, "w:keepNext")
        label, body = M.row_label(text) if role == "source" else ("", text)
        row_fit = self.fit
        if one_line:   # _fit_rpr가 읽는 조판 조정을 가장 긴 줄이 한 줄에 담기는 장평을 더한 값으로 둠
            style = M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0])
            hang = style.fitted(row_fit).label_hang_hu(label, C.SPACE_EM_DOCX) if label else 0
            inner_w = sum(widths) - 2 * C.CELL_MARGIN_LR - st.para.margin[1] - hang
            line = min(body.split("\n"), key=lambda ln: M.squeeze_ratio(ln, style.fitted(row_fit), inner_w, C.SPACE_EM_DOCX, C.ONE_LINE_DOCX_SLACK))
            self.fit, ratio = self._one_line_fit(line, style, inner_w, row_fit)
            self.one_line_count += 1
            if ratio < C.ONE_LINE_WARN_RATIO:
                print(msg("warn_one_line_para", text=M.shown_text(line)[:C.ONE_LINE_SAMPLE_CHARS], item=msg("one_line_item_ratio"),
                          value=f"{ratio:.0f}", limit=C.ONE_LINE_WARN_RATIO))
        if label:   # 출처 표기나 주석 기호로 시작하는 행: 탭과 내어쓰기로 둘째 줄부터 첫 줄 문구의 시작 위치에 맞춤 (나눈 줄과 폭을 넘어 접힌 줄 모두)
            style = M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0]).fitted(self.fit)
            hang = tw(style.label_hang_hu(label, C.SPACE_EM_DOCX))
            sub(ppr, "w:ind", w__left=tw(st.para.margin[1]) + hang, w__hanging=hang)
            text = f"{label}\t{body}"
        sub(ppr, "w:jc", w__val=align)
        p.append(self._run(text, self._fit_rpr(None, st.char)))
        self.fit = row_fit

    def _end_section(self):
        """본문의 마지막 문단에 구역 나눔을 두어 다음 요소를 새 구역에서 시작 (제본용 쪽 맞춤). 대기 중인 쪽 나눔을 대신함.
        구역 설정은 _finish가 채움. 마지막 요소가 표이거나 이미 구역 나눔을 가진 문단이면 높이가 최소인 빈 문단에 둠"""
        body = self.doc.element.body
        last = body[-2] if len(body) > 1 else None
        if last is None or last.tag != qn("w:p") or last.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is not None:
            last = el("w:p")
            ppr = sub(last, "w:pPr")
            sub(ppr, "w:snapToGrid", w__val=0)
            sub(ppr, "w:spacing", w__before=0, w__after=0, w__line=C.DOCX_SPACER_PT * 20, w__lineRule="exact")
            self._body_append(last)
        ppr = last.find(qn("w:pPr"))
        if ppr is None:
            ppr = el("w:pPr")
            last.insert(0, ppr)
        self.section_ends.append(sub(ppr, "w:sectPr"))
        self.pending_break = False

    def _binding_sections(self, last):
        """제본용 쪽 맞춤: 장 끝의 구역 설정을 본문 구역 설정(last)으로 채우고 구역마다 홀수 쪽에서 시작하게 한다.
        쪽번호 새로 시작은 첫 본문 구역에만 둠. 머리말과 꼬리말은 첫 본문 구역에 만들며 뒤 구역은 앞 구역의 것을 이어받음"""
        if not self.binding:
            return
        for sect in self.section_ends:
            for child in last:
                sect.append(copy.deepcopy(child))
        for i, sect in enumerate([*self.section_ends, last]):
            if i:
                for num in sect.findall(qn("w:pgNumType")):
                    sect.remove(num)
            if i or self.cover or self.toc:   # 첫 본문 구역은 앞 구역(표지와 목차)이 있을 때 홀수 쪽에서 시작
                set_section_start(sect, toc_refs.DOCX_ODD_SECTION)
                self.binding_sections += 1

    def _page_break_para(self):
        """표·그림 앞 쪽 나눔. 새 쪽 첫 줄을 차지하지 않도록 높이가 최소인 빈 문단에 쪽 나눔을 건다."""
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:pageBreakBefore")
        sub(ppr, "w:snapToGrid", w__val=0)
        sub(ppr, "w:spacing", w__before=0, w__after=0, w__line=C.DOCX_SPACER_PT * 20, w__lineRule="exact")
        rpr = sub(ppr, "w:rPr")
        sub(rpr, "w:sz", w__val=C.DOCX_SPACER_PT * 2)
        self._body_append(p)
        self.pending_break = False

    def _spacer(self, after_hwpunit: int, keep_next: bool = False):
        """표 아래 간격. 한/글에서는 표를 담은 문단의 아래 여백이 맡는 간격을 빈 문단으로 옮긴다.
        keep_next는 빈 문단을 다음 표와 같은 쪽에 둠 (제목의 다음 문단과 함께 설정이 빈 문단을 지나 표까지 이어지게 함)"""
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        if keep_next:
            sub(ppr, "w:keepNext")
        sub(ppr, "w:snapToGrid", w__val=0)
        sub(ppr, "w:spacing", w__before=0, w__after=tw(after_hwpunit), w__line=C.DOCX_SPACER_PT * 20, w__lineRule="exact")
        rpr = sub(ppr, "w:rPr")
        sub(rpr, "w:sz", w__val=C.DOCX_SPACER_PT * 2)
        self._body_append(p)

    # ── 요약 상자 ───────────────────────────────────────────────────────
    def summary(self, e: M.Element):
        """이어진 요약 줄을 표 폭 상한의 1행 1칸 표에 기록한다. 요약 줄마다 셀 문단 하나이며 조판 조정은 줄마다 적용.
        앞뒤 간격은 캡션 없는 표와 같이 그림 위치 스타일의 여백을 빈 문단으로 옮김"""
        if e.data.get("title"):
            for _ in range(C.SUMMARY_TITLED_GAP_LINES if e.data.get("gap_before") else 0):   # 제목을 둔 상자 앞의 빈 문단 (본문 요소 뒤에 놓인 상자)
                self._body_append(self._new_p("body"))
            self.para("summary_title", e.data["title"])
        st = self.form.style("summary")
        pos = self.form.style(M.table_pos_role(False, self.form.style("fig_pos") is not None))
        if self.pending_break:
            self._page_break_para()
        else:
            self._spacer(pos.para.margin[3], keep_next=True)
        tbl = self._tbl([self.table_max_w])
        tr = sub(tbl, "w:tr")
        trpr = sub(tr, "w:trPr")
        sub(trpr, "w:cantSplit")
        tc = sub(tr, "w:tc")
        tcpr = sub(tc, "w:tcPr")
        sub(tcpr, "w:tcW", w__w=tw(self.table_max_w), w__type="dxa")
        self._cell_borders(tcpr, list(C.SUMMARY_BORDER_SIDES), C.SUMMARY_BORDER_WIDTH_MM)
        sub(tcpr, "w:shd", w__val="clear", w__color="auto", w__fill=C.SUMMARY_FILL.lstrip("#"))
        mar = sub(tcpr, "w:tcMar")
        for side in ("top", "left", "bottom", "right"):
            sub(mar, f"w:{side}", w__w=tw(C.SUMMARY_CELL_MARGIN[side]), w__type="dxa")
        sub(tcpr, "w:vAlign", w__val="center")
        head = st.para.head if isinstance(st.para.head, tuple) and st.para.head[0] == "BULLET" else None
        lead = st.para.margin[1] + st.para.margin[2] + (bullet_hanging_pt(head, st.char.size) * 100 if head else 0)
        style = M.LineStyle(st.char.size * 100, st.char.ratios[0], st.char.spacings[0], lead)
        inner_w = self.table_max_w - C.SUMMARY_CELL_MARGIN["left"] - C.SUMMARY_CELL_MARGIN["right"]
        box_fit, heights = self.fit, []
        for line, fit in zip(e.data["lines"], e.data["fits"]):
            text = M.summary_line(line)[0]
            one_line = bool((fit or {}).get(C.FIT_ONE_LINE))
            if one_line:   # 한 줄에 담는 장평을 더한 조판 조정
                fit = self._one_line_para(text, "summary", inner_w, fit)
            self.fit = fit   # _fit_ppr와 _fit_rpr가 읽는 조판 조정을 요약 줄의 값으로 둠
            p = el("w:p")
            ppr = sub(p, "w:pPr")
            sub(ppr, "w:pStyle", w__val=self.style_ids["summary"])
            for child in list(self._fit_ppr(st, el("w:pPr"))):
                ppr.append(child)
            for kind, seg in M.inline_segments(text):
                rpr = self._fit_rpr(self._fmt_rpr(kind), st.char)
                p.append(self._run(seg, rpr if len(rpr) else None))
            tc.append(p)
            # 글자 크기(pt)와 줄 간격(%)의 곱이 HWPUNIT 줄 높이
            heights.append((1 if one_line else M.wrapped_lines(text, style.fitted(fit), inner_w, C.SPACE_EM_DOCX))
                           * st.char.size * M.fit_value("line", st.para.line, fit))
        self.fit = box_fit
        height = M.summary_box_height(heights, st.para.margin[3] + st.para.margin[4])   # 최소 높이. 내용이 넘치면 Word가 행을 늘림
        sub(trpr, "w:trHeight", w__val=tw(height), w__hRule="atLeast")
        self._body_append(tbl)
        self._spacer(pos.para.margin[4])
        for _ in range(C.SUMMARY_TITLED_GAP_LINES if e.data.get("gap_after") else 0):   # 제목을 둔 상자 뒤의 빈 문단 (요소가 이어지는 상자)
            self._body_append(self._new_p("body"))

    # ── 그림 ────────────────────────────────────────────────────────────
    def image(self, e: M.Element):
        loaded = M.load_image(e)
        if loaded is None:
            return
        data, fmt, (w_mm, h_mm) = loaded
        w_hu, h_hu, table_w = M.fit_figure(round(w_mm * 7200 / 25.4), round(h_mm * 7200 / 25.4), self.body_w)
        pos = self.form.style("fig_pos")
        sources = e.data.get("sources", [])
        # 그림 문단: python-docx로 그림을 넣은 뒤 표 셀로 옮긴다 (관계는 문서 파트에 남는다)
        holder = self.doc.add_paragraph()
        shape = holder.add_run().add_picture(io.BytesIO(data), width=Emu(w_hu * EMU_PER_HWPUNIT),
                                             height=Emu(h_hu * EMU_PER_HWPUNIT))
        zero_picture_distance(shape)
        pic_p = holder._p
        pic_p.getparent().remove(pic_p)
        ppr = pic_p.get_or_add_pPr()
        sub(ppr, "w:pStyle", w__val=self.style_ids["fig_pos"])
        sub(ppr, "w:keepNext")
        sub(ppr, "w:spacing", w__before=tw(pos.para.margin[3]), w__after=0, w__line=240, w__lineRule="auto")
        sub(ppr, "w:jc", w__val="center")
        sort_children(ppr, ["pStyle", "keepNext", "spacing", "jc"])
        if self.pending_break:
            self._page_break_para()
        if not C.FIGURE_IN_TABLE:
            self._body_append(pic_p)
            for src in sources:
                self.para("source", src)
        else:
            # 표 폭은 twip 단위로 올림. 반올림으로 셀 안 폭이 그림 폭보다 좁아지면 고정 폭 표가 그림 오른쪽을 자름
            cell_w = math.ceil(table_w / HWPUNIT_PER_TWIP) * HWPUNIT_PER_TWIP
            tbl = self._tbl([cell_w])
            tr = sub(tbl, "w:tr")
            trpr = sub(tr, "w:trPr")
            sub(trpr, "w:cantSplit")
            tc = sub(tr, "w:tc")
            tcpr = sub(tc, "w:tcPr")
            sub(tcpr, "w:tcW", w__w=tw(cell_w), w__type="dxa")
            self._cell_borders(tcpr, [])
            mar = sub(tcpr, "w:tcMar")   # 표 폭 산정에 쓴 좌우 여백과 그림 셀 위아래 여백을 셀에 직접 기록 (HWPX 그림 셀과 같은 값)
            sub(mar, "w:top", w__w=tw(C.FIGURE_CELL_MARGIN_TB), w__type="dxa")
            sub(mar, "w:left", w__w=tw(C.CELL_MARGIN_LR), w__type="dxa")
            sub(mar, "w:bottom", w__w=tw(C.FIGURE_CELL_MARGIN_TB), w__type="dxa")
            sub(mar, "w:right", w__w=tw(C.CELL_MARGIN_LR), w__type="dxa")
            tc.append(pic_p)
            attached = M.one_line_attached(self.fit)   # 한 줄로 입력을 적용할 부속 행의 종류
            for src in sources:
                self._transparent_row(tbl, [cell_w], src, "source", "left", one_line=M.attached_row_kind(src) in attached)
            self._body_append(tbl)
        if e.text:
            fig_w = table_w if C.FIGURE_IN_TABLE else w_hu   # HWPX 캡션 개체 폭과 같게
            self._caption("PICTURE", e.text, before=C.CAPTION_GAP, after=pos.para.margin[4], obj_w=fig_w)
        else:
            self._spacer(pos.para.margin[4])

    # ── 앞부분 구역, 머리말, 쪽번호 ─────────────────────────────────────
    def _first_line(self):
        """한/글 구역 설정 문단(문서 첫 빈 문단)과 같은 높이의 빈 문단. 높이는 줄 배치 저장값의 줄 높이 + 줄 간격"""
        _, height, _, _, gap, _, _ = self.form.first_line
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:snapToGrid", w__val=0)
        sub(ppr, "w:spacing", w__before=0, w__after=0, w__line=tw(height + gap), w__lineRule="exact")
        return p

    def _page_setup(self, sect, body: bool):
        pg = self.form.page
        for tag in ("w:pgSz", "w:pgMar", "w:pgNumType", "w:titlePg"):
            for old in sect.findall(qn(tag)):
                sect.remove(old)
        pgsz = el("w:pgSz", w__w=tw(pg.width), w__h=tw(pg.height))
        # 한/글은 위쪽 여백 안쪽에 머리말 영역을 더 두므로 Word 본문 시작 = 위쪽 여백 + 머리말
        pgmar = el("w:pgMar", w__top=tw(pg.top + pg.header), w__right=tw(pg.right), w__bottom=tw(pg.bottom + pg.footer),
                   w__left=tw(pg.left), w__header=tw(pg.top), w__footer=tw(pg.bottom), w__gutter=0)
        anchor = sect.find(qn("w:cols"))
        for node in (pgsz, pgmar):
            if anchor is not None:
                anchor.addprevious(node)
            else:
                sect.append(node)
        if body and (self.cover or self.toc):
            pgnum = el("w:pgNumType", w__start=1)
            pgmar.addnext(pgnum)
        sort_children(sect, SECT_CHILD_ORDER)

    def _header_footer(self):
        section = self.doc.sections[0]
        if self.header_spec:
            text, align = parse_header_spec(self.header_spec)
            hdr = section.header
            hdr.is_linked_to_previous = False
            p = hdr.paragraphs[0]._p
            for child in list(p):
                p.remove(child)
            body = self.form.style("body")
            ppr = ppr_xml(body.para, self.form.default_char, align=align)
            p.append(ppr)
            p.append(self._run(text, rpr_xml(self.form.default_char)))
        if self.page_number:
            ftr = section.footer
            ftr.is_linked_to_previous = False
            p = ftr.paragraphs[0]._p
            for child in list(p):
                p.remove(child)
            body = self.form.style("body")
            p.append(ppr_xml(body.para, self.form.default_char, align="CENTER"))
            num_style = self.form.style("page_number")
            rpr = lambda: rpr_xml(num_style.char if num_style else self.form.default_char)
            p.append(self._run("- ", rpr()))
            for r in field_runs(" PAGE ", "1", rpr):
                p.append(r)
            p.append(self._run(" -", rpr()))

    def _front_matter(self):
        """표지와 목차를 앞부분 구역에 둔다. 쪽번호와 머리말은 본문 구역에만 적용한다."""
        body_el = self.doc.element.body
        front: list = [self._first_line()]
        body = self.form.style("body")
        chapter = self.form.style("chapter")

        def line(text="", char=None, para=None, page_break=False):
            p = el("w:p")
            ppr = ppr_xml(para or body.para, char or body.char, align="CENTER")
            if page_break:
                ppr.insert(0, el("w:pageBreakBefore"))
            p.append(ppr)
            if text:
                p.append(self._run(text, rpr_xml(char)))
            front.append(p)
        if self.cover:
            cover_char = lambda size, bold: Char(chapter.char.face, size, bold=bold)
            for _ in range(C.COVER_TOP_LINES):
                line()
            line(self.cover.get("title", ""), cover_char(C.COVER_TITLE_PT, True))
            if self.cover.get("subtitle"):
                line()
                line(self.cover["subtitle"], cover_char(C.COVER_SUB_PT, False))
            line()
            line()
            if self.cover.get("date"):
                line(self.cover["date"], cover_char(C.COVER_DATE_PT, False))
            for _ in range(C.COVER_GAP_LINES):
                line()
            if self.cover.get("org"):
                line(self.cover["org"], cover_char(C.COVER_ORG_PT, True))
        # 제본용 쪽 맞춤: 표지를 구역으로 나누고 목차를 홀수 쪽 구역으로 시작
        split = bool(self.binding and self.cover and self.toc)
        if split:
            self._front_section_end(front[-1], "nextPage")
        if self.toc:
            for it in M.toc_layout(self.toc_items, self.toc_pages):
                if it["kind"] == "title":
                    line(it["text"], chapter.char, chapter.para, page_break=(bool(self.cover) and not split) or not it["first"])
                else:
                    front.append(self._toc_paragraph(it))
        self._front_section_end(front[-1], toc_refs.DOCX_ODD_SECTION if split else "nextPage")
        self.binding_sections += split
        for i, p in enumerate(front):
            body_el.insert(i, p)

    def _front_section_end(self, last, start: str):
        """앞부분 구역 끝: 쪽 설정만 담은 구역 나눔 (머리말·꼬리말·쪽번호 없음). start는 이 구역이 시작하는 방식"""
        ppr = last.find(qn("w:pPr"))
        if ppr is None:
            ppr = el("w:pPr")
            last.insert(0, ppr)
        sect = el("w:sectPr")
        sub(sect, "w:type", w__val=start)
        sub(sect, "w:cols", w__space=720)
        sub(sect, "w:docGrid", w__linePitch=360)
        self._page_setup(sect, body=False)
        ppr.append(sect)

    def add_bookmark(self, p, text: str) -> str:
        """문단 전체를 책갈피로 감싸고 이름을 돌려준다. 목차 항목의 PAGEREF 필드가 이 책갈피로 쪽을 찾는다.
        문단의 글자를 모두 기록한 뒤에 호출한다"""
        bid = sum(1 for _, _, name in self.toc_items if name) + 1
        name = M.docx_bookmark_name(bid, text)
        start = el("w:bookmarkStart", w__id=bid, w__name=name)
        ppr = p.find(qn("w:pPr"))
        if ppr is None:
            p.insert(0, start)
        else:
            ppr.addnext(start)
        p.append(el("w:bookmarkEnd", w__id=bid))
        return name

    def _toc_paragraph(self, it: dict):
        """목차 항목 문단: 항목 문구, 탭, PAGEREF 쪽 참조 순서의 일반 문단. 렌더러 쪽번호는 쪽 참조 자리에 일반 글자로 기록한다.
        Why 목차 필드(TOC)를 쓰지 않음: Word가 TOC 필드를 갱신하면 조판한 항목을 지우고 제목 스타일에서 항목을 다시 만듦.
        PAGEREF 결과 글자는 자리 표시 값이며 Word에서 Ctrl+A 후 F9로 계산한다.
        Why 열 때 갱신 설정(updateFields, 필드의 dirty 표시)을 쓰지 않음: Word가 쪽 배치 전에 필드를 갱신하여 쪽번호가 모두 1이 됨"""
        p = el("w:p")
        ppr = sub(p, "w:pPr")
        sub(ppr, "w:pStyle", w__val="TOC1" if it["item"] == "chapter" else "TOC2")
        if it["item"] not in ("chapter", "section"):   # 장과 절은 스타일의 여백 그대로
            sub(ppr, "w:ind", w__left=tw(it["indent"]))
        p.append(self._run(it["text"]))
        if it["page"] is not None:
            sub(sub(p, "w:r"), "w:tab")
            p.append(self._run(str(it["page"])))
        elif it["name"]:
            sub(sub(p, "w:r"), "w:tab")
            p.extend(field_runs(f" PAGEREF {it['name']} \\h ", toc_refs.PLACEHOLDER))
        return p

    def _guide_paragraph(self, text: str):
        """구간 조판의 안내 쪽에 두는 바탕글 문단"""
        body = self.form.style("body")
        p = el("w:p")
        p.append(ppr_xml(body.para, body.char))
        p.append(self._run(text, rpr_xml(body.char)))
        return self._body_append(p)

    def _finish(self, out: str):
        sect = self.doc.element.body.find(qn("w:sectPr"))
        self._page_setup(sect, body=True)
        self._binding_sections(sect)   # 머리말과 꼬리말을 만들기 전에 구역을 확정. python-docx는 첫 구역에 머리말과 꼬리말을 만듦
        self._header_footer()
        if self.part_frame and self.part_frame.notes:   # 구간 조판: 각주 번호를 전체 문서의 번호에서 시작
            references = (qn("w:headerReference"), qn("w:footerReference"))
            start = el("w:footnotePr")
            sub(start, "w:numStart", w__val=self.part_frame.notes + 1)
            sect.insert(sum(child.tag in references for child in sect), start)
        if self.cover or self.toc:
            self._front_matter()
        cp = self.doc.core_properties
        cp.author = cp.last_modified_by = cp.comments = ""
        cp.title = (self.cover or {}).get("title", "")
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0, tzinfo=None)
        cp.created = cp.modified = now
        cp.revision = 1
        drop_thumbnail(self.doc)
        self.doc.save(out)

    def build(self, elems: list[M.Element], footnotes: dict, out: str):
        # 목차 스타일이 없는 양식은 목차를 생략. 본문 기록 전에 확인하여 쓰이지 않을 책갈피를 붙이지 않음
        if self.toc and not (self.form.style("toc_chapter") and self.form.style("toc_section")):
            print(msg("warn_no_toc_style"))
            self.toc = False
        self.doc.element.body.insert(0, self._first_line())
        frame = self.part_frame
        if frame and frame.lead:   # 구간 앞 안내 쪽. 구간의 첫 요소가 전체 문서와 같이 쪽 나눔 바로 뒤에 놓임 (M.PartFrame)
            self.numbering.n.update(frame.counters)
            self._guide_paragraph(frame.lead)
            self.pending_break = True
        for e in M.attach_block_notes(elems, self.source_layout):
            self.notes.enter(e.kind, e.level)
            self.fit = e.data.get("fit")
            if e.kind == "heading":
                self.heading(e.level, e.text)
                self.last_para = None   # 제목 뒤 출처 줄이 앞 절 문단의 각주로 붙지 않게 연결을 끊음
            elif e.kind in ("square", "circle", "dash", "dot", "note"):
                self.last_para = self.para(e.kind, e.text, footnotes)
            elif e.kind == "summary":
                self.summary(e)
                self.last_para = None   # 상자 뒤 출처 줄이 상자 앞 문단의 각주로 붙지 않게 연결을 끊음
            elif e.kind == "unit":
                self.para("unit", e.text)
            elif e.kind == "source":   # 표·그림에 붙지 않은 출처 줄은 직전 문단의 각주로 이동
                if self.last_para is not None:
                    self._footnote_ref(self.last_para, M.source_label(e.text)[1])   # 각주는 출처 표기(`출처:` 등) 없이 출처 문구만 담음. `[^n]` 각주와 문구가 같아 통합 대상이 됨
                else:
                    self.para("note", e.text, footnotes)
            elif e.kind == "table":
                self.table(e)
            elif e.kind == "image":
                self.image(e)
            elif e.kind == "pagebreak":
                self.pending_break = True
        if frame and frame.trail:   # 구간 뒤 안내 쪽. 구간의 마지막 요소 뒤에 전체 문서와 같이 쪽 나눔이 옴
            self._guide_paragraph(frame.trail).find(qn("w:pPr")).insert(0, el("w:pageBreakBefore"))
        self._finish(out)


# ── 보조 함수 ───────────────────────────────────────────────────────────────
def zero_picture_distance(shape):
    """그림 바깥 여백을 0으로 기록. python-docx는 이 속성을 쓰지 않으며, 속성이 없으면 LibreOffice가
    좌우 0.125인치를 그림 폭에 더해 그림이 셀 안 폭을 넘고 오른쪽이 잘림 (Word는 글자처럼 놓인 그림의 이 값을 쓰지 않음)"""
    for side in ("distT", "distB", "distL", "distR"):
        shape._inline.set(side, "0")


def field_runs(instr: str, result: str, rpr_factory=None) -> list:
    """복합 필드(begin, 명령, separate, 결과, end) 실행 요소"""
    def run():
        r = el("w:r")
        if rpr_factory:
            r.append(rpr_factory())
        return r
    begin = run()
    sub(begin, "w:fldChar", w__fldCharType="begin")
    ins = run()
    t = sub(ins, "w:instrText")
    t.text = instr
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    sep = run()
    sub(sep, "w:fldChar", w__fldCharType="separate")
    res = run()
    rt = sub(res, "w:t")
    rt.text = result
    end = run()
    sub(end, "w:fldChar", w__fldCharType="end")
    return [begin, ins, sep, res, end]


def set_section_start(sect, start: str):
    """구역이 시작하는 방식(w:type)을 지정"""
    for old in sect.findall(qn("w:type")):
        sect.remove(old)
    sub(sect, "w:type", w__val=start)
    sort_children(sect, SECT_CHILD_ORDER)


def sort_children(parent, order: list[str]):
    rank = {name: i for i, name in enumerate(order)}
    kids = list(parent)
    kids.sort(key=lambda k: rank.get(k.tag.split("}")[1], len(order)))
    for k in kids:
        parent.remove(k)
        parent.append(k)


SETTINGS_ORDER = ["writeProtection", "view", "zoom", "removePersonalInformation", "removeDateAndTime", "doNotDisplayPageBoundaries",
                  "displayBackgroundShape", "printPostScriptOverText", "printFractionalCharacterWidth", "printFormsData",
                  "embedTrueTypeFonts", "embedSystemFonts", "saveSubsetFonts", "saveFormsData", "mirrorMargins",
                  "alignBordersAndEdges", "bordersDoNotSurroundHeader", "bordersDoNotSurroundFooter", "gutterAtTop",
                  "hideSpellingErrors", "hideGrammaticalErrors", "activeWritingStyle", "proofState", "formsDesign",
                  "attachedTemplate", "linkStyles", "stylePaneFormatFilter", "stylePaneSortMethod", "documentType",
                  "mailMerge", "revisionView", "trackRevisions", "doNotTrackMoves", "doNotTrackFormatting",
                  "documentProtection", "autoFormatOverride", "styleLockTheme", "styleLockQFSet", "defaultTabStop",
                  "autoHyphenation", "consecutiveHyphenLimit", "hyphenationZone", "doNotHyphenateCaps", "showEnvelope",
                  "summaryLength", "clickAndTypeStyle", "defaultTableStyle", "evenAndOddHeaders", "bookFoldRevPrinting",
                  "bookFoldPrinting", "bookFoldPrintingSheets", "drawingGridHorizontalSpacing", "drawingGridVerticalSpacing",
                  "displayHorizontalDrawingGridEvery", "displayVerticalDrawingGridEvery", "doNotUseMarginsForDrawingGridOrigin",
                  "drawingGridHorizontalOrigin", "drawingGridVerticalOrigin", "doNotShadeFormData", "noPunctuationKerning",
                  "characterSpacingControl", "printTwoOnOne", "strictFirstAndLastChars", "noLineBreaksAfter",
                  "noLineBreaksBefore", "savePreviewPicture", "doNotValidateAgainstSchema", "saveInvalidXml",
                  "ignoreMixedContent", "alwaysShowPlaceholderText", "doNotDemarcateInvalidXml", "saveXmlDataOnly",
                  "useXSLTWhenSaving", "saveThroughXslt", "showXMLTags", "alwaysMergeEmptyNamespace", "updateFields",
                  "hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr",
                  "attachedSchema", "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats",
                  "doNotAutoCompressPictures", "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType",
                  "schemaLibrary", "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator"]


def insert_settings_child(settings, child):
    """w:settings 자식은 스키마 순서를 지켜야 Word가 문서를 연다"""
    for old in settings.findall(child.tag):
        settings.remove(old)
    settings.append(child)
    sort_children(settings, SETTINGS_ORDER)


def drop_thumbnail(doc):
    """기본 서식 파일에 포함된 미리보기 그림은 문서 내용과 무관하므로 제거"""
    rels = doc.part.package.rels
    for rid, rel in list(rels.items()):
        if rel.reltype.endswith("/thumbnail"):
            rels.pop(rid)
            getattr(rels, "_target_parts_by_rId", {}).pop(rid, None)


def build_docx(a, elems, footnotes, out: str, notes: M.NoteRegistry) -> DocxBuilder:
    """build 명령의 DOCX 경로. 조판을 마친 DocxBuilder(각주 인용 기록 포함)를 돌려준다"""
    b = DocxBuilder(a.profile, a.page_break, a.keep_next == "on", a.widow_orphan)
    b.numbered_square = a.numbered_square
    b.source_layout = a.source_layout
    b.toc, b.toc_scope = a.toc, a.toc_scope
    b.toc_pages = a.toc_page_values
    b.page_number = a.page_number
    b.cover = parse_cover(a.cover)
    b.header_spec = a.header
    b.merge_mode = a.merge
    b.long_table_mode = a.long_table
    b.cell_break = a.cell_break
    b.note_space = a.footnote_space
    b.notes = notes
    b.part_frame = getattr(a, "part_frame", None)
    b.binding = a.binding
    b.build(elems, footnotes, out)
    refs = sum(1 for _, _, name in b.toc_items if name)
    if b.toc_pages is not None:   # DOCX의 쪽은 --toc-pages 값과 관계없이 LibreOffice로 조회
        print(msg("toc_renderer", n=len(b.toc_items), fmt="docx", renderer=C.TOC_PAGE_RENDERERS["soffice"]))
    elif refs:   # Word는 문서를 열 때 PAGEREF를 다시 계산하지 않으므로 유저가 Ctrl+A 후 F9로 갱신
        print(msg("toc_docx", n=len(b.toc_items), refs=refs, mark=toc_refs.PLACEHOLDER))
    elif b.toc_items:
        print(msg("toc_no_numbers", n=len(b.toc_items), fmt="docx"))
    return b


def style_kinds(form_name: str) -> dict[str, str]:
    """Word 스타일 이름 → 목차 항목 종류. 정적화가 제출 파일의 책갈피 종류를 판별할 때 쓴다"""
    if form_name not in FORMS:
        sys.exit(msg("err_docx_builtin_only"))
    form, heading_map = FORMS[form_name], C.DOCX_HEADING_STYLES[form_name]
    return {(heading_map[role] if role in heading_map else form.style(role).name): kind
            for role, kind in C.STATIC_STYLE_ROLES.items() if form.style(role)}


def check_docx(path: str) -> int:
    """DOCX 구성 요약. 문서를 열 수 있는지와 각 요소 수를 확인한다."""
    import zipfile
    doc = Document(path)
    body = doc.element.body
    with zipfile.ZipFile(path) as z:
        notes = z.read("word/footnotes.xml").decode("utf-8").count("<w:footnote ") - 2 if "word/footnotes.xml" in z.namelist() else 0
        images = sum(1 for n in z.namelist() if n.startswith("word/media/"))
    toc = len(toc_refs.docx_page_values(path))
    print(msg("docx_check_parts", paras=len(body.findall(qn("w:p"))), tables=len(body.findall(qn("w:tbl"))),
              images=images, notes=max(notes, 0), toc=toc))
    return 0
