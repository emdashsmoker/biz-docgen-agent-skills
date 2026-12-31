# Manuscript rules

> Translated from the Korean original (blockwriter). When results differ, the Korean version is the reference.

Save the manuscript file as UTF-8. The role of each notation follows the manuscript level rules table in SKILL.md. Korean tokens shown below (such as `<표>`, `(단위: )`, `출처:`, `(조판 조정: )`) are part of the notation, are written exactly as shown, and are always recognized. A label file (`--labels`, Labels section of references/layout.md) adds tokens in another language, such as `<Table>`, `(Unit: )`, `Source:`, which work the same way.

## Level notation

- Numbers in headings (`## 1.1 배경`, `# 제2장 현황`, `#### 가. 개요`) are removed, and the form's numbering assigns numbers automatically. Numbers in a label file's number format (`# Chapter 2. Status`, `#### (b) Overview`) are removed the same way
- If a heading level is skipped (`###` right after `#`), build reports it with the `[heading skip]` lint. 가나다 (`####`) may sit right under a section or a subsection
- Bullet markers `-` and `+` are treated the same
- Bullet levels are ranked by indent width. Across the whole manuscript, the shallowest width is a claim (○), the next width is support (-), and any deeper width is detail (ㆍ)
- Lines that start with the symbol itself (`○ statement`, `□ title`, `※ remark`) get the role that matches the symbol. For a bullet followed by a symbol (`- ○ statement`), the symbol decides the role
- A plain paragraph without a symbol is treated as a claim (○) statement
- A line containing only `---` is a page break
    - Use page break lines to set the structure of the document. The criterion is whether typesetting already breaks the page at that place
    - (Parts where typesetting breaks the page) A part that starts on a new page by design, such as a heading set by `--page-break` (chapter, section), already gets its page break from the typesetting setting. Put no page break line on top of it at these places
    - (Place of a page break line) The end of an independent unit that the typesetting settings do not break. An independent unit is one that makes up pages by itself and does not continue into the content before and after it, such as a cover and a summary
    - (Content laid out continuously) Lay out the other body content and the tables of the appendices continuously, without page break lines
    - Adjust a layout seen in rendering (page-end headings, blank space at the page bottom, and so on) with typesetting means such as wording, table position, and row height. A manual page break can leave blank space in the actual layout of Hangul
- A line with only a level mark and no content is typeset as an empty bullet paragraph, so build reports it with the `[empty level line]` lint

## Inline formatting

- The supported inline formats are `**bold**`, `*italic*`, `^superscript^`, `<sup>superscript</sup>`, and `<sub>subscript</sub>`
- Bold and italic are recognized only when both inner ends of the asterisks touch a character with no space. Other asterisks, such as a significance legend (`*p<0.05, **p<0.01`), are written as they are
- A punctuation character after a backslash (`\*`, `\|`, `\[` and so on) is written as it is and is not read as notation (the backslash escape of standard Markdown). Backtick spans are left alone. Use it, for example, when characters sit between two literal asterisks in one paragraph (`0.15\* and 0.21\*`)
- Write the won sign as `원` or `₩` (U+20A9). The backslash that the `₩` key of a Korean keyboard enters is read as an escape before a punctuation character and is not written
- Inline formats apply in body paragraphs, table cells, and footnote definitions
- `` `text` `` is printed as plain text with the backticks removed
- A footnote reference is written as `[^1]` in a body paragraph, and its definition `[^1]: content` can be anywhere in the manuscript. build attaches the footnote at the reference position
- Write the definition of a source footnote as `[^1]: organization or author (year), material name`. A footnote already marks a source, so its text carries no source label (such as `출처:` or `자료:`)
- build reports a reference without a definition with the `[footnote undefined]` lint, and a definition that no body paragraph references with the `[footnote unused]` lint
- HWPX bullet symbols take the character shape of the line's first character. A line that starts with `**bold**` prints its symbol in bold too

## Source footnote inheritance

This is how a footnote that cites the same source again is written. The default is off, and it applies only when the user chose short form, merging, or merging with omission in the planning questions of step 1.

- (Scope) The unit the user chose among □, section, chapter, and whole document. When the scope changes, the same source counts as a first citation and the full source is written again
    - The □ scope runs from a □ line to just before the next □ line or heading. The section scope runs from a `##` heading to just before the next `##` or `#` heading. The chapter scope runs from a `#` heading to just before the next `#` heading
    - In the flat form `#` is the single document title, so the chapter scope equals the whole document
- (Off) Every footnote gives the full source
- (Short form) The first footnote in the scope gives the full source. Later footnotes for the same source put a short form that fits the document type after the organization or author name (year), written directly in the footnote definition
    - (Examples) `기관명(연도), 앞의 보고서`, `저자명(연도), 앞의 논문, p. 12`, `저자명(연도), 앞의 책`, `기관명(연도), 앞의 자료`, `저자명(연도), op. cit., p. 79`, and so on
    - Choose the short-form word by document type: 보고서 for a research report, 논문 or 글 for a journal article, 책 for a book, 자료 for press releases, ministry materials and web materials, and so on
    - Some documents use `위의`, as in `위의 보고서`, `위의 자료` or `Ibid.`, for the same source as the footnote just before. Use one convention within a document
    - When the cited page differs, write the page after the short form
    - When the user gives a citation rule or the user form shows a notation, follow it
- (Merging) In the manuscript every footnote gives the full source in the same text. With `--footnote-merge scope` on build, footnotes with the same text inside the scope become the first footnote, and the later citation positions show the first footnote number in superscript
    - A footnote with different text stays a separate footnote. Write the same source in the same text, and keep citations of different pages as separate footnotes
    - Footnotes moved from source lines after body paragraphs are merged too, and they also merge with a `[^n]` footnote that has the same source text
    - Check the number of merged citations on the build completion line (`merged footnote references`)
    - The number is a Hangul cross-reference in HWPX and a Word footnote number reference field in DOCX. The typesetting is in the object placement section of references/layout.md
- (Merging with omission) The manuscript notation and the footnotes that merge are the same as in merging. With `--footnote-merge scope` and `--footnote-repeat omit` together on build, footnotes with the same text inside the scope become the first footnote, and the later citation positions show neither a footnote nor a number
    - No number field is written at the later citation positions, so the document looks the same whether or not the editor can show cross-references
    - Check the number of citations left out on the build completion line (`merged footnote references`)

## Same-page footnote cleanup

This cleanup at typesetting time keeps two or more footnotes with the same text from falling on one page. The default is off, and `--footnote-page-dedupe` is set on build only when the user chose on in the planning questions of step 1. It applies whatever the choice for source footnote inheritance.

- (Manuscript) Write every footnote reference and definition in the manuscript. build does the cleanup from the page layout of the typeset result
- (Targets) Footnotes with the same text whose citation positions fall on one page. The first footnote of the page is kept, and the later footnotes and their numbers in the body are left out
    - A footnote with different text stays a separate footnote. Write the same source in the same text
    - Footnotes moved from source lines after body paragraphs are targets too
- (Together with merging) A document with merging under source footnote inheritance shows the number of the kept footnote at the position left out. A document with off, short form, or merging with omission shows no number
- (Reading pages) Pages are read from the page layout of the review renderer: the rhwp page layout output for HWPX, and LibreOffice with poppler for DOCX. The method is in the object placement section of references/layout.md
- (Check) Check the number of footnotes cleaned on the build completion line (`same-page duplicate footnotes removed`). When pages cannot be read, build gives the reason on an `INFO:` line and typesets every footnote
- (Where the result holds) The result follows the page layout of the renderer at build time. Where the page boundary in Hangul or Word differs from the renderer, and where the user's edits in the editor change the page layout, a duplicate footnote may remain, or the footnote of a citation left out may fall on the page before
## Tables

- A table is written as a `<표> title` caption line followed by a pipe table. build assigns the caption number automatically
- Put the caption line right before the table. Only a unit line, a column width line, and a page boundary line may come between the caption and the table. For a table without a caption, build reports the `[no table caption]` lint
- The default position of the `(단위: )` (unit) line is between the caption and the table. If it is written before the caption or right after the table, it still moves to the unit row above the table
- Write a unit line placed before the caption directly above the caption. If a table comes before it, leave a blank line between that table and the unit line
- Write a unit line for tables with numbers that need a stated unit to be read, such as amounts, ratios, and quantities
- A `(열 폭: 15, 20, 25)` (column width) line between the caption and the table sets each column's actual width as a percentage of the ○ level width. Each value is the width of one column. Write one value per column, separated by commas
    - (○ level width) The body width minus the level indent (the table width cap in the Table width section of references/layout.md). In the rendered PNGs it is almost the same as the width of one ○ paragraph line (from the ○ symbol to the line end)
    - (Sum) The sum of the values is the table width. `15, 20, 25` sums to 60, so the table is 60% of the ○ level width and sits in the middle of the body. A sum of 100 makes the table fill the whole ○ level width, so use it only for a table that needs all of that width
    - (Sum limit) The sum is 100 or less. Over 100, build prints a WARN and uses automatic sizing
    - (Over the no-wrap width) The no-wrap width is the width at which the longest line of each column fits on one line (the column need width in the Table width section of references/layout.md, computed without the reduction for the 2-line wrap). If the sum is 2 percentage points or more above the no-wrap width sum, build prints a WARN and uses the given values
- Use a column width line only for a table whose column widths the user asked for separately, or a table whose automatically sized column widths showed a defect in the render review. When writing the manuscript first, leave out column width lines and review the automatic sizing first. Judge defects by the review items in references/layout.md
- Set the values of a column width line that fixes a column width defect with the following steps
    - (Read the current width) Read the current width, as the table sum and per-column values, from the `INFO:` line that build prints for each table whose cells wrap and each table with a column width line. The values are % of the ○ level width, so they can be copied into a column width line as they are
    - (Redistribute between columns) Keep the width read as the sum and divide it among the columns again. When the third column wraps in a 3-column table about 50% wide, take width from the other columns and add it to the third, as in `(열 폭: 10, 12, 28)`
    - (Widen the table) Raise the sum only for a defect that redistribution cannot fix and that needs a wider table. Raise it only as far as the defect needs. The sum limit is the no-wrap width sum on the `INFO:` line (100 when that sum is over 100). Giving a column more than its no-wrap width does not reduce that column's line count
- A `(쪽 경계: 셀 단위 나눔)` line between the caption and the table sets how that table is divided at a page boundary. The three values are the same as the 'at page boundary' item of the Hangul table properties
    - (`셀 단위 나눔` or `cell`) Split by cell. Breaks only between rows. Each cell stays on one page
    - (`나눔` or `line`) Split. Also breaks between lines inside a cell
    - (`나누지 않음` or `none`) No split. Keeps the whole table on one page
    - (Priority) A table with a page boundary line uses the value of the line in place of `--cell-break` and the division of a long table (engine). A long table (split) uses the same value for each divided table
    - (Lint) build reports a value it cannot read with the `[page boundary value]` lint and a line not followed by a table with the `[page boundary line]` lint
- Use a page boundary line only for a table whose division the user asked for separately, or a target table of semi-automatic cell fitting. The criteria are in the Typesetting adjustment section of references/layout.md
- Put the `출처: ` (source) line after the table
- Write a line break inside a cell as `<br>`
- A cell value `^` merges the cell vertically with the cell above, and `<` merges it horizontally with the cell on the left
    - For a cell that spans several rows and several columns, write the text in the first cell, `<` in the cells to its right in the same row, and `^` in the first cell of each row below with `<` in the cells to its right
- If the row right below the header contains `^` and has no numeric cells, it is treated as a multi-row header
- Inside a cell, lines starting with `○` (or `◦`, `ㅇ`, `ㆍ`, `·`, `•`) are printed as small-circle (◦) cell bullets, and lines starting with `- ` as - cell bullets. If a user form has no cell bullet styles, they are printed as table content with the symbol kept
- The `- ` cell bullet is a sub-level that starts one step further in than the ◦ cell bullet. Use it for detail statements under a ○ line
- When a cell holds two or more items, put a ◦ cell bullet on each item. A single item takes no cell bullet, even when it wraps onto several lines
- ◦ cell bullets on single-item cells are judged per comparison line. A comparison line is a line of cells that sets the same attribute side by side across subjects. In a table with subjects in columns (alternative comparison table, etc.), rows are the comparison lines. In a table with subjects in rows (project record table, etc.), columns are
    - (Comparison line condition) When half or more of the cells in a comparison line hold two or more items, every single-item cell in that line also takes a ◦ cell bullet. Header rows and label columns are not counted
    - (Whole table condition) When most list-type lines of a table carry ◦ cell bullets, the remaining list-type lines may also take ◦ cell bullets as whole lines. Judge by how the whole table reads. A list-type line is one whose cells can hold several items (lines with one value per cell, such as amounts, periods and years, are excluded)
    - (Line-level application) Added ◦ cell bullets apply to a whole line. Within a line that receives added cell bullets, do not mix cells with and without cell bullets
    - (Context judgment) The conditions above do not fit every table mechanically. Make the final call from the context of the whole table
- When most cells in a column hold two or more items, adding ◦ cell bullets to the single-item cells of that column as well is recommended so that the whole column uses one notation. Decide from the content of the column, how the table reads, the context and similar factors
- Header rows, unit rows, source rows and other lines outside the body cells are written without cell bullets
- A ◦ item with `- ` cell bullets under it counts as a list even when it is the only one (handled like a cell with two or more items)
- In a manuscript you write or rewrite, put cell bullets by the rules above
- Keep the cell symbols in a manuscript the user provides
- Set column alignment with alignment markers in the table separator row (`---:` right, `:---:` center, `:---` left)
- Horizontal alignment is set per column
- Column alignment is judged from the whole table by the role the column plays in it (year 2005 goes center, amount 2,005 goes right)
    - (Quantity columns) Columns of numbers and units (amounts, counts, ratios, scores, weights, etc.) take `---:` (right) so that digits are easy to compare
    - (Columns read as one expression) Columns whose cells each read as one expression (categories, names, years, serial numbers, periods, formulas, short text, etc.) take `:---:` (center)
    - (Columns read line by line) Bullet lists, diagnostic questions and descriptive text (content, details and main activities columns, etc.) take `:---` (left)
    - (Marker example) The separator row of the project record table `| No. | Project | Year | Cases | Amount |` is `|:---:|:---:|:---:|---:|---:|`
- A quantity with a share or change added in parentheses (○○ cases (○○%), etc.) makes a quantity column
- An expression that mixes numbers with words for a condition, a point in time or an order (○○ points or more, ○○% (2030), year 4, stage 3, etc.) makes a column read as one expression even though it contains numbers
- Columns of the same nature use the same alignment in every table of a document
- A column that is hard to judge is centered
- Header rows are centered regardless of column alignment
- A cell that holds only `-` because it has no value is centered regardless of column alignment. build applies this automatically
- In a manuscript you write or rewrite, put an alignment marker on every column of every table
- Keep the alignment markers in a manuscript the user provides
- If a manuscript the user provides has tables without alignment markers, ask the user before typesetting whether to add markers
- Columns without a marker take the default alignment (columns with bullets go left, all other columns go center, number and descriptive text columns included)
- For tables over 25 rows including the header rows (long tables), a build without `--long-table` reports them on a `HITL: [long table]` line

## Figures

- Write a figure as `![caption](path or URL)`. Relative paths are resolved from the manuscript file location
- A `[그림] caption` line right after the figure is used as that figure's caption
- Write the source on the line after the figure (after the caption line, if there is one) as `※ 출처: ` or `출처: `
- Insert the files or URLs that the user provided for insertion (the criteria for the purpose and selection are in the image extraction and collection item of step 1 of SKILL.md). In work with one or more of image generation, image extraction, and image collection applied in step 1, insert the images that passed the review of references/images.md by the same rules as files the user provided
- webp is converted to JPG when inserted. If the file does not exist, build prints `WARN: image not found` and skips that figure
- Write one `![caption](path)` alone on a figure line. A line with a size attribute (`{width=}` and so on) or other text attached, and a line whose path has parentheses, print as text, and build reports them with the `[figure notation]` lint. Rename a file whose name has parentheses
- Set the size of a single figure with an adjustment line before the figure (the figure size item in the Adjustment lines section)

## Attached lines

Attached lines are the source lines and ※ note lines that belong to a table, a figure, or a body paragraph.

- (Source line) A line starting with `출처:`, `자료:`, `주:`, `(출처)`, or `(자료)`. `(출처)` and `(자료)` are printed as `출처:` and `자료:`. Tokens added by a label file work as `token:` and `(token)` (`(Source)` prints as `Source:`)
- (Several sources) When one table or figure has two or more sources, write the source label once and separate the sources with `;`. Choose between line breaks and joining
    - (Line breaks) End a source with `;` and write the next source on the next line. build breaks the lines inside the source row and aligns the second and later lines with the start of the first source
    - (Joining) Write all sources on one line, separated by `; `. A line that wraps at the row width starts where the first source starts
    - (Line break example) Write a `자료: organization (year), material name;` line, then an `author (year), material name;` line, then an `organization (year), material name` line. The last source has no `;`
    - (Continued lines) After a source line that ends with `;`, a blank line or a line that starts with another manuscript notation (heading, bullet, table, figure, caption, unit, ※ and so on) is not read as a continuation
- (Choosing the arrangement) When the user chose automatic in step 1, decide the arrangement for each table and figure by the criteria below. The aim is a source row that looks right next to its table or figure
    - (Default) Line breaks. Long sources and two or three short sources read more easily with one source per line
    - (Many short sources) When many short sources would make the source row tall with line breaks, join them
    - (Other cases) Even with long sources, joining is occasionally the better choice depending on the editing situation, such as the width of the table or figure and the page layout
    - (Check) In the rendered PNGs, check that the height and width of the source row suit the table or figure, and change the arrangement when it looks awkward
- (Fixed arrangement) When the user chose fixed line breaks or fixed joining in step 1, pass `--source-layout break` or `--source-layout inline` to build. The whole document is typeset one way, whatever line breaks the manuscript has
- (※ note line) A line starting with `※` or `* ` (an asterisk and a space)
- A `> ` line gets its role from its content. It is a source line if it starts with a source line notation, and a ※ note line otherwise
- Source lines and ※ note lines right after a table or figure are attached to the source rows of that table or figure. The ※ and * symbols are kept, and a `※ 출처:` line is attached as a `출처:` line
- (Forced line break) A `<br>` in a source line or ※ note line right after a table or figure breaks the line at that point inside the source row. It stays whatever the source line layout. Its use is under line tidying in references/layout.md
- To keep a ※ note line off a table or figure, leave one blank line between them. ※ note lines after the blank line are treated as body notes
- A source line after a body paragraph becomes a footnote of the previous paragraph. The footnote holds only the source text, without the source label (`출처:`, `자료:`, and so on). A source line written over several lines is joined into one line in the footnote. A source line with no previous paragraph in the same section prints as a ※ note paragraph, and build reports it with the `[source line position]` lint
- Write the sources of body statements as `[^n]` footnotes
- Write a source as `organization or author (year), material name`. Source lines and footnotes share this format
- When several sources carry the same information, cite one representative source only (citing several sources for the same information lowers readability and adds to the reader's cognitive load)
    - (How to judge) When a sentence is supported well enough whichever of the sources is cited, treat them as sources of the same information
    - (Selection criteria) Select the most reliable source (whether it is the original source, whether it has editing and verification, and so on); among equally reliable sources select the one that covers the widest range of the cited content
- Write source lines for tables with external data and figures taken from outside. Explanatory tables, methodology tables, methodology figures, and figures made with generative AI get no source line
- Sources and notes cite only external material the reader can look up (do not cite items such as the target RFP, input files, internal documents, security-restricted material, personal information, the user's request, internal reasoning, or the drafting process)
- Form elements where a source does not belong, such as the cover, the table of contents and the page header, get no source
- Source omission judgment is how sources are handled in sections where a source is not customary. The default is off (every statement based on external material gives its source). Apply it only when the user chose on in the step 1 planning questions
    - (Target sections) Business overview, summary, To-Be, future plans, expected effects, methodology and so on. Judge whether a section qualifies by its content and by the conventions of the document type
    - (Omission scope) Every source notation in a target section, such as source lines and footnotes. The model judges the omission section by section while writing the manuscript
    - (Common rules) The external material rule and the form element rule above apply whether the option is on or off

## Summary box

A summary box is an Executive Summary that holds the key content of the document, a chapter or a section as summary lines and is typeset as a pale shaded box. A reader takes in the conclusion of the target and the gist of its grounds from the box alone. The default is off, and summary lines are written only in the manuscript of a job where the user chose on in the step 1 plan. When the user asks for it in the middle of a job, ask only for those of the unit, the placement scope and the position that the request leaves out. The typeset result follows the Object placement section of references/layout.md.

- (Notation) Write summary lines one after another as directive lines in the form `(요약 상자: summary sentence)`, one sentence per line. Consecutive summary lines are typeset as one box
    - A blank line or an adjustment line between summary lines does not split the box. A heading, a body paragraph, a table or another element between them starts a separate box
    - A summary line is typeset with the ◇ bullet in bold. build adds the ◇, so leave it out of the sentence in the manuscript. Superscript, subscript and italic notation apply as in body text
    - (Why a directive line) A symbol such as ◇ collides with the item symbols of text the user provides, so it is not used as manuscript notation. A ◇ line in text the user provides is typeset by the Level notation section and has nothing to do with summary boxes
    - A footnote reference in a summary line is left out of the typeset document, and build reports it with the `[summary box footnote]` lint
- (Unit and targets) The range one box summarizes is the unit the user chose in step 1
    - (Whole document) One box summarizes the conclusion and the grounds of the whole document
    - (Chapter, section, another level) When the placement scope is all, every heading of the unit is a target. A flat manuscript has `#` as its one document title, so the chapter unit is the same as the whole document
    - (Model judgment) Pick the chapters or sections that carry an argument or analysis results and run to several pages. Chapters or sections made of tables and set formats, such as schedules, budgets and reference material, have no argument to summarize and are left out. Show the list to the user once the table of contents is settled, and write the summary lines after the user approves it
    - (User selection) Match the chapters or sections the user named against the headings of the manuscript. If the step 1 answer names no target, ask for the targets
- (Box title) A directive line `(요약 상자 제목: text)` right before the first summary line puts a title in the summary title style (large bold type, centered) above the box
    - Write it for a box that is not right under the heading line of its target. These are the whole-document box at the top of a chapter manuscript or of a manuscript without a document title, and a whole-document box at the bottom in either form. A whole-document box at the bottom sits after the body of the last section, so the title marks it as the summary of the whole document. The text is the one set in step 1, `< Executive Summary >` by default. Write the text wrapped in angle brackets with one space inside each bracket (`< text >`), and keep that form when the user changes the wording. build prints the text of the directive line as written. Leave the line out when the user chose no title
    - For a box right under the heading line of its target, write it only when the user asks
    - build reports a title line with no summary line after it with the `[summary box title position]` lint
- (Position) Write the lines at the position the user chose in step 1
    - (Top) Right under the heading line of the target. When a lower heading comes right under the heading, between the two headings
    - (Bottom) After the last element of the target (statement, table, figure, source line and so on) and before the next heading
    - (Top of the whole document) In a flat manuscript whose `#` is the one document title, right under the document title line. In a chapter manuscript and a manuscript without a document title, at the start of the manuscript (before the first heading)
    - (Bottom of the whole document) After the last element of the manuscript
- (Summary line composition) One box has three lines by default. If the user sets the number of lines, use that number
    - The three lines follow the stage order of one framework that fits the target. Use SCR when the conclusion of the target answers what the present state and the task are, and WWH when it answers what to do and how
    - (SCR) Short for situation, complication, resolution. For a target that analyzes or diagnoses a state, an environment or a problem. The first line gives the present state the reader agrees with, the second the change or gap that alters it, and the third the conclusion or implication that answers the change or gap
    - (WWH) Short for Why, What, How. For a target that proposes and plans a project or an activity. The first line gives the reason the work is needed, the second the actions and their scope, and the third the way and the steps of carrying them out
    - Keep the stage order of the framework when the user sets a number of lines other than three. A one-line summary is the single conclusion sentence that matches the third line of SCR or the second line of WWH
    - Leave the framework names and stage names (SCR, WWH, situation, complication, resolution, Why, What, How and so on) out of the summary lines and write only the content
- (Writing criteria) The sentence criteria of the Content-writing rules section apply to summary lines as they apply to ○ level sentences
    - (Grounded in the body) Write the facts, figures and judgments of a summary line from what the target body says. Give a figure with the same value and unit as the body. A reader cannot find grounds in the body for content that appears only in a summary line
    - (Synthesis) Write a summary line as a sentence that brings together several points of the target body. Rewrite a line that only copies a heading or a □ line into such a sentence
    - (Subject) The subject of a summary line is what the body deals with (a market, an organization, a project, a task and so on). Turn a sentence whose subject is the document or the section (such as `This section checked the level of adoption`) into a statement of what was found
    - (Form) One summary line is one sentence, in the noun-ending style for a Korean document. Keep it within two typeset lines (about 80 characters including spaces for Korean text). Give the source on the grounding paragraph of the target body
- (Time of writing) Write the summary lines after the target body is finished. A summary written before the body is likely to disagree with it. When the target body changes after the box is written, compare the summary lines with the body again and update them
- (Text the user provides) When the text the user provides has content that corresponds to an Executive Summary, judge by the context and move that content into the summary lines. When it has none, the model writes the summary lines from the body by the criteria above
    - (Corresponding content) Content under a heading such as summary, overview, key points or gist of the conclusion, a summary paragraph at the start of the text, and so on. Judge by the wording of the heading together with whether the content gives the conclusion of the summary target and the gist of its grounds
    - (How to move it) Keep the user's wording and figures, and edit only as far as the form of a summary line needs (one sentence, within two typeset lines). The number of lines can follow the number of items in the user's text
    - (Original place) Do not leave the moved content in its original place as well. Take a heading with no content left after the move out of the manuscript and tell the user
    - (Content that stays in the body) Content too long for a box, such as a summary written over several paragraphs, and content whose range differs from the summary target stay in the body, and the summary lines are written from that content
    - When the user gives the summary wording, use that wording as the summary lines

## Adjustment lines

An adjustment line changes the glyph ratio, letter spacing or line spacing of a paragraph or table slightly from the form style values, applies the one-line setting, and changes the size of a figure from its base size. Use the ratio and letter spacing items only when the user chose the ratio and letter spacing adjustment level of line tidying in the step 1 plan, and the line spacing item only when the user turned on the line spacing adjustment or for a target table of semi-automatic cell fitting, and the one-line item only when the user turned on the one-line setting as a means of line tidying. Use the figure size item only for a figure whose size the user asked to change and a figure on a page with a confirmed page fill defect. The criteria for targets and values follow the Typesetting adjustment section of references/layout.md.

- (Single line) A `(조판 조정: 장평 -3, 자간 -2)` line applies to the one element right after it. An element is a heading, a body paragraph, a summary line, a table or a figure
- (Range) Applies to every element from a `(조판 조정 시작: 줄 간격 -10)` line to just before the `(조판 조정 끝)` line
- (Items) Write only the items needed among 장평 (ratio), 자간 (letter spacing), 줄 간격 (line spacing), 그림 크기 (figure size) and 한 줄 (one line), separated by commas. The English names `ratio`, `spacing`, `line` and `figure size` and the range words `begin` and `end` are also recognized
- (Values) A change in %p against the form style value. With a style ratio of 100%, `장평 -3` gives 97%. With a style line spacing of 160%, `줄 간격 -10` gives 150%
    - (Why changes) The ratio, letter spacing and line spacing differ between styles, and a user form has other values. Written as a change, the same notation gives the same degree of adjustment in any form
- (Tables) Put the adjustment line of a table before the caption line. It applies to the text of the table cells including the header rows. The ratio and letter spacing also apply to the unit row, source rows and ※ note rows attached to the table, as in the table cells. It does not apply to the caption
- (Figures) An adjustment line before a figure applies its ratio and letter spacing to the source rows and ※ note rows attached to the figure. It does not apply to the caption
    - (Figure size) A change in %p against the base size of the figure (Figure layout in references/layout.md). `(조판 조정: 그림 크기 -10)` typesets the figure right after it at 90% of the base size. The aspect ratio is kept, and enlargement goes up to the body width. In a range it applies to every figure inside the range
- (Summary lines) One summary line is one element. A single line applies to the one summary line right after it, and a range applies to every summary line inside it. Put a single line right before the summary line (it does not apply to a summary box title line)
- (One-line setting) Write the `한 줄` item as the item name alone, with no value. `(조판 조정: 한 줄)` fits the text of the paragraph or summary line right after it on one line, and before a table it applies to every cell and attached row (unit row, source rows, ※ note rows) of the table. `한 줄로 입력` and `one line` are recognized as the same item
    - (Table columns and rows) `(조판 조정: 한 줄 3-6열)` applies to the cells of those columns and `(조판 조정: 한 줄 2-4행)` to the cells of those rows. Column numbers start at 1 from the left, and row numbers start at 1 from the top row with the header rows included and the unit row left out. Write adjoining numbers as `3-6` and separate numbers with a space or a comma (`한 줄 2열 4-6열`, `한 줄 2, 4-6열`)
    - (Columns and rows in one item) With both columns and rows in one item, it applies only to the cells of those columns that lie in those rows. Use it to leave out header cells meant to stay on several lines and name only the amount cells of the body (`한 줄 3-6열 2-9행` is the cells of columns 3-6 without row 1, the header row). To apply to whole columns and whole rows, write separate items (`한 줄 3-6열, 한 줄 2행`)
    - (Attached rows) The unit row, source rows and ※ note rows span the whole table width, so name them `단위`, `출처` and `주석` (`한 줄 출처`). Written with column or row numbers, it applies to both those cells and the attached rows (`한 줄 3-6열 출처`)
    - (Merged cells) A merged cell is a target or not by the position of its first cell (top left)
    - (Lines inside a cell or row) Each line divided by `<br>` or a line break inside a cell or an attached row is fitted on one line
    - (Figures) The `한 줄` item before a figure applies to the source rows and ※ note rows attached to the figure
    - (English forms) `one line cols 3-6`, `one line rows 2-4`, `one line source` (the attached row names are `unit`, `source` and `note`)
    - (With other items) It can share one line with the ratio, letter spacing and line spacing items (`(조판 조정: 한 줄 2-4열, 줄 간격 -10)`)
- (Single line inside a range) A single line inside a range applies to the next element together with the range adjustment. For the same item, the single line value is used
- (Lint) An unreadable item, a number of the one-line item beyond the number of columns or rows of the table, and a figure size item on a single line before an element that is not a figure are reported as `[adjustment value]`, and an end line without a begin line or a begin line without an end line as `[adjustment range]`

## Content-writing rules

- Put bullet statements (`- statement`) right after a □. If the next element has a role other than claim, support, detail, or note, build reports it with the `[□ alone]` lint
- Chapter, section, subsection, and 가나다 headings are keyword-style noun phrases. Sentence-style messages go at □ and below
- In Korean chapter, section, subsection, and 가나다 headings, keyword-style □ lines, and captions of tables and figures, use no modifier that ends in an adnominal ending (-는, -(으)ㄴ, -(으)ㄹ, -던, and so on), and write a noun phrase. For example, write "변화하는 시장 환경" ("the market environment that is changing") as "시장 환경 변화" ("market environment change"), and "새로운 지원 제도" as "신규 지원 제도" ("new support program"). When the form left after deleting only the adnominal ending does not restore to a natural sentence, replace it with another expression of the same meaning. For example, "건강한 산업 생태계" ("a healthy industrial ecosystem") reads as "the ecosystem of the health industry" once only the ending is deleted, so write it as "산업 생태계의 건전성" ("the soundness of the industrial ecosystem")
- For □, choose keyword style or sentence style (a 1-2 line message ending in a noun form) by what the section delivers to the reader. Use one style consistently within a section
    - (Argument sections) Sections that deliver claims to the reader use sentence style. These are sections on background and necessity, implications, conclusions and recommendations, and so on. Examples are "중앙정부는 공공 서비스 전환을 위한 제도 기반 마련" (the central government lays the institutional basis for public service transition), "주요국의 기술 표준 경쟁 심화" (intensifying technical standards competition among major countries), and so on
    - (Summary sections) Sections that organize facts, composition, and procedures use keyword style. These are sections on project purpose and scope, process, trend analysis, related-law lists, analysis and derivation procedures, and so on. Analysis and derivation procedures are SWOT analysis, implementation task derivation, priority assessment, AHP analysis, and so on. Examples are "과업 범위" (project scope), "정책 동향" (policy trends), "우선순위 평가" (priority assessment), "관련 법률 (제정 연도, 최근 개정 연도)" (related laws (year enacted, year last amended)), and so on
    - (Grammar of sentence style) Write a sentence-style □ so that adding the omitted particles, predicate, subject, and sentence ending ("-이다", "-한다", "-다" and similar) restores it to a natural declarative sentence with the same meaning. Make the predicate of the restored sentence agree naturally with its subject, object, and adverbials. Match the tense of each predicate to the time of the event it describes. Give the sentence-style □ items of one section the same grammatical form, and do the same for parts joined by "및" or "와/과". General Korean reports conventionally prefer "및" as the connective
- Aim to keep commas and other symbols in a □ to a minimum. Use a symbol only when convention or grammar requires it (a parenthesized title that marks a level, a year in parentheses, or quotation marks)
- Write a □ in qualitative terms first and keep numbers in it to a minimum. A number in a □ carries a stronger message than qualitative wording, is read first and sets the direction of the text, so a number unrelated to the key message or a count declaration (an expression that states the number of items in advance) becomes noise. Judging conservatively, use a number when deleting it or replacing it with a qualitative expression would change what the □ refers to or weaken the key message (a number in an official name, a figure that carries the key message, etc.). For example, write "Demand survey results from 1,200 companies" as "Company demand survey results" or similar, and state the survey size in the items below
- State in a □ the higher concept or direction that covers all its sub-items, and avoid listing the sub-items. State the concept clearly enough that the reader does not ask "So what does it mean?" or "Why can you say that?"
- At the levels below a sentence-style □, do not repeat the content of the □. At the level directly below a keyword-style □, do not use the keyword of the □ as the subject
- One item at the □, ○, -, or ㆍ level holds one sentence, and content that needs two or more sentences is split into items at the same level or the level below
- Sentences in itemized style do not go outside the set hierarchy of levels
- In Korean sentence-style □ lines and sentences at the ○, -, and ㆍ levels, keep adnominal clauses (관형절, a clause whose predicate ends in -는, -(으)ㄴ, -(으)ㄹ, -던, or a similar ending and modifies the noun that follows) to a minimum, and write the same content as a nominal clause (-(으)ㅁ, -기, and so on) or a predicate noun phrase. An adnominal clause adds one more subject-predicate relation to the sentence and puts the content to deliver in a modifier position. For example, write "승인 절차가 중복되는 구조" ("a structure in which approval steps overlap") as "승인 절차가 중복됨" ("approval steps overlap"), and "이용자가 감소한 사실을 확인" ("confirmed the fact that users decreased") as "이용자 감소를 확인" ("confirmed the user decrease")
- The section and subsection levels form the TOC skeleton, so they stay fixed once the TOC is set. The levels that grow or shrink as needed are 가나다 and □
- Use section numbers only to the depth the content needs to be divided. The usual depth of a chapter document is the subsection (N.N.N)
- For a flat document, section numbers (`1.`, `2.`) and 가나다 are the natural structure. Use a subsection (`1.1`) only when a section needs one more level of division
- 가나다 is optional grouping. If a section has 4 or fewer □, place the □ directly without 가나다. With 5 or more, group them with 가나다
- Distribute □ evenly across 가나다 groups. If the split is lopsided, such as 4 □ under 가. and 1 □ under 나., rearrange the □ or remove the 가나다 grouping
- All formatting, including table header text and body text, uses the font, size, bold, and color set by the form styles as they are
- Use only the □, ○, -, ㆍ, ※ level system of the SKILL.md table, which is familiar to readers of public documents
