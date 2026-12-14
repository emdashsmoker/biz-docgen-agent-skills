# Extra Features

- Features performed in addition to the basic procedure
    + The summary box is performed only in work where the user chose on in the kickoff questions
    + Table of contents static conversion and memo insertion are performed only when the user asks for them and are not part of the kickoff questions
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
