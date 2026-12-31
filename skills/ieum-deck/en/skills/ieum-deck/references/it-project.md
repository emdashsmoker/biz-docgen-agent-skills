# IT project decks

- Applies to proposal decks and report meeting decks of IT projects (used together with SKILL.md and `references/methods.md`)
- (Project scope) Informatization planning (informatization strategy plans, information system master plans, institutional mid- to long-term informatization plans, the contracting agency's own IT planning and the like), system build (system integration, software development, enhancement, rebuild and the like), and operation and maintenance projects
- (Applying by analogy) Other IT projects such as data construction, information security consulting, audit and outsourced project management follow the criteria of the project type whose outputs are closest in nature
- (When to read) After the engagement type is identified as IT planning, before step 2 RFP analysis
- (Basis material) Evaluation items and points, requirement categories and IDs, and service level indicators and thresholds follow the wording of the notice and the RFP
    + The structure and terms of this document are the defaults for projects without a designation
    + Amount thresholds, points and guide edition numbers of the institutional framework change often, so check them against the notice and the current originals at the time of writing

## Structure units by project type

- Identify the project type by the nature of the outputs and confirm the identified type and its grounds with the user in the kickoff questions
- The structure unit is the unit that divides the execution content into slides

| Project type | Identification signals | Outputs | Structure unit | `meta.structure` |
|---|---|---|---|---|
| Informatization planning | 정보화전략계획(ISP), 중장기 정보화 계획, 정보화 마스터플랜, 데이터와 AI 도입 방안, 디지털 전환 계획 (informatization strategy plan, mid- to long-term informatization plan, informatization master plan, data and AI adoption plan, digital transformation plan) and the like | Plan, target model, implementation plan | Modules and Tasks | module |
| Requirements definition | 정보시스템 마스터플랜(ISMP), 구축 사업의 요건 정의, 제안요청서 작성 지원 (information system master plan, requirements definition for a build project, support for writing an RFP) and the like | Requirements specification, build project plan, draft RFP | Modules and Tasks | module |
| System build | 시스템 구축, 소프트웨어 개발, 고도화, 재구축, 기능 개선, 시스템 통합 (system build, software development, enhancement, rebuild, functional improvement, system integration) and the like | A system in operation and its deliverables | Requirement groups (sets of requirements that belong to the same function or subject) | sections |
| Operation and maintenance | 정보시스템 운영, 유지관리, 위탁 운영, 서비스 데스크 운영 (information system operation, maintenance, outsourced operation, service desk operation) and the like | Operation services and service levels | Service areas and operation tasks | sections |

- The structure unit is decided by the nature of the outputs, whether or not the requirements have IDs
- The module skeleton of informatization planning and requirements definition follows the IT planning section of `references/methods.md`
- The chapters and sections of system build and operation and maintenance use the evaluation table and designated contents of the notice as they are (the defaults for projects without a designation are in the Structure by type section)
    + Section titles use the RFP wording of the requirement categories, evaluation items and service areas
    + The `[Module N]` notation and Task IDs are used in decks of informatization planning and requirements definition (Module is the same word as the module that is a software component, so readers of a system build deck confuse the two meanings)
- In system build, what is built and how it is built are different divisions, so present them on separate slides
    + (What is built) Compose an implementation slide for each requirement group
    + (How it is built) Present phases, activities, tasks and deliverables in the summary table and schedule of the methodology slides
- For a combined project, set the type with the larger share of content as the base type and apply the structure unit of the matching type to the rest (the structure is approved by the user at step 3 structure confirmation)
    + (Plan development with a proof of concept) Compose with modules and Tasks and specify in the proof of concept Task the target work, success criteria, evaluation method and use of the results
    + (Operation after build) Apply requirement groups to the build content and service areas and operation tasks to the operation content
- AI adoption and transformation engagements are also identified by the nature of the outputs (developing a strategy and adoption plan is informatization planning; when a system in operation or constructed data is the output, it is system build)

## Requirement matching

- An RFP that lists requirements with IDs gets the requirement trace tag whatever the project type (SKILL.md Trace tags section)
- (Registration) Register every requirement in `meta.rfp.tasks` and set `meta.trace` to `{"kind": "requirement"}`
    + `id` is the ID as written in the RFP (example: SFR-001) and `text` is the requirement name
    + Use the category names, abbreviations and numbers as written in the RFP, and compose every ID in the deck from notations that exist in the RFP
    + When the numbers or names differ between the summary list and the detailed specification, use the notation of the detailed specification and confirm the mismatched items with the user
- (Registration check) Compare with code whether the registered IDs and names exist as strings in the converted RFP, and compare the registered count with the requirement summary list of the RFP (an ID that differs by one character points to another requirement)
- (Slide matching) Write the IDs in `rfpTasks` of the slide that describes the requirements
    + The build typesets the pairs of ID and name in the band (two or more pairs are joined with a middle dot)
    + A deck of the module and Task structure writes the IDs in `meta.rfp.moduleTasks[].rfp` (the band of a Task slide shows the matched requirements)
    + All requirements of a module match its module overview slide, so when the tag exceeds one line, write the ID range and the name of the module's requirement division in `traceTag`
    + The divisions of consulting requirements (ID example: CSR-001) match modules, and one requirement matches one or more Tasks
    + Requirements in the project management and project support categories match the corresponding slides of the project management part
- (Name with ID) When the body refers to a requirement, write the ID and the name together (example: "SFR-001 통합 회원 관리". The reader checks what the number means on that slide)
- (One message per slide) One slide delivers one conclusion in its headline and matches the requirements under that conclusion
    + Requirements with different conclusions go to separate slides (slides divided by message also keep the band tag short)
    + When the tag of the requirements under one conclusion exceeds one line, write the ID range and the name of the requirement group in `traceTag` (example: "(요구사항) SFR-003~014 민원 답변 지원 기능")
    + Write an ID range as the first ID and the last number joined with a tilde, and write the IDs of requirements outside a continuous run directly (lint checks that the text includes every matched ID of the slide)
    + The body of a slide tagged with an ID range presents the ID and name of each requirement
- (Requirement lookup table) A table slide that shows the page where every requirement is covered
    + Place it in decks whose RFP requires a lookup table and in decks that have requirement groups tagged with an ID range
    + The default columns are ID, name, gist of the implementation, and page
    + The table name and form follow the wording of the notice, and the pages are checked against the page numbers after the build
- (RFPs without IDs) An RFP that lists work items applies only the full coverage of `meta.rfp.tasks` without trace tags, and the body uses the names of the RFP work items

## Structure by type

### Informatization planning

- The module skeleton, standard deliverable names and the statutory case judgment are in the IT planning section of `references/methods.md`
- Distinguish the kind of plan first (an ISP or ISMP that is the basis of a build budget request and an institutional mid- to long-term informatization plan differ in the level of detail of the implementation tasks and in the scope of cost estimation)
- The outputs of an ISP under the institutional framework are reviewed by the budget authority, so the execution plan slides present Tasks designed so that the outputs satisfy the review viewpoints below

| Review viewpoint | What the outputs must show | Examples of matching Tasks |
|---|---|---|
| Project validity | Problems of the current work and reasons for improvement, consistency between project goals and implementation tasks, reasons for the timing, review of overlap with similar systems | Current state analysis, deriving improvement tasks, survey of similar systems |
| Feasibility | Organization and staff, cooperation with related institutions, plans for legal and institutional arrangements, need for the applied technology and cases of practical use | Stakeholder analysis, legal and institutional analysis, comparison of technology alternatives |
| Cloud first | Review results of the cloud adoption plan and the required cost | Target technology structure design, comparison of configuration alternatives |
| Adequacy of scale | Grounds for the build cost per component, agreement with the total cost of the implementation tasks, equipment capacity sizing | Function size estimation, equipment sizing, build cost estimation |

- The names of the review viewpoints are design-step terms, so the slides reflect them as the content of the matching Tasks (check the items and amount thresholds against the guide current at the time of writing)

### Requirements definition

- The module skeleton is the requirements definition skeleton in the IT planning section of `references/methods.md`
- The execution plan presents how the level of detail and the traceability of the requirements are secured
    + (Requirement elicitation Tasks) Specify the user groups, the survey method and scale, and the criteria for categorizing and numbering requirements
    + (Requirement review Tasks) Specify the criteria for reviewing duplication and conflict, the criteria for priority evaluation, and the confirmation procedure and participants
    + (Budgeting Tasks) Specify the procedure for estimating function size and equipment size from the requirements and the basis material for the estimates
    + (Deliverable drafts) Present drafts of the requirements specification and the requirements traceability table as measured samples

### System build

- Default chapter structure for projects without designated contents (matching layouts are recipe names in `references/recipes.md` and template names in `references/templates.md`)

| Chapter | Section examples | Slide content | Matching layouts |
|---|---|---|---|
| Strategy and methodology | Understanding of the project, strategy, applied technology, development methodology | Background and project scope, structure of the target system, strategy derived from the difficulties, technology configuration, activities and deliverables per phase | purpose, scope, compare, strategy, system_architecture, target_model, table, process |
| Technology and functions | System equipment, function, security, data and system operation requirements | Implementation per requirement group | process_redesign, table, system_architecture, data_management, security_plan |
| Performance and quality | Performance, quality, interface and test requirements, constraints | Target level, means of achievement, measurement method | table, key_numbers, verify_steps, quality_plan |
| Project management | Management methodology, schedule plan, quality assurance | Procedure, criteria, tools and deliverables per management area | gantt, org, progress_control, risk_plan, quality_plan, report_plan |
| Project support | Trial operation, training, maintenance, warranty repair, confidentiality and security, contingency measures | Target, method, timing, organization and completion criteria per support activity | table, steps, security_plan, emergency_plan, aftercare |

- (Requirement group slides) Compose one or more slides for each requirement group
    + The section title is the requirement category and the marker is the subject and the implementation action (example: "통합 인증 체계 구축")
    + The headline is the conclusion of the implementation and the change in work that follows from it
    + The body places at least one table or diagram that shows the implementation
    + The division of requirement groups follows the division of the project scope or the requirement specification in the RFP (a section without a division is composed by one of work unit, user group or processing target)
- (Body by requirement category) Present the implementation with a table or diagram that fits the nature of the category
    + (Function) Processing procedure (step, actor, processing content, result) and screen composition (area, function, result of the operation)
    + (Performance, quality, security) Target level, means of achievement, measurement method (example: the columns of a performance target table are indicator, target, measurement condition, measurement tool)
    + (Interface) Interface list (target system, linked information, method, cycle) and the grounds for choosing the interface method
    + (Data) Migration target, count, migration method, verification method, handling of erroneous data
    + (Test) Target, method, performer and defect handling procedure per test type
- (Current and improved) Requirements that change the current system or current work (enhancement, rebuild, transition and the like) present the contrast between current and improved (the description of the current state is composed of facts from the RFP and material the user provided)
- (Methodology) Present what was adjusted in the standard procedure to fit the difficulties of the project, with the grounds
    + Examples of adjustments are moving a phase earlier or running phases in parallel, merging or splitting phases, adding verification points, and selecting deliverables
    + Present the summary table of activities and deliverables per phase (phase, activity, main tasks, deliverables) on one slide
    + Write deliverables as written in the required deliverables of the RFP and the standard deliverables
- (Applied technology) For each technology component, present the grounds for the choice (the matching requirement, the current environment, comparison with alternatives) and how it is applied
- (Management and support) Compose risks from items identified from the characteristics of the project (transition method, linked systems, data quality, fixed dates in the schedule and the like), and present warranty repair and maintenance in a table that divides target, scope and period
- (Matters the bidder decides) Write the proposed products and technology configuration, staff, schedule and service level targets from what the user provided (for undecided items, present a draft at step 3 structure confirmation for approval and list them in the completion report)
- (Figures) For the target system diagram and screen examples, review figures the user provided first, and typeset places without a figure as diagram blocks (SKILL.md Reusing source images section)

### Operation and maintenance

- The default chapter structure for projects without designated contents is understanding of the project and strategy, operation plan (per service area), service level management, incident response and recovery, preventive checks, functional improvement, work environment and security, project management, and handover with training and technical support
- (Understanding of the project) Present as facts the composition of the systems in operation, usage, operation records, and the types of recurring incidents and recurring requests
- (Summary table) Present the operation tasks and service levels per service area in one table on the first slide of the operation plan
- (Operation task slides) The section title is the service area and the marker is the operation task (service areas use the RFP wording of the operation targets or work divisions)
    + (Target) The systems in operation and the scope
    + (Method) The procedure from receipt to closing, the actor, the judgment criteria, the tools used
    + (Service level) Indicator, formula, target, measurement data, evaluation cycle
    + (Deliverables) Operation performance reports and check records
- Use the indicators and thresholds of the RFP and the public notice as written, and mark the additional targets of the bidder separately
- For a project without required service level indicators, replace service levels with check criteria (handling deadline, check cycle, reporting cycle and the like)
- (Maintenance requests) Present the handling procedure and deadline divided into correction of defects, preventive measures, adaptation to environmental change, and improvement of functions and performance (the names of the divisions follow the RFP)
- (Incident response) Present the criteria for incident grades, the response procedure and target time per grade, the reporting line, and cause analysis with recurrence prevention
- (Handover) Present target, procedure, period and completion criteria divided into the start period and the end period
- (Matching layouts) table, steps, process_redesign, key_numbers, operation_governance, emergency_plan, report_plan, org, gantt

## Writing criteria

- (Answer to the evaluation item) Write the headline of the first slide of a section as the answer to the matching evaluation item
- (Change in work first) The headline and the first element of the body describe the change for the work and the users without technical terms, and the technical detail goes below (an evaluation committee may include members outside the technical field)
- (Promises that can be checked) Present levels of performance, availability, schedule and quality with the figure, the measurement method and the time of checking (example: "안정적 운영" (stable operation) is written as an availability target, measurement data and evaluation cycle)
- (Definite wording) Write the proposed content in definite forms such as perform, build and provide (replace wording such as possible, consider or plan to review with the action and its timing)
- (Obligations and strategy) Applying the standard framework, complying with security standards, applying the procedures of methodologies and guides, and responding to audits are obligations of every bidder, so describe them as characteristics of the project
    + Compose the strategy from measures fitted to the difficulties of the project (transition during operation, the number of linked institutions, the quality of the data to migrate, a fixed date of law enforcement and the like)
- (The bidder's choices) Describe the grounds for choosing products, technology configuration, methodology adjustments and staff from the circumstances of the contracting agency
- (Technical terms) Use terms that name systems, data, equipment, deliverables and standards as they are, and describe people, organizations and consultations by the actor and the actual action
- (Abbreviations) Write an abbreviation with its Korean name at first use (example: "응용 아키텍처(AA) 담당"). For a table with a run of abbreviations, write the expansions in `footnotes`
- (Term distinctions) Use the terms below in one meaning across the deck; the wording of the RFP takes precedence over the table

| Term | Meaning |
|---|---|
| 정보화전략계획(ISP) (informatization strategy plan) | A plan that sets the target model and implementation plan ahead of building an information system |
| 정보시스템 마스터플랜(ISMP) (information system master plan) | A plan that derives the functional, technical and non-functional requirements in detail to prepare the RFP of a specific system build project |
| 기관 중장기 정보화 계획 (institutional mid- to long-term informatization plan) | A plan that derives the informatization vision, strategy and implementation tasks of the whole institution |
| 운영 (operation) | Activities needed to keep a delivered system running normally (monitoring, user support and the like) |
| 유지관리 (maintenance) | Changing, adding to and supplementing the functions of a completed system, and repairing defects found after the warranty repair period |
| 하자보수 (warranty repair) | The contractor's correction of defects found during the warranty repair period |
| 전환, 이관 (cutover, migration) | Cutover moves services and data to the new system and puts it into operation; migration moves data or a system to another environment |

## Review

- Add the items below to the in-depth review (`references/review.md`)
    + (Requirement tracing) Every registered requirement matches a slide, and the IDs and names in the band and the body are the same as in the RFP
    + (Structure unit) Every requirement group has a headline with a conclusion and a table or diagram of the implementation, and every operation task has a method and a service level
    + (Promises that can be checked) Every level statement has a figure, a measurement method and a time of checking
    + (Consistency of composition) The target system structure, technology configuration, implementation per requirement, summary table, schedule, deliverables and staffing agree across slides
    + (Reading by non-specialists) For every section, the headline of the first slide alone explains the change for the work and the users
    + (Source of facts) Product names, certifications, track records, and the qualifications and careers of staff are the same as the facts in the user's material
- The completion report states the project type, the list of what the skill set provisionally, and the institutional information and thresholds that could not be checked

## Common failures

- (ID only) Referring to a requirement in the body by its number alone
    + Write the ID and the name together
- (Lookup table only) A requirement appears only in the lookup table and not in `rfpTasks` of an implementation slide
    + Write the ID in `rfpTasks` of the slide that describes the requirement
- (Invented abbreviations) Writing requirement category abbreviations and numbers that are not in the RFP
    + Register the notation of the RFP as it is
- (Mixed structure units) Using the Module and Task notation in a system build deck, or mixing what is built and the execution phases on one slide
    + Separate them into implementation slides per requirement group and a summary table slide per phase
- (Restating the requirement) The implementation repeats the sentence of the requirement or ends with a declaration of fulfillment
    + Specify the components, the processing procedure and the applied technology
- (Obligations as strategy) Presenting the standard framework, security compliance or methodology application as the strategy
    + Rewrite it as measures fitted to the difficulties of the project
- (Level promises without grounds) Writing availability, response time or handling deadlines without the means of achievement and the measurement method
    + Present the figure, the means of achievement and the measurement method together
- (Mixed terms) Using operation, maintenance and warranty repair in the same meaning
    + Apply the term distinctions in the Writing criteria section
- (Fixed institutional figures) Using the amount thresholds, points and indicator thresholds of this document or of past notices as current
    + Check them against the notice and the current originals
