# Part review

This is the procedure that limits the typesetting, rendering and page reading of one fix to the part that was fixed, for the step 4 review of a document with many pages. Read it when the Large document item of step 4 in SKILL.md points here. The review items and the adjustment criteria follow the Page fill, Typesetting adjustment and Review items sections of references/layout.md as they are.

## Terms

- (Part) The manuscript range from one new-page start up to the next. A new page starts at a heading set by `--page-break` (chapter, section) and at the element after a `---` line
- (Part file) A review file typeset by `build --part` from one part or several parts in a row. The delivery file is the output of the full build
- (Guide page) A page before or after the part in a part file. It holds one guide paragraph and is left out of the review
- (Part review table) A table that records the page count and the review state of each part

## When to apply

- (Threshold) Apply to a document whose first full render in step 4 prints more than 50 pages. render prints an `INFO: [Large document]` line for every render of more than 50 pages. Review a document of 50 pages or fewer by the existing procedure of step 4 in SKILL.md
- (User choice) When the user gives another page threshold or says whether to apply it, follow the user
- (Why it holds) A part starts on a new page, so a fix in one part does not change the page layout of the other parts. What changes in the later parts is the page numbers and the pairing of facing pages
- (Formats and renderers) The same procedure applies to HWPX and DOCX, and to rhwp and LibreOffice (H2Orestart included). A part file is typeset and rendered with the same build options and the same render command as the full document

## Procedure

1. (Part list) Run `build manuscript.md --profile PROFILE --page-break VALUE --part list` and check the part numbers, element counts and first elements. `--page-break` takes the same value as the full build
2. (Part review table) Create the part review table file in the review folder (the folder outside the delivery folder used as `--outdir` of render) and record one row per part. After the working context has been reduced, read this table first and continue from the remaining parts

    | Part | First element | Pages | State |
    |------|------|------|------|
    | 1 | # Background | 12 | Passed |
    | 2 | # Current state | - | Fixing |

3. (Review by part) From the first part of the document, do the following for each part
    - Typeset the part file with `build manuscript.md REVIEW_FOLDER/partN.hwpx <the same options as the full build> --part N` (`partN.docx` for DOCX)
    - Render it with `render REVIEW_FOLDER/partN.hwpx --outdir REVIEW_FOLDER/partN`. The page PNG names are the same for every part, so give each part its own `--outdir`
    - Check where the guide pages are in the `Part build:` line of the build output, and open every page PNG except the guide pages
    - Check the review items of references/layout.md and do the free review. Fix defects in the manuscript, then typeset and render the same part again
    - When no defect remains, record the page count (without guide pages) and Passed in the part review table and go on to the next part
4. (Full review) When every part has passed, typeset and render the full document and open every page PNG
    - (Page count check) Compare the body page count of the full render (without the cover and the TOC) with the sum of the page counts in the part review table. When the values differ, check the start page of each part from the front to find the part whose page count changed, and review that part again with the page PNGs of the full render
    - (Items for the full render) Check the items that a part file cannot show, following the Items for the full render section below
    - (Reference render) The step 4 verdicts and the step 5 report in SKILL.md go by this full render
5. (Fixes after the full review) For a defect found in the full review, fix the manuscript of that part, check it with a part build, then typeset and render the full document again
    - (Pages to open again) The pages of the fixed part
    - (A part whose page count changed) The page numbers of the later parts change, so also check the TOC page numbers and the pairing of facing pages
    - (Checking the other parts) Compare the change in the total page count with the change in the page count of the fixed part. When the two values are equal, the page layout of the other parts is the same as in the previous full render

## What a part file contains

- (Guide pages) A part file that does not start with the first part of the document has a guide page as its first page. A part file that does not end with the last part of the document has a guide page as its last page
    - (Why) In the full document, the first element of a part comes right after a page break, and the page break of the next part follows its last element. The guide pages put the part between real page breaks in the part file too, which makes the same conditions
    - (Pages in the render output) The pages in the `WARN:` lines and in the page PNG names of a rendered part file are pages of the part file, counted with the guide pages
- (Heading numbers) The chapter, section, subsection and 가나다 numbers are the same as in the full document
- (Footnote numbers) They continue from the number of footnotes before the part. The `Part build:` line of build prints the start number
    - In a job with same-page footnote cleanup, the start number can be larger than in the full document by the number of footnotes cleaned before the part
    - The HWPX render on the LibreOffice (H2Orestart) route shows the footnote numbers of a part file from 1
- (Page numbers and caption numbers) They are counted again within the part file. Check the values of these numbers in the full render
- (Cover and TOC) They are left out of a part file. A part build leaves them out even when the options of the full build (`--cover`, `--toc`, `--toc-pages` and so on) are passed as they are
- (Output path) Save a part file in the review folder. Without an output path, the file is saved under the manuscript name with `.partNUMBER` added

## Typesetting several parts together

- (Notation) `--part N-M` typesets part N through part M as one part file
- (Source footnote merging) In a job whose merging scope is wider than a part, typeset the parts inside the merging scope together, because a part file decides the merging only from the citations inside that file
    - When the scope is chapter and one chapter is split into several parts by `---` lines or the section page break, typeset by chapter
    - When the scope is document, review with the full build. After a manuscript fix, open only the pages of the fixed part again and do the page count check as in step 5 of the procedure

## Items for the full render

These items depend on elements outside a part file. Check them in the full render of step 4 of the procedure.

- The TOC entries and page numbers, and the sequence of the footer page numbers
- The sequence of the footnote numbers and the caption numbers. In a document with source footnote merging, the numbers at the repeated citation positions
- The page fill of two facing pages. The pages of a part file can be paired differently from the full document, so check the fill at the bottom of each page in the review by part
- Empty pages at the part boundaries
- Pages whose line breaks or page boundaries differ from the part file. This can appear on a line where the digit count of a number changed (a footnote citation line on a render route that shows footnote numbers from 1, a caption and so on) and on a page where the approximate renderer placed an element at the page end (a paragraph with a footnote, a table and so on) differently. Adjust such a page by the full render

## Strict page fill level

A job in which the user chose strict in step 1 applies the criteria of references/page-fill-strict.md together with the part review.

- (Length design and adjustment) Do them in the part files. Go on to the next part after every judged page of the part meets the pass criteria
- (Per-page verdict table) Write it from the full render of step 4 of the procedure. The number of rows in the table equals the number of page PNGs of that render
- (Handling a failed page) For a part with a failed page in the full render, adjust it with a part build and render the full document again following step 5 of the procedure. The pages to judge again are the pages of the fixed part. For the other parts, keep the previous verdicts after the page count check of step 5 and only match the page PNG names to the new pages
