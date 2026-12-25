# Pre-diagnosis report procedure

- (Pre-diagnosis report) A document that writes, from an RFP, the diagnosis results at the point before the engagement starts as a report-style PPT with the structure of the final report
- (Purpose) A document that contracting agency staff use at the diagnosis stage before the engagement starts to check the current status, gaps and direction (draft) for advance consultation and internal reporting. With the structure of the final report, it also serves as a draft that lets the staff preview the final output
- Its uses are advance consultation material with the contracting agency, base material for the kickoff report and research material for proposal preparation
- The output scope is the full contents or selected chapters
- The design order is RFP, diagnosis sheet, module skeleton, storyline, contents
    + The design target is the logic that solves the contracting agency's problem
    + The design method is the problem-solving methodology in the Diagnosis design section
- Sections that need field research (surveys, interviews, internal data and so on) also get a preliminary diagnosis from public data (field research is designed as the means to verify the preliminary diagnosis)
- Set the storyboard `meta.kind` to report and `meta.structure` to sections

## Scope of SKILL.md

| Category | SKILL.md section |
|---|---|
| Applied as is | Usage notice, Terms, Kickoff question items, Level of institutional framework, Input conversion, Reusing source images, Headlines, Writing rules, English decks, Design system, Slide variety, Layout type selection, Renderer compatibility, Review system (except In-depth review) |
| Replaced by this file | Steps 2 and 3 of the Procedure, Contents, In-depth review |
| Not applied | Company facts, Full Task coverage, Project organization, Score attribution, common part, section ledger, and the section ledger and company facts items of the Completion conditions |

## Procedure

| Step | Output files | Completion condition |
|---|---|---|
| 0 Kickoff questions | state.json, basic report information in 00_diagnosis.md | Kickoff answers reflected |
| 1 Input conversion | Markdown of the RFP and submitted material | Conversion result compared with the original |
| 2 RFP analysis and diagnosis design | 00_rfp.md, 00_diagnosis.md | All work details carried over, every section of the diagnosis sheet filled in (except the reflecting section column of the use design) |
| 3 Structure confirmation | 00_storyline.md | Placement of every requirement filled in, self-check before presenting passed, user approval recorded |
| 4 Research and storyboard writing | 00_sources.md, storyboard.json | At least one review result row per hypothesis, figures checked by code, approved headlines reflected |
| 5-8 lint to delivery | out.pptx, PNG | SKILL.md completion conditions met, one self-review |

- Read this file before the kickoff questions (so that the additional kickoff items go into the same question set)
- The start order is dependency check, usage notice, kickoff questions, input conversion
- At step 0, copy `assets/diagnosis.md` to the work folder as 00_diagnosis.md, then fill in the basic report information
- At step 2, write 00_rfp.md with the basic conditions, work details, outputs and reports, writing rules and key wording of the RFP analysis format in `references/strategy.md` (eligibility and the evaluation table are left out)
    + Carry every RFP item over verbatim, one per line, in the requirement table format below as the work details
    + After carrying them over, fill in 00_diagnosis.md following the Diagnosis design section
- At step 3, copy `assets/diagnosis-storyline.md` to the work folder as 00_storyline.md and write it (presentation and approval follow the Storyline confirmation section)
- Step 4 can repeat chapter by chapter (after the research for one chapter, write the slides of that chapter)
- Steps 5 to 8 apply the SKILL.md procedure as is
- The self-review in the Checks section replaces the step 7 in-depth review
- At session handover, read state.json, 00_diagnosis.md and 00_storyline.md first (the (Approval) line of 00_storyline.md shows whether step 3 is complete)

### Requirement table

| ID | RFP text | Placed section | Remarks |
|---|---|---|---|
| T1 | [확인] | [확인] | [확인] |

- At step 3, write the chapter number and section title in the placed section column (for example: Ⅲ. 2. Growth record of startups)
- Write `Out of scope` in the placed section column for requirements outside the output scope
- Also write `Out of scope` for performance duties that the report does not answer (post-delivery support, training, security pledges and so on)
- Give a one-line reason in the remarks column of each `Out of scope` requirement
- Register the requirements other than `Out of scope` in the storyboard `meta.rfp.tasks` with the same IDs
- Write in each slide's `rfpTasks` the requirement IDs the slide answers (lint checks that every registered item has a slide)
- Register the key wording of 00_rfp.md in `meta.rfp.wording` (registration criteria in Key wording of `references/strategy.md`)

## Additional kickoff items

- Ask the items below together with the SKILL.md kickoff question items (criteria for presenting choices in the SKILL.md Kickoff question items section)
- Also ask SKILL.md kickoff item 7 (engagement type and wording track) for a pre-diagnosis report

1. (Output scope) Full (default) or partial
    + Take a partial scope as item names of the RFP work content
    + Decide the chapters to output at step 3
2. (Report title and agency name) Report title, official name of the contracting agency, and the agency name to use on slides
    + Accept only abbreviations that the RFP or the agency's official letters use
3. (Web search) Allowed (default) or not allowed
    + (Not allowed option) Figures from public data take the value the model holds, with the reference year and the `[확인 필요]` placeholder
4. (Field research plan) Submit an existing plan or draft a research design (default)
    + (Submit option) The user provides the research targets, sample sizes, timing and so on
    + (Draft option) The model drafts a research design based on public data
5. (Report type) Present the result classified by the signal column of the contents example table for confirmation
    + Write only the type name in the question
    + The chapter example column of the contents example table is used for the omission check at step 3

## Diagnosis design

- Diagnosis design follows one problem-solving methodology
- The methodology stages are problem definition, issue breakdown, prioritization, analysis plan, analysis, synthesis and communication
- Methodology stages are called by name and the work steps of the Procedure section by number (the table below maps the two and the place to write)

| Methodology stage | Work step | Place to write |
|---|---|---|
| Problem definition | Step 2 | Commissioning background, competition, problem statement and expected outcome in 00_diagnosis.md |
| Issue breakdown | Step 2 | Diagnosis questions in 00_diagnosis.md |
| Prioritization | Step 2 | Priority column of the diagnosis question table in 00_diagnosis.md |
| Analysis plan | Steps 2 and 3 | Hypotheses in 00_diagnosis.md (step 2), draft of 00_storyline.md (step 3) |
| Analysis | Step 4 | 00_sources.md |
| Synthesis | Step 4 | Final 00_storyline.md (the draft headlines and chapter messages are fixed by the analysis results) |
| Communication | Steps 2 and 4-8 | Use design in 00_diagnosis.md (step 2), storyboard (step 4), review (steps 5-8) |

- (Commissioning background) Derive the contracting agency's underlying needs as the answers to the questions below (underlying needs are the circumstances at the time of commissioning that the RFP does not state)
    + (Commissioning circumstances) Why does the contracting agency commission the work now (revision cycle of a higher-level plan, audit findings, first year of a new institution, reorganization, budget review, shortfalls of the previous service and so on)
    + (Persuasion target) Whom must the responsible department persuade with the output (budget authority, competent ministry, council, higher agency, board, investors, internal members and so on)
    + (Negative phenomena) What phenomena does the RFP background describe negatively, and what does the contracting agency see as their cause
    + For a private company, use business results, new business plans, investment schedules and so on as material for the commissioning circumstances
- (Competition) When the contracting agency or the target program competes with other parties for limited resources, include a competitive view in the problem definition
    + Resources are customer purchases, national funds, ministry budgets, R&D projects, investment and so on
    + Cases include competition among local governments for national funds, competition among ministries for budgets, competition among research consortia for large R&D awards, revenue businesses of public enterprises and corporations, and business growth and technology commercialization of private companies
    + The items to fill in are resources and providers, competitors and substitutes, and competitive conditions
    + Competitive conditions are the rules of resource allocation (call method, evaluation criteria, procurement eligibility, price and entry regulation and so on)
    + Fill in confirmed facts only
    + Set competitive advantages and disadvantages as diagnosis questions and hypotheses, and confirm them in the competition analysis of the analysis chapter
- (Problem statement) Consists of situation, problem, key question, and scope and constraints
    + The problem is the gap between the state the contracting agency wants to reach and the situation
    + Describe the target state and the situation with confirmed values (a summary of the RFP background is not a problem statement)
    + The basis of the target state is a confirmed value from higher-level plan targets, institutional requirements, the level of comparison agencies or competitors, customer requirements and so on
    + Scope and constraints are the areas the solution covers, the areas excluded and the constraints (budget, laws, schedule and so on)
    + Confirm the scope and constraints in the RFP and the commissioning background
    + The key question asks the solution direction of the decision the contracting agency will make after receiving the report (for example: "What are the beneficiaries and size of the phase 2 program?")
    + Place the answer to the key question on the direction (draft) slides, with the diagnosis results as its material
- (Expected outcome) Specify the change that happens to the contracting agency after the report as whose what becomes which state by when
    + The material of the outcome is the commissioning circumstances and persuasion target of the commissioning background (for example: response to a higher agency review, budget reflection, start of an institution, start of a follow-up program, agreement of implementing departments)
    + Describe the report and slides as the means to reach the outcome (a document that states report submission as the outcome reads as one that ends with report delivery)
- (Diagnosis questions) An issue tree that asks why the problem arose
    + The issue tree of solution directions is developed in the main engagement after the diagnosis
    + The root question is "Why did the problem in the problem statement arise?"
    + Every diagnosis question asks for a cause (record current facts in 00_sources.md as one of support, refutation or background)
    + A child question divides the candidate causes of its parent question
    + Stop the breakdown at questions that reach a cause the contracting agency can act on or an external factor it cannot control
    + The breakdown basis is one of time, structure or type for each group of questions under the same parent
    + (Time) A division of a process with an order (for example: steps of a workflow, a process from cause to result)
    + (Structure) A division of a whole into parts (for example: components of an organization, region or system)
    + (Type) A division of a higher concept into kinds (for example: kinds of causes, company size, user types)
    + Each group has 2-4 questions
    + Check overlaps and gaps among the questions of the same group
    + Assign a module to each question (take the module from the skeleton of the engagement type in `references/methods.md` and adjust it to the RFP work content)
    + For a question without a module, add a module or delete the question
- (Priority) The criteria are the size of the effect on the problem and how much the contracting agency can change it
    + The value is one of high, medium or low (high if both criteria are high, medium if one is, low if neither is)
    + Assign analysis and slide volume first to the sections of high questions
    + Handle the difficulty of obtaining data in the data type and analysis method of the hypothesis table
- (Hypotheses) For each leaf diagnosis question, set the answer first and then confirm or reject it with data
    + The answer to a parent question is set in the synthesis stage by grouping the child conclusions
    + A hypothesis is the criterion that sets the scope of data collection
    + A support condition is what the data look like when they support the hypothesis
    + A refutation condition is what the data look like when they reject the hypothesis
    + Choose the analysis method from the engagement type section of `references/methods.md`
- (Use design) Writing principles that make the output usable in the contracting agency's decisions
    + Fill in use barriers, output requirements and design principles in that order
    + Each design principle applies as a slide writing rule in its reflecting section

## Contents design

### RFP-first principle

- The source of the contents is the RFP work content
- Place every RFP requirement in the contents
- Check placement with the placed section column of the requirement table
- The model changes the RFP structure to fit the report logic in the ways below
    + (Reordering) When the RFP order departs from the flow in the Chapter order section, change the contents order (for example: when the RFP lists strategy development and internal status analysis before external environment analysis, place external environment analysis, internal status analysis and strategy development in that order)
    + (Supplementing methods) When the analysis methods the RFP specifies fall short of the engagement purpose, choose supplementary methods from `references/methods.md` and add them
    + (Correcting content) Write factual errors and outdated items in the RFP (abolished institutions, renamed agencies, ended plans and so on) by current standards
- Record adjustments in the RFP adjustment table of 00_diagnosis.md
- Present the adjustments together with the contents in the step 3 approval request

### Deriving the contents

- Derive the contents from the diagnosis questions and RFP requirements
- The derivation order is diagnosis questions, module skeleton, storyline, contents
- Chapter and section names follow the wording of the RFP work content
    + Rewrite the names of the module skeleton and contents examples in RFP wording
    + Record the rewritten terms in the RFP terms table of 00_diagnosis.md
- Adjust the number and composition of chapters to the RFP and engagement size by merging, splitting or dropping chapters
- The contents slide holds 12 chapters or fewer (the contents item limit in SKILL.md)
- The basis of the chapter structure is the module skeleton
    + One module maps to one or more chapters
    + One skeleton Task maps to one section
    + Split a module with many Tasks into several chapters
    + Check the diagnosis questions each module answers in the module column of the diagnosis question table in 00_diagnosis.md
    + Fill chapters without a module (engagement overview, conclusion, appendix and so on) with the section examples by chapter in the Contents examples section
- Each section of a chapter that maps to a module has at least one question it answers (diagnosis question or key question) or one placed requirement
    + Delete a section that has neither from the contents
    + Sections of the engagement overview, conclusion and appendix chapters follow the section examples by chapter in the Contents examples section
- Contents units map to slide fields
    + (Chapter) `chapter` and the divider
    + (Section) `secNo` and `section`
    + (Subsection) The slide `marker`
- A section consists of one or more slides
- A report with an institutional format (such as an R&D self-evaluation result report) uses the format of that year's guidelines as its contents
- For a report that follows an institutional format, apply the diagnosis design to the narrative logic inside the format

### Chapter order

- The chapter order is the flow of the storyline
    + The conclusion of an earlier chapter is the premise of a later one
    + The basis of a later chapter is confirmed in an earlier one
- Set the flow by the reasoning order of the engagement type (engagement types are the classification of the Type judgment table in `references/methods.md`)

| Flow | Engagement type | Typical engagements | Order of chapter stages |
|---|---|---|---|
| Target setting | Strategic planning, IT planning | Master plan, mid- to long-term strategy, development strategy, IT strategic plan | Macro environment, micro environment, internal status, benchmarking, strategy, implementation plan |
| Gap analysis | Problem solving, Performance analysis and evaluation, Support program operation | Performance analysis, fact-finding survey, demand survey, institutional improvement | Current status diagnosis, gap against target, cause structuring, alternative design |
| Gap analysis with a goal system | Program planning | New program planning, pre-planning, feasibility review | Environment and capability analysis, problems and issues, goal system and logic model, program content, feasibility review |
| Target setting after gap analysis | Combined engagement | Development strategy after performance analysis, master plan after feasibility study | Gap analysis chapters followed by target setting chapters |

- The target setting flow narrows from the environment the contracting agency cannot control to the areas it controls, then presents goals and prescriptions
- Set the stages to include by the report purpose
    + Keep the order among the included stages
    + Skipping to a non-adjacent stage is allowed
- Facts of an earlier stage narrow the analysis focus of a later stage (for example: policy changes lead to market requirements, and market requirements lead to the contracting agency's capability gaps)
- An agency profile (history, organization, budget, staff and so on) may come before the environment analysis
- A capability diagnosis (gaps, strengths and weaknesses and so on) comes after the environment analysis
- Place prescriptions (strategies, tasks, execution and so on) in prescription chapters after the analysis chapters
- The basis of a prescription is the implications of the earlier analysis chapters
- Run the reverse check by tracing back from execution tasks to strategies, from strategies to implications and from implications to analysis facts
    + For a chapter or section where the basis breaks, add the basis to an earlier chapter or delete it

### Contents examples

- The table below shows chapter structures of other reports
- The table is used for the omission check after contents design (the basis of the contents is the diagnosis questions and RFP requirements)
- Classify the report type by the RFP engagement name and work content
- Record the classification in the basic report information of 00_diagnosis.md

| Report type | Signals | Chapter example | Engagement type |
|---|---|---|---|
| Strategic planning | Master plan, mid- to long-term strategy, development strategy, development plan, promotion plan | Engagement overview → external environment analysis → internal capability analysis → case analysis → strategic direction → action tasks → execution plan → conclusion | Strategic planning |
| Program planning | New program planning, pre-planning, feasibility review | Program overview → external environment analysis → internal capability analysis → problems and solutions → program direction → plan by sub-program → governance and operation → required resources → program feasibility analysis → ripple effects | Program planning |
| Feasibility study | Construction feasibility, establishment feasibility, feasibility study | Engagement overview → current status and need analysis → demand survey and forecast → case analysis → program feasibility analysis → conclusion → appendix | Program planning |
| Performance analysis | Performance analysis, performance survey, program evaluation | Engagement overview → program overview and progress → performance analysis → improvement plan → appendix | Performance analysis and evaluation |
| R&D performance evaluation | Self-evaluation, effectiveness analysis, final evaluation | Format of that year's guidelines (an effectiveness analysis example is program overview → use and diffusion of results → program effectiveness analysis → appendix) | Performance analysis and evaluation |
| IT planning | IT strategic plan (ISP), IT master plan | Engagement overview → environment analysis → current status analysis → IT vision and strategy → target model design → implementation plan → operation and development direction | IT planning |
| Demand survey | Demand survey, fact-finding survey, perception survey | Engagement overview → current status analysis → survey design → survey result analysis → conclusions and recommendations → appendix | Problem solving |
| Trend analysis | Trend survey, technology analysis, industry analysis | Engagement overview → policy trends → technology trends → market and industry trends → conclusions and implications | Problem solving |

- External environment and internal capability are divided by whether the analyzing party can control them
    + For national programs, the domestic research base (technology level, research staff, infrastructure and so on) is internal capability
    + Foreign and domestic is a sub-division within the external environment
- The table below shows section examples by chapter

| Chapter | Section examples |
|---|---|
| Engagement overview | Background and need, purpose and scope, method and structure |
| External environment analysis | A macro environment section (policy, technology, economy, society) and a micro environment section (market and industry, competition and substitutes, customers, investment), each with foreign, domestic and implications |
| Internal capability analysis | Track record, resources held (organization, staff, budget, infrastructure), technology level, competitive advantages and disadvantages, synthesis of strengths and weaknesses |
| Case analysis | Foreign cases, domestic cases, benchmarking implications |
| Problems and solutions | Problem, goal, beneficiaries, inputs, activities, outputs, outcomes and assumptions of the logic model |
| Performance analysis | Analysis framework (performance types, indicators, measurement methods), results against targets, outputs against inputs with a comparison group, ripple effects, success factors and limiting factors |
| Strategic direction | SWOT analysis, vision and goals, strategy system |
| Program feasibility analysis | Scientific and technological, policy and economic feasibility for program planning. Required budget, economic analysis and ripple effects for a feasibility study |
| Conclusion | Summary, policy recommendations, follow-up tasks |
| Appendix | Questionnaire, calculation formulas, raw data |

## Storyline confirmation

- Write 00_storyline.md in the `assets/diagnosis-storyline.md` format
- 00_storyline.md consists of the frame, one-line storyline, hero slides, chapter messages, contents design table and field research design
- The frame is the flow of the whole report
    + SCR (situation, complication, resolution) for a report with diagnosis and improvement
    + SCQA (situation, complication, question, answer) for a report that asks the contracting agency for a decision
    + The frame stage column of the chapter message table maps chapters to the frame
- The headlines of the contents design table carry over to the storyboard `headline` as is
    + Apply the SKILL.md Headlines section and `references/headline-patterns.md` (conclusion sentence, length limits, headline style)
    + Headlines of diagnosis slides and preliminary diagnosis slides are expected conclusions derived from the hypotheses
    + Write an expected conclusion with a conclusion ending (-으로 나타남, -인 상황 and so on in Korean decks)
    + Headlines of direction (draft) slides are drafts of strategies or tasks that answer the key question
    + End each direction (draft) slide headline with (안) ("(draft)" in an English deck)
    + Slides without a hypothesis (engagement overview and so on) use the topic patterns or base patterns of `references/headline-patterns.md`
- Write the one-line storyline and chapter messages as sentences that end with the expected outcome for the contracting agency
- In the hero element column of the contents design table, write for each slide the one body element that directly holds the conclusion of the headline, and write the hero slides (1-3 or so for a deck of 10-30 slides) in the One-line storyline section (criteria in the Hero elements section of SKILL.md)
    + Hero slide candidates in a pre-diagnosis report include the diagnosis result of the key hypothesis and the direction (draft) slide that answers the key question
- Before presenting, self-check the items below and fix the rows that fail
    + Every diagnosis question has a slide that answers it in the contents design table
    + Every hypothesis has a support condition, a refutation condition and an analysis method
    + Every row of the requirement table has a section name or `Out of scope` in the placed section column
    + The placed section column of the requirement table matches the requirement ID column of the contents design table
    + The chapter order fits the flow in the Chapter order section
    + No chapter loses its basis in the reverse check
    + Every design principle of the use design has a reflecting section in the contents design table
    + The contents design table has a direction (draft) slide that answers the key question
    + Every row of the contents design table has a hero element and hero slides are set in a number that fits the volume of the deck (1-3 or so for a deck of 10-30 slides)
- Present everything in one turn
    + The files to deliver are 00_diagnosis.md and 00_storyline.md (delivery follows the file delivery rules in the SKILL.md Procedure section)
    + Keep confirmation requests to 3 or fewer
    + Include RFP adjustments and `Out of scope` requirements, if any, in the confirmation requests
- When the user approves, write the date and scope in the (Approval) line at the top of 00_storyline.md (the approval record is the condition for starting step 4)
- Changes after approval
    + When research rejects a hypothesis, revise the headline to fit the data
    + Apply the revision in the order of the hypothesis table in 00_diagnosis.md, 00_storyline.md and the storyboard
    + A revised headline goes through user reconfirmation
    + Refining wording without changing meaning is at the model's discretion
    + Reflect refined wording in 00_storyline.md in the same form

## Research

- The unit of collection is a hypothesis in 00_diagnosis.md
- Collect supporting and refuting evidence for each hypothesis together (collecting only one side tilts the conclusion toward the initial hypothesis)
- Data sources are material submitted by the user and web pages retrieved in this work
    + When web search is not allowed, use the value the model holds with the reference year and the `[확인 필요]` placeholder
- Search both Korean and English web pages
- Use short key terms as search queries
- Cite from the original publisher's page
- Record facts one per row in 00_sources.md (source register) in the work folder
    + One row holds one fact (list-type material such as policy lists or agency lists is recorded with one table per row)
    + The review result is one of support, refutation or background (background is a current fact unrelated to the hypothesis)
    + The source is the organization or author (year), material name and the address of the sub-page that holds the information
    + For figures queried from a database, also give the database name, query conditions and query date
    + Write in the reflecting slide column the IDs of the slides that use the fact

| ID | Hypothesis | Review result | Fact | Figure and unit | Reference point | Source | Reflecting slides |
|---|---|---|---|---|---|---|---|
| F01 | H1 | Support | [확인] | [확인] | [확인] | [확인] | [확인] |

- Choose sources by quality
    + (Cite first) Publications and press releases of central ministries and local governments, nationally approved statistics, laws, reports of the National Assembly and the Board of Audit and Inspection, reports of government research institutes and specialized agencies, peer-reviewed papers, reports and statistics of international organizations, disclosures of the contracting agency and so on
    + (Cite after checking the original source) News reports, companies' own announcements, association material, claims raised by a single source and so on
    + (Do not cite) Open wiki text, personal blogs and social media, compilations that do not give sources, content presumed to be auto-generated and so on
- When refuting evidence rejects a hypothesis, apply the changes after approval rule of the Storyline confirmation section
- Reflect each row of the source register on one or more slides
- For a row with an empty reflecting slide column, reflect it on a slide or delete it from the register
- Calculate totals, shares and growth rates, and check the figures given in sources, by code
- Write the slide source line (`source`) in the source notation of the SKILL.md Headlines section (`organization or author (year), material name`)

## Slide writing

- The report structure is the cover, contents, a divider for each chapter and body slides
    + The cover `title` is the report title, `client` the official name of the contracting agency and `label` the document type (for example: 사전진단보고서, or "Pre-diagnosis report" in an English deck)
    + The contents slide lists the chapter names
    + Each divider shows the chapter number, chapter name and section list
    + The build typesets page numbers
- A deck that outputs only some chapters still lists every chapter on the contents slide (so the structure of the final report shows)
    + Use the chapter numbers of the full contents for the divider `no` and the slide `chapter`
- The subject of the text is the object of analysis and its results
    + Write conclusions with conclusion endings (-으로 확인, -으로 집계, -으로 나타남, -인 상황 and so on in Korean decks)
    + Replace proposal-style execution phrasing (-을 수행, -을 제시 and so on) and proposal-only vocabulary (bidder, execution plan, draft output and so on) with conclusion endings and report vocabulary
- Set the writing type of each slide in the order below
    + A slide with prescriptions for the key question (strategies, tasks, improvements, recommendations and so on) is a direction (draft) slide
    + Among the other slides, a slide that covers a hypothesis whose data type is field is a preliminary diagnosis slide
    + Every other slide is a diagnosis slide
- (Diagnosis slides) Reach the conclusion with public data
    + The headline is the conclusion
    + The body holds the supporting figures and comparisons
    + Present the supporting figures as a table or chart
    + Give the sources of the figures in the `source` line
- (Preliminary diagnosis slides) Write first what public data can fill
    + The section consists of public data analysis slides and a research plan slide
    + The headline of a public data analysis slide is the expected conclusion
    + Write "공개 자료 기준" (based on public data; the English equivalent in an English deck) in the `markerNote` of each public data analysis slide (marks on every slide that the conclusion comes before field research)
    + The research plan slide holds the additional items to confirm and the research plan table (layout examples: table, survey_design, interview_plan)
- (Direction (draft) slides) Derive the direction from the implications of the diagnosis results
    + End the headline with (안) (finalized after consultation with the contracting agency)
    + When there are options, present the alternatives with the selection criteria (layout example: option_evaluation)
    + Layout examples for strategies and tasks are strategy, vision_system, task_definition and roadmap
- Write "공개 자료 기준" and (안) only on slides of the matching writing type
- Preliminary diagnosis slides use public substitutes for each kind of field data
    + (Internal data) Estimate the internal status from the contracting agency's disclosures and public documents (the public institution management disclosure system ALIO, the local public enterprise management disclosure system Clean-Eye, budget and settlement documents, performance reports, audit results and council findings, organization and program pages of the agency website and so on)
    + Give the formula and reference point of an estimate in `footnotes` with the labels "산식:" and "기준:" (formula and basis)
    + (Surveys) Present an expected distribution from nationally approved statistics and earlier surveys on the same topic
    + Use the expected distribution as the comparison basis for field research
    + Present a draft questionnaire structure (areas, number of items, scales and so on) on the research plan slide
    + (Interviews) Summarize stakeholder positions from public statements such as National Assembly audit answers, public hearing material and press releases
    + Present draft interview questions on the research plan slide
- The columns of the research plan table are research name, target, sample, method, timing and items to confirm
    + The source is the field research design table in 00_storyline.md
    + Rewrite each hypothesis in the items to confirm column as an item that the research will confirm (for example: "range of sales change of supported companies")
- Place the slides of an analysis section in the order of current facts, comparison and interpretation, and implications
    + For a section of one slide, put the implication in the headline and the current facts and comparison in the body
    + Place a synthesis slide (findings_synthesis or conclusion) at the end of each chapter (Report-style PPT section of `references/skeletons.md`)
- Prefer time series of 3 years or more for figures
    + Give growth rates with time-series figures
    + Write only derived figures such as totals, shares and growth rates that code calculated
- Replace the typesetting conventions of Korean word processor documents with the slide norms below
    + (Footnotes) Sources of figures and facts go in the `source` line, formulas and definitions in `footnotes`
    + (Table and figure numbers) The marker and headline identify a slide instead of numbered captions
    + (Page numbers and bookmarks of the contents) The contents slide and dividers show where each chapter is

## Reader perspective

- Apply the SKILL.md Writing rules section and the Sentences section of `references/writing-rules.md`
- The rules below supplement them for the readers of a pre-diagnosis report
- (Readers) The primary readers are contracting agency staff
    + The secondary readers are the persuasion targets in 00_diagnosis.md (budget authority, higher agency and so on)
    + Staff lift slides into internal reports and budget explanation material
    + Give figures their reference point so they read correctly where they are moved (for example: "2024 settlement basis")
    + Write figures and indicators in the units and names the contracting agency uses (for example: fiscal year, budget unit, performance indicator name, program name)
- (Agency name) Slides refer to the reader's agency by the name in the agency name table of 00_diagnosis.md
    + Readers do not call their own agency "the contracting agency", so slides that use this term read as written by a supplier
    + When the real name repeats on one slide, drop the subject after its first occurrence
- (Tone) Give the text volume to newly confirmed facts, comparison results and the size of gaps
    + Staff read the statements below as criticism of their own work, so replace them as each item says
    + (Lecturing) Delete text that explains the contracting agency's own duties, institutions and basic concepts (summarize the agency's own status that staff already know, such as history, organization and program lists, only as far as the persuasion target needs for its judgment)
    + (Preaching) Replace statements of obligation and urging such as "OO must be done", "OO is urgent" or "a change of perception is needed" with a direction (draft) that has a basis
    + (Criticizing the organization) Replace text that evaluates the contracting agency's organization, departments, staff or way of working with the gap description rules below
- (Gap description) The subjects of what needs improvement are the inconvenience users and beneficiaries experience, conditions (facilities, regions, industries) and terms (institutions, program composition)
    + Write the foundations already in place and the results achieved first
    + Write what needs improvement against the level that environmental change newly requires
    + Attach a comparison object and figures to judgment words such as "insufficient" or "limit" (the basis is statistics, comparative figures, stakeholder survey results and so on)
    + Replace evaluative words such as "neglected OO so far" or "run as a formality" with text that holds a comparison object and figures
    + Write improvement directions with expressions that widen the foundation, such as supplement, expand, strengthen and link
- (Report vocabulary) Slide vocabulary is the vocabulary of the final report the contracting agency receives
    + Write design terms only in 00_diagnosis.md and 00_storyline.md (hypothesis, refutation, verification hypothesis, preliminary diagnosis, diagnosis result, support condition, refutation condition, root question, issue tree, diagnosis question, use barrier, output requirement, frame stage names, numbers such as Q1 and H1, and their Korean forms 가설, 반증, 예비 진단, 지지 조건, 뿌리 질문, 이슈 트리, 진단 질문)
    + Write what field research will confirm as items to confirm (확인 사항), and what was analyzed as analysis results (분석 결과)
    + Present cause structures with layouts that have no hypothesis column or verification method column (gap_analysis, findings_synthesis and so on)
    + Explain technical terms of analysis methods (location quotient, input-output analysis and so on) with a definition note in the `footnotes` of the first slide where they appear (format in the Notes section of `references/writing-rules.md`)
- (Implications) Write the implications of analysis slides as matters the contracting agency decides or prepares
    + Write direction (draft) slides so that the matters the contracting agency decides in advance consultation are visible
    + Describe the effects of a direction (draft) as changes that happen to the program beneficiaries such as residents, companies and users

## Checks

- (Placement of every requirement) lint checks that every requirement in `meta.rfp.tasks` has a slide in `rfpTasks` (FAIL if a slide is missing)
    + Confirm `Out of scope` requirements by the reasons in the requirement table of 00_rfp.md
- (Unconfirmed placeholders) Before step 8, gather the locations of the remaining `[확인 필요]` placeholders into one list and ask the user in one turn
    + Fill in the values received
    + Delete the sentence or row for a value not received, after user approval
    + Just before the completion report, set `meta.final` to true so lint reports any remaining placeholder as FAIL
- (Self-review) Right after check_layout passes at step 7, review all body slides once
    + Record each place that falls short of a target state in the table below in the review item of `state.json`, in the format of the Criteria section of `references/review.md`
    + Checks after fixing follow the Checks after fixing section of `references/review.md`

| Item | Target state |
|---|---|
| Figure integrity | The numerator and denominator of a ratio share the same reference point. Figures that point to the same fact have the same value throughout the deck |
| Message of figures | Every figure supports a specific part of the slide message (Figures section of `references/writing-rules.md`) |
| Source reliability | Every cited figure is from a cite-first source or a source whose original was checked under the Research section |
| Logical leaps | The slide shows the intermediate step from the data to the conclusion. Two facts described as equal are under the same conditions (stock and flow, amount and count, and so on) |
| RFP response | The slide content covers every demand of the original text of its requirements and keeps the wording of the RFP terms table |
| Reader perspective | The text follows the agency name, tone and gap description rules of the Reader perspective section |
| Name check | Each name repeated in the deck is the wording the reader uses (the grounds are the RFP, the announcement, laws, the contracting agency's public documents, terms in common use in the field, and so on). A thing without such a wording is spelled out, and the criteria that determined it are stated |
| Hypothesis match | Each headline conclusion matches the review results in 00_sources.md. The headlines of rejected hypotheses are replaced with revised ones |
| Design terms | All wording describes the actual content in place of design terms (confirm with a string search of storyboard.json for the design terms of the report vocabulary rule) |
| Mark placement | "공개 자료 기준" is on every public data analysis slide and only on those slides. (안) ends the headline of every direction (draft) slide and only of those slides (checked against the writing type column of 00_storyline.md) |

## Completion report

- Add the items below to the SKILL.md completion report items
    + Output scope (chapter list)
    + List of public-data-based slides and the items field research will confirm
    + Rejected hypotheses and revised headlines
    + `[확인 필요]` items deleted with user approval
    + `Out of scope` requirements and their reasons
