# Extra Features

- Features performed in addition to the basic procedure
    + The summary box is performed only in work where the user chose on in the kickoff questions
    + Emphasis typesetting is performed only in work where the user chose the emphasis sentence or emphasis cells in the kickoff questions
    + The TOC Page Number Method section applies only to work where the user chose renderer page numbers in the kickoff questions
    + Binding page alignment is performed only in work where the user chose on in the kickoff questions
    + Image generation and image collection are each performed only in work where the user chose to apply it in the kickoff questions. The Image Review and Insertion section applies to both features
    + The submission letter, table of contents static conversion, and memo insertion are performed only when the user asks for them and are not part of the kickoff questions
- Commands are called as in SKILL.md: `python3 <SKILL>/scripts/proposal.py command arguments`

## Summary Box

- A summary box is an Executive Summary that holds the key content of a chapter or section as summary lines, typeset as a pale shaded box. The reader grasps the conclusion and the gist of the grounds of that chapter or section from the summary box alone
- (When to apply) Write summary boxes in the manuscript only in work where the user chose on in the kickoff questions. The default is off. If the user asks for summary boxes during the work, ask only the settings below that the request leaves out
- (Settings) Ask the items below in the kickoff questions together with on or off. Apply the default to an item the user does not answer
    + (Unit) The range one summary box summarizes. Chapter (default), section, or another level the user names (subsection, Module and so on)
    + (Placement scope) Where summary boxes are placed. All (default, every chapter or section of the unit), model judgment (the model selects the chapters or sections that need a summary), or user selection (the user names the chapters or sections)
    + (Position) Top (default, right below the heading or band of the target) or bottom (after the last statement of the target)
    + (Volume note) With the on choice in the kickoff questions, state that summary boxes count toward the page count of the document. In an engagement whose RFP sets a volume cap, the body text volume decreases by the height of the boxes
- (Fixing the targets) Fix the list of chapters or sections that get a summary box at the stage that first presents the table of contents (step 2 structure finalization for the proposal and the pre-diagnosis report, step 1 planning design for the planning report)
    + (All) Every chapter or section of the unit in the table of contents is a target
    + (Model judgment) Select the chapters or sections that carry an argument or analysis results and run for several pages (proposal background, implementation strategy, environment analysis, current-state diagnosis, detailed work content and so on). Chapters or sections made of tables and set forms, such as track records, staffing, and schedules, have no argument to summarize and are left out of the selection. Present the selected list in the same turn as the table of contents and get the user's approval
    + (User selection) Ask for the target chapters or sections in the turn that presents the table of contents. If the user already named the targets in the kickoff questions, match them against the chapter or section names of the table of contents and apply them
- (Record) Record on or off, the unit, the placement scope, the position, and the fixed target list in the design file. For the proposal, the writing rules row of basic project conditions in 00_제안전략서.md. For the pre-diagnosis report, the basic report information table of 00_진단서.md. For the planning report, the basic information table of 00_기획설계.md. This record keeps the placement after a session handover
- (Manuscript notation) Write summary lines as directive lines in the form `(요약 상자: 요약 문장)` (the summary sentence after the colon), one sentence per line on consecutive lines. Consecutive directive lines are typeset as one box
    + (Top) Write them right below the heading line (`# chapter title`, `## section title` and so on) or band line of the target. In a chapter where a section heading comes right below the chapter heading, write them between the two headings
    + (Bottom) Write them after the last element of the target (a statement, table, figure, source line and so on) and before the next heading or band
    + (A chapter spanning several files) For top, write them in the first manuscript file, which holds the chapter heading. For bottom, write them at the end of the last manuscript file of that chapter
- (Directive line form) A directive line has no bullet, starts with the opening parenthesis and ends with the closing parenthesis. Write parentheses inside the summary sentence as they are
    + build adds the ◇ bullet inside the box, so write the summary sentence alone, without a symbol
    + A line that starts with ◇ is typeset as a ❍ statement. ◇ is a common item symbol in RFPs and official documents, so the manuscript notation of a summary line is the directive line
- (Typeset result) A summary box is a one-row, one-cell table of the same width as a band. The fill is a pale theme color (pale blue for navy, pale gray for mono), and the rules are on the top and bottom only. The summary lines use the summary style with a ◇ bullet and bold text. Summary boxes are left out of the table of contents
    + Emphasis and script notation in a summary line are typeset as plain characters, and footnote citations are left out of typesetting. When a summary line has a footnote citation, build reports it with a `[summary box footnote]` LINT line
    + In a client form without the summary style, the summary lines are typeset in bold with the ❍ claim style, with ◇ typed as body text
- (Line tidying and line spacing adjustment) Summary lines are targets of line tidying and the line spacing adjustment. Apply the line tidying level and the line spacing adjustment choice the user made in the kickoff questions as for the body text. The definitions and means are in the Typesetting section of SKILL.md
    + (Adjustment lines) One summary line is one element for a typesetting adjustment line. A single line applies to the one summary line right after it, and a range from a start line to an end line applies to every summary line in the range. Consecutive summary lines are typeset as one box even with adjustment lines between them
    + (Line tidying margin) Apply the same margin in characters to a summary line as to a paragraph. A summary line runs the full width of the box, so one line holds more characters than a table cell
    + (Targets of the line spacing adjustment) A page where the box or 1-2 lines after the box carry over to the next page can also be settled with the line spacing adjustment of the summary lines
    + (Cell fitting) Summary boxes are left out of cell fitting. A box is a one-row table, so 한/글 and Word place the whole box on one page
- (Composing the summary lines) One summary box has three lines by default. If the user sets the number of lines, apply that number
    + Compose the three lines in the stage order of one framework that fits the nature of the target chapter or section. Apply SCR when the conclusion of the target answers what the current state and the challenge are, and WWH when it answers which measures will be carried out and how
    + (SCR) Short for situation, complication, resolution. Apply it to a chapter or section that analyzes or diagnoses the current state, the environment, or a problem (proposal background and necessity, environment analysis, current-state diagnosis, performance analysis and so on). The first line is the current state the reader agrees with (S), the second line is the change or gap that alters that state (C), and the third line is the conclusion or implication that responds to the change or gap (R)
    + (WWH) Apply it to a chapter or section that proposes and plans a project or activity (implementation strategy, work plan, action plan, management plan and so on). The first line is why the work is needed (WHY), the second line is the measures to carry out and their scope (WHAT), and the third line is the method and steps (HOW)
    + Keep the stage order of the applied framework even when the number of lines the user set is not three. Write a one-line summary as one sentence of conclusion that corresponds to the R of SCR or the WHAT of WWH
    + The framework names and stage names (SCR, WWH, S, C, R, WHY, WHAT, HOW) are design language (Terms section of SKILL.md), so write them only in the design files and write only the content in the summary lines
- (Writing standards) Apply the Sentence Discipline, Reader-Perspective Writing, and Self-Contained Writing sections of SKILL.md to summary lines as to the body text
    + (Grounded in the body text) Write the facts, figures, and judgments of a summary line from content that is in the target body text. Give figures with the same values and units as the body text. The reader cannot find the grounds in the body text for content that appears only in a summary line
    + (Synthesis) Write a summary line as a sentence that synthesizes several points of the target body text. Rewrite a line that copies a □ heading or a section heading into a synthesized sentence
    + (Subject) The subject of a summary line is what the body text deals with (the market, the agency, the project, the work and so on). Turn a sentence whose subject is the document or the section (such as `이 절에서는 도입 수준을 확인하였음`) into a statement of the content that was confirmed
    + (Form) One summary line is one sentence with a nominal ending. Its length is up to two lines when typeset (up to 76 characters including spaces). Put the source on the evidence paragraph of the target body text and write summary lines without footnotes
- (When to write) Write the summary lines after the body text of the target chapter or section is complete. A summary written before the body text is likely to disagree with it
    + For the proposal, write them right after all the manuscript files of the target chapter or section are complete in steps 3 and 4. For the pre-diagnosis report and the planning report, write them the same way in the manuscript writing step
    + Write every summary box of the target list before the first `check all` run
    + When the target body text is revised after its summary box is written, compare the summary lines with the body text again and update them
- (Checks) `check volume` warns about a summary box of more than three lines and a summary line of more than 76 characters. `check tone` also checks summary lines
    + In the in-depth review (the check step of each type for the pre-diagnosis report and the planning report), compare each summary box with its target body text. Check that every chapter or section of the target list has a box at the set position, that the facts and figures of the summary lines match the body text, that the order of the lines follows the stage order of the applied framework, and that the number of lines matches the setting
    + In the render review, check the fill of the box, the top and bottom rules, the ◇ bullets, and the start position of the second line of a summary line that wraps to two lines. Check that a top box sits on the same page as the heading or band and that a bottom box sits on the same page as the last statement of the target. In a document with divider pages, the normal position of the top box of a chapter is the start of the page after the divider. Handle a box left alone on another page with the line spacing adjustment in work where it is on, and otherwise with the Discretionary Adjustment of Defects Outside the Rules in the Render Review section of SKILL.md
    + State the number of summary boxes and the chapters or sections that hold them in one line of the final report

## Emphasis Typesetting

- Emphasis typesetting is an extra feature that adds emphasis formats outside the basic typesetting to hero elements (Hero Elements section of SKILL.md). Its items are the emphasis sentence and emphasis cells
- (Application condition) Write only the items the user chose in the kickoff questions into the manuscript. The default is off. The basic typesetting uses bold text and fills in fixed places such as table headers and bands, and builds hero elements with placement and table width. If the user asks for it during the work, apply the items asked for
- (Targets) The sentences and diagram-like tables set as hero elements in the storyline confirmation step. The emphasis sentence is used for a hero element in sentence form, and emphasis cells are used for a hero element in diagram-like table form. Write the items to use in the typesetting means column of the hero element table and get user approval in the same turn as the storyline
- (Volume note) With the emphasis sentence choice in the kickoff questions, state that emphasis sentence boxes count toward the page count of the document
- (Record) Record the chosen items in the design file. For the proposal, the writing rules row of basic project conditions in 00_제안전략서.md. For the pre-diagnosis report, the basic report information table of 00_진단서.md. For the planning report, the basic information table of 00_기획설계.md
- (Restraint) The more bold text and fills there are, the weaker the emphasis and the lower the uniformity of document formats. Use emphasis typesetting only on hero elements and typeset the other sentences and tables in the default format
- An emphasis sentence is a standalone element that typesets the one conclusion sentence set as a hero element with the dedicated symbol ▷▷▷ in a pale gray box with bold text. Write it in the manuscript as the directive line `(강조 문장: sentence)`
    + (Nature) A box in the same form as the summary box. A summary box summarizes a whole chapter or section, and an emphasis sentence holds the one conclusion sentence of its place. It does not replace tier lines (□, ❍, hyphens and so on); the body is written in the existing tiers as usual
    + (Position) Right under the section heading or □ judgment statement that deals with the conclusion. One directive line makes one box
    + (Relation to the body) The emphasis sentence holds the conclusion of its place, and the □ judgment statements and ❍ claims below it state the grounds of the conclusion. Write the facts, figures, and judgments of the emphasis sentence from content in the body of the same section. Footnote citations are left out of the box, so write sources in the grounds lines of the body
    + (Writing standards) One sentence with a noun ending. The length is within two typeset lines (within 70 characters including spaces). The Sentence Discipline, Reader-Perspective Writing, and Self-Contained Writing sections of SKILL.md apply as in the body
    + (Dedicated symbol) ▷▷▷, three ▷ written together, overlaps neither the existing tier symbols (□, ○, -, ·, ※) nor the ◇ of the summary box. The symbol value is EMPHASIS_MARK in the settings of proposal.py
    + (Typesetting of the symbol) The symbol is written as body text at the head of the sentence, and a tab after the symbol with a hanging indent starts the sentence of the first line and the second line at the same position. The bullet feature of 한/글 takes one character
    + (Fill) A summary box has a theme color fill with lines above and below, and an emphasis sentence has a gray fill without lines. The fill value is EMPHASIS_FILL in hwpx_report.py, the same as emphasis cells
    + (Client templates) In a client template without the emphasis style, the sentence is typeset in bold in the ❍ claim style and the symbol is written the same way
    + (Count) Use an emphasis sentence only on a sentence set as a hero element. When a document has more than three, build prints the count in a `LINT: [Emphasis sentence]` line. Compare that count with the number of sentences in the hero element table
- Emphasis cells are the cells of the one column or row that holds the conclusion in a diagram-like table set as a hero element, typeset with a pale gray fill and bold text. Write the directive line `(강조: 열 N)` (column) or `(강조: 행 N)` (row) between the caption and the table in the manuscript
    + (Numbering) N starts at 1. Count columns from the left column of the table and rows from the first body row after the header rows. One directive line per table
    + (Typeset result) The body cells of the given column or row are typeset with a pale gray fill and bold text. The fill value is EMPHASIS_FILL in hwpx_report.py
    + (Target tables) Use them in a diagram-like table whose emphasis target is clear, such as a recommended option column or a total row. Typeset the other tables in the default format
- (Checks) build prints a `LINT: [Emphasis sentence]` line for each emphasis sentence and a `LINT: [Emphasis cells]` line for each table with emphasis cells. Compare the printed sentences and tables with the hero element table. An emphasis cell value that cannot be applied is reported by a `LINT: [Emphasis value]` line
    + In the render review, for an emphasis sentence check the fill of the box, the ▷▷▷ symbol, the start position of the second line, and that the box and the body below it sit on the same page. For emphasis cells check that the emphasized column or row matches the conclusion written in the hero element table
    + In the final report, state the number and places of the emphasis sentences and emphasis cells applied in one line
## TOC Page Number Method

- The TOC page number method is how the page numbers of the table of contents are recorded. bookmark (default) attaches a bookmark to every listed item and records each page number as a page reference field (SKILL.md Typesetting section). Renderer page numbers records, as plain text without bookmarks and page reference fields, the page numbers calculated from a renderer's page layout
- (When it applies) Only when the user chose renderer page numbers in the kickoff questions of work that inserts both a table of contents and page numbers. If the user asks for it during the work, give the renderer choice and the two notices below at that point
- (Renderer choice) Renderer page numbers (rhwp) applies to hwpx. Renderer page numbers (LibreOffice) applies to hwpx (H2Orestart extension) and docx
    + A docx is calculated with LibreOffice whichever renderer is chosen
    + Work that delivers both formats calculates each format separately, so the TOC page numbers of the hwpx and the docx can differ
- (Renderer dependence notice) The page numbers follow the renderer's page layout at typesetting time, so they can differ from the real pages in 한/글 or Word
- (Update notice) 한/글 and Word do not recalculate these page numbers. Page numbers after later edits are recalculated by editing the manuscript and building again
- (When to give the notices) Give the two notices with the renderer page number choices of the kickoff questions and in the final report. If the user's request already asks for renderer page numbers and the question is skipped, put them in the reply of the kickoff question turn
- (Record) Record the chosen method and renderer in the design file. For the proposal, the writing rules row of basic project conditions in 00_제안전략서.md. For the pre-diagnosis report, the basic report information table of 00_진단서.md. For the planning report, the basic information table of 00_기획설계.md
- (build option) Set `--toc-pages rhwp` or `--toc-pages soffice`, together with `--toc` and `--page-number`, on every build. The default bookmark is the bookmark method
- (Typesetting order) build typesets once with the bookmark method, reads from that document the pages of the listed items, and typesets again with the page numbers
    + A page number counts the first page of the body section as 1. A divider page hides its page number and still counts as a page
    + The table of contents sits in a section apart from the body, so the page number text does not change the body page layout
    + With the same-page footnote cleanup, the cleanup targets are set first and the pages are read after that
- (Means of reading pages) The page of each item and the page count before the body are read with the means below, by format and renderer
    + (hwpx with rhwp) Reads from the rhwp page layout output the first page of the item of the paragraph that holds the bookmark. A heading paragraph uses line items, a bookmark inside a table or band uses object items. The page count before the body is the number of pages in the first section (cover and table of contents)
    + (hwpx with LibreOffice) H2Orestart does not carry hwpx bookmarks into the PDF, so a lookup copy gets 1pt marker text at each bookmark and the pages of the markers are read from the PDF text. The page count before the body is the page of the base marker in the last paragraph with text of the front section (cover and table of contents). When binding page alignment puts a blank page at the end of the front section, the base marker goes into that blank page paragraph
    + (Where marker text goes) Marker text goes at the end of a paragraph that has text. For a table whose bookmark paragraph has no text, it goes into the first paragraph with text in row order (the next cell of the first row for a table with an empty first cell, the source row for a figure). Text added to a paragraph without text changes the line height and so the page layout. An item whose table has no text at all (a figure without a source row, for example) counts as an entry without a page
    + (docx with LibreOffice) A lookup copy renames the bookmarks to names made of letters and digits only, and the pages of the bookmarks that LibreOffice exports as PDF destinations are read. The page count before the body is the page of the base bookmark in the end paragraph of the front section (the section break paragraph just before the first body section, which restarts page numbering). With binding page alignment the body starts on an odd page, so one blank page is added when the front section ends on an odd page
- (Lookup failure) If the pages cannot be read, or even one entry has no page, build reports the format and the reason on an `INFO: [TOC page number method]` line and typesets the whole document of that format with the bookmark method
    + When the reason is a missing lookup means, obtain the means as described under Obtaining the renderer below and build again
    + If the means cannot be obtained, or an entry has no page, go on with the bookmark method. Apply the bookmark notice of the SKILL.md Typesetting section and put this fact and its reason in the final report
- (Obtaining the renderer) If the renderer the user chose differs from the one obtained at the start, obtain it as described in the SKILL.md Preparation section right after the answers arrive
    + The hwpx with rhwp route needs an rhwp with the page layout output. build uses the rhwp found at the automatic search locations of render
    + The hwpx with LibreOffice route needs LibreOffice, the H2Orestart extension, and pdftotext of poppler
    + The docx route needs LibreOffice and pdfinfo of poppler
    + The command and option names the script passes are the values RHWP_PAGES_COMMAND, PDF_TEXT_COMMAND, SOFFICE_PDF_EXPORT_DESTS, and PDF_DESTS_COMMAND in hwpx_report.py. They are the names at the time the script was written, so when the installed version reports a missing lookup means, find the command and option with the same function and replace the values (replacing the call names of external tools is within the call-site edits of the SKILL.md Preparation section)
- (Checking the build output) On the `TOC entries, ... renderer page numbers (format, renderer)` line of the build log, check that the count matches the number of items in the scope and that the renderer matches the user's choice
- (Review comparison) In the render review, render with the renderer that calculated the numbers and compare the page numbers on the TOC page PNGs with the order of the body page PNGs (the first page of the body section is 1)
    + Compare the first entry of each chapter and the first and last entries of the list of tables and the list of figures
    + In a document with divider pages, the page number of a chapter entry is the position of its divider page
    + An hwpx with renderer page numbers shows the TOC page numbers as digits in review renders and their PDFs
    + When the manuscript is edited and built again, build recalculates the page numbers
- (Table of contents static conversion) A document with renderer page numbers has no bookmarks and page references, so static conversion has no targets
- (Final report) State the renderer that calculated the page numbers, the renderer dependence notice, and the update notice. Add that page numbers after later edits are recalculated by building again. If a format was typeset with the bookmark method, state the format, this fact, and the reason build reported

## Binding Page Alignment

- Binding page alignment is the page layout for double-sided printing and binding. The cover, submission letter, table of contents, body, divider pages, and chapters that start a new page start on odd pages, and the even pages between them are blank pages without a header, footer, or page number. In a bound document an odd page sits on the right side of a spread
- (When to apply) Apply it only in work where the user chose on in the kickoff questions. The default is off. If the user asks for it during the work, give the two notices below at that point
    + (Length notice) The total page count grows by the number of blank pages. For work whose RFP sets a page limit, check in the RFP writing rules whether blank pages count toward the limit, and ask the user when the rules do not say
    + (Renderer dependence notice) The blank page positions in hwpx follow the rhwp page layout at typesetting time, so where 한/글 lays out pages differently the user adds or deletes blank pages in 한/글
- (Record) Record on or off in the design file. For the proposal, the writing rules row of basic project conditions in 00_제안전략서.md. For the pre-diagnosis report, the basic report information table of 00_진단서.md. For the planning report, the basic information table of 00_기획설계.md
- (build option) In work where the user chose on, set `--binding` on every build. The page break is chapter (default) or section. build stops with an ERROR when it is set with `--page-break none`
- (Page layout) The units of the document come in the order below and each unit starts on an odd page
    + (Front matter) The cover, the submission letter, and the table of contents, in this order. The list of tables and the list of figures continue on new pages after the table of contents
    + (Body) The first page of the body section. Page numbers count this page as 1
    + (Document with divider pages) For each chapter, the divider page is an odd page, the even page after it is blank, and the chapter body starts on the next odd page
    + (Document without divider pages) The chapter band sits on an odd page. When the previous chapter ends on an odd page, the even page after it is blank
    + (Page numbers) A blank page shows no page number and counts as a page. The odd page numbers of the body sit on the right side of the bound document
- (Blank pages in hwpx) One page-break paragraph with the header, footer, and page number hidden takes one blank page
    + (After a divider page) A divider is one page, so build inserts the blank page without a page layout lookup
    + (Other places) build typesets once without blank pages, reads the first page of each unit from the rhwp page layout, puts a blank page before every unit that starts on an even page, and typesets again
    + (Lookup failure) When the rhwp page layout cannot be read, build says so on an `INFO: [binding page alignment]` line and inserts only the blank pages after the one-page units (cover, submission letter, divider pages). Obtain an rhwp with the page layout output as the Preparation section of SKILL.md describes and build again. If it cannot be obtained, put that and the reason in the final report
- (Blank pages in docx) The submission letter, table of contents, body, divider pages, and chapter bodies start with odd-page section breaks. Word inserts a blank page where the previous section ends on an odd page
    + The blank pages appear when Word prints and saves as PDF, and the editing view does not show them
    + The header and footer are defined on the first body section and later sections inherit them. A divider section leaves the header and footer of its first page empty
    + `render` includes the blank pages of a docx in the PDF and PNGs
- (Checking the build output) On the `Binding page alignment (hwpx):` line, check the number of blank pages inserted and the odd-page start result. On the `Binding page alignment (docx):` line, check the number of odd-page section breaks
    + A `WARN: [binding page alignment]` line names the units that sit on even pages in the document with the blank pages inserted. The unit names are letter (submission letter), toc (table of contents), body (body), and chapterN (chapter N). Check the first page of those units in the rendered PNGs, fix the cause (such as a submission letter that runs past one page), and build again
- (Order with other features) When same-page footnote cleanup and the TOC page number method are set together, build settles same-page footnote cleanup, binding page alignment, and TOC page numbers in this order. Renderer page numbers are calculated with the blank pages counted
- (Manuscript edits) Every build places the blank pages anew. After the manuscript is edited, build again to update the blank page positions
- (Review) In the page order of the rendered PNGs, check that the first pages of the cover, submission letter, table of contents, body, divider pages, and chapter bodies are odd pages. Check that the blank pages carry no header or page number
    + Blank pages are outside the page fill judgment and the strict page fill strength judgment. Page fill of two facing pages applies to two pages that are not blank
    + A part build (`--part`) leaves out binding page alignment, so in a document reviewed by part, check it in the last full render
- (Final report) State the number of blank pages inserted in hwpx or the number of odd-page section breaks in docx, the renderer dependence notice, and that the blank pages of docx appear when Word prints and saves as PDF

## Image Generation

- Image generation is the extra feature that makes new figures (diagrams, charts, illustrations, and so on) that carry the message of the body text and inserts them in the manuscripts
- (Condition) Perform it only in work where the user chose on in the kickoff questions. The default is off. In work with it off, build figures from the images secured in the way chosen in the image extraction and collection item of the kickoff questions. When the user asks for it during the work, ask at that point only the setting items below that the request leaves out
- (Setting items) Ask the production location, diagram style, diffusion model images, diffusion model range, and image color at once as choices in the same question set as on or off. Take the values that the user enters, such as the name of a means, the name of a generation route, and color values, in the same question set. Apply the default choice to an item the user leaves unanswered, and ask once more only for the entered values that the answer leaves out, all together
    + (Volume note) With the on choice of the kickoff questions, state that figures count toward the page count of the document. In an engagement whose RFP caps the volume, the body text shrinks by the height of the figures
- (Production location) Subagent delegation (default, recommended) or main session production (not recommended). A subagent is a separate execution unit that does not share the current conversation history and reads and writes the files of the working folder (the subagent feature of the execution environment, a separate session that shares the working folder, and so on)
    + (Note for delegation) Give the reason for the recommendation with the delegation choice of the kickoff questions. The records of drawing code, rendering, and redrawing stay in the separate execution unit, so the context of the main session stays on the manuscripts and typesetting
    + (Note for main session production) Give the reason it is not recommended with the main session production choice of the kickoff questions. The records of image production take up the context of the main session, so the quality of text, figures, and typesetting can drop together
    + (Checking the means) Check the delegation means before asking and reflect it in the choices (the kickoff question list of the Procedure section of SKILL.md). When the delegation means becomes unusable during the work, tell the user and proceed with main session production or off, whichever the user chooses
- (Production means) Figures are made by two means, code drawing and a diffusion model. The diagram style sets the look of code drawing, and the diffusion model images item sets whether and how a diffusion model is used. The two items are chosen separately, and one document can use both means. Treat an answer that turns both items off as image generation off
- (Diagram style) The look of diagrams and charts drawn with code. Choose one of flat (default), dimensional, user-designated means, and off. It fits figures that carry information that must be exact, such as terms, values, and relations
    + (Flat) Flat diagrams and charts built from solid fills and simple geometric shapes. The production standards are in references/image-flat.md
    + (Dimensional) Diagrams that show depth with wide color areas, overlapping shapes, soft shadows, and 3D shapes. The production standards are in references/image-dimensional.md
    + (User-designated means) Figures made in the style of a production means that the user names (a drawing skill or tool installed in the execution environment, and so on). Take the name of the means from the answer to the kickoff questions
    + (Off) Makes only diffusion model images, without code drawing
- (Reading the style files) image-flat.md and image-dimensional.md are files read by the execution unit that makes images in that style
    + (Delegated work) The main session leaves both files unread and writes the path of the one file of the chosen style in the brief
    + (Main session production) The main session reads the one file of the chosen style right before making the first image
    + (Reason) The style standards are needed only for production. An execution unit that reads the standards of both styles can mix the looks of the figures
- (Diffusion model images) Photo-like or illustration-like images drawn by an image generation model. Choose one of off (default), placeholder, and external route generation. They fit example images that show a concept or a mood
    + (Placeholder) Insert a placeholder figure at the figure position and provide the generation prompt. The user generates the image with the prompt and replaces the placeholder figure
    + (External route generation) Generate the image by entering the prompt into the generation route that the user names (an image generation skill of the execution environment, an MCP tool, an API, and so on). Take the name of the route and the cap on regeneration attempts from the answer to the kickoff questions. The default cap is three attempts per image
    + (Note for the external route) With the external route generation choice, state the call cost of the external service and that the prompt is sent outside
- (Diffusion model range) The range of content put in diffusion model images. It applies when the user chose placeholder or external route generation. Illustrations without text (default) or text and diagrams included
    + (Illustrations without text) Shows scenes, objects, and moods without text or values
    + (Text and diagrams included) A choice for work that uses a high-performance image generation model that draws Korean text and diagrams accurately. Specify the text to show in the figure and the composition of the diagram in the prompt, and compare every character of the result with the body text
- (Reading the diffusion model standards file) references/image-diffusion.md holds the standards for deciding the subject, writing the prompt, the placeholder figure, and judging and handling defects for diffusion model images. It is a file read by the execution unit in charge of the diffusion model images
    + (Delegated work) The main session leaves this file unread and writes the file path in the brief
    + (Main session production) The main session reads it right before the work on the first diffusion model image
    + (Separate briefs) Hand over code drawing images and diffusion model images in separate briefs (one execution unit uses one standards file)
- (Image color) Document theme (default) or user-specified colors
    + (Document theme) Apply the colors of the band color theme chosen in the kickoff questions. Look up the color values in the entry of that theme in THEMES in the settings part of proposal.py and write them in the brief
    + (User-specified colors) Apply the color or palette that the user names regardless of the theme. A free palette of several colors is allowed. Take the color values from the answer to the kickoff questions
- (Fixing the targets) Fix the places for images as an image list in the step that first presents the table of contents (step 2 structure confirmation for the proposal and the pre-diagnosis report, step 1 planning design for the planning report, step 2 project design for the R&D plan)
    + (Image list) The columns are number, location (section ID or section name), message, form (diagram, chart, illustration, and so on), and production means (code drawing or diffusion model). Write it as a table in the storyline or the design file and get user approval in the same turn
    + (Selection criteria) Assign an image to a place where a figure shows the relation of the content (system, procedure, transition, structure, and so on) more directly than a table or text. One figure carries one message
    + (Message) One judgment statement derived from the □ judgment statement of that place or the conclusion of the section
    + (Number) Set it to fit the volume and the volume cap of the document. Put a figure named as a hero element at the top of the list
    + (Assigning the production means) In work that uses both code drawing and a diffusion model, assign a means to each image. Assign figures whose terms, values, and relations must be exact (diagrams and so on) to code drawing, and example images that show a concept or a mood (illustrations, scenes, and so on) to the diffusion model. In work where text and diagrams included was chosen for the range, figures that hold text and diagrams can also go to the diffusion model
    + (Charts) Assign a chart that shows data values by length and position to code drawing (code drawing secures lengths proportional to the values)
    + (Subjects that need exact depiction) Keep a subject whose inaccurate depiction distorts the information away from the diffusion model, and use an image that the user provided or an image secured through image extraction or image collection. This covers maps that show geography, regional landmarks, the look of real places, real people, the real things of track records, sites, and products, and so on (a diffusion model draws a real subject differently from the facts, and a generated scene can be read as evidence of the real thing). When the user names such a subject for a diffusion model image, state the possibility of distortion and follow the decision of the user
- (Production timing) Make an image after the manuscript of its place is complete (the order that keeps the terms and values of the figure equal to the body text). Finish the review of every image before the step 6 typesetting
- (Brief) The document handed to the execution unit in delegation, external route generation, and production with a user-designated means. The execution unit cannot see the current conversation history, so write every item below. Several images can go in one brief

| Item | What to write |
|------|---------------|
| Number and save path | Image number, absolute path for saving the PNG file (the figure folder of the workspace) |
| Message | The one judgment statement that the figure carries |
| Content | The items to put in the figure, the relations among them, values and units. Write them exactly as in the body text |
| Insertion place | Gist of the text before and after, caption, insertion width (mm), aspect ratio (a reference value. Mark it as fixed for a figure whose place has a set size) |
| Text | Font, minimum font size (pt), recommended size of plain labels (pt), document language |
| Color | Color values of the theme or the user-specified colors, accent color, background color |
| Production means | For code drawing, the absolute path of the one diagram style file and the instruction to read only that file (for a user-designated means, the name of the means and the standards of the User-designated means item below). For the diffusion model, the absolute path of the diffusion model standards file, the range, the generation method (placeholder, or the external route and the name of the route), the cap on regeneration attempts, and the save path of the prompt list file |
| Output | PNG format, pixel width, saving of the drawing source |
| Reply | File path, defaults applied, result for each review item of the style file, points made differently from the brief, unchecked items |

- (Values for the brief) Choose the insertion width and ratio from the typesetter's figure rules (Reusing Source Images section of SKILL.md). The font is the body font of the document. The minimum font size is the font size of the source row, and the recommended size of plain labels is the font size of table body text (look up the values in the style table in the settings part of proposal.py). The pixel width is about 300 dpi at the insertion width (`insertion width (mm) ÷ 25.4 × 300`)
- (Placeholder figure) For an image whose generation method is placeholder, the execution unit writes the prompt and makes the placeholder figure. The standards are in references/image-diffusion.md
    + Insert it in the manuscript with the same notation as a normal figure (the inserted size is the same, so the page layout holds when the user replaces the figure)
- (External route generation) For an image whose generation method is external route generation, the execution unit writes the prompt, generates the image through the named route, and judges and handles the defects. The standards are in references/image-diffusion.md
    + Switch an image whose reply leaves a defect, and an image in the text and diagrams included range whose notation does not match within the cap, to code drawing or a placeholder and tell the user the reason
    + When the route cannot be used (missing means, permission denial, failed call, and so on), switch that image to a placeholder and tell the user the reason
- (Prompt list) For diffusion model images, the execution unit writes the prompt list file whatever the generation method. Write its save path (workspace/그림/이미지_프롬프트.md) in the brief and deliver the file with the delivery files
- (User-designated means) The execution unit loads the named means and makes the figure from the message and content of the brief. The look follows the standards of that means, and the inserted size, minimum font size, document language, and colors follow the brief. Leave the title, caption, and source out of the figure (the caption of the document carries them). Write these standards in the production means row of the brief (the execution unit receives only the brief)
    + When the named means is missing from the execution environment, tell the user and proceed with flat or off, whichever the user chooses
- (Main session production) The main session arranges the items of the brief in the same form and then makes the figures. The production standards and the review are the same as in delegated work
- (Record) Record the answers to the setting items and the image list in the design file. For the proposal, the writing rules row of basic project conditions in 00_제안전략서.md and 02_스토리라인.md. For the pre-diagnosis report, 00_진단서.md. For the planning report, the basic information table of 00_기획설계.md. For the R&D plan, the basic information table of 00_과제설계.md
- Review, insertion, and the final report are in the Image Review and Insertion section

## Image Collection

- Image collection is the extra feature that collects outside images that support the statements of the body text (statistical charts, project concept diagrams, policy system diagrams, site photos, maps, and so on) during material research and inserts them in the manuscripts. It can be applied alone or together with image generation and image extraction (Reusing Source Images section of SKILL.md)
- (Condition) Perform it only in work where the user chose collection only or both in the image extraction and collection item of the kickoff questions. Collection uses web search, so it applies to work where web search is allowed. In work where web search is not allowed, skip collection and state the fact in the reply of the kickoff turn
- (Setting item) Ask the collection location at once as choices in the same question set as the image extraction and collection item. Subagent delegation (default) or main session collection. A subagent is a separate execution unit that does not share the current conversation history and reads and writes the files of the working folder (the subagent feature of the execution environment, a separate session that shares the working folder, and so on)
    + (Note for delegation) Give the reason with the delegation choice. The records of search results and image viewing stay in the separate execution unit, so the context of the main session stays on the manuscripts and typesetting
    + (Checking the means) Check the delegation means before asking and reflect it in the choices. In an execution environment without a means, proceed with main session collection
- (Collection targets) Collect the images needed for the places of the target list. Write the target list before material research. The columns are number, location (section ID or section name), statement to support, and content of the image needed. In work where the user chose both, check the extraction candidates first and write the places that the extracted images cannot cover in the target list
- (Collection criteria) Check every criterion below for each image
    + (Source quality) Confirm the publisher of the material that carries the image and collect from primary materials with editorial and fact-checking procedures. Such materials are official publications of central and local governments, public agencies, official statistics, public research institutes, international organizations, peer-reviewed journals, standards bodies, professional research firms, and so on
    + (Tracing the original source) For an image carried in press reports, statistics aggregation services, or secondary materials, find the original source and collect the image of the original source. List only images whose original source is confirmed as candidates
    + (Excluded from candidates) Sites whose publisher cannot be confirmed, personal posts, anonymous communities, user-generated content, promotional content, images presumed to be automatically generated, and preview images of search results whose source page was not opened
    + (Content check) Compare the values, units, and reference dates of the image with the body text of the source page. Check that the content of the image supports the statement of the target list
    + (Representative image) When several images carry the same content, select the one image of the original source
    + (Usage terms) Confirm the usage terms (the license type of public works, an open license, a copyright notice, and so on) from the source page and the usage guide of the publisher. List as candidates only the images whose terms permit insertion in the document, and record the duties that the terms set (source attribution, no modification, and so on) in the collection list. Leave out an image whose terms could not be confirmed
    + (Image quality) Collect the original file at a resolution usable for print. Prefer an image extracted from the source file over a screen capture. For a figure drawn with shapes or tables in the source document, render its page at print resolution and crop the figure area (such a figure is not stored as an image file and cannot be extracted)
- (Collection list) For each image, record the file path, publisher, year of publication, material name, full URL of the page that carries the image, location in the material (page or figure number), usage terms, and number in the target list in workspace/그림/수집목록.md. Write the year of publication and the URL as confirmed in the source that was opened
- (Delegation) Write in the brief the target list, the collection criteria and collection list items of this section, the absolute path of the save folder, and the reply format (path of the collection list file, result for each target number, targets not collected and the reasons). Give the collection criteria by copying the wording of this section or by naming the absolute path of this file and the section name
- (Targets not collected) Build a place with no image that meets the criteria from text and tables without an image (an image below the criteria stays out of the candidates)
- Review, insertion, and the final report are in the Image Review and Insertion section

## Image Review and Insertion

- Insert a generated or collected image in the manuscripts after it passes the review below. The section applies to both image generation and image collection
- (Reviewer) The main session reviews by viewing the image file directly. The reply of the execution unit is reference material. Confirm the match between the figure and the body text by viewing the image
- (Review items) Compare each image with the manuscript of its insertion place
    + (Message) Does the figure carry one message and point to the same conclusion as the □ judgment statement or the surrounding text of its place
    + (Content match) Do the terms, organization names, values, units, and reference dates of the figure match the notation of the body text
    + (Editing) Do the aspect ratio and inserted size fit the place, and does the text read at or above the minimum font size at the inserted size. Do the caption and the content of the figure complement each other without overlap
    + (Look) Are the chosen style, colors, font, and document language applied, and is the look unified with the other figures of the document
    + (Defects) Is the image free of overflowing or clipped text, overlapping elements, broken characters, and low resolution
    + (Defects of diffusion model images) Is the image free of form defects (faces, the number of fingers and limbs, body forms, the connections and structures of objects and buildings, and so on), count defects (duplicated objects, objects and people that were not requested, and so on), frame element defects (unintended traces of text, signatures, watermarks, borders, and so on), and subjects that need exact depiction (a map that was not specified, a landmark, a look that reads as a real place or a real person, and so on). Enlarge the defect-prone parts (face, hands and feet, joints of parts, and so on) to check them
    + (Text of diffusion model images) For an image in the text and diagrams included range, does every text and value match the notation of the body text character by character
    + (Collected images) Is every item of the collection list recorded, and does the content of the image support the statement of its insertion place
- (Action) For an image that does not pass, request or make it again with the location, the current state, and the target state in the positive form. Write the target state as a sentence that directly states the state the image is to reach (for example, "all characters stand apart and are readable at the insertion size" in place of "no overlapping characters"). A target state in the negative form shows only the state to resolve, so it is equivalent to providing no target state. Build a place that still does not pass after that from a table or text and tell the user
- (Handling) Handle an image that passed the review by the same rules as an image the user submitted. Apply the Reusing Source Images section of SKILL.md and the figure rules of the Typesetting section to the insertion notation, path, size, placement, and caption. It can also be chosen as the figure form of a hero element
- (Source line) Insert a generated image without a source line. A collected image is a figure taken from outside, so write `※ 출처: 기관명 또는 저자명(연도), 자료명` (source: organization or author (year), material name) on the line after the figure
- (Check after typesetting) Check the pages that hold figures in the render review. The items are the four sides of the figure, the figure and its caption on the same page, the gap from the text before and after, and the balance between the text size in the figure and the body text. For a size change after insertion, apply the figure size adjustment of the Typesetting section of SKILL.md
- (Final report) Write each item below in one line
    + The number of generated images (split into code drawing and diffusion model), the diagram style, and the production location
    + The path of the prompt list file of the diffusion model images and the number of placeholder figures. Guide the user to replace each figure with the generated image in Hangul or Word
    + The number of collected images and the path of the collection list file. The note that the proposer makes the final confirmation of usage rights
    + The places built from a table or text because the image did not pass the review

## Submission Letter

- The submission letter (제출문) is a one-page letter placed between the cover and the table of contents. It holds the addressee, the submission sentence, the date, the submitting organization, its representative, and the participants
- (When to apply) Insert it only when the user asks for it. It is not part of the kickoff questions. Ask only the items the request leaves out (the form of address, the position and name of the representative, the ranks of the participants, and so on)
- (Letter file) Write a JSON file in the form below in the workspace and pass it with `build --letter file.json`

    ```json
    {
      "to": "○○○○진흥원장 귀하",
      "body": "본 보고서를 「○○○ 연구」의 사전진단보고서로 제출합니다.",
      "date": "2026년 12월",
      "org": "○○○연구소",
      "rep": "대표이사 ○○○",
      "people": [
        {"role": "연구책임자", "name": "홍길동", "rank": "수석연구위원"},
        {"role": "참여인력", "name": "김철수", "rank": "책임연구원"},
        {"role": "", "name": "이영희", "rank": "연구원"}
      ]
    }
    ```

    + (`to`) Required. The addressee and the form of address
    + (`body`) Required. The submission sentence. One string, or a list with one string per paragraph
    + (`date`) Optional. The submission date
    + (`org`) Optional. The submitting organization
    + (`rep`) Optional. The position and name of the representative of the submitting organization. Typeset on the line below the organization in regular weight, smaller than the organization name
    + (`people`) Optional. The list of participants. Each entry has `role`, `name` (required), and `rank`. Put the principal investigator (연구책임자) first and the other participants after. Write `role` only on the first entry of each role and leave it an empty string on the entries that continue the same role
    + (`title`) Optional. The letter title. `제 출 문` when omitted, and no title line when it is an empty string
- (Addressee) Address the letter to the head of the client organization. Take the organization name and position from the client notation in the RFP and the materials the user provided (○○○진흥원장, ○○시장, ○○공사 사장, 대표이사, and so on). The form of address (귀하, 님, and so on) follows the user's request, and `귀하` applies when the request does not say
    + Ask the user when the materials do not show the head of the client organization
- (Submission sentence) Write one or two sentences that fit the output type, the project name, and the submission date. When the user gives the sentence, use it as given
    + (Proposal) `본 제안서를 「과업명」의 제안서로 제출합니다.`, `본 제안서를 2026년 12월 18일자로 제출합니다.`, and so on
    + (Report) Name the kind of report (사전진단보고서, 최종보고서, 기획보고서, and so on), as in `본 보고서를 「과업명」의 사전진단보고서로 제출합니다.`
    + Write the full official project name of the RFP. By convention the submission letter uses the polite formal style (합니다체)
- (Representative) Give the submitting organization together with its representative. Take the position (대표이사, 원장, 소장, and so on) and name of the representative from 회사자료.md and the user's answers, and ask the user for a value that cannot be confirmed
    + Add a seal mark (`(인)` and so on) at the end of the `rep` value when the user asks for it
- (Participants) Take the names and ranks from the kickoff answers and 회사자료.md. Ask the user for a value that cannot be confirmed and leave guessed values out
- (Typeset result) The title (20pt bold), addressee (15pt bold, left aligned), submission sentence (14pt), date (14pt), submitting organization (16pt bold), representative (13pt), and participant table (13pt) come in this order, centered. The participant table has three borderless columns (role, name, rank). The font is the chapter title font, as on the cover
    + The letter page belongs to the front section like the cover, so it has no header or page number. It is not listed in the table of contents and is outside the page fill judgment
    + With binding page alignment the letter sits on an odd page and the even page after it is blank
    + When the user asks to change the look, edit the letter values in hwpx_report.py (the blank line counts, font sizes, and column widths that start with LETTER_) and the paragraphs in `letter_items` to fit the request
- (One page) The submission letter fits on one page. When many participants push it past one page, ask the user whether to cut `people` down to the key participants or to reduce the blank line counts in the letter values
- (Record) Record whether a submission letter is inserted and the path of the letter file in the design file. For the proposal, the writing rules row of basic project conditions in 00_제안전략서.md. For the pre-diagnosis report, the basic report information table of 00_진단서.md. For the planning report, the basic information table of 00_기획설계.md
- (Check scope) The submission letter is a document element outside the manuscript, so `check` does not cover it. Compare typos, the organization name, names, and ranks directly in the letter file
- (Review) In the rendered PNGs, check that the letter sits on one page after the cover and before the table of contents. Check the order of the addressee, submission sentence, date, organization, representative, and participants, and the column alignment of the participant table
- (Final report) State in one line that a submission letter was inserted, with the addressee and the submission sentence, so that the user can confirm the wording

## Table of Contents Static Conversion

- (Purpose) Bookmarks make editing inconvenient, so once the output is final, the bookmarks of the items the user chooses are removed and their page numbers become plain text
- (1 Update request) Ask the user to open the delivered file once in 한/글 or Word, update the page numbers, save it, and submit it again. 한/글 updates them on load, so just save. In Word, press select all (Ctrl+A) then F9, then save. Only 한/글 and Word calculate the real pages, so static conversion of the build output as it is freezes the placeholder
- (2 Scope check) Run `toc-static SUBMITTED_FILE` to see the count per item kind and the current page numbers, then get the scope from the user. The scope is a combination of item kinds (chapter, section, subsection, ganada, module, task, table, figure) or all
- (3 Conversion) Run `toc-static SUBMITTED_FILE --scope item,...|all [-o output]`. It makes a copy in which the page references of the target items are plain text and the target bookmarks are removed. Without an output path the copy gets `_static` added to the submitted file name. The submitted file is not changed
- (4 Report) Give the user the counts of items made static, skipped, and kept, and the output path
- The bookmarks and page references of items outside the scope stay and keep updating in 한/글 and Word
- Items whose page number is `?` are left as they are and reported in a `WARN:` line. Repeat the update request to the user
- The item kind is identified from where the bookmark sits (inside a captioned table, in a band cell) and from the paragraph style. For a client template, also pass `--profile profile.json`. Bookmarks that cannot be identified are printed as other and are not part of all (they can be chosen with `--scope other`)
- References the user inserted in the editor also become plain text when they target a target bookmark. Footnote number cross-references and the bookmarks for footnote merging are not changed. The line layout values saved by 한/글 are kept

## Memo Insertion

- Post-processing that inserts memos into an hwpx at the places the user specifies
- (Scope of the request) Insert only the memos the user specified, at the places the user specified. The review renderers do not show memos, so a memo the user did not ask for stays in the document without the user knowing
- (Checking the request) If the request lacks the place or the text of a memo, ask only for the missing item
- (Target places) Body paragraphs and table cells. The text of chapter, Module, and Task bands is in table cells. If the user names another place such as a caption, header, footer or footnote, offer a nearby body paragraph or table cell instead and insert the memo at the place the user chooses
- (1 Timing) For a document typeset with this skill, run it after the step 6 render review is finished. Make the review render and the bundled PDF from the file as it was before the memos. A paragraph with a memo can be laid out differently by a review renderer. For an existing hwpx the user submitted, run it when the request arrives
- (2 Memo JSON) Write the memos the user asked for as a list of entries

    ```json
    [
      {"at": "phrase in the paragraph that takes the memo", "text": "memo text"},
      {"at": "phrase in the paragraph", "match": "characters the memo covers", "nth": 2, "text": "memo text", "author": "author"}
    ]
    ```

    + (`at`) Required. A phrase in the paragraph that takes the memo. Choose a phrase found in only one paragraph of the document
    + (`text`) Required. The memo text. Write a line break as `\n`
    + (`match`) Optional. The characters in the paragraph that the memo covers. Choose characters within one stretch of the same character shape. When omitted, the memo covers the whole paragraph
    + (`nth`) Optional. Which paragraph to use when several hold the same phrase (document order, from 1). In a document with a table of contents, a heading phrase appears in both the table of contents entry and the heading paragraph, so point `nth` at the heading paragraph
    + (`author`) Optional. Name of the memo author. Fill it in only when the user gives one
- (3 Run) `memo document.hwpx memos.json [-o output.hwpx]`. Without an output path the input file is saved. For a file the user submitted, save a copy with `-o`
- (4 Errors) If the output has an `ERROR:` line, the command ends without changing the file. Fix the memo JSON according to the reason and the candidate paragraphs in the output, then run it again. For an entry whose phrase was not found, set `at` again from the paragraph text without bullet symbols and automatic numbers
- (5 Check) The command reads the saved file again and prints the memos in the document. Compare the memo count, the paragraph of each memo, and each memo text in this list with the user's request
- (6 Report) Give the user the memo count and the place of each memo. The review render and the PDF do not show memos, so add one line asking the user to check the memos in 한/글
- (Rebuild) build makes a new file without memos. If the manuscript is fixed and rebuilt after memos were inserted, finish the review and then run memo again with the same memo JSON
- (Request for more memos) The command skips an entry when the paragraph already has a memo with the same text. Add the new entries to the existing memo JSON and run it
- (Listing memos) `memo document.hwpx` prints the memos in the document without changing the file
- (docx) memo is hwpx only. Say so when the user asks for memos in a docx
