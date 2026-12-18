# Part-by-part review of long documents

> Translated from the Korean original (blockwriter). When results differ, the Korean version is the reference.

This is the step 4 review procedure for a document longer than 50 pages. Each part is typeset, rendered, viewed and fixed on its own, and the whole document is typeset and rendered after every part has passed. The review items and adjustment criteria are those of the Page fill, Typesetting adjustment and Review items sections of references/layout.md.

## Conditions

- (Scope) A document whose first typeset result is longer than 50 pages
- (Page count check) When the page count is uncertain, typeset the whole document and read the total from the `OK` line of `render document --outdir temp-folder --pages 1`. Run this render in a folder other than the review folder
- (Judging at the request) When the request and the supplied material show that the output will be longer than 50 pages, work on the basis of this procedure from the manuscript step and state that it applies in one line of the step 1 response. Judge from the length the user gave, the length of a supplied manuscript, the number of chapters and sections and so on
- (Documents of 50 pages or fewer) Render the whole document as in step 4 of SKILL.md. The changed-page render and the page range render of this document may be used to recheck after a fix
- (Reason) Typesetting and rendering the whole document take time in proportion to the page count, and viewing every page PNG uses the working context page by page. The page layout of a part that starts on a new page does not depend on the length of the parts before it, so a document typeset from that part alone has the line breaks and page boundaries of the whole document
- (Part) A manuscript unit that starts on a new page. With the chapter page break a part starts at each chapter, with section at each chapter and section, and a `---` line starts a part at the next element
- (Documents with one part) Typeset the whole document and review it by the Page range render section below, for example a document with the none page break and no `---` line
- (Renderer) The changed-page render (`--changed`) applies to an HWPX rendered with rhwp. An HWPX rendered with the fallback renderer and a DOCX use the page range render (`--pages`)

## Commands

| Purpose | Command |
|------|------|
| Part list | `build manuscript.md --profile form --part list` (pass the same `--page-break` value for a document that uses the page break option) |
| Partial build | `build manuscript.md review-folder/partN.hwpx --part N` (pass the other options as in the whole-document build. Use `--part N-M` for consecutive parts) |
| Changed-page render | `render review-folder/partN.hwpx --outdir review-folder/pages --changed` |
| Page range render | `render document --outdir review-folder/pages --pages 41-60,75` |
| Whole render | `render deliverable --outdir review-folder/pages` |

- (What a partial build covers) Heading numbers match the whole document. The cover and the TOC are left out. Footnote numbers start from 1 within the parts, and caption numbers start from 1 in a part that starts in the middle of a chapter and in the flat form. Both numbers are final in the whole-document build
- (Page 1 of a part document) A document typeset from a part in the middle of the document has a blank page 1, and the part starts on page 2. The first page gets the same layout only when the part starts at the top of a page after a page break, as it does in the whole document
- (Output path) A partial build needs an output path. Pass a path in the review folder, away from the deliverable
- (Review folder) Pass the same `--outdir` to every render of a job. render keeps a record of the pages drawn in that folder (drawn-pages.json) and compares the next render with it. Keep the folder outside the delivery folder
- (What the record assumes) render records every page it draws as a page PNG, and `--changed` does not draw a recorded page again. View every page drawn in the review folder right then, and draw no page there that will not be viewed
- (Resetting the record) To start the review over, delete drawn-pages.json in the review folder. Every page is a target again from the next render
- (The same page) A page whose text, character and paragraph shapes, object and cell sizes, line counts and heights and table row ranges are all the same. Page numbers, footnote numbers and caption numbers are left out of the comparison. Pages of a part document and pages of the whole document are compared by the same rule
- (Replaced figures) A page where a figure file was replaced with one of the same size counts as the same page. Name that page with `--pages` to check it
- (Page PNG folder) A render with `--pages` or `--changed` deletes the earlier page PNGs in the folder and leaves only the pages drawn this time. Every page PNG in the folder is to be viewed for that render
- (Page PNG names) The page PNGs of a page range render also use the page numbers of the document as names (p-N.png)
- (PDF) A `--pages` or `--changed` render on the rhwp route writes page PNGs only. The whole render writes the PDF
- (Output lines) A render on the rhwp route prints the `INFO: first pages of the parts that start on a new page` line and the `INFO: ... pages differ in text or layout from the pages drawn before` line. A render with `--pages` or `--changed` prints only the `WARN:` lines of the pages drawn, and the whole render prints the `WARN:` lines of the whole document

## Procedure

1. (Check the parts) Read the number of parts and the first text of each part with `--part list`. Create a review record file in the review folder and write the number, first text and state of each part
    - (Use of the review record) The record lets the work continue from the state of each part and the remaining defects after the working context is trimmed in a long job
2. (Review the parts) Repeat the steps below for each part
    1. Typeset the part. Act on the output lines (`LINT:`, `WARN:`, `INFO:`) as in step 3 of SKILL.md
    2. Run the changed-page render, view every page PNG in the folder, and do the review items and the page fill check of references/layout.md
    3. When there is a defect, fix the manuscript and repeat the partial build and the changed-page render. render writes only the pages whose text or layout changed after the fix, so only those pages are checked again
    4. When every page of the part passes, write the page count, what was done and what to check in the whole-document build in the review record
    - (No pages to draw) When render reports no pages to draw after a fix, the fix did not reach the typeset result. Check the place fixed and the part number
    - (Same defect) When a defect fixed in one part appears in the same form in other parts, apply the fix to the manuscript before typesetting those parts
    - (Short parts) In a document with short parts, such as one with the section page break, review the parts of a chapter together with `--part N-M`
    - (Long parts) When one part runs to dozens of pages, view the page PNGs in batches of pages
    - (Facing pages) Depending on whether a part starts on an odd or an even page in the whole document, the facing pairs can differ from those of the part document. In the part review, check that each page is evenly filled whether it pairs with the page before or the page after
    - (Last page of a part) The next part starts on a new page, so the page fill of the last page of a part is settled in the review of that part
3. (Whole-document build) When every part has passed, typeset the whole document with all the options set in step 1, such as the cover, the TOC and the TOC page number method, and verify the structure with `check`
4. (Whole render) Run render once without `--pages` and `--changed` and check the items below
    - View the pages on the `INFO: ... pages differ in text or layout from the pages drawn before` line. These are the cover and TOC pages and the pages whose layout changed after the part review
    - In a document with a cover or a TOC, the layout at the start of the body differs from the part document, so the first pages of the first part can appear on the same line
    - The `WARN:` lines of the whole document
    - The review items that span the whole document, such as the TOC and renderer page numbers (Review items section of references/layout.md)
    - The other pages keep the result of the part review
5. (Fixes after the whole render) After fixing the manuscript, typeset the whole document again and check only the changed pages with `render deliverable --outdir review-folder/pages --changed`. For a part that needs several fixes, go back to the part review of item 2
    - (Last render) After the last build, run the whole render once so that the PDF and the page PNGs match the final document. The delivered PDF is the PDF of this render
6. (Report) In the step 5 report of SKILL.md, state in one line that the part-by-part review applied, the number of parts and the pages checked again in the whole render

- (Options with a scope wider than a part) When the scope of source footnote merging is wider than a part (the whole document, or a chapter in a document with the section page break and so on), footnotes typeset separately in the partial builds merge in the whole-document build and the page layout can change. The `INFO:` line of the whole render reports those pages
- (Same typesetting options) Pass the same values to the partial builds and the whole-document build for the options that affect the page layout, such as the page break, long tables, cell fitting, source footnotes, page numbers and the header

## Page range render

Use it to review a document with one part, an HWPX rendered with the fallback renderer and a DOCX, and to recheck particular pages.

- (Review in batches of pages) Typeset the whole document, render batches of pages in turn with `--pages` and view them. On the rhwp route, read the page ranges of chapters and sections from the `INFO: first pages of the parts that start on a new page` line
- (Recheck after a fix) On the rhwp route, typeset the whole document again and render only the changed pages with `--changed`. On the other routes, pass `--pages` from the page of the fix to the last page of that part
- (DOCX) Use the partial build (`--part`) and the page range render. There is no changed-page detection, so after a fix view again from the page of the fix to the last page of the part
- (Resolution) For a page where line counts or characters are hard to read, render that page alone at a higher resolution with `--pages N --dpi value`

## Strict page fill level

The pass criteria and means of references/page-fill-strict.md apply as they are, with the part as the unit of judgment.

- (Judging a part) Judge every page of the part in its review and write the verdict table of the part in the review record. The blank page 1 of a part document is not judged
- (Judging again) After applying a means, judge again the pages written by the changed-page render
- (Final verdict table) After the whole render, write the verdict table with the page numbers of the whole document. Carry over the results of the part verdicts in page order, and judge again on the page PNGs of the whole render the pages reported by its `INFO:` line. The number of rows equals the page count of the whole render
