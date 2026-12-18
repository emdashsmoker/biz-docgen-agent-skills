# External dependencies

> Translated from the Korean original (blockwriter). When results differ, the Korean version is the reference.

The skill does not bundle renderers or fonts. It locates and uses the renderers and fonts installed in the execution environment.

The timing of obtaining renderers and running render tests follows the start order in the Setup section of SKILL.md (before the planning questions). Where to install and how to handle system changes follow the Install environment item in the Setup section of SKILL.md.

Two parts come from GitHub: rhwp (owner `edwardkim`, repository name `rhwp`) and the fallback fonts of `fonts --setup` (owner `google`, repository name `fonts`). If the execution environment has a tool that attaches a GitHub repository to the session, call it with the matching repository, in the input format the tool expects, before each part's first GitHub access. Apply any access route the tool's reply names to the later steps. Even when the reply suggests cloning the repository, keep the route order below. Skip this step when no such tool exists or the call is refused.

## Obtaining an HWPX renderer

The default renderer for HWPX review is rhwp, and the fallback renderer is LibreOffice with H2Orestart. Move to the fallback renderer only after actually trying to obtain rhwp and failing. A permission denial by the execution environment follows Permission denial handling below.

When an rhwp that the execution environment already has meets the requirements, the skill uses that executable. A newly obtained rhwp is the latest stable version. This section sets the goal and the criteria for obtaining it and does not fix commands, addresses, or file names to the values of one version. Check those values in the official guidance at the time of obtaining.

Principles for obtaining rhwp

- (Goal) An rhwp executable (CLI) that runs on the current platform (operating system, CPU) and can export PDF, and a passed render test
- (Existing executable first) Before obtaining, check whether `rhwp --version` works and whether an executable exists in a location render searches automatically. When the executable found passes the rhwp command set check and the render test below, use it as it is whatever its version and skip obtaining. When the user names a specific version, use that version
- (Keeping the existing executable) When the existing executable fails the render test or lacks a required feature (the page PNG output of PNG mode and so on), obtain the latest stable version into scripts/rhwp/. render uses the executable in this folder first. In an environment that persists after the session (a personal desktop, a container environment that stays in use while a service is maintained, and so on), leave the existing file as it is
- (Origin) Use the official rhwp repository (https://github.com/edwardkim/rhwp) and the distribution routes that repository points to. Other packages with the same or a similar name (packages meant as a library or an editor, and so on) are not a source of the CLI
- (Distribution check) Each time, check the latest stable version and the distribution method at that time in the guidance documents, releases, package registry entries, and so on of the official repository, and follow what they say
- (Example addresses and commands) The addresses to reach are written out so that the user and the security check of the execution environment can review the access targets in advance. Examples are the checksum file of the latest release `https://github.com/edwardkim/rhwp/releases/latest/download/SHA256SUMS.txt`, an asset of the latest release `https://github.com/edwardkim/rhwp/releases/latest/download/<file name>`, an asset of a given tag `https://github.com/edwardkim/rhwp/releases/download/<tag>/<file name>`, the tag lookup `git ls-remote --tags --refs https://github.com/edwardkim/rhwp`, the raw guidance document `https://raw.githubusercontent.com/edwardkim/rhwp/<tag>/README.md`, the release page `https://github.com/edwardkim/rhwp/releases/latest`, the repository API `https://api.github.com/repos/edwardkim/rhwp/releases/tags/<tag>`, the host that asset addresses redirect to `release-assets.githubusercontent.com`, and so on. The examples are the values at the time of writing. Where the official guidance differs, follow the official guidance
- (Route order) Try downloading the prebuilt executable of the official release first. When that route fails, go on to installing with a package manager (cargo and so on) and then to building from source, in that order. A prebuilt executable is obtained without compiling and has the features of the official build configuration. When a route fails, find the cause and actually try the next route in the order
- (Direct asset download) Download the prebuilt executable directly from the release asset addresses. Download the checksum file first, read the asset file name for the current platform from it, download that asset, then compare the checksum. An asset address redirects to the release file storage host of GitHub, so use the redirect-following option of the download tool
- (When the prebuilt executable route counts as failed) Make the attempts below in order and stop at the attempt that obtains the executable. Count this route as failed when every attempt has failed. A refused release page or repository API is the failure of one access method. Record the requested address and the response (status code, error text, and so on) of each attempt, and write the record in the failure reason of the final report
    1. Download the checksum file and the asset from the latest release addresses
    2. Look up the latest stable version tag over the git protocol and download the checksum file and the asset from the addresses of that tag
    3. If the release of the latest stable version has no asset for the current platform, download the checksum file and the asset from the addresses of the previous stable version tag
- (Access methods) The network policy of an execution environment can apply differently to each access method for the same origin (web pages, direct file download, the git protocol, a package registry, and so on). Treat the network failure of one method as the failure of that method only and try another. Make every attempt with the network settings of the execution environment left as they are, against the addresses of the official rhwp repository and the GitHub hosts those addresses redirect to. A permission denial follows Permission denial handling below
- (Integrity) If the distributor publishes checksums or signatures (`SHA256SUMS.txt` in a release and so on), compare them with the downloaded file. Do not use a file that does not match, and stop that route
- (Placement) Put the executable in scripts/rhwp/. If that folder is not writable, put it in a per-user path such as ~/.local/bin. In an environment that persists after the session, if the target location already holds an executable, put it in a separate folder. render searches scripts/rhwp/rhwp, PATH, ~/.local/bin/rhwp, and the cargo install folder (the bin of the CARGO_INSTALL_ROOT and CARGO_HOME environment variables, then ~/.cargo/bin), in that order. Pass any other location with `--rhwp path`
- (cargo install) The route for when the prebuilt executable route has failed. If cargo is present and the installed Rust is at least the rust-version value of `cargo info rhwp`, install the CLI executable with `cargo install rhwp --locked --bin rhwp`. The executable goes to the cargo install folder, which is among the locations render searches automatically. In an environment that persists after the session, if the cargo install folder already holds an rhwp, install into a separate folder with the `--root folder` option. The command and options are the values at the time of writing. Where the official guidance differs, follow the official guidance
- (Build profile) On a route that needs compiling, build with the command of the official guidance and the default profile. If the user asks for a fast build, look up the profile definitions in the package manifest (Cargo.toml and so on). If it defines a profile that builds faster (one that reduces link-time optimization or raises parallel code generation, and so on), choose that profile and state the profile used in the final report. If it defines none, build with the default profile and tell the user. If an executable built with the chosen profile shows a problem, build again with the default profile
- (Routes that need compiling) A source install by a package manager and a source build take longer than downloading an executable. As the Setup section of SKILL.md says, run them as a background process detached from the session and check the log periodically
- (Record) State the obtained version and route, and the failed routes with their reasons, in the final report

Source build

This is the last route in the route order. Take it when both the prebuilt executable download and the package manager install have failed. Judge how to build from the repository as it is at that time.

- (What to read) The build settings, workspace layout, toolchain pin, CI configuration, development documents, and so on of the repository
- (Build target) The target that holds the CLI and PDF export. Work that applies PNG mode includes the page PNG output feature
- (Source version) Build the source of the latest stable release first
- (What to fetch) Before cloning, check the size of the repository and the free disk space, and first consider fetching only the paths the build needs (a clone without history, a partial clone, and so on). If the build fails because a file is missing, fetch the file named in the error and run the same build command again
- (Cleanup) The clone folder and the build output folder can be deleted after the build

rhwp command set check

Whichever route obtained rhwp, check the current command set with `rhwp --help`. The configured values are the command names at the time the scripts were written, so compare them with the help of the current version by function.

- The functions needed are PDF export, expectation checking, page layout output, a glyph-outline output option, and a font folder option. The command and option names the scripts pass to rhwp are the values of RHWP_PDF_COMMAND, RHWP_VERIFY_COMMAND, RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG, RHWP_PDF_OUTLINE_FLAG, and RHWP_FONT_PATH_FLAG in scripts/config.py
- If the help has no name equal to a configured value, find the command or option with the same function and check its argument format with that command's `--help`
- If a replacement is found, replace the value in config.py. If the argument format differs, also update the to_pdf, rhwp_verify, rhwp_layout, rhwp_png_pages, hwpx_paragraph_pages, and hwpx_toc_pages_rhwp calls in render.py
- By default render makes the page PNGs from the result of the PDF export command with pdftoppm, so an executable without the page PNG output feature still supports the review. PNG mode needs the page PNG output feature. Page range renders and changed-page renders draw only the target pages with that feature when the executable has it
- Only when the function exists nowhere, skip it and state the reason in the final report

Render test

Run a render test right after obtaining a renderer. After font preparation (`fonts --setup`), put a one-line manuscript reading `안녕하세요!` in a temporary folder outside the output folder and typeset it with `build test.md render-test.hwpx --profile flat`. Then render it with `render render-test.hwpx --engine rhwp` (`--engine soffice` for the fallback renderer) and open the page PNG (the PDF when poppler is missing) to check that `안녕하세요!` is visible. A renderer can write a PDF without the text and without an error when the document's fonts are missing, so a produced PDF alone is not a pass. If the page is blank, check the fonts with `fonts` first. If the page stays blank with the fonts in place, count that renderer as failed even though it was obtained, and move to a remaining route or the fallback renderer. Catching renderer problems before writing keeps the review step from breaking off the work.

PNG mode

PNG mode is the HWPX render method that writes a PDF holding the page PNG output of rhwp in page order. Apply it only when the user asks for it or chooses it in the planning questions of step 1. It is off by default. Work that applies it passes `--png-mode` to every render of an HWPX.

- (Requirement) An rhwp executable that has the page PNG output feature. Whether an executable has this feature depends on its build configuration, so confirm it with the PNG mode render test
- (PNG mode render test) Run the render command of the render test above with `--png-mode` added. Check `OK[rhwp-png]` in the output and that the page PNG shows `안녕하세요!`
- (When to confirm) If the user asks for PNG mode before the start, run the render test of item 5 of the start order in PNG mode. If the user chooses it in the planning questions of step 1, run it right after the answer
- (Executable without the feature) If render stops because the page PNG output failed, obtain an executable that has the page PNG output feature in the route order above. Try the prebuilt executable of the official release first. On a route that needs compiling, build with the build feature option that the official guidance requires for page PNG output. The example at the time of writing is `cargo install rhwp --locked --bin rhwp --features native-skia`. Check the option name in the official guidance and the package manifest at the time of obtaining
- (Failure to obtain) If no executable with the page PNG output feature can be obtained, continue in the default way without PNG mode. Tell the user that PNG mode is not applied and why, and state it in the final report
- (Scope) HWPX rendering on the rhwp route. For DOCX and the fallback renderer route, render runs in the default way even with `--png-mode` and reports it in a `WARN:` line
- (Output) Each PDF page is one page image. The resolution and the compression quality of the page images are the PNG_MODE_DPI and PNG_MODE_JPEG_QUALITY values of scripts/config.py. The review page PNGs come from this PDF as in the default way
- (Command names) The command and option names the scripts use for page PNG output are the RHWP_PNG_COMMAND, RHWP_PNG_DPI_FLAG, and RHWP_PNG_JSON_FLAG values of scripts/config.py. If they differ from the help of the current version, replace them by the rule of the rhwp command set check above

Permission denial handling

The permission check of the execution environment (tool approval, automatic approval decisions, and similar) can refuse a command that downloads or runs outside code before the command runs. Such a refusal signals that the execution environment wants the user's confirmation, so the user decides whether to allow it.

- (Judgment) A permission denial is a refusal response from the execution environment without the command running. An access-denied response, a connection error, or a repository access denial after the command ran is a network failure and follows the Route order and Access methods items of the principles above
- (Commands covered) rhwp version lookup, download, install, clone, build, and run commands
- (Stop retrying) Stop trying to get the same rhwp code through another route (a package manager install, a source build, another download tool, and so on)
- (User question) When a denial occurs, stop obtaining rhwp. Then ask the user whether to allow downloading and running rhwp. Do not move on to the fallback renderer before the answer. When to ask and what to present follow rhwp permission denial in the Setup section of SKILL.md and the rhwp permission item of step 1
- (After the answer) If the user allows it, start obtaining rhwp again from the beginning. If the user does not allow it or does not answer, end the attempt to obtain rhwp and run the render test with the fallback renderer

Fallback renderer (LibreOffice and H2Orestart)

Use this when obtaining rhwp failed or when Permission denial handling points to the fallback renderer. State the fallback reason (the failed route and step, or the refused command) in the final report.

1. Install LibreOffice and the H2Orestart extension with the package manager of the execution environment or from the official LibreOffice distribution. H2Orestart needs a Java runtime. Examples of package names on Debian-based systems are libreoffice-writer, libreoffice-java-common, default-jre-headless, libreoffice-h2orestart, fonts-nanum, poppler-utils, and so on
2. When installed from the official distribution, register the H2Orestart extension (https://extensions.libreoffice.org/en/extensions/show/27504) with the Extension Manager or `unopkg add`
3. Confirm that H2Orestart is registered in `unopkg list --shared` (or `unopkg list`)
4. Convert with `render document.hwpx --engine soffice`. render applies a dedicated user profile and an ASCII temporary file name automatically

- If both rhwp and the fallback renderer fail, skip render and `check --expect`. State this and the reason in the planning question turn and again in the final report
- A conversion failure can signal a document defect, so cross-check it with the check results
- Renderers differ in how strictly they read the document structure, so check a defect that only one renderer exposes (element order, reference IDs, and so on) against the result of the other renderer and the XML

## DOCX renderer

- DOCX is always rendered with LibreOffice. Install it as in item 1 of the fallback renderer without H2Orestart
- Run a render test after installing LibreOffice and preparing the fonts (`fonts --setup`). Put the same one-line `안녕하세요!` manuscript as the HWPX render test in a temporary folder outside the output folder and typeset it with `build test.md render-test.docx --profile flat`. Then render it with `render render-test.docx --outdir <temporary folder>/docx` and check that `안녕하세요!` is visible in the page PNG (the PDF when poppler is missing). The separate `--outdir` keeps its PDF name from clashing with the HWPX render test
- If the text is not visible, check the fonts with `fonts`. If the problem cannot be solved, skip the DOCX rendering review and state this and the reason in the planning question turn
- LibreOffice recalculates the PAGEREF page references of the TOC when it exports to PDF. The TOC page numbers in a review PDF can differ from the values stored in the document
- Without pdftoppm (poppler), render produces only the PDF
- (Same-page footnote cleanup) Reading DOCX pages for `build --footnote-page-dedupe` needs the LibreOffice option that exports bookmarks as PDF destinations and the poppler command that lists PDF destinations. The option and command names the script passes are the values SOFFICE_PDF_EXPORT_DESTS and PDF_DESTS_COMMAND in scripts/config.py
    - Both values are the names at the time the script was written. If build prints the `INFO:` line that the cleanup was skipped, find the option and command with the same function in the help output and official documentation of the installed version and replace the values
    - Reading HWPX pages uses the rhwp page layout output. build uses the rhwp found at the automatic search locations of render. With an rhwp that has no page layout output, or with only the fallback renderer, build skips the cleanup and says so on an `INFO:` line

## Page lookup for the TOC page number method

`build --toc-pages rhwp|soffice` reads the pages of the listed items with the renderers and commands below. How the numbers are written and the typesetting order are in the Table of contents section of references/layout.md.

| Route | Renderer and commands needed | Settings in scripts/config.py |
|------|------|------|
| HWPX with rhwp | An rhwp with the page layout output. build uses the rhwp found at the automatic search locations of render | RHWP_PAGES_COMMAND, RHWP_PAGES_JSON_FLAG |
| HWPX with LibreOffice | LibreOffice with H2Orestart, and the poppler command that prints PDF text | PDF_TEXT_COMMAND, PDF_PAGE_SEPARATOR |
| DOCX with LibreOffice | The LibreOffice option that exports bookmarks as PDF destinations, and the poppler command that lists PDF destinations | SOFFICE_PDF_EXPORT_DESTS, PDF_DESTS_COMMAND |

- (Obtaining the renderer) Obtain rhwp as in Obtaining an HWPX renderer above, LibreOffice and H2Orestart as in the fallback renderer part, and LibreOffice for DOCX as in the DOCX renderer section. If the renderer the user chose differs from the one obtained at the start, obtain it right after the step 1 answer and run a render test
- (Settings) The settings are the names at the time the script was written. If the `INFO: [TOC page number method]` line of build reports a missing lookup means, check that the renderer and commands are installed, find the option and command with the same function in the help output and official documentation of the installed version, and replace the values
- (When it cannot be obtained) Without a lookup means, build typesets the whole document with the bookmark method. Tell the user this fact and the reason, and put them in the final report
- (What a review render shows) A document with renderer page numbers shows the TOC page numbers as digits in review renders and their PDFs

## How render works

- (Outputs) `document.pdf` and `document_pages/p-N.png` next to the source (80dpi by default, change with `--dpi`). If the source folder is read-only, they are saved in the current working folder
- (Page PNG names) N is the page number, padded with leading zeros to the digit count of the page total (p-01.png for 10 or more pages)
- (Output folder) With `--outdir`, the PDF and page PNGs (p-N.png) are saved directly in that folder, with no subfolder. The copy used for rendering (the HWPX review copy, or a plain copy of a DOCX) and the LibreOffice conversion folder are also made in that folder and removed afterwards. Use it when rendering a document in the delivery folder so review files do not mix into the delivery folder. render deletes only the existing page PNGs in that folder before saving
- (Page range render) `--pages 41-60,75` writes only the PNGs of the given pages. The page layout is that of the whole document, so the line breaks and page boundaries match a whole render. The page PNG names keep the page numbers of the document. Pages outside the document are reported in a `WARN:` line and left out
    - (rhwp route) The page PNG output command draws only the target pages and no PDF is made. An executable without the page PNG output command or its page selection option makes the PDF of the whole document with the PDF output command and converts only the target pages to PNG
    - (Fallback renderer and DOCX) The PDF of the whole document is made and only the target pages are converted to PNG
- (Changed-page render) `--changed` writes, of the target pages, only those that differ in text or layout from the pages drawn before in the same page PNG folder. It applies to HWPX renders with the page layout output of rhwp; other renders report this in an `INFO:` line and write every target page
    - (Record) render records the signatures of the pages it draws as page PNGs in drawn-pages.json in the page PNG folder. A signature is made from the text of the paragraphs and tables on the page, the character and paragraph shapes, the object and cell sizes, the line counts and heights and the table row ranges. Page numbers, footnote numbers and caption numbers are left out
    - (Scope of the comparison) The record belongs to the folder. Rendering a partial build document and the whole document with the same `--outdir` compares the pages drawn from the partial build with the pages of the whole document
    - (Report line) A render in a folder with a record reports the pages in the `INFO: ... pages differ in text or layout from the pages drawn before` line. A whole render without `--pages` and `--changed` prints the same line
- (First pages of parts) An HWPX rendered with rhwp reports the first page of each section and the first page after a page break set by the manuscript in the `INFO: first pages of the parts that start on a new page` line
- (Notices of a page range render) A render with `--pages` or `--changed` prints only the `WARN:` lines of the pages drawn and reports the number of the others in an `INFO:` line
- (Settings) The page selection option of the page PNG output and the PDF page count command are the RHWP_PNG_PAGE_FLAG and PAGE_COUNT_COMMAND values in scripts/config.py. If they differ from the help of the current version, replace them by the rule of the rhwp command set check above
- (Name clash) The PDF and the PNG folder use the original's name. Rendering the same document with two engines, or rendering an HWPX and a DOCX with the same name, overwrites the earlier result, so give each render a different `--outdir`
- For HWPX, `--engine auto` uses rhwp if available, otherwise LibreOffice with H2Orestart
- (PNG mode) With `--png-mode`, HWPX rendering on the rhwp route writes a PDF that holds the page PNG output in page order. The engine label in the output is `rhwp-png`
- (Divided table check) For an HWPX rendered with rhwp, render reads the row range on each page of a table divided at page boundaries and reports a page that holds only header rows with no body row, or only source rows, in a `WARN:` line. If rhwp has no page layout output command, an `INFO:` line says the check was skipped. The criteria for the adjustment are under cell fitting in the Typesetting adjustment section of references/layout.md
- (Page-end heading check) For an HWPX rendered with rhwp, render reads the page layout and reports in a `WARN:` line a page that ends with only paragraphs set to stay on the same page as the next paragraph (headings, □ lines) while the content below starts on the next page. A page that ends at a page break set by the manuscript is left out. If rhwp has no page layout output command, an `INFO:` line says the check was skipped. The criteria for the adjustment are in the Page fill section of references/layout.md
- For HWPX, render creates a review-only copy (`_render_copy_*.hwpx`, with a unique suffix per copy), renders it, and deletes it afterward. The delivered file does not change
    - Soft hyphens (U+00AD) are replaced with hyphens. The approximate renderers do not draw U+00AD, so this keeps the hyphen bullets of user forms from showing as blanks. In the bullet definitions (header.xml) only the bullet symbols are replaced, and in the body (section*.xml) every U+00AD is replaced. The replacement glyph is SOFT_HYPHEN_GLYPH in config.py
    - Only for the soffice engine, number-restart controls in the middle of the body are removed
    - With `--keep-soft-hyphen`, render renders the original content unchanged. Both the soft hyphen replacement and the number-restart control removal are skipped
- rhwp review PDFs draw glyphs as outlines so the appearance holds even where fonts are missing
- If the substitute font folder created by `fonts --setup` exists, it is passed to rhwp with the font folder option

## Renderer limits

rhwp and H2Orestart approximate Hangul, and LibreOffice approximates Word, as independent implementations. Renderer behavior can differ after an update, so renderer behaviors are not kept as a list; judge with the method below. The final typesetting is confirmed by what the user sees in Hangul or Word, and the final report states this in one line.

Judgment method

1. When the page PNG shows something that differs from the norms, check the value of that element in the document XML: Contents/header.xml and section*.xml for HWPX, word/styles.xml and document.xml for DOCX
2. If the XML value matches the norms in references/layout.md, treat it as a renderer difference and do not count it as a defect
3. If the XML value differs from the norms, judge it a defect and look for the cause in the manuscript, then the norms (config.py, form.py), then the typesetting code
4. For layout that the XML values alone cannot settle (line break positions, overlaps, page boundaries), compare the rhwp render with the `--engine soffice` render for HWPX. If both show it, treat it as a defect candidate and look for the cause in the order of step 3; if only one shows it, treat it as a renderer difference. When only one renderer is available (DOCX, or an HWPX fallback), judge by the XML values

Items not judged (every renderer)

- Vertical position of the page header, compressed table row heights, long-table split positions and title row repetition, and line break positions caused by font substitution
- How numbers computed by automatic numbering and fields (caption numbers, page numbers, TOC page numbers) are shown. Check the numbers in the XML's automatic numbers and fields; Hangul and Word compute them. HWPX TOC page numbers written with the bookmark method show as the placeholder `?`

Elements that renderers display differently

An approximate renderer can display some settings (the keep-with-next setting and so on) and elements (caption objects of tables and figures, footnote bodies, footer page numbers, and so on) differently from Hangul. What a renderer displays can differ after an update, so check an element that is hard to confirm in one renderer's result in the other renderer's render and the XML.

## Fonts

The built-in forms use 나눔고딕 (NanumGothic), which NAVER distributes under the SIL Open Font License 1.1, and use 나눔바른고딕 (NanumBarunGothic) only for flat headings. The font for each role is in the built-in form table of references/layout.md. Documents record the font names as they are. Substitute fonts are used only for review rendering where a font is not installed.

| Form font | Where to get it | Rendering substitute |
|------|------|------|
| 나눔고딕 (NanumGothic) | The NAVER release with Hanja from 공유마당 (Gongu Madang) safe fonts or the operating system package (fonts-nanum on Debian-based systems and so on). `fonts --setup` downloads the Google Fonts release, which has no Hanja | none |
| 나눔바른고딕 (NanumBarunGothic) | Install the NAVER release from 공유마당 (Gongu Madang) safe fonts or the operating system package (fonts-nanum on Debian-based systems and so on). It is not in the Google Fonts repository, so it is not downloaded automatically | NanumGothic |

- Both fonts are listed as OFL fonts among the safe fonts (안심글꼴) on 공유마당 (Gongu Madang) of the Korea Copyright Commission (https://gongu.copyright.or.kr/gongu/wrt/wrt/view.do?wrtSn=13288238&menuNo=200023, https://gongu.copyright.or.kr/gongu/wrt/wrt/view.do?wrtSn=13288242&menuNo=200023)
- OFL 1.1 allows bundling the fonts with software on the condition that the copyright notice and license go with them, and it does not allow selling the font files by themselves (https://openfontlicense.org/open-font-license-official-text/). `fonts --setup` downloads OFL.txt together with the font files
- The NAVER release (including the fonts-nanum package) has outlines for all 4,620 KS X 1001 Hanja and the 268 compatibility Hanja in every weight of both fonts. NanumGothic in the Google Fonts repository has no Hanja
- Install the NAVER release of both fonts on computers that open documents with Hanja in Hangul or Word. If a release without Hanja is installed, how Hanja appear depends on each program's font substitution
- If the review rendering environment has the Google release of NanumGothic, Hanja are drawn in another font chosen by the renderer. Do the final check of how Hanja look in Hangul or Word with the NAVER release installed
- The level symbols □, ○, -, ㆍ, and ※ have outlines in every weight of both fonts. The cell bullet symbol ◦ is in the regular and bold files of both fonts

Font installation on the user's computer

Install the NAVER release in the order below on each computer that opens the documents in Hangul or Word. Always install NanumGothic, and also install NanumBarunGothic when there are flat-form documents.

1. Download the zip files with '공유저작물 다운로드' (download shared work) from the 공유마당 (Gongu Madang) safe-font pages for NanumGothic (https://gongu.copyright.or.kr/gongu/wrt/wrt/view.do?wrtSn=13288238&menuNo=200023) and NanumBarunGothic (https://gongu.copyright.or.kr/gongu/wrt/wrt/view.do?wrtSn=13288242&menuNo=200023). A short survey appears the first time
2. If NanumGothic from Google Fonts was installed before, remove it first. That release has no Hanja and shares the font name, so which one is used cannot be known
3. Unzip the files and install them for the operating system
    - (Windows) Select all font files (.ttf or .otf) and choose 'Install for all users' from the right-click menu. Without administrator rights, choose 'Install'
    - (macOS) Double-click the font files and install them in Font Book
    - (Linux) Install the operating system package (fonts-nanum on Debian-based systems), or copy the font files to `~/.local/share/fonts/` and run `fc-cache -f`
4. Close all open Hangul and Word windows and open them again
5. Check that NanumGothic and NanumBarunGothic appear in the font list. On Windows, if they do not, install them again with 'Install for all users'

Fonts of user forms

Windows and Hancom Office fonts common in user forms are rendered for review with the substitutes below where they are not installed.

| User form font | Where to get it | Rendering substitute |
|------|------|------|
| 맑은 고딕 (Malgun Gothic), 돋움 (Dotum), 굴림 (Gulim) | Windows default fonts | NanumGothic |
| 바탕 (Batang) | Windows default font | NanumMyeongjo |
| Arial | Windows default font | Liberation Sans |
| 휴먼명조, 한양신명조, 명조, HCI Poppy | Fonts bundled with Hancom Office | NanumMyeongjo |
| 한컴돋움, 한양중고딕, HCI Hollyhock | Fonts bundled with Hancom Office | NanumGothic |
| HY헤드라인M | Font bundled with Hancom Office | NanumGothic ExtraBold |
| 함초롬바탕 (HCR Batang) | Bundled with Hancom Office, free official distribution by Hancom | NanumMyeongjo |
| 함초롬돋움 (HCR Dotum) | Bundled with Hancom Office, free official distribution by Hancom | NanumGothic |

- Windows default fonts may not be copied to other computers or redistributed (https://learn.microsoft.com/en-us/typography/fonts/font-faq)
- The permitted use of fonts bundled with Hancom Office is creating documents within Hancom Office, and using the font files in other programs is not part of that permission (https://www.hancom.com/news/notice/detail/6117)
- The skill does not download or copy either kind. Use them where the respective program is installed, or the user obtains them directly
- 휴먼명조 exists as a Hancom-only HFT file and a Windows TTF file. When the names are the same, the TTF is loaded first, so its appearance can differ between environments (https://www.hancom.com/support/faqCenter/faq/detail/2680)

fonts command

- (`fonts`) For each built-in form font, prints whether it is installed, whether it covers the 4,620 KS X 1001 Hanja, the rendering substitute, and where to get it
    - Installed fonts are found through the file fontconfig picks when fontconfig exists. Otherwise (usually Windows and macOS), they are found by searching the operating system font folders for a file with the same family name. On Windows both the all-users and the per-user font folders are searched
    - Hanja coverage is judged on the file found (the regular-weight file when several share the name) by whether every Hanja has both a character code and a glyph outline. A font with codes but empty glyphs also shows as missing
    - The Hanja column of a font that is not installed and the substitute column of an installed font show `-`. When there is no way to look fonts up (for example with neither fontconfig nor fonttools), the installed and Hanja columns show `?`
    - The result describes the computer where the command ran. A result from a remote workspace shows only the state of the review rendering environment
- (`fonts --setup`) Downloads NanumGothic and NanumMyeongjo, if they are not installed, with their license file (OFL.txt) to `~/.local/share/fonts/blockwriter/`. NanumMyeongjo is for rendering in place of the serif fonts of user forms. It then writes fontconfig rules that map only the font names not installed to their substitutes to `~/.config/fontconfig/conf.d/60-blockwriter.conf` and runs `fc-cache`. For fonts whose substitute is NanumGothic ExtraBold (HY헤드라인M), the rules also set the weight
- Where downloads are blocked, operating system packages (for example fonts-nanum, fonts-liberation) also work
- Systems without fontconfig (fc-list), usually Windows and macOS, skip writing the rules. Hangul and Word use the installed fonts
- DOCX records the English name, the Hangul character set, and the family in the font table so that Word picks a font of the same family when a form font is missing (DOCX mapping rules in references/layout.md)
