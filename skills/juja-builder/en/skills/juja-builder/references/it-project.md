# IT Project Proposal Writing Path

- The criteria applied together with SKILL.md and methods.md when writing service contract proposals for IT projects
- (Targets) Proposals for informatization planning (informatization strategy plans, information system master plans, institutional mid- to long-term informatization plans, the client's own IT planning, and so on), system build (system integration, software development, enhancement, rebuild, and so on), and operation and maintenance projects
- (Applied by analogy) Other IT projects such as system operating environment builds, data builds, information security consulting, audit (정보시스템 감리), and outsourced project management (PMO) apply the criteria of the project type whose final results are closest in nature
- (Output type) The proposal type. Create the workspace with `init workspace --kind proposal`. Apply SKILL.md as it is for the procedure, design files, checks, and typesetting
- (Boundary) A draft of the result document of informatization planning is the pre-diagnosis report type. An application document for a system development project announced under an R&D budget is the R&D plan type
- (General-purpose) IT project proposals outside the Korean public system, such as private-sector procurement, overseas procurement, and internal investment review, also apply the criteria of the General-Purpose Use section
- (Grounds of composition) The composition by project type derives from the general principles of strategy development, the system life cycle, and service management. The tables of contents, evaluation items, and terms of the Korean public system are institutionalized cases of the same principles
- (Handling revisions) The amount criteria, points, competent ministries, and guide edition numbers of the system are revised often. This document holds the structure and judgment criteria, and figures subject to revision are handled through a check at the time of writing

## Scope of SKILL.md

| Category | SKILL.md sections and items |
|---|---|
| Supplemented by this document | Additional items of the kickoff questions, the requirement specifications and attached forms in RFP Dissection, the registration category of the key wording dictionary, the registration criteria for technical terms in the tone and vocabulary check, additional items of In-Depth Review, the final report |
| Replaced by project type | Module Frameworks by Engagement Type, Module Overview Table, Task Description Standard, Committees |
| Applied as is | All sections and items outside the two categories above |

- (Application by type) Informatization planning and requirements definition apply the relevant sections of SKILL.md and the Informatization Planning Type section of methods.md as they are. System build and operation and maintenance apply the units of work and content models of this document in place of the relevant sections
- (Reference range of methods.md) System build and operation and maintenance read the opening of methods.md at step 2. The Common Standards and the sections by type apply to projects described with Modules and Tasks
- Apply the norms of SKILL.md with the words replaced by the correspondence in the table below. The notation of the RFP takes priority over the table below

| Word in SKILL.md | Target in IT project proposals |
|---|---|
| Client (발주처) | Ordering agency (발주기관). For a project whose contract is entrusted to a procurement agency, the demand agency (수요기관). The manuscripts use the agency's real name |
| Engagement (과업) | Project (사업) or engagement (과업). Where self-reference is needed, the real project name |
| Requirement item (요구항목) | Requirement (요구사항). The unit is the requirement ID |
| Evaluator (심사위원) | Proposal evaluator (제안서 평가위원) |
| Principal investigator and participating staff | Project manager (사업관리자, PM) and assigned staff (투입 인력). Titles follow the RFP notation |
| Final results (결과물) | For informatization planning, the plan. For requirements definition, the requirements specification (요건 기술서) and the draft RFP (제안요청서(안)). For system build, the built system and work products. For operation and maintenance, the operation service and performance reports |
| Module and Task | Units of work by project type (Units of Work by Project Type section) |
| Advisory committee, working council | Committees and check procedures the RFP designates, such as the project steering council, consultations on task changes, and checks by audit and outsourced project management agencies |

## Nature of the Document

- An IT project proposal is a document for selecting the performing organization and also the reference document for contract execution
    + The proposed implementation plans, schedule, and work products are reflected after the contract in the project execution plan (사업수행계획서) and the statement of work (과업내용서)
    + Inspection and audit compare the proposed content with the work products, so set the proposed content within the range that can be carried out
    + Present a measurement criterion and a check method together with each level expression
- The readers are the evaluators and the client's staff in charge
    + The evaluation committee may include, along with experts in the field, members outside the technical specialty such as staff of the ordering agency
    + Evaluators check the answer to each evaluation item within a fixed review time. Some projects are evaluated in writing only, without a presentation, so the manuscripts must be understood without separate explanation
    + The wording of evaluation criteria usually confirms the concreteness, feasibility, and applicability of the plans. The center of the description is the implementation plans, their grounds, and the check methods
- Writing principles
    + (Answer to the evaluation item) Chapters and sections follow the evaluation table and writing guide of the announcement, and the first □ of a section and the ❍ below it state the answer to the evaluation item concerned
    + (Work changes first) At the head of a section, state the changes in work and for users in plain sentences, and place technical details below them
    + (Requirement tracing) Set the place where every requirement is described and present those places in the requirement lookup table
    + (Promises that can be checked) State the levels of performance, availability, schedule, and quality with figures, measurement methods, and check timing
    + (Definite expressions) State the proposed content with definite endings (수행, 구축, 제공, and so on). Some writing instructions treat expressions of possibility or review (가능함, 고려함, 검토 예정, and so on) as inability to perform, so replace those expressions with the content and timing of performance
    + (Proposer's choices) For the proposer's decisions such as products, technology composition, adjustment of the methodology, and assigned staff, state the grounds of the choice from the client's circumstances
- The output of this skill is a document-style proposal (hwpx, docx)
    + For an announcement that requires a landscape slide format, inform the user of that fact in the kickoff questions and confirm the scope of document-style writing
    + The slide titles and key sentences of a slide-style proposal correspond to □ headings, and the slide body corresponds to ❍ and tables
    + For target system diagrams, process flow diagrams, and screen examples, use figures the user provides first (Reusing Source Images section of SKILL.md)
    + Where no user-provided figure exists, express the content with a diagram-like table (layer composition table, process table, screen composition table, and so on) and list the places that need a figure in the final report

## Reference Materials

- In the first reply after judging an engagement to be an IT project, show the notice below once, word for word. In the first reply of a new workspace, place it after the SKILL.md usage notice, and leave it out in a job whose request wording settles general-purpose use

> **Notice on Writing IT Project Proposals**
> - The information on IT project systems in this skill is as of the time of writing and may differ from the current laws, public notices, guides, and announcements
> - The evaluation items and points, the amount criteria of eligibility, the classification and numbering of requirements, and the service level indicators and target values follow the notation of the announcement and the RFP
> - When the submitted materials and the content of this skill differ, the submitted materials are the standard
> - The proposed products and technology composition, assigned staff, schedule, service level targets, and price are matters the proposer settles
> - The content the skill sets provisionally is listed in the approval request at the composition settlement step and in the final report, so check it with the responsible department of the proposer before submission

- Priority of reference materials
    1. Criteria and figures the user specified
    2. The announcement text, the RFP, the attached forms, and the writing guide
    3. Laws, public notices, and guides the user submitted
    4. Current source texts read directly, in a job where web search is allowed
    5. This document
- Citations of normative clauses apply the clause comparison rule of the RFP Dissection section of SKILL.md as it is
- Refer to competent ministries by function (the budget authority, the ministry in charge of the contract system, and so on). When the manuscripts need an agency name, check and enter the current name at the time of writing
- The table below lists the system documents that bear on the composition of the proposal and the items to check. Document names are as of December 2026, so check for revisions and renaming at the time of writing

| System document | What it sets in the proposal | Items to check at the time of writing |
|---|---|---|
| Announcement text, RFP, attached forms | Table of contents, evaluation items and points, requirements, submission forms and format | All |
| 「소프트웨어 기술성 평가기준 지침」 (Guideline on Software Technical Evaluation Criteria) | Basic composition of the evaluation areas and evaluation items of the technical proposal | Point limits, bonus points, differential scores |
| Detailed proposal evaluation criteria of the procurement agency | Qualitative evaluation tables by project type, evaluation committee, presentation, and submission format such as the lookup table | Amount brackets, number of members, review time |
| 「소프트웨어사업 계약 및 관리감독에 관한 지침」 (Guideline on Contracts and Management Supervision of Software Projects) | Classification and specification items of requirements, task review and task changes, subcontracting plans | Amount criteria, forms |
| 「행정기관 및 공공기관 정보시스템 구축·운영 지침」 (Guideline on Building and Operating Information Systems of Administrative and Public Agencies) | Technology application plan table, standard framework, secure development, definitions of operation and maintenance, standard work products | Forms, guides applied by analogy |
| 「행정기관 및 공공기관 정보시스템 안정성 고시」 (Public Notice on the Stability of Information Systems of Administrative and Public Agencies) | Information system grades, indicators and evaluation of the service level agreement | Indicator list, target values |
| 「ISP·ISMP 수립 공통가이드」 (Common Guide for Developing ISP and ISMP) | Targets and exclusions, basic composition, review criteria for final work products | Amount criteria, competent ministry, edition number |
| 「SW사업 대가산정 가이드」 (SW Project Cost Estimation Guide) | Calculation methods for development costs, operation and maintenance costs, and consulting costs | Unit prices, rates, edition number |
| 「정보시스템 감리기준」 (Information System Audit Standards) and outsourced project management rules | Audit stages, corrective actions, task content comparison table | Target amounts |
| 「(계약예규) 용역계약일반조건」 (General Conditions of Service Contracts, a contract regulation) | Definitions and responsibilities of inspection and acceptance and of warranty repair | Warranty repair period, guarantee deposit rate |
| Security and cloud standards | Security review, information grade classification, cloud security certification, privacy impact assessment | Grade names, control items |

- Check other standards the RFP cites in the same way. Record the names of the materials checked, the articles, the enforcement dates, and the check method (submitted by the user, read directly) in the writing rules row of basic project conditions in 00_제안전략서.md
- Compose web search queries from the names of systems and documents. Leave out the user's information such as project names, agency names, and personal names

## Units of Work by Project Type

- Judge the project type by the nature of the final results. A unit of work is the unit by which the manuscripts divide and describe the work performed
- Confirm the judgment with the user in the kickoff questions. When the announcement uses the procurement agency's evaluation table by project type, use that type as the first ground of judgment

| Project type | Identification signals | Final results | Unit of description | Unit of procedure |
|---|---|---|---|---|
| Informatization planning | 정보화전략계획(ISP), 중장기 정보화 계획, 정보화 마스터플랜, 데이터와 AI 도입 방안, 디지털 전환 계획 (informatization strategy plan, mid- to long-term informatization plan, informatization master plan, data and AI adoption plan, digital transformation plan), etc. | Plan, target model, transition plan | Module and Task | Order of Modules |
| Requirements definition | 정보시스템 마스터플랜(ISMP), 구축 사업의 요건 정의, 제안요청서 작성 지원 (information system master plan, requirements definition for a build project, support for writing an RFP), and other procurement preparation engagements | Requirements specification, build project plan, draft RFP | Module and Task | Order of Modules |
| System build | 시스템 구축, 소프트웨어 개발, 고도화, 재구축, 기능 개선, 시스템 통합 (system build, software development, enhancement, rebuild, functional improvement, system integration), etc. | A system in operation and work products | Build target (decomposed in the order of system, unit task, requirement) | Phase, activity, task (작업), work product |
| Operation and maintenance | 정보시스템 운영, 유지관리, 위탁 운영, 통합 유지관리, 서비스 데스크 운영 (information system operation, maintenance, outsourced operation, integrated maintenance, service desk operation), etc. | Operation service and service levels | Service area and operation task (including the service level or check criterion per task) | Spans of takeover, stable operation, and handover at the end |

- Informatization planning and requirements definition are the informatization planning type of the table in the Module Frameworks by Engagement Type section of SKILL.md. The module framework is in the Informatization Planning Type section of methods.md
    + RFPs for informatization planning and requirements definition customarily present the engagement as consulting requirements (an example ID is CSR-001)
    + The consulting requirement divisions of the RFP (current state analysis, target model development, transition plan development, and so on) correspond to Modules, and one consulting requirement corresponds to one or more Tasks. A Task writes the requirements concerned under the (요구사항) label (the criteria are in the requirement label item of the Content Models by Project Type section)
    + For an RFP that presents consulting requirements, place a requirement lookup table. Apply the requirement lookup table item of the Content Models by Project Type section to its place and composition
    + Describe classifications outside the consulting requirements (project management, project support, security, quality, constraints, and so on) in the relevant management and support sections, and mark their places in the lookup table
- The unit of work is decided by the nature of the final results, whether or not requirement IDs exist
    + A project whose final results are plans and requirements is described with Modules and Tasks even when it has IDs
    + A project whose final results are a system in operation or built data is described with the requirement implementation unit (System Build subsection of the Content Models by Project Type section) even when it has no IDs
- The unit of description and the unit of procedure of system build are different divisions, so describe each of them
    + The build target divides the build content. In the sections per requirement classification, describe the implementation plan for each requirement group
    + Phases and activities divide the build method. Present them in the overview table and schedule chart of the methodology section
- The unit of description of operation and maintenance is the service area and the operation tasks within it. For service areas, use the RFP's operation targets or work divisions (application software, infrastructure equipment and software, service desk, security, and so on) as they are
- 02_모듈총괄표.md is the step 2 design file that holds the overview table of the units of work for every project type. Compose the headers by project type and insert the table once into the manuscripts with the line `(삽입: 모듈총괄표)`

| Project type | Caption and headers of the overview table | Insertion place |
|---|---|---|
| Informatization planning, requirements definition | The composition of the Module Overview Table section of SKILL.md (Module, Task, 수행내용 (work content), 산출물 (work products)) | Start of the execution plan |
| System build | `<표> 단계별 수행 활동과 산출물` (activities and work products per phase). 단계 (phase), 활동 (activity), 주요 작업 (main tasks), 산출물 (work products) | Methodology section |
| Operation and maintenance | `<표> 서비스 영역별 운영 업무와 서비스 수준` (operation tasks and service levels per service area). 서비스 영역 (service area), 운영 업무 (operation task), 수행 내용 (work content), 서비스 수준 또는 확인 기준 (service level or check criterion) | Start of the operation plan |

- Write a ※ note that belongs below the overview table after the `(삽입: 모듈총괄표)` line in the manuscripts. build inserts 02_모듈총괄표.md from the caption to the last row of the table

- The manuscripts of system build and operation and maintenance are described with chapter, section, and subsection headings and the □ level. Module and Task bands are used in the manuscripts of informatization planning and requirements definition
    + The first digit of a manuscript file name is 3 for original sections and 4 and 6 for common sections (Chapter Structure section of SKILL.md). 5, the target of `check density`, is used for informatization planning and requirements definition, which are described with Modules and Tasks
    + The manuscripts of system build and operation and maintenance write the units of work with the words of their type, such as phase, activity, and service area. Module is the same word as 모듈, the software component unit, and confuses readers, so use it only in the manuscripts of informatization planning and requirements definition
    + Write the lowest unit of the methodology as 작업 (task). When the RFP writes Task, use the RFP notation
- Judge engagements related to AI adoption and transformation (AX) as an existing project type by the nature of the final results
    + Developing a strategy and adoption plan is informatization planning. Business process redesign (PI, BPR) is organized by the criteria of the Problem-Solving Type section of methods.md (an engagement whose improvement target is a business process), or as current state analysis and target business design of informatization planning
    + For knowledge graph and ontology engagements, decide the unit of work by the nature of the final results. An engagement whose final results are plans and design drafts (research service contracts and so on) inherits the RFP task items as Modules (the inheritance criterion is the survey-centered engagements in the Problem-Solving Type section of methods.md). An engagement that presents the requirements of the data to be built with IDs applies the requirement implementation unit of system build
    + Whatever the procurement format, the design content of a knowledge graph and ontology engagement specifies the range of questions the knowledge model will answer, the standard vocabularies to reuse, the composition of the specification, the inference rules and validation rules, and the targets and success criteria of the pilot application
    + For an engagement that carries out understanding the field problem, designing the knowledge model and the AI application, pilot application, and designing operation tasks in one service contract (the FDE approach and so on), check the nature of the final results first. If plans, design drafts, and pilot application results are the final results, inherit the RFP task items as Modules. For other final results, judge the type by the engagement type judgment in the Procedure section of SKILL.md
    + For the level of the final results, use the notation of the RFP task content. Even when the contract name says build, if the final results in the task content are a conceptual design, basic design, composition (draft), first draft, or proof of concept, write the final results in the manuscripts with the same words. Describe the scope the proposer adds to that level separately as an additional proposal
    + An engagement classified as a type outside IT projects also applies the Industry Abbreviations subsection of the Terminology Norms section and the Vocabulary Criteria section when it covers the design and build of systems, data, and AI technology. The manuscripts of a study on a development plan also use technical terms whose letters match the flagged vocabulary of `check tone`, such as 데이터 매핑 (data mapping) and 수집 파이프라인 (collection pipeline)
- For a composite project, set the type with the larger share of content as the base type and apply the units of work of the relevant type to the rest. Confirm the composition with the user at the step 2 approval
    + A build project that presents even planning, advisory, and commercialization content with requirement IDs is described entirely with the requirement implementation unit, and the performance-type label set (System Build subsection) applies to those requirements
    + A project that includes operation after the build applies the units of system build to the build content and the units of operation and maintenance to the operation content. 02_모듈총괄표.md holds the overview table of the base type, and the overview tables of the other types are written directly as tables in the manuscripts of their sections (the insertion line appears once in all the manuscripts)
    + A project that requires both plan development and a proof of concept (PoC) is described entirely with Modules and Tasks. Organize the proof of concept as a Task and specify the target work of the verification, the success criteria, the evaluation method, and where the results will be used
    + Organize a proof of concept that runs in parallel over several stages as a separate Module, and state the Tasks that reflect its results (target model design, sizing, and so on)
    + For a project whose RFP requires a pilot build together with requirement specifications, describe the pilot build content with the requirement implementation unit
    + For a project that requires informatization planning and requirements definition together (developing an ISP and an ISMP at once, and so on), organize the consulting requirement divisions of the RFP as Modules and organize the content of the Requirements Definition Framework of methods.md (requirements analysis, requirements specification, build project implementation plan) as Tasks of the relevant Modules. Present requirements definition work products outside the scope the RFP requires separately as an additional proposal
- The table below maps the principles of each project type to the expressions of the system. The names of principles, standards, and methodologies are design language, and the manuscripts write only the names in the RFP

| Project type | Principle | Expressions of the system and practice |
|---|---|---|
| Informatization planning | Strategy development. The order of environment, current state, direction, target model, and transition. Alignment of management goals and informatization goals | 환경분석, 현황분석, 정보화 비전 및 전략 수립, 목표모델 설계, 통합 이행계획 수립 (environment analysis, current state analysis, informatization vision and strategy development, target model design, integrated implementation plan development) |
| Requirements definition | Requirements definition and acquisition planning. The order of scope, current state, requirements, structure, and procurement preparation | 방향성 수립, 업무 및 정보기술 요건 분석, 정보시스템 구조 및 요건 정의, 구축사업 이행방안 수립 (direction setting, business and IT requirements analysis, information system structure and requirements definition, build project implementation plan development) |
| System build | System life cycle and project management. The order of requirements, design, implementation, integration, verification, and transition. Requirement tracing | Evaluation areas such as 전략 및 방법론, 기술 및 기능, 성능 및 품질, 프로젝트 관리, 프로젝트 지원 (strategy and methodology, technology and functions, performance and quality, project management, project support) |
| Operation and maintenance | Service management. Service scope, service levels, handling of incidents and changes, continual improvement. Types of maintenance (corrective, preventive, adaptive, perfective) | Evaluation items such as 운영, 예방 및 점검, 장애대응 및 복구, 기능개선, 서비스수준관리, 인수인계 (operation, prevention and inspection, incident response and recovery, functional improvement, service level management, handover) |

## Terminology Norms

- The system and the industry of IT projects distinguish the terms below. Use them with the same meaning in the manuscripts, design files, and chat replies
- The original notation of the announcement and the RFP takes priority over the table below. When materials write the same object differently, unify on the RFP notation and record it in the key wording dictionary

| Term | Meaning and usage criteria |
|---|---|
| 정보화전략계획(ISP) (informatization strategy plan) | A plan that develops a target model and transition plan before an information system is built. Suited to new projects with a low understanding of the system to be built |
| 정보시스템 마스터플랜(ISMP) (information system master plan) | A plan that derives functional, technical, and non-functional requirements in detail to prepare the RFP of a specific system build project. Suited to projects with a high understanding of the system to be built |
| 기관 중장기 정보화 계획 (institutional mid- to long-term informatization plan) | A plan that derives the informatization vision, strategy, and implementation initiatives of the whole institution. Distinguished from ISP and ISMP, which ground the budget request for building individual systems |
| 구축, 개발 (build, development) | Build is the whole work of composing equipment, software, and data to bring a system into operation. Development is the making of application software within it. The system gives these words no separate definition, so check the scope in which the RFP uses them |
| 고도화, 재구축, 기능 개선 (enhancement, rebuild, functional improvement) | Divisions of projects that target a system in operation. As the name of a project type, use the RFP notation as it is. Replace predicate usage ("역량 고도화" and so on) with a description of the object of change and the level after the change |
| 운영 (operation) | Activities needed for the normal running of a delivered system. Operation planning and management, monitoring, testing, user support, and so on |
| 유지관리 (maintenance) | Improvement activities such as changing, adding, and supplementing functions of a completed system, and repair of defects found after the warranty repair period. 유지보수 is a general name. The manuscripts use the RFP notation, and when the RFP mixes the two notations, unify on the notation of the project name |
| 하자보수 (warranty repair) | The work in which the contractor fixes defects of software and information systems found during the warranty repair period. Describe its target, scope, and period separately from maintenance, and check the period and scope in the RFP and the contract conditions |
| 요구사항 (requirement) | A requirement the RFP presents with an ID. The basic classification is system equipment composition, functions, performance, interfaces, data, testing, security, quality, constraints, project management, and project support. RFPs for informatization planning and requirements definition present the work to perform as consulting requirements |
| 요구사항 고유번호 (requirement ID) | The identifying notation of one requirement. A combination of a classification abbreviation and a serial number is customary, and abbreviations differ by agency, so use the RFP notation as it is |
| 요구사항군 (requirement group) | A set of requirement IDs that belong to the same function or target. The unit of description of system build manuscripts |
| 요구사항 조견표, 대비표 (requirement lookup table, comparison table) | A lookup table presents where requirements or evaluation items are placed in the proposal. A comparison table compares at the execution stage whether the task content is reflected, against the work products |
| 산출물 (work products) | Documents and software submitted under the contract. The kinds and submission timing of work products per phase are presented in the methodology section |
| 검사, 인수 (inspection, acceptance) | Inspection is the ordering agency's procedure for confirming contract execution. Acceptance is the transfer of the inspected system and work products to the ordering agency |
| 인수인계 (handover) | The work of transferring operation tasks and knowledge between the preceding and following contractors or the ordering agency's operation organization. Applies at the start and end of an operation and maintenance project and at the end of a build project |
| 전환, 이관 (transition, migration) | Transition is the work of moving services and data to a new system and running them. Migration is moving data or a system to another environment. Write the target (data, system, work) together |
| 시험 운영, 안정화 (trial operation, stabilization) | Trial operation is testing performed in the operating environment before going live. Stabilization is the period and activities of reducing defects right after going live to reach normal operation |
| 서비스수준협약(SLA) (service level agreement) | An agreement that sets the operation targets, the measurement and evaluation of service levels, and the actions taken when levels are not met. State the formula, target, and measurement cycle for each indicator |
| 감리, 사업관리 위탁(PMO) (audit, outsourced project management) | Audit is the system in which a third party checks the work products of each stage and the task execution of a project. Outsourced project management is the system in which the ordering agency entrusts its management work to a specialized agency. The contractor responds to the checks and carries out corrective actions |
| 기능점수, 투입공수 (function points, labor input) | Function points are the unit for measuring the functional size of software. Labor input is the size calculated by the period of staff input. The scope of staff description the RFP requires differs by cost estimation method |
| 목표모델, 이행계획, 이행과제 (target model, transition plan, implementation initiatives) | Terms for the composition of informatization planning final results. The manuscripts use the notation of the RFP and the guide, and To-Be, 로드맵, and so on are used when the RFP uses them |
| 발주기관, 수요기관, 주관기관, 사업자 (ordering agency, demand agency, lead agency, contractor) | Titles of the contract parties. The manuscripts use real agency names, and the proposer's self-reference applies the Reader-Perspective Writing section of SKILL.md |

- The words of the system and the words of strategy theory mostly correspond with the same meaning. When the user uses words of theory (비전 체계, 전략과제, 실행과제, and so on), convert them to the notation of the RFP and the guide (정보화 비전, 개선과제, 이행과제, and so on) and record them in the dictionary

### Industry Abbreviations

- Documents and meetings of IT projects use English abbreviations for roles, architecture domains, and procedures without explanation. Readers who meet them for the first time find it hard to grasp the content even when an abbreviation has a simple meaning
- Apply the explanation of abbreviations by the same criteria to the manuscripts and chat replies
    + (Manuscripts) Write the Korean name first and add the abbreviation in parentheses (for example "응용 아키텍처(AA) 담당"). In tables where abbreviations run on, such as the project organization chart and staff tables, add the explanations with ※ below the table
    + (Sections with many abbreviations) In a section where several abbreviations run on, such as the sections on applied technology and target structure, the first ❍ of the first □ states first in Korean the work changes that the composition brings
    + (Chat replies) In the kickoff questions, approval requests, and final report, present an abbreviation used with the user for the first time together with an explanation of its meaning. Leave out the explanation for an abbreviation the user used first
    + (Evaluators' everyday abbreviations) The criteria for omitting the explanation of abbreviations readers use at work, such as RFP and PM, are in the Sentence Discipline section of SKILL.md
- For an abbreviation with two or more meanings, confirm the meaning from the RFP's definition and the context, and ask the user about unconfirmed abbreviations
    + The same letters name both an architecture domain and the person in charge of it (AA, DA, TA, and so on)
    + Some letters stand for different words depending on the agency or company (BA, SA, and so on)
- The table below gives the common explanations of frequently used abbreviations. When the RFP defines the meaning of an abbreviation, that definition takes priority, and abbreviations outside the table are handled by the same criteria

| Abbreviation | Common explanation | Points to check |
|---|---|---|
| PM, PL | 사업관리자 (project manager), 분야별 책임자 (project leader or part leader) | The scope of the role follows the RFP's requirements for the project organization |
| PMO | 사업관리 조직 (project management office). In public projects, the outsourced project management agency | Whether it refers to the proposer's organization or to the outsourced agency |
| QA | 품질 보증 (quality assurance) and the person in charge of it | |
| EA | 전사 아키텍처 (enterprise architecture). The system that organizes the composition of an organization's business, data, applications, and technology | |
| BA | 업무 아키텍처 (business architecture) and the person in charge of it | Also used as the abbreviation of 업무 분석 담당 (business analyst) |
| AA | 응용 아키텍처 (application architecture) and the person in charge of it. The structure of application software | |
| DA | 데이터 아키텍처 (data architecture) and the person in charge of it. The structure and standards of data | |
| TA | 기술 아키텍처 (technical architecture) and the person in charge of it. The composition of equipment, infrastructure software, and networks | |
| SA | 보안 아키텍처 (security architecture) or 소프트웨어 구조 담당 (software architect, solution architect) | It has several meanings, so check with the RFP and the context |
| DBA | 데이터베이스 관리자 (database administrator) | |
| UI, UX | 사용자 화면 (user interface), 사용자 경험 (user experience) | |
| BMT, PoC | 성능 비교 시험 (benchmark test), 개념 검증 (proof of concept) | |
| FP, M/M | 기능점수 (function point), 인월 (person-month). Units of size and input | |
| SR, CR | 서비스 요청 (service request), 변경 요청 (change request). Intake units of operation work | The notation differs by agency |

## Additional Rules by Step

- Reflect the items below in the kickoff questions and ask them all at once. The rules for presenting the choices of choice items are in the Chat Replies section of SKILL.md
    + (Project type) In the judged engagement type item of the kickoff questions of SKILL.md, present the judged project type (informatization planning, requirements definition, system build, operation and maintenance, composite) together with its grounds for confirmation
    + (Scope of application) Korean public procurement (default) or general-purpose use (private-sector procurement, overseas procurement, and so on)
    + (Input materials) Whether detailed requirements, the evaluation table and writing guide, attached forms (technology application plan table, subcontracting plan, staff forms, and so on), current system materials (composition diagram, function list, operation status), work products of preceding plans, service level records, and so on are available
    + (Proposal composition) Proposed products and technology composition (commercial software, equipment, cloud services), the methodology applied, and the composition of joint bidding and subcontracting. For undecided items, present a draft at the composition settlement step for confirmation
    + (Key staff) Ask the principal investigator candidates and participating staff candidates item of SKILL.md as candidates for the project manager and the key staff the RFP requires
    + (Committees) Ask the advisory committee item of SKILL.md for a project whose RFP requires an advisory body or council
    + (Figure materials) Whether target system diagrams, process flow diagrams, screen examples, implementation structure diagrams, and so on are available
    + (Delivery format) In the delivery format item of SKILL.md, also ask whether a format outside the document style, such as landscape slides, is required, and the scope of work
    + (Service levels) Ask for an operation and maintenance project. Whether proposed indicators, target levels, and measurement methods are available
- Apply the fields of 00_제안전략서.md as follows
    + (Underlying needs) Materials on the procurement circumstances are failures and complaints about the current system, findings of audits and evaluations, enforcement dates of laws and systems, timing of budget reflection, the implementation stage of preceding plans, results of the previous project, and so on
    + (Responding module) For system build, enter the section ID and the requirement group. For operation and maintenance, enter the section ID and the service area
    + (Competitive landscape) Compose competitor types that meet the eligibility requirements from large system integration contractors, mid-sized and specialized contractors, product vendors, current operation contractors, consulting firms, and so on. The eligibility check is in the Proposal Strategy section of SKILL.md
    + (Implementation strategy derivation) Examples for the engagement characteristics column are transition during operation, the number of linked agencies, the quality of data to migrate, a fixed law enforcement date, the security regime, and the size of user groups. Applying the standard framework, complying with security standards, applying the methodology and the procedure of the guide, and responding to audits are duties of every bidder, so enter them in the engagement characteristics column
    + (Staff candidate pool) Replace role names with the RFP notation (사업관리자, 분야별 책임자, and so on). Compose the candidates from staff who meet the affiliation requirements of the RFP (period of employment, the criterion for being treated as subcontracting, and so on)
    + (Key wording dictionary) Add a registration category column to the table as the fourth column (Vocabulary Criteria section)
- Additional rules for step 1
    + (Number column) In the number column of 01_요구항목표.md, enter the requirement ID in its original notation. Use the classification names, abbreviations, and numbers as the RFP writes them, and for an RFP that writes only classification names and numbers without abbreviations, keep that notation
    + (Parent item column) Enter the requirement classification and the requirement name as a path (for example "기능 요구사항 > 통합 회원 관리")
    + (Splitting rows by detail) For a requirement whose details hold several items, give a serial number after the ID and split the rows by item (for example SFR-001-1, SFR-001-2). Split the items that require different implementations or different activities. Enter a requirement with one detail, a requirement whose details are a list of targets (a function list, an equipment list, and so on), and a requirement whose details list the conditions and criteria of one activity as one row under its ID as it is. Include the lines below an item in the row of that item. Check the placement per detail item with `check rfp`
    + (Items without numbers) For a build project that presents task items without IDs, enter numbers by the serial numbering of the empty requirement items table (R1, R2, and so on) and compose requirement groups by task item. For items without numbers in an RFP that has requirement specifications, such as the project scope, transfer in the same way only the content absent from the requirements
    + (Scope of identifiers) Serial numbers and R numbers are row identifiers of the design file. The manuscripts write the RFP's requirement IDs or task item names
    + (Notation mismatch) When the numbers or names differ between the summary list and the detailed specifications of the requirements, use the notation of the detailed specifications and confirm the mismatched items with the user. Enter a requirement that appears only in the summary list as one row with the number and name of the list and confirm it together
    + (Placement sections) For requirement classifications that have no section in the designated table of contents (planning, commercialization, equipment, certification, and so on), first set the placement section per classification and enter it in the placement section column. The placement criterion is the evaluation item of the requirement, and the placement is marked in the requirement lookup table
    + (Writing guide) For an announcement that has a detailed writing guide per evaluation item, transfer the instruction sentences (the content to present per section) into 01_요구항목표.md as rows and enter row identifiers (W1, W2, and so on) in the number column. Record writing rules such as volume and format in basic project conditions according to the RFP Dissection section of SKILL.md
    + (Scoring table) 01_배점표.md transfers the evaluation table of the announcement verbatim. Enter the evaluation areas in the evaluation item column and the evaluation items in the detailed evaluation item column, and settle the correspondence between evaluation items and requirement classifications in the deciding section column
    + (Attached forms) Record the list of attached forms and the submission format (lookup table, separation of quantitative and qualitative proposals, volume limits, and so on) in the writing rules row of basic project conditions in 00_제안전략서.md. Write the forms within the scope the user requests
    + (Anonymous writing) For an announcement that requires the evaluation copy of the proposal to leave out information that identifies the company, record that requirement in the writing rules row and use the notation the RFP designates for the proposer in the manuscripts
- Additional rules for step 2 (system build, operation and maintenance)
    + (Manuscript file names) For a project with more original sections than the default file names cover, use the sequence prefix of the Chapter Structure section of SKILL.md. The first digit after the sequence prefix sets the check type, so give an original section without a default number a number that starts with 3 (for example 20-35_기능요구사항.md)
    + (Common part templates) When the designated table of contents has sections that match the proposer's general status, the project organization, and the management area, use the templates (41, 61, 62) as the manuscripts of those sections. Delete templates without a matching section and templates of sections rewritten as original after user confirmation at the step 2 approval. Replace the research service words in the templates in use (연구책임자, Module, 자문위원회, and so on) by the word correspondence table of the Scope of SKILL.md section
    + (Sections without points) For sections that are in the designated table of contents and carry no points (general status, lookup table, abbreviation table, and so on), add rows to 02_섹션대장.md after running `ledger`. The added rows are kept when `ledger` runs again
    + (Storyline execution part) The rows of the execution part table of 02_스토리라인.md are sections and requirement groups (subsections) for system build, and service areas and operation tasks for operation and maintenance. Replace the Module and Task headers of the table with those words, and in the one line enter the conclusion of the implementation plan or operation method and the work change
    + (Self-check correspondence) In the self-check of the Storyline Finalization section of SKILL.md, compare Module and Task names by comparing subsection headings with 02_섹션대장.md and 01_요구항목표.md. For a project whose designated table of contents has no Features and Strengths section, check that each differentiation point has an implementation strategy judgment statement or a requirement group line in the execution part table
    + (Lists attached to the approval request) Attach as lists to the approval request the term list by registration category and the list of content the skill set provisionally (including the draft technology composition). The number of items for confirmation in the Storyline Finalization section of SKILL.md applies to questions that need the user's judgment

## Content Models by Project Type

- Use the names, order, and numbers of chapters and sections from the designated table of contents and evaluation table of the announcement as they are (Chapter Structure section of SKILL.md). The composition below is the default for projects without a designation and for general-purpose use
- Sections that fit the content models of the Chapter Structure section of SKILL.md (background, proposal scope, features and strengths, implementation strategy) apply those models, and the other sections apply the content models below
- Classify a section of management or support character with 5 or more attributed points as original so that it meets the volume units (Chapter Structure section of SKILL.md)
- (Requirement lookup table) Place it in a project that presents requirements with IDs. Its originals are 01_요구항목표.md and 02_섹션대장.md
    + When the RFP designates the form or placement, apply that designation. For an announcement that designates one lookup table for the whole document, leave out the lookup tables per section
    + Use the announcement's notation for the name of the table (참조표, 수용 조견표, and so on). When the announcement uses the name 조견표 for another table (a summary table of evaluation items and so on), write the table of requirements under the other name the announcement gives
    + Write the page number column of a form as the place (section, subsection), and state in the final report that page numbers are to be entered in the submission copy
    + In a project without a designation, place a lookup table per section at the head of each section that describes requirements. Before the table, place one ❍ that holds the gist of the table
    + The default columns are 요구사항 고유번호 (requirement ID), 요구사항 명칭 (requirement name), 구현 방안의 요지 (gist of the implementation plan), and 수록 위치(항) (place, by subsection). In the place column, enter the corresponding Module and Task for a project described with Modules and Tasks, and the corresponding service area and operation task for operation and maintenance
    + Place a lookup table for the whole document at the designated place, and at the end of the last chapter when no place is designated
    + For a lookup table designated for a place outside the chapters (an attachment at the front of the proposal and so on), compose it as the first manuscript file without a chapter heading, with a page break line (`---`) at the end of the file, and confirm it with the user at the step 2 approval
- (Requirement notation) Write every requirement ID of the requirement items table in the body of its placement section. An entry in the lookup table is a guide added to the body entry, and an evaluator reads a section without the ID as a missing requirement
- (Name with the ID) Write a requirement ID in the manuscripts together with the requirement name (for example "SFR-001 통합 회원 관리"). Apply the same criterion to the body, labels, and table cells so that the reader sees what the number means at that place
- (Requirement label) A unit that describes requirements places the (요구사항) (requirements) label as its first ❍ and enters the IDs and names concerned
    + The units are a Task, the □ of a requirement group, the □ of an operation task, and the □ of a management or support section. In a Task, place it above (목적)
    + For example "(요구사항) CSR-003 정보화 환경 분석, CSR-004 업무 현황 분석"
    + Write the label as (요구사항). `check tone` flags a notation that joins 대응 after 요구사항 as an RFP response declaration
    + When several requirements make the label line long, enter them one per hyphen line under the (요구사항) ❍, and present four or more as a requirement list table (ID, name). On the label line of a □ that uses the list table, enter the name of the requirement bundle
    + For a task item without a number, enter the RFP's task item name in the label, and for an item presented as a sentence enter its title or core noun phrase. Row identifiers (R1, W1, and so on) are used only in the design files
    + Summarize the required content below the label as noun phrases that use the words of the original text
    + In a □ of the management and support sections, compose the ❍ after (요구사항) as (수행 방법) (method of performance) and (산출물) (work products). Operation and maintenance uses the label set of operation tasks, and a section written from a common part template keeps the composition of the template
- (Methodology section) Applying the standard procedure of the system and the guide is a duty of every bidder, so describe it as an engagement characteristic. The methodology section describes how the standard procedure is adjusted to the difficulties of the project, with the grounds
    + Examples of adjustment are performing a phase earlier or in parallel, merging and splitting phases, adding verification points, and selecting work products
    + Write each □ heading in the keyword type (Style of □ Headings section of SKILL.md) with the name of the adjustment. For example, write "공공 정보화 계획 수립 절차의 적용" (application of the public informatization planning procedure) as "공간 및 전력 실측의 선행 수행" (early measurement of space and power)
    + State the effect of the adjustment in the first ❍ below the □. For example "현황 분석 전에 공간과 전력을 실측하여 목표모델 설계 기간을 확보" (measure space and power before the current state analysis to secure time for target model design)

### Informatization Planning

- The module framework, standard work product names, and the judgment of mandatory scope are in the Informatization Planning Type section of methods.md. The description of Modules and Tasks follows the Task Description Standard section of SKILL.md
- First distinguish the kind of plan in the engagement. Plans that ground the build budget request (ISP, ISMP) and the institutional mid- to long-term informatization plan use their final results for different purposes, so the level of detail of the implementation initiatives and the scope of cost calculation differ
- The final results of an ISP under the system are reviewed by the budget authority. The execution plan of the proposal presents task content designed so that the final results meet the review viewpoints below

| Review viewpoint | What the final results confirm | Example corresponding Tasks |
|---|---|---|
| Project feasibility | Problems in current work and reasons for improvement, consistency between project goals and implementation initiatives, reasons for the timing, review of duplication with similar systems | Current state analysis, derivation of improvement initiatives, survey of similar systems |
| Practicability | Delivery organization and staff, cooperation with related agencies, plans for improving laws and systems, the need for the applied technology and cases of its practical use | Stakeholder analysis, analysis of laws and systems, comparison of technology alternatives |
| Cloud-first application | Review results and required costs of the cloud application plan. Reasons for any composition outside the cloud | Target technology structure design, comparison of composition alternatives |
| Adequacy of scale | Calculation grounds of build costs per component, agreement with the total cost of the implementation initiatives, equipment capacity sizing | Functional size estimation, equipment size estimation, build cost calculation |

- For an engagement that includes build cost estimation, specify in the Task the estimation criteria (functional size, equipment capacity, sources of unit prices) and the edition of the guide applied. For the scope of build costs (whether operation and maintenance costs are included, and so on), apply the definitions of the RFP and the guide
- The items and amount criteria of the review viewpoints differ by guide edition, so check them in the guide current at the time of writing
- IT planning outside mandatory scope applies the RFP's task structure and uses the review viewpoints above as a reference for the quality criteria of the final results
- For an engagement whose mandatory status could not be confirmed, apply the review viewpoints as quality criteria of the final results and report the status as unconfirmed in the final report
- The names of the review viewpoints are design language. The manuscripts reflect their content in the description of the corresponding Tasks

### Requirements Definition

- The module framework is the Requirements Definition Framework in the Informatization Planning Type section of methods.md
- The final results are used as the RFP and the budget calculation grounds of the build project. The execution plan presents the level of detail of the requirements and how traceability is secured
    + The requirements elicitation Task specifies the user groups, the survey methods (interviews, questionnaires, workshops, and so on) and scale, and the criteria for classifying and numbering requirements
    + The requirements review Task specifies the review criteria for duplicates and conflicts, the priority evaluation criteria, and the settlement procedure and its participants
    + The budget development Task specifies the procedure for estimating functional size and equipment size from the requirements and the calculation ground materials
    + Present drafts of the requirements specification and the requirements relation table as filled tables. For requirement numbers in the drafts, use the classification notation of the RFP or the guide, and when there is none, use Korean classification names and serial numbers
    + `check tone` reports the final result name 제안요청서(안) (draft RFP) as an RFP mention WARN, so register it in the key wording dictionary

### System Build

- The default chapter composition is the table below. When the evaluation table of the announcement uses other divisions (execution plan, execution basis, and so on), use the divisions of the announcement

| Chapter | Example sections | Content model applied |
|---|---|---|
| 전략 및 방법론 (strategy and methodology) | 사업 이해도, 추진전략, 적용 기술, 표준 프레임워크 적용, 개발 방법론 (project understanding, implementation strategy, applied technology, application of the standard framework, development methodology) | Background and proposal scope, implementation strategy, technology application, methodology |
| 기술 및 기능 (technology and functions) | 시스템 요구사항, 기능 요구사항, 보안 요구사항, 데이터 요구사항, 시스템 운영 요구사항 (system, functional, security, data, and system operation requirements) | Requirement implementation |
| 성능 및 품질 (performance and quality) | 성능 요구사항, 품질 요구사항, 인터페이스 요구사항, 제약사항 (performance, quality, and interface requirements, constraints) | Requirement implementation |
| 프로젝트 관리 (project management) | 관리 방법론, 일정 계획, 개발 장비, 품질 보증 (management methodology, schedule plan, development equipment, quality assurance) | Management plan |
| 프로젝트 지원 (project support) | 시험 운영, 교육 훈련, 유지관리, 하자보수 계획, 기밀 보안, 비상 대책 (trial operation, education and training, maintenance, warranty repair plan, confidentiality and security, contingency measures) | Support plan |
| 상생협력과 하도급 (mutual cooperation and subcontracting) | 상생협력, 하도급 계획 (mutual cooperation, subcontracting plan) | User-provided figures and designated forms |

- (Project understanding) Apply the content models of background and necessity and of proposal scope. The background framework is the expanded form
    + The composition is the background and purpose of the project, the project scope, the composition of the target system, and expected effects. When the writing guide requires the features and strengths of the proposal or preconditions, add those subsections
    + Present the composition of the target system with a comparison table of current and target states and a composition diagram (or a layer composition table)
    + For an announcement that requires preconditions, present the matters to consult with the client as a table and enter the proposer's preparation for each item (the precondition statement criterion of the Reader-Perspective Writing section of SKILL.md)
    + Enter quantitative figures of expected effects only when the formula and the sources of input figures are in place
- (Implementation strategy) Apply as they are the implementation strategy models of the Proposal Strategy section and the Argument Section Structure section of SKILL.md
- (Technology application) Apply to the sections on applied technology, the standard framework, and the development environment, and to technical sections with no requirements placed in them (system composition and so on)
    + For each technology component, describe the grounds of the choice (the requirement concerned, the current environment, comparison with alternatives), the application method, and application records
    + Place a technology composition table by layer and match it with the entries of attached forms such as the technology application plan table
    + For new technology, present together a comparison of alternatives with existing technology and cases of practical use
    + For the standard framework and common functions, present the scope of application, expected problems, and countermeasures as a table
- (Methodology) Apply to the sections on the development methodology and the project implementation methodology
    + Describe the grounds for choosing the methodology and the adjustments made to fit the project characteristics (merging and splitting of phases, selection of work products, iteration cycles, and so on)
    + Insert the overview table of activities and work products per phase with the line `(삽입: 모듈총괄표)`. Enter the activities, main tasks, and work products for each phase, and present the submission timing of work products in the schedule chart
    + Enter work products in the original notation of the RFP's required work products and the standard work products
- (Requirement implementation) The unit of description applied to the sections of requirement classifications whose result is a system or data (functions, performance, interfaces, data, security, quality, system equipment composition, testing, constraints, and so on). One subsection (###) is one requirement group
    + Compose requirement groups by the division the RFP's project scope or requirement specifications present. In a section without such a division, compose them by one criterion among unit task, user group, and processing target
    + Write the subsection heading with the target and the implementation action (for example "통합 인증 체계 구축"). Enter the IDs and names concerned under the (요구사항) label below the □
    + A □ heading in a subsection is written in the keyword type (Style of □ Headings section of SKILL.md). Name a detailed function, a processing procedure, a user screen, and so on (for example "통합 인증 처리 절차" (integrated authentication procedure))
    + Place one or more tables or figures for each requirement group. For functional requirements, place a process table (step, processing actor, processing content, result) as the base and add a screen composition table (area, function, result of operation) for functions with user screens. Other examples are a performance target table (indicator, target, measurement condition, measurement tool), an interface list table (target system, linked information, method, cycle), a data conversion table (target, count, conversion method, verification method), and so on
- (Label set of requirement implementation) The basic label set of the ❍ below a □ is (요구사항) (requirements) and (구현 방안) (implementation plan). Select the set per requirement group
    + (구현 방안) State in one line on the label line the conclusion of the implementation plan and the work change it brings. Describe on the lines below it the processing flow of users and work, components, processing procedures, applied technology, and links with other systems. Describe content the proposer adds to the required level separately with its grounds
    + (Current-state comparison set) For requirements that change a current system or current work (functional improvement, enhancement, rebuild, migration, and so on), compose the label set as (요구사항), (현행) (current state), and (구현 방안)
    + (현행) The current processing method and the limits users face. Compose it from the facts stated in the RFP and in user-provided materials, and place a comparison table of the current state and the improvement (category, current state, improvement)
    + Use the current-state comparison set when the materials describe the current state specifically for the work or system of that requirement group. Use the basic set for the other requirement groups
    + Describe how fulfillment is checked (the kind of test, the pass criteria, the timing) for requirements whose measurement or testing is evaluated (performance, quality, security, data conversion, the testing classification, and so on), on a hyphen line under (구현 방안) or in a table column. Describe the testing of functional requirements in the sections on testing requirements and quality assurance
    + (Performance-type label set) For requirements whose result is human activity (planning, design advisory, verification and advisory, commercialization support, and so on), replace the label set with (요구사항), (수행 방법) (method of performance), and (산출물) (work products). Under the method of performance, describe the procedure, the performing actor, and the timing of participation of the ordering agency and other contractors
- (Description criteria by requirement classification) Compose the order of describing the implementation plan by the nature of the classification
    + Describe performance, quality, and security requirements under the (구현 방안) label in the order of target level, means of achievement, and measurement method. Mark them as subheadings on hyphen lines ((목표 수준), (달성 수단), (측정 방법)) or as the columns of a performance target table
    + Describe interface requirements separately as system interfaces and user interfaces
    + For system interfaces, present the link targets, linked information, method, and cycle in an interface list table and describe the grounds for the chosen link method. When a link target is yet to be confirmed, describe the confirmation procedure and timing
    + For user interfaces, describe the criteria and procedure of screen design and how web standards and accessibility are met
    + For the conversion and initial build of data requirements, describe the targets, procedure, verification method, handling of error data, and performing organization
    + For testing requirements, describe the targets, method, procedure, and performing actor by test type, and the defect handling procedure
    + Present constraints as a table of the objects of compliance (laws, standards, guidelines) and the places they apply
    + Describe requirements of the project management and project support classifications, and requirements placed in sections of the management and support chapters, with the content models of the management plan and the support plan even when they have IDs, and mark their places in the requirement lookup table
- (Applying to data build projects) For a project whose final result is a data build, such as a knowledge graph, corpus, or database, data requirements are the center of the description
    + For each requirement group, specify the build target and volume, base materials, build guidelines and work procedure, quality criteria for accuracy and consistency, and verification methods and error handling procedure
    + Write a requirement that requires both a build plan and a pilot application in the same unit of description, and present the output information (plan, guidelines, built data, verification results) per requirement
- (Management plan) Apply to the project management chapter
    + For each management area (schedule, risks and issues, quality, configuration and documents, security, reporting, and so on), describe the procedure, criteria, tools, and work products
    + For the composition of areas, use the notation of the RFP's project management requirements and evaluation items
    + Write the schedule chart in the format of the Schedule Chart section of SKILL.md. The first column holds the phases of the methodology, the second column the activities or work fields, and the later columns the periods, with the reporting and audit timings marked
    + For risks, present the items identified from the project characteristics (transition method, link targets, data quality, fixed dates of the schedule, and so on) as a table (risk, trigger condition, response method, person in charge)
    + The scope of staff description follows the RFP's requirements. For a project whose cost was estimated by functional size, describe mainly the roles and careers of key staff
- (Support plan) Apply to the project support chapter
    + For each support activity (trial operation, education and training, technology transfer, warranty repair, maintenance, confidentiality and security, contingency measures, handover, and so on), describe the target, method, timing, organization, and completion criteria
    + Present warranty repair and maintenance as a table that separates target, scope, and period. Use the RFP's figures for periods and conditions
    + Present education as a table of courses, sessions, methods, and materials per target group
    + Describe confidentiality and security with the security structure and measures, copyright compliance, and personal information protection measures within the scope the writing guide requires
- (Mutual cooperation and subcontracting) Enter the user-provided figures for joint bidding shares and for the targets and ratios of subcontracting, and use the designated forms

### Operation and Maintenance

- Use the evaluation table of the announcement for the chapter composition. The default for projects without a designation is 사업 이해도와 추진전략, 운영 방안(서비스 영역별), 서비스 수준 관리, 장애 대응과 복구, 예방 점검, 기능 개선, 수행 환경과 보안, 사업 관리, 인수인계와 교육 및 기술지원 (project understanding and implementation strategy, operation plan per service area, service level management, incident response and recovery, preventive inspection, functional improvement, work environment and security, project management, and handover, education, and technical support)
- (Project understanding) The background framework is the compressed form. Describe as facts the composition of the systems under operation, usage status, operation records, and the types of recurring incidents and recurring requests
- (Operation plan) One subsection (###) is one service area. Insert the overview table of operation tasks and service levels per service area with the line `(삽입: 모듈총괄표)`
    + A □ in a service area is one operation task and is written in the keyword type (Style of □ Headings section of SKILL.md). Examples of operation tasks are routine inspection, request handling, incident handling, change handling, deployment, backup and recovery, management of assets and configuration information, security inspection, and so on
    + The basic label set of the ❍ below a □ is (대상) (target), (수행 방법) (method of performance), (서비스 수준) (service level), and (산출물) (work products). For an RFP that presents requirements with IDs, compose the set as (요구사항), (수행 방법), (서비스 수준), and (산출물), and enter the operation target on the first hyphen line under (수행 방법). Unify the set within a section
    + (수행 방법) The procedure from intake to closure, the processing actor, judgment criteria, and tools used. Present the procedure with a process table
    + (서비스 수준) Indicator, formula, target, measurement data, and evaluation cycle. Use the indicators and target values of the RFP and the public notice verbatim, and describe the proposer's additional targets separately
    + (확인 기준) (check criterion) For a project without service level indicators or service level agreement requirements, replace (서비스 수준) with (확인 기준) and describe the RFP's criteria (processing deadlines, inspection cycles, reporting cycles, and so on). Mark indicators and target values not in the RFP separately as the proposer's proposal
    + The replacement with (확인 기준) applies to the whole project, and the caption and headers of the overview table also replace 서비스 수준 with 확인 기준. Separate the RFP's criteria and the proposer's proposals with markers such as (요구) (required) and (제안) (proposed), and explain the markers with ※ below the table
    + Place one or more tables or figures for each service area (a process table, an inspection item table, and so on)
    + (Requirement correspondence) For an RFP that presents operation and maintenance requirements with IDs, requirement divisions correspond to service areas and requirements to operation tasks. Place a requirement lookup table at the head of the operation plan section (the criteria are in the requirement lookup table item)
- (Maintenance divisions) Handle maintenance requests in the divisions of defect correction, preventive action, adaptation to environmental change, and improvement of functions and performance, and present the processing procedure and deadlines. Use the RFP notation for the division names
- (Incident response and recovery) Describe the criteria for incident grades, the response procedure and target time per grade, the reporting structure, root cause analysis and recurrence prevention, and recovery drills. Check the target values for grades and times in the RFP and the public notice
- (Service level management) Apply to a project whose RFP requires service level management. Describe the procedures for measurement, reporting, evaluation, actions when levels are not met, and derivation of improvement initiatives, and place an indicator definition table (indicator, formula, target, measurement data, cycle)
- (Performance indicators) When the RFP requires project performance indicators, present the indicator, formula, target, and measurement timing as a table and describe the settlement procedure with the ordering agency
- (Handover) Describe by span the work handover performed at the start and end of the project
    + The start span covers the takeover targets (operation documents, configuration information, accounts and permissions, requests in progress), the takeover procedure, the parallel period, and completion criteria
    + The end span covers the handover targets, knowledge transfer methods, and completion criteria
    + The labels of the ❍ per span are (시작 구간) (start span) and (종료 구간) (end span)
- (Staff operation) Describe the on-site and off-site composition, working hours, substitute staff, and technical support structure within the scope the RFP requires
- (Continual improvement) Describe the analysis of recurring incidents and recurring requests and the procedure for proposing and reflecting improvement initiatives

## Vocabulary Criteria

- IT project proposals also apply as they are the Sentence Discipline, Reader-Perspective Writing, and Self-Contained Writing sections of SKILL.md and lexicon.md. The flagging criteria of `check tone` are the same regardless of project type
- The judgment criterion is what a word refers to
    + Use technical terms that refer to systems, data, equipment, software, contract work products, and the management procedures of systems and standards by their names as they are
    + Describe people, organizations, meetings, consultations, and judgments with the acting party and the actual action (Self-Contained Writing section of SKILL.md)
    + For example, "기관 간 연계 인터페이스의 전문 규격을 설계 단계에 확정" (settle the message specifications of the inter-agency interface at the design phase) refers to a system. "부서 간 인터페이스를 정비" (improve the interface between departments) refers to consultation within an organization, so write it as "부서 간 협의 절차를 정비" (improve the consultation procedure between departments)
- Register technical terms whose letters match the flagged vocabulary of `check tone` in the key wording dictionary term by term, and handle them through the whitelist. The registration unit is the actual notation in the manuscripts
- Add the registration category as the fourth column of the key wording dictionary and enter one of the categories below for each term. `check tone` and `check wording` read the first three columns (RFP 용어, proposal notation, responding section), so adding the fourth column leaves the check results unchanged

| Registration category | Registration target | Registration condition |
|---|---|---|
| 원문 (original) | Terms of the announcement text, the RFP, and the attached forms | Register in the original notation as it is |
| 기술 (technical) | Names of components, products, standards, and work products of the proposed system | Register in the notation that refers to a system object in the manuscripts |
| 관리 (management) | Standard names of project management procedures and work products | Register for procedures and work products that the RFP's project management requirements or evaluation items require |

- The coverage of the original category is the key wording dictionary criterion of the Proposal Strategy section of SKILL.md (noun phrases of the RFP task items). Enter a term that fits two categories as original
- The sources of the flagged vocabulary are TONE_FAIL in the settings part of scripts/proposal.py and the lexicon.md replacement table. Flagged words that often overlap with technical terms are 인터페이스, 매핑, 파이프라인, 게이트, 인계, 입력값, 출력값, 출력물, 연계 구조, 케이스, 포인트, 전제조건, WBS, 마일스톤, and so on
- Criteria for the registered notation
    + (Compound notation) Register a compound notation that shows what it modifies (연계 인터페이스, 사용자 인터페이스, API 게이트웨이, 데이터 매핑 정의서, 배포 파이프라인, 입력값 검증, 테스트 케이스, 인수인계, and so on). The manuscripts also use the registered notation
    + (Original notation first) When the RFP has an original notation for the same object, prefer using that notation over registering a new one
    + (Single words) Register a single word (인터페이스, 파이프라인, and so on) when the RFP uses that word alone as a requirement classification name or a task name
    + (Short words) The whitelist collects notations of four or more characters and uppercase English abbreviations (Checks section of SKILL.md). Register words of fewer than four characters (매핑, 배치, 인계, and so on) as compound notations of four or more characters (데이터 매핑, 배치 작업, 인수인계, and so on) and unify the manuscript notation on the registered notation (for example, write "산출물 인계" as "산출물 인수인계"). Registering a word of four or more characters by itself (인수인계 and so on) also covers its derived notations (인수인계서, 업무 인수인계, and so on)
    + (Management terms) Use the official Korean notation first (위험, 범위, 단계, 활동, 작업, 이행계획, 주요 일정, 작업분류체계, and so on). Register English abbreviations and loanword notations (WBS, 마일스톤, and so on) in the original category when the RFP uses that notation
    + (Section names) When a section name of the writing guide contains flagged vocabulary (전제조건 and so on), register the whole section name in the original category
    + (Abbreviation table) When a full name in the abbreviation table or in a term explanation contains flagged vocabulary (응용 프로그램 인터페이스 and so on), register it in the technical category
    + (Flagged vocabulary in the RFP text) When the RFP uses industry jargon or flagged vocabulary in a service name, a requirement name, or a requirement sentence, register the whole name in the original category and use it only where the name is quoted. Narrative sentences use the expressions of official documents and the replacements of lexicon.md
    + (Notation variants) When the RFP writes the same term in a notation with a middle dot or different spacing (인수ㆍ인계 and so on), unify the manuscripts to one notation and register that notation. Register the whole name of a form or a work product in the original category
- Registration timing
    + Check against the flagged vocabulary the terms used in the design files (overview table, storyline, draft technology composition), the requirement names and task item names to be quoted in manuscript labels, and the terms to be used in the manuscripts, and enter them in the dictionary before the step 2 approval request, and attach the term list by registration category to the approval request
    + Terms to be added from step 3 on are fixed again with `check tone --reset-whitelist` after user confirmation
    + The overview tables of system build and operation and maintenance are outside the whitelist collection (the collection covers the table with Module headers). When a phase, activity, or work product name in the overview table that the manuscripts also use contains flagged vocabulary, register it in the dictionary
- Words outside the registration targets
    + Replace industry jargon without grounds in official documents (인사이트, 페인포인트, 퀵윈, 딜리버리, 온보딩, and so on) with the lexicon.md replacement table and the expressions of official documents (시사점, 문제점과 개선 요구사항, 조기 성과 과제, 제공, 적응 지원, and so on)
    + Rewrite with the actual action any sentence that depicts an organization, project, or work with the words of systems (아키텍처, 계층, 게이트, 파이프라인, 트리거, 입력과 출력, and so on)
    + Registration for the purpose of clearing a FAIL is a defect (Checks section of SKILL.md)
- `check tone` flags as an RFP response declaration an expression that joins 대응, 준수, 부합, 반영, and so on after a requirement or evaluation item
    + Table and subsection names use words such as 조견표 and 구현 방안, and the body describes the implementation content itself
    + For example, write "보안 요구사항 준수" (compliance with security requirements) as the content of the applied controls, such as "접근 권한의 직무별 분리와 접속 기록의 보관" (separation of access rights by duty and retention of access logs)
- `check tone` prints as a WARN the whitelist terms that contain flagged vocabulary, with their occurrence counts in the manuscripts. In the self-review of step 5, check for each term in the list that its uses in the manuscripts are original RFP terms or names of technical objects, and rewrite the uses that describe people and organizations
- Notation
    + The basic notation of technical terms is the Korean term with the original abbreviation in parentheses (for example 서비스수준협약(SLA)). Give the full name of an abbreviation once on first use
    + Keep the notation of terms that official documents write as loanwords or in English (인터페이스, 아키텍처, 프레임워크, API, and so on). Apply the equivalents of the refined-word dictionary only when the meaning is the same
    + Use at most one English abbreviation without explanation in a sentence. Convert compositions where abbreviations run on into a table and add their meanings with ※ below the table
    + Use the official notation for product names, standard numbers, and versions, and enter them only where they ground a choice
- Description for readers outside the technical specialty
    + In the sections of system build and operation and maintenance and in the argument sections of informatization planning and requirements definition, the first ❍ of the first □ describes the changes in work and for users without technical terms. With a (요구사항) label, this applies to the ❍ after it, and with a sentence-type □ heading, it also applies to the heading. In the current-state comparison set, this applies to the label lines of (현행) and (구현 방안)
    + State the meaning of a technical term at its first appearance with a noun phrase on the same line or with a `※ (용어) 설명` note (the term definition format of the Sentence Discipline section of SKILL.md)
    + Describe with each technical term the change the reader will see. For example, write "신청 집중 기간의 접속 지연 해소" (no access delays during peak application periods) together with "컨테이너 기반 자동 확장 적용" (container-based auto scaling)
    + Write plain description in easy words of formal written style and keep the accuracy of the technical content
- The expressions below are overused in IT project documents. Use them only where the project names and requirement names of the RFP are quoted

| Expression | Description criterion |
|---|---|
| Predicate usage of 고도화, 최적화 | Describe the object of change and the level after the change. Use 최적화 when there is a measured object (query response time, resource utilization, and so on) |
| 통합 플랫폼, 원스톱, 엔드 투 엔드, 풀스택 | Describe the integrated targets and how users' procedures are shortened |
| 유기적 연계, 긴밀한 협력, 시너지 | Describe the linked information, method, and cycle, or the parties, timing, and agenda of consultation |
| 선제적 대응, 다중 방어, 철저한 관리 | Describe the inspection target, cycle, check criterion, and action procedure |
| Modifiers such as 지능형, 초연결, 차세대 | Describe the applied technology and the work it processes |
| Evaluative words such as 안정적, 신속한, 완벽한 | Describe with criteria that can be checked, such as availability, processing time, and defect count |

## Checks

- The targets and FAIL conditions of `check all` are the same as in the Checks section of SKILL.md. System build and operation and maintenance have no 원고/5*.md, so the Task density check has no target file, and the volume composition check confirms the structure of the units of description
- `check wording` checks that the requirement IDs of the requirement items table are written in the manuscripts of their placement sections
    + An ID absent from all manuscripts, and an ID absent from the manuscripts of its placement sections and present only in other manuscripts (the lookup table and so on), are FAIL
    + The check covers IDs made of a classification notation, a separator, and a number (SFR-001, 기능-01, and so on). Serial numbers of detail rows (SFR-001-1) are merged into their ID, and row identifiers (R1, W1, and so on) are outside the check
    + Write an ID reported as a FAIL under the (요구사항) label of its placement section together with its name
    + A line whose (요구사항) label holds a row identifier (R1, W1, and so on) is a FAIL. An ID that is never written on the same line as its name is a WARN (the name comes from the last part of the path in the parent item column)
- Add the items below to the in-depth review of step 5
    + (Requirement tracing) Every row of the requirement items table is described in the corresponding subsection of the manuscripts, the IDs and requirement names match the original notation, and each ID is written together with its name. The places in the requirement lookup table match the actual places
    + (Unit of description) Each requirement group has a keyword-type □ heading, a label set, and a table or figure. The label line of (구현 방안) states the conclusion and the work change, and the lines below it specify components, procedures, and technology. Each operation task has a □ heading and a label set, and each service area has a table or figure
    + (Vocabulary of the overview table) 02_모듈총괄표.md is outside `check tone` (the check reads the manuscript files). Check the main task and work content cells of the overview table directly by the criteria of the Vocabulary Criteria section
    + (Objects of terms) The terms in the whitelist WARN list of `check tone` are used as original RFP terms or names of technical objects. The registration category matches the registration condition
    + (Reading outside the specialty) In each section, the first □ and the first ❍ after the (요구사항) label alone explain the changes in work and for users. Technical terms and abbreviations have explanations at their first appearance
    + (Promises that can be checked) Every level expression has a figure, measurement method, and check timing. The proposer's target values are presented with the means of achieving them
    + (Consistency of composition) The target system composition, technology composition table, entries in attached forms, implementation plans per requirement, overview table, schedule chart, work product list, and staff composition agree with each other
    + (Duties and strategy kept apart) The implementation strategy and the methodology section describe measures and procedure adjustments fitted to the difficulties of the project, and duties of the system and the RFP are described as engagement characteristics
    + (Source of facts) Product names, certifications, track records, staff qualifications and careers, and shares and subcontracting ratios all match the facts in the user's materials
    + (Term distinction) The distinction among operation, maintenance, and warranty repair and the kinds of plans (ISP, ISMP, mid- to long-term plan) are used with one meaning throughout the document
    + (Service levels) Each indicator has a formula, target, measurement data, and cycle, and the figures of the RFP and the public notice match the original. The handover spans have targets, periods, and completion criteria
    + (System timing) The systems, agency names, and target values in the manuscripts match the current source texts at the time of writing

## General-Purpose Use

- Applies to IT project proposals outside the Korean public system, such as private-sector procurement, overseas procurement, and internal review
- The units of work by project type, content models, and vocabulary criteria apply as they are. System-specific matters apply within the scope the user requests or the procurement materials require
- System-specific matters are the names and points of evaluation areas, the names of requirement classifications, forms such as the technology application plan table, the standard framework, audit response, the evaluation of mutual cooperation and subcontracting, the notice, and so on
- When the procurement materials set the evaluation criteria and table of contents, use that composition as the designated table of contents. For other procurements, present the composition below as the default and confirm it with the user

| Project type | Default composition |
|---|---|
| Informatization planning, requirements definition | Understanding of the assignment, approach and methodology, work plan (activities and tasks, schedule, work products), performing organization and staff |
| System build | Understanding of the project, requirement implementation (lookup table per item and implementation plans), solution composition (system and subsystems), execution plan (implementation, testing and quality assurance, education, transition), warranty and technical support, performing organization and track records |
| Operation and maintenance | Understanding of the service, service scope, service levels and measurement, operation procedures, takeover plan, exit and handover plan, staff operation, continual improvement |

- Use the terms of the procurement materials first and record them in the key wording dictionary. Examples of corresponding words are in the table below

| Word of the Korean public system | Word of other systems and the private sector |
|---|---|
| 제안요청서, 과업내용서 (request for proposal, statement of work) | RFP, statement of work (SOW, 업무 기술서), terms of reference (TOR, 과업지시서) |
| 요구사항 조견표 (requirement lookup table) | Compliance matrix (적합성 대조표), item-by-item response checklist (항목별 대응 점검표) |
| 검사와 인수 (inspection and acceptance) | Acceptance test (인수 시험), operational acceptance (운영 인수) |
| 하자보수 (warranty repair) | Warranty (보증), defect repair liability (결함 보수 책임) |
| 인수인계 (handover) | Transition-in and transition-out (전환 착수와 종료 전환), knowledge transfer (지식 이전) |
| 서비스수준협약 (service level agreement) | SLA, performance standards and evaluation methods (성과 기준과 평가 방법) |
| 투입공수 (labor input) | Person-months (인월), staffing plan (투입 계획) |
| 감리 (audit) | Independent verification and validation (독립 검증과 확인), third-party quality review (제3자 품질 점검) |

- Documents written in a language other than Korean apply the label files of references/labels.md and the procedure for skipping Korean-specific checks. The vocabulary judgment criteria (what a word refers to, the full name given on first use, work changes first) apply regardless of the document language

## Final Report

- Enter the items below in addition to the items SKILL.md instructs
    + The project type, and the system information and target values that could not be confirmed
    + The list of content the skill set provisionally (product and technology composition, service level targets, schedule, staff composition, and so on) and the guidance to check it before submission
    + The term list of the key wording dictionary by registration category
    + The list of places that need a figure, the list of unwritten attached forms, and the places that use hypothetical figures

## Failure Patterns

- (Blanket registration) Registering flagged words as single words because the project is an IT project. Register compound notations that show what they modify, and enter the registration category
- (Depicting organizations as systems) Describing people, organizations, and consultations as interfaces, pipelines, and inputs and outputs. Describe them with the acting party and the actual action
- (Listing technology names) Replacing the implementation plan with a list of product names, abbreviations, and versions. Describe the grounds of the choice, the application method, and the change the reader will see
- (Restating requirements) An implementation plan that repeats the sentences of the requirement or ends in a declaration of fulfillment. Specify components, processing procedures, and applied technology
- (Turning duties into strategy) Presenting application of the standard framework, compliance with security standards, and application of the methodology as the implementation strategy. Rewrite them as measures fitted to the difficulties of the project
- (Declaring the application of a procedure) A methodology section that ends in a declaration of applying the standard procedure and the guide. Rewrite it with the procedure adjustments fitted to the difficulties of the project and their grounds
- (IDs without names) Writing requirement IDs without their names, so that the reader has to look up the content on another page. Write the ID together with the name
- (IDs only in the lookup table) A requirement ID that appears only in the lookup table and is missing from the body of its section. Write it under the (요구사항) label of the placement section
- (Mixing units of work) Describing build targets and execution phases mixed at one level, or using Module bands in system build manuscripts. Separate them into implementation plans per requirement and an overview table per phase
- (Inventing abbreviations) Writing in the manuscripts requirement classification abbreviations and numbers that are not in the RFP. Use the RFP notation as it is
- (Carrying over slide style) Slogan-like key sentences, runs of English abbreviations, and repeated modifiers. Describe by the criteria of the Sentence Discipline section of SKILL.md
- (Level promises without grounds) Entering availability, response time, and processing deadlines without means of achievement and measurement methods. Describe the figures, means, and measurement methods together
- (Mixing terms) Using operation, maintenance, and warranty repair with the same meaning. Apply the distinctions of the Terminology Norms section
- (Fixing system figures) Asserting the amount criteria, points, and indicator target values of this document and past announcements as current. Check them in the announcement and the current source texts
- (Overapplying the system) Forcing the table of contents and forms of the Korean public system on private-sector and overseas procurement. Apply the composition of the procurement materials
- (Confusing kinds of plans) Forcing the work product names and review responses of plans for build budget requests on an institutional mid- to long-term informatization plan, or the reverse. Distinguish the purpose of the plan first
- (Inventing figures) Generating composition diagrams and screen examples with code and inserting them in work where image generation was not chosen in the kickoff questions. Use user-provided figures or express the content with diagram-like tables
- (Facts without grounds) Entering product certifications, track records, and staff qualifications and careers without grounds. Use only the facts in the user's materials
