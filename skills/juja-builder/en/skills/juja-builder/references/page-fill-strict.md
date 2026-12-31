# Strict Page Fill Criteria

- Criteria added in a job where the user chose strict for the page fill level in the kickoff questions. They apply alike to the proposal, the pre-diagnosis report, and the planning report
- Do everything under page fill, line tidying, the line spacing adjustment, and cell fitting in the SKILL.md Typesetting section and all the review items of the Render Review section, and apply the criteria of this document on top
- The notation and the values of the means follow the Manuscript Hierarchy, Long Table Handling, and Typesetting sections of SKILL.md

## Conditions

- (Goal) A document where the page bottom and the line ends are filled on every judged page
- (Renderer requirement) Adjust and judge by the page layout in the page PNGs made by `render`. Use the page PNGs of the fallback renderer the same way. A job without a renderer for the judged format proceeds as standard, and the response right after the kickoff answers and the final report state this and the reason
- (Reference layout) For judging the page bottom and the line ends, the page layout of the review render comes before the approximate display judgment in the Render Review section
- (Judged format) The output format this document applies to. In a job with one format, that format is the judged format. A job that produces both formats sets one of them as the judged format. The two formats break lines and pages at different places, so one manuscript can hardly fill every page of both. When the user names no format, set hwpx as the judged format and state it in the response right after the kickoff answers. Review the other format with the existing items of the Render Review section and state this in the final report
- (Relation to the content) Keep the order of the content and the flow of the argument. What is adjusted is the length and wording of the statements and the size and position of tables and figures
- (Specified page count) Keep the volume limit of the RFP and the page count the user specified, as under the specified page count in the Typesetting section. Adjust the length to fill pages within the specified page count

## Items Applied by Default

- A job where the user chose strict applies the items below, whatever the user answered for them in the kickoff questions
    + (Long-table handling) engine. Pass `--long-table engine` to build. Where a table needs a different handling, the Long Table Handling and Render Review sections apply as they are
    + (Cell fitting) semi-automatic
    + (Line spacing adjustment) on
    + (Line tidying) ratio and letter spacing adjustment
- (What the user chose) Where a sentence in SKILL.md or the reference files follows the scope, level, or on-or-off choice the user made in the kickoff questions, read the items above as what the user chose. This covers the means of line tidying, doing the line spacing adjustment, the level of cell fitting, the conditions for writing adjustment lines and page boundary directive lines, and the value of `--long-table`
- (Other items) Apply the user's answers as given for the rest, such as source footnote inheritance, the same-page footnote cleanup, footnote spacing, the source line layout, the source omission judgment, the one-line setting, keep with next, widow and orphan control, and the summary box
- (Applying the one-line setting) Strict applies the ratio and letter spacing adjustment of line tidying, so apply the answer on the one-line setting whatever level the user chose for line tidying. Apply off when there is no answer
- (Numbers) Apply the answers received together in the kickoff questions for the page bottom margin and the line tidying margin, and apply base for a number with no answer. The line tidying margin applies whatever level the user chose for line tidying. Apply allow for the use of the page bottom margin when there is no answer
    + (Choices of the page bottom margin) The choices and their numbers of lines are in the kickoff question list of the SKILL.md Procedure section
    + (Free input for the page bottom margin) When the user enters ±N lines, apply 1+N lines. The lower limit is -1 line, where the page bottom margin reaches 0 lines
    + (Input below the lower limit) Apply the lower limit. State the applied value in the response right after the input
    + (Excessive input) Apply as entered an input that falls outside a sensible range given how many lines one page holds. State the expected effects (more empty space at the page bottom and so on) in the response right after the input
- (Record) Record `Page fill: strict`, the page bottom margin and how it is used, the applied value of the line tidying margin, and how the items above are applied in the design file. For the proposal, the writing rules row of basic project conditions in 00_제안전략서.md. For the pre-diagnosis report, the basic information table of 00_진단서.md. For the planning report, that of 00_기획설계.md
- (Notice of items that differ) In the response right after the kickoff answers, write how the items above are applied. For an item that differs from the user's answer, state separately the item name, the user's answer and what is applied, and record it in the design file as well

## Means

- The means are listed from the largest effect on the number of lines on a page to the smallest. Designing the pages with the earlier means at the manuscript stage reduces the adjustments at the review stage. The order of use at the review stage is under escalating the means in the Review Pass Criteria section
- (Length design) Design the length of the statements page by page at the manuscript stage
    + (Design unit) Design the length to match a number of pages for each range that starts on a new page (a chapter, a section in a document with the section page break, a range divided by `---` lines and so on). Fill the last page of a range down to the bottom as well
    + (Checking the length of a page) The number of lines a page holds depends on the form, the levels used, the bands, and the tables and figures. Typeset the manuscript, read in the page PNGs how many lines each page has left or runs over, and adjust the length by that many lines
    + (How to adjust) On a page with empty space, add volume units (evidence lines, ※ notes, table rows, □ and so on). On a page that runs over, shorten the wording or merge items. The Volume Units section, the Sentence Discipline section, the FAIL conditions of `check volume`, and the placement of requirement items apply as they are
    + (Basis of added content) Write added statements from content found in the RFP, the material the user provided, and the material checked. For a page that cannot be filled with content that has a basis, show the user the page and the number of lines left, and proceed by the way the user chooses, such as providing more material, adding a table or figure, or moving the page break
    + (Approved argument) Keep the approved judgment statements and their order in 02_스토리라인.md and 00_기획설계.md. Make an adjustment that changes the meaning of a judgment statement only after the user confirms it again
    + (Checking again) After the manuscript changes, run `check all` again, get PASS, and then build
- (Table structure) Adjust the height of a table with its number of rows, column widths, and the length of the cell wording
    + (Number of rows) Change the number of lines a table takes by adding, merging, or splitting rows and by dividing the table into logical units
    + (Column widths) Change the number of lines in the cells with the column width values of a `(폭: )` directive line to adjust the row heights. A job where the user chose strict also uses this directive line to adjust column widths for the page fill. How to set the values, unifying the widths of tables of the same form, and the criteria for diagram-like tables are in the Typesetting section
    + (A table that meets a page boundary) First give it the split by cell with a page boundary directive line, as in semi-automatic cell fitting in the Typesetting section. Absorb the space left at the page bottom after the division with the table line spacing or an adjustment of the paragraphs before the table
- (Figures) Choose the size and aspect ratio of a figure to fit the space left on the page. This applies to figures related to the content, in a job where the user wants figures inserted
    + (Selection) When several insertion candidates of the Reusing Source Images section convey the same content, select the one whose aspect ratio fits the space left on the page and present it in the candidate list. A tall figure is one case, filling a large empty space at the page bottom. Insert only after the user confirms
    + (Creation) In a job where the user separately asked for a visualization to be made, set the aspect ratio of the new figure to fit the space left on the page (a tall ratio and so on)
    + (Size adjustment) Adjust the space that selection and creation do not match with the figure size adjustment of the Typesetting section. The criteria for values and the render check are under the same item. Adjust a page whose adjusted figure looks unnatural again with another means
    + (Keeping the ratio) Insert a figure in the aspect ratio of its original. Its base size is set by the typesetter's figure rules in the Reusing Source Images section
- (Line spacing) Absorb the 1-2 lines a page has left or runs over with the line spacing adjustment of the Typesetting section. The targets and values are under the line spacing adjustment in that section
- (Ratio and letter spacing) Tidy the line ends with the line tidying of the Typesetting section, and change the number of lines of a paragraph by one line
    + (Range of adjustment) Try small values first, within 5%p for the ratio and 5%p for the letter spacing against the style values. Widen to 10%p each only for a line or page that does not pass with 5%p
    + (A place that does not pass with 10%p) Shorten the wording or apply an earlier means
    + (One-line setting) In a job where the user chose on for the one-line setting in the kickoff questions, use the one-line setting first on a line to fit on one line and the ratio and letter spacing on the other lines. The criteria are under the one-line setting in the Typesetting section of SKILL.md
- (Combination) Several means can be applied to one page together. On a page where one means would need a large adjustment, spread the adjustment over several means
- (Order of adjustment) A change on one page moves the layout of the pages after it. Start from the front of the document, make one page pass, and then move on to the next page

## Review Pass Criteria

- An item added on top of doing all the existing items of the Render Review section. Every judged page passing is the completion condition of the typesetting and review step
- (Pass criteria) A page passes when it meets both conditions below
    + (Page bottom) When the use of the page bottom margin is allow, the empty space at the page bottom is within the number of lines of the page bottom margin. When it is reserve, the empty space is at least that number of lines and less than that number plus one line
    + (Line ends) No line that is a target of line tidying in the Typesetting section remains, and the line ends keep the characters of the line tidying margin
- (Document with widow and orphan control) Judge a page with the blank lines left at its bottom by 한/글 and Word moving lines of a paragraph to the next page taken out of the empty space at the page bottom. For docx, measure without those blank lines in the rendered PNGs. For hwpx, enter the pages reported in the `INFO:` lines of `render` in the verdict table and state in the final report that the layout in 한/글 can differ from the rendered PNGs from those pages on
- (Document with keep with next turned off) Check the bands, titles, and □ at the end of a page in the `WARN:` lines of `render` and the rendered PNGs, adjust them with the means, and then judge
- (Measuring the empty space) The number of lines obtained by dividing the height from below the last element of the page to the bottom of the body area (the footnote separator on a page with footnotes) by the height of one body line on the same page. Find the bottom of the body area from the position of the last line on a page filled down to the bottom. For a page where the lines or characters are hard to count, raise the `render --dpi` value and render again
- (Judged pages) Every page of the judged format. Only the pages in the list below are left out, and every page not in the list is judged
    + The cover
    + The table of contents, the list of tables, and the list of figures
    + Divider pages
- (Pages to check first) The last page of a chapter, the last page of a section in a document with the section page break, the page right before a `---` line, and the last page of the document are judged pages. The next content starts on a new page, so the bottom of these pages is easily left empty. Check them first at the length design stage
- (How to judge) Open the page PNGs made by the `render` after the last adjustment one page at a time and write the per-page verdict table. The number of rows in the table equals the number of page PNGs of that `render`. Record the verdict table under the `## 수동 기록` (manual records) section of 05_점검기록.md

| Page PNG | Empty space at the page bottom | Lines to tidy | Verdict |
|------|------|------|------|
| 1 | - | - | Left out (cover) |
| 2 | - | - | Left out (table of contents) |
| 3 | 1 line | 0 | Pass |
| 4 | 4 lines | 1 | Fail |

- (Handling a failed page) When a page fails, apply the means, typeset again, and judge again from that page to the end of the document. Repeat until every judged page passes. Apply the existing items of the Render Review section again to the retypeset document
- (A document reviewed by part) In a document reviewed by part under the Large document item of the Render Review section in SKILL.md, do the length design and the adjustment in the part files and write the per-page verdict table from the last full render. After a failed page is fixed, the range to judge again is the pages of the fixed part (the Strict Page Fill Level section of references/segment-review.md)
- (Escalating the means) For a page that does not pass with the means applied, move on to a means with a larger effect. When the line spacing and the ratio and letter spacing adjustment are not enough, adjust the table structure and the figures, and when that is still not enough, design the length of that page and the pages around it again. Combinations of several means are also used
- (Completion report) Include in the final report the per-page verdict table in which every judged page passes, the page bottom margin and how it is used, the applied value of the line tidying margin, and the judged format
