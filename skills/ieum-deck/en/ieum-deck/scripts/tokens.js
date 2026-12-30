"use strict";
// tokens.js
// The only file that defines the design system values. The base page size for coordinates is 16:9 (13.333×7.5 inches),
// and scaled(layout) converts other page sizes by width and height ratios. Font sizes are not converted.

const fs = require("fs");
const path = require("path");

// ---------------------------------------------------------------- Page sizes
// Page size item of the kickoff questions. Default 16:9, A4 landscape for printed submission, 10.83 and 4:3 for older screens
const LAYOUTS = {
  "16:9": { name: "LAYOUT_16x9_WIDE", W: 13.333, H: 7.5 },
  "A4": { name: "LAYOUT_A4_LAND", W: 11.69, H: 8.27 },
  "10.83": { name: "LAYOUT_10_83", W: 10.83, H: 7.5 },
  "4:3": { name: "LAYOUT_4x3", W: 10.0, H: 7.5 },
};
const BASE_W = 13.333;
const BASE_H = 7.5;

// ---------------------------------------------------------------- Band coordinates (16:9 base, inches)
const BAND = {
  MARGIN_X: 0.42, // Left start of the headline and rules. The right end is W - 0.42
  SECNO: { x: 0.39, y: 0.29, w: 0.49, h: 0.44 }, // Section number 32pt
  SECTITLE: { x: 0.93, y: 0.43, w: 6.49, h: 0.31 }, // Section title 20pt
  TRACKER: { x: 7.55, y: 0.44, w: 5.36, h: 0.31 }, // Chapter tracker 18pt right-aligned
  // Position of the trace tag (meta.trace). A one-line box of height TRACE_H placed TRACE_GAP below the chapter tracker, as wide as the band (trace in scaled)
  // Why: the position below the chapter tracker does not overlap the marker subtitle (markerNote) and stays the same in the band mode without a marker
  TRACE_GAP: 0.02,
  TRACE_H: 0.22,
  RULE_TOP_Y: 1.05, // Top rule of the headline band
  HEADLINE: { x: 0.42, y: 1.05, w: 12.5, h: 0.75 }, // Headline 18pt Bold centered between the two band rules
  // Vertical centering in a box works on line boxes, so glyphs can sit high or low depending on the font
  // Measured at 200dpi, NanumGothic glyphs sit about 2.3pt low, so half of that (0.016in) is corrected upward
  HEADLINE_NUDGE: 0.016,
  RULE_Y: 1.8, // Bottom rule of the headline band. 0.75pt thick
  RULE_PT: 0.75,
  MARKER_SHAPE: { x: 0.54, y: 2.05, w: 0.31, h: 0.26 }, // Where the marker symbol sits. The shape kind is MARKER.shape
  MARKER_TEXT: { x: 0.85, y: 2.02, w: 11.99, h: 0.26 }, // Marker title 18pt Bold
  CONTENT_Y: 2.32, // Bottom of the marker band (baseline of the body area)
  // The body group is placed so the space under the marker title equals the space above the page number (measured on the original standard slides: 0.17 above, 0.2 below, in inches)
  BODY_PAD: 0.1, // Gap from the baseline to the top of the body group
  CONTENT_BOTTOM: 6.92, // Body bottom (0.16 inch above the page number row)
  CONTENT_Y_NO_MARKER: 2.07, // Body top for layouts without a marker band (3_blank screen)
  PAGENO: { x: 10.33, y: 7.1, w: 3.0, h: 0.4 }, // Page number 11pt right-aligned
  NOTE_Y: 6.78, // Baseline of the footnote and source row
  NOTE_LINE_H: 0.2, // Height of one footnote or source line (10pt line height 0.167 inch plus line gap)
  SOURCE_H: 0.24, // Height of a one-line source box. Each extra line adds NOTE_LINE_H upward
  BODY_X: 0.98, // Left start of the body group (indented by the marker symbol width to set it apart from the headline band)
  BODY_RIGHT: 12.36, // Right end of the body group (symmetric side margins)
  EDGE_MIN: 0.42, // Minimum slide edge margin (check_layout check value)
};

// Marker shape. Square by default. Choose bar or triangle with meta.marker or --marker
const MARKER = {
  shape: "square", // square | bar | triangle
  square: { w: 0.16, h: 0.16 },
  bar: { w: 0.08, h: 0.22 },
  triangle: { w: 0.18, h: 0.18 },
};

// ---------------------------------------------------------------- Shape specs (inches)
const PANEL = {
  GAP: 0.2, // Minimum gap between shapes
  INSET: 0.07, // Inset inside shapes (0.05-0.09)
  INSET_MIN: 0.05,
  INSET_MAX: 0.09,
  HEAD_H: 0.32, // 12pt title bar height (composite box titles, flow box titles)
  TITLE_H: 0.42, // 14pt panel title bar height (parametric panels, strategy pillars, capability tiles, staff cards). 0.09 inch above and below the text line
  SUBHEAD_H: 0.5, // Height taken by an unfilled area title (text and underline)
  ROW_H_MIN: 0.3, // Minimum table row height
  ROW_H_MAX: 0.8, // Row height cap when a table fills the body (tables with Harvey balls or multi-line cells)
  FILL_EXPAND: 1.6, // Cap multiplier for text box height (against the needed content height). Extra height goes to the margin outside the box
  LABEL_MG_X: 0.045, // Left and right insets of navy label cells (each)
  LABEL_MG_Y: 0.02, // Top and bottom insets of navy label cells (each)
  LABEL_GAP: 0.14, // Gap between the row label box and the content box (made by narrowing the label box while the content stays put)
  ROW_H_TEXT: 0.5, // Row height cap for tables with single-line text only (a height at which cells do not look empty. Median body row on the original standard slides is 0.44)
  TABLE_HEAD_H: 0.4, // Header row height when body rows grow (measured 0.33-0.39 inch on the original standard slides)
  LINE_PT: 0.5, // Box border
  LINE_PT_STRONG: 0.75, // Panel border
  CHEVRON_OVERLAP: 0.06,
  CHART_MIN_H: 1.6,
  CHART_MIN_W: 3.0,
  PIE_MIN: 2.4,
  ROUND_RADIUS: 0.05, // Rounded rectangle radius cap
  SLACK_WARN: 0.45, // Warning threshold for the empty space ratio inside a box
  FILL_RATIO_MIN: 0.78,
  SMALL_BOX_W: 0.6,
  ICON_MAX: 0.95, // Images below this size count as icons and are replaced with symbols
  CELL_MG: [0.05, 0.03, 0.05, 0.03], // Default table cell insets (left, top, right, bottom) in inches // boxes narrower than this get zero inset and no wrapping // minimum share the group must take in the body band
};

// ---------------------------------------------------------------- Colors (pptxgenjs takes 6 digits without #)
// Black-and-white base. Navy is used only for label cells, chevrons, the conclusion band, markers and figure emphasis
const COLOR = {
  navy: "1F3864", // Label fill, panel title text, emphasis
  navyDeep: "17294A", // Question banner and conclusion band
  navyPastel: "6B8EC2", // Default chart data color
  navyPastel2: "A9B9D9",
  navyRamp: ["1F3864", "6B8EC2", "A9B9D9", "D5DDEC"],
  textDark: "333333",
  textMuted: "52596C",
  textGray: "595959",
  tintHead: "E9EBF0", // Header tint
  tintBg: "F7F8FA", // Background tint
  tintLight: "F2F2F2",
  tintNavy: "C9CDD8",
  border: "A6A6A6",
  borderLight: "BFBFBF",
  accent: "30579C", // Text color of headline emphasis phrases (theme key. C0392B in mono)
  chartBase: "6B8EC2", // Bar and area color of single-series charts (theme key)
  chartAccent: "E67E22", // Emphasized bar color in the contrast mode (theme key)
  chartDeep: "1F3864", // Emphasized bar color in the tone mode (applyTheme computes it from navy and chartBase)
  white: "FFFFFF",
  black: "000000",
};
// Color themes. Two are provided, navy (default) and mono (achromatic). applyTheme overwrites them when the user sets other colors
// Tints (tintHead, tintBg) and the secondary gray (textMuted) are theme keys too, so reapplying a theme leaves no values from the previous theme
// mono tints and secondary gray are achromatic grays with the same luminance as the navy values (the navy values are blue-gray and look mixed in an achromatic theme)
// mono chartBase is a darker gray than navyPastel (achromatic bars look paler than chromatic bars of the same luminance and carry less weight than a red emphasized bar)
// mono navyPastel stays 7F7F7F for the contrast of body-color labels inside stacked bar segments
const THEMES = {
  navy: { navy: "1F3864", navyDeep: "17294A", navyPastel: "6B8EC2", navyPastel2: "A9B9D9", navyRamp: ["1F3864", "6B8EC2", "A9B9D9", "D5DDEC"], tintNavy: "C9CDD8", tintHead: "E9EBF0", tintBg: "F7F8FA", textMuted: "52596C", accent: "30579C", chartBase: "6B8EC2", chartAccent: "E67E22" },
  mono: { navy: "2B2B2B", navyDeep: "111111", navyPastel: "7F7F7F", navyPastel2: "BFBFBF", navyRamp: ["2B2B2B", "7F7F7F", "BFBFBF", "E0E0E0"], tintNavy: "D0D0D0", tintHead: "EBEBEB", tintBg: "F8F8F8", textMuted: "595959", accent: "C0392B", chartBase: "666666", chartAccent: "C0392B" },
};

// Emphasis color rules. The values come from comparing renders with navy, mono and ten consulting firm and large company brand colors as the base color
// A headline emphasis phrase keeps the theme hue and saturation and takes the lightness that gives the contrast below on white
// (the theme color itself cannot be told from body text 333333 in dark themes, and contrast 4.5 looks as bright as link text in blue hues)
const ACCENT_TEXT_CONTRAST = 7.0;
const ACCENT_TEXT_START_L = 0.7; // Lightness to start darkening from (the lightness at contrast 7.0 is below this value in every hue)
const ACHROMATIC_S_MAX = 0.12; // A base color below this saturation counts as an achromatic theme (an emphasis color of the same hue cannot be told from body text)
const WARM_HUE = { from: 330, to: 70 }; // Warm range (red, orange, yellow). Chromatic colors outside the range count as cool
// The contrast color is a color set per color family, not a computed complement (computed complements differ in saturation and lightness by theme, so the bar weight is uneven)
const ACCENT_BY_FAMILY = { achromatic: "C0392B", warm: "1F3864", cool: "E67E22" };
const EMPHASIS_CONTRAST_MIN = 3.0; // Minimum contrast between the tone-mode emphasized bar and plain bars (chartBase). 1F3864 and 6B8EC2 of the default navy palette have 3.4

// Rules that compute all theme keys from one base color. The hue stays that of the base color
// Saturation is a ratio multiplied by the base saturation, and lightness is fixed. Both come from measured relations in the default navy palette (1F3864 family)
const THEME_DERIVE = {
  navyPastel: { s: 0.79, l: 0.59 },
  navyPastel2: { s: 0.73, l: 0.757 },
  ramp4: { s: 0.72, l: 0.88 },
  tintNavy: { s: 0.31, l: 0.818 },
  tintHead: { s: 0.36, l: 0.927 },
  tintBg: { s: 0.44, l: 0.975 },
};
const THEME_DEEP_L_RATIO = 0.74; // navyDeep lightness = base lightness × ratio (lightness ratio of 17294A to 1F3864)
const LABEL_CONTRAST_MIN = 4.5; // Minimum white text contrast for label cells and the conclusion band (WCAG AA body text)
// navyPastel carries bold white text on pyramid tier 2 and funnel stage 2, so a contrast minimum applies (the default 6B8EC2 has 3.35)
// High-luminance hues such as yellow and orange bury white text even at the same lightness, so lightness is lowered to compensate
const PASTEL_CONTRAST_MIN = 3.0;
const CONTRAST_STEP_L = 0.01; // Step by which lightness drops when contrast is below the minimum
const DARK_TEXT_CONTRAST_MIN = 3.0; // Contrast minimum for diagram fills carrying body text color (pyramid tier 3, light funnel band, outer market size circle)
const TINT_TEXT_CONTRAST_MIN = 4.5; // Contrast minimum for tint backgrounds carrying body text (WCAG AA body text)
// The muted gray fills the AS-IS head cell (white text) and colors source, footnote and axis end text on white (default 52596C has 6.99 contrast with white, mono 595959 has 7.00)
// Gantt bars and the AS-IS head cell use the same key as their fill, so the weight of these two elements sets the upper limit on darkness
const MUTED_CONTRAST_MIN = 4.5;
// Text contrast rules per theme color key. on is the text color typeset on that color (white is white, textDark is the body text color)
// Values computed from a base color are built to meet the rules, so lint checks only directly set color keys against the limits.json copy (below the minimum is a WARN, which passes with a stated reason)
const THEME_TEXT_RULES = [
  { key: "navy", on: "white", min: LABEL_CONTRAST_MIN },
  { key: "navyDeep", on: "white", min: LABEL_CONTRAST_MIN },
  { key: "navyPastel", on: "white", min: PASTEL_CONTRAST_MIN },
  { key: "navyRamp.0", on: "white", min: LABEL_CONTRAST_MIN },
  { key: "navyRamp.1", on: "white", min: PASTEL_CONTRAST_MIN },
  { key: "navyPastel2", on: "textDark", min: DARK_TEXT_CONTRAST_MIN },
  { key: "navyRamp.2", on: "textDark", min: DARK_TEXT_CONTRAST_MIN },
  { key: "navyRamp.3", on: "textDark", min: DARK_TEXT_CONTRAST_MIN },
  { key: "tintNavy", on: "textDark", min: TINT_TEXT_CONTRAST_MIN },
  { key: "tintHead", on: "textDark", min: TINT_TEXT_CONTRAST_MIN },
  { key: "tintBg", on: "textDark", min: TINT_TEXT_CONTRAST_MIN },
  { key: "textMuted", on: "white", min: MUTED_CONTRAST_MIN },
  { key: "accent", on: "white", min: LABEL_CONTRAST_MIN, as: "text" }, // Text color of headline emphasis phrases on a white background (a key with as text is checked as a text color, not a fill)
];
const TEXT_DARK_DEFAULT = COLOR.textDark; // Body text color at module load (recorded in limits.json as a theme-independent value)
// Fix guidance attached to rule warnings
const THEME_TEXT_HINT = "Assign light colors to keys that carry body text (navyPastel2, navyRamp 3rd-4th, tints) and dark colors to keys that carry white text (navy, navyDeep, navyPastel, textMuted)";
const HEX6 = /^[0-9A-F]{6}$/;

function hexToHsl(hex) {
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
  if (d === 0) return { h: 0, s: 0, l };
  const s = d / (1 - Math.abs(2 * l - 1));
  const h = mx === r ? ((g - b) / d + 6) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return { h: h * 60, s, l };
}

function hslToHex({ h, s, l }) {
  const c = (1 - Math.abs(2 * l - 1)) * s, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = l - c / 2;
  const [r, g, b] = h < 60 ? [c, x, 0] : h < 120 ? [x, c, 0] : h < 180 ? [0, c, x] : h < 240 ? [0, x, c] : h < 300 ? [x, 0, c] : [c, 0, x];
  return [r, g, b].map((v) => Math.round((v + m) * 255).toString(16).padStart(2, "0")).join("").toUpperCase();
}

/** WCAG relative luminance */
function luminance(hex) {
  const lin = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
}

/** Luminance contrast of two colors (WCAG, 1-21) */
function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

/** Contrast with white text */
function contrastWithWhite(hex) {
  return contrast(hex, "FFFFFF");
}

/** Color with lightness lowered until white text contrast reaches the minimum */
function darkenForWhite(hsl, min) {
  const c = { ...hsl };
  let hex = hslToHex(c);
  while (contrastWithWhite(hex) < min && c.l > 0) {
    c.l = Math.max(0, c.l - CONTRAST_STEP_L);
    hex = hslToHex(c);
  }
  return { hex, l: c.l };
}

/** Color family of a base color (achromatic, warm, cool) */
function colorFamily(hsl) {
  if (hsl.s < ACHROMATIC_S_MAX) return "achromatic";
  return hsl.h >= WARM_HUE.from || hsl.h < WARM_HUE.to ? "warm" : "cool";
}

/** Text color of headline emphasis phrases. Chromatic themes take the theme hue at contrast 7.0 on white, achromatic themes take red */
function accentTextColor(hsl) {
  if (colorFamily(hsl) === "achromatic") return ACCENT_BY_FAMILY.achromatic;
  return darkenForWhite({ h: hsl.h, s: hsl.s, l: ACCENT_TEXT_START_L }, ACCENT_TEXT_CONTRAST).hex;
}

/** Emphasized bar color in the tone mode. Lowers the lightness of the theme color until its contrast with plain bars reaches the minimum */
function deepenAgainst(hex, against, min) {
  const c = hexToHsl(hex);
  let out = hex;
  while (contrast(out, against) < min && c.l > 0) {
    c.l = Math.max(0, c.l - CONTRAST_STEP_L);
    out = hslToHex(c);
  }
  return out;
}

/** Normalizes a color code (drops #, uppercase). Error if it is not a 6-digit color code */
function normHex(v, field) {
  const hex = String(v || "").replace("#", "").toUpperCase();
  if (!HEX6.test(hex)) throw new Error(`meta.themeColors.${field} must be a 6-digit color code (e.g. 1B4332). Input: ${v}`);
  return hex;
}

/** Computes all theme keys from a base color. If white text contrast is below the minimum, lowers the base lightness and returns the values before and after */
function deriveTheme(baseInput) {
  const base = normHex(baseInput, "base");
  const hsl = hexToHsl(base);
  const label = darkenForWhite(hsl, LABEL_CONTRAST_MIN);
  const navy = label.hex;
  hsl.l = label.l;
  const at = (k) => hslToHex({ h: hsl.h, s: Math.min(1, hsl.s * THEME_DERIVE[k].s), l: THEME_DERIVE[k].l });
  const pastel = darkenForWhite({ h: hsl.h, s: Math.min(1, hsl.s * THEME_DERIVE.navyPastel.s), l: THEME_DERIVE.navyPastel.l }, PASTEL_CONTRAST_MIN).hex;
  const colors = {
    navy,
    navyDeep: hslToHex({ ...hsl, l: hsl.l * THEME_DEEP_L_RATIO }),
    navyPastel: pastel,
    navyPastel2: at("navyPastel2"),
    navyRamp: [navy, pastel, at("navyPastel2"), at("ramp4")],
    tintNavy: at("tintNavy"),
    tintHead: at("tintHead"),
    tintBg: at("tintBg"),
    accent: accentTextColor(hsl),
    chartBase: pastel,
    chartAccent: ACCENT_BY_FAMILY[colorFamily(hsl)],
  };
  return { colors, adjusted: navy === base ? null : { from: base, to: navy } };
}

/** Applies a color theme. key is navy or mono. custom is an object overwriting COLOR keys, and with base the deriveTheme result applies first
 *  adjusted in the return value is the base color changed by contrast correction (null without correction) */
function applyTheme(key, custom) {
  const t = THEMES[key] || THEMES.navy;
  Object.assign(COLOR, t);
  const { base, ...raw } = custom || {};
  const keys = Object.fromEntries(Object.entries(raw).map(([k, v]) => [k, Array.isArray(v) ? v.map((x) => normHex(x, k)) : normHex(v, k)]));
  let adjusted = null;
  let derived = null;
  if (base) {
    derived = deriveTheme(base);
    Object.assign(COLOR, derived.colors);
    adjusted = derived.adjusted;
  }
  Object.assign(COLOR, keys);
  // In a computed theme, if keys such as navyPastel are set separately and navyRamp is not, rebuild the chart series colors from the final values
  if (derived && !keys.navyRamp) COLOR.navyRamp = [COLOR.navy, COLOR.navyPastel, COLOR.navyPastel2, derived.colors.navyRamp[3]];
  // In a computed theme, if only navyPastel is set separately, the single-series chart color follows the same value
  if (derived && keys.navyPastel && !keys.chartBase) COLOR.chartBase = COLOR.navyPastel;
  if (!keys.chartDeep) COLOR.chartDeep = deepenAgainst(COLOR.navy, COLOR.chartBase, EMPHASIS_CONTRAST_MIN);
  Object.keys(COLOR_REMAP).forEach((k) => { delete COLOR_REMAP[k]; });
  Object.assign(COLOR_REMAP, buildRemap());
  return { color: COLOR, adjusted };
}

/** Current theme colors to add to the allowed table cell colors (check_layout and finalize read them from the build record) */
function themePalette() {
  const keys = ["navy", "navyDeep", "navyPastel", "navyPastel2", "tintNavy", "tintHead", "tintBg", "textMuted"];
  return [...new Set([...keys.map((k) => COLOR[k]), ...COLOR.navyRamp].map((c) => String(c).toUpperCase()))];
}

// Extracted slide source color → COLOR key mapping (colorMap in own-deck.json). Changes along with the theme
const OWN_COLOR_MAP = {};
function setOwnColorMap(m) {
  Object.keys(OWN_COLOR_MAP).forEach((k) => { delete OWN_COLOR_MAP[k]; });
  Object.entries(m || {}).forEach(([hex, key]) => { OWN_COLOR_MAP[String(hex).replace("#", "").toUpperCase()] = key; });
}

/** Source color replacement table. Maps default navy palette values to current theme values and adds the extracted slide colorMap */
function buildRemap() {
  const r = {
    "1F3864": COLOR.navy,
    "17294A": COLOR.navyDeep,
    "6B8EC2": COLOR.navyPastel,
    "A9B9D9": COLOR.navyPastel2,
  };
  Object.entries(OWN_COLOR_MAP).forEach(([hex, key]) => { if (COLOR[key]) r[hex] = COLOR[key]; });
  return r;
}

const COLOR_REMAP = {};

// ---------------------------------------------------------------- Fonts
// fontFace is the family name inside the TTF (nameID 1, 16). The bold file (NanumGothicBold.ttf) also has the family name "NanumGothic"; "NanumGothic Bold" is its full name (nameID 4)
// Bold text is set with the family name plus the bold attribute (b="1"), the same way PowerPoint saves bold formatting
// With the full name, programs that look fonts up by family name, such as LibreOffice, typeset a fallback font (confirmed as DejaVu Sans Bold for Latin text)
const FONT = {
  regular: "NanumGothic",
  bold: "NanumGothic",
  INSTALL: "Install an operating system package (fonts-nanum on Debian-based systems and so on) or NanumGothic from https://hangeul.naver.com",
};

// Sizes (pt). Extracted slide playback (own template) keeps the source font sizes
const SIZE = {
  coverTitle: 40,
  coverSub: 16,
  dividerNo: 32,
  dividerTitle: 32,
  dividerItem: 18,
  contentsTitle: 32,
  contentsItem: 20,
  secNo: 32,
  secTitle: 20,
  tracker: 18,
  trace: 11, // Trace tag. Same size as the body lower bound
  headline: 18, // Same size for 1 and 2 lines. Keeps the hierarchy constant across slides
  marker: 18,
  goalBand: 16, // Strategy roof (goal) text. One step below the headline (18) and one step above pillar titles (14)
  panelHead: 14,
  body: 12,
  tableBody: 12,
  tableDense: 11,
  note: 10,
  pageNo: 11,
  stat: 28,
  BODY_MIN: 11, // Body text minimum. Footnotes, sources and page numbers excluded
  OWN_MIN: 9, // Shrink minimum when extracted slide playback absorbs font width differences
};

const PARA = {
  lineSpacing: 1.15,
  paraGapPt: 4,
  paraGapMaxPt: 18,
  bulletIndentIn: 0.18,
};

// Setting of run-on numbered notes (slide footnoteInline) (atoms.js noteBlock)
const NOTE = {
  // Number of spaces between items. Wider than the gap between words in an item (1 space), so the gap itself marks the item boundary
  // Checked on a 200dpi render: 2 spaces read close to a word gap and the item boundary shows from 3 spaces. No symbol is added because the comma (list inside an item) and the semicolon (source boundary) already have other roles
  INLINE_GAP: 3,
  // No-break space (U+00A0) that binds the number to the first word of its item, so fewer lines end with a number alone. Its width in NanumGothic equals the space, 0.28em (font-metrics.json)
  // Checked on LibreOffice 24.2 renders (run-on paragraphs whose first item grows by 0.3em steps): when the first word of an item is Latin, the number and the word move to the next line together
  //   When the first word is Hangul and the line width is passed from its second character on, the line breaks after the number (the LibreOffice rule that splits at the first character of a Hangul group, atoms.js koBreak)
  //   check_layout reports that case as a break inside a word (e.g. '2) |매출액은')
  NUM_BIND: "\u00a0",
  // One-line box height of the notes and sources under an element (composite cell, chart) and the gap to the element (inches). Each further line adds BAND.NOTE_LINE_H
  BOX_H: 0.26,
  BOX_GAP: 0.04,
  // Gap between an element and the sources under it (inches). Same value as the gap between the body and the bottom source line (body in templates.js)
  SOURCE_GAP: 0.12,
};

// ---------------------------------------------------------------- Character and count limits (shared by Node and Python, also written to limits.json)
const LIMIT = {
  // Values with a margin under the 53 and 106 pure Hangul characters that 18pt NanumGothic (Hangul 0.94em) fits in the 12.493in headline width
  headlineOneLine: 50,
  headlineTwoLine: 100,
  markerTitle: 30,
  panelHead: 16,
  bulletItem: 45,
  bulletsPerPanel: 5,
  tableCell: 24,
  chevronStep: 10,
  cardTitle: 16,
  tasksPerSlideMax: 4, // Maximum Tasks on one slide (1 by default, 3-4 under a page limit)
  moduleSlidesMin: 2, // Minimum execution plan slides per module (1 overview and 1 Task slide)
  moduleSlidesMax: 8, // Maximum execution plan slides per module
  panelsPerSlide: 4,
  panelsPerSlideReport: 5,
  tableRowsPerSlide: 16,
  tasksPerMulti: 3,
  freeSlidesMax: 8, // Maximum original slides (free, free headline)
  tableFillMin: 0.6, // Minimum share of the per-column one-line width sum in the table width (below it the table looks empty)
  boxTextFillMin: 0.65, // Minimum average share of bullet box item lines in the inner box width (below it the right side looks empty)
  boxTextMaxFillMin: 0.8, // Minimum share of the longest bullet box item line in the inner width (below it every line looks empty on the right)
  summaryFillMin: 0.9, // Minimum average line share of synthesis box (agenda box) items (higher than bullet boxes because it is a conclusion cell)
  summaryMaxFillMin: 0.95, // Minimum share of the longest synthesis box item line
  boxFillMin: 0.45, // Minimum share of text inside a bordered box (estimated from widths, so it reads lower than reality)
  pointFillMin: 0.5, // Minimum share of the inner width of the Key Point text cell that one line of each band sentence must fill (content composition section of writing-rules.md. A sentence of two or more lines passes because its first line fills the width)
  bandBottomGapMax: 0.15, // Maximum bottom margin of the body band (how far content is crowded upward)
  bodyCoverMin: 0.7, // Minimum share of the body band height taken by content (judges space left after boxes shrink to content)
  bulletOnlyShareMax: 0.5, // Maximum share of body slides using only bullet panels
  deckVarietyRatio: 0.3, // Minimum template kinds against body slides
  deckTemplateShareMax: 0.4, // Maximum share of one template in the body
  taskVarietyRatio: 0.5, // Recommended minimum of Task slide template kinds / slide count
  sameTemplateRun: 3, // Maximum run of the same template (a rhythm warning from 4 in a row)
};

// ---------------------------------------------------------------- Text width estimation (measure)
const METRIC = {
  EM_HANGUL: 1.0,
  EM_LATIN: 0.55,
  EM_SPACE: 0.3,
  LINE_HEIGHT: 1.2,
  SAFETY: 0.92,
  SAFETY_METRIC: 0.9, // Margin for width judgments (lineWidthIn, wordWidthIn). Raising it to 0.99 gives 70 build warnings on the two sample decks (recipe-demos, proposal-templates; box text fill warnings)
  // Margin for line count estimates (estimateLines). Set against LibreOffice renders of the two sample decks after the width calculation took in the script boundary gap (SCRIPT_GAP_EM) and measured symbol widths
  // 0.995: estimated and rendered line counts agree on all 297 table rows; about 1,740 non-overlapping text boxes outside tables show 0 overestimates and 0 underestimates
  // 0.99 overestimates 4 text boxes whose text is 99.0-99.5% of the box width (ghost lines). The margin below 1.0 absorbs renders wider than the calculation
  // Rendered width ÷ calculated width (one-line text of 1 inch or more): 12pt max 1.005, 11pt median 1.003 max 1.0065. 11pt text at 99.4-99.5% of the width lacks margin, so tables guard it with edge avoidance (templates.js EDGE_FACTORS)
  SAFETY_LINES: 0.995,
  // Gap (em) LibreOffice adds at every boundary where the script changes between Asian and Latin characters. About 1/5 of the NanumGothic text height (1.15em)
  // Measured: 89 probe phrases (10 identical symbols in a row, alternating with Hangul, separated by a space) in table cells, converted to PDF with LibreOffice 24.2,
  //       widths read from pdftotext -bbox-layout word coordinates. 12pt 0.228em, 11pt 0.227em. Widths calculated from this gap and the glyph widths match the render in all 267 cases (regular 12pt and 11pt, bold 12pt)
  SCRIPT_GAP_EM: 0.227,
  DONUT_PLOT: 0.9, // Box size ratio against the donut chart plot diameter (for the center white circle)
  // Line height (em) for table cell row height judgments. Set above the measured line pitch as a margin against row growth
  // Measured: LibreOffice 24.2 renders table cell lines at 1.15em x the line spacing multiple (290 multi-line cell paragraphs of the two sample decks in four layouts, multiples 1.0-1.3, 1.148-1.157em). Text boxes use 1.2em
  // This value is 17% above the measurement, so text stays within the row inner height after line spacing expansion (templates.js LNSPC_MAX) (0 of 4,596 table cells in the same renders overflow because of line spacing)
  // PowerPoint line pitch is unverified, so the margin stays
  TABLE_LINE_HEIGHT: 1.35,
};

/** Band coordinates fitted to the page size. x and w scale by the width ratio, y and h by the height ratio */
function scaled(layoutKey) {
  const L = LAYOUTS[layoutKey] || LAYOUTS["16:9"];
  const sx = L.W / BASE_W;
  const sy = L.H / BASE_H;
  const box = (b) => ({ x: +(b.x * sx).toFixed(3), y: +(b.y * sy).toFixed(3), w: +(b.w * sx).toFixed(3), h: +(b.h * sy).toFixed(3) });
  return {
    layout: L,
    sx,
    sy,
    marginX: BAND.MARGIN_X, // Fixed at 0.42 inch regardless of page size
    secNo: box(BAND.SECNO),
    secTitle: box(BAND.SECTITLE),
    tracker: { ...box(BAND.TRACKER), x: +((BAND.TRACKER.x) * sx).toFixed(3), w: +((L.W - BAND.MARGIN_X * sx) - BAND.TRACKER.x * sx).toFixed(3) },
    headline: { ...box(BAND.HEADLINE), y: +((BAND.HEADLINE.y - BAND.HEADLINE_NUDGE) * sy).toFixed(3), w: +(L.W - 2 * BAND.MARGIN_X * sx).toFixed(3) },
    ruleTopY: +(BAND.RULE_TOP_Y * sy).toFixed(3),
    ruleY: +(BAND.RULE_Y * sy).toFixed(3),
    ruleW: +(L.W - 2 * BAND.MARGIN_X * sx).toFixed(3),
    trace: { x: BAND.MARGIN_X, y: +((BAND.TRACKER.y + BAND.TRACKER.h + BAND.TRACE_GAP) * sy).toFixed(3), w: +(L.W - 2 * BAND.MARGIN_X * sx).toFixed(3), h: +(BAND.TRACE_H * sy).toFixed(3) },
    markerShape: box(BAND.MARKER_SHAPE),
    markerText: { ...box(BAND.MARKER_TEXT), w: +(L.W - BAND.MARGIN_X * sx - BAND.MARKER_TEXT.x * sx).toFixed(3) },
    contentY: +(BAND.CONTENT_Y * sy).toFixed(3),
    contentYNoMarker: +(BAND.CONTENT_Y_NO_MARKER * sy).toFixed(3),
    contentBottom: +(BAND.CONTENT_BOTTOM * sy).toFixed(3),
    contentX: BAND.MARGIN_X, // The edge margin is fixed at 0.42 inch regardless of page size
    contentW: +(L.W - 2 * BAND.MARGIN_X).toFixed(3),
    bodyX: +(BAND.BODY_X * sx).toFixed(3),
    bodyW: +((BAND.BODY_RIGHT - BAND.BODY_X) * sx).toFixed(3),
    // The page number keeps the right edge margin (0.42 inch) regardless of page size
    pageNo: { x: +(L.W - 3.0 * sx - (BAND.EDGE_MIN - (BASE_W - (BAND.PAGENO.x + BAND.PAGENO.w)) * sx)).toFixed(3), y: +(BAND.PAGENO.y * sy).toFixed(3), w: +(3.0 * sx).toFixed(3), h: BAND.PAGENO.h },
    noteY: +(BAND.NOTE_Y * sy).toFixed(3),
  };
}

/** Writes limits.json (shared with lint.py and check_layout.py) */
function writeLimits(dir) {
  // Headline 1-line limit per page size (Hangul-equivalent characters): the 16:9 limit verified by rendering (LIMIT.headlineOneLine) scaled by the page size's headline width ratio
  // lint measures headline length in units of one Hangul character width, so the same unit is used (a value based on the average character width misses wraps to 2 lines on narrow page sizes)
  const baseW = scaled("16:9").headline.w;
  const HEADLINE_LINE_CHARS = Object.fromEntries(Object.keys(LAYOUTS).map((k) => [k, Math.floor((LIMIT.headlineOneLine * scaled(k).headline.w) / baseW)]));
  // METRIC: shared so check_layout judges overflow and word width with the same width model as the build (atoms.js): approximate glyph widths, script boundary gap, line count margin
  fs.writeFileSync(path.join(dir, "limits.json"), JSON.stringify({ LIMIT, HEADLINE_LINE_CHARS, SIZE: { BODY_MIN: SIZE.BODY_MIN }, LAYOUTS, BAND: { EDGE_MIN: BAND.EDGE_MIN, CONTENT_Y: BAND.CONTENT_Y, BODY_PAD: BAND.BODY_PAD, CONTENT_BOTTOM: BAND.CONTENT_BOTTOM }, PANEL: { GAP: PANEL.GAP }, THEME_TEXT: { RULES: THEME_TEXT_RULES, HINT: THEME_TEXT_HINT, TEXT_DARK: TEXT_DARK_DEFAULT }, METRIC }, null, 1));
}

module.exports = { LAYOUTS, BASE_W, BASE_H, BAND, MARKER, PANEL, COLOR, COLOR_REMAP, THEMES, applyTheme, deriveTheme, themePalette, contrast, TINT_TEXT_CONTRAST_MIN, setOwnColorMap, FONT, SIZE, PARA, NOTE, LIMIT, METRIC, scaled, writeLimits };
