---
name: blockwriter
description: "Typesets Korean-style reports (policy, research, planning) from one Markdown manuscript into HWPX (Hancom Hangul) or DOCX (Word) and reviews them by rendering. Also extracts user HWPX forms, fills blanks, inserts HWPX memos where the user asks, and converts DOCX, XLSX, and HWPX into manuscripts. Use when writing or editing hwpx and docx reports. Read every reference file at the point SKILL.md sets. references/manuscript.md: manuscript notation and writing rules. references/layout.md: form values, typesetting rules, DOCX mapping, TOC, user forms, review items. references/renderers.md: renderer setup and limits, fonts. references/page-fill-strict.md: added criteria when the user chose the strict page fill level. references/segment-review.md: part review of a document whose review render has more than 50 pages. references/images.md: steps for image generation, extraction, and collection. references/image-flat.md, image-dimensional.md, image-diffusion.md: image standards."
license: AGPL-3.0-or-later with an output exception. Terms in LICENSE and NOTICE.md
---

# blockwriter

> This English version was translated from the Korean original (blockwriter). Differences in wording may make it behave differently from the original intent. When results differ, the Korean version is the reference.

The "block" in the name comes from the woodblock. In woodblock printing, a board carved with text is inked, paper is laid on it and rubbed, and the same page is printed again and again. This skill uses a code-generated form as the block, prints a Markdown manuscript on it, and produces reports of the same shape again and again.

- Typesets one Markdown manuscript on a code-generated form and produces an HWPX or DOCX report file
- Both formats share the same manuscript, the same form definition (scripts/form.py), and the same typesetting rules (scripts/config.py)
- DOCX, XLSX, and HWPX inputs are first converted into a Markdown manuscript and then typeset the same way
- Official letters and approval drafts (공문, 기안문) are out of scope

Run every command as `python3 scripts/report.py <command>`. The command notation below omits `python3 scripts/report.py`.

## Terms

- (Hangul) Hancom's word processor (한/글) that opens HWPX files
- (Labels) The fixed strings that build prints into documents (numbering such as 제N장 and 가., caption labels 표 and 그림, the TOC title) and the language tags written into the files. The default labels are Korean, and a label file (`--labels`) switches them for documents in other languages. Style names stay in Korean. The Korean tokens of the manuscript notation (such as `<표>`, `출처:`) are always accepted and are written exactly as shown; a label file can add tokens in another language
- (Manuscript) The Markdown file that is the input to typesetting. Its notation rules are in references/manuscript.md
- (Heading) A Markdown line that starts with `#`. The number of `#` sets chapter, section, subsection, or 가나다
- (가나다) The heading level numbered with Korean letters in order (가., 나., 다.)
- (Role) The kind of a manuscript element: chapter, section, subsection, 가나다, key point, claim, support, detail, note, source, table, figure, and so on. build applies the style set for each role
- (Level) The hierarchy of headings and body symbols from chapter down to note (※)
- (Output format) The file format that build produces. HWPX (Hangul) or DOCX (Word)
- (Form) The set of styles, fonts, bullets, and page settings for each role
    - (Built-in form) chapter and flat. Defined in scripts/form.py, and build generates them as styles of the output format every time
    - (User form) An HWPX report form provided by the user. The skeleton command turns it into a skeleton and a draft profile
- (Skeleton) An empty HWPX document that keeps only the style definitions and the page settings of the body section from a user form
- (Profile) A JSON file that lists the form style name and numbering format applied to each role. The built-in forms are specified by the names `chapter` and `flat`
- (Summary box) A pale shaded box that holds the summary lines of a document, a chapter or a section. It is written as `(요약 상자: sentence)` directive lines in the manuscript and used only in a job where the user chose it in step 1
- (Review renderer) A program that draws a document as a PDF and page PNGs for review (rhwp, LibreOffice). It approximates the layout of Hangul and Word

## Setup

```bash
pip install "python-hwpx>=7.3.1,<8" "python-hwpx-automation>=8.3.1,<9" python-docx lxml pillow openpyxl fonttools
```

- (Install environment) Use what the execution environment already has first, and install anything new in a location that suits the kind of execution environment
    - (Existing dependencies first) Before installing, check the version and operation of the packages and programs the execution environment already has (Python packages, rhwp, LibreOffice, fonts, poppler, and so on). When they meet the requirements of this section (version range, required features, a passed render test, and so on), use them as they are and skip the install
    - (Keeping existing dependencies) In an environment that persists after the session (a personal desktop, a container environment that stays in use while a service is maintained, and so on), leave an existing package or program that does not meet the requirements as it is. Install the required version in an isolated environment for this work (a virtual environment, a conda environment, and so on) or in a separate folder and use it from there. Replacing the existing version can break other work that depends on it
    - (Isolated install) In an environment that persists after the session, such as the user's computer, install new packages and programs into an isolated environment for this work (a virtual environment, a conda environment, and so on) and into per-user paths. In a disposable execution environment that is discarded when the session ends, install directly in whatever way that environment allows
    - (System changes) An install that changes the whole execution environment, such as one through the operating system package manager, with administrator rights, or with an option that turns off the package protection of the system Python, runs directly in a disposable execution environment. In an environment that persists after the session, present what will be installed and the commands to the user and run them after the user allows it
    - (Environment check) Check directly in the execution environment whether it is disposable and which operating system, package manager, and rights it has. Ask the user when this is hard to judge
- Install python-hwpx and python-hwpx-automation within the ranges of the command above. Both packages remove public names only at major boundaries, and the scripts' behavior was verified on the lower-bound versions (python-hwpx 7.3.1, python-hwpx-automation 8.3.1). When a version already installed in the execution environment is within the range, use that version. If an installed version is outside its range, the script prints the install command and stops. In that case install a version within the range by the rules of the install environment item above
- (Failure in the HWPX steps) If an HWPX step (build, form, skeleton, export, fill, memo, check) stops on a python-hwpx error or the render review finds a defect, install the lower-bound versions with `pip install "python-hwpx==7.3.1" "python-hwpx-automation==8.3.1"` and run the step again. In an environment that persists after the session, change the version of a package that was already there only inside an isolated environment. If the rerun also fails, fix only the failing call site and state the fix in the final report
- (Deprecation warnings) If a DeprecationWarning line appears in the run output, continue the work and quote its text verbatim in the final report
- For the other packages, use the versions the execution environment already has and install the latest versions of the missing ones
- If an API difference in the other packages breaks a script, update the failing call site to the API of the version in use
- Pinning a version is the last resort when the script cannot be updated. If pinned, state the reason in the final report
- In an environment where the skill folder is read-only and the scripts need changes, copy the whole skill folder to a writable path. From then on, run the commands with scripts/report.py of the copy
- Review rendering needs a renderer. For HWPX, obtain rhwp as the default renderer and use LibreOffice with H2Orestart as the fallback renderer when rhwp cannot be obtained. DOCX uses LibreOffice. The principles for obtaining rhwp, the command set check, and the render test are in references/renderers.md
    - (rhwp origin) The official rhwp repository (https://github.com/edwardkim/rhwp) and the distribution routes that repository points to
    - (Existing executable first) When an rhwp that the execution environment already has passes the render test, use it as it is whatever its version and skip obtaining
    - (Route order) A newly obtained rhwp is the latest stable version. Try downloading the prebuilt executable of the official release first, and when that fails go on to installing with a package manager and then to building from source, in that order. Each time, check the official guidance for the latest stable version and the distribution method at that time
    - (Judging failure) Download the prebuilt executable directly from the release asset addresses. Count this route as failed after making every attempt listed under the failure rule in references/renderers.md
    - (Placement and check) Put the executable in a location that render searches automatically (scripts/rhwp/, PATH, ~/.local/bin, the cargo install folder) or pass it with `--rhwp path`. Right after obtaining it, check the command set in the help and run the render test
- (PNG mode) The HWPX render method that writes a PDF holding the page PNG output of rhwp in page order. Apply it only when the user asks for it or chooses it in the planning questions of step 1. It is off by default. Work that applies it passes `--png-mode` to every render of an HWPX. The requirement, when to confirm it, and how to obtain a suitable executable are in the PNG mode section of references/renderers.md
- Page PNGs need poppler (pdftoppm). Without it render produces only the PDF
- The built-in forms use 나눔고딕 (NanumGothic), with 나눔바른고딕 (NanumBarunGothic) only for flat headings. For both fonts, only the NAVER release has Hanja. Check installation and Hanja coverage with `fonts` and set up downloads and substitute fonts with `fonts --setup`. The font policy is in references/renderers.md
- The start order below is fixed for work that produces a document. Obtaining the renderers and running the render tests come before the planning questions of step 1. Work that only produces a manuscript (export, docx2md, xlsx2md) only installs the dependencies
    - The review in step 4 is where the working context is fullest with the manuscript and typesetting results. Obtaining a renderer at that point fails more often because attempts get cut short and are given up early. Obtaining and testing at the start leaves time to resolve the causes of failure
    1. Install the dependencies (the pip command above)
    2. Install LibreOffice, the Nanum fonts, and poppler (references/renderers.md, DOCX renderer). Installing a Nanum release with Hanja first (an operating system package, the NAVER release, and so on) keeps item 3 from downloading a release without Hanja
    3. Prepare the fonts (`fonts --setup`)
    4. Run the DOCX render test (references/renderers.md, DOCX renderer)
    5. Obtain the HWPX renderer and run the render test (references/renderers.md, Obtaining an HWPX renderer)
    6. Ask the planning questions of step 1
- If obtaining the HWPX renderer moves to a route that needs compiling (a source install by a package manager, a source build, and so on), run the build as a background process detached from the session and ask the planning questions of step 1 while it builds. Compiling takes longer than downloading an executable. For HWPX output, confirm that the HWPX render test passes before the typesetting of step 3. If the build has not finished by then, first pass the render test with the fallback renderer, and run the render test again with rhwp after the build finishes
- (rhwp permission denial) If the permission check of the execution environment refuses a command that downloads, installs, or runs rhwp, stop obtaining rhwp at that point. Then ask the user whether to allow downloading and running rhwp. Before the answer, do not run the render test of the fallback renderer or work on the manuscript, typesetting, or review. The criteria that separate a permission denial from a network failure are in references/renderers.md, Permission denial handling
    - (Why ask) Only the user's permission lifts a permission denial. Moving to the fallback renderer without asking takes away the user's chance to allow it
    - (What stops) Also stop trying to get the same rhwp code through another route (a package manager install, a source build, another download tool, and so on). Setup items unrelated to rhwp continue
    - (When to ask) For a denial at item 5 of the start order, put the question first in the planning questions of step 1. Even when the planning questions are skipped (run immediately, or the request answers every item), send the permission question on its own. For a denial at a later step, ask when it occurs
    - (After the answer) If the user allows it, start obtaining rhwp again from the beginning. If the user does not allow it or does not answer, end the attempt to obtain rhwp and run the render test with the fallback renderer

## Commands

| Request | Command |
|------|------|
| Report with chapters | `build manuscript.md output.hwpx --profile chapter` (for DOCX, `output.docx`) |
| Report without chapters | `build manuscript.md output.hwpx --profile flat` (for DOCX, `output.docx`) |
| Report on a user form (HWPX only) | `skeleton form.hwpx skeleton.hwpx`, then `build manuscript.md output.hwpx --profile skeleton.profile.json --skeleton skeleton.hwpx` |
| Save a built-in form as an empty file | `form chapter form.hwpx` or `form flat form.hwpx` |
| Fill form blanks (HWPX only) | `fill document.hwpx replacements.json [-o output.hwpx]` |
| View an existing HWPX | `export document.hwpx manuscript.md [--image-dir folder]` |
| Manuscript for re-editing an existing HWPX | `export document.hwpx manuscript.md --profile chapter` (levels restored. Figures, footnotes, and super/subscripts are not restored) |
| Convert DOCX to a manuscript | `docx2md document.docx` to print paragraph types, then `docx2md document.docx manuscript.md --map mapping.json` |
| Convert XLSX to a manuscript | `xlsx2md table.xlsx manuscript.md [--allow-wide]` |
| Visual review | `render document.hwpx [--engine auto\|rhwp\|soffice] [--rhwp path] [--outdir folder] [--png-mode]`, `render document.docx [--outdir folder]` |
| Structure check | `check document.hwpx [--expect "--expect-min-tables 2"]` (schema, image manifest consistency, rhwp verify), `check document.docx` (structure summary) |
| Part build (review of a large document) | `build manuscript.md --profile PROFILE --part list` to see the part list, then `build manuscript.md part.hwpx <the same options as the full build> --part N` (references/segment-review.md) |
| TOC static conversion (after delivery) | `toc-static SUBMITTED_FILE [--scope item,...\|all] [-o output] [--profile profile]` (TOC static conversion section) |
| Insert memos (HWPX only, on user request) | `memo document.hwpx memos.json [-o output.hwpx]`; list memos with `memo document.hwpx` (Memos section) |
| Font check | `fonts`, `fonts --setup` |

build options

- The output path extension (.hwpx, .docx) decides the output format. If the output path is omitted, `--format hwpx|docx` (default hwpx) and the manuscript file name decide it
- (`--profile chapter|flat|profile.json`) Required. DOCX accepts only chapter and flat
- (`--page-break chapter|section|none`) The heading unit that starts a new page. chapter starts a new page at each chapter (`#`), and section at each chapter and section (`##`). none breaks pages only at `---` lines. Default chapter
    - (flat) `#` is the single document title, so chapter breaks pages only at `---` lines, the same as none. section starts a new page at each N. heading (`##`)
- (`--long-table engine|split`) How tables over 25 rows including the header rows (long tables) are handled. engine splits one table at page boundaries and repeats the unit row and header rows on every page. split divides it into several tables, each with the header row. Default engine
- (`--cell-break`) Splits every table by cell at page boundaries. A split by cell breaks the table only between rows, so each cell stays on one page. Default OFF. Set it only when the user chose the fully automatic level of cell fitting in step 1. The page boundary line that sets the split per table is in the Tables section of references/manuscript.md
- (`--footnote-merge square|section|chapter|document`) Source footnote merging. Footnotes with the same text inside the scope become one footnote, and the later citation positions show the number of that first footnote. The scope is □ (square), section (section), chapter (chapter), or the whole document (document). Default OFF. Set it only when the user chose merging or merging with omission in step 1 (the source footnote inheritance section of references/manuscript.md)
- (`--footnote-repeat number|omit`) How a citation position merged by source footnote merging is shown. number shows the first footnote number and omit shows no number. Default number. Set it together with `--footnote-merge`. Set omit only when the user chose merging with omission in step 1
- (`--footnote-page-dedupe`) Same-page footnote cleanup. When two or more footnotes with the same text fall on one page, the first is kept and the later ones are left out. Pages are read from the page layout of the review renderer. Default OFF. Set it only when the user chose on in step 1 (the same-page footnote cleanup section of references/manuscript.md)
- (`--footnote-space`) Footnote spacing. Puts one space after the footnote number and aligns the second line with the start of the text after the space. Default OFF (the text follows the number with no space). Set it only when the user chose one space in step 1 (the Object placement section of references/layout.md)
- (`--keep-next on|off`) The keep-with-next setting of headings and □ lines. on keeps the setting that holds a heading or a □ line on the same page as the content below, and off removes it. Default on. Set off only when the user chose off in step 1. It applies to the built-in forms, and a user form keeps the settings of its own styles
- (`--widow-orphan`) Widow and orphan control. Writes to the heading styles and the body level styles (□, ○, -, ㆍ, ※) the setting that keeps the first or the last line of a paragraph from standing alone on another page. Default OFF. Set it only when the user chose on in step 1. It applies to the built-in forms, and a user form keeps the settings of its own styles
- (`--source-layout auto|break|inline`) Line layout of table and figure source rows. auto typesets the line breaks written in the manuscript, break puts each source on its own line, and inline joins them into one line. Default auto. Pass break when the user chose fixed line breaks in step 1, and inline when the user chose fixed joining (Attached lines section of references/manuscript.md)
- (`--merge auto|explicit|none`) How table cells are merged. auto merges consecutive identical values in leading label columns and the `^` and `<` directives, and explicit merges only the directives. Default auto
- (`--numbered-square`) Prints `□ 1. title` lines as numbered headings without the □ bullet. When the title wraps to two lines, the second line aligns with the text after the number
- (`--page-number`) Footer page number `- N -` at center. Default OFF, so that page numbers do not clash when several documents are combined into one
- (`--toc`) Inserts a table of contents at the front. Default OFF
    - (`--toc-scope item,...`) TOC scope. Default `chapter,section,table,figure` (chapters, sections, tables, figures). The items that can be added are `subsection` and `ganada` (가나다 headings). Pass the answer received in step 1
    - `table` and `figure` are tables and figures that have captions. A list of tables and a list of figures follow the TOC, each on a new page
    - A scope with no heading items (such as `table,figure`) has no page with the TOC title alone. The list of tables or the list of figures takes the first page
    - Entries are the text, a dotted tab, and the page number. Page numbers are written only when `--page-number` is also given
    - A TOC with page numbers attaches a bookmark to every listed item and writes each page number as a page reference field to that bookmark (TOC section of references/layout.md)
    - (`--toc-pages bookmark|rhwp|soffice`) TOC page number method. bookmark writes bookmarks and page reference fields; rhwp and soffice write, as plain text, the page numbers calculated from that renderer's page layout. Default bookmark. Pass together with `--toc` and `--page-number`. rhwp applies to HWPX, soffice to HWPX (H2Orestart extension) and DOCX, and a DOCX is always calculated with LibreOffice. Set it only when the user chose renderer page numbers in step 1
    - Forms without TOC styles (including flat) skip the TOC with a warning
- (`--cover "title=title;subtitle=subtitle;date=date;org=organization"`) Cover page. Default OFF. Title 24pt bold, subtitle 16pt, date 14pt, organization 16pt bold, centered
    - If a long title risks pushing the cover past one page, adjust only the cover values in config.py (the blank line counts and font sizes whose names start with COVER_)
- The cover and TOC go in a front section and the body starts a new section. Body page numbers start at 1
- (`--binding`) Binding page alignment. Default OFF. The cover, TOC, body, and chapters that start a new page start on odd pages, and the even pages between them are blank pages without a page header, footer, or page number. Set it only for a document the user chose it for in step 1
    - (Condition) Set it with `--page-break chapter` or `section`. build stops with an ERROR when it is set with `--page-break none`
    - (HWPX) A blank page follows the cover, and the blank pages after the TOC and before chapters are inserted only where the rhwp page layout shows they are needed. Blank pages count as pages, so the page numbers of later pages continue
    - (DOCX) The TOC, body, and chapters start with odd-page section breaks. Word inserts the blank pages when printing and saving as PDF, and the editing view does not show them
    - (Edits after typesetting) A blank page in HWPX is a paragraph placed by the page layout at typesetting time. After the manuscript is edited, build again to place the blank pages anew
    - Left out of a part build (`--part`)
- (`--header "text;align=LEFT|CENTER|RIGHT"`) Page header. Default OFF. Alignment defaults to right. Applies only to the body section. build stops with an ERROR on any other alignment value
- (`--skeleton skeleton.hwpx`) Skeleton extracted from a user form (HWPX only)
- (`--labels labels.json`) Label file for a document in another language (Labels section below). Default OFF (Korean labels)
- (`--part list|N|N-M`) Part build. A part is a manuscript range that starts on a new page (at a heading set by `--page-break` and at the element after a `---` line). list prints only the part list, and N and N-M produce a review part file typeset from those parts only. Default OFF. Set it only for a document reviewed by part in step 4
    - The heading numbers and the footnote start number of a part file are the same as in the full document, and the cover and the TOC are left out. Guide pages come before and after the part, and the `Part build:` line of build says where they are
    - Give an output path in the review folder. The contents and the procedure are in references/segment-review.md

The fill replacement JSON has the form `{"replace": {"old text": "new text"}, "cells": {"label > right": "value"}}`. A `cells` key finds the table cell that contains the label text and then points to the cell reached by moving in the given directions (left, right, up, down). Directions can be chained with `>` (for example `"합계 > down > right"`). Label text is matched with spaces ignored. If the label text appears in more than one table cell of the document, the target cell cannot be determined and fill reports it as failed, so use text that appears only once as the label. `replace` changes text within a span of body paragraph text that shares one character shape. Text in table cells, headers, and footnotes is outside the scope of `replace`, and if the search text appears only in such places, python-hwpx prints a warning line.

When applying a user form or the formatting of another document, or filling the blanks of a form, first look at the formatting before and after the place to fill, work out the role of the place (header, body, total and so on), and apply formatting that fits that role and reads naturally with what surrounds it. When taking the formatting of a neighboring place, check whether applying it unchanged to the place to fill reads naturally (adding a body row with plain text and a plain outline under a header row that is bold with a thick outline, and so on). After applying it, check in the rendered PNGs that the place reads naturally with what surrounds it.

The `--expect` value of check is passed as is to rhwp verify as its expectation arguments. Wrap condition values that contain spaces in single quotes (for example `--expect "--expect-contains '가상 기획 수치'"`). Table count conditions also count summary boxes and the one-column tables that hold figures. The text-contains condition (`--expect-contains`) searches body paragraphs and table cell text. Footnote and caption text are outside its search scope. Expectations are checked only when rhwp is available and `--expect` is given. HWPX check returns exit code 1 if there is any schema issue, image manifest mismatch, or failed expectation.

## Procedure

- Create and edit documents only with the scripts/report.py commands. The commands keep the form's styles, bullets, and numbering references intact in the document
- When an error occurs, use its message to find the cause in the manuscript, the profile, or the script and fix it. If generating a built-in form fails, first check the python-hwpx version and installation

1. (Plan) Ask the user all of the following at once and continue after the answers. Do not ask again about items the request already answers. If the user explicitly says to run immediately, proceed with the defaults. Even then, do not skip the rhwp permission question (rhwp permission denial in Setup)
    - (rhwp permission) If an rhwp command was refused by a permission check during setup, put this question first in the list. Present the refused command, the rhwp repository (https://github.com/edwardkim/rhwp), and the commands that run once allowed (the commands of the route in use at that time, such as downloading an executable, installing with a package manager, fetching and building the source, and running rhwp). A question that names the source and the commands makes the scope of the user's permission clear. On the render test result line, mark HWPX as awaiting permission
    - (Output format) HWPX (Hangul) or DOCX (Word). Work on a user form is HWPX only. Recommend choosing one format. Producing both repeats the rendering review and fixes for each format, which uses more of the working context and can lower review quality. If the user wants both, state this in one line and proceed
    - (PDF copy) Ask whether to deliver a PDF with the document. No PDF by default. Give the following notice with the question
        - The PDF is an approximate rendering drawn by the review renderer, so it may look different from Hangul or Word
        - A PDF of an HWPX document is likely to contain display defects in line breaks, spacing, and page breaks
    - (PNG mode) Ask when the work produces an HWPX. Choose one of off (default, the PDF of the HWPX comes from the PDF output command of rhwp) and on (the PDF holds the page PNG output of rhwp in page order. Each PDF page is one image, so the quality when zoomed in is set by the resolution of the page image). When the user chooses on, run the render test right after the answer as the PNG mode section of references/renderers.md describes
    - (Purpose) chapter for a chaptered document of a full report. flat for a standalone document or a partial manuscript to insert into a full report. A cover is optional regardless of purpose. A TOC is optional in chapter. flat has no TOC styles, so the TOC is skipped
    - (Form contrast) Show this when asking about the purpose. chapter sets the 제N장, N.N, N.N.N, and 가. headings in NanumGothic bold and restarts caption numbers in each chapter (표 1-3). flat sets the document title, N., and N.N headings in NanumBarunGothic bold and the 가. headings in NanumGothic bold, and numbers captions continuously through the document (표 3). The body levels □, ○, -, ㆍ, ※ and the body font NanumGothic are the same in both forms. Only chapter has TOC styles
    - (Page breaks) Choose chapter (default), section, or none. build reports the number of short sections with fewer than 8 elements on a `HITL: [page-break]` line
        - (chapter) Starts a new page at each chapter. In flat, the same as none
        - (section) Starts a new page at each chapter and section. Each page that holds a short section ends with a large blank area
        - (none) Breaks pages only at `---` lines
    - (Long tables) How tables over 25 rows including the header rows are handled. Choose engine (default) or split. build reports those tables on a `HITL: [long table]` line
        - (engine) Splits one table at page boundaries and repeats the unit row and header rows on every page
        - (split) Divides the table into several tables, each with the header row
    - (Source footnote inheritance) How a footnote that cites the same source again is written. Choose off (default), short form, merging, or merging with omission. When the user chooses short form, merging, or merging with omission, also ask the scope (□, section, chapter, whole document). The notation rules are in the source footnote inheritance section of references/manuscript.md
        - (off) Every footnote gives the full source
        - (short form) Only the first footnote in the scope gives the full source, and later footnotes are shortened, as in `기관명(연도), 앞의 보고서`
        - (merging) The scope keeps one footnote per source, and later citation positions show that footnote number again. The number uses the cross-reference function of Hangul and Word
        - (merging with omission) The scope keeps one footnote per source at the first citation position, and later citation positions show neither a footnote nor a number. No cross-reference function is used, so the document looks the same in an editor version that cannot show footnote number cross-references
    - (Same-page footnote cleanup) What to do when two or more footnotes for the same source fall on one page. Choose off (default) or on. The choice is independent of source footnote inheritance. The criteria are in the same-page footnote cleanup section of references/manuscript.md
        - (off) Every footnote of the manuscript is typeset, whatever the page layout
        - (on) Each page keeps only the first footnote, and the later footnotes and their numbers are left out. A document with merging under source footnote inheritance shows the number of the kept footnote at the position left out
        - (renderer dependence notice) With the on choice, tell the user that pages are read from the page layout of the review renderer. Where the page boundary in Hangul or Word differs from the renderer, a duplicate footnote may remain, or the footnote of a citation left out may fall on the page before. When the request already turned the option on and this question is skipped, give the same notice in the step 1 response
    - (Footnote spacing) The space between a footnote number and the footnote text. Choose no space (default) or one space. The typesetting method is in the Object placement section of references/layout.md
        - (no space) The text follows the footnote number directly (`1)text`)
        - (one space) One space follows the footnote number (`1) text`). A footnote of two or more lines starts its second line at the start of the text after the space
    - (Source line layout) How sources are arranged when one table or figure has two or more. Choose automatic (default), fixed line breaks, or fixed joining. The criteria are in the Attached lines section of references/manuscript.md
        - (automatic) Picks the arrangement that fits the length and number of sources for each table and figure
        - (fixed line breaks) Puts each source on its own line and aligns the second and later sources with the start of the first one
        - (fixed joining) Writes all sources on one line, separated by `;`
    - (Source omission judgment) How sources are handled in sections where a source is not customary (business overview, summary, To-Be, future plans, expected effects, methodology and so on). Choose off (default) or on. The criteria are in the Attached lines section of references/manuscript.md
        - (off) Every statement based on external material gives its source
        - (on) While writing the manuscript, the model leaves out the sources of those sections after weighing their content and the document's conventions
        - (risk notice) Present the risks of missing sources (a statement based on external material may remain without a source) and untraceable sources (readers cannot follow the statement back to its source material) with the on choice. When the request already turned the option on and this question is skipped, give the same notice in the step 1 response
    - (Line tidying) How far to go in tidying cases such as a paragraph or table cell with only 1-2 characters on its last line. Choose no tidying (default), shorten the wording, or ratio and letter spacing adjustment. The criteria are in the Typesetting adjustment section of references/layout.md
        - (no tidying) Leaves those lines as they are
        - (shorten the wording) Shortens the wording as long as the meaning stays the same
        - (ratio and letter spacing adjustment) Adjusts the ratio and letter spacing of the paragraph or table within a narrow range, and shortens the wording when that does not solve it
    - (Line tidying margin) How many characters of margin to keep at the line end in the rendered PNGs. It is a sub-option of line tidying, and the question says so. Ask it in the same group of questions as line tidying, and apply the answer when the user chose shorten the wording or ratio and letter spacing adjustment for line tidying or chose strict for the page fill level. Choose base (default), +1 character, +2 characters, +3 characters, +4 characters, or free input. A larger margin makes a character less likely to wrap to the next line in Hangul and Word, and it raises the number of lines to tidy
        - (base) 2 characters in a paragraph, 1 character in a table cell
        - (+1 character) 3 characters in a paragraph, 2 characters in a table cell
        - (+2 characters) 4 characters in a paragraph, 3 characters in a table cell
        - (+3 characters) 5 characters in a paragraph, 4 characters in a table cell
        - (+4 characters) 6 characters in a paragraph, 5 characters in a table cell
        - (free input) The user enters the number of characters (±N) to add to or subtract from the base. 2+N characters in a paragraph, 1+N characters in a table cell. The lower limit is -1 character, where the table cell margin reaches 0 characters
        - (input below the lower limit) Apply the lower limit. State the applied value in the response right after the input
        - (excessive input) Apply as entered an input that falls outside a sensible range given how many characters one line of a paragraph or table cell holds. State the expected effects (more lines to tidy, heavier shortening of the wording and so on) in the response right after the input
    - (One-line setting) Whether to add the one-line setting of Hangul to the means of line tidying. It is a sub-option of line tidying, and the question says so. Ask it in the same group of questions as line tidying, and apply the answer when the user chose shorten the wording or ratio and letter spacing adjustment for line tidying or chose strict for the page fill level. Choose off (default) or on. The criteria are in the Typesetting adjustment section of references/layout.md
        - (relation to line tidying) Line tidying is the adjustment that tidies cases such as a line where only 1-2 characters carry over, and the one-line setting is one of its means. It is a setting by which Hangul calculates the spacing between the characters of each target line and fits the line on one line
        - (off) Only the means of the level chosen for line tidying are used
        - (on) The one-line setting is the first means of line tidying for the paragraphs, table cells (amount cells and so on) and rows attached to tables and figures (source rows and so on) to fit on one line. The means of the level chosen for line tidying are used on the other target lines and at a place with an unnatural squeeze
        - (squeeze notice) With the on choice, tell the user that text that runs far over the line may overlap or look narrow. Also tell the user that every place it was applied is checked in the rendered PNGs and that a place with an unnatural squeeze is switched to the means of the level chosen for line tidying
        - (format notice) With the on choice, tell the user that HWPX stores it as the one-line setting of Hangul and DOCX stores it as a character width ratio calculated at build time
        - (when the question is skipped) When the request already chose on and this question is skipped, give the two notices in the step 1 response
    - (Line spacing adjustment) Whether to adjust the line spacing to tidy cases such as a page with only 1-2 lines carried to the next page. Choose off (default) or on. The criteria are in the Typesetting adjustment section of references/layout.md
        - (off) Typesets every paragraph with the line spacing of the form styles
        - (on) Adjusts the line spacing within a narrow range, only for pages, paragraphs and tables where the page fill is uneven
    - (Cell fitting) How far to go in placing a table that meets a page boundary so that no cell splits across two pages. Choose off (default), semi-automatic, or fully automatic. When the user asks for cell fitting without naming a level, use semi-automatic. The criteria are in the Typesetting adjustment section of references/layout.md
        - (off) Keeps each whole table on one page and handles long tables as chosen in the long table item
        - (semi-automatic) Reviews the rendered PNGs for each table that meets a page boundary and chooses a split and a table line spacing that keep the cells whole
        - (fully automatic) Splits every table by cell at page boundaries. The per-table adjustment is done only for a table with a page that holds only header rows with no body row, or only source rows
    - (Keep with next) Whether to apply the paragraph setting that holds headings and □ lines on the same page as the content below. Choose on (default) or off. Ask in work that uses a built-in form, and a user form keeps the settings of its own styles
        - (on) Hangul and Word place a heading or a □ line on the same page as the first line of the content below
        - (off) Headings and □ lines are placed at a page boundary like ordinary paragraphs. A heading at the end of a page is adjusted with the means of the page fill at the review step
        - (renderer dependence notice) With both choices, tell the user what differs when the HWPX review renderer leaves this setting out of its page layout. With on, a page-end heading is placed differently in the rendered PNGs and in Hangul, and with off the page layout of the rendered PNGs and of Hangul become the same, which makes the review accurate
        - (review load notice) With the off choice, tell the user that the work and time of the review step grow, because a heading at the end of a page is adjusted page by page with the means of the page fill. When the user asks why on is the default, answer with this content
        - (when the question is skipped) When the request already chose off and this question is skipped, give the two notices in the step 1 response
    - (Widow and orphan control) Whether to apply the paragraph setting that keeps the first or the last line of a paragraph from standing alone on another page. Choose off (default) or on. Ask in work that uses a built-in form, and a user form keeps the settings of its own styles
        - (off) A paragraph splits by line at a page boundary. One or two lines carried to the next page are adjusted with the means of the page fill at the review step
        - (on) Hangul and Word move lines of heading and body level (□, ○, -, ㆍ, ※) paragraphs to the next page so that no single line stands apart
        - (page fill notice) With the on choice, tell the user that blank lines remain at the bottom of a page whose lines were moved
        - (renderer dependence notice) With the on choice, tell the user that when the HWPX review renderer leaves this setting out of its page layout, the page layout of the rendered PNGs differs from Hangul and the review is less accurate from that page on
        - (review load notice) With the on choice, tell the user that the work and time of the review step grow, because the layout differences between the rendered PNGs and Hangul are judged paragraph by paragraph
        - (when the question is skipped) When the request already chose on and this question is skipped, give the three notices in the step 1 response
    - (Page fill level) How far to go in filling the page bottom and the line ends. Choose standard (default) or strict. The page fill and its review are done at both levels. When the user chooses strict, read references/page-fill-strict.md right after the answer and apply its added criteria together. Write `Page fill: standard` or `Page fill: strict` in the step 1 response
        - (standard) Adjusts so that two facing pages fill evenly, as long as the content still reads well
        - (strict) Adjusts the length and wording of the statements, the size and position of tables and figures, the line spacing, and the ratio and letter spacing until every page except the cover and the TOC meets the pass criteria for the page bottom and the line ends
        - (notice of the items applied under strict) With the strict choice, tell the user that engine for long tables, semi-automatic cell fitting, the line spacing adjustment on, and the ratio and letter spacing adjustment of line tidying apply whatever the answers to those items
        - (cost notice for strict) With the strict choice, tell the user that it uses more tokens and takes more time, and that the ratio and letter spacing adjustment changes the glyph shapes of some paragraphs and tables
        - (renderer requirement notice) With the strict choice, tell the user that the adjustment and the check go by the page layout of the review renderer. A format without a renderer proceeds as standard, and the reason is stated
        - (when the question is skipped) When the request already chose strict and this question is skipped, give the notices above in the step 1 response
    - (Page bottom margin) How many lines of margin to keep at the page bottom in the rendered PNGs. It is a sub-option of strict under the page fill level, and the question says so. Ask it in the same group of questions as the page fill level, and apply the answer when the user chose strict. Choose base (default), +1 line, +2 lines, +3 lines, +4 lines, or free input. A larger margin leaves more empty space at the page bottom. With no answer, apply base
        - (base) 1 line
        - (+1 line) 2 lines
        - (+2 lines) 3 lines
        - (+3 lines) 4 lines
        - (+4 lines) 5 lines
        - (free input) The user enters the number of lines (±N) to add to or subtract from the base. 1+N lines. The lower limit is -1 line, where the page bottom margin reaches 0 lines
    - (Use of the page bottom margin) How the number of lines of the page bottom margin is applied. It is a sub-option of strict under the page fill level, and the question says so. Ask it in the same group of questions as the page fill level, and apply the answer when the user chose strict. Choose allow (default) or reserve. With no answer, apply allow
        - (allow) Allows empty space at the page bottom up to the chosen number of lines. A page counts as filled when its empty space is within that number. This includes a page filled down to the bottom in the rendered PNGs
        - (reserve) Fills each page while reserving the chosen number of lines of empty space at its bottom. The last line of a page is less likely to move to the next page in Hangul and Word, and more empty space stays at the page bottom than with allow
    - (Summary box) Whether to add an Executive Summary, a pale shaded box that holds the key content of the document, a chapter or a section as summary lines. Choose off (default) or on. With on, also ask for the unit, the placement scope and the position. The choices are the same in both built-in forms and both output formats. The notation and the writing criteria are in the Summary box section of references/manuscript.md
        - (off) Typesets the body only, without summary boxes
        - (on) Places a box of three summary lines by the unit, placement scope and position chosen
        - (Unit) The range one box summarizes. Choose the whole document (default, one box in the document), chapter, section, or another level the user names. A flat document has no chapters, so chapter there is the same as the whole document
        - (Placement scope) Ask when the unit is chapter, section or another level. Choose all (default, a box in every chapter or section of the unit), model judgment (the model picks the chapters or sections that need a summary and places the boxes after the user approves), or user selection (boxes only in the chapters or sections the user names)
        - (Position) Choose top (default, the start of the target) or bottom (the end of the target)
        - (Box title) A title shown in large type above the box. A box that is not right under the heading line of its target (such as the whole-document box at the top of a chapter document and a whole-document box at the bottom) gets `< Executive Summary >` (default). The text is wrapped in angle brackets with one space inside each bracket. The user can change the text or leave the title out. A box right under the heading line of its target is typeset without a box title
        - (Who writes summary lines) The model writes the summary lines from the body and enters them in the manuscript as directive lines. When the text the user provides has content that corresponds to an Executive Summary, judge by the context and move that content into the summary lines (the Summary box section of references/manuscript.md). Do not ask the user to write manuscript notation. Item symbols such as ◇ in text the user provides are typeset by the manuscript level rules and have nothing to do with summary boxes
    - (Image generation) Whether to make new figures (diagrams, charts, illustrations and so on) that carry the message of the body text and insert them in the manuscript. Choose off (default) or on. Present the sub-options (image production location, diagram style, diffusion model images, diffusion model range, image color) as choices in the same group of questions as this item and ask them all at once. When the user chooses on, read and apply the Image Generation section and the Image Review and Insertion section of references/images.md right after the answers arrive
        - (off) Builds figures from the image files and URLs the user provided for insertion and the images secured in the way chosen in the image extraction and collection item
        - (on) Fixes an image list with the user, then makes the figures and inserts them
        - (Volume notice) With the on choice, state that figures count toward the page count of the document
        - (When on is chosen) Read and apply the Image Generation section and the Image Review and Insertion section of references/images.md after the answers arrive. This list holds what the questions need (reading before the questions takes up working context and lengthens the questions)
        - (Production standards files) references/image-flat.md, references/image-dimensional.md and references/image-diffusion.md are read right before production by the execution unit that makes the images. A main session that delegated production does not read them (references/images.md names the execution unit)
    - (Image production location) The execution unit that makes the images. It is a sub-option of on under image generation, and the question says so. Ask it in the same group of questions as image generation, and apply the answer when the user chose on. Choose subagent delegation (default, recommended) or main session production (not recommended)
        - (subagent delegation) A separate execution unit that does not share the current conversation history and reads and writes the files of the working folder (the subagent feature of the execution environment, a separate session that shares the working folder, and so on) makes the images. The records of image production stay in the separate execution unit, so the working context of the main session stays on the manuscript and typesetting
        - (main session production) The main session makes the images. The records of image production take up the working context of the main session, so the quality of text, figures and typesetting can drop together
        - (Checking the means) Check the delegation means of the execution environment before asking (the execution unit has to read the brief and the standards file and save the output files in the working folder). In an execution environment without a means, mark the reason on the delegation choice and present main session production as the default
    - (Diagram style) The look of diagrams and charts drawn with code. It is a sub-option of on under image generation, and the question says so. Ask it in the same group of questions as image generation, and apply the answer when the user chose on. Choose flat (default), dimensional, user-designated means or off. In the question, state that code drawing fits figures that carry information that must be exact, such as terms, values and relations
        - (flat) Flat diagrams and charts built from solid fills and simple shapes
        - (dimensional) Diagrams that show depth with overlapping color areas, soft shadows and 3D shapes
        - (user-designated means) Figures made in the style of a drawing skill or tool that the user names. The user enters the name of the means with the choice
        - (off) Makes only diffusion model images, without code drawing
    - (Diffusion model images) Whether and how to use photo-like or illustration-like images drawn by an image generation model. It is a sub-option of on under image generation, and the question says so. Ask it in the same group of questions as image generation, and apply the answer when the user chose on. Ask it as an item separate from the diagram style, and one document can use both means. Choose off (default), placeholder or external route generation. In the question, state that a diffusion model fits example images that show a concept or a mood
        - (off) Makes figures by code drawing, without a diffusion model. Treat an answer that turns both the diagram style and diffusion model images off as image generation off
        - (placeholder) Puts a placeholder figure that holds the generation prompt at the figure position, and the user generates the image and replaces it
        - (external route generation) Generates the image through an image generation skill, MCP tool, API and so on that the user names. The user enters the name of the route with the choice. The cap on regenerating a defective image is three attempts per image, and the user enters another number with the choice
        - (Notice for the external route) With the external route generation choice, state the call cost of the external service and that the prompt is sent outside
    - (Diffusion model range) The range of content put in diffusion model images. It is a sub-option of placeholder and external route generation under diffusion model images, and the question says so. Ask it in the same group of questions as diffusion model images, and apply the answer when the user chose placeholder or external route generation. Choose illustrations without text (default) or text and diagrams included
        - (illustrations without text) Shows scenes, objects and moods without text or values
        - (text and diagrams included) A choice for a high-performance image generation model that draws Korean text and diagrams accurately. The prompt specifies the text to show in the figure and the composition of the diagram
        - (Review notice) With the text and diagrams included choice, state that the review adds a comparison of every character of the result with the body text, and regeneration
    - (Image color) The colors applied to the figures. It is a sub-option of on under image generation, and the question says so. Ask it in the same group of questions as image generation, and apply the answer when the user chose on. Choose default palette (default), form color or user-specified colors
        - (default palette) The default colors set by the style standards
        - (form color) Applies the main color of the user form as the base color. Present it in work on a user form
        - (user-specified colors) The color or palette that the user names. The user enters color codes or color names with the choice
    - (Image extraction and collection) The scope of the features that secure existing images and insert them in the manuscript. Image extraction secures the images carried in the materials the user submitted (HWPX, DOCX, PPTX, PDF and so on), and image collection secures outside images that support the statements of the body text (statistical charts, concept diagrams, site photos and so on) during material research. Ask it as an item separate from image generation. Choose off (default), extraction only, collection only or both. Present the sub-option (image collection location) as choices in the same group of questions as this item and ask it at once
        - (off) Skips both extraction and collection and builds figures from the image files and URLs the user provided for insertion
        - (extraction only) Inserts the images that the user adopts from the candidates extracted from the submitted materials
        - (collection only) Collects outside images whose source quality and usage terms are confirmed by web search and inserts them with their sources
        - (both) Performs image extraction from the submitted materials and collection of outside images by web search together
        - (Images the user provided) Images that the user provided as image files or URLs are separate from image extraction and are handled by the criteria below whichever option is chosen
            - (Purpose) First identify the purpose of the image from the wording of the request and the context of the conversation. Insert an image provided for insertion in the manuscript by the items below, and use an image provided to explain the request (a screenshot, a reference example of a form or design, material to read content from, and so on) as reference for understanding the request and writing the manuscript. Ask the user about an image whose purpose the context does not settle
            - (Selection request) When the user asks for a selection, view all the images provided, then select and insert the images that support the statements of their insertion places and match the terms and values of the body text. When several images carry the same content, select the one with the highest image quality. Apply the selection criteria the user gave first, and present the selected images and the images left out with the reasons
            - (Insertion place) Insert the image at the place the user specified. For an image without a specified place, the model views the image, proposes a place, and inserts it after the user confirms the place in step 2. When no place in the body text connects with the image, or its terms or values differ from the body text, also present that fact and the proposed handling (leaving it out, replacing it, and so on)
            - (Run immediately) In work where the user explicitly said to run immediately, the model decides the purpose, selection, and place, proceeds, and writes them in the final report
        - (Usage rights notice) With each choice that applies extraction or collection, state that the user makes the final confirmation of the usage rights of the images
        - (Meaning of applied) Work with image extraction applied is work where the user chose extraction only or both. Work with image collection applied is work where the user chose collection only or both
        - (Conditions) Perform extraction in work with submitted materials and collection in an execution environment with a web search means. Skip a feature whose condition is not met and tell the user
        - (After the answers) In work with extraction or collection applied, right after the answers arrive, read and apply the section of each applied feature (Image Extraction section, Image Collection section) and the Image Review and Insertion section of references/images.md
    - (Image collection location) The execution unit that collects the images. It is a sub-option of collection only and both under the image extraction and collection item, and the question says so. Ask it in the same group of questions as the parent item, and apply the answer in work with image collection applied. Choose subagent delegation (default) or main session collection
        - (subagent delegation) The records of search results and image viewing stay in the separate execution unit, so the working context of the main session stays on the manuscript and typesetting
        - (main session collection) The main session collects the images
        - (Checking the means) In an execution environment without a delegation means, present the choices in the same way as for the image production location
    - (Alignment markers) If a manuscript the user provides has tables without alignment markers, ask whether to add markers that fit the role of each column. Without markers, unmarked columns get the default alignment (bullet columns left, all other columns center, number and descriptive text columns included). The criteria are in the Tables section of references/manuscript.md
    - (Missing styles in a user form) If build reports with `WARN:` a style missing from the profile, choose among deriving it from a close style, adding a style to the form, or merging into an existing level
    - (Optional elements) Page numbers, TOC, cover, and page header are OFF by default, so ask whether each is needed. Also ask for the cover title, subtitle, date, and organization, and the page header text. Change the page header alignment from right only when the user asks
    - (Binding page alignment) Whether to apply the page layout for double-sided printing and binding. Choose off (default) or on
        - (On) The cover, TOC, body, and chapters that start a new page start on odd pages. The even pages between them are blank pages without a page header or page number, and the total page count grows by the number of blank pages
        - (Target) A document whose chapters start on a new page. A document with page break none has no target, so skip this item
        - (Renderer dependence notice) With the on choice, tell the user that the blank page positions in HWPX follow the rhwp page layout at typesetting time, so where Hangul lays out pages differently the user adds or deletes blank pages in Hangul
    - (TOC scope) When a TOC is inserted, also ask for its scope. The default is chapters, sections, tables, and figures. Offer subsections (N.N.N) and 가나다 headings as examples of items that can be added. The list of tables and the list of figures are generated in the chapter form, which numbers captions per chapter (표 1-1). They list tables and figures that have captions
    - (Bookmark notice) When asking whether to insert a TOC, give the following notice with the question
        - A TOC with page numbers attaches a bookmark to every listed item (heading paragraphs, tables and figures with captions), and each TOC page number follows its bookmark
        - Bookmarks do not show on screen or in print. When content is moved, the bookmark control code must move with it for the page number to keep tracking. The bookmarks of tables and figures sit inside the table, so they move with the table
        - Page numbers are first written as `?`. Hangul calculates the real pages automatically when it loads the document. Word calculates them only after select all (Ctrl+A) then F9
        - Once the output is final, the user can request static conversion, which removes the bookmarks of the chosen items and turns their page numbers into plain text
    - (TOC page number method) Ask when both a TOC and page numbers are inserted. Pick one of bookmark (default), renderer page numbers (rhwp), and renderer page numbers (LibreOffice). If the user picks renderer page numbers, check right after the answer that the chosen renderer is available, following the Page lookup for the TOC page number method section of references/renderers.md. How the numbers are written is in the Table of contents section of references/layout.md
        - (bookmark) Attaches a bookmark to every listed item and writes each page number as a page reference field. Hangul and Word calculate the real pages
        - (renderer page numbers (rhwp)) Writes the page numbers calculated from the rhwp page layout as plain text, without bookmarks and page reference fields. Applies to HWPX
        - (renderer page numbers (LibreOffice)) Writes the page numbers calculated from the LibreOffice page layout as plain text, without bookmarks and page reference fields. Applies to HWPX (H2Orestart extension) and DOCX. A DOCX is calculated with LibreOffice whichever renderer is chosen
        - (renderer dependence notice) With the renderer page number choices, tell the user that the page numbers follow the renderer's page layout at typesetting time, so they can differ from the real pages in Hangul or Word
        - (update notice) With the renderer page number choices, tell the user that Hangul and Word do not recalculate these page numbers
        - (When the question is skipped) If the user's request already asks for renderer page numbers and this question is skipped, put the two notices in the planning reply
    - (Document language and labels) Korean labels by default. If the user wants a document in another language, write a label file with the labels of that language (references/layout.md, Labels) and pass it with `--labels`
    - (Choice items) Present every choice of each item and mark the default with "(default)"
        - (Reason) The user chooses only among the choices the question shows. An item that shows only its default hides the other choices from the user
        - (Many items) Present all choices for every choice item, however many items the questions hold. An item with a recommended default still shows its other choices
        - (Choice description) Describe in one line what each choice changes in the output. Keep option names and build behavior out of the question text
        - (Items outside the question tool) Write them in the response body as a list by item, with all choices, the default mark and the choice descriptions in the same detail as the items in the question tool
        - (Check before sending) Before sending the questions, compare the items and choices in them with the item list of step 1 and add any missing item or choice
    - (Render test results) Report the render test result of each format (engine, pass or fail) in one line with the questions. If a source build is running, add its progress to the same line. For a format without a renderer, also state that its rendering review is skipped and why
2. (Manuscript) Write the Markdown manuscript with the level rules below and the writing rules in references/manuscript.md
    - (Images the user provided) After writing the manuscript, confirm the insertion place of the images provided for insertion by the item on images the user provided in step 1, then insert them
    - (Images) In work with one or more of image generation, image extraction and image collection applied in step 1, fix the lists (image list, extraction candidate list), secure the images (production, extraction, collection) and review them as references/images.md sets, then insert the images that passed the review in the manuscript
3. (Typesetting) Run build and act on each output line prefix
    - (Binding page alignment) When the user chose on in step 1, set `--binding` on every build. On the `Binding page alignment` line of the build output, check the number of blank pages inserted and the odd-page start result for HWPX, and the number of odd-page section breaks for DOCX. An `INFO: [binding page alignment]` line means build could not read the page layout and inserted only the blank page after the cover. Obtain rhwp as references/renderers.md describes and build again; if it cannot be obtained, state that and the reason in the step 5 report
    - (`LINT:`) A manuscript defect. Fix the manuscript and run build again
    - (`HITL:`) A typesetting choice for the user (page breaks, long tables). build prints it only when `--page-break` or `--long-table` is not given, so pass the items decided in step 1 as options
    - (`WARN:`) A typesetting warning such as a missing style or a missing image
    - (`INFO:`) The current width and the no-wrap width (as % of the ○ level width) of tables whose cells wrap and tables with a column width line. Automatic sizing expects cells to wrap, so this line alone is no reason to edit the manuscript. Use its values for column width lines when fixing a column width defect in step 4
    - (Figure size) An `INFO: [figure size]` line gives the final size of a figure whose size an adjustment line changed. Check every figure in these lines in step 4
    - (Summary box) When the user chose on in step 1, compare the `summary boxes` count on the build completion line with the number of summary targets
    - (Paragraph settings and footnote spacing) Set `--keep-next off` on every build when the user chose off for keep with next in step 1, `--widow-orphan` when the user chose on for widow and orphan control, and `--footnote-space` when the user chose one space for footnote spacing
    - (One-line setting) When the user chose on in step 1, compare the `one-line settings` count on the build completion line with the number of paragraphs, cells and attached rows that the adjustment lines of the manuscript point to. A `WARN: [one line]` line names a target whose estimated squeeze is beyond the notice threshold, so check that place first in step 4
    - (Same-page footnote cleanup) When the user chose on in step 1, set `--footnote-page-dedupe` on every build. Check the number of footnotes cleaned on the build completion line (`same-page duplicate footnotes removed`). If an `INFO: [same-page footnote cleanup]` line says the cleanup was skipped for lack of a means of reading pages, obtain the means as described in references/renderers.md and build again. If the means cannot be obtained, or the cleanup was skipped for another reason, put the skip and its reason in the step 5 report
    - (TOC page number method) When the user chose renderer page numbers in step 1, set `--toc-pages rhwp` or `--toc-pages soffice` on every build. Check the format and renderer on the `TOC entries, ... renderer page numbers` line of the build output. An `INFO: [TOC page number method]` line means build could not read the pages and typeset the whole document with the bookmark method. If the reason is a missing lookup means, obtain the means as described in references/renderers.md and build again. If the means cannot be obtained, or an entry has no page, go on with the bookmark method and put this fact and its reason in the step 5 report
4. (Review) Check the structure with check, open the page PNGs made by render, check the review items in references/layout.md, and do a free review. Save the review PDF and PNGs outside the delivery folder with `--outdir`
    - (Renderer) Use the renderers obtained at the start. If render fails because a renderer is missing after the execution environment changed, repeat items 2-5 of the start order in Setup and run render again
    - (Large document) When the first render prints more than 50 pages, read references/segment-review.md before opening the page PNGs and go on with the part review. render prints an `INFO: [Large document]` line for every render of more than 50 pages to point this out. Review each part by rendering the part file made with `build --part`, and after every part has passed, render the full document once and open every page. The review items below in this step apply as they are to the page PNGs of the part files and of the full document
        - (Why) Repeating the full build, the full render and the reading of every page PNG for each fix makes the time and the use of the working context grow with the page count and lowers review quality. A part starts on a new page, so a fix in one part does not change the page layout of the other parts
        - (User choice) When the user gives another page threshold or says whether to apply it, follow the user
    - (Column width defect) Only for a table whose automatically sized column widths show a defect in the rendered PNGs, add a column width line to the manuscript and build again. Judge defects by the review items in references/layout.md. Set its values from the build `INFO:` line with the column width defect steps in the Tables section of references/manuscript.md. Run the first build without column width lines
    - (Binding page alignment) For a document it was applied to, check in the order of the page PNGs that the first pages of the cover, TOC, body, and chapters that start a new page are odd pages, and that the blank pages between them carry no page header or page number. When build printed a `WARN: [binding page alignment]` line, check the first pages of those chapters first. Blank pages are outside the page fill and page fill strength judgments
    - (Page fill) Check that the body text of two facing pages fills each page evenly down to the bottom, and take measures that fill both pages in balance, such as adjusting the size and position of tables, figures and paragraphs, as long as the content still reads well. The criteria are in the Page fill section of references/layout.md
    - (Figure size) Each time you typeset again, open every figure whose size an adjustment line changed in the rendered PNGs and check that it looks natural. For a figure that looks unnatural, lower the value or delete the adjustment line and check again. The criteria for targets, values and the check are in the Typesetting adjustment section of references/layout.md
    - (Line tidying, line spacing adjustment and cell fitting) Do them only up to what the user chose in step 1. Review closely the pages with a line that has almost no margin at its end, the pages whose fill can come apart, and the pages where a table meets the page boundary. The criteria for targets and values are in the Typesetting adjustment section of references/layout.md
    - (Header rows and source rows of a divided table) When a table divided at a page boundary has a page that holds only header rows with no body row, or only source rows, adjust it whatever the cell fitting level. For HWPX, render reports the table and the page in a `WARN:` line. The criteria are in the Typesetting adjustment section of references/layout.md
    - (Page-end headings) For HWPX, render reports in an `INFO:` line or a `WARN:` line a page that ends with only headings or □ lines while the content below starts on the next page. A page in an `INFO:` line is an approximate display of the review renderer, so keep the manuscript, and adjust with the means of the page fill a page in a `WARN:` line and a page found in the DOCX rendered PNGs. In a document with keep with next turned off, Hangul and Word also leave the heading at the end of the page, so render reports every page-end heading in a `WARN:` line. The criteria are in the Page fill section of references/layout.md
    - (Widow and orphan control) For the HWPX of a document with it turned on, render reports in an `INFO:` line a paragraph across two pages whose first or last line stands alone. Hangul moves lines of that paragraph to the next page, so keep the manuscript and leave the blank lines that will remain at the bottom of that page out of the page fill adjustment. The criteria are in the Page fill section of references/layout.md
    - (One-line setting) Check every paragraph, cell and attached row it was applied to in the rendered PNGs. Where characters overlap or look clearly narrower than the text around them, delete the `한 줄` item of the adjustment line and switch to the means of the level chosen for line tidying or a column width change. Render again with a higher `--dpi` value of render for a place that is hard to judge. The criteria are in the Typesetting adjustment section of references/layout.md
    - (Strict page fill level) In a job where the user chose strict in step 1, do all the items above and then write the per-page verdict table with the Review pass criteria of references/page-fill-strict.md. Go on to step 5 after every judged page passes, and include the verdict table in the step 5 report
    - (TOC page number method) For a document with renderer page numbers, render it with the renderer that calculated the numbers and compare the page numbers on the TOC page PNGs with the order of the body page PNGs (the first page of the body section is 1). Compare the first entry of each chapter and the first and last entries of the list of tables and the list of figures. When the manuscript is edited and built again, build recalculates the page numbers
    - (Images) In a document with inserted figures, check the pages that hold figures. The standard is the check after typesetting item in the Image Review and Insertion section of references/images.md
    - (PDF copy) If the user chose a PDF in step 1, copy the PDF made by the last render next to the document and deliver it with the document. In work that applies PNG mode, the PDF delivered with the HWPX is also a PDF made of page images
5. (Report) Give the user the following
    - Output path, what was fixed, which renderer was used, and the fallback reason
    - (Renderer limits) One line saying that the review renderers are approximate, so the result may look different in Hangul or Word
    - (Part review) When it was applied, one line with the number of parts and the fact that every page was checked in the last full render
    - (PDF copy) If a PDF was delivered, repeat the approximate rendering notice from step 1 in one line. Advise saving a PDF for submission from Hangul or Word
    - (Summary box) If it was applied, give the number of boxes and where they are placed (the start of the document, the names of the chapters or sections and so on) in one line
    - (Same-page footnote cleanup) If it was applied, give the number of footnotes cleaned and repeat the renderer dependence notice from step 1 in one line
    - (One-line setting) If it was applied, give the number of places applied and the number of places switched to another means in one line. Advise checking the final look of the squeezed text in Hangul or Word
    - (Keep with next) If it was turned off, say in one line that the heading and □ styles do not carry this setting and repeat the review load notice from step 1
    - (Widow and orphan control) If it was turned on, repeat the page fill notice, the renderer dependence notice and the review load notice from step 1 in one line
    - (Binding page alignment) If it was applied, give the number of blank pages inserted in HWPX or the number of odd-page section breaks in DOCX and repeat the renderer dependence notice from step 1 in one line. Add that the blank pages of DOCX appear when Word prints and saves as PDF
    - (TOC page numbers) If a TOC with page numbers was inserted with the bookmark method, repeat the bookmark notice of step 1 and add the initial values of each format
        - The TOC page numbers of an HWPX are written as the placeholder `?`. They change to the real pages when Hangul loads the document
        - The TOC page numbers of a DOCX are also written as `?`. Word does not recalculate page references when it opens a document, so they change to the real pages only after select all (Ctrl+A) then F9
        - If a PDF is bundled, the PDF from the HWPX review render keeps `?` as the TOC page numbers
    - (Renderer page numbers) If renderer page numbers were written, name the renderer that calculated them and repeat the renderer dependence notice and the update notice of step 1. Add that page numbers after later edits are recalculated by building again. If build typeset the document with the bookmark method, give this fact and the reason build reported, and apply the bookmark notice
    - (Images the user provided) If images provided for insertion were selected or left out, give the selected images and the images left out with the reasons
    - (Images) If one or more of image generation, image extraction and image collection were applied, give the final report items of the Image Review and Insertion section of references/images.md
    - (Font notice) If `fonts` can run on the computer where the user opens the documents (the skill runs on that computer or can send commands to it), run it. If every form font (NanumGothic, plus NanumBarunGothic for flat) is installed with all Hanja present, skip the notice. If a font is missing or lacks Hanja, name it and give the installation steps for the user's computer in references/renderers.md
    - (Remote workspace) If the user's computer cannot be checked, skip the font notice and the question about font installation. Give the installation steps when the user mentions a font or Hanja display problem

## TOC static conversion

- Post-processing performed only when the user asks for it after the files are delivered. It is not part of the step 1 plan questions
- (Purpose) Bookmarks make editing inconvenient, so once the output is final, the bookmarks of the items the user chooses are removed and their TOC page numbers become plain text

1. (Update request) Ask the user to open the delivered file once in Hangul or Word, update the page numbers, save it, and submit it again. Hangul updates them on load, so just save. In Word, press select all (Ctrl+A) then F9, then save
    - Only Hangul and Word calculate the real pages. Static conversion of the build output as it is freezes the placeholder
2. (Scope check) Run `toc-static SUBMITTED_FILE` to see the count per item kind and the current page numbers, then get the scope from the user. The scope is a combination of item kinds (chapter, section, subsection, ganada, table, figure) or all
3. (Conversion) Run `toc-static SUBMITTED_FILE --scope item,...|all [-o output]`. It makes a copy in which the page references of the target items are plain text and the target bookmarks are removed. Without an output path the copy gets `_static` added to the submitted file name. The submitted file is not changed
4. (Report) Give the user the counts of items made static, skipped, and kept, and the output path

- The bookmarks and page references of items outside the scope stay and keep updating in Hangul and Word
- (File not updated) Items whose page number is the placeholder `?` are left as they are and reported in a `WARN:` line. Repeat step 1 to the user
- (Item kind) Identified from where the bookmark sits (inside a table or not) and from the paragraph style. For an HWPX built with a user form, also pass `--profile profile.json`. Bookmarks that cannot be identified are printed as other and are not part of all. They can be chosen with `--scope other`
- References the user inserted in the editor also become plain text when they target a target bookmark. Footnote number cross-references are not changed
- The processing rules are in the TOC section of references/layout.md

## Memos

- HWPX post-processing performed only when the user asks for it. It is not part of the step 1 plan questions
- (Scope of the request) Insert only the memos the user specified, at the places the user specified. The review renderers do not show memos, so a memo the user did not ask for stays in the document without the user knowing
- (Checking the request) If the request lacks the place or the text of a memo, ask only for the missing item
- (Target places) Body paragraphs (headings, □, ○, -, ㆍ, ※, and so on) and table cells. If the user names another place such as a caption, header, footer or footnote, offer a nearby body paragraph or table cell instead and insert the memo at the place the user chooses

1. (Timing) For a document typeset with this skill, run it after the step 4 review is finished. Make the review render and the bundled PDF from the file as it was before the memos. A paragraph with a memo can be laid out differently by a review renderer. For an existing HWPX the user submitted, run it when the request arrives
2. (Memo JSON) Write the memos the user asked for as a list of entries

    ```json
    [
      {"at": "phrase in the paragraph that takes the memo", "text": "memo text"},
      {"at": "phrase in the paragraph", "match": "characters the memo covers", "nth": 2, "text": "memo text", "author": "author"}
    ]
    ```

    - (`at`) Required. A phrase in the paragraph that takes the memo. Choose a phrase found in only one paragraph of the document
    - (`text`) Required. The memo text. Write a line break as `\n`
    - (`match`) Optional. The characters in the paragraph that the memo covers. Choose characters within one stretch of the same character shape. When omitted, the memo covers the whole paragraph
    - (`nth`) Optional. Which paragraph to use when several hold the same phrase (document order, from 1). In a document with a TOC, a heading phrase appears in both the TOC entry and the heading paragraph, so point `nth` at the heading paragraph
    - (`author`) Optional. Name of the memo author. Fill it in only when the user gives one
3. (Run) `memo document.hwpx memos.json [-o output.hwpx]`. Without an output path the input file is saved. For a file the user submitted, save a copy with `-o`
4. (Errors) If the output has an `ERROR:` line, the command ends without changing the file. Fix the memo JSON according to the reason and the candidate paragraphs in the output, then run it again. For an entry whose phrase was not found, set `at` again from the paragraph text without bullet symbols and automatic numbers
5. (Check) The command reads the saved file again and prints the memos in the document. Compare the memo count, the paragraph of each memo, and each memo text in this list with the user's request
6. (Report) Give the user the memo count and the place of each memo. The review render and the PDF do not show memos, so add one line asking the user to check the memos in Hangul

- (Rebuild) build makes a new file without memos. If the manuscript is fixed and rebuilt after memos were inserted, finish the review and then run memo again with the same memo JSON
- (Request for more memos) The command skips an entry when the paragraph already has a memo with the same text. Add the new entries to the existing memo JSON and run it
- (Listing memos) `memo document.hwpx` prints the memos in the document without changing the file
- (DOCX) memo is HWPX only. Say so when the user asks for memos in a DOCX

## Manuscript level rules

| Manuscript notation | Role | chapter | flat |
|------|------|------|------|
| `# title` | chapter | 제N장 title, new page | document title (centered, 20pt bold) |
| `## title` | section | N.N title | N. title |
| `### title` | subsection | N.N.N title | N.N title |
| `#### title` | 가나다 | 가. title | 가. title |
| `□ title` | key point | □ | □ |
| `- statement` | claim | ○ | ○ |
| `    - statement` | support | - | - |
| `        - statement` | detail | ㆍ | ㆍ |
| `※ remark` | note | ※ | ※ |
| `(요약 상자: sentence)` lines | summary line | summary box (◇ summary lines in a pale shaded box, bold) | same |
| Source lines such as `출처: ` | source | after a table or figure: source row. After body text: footnote of the previous paragraph | same |
| `(조판 조정: )` lines | adjustment | changes the ratio, letter spacing, line spacing and figure size of the next element or range, and applies the one-line setting | same |

- Heading number removal and automatic numbering, bullet level ranking, inline formatting, footnotes, source footnote inheritance, table and figure notation, source and unit lines, page boundary lines, and adjustment lines are in references/manuscript.md
- The rules for statements under □, keyword versus sentence style, and the use of section numbers and 가나다 are also in references/manuscript.md
- Write the summary box directive lines (`(요약 상자: sentence)`, `(요약 상자 제목: text)`) only in a job where the user chose the summary box in step 1. The notation, the placement and the writing criteria for summary lines are in the Summary box section of references/manuscript.md

## Differences between formats

- Both formats share fonts, sizes, bold, character width ratio, character spacing, alignment, margins, line spacing, bullet symbols, and the table and figure rules
- DOCX supports only the built-in forms (chapter, flat). User forms (`--skeleton`), fill and memo are HWPX only
- DOCX puts the chapter, section, subsection, and 가나다 headings on Word's built-in heading styles so that the navigation pane recognizes them
- The one-line setting is stored in HWPX as the paragraph setting and the cell setting of Hangul, and in DOCX as a character width ratio that build calculates
- DOCX mapping rules such as unit conversion, caption number fields, TOC page references, footnotes, and the font table are in references/layout.md

## Labels

- (Customizable) Heading number formats (chapter, section, subsection), the letters and format of the 가나다 level, the TOC titles (TOC, list of tables, list of figures), caption label words, marks, and Word SEQ field names, extra manuscript tokens (source, unit, table caption, figure caption, column width, adjustment, summary box), and the language tags of DOCX and HWPX
- (How) `build manuscript.md output.docx --profile chapter --labels labels.json`. A nested JSON object; omitted keys keep the defaults. Unknown keys and invalid values stop build with the list of all problems. Works for HWPX and DOCX and for both built-in forms
- (Defaults) Without `--labels`, documents get the Korean labels (제N장, 가., 목  차, 표, 그림)
- (Manuscript tokens) The Korean tokens stay recognized. A label file only adds tokens (for example `Source:`, `<Table>`, `(Unit: )`)
- The key table with defaults and a complete English example are in the Labels section of references/layout.md

## Converting existing documents

- (DOCX) docx2md step 1 prints counts and samples for each combination of style name, indent, autonumbering, and leading symbol. After agreeing on the level mapping for each combination with the user, step 2 creates the manuscript. Add table captions and figures in the manuscript
- (XLSX) xlsx2md creates a table caption line and a pipe table for each sheet. If a sheet has more than 6 columns, ask the user whether to transpose or split it. If the user keeps it as is, pass `--allow-wide` to turn the warning off and proceed. Add caption titles, unit lines, and source lines in the manuscript
- (HWPX) Create a leveled manuscript with `export --profile`, edit it, then build. Paragraphs whose role cannot be found from the style name get a role guessed from the leading symbol and numbering pattern. A summary box is restored as `(요약 상자: sentence)` directive lines
- Tables in a converted manuscript have no alignment markers. When completing the manuscript, look at the whole table and add a marker that fits the role of each column (Tables section of references/manuscript.md)

## Notice

- 본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다. (This product was developed with reference to Hancom's published HWP document file (.hwp) specification.)
- Hangul, Hancom Office, and HWPX are trademarks of Hancom Inc. This tool is independent and not affiliated with Hancom Inc.
