# Typesetting rules

> Translated from the Korean original (blockwriter). When results differ, the Korean version is the reference.

Change form appearance only in scripts/form.py and typesetting values only in scripts/config.py. The length unit HWPUNIT is 1/7200 inch (1mm is about 283 HWPUNIT). Style names are Korean because they are the names stored in the documents.

## Built-in forms

Both forms are A4 (210 x 297mm) with 20mm left and right margins and a 170mm body width. chapter has 15mm top and bottom margins and 10mm header and footer areas. flat has a 15mm top margin, a 10mm bottom margin, a 10mm header area, and a 15mm footer area.

| Role | chapter style | flat style |
|------|------|------|
| chapter | 장 제목 (나눔고딕 (NanumGothic) 20pt bold) | 문서 제목 (나눔바른고딕 (NanumBarunGothic) 20pt bold, centered) |
| section | 1.1 절 (나눔고딕 15pt bold) | 1. 절 (나눔바른고딕 15pt bold) |
| subsection | 1.1.1 소절 (나눔고딕 14pt bold) | 1.1 소절 (나눔바른고딕 14pt bold) |
| 가나다 | 가. 가나다 (나눔고딕 13pt bold) | 가. 가나다 (나눔고딕 13pt bold) |
| key point | □ 내용 (나눔고딕 13pt bold) | □ 내용 (나눔고딕 12pt bold) |
| claim | ○ 내용 (나눔고딕 12pt) | ○ 내용 (나눔고딕 12pt) |
| support | - 내용 (나눔고딕 12pt) | - 내용 (나눔고딕 12pt spacing 3%) |
| detail | ㆍ 내용 (나눔고딕 12pt) | ㆍ 내용 (나눔고딕 12pt spacing 2%) |
| note | ※ 내용 (나눔고딕 10pt) | ※ 내용 (나눔고딕 12pt spacing 2%) |
| table content | 표 내용 (나눔고딕 11pt width 95% spacing -5%) | 표 내용 (나눔고딕 10pt spacing -7%) |
| table content, left-aligned | 표 내용 왼쪽 (나눔고딕 10pt, left-aligned) | 표 내용 style derived as left-aligned |
| cell bullets | 표 내용 ○, 표 내용 - (나눔고딕 10pt, left-aligned, symbols ◦ and -) | 표 내용 ○, 표 내용 - (나눔고딕 10pt spacing -7%, left-aligned, symbols ◦ and -) |
| table caption | 표 제목 (나눔고딕 11pt bold) | 표 제목 (나눔고딕 11pt) |
| unit row | 단위 (나눔고딕 9pt) | 단위 (나눔고딕 9pt spacing -7%) |
| source row | 출처 (나눔고딕 9pt) | 출처 (나눔고딕 9pt spacing -7%) |
| figure caption | 그림 제목 (나눔고딕 11pt bold spacing -6%) | 그림 제목 (나눔고딕 11pt spacing -6%) |
| summary line | 요약 (나눔고딕 12pt bold, symbol ◇) | 요약 (나눔고딕 12pt bold, symbol ◇) |
| summary box title | 요약 제목 (나눔고딕 18pt bold, centered) | 요약 제목 (나눔바른고딕 18pt bold, centered) |
| footnote | 각주 (나눔고딕 10pt, left-aligned) | 각주 (나눔고딕 9pt, left-aligned) |
| TOC | 목차 장 (나눔고딕 14pt bold), 목차 절 (나눔고딕 12pt) | none (TOC skipped) |
| body | 바탕글 (나눔고딕 10pt) | 바탕글 (나눔고딕 10pt) |

"width" is the character width ratio (장평) and "spacing" is the character spacing (자간).

- All fonts are NanumGothic, with NanumBarunGothic only for flat headings. A style uses the same font in every language slot. Where to get the fonts and how Hanja are shown are in the fonts section of references/renderers.md
- (Numbering) chapter uses 제N장, N.N, N.N.N, 가. in that order, and caption numbers restart at 1 in each chapter (표 1-1, 그림 1-1). flat uses document title, N., N.N, 가. in that order, and caption numbers run continuously through the document (표 1, 그림 1)
- (Bullet output) If a style's bullet setting is BULLET, Hangul and Word draw the symbol. For a style without a bullet, build writes the symbol character into the text
- (No stranded headings) The chapter, section, subsection, and 가나다 heading styles, the □ style and the summary box title style are set to stay on the same page as the next paragraph. The review criteria for headings at the end of a page are in the Page fill section
    - (Removing the setting) A document typeset with `--keep-next off` removes the setting from all the styles above. It applies to a document where the user chose off for keep with next in step 1. The page layout of the review renderer and of Hangul become the same, which makes the review accurate, and the work of the review step grows because a heading at the end of a page is adjusted page by page
    - (Settings that stay) The DOCX settings that keep a table with its caption, the rows of a table, and a figure with its caption on one page stay whatever the `--keep-next` value is
- (Widow and orphan control) Off in every style by default. With this setting on, Hangul and Word push paragraph lines at a page boundary to the next page, which leaves blank lines at the page bottom and can make the page layout differ from the review renderer. Adjust a line or two carried over to the next page with the means of the page fill
    - (Applying the setting) A document typeset with `--widow-orphan` writes widow and orphan control to the heading styles (chapter, section, subsection, 가나다) and the body level styles (□, ○, -, ㆍ, ※). It applies to a document where the user chose on for widow and orphan control in step 1. The target roles are the WIDOW_ROLES value of scripts/form.py
    - (Review) In HWPX, when the review renderer leaves this setting out of its page layout, the page layout of the rendered PNGs differs from Hangul, so the review is less accurate from that page on and the work of the review step grows
- (Paragraph settings of a user form) A user form keeps the keep-with-next setting and the widow and orphan control of its own styles. `--keep-next` and `--widow-orphan` apply to the built-in forms
- (Style names) The names of the heading styles from the section level down and of the body level styles begin with the notation of the level. The heading styles from the section level down begin with the number notation (1.1 절, 1.1.1 소절, 가. 가나다 and so on) and the body level styles with the bullet symbol (□ 내용 and so on). The names in the Hangul style list show the notation of each level. The number notation follows the default number format of the built-in form whatever the label file
- (Style list order) The 1st to 10th styles of the HWPX style list are the styles of 바탕글, chapter (document title in flat), □, ○, -, ㆍ, ※, section, subsection, 가나다, in that order. Hangul assigns the shortcuts Ctrl+1 to Ctrl+0 to the 1st to 10th styles of the list in turn, so the shortcuts of the body levels start at Ctrl+3. The order follows STYLE_SHORTCUT_ROLES in scripts/form.py
- Other values such as line spacing, paragraph margins, and the gap after bullet symbols follow the definitions in scripts/form.py

## Object placement

Table width

- A table is subordinate information under a ○ statement, so its column widths fit the text and keep it inside the ○ level. Only a table with so much information that its text-fitted width goes past the ○ level widens up to the cap
- The table width cap is the body width minus a level indent of 1500 HWPUNIT (about 5.3mm, TABLE_INDENT_MARGIN). The floor is 50% of the cap (TABLE_MIN_RATIO). The actual width is the sum of the columns' required widths
- The weighted length is the rounded-up sum of character widths counted in half-Hangul units. Full-width characters such as Hangul and Hanja count 2, Latin letters, digits, and symbols use NanumGothic widths per character (GLYPH_EM), a space is the HWPX 0.5em or DOCX 0.28em width (SPACE_EM_HWPX, SPACE_EM_DOCX) divided by half a Hangul width, and characters not in the width table count 1
- A line's width is its weighted length times the width of one weighted unit, plus the left and right margins of the paragraph inside the cell and the width of a cell bullet (symbol width, gap after the symbol, and width adjustment). Font size, width ratio, letter spacing, and margins come from the style that line uses (table body, table body left, cell bullet); a plain line takes the wider of table body and table body left
- A column's required width is the width of its longest line plus 1800 (COL_PAD_W). The minimum is 3000 (COL_MIN_W)
- A cell that spans several columns through `<` directives spreads its line width evenly over the spanned columns. Merge directive cells (`^`, `<`) are left out of the length calculation
- A column whose longest line is wider than 12000 HWPUNIT (about 42mm, 10 Hangul characters at 12pt, COL_ONE_LINE_W) is calculated with its width reduced to 60% (COL_WRAP_RATIO), assuming a 2-line wrap. The reduced width stays at 12000 or more, so names and short phrases within that width do not wrap
- If the sum exceeds the cap, short columns whose required width is at most an equal share (the cap divided by the number of columns) keep their required width, and the remaining width is divided among the other columns in proportion to their required widths. Those columns then wrap at similar ratios, so row heights stay even
- If the sum is below the floor, the columns are widened to the floor in proportion to their widths
- A table with a column width line in the manuscript takes its column widths from that line instead of the sizing above. Each column width is the table width cap (the ○ level width) times value/100. There is no floor adjustment, so the sum of the values is the table width (a sum of 60 gives 60% of the cap). The conditions for use and the steps for setting the values are in the Tables section of references/manuscript.md

Cell formatting

- Alignment is decided for each column. The order of priority is the manuscript alignment marker, left for columns that contain a cell starting with a bullet, and center otherwise. Number columns and descriptive text columns without a marker are centered
- Right alignment of quantity columns and left alignment of descriptive text columns are set with manuscript alignment markers (`---:`, `:---`). The marker criteria are in the Tables section of references/manuscript.md
- Alignment is judged only on body cells, leaving out the header rows (including multi-row headers) and merge directive cells
- Header rows use the center alignment of the table content style regardless of column alignment
- A body cell that holds only `-` because it has no value uses the center alignment of the table content style regardless of column alignment (NULL_CELL_MARKS)
- Cell borders are 0.15mm black. The left border of the leftmost cells and the right border of the rightmost cells are left open (EDGE_OPEN_SIDES)
- After merging, the left and right outer borders are set again from each cell's actual span. Merged cells that reach the table edge also have open outer borders
- Header rows use the same font, size, width ratio, and spacing as the table content and add only bold and the background `#D9D9D9`. Multi-row headers get the same formatting on every header row

Table attachments

- The unit row is a transparent merged row above the header, right-aligned. The source row is a transparent merged row below the table, left-aligned. Both are inside the table and move with it
- Unit and source rows use dedicated 9pt styles without bullets (단위, 출처). A ※ note line attached to the source rows is printed in the source style with its ※ or * kept
- A source row that starts with a source label is written with a hanging indent. Lines after a line break and lines that wrap at the row width all start where the first source starts, and so does a joined source row that wraps. A line break is recorded as a forced line break inside one paragraph
    - (Hanging indent width) The width of the source label (such as `자료:`), calculated from the font size, ratio and letter spacing of the source style, plus a gap of 0.5 times the font size (SOURCE_LABEL_GAP_EM). When a user form has other source style values, the width is calculated from those values
    - (Tab) A tab after the source label puts the first source at the hanging indent position. HWPX uses the automatic tab for hanging indents and DOCX uses the default tab at the hanging indent. The first and second lines start at the same position even when fonts have different glyph widths
    - (Note rows) A note row that starts with the ※ or * mark is written the same way, so its second line aligns with the start of the text after the mark. The hanging indent width is the mark width (full width for ※) plus the same gap
    - (Alignment) Written left-aligned. Justified alignment stretches the spaces of a line that ends with a forced line break
    - (Row height) Each line after the first adds the line height of the source style to the minimum row height
- Table captions go above the table and figure captions below the figure. The gap between the caption and the table is 850 HWPUNIT (about 3mm, CAPTION_GAP)
- The caption width is the width of its table or figure table. A long caption wraps within this width
- HWPX captions are caption objects attached to the table, and the number is an automatic number field. chapter restarts the numbering at 1 in each chapter through a number restart in the chapter's first paragraph

Merging

- Vertical merging (auto) merges consecutive identical values in the leading label columns (before the first numeric column, at most 2 columns, MERGE_LABEL_COLS). Whether a cell is numeric is judged on its displayed text, without inline format markup such as bold
- A label column is merged only inside the merge spans of the label column above it, so spans do not overlap or leave gaps
- The `^` directive works in every column and merges with the cell above regardless of the merge spans of the parent label column. Horizontal merging happens only through the `<` directive
- When every row of a vertical merge span is merged horizontally over the same column range, the cells merge into one cell that spans several rows and several columns. For any other overlap of a horizontal merge with a vertical merge, build skips the horizontal merge with a warning
- A column merged into the left cell in every row drops out of the grid of the HWPX table and its width is added to the left column. build reports it in an `INFO:` line
- `--merge explicit` applies only the directives, and `--merge none` merges nothing

Row layout

- Row height is a minimum height of 2000 HWPUNIT (ROW_BASE_H) plus 1400 (ROW_LINE_H) for each additional expected line. When the content overflows, Hangul and Word grow the row
- A row's expected line count is the line count of its cell with the most lines among the cells outside vertical merges. A cell's line count is the sum, over each line of the cell separated by line breaks, of its line width (see Table width) expressed in weighted units, divided by the line capacity and rounded up
- The line capacity is the cell's inner width divided by the width of one weighted unit. The inner width is the sum of the widths of the columns the cell spans minus the left and right cell margins
- A line's weighted length applies the width ratio and letter spacing of the line's style. A character's width is the glyph width times the width ratio plus the letter spacing, so with negative letter spacing narrow characters such as Latin letters shrink more relative to half a Hangul character
- One weighted unit is half the width of one Hangul character. One Hangul character is font size x (Hangul width ratio x width ratio + spacing), using the font size, width ratio, and spacing of the table content style. The Hangul width ratio 0.94 (CELL_HANGUL_EM) is measured on NanumGothic
- A vertically merged cell fits its lines into the total height of the rows it spans. Only the missing lines are added to the spanned rows in turn, so the row heights stay even
- Cell padding is 510 HWPUNIT left and right and 141 HWPUNIT top and bottom (CELL_MARGIN_LR, CELL_MARGIN_TB)
- A table whose row count, including the header rows, is over 25 (LONG_TABLE_ROWS) is a long table. The unit row and source rows are not counted
    - (engine) Splits the table at page boundaries and marks the unit row and header rows as title rows (rows that appear again at the top of the table on each new page). Hangul and Word repeat only title rows that run contiguously from the top of the table, so the unit row above the header is included in the title rows
    - (engine, HWPX) Treat-as-character goes off for the table, and one empty paragraph in the body style (바탕글) goes before and after it (LONG_TABLE_GAP_LINES). Such a table is placed apart from the text flow, so the margins of the table position paragraph alone leave it touching the neighboring paragraphs
    - (split) Divides the rows after the first row (header) into groups of 24 as separate tables and repeats the first row at the top of each table. The caption gets a sequence number (1), (2) at its end
    - (split column widths) All the divided tables share the column widths sized from the whole table before the split, so the column borders line up between them. A column width line applies to the whole table, and the column width WARN and INFO lines print once for the table before the split
- A table is divided at a page boundary in one of three ways, the same as the 'at page boundary' item of the Hangul table properties
    - (Split by cell) Breaks only between rows. Each cell stays on one page
    - (Split) Also breaks between lines inside a cell
    - (No split) Keeps the whole table on one page
- Among tables with no division set, a table of 25 rows or fewer gets no split. A long table (engine) gets the split in HWPX and the split by cell in DOCX
- `--cell-break` gives every table the split by cell. A page boundary line (Tables section of references/manuscript.md) sets the division of its table and takes priority over `--cell-break`
- A table divided at page boundaries is typeset the same way as a long table (engine), whatever its row count. The unit row and header rows become title rows, and HWPX turns treat-as-character off and puts an empty paragraph before and after the table
- In a table divided at page boundaries, the unit row and header rows stay on the same page as the first body row, and the source rows and ※ note rows stay on the same page as the last body row. DOCX keeps these rows with the neighboring body row. HWPX has no table property that keeps rows together, so render reports a page that holds only header rows with no body row, or only source rows, in a `WARN:` line. The criteria for the adjustment are under cell fitting in the Typesetting adjustment section

Figure layout

- A figure is placed inside a transparent one-column table so that the figure and source rows move together (FIGURE_IN_TABLE)
    - (HWPX caption) A caption object attached to the table, so it moves with the table. HWPX sets the table's numbering type to figure and excludes the inner picture from the numbering count
    - (DOCX caption) A caption paragraph right after the figure table. Every paragraph in the table is set to stay on the same page as the next paragraph, so the caption stays on the figure's page
- The figure table width is the picture width plus the left and right cell margins (CELL_MARGIN_LR x 2), so the picture fits the cell's inner width as is
    - The left and right margins used for the width are written into the figure cell
    - When the figure table is wider than the body width, the figure is scaled down in proportion to fit the body width
    - (DOCX) The table width is rounded up to a twip, and the picture's outer distances are written as zero. Without them LibreOffice adds 0.125 inch on the left and right to the picture width and cuts the right side of the picture
- The top and bottom margins of the figure cell equal the left and right margins (FIGURE_CELL_MARGIN_TB). They are wider than the top and bottom cell margins of a table (CELL_MARGIN_TB) and keep room between the picture and the source row. Both HWPX and DOCX write them into the figure cell
- (HWPX figure cell) The figure position style applies only to the paragraph that holds the figure table. The margins of that paragraph give the spacing before and after the figure. The cell carries no paragraph spacing
    - The cell paragraph that holds the figure takes the body style (바탕글), with zero left, right, top and bottom paragraph margins and zero first-line indent
    - The minimum height of the figure cell is the picture height plus the top and bottom margins of the figure cell (FIGURE_CELL_MARGIN_TB x 2). The cell margins give the room inside the cell
- Figure size depends on the width to height ratio. A landscape figure (1.4 or more) is 140mm wide, a portrait figure (0.8 or less) is 110mm high, and anything in between is 90mm wide. Without resolution information, 96dpi is assumed
    - (Adjusting one figure) The size of a single figure is adjusted from this base size with an adjustment line in the manuscript. The criteria are under Figure size adjustment in the Typesetting adjustment section
- Tables and figures are centered in the body. The spacing before and after them comes from the paragraph margins of the table position and figure position styles
    - A table without a caption is placed with the figure position style. The table position style has no top margin because a caption sits above the table, so a table without a caption touches the paragraph above

Summary box

- A one-row, one-cell table that holds the `(요약 상자: sentence)` directive lines of the manuscript. It is as wide as the table width cap (the body width minus TABLE_INDENT_MARGIN) and sits at the center of the body, with one cell paragraph per summary line. The notation and the writing criteria are in the Summary box section of references/manuscript.md
- The fill is a pale gray `#EFEFEF` (SUMMARY_FILL). Rules are drawn only at the top and bottom, 0.4mm black (SUMMARY_BORDER_SIDES, SUMMARY_BORDER_WIDTH_MM). The inner margins are 850 left and right and 425 top and bottom in HWPUNIT (SUMMARY_CELL_MARGIN)
- Summary lines use the summary style (◇ bullet, bold). A wrapped line starts where the text after ◇ starts
- The spacing before and after comes from the paragraph margins of the figure position style, as for a table without a caption
- The box is left out of the table number count and of the TOC. Caption numbers and the list of tables are the same with or without summary boxes
- The minimum row height is the expected line count of each summary line times the line height, plus the paragraph margins and the inner margins. Hangul and Word grow the row when the content overflows
- As a one-row table, the whole box is placed on one page by Hangul and Word. A box right under a heading stays on the same page as the heading by the keep-with-next setting of the heading
- (Typesetting adjustment) The ratio, letter spacing and line spacing adjustments apply line by line
- (Box title) A box with a `(요약 상자 제목: text)` line in the manuscript gets a paragraph in the summary title style above it. The title paragraph is set to stay on the same page as the next paragraph and is left out of the TOC. The gap from the elements around the box is one empty body-style paragraph (SUMMARY_TITLED_GAP_LINES), placed before a box that follows a body element and after a box that an element follows
- (User form without the summary style) When the profile has no summary role, summary lines are printed in the ○ style in bold with ◇ typed as body text. When it has no summary_title role, the box title is printed in the section heading style, centered and without a number

Footnote spacing

- By default both formats write the footnote text right after the footnote number and the `)` that follows it (`1)text`). The hanging indent of the footnote style is the value of the form definition
- A build with `--footnote-space` writes one space after the `)` (`1) text`) and sets the hanging indent of the footnote paragraph to the width of the number, the `)` and the space. The second line starts where the text after the space starts
    - (Hanging indent) Calculated from the font size, ratio and letter spacing of the footnote style and the NanumGothic glyph widths (GLYPH_EM). The width differs with the number of digits, so each footnote is calculated with its own number. The space width is 0.5em in HWPX and 0.28em in DOCX (SPACE_EM_HWPX, SPACE_EM_DOCX)
    - (Footnotes whose number changed) The hanging indent goes by the footnote number at typesetting time. For a footnote whose number of digits changed because footnotes were added in an editor, edit the manuscript and typeset again to recalculate
    - (Segment build) The footnotes of a segment document take their hanging indent from the footnote numbers of the whole document
- (Review) Check the gap after the number and the start of the second line in the rendered PNGs. When the review renderer draws the numbers of the footnote area at a size different from the form, the start of the second line can look off, so check the hanging indent of the footnote paragraph in the XML (the judgment method of references/renderers.md)

Source footnote merging

- Applies only to a build with `--footnote-merge`. The scope and the manuscript notation are in the source footnote inheritance section of references/manuscript.md
- (HWPX) A Hangul cross-reference field that points to the first footnote goes at each repeated citation position, with the footnote number and the `)` after it in superscript
    - A paragraph with a cross-reference uses a paragraph shape whose bullet takes the style's character shape. When the bullet character shape follows the text, Hangul shrinks the bullet along with the superscript characters
- (DOCX) The first footnote reference is wrapped in a bookmark, and a NOTEREF field that points to the bookmark goes at each repeated citation position
- The number stored in the field is the footnote number at typesetting time. When editing changes the footnote numbers, a field update in Hangul or Word brings the numbers along
- (`--footnote-repeat omit`) No field and no number go at the repeated citation positions. A paragraph with a repeated citation has the same paragraph shape and character shape as a paragraph without footnotes

Same-page footnote cleanup

- Applies only to a build with `--footnote-page-dedupe`. The targets and how they are shown are in the same-page footnote cleanup section of references/manuscript.md
- (Rounds of typesetting and page reading) build repeats typesetting, page reading, and target selection, and fixes the targets when they equal those of the round before. Removing a footnote changes the page layout, so the pages of the cleaned document are read again
    - The base values for the number of rounds are PAGE_DEDUPE_FREE_ROUNDS and PAGE_DEDUPE_MAX_ROUNDS in scripts/config.py
    - If the targets do not settle within the maximum, build says so on an `INFO:` line and typesets every footnote
- (Reading pages in HWPX) The section index and paragraph index of the paragraph that holds the citation are compared with the pages in the rhwp page layout output
    - In a paragraph that spans two pages, only a citation at the paragraph end is read as the last page. A citation in the middle of such a paragraph is left out of the targets
    - The page read is the page of the citation position. A footnote whose text the renderer carries over to the next page is also read by the page of its citation position
- (Reading pages in DOCX) The typesetting pass that reads pages puts a bookmark at each citation position, LibreOffice exports the bookmarks as PDF destinations, and pdfinfo of poppler lists the page of each bookmark. The page-reading bookmarks are not left in the output document
- (No means of reading pages) Without the means for the format, the rhwp page layout output (HWPX) or LibreOffice with pdfinfo (DOCX), build says so on an `INFO:` line and typesets every footnote. Obtaining the means and checking the command names are in references/renderers.md
- (Display) A cleaned citation position shows a cross-reference to the number of the kept footnote in a build with `--footnote-merge` and `--footnote-repeat number` (default), and shows nothing in any other build

HWPX package

- (Image manifest) Right after build, the image entries in header.xml and the BinData files are checked against the content.hpf list, missing entries are registered, and a `Registered N image(s) missing from the manifest` line reports them. python-hwpx 6.5.0 registers only the first of several images when a document has a TOC or cover, and without the fix Hangul cannot open the remaining figures. The line reports the result of the fix
- check verifies the same consistency and the body references again

## DOCX mapping rules

DOCX converts the same form.py definitions into Word units.

- (Units) twip = HWPUNIT / 5, EMU = HWPUNIT x 127
- (Fonts) The Hangul slot font goes to Word's East Asian and complex script fonts, and the Latin slot font goes to the Latin fonts. The width ratio becomes the character scale, and the spacing becomes character spacing equal to the font size times the spacing ratio
- (Automatic spacing) Automatic spacing between Hangul and Latin text and between Hangul and numbers is turned off, the same as the HWPX paragraph setting
- (Language) The document default language is recorded as en-US for Latin text and ko-KR for East Asian text, the same pair as the default of Korean Word documents. A label file changes them (language.latin, language.east_asia)
- (Line spacing) Hangul's percentage of the font size becomes Word's minimum line height (font size x percentage). Because the two programs calculate line height differently, vertical positions can differ slightly
- (Paragraph margins) Carried over as they are, and a negative first-line indent becomes a Word hanging indent
- (Bullets) Word bullet lists (single level). The hanging indent is the sum of the symbol width, the gap after the symbol, and the width adjustment, so that the second line aligns with the text start line. The symbol width is 0.5 character for symbols whose Unicode East Asian Width is half-width (Na, H), which is the hyphen in the built-in forms, and 1 character for other symbols
- (Heading styles) chapter puts the chapter, section, subsection, and 가나다 headings on Word Heading 1-4. flat puts the document title on Word Title and the section, subsection, and 가나다 headings on Heading 1-3. The navigation pane recognizes these styles
- (Other roles) Custom styles named after the form styles
- (Caption numbers) Word number fields (SEQ 표, SEQ 그림; the name follows the caption label of a label file) with prefilled results. chapter adds the chapter number as text, and the field restarts at 1 at each Heading 1. The first caption field of each chapter also carries a switch that resets the number to 1 (`\r 1`). LibreOffice does not restart numbering at Heading 1. flat numbers continuously through the document
- (Caption width) The caption paragraph is indented on both sides by half the difference between the body width and the table width, so it wraps at the same width as the HWPX caption object
- (Footnotes) Word footnotes with `)` after the footnote number. The footnote text follows the `)` directly as in HWPX, and `--footnote-space` puts one space there. Repeated citations under source footnote merging are NOTEREF fields, and repeated citations under merging with omission show nothing
- (Paragraph settings) The keep-with-next setting is written as the `keepNext` of a style and widow and orphan control as the `widowControl` of a style. Widow and orphan control is off in the document defaults
- (One-line setting) build estimates the glyph widths, calculates the character width ratio that fits the text on one line, and writes it to the character formatting. Text that already fits on one line keeps the ratio of the style. The calculation leaves 2% of the line width as slack (ONE_LINE_DOCX_SLACK)
    - (Why the ratio is written) Word's fit-text settings (fitText for paragraph text, tcFitText for a cell) also stretch short text to the width and do not appear in the review render of LibreOffice. A ratio in the character formatting is displayed the same in Word and LibreOffice
    - (Why the ratio and not the letter spacing) A Word space is narrow, 0.28 times the font size, so narrowing the letter spacing removes the gaps between words first. The ratio narrows glyphs and spaces by the same proportion, so the glyphs do not overlap
    - (Edited wording) The ratio is calculated for the wording at typesetting time. Typeset a document with edited wording again to recalculate
- (Tables) In a table that is not divided, every row is kept with the next row so the table stays on one page. A table divided at page boundaries keeps the unit row and header rows with the first body row and the last body row with the source rows and ※ note rows, and releases the other rows. The unit row and header rows repeat as title rows. A single row splits across two pages only in a table set to the split
- (Tables without a caption) The top margin of the figure position style moves into an empty paragraph before the table. It is left out for a table right after a page break
- (Summary box) The spacing before and after moves into empty paragraphs as for a table without a caption. The empty paragraph before the box is set to stay on the same page as the next paragraph, which keeps a heading and the box on one page. DOCX supports only the built-in forms, so the summary style is always used
- (Page settings) Hangul keeps a separate header area between the top margin and the body. The Word top margin is the Hangul top margin plus the header area, and the header position is the Hangul top margin. The bottom works the same way
- (Front section) The cover and TOC go in a front section that starts on a new page, and the body section's page numbers start at 1. The page header and page numbers appear only in the body section. The page number is `- N -` at the footer center
- (Binding page alignment) HWPX places a blank page as one page-break paragraph with the page header, footer, and page number hidden. DOCX starts the TOC, body, and chapters that start a new page with odd-page section breaks and closes the cover as a section of its own. The page header and footer are defined on the first body section and later sections inherit them. render includes the blank pages of DOCX in the PDF and PNGs
- (Font table) For each form font, the English name (NanumGothic for 나눔고딕, NanumBarunGothic for 나눔바른고딕), the Hangul character set, and the family are recorded. The family is roman (serif) when the English name contains Myeongjo and swiss (sans-serif) otherwise. When a font is missing, Word uses this information to pick a font of the same family
- (Document properties) Author, last modified by, and comments are left empty, and the title is the cover title. The preview image attached to the template is removed

## Table of contents

- The scope is set with `--toc-scope`. The default is chapters, sections, tables, and figures; subsections and 가나다 headings can be added. Only tables and figures with captions are listed
- Chapter, section, subsection, and 가나다 entries go into the TOC in document order. Tables and figures go into the list of tables and the list of figures after the TOC (each on a new page). A list without entries is left out, so with a scope of tables and figures only there is no page with the TOC title alone, and the list of tables or the list of figures takes the first page. An entry is the text, a dotted tab, and the page number
- Left margins are chapter 0, section 1500, subsection 3000, 가나다 4500 (HWPUNIT). Entries of the list of tables and list of figures use 0. Chapters use the TOC chapter style and the others the TOC section style
- A TOC is created only on forms with TOC styles (toc_chapter, toc_section). flat has no TOC styles, so its TOC is skipped
- The body section starts at page 1, so changes in the TOC length do not change body page numbers
- Hangul's Make Table of Contents feature and Word's TOC field and table-of-figures field are not used. When Word updates a TOC field it deletes the typeset entries and rebuilds them from the heading styles

Page numbers (when both `--toc` and `--page-number` are given)

- Each listed item gets a bookmark, and the TOC page number is written as a page reference field to that bookmark. A page number exists only after a layout engine places the document, so only the values calculated by Hangul and Word match the real pages
- (HWPX bookmark) The bookmark control is written as the first control of the first run of the paragraph. Headings use the heading paragraph; tables and figures use the first cell paragraph of the table object (for a figure, the one-column table that holds it)
    - Placed inside the table object, the bookmark moves with the table. A bookmark inside the caption paragraph is not used because the caption can then appear over the table in a review render
    - The name is the TOC entry text. The characters `;` `?` `#`, which the page reference path uses, are removed, and a repeated text gets a sequence number starting at `(2)`
- (HWPX page reference) Hangul's bookmark page-number cross-reference (CROSSREF field, RefType TARGET_BOOKMARK, RefContentType OBJECT_TYPE_PAGE), written in one run as field begin, stored value text, field end
    - The stored value is the placeholder `?`. Hangul recalculates it to the page of the bookmark when it loads the document, prints, or previews
    - rhwp and H2Orestart draw the stored value as it is, so review renders and their PDFs show `?`
- (DOCX bookmark) The whole target paragraph is wrapped in a bookmark. Headings use the heading paragraph; tables and figures use the caption paragraph. The name is `toc_number_text` (only letters, digits, and underscores, within 40 characters, to meet Word's rules). Names starting with an underscore are not used because Word treats them as hidden bookmarks
- (DOCX page reference) A `PAGEREF bookmarkname \h` complex field. Word does not recalculate PAGEREF when it opens a document; it updates with select all (Ctrl+A) then F9
    - The result value is the placeholder `?`. An approximation calculated by another layout engine such as LibreOffice differs from Word's pages, and readers would take it for the real page number, so none is written
    - Settings that update on open (`updateFields`, the dirty flag of a field) are not used. Word updates the fields before it lays out the pages, so every page number becomes 1. Putting a TOC field with the dirty flag before the page references has the same result
- build prints one line with the number of TOC entries and the number of bookmarks and page references

Renderer page numbers (`--toc-pages rhwp|soffice`)

- The default TOC page number method (`--toc-pages`) is the bookmark method above (bookmark). rhwp and soffice write, as plain text without bookmarks and page reference fields, the page numbers calculated from that renderer's page layout. A page number counts the first page of the body section as 1
- (Where it applies) rhwp applies to HWPX. soffice (LibreOffice) applies to HWPX (H2Orestart extension) and DOCX. A DOCX is always calculated with LibreOffice
- (Renderer dependence) The page numbers follow the renderer's page layout at typesetting time, so they can differ from the real pages in Hangul or Word
- (Update) Hangul and Word do not recalculate these page numbers. Page numbers after later edits are recalculated by editing the manuscript and building again
- (Typesetting order) build typesets once with the bookmark method, reads from that document the pages of the listed items, and typesets again with the page numbers
    - The TOC sits in a section apart from the body, so the page number text does not change the body page layout
    - With the same-page footnote cleanup, the cleanup targets are set first and the pages are read after that
- (HWPX lookup with rhwp) Reads from the rhwp page layout output the first page of the item of the paragraph that holds the bookmark. A heading paragraph uses line items, a bookmark inside a table object uses object items. The page count before the body is the number of pages in the first section (cover and TOC)
- (HWPX lookup with LibreOffice) H2Orestart does not carry HWPX bookmarks into the PDF, so a lookup copy gets 1pt marker text at each bookmark and the pages of the markers are read from the PDF text
    - Marker text goes at the end of a paragraph that has text. For a table whose bookmark paragraph has no text, it goes into the first paragraph with text in row order (the next cell of the first row for a table with an empty first cell, the source row for a figure). Text added to a paragraph without text changes the line height and so the page layout
    - The page count before the body is the page of the base marker in the last paragraph with text of the front section (cover and TOC). When binding page alignment puts a blank page at the end of the front section, the base marker goes into that blank page paragraph
    - An item whose table has no text at all (a figure without a source row, for example) counts as an entry without a page
- (DOCX lookup) A lookup copy renames the bookmarks to names made of letters and digits only, and the pages of the bookmarks that LibreOffice exports as PDF destinations are read. LibreOffice encodes names with underscores and Hangul in PDF destinations. The page count before the body is the page of the base bookmark at the end of the front section (the section break paragraph just before the first body section, which restarts page numbering). With binding page alignment the body starts on an odd page, so one blank page is added when the front section ends on an odd page
- (Lookup failure) If the pages cannot be read, or even one entry has no page, build reports the format and the reason on an `INFO: [TOC page number method]` line and typesets the whole document with the bookmark method
- (Tab width) The estimated tab width of an HWPX TOC entry is calculated from the number of characters in the page number
- (Output) build prints a `TOC entries, ... renderer page numbers (format, renderer)` line
- (Static conversion) A document with renderer page numbers has no bookmarks and page references, so `toc-static` has no targets
- The renderers and commands needed for the lookup are in the Page lookup for the TOC page number method section of references/renderers.md

Static conversion (`toc-static`; the procedure is in the TOC static conversion section of SKILL.md)

- (HWPX) Removes the field begin control of each cross-reference (page number and bookmark name references) that targets a target bookmark, and the matching field end control, and keeps the stored value text. Removes the target bookmark controls
- (DOCX) Removes the fldChar (begin, separate, end) and instrText of PAGEREF and REF fields that target a target bookmark and keeps the result text. A fldSimple is only unwrapped. Removes the bookmarkStart of each target bookmark and the bookmarkEnd with the same id
- Footnote number cross-references (TARGET_FOOTNOTE in HWPX, NOTEREF in DOCX) and the bookmarks for footnote merging are not changed
- The line layout values saved by Hangul (linesegarray) are kept. Removing them changes the page layout in renderers that recalculate line breaks
- Files saved again by an editor differ from build output in run splitting and attributes, so targets are found by element kind and reference relation
- Only the XML entries whose target elements were removed are rewritten; the other archive entries are copied as they are. An HWPX gets its mimetype entry first and uncompressed
- (Update check) A stored value that is a number is an updated value. Items that still hold the placeholder `?` are not made static
- (Item kind) In HWPX, a bookmark inside a captioned table object is a table or figure (by the numbering type of the object); otherwise the kind comes from the role of the paragraph style. In DOCX the kind comes from the role of the paragraph style (heading, table caption, figure caption)

## User forms (HWPX only)

- The skeleton command (`skeleton form.hwpx skeleton.hwpx [--section N]`) produces, from a user form, an empty form that keeps only header.xml and the page settings of the body section (first paragraph), plus a draft profile (skeleton.profile.json). The body section defaults to the last section
- The skeleton drops the other sections, images, the preview, and the author and date metadata
- The draft guesses a style for each role from candidate names (built-in form names and short names common in report forms). Roles that are not found are null. Fill them in from the printed style list
- The cover, submission letter, and research team pages are not in the skeleton. Fill them in the original user form with fill or paste them in Hangul

Profile keys

- (numbering) manual writes the section and subsection numbers into the heading text. auto leaves the section and subsection numbers to Hangul outline numbering and writes no number into the heading text. Chapter numbers and 가나다 are written into the heading text in both modes
- (chapter_format, section_format, subsection_format) Heading formats. chapter_format uses `{n}` (chapter number) and `{t}` (title). section_format and subsection_format use `{c}` (number of the containing chapter, 1 if there is no chapter), `{s}` (section number), `{ss}` (subsection number), and `{t}`. Examples are `"제{n}장 {t}"`, `"{c}.{s} {t}"`, and `"{s}. {t}"`. The formats.* keys of a label file override these values
- (caption_prefix) Characters before the caption number. `"{c}-"` numbers captions per chapter, and `""` numbers them continuously through the document
- (Role keys) The values are style names. body, chapter, section, subsection, ganada, square, circle, dash, dot, note, table_pos, table_cell, table_cell_left, table_title, unit, source, fig_pos, fig_title
- (Optional role keys) toc_chapter, toc_section, table_cell_bullet, table_cell_dash, summary, summary_title. The draft profile from skeleton does not list them, so enter them by hand when the form has the styles
- A null or missing role is printed in the body style with a WARN. A style name that is not in the skeleton stops build with an error

Skeleton editing rules

- Renderers refer to bullet definitions by their position in the list, so add new bullet definitions at the end of the list in id order
- H2Orestart conversion needs the engName, langID, and lockForm attributes, so set them when adding a style
- Fix the margins and paper size before adding a page header or footer. python-hwpx computes the header and footer area width only once, from the margins at creation time, so a later margin change leaves that width out of step with the body width
- The page header is written inside the ctrl of the first paragraph. Remove the header copy and headerApply left inside secPr in user forms made with python-hwpx 6.x, and set the alignment of the ctrl paragraph (`--header` does this automatically)

## Labels

The fixed strings that build prints into documents and the language tags it writes into files are labels. The defaults are Korean, so a build without `--labels` produces Korean documents. `build ... --labels labels.json` reads a nested JSON object with the keys below and works for HWPX and DOCX and for both built-in forms. The defaults are in LABEL_DEFAULTS of scripts/config.py.

| Key | Meaning | Default |
|------|------|------|
| formats.chapter | Chapter heading format. `{n}` chapter number, `{t}` title | the active profile's value: chapter `제{n}장 {t}`, flat `{t}` |
| formats.section | Section heading format. `{c}` chapter number, `{s}` section number, `{t}` | chapter `{c}.{s} {t}`, flat `{s}. {t}` |
| formats.subsection | Subsection heading format. `{c}`, `{s}`, `{ss}` subsection number, `{t}` | chapter `{c}.{s}.{ss} {t}`, flat `{s}.{ss} {t}` |
| letters.items | Letter sequence of the 가나다 level, one character per heading. After the last one it starts again | `가나다라마바사아자차카타파하` |
| letters.format | Number format of the 가나다 level. `{x}` letter. The title follows after a space | `{x}.` |
| toc.title | TOC title | `목  차` |
| toc.tables, toc.figures | Title of the list of tables, title of the list of figures | `표 목차`, `그림 목차` |
| caption.table.label, caption.figure.label | Caption label word | `표`, `그림` |
| caption.table.open, caption.table.close | Marks around the table caption label and number | `<`, `>` |
| caption.figure.open, caption.figure.close | Marks around the figure caption label and number | `[`, `]` |
| caption.table.seq, caption.figure.seq | Word SEQ field name of the caption number (DOCX). No spaces | the caption label |
| notation.source | Source line tokens (`token:`). Added tokens are also recognized as `(token)` | `출처`, `자료`, `주` (also `(출처)`, `(자료)`) |
| notation.unit | Unit line token (`(token: )`) | `단위` |
| notation.fit | Adjustment line token (`(token: 장평 -3)`). The item names `장평`, `자간`, `줄 간격`, `한 줄`, `한 줄로 입력`, `ratio`, `spacing`, `line`, `one line` and the range words `시작`, `끝`, `begin`, `end` are recognized whatever the labels are | `조판 조정` |
| notation.table | Table caption line token (`<token> title`) | `표` |
| notation.figure | Figure caption line token (`[token] caption`) | `그림` |
| notation.colwidth | Column width line token (`(token: 15, 20, 25)`) | `열 폭` |
| notation.pagesplit | Page boundary line token (`(token: cell)`). The values `셀 단위 나눔`, `나눔`, `나누지 않음`, `cell`, `line`, and `none` are recognized whatever the labels | `쪽 경계` |
| notation.summary | Summary line token (`(token: summary sentence)`) | `요약 상자` |
| notation.summary_title | Summary box title line token (`(token: text)`) | `요약 상자 제목` |
| language.latin, language.east_asia | DOCX document default language (w:lang) for Latin and East Asian text | `en-US`, `ko-KR` |
| language.hwpx_package | HWPX document language (opf:language in content.hpf) | `ko` |
| language.hwpx_style_lcid | HWPX style language (langID, a Windows LCID integer) | `1042` |

- (Partial override) Omitted keys keep the defaults. Unknown keys, values of the wrong type, formats with unknown placeholders or without `{t}` (`{x}` for letters.format), and SEQ names with spaces stop build with the list of all problems
- (Profiles) formats.* overrides the active profile's formats (chapter, flat, or a user profile JSON). A label file for flat sets the flat formats; leave formats.chapter out for flat because the flat document title has no number
- (Caption) A caption prints as open, label, a space, the number, close, a space, and the title (`<표 1-1> title`, `[그림 1-1] caption`)
- (Manuscript tokens) notation.* only adds tokens. The Korean tokens stay recognized, so a manuscript may mix both. Tokens are matched as written (case-sensitive), and a space inside a token matches any spacing
- (Heading numbers) Numbers written in the manuscript in a label file's number format (for example `# Chapter 2. Status`, `#### (b) Overview`) are removed like `제2장` and `가.`, and the form's numbering assigns them again
- (HWPX language) language.hwpx_package and language.hwpx_style_lcid apply to the built-in forms. A user form (`--skeleton`) keeps its own values
- (Not labels) Style names (1.1 절, □ 내용 and so on, names stored in the form), font names, the level symbols □ ○ - ㆍ ※, the page number `- N -`, and the footnote mark `)` stay as they are. Cover and page header text come from `--cover` and `--header`

English example (a chapter document; the 가나다 level becomes (a), (b), (c))

```json
{
  "formats": {"chapter": "Chapter {n}. {t}"},
  "letters": {"items": "abcdefghijklmnopqrstuvwxyz", "format": "({x})"},
  "toc": {"title": "Contents", "tables": "List of Tables", "figures": "List of Figures"},
  "caption": {"table": {"label": "Table"}, "figure": {"label": "Figure"}},
  "notation": {"source": ["Source", "Note"], "unit": ["Unit"], "table": ["Table"], "figure": ["Figure"],
               "colwidth": ["Column widths"], "pagesplit": ["Page boundary"], "fit": ["Adjust"],
               "summary": ["Summary box"], "summary_title": ["Summary box title"]},
  "language": {"latin": "en-US", "east_asia": "ko-KR", "hwpx_package": "en", "hwpx_style_lcid": 1033}
}
```

- Prints `Chapter 1. Title`, `1.1 Title`, `(a) Title`, the TOC title `Contents`, the list titles `List of Tables` and `List of Figures`, and captions `<Table 1-1> Title` (SEQ Table) and `[Figure 1-1] Caption`
- Recognizes `<Table> Title`, `[Figure] Caption`, `(Unit: %)`, `Source: `, `Note: `, `(Source)`, `(Column widths: 15, 20, 25)`, `(Page boundary: cell)`, `(Adjust: ratio -3)`, `(Summary box: sentence)`, and `(Summary box title: text)` together with the Korean tokens

## Page fill

- A layout where the body text of two facing pages fills each page evenly down to the bottom is recommended. A document with a large empty area at the bottom of a page, or with two facing pages filled very differently, reads as a document that still needs editing
- Deciding the size and position of tables and figures and the length and order of paragraphs with the page fill in mind from the manuscript stage reduces changes at the review stage
- At the review stage, look at the rendered PNGs two pages side by side and adjust the size or position of tables and figures, the position of paragraphs and so on. The size of a figure follows Figure size adjustment in the Typesetting adjustment section
- Beyond these, take whatever measures fill both pages in balance, judged flexibly for the content and layout of the document
- A layout where only 1-2 lines carry over to the next page is also a page fill target, checked whether or not the line spacing adjustment is on
- (Document with widow and orphan control) In a document typeset with `--widow-orphan`, Hangul and Word move lines of a heading or body level paragraph across two pages to the next page so that no single line stands apart
    - (Blank lines at the page bottom) The blank lines left at the bottom of a page whose lines were moved come from the setting, so leave them out of the page fill adjustment
    - (Check in HWPX) render reports in an `INFO:` line a paragraph across two pages whose first or last line stands alone. It is an approximate display of the review renderer, so keep the manuscript. In Hangul the layout of the pages from that paragraph on can differ from the rendered PNGs
    - (Check in DOCX) Check in the rendered PNGs that the blank lines at the bottom of a page are where lines of a paragraph were moved
- (Page-end headings) Checking and adjusting a layout where a page ends with only headings or □ lines and the content below starts on the next page
    - (Check) Check HWPX in the `INFO:` lines and `WARN:` lines of render and the rendered PNGs, and DOCX in the rendered PNGs
    - (Target of the notices) Paragraphs set to stay on the same page as the next paragraph, and paragraphs in the heading styles of a built-in form with this setting turned off. In the built-in forms these are the chapter, section, subsection and 가나다 headings, the □ lines and the summary box titles
    - (`INFO:` lines) A page where the paragraph right after a paragraph with the setting holds text or an object. Hangul and Word place the two paragraphs on the same page by the setting, so classify it as an approximate display of the review renderer and keep the manuscript. The bundled PDF may keep the page-end headings of the approximate render
    - (`WARN:` lines) A page where an empty paragraph without the setting sits between a paragraph with the setting and the content below. The heading can stay at the page end in Hangul too, so adjust the layout so that the headings and □ lines sit on the same page as the first line of the content below
    - (Headings without the setting) Check a heading style of a user form without this setting, and DOCX, in the rendered PNGs and adjust them in the same way
    - (Document with the setting turned off) In a document typeset with `--keep-next off`, Hangul and Word also leave the heading at the end of the page. render reports every heading style paragraph at the end of a page in a `WARN:` line, so adjust them in the same way
    - (Summary box) A page that ends with a summary box is a normal layout. This includes a layout where the summary box under a heading sits at the end of the page and the body starts on the next page
    - (Line spacing) In a job with the line spacing adjustment, also use a line spacing adjustment on the paragraphs above the heading
- Adjust only as long as the content still reads well. The order of the content and the flow of the argument come before the page fill
- (Scope) This section applies to every job, whatever the page fill level of step 1. A job where the user chose strict applies the added criteria of references/page-fill-strict.md on top of this section and the Typesetting adjustment section

## Typesetting adjustment

These are the criteria for line tidying and the one-line setting that is one of its means, the line spacing adjustment, the figure size adjustment and cell fitting. Do line tidying, the one-line setting, the line spacing adjustment and cell fitting only up to what the user chose in the step 1 plan. The figure size adjustment is a means of the page fill, so use it whatever the step 1 choices are. The manuscript notation for ratio, letter spacing, line spacing, figure size and the one-line setting follows the Adjustment lines section of references/manuscript.md, and the notation for page boundary lines follows its Tables section.

- (Focused review) In a job that does line tidying, the line spacing adjustment or cell fitting, review the following pages closely in the rendered PNGs
    - Pages with a line where only 1-2 characters carry over, or a line with almost no margin at its end that can wrap in Hangul and Word
    - Facing pages whose fill does not match or can come apart by 1-2 lines
    - Pages where a table meets the page boundary or can meet it by 1-2 lines

Line tidying

- (Targets) A paragraph where a line break leaves only 1-2 characters on the next line, a paragraph or table cell where one line of a different length breaks the uniformity of the lines around it, and so on. The unit row, source rows and ※ note rows attached to tables and figures and the summary lines of a summary box are also targets
- (Levels) Use only the means of the level the user chose in step 1
    - (No tidying) Leave the target lines as they are. The default level
    - (Shorten the wording) Shorten the wording as long as the meaning stays the same, so the lines fit
    - (Ratio and letter spacing adjustment) Use the ratio and letter spacing adjustment first, and shorten the wording when that does not solve it
    - (Job that also chose the one-line setting) On a target line to fit on one line, use the one-line setting before the means of the chosen level. The criteria are under One-line setting below
- (Renderer margin) The review renderers tend to fit more characters on a line than Hangul and Word. Tidy so that the line end in the rendered PNGs keeps the margin the user chose in step 1
    - (Base) 2 characters in a paragraph, 1 character in a table cell. The default level
    - (+1 character) 3 characters in a paragraph, 2 characters in a table cell
    - (+2 characters) 4 characters in a paragraph, 3 characters in a table cell
    - (+3 characters) 5 characters in a paragraph, 4 characters in a table cell
    - (+4 characters) 6 characters in a paragraph, 5 characters in a table cell
    - (Free input) 2+N characters in a paragraph, 1+N characters in a table cell. N is the number of characters the user entered to add to or subtract from the base. The smallest line-end margin measurable in the rendered PNGs is 0 characters. The lower limit is -1 character, where the table cell margin reaches 0 characters
- (Applying the margin) Apply the margin flexibly by the glyph widths, the line length and so on
- (Method of the ratio and letter spacing adjustment) Put an adjustment line before the target paragraph, table or figure, typeset again, and check the line count and the glyph shapes in the rendered PNGs
- (Values of the ratio and letter spacing adjustment) Stay conservative, at a level where the adjusted text does not look different from the paragraphs around it. Try small values first and stop at the smallest value that solves the line break
- (Table cells) A table cell holds few characters per line, so the same overflow needs a larger adjustment. When the adjustment needed would make the text look different from its surroundings, consider other means of adjustment first
- (Margin of unit, source and ※ note rows) Apply the paragraph margin to these rows attached to tables and figures. They span the whole width of the table or figure, so a line holds more characters than a table cell
- (Margin of summary lines) Apply the paragraph margin. A summary line spans the whole width of the box, so a line holds more characters than a table cell
- (Means for unit rows and source rows) They hold wording whose original form should stay, such as unit notation, organization names and document titles, so line breaking and the ratio and letter spacing adjustment are recommended over shortening the wording. Use the ratio and letter spacing adjustment only in a job that chose that level
- (Line breaking) On a line where only 1-2 characters carry over to the next line, move the carried-over characters to the next line together with the characters before them that form one unit of meaning. Put `<br>` before that unit to break the line. For example, when only `서` after `연구보고` carries over, write `연구<br>보고서`. It applies whatever the source line layout
- (Means for ※ note rows) Use the same means as for paragraphs

One-line setting

- (Definition) One of the means of line tidying. A setting that narrows the spacing of text running slightly over one line so that it fits on one line, the same setting as the one-line setting in the paragraph shape and the table cell properties of Hangul
- (Relation to line tidying) Line tidying is the adjustment that tidies line ends, and the one-line setting is a means of it. Shortening the wording reduces the number of characters, the ratio and letter spacing adjustment narrows the glyphs by the values written on the adjustment line, and with the one-line setting Hangul calculates and narrows the letter spacing each target line needs
- (When to use) Use it only in a job where the user chose shorten the wording or ratio and letter spacing adjustment for line tidying and chose on for the one-line setting in step 1
- (Targets) The lines that run slightly over one line among the targets of line tidying. These are a paragraph or summary line where only 1-2 characters carry over to the next line, a table cell whose text runs slightly over the cell width (amounts, quantities, periods, names and so on), and a line that fits on one line in the rendered PNGs but keeps less margin at its end than the user chose in step 1
- (Wording of two lines) Wording that overflows by enough characters to fill two lines is left out of the targets. Use the means of the level chosen for line tidying on it or keep it on two lines. Wording with a large squeeze is displayed with overlapping glyphs
- (Priority) Use it first among the means of line tidying that fit a target line on one line. The means of the level chosen for line tidying are for lines without the one-line setting
- (Method) Write the `한 줄` item on the adjustment line before the target paragraph or table, typeset again, and check the line count and the glyph shapes in the rendered PNGs
- (Targets in a table) A table names its targets by column number, row number and attached row name. Name the columns whose cells hold one value each (amounts, quantities and so on) or the rows to fit on one line, and leave out cells read over several lines, such as descriptive cells. With both columns and rows in one item, it applies only to the cells of those columns that lie in those rows, which serves to leave out header cells meant to stay on several lines and name only the body cells. The notation is in the Adjustment lines section of references/manuscript.md
- (Attached rows) Name the unit row, source rows and ※ note rows. A source row, whose original wording stays, is the typical target, and a long note row read over several lines is left out. HWPX fits each line of the row on one line, and DOCX writes for the whole row the ratio that fits its longest line on one line
- (Whole table) A `한 줄` item with no target applies to every cell and attached row of the table, so use it for a table whose cells and rows all fit on one line
- (Squeeze) Hangul sets no lower limit on the squeeze of the one-line setting, so text that runs far over the line is displayed with overlapping glyphs. build estimates the glyph widths, calculates the squeeze of each target, and reports a target beyond the notice threshold in a `WARN: [one line]` line
    - (Notice threshold) An estimated letter spacing below -10% in HWPX and an estimated ratio below 90% in DOCX (ONE_LINE_WARN_SPACING and ONE_LINE_WARN_RATIO in scripts/config.py). The estimates go by the NanumGothic glyph widths and can differ from the actual squeeze in Hangul and Word
- (Review) Check every paragraph, cell and attached row it was applied to in the rendered PNGs, starting with the targets of the `WARN:` lines. Classify a place where glyphs overlap or look clearly narrower than the text around them as an unnatural squeeze. Render again with a higher `--dpi` value of render for a place that is hard to judge
- (Replacing an unnatural squeeze) Delete the `한 줄` item of the adjustment line and switch to the means of the level chosen for line tidying. A table can also use a column width change
- (Row height) A cell with the one-line setting takes its minimum row height from the number of lines divided by line breaks
- (Storage by format) HWPX stores it as the one-line setting of the paragraph shape and of the cell, so Hangul fits the text again after the wording is edited. DOCX stores the ratio that build calculates in the character formatting (DOCX mapping rules section)
- (Renderers) The rendered PNGs of a review renderer that does not show the one-line setting show the target line wrapped. Check whether a renderer shows it with the judgment method of references/renderers.md

Line spacing adjustment

- (Targets) A page where only 1-2 lines carry over to the next page, facing pages whose fill does not match, a table that reads better on one page, and so on
- (Method) Put an adjustment line before the paragraph range of the target page, a particular paragraph or a table, typeset again, and check the page layout in the rendered PNGs
- (Values) Stay conservative, at a level where the line spacing does not look different from the pages around it. Try small values first and stop at the smallest value that solves the page layout
- (Purpose) A way to match the page fill without cutting content. The page fill criteria are in the Page fill section

Figure size adjustment

- (Targets) A figure whose size the user asked to change and a figure on a page with a confirmed page fill defect. Every other figure keeps the base size of Figure layout
- (Method) Put the `그림 크기` (figure size) item on the adjustment line right before the target figure and typeset again
- (Values) For a figure whose size the user asked to change, enter the value that gives the size asked for. For the page fill, try small values first within 10%p and stop at the smallest value that solves the defect. Widen up to 20%p only for a page that 10%p does not solve
- (Upper limit of enlargement) The size at which the figure fits the body width. build limits a value beyond it to this size and reports it in an `INFO: [figure size]` line
- (Render check) Each time you typeset again, open every adjusted figure in the rendered PNGs and check that it looks natural. The targets are the figures in the `INFO: [figure size]` lines of build
    - (Figure) Whether the text inside the figure reads at or above the font size of the source row, whether lines and outlines are sharp, and so on
    - (Page that holds the figure) Whether the figure size is in balance with the text before and after it, whether the figure, source rows and caption sit on the same page, and so on
    - (Other pages of the document) Whether the size goes well with the other figures of the document, whether the pages that follow have no new page fill defect, and so on
- (Unnatural figures) Lower the value, or delete the adjustment line and use another measure of the page fill, then check again. When a size the user asked for looks unnatural, tell the user what you found and present an alternative size
- (Base size of the whole document) The figure size values of scripts/config.py apply to every figure of the document. Change them only to change the base of the whole document

Cell fitting

- (Targets) A table that meets a page boundary. This includes a table that moved to the next page and left a large empty space at the bottom of the previous page, and a table divided at the page boundary. A summary box is not a target
- (Goal) A placement where the whole text of each cell sits on one page. The unit row and header rows sit on the same page as the first body row, and the source rows and ※ note rows sit on the same page as the last body row
- (Levels) Do only the level the user chose in step 1
    - (Off) Set no division for the tables. The default level
    - (Semi-automatic) Review the rendered PNGs for each target table and choose the means that meet the goal
    - (Fully automatic) Give every table the split by cell with `--cell-break`. Do the per-table adjustment only for a table with a page that holds only header rows with no body row, or only source rows
- (Order of semi-automatic) First give the target table the split by cell with a page boundary line, typeset again, and check in the rendered PNGs whether the goal is met. When the division is uneven, for example when a vertically merged cell leaves only the header rows on the previous page, only the source rows move to the next page, or only 1-2 rows remain on one side, adjust with the means below
    - (Change the division) Change the value of the page boundary line to no split or to the split
    - (Table line spacing) Adjust the line spacing of the table with an adjustment line before it, changing the row heights so that the whole table or the merged range fits on one page
    - (Change the placement) Change the position of the table or the arrangement of the paragraphs around it with the means of the Page fill section
- (Line spacing in semi-automatic) Use the line spacing adjustment on a target table whether or not the line spacing adjustment is on. The values follow the value criteria of the line spacing adjustment
- (Placement of header rows and source rows) When a table divided at a page boundary has a page that holds only header rows with no body row, or only source rows, adjust it with the means of semi-automatic at every level. This includes a table divided without cell fitting, such as a long table (engine). Check HWPX in the `WARN:` lines of render and the rendered PNGs, and DOCX in the rendered PNGs
- (Margin at the page bottom) A table fitted on one page by line spacing keeps a margin of 1 line or more at the bottom of the page in the rendered PNGs, because the review renderers may place lines differently from Hangul and Word
- (Check) After an adjustment, typeset again and check the goal and the page fill in the rendered PNGs

## Review items

- Check that the level symbols are printed and that each level steps in by its indent. ※ is a note on the previous item, so it is left out of the indent step check
- Cross-check the presence of statements under □ with the lint results
- Check that tables are centered, column alignment is consistent, header shading and the unit and source row positions are right, and label column merges neither overlap nor leave gaps
- Check whether horizontal alignment differs by cell within the same column
- Check whether quantity columns of numbers and units (amounts, ratios, scores, etc.) are centered or left-aligned
- Check whether expressions that mix numbers with words for a condition, a point in time or an order (○○ points or more, year 4, stage 3, etc.) or formula columns are right-aligned
- Check whether columns of the same nature (periods, amounts, ratios, etc.) are aligned differently in different tables
- If automatic merging looks odd, switch to `--merge explicit` and merge only where needed with `^` and `<`. Whether a merge fits differs from table to table, so judge it in the free review
- A long-text cell wrapping to 2 lines and a line break in the middle of a word (for example `대한민` and `국` on different lines) are normal placement and do not count as defects. They are not a reason to add a column width line either
- Check whether the table, caption, and source row are separated across a page boundary. A whole table moved to the next page is normal
- For a table divided at a page boundary, check for a page that holds only header rows with no body row and a page that holds only source rows. For HWPX, also check the `WARN:` lines of render (Typesetting adjustment section)
- Check for a page that ends with only headings or □ lines while the content below starts on the next page. For HWPX, find the positions in the `INFO:` lines and `WARN:` lines of render and handle them by the criteria of the Page fill section. In a document with keep with next turned off, page-end headings are adjustment targets in both formats
- For a source row, check that lines after a line break and wrapped lines align with the start of the first source. When the source row is tall next to its table or figure, or a joined source row wraps over several lines and is hard to read, change the arrangement (Attached lines section of references/manuscript.md)
- In a document with summary boxes, check the fill, the top and bottom rules, the ◇ bullets, and where the second line of a wrapped summary line starts. For a box with a box title, check that the title is centered and that a gap separates the box from the elements around it. Compare the number and position of the boxes with the unit, placement scope and position set in step 1
    - Check that a top box is on the same page as its heading and a bottom box on the same page as the last statement of its target. Where only the box is on another page, adjust with the means of the Page fill section, and in a job with the line spacing adjustment also use a line spacing adjustment on the summary lines
    - Compare in the manuscript whether the facts and figures of the summary lines match the target body and whether the number of lines matches the number set in step 1
- Check the page fill of two facing pages (Page fill section)
- For paragraphs and tables with line tidying or a line spacing adjustment, check that the glyph width and line spacing do not look different from the surrounding text and that the line end keeps the margin the user chose in step 1 (Typesetting adjustment section)
- For paragraphs, cells and attached rows with the one-line setting, check that the text fits on one line and that the glyphs do not overlap or look clearly narrower than the text around them (Typesetting adjustment section)
- For a document with footnote spacing, check the space after the footnote number and the start of the second line (Footnote spacing in the Object placement section)
- For a document with widow and orphan control, check that the blank lines at the bottom of a page are where lines of a paragraph were moved. For HWPX, find the positions in the `INFO:` lines of render (Page fill section)
- In a document with cell fitting, check the tables that meet a page boundary for a cell split across two pages (Typesetting adjustment section)
- Differences in how renderers show numbers computed by automatic numbering and fields (caption numbers, page numbers) do not count as defects. Check the numbers in the XML's automatic numbers and fields
- Check figure size and caption position, and look for clipped or overlapping text. Check by Figure size adjustment in the Typesetting adjustment section that a figure whose size an adjustment line changed looks natural
- Check that all four sides of each figure are visible. When the right side is cut, compare the picture width with the inner cell width (the cell width minus the left and right cell margins) in the XML
- For a document with source footnote merging, check that the number at each repeated citation position equals the first footnote number and that the bullet of that paragraph has the same size as in other paragraphs
- For a document with the same-page footnote cleanup, check the footnote area of each page PNG for footnotes with the same text left on one page. Keep a remaining footnote that is outside the page reading (a citation in the middle of a paragraph that spans two pages, or a footnote whose text the renderer carries over to the next page). For any other duplicate, read the reason on the `INFO: [same-page footnote cleanup]` line of the build output
- If a TOC was inserted, confirm that the numbers of TOC entries and bookmarks in the build output match the scope, and check the entries, dotted leaders, and the alignment of the page-number positions on the TOC page PNG. The TOC page number `?` in an HWPX render is the placeholder and does not count as a defect. The TOC page numbers in a DOCX render are the values LibreOffice calculates
- For a document with renderer page numbers, confirm that the number of renderer page numbers in the build output equals the number of TOC entries, and compare the TOC page numbers with the order of the body pages on the page PNGs of the renderer that calculated them (what to compare is in step 4 of SKILL.md). `check document.docx` prints 0 TOC page references for such a document
- For a document with binding page alignment, check in the order of the page PNGs that the first pages of the cover, TOC, body, and chapters that start a new page are odd pages, and that the blank pages between them carry no page header or page number. Blank pages are outside the page fill check
- For DOCX, confirm in the structure summary of `check document.docx` that the counts of tables, figures, footnotes, and TOC page references match the manuscript. The table count includes summary boxes and the one-column tables that hold figures. The footnote count includes footnotes moved from source lines and leaves out citations merged by source footnote merging and footnotes left out by the same-page footnote cleanup. The figure count is the number of image files in the document (one for the same file). The paragraph count is a reference value that includes cover, TOC, caption, and spacing paragraphs
- Decide whether a difference found in the page PNGs is a defect with the judgment method in references/renderers.md
- After the item checks, set the list aside and do one free review. Fix at your discretion anything that would look odd to a practitioner receiving the document for the first time, even if no rule covers it
    - (Design and alignment) Left alignment lines between levels, the balance of table and figure widths against the body width, the alignment lines of captions, unit lines, and source lines, consistent spacing, and the distribution of visual weight on a page
    - (Character formatting) The hierarchy of fonts and sizes by level, the consistency of bold and color, uniform fonts inside and outside tables, and leftover unintended formatting
    - (Fix order) If the cause is the manuscript, fix the manuscript. If it is a rule, fix config.py or form.py. Change the typesetting code last. If 3 or more defects of the same kind appear, fix the rule to resolve them all at once
    - (Report) State discretionary fixes in one line of the final report

## Rationale for the rules

- (Symbol levels) Article 2(1) of the Enforcement Rule of the Regulation on the Operation and Innovation of Administrative Affairs (행정업무의 운영 및 혁신에 관한 규정 시행규칙) says items in official documents are marked in the order 1., 가., 1), 가) and may be marked with special symbols such as □, ○, -, ㆍ when needed. The forms use these symbol levels as the report body levels
- (Symbol characters) The level symbols are □ (U+25A1), ○ (U+25CB), - (U+002D), ㆍ (U+318D), and ※ (U+203B). Every weight file of NanumGothic (NAVER and Google releases) and NanumBarunGothic has outlines for them, so the symbols appear whatever the font, weight, or release. □, ○, ㆍ, and ※ share one width within each font (0.94 of the font size in NanumGothic, 0.89 in NanumBarunGothic), so the text start line after the bullet stays the same across levels
- (Cell bullet symbol) Next to 10pt cell text, ○ (diameter 0.75 of the font size) looks large, so cell bullets use ◦ (U+25E6) with a diameter of 0.53. Its advance width equals that of ○, so the text start line stays the same
- (Summary box as a table) A table cell fill shows more consistently across renderers than paragraph shading, and the box moves as one object in Hangul and Word. The 0.4mm top and bottom rules and the pale fill set the box apart from body tables, which use 0.15mm lines and the header background `#D9D9D9`
- (Summary box width) A box that fills the whole body width puts its edges on the body margin lines. The table width cap leaves room on both sides of the box and lines its edges up with wide body tables
- (Summary line symbol) ◇ (U+25C7) has a glyph in the regular and bold files of NanumGothic (NAVER and Google releases) and NanumBarunGothic, as wide as □ and ○ within one font. It does not overlap the body level symbols, so it sets summary lines apart from the body levels
- (Directive lines for the summary box) ◇ is a common item symbol in Korean official documents, so as manuscript notation it would turn the ◇ lines of text the user provides into summary boxes. A directive line in the form `(token: value)` does not appear in text the user provides, and it is the form the unit line, the column width line and the adjustment line use
- (Box title) The whole-document box at the top of a chapter document sits before the heading of chapter 1, with no heading line that says what the box summarizes. A whole-document box at the bottom sits after the body of the last section and can read as the summary of that section. The title above the box marks it as the summary of the whole document
- (NanumGothic and NanumBarunGothic) Chosen so that Hanja in reports with many Hanja do not print as blanks or in another font. The NAVER releases of both fonts have outlines for all 4,620 KS X 1001 Hanja and the 268 compatibility Hanja in every weight. NanumMyeongjo has no Hanja, and NanumSquare has the Hanja codes with empty glyphs, so neither is used. The flat headings use a different typeface to set them apart from the chapter headings
- (Nanum fonts) They are free fonts under the SIL Open Font License 1.1, so they can be installed without license fees in any Hangul or Word environment and documents open with the same appearance. Both NanumGothic and NanumBarunGothic are offered as safe fonts (안심글꼴) on 공유마당 (Gongu Madang) of the Korea Copyright Commission
- (Table width cap) Using the full available width makes the table's left side stick out past the text start line, so the cap is reduced by the level indent
- (Alignment per column) Deciding per cell splits the alignment within a column among number cells, descriptive cells, and short cells, so alignment is decided per column
- (Manuscript alignment markers) Column alignment follows the role the column plays in the table. Cells with the same number shape, such as year 2005 and amount 2,005, can play different roles. The manuscript author, who sees the whole table, sets the alignment with markers
- (Default alignment) In tables of reports written by people, most text columns other than bullet columns are centered. Left alignment appears mostly in descriptive text columns such as content and details. Text length cannot pick out these columns. Without a marker only bullet columns go left
- (Caption objects and automatic numbers) When a table is moved in Hangul, the caption follows and the number updates. The DOCX number fields serve the same purpose
- (Attached rows inside the table) The unit and source rows are transparent cells inside the table so that they move with the table during manual editing
- (Hanging indent and tab of source rows) Aligning the second line with spaces breaks when the font or the font size changes. Calculating the hanging indent from the style values and putting the first source at the same position with a tab keeps the alignment in any form
- (Adjustments written as changes) Writing the ratio, letter spacing and line spacing as absolute values would require the manuscript writer to know the base value of each style. Written as a change against the style value, a range gives its headings and body text the same degree of adjustment
- (Targets of the one-line setting) One table holds cells to fit on one line (amounts, quantities and so on) next to cells read over several lines (remarks, descriptions and so on). Applied to the whole table, it squeezes the text of the several-line cells onto one line until the glyphs overlap, so the targets are named by column number, row number and attached row name
- (Footnote hanging indent per number) The width of a footnote number differs with its number of digits. One hanging indent for every footnote puts the second line off its start position in a footnote whose number has a different number of digits
- (Outer table borders) The left and right outer borders are open to soften the boundary between the text and the table. If outer borders are needed, set EDGE_OPEN_SIDES to False
- (Code-generated forms) The references among styles, fonts, bullets, and outline numbering are created from one definition (form.py), which prevents missing references. If even one bullet definition reference is missing, Hangul omits the symbol, and checking the body text does not reveal such a gap
- (Manuscript parsing module) Manuscript parsing and the table and figure calculations live in one module, manuscript.py. The HWPX and DOCX typesetters use the same merge, alignment, and width calculations, so a rule change happens in one place
- (TOC bookmarks and page references) Page numbers written as text go wrong with every edit. As bookmarks and page references, Hangul and Word recalculate the real pages
- (DOCX language tag) With the Latin language set to ko-KR, LibreOffice breaks lines inside numbers such as `3,456,789`
- (No DOCX TOC field) With a TOC field that only had prefilled result text, updating the fields in Word reset every page number to 1. TOC entries are ordinary paragraphs and only the page number is a PAGEREF, so the typeset entries stay
