# storyboard.json schema

- The model writes one intermediate output: the storyboard
- build.js always typesets the same PPTX from the same storyboard
- Colors and fonts come from `meta.theme`, `meta.themeColors` and `scripts/tokens.js`
- The build starts only when lint.py exits with code 0 (any remaining WARN fails)

## meta

| Field | Description |
|---|---|
| title, author, company | File metadata. company is the company name text. Without a logo, the cover and closing slides show the company name |
| kind | proposal_new, proposal_convert, general (report meeting deck, general planning PPT), report (report-style PPT), brief (briefing deck). A value starting with proposal, or an rfp entry, makes lint run the RFP checks and the score weight checks |
| layout | 16:9 (default), A4, 10.83, 4:3. On page sizes narrower than 16:9, shorten box text by the body width ratio (A4 87.7%, 10.83 81.2%, 4:3 75.0%) |
| headlineStyle | noun (noun-ending style, default), polite (polite style) |
| marker | Marker shape. square (default), bar, triangle |
| pointLabel | Deck-level label of the Key Point band. Set only when the user specifies one label for the whole deck. In a deck without it (default), a band without a slide pointLabel is set in the tint box format |
| labels | Object that sets the fixed template and block labels, language tags and extra note tokens for the whole deck. The form is {template or block: {slot: label}} (meta.labels section below). Omitted, the Korean default labels apply |
| lineBreak | Line break unit. word (word-level, default), char (character-level). finalize.py writes it on every paragraph property (eaLnBrk, latinLnBrk) |
| footnoteStyle | Style of notes (footnotes, note slots) and the source line. Applies to the whole deck. number (default) gives a note without a label common.footnoteLabel (labels the author wrote before a note, such as "Source:" or "Formula:", are kept). In number, two or more notes at one spot with the same label or none get numbers from 1) after the label on the first line, and items from 2) onward align with the start of 1) (notes that start with the same source mark get no numbers and are separated with semicolons). In number, notes with different labels keep their own labels line by line without numbers. In number, the source line starts without numbers, with the source mark the author wrote (common.sourceLabel without one). mark puts ※ before notes without a label. In mark, the source line and notes that start with a label ("Source:", "출처:", "Formula:" and similar) start without ※ (※ the author wrote is kept; see footnoteSourceMark) |
| footnoteRef | Footnote superscript. false (default), true. Set true in a deck whose footnoteStyle is number (true in a mark deck is a lint FAIL). A deck with true typesets `[^N]` in the body as the superscript `N)` and numbers every item of the slide footnotes (kickoff question 17) |
| footnoteSourceMark | When true, a ※-style deck also puts ※ before the source line and source notes (e.g. "※ Source: A; B"). Default false (sources start with their source mark without ※). Not asked at kickoff. Set only when the user asks for it, for example to follow an RFP template. Not applied in a number-style deck |
| sourcePlacement | Source placement (kickoff item 22). bottom (default) gathers slide sources and element sources in the bottom source line (the same source is set once). element sets element sources right under the element, one source per line. elementInline sets element sources right under the element, run on. With element and elementInline, slide sources are set in the bottom source line. The positions of element sources are in the Element sources section below |
| theme | navy (default), mono. Custom colors go in themeColors |
| headlineAccent | Headline keyword emphasis. false (default), true. Only a deck with true typesets the slide accent in the theme emphasis color (kickoff item 19) |
| chartEmphasis | Chart emphasis mode. off (default), tone (theme color), contrast (contrast color). Only a deck with a value other than off typesets the chart highlight (kickoff item 20) |
| themeColors | Custom theme colors. Put a 6-digit base color hex code in base and the build computes the full theme except textMuted. textMuted, left out of the computation, follows the meta.theme value (navy 52596C, mono 595959). A custom color deck writes the achromatic 595959 in textMuted (e.g. {"base": "1B4332", "textMuted": "595959"}). Color keys written alongside take priority over computed values (the color key list and contrast minimums are in the themeColors color keys section below). Without navyRamp, the chart series colors are the final navy, navyPastel, navyPastel2 and a computed 4th color. A format error gives a lint FAIL and a build error. A contrast below the minimum gives a lint WARN |
| track | Wording track. rnd, mgmt, general |
| final | If true, lint checks remaining placeholders as FAIL (set right before the completion report) |
| ownDeck | Path to the extracted slide own-deck.json. A path relative to the storyboard file is allowed. If unset, the IEUM_DECK_OWN environment variable is used (`references/extracted-slides.md`) |
| pageLimit | Page limit (slide count) set by the contracting agency. Setting it allows task_multi bundle slides |
| structure | module (default), plan (technology development type R&D plan presentation), sections (non-R&D open call presentation, system build and operation and maintenance, report-style PPT, briefing deck). plan and sections check full item coverage instead of the module and Task checks |
| trace | Trace tag. Unset (default) means no tag. `{"kind": "requirement"}` is the requirement trace tag and `{"kind": "plan", "doc": "document name"}` is the plan trace tag (SKILL.md Trace tags section) |
| chapters | Chapter list. e.g. ["Ⅰ. 제안개요", ...] |
| rfp.tasks | [{id: "T1", text, module}] Every RFP work item (과업 세부내용). With structure plan, list the plan items. With sections, list the RFP required items. The ID is for internal tracking in the section ledger. A requirement trace tag deck registers the requirement ID as written in the RFP in id and the requirement name in text. A plan trace tag deck registers the number and name of the contents item as written in text and the page range of the original ("13" or "13-22") in pages |
| rfp.moduleTasks | [{id: "M1-T2", title, rfp: ["T1", "T3"], rfpNamed}] Tasks designed by the bidder. rfpNamed is true when title is the name set by the RFP (exempt from the sample module name check) |
| rfp.evalItems | [{id: "A-1", name, score, quantitative}] Detailed evaluation items |
| rfp.wording | [{standard, variants: []}] Standard spelling of key wording and the variant spellings to replace. lint masks spans that exactly match standard before the sentence norm and discouraged vocabulary checks (words outside the matched spans are checked as usual) |

### meta.labels

- Sets label slot values that would otherwise repeat on every slide (cover label, gantt headers, module overview row labels and so on) once per deck
- The resolution order is the slide slot value, then meta.labels, then the default (`assets/labels.json`)
- The keys are template or composite block names and slot names (all keys, defaults and an English example are in the label slots section of `references/templates.md`)
    + common.pointLabel: Key Point band label (meta.pointLabel takes precedence when set. The default empty string sets the tint box format)
    + language.latin, language.east_asia: language tags of the PPTX text (default en-US, ko-KR for runs that contain Hangul)
    + notation.source: extra tokens recognized as note lines (the built-in tokens ※, 출처:, 자료:, Source:, Note: stay)
- Any key may be omitted (omitted keys keep the default)
- Unknown names and type errors are lint FAILs
- Example: `"labels": {"cover": {"label": "Proposal"}, "contents": {"title": "Contents"}, "gantt": {"groupHead": "Group", "taskHead": "Task", "reportHead": "Reports"}, "language": {"latin": "en-US"}}`

### themeColors color keys

- The contrast minimum is the luminance contrast (WCAG) between the color key fill and the text color typeset on it

| Color key | Where it is used | Text on it | Contrast minimum |
|---|---|---|---|
| navy | Label cells, chevrons, markers, 1st chart series (navyRamp 0) | White | 4.5 |
| navyDeep | Conclusion band, question banner, roof and base | White | 4.5 |
| navyPastel | Pyramid 2nd tier, dark funnel band, market size middle circle, 2nd chart series (navyRamp 1) | White | 3.0 |
| navyPastel2 | Pyramid 3rd tier, light funnel band, market size outer circle, 3rd chart series (navyRamp 2) | Body text color | 3.0 |
| navyRamp 3 | 4th chart series, top funnel band | Body text color | 3.0 |
| tintNavy, tintHead, tintBg | Pyramid tiers 4-5, header cells, background tint | Body text color | 4.5 |
| textMuted | AS-IS head cell, schedule bars, text color of sources, footnotes and axis ends | White (on a white background when used as text color) | 4.5 |
| accent | Text color of headline emphasis phrases | Used as text color on a white background | 4.5 |
| chartBase | Bars and areas of single-series charts | None (labels are typeset outside the bars) | None |
| chartAccent | Emphasized bar in the contrast mode (chartEmphasis value contrast) | None | None |
| chartDeep | Emphasized bar in the tone mode (chartEmphasis value tone). If unset, navy deepened until its contrast with chartBase is 3:1 or more | None | None |

- The theme sets the defaults of accent, chartBase and chartAccent (30579C, 6B8EC2, E67E22 in navy. C0392B, 666666, C0392B in mono)
- A theme with base computes accent and chartAccent from the color family of the base color (criteria in the color item and the chart emphasis item of the SKILL.md design system)
- When a chart has more series or pie slices than its palette colors, the build spaces the colors evenly between the first and last palette color
- The matrix focus quadrant and tint-filled grid cells with color navy put navy text on a tintHead fill
- When navy and tintHead have a contrast below 4.5, slides that draw these two elements get a build warning (colors keep the specified values)

## slides[] common fields

| Field | Description |
|---|---|
| id | Unique ID. S001 format recommended |
| template | Template name (`references/templates.md`). Layout samples for composite are in `references/recipes.md`. For a registered extracted slide, "own:N" |
| secNo | Section number. "1." format recommended. The builder corrects "01" or "1" to "1." |
| section, chapter | Section title in the band and the chapter tracker on the right. For module slides, section takes the `[Module 1] 모듈명` format |
| headline | Conclusion sentence in 1-2 lines (50 characters per line, 100 for 2 lines. On A4, 43 characters per line. On 10.83, 40 characters per line. On 4:3, 37 characters per line. Hangul-equivalent characters). Omit it for templates without a band (cover, contents, divider, end) and for bandMode blank slides |
| accent | Headline emphasis phrases. One phrase (string) or several phrases (array), written exactly as they appear in the headline. Typeset in the theme emphasis color only in decks with meta.headlineAccent true (selection criteria in the SKILL.md Headlines section) |
| marker | Marker text. Over 30 characters (Hangul equivalent) is a lint FAIL. An empty value also omits the marker shape |
| bandMode | Forced band mode. full (default), noMarker, headerOnly, blank |
| slots, panels, blocks | Content per template (`references/templates.md`) |
| source | Source line. String or array (a string is split into sources at semicolons). Start the first item with the same source mark as the deck sourceLabel ("Source:" by default). In both styles the source line starts without ※, with its first source mark, as in "Source: A; B" ("※ Source: A; B" in a ※-style deck with footnoteSourceMark). A source line without a source mark starts with common.sourceLabel. From the second item on, the build removes the ※ and source marks (출처:, 자료:, Source:, `meta.labels.notation.source` tokens and similar). A source line longer than one line is set one source per line (the second source onward aligned with the start of the first source) |
| footnotes | Footnote array. Placed above the source line (without a source line, the last line takes the source line position). The build adds the ※, number or label of `meta.footnoteStyle`. A ※, * or number written before an item is replaced with the deck style. Content type labels ("Source:", "Formula:" and similar) are kept (in a ※-style deck, so is ※ written before a label). In a footnote superscript deck, `[^N]` in the body matches the Nth item and every item gets a number |
| footnoteLabel, sourceLabel | Labels this slide adds to notes without a label (number-style deck) and to a source line without a source mark (both styles). Take precedence over `meta.labels.common` |
| footnoteInline | When true, the run-on targets of this slide are set in one paragraph. The targets are the same-label notes of a number-style deck (e.g. "Note: 1) A   2) B", 3 spaces between items) and the source line (e.g. "Source: A; B"). Different-label notes of a number-style deck and notes of a ※-style deck are not targets (they keep the line-broken form, each line with its own label or ※). Element sources of a deck whose sourcePlacement is element also run on. Default false. Conditions are in the Notes section of `references/writing-rules.md`. lint and build print the list of these slides as INFO |
| pointLabel | Dedicated label of this slide's Key Point band. Set only in a label cell format deck (writing principles in the Key Point labels section of `references/writing-rules.md`). When omitted, meta.pointLabel applies. Without a label the format is the tint box |
| markerNote | Subtitle to the right of the marker (unit, reference date, etc.) |
| rfpTasks, moduleTasks, evalItems | Lists of matching IDs. lint checks full coverage and score attribution |
| tracePages | In a plan trace tag deck, the page range this slide matches. A value inside the pages of the registered item. When omitted, the pages of the registered item. Set it on a slide with one matched item (a lint FAIL on a slide with two or more) |
| traceTag | Direct text of the trace tag. When omitted, the build typesets it from the registered content. Used on slides whose automatic text exceeds one line and on slides that narrow the page range per item (SKILL.md Trace tags section) |
| allowCount | true when the headline uses a count set by the RFP (exempt from the number declaration check) |
| notes, digest | Speaker notes, --digest summary sentence |
| factSource | Source of company facts. Name of the user-provided material or the confirmation date |
| byLayout | Text for specific page sizes. Format: `{"4:3": {"slots.regions.1.block.items": [...]}}`. The key is the page size name (comma-separated for several). The value maps dot paths (array items numbered from 0) to replacement values. Only values under a key matching the build page size are replaced. A missing path gives a build error and a lint FAIL |

- A proposal storyboard (kind starts with proposal, or meta.rfp exists) requires meta.rfp.tasks (lint FAIL if missing)
- If a proposal storyboard has structure module, meta.rfp.moduleTasks is also required (lint FAIL if missing)
- The module ID is taken from the moduleTasks id prefix (M1 in M1-T2)
- The template of a module overview slide is module_overview or an extracted slide in the module_overview role
- The moduleTasks of a module overview slide list every Task of that module
- The moduleTasks of module overview slides are excluded from the Task slide appearance count
- Place the project organization chart (org) and the staffing table together
- lint recognizes as staffing tables: staff_card, and table and composite slides with "투입인력" in the marker or section title (in English, "Staffing", "Key staff", "Project staff" or "Staff plan")
- lint recognizes names regardless of job title in: the pm, qa and team member cells of the organization chart, the name cells of tables whose header row has a name column (성명, 이름, Name), rows labeled 성명, and staff_card name, taking the name before the cell text
- Other text is recognized when it is "[인력A]" or "name + consulting firm or research institute title" (e.g. 수석컨설턴트, 수석위원, 책임연구원, Senior Manager)
- English names are recognized as 2-3 words starting with a capital ("Jane Kim"); in free text, only when a title follows a comma, as in "Jane Kim, Senior Consultant"

### Element sources

- Write element sources in `source` at the positions below (the value takes the same form as the slide `source`)

| Template | Where to write | Where an under-element deck sets it |
|---|---|---|
| composite | `slots.regions[].source` | Under the cell content |
| chart_text | `slots.chart.source` | Under the chart |
| chart_two | `slots.left.chart.source`, `slots.right.chart.source` | Under the chart (the bottoms of both charts follow the side with more source lines) |
| purpose | `slots.leads[].source` | Under the evidence of the background item |

- Write the sources of other templates and blocks in the slide `source` (a `source` at a position outside the table is not typeset, so lint reports FAIL)
- In an under-element deck, the same source written twice or more on one slide is a lint WARN (write it once in the slide `source`)

### Table fields

- Fields that hold a table use head (header row text array), rows (row array), align (per-column horizontal alignment array), colW (column width ratio array), bulletRows (array of body row numbers given as bullet lines), bulletCols (array of column numbers given as bullet lines) and labelCols (array of label column numbers)
- These fields are the slots of the table template, the table of illustrative, the sample.table of task, and the table blocks of free and composite (the design table slots of task use only head, rows, bulletRows, bulletCols and labelCols)
- align is written for every table with "right", "center" and "left", and its length equals the column count (a different length gives a build warning)
- The rules for judging align are in the `references/writing-rules.md` tables section
- The default alignment when align is omitted is in `references/templates.md` table typesetting
- The numbering and scope of bulletRows, bulletCols and labelCols are in `references/templates.md` table typesetting, and the criteria are in the `references/writing-rules.md` tables section

## Section ledger ledger.json

- Structure: {"slides": [{"id", "chapter", "section", "headline", "rfpTasks": [], "moduleTasks": [], "evalItems": [], "template", "status"}]}
- The ledger slide list matches the storyboard slide list one to one
- lint compares only the list and order of slide ids (a mismatch is a FAIL)
- Update the other fields, such as headline, mapped IDs and status, together whenever the storyboard changes

## Minimal example

```json
{"meta": {"title": "○○ 용역 제안발표자료", "kind": "proposal_new", "layout": "16:9", "headlineStyle": "noun", "track": "general",
  "rfp": {"tasks": [{"id": "T1", "text": "성과평가 현황 조사"}], "moduleTasks": [{"id": "M1-T1", "title": "현황 조사", "rfp": ["T1"]}],
          "evalItems": [{"id": "A-1", "name": "과업 이해도", "score": 10, "quantitative": false}], "wording": [{"standard": "성과평가 지표", "variants": ["성과지표체계"]}]}},
 "slides": [
  {"id": "S001", "template": "cover", "slots": {"title": "○○ 용역", "client": "발주기관", "date": "2026. 09."}},
  {"id": "S002", "template": "purpose", "secNo": "1.", "section": "배경 및 목적", "chapter": "Ⅰ. 제안개요", "headline": "본 과업은 ...수립을 목적으로 추진", "marker": "과업의 배경 및 목적", "evalItems": ["A-1"], "slots": {"leads": [{"title": "(제도 변화) ...", "sub": ["...", "..."]}], "purpose": "...", "issues": ["(자료 접근) ..."]}},
  {"id": "S003", "template": "composite", "secNo": "1.", "section": "[Module 1] 현황 조사", "chapter": "Ⅲ. 사업수행계획", "headline": "...", "marker": "이해관계자 면담 설계", "moduleTasks": ["M1-T1"], "rfpTasks": ["T1"], "slots": {"recipe": "interview_plan", "cols": [1, 1, 1], "regions": [{"title": "면담 개요", "block": {"kind": "labeled", "rows": [{"label": "목적", "text": "..."}]}}, {"title": "면담 방식", "block": {"kind": "bullets", "items": ["..."]}}, {"title": "진행 절차", "block": {"kind": "flow", "dir": "v", "nodes": [{"text": "..."}]}}]}},
  {"id": "S010", "template": "task", "secNo": "1.", "section": "[Module 1] 현황 조사", "chapter": "Ⅲ. 사업수행계획", "headline": "...", "marker": "Task 1-1. 현황 조사", "moduleTasks": ["M1-T1"], "rfpTasks": ["T1"], "slots": {"rows": [["조사 대상", "..."]], "sample": {"items": ["..."]}, "point": "..."}}
 ]}
```
