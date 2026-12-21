# Plan presentation decks

- Applies to R&D plan presentations and non-R&D open call presentations (used together with SKILL.md)
- (Kinds of decks) Presentation decks of the R&D plan for calls for new national R&D projects, presentation decks of the project plan for calls for demonstration, consulting, voucher and demand-based support programs, and kickoff presentation decks after selection
- (When to read) After the engagement type is identified as R&D plan presentation or non-R&D open call presentation, before step 2
- (Basis material) The notice, the RFP, the designated forms, the evaluation table, and the original plan the user submitted (the structure and terms of this document are the defaults for work without a designation)
- (Relation to the plan) The deck delivers the content of the submitted plan to the evaluators
    + Present goals, indicators, schedule, amounts and the participation structure with the same wording and figures as the plan (the answers and the overall opinion of the presentation evaluation become the basis for supplementing the revised plan)
    + Check the deck writing criteria of the notice (volume, presentation time, writing within what the plan contains and the like) at step 2 and apply them
    + Where a target value or amount that is not in the plan is needed, confirm it with the user before writing it
- The chapter structure and volume of the contents are in the R&D plan presentation and Non-R&D open call presentation sections of `references/skeletons.md`

## Structure units by project nature

- Identify the project nature by the execution content and confirm the identified nature with the user in the kickoff questions

| Project nature | Identification signals | Structure unit | `meta.structure` | Section title form |
|---|---|---|---|---|
| Technology development type | The execution content is the development of technology and products | Chapters of the plan with stages and years | plan | `[1차년도]`, `[세부과제 1]` |
| Consulting type | Performed by survey, analysis, planning, strategy development and operation support, with reports and plans as outputs (기획연구, 사전기획, 상세기획, 기획과제, 동향조사, 실태조사 in the engagement name, a planning report as the deliverable, and the like) | Modules and Tasks | module | `[Module 1] 모듈명` |
| Non-R&D open call | Calls for demonstration, consulting, voucher and demand-based support programs, and consortium calls | Chapters of the RFP with execution parts | sections | `[수행부문 1] 부문명` |

- (Technology development type) Numbers and the section structure follow the chapter structure of the plan, and the chapters and sections of the contents place the plan items as they are (full coverage of plan items is managed with the section ledger)
    + Register plan items in `meta.rfp.tasks` and match slides with `rfpTasks` (an item without a matching slide is a lint FAIL)
    + The presentation follows the item order of the RFP and the evaluation table, and the yearly content places every year of the project period
- (Consulting type) The document form and contents follow the R&D plan, and content design uses the engagement type skeletons of `references/methods.md`
    + Place modules and Tasks in the chapter where the plan holds the execution content, and apply the module overview and full Task coverage rules
    + A program planning project ordered with an R&D budget uses the program planning skeleton (M1 정책 및 환경 분석 (policy and environment analysis), M2 기존 사업 및 사례 분석 (existing program and case analysis), M3 목표체계 및 논리모형 수립 (goal system and logic model development), M4 타당성 확보 (securing feasibility))
- For a project that holds both technology development and consulting content, set the larger share as the base and confirm the structure with the user at step 3 structure confirmation

## Plan matching

- Work for which the user submitted the original plan gets the plan trace tag (SKILL.md Trace tags section)
- (Registration) Register the contents items of the plan in `meta.rfp.tasks` and set `meta.trace` to `{"kind": "plan", "doc": "document name"}`
    + `id` is an internal tracking number, `text` is the number and name of the contents item as written, and `pages` is the page range of the original (example: "13-22")
    + `doc` is the document name the original uses for itself (연구개발계획서, 사업계획서 and the like)
    + The unit of registration is the lowest contents level that the presentation slides match (example: sections under a chapter, stages and years)
- (Basis of the pages) Use the page numbers printed in the submitted version that the evaluators read
    + Check the pages in the submitted PDF, and use the PDF page order for an original without printed page numbers
    + When only an hwpx or docx is provided, ask for the submitted PDF
    + When no PDF is provided, use the page numbers of the original contents or the pages of the converted file, state that basis in the completion report and ask the user to confirm (the page breaks of a converted file may differ from the submitted version)
- (Page check) For every registered item, compare with code whether the name of the contents item is on the first page of its range, against the text per page of the PDF
- (Slide matching) Write the matched contents items in `rfpTasks` of the slide
    + One slide delivers one conclusion in its headline and matches the contents item that the conclusion belongs to (one message per slide)
    + A slide that matches part of the page range of an item writes that page range in `tracePages` (set on a slide with one matched item)
    + A slide with two or more matched items that needs narrower page ranges per item writes the document name, contents items and pages in `traceTag` in the same form as the automatic text
    + Write the figures, goals and schedule of the slide the same as the content of the matched pages
    + A slide without a matching item in the plan (such as the comparison table for comments from a previous evaluation) is placed without a tag and listed in the completion report
- (Work without the original) Proceed without trace tags and use the designated form or the chapter structure of `references/skeletons.md` for the section structure

## Design checks

- Use the two checks below in the self-check of the storyline step (the names and questions of the checks are design-step terms, so the slides state only the content of the answers)
- (Logic chain) Check the link between each pair of adjacent stages
    + The order is problems and issues, goals and beneficiaries, inputs with activities and outputs, outcomes and impact
    + Every goal has a matching problem, every piece of R&D content has a goal it contributes to, and every outcome has an output as its ground
- (Design check questions) Check that every question has a slide that answers it

| Question | Slides that answer |
|---|---|
| What are you trying to do | Final goal, conclusion of the necessity |
| How is it done today and what are the limits of the current way | Necessity |
| What is new and why do you expect it to succeed | Implementation strategy, comparison of level with existing technology |
| Who cares, and what changes if it succeeds | Utilization plan, expected effects |
| What are the risks | Implementation strategy |
| What are the cost and the period | R&D budget, schedule |
| What midterm and final tests will confirm success | Goals per stage, evaluation items and indicators |

- (Alignment) Detailed goals, R&D content, institutions in charge, deliverables, indicators, schedule and R&D budget match across slides with the same names and the same figures
- Work with the original plan uses the design of the plan as it is, and inconsistencies inside the plan found in the checks are reported to the user

## Content criteria by chapter

- (Necessity) Develop it in the order of situation, problem, question and answer
    + The problem starts from a concrete problem of the detailed field the project covers and a cause confirmed with grounds
    + Present prior and similar projects as facts about the scope, results and limits of each
    + Contrast the technology level with the comparison target (leading institutions at home and abroad, competing platforms) in figures
    + Describe the reason government support is needed as the circumstances that make private investment alone difficult
- (Goals) State the final goal in one sentence as what will be achieved and confirmed within the project period
    + Place the direction the project aims at in the conclusion of the necessity
    + Present the final goal with quantitative indicators (item, unit, target value, measurement method, comparison with the world's best level)
    + Put the stages and years of the yearly goals in one table and link them to the deliverables
    + Present the grounds for the target values with the current technology level at home and abroad and the sources
- (Indicators) Divide indicators by what they measure and follow the table structure of the plan form

| Division | What it measures |
|---|---|
| 평가항목 (evaluation items) | Whether the project goals are achieved (the judgment criteria of the stage evaluation and the final evaluation) |
| 성능지표 (performance indicators) | The technical performance of the deliverables (unit, world's best level, domestic level before the R&D, target value, grounds, evaluation method) |
| 성과지표 (outcome indicators) | The achievement and use of the R&D results (papers, patents, technology transfer, commercialization, employment and the like) |

- (R&D content) For each stage and year, present the goal, the content items per institution, and the deliverables
    + Name a content item as the subject followed by an action word (analysis, design, fabrication, test, verification and the like) and use the same wording in the schedule and the deliverables
    + Place at least one table or diagram per year that shows the method or the form of the deliverables (example: design specification table, test condition table, deliverable specification table, table of deliverable handover between institutions)
    + Make each content item concrete with five elements: what, with what, how, how much, and with whom
    + Present the relation in which the deliverable of an earlier year is used in the next year by the name of the deliverable
- (Implementation strategy) The implementation strategy of an institutional document is the way the goals are achieved
    + Examples of content are the way technology is secured (in-house development, adoption, cooperation), use of prior results, the way institutions cooperate, and the design of verification and demonstration
    + Derive the implementation strategy from the difficulties of the project, and write the headline in the positive form as the means and the value that the means secures
    + Present prior results by project name, deliverable and figures under real names (the source is the user's material)
- (Implementation structure) Present the roles per R&D institution, the cooperation between institutions, and decision making
    + In a consortium, number the lead institution and the joint institutions and write the content in charge and the participating researchers per institution together
    + For staff, equipment and partner institutions, mark separately what is secured and what is planned
- (Research capability) Present track records linked to the R&D goals as facts from the user's material
- (Utilization plan and expected effects) Specify the beneficiaries and the way of use (technology transfer, demonstration, standardization, commercialization, follow-up research and the like)
    + Separate proven results from expectations and describe expected effects as the contribution of the project
    + Use figures when they are target values of outcome indicators or have grounds for the estimate, and use the division names of the form
    + Write market figures with the base year, the target year and the source
- (R&D budget and security) Present the R&D budget with the same wording as the amounts in the plan, by budget item and by yearly execution
    + Add the grounds for personnel costs and research facility costs
    + For a security project, place the security grade, access control and material management procedure on a separate slide
- (Projects with a previous evaluation) Place the comparison table of comments and how they were reflected, with the numbers of the slides that reflect them (comment_response)
- (Plain delivery) Write so that an evaluator outside the detailed field understands what the project does, why and how from the headlines alone
    + Keep only the technical terms needed to deliver the message and define each once in a note on the slide where it first appears
    + Write the full name with an English abbreviation at first use
    + Concentrate figures where they support the goals and indicators
- (Matching layouts) purpose, scope, features, strategy, logic_model, goal_hierarchy, roadmap, governance_tree, gantt, org, pm_profile, infra_tiles, budget_plan, security_plan, comment_response

## Terms

- The subject term is 본 과제 (the project) (the subject is the project, and 사업 (program) is used where the name of the upper program is meant)
- The wording of the notice, the RFP, the designated forms and the original plan takes precedence over this document, and the titles of institutions, the names of years and the names of funding sources are each unified across the deck
- Many terms of the national R&D framework differ in meaning from the same words in business strategy theory, so use them in the meaning of the institutional documents

| Word | Meaning in institutional documents | Slide writing criterion |
|---|---|---|
| 추진전략 (implementation strategy) | The way and approach by which the goals are achieved | Write the way on the implementation strategy slide, and what is achieved and to what level on the goal slide |
| 목표 체계 (goal system) | Final goal, detailed goals, goals per stage, indicators | The basis of the indicators is the goal system, aligned with the goal system of the upper program |
| 전략목표, 전략계획서 (strategic goal, strategic plan) | The top-level goal of a program and the document of the central administrative agency that holds it | Use them where the documents of the upper program are meant |
| 사업, 과제 (program, project) | A program is the upper unit of budget and management; a project is one R&D project performed under an agreement | The subject of the presentation is the project |
| 성과 (results) | Refers both to the change caused by the activities and to outputs such as papers and patents (R&D results) | Separate outputs and outcomes in the indicator table |
| 평가항목 (evaluation items) | Refers both to the criteria of the selection evaluation and to the goal achievement judgment items of the plan form | Tell the evaluation items of the notice apart from the evaluation criteria table of the form |
| 단계 (stage) | Refers to the division of the R&D period, the R&D stage (basic, applied, development) and the level of technology readiness | Write the word in full so that the stage meant is clear |
| 기대효과 (expected effects) | Ripple effects that arise outside the evaluation period | Place changes measured within the evaluation period in the indicators and other changes in the expected effects |

- Apply the rnd wording track (`references/wording.md`)

## Non-R&D open call presentation

- Numbers and the section structure follow the chapter structure of the RFP, and the chapters and sections of the contents use the order and names of the RFP work items as they are
- Manage full coverage of RFP items with the section ledger (register RFP items in `meta.rfp.tasks` and match slides with `rfpTasks`. An item without a matching slide is a lint FAIL)
- When there are two or more execution parts, give each part its own chapter and repeat the same sub-section structure (discovery, execution, verification, operation) in each part chapter
    + Place an effectiveness verification plan and a test verification plan in each part
- For programs that divide demand and supply (voucher, demonstration), present the demand institution and the supplier company separately
    + An example structure is the status and needs of the demand institution, the capability and track record of the supplier company, the execution content and goals, and the implementation structure with schedule and budget
    + Show the division of roles between the demand institution and the supplier company in a table
    + Mark deliverable examples made before execution as drafts
- Present the target system and the adoption plan with a configuration diagram and a phased adoption procedure
- Write market and demand grounds with the source and year, and state the basis of calculation for growth rates
- Present results with quantitative indicators (counts, sales, employment, market entry) together with the diffusion path
- Tell the nature of each piece of content apart (technology development, demonstration, infrastructure building, dissemination, workforce training, commercialization, business support and the like) and use verbs that fit the nature (build, operate, support, disseminate, train and the like)
- A project plan that borrows the R&D plan form replaces the terms with the wording of the notice of that program

| Word in the R&D plan | Word in program-level documents |
|---|---|
| 연구개발과제 (R&D project) | 사업 (program) |
| 연구개발기간 (R&D period) | 사업기간 (program period) |
| 연구개발비 (R&D budget) | 사업비, 소요 예산 (program budget, required budget) |
| 평가항목, 성능지표 (evaluation items, performance indicators) | 성과지표 (outcome indicators) |
| 주관연구개발기관, 공동연구개발기관 (lead R&D institution, joint R&D institution) | 주관기관, 참여기관 (lead institution, participating institution) |
| 기관부담연구개발비 (institution-borne R&D budget) | The matching name in the funding structure (local government funds, private contribution and the like) |

- The regulations of the national R&D framework (R&D budget criteria, outcome indicator guidelines and the like) apply within the scope the notice of the program requires
- (Matching layouts) purpose, scope, strategy, process, company_profile, target_model, poc_plan, goal_hierarchy, key_numbers, funding_plan, budget_plan, gantt, org, report_plan

## Review

- Add the items below to the in-depth review (`references/review.md`)
    + (Agreement with the plan) The wording and figures of goals, indicators, schedule, amounts and the participation structure are the same as in the plan (figures are compared with the converted plan by code)
    + (Trace tags) The contents items and pages in the band are the same as in the original plan, and the content of the slide is within the range of the matched pages
    + (Item coverage) Every plan item and every question of the evaluation table has a slide that answers it
    + (Understandability) A reader outside the detailed field can explain the goal, the way of implementation, the beneficiaries and what is new from the headlines alone
    + (Goals and indicators) Every level statement has a comparison target and a figure, and every indicator has grounds for the target value and a measurement method
    + (Terms) The distinction between program and project, the titles of institutions, the names of years and the names of funding sources are each one across the deck
- The completion report states the basis of the pages, the list of body slides without a tag, and the figures that could not be checked in the plan

## Common failures

- (Figures that differ from the plan) The target values, amounts or schedule of the deck differ from the plan
    + Use the wording and figures of the plan as they are and compare them with code
- (Page mismatch) Writing the pages of a converted file as the pages of the submitted version
    + Check with the printed page numbers of the submitted PDF and state the basis in the completion report
- (Mixing program and project) Calling the project being presented a program
    + Unify it as 본 과제 and the project name
- (Terms used in the theory meaning) Describing a vision and strategy system on the implementation strategy slide, or the way of implementation on the goal slide
    + Place the goal system on the goal slide and the way on the implementation strategy slide
- (Describing promise) Arguing the necessity from the growth outlook of the field
    + Start from the current problem and its cause
- (Mixed indicators) Mixing evaluation items, performance indicators and outcome indicators in one table
    + Separate them to fit the table structure of the plan form
- (Yearly description of a consulting type project) Composing a project performed by survey, analysis and planning only as yearly R&D content
    + Design it with modules and Tasks
- (Over-applying the framework) Applying national R&D regulations and terms as they are to a non-R&D project plan presentation
    + Use the wording and criteria of the notice of that program
