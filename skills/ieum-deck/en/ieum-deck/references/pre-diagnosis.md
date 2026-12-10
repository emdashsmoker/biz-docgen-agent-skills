# Pre-diagnosis report path

- The path that writes the diagnosis results as of the time before the engagement starts, based on the RFP, as a report-style PPT in the structure of the final report (사전진단보고서, pre-diagnosis report)
- (Purpose) A document that the contracting agency's officer uses for prior consultation and internal reporting after checking the current status, the gaps and the direction (draft) at the diagnosis stage before the engagement starts. It follows the structure of the final report, so it also serves as a draft that lets the officer preview the final output
- The uses are prior consultation material with the contracting agency, base material for the kickoff report, and research material for proposal preparation
- The output scope is the full contents or selected chapters (a partial output by chapter is the usual case)
- The design order is RFP, diagnosis sheet, module skeleton, storyline, contents
- The design target is the logic that solves the contracting agency's problem
- Write a preliminary diagnosis from public material even for sections that need a field survey (survey, interviews, internal material and so on). Design the field survey as the means to verify the preliminary diagnosis
- The output is PPTX (a pre-diagnosis report typeset as an HWPX or DOCX document is outside the outputs of this skill)
- Deck text quoted below in Korean stays in Korean in a Korean deck. For an English deck, write the same marks in English, for example "(draft)" for "(안)"

## Application of SKILL.md

| Category | SKILL.md sections |
|---|---|
| Applied as is | Usage notice, kickoff question items (skip the items that the procedure section excludes), input conversion, reusing source images, headlines, writing rules, design system, slide variety, layout type selection, renderer compatibility, and the lint, structural check, visual review and completion conditions of the review system |
| Replaced by this file | The work of steps 2-4 and step 7 of the procedure, contents design, the files presented at step 3, in-depth review |
| Not applied | Proposal strategy (00_strategy.md), score attribution, section ledger, full Task coverage, module overview slides, project organization, company facts and the common part |

## Procedure

| Step | Work | Output file | Completion condition |
|---|---|---|---|
| 0 Kickoff questions | Ask the SKILL.md kickoff question items and the path items below at once | Basic report information of 00_diagnosis.md | Answers reflected |
| 1 Input conversion | Same as the input conversion section of SKILL.md | RFP Markdown | Conversion result compared with the source |
| 2 RFP analysis and diagnosis design | Move every requirement over, and fill in the diagnosis sheet by the diagnosis design section | 00_rfp.md, 00_diagnosis.md | Every requirement row moved over, every section of the diagnosis sheet filled in (except the applied section column of the usage design) |
| 3 Structure confirmation | Design the contents, write the storyline, self-check, present to the user | 00_storyline.md | Placement column filled in for every row of the requirements table, approval recorded |
| 4 Source research and storyboard writing | Research sources per hypothesis, then write the slides by writing mode | 00_sources.md, storyboard.json | One or more reviewed rows per hypothesis, figures verified by code |
| 5 lint | Same as SKILL.md (includes the full requirement coverage check) | None | Exit code 0 |
| 6 Build | Same as SKILL.md | PPTX | finalize.py and validate.py pass |
| 7 Structural check and self-review | Run check_layout, then perform the self-review of the checks section once | The review entry of state.json | check_layout exit code 0, self-review defects fixed |
| 8 Visual review and delivery | Same as SKILL.md. Write the items of the final report section in the completion report | PPTX, and PDF when included | Completion conditions of SKILL.md |

- Path items of the kickoff questions
    + (Output scope) All or part. Take a partial scope as item names from the RFP work details, and decide the chapters to output at step 3
    + (Report name and agency spelling) The report name and the real-name spelling of the contracting agency
    + (Web search) Allowed or not allowed. The handling when it is not allowed is in the source research section
    + (Field survey plan) Whether a plan exists, and its content (survey targets, sample size, survey period and so on). Without a plan, the model writes a draft survey design
    + (Type classification) The classified report type and engagement type. The criteria are the signals column of the contents examples table and the type judgment table of `references/methods.md`. Write only the type names in the question
- Application of the SKILL.md kickoff question items
    + Record the output type (item 1) as the RFP-based pre-diagnosis report of the report-style PPT
    + The default subject term (item 3) is 본 보고서 (this report)
    + Apply the noun-ending style to the headline style (item 5). It is the convention of report writing, and the headline of a direction (draft) slide ends with (안)
    + For the company profile and logo (item 10), confirm only the name of the authoring organization shown on the cover and the logo file path
    + Leave out presentation time and volume (item 8), company facts (item 11), consortium (item 12) and contracting agency conventions (item 13)
- At step 2, write only the basic conditions, work details (all), outputs and reports, and key wording of the RFP analysis format in `references/strategy.md` into 00_rfp.md
    + Write the work details as the requirements table below. Move every RFP requirement over verbatim, one row each
    + Fill in the section number (for example 2.1) in the placement column at step 3
    + For a requirement outside the output scope, and for a performance duty that the report does not answer (post-delivery support, training, a security pledge and so on), write `out of scope` in the placement column and a one-line reason in the note column

| ID | Requirement (RFP text) | Placement | Note |
|---|---|---|---|
| T1 | [확인] | [확인] | [확인] |

- At step 2, copy `assets/diagnosis.md` into the work folder as 00_diagnosis.md and fill it in
- Step 4 can repeat by chapter (finish the source research of a chapter, then write the slides of that chapter)
- At session handover, read state.json, 00_diagnosis.md and 00_storyline.md first, and check whether step 3 is complete from the (Approval) line of 00_storyline.md

## Diagnosis design

- Diagnosis design follows the thinking order of problem solving. The order is problem definition, cause breakdown, prioritization, analysis planning, analysis, synthesis, delivery
- Refer to thinking stages by name and to the work steps of the procedure section by number. The table below matches the two and gives the place to write

| Thinking stage | Work step | Place to write |
|---|---|---|
| Problem definition | Step 2 | Commissioning background, competitive landscape, problem statement and expected outcome of 00_diagnosis.md |
| Cause breakdown | Step 2 | Diagnostic questions of 00_diagnosis.md |
| Prioritization | Step 2 | Priority column of the diagnostic questions table of 00_diagnosis.md |
| Analysis planning | Steps 2 and 3 | Hypotheses of 00_diagnosis.md (step 2), draft of 00_storyline.md (step 3) |
| Analysis | Step 4 | 00_sources.md |
| Synthesis | Step 4 | Confirmed version of 00_storyline.md (confirm the draft headlines and chapter messages with the analysis results) |
| Delivery | Step 2, steps 4-8 | Usage design of 00_diagnosis.md (step 2), storyboard (step 4), review (steps 5-8) |

- (Commissioning background) Write it as the answers to the questions below. Rewrite an answer that only summarizes the RFP background sentences
    + What circumstances led the contracting agency to commission the engagement at this time (for example, a revision cycle of a higher-level plan, an audit finding, the first year of a new system, a reorganization, a budget review, a need to supplement an earlier engagement)
    + Whom must the agency's responsible department persuade with the output (for example, the budget authority, the supervising ministry, the council, a higher-level agency, the board)
    + Which phenomena does the RFP background describe negatively, and what does the agency see as their cause
    + For a private company, use business results, new business plans, fundraising schedules and similar facts as the material for the commissioning circumstances
- (Competitive landscape) When the contracting agency or the target program competes with other parties for a limited resource, include the competition view in the problem definition. The resource is customer purchases, national funds, ministry budgets, R&D projects, investment and so on
    + (Cases) Competition among local governments for national funds, competition among ministries for budgets, competition among research consortia for large R&D projects, revenue businesses of public corporations, business growth and technology commercialization of private companies and so on
    + (Items to fill in) Resource and provider, competitors and substitutes, competition conditions. Fill in confirmed facts only
    + (Competition conditions) The rules for allocating the resource (for example, the open call method, evaluation criteria, eligibility for procurement, price regulation, entry regulation)
    + (Advantages and disadvantages) Set competitive advantages and disadvantages as diagnostic questions and hypotheses, and confirm them in the competition analysis of the analysis chapters
- (Problem statement) It consists of the situation, the problem, the key question, and the scope and constraints. The problem is the difference between the state the agency wants to reach and the situation
    + (Basis of the target state) A value confirmed from the goal of a higher-level plan, the level a system requires, the level of a comparable agency or competitor, customer requirements and so on
    + (Acceptance criterion) Write the problem statement as a sentence that states the difference between the target state and the situation with supporting material. A summary of the RFP background sentences is not accepted as a problem statement
    + (Scope and constraints) Confirm the area the solution covers, the excluded area and the constraints (budget, laws, schedule and so on) from the RFP and the commissioning background
    + (Key question) A question about the direction of the solution for the matter that the agency will decide on the basis of the report (for example, "What are the support targets and the scale of the phase 2 program?"). Place the answer on the direction (draft) slides. The material for the answer is the diagnosis results
- (Expected outcome) Specify the change that happens at the agency after the report is submitted by target, time and state (whose what reaches which state by when). End the outcome sentence with the change that happens at the agency
- (Diagnostic questions) A hierarchy of questions that ask why the problem occurred. The questions about the direction of the solution are developed in the main engagement after the diagnosis
    + (Top question) "Why did the problem in the problem statement occur?" Every diagnostic question asks for a cause. Record facts about the current status in 00_sources.md as one of support, refutation and background
    + (Lower question) A question that divides the cause candidates of its upper question. Stop the breakdown at a cause the agency can act on, or at an external factor the agency cannot control
    + (Breakdown criterion) Break down the lower questions of the same upper question by one criterion out of time, structure and type
    + (Time) A division by a process with a before-and-after order (for example, the order of work handling, the course from cause to result)
    + (Structure) A division by the parts that make up a whole (for example, the components of an organization, a region or a system)
    + (Type) A division by the kinds of an upper concept (for example, kinds of causes, company size, user types)
    + (Number of questions) One upper question has 2-4 lower questions. Check the lower questions for overlaps and omissions
    + (Matching module) Assign a matching module to each question. For a question without a matching module, add a module or delete the question
- (Priority) The criteria are the size of the effect on the problem and the degree to which the agency can change the cause
    + The value is one of high, medium and low (high when both criteria are high, medium when one is high, low when both are low)
    + Assign analysis and slide volume first to the sections that match the high-priority questions
    + Reflect the difficulty of obtaining evidence in the evidence type and analysis method of the hypotheses table
- (Hypotheses) Set a hypothesis first for each lowest-level diagnostic question, then confirm or reject it with evidence
    + Write the answer to an upper question at the synthesis stage by synthesizing the lower conclusions
    + A hypothesis is the criterion that sets the range of evidence to collect
    + The support condition is the form of evidence that supports the hypothesis, and the refutation condition is the form of evidence that rejects it
    + Choose the analysis method from the section of the matching engagement type in `references/methods.md`
- (Usage design) The writing principles that make the output usable for the agency's decision. Fill in the usage barrier, the output requirement and the design principle in this order. Apply each design principle as a slide writing rule of its applied section

## Contents design

### RFP-first principle

- The source of the contents is the RFP work details. Place every RFP requirement inside the output scope in the contents, and check the placement in the placement column of the requirements table of 00_rfp.md
- Adjust the RFP structure to the logic of the report. The adjustment types are order adjustment, method supplement and content correction
    + (Order adjustment) When the order listed in the RFP differs from the stage order of the chapter order section, change the order of the contents (for example, when the RFP lists strategy formulation and internal status analysis before external environment analysis, place them in the order external environment analysis, internal status analysis, strategy formulation)
    + (Method supplement) When the analysis methods the RFP specifies are not enough to reach the purpose of the engagement, add supplementary methods. Choose them from the section of the matching engagement type in `references/methods.md`
    + (Content correction) Write factual errors and expired matters in the RFP (an abolished system, a reorganized agency name, a completed plan and so on) by the current standard
- Record the adjustments in the RFP adjustments table of 00_diagnosis.md, and present them with the contents in the approval request of step 3
- Reflect only the adjusted result on the slides (explain the reasons to the user in the diagnosis sheet and the approval request)

### Deriving the contents

- Derive the contents from the diagnostic questions and the RFP requirements. The order is diagnostic questions, module skeleton, storyline, contents
- Use the spelling of the RFP work details for chapter and section names
    + Change the names of the module skeleton and the contents examples to the RFP spelling
    + Record each changed spelling in the key wording table of 00_rfp.md (the standard spelling is the RFP spelling, and the variant to replace is the skeleton name)
- Adjust the number and composition of chapters to the RFP and the scale of the engagement (merge, split or omit chapters)
- The basis of the chapter composition is the module skeleton. One module matches one or more chapters and one Task matches one section. Split the chapter of a module with many Tasks
    + Choose the module skeleton from the engagement type section of `references/methods.md`
    + Check the diagnostic questions each module answers in the matching module column of the diagnostic questions table of 00_diagnosis.md
    + Supplement chapters without a module (engagement overview, conclusion, appendix and so on) from the section composition table of the contents examples section
- A section of a chapter that matches a module holds one or more questions it answers (a diagnostic question or the key question) or one or more placed requirements. Delete a section that holds neither
- One section is one slide by default. For a section with two or more messages, split the slides under the same section
- Place one divider per chapter and one synthesis slide at the end of each chapter. After the engagement overview chapter, place 1-3 results summary slides that summarize the current status, the gaps and the direction (draft)
- For a report with a prescribed institutional form (an R&D self-evaluation report, an effectiveness analysis report and so on), the form of the guideline for that year is the contents. Apply diagnosis design to the logic of the writing inside the form

### Chapter order

- The chapter order is the story order of the storyline. The conclusion of an earlier chapter is the premise of a later chapter, and the grounds of a later chapter are confirmed in an earlier chapter
- Decide the chapter order by the thinking order the engagement requires
    + (Goal-setting engagements) Engagements of the strategic planning skeleton and the IT planning skeleton of `references/methods.md`. Engagements that draw up a plan, such as a master plan, a mid- to long-term strategy, a development strategy or an information strategy plan. Narrow the range from the environment the agency cannot control to the area the agency controls, then move on to the goals and the prescription. The stages are macro environment, micro environment, internal status, benchmarking, strategy, implementation plan
    + (Gap analysis engagements) Engagements of the problem solving skeleton and the performance analysis and evaluation skeleton. Performance analysis, fact-finding surveys, demand surveys, institutional improvement and so on. The stages are diagnosis of the current status, gap against the goal, structuring of causes, design of alternatives
    + (Program planning engagements) Add a goal system to the gap analysis stages. The stages are environment and capability analysis, problems and issues, goal system and logic model, program content, feasibility review
    + (Mixed engagements) Engagements that set goals from the conclusion of a gap analysis. Place the goal-setting chapters after the gap analysis chapters (for example, a development strategy after a performance analysis, a master plan after a feasibility study)
- Decide the stages to include by the purpose of the report. Keep the order among the included stages (skipping to a non-adjacent stage is allowed)
- A fact of an earlier stage makes the analysis focus of a later stage specific (for example, a policy change leads to market requirements, and market requirements lead to the agency's capability gap)
- An introduction of the agency (history, organization, budget, staff and so on) may come before the environment analysis. Place the capability diagnosis (gaps, strengths and weaknesses and so on) after the environment analysis
- Place the prescription (strategy, tasks, implementation and so on) in the prescription chapters after the analysis chapters. The grounds of the prescription are the implications of the earlier analysis chapters
- (Reverse check) Check the grounds in the order implementation tasks to strategy, strategy to implications, implications to analyzed facts. For a chapter or section whose grounds are not confirmed, add the grounds to an earlier chapter or delete it

### Contents examples

- Chapter compositions of other reports. Use them to check for omissions after designing the contents (the basis of the contents is the diagnostic questions and the RFP requirements)
- Classify the report type by the engagement name and work details of the RFP, and record the result in the basic report information of 00_diagnosis.md

| Report type | Signals | Chapter composition example | Matching engagement type |
|---|---|---|---|
| Strategic planning | Master plan, mid- to long-term strategy, development strategy, development plan, promotion plan | Engagement overview → external environment analysis → internal capability analysis → case analysis → strategic direction → tasks → implementation plan → conclusion | Strategic planning |
| Program planning | New program planning, preliminary planning, feasibility review | Program overview → external environment analysis → internal capability analysis → problems and solutions → program direction → plans by sub-program → governance and operation management → required resources → program feasibility analysis → ripple effects | Program planning |
| Feasibility study | Construction feasibility, establishment feasibility, feasibility study | Engagement overview → status and necessity analysis → demand survey and demand forecast → case analysis → program feasibility analysis → conclusion → appendix | Program planning |
| Performance analysis | Performance analysis, performance survey, program evaluation | Engagement overview → program overview and progress → performance analysis → improvement measures → appendix | Problem solving |
| R&D performance evaluation | Self-evaluation, effectiveness analysis, final evaluation | The form of the guideline for that year. An effectiveness analysis example is program overview → use and spread of outcomes → program effectiveness analysis → appendix | Performance analysis and evaluation |
| Informatization planning | Information strategy plan (ISP), informatization master plan | Engagement overview → environment analysis → status analysis → informatization vision and strategy → target model design → implementation plan → operation and development direction | IT planning |
| Demand survey | Demand survey, fact-finding survey, perception survey | Engagement overview → status analysis → survey design → analysis of survey results → conclusion and recommendations → appendix | Problem solving |
| Trend research and analysis | Trend research, technology research and analysis, industry analysis | Engagement overview → policy trends → technology trends → market and industry trends → conclusion and implications | Problem solving |

- The criterion that separates the external environment from internal capability is whether the analyzing party can control it. For a national program, the domestic research base (technology level, research staff, infrastructure and so on) is internal capability, and the split between overseas and domestic is a subdivision inside the external environment
- The table below gives section composition examples by chapter

| Chapter | Section composition example |
|---|---|
| Engagement overview | Background and necessity, purpose and scope, methods and structure of the engagement |
| External environment analysis | A macro environment section (policy, technology, economy, society) and a micro environment section (market and industry, competition and substitutes, customers, investment). Overseas, domestic and implications in each section |
| Internal capability analysis | Results to date, resources held (organization, staff, budget, infrastructure), technology level, competitive advantages and disadvantages, synthesis of strengths and weaknesses |
| Case analysis | Overseas cases, domestic cases, benchmarking implications |
| Problems and solutions | Problem, goal, beneficiaries, inputs, activities, outputs, outcomes and assumptions of the logic model |
| Performance analysis | Analysis framework (outcome types, indicators, measurement methods), results against goals, outputs against inputs with a comparison group, ripple effects, success factors and constraints |
| Strategic direction | SWOT analysis, vision and goals, strategy system |
| Program feasibility analysis | For program planning, scientific and technological, policy and economic feasibility. For a feasibility study, required budget, economic analysis and ripple effects |
| Conclusion | Summary, policy recommendations, follow-up tasks |
| Appendix | Survey questionnaire, calculation formulas, raw data |

## Storyline confirmation

- Copy `assets/report-storyline.md` into the work folder as 00_storyline.md and write it there. It consists of the story order, the one-line storyline, the chapter messages, the contents design table and the field survey design
- (Story order) A report that carries a diagnosis and improvements uses situation, problem, resolution. A report that asks the contracting agency for a decision uses situation, problem, question, answer. Match each chapter to the story order in the story stage column of the chapter messages table
- (Headline) Use the headlines of the contents design table as they are in the `headline` of the storyboard. Apply the rules of the Headlines section of SKILL.md and of `references/writing-rules.md` (conclusion sentence, simple sentence, noun ending, character limit)
    + The headline of a diagnosis slide or a preliminary diagnosis slide is the expected conclusion derived from the hypothesis. End it in a form that states an analysis result (for example, -으로 나타남, -으로 확인, -으로 집계, -인 상황)
    + The headline of a direction (draft) slide is a draft strategy or task and ends with (안)
- The one-line storyline and the chapter messages end with the agency's expected outcome
- (Layout type) Write a template or recipe that fits the slide content in the layout type column of the contents design table (the selection criteria are in the layout selection item of the slide writing section of this file)
- Before presenting, self-check the items below and fix any row that does not meet them
    + Every diagnostic question has a section that answers it in the contents design table
    + Every hypothesis has a support condition, a refutation condition and an analysis method
    + The placement column of every row of the requirements table of 00_rfp.md holds a section number or `out of scope`
    + The chapter order follows the stage order of the chapter order section, and the reverse check confirms the grounds of every chapter
    + Every design principle of the usage design has an applied section in the contents design table
    + Every headline of a direction (draft) slide ends with (안), and every hypothesis of a preliminary diagnosis slide matches a survey in the field survey design table
- Present in one turn. Deliver 00_diagnosis.md and 00_storyline.md with the file delivery tool of the runtime environment (the delivery rules are in the procedure section of SKILL.md)
    + Keep the confirmation requests to three or fewer
    + Include the RFP adjustments in the confirmation requests when there are any
- When the user approves, fill in the date and scope on the (Approval) line at the top of 00_storyline.md. The approval record is the condition for starting step 4
- Changes after approval
    + (Rejected hypothesis) When source research rejects a hypothesis, revise the headline to fit the evidence. Reflect the change in the order hypotheses table of 00_diagnosis.md, 00_storyline.md, storyboard. Have the user confirm the revised headline again
    + (Spelling change) Make spelling changes that keep the meaning without user confirmation, and reflect the same spelling in 00_storyline.md

## Source research

- The unit of collection is a hypothesis of 00_diagnosis.md. Research supporting evidence and refuting evidence together for each hypothesis (collecting evidence for one side only biases the conclusion toward the initial hypothesis)
- The sources are the material the user submitted and the web pages viewed in this work
    + When web search is not allowed, write a figure that is not in the submitted material as the value from the model's knowledge with its reference year and `[확인 필요]`
- Search both the Korean web and the English web. Use short keywords, and cite from the page of the original publisher
- Record facts one row each in 00_sources.md (the source register) in the work folder
    + Record one fact per row. Record list-type material (a list of policies, a list of agencies and so on) as one row per table
    + The review result is one of support, refutation and background. Background is a fact about the current status that is unrelated to a hypothesis
    + The source is the organization or author name (year), the title, and the address of the subpage that holds the information. For a figure looked up in a database, add the database name, the search conditions and the lookup date

| ID | Hypothesis | Review result | Fact | Figure and unit | Reference date | Source | Slides applied |
|---|---|---|---|---|---|---|---|
| F01 | H1 | Support | [확인] | [확인] | [확인] | [확인] | [확인] |

- Choose sources by the quality criteria below
    + (Cite first) Publications and press releases of central ministries and local governments, nationally approved statistics, laws, reports of the National Assembly and the Board of Audit and Inspection, reports of government-funded research institutes and specialized agencies, peer-reviewed papers, reports and statistics of international organizations, disclosed material of the contracting agency and so on
    + (Cite after checking the original source) Press reports, announcements by companies themselves, association material, a claim raised by a single source and so on
    + (Do not cite) Open wiki articles, personal blogs and social media, compilations without stated sources, content that appears to be auto-generated and so on
- When refuting evidence rejects a hypothesis, apply the rule for changes after approval in the storyline confirmation section
- Apply each row of the source register to one or more slides. For a row with an empty slides applied column, apply it to a slide or delete it from the register
- Calculate totals, shares and rates of change by code, and verify figures stated in a source by code as well

## Slide writing

- Set the meta of the storyboard to the values below
    + `kind` is report, `structure` is sections, `headlineStyle` is noun
    + `track` is the wording track set in the kickoff questions
    + `labels.cover.label` is "사전진단보고서" (the document type shown on the cover)
    + `company` is the name of the authoring organization confirmed in the kickoff questions (when it is not set, the cover shows the default text of the company label)
    + `rfp.tasks` is every requirement whose placement column in the requirements table of 00_rfp.md holds a section number (do not list `out of scope` items)
    + `rfp.wording` is the standard spellings and the variants to replace from the key wording table of 00_rfp.md
- On each slide that answers a requirement, write the requirement ID in `rfpTasks` (a requirement without a matching slide is a lint FAIL)
- (Writing mode) Classify the writing mode of a body slide by the conclusion its headline carries
    + A slide that carries the prescription for the key question (strategy, tasks, improvements, recommendations and so on) is a direction (draft) slide
    + Among the other slides, a slide that matches a hypothesis whose evidence type is field is a preliminary diagnosis slide
    + Any other slide is a diagnosis slide
    + Classify chapter synthesis slides and results summary slides by the same criteria
    + Slides that carry no conclusion (cover, contents, dividers, survey plan) are not classified
- (Diagnosis slide) State the conclusion from public material
- (Preliminary diagnosis slide) Write first what public material allows
    + The headline is the expected conclusion derived from the hypothesis
    + Compose the body in the order analysis of public material, matters the agency should decide or prepare, matters to confirm by the field survey
    + For each matter to confirm, add the survey name of the survey plan slide in parentheses before the text (for example, "(기업 설문) 도입 솔루션의 활용률". Parentheses at the end of the text let a word inside them split at the end of a line)
    + Write "공개 자료 기준 (현장 조사 결과로 보완 예정)" (based on public material, to be supplemented with field survey results) in `markerNote`, so the reader sees the range of grounds for the conclusion next to the marker
- (Direction (draft) slide) Derive the direction from the implications of the diagnosis results
    + End the headline with (안) (the direction is confirmed after consultation with the contracting agency)
    + When there are options, present the alternatives and the selection criteria together
    + State the effect of the direction as the change that happens to program beneficiaries such as residents, companies and users
- (Body of an analysis slide) Compose it in the order facts about the current status, comparison and interpretation, implications
    + Present the facts about the current status with one or more of a table, a chart and a diagram
    + Write the implications in the Key Point band or a findings panel as matters the agency should decide or prepare
- (Subject of sentences) Write with the analysis target and the analysis result as the subject. Replace the execution statements of a proposal deck (-을 수행, -을 제시 and so on) and its vocabulary (제안사, 수행 방안, 산출물 예시 and so on) with statements of analysis results
- (Layout selection) Choose the layout type to fit the content by the layout type selection section of SKILL.md and the use column of `references/recipes.md`. The examples below are by content
    + (Status and trends) chart_text, chart_two, key_numbers, pest_scan, history_timeline, table
    + (Comparison and gaps) gap_analysis, compare, benchmark_cases
    + (Causes and structure) value_chain, industry_chain, logic_model
    + (Synthesis) findings_synthesis, conclusion
    + (Direction (draft)) env_to_strategy, vision_system, option_evaluation, priority_matrix, task_definition, roadmap
    + (Survey plan) table, survey_design, interview_plan
- A preliminary diagnosis slide uses public substitute material by the kind of field evidence
    + (Internal material) Estimate the internal status from the agency's disclosures and public documents. These include the public institution management information disclosure system (ALIO), the local public enterprise management information disclosure system (Clean Eye), budget and settlement documents, performance reports, audit results and council findings, and the organization and program pages of the agency's website. Write the formula and reference date of an estimate in `footnotes`
    + (Survey) Present the expected distribution from nationally approved statistics and earlier surveys on the same topic. The expected distribution is the comparison base for the field survey results
    + (Interviews) Summarize the positions of stakeholders from public statements such as answers at parliamentary audits, public hearing material and press releases
- (Survey plan slide) Place one or more before the chapter synthesis slide in every chapter that has a preliminary diagnosis slide
    + The columns of the survey plan table are survey name, target, sample, method, period and matters to confirm. The source is the field survey design table of 00_storyline.md
    + In the matters to confirm column, rewrite each hypothesis as an item to confirm by the survey (for example, "지원 기업의 매출 변화 폭", the size of the change in sales of supported companies)
    + For a survey, present a draft question structure (areas, number of questions, scale and so on), and for interviews, present draft interview questions, on the same slide or the next slide
- (Figures) Use time series of three or more years first, and add the rate of change to time series figures
    + Write calculated figures such as totals, shares and rates of change only as values calculated by code
    + Add the reference date of a figure in the body (for example, "2024년 결산 기준", as of the 2024 settlement)
- Express the elements of a report document with the slide elements in the table below

| Element of a report document | Slide expression |
|---|---|
| Body footnotes and data sources under tables | The `source` row of the slide (source rules of the Headlines section of SKILL.md) |
| Term explanations, and the formula and reference date of an estimate | Definition notes and calculation basis notes in `footnotes` (notes section of `references/writing-rules.md`) |
| Table of contents and chapter dividers | `contents` and `divider`. The section number, section title and chapter tracker of the band show the position of chapters and sections |
| Table numbers, figure numbers, list of tables, list of figures | Not used. The marker and cell titles show the titles of tables and charts |
| Range-of-grounds mark at the start of a section | `markerNote` of the preliminary diagnosis slide |

- (Partial output) List the chapters of the full contents on the contents slide to keep the chapter numbers
    + Use the chapter numbers of the full contents for the `no` of `divider` and for `chapter`
    + For a chapter outside the output scope, add a to-be-written mark in parentheses at the end of the contents item (for example, "실행 계획 (작성 예정)")

## Writing from the reader's view

- Apply the text rules of `references/writing-rules.md`. The rules below supplement them for the readers of a pre-diagnosis report
- (Readers) The first reader is the contracting agency's officer. The second reader is the audience to persuade in 00_diagnosis.md (the budget authority, a higher-level agency and so on)
    + The officer quotes slides and tables in internal report material and budget explanation material. Add the reference date to figures so that they are understood in the quoted material as well
    + Write figures and indicators in the units and names the agency uses (for example, fiscal year, budget unit, performance indicator names, program names)
- (Agency name) Use the spelling of the agency name table of 00_diagnosis.md on the slides. Use '발주처' and '발주기관' (the contracting agency) only in the design files (00_rfp.md, 00_diagnosis.md, 00_storyline.md)
    + Readers do not refer to their own agency as the contracting agency, so a sentence written with the real name reads as a sentence about that agency's circumstances
    + When the real name repeats on the same slide, omit the subject after its first appearance
- (Tone) Write statements the agency can accept. The officer reads lecturing, admonishing and organization-criticizing sentences as remarks on the officer's own work
    + (Lecturing) Statements that explain the agency's own duties, systems and basic concepts. Summarize the status the agency already knows (history, organization, program list and so on) to the volume the audience to persuade needs for its judgment, and give the volume to newly confirmed facts, comparison results and the size of gaps
    + (Admonishing) Statements of obligation and urging such as "반드시 OO해야 함", "OO이 시급" and "인식 전환 필요". Present a needed action as a direction (draft) with its grounds
    + (Organization criticism) Statements that evaluate the agency's organization, departments, staff or way of working. Write matters that need supplementing by the gap statement rule below
- (Gap statements) For matters that need supplementing, write about the inconvenience of users and beneficiaries, the surroundings (facilities, region, industry) and the conditions (systems, program composition)
    + State first the base already secured and the results already achieved, and state matters that need supplementing in comparison with the level newly required by the changing environment
    + Add the comparison target and the figure to judgment words such as "부족" and "한계". The grounds are statistics, comparison figures, stakeholder survey results and so on
    + Replace evaluative words such as "그간 OO에 소홀" and "형식적 운영" with statements of facts and the improvement direction
    + State the improvement direction with expressions that extend the existing base, such as 보완, 확충, 강화 and 연계
- (Report vocabulary) The vocabulary of the slides is the vocabulary of the final report the agency receives
    + Use the terms of diagnosis design only in the design files. They include hypothesis, refutation, verification hypothesis, preliminary diagnosis, diagnosis result, support condition, top question, issue tree, the names of the story stages (situation, problem, resolution and so on), and diagnostic question and hypothesis numbers (Q1, H1)
    + On the slides, write what the field survey will confirm as 확인 사항 (matters to confirm) and what was analyzed as 분석 결과 (analysis results)
    + For a technical term of an analysis method (location quotient, input-output analysis and so on), add its meaning in one line as a definition note in `footnotes`
- (Implications) State the implications of an analysis slide as matters the agency should decide or prepare. Write a direction (draft) slide so that the matters the agency should decide in the prior consultation are visible

## Checks

- (Full requirement placement) lint checks that every requirement in `meta.rfp.tasks` has a matching slide
    + `out of scope` items are outside the lint check, so compare them with the requirements table of 00_rfp.md in the self-review
- (Confirmation marks) A remaining `[확인 필요]` is a lint WARN. Gather the remaining positions and ask the user in one turn
    + Fill in the positions whose values you received
    + For a position whose value you did not receive, delete the sentence or row after the user approves
- (Self-review) Review the whole deck once right after check_layout passes at step 7. Read the storyboard again from the file and compare it with the questions in the table below one by one
    + For each defect, write the slide ID and the fix direction in the review entry of state.json
    + After fixing the defects, run lint and the build again
    + In a runtime environment that can run code, compare the requirement placement and mark consistency items by code

| Item | Questions |
|---|---|
| Requirement placement | Does every row of the requirements table of 00_rfp.md hold a section number or `out of scope`? Does the ID list of the rows with a section number equal the ID list of `meta.rfp.tasks`? Does every `out of scope` row have a reason? |
| Hypothesis match | Does the conclusion of each slide headline agree with the review results of 00_sources.md? Is the headline of every rejected hypothesis replaced with the revised version? |
| Mark consistency | Does every preliminary diagnosis slide carry the range-of-grounds mark in `markerNote`? Does the headline of every direction (draft) slide end with (안)? Are diagnosis slides free of both marks? |
| Design terms | Do the diagnosis design terms of the reader's view section remain on the slides? Is each remaining position rewritten with the actual content the term stands for? |
| Reader's view | Are there lecturing, admonishing or organization-criticizing statements? Does every judgment word carry a comparison target and a figure? Do the slides use the spelling of the agency name table? |
| Usage design | Is each design principle of the usage design in 00_diagnosis.md applied on the slides of its applied section? |
| Numeric integrity, source reliability, logical leaps | The questions of the items with the same names in the review items table of `references/review.md` |
| Message of numbers | Does every number support the message of its slide and agree with the content of the whole deck? (figures section of `references/writing-rules.md`) |

## Final report

- Add the items below to the completion report items of the procedure section of SKILL.md
    + Output scope (list of chapters)
    + List of preliminary diagnosis slides and the matters to confirm for each slide
    + Rejected hypotheses and the revised headlines
    + Confirmation mark items deleted with user approval
    + Requirements classified as `out of scope`, with reasons
