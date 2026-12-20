# Writing Guide for the R&D Plan Example Forms

- The manuscripts in this folder are a general-purpose example that writes, in the manuscript grammar of this skill, the item structure and table layout customarily used in R&D plans (연구개발계획서)
- Item names and table headers use the terms current in application documents for national R&D projects. They stay in Korean because the forms are Korean documents. The definitions and classification criteria of the terms follow the rules of the system the project belongs to
- This is an example, so use the form the announcement or the user set when there is one, and without a form select, add, and omit items to fit the nature of the project
- Each table has a typesetting adjustment line that sets the font size of the table (9pt for the cover, 10pt for the summary, 8pt for the other tables) and the cell margin (about 0.5mm). Keep the typesetting adjustment lines as they are when filling in content
- The last line of the cover manuscript and the summary manuscript is a page break line (`---`). Keep it so that the cover, the summary, and the body each start on a new page
- A page break line also sits at the end of the form of each person in charge, so that the form of the next person in charge and the participating researcher status start on a new page. Adjust these lines together when adding or leaving out a form of a person in charge
- The tables of the attached forms (cover, summary, institution status, R&D budget, annex) carry a `(표 번호: 제외)` directive line, which leaves them out of the table number count and the list of tables. Keep this line when filling in the content, and leave it off the data tables written in the body
- The column widths are values set so that item names fit on one line. For a cell where only one character carries over to the next line after the content is filled in, adjust the values of the `(폭: )` directive line
- Adjust the row height of a table with the `줄 간격` (line spacing) value of the typesetting adjustment line. The example values keep the rows low, and they are raised when the bottom of the table is to meet the lower part of the page
- For a table with many amount columns (the R&D budget of the cover, the R&D budget use plan, and so on), match the column widths to the number of digits so that each amount sits on one line, and adjust the glyph width with the ratio and letter spacing of the typesetting adjustment line. When the amounts of the project have a different number of digits from the example, adjust the column width, ratio, and letter spacing values while keeping the font size
- Heading numbers are typeset in the order 1., 1), (1), 가., the default of the R&D plan type
- The writing guide is not submitted, and the pledge text of the submitted file uses the text the announcement sets

| File | Content |
|---|---|
| cover.md | Cover (표지) |
| summary.md | Summary (요약문) |
| body.md | Chapters and sections of the body |
| org-budget.md | Institution status and R&D budget forms (연구개발기관 현황, 연구개발비 사용에 관한 계획, 평가기준 및 평가방법) |
| annex.md | Annexed form (총괄연구개발계획서) |

## Cover

- (Items the researcher does not fill in directly) 보안등급, 전문기관명, 사업명, 내역사업명, 공고번호, 총괄연구개발 식별번호, 연구개발과제번호, 선정방식
- (보안등급 / security grade) Mark 보안 for a security project, 민감 for a sensitive project, and 일반 for other projects. The distinction between security projects and sensitive projects follows the rules of the relevant system
- (중앙행정기관명 / central administrative agency) The name of the central administrative agency that announced the project. Enter all of them when there are several
- (전문기관명 / specialized agency) The name of the specialized agency that manages the project
- (사업명, 내역사업명, 공고번호) The program name and sub-program name of the project, and the announcement number at the top of the announcement text
- (총괄연구개발 식별번호) The number given to the umbrella R&D title
- (연구개발과제번호 / R&D project number) The number given at selection
- (선정방식 / selection method) The selection method the announcement text gives
- (Technology classification cells) Fill them when the user asked for it or the user's materials carry a classification, and leave them empty otherwise. When filling them, use the codes and names of the current classification table
- (국가과학기술표준분류) From the National Science and Technology Standard Classification table, enter the minor categories that match the project by priority as code names and shares. The classification table follows the rules of the relevant system
- (부처기술분류 / ministry technology classification) From the science and technology classification the central administrative agency asks for, enter the minor categories that match the project by priority as code names and shares
- (Share) Enter the number together with the % sign
- (Rows by number of institutions) For the rows of joint R&D institutions and commissioned R&D institutions, add or delete rows of the same composition to match the number of institutions, and match the vertical merge marks (`^`) to the number of rows. When the cover with added rows runs past one page, adjust the line spacing and cell margin values of the typesetting adjustment line
- (총괄연구개발명 / umbrella R&D title) The title of the R&D that oversees two or more projects pursued in connection with each other
- (연구개발과제명 / R&D project title) The title of the project the R&D institutions perform
- (연구개발기간 / R&D period) A project without stages treats the whole period as stage 1
    + 전체 (whole) is the agreement period, the whole R&D period of the project
    + 단계 (stage) is the R&D period of each stage for a project with stages
- (연구개발비 / R&D budget) A project without stages treats the whole period as stage 1
    + 정부지원연구개발비 is the R&D budget the central administrative agency funds
    + 기관부담연구개발비 is the R&D budget the R&D institutions bear. It is divided into cash (현금) and in-kind (현물), and the contribution criteria follow the rules of the relevant system
    + 그 외 기관 등의 지원금 is the R&D budget funded by institutions that support an R&D budget outside government funding and institution contribution, institutions that aim to use or purchase the R&D results, and so on. It is divided into cash and in-kind
    + 연구개발비 외 지원금 is the amount that international organizations and foreign governments, institutions, and bodies fund or bear, and the amount of programs a central administrative agency (including its affiliated agencies) performs directly as its own duty, where the rules of the relevant system leave the amount out of the R&D budget
- (Role of a joint R&D institution) "수요" for a company that aims to use or purchase the R&D results (demand company), and "공동" for other joint R&D institutions
- (Role of a commissioned R&D institution) "위탁"
- (Role of an institution other than the R&D institutions) Enter it only when the call requires it
    + "지자체" for a local government, "국협" for an overseas R&D institution, "수혜" for an institution that uses the R&D results, "컨설팅" for a consulting institution related to the project, and "기타" for other institutions
- (기관유형 / institution type) Enter it by the categories below. The range of institutions in each type follows the rules of the relevant system
    + "국립연" for a research institute the state establishes and runs directly. "정부부처" when a central administrative agency (excluding affiliated agencies) performs the project directly
    + "공립연" for a research institute a local government establishes and runs directly. "지자체" when a local government (excluding affiliated agencies) performs the project directly
    + "대학" for a higher education institution
    + "정부출연연" for government-funded research institutes, government-funded research institutes in science and technology, specific research institutes, and so on
    + "지자체 출연연" for a research institute funded by a local government
    + "중소기업" for a small or medium enterprise, "중견기업" for a middle-standing enterprise, and "대기업" for a company in neither type
    + "공기업" for a public enterprise, "병원" for a hospital-level medical institution, and "전문연" for a specialized production technology research institute
    + "기타" for an institution in none of the categories above
- (연구개발과제 실무담당자 / working-level contact) The person at the lead R&D institution who takes part in the project, understands the R&D content, and can hold working-level consultations with the specialized agency
- (Signature of the head of the institution) Sealed by electronic signature. At application, the head of the lead R&D institution. At the agreement, the heads of the lead R&D institution, the joint R&D institutions, and the commissioned R&D institutions

## Summary

- Write the summary within 5 pages
- (Items the researcher does not fill in directly) 사업명, 내역사업명, 총괄연구개발 식별번호, 연구개발과제번호, 연구개발과제 유형, 연구개발과제 특성
- (기술분류, 총괄연구개발명, 연구개발과제명, 전체 연구개발기간, 총 연구개발비) Enter the same content as on the cover
- (연구개발단계 / R&D stage) Mark the stage that matches the project
    + 기초연구단계 (basic research) is a theoretical or experimental research stage that seeks new knowledge about phenomena and observable facts without a particular application or business as its direct goal
    + 응용연구단계 (applied research) is an original research stage that uses the knowledge of basic research to gain new scientific knowledge, mainly for a practical purpose
    + 개발연구단계 (development research) is a systematic research stage that uses knowledge from basic research, applied research, and practical experience to produce new products, devices, or services, or to substantially improve what is already produced or installed
    + 기타 (other) is the case that fits none of the three stages above
- (기술성숙도 / technology readiness level) The maturity of a specific technology (material, part, device, system, and so on). Choose the matching level among the 9 levels in view of the final R&D goals, content, and final result. Only projects that aim to develop a specific technology fill this in
    + The basic research stage is level 1 (기초 이론ㆍ실험) and level 2 (실용 목적의 아이디어, 특허 등 개념 정립)
    + The experiment stage is level 3 (연구실 규모의 기본성능 검증) and level 4 (연구실 규모의 소재ㆍ부품ㆍ시스템 핵심성능 평가)
    + The prototype stage is level 5 (확정된 소재ㆍ부품ㆍ시스템 시작품 제작 및 성능 평가) and level 6 (시범규모의 시작품 제작 및 성능 평가)
    + The productization stage is level 7 (신뢰성평가 및 수요기업 평가) and level 8 (시험제품 인증 및 표준화)
    + The commercialization stage is level 9 (사업화)
- (연구개발과제 유형, 특성 / project type and characteristics) The type the central administrative agency classified and the characteristics it stated in the announcement
- (연구개발 목표 / R&D goals) About 500 Korean characters
- (연구개발 내용 / R&D content) About 1,000 Korean characters
- (연구개발성과 활용계획 및 기대효과) Enter the users of the R&D results, how they are used, the economic ripple effects, and so on in about 500 Korean characters
    + A project that aims to build research facilities and equipment enters the performance management and self-sustaining operation plan that use the facilities and equipment, the management and operation plan for revenue, and so on

## Body

- Within the range that includes the information the items require, the body may add items, change their order and composition, and use separate attachments according to the nature of the project
- (연구개발과제의 필요성) The domestic and international status related to the project, the problems, the outlook, the need for domestic R&D, the link with government policy, the fit with the grounds and implementation plan of the program, and so on
- (연구개발과제의 최종 목표) Qualitative or quantitative goals for the knowledge, technology (or process), and so on to be developed
- (연구개발과제의 단계별 목표) Goals per stage for a project with stages
- (연구개발과제의 내용) The knowledge, technology, and so on to be developed
- (연구개발과제 수행일정 및 주요 결과물) The main schedule and the results that can be confirmed at each point of the schedule
- (연구개발과제의 추진전략ㆍ방법) The R&D methodology (approach) to apply to reaching the goals, such as securing and protecting intellectual property rights, introducing technology, using experts, using R&D services, and cooperating with other institutions. A project in the basic research stage may write it briefly
- (연구개발과제의 추진체계) Express the implementation structure, methods, and procedures of the project as a diagram. A project with stages divides it by stage
- (연구개발성과의 활용방안) The R&D results expected from the project, their fields of use, and the ways to use them
- (연구개발성과의 기대효과) Expected effects and ripple effects in the scientific and technological, economic and industrial, and social aspects
- (연구개발성과의 사업화 전략 및 계획) Only applicable projects write it, and the items are chosen to fit the nature of the project
    + 국내외 시장 동향 is the market trend directly related to the technology or product to be developed
    + 국내외 시장규모 및 수출입 현황 is the market size at present and the expected size at a set point after the project ends, the import and export status, and so on, divided into domestic and overseas
    + 국내외 주요 수요처 현황 is the customer names, country names, demand volume, related products, and so on
    + 국내외 경쟁기관 및 기술 현황 is the competing institutions and the technology status related to the R&D content, divided into domestic and overseas
    + 지식재산권, 표준화 및 인증기준 현황 is the related status, divided into the domestic and overseas holders of intellectual property rights and the competing institutions
    + 표준화 전략 is the domestic and international standardization strategy related to the technology or product to be developed
    + 사업화 계획 is written per R&D institution. Commercialization strategy (promotion, securing sales channels, sales strategy, and so on), investment plan (the R&D institution's investment for commercialization), production plan, plan to enter overseas markets, and expected effects of commercialization (job creation, economic contribution, contribution to social value, ripple effects in the region, and so on)
- (연구개발 안전 및 보안조치 이행계획) Submitted at the project agreement
    + 안전조치 이행계획 is the designation and operation of a safety officer, safety training, the reporting and action plan when a safety accident occurs, and the response measures and conduct guide for accidents. It includes the plan to comply with the safety standards of the technology, safety inspections during and after the project (daily, regular, special inspections, and so on), and the plan for precision safety diagnosis
    + 보안조치 이행계획 is security training for researchers, security measures for research facilities and the research management system, security measures when the project is performed jointly with foreign persons, institutions, or bodies, measures to prevent and respond to security incidents, and so on. The range of security incidents follows the rules of the relevant system
    + 그 밖의 조치사항 이행계획 is what each project requires on safety and security, such as the status of reports and permits for research facilities that the relevant system sets

## Institution Status and R&D Budget Forms

- (주관연구개발기관 연구책임자 / principal investigator) The principal investigator's personal details, education (most recent first), career, main R&D record, representative papers and books, intellectual property applications and registrations, and overseas support
    + 국외지원사항 (overseas support) is the administrative and financial support received from foreign governments, institutions, and bodies during the R&D period, and the payment received for providing labor, advice, and so on
- (공동연구개발기관 책임자, 위탁연구개발기관 책임자) For the researcher who oversees the work of that institution, enter the same items as for the principal investigator
- (참여연구자 현황 / participating researchers) For researchers taking part in the project: name, nationality, affiliation, position, national researcher number, degree and major, role, new hire category, part-time work category, years of participation, and total participation period
    + The new hire category is "신규(전담)" for new dedicated research staff, "신규(청년의무)" for new youth hires in proportion to the government-funded R&D budget, "신규(청년추가)" for new youth hires made to reduce the R&D institution's cash contribution, "신규(기타)" for other new hires, and "기존" for existing staff
    + The part-time work category is "시간" for working within 15 to 35 hours a week to prevent a career break caused by childcare, and "실습" for a trainee researcher
    + A trainee researcher is an undergraduate student of a university that is a joint R&D institution who takes part, during vacation, in a project whose lead R&D institution is a small, medium, or middle-standing enterprise
    + For the years of participation, mark "○" for every year with at least one month of participation
- (연구지원인력 현황 / research support staff) For staff who support the project and receive personnel costs from its direct costs: name, nationality, affiliation, position, degree and major, role, years of support, and total support period
- (연구개발기관이 아닌 관계 기관) Only institutions that bear part of the R&D budget without using it (local governments, beneficiary institutions, and so on) and institutions that need the R&D information without using the R&D budget fill this in
- (연구개발기관 연구개발 실적) Only applicable projects write it, and the items are chosen to fit the nature of the project. All records cover the last 5 years
    + 지식재산권 출원 및 등록 현황 is the owner, title, country of application or registration, application or registration number, and application or registration date of intellectual property rights related to the project
    + 주요 수행 실적 is the record of performing R&D projects of national R&D programs
    + 기술이전 실적 is the record of transferring R&D results of national R&D programs
    + 사업화 실적 is the record of commercializing R&D results of national R&D programs
- (연구시설ㆍ장비 보유현황) The research facilities and equipment held that will be used for the project
- (연구개발기관 일반 현황) Can be written in connection with a company information database. A non-profit institution omits rows 5 to 15
- (연구개발비 지원ㆍ부담계획) The R&D budget the government funds, the R&D budget the R&D institutions bear, and so on, divided into cash and in-kind. Choose the institution role among 주관, 공동, and 위탁
- (연구개발비 사용계획) Enter the totals per R&D budget item, divided by R&D institution, by year, and by R&D institution and year
- (연구시설ㆍ장비 구축계획) The plan to build the research facilities and equipment that will be used for the project
- (연구시설ㆍ장비 운영ㆍ활용계획) The plan to use the research facilities built through the project. "기존" for a facility whose construction is finished before the R&D period starts, and "신규" for a facility whose construction is finished during the R&D period
- (성과지표 및 목표치 / performance indicators and target values) Performance indicators and target values for the R&D results registered or deposited with the dedicated agency and for the R&D results that follow from the nature of the project. The targets of registration and deposit follow the rules of the relevant system
- (결과물의 성능지표 / technical indicators of the result) Write the main performance as figures in view of the nature of the project and the characteristics of its field
- (평가방법 및 평가환경 / evaluation method and environment) Reliability is the precondition. Use test reports or confirmations from accredited bodies, demand company evaluations, and so on, and when self-evaluation is used, present objective material that proves its reliability

## Annexed Form

- When the lead R&D institution oversees R&D projects related to each other, write the umbrella R&D plan (총괄연구개발계획서) and annex it
- For the umbrella R&D and for each R&D project, enter the goals and content, the evaluation criteria and methods, the status of R&D institutions and researchers, and the R&D budget in the same composition
- ((연구)책임자) For the lead R&D institution, the name of the principal investigator. For joint and commissioned R&D institutions, the name of the researcher who oversees the work
