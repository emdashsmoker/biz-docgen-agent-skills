# Project Design File

- (Approval) [확인] Enter the approval date and approval scope. The condition for starting manuscript writing is the approval record on this line
- The design document of the R&D plan. The writing method is in the Announcement Dissection section and the Project Design section of references/rnd-plan.md
- Fill the basic information at step 0. Fill the requirements table, the selection evaluation item mapping, the section numbers and section names of the section structure table, and the key wording dictionary at step 1, and write the other sections at step 2
- Write entries in Korean. Design language (cell names of the logic chain, questions of the design check, column names of the derivation tables, stage names of the necessity section, and so on) is written only in this file. The manuscripts describe only the content
- Fill items that carry the [확인] marker from the announcement materials, user answers, and research results. Ask in one batch, before the approval request, for the facts only the user knows and the figures that need the user's decision

## Basic Information

| Item | Content |
|---|---|
| Scope of application | One of application version of a national R&D project, agreement version (revised R&D plan), R&D plan outside the national system, or non-R&D business plan on the R&D plan form [확인] |
| Document title | The title to typeset on the first line of the body. `없음` if it is not typeset [확인] |
| Program name and sub-program name | Notation of the announcement text [확인] |
| Project name | The project name or the RFP name [확인] |
| Call method and project type | The classification the announcement uses [확인] |
| R&D period and stage structure | Whole period, stages, years, months per year [확인] |
| Unit heading notation | One line of unit heading that fixes the year name, the numbering, and the period notation (1단계 1차년도(2025. 4.~2025. 12.) and so on). The notation of the form comes first [확인] |
| R&D institution structure | Lead, joint, and commissioned R&D institutions with their institution types, whether a demand company takes part, and the principal investigator [확인] |
| Writing scope | The whole body or some sections, and attached forms (cover, summary, institution status and R&D budget forms, and so on) [확인] |
| Typesetting method | Skill template or copy of the designated form [확인] |
| Delivery format | hwpx or docx (both allowed after the notice) [확인] |
| Volume limit | Total pages and pages per item, with the scope they apply to. When the announcement sets no limit, the pages the user set (not set when the user gives none) [확인] |
| Subject term and document language | The word the document uses for itself (과제 for a national R&D project) and the language of the document [확인] |
| Names of the expected effect categories | Notation of the form. For a national R&D project without a form, the notation of the writing guide of the statutory standard form. For general-purpose use, 과학기술적, 경제적, 사회적 [확인] |
| Logic model diagram in the manuscripts | Not included or included [확인] |
| R&D budget criteria | Criteria of the announcement or criteria the user set [확인] |
| Source omission judgment | Off or on [확인] |
| Web search | Allowed or not allowed [확인] |
| Reference materials | Names and reference dates of the submitted materials such as the announcement text, RFP, designated form, and laws and guidelines. For source texts read through web search, the date checked [확인] |
| Typesetting choices | Answers to the kickoff questions such as page breaks (by chapter or continuous), table of contents, page numbers, cover, long-table handling, source footnote inheritance, same-page footnote cleanup, footnote spacing, source line layout, line tidying, the one-line setting, cell fitting, keep with next, widow and orphan control, and page fill [확인] |
| Places that use the reference tables | Places where figures of the reference tables in references/rnd-plan.md were used. `없음` if none [확인] |

## Requirements Table

- Transfer from the source text of the announcement text, the RFP, and the designated form. Add rows for requirements specific to the announcement
- For a requirement the announcement materials do not state, keep the row and enter 기재 없음 (not stated) in the announcement source column and 유저 확인 (user check) in the fulfillment column. Delete only the rows that do not apply because of the nature of the project
- The fulfillment value is one of 충족 (met), 미충족 (not met), and 유저 확인 (user check). Rows with 미충족 and 유저 확인 go into the check items of the approval request

| Item | Announcement source text | Fulfillment | Supporting material |
|---|---|---|---|
| R&D stage and technology readiness level range | [확인] | [확인] | [확인] |
| Support period and stage structure | [확인] | [확인] | [확인] |
| Scale of the government-funded R&D budget and amount per year | [확인] | [확인] | [확인] |
| Eligibility and participation restrictions | [확인] | [확인] | [확인] |
| Project composition requirements | [확인] | [확인] | [확인] |
| Criteria for the institution-borne R&D budget | [확인] | [확인] | [확인] |
| Documents to submit and attachments | [확인] | [확인] | [확인] |
| Volume limits and form instructions | [확인] | [확인] | [확인] |
| Submission deadline and submission method | [확인] | [확인] | [확인] |
| Selection evaluation method | [확인] | [확인] | [확인] |
| Bonus and penalty points | [확인] | [확인] | [확인] |
| Elimination criteria | [확인] | [확인] | [확인] |
| Pass criteria of the stage evaluation | [확인] | [확인] | [확인] |
| Special notes | [확인] | [확인] | [확인] |
| Requirements on performance indicators and verification methods | [확인] | [확인] | [확인] |
| Research ethics review targets and approval plan | [확인] | [확인] | [확인] |
| Security grade | [확인] | [확인] | [확인] |
| Limit on the number of concurrent projects | [확인] | [확인] | [확인] |
| Separate plans required for submission | [확인] | [확인] | [확인] |

## Selection Evaluation Item Mapping

- Summarize the breakdown table of 01_배점표.md by evaluation item of the selection evaluation. In the answering section column, enter section numbers of the section structure table, and for items outside the writing scope enter `범위 외` (out of scope) with the reason
- When the announcement gives no points, enter in the points column the weight (상, 중, 하) judged from the order of the evaluation items and the writing instructions of the form, and get the user's confirmation
- In the grounds to emphasize column, enter for each evaluation item the grounds to put forward in the manuscripts (novelty of the method, prior results, facilities held, capacity of partner institutions, and so on) and the place for those grounds

| Selection evaluation item | Points | Answering section | Grounds to emphasize |
|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] |

## Material Research

- One row per research item. In the section-of-use column, enter the number of the section that uses the value. In a job where web search is not allowed, enter only values confirmed in the user's materials

| Research item | Research result (value) | Source (material name, publisher, year, address) | Section of use |
|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] |

## Assets Held by the R&D Institutions

- One row per asset. Asset categories are proprietary technology, data, tools and software, facilities and equipment, prior results, and so on

| R&D institution | Asset category | Asset content | Source | Content item to link |
|---|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] | [확인] |

## Alignment with the Parent Program

- Record the links through which the goals of the project contribute to the parent program, the higher-level plans and policies, and the mid- to long-term strategy of the lead R&D institution. Add the name, publisher, and year of the supporting material
- In the link column, a row of a higher-level item holds the project goal that contributes to it, and a row of the project holds the higher-level item it contributes to. For a row without supporting material, enter 유저 확인 (user check)

| Category | Content | Link | Supporting material |
|---|---|---|---|
| Purpose of the parent program | [확인] | [확인] | [확인] |
| Performance goals and performance indicators of the parent program | [확인] | [확인] | [확인] |
| Higher-level plans and policies | [확인] | [확인] | [확인] |
| Mid- to long-term strategy of the lead R&D institution | [확인] | [확인] | [확인] |
| Final goal of the project | [확인] | [확인] | [확인] |
| Detailed goals of the project | [확인] | [확인] | [확인] |
| Indicators of the project | [확인] | [확인] | [확인] |
| R&D content | [확인] | [확인] | [확인] |

## Logic Chain

- The names and order of the cells are fixed to the standard form. The content of the cells is the intent and logic of the party that planned the project
- In the link check column, enter the correspondence with the adjacent cells. For example, the problem each goal answers, the activity that produces each output, and the output that grounds each outcome

| Cell | Content | Link check |
|---|---|---|
| 1. Problems / issues | [확인] | [확인] |
| 2. Goals | [확인] | [확인] |
| 3. Beneficiaries | [확인] | [확인] |
| 4. Inputs | [확인] | [확인] |
| 5. Activities | [확인] | [확인] |
| 6. Outputs | [확인] | [확인] |
| 7. Outcomes / impacts | [확인] | [확인] |
| 8. Assumptions | [확인] | [확인] |

## Design Check Questions

- For each question, enter an answer of one or two sentences and the answering section. Supplement, before the approval request, a question with no answer or an answer that lacks specifics
- When the announcement materials carry the specialized agency's variant of these questions, replace the questions below with them

| Question | Answer | Answering section |
|---|---|---|
| What are you trying to do | [확인] | [확인] |
| How is it done today, and what are the limits of the current practice | [확인] | [확인] |
| What is new, and why do you think it will succeed | [확인] | [확인] |
| Who cares, and what changes if it succeeds | [확인] | [확인] |
| What are the risks | [확인] | [확인] |
| How much will it cost | [확인] | [확인] |
| How long will it take | [확인] | [확인] |
| What are the midterm and final tests that confirm success | [확인] | [확인] |

## Goal System

- The categories are final goal, detailed goal, stage and year goal, evaluation item, technical indicator, and performance indicator. Add rows to fit the project
- The evaluation items in this table and in the alignment table are the items entered in the R&D project evaluation criteria of the form. In a job that does not write the evaluation criteria table, enter 해당 없음 (not applicable) in the evaluation item row
- The source column holds one of 유저 제공 (given by the user), 공고 (announcement), and 모델 제안 (proposed by the model). Where the user specified hypothetical figures, enter 유저 제공(가상). Goals and figures the model proposes are presented with their grounds and settled by approval
- For the indicator type, enter output or outcome, and whether it is qualitative

| Category | Content | Indicator type | Target value (per year) | Grounds | Measurement method and timing | Source |
|---|---|---|---|---|---|---|
| Final goal | [확인] | 해당 없음 | 해당 없음 | [확인] | [확인] | [확인] |
| Detailed goal | [확인] | 해당 없음 | 해당 없음 | [확인] | [확인] | [확인] |
| Stage and year goal | [확인] | 해당 없음 | [확인] | [확인] | [확인] | [확인] |
| Evaluation item | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] |
| Technical indicator | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] |
| Performance indicator | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] |

## Implementation Strategy Derivation

- One row per strategy. This table is design material that records the grounds from which the implementation strategies are derived, and the manuscripts describe only the content of the strategies. The columns are defined in the Proposal Strategy section of SKILL.md
- In the project characteristics column, enter the difficulty of the technology, how much prior work is in hand, dependencies between institutions, the demonstration environment, schedule constraints, and obligations the announcement sets

| Project characteristics | Risk factors | Key success factors (discriminating criteria) | Value secured | Implementation strategy |
|---|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] | [확인] |

## Alignment Table

- One row per detailed goal. Resolve rows with empty cells before writing the manuscripts
- In the R&D budget column, enter the budget items and amounts that the R&D content requires. In a job whose writing scope has no R&D budget table, enter the amount per institution
- In the differentiator column, enter the differentiator (the difference from existing practice) that the content and method of the row realize. Mark a row without a matching differentiator with `-`

| Detailed goal | R&D content | Institution in charge | Result | Evaluation items and indicators | Schedule | R&D budget | Differentiator |
|---|---|---|---|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] |

## Execution Overview Table

- Put the content to perform in each stage and year unit into one table. It is the design table that corresponds to the module overview table of a proposal, and the source of the stage and year unit descriptions, the schedule table, and the main results table of the manuscripts
- Develop the rows in the order of stage, year, R&D institution, and content item. For a project without stages or years, enter in those cells the unit the project uses (detailed goal, quarter, and so on). Write a content item as a target followed by an action word, and use the same notation in the manuscripts
- In the filled table cell, enter the name of the table or figure to place for that content item. Enter it in at least one row per unit, and mark the rows without one with `-`
- A consulting-type project writes the module overview table of the proposal type in place of this table

| Stage | Year | R&D institution | Content item | Detailed activities | Result | Filled table | Related detailed goal |
|---|---|---|---|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] |

## Section Structure

- The column name `절 이름` is the marker the check code reads. Keep it as is
- Transfer the section numbers and section names in the notation of the designated form. Without a designated form, use the default chapter structure of references/rnd-plan.md
- A section number joins the chapter number and the section number with a hyphen (for example 2-1). For a chapter without subsections, enter only the chapter number. When the designated form numbers differently, use its notation
- Enter the section numbers of this table in the placement section column of 01_요구항목표.md and the answering section column of 01_배점표.md. `check rfp` compares the placement sections of the requirement item table with this table, and the answering sections of the scoring table are compared directly by the author
- Attributed points are the sum of the points attributed to the section in the selection evaluation item mapping table. The points of an evaluation item that several sections answer are divided evenly among the answering sections

| Section number | 절 이름 (section name) | Nature | Attributed points | Key tables and figures |
|---|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] | [확인] |

## R&D Budget Criteria

- (Criteria sentences) Transfer verbatim the sentences on the government funding cap and the cash contribution ratio by institution type. When the announcement has no such sentence, transfer the sentences obtained from the rules of the ministry and the specialized agency and from the current laws and public notices [확인]
- (Source of the criteria) Material name, article, enforcement date or public notice number, and how it was confirmed (announcement, submitted by the user, read directly, reference table) [확인]
- (Denominator of the ratio) The denominator and the excluded items confirmed in the sentences [확인]
- (Formula) The formulas and input figures used in the calculation. Calculate with code [확인]
- (Unit) The unit of the amounts [확인]
- (Range for the ratio) The range over which the ratio must be met (per year, whole period, and so on) and the sentence that grounds it [확인]
- (Difference between confirmed amounts and the criteria) The R&D institutions and years where the amount the user confirmed differs from the amount calculated by the criteria, with the amount that meets the criteria, the difference, and the reason to check. `없음` if there is no difference [확인]

| R&D institution | Institution type and role | Total R&D budget | Government-funded R&D budget | Institution-borne R&D budget (cash) | Institution-borne R&D budget (in-kind) | Support from other institutions |
|---|---|---|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] |

### R&D Budget Calculation

- The record of calculating the amounts the user has not confirmed. Derive the needs from the content items of the execution overview table and calculate with the formula of each budget item (R&D Budget section of rnd-plan.md)
- For an amount the user confirmed, enter 유저 확정 (confirmed by the user) in the formula cell

| R&D institution | Stage and year | Budget item | Matching content item | Formula and input figures | Amount | Source of the figures |
|---|---|---|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] | [확인] | [확인] | [확인] |

## Storyline

- (One-line storyline) One sentence in which the problem recognition leads through the goals and implementation strategies to the change of the beneficiaries [확인]
- The stages of the necessity section run in the order of situation, problem, question, and answer. When the question is left out, the order is situation, problem, and resolution

| Stage | Point | Supporting material |
|---|---|---|
| Situation | [확인] | [확인] |
| Problem | [확인] | [확인] |
| Question | [확인] | [확인] |
| Answer | [확인] | [확인] |

- Message and □ judgment statements per section. Enter judgment statements for sections of an argument nature (necessity, implementation strategy, utilization plan and expected effects, and so on), and use them unchanged as the □ headings of the manuscripts
- One row per judgment statement. Enter the message in the first row of the section, and for a section of a descriptive nature enter 해당 없음 (not applicable) in the judgment statement cell

| Section number | One-line message | □ judgment statement | Annotation (stage, value secured, difficulty resolved, and so on) |
|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] |

- Hero elements. The criteria are in the Hero Elements section of SKILL.md. Candidates are the goal table, the technical indicator table, the implementation structure table, the concluding judgment statement of the necessity section, and so on

| Order | Form | Position | Message it carries (span of the one-line storyline) | Typesetting means |
|---|---|---|---|---|
| 1 | [확인] | [확인] | [확인] | [확인] |

## Key Wording Dictionary

- The column name `공고 용어` is the marker the check code reads. Keep it as is
- Enter, in their original notation, the terms of the announcement text, the RFP, and the designated form, and the proper terms the user settled (technology names, result names, stage evaluation terms, and so on). When the manuscript notation is the same, enter the same text
- Register only terms actually used in the manuscripts. `check wording` checks that the manuscript notation appears, and `check tone` leaves the registered terms out of the tone check
- When the matching manuscript column is empty, all manuscripts are checked. To limit the check to particular manuscripts, enter part of the manuscript file name
- For a word whose meaning in system documents differs from its meaning in theory or everyday use, record the meaning in system documents in the notes column

| 공고 용어 (announcement term) | Manuscript notation | Matching manuscript | Notes |
|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] |

## Form Reading Table

- Write it only in a job whose typesetting method is a copy of the designated form. In other jobs, delete this section
- The writing method is in the Form Copy Path section of references/rnd-plan.md

| Category | Position and content in the form | Handling |
|---|---|---|
| Position of section titles | [확인] | [확인] |
| Places to write | [확인] | [확인] |
| Writing guide boxes and example text | [확인] | [확인] |
| Tables and cells to fill | [확인] | [확인] |
| Pages and cautions to delete at submission | [확인] | [확인] |
| Volume limits for the whole and per item | [확인] | [확인] |
| Font, size, and line spacing of the body and tables | [확인] | [확인] |
| Level marks, numbering, and caption style of the form | [확인] | [확인] |
| Places that cannot be edited | [확인] | [확인] |

## Revision Request Comparison Table

- Write it only in a job whose scope of application is the agreement version (revised R&D plan). In other jobs, delete this section
- Transfer verbatim the overall opinion and the revision requests of the selection evaluation. When the form has a revision and supplement comparison table, use the format of that table

| No. | Revision request source text | Place reflected | Content reflected |
|---|---|---|---|
| [확인] | [확인] | [확인] | [확인] |
