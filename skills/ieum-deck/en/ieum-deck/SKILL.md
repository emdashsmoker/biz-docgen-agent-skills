---
name: "ieum-deck"
description: "English edition of the Korean ieum-deck skill. Designs planning and consulting decks as one storyboard.json and typesets editable PPTX: Korean public-sector proposal, report meeting, IT project and plan pitch decks, private plans and internal reports. Slides use parametric templates, composite recipes and layouts extracted from user PPTX slides. Use when the user mentions 'PPT', 'slides', 'deck', 'presentation', 'report meeting deck', 'report-style PPT', 'pre-diagnosis report', 'RFP response PPT', 'storyboard' or 'ieum-deck', and for PPT requests with an RFP, manuscript or sources, without asking the purpose. Read diagnosis.md first for a pre-diagnosis report, storyboard-schema.md and templates.md after kickoff, strategy.md at RFP analysis, it-project.md for IT projects, rnd-plan.md for plan pitches, methods.md and wording.md before planning, headline-patterns.md, skeletons.md and recipes.md for the storyline, writing-rules.md for the storyboard, extracted-slides.md for extracted slides, review.md at review."
license: AGPL-3.0-or-later with an output exception. Terms in LICENSE and NOTICE.md
---

# ieum-deck (English edition)

## About this English edition

- This skill is an English translation of the Korean original ieum-deck
- The Korean edition is the original and the reference version
- This edition may work differently from the intent of the original, and output quality may differ from the original
- The writing rules, examples and lint checks are written for Korean deck text
    + Quoted Korean strings in this edition are functional values (default template labels, placeholders, lint patterns, example headlines) and stay in Korean
    + Decks are typeset with Korean default labels, and `meta.labels` switches the labels and language tags for decks in other languages (English decks section). Korean note tokens such as 출처: stay recognized
    + Decks in other languages use the same build pipeline and fonts, and the Korean-specific writing rules and checks do not cover them
    + For English decks, follow the English decks section (meta.labels, common part translation, length limits)

## Overview

- (ieum-deck) A deck skill that connects planning logic into a one-line storyline and typesets it into editable PPTX (ieum is the Korean word "이음", meaning a link)
- (Purpose) Takes over deck structure design and typesetting so the user can focus on planning logic and content review
- (Goal) Produce an editable deck draft from an RFP, manuscript or source material that passes lint, structural checks and visual review
- (Scope) Centered on public-sector proposal decks and report meeting decks, also applied to private planning decks, internal reports and training material
- The output is a native PPTX that can be edited afterwards (shapes, text boxes, tables, charts, images)
- The model records slide content in `storyboard.json`
- `scripts/build.js` always typesets the same PPTX from the same storyboard
- Design values are managed in one place, `scripts/tokens.js`

## Usage notice

- In the first run of the skill in a task, present the notice text to the user once, right before the kickoff questions
- Present the notice text as written, without summarizing or omitting anything
- Record that it was shown in `noticeShown` of `state.json` so it is not repeated when the same task resumes

### Notice text

- (Runtime environment) The skill handles large documents and multi-step work, so the model tier and token limits affect output quality
    + Using the top model of each model provider is recommended to get the intended quality
    + One deck consumes many tokens, so checking plan limits or API costs before starting is recommended
- (Nature of the output) The output is a draft that needs review before submission
    + Facts, figures and logic written by an AI model may contain errors
    + Before submission, the user reviews every slide and makes the final corrections
    + Planning judgments and final decisions are made by the user (the skill assists with writing and typesetting)
- (Limits of the included information) Information on institutions, evaluation practices and methodologies in the skill reflects the interpretation at the time of writing and may differ from current standards
    + Check current institutions and contracting agency standards in the announcements and guidelines of the responsible agencies at kickoff
    + If the included information differs from current standards, apply the current standards
- (Responsibility) The user is responsible for the consequences of submitting and using the output
    + This covers the results of bidding, evaluation and contracts and the legal liability that follows
    + The skill author does not guarantee the accuracy of the output or bidding results

## Terms

| Term | Definition |
|---|---|
| Slide | One page of a deck. Volume is counted as N slides |
| Chapter, section | Contents units. A chapter is `chapter` in the storyboard, a section is `section` |
| Band | The top area of a slide. Holds the section number, section title, chapter tracker and headline |
| Headline | The one conclusion sentence in the middle of the band |
| Marker | The subheading on the first line of the body. Typeset with a square shape |
| Key Point band | A tinted strip below the body holding one sentence. Shows judgment criteria, formulas, follow-up links, selection reasons, timing, principles or similar content that is not in the headline or body. Formats are the tint box without a label cell (default) and the tinted strip with a label cell on the left (option) |
| Template | The typesetting method named by the `template` value in the storyboard |
| Parametric template | A fixed-structure template whose layout changes with the number of items (`references/templates.md`) |
| Recipe | A sample combination of grid and blocks for the composite template (`references/recipes.md`) |
| Layout type | The template name of one slide. composite is distinguished by recipe name (without a recipe, by the number of grid cells and the combination of block kinds) |
| Sample | A set of example slides used by replacing text and figures (`assets/*.json`) |
| Extracted slide | A slide that extracts the diagram and shape layout from an individual slide of a user PPTX and typesets it again as the `own:N` template. The fonts and band of the deck follow the skill style (`references/extracted-slides.md`) |
| Argument part | Slides written anew for each engagement (background, strategy, execution plan, deliverables) |
| Common part | Bidder introduction and project management slides whose content stays the same across engagements |
| Placeholder | Text that marks an unconfirmed value in square brackets. Examples: `[회사 확인]`, `[확인 필요]`, `[N]명` |
| Section ledger | `ledger.json`, which records the mapping of RFP work items, Tasks and evaluation items per slide |
| Trace tag | A mark of the original location typeset in the band of a body slide. For IT projects, the ID and name of the matched requirements; for plan presentations, the contents item and pages of the plan |
| Footnote superscript | In a number-style deck, the superscript `1)` placed after what a note supplements in the body so that it matches the number of the bottom note (an option of kickoff question 17) |
| Element source | A source written in the `source` of a body element. The elements are the cells of composite, the charts of chart_text and chart_two, and the background items of purpose |
| Body slide | Any slide except the cover, contents, dividers and closing. The denominator for layout variety and score attribution ratios |
| Fill ratio | The share of the inner height of a bordered box taken by text |
| Body vertical fill | The share of the body area height taken by the content group |
| Table text fill | The share of the table width taken by the sum of one-line widths of cell text per column |
| Box text fill | In a box holding two or more items, the share of the inner box width taken by the one-line width of item lines (judged by the average and by the longest line) |
| Synthesis box | The composite `summary` block, which holds a one-sentence conclusion strip and matching items in one border. Used as the box that synthesizes analysis results to the right of analysis cells |
| Wording track | The scope of institutional terms. rnd, mgmt or general in `meta.track` |
| Hero element | The one body element on a body slide that directly holds the conclusion of the headline and is designed to catch the reader's eye first. Its form is a sentence, table, chart, diagram or picture |
| Hero slide | A body slide that directly holds the conclusion of the one-line storyline and is designed to stay in the reader's memory after the presentation. The number is 1-3 or so for a deck of 10-30 slides and follows the volume of the deck |
| Squint check | A visual review that views the review images small or blurred and checks that the element seen first is the hero element |

## Scope

- The main use is public-sector proposal decks and report meeting decks
- Private planning decks, internal reports, training material and general PPT are produced with the same procedure and templates
- Templates and recipes are the common skeleton of planning slides, so they apply regardless of the kind of contracting agency
- Uses other than proposals also proceed through the kickoff questions without asking whether the use fits
- The module skeleton is set by the engagement type identification in `references/methods.md`
    + (Business planning skeleton) Planning of new businesses, services and products
    + (Strategic planning skeleton) Mid- to long-term plans, organizational strategy, roadmaps
    + (Performance analysis and evaluation skeleton) Performance diagnosis, indicator design
    + (Problem solving skeleton) Identifying causes of current problems and deriving improvements. Includes engagements centered on status surveys, trend surveys and demand surveys
    + (Informatization skeleton) Informatization planning, requirements definition, IT planning. System build and operation and maintenance use the structure units of `references/it-project.md`
    + (Support program operation skeleton) Calls for operating agencies in business support, commercialization and startup programs
    + (R&D plan presentation) Calls for new national R&D projects, R&D plan presentations. Criteria in `references/rnd-plan.md`
    + (Non-R&D call presentation) Calls for demonstration, consulting, voucher and demand-based support programs. Criteria in the Non-R&D open call presentation section of `references/methods.md` (a project plan that borrows the R&D plan form also applies `references/rnd-plan.md`)
- Technology development planning studies, pre-planning and detailed planning combine the business planning skeleton with the contents of an R&D plan (the consulting type in `references/rnd-plan.md`)
- Company R&D projects and commercialization support applications use the application variant of the business planning skeleton
- Service planning and IT planning adapt the skeleton to the subject (market and user research, feature definition, architecture, launch plan)
- RFP analysis, score attribution and the section ledger apply only to public-sector proposals
- Trace tags apply to IT projects whose RFP lists requirements with IDs and to plan presentations for which the user submitted the original plan (Trace tags section)
- A pre-diagnosis report written from an RFP applies only the full carry-over of work details from RFP analysis (`references/diagnosis.md`)
- Wording track selection applies to public-sector proposals, report meeting decks and pre-diagnosis reports (other output types use general)

## Output types

| Type | Input | Volume | Path |
|---|---|---|---|
| Proposal deck (conversion) | Qualitative proposal (HWPX, DOCX, PDF, MD) and RFP | 30-45 slides for a 20-minute presentation, 45-60 slides for 30 minutes. Values set by the contracting agency take precedence | Extract headlines from the conclusion sentences of the manuscript. Replace the manuscript numbering (`가-2`, `[1-2]`) with Task IDs (`M1-T2`). Keep the replacement map in the section ledger |
| Proposal deck (new) | RFP | Same as conversion | Design in the order RFP analysis, proposal strategy, storyline |
| Report meeting deck | Report manuscript or topic, storyboard of the previous stage | Kickoff 40-55 slides, interim 30-40, final 50-60 | Refine the `md2storyboard.py` draft |
| Report-style PPT | Report manuscript (Markdown, HWPX conversion and so on), RFP, topic and material | No upper limit. One slide per section for conversion, one or more slides per section for direct writing | Conversion uses `md2storyboard.py --kind report`. A deck written directly from an RFP, topic or material designs its contents at step 3. A pre-diagnosis report written from an RFP follows `references/diagnosis.md` |
| Briefing deck | Report manuscript, research results, meeting material | 5-12 slides. One slide per chapter | `md2storyboard.py --kind brief [--max N]` |
| General planning PPT | Topic, manuscript, material | Requested volume | Apply the methods skeleton matching the engagement type. Skip the RFP procedure |

## Procedure

```
0 Kickoff questions (user confirmation 1)  Present the usage notice, then ask all kickoff question items at once. Apply defaults only when the user explicitly says "run right away"
1 Input conversion                          python3 scripts/parse_input.py <RFP or manuscript> <work folder/output.md> [--pdf] → md (for hwpx, --pdf also creates a PDF for checking layout)
                                            python3 scripts/extract_images.py <source> <img_dir> → candidate images and manifest.json (decks with image extraction applied. pdf, hwpx, pptx, docx)
2 RFP analysis and proposal strategy        00_rfp.md, 00_strategy.md (format in references/strategy.md). The conversion path extracts them back from the manuscript. Skip if not a proposal
                                           For an IT project read references/it-project.md first, for an R&D plan presentation or a call presentation with the original plan references/rnd-plan.md, then register the requirements or the contents items of the plan
                                            A pre-diagnosis report designs the diagnosis in 00_rfp.md and 00_diagnosis.md (references/diagnosis.md)
3 Structure confirmation (user confirmation 2)  Read references/methods.md, then compose the modules and Tasks (also on the conversion path, where the manuscript already has a structure)
                                            Present 00_storyline.md (one-line storyline, message per chapter, headline and hero element per slide, hero slides). For public-sector proposals, also present ledger.json (section ledger) and the score attribution table → start step 4 after approval
                                            A pre-diagnosis report presents 00_diagnosis.md and 00_storyline.md. Step 4 repeats research and storyboard writing chapter by chapter
4 Storyboard writing                        Write the argument part first. Copy the common part (common-slides.json made by company2slides.py) last and place it at its position in the contents
5 lint                                      python3 scripts/lint.py storyboard.json [--ledger ledger.json] [--layout A4] → exit code 0 is the condition for building
6 Build                                     node scripts/build.js storyboard.json out.pptx [--layout A4] → python3 scripts/finalize.py out.pptx → python3 scripts/validate.py out.pptx
7 Structural check                          python3 scripts/check_layout.py out.pptx → in-depth review (references/review.md) → fix → rebuild
8 Visual review and delivery                bash scripts/render.sh out.pptx png_dir 60 → view all PNGs → squint check → fix, rebuild, view again (repeat until no defects remain) → bash scripts/topdf.sh out.pptx (when the PDF is included)
```

- Check dependencies with `python3 scripts/setup_deps.py --check` before any other step
- Install missing dependencies with `python3 scripts/setup_deps.py`
    + (What it installs) setup_deps.py installs the pip packages into the current Python environment and the npm package into the skill folder. It only checks NanumGothic, LibreOffice (soffice), poppler (pdftoppm), and Node.js
    + (Existing dependencies first) For the packages and programs that `--check` marks `[OK]`, use what the execution environment already has as it is
    + (Keeping existing dependencies) In an environment that persists after the session (a personal desktop, a container environment that stays in use while a service is maintained, and so on), leave a package that is already installed in a version outside the required range as it is. Activate an isolated environment for this work (a virtual environment, a conda environment, and so on) and run setup_deps.py there to install the required version in that environment. Replacing the existing version can break other work that depends on it
    + (Isolated install) To install new packages in an environment that persists after the session, such as the user's computer, activate an isolated environment for this work (a virtual environment, a conda environment, and so on) before running it. In a disposable execution environment that is discarded when the session ends, install directly in whatever way that environment allows
    + (System changes) Install a font or program marked `[FAIL]` with the package manager of the execution environment or from its official distribution. An install that changes the whole execution environment, such as one through the operating system package manager, with administrator rights, or with an option that turns off the package protection of the system Python, runs directly in a disposable execution environment. In an environment that persists after the session, present what will be installed and the commands to the user and run them after the user allows it
    + (Environment check) Check directly in the execution environment whether it is disposable and which operating system, package manager, and rights it has. Ask the user when this is hard to judge
- Accumulate the output of each step as files
- Compose the modules and Tasks after reading `references/methods.md`
    + (Reading scope) The Application rules, Type judgment and Common norms sections, plus the section for the engagement type
    + (Manuscripts that already have a structure) Read the same scope even when the manuscript already has a module and Task structure, as in a proposal deck conversion (carrying that structure over still applies how the skeleton is used and the Common norms criteria for names, module overviews and Task items)
- For IT projects and plan presentations, read the matching reference file before step 2
    + (IT projects) Identify the project type and the structure unit with `references/it-project.md`
    + (R&D plan presentations) Identify the project nature and the structure unit with `references/rnd-plan.md`
    + (Non-R&D call presentations) For work with the original plan and work that borrows the R&D plan form, read the Plan matching section and the Borrowing the R&D plan form section of `references/rnd-plan.md`
- The basic items of 00_storyline.md are the one-line storyline, chapter messages, per-slide headlines, per-slide hero elements and hero slides
    + (Hero elements and hero slides) Add one line for the hero element to the headline of every body slide and add the selection reason to the hero slides (criteria in the Hero elements section)
    + (Module and Task structure decks) Including the module structure overview slide in the slide list is recommended (criteria in the Contents section)
    + (Headline keyword emphasis decks) Also write the deck emphasis criterion and the emphasis phrases of each slide (criteria in the Headlines section)
    + (Trace tag decks) Add the matched requirements, or the contents items and pages of the plan, to the headline of each slide (criteria in the Trace tags section)
    + (Image generation decks) Add the image list (number, slide, message, form) (criteria in `references/images.md`)
    + (Image extraction decks) Add the insertion candidate list (number, file, source location, kind, target slide) (criteria in the Reusing source images section)
- Responses contain only file paths, progress status and items that need confirmation
- Deliver files for review and delivery files with the file delivery tool of the runtime environment
    + (Reason) In runtime environments where the work folder is not visible to the user, a path alone does not let the user open the file
    + (When) Presenting and re-presenting the step 3 structure confirmation (00_strategy.md or 00_diagnosis.md, 00_storyline.md), step 8 delivery (PPTX, and the PDF when included), and file requests from the user
    + When re-presenting, deliver only the changed files
    + With a tool that delivers only files from a designated folder, place a copy in that folder and deliver it (the reference version is the original in the work folder)
    + In runtime environments without a delivery tool, give the file path
- Deliver the delivery files (PPTX, and the PDF when included) after all completion conditions are met
- The completion report lists file paths, review results and remaining user confirmation items
- When slides run notes and the source line on (`footnoteInline`), the completion report lists the INFO output of lint and build
- When a deck sets the Key Point band in the label cell format, the completion report lists the label of each slide for user review
- For a deck with trace tags, the completion report lists the INFO output of lint for body slides without a trace tag and the basis of the page numbers
- When the PDF is included, repeat the approximate rendering notice of kickoff question 15 in one line of the completion report
- In a deck with image generation or image collection applied, write the completion report items of the Image review and insertion section of `references/images.md` in the completion report
- Record the progress point in `state.json` for session handover

## Kickoff question items

- The kickoff questions collect the inputs, constraints, and choices that only the user holds. Present the contents and chapter structure for the first time at step 3 structure confirmation, whatever the output type
- For each choice item, present every choice with the default marked "(default)"
    + (Reason) The user chooses only among the choices the question shows. An item that shows only its default hides the other choices from the user
    + (Many items) Present all choices for every choice item, however many items the kickoff questions hold. An item with a recommended default still shows its other choices
    + (Choice description) Describe in one line how each choice changes the output
    + (Question text) Keep setting keys and build behavior out of the question text
    + (Items outside the question tool) Write any item that does not fit in the question tool in the response body as a list by item, with all choices, the default mark and the choice descriptions in the same detail as the items in the question tool
    + (Check before sending) Before sending the questions, compare the items and choices in them with the list below and add any missing item or choice

1. (Output type) Proposal deck conversion, proposal deck new, report meeting deck (kickoff, interim, final), report-style PPT (conversion, direct writing, pre-diagnosis report written from an RFP), briefing deck, general planning PPT
2. (Execution structure) The output type sets the default structure, so confirm only for documents not in the list of the execution structure selection section
3. (Subject term) Choose from 본 과업, 본 연구, 본 과제, 본 사업, 본 프로젝트, 본 보고서. If the RFP uses a term, use the RFP term
4. (Page size) 16:9 (default), A4 landscape (printed submission), 10.83×7.5, 4:3
5. (Headline style) Noun-ending style (default) or polite style. The body uses the noun-ending style regardless of the choice
6. (Color theme) Choose navy (navy blue, default), mono (black and gray) or a user-specified color. A user-specified color is taken as a color code (for example #1B4332) or a color name (for example dark green)
7. (Engagement type and wording track) Only for public-sector proposals, report meeting decks and pre-diagnosis reports
    + Engagement types are strategic planning, business planning, performance analysis and evaluation, problem solving, informatization (check the project type and whether it is a statutory ISP), support program operation, R&D plan presentation, non-R&D call presentation, mixed
    + Wording tracks are rnd (national R&D performance evaluation, R&D program planning review, R&D business planning), mgmt (public institution management evaluation), general (institutional self-evaluation, non-R&D preliminary feasibility study, general services)
    + (IT project type) For informatization, present the identified project type (informatization planning, requirements definition, system build, operation and maintenance, combined) with its grounds and confirm it (`references/it-project.md`)
    + (Requirement trace tag) For an IT project whose RFP lists requirements with IDs, tell the user that each slide shows the ID and name of its matched requirements
    + (Project nature) For an R&D plan presentation, present the identified project nature (technology development type, consulting type) and confirm it (`references/rnd-plan.md`)
    + (Original plan) For R&D plan presentations and non-R&D call presentations, confirm whether the submitted original plan is provided (the submitted PDF is recommended). When the original is provided, each slide shows the contents item and pages of the plan
8. (Presentation time and volume) If the contracting agency sets a page limit, record it in `meta.pageLimit`
9. (Contents designation) Check whether designated contents exist. Designated contents are RFP-designated contents, an evaluation item order, contents the user has set, and so on. If designated contents exist, use that order
    + (Decks without designated contents) Design the contents at step 3 structure confirmation together with the storyline
    + (Decks converted from a manuscript) For report-style PPTs and briefing decks, the source of the contents is the section structure of the input manuscript
    + (Report-style PPTs written directly from an RFP) The source of the contents is the RFP work content (for a pre-diagnosis report, the Contents design section of `references/diagnosis.md`)
    + (Report-style PPTs written directly from a topic and material) The source of the contents is the topic and material (derive chapters and sections from the engagement type skeleton in `references/methods.md`)
10. (Company profile and logo) Whether company.md in the work folder (form `assets/company.md`) has been written, and the logo file path. Without a logo, use the company name as text
11. (Company facts) Whether similar projects, organization and team expertise, staff careers, financials and certifications are provided. Items not provided are output as the `[회사 확인]` placeholder
12. (Consortium) Participation, share per organization, person-months (M/M)
13. (Contracting agency practice) Task ID notation (`Module 1 - Task 2` or `M1-T2`), headers with evaluation items, path-style headers ("주제 〉 세부")
14. (Document language and labels) Korean labels (default) or another language. For another language, set the template labels and language tags in `meta.labels` (English decks section)
15. (PDF copy) Whether to deliver a PDF for viewing with the PPTX. Included by default
    + Tell the user that the PDF is an approximate rendering drawn by LibreOffice, so line breaks and text positions may differ from PowerPoint
16. (Line break unit) Word-level (default) or character-level. Record the choice in `meta.lineBreak` as word or char
    + Word-level keeps Korean words and English words whole at line ends
    + Character-level breaks at the last character on the line, so mid-word breaks are allowed
17. (Note style) Choose numbers (default), numbers with body superscripts, or ※ mark. Record the choice in `meta.footnoteStyle` as number or mark and in `meta.footnoteRef` as false or true (number and false when unset)
    + (Scope) Footnotes, notes under boxes, source lines and similar text across the deck
    + (Numbers choice) Numbers the bottom notes and typesets the body as written
    + (Numbers with body superscripts choice) Places superscripts 1) 2) after what the notes supplement in the body so that they match the numbers of the bottom notes (`meta.footnoteStyle` is number and `meta.footnoteRef` is true. Writing criteria in the Notes section of `references/writing-rules.md`)
    + (Numbering with superscripts) Slide footnotes get a number even when there is one item
    + (Number-style labels) A note without a label gets "Note:" (labels the author wrote before a note, such as "Source:" or "Formula:", are kept)
    + (Number-style numbering) When a spot has two or more notes with the same label or none, the label appears on the first line only, followed by numbers from 1) (from the second number on, items align with the start of the first)
    + (Number-style different labels) When the notes at a spot have different labels, each line keeps its own label without numbers
    + (Number-style source line) The source line starts without numbers, with the source mark the author wrote ("Source:" without one)
    + (※-style notes) A note without a label gets ※ before it (typeset example: "※ caveat text")
    + (※-style labels) The source line and notes that start with a label (e.g. "Source:", "출처:", "Formula:") start without ※, with the label written in the storyboard (typeset example: "Source: organization or author (year), material name")
    + (Labels of the numbers choice) In the question, describe how labels work inside the numbers choice description (e.g. notes get "Note:", sources get "Source:", an explanation inside a box such as a number card starts with a content label such as "Formula:")
    + (※ typed directly) In a number-style deck, the build also converts ※ typed directly in extracted slide originals, body cells, titles and similar places
    + (※ at line start) A line starting with ※ gets the number or label above in place of the ※
    + (※ in mid-sentence) A ※ in mid-sentence is removed (e.g. "(※ 시안)" becomes "(시안)")
    + (Deck labels) Change the labels added to notes without a label and to source lines without a source mark (default "Note:", "Source:") as a pair, with footnoteLabel and sourceLabel in `meta.labels.common`, to fit the client's practice (e.g. "주:", "자료:") or Korean labels (e.g. "참조:", "출처:")
    + (Slide labels) When only some slides need other labels, set footnoteLabel and sourceLabel on those slides, which take precedence over the deck labels (e.g. with the deck label "참조:", only a slide whose note is a caveat uses "주:")
    + (※ on labeled notes) When a labeled note in a ※-style deck needs ※, the author writes ※ before that item (the build keeps it)
    + (※ on sources) ※ before sources ("※ Source:") is not asked at kickoff (when the user asks for it, for example to follow an RFP template, set `meta.footnoteSourceMark` of a ※-style deck to true)
18. (Key Point band format) Tint box (default) or label cell
    + (Tint box option) Only the sentence, centered, without a label
    + (Label cell option) A dedicated label that fits each band's content, shown in the left cell
    + (When the label cell is chosen) Write a dedicated label in `pointLabel` on each slide (writing principles in the Key Point labels section of `references/writing-rules.md`)
    + (Deck-level label) Write `meta.pointLabel` only when the user specifies one label for the whole deck
19. (Headline keyword emphasis) Off (default) or on. Record the choice in `meta.headlineAccent` as false or true
    + (On option) Important phrases of the headline are shown in the theme emphasis color
    + (Emphasis color note) The navy theme and custom color themes use a color of the same family as the theme color, the mono theme uses red
    + (Choosing emphasis phrases) Follow the headline keyword emphasis item of the Headlines section
20. (Chart emphasis color) Off (default), theme color or contrast color. Record the choice in `meta.chartEmphasis` as off, tone or contrast
    + (Theme color option) The bar the message points to is shown in a color of the theme color family that is deeper than the plain bars
    + (Contrast color option) The bar the message points to is shown in a color of a different family from the theme color (orange in the navy theme, red in the mono theme)
    + (Contrast color of custom color themes) The build assigns orange for a cool base color, navy for a warm one and red for an achromatic one (tell the user the assigned color in the question)
    + (Choosing emphasized bars) Follow the chart emphasis item of the Design system section
21. (Source omission judgment) Off (default) or on
    + (Off option) Every item based on external material gives its source
    + (On option) In chapters and slides where a source is not customary (business overview, summary, To-Be, future plans, expected effects, methodology and so on), the model leaves out sources after weighing the content and deck conventions
    + (Omission scope) Every source notation on the target chapters and slides, such as `source`, source notes and the source organization given with a number (the omission is judged slide by slide)
    + (Risk notice) Present the risks of missing sources (an item based on external material may remain without a source) and untraceable sources (readers, evaluators and others cannot follow the item back to its source material) with the on option. When the request itself turned the option on and this question was skipped, give the same notice in the kickoff response
    + (Common rules) The rule that gives no source on the cover, contents, dividers and so on and the rule that limits sources to external material apply whichever option is chosen
22. (Source placement) Choose slide bottom (default), under each element with one source per line, or under each element with sources run on. Record the choice in `meta.sourcePlacement` as bottom, element or elementInline
    + (Slide bottom choice) Gathers every source at the bottom of the slide
    + (One source per line choice) Shows element sources right under the element and starts a new line for each source. Fits a deck with long material names
    + (Run-on choice) Shows element sources right under the element, joined with semicolons, and breaks lines at the width of the element. Fits a deck where each element cites several short sources
    + (Element scope notice) With the two under-element choices, state the elements they cover (cells, charts, background items)
    + (Bottom source notice) With the two under-element choices, state the sources that stay at the bottom (sources shared by the headline or several elements, and sources of other templates such as a full-width table)
    + (Writing criteria) Apply the source position and source placement items in the notation section of `references/writing-rules.md`
23. (Additional items for a pre-diagnosis report) When the output type is a pre-diagnosis report, include the additional kickoff items of `references/diagnosis.md` in the same question set
24. (Image generation) Off (default) or on. The extra feature that makes new images (diagrams, illustrations and so on) that carry the message of a slide and inserts them
    + (Off choice) Builds images from the image files the user provided for insertion and the images secured in the way chosen in item 25
    + (On choice) Fixes an image list in the step 3 structure confirmation, then makes the images and inserts them
    + (Sub-options) Present the production location, diagram style, diffusion model images, diffusion model range and image color as choices in the same question set as this item and ask them all at once. State the relation of the sub-options in the question, and apply the answers to a deck where the user chose on
    + (Production location) Subagent delegation (default, recommended) or main session production (not recommended). A subagent is a separate execution unit that does not share the current conversation history and reads and writes the files of the working folder (the subagent feature of the execution environment, a separate session that shares the working folder, and so on)
    + (Note for delegation) With the delegation choice, state that the records of image production stay in the separate execution unit, so the working context of the main session stays on writing the storyboard and on the review
    + (Note for main session production) With the main session production choice, state that the records of image production take up the working context of the main session, so the quality of text, images and typesetting can drop together
    + (Checking the means) Check the delegation means of the execution environment before asking (the execution unit has to read the brief and the standards file and save the output files in the working folder). In an execution environment without a means, mark the reason on the delegation choice and present main session production as the default
    + (Diagram style) The look of diagrams drawn with code. Choose flat (default), dimensional, user-designated means or off. State that code drawing fits images that carry information that must be exact, such as terms, values and relations
    + (Flat choice) Flat diagrams built from solid fills and simple shapes
    + (Dimensional choice) Diagrams that show depth with overlapping color areas, soft shadows and 3D shapes
    + (User-designated means choice) Images made in the style of a drawing skill or tool that the user names. The user enters the name of the means with the choice
    + (Off choice of the diagram style) Makes only diffusion model images, without code drawing
    + (Diffusion model images) Whether and how to use photo-like or illustration-like images drawn by an image generation model. Choose off (default), placeholder or external route generation. Ask it as an item separate from the diagram style, and one deck can use both means. State that a diffusion model fits example images that show a concept or a mood
    + (Off choice of diffusion model images) Makes images by code drawing, without a diffusion model. Treat an answer that turns both the diagram style and diffusion model images off as image generation off
    + (Placeholder choice) Puts a placeholder figure that holds the generation prompt at the image position, and the user generates the image and replaces it
    + (External route generation choice) Generates the image through an image generation skill, MCP tool, API and so on that the user names. The user enters the name of the route with the choice. The cap on regenerating a defective image is three attempts per image, and the user enters another number with the choice. State the call cost of the external service and that the prompt is sent outside
    + (Diffusion model range) A sub-option of placeholder and external route generation under diffusion model images. Ask it in the same question set as diffusion model images, and apply the answer to a deck where the user chose placeholder or external route generation. Illustrations without text (default) or text and diagrams included
    + (Illustrations without text choice) Shows scenes, objects and moods without text or values
    + (Text and diagrams included choice) A choice for a high-performance image generation model that draws Korean text and diagrams accurately. The prompt specifies the text to show in the image and the composition of the diagram. State that the review adds a comparison of every character of the result with the slide, and regeneration
    + (Image color) Deck color theme (default, the colors of the color theme chosen in item 6) or user-specified colors (the color or palette that the user names regardless of the theme. The user enters color codes or color names with the choice)
    + (When on is chosen) Read and apply the Image generation section and the Image review and insertion section of `references/images.md` right after the answers arrive
    + (Production standards files) `references/image-flat.md`, `references/image-dimensional.md` and `references/image-diffusion.md` are read right before production by the execution unit that makes the images. A main session that delegated production does not read them (`references/images.md` names the execution unit)
25. (Image extraction and collection) Off (default), extraction only, collection only or both. The scope of the features that secure existing images and insert them. Ask it as an item separate from image generation
    + (Image extraction) Secures the images carried in the submitted materials (pdf, hwpx, pptx and docx files that the user submitted, such as the RFP and the manuscript)
    + (Image collection) Secures outside images that support the content of the slides (project concept diagrams, site photos, maps and so on) during material research
    + (Off choice) Skips both extraction and collection and builds images from the image files the user provided for insertion
    + (Extraction only choice) Inserts the images that the user adopts from the candidates extracted from the submitted materials
    + (Collection only choice) Collects outside images whose source quality and usage terms are confirmed by web search and inserts them with their sources
    + (Both choice) Performs image extraction from the submitted materials and collection of outside images by web search together
    + (Images the user provided) Images that the user provided as image files are separate from image extraction and are handled by the "Images the user provided" item of the Reusing source images section, whichever option is chosen
    + (Note for usage rights) With each choice that applies extraction or collection, state that the user makes the final confirmation of the usage rights of the images
    + (Meaning of applied) A deck with image extraction applied is a deck where the user chose extraction only or both. A deck with image collection applied is a deck where the user chose collection only or both
    + (Conditions) Perform extraction in a deck with submitted materials and collection in a deck where web search can be used. Skip a feature whose condition is not met and state the fact in the kickoff reply
    + (Collection location) A sub-option of collection only and both. Present it as choices in the same question set as this item, ask it at once, and apply the answer to a deck with image collection applied. Subagent delegation (default) or main session collection
    + (Note for delegation) With the delegation choice, state that the records of search results and image viewing stay in the separate execution unit, so the working context of the main session stays on writing the storyboard and on the review
    + (Checking the means) In an execution environment without a delegation means, present the choices in the same way as the check of the means in item 24
    + (Decks with image extraction applied) Extract insertion candidates by the Reusing source images section right after the answers arrive
    + (Decks with image collection applied) Read and apply the Image collection section and the Image review and insertion section of `references/images.md` right after the answers arrive

## Company facts

- (Scope) Bidder overview, organization and team expertise, similar projects, staff careers, financials, certifications
- Cite company facts only from material the user provided
- Confirm whether they are provided with kickoff question 11
- Leave items not provided as the `[회사 확인]` placeholder
- A placeholder marks that material was not provided
- Copy `assets/company.md` to the work folder and write it there (the template and samples in the skill folder stay as they are)
- Generate the common part with `python3 scripts/company2slides.py <work folder>/company.md <work folder>/common-slides.json`
- Headlines of the bidder status slides are written from the table values in company.md
- To set a headline directly, write the text in the headline section of company.md
- company2slides.py prints the number of remaining placeholders
- Complete company.md until no placeholders remain
- On fact slides, write the material name or confirmation date in `factSource`
    + (Templates) features, staff_card
    + (Recipes) company_profile, finance_status, record_cards, infra_tiles, pm_profile, case_card
    + (Extracted slides) Slides whose role is company_fact, people_table or pm_profile
- Missing `factSource` is a lint WARN
- Remaining placeholders are a lint WARN
- Setting `meta.final` to true right before the completion report turns remaining placeholders into lint FAIL
- The completion report lists unconfirmed items and confirmation requests

## Level of institutional framework

- (Framework-based) In national R&D engagements (wording track rnd: performance evaluation response, R&D program planning review response, R&D business planning), the institutional framework sets the procedure and deliverables
    + Apply the skeleton of `references/methods.md` and the institutional wording of `references/wording.md` as defaults
    + Add or remove only the items the RFP designates in the skeleton
- (Conditional framework) For informatization engagements, the framework applies depending on whether it is a statutory ISP
    + A prior ISP for building an information system above a certain amount is a legal obligation
    + Statutory cases use the procedure and deliverable names of the institutional ISP as they are
    + In statutory cases, the framework sets the five-stage skeleton (environment analysis, current state analysis, informatization vision and strategy development, target model design, integrated implementation plan), the requirement classification scheme, the cost estimation standards and the security design of the national network security framework
    + Even in statutory cases, module names and splits, Task composition, survey design and priority criteria for implementation tasks are at the discretion of the contracting agency
    + IT planning outside the statutory scope (engagements the contracting agency orders for its own needs) is structured within the scope set by the RFP
    + Identify statutory cases from the legal basis, budget and deliverable list in the RFP
    + If the identification is unclear, confirm in the kickoff questions
    + For system build and operation and maintenance, the evaluation areas, requirement categories and service level indicators follow the wording of the notice and the RFP (`references/it-project.md`)
- (Discretionary) Management strategy, organizational diagnosis, new business discovery, facility feasibility, non-R&D support program performance analysis and problem solving engagements differ in structure by contracting agency and engagement
    + Use the methods skeletons as reference examples
    + Derive modules and Tasks from the RFP work details and the key issues in `00_strategy.md`
    + Get user approval of the derived modules and Tasks at the step 3 structure confirmation
    + Copying module names of example skeletons and using institutional terms outside the wording track (전략계획서, 자체평가, 효과성 분석 and so on) are defects (lint WARN)
- The national R&D preliminary feasibility study is an abolished framework
- Its successor frameworks are the R&D program planning review (research-type programs), and the program implementation review and design suitability review (construction-type programs)
- The non-R&D preliminary feasibility study is a current framework
- Confirm at kickoff whether each is current, to avoid mixing the names and procedures of the two frameworks

## Input conversion

- Convert every input format to Markdown with `scripts/parse_input.py`
    + (pdf) Appends pdfplumber tables to the markitdown body. Falls back to pdftotext on failure
    + (docx, pptx) Falls back to python-docx or python-pptx if markitdown fails
    + (hwpx) Tries python-hwpx-automation to_markdown, python-hwpx TextExtractor, then direct extraction from the body XML
    + (hwp) Converts with pyhwp hwp5txt. On failure, advise saving as hwpx and retrying
- The first-choice hwpx path (to_markdown) recovers table structure as Markdown tables
- The other two hwpx paths recover only paragraph text, including table cells. When one of them converts the file, parse_input.py prints a `WARN:` line with the path used and the error text of the first choice
    + If the error text points to the installed packages, install python-hwpx and python-hwpx-automation with the install command in the text, then convert again
- The to_markdown output escapes body characters that overlap with Markdown syntax (`R&amp;D`, `3\~5`, `\- item`, `&lt;Table 1&gt;` and so on). Read each escape as the original character and write the original character in the storyboard and the slide text
    + md2storyboard.py does not read a line-leading `\- ` as a bullet, so change it to `- ` when the output serves as a hierarchical manuscript
- The install ranges of python-hwpx and python-hwpx-automation are HWPX_RANGES in setup_deps.py. Both packages remove public names only at a major boundary, and parse_input.py was verified with the lower bounds
    + If the installed versions are inside the range and the error text of the `WARN:` line points to a conversion error, install the lower bounds with `pip install "python-hwpx==7.3.1" "python-hwpx-automation==8.3.1"` and run again. In an environment that persists after the session, change the version of a package that was already there only inside an isolated environment. If the second run also fails, fix only the failing call and record the fix in the completion report
    + If the output shows DeprecationWarning lines, continue the work and quote that text unchanged in the completion report
- A document from which no Hangul is recovered is judged a scan or a subset-font document
- For scans and subset-font documents, tell the user that OCR is needed
- To check table and figure layout by eye, also create a PDF with `--pdf`. If the pages are blank, convert with LibreOffice: `LANG=C.UTF-8 soffice --headless --convert-to pdf --outdir <work folder> <hwpx>`
- When the user asks for PNG mode (a PNG-based PDF) for the PDF conversion of an hwpx input, make the page PNGs with the page PNG output command of rhwp (named `export-png` at the time of writing) and build a PDF that holds those PNGs in page order, one per page
    + Whether an rhwp executable has the page PNG output feature depends on its build configuration. If the command fails because the feature is missing, obtain an executable that has the feature in the route order of the principles for obtaining rhwp below
    + On a route that needs compiling, build with the build feature option that the official guidance requires for page PNG output. The example at the time of writing is `cargo install rhwp --locked --bin rhwp --features native-skia`. Check the option name in the official guidance at the time of obtaining
    + If no executable with the feature can be obtained, tell the user and use the PDF of `--pdf`
- If the conversion result is broken, find another conversion method and compare with the original
    + (Signs of breakage) Partly broken Hangul, lost columns in tables with merged cells, lost table structure, scrambled paragraph order
    + (Alternatives) Other text extraction tools, rendering source pages as images and reading them by eye
    + Record the conversion methods used and the compared range in the completion report
- For the PDF converter for hwpx, obtain rhwp as the default and use the LibreOffice H2Orestart extension as the fallback converter when rhwp cannot be obtained
- Move to the fallback converter only after actually trying to obtain rhwp and failing (a permission denial by the execution environment follows the rhwp permission denial item below)
- (Principles for obtaining rhwp) A newly obtained rhwp is the latest stable version, so commands, addresses, and file names are not fixed to the values of one version. Check them in the official guidance at the time of obtaining
    + (Goal) An rhwp executable (CLI) that runs on the current platform (operating system, CPU) and can export PDF, and a passed conversion test
    + (Existing executable first) Before obtaining, check for an rhwp on PATH and in the cargo install folder. When the executable found passes the conversion test below, use it as it is whatever its version and skip obtaining
    + (Keeping the existing executable) When the existing executable fails the conversion test, obtain the latest stable version. In an environment that persists after the session, leave the existing file as it is, put the new executable in a separate folder, and add that folder to the front of PATH
    + (Origin) Use the official rhwp repository (https://github.com/edwardkim/rhwp) and the distribution routes that repository points to. Other packages with the same or a similar name (packages meant as a library or an editor, and so on) are not a source of the CLI
    + (Distribution check) Each time, check the latest stable version and the distribution method at that time in the guidance documents, releases, package registry entries, and so on of the official repository, and follow what they say
    + (Example addresses and commands) The addresses to reach are written out so that the user and the security check of the execution environment can review the access targets in advance. Examples are the checksum file of the latest release `https://github.com/edwardkim/rhwp/releases/latest/download/SHA256SUMS.txt`, an asset of the latest release `https://github.com/edwardkim/rhwp/releases/latest/download/<file name>`, an asset of a given tag `https://github.com/edwardkim/rhwp/releases/download/<tag>/<file name>`, the tag lookup `git ls-remote --tags --refs https://github.com/edwardkim/rhwp`, the raw guidance document `https://raw.githubusercontent.com/edwardkim/rhwp/<tag>/README.md`, the release page `https://github.com/edwardkim/rhwp/releases/latest`, the repository API `https://api.github.com/repos/edwardkim/rhwp/releases/tags/<tag>`, the host that asset addresses redirect to `release-assets.githubusercontent.com`, and so on. The examples are the values at the time of writing. Where the official guidance differs, follow the official guidance
    + (Route order) Try downloading the prebuilt executable of the official release first. When that route fails, go on to installing with a package manager (cargo and so on) and then to building from source, in that order. A prebuilt executable is obtained without compiling and has the features of the official build configuration. When a route fails, find the cause and actually try the next route in the order
    + (Direct asset download) Download the prebuilt executable directly from the release asset addresses. Download the checksum file first, read the asset file name for the current platform from it, download that asset, then compare the checksum. An asset address redirects to the release file storage host of GitHub, so use the redirect-following option of the download tool
    + (When the prebuilt executable route counts as failed) Make the attempts below in order and stop at the attempt that obtains the executable. Count this route as failed when every attempt has failed. A refused release page or repository API is the failure of one access method. Record the requested address and the response (status code, error text, and so on) of each attempt, and write the record in the failure reason of the final report
        1. Download the checksum file and the asset from the latest release addresses
        2. Look up the latest stable version tag over the git protocol and download the checksum file and the asset from the addresses of that tag
        3. If the release of the latest stable version has no asset for the current platform, download the checksum file and the asset from the addresses of the previous stable version tag
    + (Access methods) The network policy of an execution environment can apply differently to each access method for the same origin (web pages, direct file download, the git protocol, a package registry, and so on). Treat the network failure of one method as the failure of that method only and try another. Make every attempt with the network settings of the execution environment left as they are, against the addresses of the official rhwp repository and the GitHub hosts those addresses redirect to. A permission denial follows the rhwp permission denial item below
    + (Repository attach tool) If the execution environment has a tool that attaches a GitHub repository to the session, call it with the rhwp repository (owner `edwardkim`, repository name `rhwp`), in the input format the tool expects, before the first GitHub access, and apply any access route its reply names. Even when the reply suggests cloning the repository, keep the route order above. Skip this item when no such tool exists or the call is refused
    + (Integrity) If the distributor publishes checksums or signatures (`SHA256SUMS.txt` in a release and so on), compare them with the downloaded file. Do not use a file that does not match, and stop that route
    + (Placement) Place the executable under the name `rhwp` in a per-user path that is on PATH. parse_input.py searches PATH and then the cargo install folder (`~/.cargo/bin` by default)
    + (cargo install) The route for when the prebuilt executable route has failed. If cargo is present and the installed Rust is at least the rust-version value of `cargo info rhwp`, install the CLI executable with `cargo install rhwp --locked --bin rhwp`. The executable goes to the cargo install folder, which parse_input.py searches. In an environment that persists after the session, if the cargo install folder already holds an rhwp, install into a separate folder with the `--root folder` option. The command and options are the values at the time of writing. Where the official guidance differs, follow the official guidance
    + (Build profile) On a route that needs compiling, build with the command of the official guidance and the default profile. If the user asks for a fast build, look up the profile definitions in the package manifest (Cargo.toml and so on). If it defines a profile that builds faster (one that reduces link-time optimization or raises parallel code generation, and so on), choose that profile and state the profile used in the completion report. If it defines none, build with the default profile and tell the user. If an executable built with the chosen profile shows a problem, build again with the default profile
    + (Routes that need compiling) A source install by a package manager and a source build take longer than downloading an executable, so run them as a background process detached from the session and check the log periodically. During the build, proceed with input conversion unrelated to rhwp (Markdown conversion, image extraction)
    + (Source build) The last route in the route order. Take it when both the prebuilt executable download and the package manager install have failed. Decide how to build from the repository as it is at that time (build settings, workspace layout, toolchain pin, CI configuration, development documents, and so on). Build only the CLI target that holds PDF export, and before cloning first consider fetching only the paths the build needs (a clone without history, a partial clone, and so on)
    + (Record) State the obtained version and route, and the failed routes with their reasons, in the completion report
- (Conversion test right after obtaining) Right after obtaining a converter, make a one-line hwpx reading `안녕하세요!` with python-hwpx in a temporary folder outside the work folder and test the conversion
    + Create it with `python3 -c "from hwpx import HwpxDocument; d = HwpxDocument.new(); h = d.parts.headers[0]; [f.set('face', '나눔고딕') for f in h.element.iter('{http://www.hancom.co.kr/hwpml/2011/head}font')]; d.add_paragraph('안녕하세요!'); d.save('변환시험.hwpx')"` (the font names in the header are set to NanumGothic; NanumGothic is a font that setup_deps.py checks)
    + Convert it with `parse_input.py 변환시험.hwpx <temp folder>/output.md --pdf` and check from the PDF's Producer value that the intended converter was used (parse_input.py falls back to LibreOffice when rhwp fails)
    + Turn the PDF page into an image with pdftoppm and check that `안녕하세요!` is visible. A converter can write a PDF without the text and without an error when the document's fonts are missing, so a produced PDF alone is not a pass
    + If the test fails, count that converter as failed even though it was obtained, and move to a remaining route or the fallback converter
- After obtaining rhwp, find the PDF output command in `rhwp --help` (the RHWP_PDF_COMMAND value is the command name at the time the script was written, so check each time rhwp is obtained)
    + If the command name differs from the RHWP_PDF_COMMAND value at the top of `scripts/parse_input.py`, replace that value
    + If the argument format differs, fix the call in hwpx_to_pdf
    + On conversion failure, parse_input.py prints a warning and switches to LibreOffice
    + Check which converter was actually used from the Producer value of the PDF
- (Fallback converter, LibreOffice H2Orestart) Use when obtaining rhwp failed or when the rhwp permission denial item points to the fallback converter. Install the H2Orestart extension (https://extensions.libreoffice.org/en/extensions/show/27504) with the package manager of the execution environment or the LibreOffice Extension Manager
- (rhwp permission denial) Handling when the permission check of the execution environment refuses a command that downloads or runs rhwp (version lookup, download, install, clone, build, run). When a denial occurs, stop obtaining rhwp at that point. Then ask the user whether to allow downloading and running rhwp. Before the answer, do not obtain the fallback converter or start work from step 2 onward
    + (Judgment) A permission denial is a refusal response from the execution environment without the command running. An access-denied response, a connection error, or a repository access denial after the command ran is a network failure and follows the Route order and Access methods items above
    + (Why ask) Only the user's permission lifts a permission denial. Moving to the fallback converter without asking takes away the user's chance to allow it
    + (What stops) Also stop trying to get the same rhwp code through another route (a package manager install, a source build, another download tool, and so on). Input conversion unrelated to rhwp (Markdown conversion, image extraction) continues
    + (What to present) Present the refused command, the rhwp repository (https://github.com/edwardkim/rhwp), and the commands that run once allowed (the commands of the route in use at that time, such as downloading an executable, installing with a package manager, fetching and building the source, and running rhwp). A question that names the source and the commands makes the scope of the user's permission clear
    + (After the answer) If the user allows it, start obtaining rhwp again from the beginning. If the user does not allow it or does not answer, end the attempt to obtain rhwp and run the conversion test with the fallback converter
- If both rhwp and the fallback converter fail, tell the user and use Markdown only

## Reusing source images

- In a deck with image extraction applied (extraction only and both in kickoff question 25), extract insertion candidates from each submitted material (pdf, hwpx, pptx, docx) with `scripts/extract_images.py` right after the kickoff answers arrive
- The extraction thresholds are 64px on a side, 2KB in size and 8,192px in area
- Bullets and background fragments are excluded from the candidates
- The thresholds are low to recover small CI and agency logos
- The kind in the manifest is an estimate from the dimensions and file size, so confirm the actual kind by viewing the image
- If there are many candidates, raise the thresholds with `--min-px` and `--min-kb`
- manifest.json records the size, ratio and kind (photo, logo, map, diagram) of each image
- The source page number is recorded only for images taken from a PDF (hwpx, docx and pptx hold no page breaks)
- Images taken from hwpx, docx and pptx record their path inside the ZIP (member)
- Check how an image is used where the body XML references the member file
- (Adopt) Photos of similar projects, site photos, maps, company and agency logos, architecture diagrams that are hard to reproduce with templates and recipes
- (Do not adopt) Images that templates and recipes can reproduce, such as methodology diagrams, charts, module and Task structure diagrams, simple system diagrams, and images of captured tables
- Typeset non-adopted kinds again with templates and recipes
- The user makes the adoption decision
- The script output is material for the candidates. The model views the image files and writes the insertion candidate list (number, file, source location, kind, target slide) with the images that belong to the adopt list
- Write the insertion candidate list in 00_storyline.md and present it with the storyline in the step 3 structure confirmation. When the user approves the structure without a comment on the candidates, treat the answer as adopting every candidate in the list. Summarize the images left out of the candidates by kind with the count and reason, and present the summary with the list. When no image belongs to the adopt list, state the fact in one line
- Set adopted images as paths in `src` of image blocks in composite and free (extracted slides use the `img{k}` slot)
- Relative image paths are relative to the folder of the storyboard file
- The bidder checks the copyright and usage rights of source images
- (Images the user provided) Images that the user provided as image files are separate from image extraction and are handled by the criteria below whichever option is chosen in the kickoff questions
    + (Purpose) First identify the purpose of the image from the wording of the request and the context of the conversation. Insert an image provided for insertion in a slide by the items below, and use an image provided to explain the request (a screenshot, a reference example of a form or design, material to read content from, and so on) as reference for understanding the request and writing the deck. Ask the user about an image whose purpose the context does not settle
    + (Selection request) When the user asks for a selection, view all the images provided, then select and insert the images that support the content of their target slides and match the terms and values of the slides. When several images carry the same content, select the one with the highest image quality. Apply the selection criteria the user gave first, and present the selected images and the images left out with the reasons
    + (Target slide) Insert the image in the slide the user specified. For an image without a specified slide, the model views the image, proposes a slide, and inserts it after the user confirms the slide in the step 3 structure confirmation (write the proposed slide in 00_storyline.md). When no slide connects with the content of the image, or its terms or values differ from the slide, also present that fact and the proposed handling (leaving it out, replacing it, and so on)
- In a deck with image generation (kickoff question 24) or image collection (kickoff question 25) applied, review the images generated or collected by the procedure of `references/images.md` and then insert them by the same rules as images the user provided

## Execution structure selection

- The default structure is modules and Tasks (`meta.structure` value module)
- Apply the default structure of each output type without asking
    + (plan) The plan chapter structure of technology development type projects among R&D plan presentations
    + (sections) The RFP chapter structure of non-R&D call presentations, the RFP chapter structure of system build and operation and maintenance among IT projects, and the report section structure of report-style PPTs and briefing decks
    + (module) Proposal decks, report meeting decks, informatization planning and requirements definition, consulting type R&D projects, general planning PPTs
- Confirm in the kickoff questions only for documents not in the list and documents that do not seem to fit the default structure
- Signs that the module and Task structure does not fit
    + The contracting agency designates the contents
    + An institutional form designates the items
    + Execution units are split by year, division or target
    + A manuscript whose section structure is fixed is being converted
- (Example confirmation question) "This document seems to fit the plan chapter structure better than the module and Task structure. Which should we use?"
- If the user does not answer or the judgment is unclear, proceed with the default structure

### Types that use a chapter structure

- R&D plan presentations and non-R&D call presentations use the chapter structure of the plan and the RFP as it is
- Execution units in R&D plan presentations are written as `[1차년도]`, `[세부과제 1]`
- Execution units in non-R&D call presentations are written as `[수행부문 1] 부문명`
- Execution units in system build are written with the name of the requirement group, and in operation and maintenance with the name of the service area (`references/it-project.md`)
- Both types manage full coverage of plan items or RFP items with the section ledger (if `meta.structure` is plan or sections, lint checks full item coverage instead of the module and Task checks)
- List plan items and RFP items in `meta.rfp.tasks`
- Slides map to those items with `rfpTasks`
- (Consulting type R&D projects) Survey and planning projects ordered with an R&D budget use the R&D plan for the contents and the engagement type skeleton for content design, and `meta.structure` is module (`references/rnd-plan.md`)

## Full Task coverage

### ID scheme

- RFP work item IDs (`T1`) are used only for internal tracking in the section ledger
    + In a requirement trace tag deck, the RFP work item ID is the requirement ID as written in the RFP and is typeset in the trace tag of the band (Trace tags section)
- Task IDs (`M1-T2`) are identifiers designed by the bidder
- Task IDs appear in section titles and markers
- The section ledger keeps the mapping of RFP work item IDs, Task IDs and slide IDs
- The slide list of the section ledger maps one to one to the slide list of the storyboard

### Placing RFP work items

- Place every RFP work item in `meta.rfp.moduleTasks[].rfp` (omissions are lint FAIL)
- If the number of designed Tasks is below 60% of the number of RFP work items, record the reason for merging in `00_strategy.md` (lint WARN)

### Module overview slides

- Place one per module (none or two or more is lint FAIL)
- The template is `module_overview` (columns are Tasks, rows are process, data used, deliverables)
- The process, data used and deliverables boxes are typeset as left-aligned bullets even with a single item (treated as a table where the comparison line condition and the whole table condition always hold, applied by the builder. Criteria in the `references/writing-rules.md` tables section)
- For an extracted slide used as a module overview, write its number under the module_overview role of the registration settings (`references/extracted-slides.md`)
- Show every Task of the module (omissions are lint FAIL)
- Module overview slides are excluded from the Task slide appearance count

### Task slides

- Every Task appears in `moduleTasks` of at least one slide (non-appearance is lint FAIL)
- lint names Tasks without slides as missing numbers (for example T2 when only T1, T3 and T4 have slides)
- Number Tasks in a module consecutively from T1 (gaps are lint WARN)
- Slide items are work target, data source, work scale, work method, deliverable and one measured sample
    + Item names follow how the Task is done (e.g. a survey Task uses survey target, survey scale and analysis method)
    + Work scale uses the unit that fits the Task's method (survey scale, design scope, application targets and so on)
- Section titles use the format `[Module 1] 모듈명` (the square brackets keep it from colliding with the period of the section number)
- Markers use the format `Task 1-2. Task명`, which includes the module number (`Task 2.` without the module number cannot be told apart from the Tasks of other modules)
- The marker of a slide that bundles several Tasks follows the marker length limit (30 Korean-equivalent characters) and whether the Task numbers are consecutive (a form that lists only numbers with commas, such as `Task 1-1, 1-2.`, cannot show which number belongs to which Task name)
    + (Within the limit) Pair each Task number with its Task name and join the pairs with a middle dot that has a space on each side (` · `) (example: `Task 1-1 Market trends · Task 1-2 Policy review`)
    + (Over the limit, consecutive numbers) After the number range, join a short name per Task that carries both its target and action, using "and" (example: `Task 1-3~1-4. Ecosystem diagnosis and awareness survey`. Commas and "and" for 3 or more)
    + (Over the limit, non-consecutive numbers) Split the slide by Task
- References to a Task in body text also use the `Task 1-2` format
- Headlines do not repeat the numbers in the section title and the marker (execution plan slide headlines section of `references/headline-patterns.md`)
- Module items in the contents and dividers also use the format `[Module 1] 모듈명`

### Task slide layout

- Design a different layout that fits the content of each Task
- The Task slide layout check applies when there are three or more Task slides
- If all Task slides use the same layout, lint FAIL
- If the number of layout types is below half the number of Task slides (at least 2 types), lint WARN
- If three or more Task slides of one module all use the same layout, lint WARN
- Replace chart data, table values and item text of samples with engagement content
- If the number of items in a sample does not fit the engagement, adjust the number of items
- If it still looks awkward after adjusting, choose another recipe
- General layouts without topic restrictions
    + (chart_text) One chart and implications
    + (chart_two) Two charts and findings per chart
    + (table) Full-width table
    + (analysis_four) Four charts in quadrants
    + (key_numbers) Key figures and implications
    + (illustrative) Sample deliverable table with the Illustrative tag
- Examples by Task content
    + (Surveys and statistical analysis) chart_text, chart_two, analysis_four, key_numbers, market_sizing, pest_scan
    + (Cases and history) benchmark_cases, history_timeline
    + (Data comparison and lists) table, composite with two tables side by side
    + (Interviews and surveys) interview_plan, survey_design, interview_findings
    + (Analysis synthesis and screening) findings_synthesis, task_funnel, option_evaluation, strategy_review
    + (Procedure and stage design) verify_steps, kpi_development, steps
    + (Structure and system diagnosis) value_chain, industry_chain, alignment_pyramid, logic_model, business_model, swot, env_to_strategy
    + (Tasks and definition sheets) task_definition, project_breakdown
- For content not in the examples, choose a recipe with a matching purpose in `references/recipes.md`
- The parametric `task` is a layout that holds the Task design table (work target, data source, work scale, work method, deliverable) and a measured sample on one slide

### Volume

- One Task per Task slide is the default
- Use the `task_multi` group only when the contracting agency limits volume (without `meta.pageLimit`, lint FAIL)
- With a volume limit, group up to 2-4 Tasks per slide (3-4 is lint WARN, 5 or more is lint FAIL)
- `task_multi` is a matrix with Tasks as columns and item labels (data used, method, deliverable) as rows
- For row alignment, write items in the "label : value" format (`"활용자료 : 평가 규정"`)
- Even with a volume limit, mix matrix, table and step layouts
- 2-8 slides per module (outside the range is lint WARN)

## Project organization

### Templates

- The project organization chart uses the `org` template
- The staffing table uses the `table` template
- The staffing table columns are number, role, name, affiliation, major, degree, participation period, participation rate, career
- Write staff one per table row
- Include "투입인력" in the marker or section title so lint recognizes the staffing table
- Use `staff_card` to show the careers and track records of four or more people as cards
- staff_card omits the photo column when there are no photos

### Project organization chart layout

- The reporting line is a vertical arrangement in the order contracting agency, project lead (PM), quality manager (PL), module teams
- The quality manager is internal staff, so place it between the project lead and the module teams
- The advisory committee connects horizontally to the right of the project lead
- The number of module boxes matches the number of designed modules (fewer is lint FAIL)
- Module boxes are placed automatically in one row up to six and in two rows from seven (for large engagements and consortiums)

### Leader titles

- Use the leader titles written in the RFP
    + (Examples of overall leader titles) 총괄책임자, 연구책임자, 과제책임자, 사업책임자, PM
    + (Examples of quality leader titles) 품질관리자, 품질책임자, PL, QA 책임자
- If the RFP has no leader titles or the engagement does not designate leaders separately, confirm in the kickoff questions
    + (Example confirmation question) "What should the overall leader and the quality leader of this engagement be called? Without a designation, I will write 총괄책임자 and 품질관리자"
    + If the user does not answer, use 총괄책임자 (PM) and 품질관리자 (PL)
- Use one title per role within a deck (mixing is lint WARN)

### Staff consistency

- Place the project organization chart and the staffing table together (only one of them is lint FAIL)
- The staff sets of the two slides match (staff on only one side is lint FAIL)
- Staff recognition formats of lint
    + (Staff cells) In the pm, qa and team member cells of the organization chart, the name cells of tables whose header row has a name column, rows labeled with a name, and the name of staff_card, the name at the front of the cell is recognized regardless of the job title (for example 김수연 in "김수연 부사장")
    + (Other text) `[인력A]` and "name + consulting firm or research institute job title" are recognized (for example 수석컨설턴트, 수석위원, 책임연구원, 시니어 매니저, Partner)

### Company organization chart

- The company organization chart uses the `orgchart` template
- The organization slide created by company2slides.py is a bullets layout with expertise per team
- If an organization structure diagram is needed, replace that slide with `orgchart`
- The capacity is 2-8 divisions and 1-6 teams per division
- With nine or more divisions, only the first eight are typeset (build warning)
- Management support (left of the CEO) and the advisory committee (right of the CEO) are placed in the same row as the CEO to keep the reporting line to one horizontal line
- The organization chart shows only division names and team names
- Every team is typeset as its own box without abbreviation
- The maximum of 8 divisions and 6 teams is supported in a full-width layout without the staff table
- On slides with the staff table, if there are seven or more divisions, the organization chart width is enlarged to 76% of the body width
- If vertical space is still short after enlarging, build warning
- Present staff composition with the `people` table

## Contents

- Design the contents according to the RFP and the purpose of the document
- Without an RFP designation, start from the chapter structure 제안개요, 제안업체 현황, 사업수행계획, 사업관리부문 (`references/skeletons.md`)
- Choose only the sections the engagement needs from the skeleton's section candidates
- In decks with the module and Task structure (`meta.structure` value module), placing a slide that gives an overview of all modules and their order is recommended (e.g. the process slide of the `process` template and so on)
    + (Purpose) Readers grasp the whole work structure before the detailed slides of each module
    + (When to reflect) Reflect it in the table of contents at the work plan design step that sets the modules and at the storyline step that sets the table of contents
    + (Volume) One slide is recommended for most engagements, large engagements included
    + (Two or three slides) Consider them for engagements whose RFP asks for a detailed module list and for complex, very large engagements with many stakeholders (e.g. a consortium, a complex delivery structure and so on), and adopt them conservatively, only when the need is clear
    + (Position) Choose it to fit the order of the document, the RFP requirements and the purpose of the work (e.g. after the strategy slide in 제안개요, at the start of the 사업수행계획 chapter and so on)
    + (Difference from module overview slides) A module overview slide covers the Tasks of one module, so place it separately from the overview slide

## Trace tags

- A trace tag shows the original location a slide matches, typeset below the chapter tracker of the band (where evaluators compare the slide with the RFP or the plan)
- It applies to the body slides of a deck with `meta.trace`
    + (Requirement trace tag) IT project decks whose RFP lists requirements with IDs. `meta.trace` is `{"kind": "requirement"}` (Requirement matching section of `references/it-project.md`)
    + (Plan trace tag) R&D plan presentation and non-R&D call presentation decks for which the user submitted the original plan. `meta.trace` has the form `{"kind": "plan", "doc": "연구개발계획서"}`, where doc is the document name of the original (Plan matching section of `references/rnd-plan.md`)
- Register the original items in `meta.rfp.tasks` and match slides with `rfpTasks` (decks of the module and Task structure use the matching in `meta.rfp.moduleTasks[].rfp`)
- The build typesets the tag text from the registered content and keeps the original names unshortened (same as the Task marker notation)
    + (Requirements) Pairs of ID and name after the parenthesized title "(요구사항)" (example: "(요구사항) SFR-001 통합 회원 관리"). Two or more pairs are joined with a middle dot with a space on each side (` · `) (example: "(요구사항) SFR-001 통합 회원 관리 · SFR-002 권한 관리")
    + (Plan) Pairs of contents item and pages after the document name (example: "연구개발계획서 2-3) 연구개발과제의 내용 13-17쪽"). Two or more pairs are joined with the middle dot
    + (Page range) The slide `tracePages` when given, otherwise the `pages` of the registered item (set `tracePages` on a slide with one matched item)
- One slide delivers one conclusion in its headline and matches the original items under that conclusion (one message per slide. Items with different conclusions go to separate slides)
- The tag is typeset in one line within the band width (the build warns when it exceeds one line)
    + (Tags over one line) When the tag of the items under one conclusion exceeds one line, write the ID range and the name of the requirement group in `traceTag` (example: "(요구사항) SFR-003~014 민원 답변 지원 기능"). Present the ID and name of each requirement in the body
    + (Direct text) The text of `traceTag` is typeset as written (in a requirement deck the direct text includes every matched ID of the slide, written directly or inside a range)
    + (Per-item page ranges) On a plan deck slide with two or more matched items, write the page range of each item in `traceTag`
- Register IDs, names, contents items and pages exactly as written in the original and check the registered content against the original with code
- Body slides without a matching original (bidder profile, strategy and the like) are typeset without a tag (lint prints the list as INFO)
- Present the matching of each slide in the section ledger and 00_storyline.md at step 3 structure confirmation
- When the user tells you to leave the tags out, do not set `meta.trace`

## Score attribution

- Attribute every non-quantitative detailed evaluation item to `evalItems` of at least one slide (zero is lint FAIL)
- Quantitative evaluation items (credit rating, number of track records) are excluded from slide assignment
- If the slide share of an evaluation item is half or less, or twice or more, of its score weight share, lint WARN
- Internal evaluation vocabulary in slide text (배점, 채점, 방어 논리, 결정 장소, 귀속) is lint FAIL

## Headlines

- Fix headlines at the storyline step
- The storyboard writing step uses the fixed headlines as they are
- For slides with topic patterns, replace only the keywords in the patterns of `references/headline-patterns.md`
- For topics without a pattern, write the headline as a conclusion sentence that follows the writing rules
- The headline limits are 50 characters for one line and 100 for two lines (over 50 is lint WARN, over 100 is lint FAIL)
    + Characters are Hangul-equivalent characters (text width divided by the width of one Hangul syllable; English decks use the same width basis)
- Page sizes narrower than 16:9 reduce the one-line limit by the headline width ratio (A4 43 characters, 10.83×7.5 40 characters, 4:3 37 characters; the two-line limit is twice the one-line limit)
- Write headlines as conclusion sentences (lint WARNs a topic label of 2-12 characters with no space, such as "추진배경")
- Headlines are typeset at 18pt for both one and two lines
- Shorten the text to fit a headline on one line
- check_layout reports inconsistent headline font sizes
- Write grounds, conditions, assumptions and similar content in `note` or `footnotes` (the build adds ※, a number, and the label of a note without one, per `meta.footnoteStyle`)
- Write note items without a label by default
    + (Number-style deck) The build adds the note label, so legends, bases, caveats and similar notes share one style
    + (Items citing a source) An item that cites a source follows the source mark rule
- (Footnote superscript) In a deck that chose numbers with body superscripts in kickoff question 17, write `[^N]` after what the note supplements in the body (N is the position in the slide `footnotes`. Writing criteria in the Notes section of `references/writing-rules.md`)
- Starting with a content label is recommended for an explanation that sits inside a box right under a figure or item name (a label is one word without spaces followed by a colon)
    + (Where, for example) Text read as part of the box, such as the note of a number card (numbers), which does not suit the footnote label "Note:"
    + (Label examples) "Formula:" (the calculation of a figure), "Basis:" (the reference point of a figure) and similar labels (the material a figure comes from starts with the deck source mark)
- In a ※-style deck, the build adds no ※ to a note that starts with a label
    + (Reason) The label already tells what the line is
    + (Customization) When ※ is needed, for example by a client template, the author writes ※ before that item (the build keeps it)
- Material cited in source lines and notes is external material the reader can look up (do not cite items such as the target RFP, input files, internal documents, security-restricted material, personal information, the user's request, internal reasoning or the drafting process as sources)
- Slides where a source does not belong, such as the cover, contents and dividers, get no source
- (Source omission judgment) A deck that chose on in kickoff item 21 leaves out, by the model's judgment, the sources of chapters and slides where a source is not customary (targets and omission scope in kickoff item 21)
- (Source placement) Sources are set at the position chosen in kickoff item 22 (where to write them and how each placement is set are in the notation section of `references/writing-rules.md`)
- Write each source item as `기관명 또는 저자명(연도), 자료명` (organization or author (year), material name)
- When several sources carry the same information, cite one representative source only (citing several sources for the same information lowers readability and adds to the reader's cognitive load)
    + (How to judge) When a sentence is supported well enough whichever of the sources is cited, treat them as sources of the same information
    + (Selection criteria) Select the most reliable source (whether it is the original source, whether it has editing and verification, and so on); among equally reliable sources select the one that covers the widest range of the cited content
- Start the first source item and any note item that cites a source with the same source mark as the deck sourceLabel ("Source:" in a default deck; details in the notation section of `references/writing-rules.md`)
- Keep the note label and the source mark in one language pair across the deck (e.g. "Note:" with "Source:", "참조:" with "출처:")
- Notes and the source line are set in the line-broken form (default)
    + (Same-label notes of a number-style deck) Two or more notes with the same label or none take one line each, told apart by 1) 2) after the label on the first line (from the second number on, items align with the start of the first)
    + (Different-label notes of a number-style deck) With different labels, each item takes one line with its own label (the texts start in one column)
    + (Notes of a ※-style deck) Each item takes one line (an item that passes one line aligns its second line onward after its own ※ or label)
    + (Source line) Only a source line that passes one line is set one source per line (both styles)
    + (Alignment of the source line) The second source onward aligns with the start of the first source
- Run-on is set with `footnoteInline: true` on the slide (the build never switches the line-broken form to run-on by itself)
- Run-on is considered for a slide where the situations below occur together even after the minimum note count and the source citation rules are applied
    + (Body overflow) On the slide built in the line-broken form, the body overflows or overlaps (confirm with a check_layout FAIL or the PNG)
    + (Line saving) Running on removes two or more lines in total from the bottom notes and source line (confirm with the build)
- Run-on notes and source lines are set as below
    + (Same-label notes of a number-style deck) Runs on in one paragraph, as in "Note: 1) A   2) B   3) C" (3 spaces between items)
    + (Different-label notes of a number-style deck) No run-on (each line keeps its own label)
    + (Source line) Runs on in one paragraph, as in "Source: A; B; C" ("※ Source: A; B; C" in a ※-style deck with footnoteSourceMark)
    + (Notes of a ※-style deck) No run-on (each line keeps its ※)
    + (Paragraph past the line end) A run-on paragraph that passes the line end aligns its second line onward after the label
- Keeping run-on slides as exceptions within the deck is recommended (when several slides call for it, review the amount of notes and sources in the deck)
- (Judgment in context) The label and run-on guides above sum up common practice, so make the final call on applying them from the context of the whole slide
- (Headline keyword emphasis) A deck that chose on in kickoff item 19 sets the important phrases of the headline in `accent` (off by default. `accent` in a deck with emphasis off is not typeset)
    + (Emphasis criterion) Set an emphasis criterion that fits the purpose and readers of the deck at the storyline step and write it in 00_storyline.md (the criterion differs by deck, so the model sets it to fit the engagement)
    + (Consistent use) Apply the criterion in the same way to every headline of the deck
    + (Number of phrases) One headline can have several phrases that meet the criterion (a headline with no such phrase is typeset without emphasis)
    + (Emphasis range) Keep the emphasis phrases to part of the headline (emphasis on most of a headline loses its effect)
    + (Format) Write one phrase (string) or several phrases (array) in `accent` exactly as they appear in the headline (a phrase missing from the headline is a lint WARN)
    + (Emphasis color) The build typesets them in the theme emphasis color (criteria in the color item of the Design system section)

### Subject term

- Use the RFP term first for the subject term
- Without an RFP term, choose by the nature of the output (`references/headline-patterns.md`)
- Even if the public contract form is an academic research service, refer to consulting content as 본 과업
- If there are several candidate terms or no RFP term, confirm in the kickoff questions
- If the user does not answer, use 본 과업 for public engagements and 본 프로젝트 for private ones
- Use one subject term within a deck (mixing is lint WARN)
- Replace engagement expressions in template labels and sample text with the chosen subject term (the replacement list is in the subject term section of `references/headline-patterns.md`)
- The exceptions are RFP form names (과업지시서, 과업 세부내용) and structural labels such as VISION and SCOPE
- An engagement label left in a non-proposal output is lint WARN
- Change proposal-only labels to fit the output type
    + Set labels shared by the whole deck once in `meta.labels` (keys and defaults in the label slots section of `references/templates.md`)
    + Change the engagement column header and the report row group name of the gantt (defaults "과업", "보고회") with `taskHead` and `reportHead` of gantt
    + Set the company name on the cover and closing slides with `meta.company`

## Hero elements

- A deck is a communication tool that persuades readers, so set at the storyline step the elements readers should remember after skimming
    + (Reason) On a slide where every element has the same weight, readers have to find the element that holds the conclusion themselves
    + (Scope) One hero element on every body slide and hero slides in the whole deck (1-3 or so for a deck of 10-30 slides)
    + (Timing) Set them with the headlines at the storyline step and write them in 00_storyline.md (the user approves them at the step 3 structure confirmation)
    + (Format) Add the hero element in one line to each headline in the per-slide headline list and add the selection reason to each hero slide
- Choose the hero element from the body elements that directly hold the conclusion of the headline
    + (Examples) The recommended option column of an option comparison table, the bar a chart message points to, the result column of a flow, a goal box, the conclusion strip of a synthesis box, a key figure, a conclusion sentence and so on
    + (Form) A sentence, table, chart, diagram or picture, whichever fits the slide content
    + (Pictures) Choose a picture in a deck where the user asked for pictures or adopted source images, and in a deck with image generation or image collection applied
    + (Specific to the engagement) Replace an element that would still hold in another deck after the engagement name is swapped with an element that holds real names, measured values or the conclusion of this engagement
    + (Text slides) The hero element is one conclusion sentence. Place it in an existing element that holds a sentence, such as a conclusion band, the conclusion strip of a synthesis box, a goal box or a Key Point band that gives a selection reason or judgment criterion
- Select hero slides from the body slides that directly hold the conclusion of the one-line storyline
    + (Examples) The key problem, the strategy, the recommendation, a measured sample that grounds the differentiation, the expected outcome and so on
    + (Number) 1-3 or so for a deck of 10-30 slides. For a deck whose volume differs from this guide, set the number to fit the volume and the chapter structure (the more hero slides there are, the smaller the difference in weight between slides)
    + (Layout) Choose a template or recipe in which the hero element takes half or more of the body. Build the other elements as the grounds or conditions of the hero element
    + (Content) Secure real names, measured values and sources for these slides before the other slides, so that they have the fullest grounds in the deck
- Assign emphasis to the hero element first
    + (Means) The largest area in the body, the end of a flow or the center of the body group, tint fill with bold text, theme color fill and other means that the design system defines
    + (Emphasis colors) In decks that chose them in kickoff items 19 and 20, set the headline emphasis phrases and the emphasized chart bars so that they point to the same conclusion as the hero element
    + (Focus) Outside the hero element, use tint fill and bold text only where they mark a content attribute (when several elements are emphasized, the hero element is not seen first)
- The storyboard writing step implements what 00_storyline.md sets, and the squint check of the step 8 visual review confirms the result (Review system section)
    + After approval, replacing a hero slide or changing the number of hero slides needs the user's confirmation again
- "Hero element", "hero slide" and "squint check" are terms of the design stage. Do not write them in slide text (lint reports 히어로, 흐린 눈 and the English terms as FAIL)

## Writing rules

- Read `references/writing-rules.md` before writing the storyboard
- (Sentences) One message per sentence, noun-ending style in the body
- (Simple sentences) Simple sentences with one subject and one predicate
- (Symbols) Replace em dashes with commas or periods
- (Phrases) The lists of lint FAIL expressions and lint WARN vocabulary follow `references/writing-rules.md`
- (Fixed wording) Keep the standard spelling of key RFP wording
    + Standard spellings are exempt from the lint sentence norm checks, so register only names that appear in the RFP text (`references/strategy.md` Key wording)
- (Figures) Mark unconfirmed figures with the `[확인 필요]` placeholder
- (Marker repetition) Body titles, cell titles and first lines do not repeat the marker text (Notation section of `references/writing-rules.md`)
- (Key Point band) Use the band only for judgment criteria, formulas, follow-up links, selection reasons, timing, principles or similar content that is not in the headline or body
    + Delete a band that only repeats the headline or summarizes the body
    + Write one-line formulas or conditions in `footnotes` to free body height
    + Write `pointLabel` and the `label` of free callout blocks only in a label cell format deck (kickoff item 18)
    + Label text follows the writing principles in the Key Point labels section of `references/writing-rules.md`
- lint reports writing rule violations as FAIL and WARN

## English decks

- English decks use the same templates, build and review procedure
- The writing rules, the headline style (kickoff question 5) and the lint writing rule checks apply only to Hangul text
    + The em dash and en dash checks also apply to English text (lint FAIL)
- Template and block default labels are Korean, so set English labels for the whole deck in `meta.labels` (keys, defaults and an English example in the label slots section of `references/templates.md`)
    + The resolution order is the slide slot value, then `meta.labels`, then the default
    + Set only the labels that differ per slide in the slots
    + In a deck where only some slides are in English, set only the labels of the templates those slides use, or set them in the slots of those slides
    + Keys left out are typeset with the Korean defaults, so set every label of the templates the English deck uses
    + lint reports unknown template, block and slot names and type errors in `meta.labels` as FAIL
- The default Key Point band format (tint box without a label) needs no English label
- A deck that sets the Key Point band in the label cell format writes the `pointLabel` of each slide in English
- The scope structure labels (visionTag, scopeTag, outputTag) are typeset at 10pt, so write them in uppercase Latin letters (other text gets the check_layout 11pt minimum WARN)
- Set the language tags of the PPTX text with `meta.labels.language` (default latin en-US, east_asia ko-KR for runs that contain Hangul; finalize.py applies them)
- Keep the placeholders (`[회사 확인]`, `[확인 필요]`) as they are in English decks, since lint finds unfinished items by them
- The common part (company2slides.py output) is generated with Korean text, so translate it into English after copying it into the storyboard
    + Translate headline, marker, section, chapter and slot text
    + Keep id, template, slot keys and placeholders as they are
- Source and note lines starting with "Source:" or "Note:" are recognized the same way as "출처:" and "자료:"
    + Add note tokens of other languages in `meta.labels.notation.source` (the built-in tokens stay)
- Headline and marker character limits are checked in Hangul-equivalent characters (about twice as many English characters fit in the same width)
- English names and English staffing tables are recognized as described in `references/storyboard-schema.md`
- In the visual review, check that no slide still shows a Korean default label

## Design system

- (Band) Section number 32pt, section title 20pt, chapter tracker on the right 18pt
    + The headline area is between the upper line (y 1.05) and the lower line (y 1.80)
    + The headline is 18pt bold, centered between the two lines
    + The marker is typeset at y 2.02 with a square shape and 18pt bold
    + The body area is y 2.32-6.92 (the footnote and source rows are based on y 6.78)
    + If the marker text is empty, the marker shape is omitted
    + The body area stays the same even when the marker is omitted
    + The trace tag is typeset in one line below the chapter tracker, right-aligned in 11pt secondary gray (one line spans the full band width. Decks with `meta.trace`)
    + Source 10pt, page number 11pt at the bottom right
    + The coordinates above are inches for 16:9 (other page sizes are converted by the page height ratio)
- (Page size) `tokens.scaled()` converts coordinates per page size
    + Set the page size with `meta.layout`
    + build.js and lint.py apply the `--layout` argument over `meta.layout`
    + The body width relative to 16:9 is 87.7% for A4, 81.2% for 10.83×7.5 and 75.0% for 4:3 (ratio of widths)
    + The text volume of the samples (`assets/recipe-demos.json`, `assets/proposal-templates.json`) is for 16:9
    + For page sizes narrower than 16:9, shorten box text by the body width ratio (overflow is reported as a build warning and check_layout FAIL)
    + When typesetting several page sizes from one storyboard, write shortened text for narrow page sizes in `byLayout` of the slide (`references/storyboard-schema.md`)
    + Label columns and subject boxes are typeset at least as wide as the longest word fits on one line
    + Resolve the line break inside a word warning (check_layout) by rewriting the text that holds the line-end word per page size in `byLayout`
    + (Bracketed qualifiers) Remove them or move them to the front (for example '(연구개발) 핵심기술 개발')
    + (Figures with units) Move the figure word to the front (for example '○○명 면담, ○○○명 설문')
    + (Units in table cells) Move the unit to the header (for example header '규모 (억원)' and cell '연 ○○')
    + (Comma lists) Join the items with a particle (for example '산출물명과 판 번호, 제출일 순서')
    + (Long modifiers) Shorten them so the figure word stays on the upper line (for example 'AI 공급기업 ○○개사')
    + (Not recommended) A space between figure and unit and forced line breaks (they cause a new break inside a word or a box text fill warning)
- (Color) The color scheme is black and white
    + Choose the theme from navy (default), mono and a user-specified color (kickoff question 6)
    + Use the theme color (navy #1F3864, mono #2B2B2B, the user-specified base color) only for label cells, chevrons, conclusion bands, markers and emphasized figures
    + The mono theme sets tints and secondary gray text in achromatic colors too
    + Body panels and table bodies use a white background with a 0.5pt gray border
    + Use a tint fill for marks grounded in the content (emphasized targets, elements that differ in a content attribute and the like)
    + (Emphasized targets) Apply a tint fill together with bold text to the result column of a flow, goal boxes, summary rows and the like (a tinted box with regular-weight text is taken as inactive next to white boxes)
    + (Content attribute distinction) Apply a tint fill to elements that differ in a content attribute such as the performer or the progress state (examples: system work in a flowchart, the current point in a timeline)
    + (No alternating fills) Do not fill table rows, table columns or side-by-side shapes in alternating colors (a fill that follows the layout order shows no difference in content)
    + Emphasis colors are used only for headline emphasis phrases and emphasized chart bars (decks that chose on in kickoff items 19 and 20)
    + The headline emphasis color has the hue of the theme color at the lightness that gives 7:1 contrast on white (#30579C in the navy theme. The theme color itself cannot be told from the body text color)
    + The headline emphasis color of the mono theme and achromatic custom color themes is red #C0392B (an achromatic emphasis color cannot be told from the body text color)
- (User-specified color) Write the color the user chose in `meta.themeColors.base` as a six-digit color code
    + For a color given by name, write a representative color code and tell the user the code applied
    + The build computes the colors of conclusion bands, charts and tints from the one base color (computation rules in deriveTheme of `scripts/tokens.js`)
    + For the secondary gray (textMuted), which the base color computation leaves out, write the achromatic #595959 together with base (the same value as the mono theme. The navy theme's #52596C is a navy-tinted blue gray that mixes with base colors of other hues)
    + If the base color's contrast with white text is below 4.5:1, the build lowers its lightness and prints the color codes before and after the adjustment
    + Record the adjusted color code in the completion report
    + The pastel color that carries white text (navyPastel) is computed at a lightness with a white text contrast of 3:1 or more
    + To set a specific color separately, write that color key together with base (written keys take precedence over computed values; the key list is in the themeColors color key section of `references/storyboard-schema.md`)
    + Emphasis colors can also be set with color keys (headline emphasis color accent, contrast-mode emphasized bar chartAccent. The navy and mono themes accept them without base)
    + If a directly specified color key falls below the contrast minimum for the text color placed on it, lint WARN
    + Assign light brand colors to keys that carry body text (navyPastel2, navyRamp items 2-3) and dark colors to keys that carry white text (navy, navyDeep, navyPastel)
- (Typeface) NanumGothic
    + Bold text uses the family name NanumGothic with the bold attribute (the same way PowerPoint saves bold formatting)
    + Use Hanja within the 4,888 KS X 1001 Hanja that NanumGothic contains
    + Hanja outside the range (some name Hanja, extension Hanja) are replaced by another font in PowerPoint, so write them with Hanja in the range or in Hangul
    + Body 12pt, dense tables 11pt, panel headers 14pt
    + The minimum font size for body text is 11pt (footnotes, sources and page numbers are exceptions)
    + Uppercase English structural labels such as VISION and SCOPE keep their original size, so they are excluded from the 11pt minimum check
    + Font handling in extracted slide playback follows the playback corrections in `references/extracted-slides.md`
- (Spacing) 0.20 inch between shapes, 0.42 inch from slide edges
    + Inner margins are 0.07 inch for text boxes, 0.045 inch left and right for theme color label cells, 0.05 inch left and right and 0.03 inch top and bottom for table cells
- (Tables)
    + Table cell fills use only the theme color, tints, gray and white
    + Use a table cell tint for purposes grounded in the cell content, such as emphasis, an inactive mark or an attribute distinction (the rule against alternating fills is in the color item)
    + Set white for empty cells
    + Capability comparisons use Harvey balls with the ● ◐ ○ symbols in table cells
    + The circle color of Harvey balls is the body text color
    + Keep the Harvey ball legend adjacent to the table
    + Column widths are computed automatically from the one-line width of cell text
    + Groups of continuous data columns, such as role codes, yearly figures and evaluations per option, have the same width
    + Bullets apply to cells with two or more items and to cells in the lines given with `bulletRows` and `bulletCols` (`bulletRows` leaves out the label columns of `labelCols`. Text wrapped into several lines is one item)
    + The criteria for giving lines (comparison line condition, whole table condition) are in the `references/writing-rules.md` tables section
    + Column alignment is set for every table at the storyboard stage with `align` (format in `references/templates.md` table typesetting)
    + The rules for judging column alignment are in the `references/writing-rules.md` tables section
    + The vertical alignment of cells is centered for the whole table
    + The cells of one comparison line are either all single-item or all multi-item (bullets in lines hard to match follow the comparison line condition)
    + Table text fill below 60% is a build warning
    + Row height limits are 0.5 inch for text-only one-line rows, the height holding 1.3 line spacing for multi-line rows (0.8 inch or less), and 0.8 inch for tables with Harvey balls
    + Multi-line cells widen line spacing up to 1.3 as far as the row height allows
    + Adjust the number of rows and row heights so the table ends within the body area
- (Table merging) Decide at the storyboard writing step whether to merge rows or columns with continuing identical values
    + The criterion is the relation between neighboring rows
    + Merge rows where a higher-level category (category, stage, module, owner) actually continues
    + Do not merge rows whose values are the same by chance, tables where each row is an independent item, or comparison tables that must show row-by-row correspondence
    + Merging is specified with the `merged` field of the storyboard
    + The builder merges only as specified by `merged`
- (Alignment) Horizontal alignment is uniform per column, vertical alignment is uniform per row
    + A single item is centered without a bullet, even when it wraps into several lines (table columns and bullet lines given in tables follow the `references/writing-rules.md` tables section, module overview slides are an exception)
    + Two or more items use left-aligned bullets and vertical centering
    + Cells of the same column use the same horizontal alignment
    + Cells of the same row use the same vertical alignment
    + Boxes of the same level placed side by side use the same horizontal and vertical alignment
    + Short label boxes are centered
    + A single box with a different alignment is limited to cases with a clear emphasis purpose
- (Vertical fill) Distribute the remaining height of a panel to the item spacing (18pt limit)
    + The spacing distribution is based on the remaining height measured with PowerPoint line height (1.4 times the font size)
    + Sibling bullet areas of the same level share one spacing per group, the smallest of their per-area spacings (it follows the tightest area, so overflow does not grow)
    + Templates and blocks define the groups (strategy pillars, scope modules, grid cells, side-by-side panels, career areas of staff cards and so on)
    + Vertically stacked sibling boxes (stack boxes, grid rows, vertical flow boxes) get the same height when their needed heights differ by one body line or less (grid rows with a set font size and title-only flow boxes are left out. No snapping when short height would leave any box below its needed height)
    + Areas with one paragraph or none and label boxes are left out of the group spacing. Single boxes and free layouts keep their own spacing
    + Fonts keep the level's reference size during filling
    + The target fill ratio is 70% or more
    + If a bullet box with two or more items still has more than 45% empty space after widening item spacing to 18pt, build warning (empty space)
    + A fill ratio below 45% in bordered boxes and in text boxes within panels is a check_layout warning (not enough box content)
    + Body vertical fill below 70% is a check_layout warning
    + Code warnings are a floor
    + If half or more of a box looks empty to the eye, fix it even without a warning
- (Horizontal fill) Text width is judged by an estimated width, the measured font width divided by a slack factor of 0.9 (about 11% wider than the actual rendered width)
    + Bullet boxes with a box text fill average below 65% or a longest line below 80% get a build warning (box text fill)
    + Synthesis boxes with an average below 90% or a longest line below 95% get a build warning
    + A synthesis box item longer than one line gets a build warning
    + A Key Point band sentence whose one-line width is below 50% of the inner width of the text cell is a check_layout warning (short Key Point sentence. The sentence width uses the measured font width without a slack factor)
    + Resolve short Key Point sentence warnings by lengthening the sentence, deleting it or moving it to `footnotes` (content composition section of `references/writing-rules.md`)
    + Parametric panels (bullets, cards, conclusion, compare row pairs) shrink the box width to the longest line and center the group
    + Resolve box text fill warnings by adding to item text (target, criterion, figures) or narrowing the cell
    + Boxes and tables with placeholders (`[회사 확인]` and so on) are excluded from the horizontal fill check
- (Height allocation) Rows side by side (`labeled`, `vsteps`) all get the same height if the longest row fits within the average height
    + The height limit of parametric panels is the height with item spacing widened to 18pt
    + Groups of parametric panels are centered vertically in the body
    + The spacing between row label boxes and content boxes is 0.14 inch (secured by narrowing the label box)
    + The natural height of composite text box blocks is 1.6 times the needed content height
    + The limit to which a composite block stretches to match neighboring cells is the capacity height of each block (grid section of `references/recipes.md`)
    + The remaining height of a composite is distributed in the order diagram rows, block capacity heights (table row heights, spacing between boxes, diagram size), spacing between rows (0.55 inch limit), vertical centering margin
    + If a composite cell height is smaller than the needed content height, the build warns of overflow risk
    + Among side-by-side composite cells, a cell with short content is centered vertically below the cell title
    + A composite cell holding only one table that is 0.3 inch or less shorter than its neighbor gets taller rows so the top and bottom ends align
    + The body group is placed in the body area so the margin below the marker equals the margin above the page number
- (Fill fixes) The order of fixes is adding content, shrinking and rearranging boxes, changing the form of expression, merging or restructuring slides
    + Apply the next step only when the previous one does not resolve the issue
    + On overflow, reduce the number of characters and items while keeping font size and alignment
    + When shrinking boxes, move the whole group to the center of the body by the freed space
    + If it still looks awkward after shrinking and rearranging, change the form of expression among table, chart, chevron and diagram
    + Fill empty space with elements that add information (share column, Harvey ball column and so on)
    + Write added items from facts confirmed in engagement material
    + For large cells, decide the scope of content first
    + The default vertical alignment of content boxes is centered
    + Top-fixed alignment is used only for notes and sources
- (Editing existing slides) When the user points out a defect in a specific slide, fix only the defect pointed out
    + Keep shape coordinates and sizes, connection structure, and header and label formatting
    + Fix defects that need a layout change only after user consent
    + After the fix, compare shape coordinates with the original to confirm only the intended changes remain
- (Shapes) The basic shapes of parametric, composite and free templates are rectangles, rounded rectangles with a radius of 0.05 inch or less, chevrons, straight lines, orthogonal connectors (split into straight lines) and circles
    + Diagram-specific shapes (flow arrows, Harvey ball pie slices, trapezoids of the strategy and house roofs, triangles and trapezoids of pyramid, funnel strips, porter arrowheads, storage cylinders, ellipses and diamonds of flowchart) are used only in their diagrams
    + Do not use icons, gradients, shadows, 3D, pill-shaped boxes, full-width color strips, vertical side strips, decorative lines below titles, or repeated grids of identical cards
    + (Ribbon decoration) Do not use a color strip that carries no text and runs along an edge of a box, card, text line or similar element in any typesetting, free templates and visual adjustments included (a decoration that does not fit the black-and-white base and rectangle-centered shapes)
    + (Side ribbon examples) A vertical color strip on the left edge of a figure card, a long vertical bar set to the left of a headline or subtitle, a strip of another color added to the left end of a conclusion band and so on
    + (Top and bottom ribbon examples) A full-width color strip at the top of the slide, a horizontal color strip along the top or bottom edge of a box and so on
    + The Key Point band uses one format across the deck, either the tint box without a label cell (default) or the tinted strip with a label cell on the left (option). Typesetting details are in the Key Point band section of `references/templates.md`
- (Charts) Use native charts only
    + Composition uses pie charts (six slices or fewer) or stacked bars
    + Item comparison uses horizontal bars in descending order
    + Time series use vertical bars or lines
    + Show data labels
    + No gridlines
    + Show the legend only on multi-series charts
    + Chart colors are the pastel family of the theme color (single-series bars of the mono theme are dark gray #666666)
    + For bar charts with negative values, the builder typesets a zero baseline and room for figures below negative bars
- (Chart use) Prefer item comparison and time series charts for data with 4 or more items on the category axis (4 or more periods for time series)
    + (How to apply) Apply the item counts as conventional examples, fitted to the nature of the source and the slide message
    + (2 items or fewer) Present two-year trends, two-item comparisons and similar data as a table with the two figures and the change
    + (3 items) Present a bar chart when the source gives just 3 categories or periods (e.g. public statistics published for 3 years and similar)
    + (Placing 3 items) Place a 3-item bar chart in a cell narrowed to its bar count so that the bars do not spread thick (e.g. one side of a two-column layout, a cell about 1/3 of the body width and similar)
- (Chart categories) Keep the category makeup of the source in the chart
    + (Item comparison) Use all categories of the source (when there are many, keep the top 4-5 and merge the rest into Other)
    + (Time series) Use consecutive periods of the source (when there are many, keep the latest 12 periods or a span of 4 or more periods that the message needs)
    + (Composition) Present all categories of the source (a pie chart, a composition table and similar) as a pie or a stacked bar (merge small categories into Other so that the share of the whole stays)
- (Chart emphasis) A deck that chose theme color or contrast color in kickoff item 20 sets the bars to emphasize in `highlight` of the chart (off by default. `highlight` in a deck with emphasis off is not typeset)
    + (Target) The bar the slide message points to (the bar readers should see first)
    + (When to apply) Set it only in charts whose message points to specific bars (a chart that compares all bars evenly is typeset without emphasis)
    + (Emphasis range) Keep the number of emphasized bars to the minimum the message needs (many emphasized bars lose the effect)
    + (Chart types) Single-series bar charts (multi-series bars, stacked bars, lines and pies are excluded because series colors tell their items apart)
    + (Format) Write one categories index (from 0) or an index array of the emphasized bars in `highlight` (an index out of range and a setting on other chart types are lint WARNs)
    + (Theme color) The emphasized bar takes the theme color deepened until its contrast with plain bars is 3:1 or more
    + (Contrast color) The emphasized bar takes a color of a different family from the theme color (orange #E67E22 in the navy theme, red #C0392B in the mono theme)
    + (Contrast color of custom color themes) Orange #E67E22 for a cool base color, navy #1F3864 for a warm one, red #C0392B for an achromatic one (changeable with the color key chartAccent)
- (Chart labels) Resolve label overlaps, clipping and slice label defects in the order below (methods and responses per defect are in the chart label adjustment section of `references/recipes.md`)
    + (Chart design) First design a chart that needs no label adjustment, with the type, point count and series count that fit its one message
    + (Position adjustment) Clear the remaining defects with the position codes and move distances of `labelPos` on the series
    + (Hiding) Among labels that still overlap after moving, hide only those the message does not need (keep hidden figures in at least one of the body, a note, the legend or another series label showing the same value)
    + (Switch to a table) When hiding drops figures the message needs, present a table instead of the chart
- (Images) Set a path or data URI in `src` of image blocks in composite and free
    + Without a logo, use the company name as text
    + An image block without `src` is typeset as a dashed placeholder box
    + check_layout warns about the small text of placeholder boxes
    + Before delivery, set an image for placeholder boxes or replace them with another block
- (Image captions) Decide for each image whether to give it text that describes it, such as a caption or a title, by the slide message and the role of the image
    + (Write) Images whose nature readers could mistake without a caption (e.g. deliverable examples, drafts, photos that need the place or time stated and so on)
    + (Omit) Decorative images, illustrations that show a body concept by analogy, sets of images listed as examples of items the body mentions and so on (no describing text in another form either)
    + (Double description) A caption does not repeat what the body, a cell title or text inside the image already conveys

## Briefing deck

- For short material used at reporting occasions, such as meeting reports, executive reports and sharing research results
- Set the volume limit with `--max`
- One chapter is one slide
- Sections within a chapter are placed as panels
- Omit dividers and contents
- Add cover and closing slides when needed
- Rewrite the headline as one conclusion sentence per chapter
- Split detailed grounds into appendix slides or switch to a report-style PPT
- The output of `md2storyboard.py --kind brief` is a skeleton draft, so finish it by refining headlines and templates

## Slide variety

- The variety criteria apply to every output type
- The unit of the variety check is the layout type
    + composite slides with the same recipe name are the same layout type
    + composite slides without a recipe name are distinguished by the number of grid cells and the combination of block kinds
    + Extracted slides are distinguished by `own:N` number
- The share checks apply when there are eight or more body slides (excluding digest slides)
    + The number of layout types is at least 30% of the number of body slides (at least 3 types; below is lint WARN)
    + The share of one layout type is 40% or less of body slides (above is lint WARN)
    + Slides filled only with bullet panels are half or less of body slides (above is lint WARN)
    + If five or more slides of one chapter all use the same layout type, lint WARN
- The same layout type can be placed up to three times in a row (four in a row is lint WARN)
- Choose layout types by content type
- Typeset content that can be expressed as a table, chart, diagram or chevron in that form
- Use tables or charts for figure comparison, chevrons or process diagrams for procedures and stages, and comparison tables for contrasts

## Layout type selection

- Slides with a set structure (cover, contents, divider, background and purpose, goals and scope, features, strategy, process, module overview, schedule, project organization) use parametric templates (`references/templates.md`)
- Analysis, survey design, methodology and management plans use composite recipes (`references/recipes.md`)
- For recipe slides, copy slots from the sample with the same recipe in `assets/recipe-demos.json`
- Replace the text and figures of copied slots with engagement content
- For simple structures without a recipe, use table, chart_text, chart_two, cards and steps
- Use the free template only for slides that templates and recipes cannot hold (3-8 slides per deck recommended; more than 8 is lint WARN)
- If the user provides a PPTX that holds slides to reuse, register extracted slides with the procedure of `references/extracted-slides.md` (what is reused is the diagram and shape layout of individual slides)
- If an extracted slide fits the content, use `own:N` first
- (Requests to apply a style) When the user asks to apply their own style, a company template or a designated design, explain the supported means and get the choice
    + (Supported means) Custom color theme, logo and company name, labels, page size, and extracted slides that reuse the diagram and layout of individual slides
    + (Deck style) Fonts, band and margins are typeset in the skill style
    + (Work that must keep the original style) For work that must keep the master and design of the original PPTX as they are, explain that a means of editing the original file directly is the fit
- List boxes (experience, track record, strengths, roles) fill 70% or more of the box height (the target fill ratio of the design system)
- If material is short, find additional grounds to secure facts
- Write the secured facts split by role, deliverable and performance figure
- Without material, ask the user or switch to a layout whose volume fits
- If text exceeds the box capacity, reduce the number of characters or items according to build warnings and check_layout results
- Replace placeholders in company fact recipes, features and staff_card (`[전문분야]`, `[N]명`, `[대표 실적]`, `[회사 확인]`) with bidder material
- The build replaces only the company name token (`__COMPANY__`) with `meta.company`
- Expert collaboration recipes (collaboration_structure, advisory_plan) are used in R&D program planning review response and R&D business planning engagements of wording track rnd (the planning committee practice of those two engagement kinds)
- Wording tracks mgmt and general use only the advisory committee slide (advisory_plan) or omit it
- Performance analysis recipes (performance_framework, representative_outcome, feedback_plan) follow the analysis areas and introduction items of the national R&D program performance analysis framework, so use them in R&D performance analysis engagements
    + Confirm analysis areas, outcome types and introduction items in the performance evaluation guidelines of the year
    + Non-R&D support program performance surveys and analyses use the indicator structure by input, output and outcome type in `references/methods.md`
- Use the common part by copying slides from the `common-slides.json` that company2slides.py made in the work folder
- Adjust id, chapter and secNo of the copied common part to the contents and keep the content as is
- If the original text or sample figures fit the engagement poorly, rewrite them to fit the engagement

- Argument part samples are `assets/proposal-templates.json` (one slide per parametric template) and `assets/recipe-demos.json` (one slide per recipe)

## Renderer compatibility

- The reference renderer for delivery is PowerPoint
- Review images (`render.sh`) are LibreOffice renderings
- finalize.py writes the line break unit from kickoff question 16 (`meta.lineBreak`) directly on every paragraph property
    + (Word-level) eaLnBrk=0 and latinLnBrk=0 prevent PowerPoint from breaking Korean and English words in the middle
    + (Character-level) eaLnBrk=1 and latinLnBrk=1 break the line at the last character
    + (Why write them directly) soffice reserialization removes the default paragraph styles of the master and the presentation, so values left to inheritance follow PowerPoint's program defaults
    + finalize.py fails with exit code 1 when paragraphs without the line break unit remain after processing
- finalize.py restores the top and bottom margins of table cells in the cell properties (marT, marB) to prevent tables from overflowing when PowerPoint applies default margins
- finalize.py sets NanumGothic as the East Asian font of chart text (categories, legends, data labels) to prevent chart Hangul from switching to the theme default font
- finalize.py writes the series label settings of the build record (`series[].labelPos`) as point labels in the chart XML (a PPTX from build.js alone does not show them)
    + They are written once before and once after soffice re-serialization (re-serialization drops the move distance of pie labels)
- finalize.py records the language of text runs that contain Hangul as ko-KR, so LibreOffice re-saving does not store Hangul in another language (zh-CN etc.) depending on the runtime locale
- finalize.py makes hyphen bullets ("-") follow the text font to prevent PowerPoint from showing these bullets as empty boxes
- finalize.py resets the 0.01 mm (360 EMU) that soffice reserialization leaves as the height of horizontal lines and the width of vertical lines back to 0, so PowerPoint draws these lines straight
    + (Cause) LibreOffice stores a zero size as one internal unit (1/100 mm), and a line shape runs between the corners of its box
    + finalize.py fails with exit code 1 when slanted lines remain after processing
- LibreOffice rendering does not read the two attributes and breaks lines at Korean and English word boundaries
    + Confirm that PowerPoint receives the line break unit through the finalize.py count of paragraphs without it, since review images cannot show it
    + In a character-level deck, PowerPoint line ends may differ from the review images
- A word wider than the inner width of a text box or table cell is cut in the middle by every renderer (check_layout WARN, skipped for character-level decks)
- Resolve wide words by spacing them, shortening them or widening the box
- LibreOffice may also split a word caught at the line end between a figure and its unit ('60|분'), inside brackets ('(|연구개발)', '가|정)') or before a comma ('협|약,') (check_layout WARN, skipped for character-level decks)
    + A word made only of Hangul moves to the next line without being split
    + For tables without `colW`, the build avoids these breaks by moving width between columns
    + Resolve the remaining warnings by rewriting the text (Page size item of the Design system section)
- PowerPoint uses taller line heights than LibreOffice, so spacing distribution in bullet boxes is computed with PowerPoint line height (1.4 times the font size)

## Review system

- Completion is judged from the review results of the rendered PNGs and the defect fixes
- (lint) Checks of `scripts/lint.py` (remaining WARNs are a failure)
    + (Structure) Schema, full Task coverage, section ledger consistency, score attribution, volume limits, page size names and paths of page-size-specific text (`byLayout`)
    + (Notation) Writing rules, RFP wording, subject term, section numbers, ※ notes, duplicated prefixes, text contrast on theme colors, emphasis settings (`accent`, `highlight`), trace tags (`meta.trace`), footnote superscripts (`[^N]`), positions and repetition of element sources
    + (Typesetting) Layout variety, bullet overuse, empty table cells, volume of replaced text, remaining slot markers
- (Structural check) Checks of `scripts/check_layout.py` (remaining WARNs are a failure)
    + (Overflow) Estimated text overflow, estimated mid-word line breaks and line breaks inside a word in text boxes and table cells, tables leaving the slide
    + (Overflow estimate width) Overflow of chevrons and home plates is estimated at the text area width without the points
    + (Overflow estimate line count) Overflow of word-unit decks is estimated at the larger line count of the LibreOffice rules and PowerPoint line breaks at spaces
    + (Overlap) Overlap between text boxes (over 20% WARN, over 30% or over a picture FAIL), overlap among tables, charts, pictures and filled boxes (over 15% FAIL, over 25% between filled boxes FAIL), overlap of icons and text (FAIL), overlap of a table and text (FAIL when grown table rows cover footnotes, source rows and similar text)
    + (Overlap judgment) Labels inside content boxes are judged by the text area per line
    + (Overlap exclusion) Text that fits entirely inside a shape (text placed on a shape, such as stage names on funnel strips) is excluded from the icon overlap check
    + (Placement) Body margin imbalance (over 15% on one side and below 15% on the other), insufficient body vertical fill (below 70%), edge margins, leaving the band, empty panels, not enough box content, short Key Point sentence (below 50% per sentence)
    + (Notation) Headline font consistency, body text below 11pt, missing bullets in multi-line text, mixed table alignment
- (Visual review) Create PNGs with `scripts/render.sh` and view all of them
- View them as contact sheets of 3-6 slides (`python3 scripts/sheet.py <png_dir> <out.png> 1,2,3 --cols 3`)
- (Chart zoom check) After the contact sheets, check each chart again on a zoomed image
    + (Zoom area) The chart area including category names, the legend and data labels
    + (Resolution) Choose it to fit the chart size, at a level where the label text is readable
    + (Method) Crop one image per chart from PNGs rendered again with the resolution argument of `scripts/render.sh`
    + (Other areas) Zoom in the same way on other areas that are hard to read
- Adjust chart label defects in the chart label resolution order of the design system (rebuild and re-check on zoomed chart images after adjusting)
- The review results in the completion report give the defects found and their fixes with slide numbers
- (Visual review questions) Questions to check for every slide
    + With the headline covered, does the body alone lead to the same conclusion?
    + Is the first place to look decided within three seconds, and is that place the hero element?
    + Is the visual weight balanced left and right, top and bottom?
    + Do elements of the same level have the same size and spacing?
    + Do differences in color and weight correspond to differences in meaning?
    + Is there a monotonous stretch where the same layout type continues?
- (Squint check) View the PNGs small or blurred and check the result of the hero element settings
    + (Per slide) On every body slide, check that the element seen first is the hero element in 00_storyline.md
    + (Per deck) On one sheet that holds all body slides, check that the hero slides stand apart from the slides next to them
    + (How to check) View all body slides on one `scripts/sheet.py` sheet (example: `--cols 6`). When it is hard to tell, also view a copy reduced or blurred with an image tool
    + (Fix) When another element is seen first, adjust the area, position and emphasis of the hero element and return the emphasis of the other element to the default format (rebuild and view again after the fix)
    + (Record) Give the hero slide numbers and the slides fixed in the squint check in the review results of the completion report

### Visual check items

- Check defects that code checks miss in the PNG of every slide
- Check the slides that set the first impression first (cover, background and purpose, goals and scope, strategy, process, schedule and so on; which slides these are depends on the purpose of the work)
    + Do the notes of the background and purpose slide start with the `meta.footnoteStyle` mark?
    + Are grounds attached to item text by line breaks?
    + Does every lead have a one-sentence title and 2-3 grounds?
    + Is the cover title exactly centered between the two horizontal lines?
- Check freely composed slides first, with the same priority as the slides that set the first impression (shape alignment and connector end positions can be checked only on the PNGs)
    + (free template slides) All slides typeset with the free template
    + (Adjusted slides) Slides adjusted beyond the rules under the visual adjustment discretion section

#### Overflow

- Does text cross a box border or start outside the box?
- Does text in a chevron or home plate spill above or below the shape or touch a point? (The text area of a chevron lies between its two points)
- Is text cut inside a table cell or does it cross the cell border?
- Are Korean words broken in the middle at the end of a line?
- Does a table go below the body area and get cut, or leave the slide?

#### Overlap

- Do icons, pictures or shapes cover text?
- Do boxes overlap each other, or do connectors pass through boxes?
- Do roadmap and gantt bars touch lane dividers or neighboring bars?
- Do connectors and arrows float away from boxes?
- Do chart labels overlap chart elements or other labels?
- Does label text sit across a slice border or the circle outline (stacked bars, pies)?
- Does a label sit on a neighboring slice so that it reads as part of the wrong slice?
- Do the numbers shown in charts match the storyboard values (labels that touch side by side can read as one number)?
- Do the figures of hidden labels (`labelPos` none) appear in at least one of the body, a note, the legend or another series label showing the same value (switch to a table when figures the message needs are missing)?

#### Placement

- Do the headline, marker or page number intrude on band borders or edge margins?
- Is content pushed to one side, leaving the other side largely empty?
- Is a bordered box less than half full so it looks empty (judge even without a code warning)?
- Does a Key Point band sentence fill less than half of the inner band width so both sides look empty (how to lengthen it is in the content composition section of `references/writing-rules.md`)?

#### Alignment

- Does horizontal alignment differ by cell within the same table column?
- Are quantity columns of numbers and units (amounts, ratios, scores, etc.) centered or left-aligned?
- Are expressions that mix numbers with words for a condition, a point in time or an order (○○ points or more, year 4, stage 3, etc.) or formula columns right-aligned?
- Do columns of the same nature (periods, amounts, ratios, etc.) use different alignments in different tables?
- Does vertical alignment differ by row so text heights look uneven?
- Is a table category column left empty without merging so the table looks broken?
- Do boxes placed side by side use different alignments (centered on one, left on the next)?
- Is one-line text stuck to the left, or multi-line text scattered in the center?

#### Notation

- Is the purpose of text smaller than the body clear (grounds, sources, assumptions and similar text carry the ※, number or label of `meta.footnoteStyle`)?
- Does the second line of a multi-line note or source line start at the position where the first line's text starts (after the ※ or label)?
- Are the note label and the source mark kept in one language pair across the deck (e.g. "Note:" with "Source:", "참조:" with "출처:")?
- In an under-element deck, does each element source sit right under its element, with only shared sources and the sources of other templates at the bottom?
- Do the run-on slides (INFO list of lint and build) meet the conditions for run-on?
- Is the number of notes the minimum the body needs (with two or more ※ notes, check that each covers a different target)?
- Do font sizes differ within the same level?
- Does one bullet in a box use a different font and stand out?
- Does a body title, cell title or first line repeat the marker text?
- Does a caption repeat what the body, a cell title or text inside the image conveys? (image captions item of the Design system section)
- Do the numbers of the body superscripts match the numbers of the bottom notes and increase in reading order (left to right, top to bottom)? (decks with footnote superscripts)
- Do the IDs, names, contents items and pages of the trace tags match the original and fit in one line? (decks with trace tags)
- Does the body of a slide tagged with an ID range show the ID and name of each requirement? (decks with trace tags)

#### Color

- Do table headers or cell backgrounds use colors outside the palette (sky blue, orange and so on)?
- Are unit rows or empty rows transparent so the default table style color shows?
- Is the text color of a label on a slice too close to the slice color to read?
- Do the headline emphasis phrases and emphasized chart bars fit the deck emphasis criterion and the slide message? (decks with emphasis on)

#### Fixes

- Fix found items in the storyboard and rebuild
- Judge defects that look like renderer differences by the PowerPoint standard

### Judging defects outside the rules

- Treat elements that look wrong as defects even if no rule covers them
- Examples of defects outside the rules
    + The layout is broken and elements are scattered or pushed to one side
    + A shape or line is left half drawn
    + One slide shows a different style of font, color or spacing
    + Alignment varies within the same column or among boxes of the same level (left, center and right mixed)
    + Icons or markers unrelated to the content appear
    + A ribbon decoration appears (a color strip on an edge of a box, card, text line or similar element. Shapes item of the Design system section)
    + Empty boxes, empty tables or charts without values remain
    + The same content appears in two places
    + A connector touches nothing or points the wrong way
    + The section number appears twice (the section number is repeated in the section title after the band number)
    + A number or symbol appears twice (a bullet or hyphen is written again in text after a bullet shape)
    + Several items have no bullets so the lines run together
    + The `meta.footnoteStyle` mark (※, number or label) is missing from notes and sources
    + A source mark (e.g. "Source:", "출처:", "자료:") is missing from the source line or a source note
    + A section number, marker or bullet is missing where it should be
    + Only some items of the same level are numbered
- The criterion is whether a practitioner would be called out for it when submitting the deck
- Choose the fix among storyboard edits, layout type changes, emptying slots and splitting slides
- Reproduce defects with unknown causes by building the slide alone
- Record the grounds for fixes in the completion report

### Visual adjustment discretion

- If text looks cramped or large areas are empty in review, adjust within the slide
- The adjustment means and their order are line spacing distribution, box size adjustment, moving elements
- Do not add new decorative shapes that count as AI slop (ribbons, color strips, decorative lines and so on) during adjustment
- Change font size only when changing it for the whole level together
- The adjustment scope is all elements of the same level
- After adjusting, check again the left-right and top-bottom weight and the spacing between levels
- If an adjustment breaks the proportions of the template, revert it
- After adjusting, rerun check_layout to confirm there is no overflow or overlap
- If a result typeset by the rules looks bad, choose the better-looking option
- Record adjustments that depart from the rules, with the change and the reason, in one line of the completion report

### In-depth review

- Following `references/review.md`, review once from the evaluator's perspective the slides attributed to detailed evaluation items worth 10 points or more
- The review items are figure integrity, source reliability, logical leaps, response to underlying needs, discriminating power, RFP response, respect for the contracting agency and the name check
- State a target state in the positive form with each defect in the review results (the format is in the Criteria section of `references/review.md`)
- A pre-diagnosis report replaces this review with the self-review in the Checks section of `references/diagnosis.md`

### Completion conditions

- The outputs are an editable PPTX and a PDF for viewing (created with `scripts/topdf.sh`)
    + If the user declines the PDF in kickoff question 15, output only the PPTX
- lint and check_layout exit code 0 (WARNs also count as failures)
- Zero build warnings
- finalize.py and validate.py pass
- All PNGs viewed
- Every defect noticed during the work fixed (WARNs of lint and check_layout follow the WARN rule below)
- Fixes confirmed on PNGs rendered from the rebuilt deck
- Writing a defect in the completion report does not replace fixing it
- 100% coverage in the section ledger (RFP work items, Tasks, slides)
- Placeholders in company facts resolved
- In a deck with image generation or image collection applied, every image passes the review of `references/images.md`
- A WARN passes only when it is fixed or `--allow-warn "reason for keeping"` is added
- If `--allow-warn` is used, write the reason as is in the completion report
- The last step is the PNG visual review
- A completion report without review results counts as incomplete

## Notice

- 본 제품은 한컴의 HWP 문서 파일(.hwp) 공개 문서를 참고하여 개발하였습니다.
    + (English) This product was developed with reference to the public documentation of the Hancom Hangul document file format (.hwp)

## File structure

```
ieum-deck/
├── SKILL.md
├── package.json, package-lock.json   pptxgenjs pinned to 3.12.0
├── scripts/
│   ├── tokens.js            Page sizes, band, colors, typeface, limits (shared with lint through limits.json)
│   ├── limits.json          Copy of the limits and judgment values of tokens.js (updated on build, read by lint and check_layout)
│   ├── atoms.js             Atomic elements (text, shapes, lines, tables, charts, images), band, extracted slide playback, shrinking based on measured widths
│   ├── templates.js         Parametric templates and free
│   ├── composite.js         Grid and blocks of the composite template
│   ├── labels.js            Lookup of the fixed template and block labels (slide slot, then meta.labels, then assets/labels.json)
│   ├── build.js             storyboard → pptx (--layout, --digest, --marker, --theme)
│   ├── finalize.py          OPC normalization, shape id renumbering, duplicate pPr removal, adj application, line break unit (meta.lineBreak), doughnut hole preservation, reverting table cell fills added by reserialization, table cell margin restoration, language tags (meta.labels.language), bullet font correction, straight line restoration, soffice reserialization
│   ├── validate.py          Package structure validation (content types, XML syntax, relationship targets, slide ids, shape ids, python-pptx opening; schema validation when OOXML_PML_XSD is set)
│   ├── lint.py              storyboard checks
│   ├── check_layout.py      Checks of the typeset result
│   ├── text_metrics.py      Text width and line count estimates (shared by lint.py and check_layout.py; same rules as the build's atoms.js)
│   ├── render.sh, topdf.sh  PNG rendering, PDF conversion
│   ├── sheet.py             PNG contact sheets
│   ├── parse_input.py       hwpx, hwp, pdf, docx, pptx, xlsx, html, csv, json, xml, epub, md, txt → md (--pdf converts hwpx to PDF)
│   ├── extract_images.py    Source document → candidate images and manifest.json
│   ├── md2storyboard.py     Hierarchical md → storyboard draft
│   ├── company2slides.py    company.md → common-slides.json
│   ├── own_extract.py       pptx for extracted slides → own-deck.json (--inspect, --config)
│   ├── own_catalog.py       own-deck.json → slot list document
│   ├── compare.py           Comparison of a source PDF and reproduced PNGs
│   └── setup_deps.py        Dependency installation and --check
├── assets/  labels.json (label defaults), font-metrics.json, company.md, diagnosis.md (diagnosis sheet form), diagnosis-storyline.md (pre-diagnosis report storyline form), common-slides.json, proposal-templates.json, recipe-demos.json
└── references/  storyboard-schema.md, templates.md, recipes.md, extracted-slides.md, headline-patterns.md, strategy.md, diagnosis.md, it-project.md, rnd-plan.md, methods.md, review.md, wording.md, skeletons.md, writing-rules.md, images.md (image generation and collection), image-flat.md and image-dimensional.md (diagram style standards), image-diffusion.md (diffusion model image standards. The three files are read by the execution unit that makes the images)
```

## Common failures

- (Missing Tasks) Starting the storyboard without a section ledger
    + Complete `ledger.json` first, before the step 3 user confirmation
- (Organization chart and staff mismatch) Fixing staff later than the organization chart
    + After fixing the staff list, place everyone in the organization chart
- (Bloated common part) Converting the whole manuscript into slides
    + Edit the content of the common part in company.md
- (Too much theme color) Filling body panels with the theme color
    + Use the theme color only for label cells, chevrons, conclusion bands, markers and emphasized figures
- (Lower headline quality) Writing new headlines at the storyboard writing step
    + Fix them at the storyline step by pattern replacement or by writing conclusion sentences
- (No hero element set) Choosing the element to emphasize for the first time at the review step, or applying tint and bold text evenly to several boxes
    + Set the hero element of each slide and the hero slides with the headlines at the storyline step
- (Miswritten trace tags) Registering requirement IDs or plan pages from memory
    + Register them as written in the RFP and the original plan and check them against the original with code
- (Mixed structure units) Structuring a system build deck, or a technology development type project, with modules and Tasks
    + Identify the structure unit with it-project.md or rnd-plan.md before step 2
- (Notes without superscripts) Adding a note in a deck with footnote superscripts without writing `[^N]` in the body
    + Write `[^N]` after what each note item supplements in the body and check with lint
- (Inserting unreviewed images) Inserting a generated or collected image after checking only the reply of the execution unit
    + View the image file directly and check the items of the Image review and insertion section of `references/images.md` before inserting
- (Confusing the use of extracted slides) Presenting extracted slides as a way to replace the deck style when the user asks to apply their own style
    + Explain what extracted slides reuse (the diagram and shape layout of individual slides) and the supported means
