#!/usr/bin/env node
"use strict";
// build.js
// storyboard.json 을 결정론적으로 pptx 로 조판하는 유일한 생성 경로.
// 사용: node build.js <storyboard.json> <out.pptx> [--layout 16:9|A4|10.83|4:3] [--digest] [--marker square|bar|triangle] [--theme navy|mono]
// --digest : 슬라이드별 headline 과 template 만 남긴 요약본(빠른 구조 검토용)
// 슬라이드의 byLayout 은 지정 판형으로 빌드할 때만 해당 경로의 값을 교체 (판형 전용 문구)
// 템플릿과 블록의 고정 라벨은 슬라이드 슬롯, meta.labels, assets/labels.json 순으로 해석 (labels.js)
// 추출 슬라이드(own:N)는 meta.ownDeck 경로(storyboard 기준 상대 경로 허용) 또는 환경변수 IEUM_DECK_OWN 의 own-deck.json 을 재생

const fs = require("fs");
const path = require("path");
const PptxGenJS = require("pptxgenjs");
const T = require("./tokens.js");
const A = require("./atoms.js");
const TEMPLATES = require("./templates.js");
const LB = require("./labels.js");

const OWN_ENV = "IEUM_DECK_OWN";
// 줄바꿈 단위(meta.lineBreak). word 는 단어 단위(기본), char 는 글자 단위. finalize.py 가 빌드 기록을 읽어 모든 문단 속성에 기록
const LINE_BREAKS = ["word", "char"];
// 각주 표기(meta.footnoteStyle)는 atoms.NOTE_STYLES. number(기본)는 주석 라벨과 출처 라벨을 붙이고 주석이 2개 이상이면 라벨 뒤에 1) 부터 번호, mark 는 항목마다 ※
// 주석 위첨자(meta.footnoteRef)는 번호 표기 덱에서 본문의 [^N] 을 위첨자로 조판 (atoms.runsOf)
// 출처 표시 위치(meta.sourcePlacement)는 atoms.SOURCE_PLACEMENTS. 하단 출처 행(기본) 또는 출처를 인용한 요소 아래 (templates.bottomSources, elementSource)
// 대응 표기(meta.trace.kind). requirement 는 요구사항의 고유번호와 명칭, plan 은 계획서의 목차 항목과 쪽을 밴드에 조판 (lint.py 의 TRACE_KINDS 와 같은 목록)
const TRACE_KINDS = ["requirement", "plan"];
const TRACE_SEP = " · "; // 대응 항목 사이의 연결 (Task 마커의 표기 방식과 같은 앞뒤 공백을 둔 가운뎃점)

function parseArgs(argv) {
  const o = { layout: null, digest: false, marker: null, theme: null, args: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--layout") o.layout = argv[++i];
    else if (a === "--digest") o.digest = true;
    else if (a === "--marker") o.marker = argv[++i];
    else if (a === "--theme") o.theme = argv[++i];
    else o.args.push(a);
  }
  return o;
}

/** 추출 슬라이드 경로. 없으면 null (own:N 을 쓰지 않는 덱은 추출 슬라이드 없이 빌드) */
function ownPath(meta, storyPath) {
  const p = meta.ownDeck || process.env[OWN_ENV];
  if (!p) return null;
  return path.isAbsolute(p) ? p : path.resolve(path.dirname(storyPath), p);
}
function loadOwn(p) {
  if (!p) return null;
  if (!fs.existsSync(p)) throw new Error(`추출 슬라이드 ${p} 없음. own_extract.py 로 생성`);
  const d = JSON.parse(fs.readFileSync(p, "utf8"));
  const byN = {};
  d.slides.forEach((s) => (byN[s.n] = s));
  byN.__colorMap = d.colorMap || {};
  // 원본 판형(인치). 추출 슬라이드 재생 배율의 분모이며 slideW, slideH 가 없는 이전 추출본은 16:9 기준으로 간주
  byN.__slideSize = { W: d.slideW || T.BASE_W, H: d.slideH || T.BASE_H };
  return byN;
}

/** meta.trace 검증. 지정이 없으면 null (대응 표기 없이 빌드) */
function traceSpec(meta) {
  const tr = meta.trace;
  if (tr == null) return null;
  if (typeof tr !== "object" || !TRACE_KINDS.includes(tr.kind)) throw new Error(`대응 표기 meta.trace.kind 미정의. 선택: ${TRACE_KINDS.join(", ")}`);
  if (tr.kind === "plan" && !(typeof tr.doc === "string" && tr.doc.trim())) throw new Error("계획서 대응 표기는 meta.trace.doc 에 원본의 문서 이름을 지정");
  return tr;
}
/** 슬라이드의 대응 항목 (meta.rfp.tasks 의 등재 항목을 등재 순서로)
 *  슬라이드의 rfpTasks 가 기준이며 rfpTasks 가 없는 모듈과 Task 구조의 슬라이드는 moduleTasks 의 Task 가 대응하는 RFP 항목(meta.rfp.moduleTasks[].rfp)을 합침 */
function traceItems(sb, rfp) {
  const own = sb.rfpTasks && sb.rfpTasks.length ? sb.rfpTasks : (rfp.moduleTasks || []).filter((m) => (sb.moduleTasks || []).includes(m.id)).flatMap((m) => m.rfp || []);
  const ids = new Set(own);
  return (rfp.tasks || []).filter((t) => ids.has(t.id));
}
/** 대응 표기 문구. 슬라이드의 traceTag 가 있으면 그 문구, 없으면 등재 내용으로 구성한 자동 문구. 대응 항목이 없으면 null
 *  요구사항은 머리말 뒤에 고유번호와 명칭의 쌍, 계획서는 문서 이름 뒤에 목차 항목과 쪽의 쌍을 TRACE_SEP 로 연결
 *  쪽은 대응 항목이 1건인 슬라이드의 tracePages, 없으면 등재 항목의 pages
 *  Why: 문구를 등재 내용으로 조판하여 고유번호와 쪽의 오기를 막고 원문의 명칭을 줄이지 않음 (한 줄을 넘는 문구는 경고하고 작성자가 traceTag 로 처리) */
function traceTag(sb, meta, tr) {
  if (typeof sb.traceTag === "string" && sb.traceTag.trim()) return sb.traceTag.trim();
  const items = traceItems(sb, meta.rfp || {});
  if (!items.length) return null;
  if (tr.kind === "plan") {
    const pages = (t) => LB.format(LB.label("common", "tracePages"), { p: (items.length === 1 && sb.tracePages) || t.pages });
    return `${tr.doc.trim()} ${items.map((t) => `${t.text} ${pages(t)}`).join(TRACE_SEP)}`;
  }
  return `${LB.label("common", "traceRequirement")} ${items.map((t) => `${t.id} ${t.text}`).join(TRACE_SEP)}`;
}
/** 슬라이드 1장 조판. 반환: 경고 목록 */
function buildSlide(pres, sb, meta, own, S, index, warnings, traced) {
  const slide = pres.addSlide();
  const tpl = sb.template || sb.type || "free";
  const ctx = { pres, S, T, A, own, meta, sb, index, warn: (m) => warnings.push(`[${sb.id || index}] ${m}`) };
  // 이 슬라이드의 주석 표기 등록. 번호 표기 덱은 남은 ※ 를 이 슬라이드의 주석 라벨로 변환 (슬라이드 footnoteLabel, sourceLabel 이 덱 라벨보다 우선)
  // footnoteInline 은 이 슬라이드의 주석과 출처 행을 1문단으로 이어 씀
  const ns = TEMPLATES.helpers.noteStyle(ctx);
  A.setNoteStyle(ns.style, ns.labels, ns.inline, ns.markSource, ns.ref);
  // 절 번호는 "1." 형태로 정규화 (01, 1 처럼 마침표가 없으면 붙이고 앞의 0 은 제거)
  const secNo = sb.secNo == null ? sb.secNo : String(sb.secNo).trim().replace(/^0+(\d)/, "$1").replace(/^([\dIVXivx①-⑮]+)$/, "$1.");
  // 대응 표기는 밴드를 그리는 슬라이드에만 조판되며 한 줄(밴드 폭)을 넘으면 문구를 줄이지 않고 경고
  const tr = traceSpec(meta);
  const trace = tr ? traceTag(sb, meta, tr) : null;
  const band = { secNo, secTitle: sb.section, tracker: sb.tracker || sb.chapter, headline: sb.headline, marker: sb.marker, markerNote: sb.markerNote, trace };
  const noteTrace = (mode) => {
    if (!trace || mode === "blank") return;
    if (A.lineWidthIn(trace, T.SIZE.trace) > S.trace.w) ctx.warn(`대응 표기 한 줄 초과 (${trace.slice(0, 30)}...). 결론이 다른 항목은 슬라이드를 나누고 결론 1개에 속한 항목은 traceTag 에 범위 번호와 묶음의 명칭을 기재`);
    traced.push({ slide: index + 1, id: sb.id || null, tag: trace });
  };
  // 추출 슬라이드 재생: template "own:N"
  const m = /^own:(\d+)$/.exec(tpl);
  if (m) {
    if (!own) throw new Error(`${tpl} 사용: 추출 슬라이드 미등록 (meta.ownDeck 또는 ${OWN_ENV} 로 own-deck.json 지정)`);
    const s = own[+m[1]];
    if (!s) throw new Error(`own:${m[1]} 없음`);
    const b0 = { ...s.band, ...stripUndefined(band) };
    // 마커 텍스트가 없으면 마커 밴드를 그리지 않음 (빈 정사각형만 남는 결함 방지)
    const base = s.mode || "full";
    const mode = sb.bandMode || (String(b0.marker || "").trim() ? base : bandNoMarker(base));
    const company = (sb.slots && sb.slots.company) || meta.company || LB.label("common", "company");
    const b = b0;
    Object.keys(b).forEach((k) => { if (b[k]) b[k] = A.scrub(b[k], company); });
    noteTrace(mode);
    if (mode !== "blank") A.bodyBand(pres, slide, S, b, mode, { accentHeadline: headlineAccent(sb, meta) });
    A.playOwn(pres, slide, s, sb.slots, ctx);
    if (mode !== "blank") A.pageNo(slide, S, index + 1);
    return;
  }
  const fn = TEMPLATES[tpl];
  if (!fn) throw new Error(`알 수 없는 템플릿 ${tpl} (슬라이드 ${sb.id || index})`);
  const spec = TEMPLATES.SPEC[tpl] || {};
  const mode0 = sb.bandMode || spec.band || "full";
  const mode = sb.bandMode || (String(band.marker || "").trim() ? mode0 : bandNoMarker(mode0));
  noteTrace(mode);
  if (mode !== "blank") A.bodyBand(pres, slide, S, band, mode, { accentHeadline: headlineAccent(sb, meta) });
  fn(ctx, slide, sb);
  if (mode !== "blank" || spec.pageNo) A.pageNo(slide, S, index + 1);
}
/** 헤드라인 강조 어구. 덱의 헤드라인 키워드 강조(meta.headlineAccent)를 켠 경우에만 슬라이드의 accent 를 조판 */
function headlineAccent(sb, meta) {
  return meta.headlineAccent === true ? sb.accent : null;
}
/** 마커 텍스트가 없을 때 마커 밴드를 건너뛰는 모드로 낮춤 */
function bandNoMarker(mode) {
  return mode === "full" ? "noMarker" : mode;
}
/** 판형 전용 문구 적용. sb.byLayout = {"4:3": {"slots.regions.1.block.items": [...]}, "A4,10.83": {...}}
 *  키는 판형 이름(쉼표로 여러 판형), 값은 점 경로(배열은 0부터 번호)와 교체 값. 빌드 판형과 일치하는 키만 적용 */
function applyLayoutPatch(sb, layoutKey) {
  if (!sb.byLayout) return sb;
  const out = JSON.parse(JSON.stringify(sb));
  delete out.byLayout;
  Object.entries(sb.byLayout).forEach(([keys, patch]) => {
    const lays = keys.split(",").map((k) => k.trim());
    lays.forEach((k) => { if (!T.LAYOUTS[k]) throw new Error(`슬라이드 ${sb.id} byLayout 판형 ${k} 미정의. 선택: ${Object.keys(T.LAYOUTS).join(", ")}`); });
    // 경로는 판형과 관계없이 모두 검사하여 다른 판형용 오기도 드러냄
    Object.keys(patch).forEach((p) => pathParent(sb, p));
    if (lays.includes(layoutKey)) Object.entries(patch).forEach(([p, v]) => { const [parent, last] = pathParent(out, p); parent[last] = v; });
  });
  return out;
}
/** 점 경로의 부모 객체와 마지막 키. 중간 경로가 없으면 오류 */
function pathParent(obj, p) {
  const segs = p.split(".");
  let cur = obj;
  for (const s of segs.slice(0, -1)) {
    if (cur == null || typeof cur !== "object" || !(s in cur)) throw new Error(`슬라이드 ${obj.id} byLayout 경로 ${p} 없음`);
    cur = cur[s];
  }
  const last = segs[segs.length - 1];
  // 배열은 있는 칸만 교체 (객체는 새 키 추가 허용)
  if (cur == null || typeof cur !== "object" || (Array.isArray(cur) && !(last in cur))) throw new Error(`슬라이드 ${obj.id} byLayout 경로 ${p} 없음`);
  return [cur, last];
}
function stripUndefined(o) {
  const r = {};
  Object.keys(o).forEach((k) => { if (o[k] !== undefined && o[k] !== null) r[k] = o[k]; });
  return r;
}

async function main() {
  const argv = parseArgs(process.argv.slice(2));
  const [inPath, outPath] = argv.args;
  if (!inPath || !outPath) { console.error("usage: node build.js <storyboard.json> <out.pptx> [--layout KEY] [--digest] [--marker square|bar|triangle] [--theme navy|mono]"); process.exit(2); }
  const story = JSON.parse(fs.readFileSync(inPath, "utf8"));
  const meta = story.meta || {};
  LB.useDeck(meta); // 덱 단위 라벨(meta.labels) 등록
  const layoutKey = argv.layout || meta.layout || "16:9";
  if (!T.LAYOUTS[layoutKey]) throw new Error(`판형 ${layoutKey} 미정의. 선택: ${Object.keys(T.LAYOUTS).join(", ")}`);
  const theme = argv.theme || meta.theme || "navy";
  if (!T.THEMES[theme] && !meta.themeColors) throw new Error(`색 테마 ${theme} 미정의. 선택: ${Object.keys(T.THEMES).join(", ")} 또는 meta.themeColors 지정`);
  const lineBreak = meta.lineBreak || LINE_BREAKS[0];
  if (!LINE_BREAKS.includes(lineBreak)) throw new Error(`줄바꿈 단위 ${lineBreak} 미정의. 선택: ${LINE_BREAKS.join(", ")}`);
  if (meta.footnoteStyle != null && !A.NOTE_STYLES.includes(meta.footnoteStyle)) throw new Error(`각주 표기 ${meta.footnoteStyle} 미정의. 선택: ${A.NOTE_STYLES.join(", ")}`);
  if (meta.footnoteRef != null && typeof meta.footnoteRef !== "boolean") throw new Error(`주석 위첨자 meta.footnoteRef 는 true 또는 false. 입력값: ${meta.footnoteRef}`);
  if (meta.sourcePlacement != null && !A.SOURCE_PLACEMENTS.includes(meta.sourcePlacement)) throw new Error(`출처 표시 위치 ${meta.sourcePlacement} 미정의. 선택: ${A.SOURCE_PLACEMENTS.join(", ")}`);
  traceSpec(meta);
  if (meta.chartEmphasis != null && !A.CHART_EMPHASES.includes(meta.chartEmphasis)) throw new Error(`차트 강조 방식 ${meta.chartEmphasis} 미정의. 선택: ${A.CHART_EMPHASES.join(", ")}`);
  A.setChartEmphasis(meta.chartEmphasis);
  A.setImageBase(path.dirname(path.resolve(inPath)));
  const ownFile = ownPath(meta, inPath);
  const own = loadOwn(ownFile);
  if (own) T.setOwnColorMap(own.__colorMap);
  const themeResult = T.applyTheme(theme, meta.themeColors);
  // 기준 색이 밝아 흰 글자 대비가 모자라면 명도를 낮춰 적용하므로 조정 값을 사용자 보고용으로 출력
  if (themeResult.adjusted) console.log(`THEME 기준 색 명도 조정 #${themeResult.adjusted.from} → #${themeResult.adjusted.to} (라벨 셀 흰 글자 대비 4.5:1 확보)`);
  if (argv.marker) T.MARKER.shape = argv.marker;
  else if (meta.marker) T.MARKER.shape = meta.marker;
  const S = T.scaled(layoutKey);
  const pres = new PptxGenJS();
  pres.defineLayout({ name: S.layout.name, width: S.layout.W, height: S.layout.H });
  pres.layout = S.layout.name; // 슬라이드 추가 전에 설정 (pptxgenjs 규칙)
  pres.title = meta.title || "";
  pres.author = meta.author || "";
  // 문서 속성에 라이브러리 기본값(회사, 주제)이 남지 않도록 지정. pptxgenjs 는 company 를 이스케이프 없이 기록하므로 직접 이스케이프
  pres.company = String(meta.company || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  pres.subject = "";
  const warnings = [];
  let slides = (story.slides || []).map((sb) => applyLayoutPatch(sb, layoutKey));
  if (argv.digest) slides = slides.map((s) => ({ id: s.id, template: "digest", headline: s.headline, section: s.section, chapter: s.chapter, secNo: s.secNo, marker: s.marker, digestOf: s.template || s.type, digest: s.digest }));
  const traced = []; // 대응 표기를 조판한 슬라이드 { slide, id, tag }
  slides.forEach((sb, i) => buildSlide(pres, sb, meta, own, S, i, warnings, traced));
  await pres.writeFile({ fileName: outPath });
  T.writeLimits(path.join(__dirname));
  // 추출 슬라이드 재생 슬라이드는 원본 글꼴과 폭 흡수 축소를 따르므로 본문 하한 검사에서 제외 (check_layout 이 읽음)
  const ownSlides = slides.map((s, i) => (String(s.template || "").startsWith("own:") ? i + 1 : 0)).filter(Boolean);
  // palette 는 사용자 지정 테마 색을 표 셀 허용 색으로 인식시키기 위한 기록 (check_layout 이 읽음)
  // language 는 PPTX 에 기록할 언어 태그 (meta.labels.language, finalize 가 읽음)
  // lineBreak 는 문단 속성에 기록할 줄바꿈 단위 (meta.lineBreak, finalize 와 check_layout 이 읽음)
  // noteLabels 는 번호 표기 덱의 각주와 출처 행 앞 라벨. 슬라이드에서 지정한 라벨과 작성자가 쓴 라벨(산식:, 범례: 등) 포함 (check_layout 이 주석 줄로 인식)
  // footnoteInline 은 주석과 출처 행을 이어 쓴 슬라이드 번호와 id (사용자 확인용 보고)
  const inline = slides.map((s, i) => (s.footnoteInline === true ? `${i + 1}(${s.id || "-"})` : null)).filter(Boolean);
  const themeLabel = meta.themeColors && meta.themeColors.base ? `custom #${T.COLOR.navy}` : theme;
  const report = { out: outPath, slides: slides.length, layout: layoutKey, theme: themeLabel, palette: T.themePalette(), language: LB.language(), lineBreak, noteLabels: [...new Set([LB.label("common", "footnoteLabel"), LB.label("common", "sourceLabel"), ...slides.flatMap((s) => [s.footnoteLabel, s.sourceLabel]).filter(Boolean), ...A.noteLeads()])], themeAdjusted: themeResult.adjusted, ownDeck: ownFile, ownSlides, footnoteInline: inline, warnings };
  // trace 는 대응 표기의 종류와 슬라이드별 조판 문구 (원문 대조와 사용자 확인용 기록). meta.trace 를 지정한 덱만 기록
  if (meta.trace) report.trace = { kind: meta.trace.kind, tags: traced };
  // chartLabels 는 계열별 데이터 레이블 위치와 숨김 지정 (series[].labelPos, finalize 가 차트 XML 에 기록). 지정이 없으면 기록하지 않음
  if (Object.keys(A.chartLabels()).length) report.chartLabels = A.chartLabels();
  // chartSeriesFill 은 강조 막대가 있는 단일 계열 막대 차트의 계열 기본 채움 색 (finalize 가 c:ser 의 spPr 채움에 기록). 해당 차트가 없으면 기록하지 않음
  if (Object.keys(A.chartSeriesFill()).length) report.chartSeriesFill = A.chartSeriesFill();
  fs.writeFileSync(outPath.replace(/\.pptx$/, "") + ".build.json", JSON.stringify(report, null, 1));
  console.log(`built ${outPath} slides=${slides.length} layout=${layoutKey} theme=${themeLabel} warnings=${warnings.length}`);
  if (inline.length) console.log(`INFO 주석 이어 쓰기 슬라이드 ${inline.length}장: ${inline.join(", ")} (footnoteInline. 보고에 포함하여 사용자 확인)`);
  warnings.forEach((w) => console.log("WARN " + w));
}

// 입력 오류는 메시지만 출력하고 스택은 IEUM_DECK_DEBUG=1 일 때만 출력 (디버깅용)
main().catch((e) => { console.error(process.env.IEUM_DECK_DEBUG ? e.stack || e : `ERROR ${e.message || e}`); process.exit(1); });
