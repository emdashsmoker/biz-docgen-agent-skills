# Changelog

Dates are in UTC.

날짜는 UTC 기준으로 표기

<!--
Changelog rules
- (Timing) Record each pull request right after it is merged into main.
- (Scope) Check all main history since the last commit that changed CHANGELOG.md and record every merge that is still missing.
- (History command) TZ=UTC git log --first-parent --date=format-local:%Y-%m-%d origin/main
- (Date) Use the UTC date of the merge commit in YYYY-MM-DD format.
- (Date order) Keep the newest date at the top.
- (Entry unit) Write one entry for each change that users can notice.
- (Grouping) Combine same-day pull requests on the same topic into one entry and list every pull request number.
- (Splitting) Split a pull request that contains unrelated changes into separate entries.
- (Skill header) Group the entries of each date under ### headers named after the folders under skills/. Use ### Common for repository-wide changes and changes that apply to every skill. Repeat a change that applies to several skills under each of their headers.
- (Entry order) Put the Common header first and sort the other headers by skill folder name. List the entries under each header in pull request order.
- (English entries) List the English entries first under each header with the "-" bullet.
- (Korean entries) Leave one blank line after the English entries and list the same changes in the same order with the "*" bullet so that they render as a separate list.
- (English format) - Description that starts with the change type verb (#PR number)
- (Korean format) * Korean noun-ending description that ends with the change type word (#PR number)
- (Korean style) Write each Korean entry in formal note style as a simple sentence (단문) with a noun ending. Keep one subject-predicate relation per entry, turn other clauses into noun phrases, and split an entry that carries two messages. Avoid colloquial expressions and placeholder nouns such as 것, 곳, 거, 셈 and 부분.
- (Change types) Added (추가), Changed (변경), Fixed (수정), Removed (삭제), Action needed (필요)
- (Include) Changes to skill outputs, usage steps, or installation.
- (Exclude) Typo and wording fixes, demo image replacements, README changes unrelated to installation, internal refactoring without behavior changes, and commits that only change CHANGELOG.md.
- (Push) Commit on top of the latest main and push directly to main.
-->

## 2027-01-01

### Common
- Added plugin marketplaces that install each skill with a command (`.claude-plugin/marketplace.json` for Claude Code and Codex, `.github/plugin/marketplace.json` for GitHub Copilot) (#257)
- Added install commands for Claude Code, Codex, GitHub Copilot and Antigravity to the README (#257)
- Added a marketplace file in the Codex format (`.agents/plugins/marketplace.json`), which Codex reads in place of `.claude-plugin/marketplace.json` (#258)

* 스킬별 명령어 설치를 지원하는 플러그인 마켓플레이스 추가 (Claude Code와 Codex용 `.claude-plugin/marketplace.json`, GitHub Copilot용 `.github/plugin/marketplace.json`) (#257)
* README에 Claude Code, Codex, GitHub Copilot, Antigravity용 설치 명령어 추가 (#257)
* Codex 전용 형식의 마켓플레이스 파일 `.agents/plugins/marketplace.json` 추가 (Codex는 `.claude-plugin/marketplace.json` 대신 이 파일을 사용) (#258)

## 2026-12-31

### Common
- Added a plugin package (`-plugin.zip`) for the Korean and English editions of every skill, with a manifest for the Agent Plugins standard (`plugin.json`) and one for Claude (`.claude-plugin/plugin.json`) (#254)
- Changed the source location of every skill from `ko/<skill name>/` to `ko/skills/<skill name>/` so that `ko/` and `en/` can be installed as plugin folders (same for `en/`) (#254)
- Action needed: replace links to the old source folders with the new path (#254)
- Added a plugin in `plugins/` that installs every skill together (#256)

* 모든 스킬의 한국어판과 영어판에 플러그인 패키지(`-plugin.zip`) 추가 (Agent Plugins 표준용 `plugin.json`과 Claude용 `.claude-plugin/plugin.json` 포함) (#254)
* `ko/`와 `en/`의 플러그인 폴더 설치를 위해 모든 스킬의 소스 위치를 `ko/스킬 이름/`에서 `ko/skills/스킬 이름/`으로 변경 (`en/`도 동일) (#254)
* 기존 소스 폴더 링크의 새 경로 교체 필요 (#254)
* 모든 스킬을 함께 설치하는 플러그인을 `plugins/`에 추가 (#256)

## 2026-12-30

### ieum-deck
- Added a source placement choice to the kickoff questions (slide bottom as the default, under each element with one source per line, under each element run on) (#253)
- Added lint checks for sources written per element (FAIL for a source where the build does not typeset it, WARN for a source repeated on one slide of an under-element deck) (#253)
- Changed kickoff items 22 to 24 to items 23 to 25 (#253)

* 착수 질의에 출처 표시 위치 선택지 추가 (최하단 표시(기본), 요소 아래 표시(출처별 줄바꿈), 요소 아래 표시(이어 쓰기)) (#253)
* 요소별 출처의 lint 검사 추가 (조판되지 않는 자리의 출처는 FAIL, 요소 아래 표시 덱의 한 슬라이드에 중복 기재한 출처는 WARN) (#253)
* 착수 질의 22번부터 24번까지의 번호를 23번부터 25번으로 변경 (#253)

## 2026-12-28

### juja-builder
- Fixed the rule that made every □ heading of R&D plans a sentence (sentence type for sections such as necessity and implementation strategy, keyword type for sections such as goals, implementation structure and schedule) (#252)
- Fixed the rule that made every □ heading in the diagnosis and preliminary diagnosis sections of pre-diagnosis reports a judgment statement (type chosen per subsection, conclusions of hypotheses as judgment statements in subsections such as implications and diagnosis) (#252)
- Fixed the table of contents of planning reports that asked for one judgment statement per section (the column of `00_기획설계.md` renamed to 대표 □ 제목, judgment statements for argument sections, keyword type for descriptive sections) (#252)
- Fixed the deck conversion rule that turned every slide headline into a judgment statement (headlines of descriptive sections become a keyword-type □ heading and a ❍ that holds the gist) (#252)
- Changed the □ headings of the requirement implementation and methodology sections of IT project proposals to the keyword type (the conclusion and the work change on the label line of (구현 방안), the effect of an adjustment in the first ❍) (#252)

* 연구개발계획서의 모든 □ 제목을 문장형으로 작성하게 한 규칙 수정 (필요성과 추진전략 등의 절은 문장형, 목표와 추진체계 및 수행일정 등의 절은 키워드형) (#252)
* 사전진단보고서의 진단 절과 예비 진단 절 전체에 판단문을 사용하게 한 규칙 수정 (항 단위로 문체 선택, 가설의 결론은 시사점과 진단 등의 항에서 판단문으로 서술) (#252)
* 기획보고서 목차 표에서 절마다 판단문을 요구한 규칙 수정 (`00_기획설계.md`의 열 이름을 대표 □ 제목으로 변경, 논증 절은 판단문, 정리 절은 키워드형) (#252)
* 발표자료 변환에서 모든 헤드라인을 판단문으로 전환하게 한 규칙 수정 (정리 절의 헤드라인은 키워드형 □ 제목과 요지 ❍로 작성) (#252)
* 정보화 사업 제안서의 요구사항 구현 절과 방법론 절의 □ 제목을 키워드형으로 변경 (구현 방안의 결론과 업무 변화는 (구현 방안) 라벨 줄에, 절차 조정의 효과는 첫 ❍에 서술) (#252)

## 2026-12-25

### blockwriter
- Changed the request to make an image again to give the location, the current state and a target state in the positive form (#251)

* 검수를 통과하지 못한 이미지의 재의뢰 내용을 위치, 현재 상태, 긍정형 목표 상태로 변경 (#251)

### ieum-deck
- Added a name check to the in-depth review and to the self-review of pre-diagnosis reports (a repeated name uses the wording of the reader or is spelled out with the criteria that determined it) (#250)
- Changed the notation rule for gap analysis (the methodology keeps the name, and slides state the analyzed content in positive form such as 핵심이슈 도출) (#250)
- Changed the defect record of the in-depth review and of the self-review of pre-diagnosis reports to give the slide ID, the current state and a target state in the positive form (defects that share a target state merged) (#251)
- Changed the request to make an image again to give the location, the current state and a target state in the positive form (#251)

* 심층 검토와 사전진단보고서 자체 검토의 명칭 확인 항목 추가 (반복되는 명칭은 독자가 사용하는 표기로 기재, 그러한 표기가 없는 대상은 풀어 쓴 서술과 그 대상을 정한 기준으로 기재) (#250)
* 갭 분석의 표기 기준 변경 (방법론의 이름은 유지, 슬라이드에는 분석한 내용을 핵심이슈 도출 등 긍정형 표현으로 기재) (#250)
* 심층 검토와 사전진단보고서 자체 검토의 결함 기록 내용을 슬라이드 ID, 현재 상태, 긍정형 목표 상태로 변경 (목표 상태가 동일한 결함은 통합) (#251)
* 검수를 통과하지 못한 이미지의 재의뢰 내용을 위치, 현재 상태, 긍정형 목표 상태로 변경 (#251)

### juja-builder
- Added the wording check to `check all` of pre-diagnosis reports and planning reports (prohibited expressions as FAIL, sentence warnings as WARN) (#250)
- Added expressions used only in design files to `check tone` of pre-diagnosis reports and planning reports (뿌리 질문, 지지 조건, 반증 조건 and so on as FAIL, with terms registered in the RFP terms table exempt) (#250)
- Added a review record check to `check all` of pre-diagnosis reports and planning reports (`check review`, with a manuscript file without a review record as FAIL) (#250)
- Action needed: write one line `- (검토) file name, target state and corrections made` per manuscript file under `## 수동 기록` of `05_점검기록.md` before building existing pre-diagnosis report and planning report workspaces (#250)
- Changed `05_점검기록.md` to list every position of the sentence warnings for all output types (the screen output keeps three positions per label and a count of the rest) (#250)
- Added a name check to Reader-Perspective Writing (a repeated name uses the wording of the reader or is spelled out with the criteria that determined it) (#250)
- Changed the deletion test to cover sentences and tables that explain the document structure (#250)
- Changed review results from a list of problems to the target state of the manuscript (the cap of five findings per round removed, the review ending when every target state is met) (#250)
- Changed the self-review of pre-diagnosis reports and planning reports to a review of each file followed by a review of the whole document (#250)
- Changed the independent review to two separate reviewers (a reader vocabulary review without design files, a logic and design conformity review with design files) (#250)
- Added completion conditions that apply to all output types before delivery (#250)
- Changed the notation rule for gap analysis (the methodology keeps the name, and manuscripts state the analyzed content in positive form such as 핵심이슈 도출) (#250)
- Changed the request to make an image again to give the location, the current state and a target state in the positive form (#251)

* 사전진단보고서와 기획보고서 `check all`의 워딩 점검 추가 (금지 표현은 FAIL, 문장 경고는 WARN) (#250)
* 사전진단보고서와 기획보고서 `check tone`의 설계 파일 전용 표현 점검 추가 (뿌리 질문, 지지 조건, 반증 조건 등은 FAIL, RFP 용어 표에 등록한 용어는 제외) (#250)
* 사전진단보고서와 기획보고서 `check all`의 검토 기록 점검 추가 (`check review`, 검토 기록이 없는 원고 파일은 FAIL) (#250)
* 기존 사전진단보고서와 기획보고서 작업폴더의 build 전 `05_점검기록.md`의 `## 수동 기록` 절에 원고 파일마다 `- (검토) 파일명 목표 상태와 수정 내용` 줄 기재 필요 (#250)
* `05_점검기록.md`의 문장 경고 기록을 모든 산출 유형에서 전체 위치 기록으로 변경 (화면 출력은 라벨마다 위치 3건과 나머지 건수를 유지) (#250)
* 독자 관점 서술의 명칭 확인 기준 추가 (반복되는 명칭은 독자가 쓰는 표기로 기재, 그러한 표기가 없는 대상은 풀어 쓴 서술과 그 대상을 정한 기준으로 기재) (#250)
* 삭제 테스트의 대상을 문서의 구성을 설명하는 문장과 표까지 확대하도록 변경 (#250)
* 검토 결과의 기재 방식을 문제 나열에서 원고의 목표 상태로 변경 (한 회차 지적 5건 상한 삭제, 목표 상태를 모두 충족하면 검토 종료) (#250)
* 사전진단보고서와 기획보고서의 자체 검토를 파일별 검토와 문서 전체 검토의 순서로 변경 (#250)
* 독립 검토의 검토자를 둘로 구분하도록 변경 (설계 파일을 전달하지 않는 독자 어휘 검토, 설계 파일을 전달하는 논리와 설계 부합 검토) (#250)
* 모든 산출 유형에 적용하는 납품 전 완료 조건 추가 (#250)
* 갭 분석의 표기 기준 변경 (방법론의 이름은 유지, 원고에는 분석한 내용을 핵심이슈 도출 등 긍정형 표현으로 기재) (#250)
* 검수를 통과하지 못한 이미지의 재의뢰 내용을 위치, 현재 상태, 긍정형 목표 상태로 변경 (#251)

## 2026-12-22

### blockwriter
- Added rules for the images the user provides (the purpose of each image identified first, images that explain the request used as reference only, a selection request answered with images that support the text and match its terms and values, a handling proposed for an image without a matching place) (#247)
- Changed the image collection item of the step 1 plan questions to image extraction and collection (off by default, extraction only, collection only or both, with the extraction of images from submitted HWPX, DOCX, PPTX and PDF materials in references/images.md and only the candidates the user adopts inserted) (#247)
- Added the 그림 크기 (figure size) item to adjustment lines (`(조판 조정: 그림 크기 -10)` typesets the next figure at 90% of its base size in HWPX and DOCX, used for a figure whose size the user asked to change or a figure on a page with a page fill defect, with every adjusted figure checked in the rendered PNGs for a natural look) (#248)
- Added lint notices for figure lines that print as text (a size attribute attached, parentheses in the path) (#248)

* 유저가 제공한 이미지의 처리 기준 추가 (이미지별 용도의 우선 파악, 요청을 설명하는 이미지의 참고 자료 사용, 선별 요청 시 본문의 서술과 용어와 수치에 맞는 이미지 선별, 본문과 연결되는 위치가 없는 이미지의 처리 제안) (#247)
* 1단계 기획안 질문의 이미지 수집 항목을 이미지 추출과 수집 항목으로 변경 (기본 미적용, 추출만 적용, 수집만 적용, 모두 적용 중 선택, 제출한 HWPX와 DOCX와 PPTX와 PDF에 수록된 이미지의 추출 절차는 references/images.md, 유저가 채택한 후보만 삽입) (#247)
* 조판 조정 줄의 그림 크기 항목 추가 (`(조판 조정: 그림 크기 -10)`은 HWPX와 DOCX에서 바로 다음 그림을 기준 크기의 90%로 조판, 유저가 크기를 요청한 그림과 쪽 채움의 결함을 확인한 쪽의 그림에 사용, 조정한 그림은 렌더 PNG에서 모두 열람하여 자연스러운지 확인) (#248)
* 글자로 출력되는 그림 줄의 린트 알림 추가 (크기 속성을 붙인 줄, 경로에 괄호가 든 줄) (#248)

### ieum-deck
- Added rules for the images the user provides (the purpose of each image identified first, images that explain the request used as reference only, a selection request answered with images that support the slide and match its terms and values, a handling proposed for an image without a matching slide) (#247)
- Changed kickoff question 24 from image collection to image extraction and collection (off by default, extraction only, collection only or both, with the candidates extracted from the submitted materials presented together with the storyline and only the adopted ones inserted) (#247)

* 사용자가 제공한 이미지의 처리 기준 추가 (이미지별 용도의 우선 파악, 요청을 설명하는 이미지의 참고 자료 사용, 선별 요청 시 슬라이드의 내용과 용어와 수치에 맞는 이미지 선별, 연결되는 슬라이드가 없는 이미지의 처리 제안) (#247)
* 착수 질의 24번의 이미지 수집 항목을 이미지 추출과 수집 항목으로 변경 (기본 미적용, 추출만 적용, 수집만 적용, 모두 적용 중 선택, 제출 자료에서 추출한 후보를 storyline과 함께 제시, 사용자가 채택한 후보만 삽입) (#247)

### juja-builder
- Added rules for the images the user provides (the purpose of each image identified first, images that explain the request used as reference only, a selection request answered with images that support the text and match its terms and values, a handling proposed for an image without a matching place) (#247)
- Changed the image collection item of the kickoff questions to image extraction and collection (off by default, extraction only, collection only or both, with the candidates extracted from the submitted materials included in the approval request that first presents the table of contents) (#247)
- Changed the default figure source to the image files the user provides for insertion, with source images and diagram captures of deck pages added in work where image extraction is applied (#247)
- Fixed the missing merging with omission choice in the source footnote inheritance row of the planning design and diagnosis file templates (#248)
- Added the 그림 크기 (figure size) item to adjustment lines (`(조판 조정: 그림 크기 -10)` typesets the next figure at 90% of its base size in HWPX and DOCX, used for a figure whose size the user asked to change or a figure on a page with a page fill defect, with every adjusted figure checked in the rendered PNGs for a natural look) (#248)
- Added lint notices for figure lines that print as text (a size attribute attached, parentheses in the path) (#248)
- Fixed the missing same-page footnote cleanup entry in the planning design, diagnosis and project design file templates (#249)

* 유저가 제공한 이미지의 처리 기준 추가 (이미지별 용도의 우선 파악, 요청을 설명하는 이미지의 참고 자료 사용, 선별 요청 시 본문의 서술과 용어와 수치에 맞는 이미지 선별, 본문과 연결되는 위치가 없는 이미지의 처리 제안) (#247)
* 착수 질의의 이미지 수집 항목을 이미지 추출과 수집 항목으로 변경 (기본 미적용, 추출만 적용, 수집만 적용, 모두 적용 중 선택, 제출 자료에서 추출한 후보를 목차를 처음 제시하는 승인 요청에 포함) (#247)
* 그림의 기본 원천을 유저가 삽입용으로 제공한 이미지 파일로 변경 (이미지 추출을 적용한 작업에는 원본 이미지와 발표자료 쪽의 도식 캡처 추가) (#247)
* 기획 설계와 진단서 양식의 출처 각주 상속 행에서 누락된 통합 생략 선택지 수정 (#248)
* 조판 조정 줄의 그림 크기 항목 추가 (`(조판 조정: 그림 크기 -10)`은 HWPX와 DOCX에서 바로 다음 그림을 기준 크기의 90%로 조판, 유저가 크기를 요청한 그림과 쪽 채움의 결함을 확인한 쪽의 그림에 사용, 조정한 그림은 렌더 PNG에서 모두 열람하여 자연스러운지 확인) (#248)
* 글자로 출력되는 그림 줄의 린트 알림 추가 (크기 속성을 붙인 줄, 경로에 괄호가 든 줄) (#248)
* 기획 설계, 진단서, 과제설계서 양식에서 누락된 쪽 중복 각주 정리 항목 수정 (#249)

## 2026-12-21

### blockwriter
- Added the image generation item to the plan questions of step 1 (off by default, asked in one pass with the production location, the diagram style (flat, dimensional or a user-designated means), diffusion model images (a placeholder with the prompt or generation through an external route), the diffusion model range and the image color, with the procedure in references/images.md and the production standards in references/image-flat.md, references/image-dimensional.md and references/image-diffusion.md) (#246)
- Added the image collection item to the plan questions of step 1 (off by default, asked with the collection location, collecting images from primary sources whose usage terms permit insertion and recording them in a collection list, with the criteria in references/images.md) (#246)

* 1단계 기획안 질문의 이미지 생성 항목 추가 (기본 미적용, 이미지 제작 위치와 도해 스타일(플랫, 입체적, 유저 지정 수단)과 확산모델 이미지(프롬프트를 담은 자리 표시, 외부 경로 생성)와 확산모델 표현 범위와 이미지 색을 한 번에 질문, 절차는 references/images.md, 제작 기준은 references/image-flat.md와 references/image-dimensional.md와 references/image-diffusion.md) (#246)
* 1단계 기획안 질문의 이미지 수집 항목 추가 (기본 미적용, 이미지 수집 위치를 함께 질문, 사용 조건이 삽입을 허락하는 1차 자료의 이미지를 수집하여 수집 목록에 기록, 기준은 references/images.md) (#246)

### ieum-deck
- Added trace tags that show the original location of each slide below the chapter tracker of the band (requirement IDs and names such as `(요구사항) SFR-001 통합 인증 체계 구축`, or the contents items and pages of the original plan, set with `meta.trace`, composed from `meta.rfp.tasks`, with `traceTag` for direct text, `tracePages` for a narrower page range, a build warning for text over one line and lint checks of the registered items) (#245)
- Added references/it-project.md for IT project decks (structure units for informatization planning, requirements definition, system build, and operation and maintenance, requirement matching, structure by type and writing criteria, with the requirements definition skeleton in references/methods.md) (#245)
- Added references/rnd-plan.md for R&D plan presentations (project nature, plan matching, design checks, content criteria per chapter, terms and project plans that borrow the R&D plan form, with the R&D plan presentation section of references/methods.md pointing to it) (#245)
- Added footnote superscripts as a choice of kickoff question 17 (`meta.footnoteRef`, `[^N]` in the body typeset as the superscript `N)` that matches the number of the slide footnote, off by default, with lint checks of the mark targets) (#245)
- Changed the term custom slide to extracted slide and references/custom-slides.md to references/extracted-slides.md (identifiers such as `own:N` and `meta.ownDeck` unchanged, with guidance for requests to apply a company style) (#245)
- Added the image generation choice as kickoff question 23 (off by default, asked in one pass with the production location, the diagram style (flat, dimensional or a user-designated means), diffusion model images (a placeholder with the prompt or generation through an external route), the diffusion model range and the image color, with the procedure in references/images.md and the production standards in references/image-flat.md, references/image-dimensional.md and references/image-diffusion.md) (#246)
- Added the image collection choice as kickoff question 24 (off by default, asked with the collection location, collecting images from primary sources whose usage terms permit insertion and recording them in a collection list, with the criteria in references/images.md) (#246)

* 슬라이드의 원문 위치를 밴드의 장 추적기 아래에 표시하는 대응 표기 추가 (`(요구사항) SFR-001 통합 인증 체계 구축` 형태의 요구사항 고유번호와 명칭이나 계획서 원본의 목차 항목과 쪽, `meta.trace`로 지정, `meta.rfp.tasks` 등재 내용으로 조판, 직접 지정용 `traceTag`, 쪽 범위용 `tracePages`, 한 줄 초과 빌드 경고, 등재 항목 lint 검사 포함) (#245)
* 정보화 사업 발표자료용 references/it-project.md 추가 (정보화 기획, 요건 정의, 시스템 구축, 운영 및 유지관리의 구성 단위, 요구사항 대응, 유형별 구성, 서술 기준, references/methods.md의 요건 정의 골격 포함) (#245)
* 연구개발계획 발표용 references/rnd-plan.md 추가 (과제 성격, 계획서 대응, 설계 점검, 장별 내용 기준, 용어, 연구개발계획서 양식을 준용한 사업계획서, references/methods.md의 연구개발계획 발표 절에서 안내) (#245)
* 착수 질의 17번의 선택지에 주석 위첨자 추가 (`meta.footnoteRef`, 본문의 `[^N]`을 슬라이드 각주 번호와 대응하는 위첨자 `N)`으로 조판, 기본값 미적용, 지정 대상 lint 검사 포함) (#245)
* 커스텀 슬라이드 용어를 추출 슬라이드로 변경 (references/custom-slides.md는 references/extracted-slides.md로 변경, `own:N`과 `meta.ownDeck` 등 식별자 유지, 자사 서식 적용 요청의 안내 기준 포함) (#245)
* 착수 질의 23번의 이미지 생성 항목 추가 (기본 미적용, 이미지 제작 위치와 도해 스타일(플랫, 입체적, 사용자 지정 수단)과 확산모델 이미지(프롬프트를 담은 자리 표시, 외부 경로 생성)와 확산모델 표현 범위와 이미지 색을 한 번에 질의, 절차는 references/images.md, 제작 기준은 references/image-flat.md와 references/image-dimensional.md와 references/image-diffusion.md) (#246)
* 착수 질의 24번의 이미지 수집 항목 추가 (기본 미적용, 이미지 수집 위치를 함께 질의, 사용 조건이 삽입을 허락하는 1차 자료의 이미지를 수집하여 수집 목록에 기록, 기준은 references/images.md) (#246)

### juja-builder
- Added the image generation item to the kickoff questions (off by default, asked in one pass with the production location, the diagram style (flat, dimensional or a user-designated means), diffusion model images (a placeholder with the prompt or generation through an external route), the diffusion model range and the image color, with the procedure in references/extras.md and the production standards in references/image-flat.md, references/image-dimensional.md and references/image-diffusion.md) (#246)
- Added the image collection item to the kickoff questions (off by default, asked with the collection location, collecting images from primary sources whose usage terms permit insertion and recording them in a collection list, with the criteria in references/extras.md) (#246)

* 착수 질의의 이미지 생성 항목 추가 (기본 미적용, 이미지 제작 위치와 도해 스타일(플랫, 입체적, 유저 지정 수단)과 확산모델 이미지(프롬프트를 담은 자리 표시, 외부 경로 생성)와 확산모델 표현 범위와 이미지 색을 한 번에 질의, 절차는 references/extras.md, 제작 기준은 references/image-flat.md와 references/image-dimensional.md와 references/image-diffusion.md) (#246)
* 착수 질의의 이미지 수집 항목 추가 (기본 미적용, 이미지 수집 위치를 함께 질의, 사용 조건이 삽입을 허락하는 1차 자료의 이미지를 수집하여 수집 목록에 기록, 기준은 references/extras.md) (#246)

## 2026-12-20

### blockwriter
- Fixed table merges in HWPX and DOCX output (a `^` cell outside the label column range, a merge that spans several rows and columns, and a table whose column disappears after merging) (#241)
- Changed DOCX output to turn off widow and orphan control, so that paragraphs break at the page end in the same way as in HWPX output (#241)
- Added a lint for bullet lines without text (#241)
- Changed the `render` notice for a heading left at the end of a page to an INFO line when the next paragraph holds content, because the heading carries keep-with-next (#241)
- Changed the use of `---` page breaks to the end of independent units such as the cover and summary, with no page break line on top of a chapter or section start that typesetting already breaks (#241)
- Added the one-line setting: the `한 줄` item of an adjustment line fits a paragraph, table cells and the unit, source and note rows on one line, with table targets named by column numbers, row numbers and attached row names (HWPX stores the one-line setting of Hangul and DOCX a calculated character width ratio, and `build` warns on a large squeeze) (#242)
- Added the `--keep-next on|off` build option that removes keep-with-next from the heading and □ styles of the built-in forms, with a `render` WARN line for page-end headings of a document with the setting off (#242)
- Added the `--widow-orphan` build option that turns on widow and orphan control for the heading and body level styles of the built-in forms, with a `render` INFO line for a paragraph that has one line apart (#242)
- Added the `--footnote-space` build option that puts one space after the footnote number and aligns the second line with a hanging indent calculated per number (#242)
- Changed DOCX footnotes to write the text right after the number as in HWPX, without the tab after the number (#242)
- Added step 1 questions for footnote spacing, the one-line setting, keep with next, and widow and orphan control (#242)
- Changed the sub-options (line tidying margin, page bottom margin and its use) to be asked together with their parent question (#242)
- Added guidance to check the formatting around a place and its role before filling a form or applying the formatting of another document (#242)
- Changed the top and bottom cell margins of the transparent table that holds a figure to the same value as its left and right margins (about 1.8mm, earlier about 0.5mm) in HWPX and DOCX output (#243)

* HWPX와 DOCX 조판의 표 병합(상위 라벨 열 구간 밖의 `^` 칸, 여러 행과 열에 걸친 병합, 병합으로 열이 사라지는 표) 수정 (#241)
* DOCX 조판의 외톨이줄 보호를 HWPX 조판과 같은 꺼짐으로 변경 (#241)
* 내용 없는 계위 줄의 린트 추가 (#241)
* 다음 문단에 내용이 있는 쪽 끝 제목의 `render` 알림을 INFO 줄로 변경 (#241)
* `---` 쪽 나눔의 자리를 표지와 요약 같은 독립된 단위의 끝으로 변경 (#241)
* 문단, 표의 칸(열 번호와 행 번호 지정), 단위 행과 출처 행과 주석 행을 한 줄에 담는 조판 조정 줄의 `한 줄` 항목 추가 (HWPX는 한/글의 한 줄로 입력 설정, DOCX는 계산한 장평으로 기록) (#242)
* 내장 양식의 제목과 □ 스타일에서 다음 문단과 함께 설정을 해제하는 `--keep-next on|off` 옵션과 설정을 끈 문서의 쪽 끝 제목 `render` WARN 줄 추가 (#242)
* 내장 양식의 제목과 본문 계위 스타일에 외톨이줄 보호를 켜는 `--widow-orphan` 옵션과 한 줄만 떨어진 문단의 `render` INFO 줄 추가 (#242)
* 각주 번호 뒤에 빈칸 1칸을 두고 번호별 내어쓰기로 둘째 줄을 맞추는 `--footnote-space` 옵션 추가 (#242)
* DOCX 각주의 문구를 HWPX와 같이 번호 뒤에 붙여 쓰는 방식으로 변경 (번호 뒤 탭 삭제) (#242)
* 1단계 질문에 각주 띄어쓰기, 한 줄로 입력, 다음 문단과 함께, 외톨이줄 보호 추가 (#242)
* 하위 선택지(줄 정리 여유, 쪽 아래 여유와 그 적용)의 질문 시점을 상위 질문과 같은 시점으로 변경 (#242)
* 양식의 빈칸 채우기와 다른 문서의 서식 적용 전에 앞뒤 서식과 자리의 역할을 확인하는 지침 추가 (#242)
* HWPX와 DOCX 조판에서 그림을 담는 투명 표의 그림 셀 위아래 여백을 좌우 여백과 같은 값(약 1.8mm, 기존 약 0.5mm)으로 변경 (#243)

### juja-builder
- Added the R&D plan document type to the ko skill (`init --kind rnd`, references/rnd-plan.md, the design file assets/rnd-design.md and the example forms in assets/rnd-example; consulting-type R&D tasks are written with the proposal type) (#240)
- Added R&D plan writing rules for unit titles, institution labels and order, sub-project and single-institution layouts, alternative plans written as positive strategies, and indicator targets that comply with the RFP baseline (#240)
- Changed the logic model in references/methods.md to one eight-box layout (#240)
- Added a `check volume` warning for bullet lines without text (#240)
- Fixed the page break that was dropped when a table or figure followed a `---` line in HWPX output (#240)
- Changed the `render` notice for headings left at the end of a page to an INFO line that marks an rhwp approximation, because these paragraphs carry keep-with-next (#240)
- Changed the use of `---` page breaks to document structure, such as the end of the cover and summary and the start of attached-form groups (#240)
- Added the R&D plan document type to the en skill (`init --kind rnd`, references/rnd-plan.md, the design file assets/rnd-design.md and the example forms in assets/rnd-example) (#241)
- Changed HWPX and DOCX output to turn off widow and orphan control in every style, so that paragraphs break at the page end line by line (#241)
- Added the `(표 번호: 제외)` directive line that keeps the caption and leaves a table out of the table number count and the list of tables (applied to the attached form tables of the R&D example) (#241)
- Changed the use of `---` page breaks to the end of independent units (the cover, the summary and the form of one person in charge), with no page break line on top of a chapter start that typesetting already breaks (#241)
- Changed implementation strategy judgment statements to end with the value they secure, stated in the affirmative (#241)
- Added two steps to the R&D plan procedure: deciding the task type before `init` and listing the technical terms for the wording dictionary before approval (#241)
- Fixed the self-reference check that matched `본 사업` and `본 연구` inside longer words (#241)
- Added the one-line setting: the `한 줄` item of an adjustment line fits a paragraph, table cells and the unit, source and note rows on one line, with table targets named by column numbers, row numbers and attached row names (HWPX stores the one-line setting of Hangul and DOCX a calculated character width ratio, and `build` warns on a large squeeze) (#242)
- Added the `--keep-next on|off` build option that removes keep-with-next from the band, title and □ styles of the default template, with a `render` WARN line for page-end titles of a document with the setting off (#242)
- Added the `--widow-orphan` build option that turns on widow and orphan control for the title and body level styles of the default template, with a `render` INFO line for a paragraph that has one line apart (#242)
- Added the `--footnote-space` build option that puts one space after the footnote number and aligns the second line with a hanging indent calculated per number (#242)
- Changed DOCX footnotes to write the text right after the number as in HWPX, without the space after the number (#242)
- Added kickoff questions for footnote spacing, the one-line setting, keep with next, and widow and orphan control (#242)
- Changed the sub-options (line tidying margin, page bottom margin and its use) to be asked together with their parent question (#242)
- Added guidance to check the formatting around a place and its role before filling a client template or a designated form (#242)
- Changed the top and bottom cell margins of the transparent table that holds a figure to the same value as its left and right margins (about 1.8mm, earlier about 0.5mm) in HWPX and DOCX output (#243)
- Added the IT project track for proposals on IT planning (ISP, ISMP), system build, and operation and maintenance, with units of work per project type, terminology norms, content models, label sets for requirements and registration rules for technical terms (references/it-project.md) (#244)
- Added a `check wording` FAIL for a requirement ID of the requirement items table that is missing from the manuscripts of its placement section, with a FAIL for row identifiers (R1, W1) on a (요구사항) label line and a WARN for an ID written without its name (proposals) (#244)
- Added a `check tone` WARN line that lists whitelist terms containing flagged vocabulary with their occurrence counts (#244)
- Added the kickoff question rule that presents the choice the RFP requires as the recommended value marked "(RFP 요구)" (#244)
- Added the rule that the judgment statements of one section start and end with different words (#244)

* ko 스킬에 연구개발계획서 유형 추가 (`init --kind rnd`, references/rnd-plan.md, 과제설계서 양식 assets/rnd-design.md, 예시 서식 assets/rnd-example, 컨설팅형 연구개발과제의 제안서 유형 작성) (#240)
* 연구개발계획서의 단위 제목 표기, 기관 라벨과 순서, 세부과제와 단일 기관 전개, 대안 검토의 긍정형 추진전략, RFP 기준치 준수 목표치 규칙 추가 (#240)
* references/methods.md 논리모형의 8칸 단일 구성 변경 (#240)
* `check volume`에 내용 없는 계위 줄의 경고 추가 (#240)
* HWPX 조판에서 `---` 줄 뒤의 표와 그림에 누락된 쪽 나눔 수정 (#240)
* `render` 쪽 끝 제목 알림의 rhwp 근사 표시 INFO 줄 변경 (#240)
* `---` 쪽 나눔의 문서 구조 용도(표지와 요약문의 끝, 부속 서식 묶음의 시작 등) 한정 변경 (#240)
* en 스킬에 연구개발계획서 유형 추가 (`init --kind rnd`, references/rnd-plan.md, 과제설계서 양식 assets/rnd-design.md, 예시 서식 assets/rnd-example) (#241)
* HWPX와 DOCX 조판의 모든 스타일에서 외톨이줄 보호를 꺼짐으로 변경 (#241)
* 캡션을 유지한 채 표를 표 번호 집계와 표 목차에서 제외하는 `(표 번호: 제외)` 지시 줄 추가 (연구개발계획서 예시의 부속 서식 표에 적용) (#241)
* `---` 쪽 나눔의 자리를 독립된 단위(표지, 요약문, 책임자 한 사람의 서식)의 끝으로 변경 (#241)
* 추진전략 판단문의 종결을 확보하는 가치의 긍정형 서술로 변경 (#241)
* 연구개발계획서 절차에 `init` 전의 과제 성격 판별과 승인 전의 기술 용어 목록 제시 추가 (#241)
* 다른 낱말 안의 `본 사업`과 `본 연구`를 탐지하던 자기 지칭 점검 수정 (#241)
* 문단, 표의 칸(열 번호와 행 번호 지정), 단위 행과 출처 행과 주석 행을 한 줄에 담는 조판 조정 줄의 `한 줄` 항목 추가 (HWPX는 한/글의 한 줄로 입력 설정, DOCX는 계산한 장평으로 기록) (#242)
* 기본 양식의 밴드와 제목과 □ 스타일에서 다음 문단과 함께 설정을 해제하는 `--keep-next on|off` 옵션과 설정을 끈 문서의 쪽 끝 제목 `render` WARN 줄 추가 (#242)
* 기본 양식의 제목과 본문 계위 스타일에 외톨이줄 보호를 켜는 `--widow-orphan` 옵션과 한 줄만 떨어진 문단의 `render` INFO 줄 추가 (#242)
* 각주 번호 뒤에 빈칸 1칸을 두고 번호별 내어쓰기로 둘째 줄을 맞추는 `--footnote-space` 옵션 추가 (#242)
* DOCX 각주의 문구를 HWPX와 같이 번호 뒤에 붙여 쓰는 방식으로 변경 (번호 뒤 빈칸 삭제) (#242)
* 착수 질의에 각주 띄어쓰기, 한 줄로 입력, 다음 문단과 함께, 외톨이줄 보호 추가 (#242)
* 하위 선택지(줄 정리 여유, 쪽 아래 여유와 그 적용)의 질의 시점을 상위 질의와 같은 시점으로 변경 (#242)
* 발주처 양식과 지정 서식의 칸을 채우기 전에 앞뒤 서식과 자리의 역할을 확인하는 지침 추가 (#242)
* HWPX와 DOCX 조판에서 그림을 담는 투명 표의 그림 셀 위아래 여백을 좌우 여백과 같은 값(약 1.8mm, 기존 약 0.5mm)으로 변경 (#243)
* 정보화 기획(ISP, ISMP), 시스템 구축, 운영 및 유지관리 제안서용 정보화 사업 트랙(사업 유형별 수행 단위, 용어 규범, 내용 모델, 요구사항 라벨 세트, 기술 용어 등록 기준, references/it-project.md) 추가 (#244)
* 요구항목표의 요구사항 고유번호가 배치 섹션의 원고에 없는 경우의 `check wording` FAIL 추가 ((요구사항) 라벨 줄의 행 식별 표기(R1, W1) FAIL과 명칭 없는 고유번호 WARN 포함, 제안서 유형) (#244)
* 화이트리스트 용어 가운데 색출 어휘를 포함한 용어와 출현 횟수를 알리는 `check tone` WARN 줄 추가 (#244)
* RFP가 요구한 선택지를 "(RFP 요구)" 표시의 권장값으로 제시하는 착수 질의 기준 추가 (#244)
* 같은 절의 판단문을 서로 다른 낱말로 시작하고 종결하는 기준 추가 (#244)

## 2026-12-18

### blockwriter
- Added a part build to `build` for the review of large documents (`--part list` prints the parts, the manuscript ranges that start on a new page, and `--part N` or `--part N-M` typesets only those parts into a review file with the heading numbers and the footnote start number of the full document, guide pages before and after the part, and no cover or TOC) (#234)
- Added a part review to the step 4 review for a document whose first render prints more than 50 pages (each part is typeset, rendered and reviewed on its own and the full document is rendered and read once at the end, the user can give another threshold or turn it off, procedure in the new references/segment-review.md, pages judged again after a fix under the strict page fill level limited to the fixed part in references/page-fill-strict.md) (#234)
- Added an `INFO: [Large document]` line of `render` for a render of more than 50 pages (points to references/segment-review.md, threshold `PART_REVIEW_PAGES` in scripts/config.py) (#234)
- Changed the SKILL.md description to a short statement of purpose and use with every reference file listed (the lists of features and request phrases removed) (#234)
- Fixed the doubled spacing before and after an HWPX figure (the cell paragraph that holds the picture in the transparent figure table takes the body style with zero paragraph margins, the figure position style applies only to the paragraph that holds the table, the figure cell height is the picture height plus the top and bottom cell margins, criteria in the Figure layout section of references/layout.md) (#235)
- Added binding page alignment to `build` (`--binding`, default off, asked in step 1: the cover, TOC, body and chapters that start on a new page begin on odd pages and the even pages between them are blank pages without a page header, footer or page number, HWPX places the blank pages by the rhwp page layout and DOCX uses odd-page section breaks, `--toc-pages rhwp` and `soffice` count the blank pages, `--page-break none` stops the build with an ERROR, criteria in references/layout.md) (#236)

* `build`에 대형 문서 검수용 구간 조판 추가 (`--part list`는 새 쪽에서 시작하는 원고 범위인 구간의 목록을 출력, `--part N` 또는 `--part N-M`은 그 구간만 조판한 검수용 파일을 산출, 제목 번호와 각주 시작 번호는 전체 문서와 같고 구간 앞뒤에 안내 쪽 배치, 표지와 목차는 생략) (#234)
* 4단계 검수에 첫 렌더가 50쪽을 넘는 문서의 구간 검수 추가 (구간마다 조판, 렌더, 검수를 수행하고 마지막에 전체 문서를 한 번 렌더하여 열람, 유저가 다른 기준이나 미적용을 지정 가능, 절차는 신규 references/segment-review.md에 수록, 쪽 채움 강도 엄격의 수정 후 재판정 범위는 references/page-fill-strict.md에서 고친 구간의 쪽으로 한정) (#234)
* `render`에 50쪽을 넘는 렌더를 알리는 `INFO: [대형 문서]` 줄 추가 (references/segment-review.md 열람을 안내, 기준은 scripts/config.py의 `PART_REVIEW_PAGES`) (#234)
* SKILL.md 디스크립션을 용도 설명과 전체 참조 파일 목록으로 변경 (기능 나열과 요청 문구 목록 삭제) (#234)
* HWPX 그림 앞뒤 간격의 중복 적용 수정 (투명 그림 표에서 그림을 담은 셀 문단을 문단 여백 0의 바탕글 스타일로 조판, 그림 위치 스타일은 표를 담은 문단에만 적용, 그림 셀 높이는 그림 높이와 위아래 셀 여백의 합, 기준은 references/layout.md의 그림 배치 절에 수록) (#235)
* `build`에 제본용 쪽 맞춤 추가 (`--binding`, 기본 OFF, 1단계에서 질의, 표지, 목차, 본문, 새 쪽에서 시작하는 장을 홀수 쪽에서 시작하고 그 사이의 짝수 쪽은 머리말, 꼬리말, 쪽번호가 없는 빈 쪽으로 배치, HWPX는 rhwp 쪽 배치로 빈 쪽의 자리를 정하고 DOCX는 홀수 쪽 구역 나눔을 사용, `--toc-pages rhwp`와 `soffice`는 빈 쪽을 쪽 수에 포함, `--page-break none`과 함께 지정하면 ERROR로 중단, 기준은 references/layout.md에 수록) (#236)

### ieum-deck
- Added hero elements to the storyline step (one hero element for each slide and 1-3 hero slides for a deck, set from the content of each slide and approved with the storyline, the emphasis means of the design system assigned to the hero element, checked by a squint check on the rendered slides, criteria in the new Hero Elements section of SKILL.md) (#237)
- Added the table cell object to references/templates.md (`{"text", "bold", "fill"}`, used on the one column or row that holds the conclusion of a table set as a hero element) (#237)
- Added a lint FAIL for the design terms in slide text (히어로, 흐린 눈, and in the English edition also hero element, hero slide, squint check) (#237)
- Changed the number of hero slides to a guide that follows the volume of the deck (1-3 or so for a deck of 10-30 slides, set to fit the volume and the chapter structure for another volume) (#238, #239)

* 스토리라인 단계에 히어로 요소 지정 추가 (슬라이드마다 히어로 요소 1개와 덱마다 히어로 슬라이드 1-3장을 슬라이드의 내용에서 지정하여 스토리라인과 함께 유저 승인, 디자인 시스템의 강조 수단을 히어로 요소에 배정, 렌더한 슬라이드의 흐린 눈 확인으로 검수, 기준은 SKILL.md의 새 히어로 요소 절) (#237)
* references/templates.md에 표 셀 객체 표기 추가 (`{"text", "bold", "fill"}`, 히어로 요소로 지정한 표에서 결론을 담은 열이나 행 하나에 사용) (#237)
* 슬라이드 문구의 설계 용어를 색출하는 lint FAIL 추가 (히어로, 흐린 눈, 영어판은 hero element, hero slide, squint check 포함) (#237)
* 히어로 슬라이드의 수를 덱 분량에 맞춰 정하는 기준으로 변경 (슬라이드 10-30장 분량 기준 1-3장 등, 분량이 다른 덱은 분량과 장 구성에 맞춰 지정) (#238, #239)

### juja-builder
- Added a part build to `build` for the review of large documents (`--part list` prints the parts, the manuscript ranges that start on a new page, and `--part N` or `--part N-M` typesets only those parts into a review file under the `_구간조판` folder of the workspace with the heading numbers, the table width groups and the footnote start number of the full document, guide pages before and after the part, and no cover or table of contents, the delivery record in state.json left as it is) (#234)
- Added a part review to the render review for a document whose first render prints more than 50 pages (each part is typeset, rendered and reviewed on its own and the full document is rendered and read once at the end, the user can give another threshold or turn it off, procedure in the new references/segment-review.md, pages judged again after a fix under the strict page fill level limited to the fixed part in references/page-fill-strict.md) (#234)
- Added an `INFO: [Large document]` line of `render` for a render of more than 50 pages (points to references/segment-review.md, threshold `PART_REVIEW_PAGES` in scripts/hwpx_report.py) (#234)
- Changed the SKILL.md description to a short statement of purpose and use with every reference file and template file listed (the lists of engagement types and request phrases removed) (#234)
- Fixed the doubled spacing before and after a figure in hwpx and docx (the cell paragraph that holds the picture in the transparent figure table takes the body style with zero paragraph margins, the figure position style applies only outside the table, the figure cell height is the picture height plus the top and bottom cell margins, criteria in the Typesetting section of SKILL.md) (#235)
- Added binding page alignment as an extra feature of `build` (`--binding`, default off, asked in the kickoff questions: the cover, submission letter, TOC, body, divider pages and chapters that start on a new page begin on odd pages, a blank page follows every divider page, and the even pages between the units are blank pages without a header, footer or page number, hwpx places the blank pages by the rhwp page layout and docx uses odd-page section breaks, `--toc-pages rhwp` and `soffice` count the blank pages, `--page-break none` stops the build, criteria in the new Binding Page Alignment section of references/extras.md) (#236)
- Added a submission letter as an extra feature of `build` (`--letter file.json`, inserted only when the user asks: a one-page letter between the cover and the TOC with the title `제 출 문`, the addressee, the submission sentence, the date, the submitting organization, its representative and a table of participants with the principal investigator first, file format and wording standards in the new Submission Letter section of references/extras.md) (#236)
- Added a note on the default cover to the Typesetting section of SKILL.md (the cover is inserted with `--cover` only on request, and the look of the cover and of the submission letter may be changed in the scripts when the user asks) (#236)
- Added hero elements to the storyline step (1-3 for each document as a sentence, a table, or a figure when the user asked for figures, written in the hero element table of the storyline file and approved with the storyline, built with placement and table width by default, checked by a squint check on the page PNGs in the render review, criteria in the new Hero Elements section of SKILL.md) (#237)
- Added emphasis typesetting as an extra feature (asked in the kickoff questions, default off, choices are emphasis sentence, emphasis cells or both: the directive line `(강조 문장: sentence)` typesets one conclusion sentence in a pale gray box with the symbol ▷▷▷ and bold text, the directive line `(강조: 열 N)` or `(강조: 행 N)` typesets one column or row of a diagram-like table with a pale gray fill and bold text, both apply only to hero elements, build prints a `LINT:` line for each use, criteria in the new Emphasis Typesetting section of references/extras.md) (#237)
- Added a `check tone` FAIL for the design terms 히어로 and 흐린 눈 in a manuscript (#237)
- Changed the number of hero elements to a guide that follows the volume of the document (1-3 or so for a document of 30-50 pages, set to fit the volume and the chapter structure for another volume, the `LINT: [Emphasis sentence]` line for more than three emphasis sentences reports the count for comparison with the hero element table) (#238)

* `build`에 대형 문서 검수용 구간 조판 추가 (`--part list`는 새 쪽에서 시작하는 원고 범위인 구간의 목록을 출력, `--part N` 또는 `--part N-M`은 그 구간만 조판한 검수용 파일을 작업폴더의 `_구간조판` 폴더에 산출, 제목 번호, 표 폭 그룹, 각주 시작 번호는 전체 문서와 같고 구간 앞뒤에 안내 쪽 배치, 표지와 목차는 생략, state.json의 납품 기록은 유지) (#234)
* 렌더링 검수에 첫 렌더가 50쪽을 넘는 문서의 구간 검수 추가 (구간마다 조판, 렌더, 검수를 수행하고 마지막에 전체 문서를 한 번 렌더하여 열람, 유저가 다른 기준이나 미적용을 지정 가능, 절차는 신규 references/segment-review.md에 수록, 쪽 채움 강도 엄격의 수정 후 재판정 범위는 references/page-fill-strict.md에서 고친 구간의 쪽으로 한정) (#234)
* `render`에 50쪽을 넘는 렌더를 알리는 `INFO: [대형 문서]` 줄 추가 (references/segment-review.md 열람을 안내, 기준은 scripts/hwpx_report.py의 `PART_REVIEW_PAGES`) (#234)
* SKILL.md 디스크립션을 용도 설명과 전체 참조 파일 및 양식 파일 목록으로 변경 (과업 유형 나열과 요청 문구 목록 삭제) (#234)
* hwpx와 docx 그림 앞뒤 간격의 중복 적용 수정 (투명 그림 표에서 그림을 담은 셀 문단을 문단 여백 0의 바탕글 스타일로 조판, 그림 위치 스타일은 표 바깥에만 적용, 그림 셀 높이는 그림 높이와 위아래 셀 여백의 합, 기준은 SKILL.md의 조판 절에 수록) (#235)
* `build`의 부가 기능으로 제본용 쪽 맞춤 추가 (`--binding`, 기본 OFF, 착수 질의에서 질의, 표지, 제출문, 목차, 본문, 간지, 새 쪽에서 시작하는 장을 홀수 쪽에서 시작, 간지 뒤에는 빈 쪽을 배치, 단위 사이의 짝수 쪽은 머리말, 꼬리말, 쪽번호가 없는 빈 쪽으로 배치, hwpx는 rhwp 쪽 배치로 빈 쪽의 자리를 정하고 docx는 홀수 쪽 구역 나눔을 사용, `--toc-pages rhwp`와 `soffice`는 빈 쪽을 쪽 수에 포함, `--page-break none`과 함께 지정하면 조판 중단, 기준은 references/extras.md의 신규 제본용 쪽 맞춤 절에 수록) (#236)
* `build`의 부가 기능으로 제출문 추가 (`--letter 파일.json`, 유저가 요청한 문서에만 삽입, 표지와 목차 사이의 한 쪽에 제목 `제 출 문`, 수신인, 제출 문장, 일자, 제출 기관, 대표자, 연구책임자를 첫 행에 둔 참여 인력 표를 조판, 파일 형식과 문구 기준은 references/extras.md의 신규 제출문 절에 수록) (#236)
* SKILL.md 조판 절에 기본 표지 안내 추가 (표지는 유저가 요청한 문서에만 `--cover`로 삽입, 유저가 요청하면 스크립트에서 표지와 제출문의 모양 변경 허용) (#236)
* 스토리라인 단계에 히어로 요소 지정 추가 (문서마다 문장, 표, 유저가 그림 삽입을 요청한 문서의 그림 가운데 1-3개를 스토리라인 파일의 히어로 요소 표에 기입하여 스토리라인과 함께 유저 승인, 기본 조판 수단은 배치와 표 폭, 렌더링 검수의 쪽 PNG 흐린 눈 확인으로 검수, 기준은 SKILL.md의 새 히어로 요소 절) (#237)
* 부가 기능으로 강조 조판 추가 (착수 질의에서 질의, 기본 미적용, 선택지는 강조 문장, 강조 셀, 모두 적용, 지시 줄 `(강조 문장: 문장)`은 결론 한 문장을 ▷▷▷ 기호와 굵은 글자로 옅은 회색 상자에 조판, 지시 줄 `(강조: 열 N)` 또는 `(강조: 행 N)`은 도식형 표의 열이나 행 하나를 옅은 회색 채움과 굵은 글자로 조판, 두 항목은 히어로 요소에만 적용, build가 사용한 자리마다 `LINT:` 줄을 출력, 기준은 references/extras.md의 새 강조 조판 절) (#237)
* 원고의 설계 용어 히어로와 흐린 눈을 색출하는 `check tone` FAIL 추가 (#237)
* 히어로 요소의 수를 문서 분량에 맞춰 정하는 기준으로 변경 (30-50쪽 분량 기준 1-3개 등, 분량이 다른 문서는 분량과 장 구성에 맞춰 지정, 강조 문장이 3개를 넘는 문서의 `LINT: [강조 문장]` 줄은 히어로 요소 표와 대조할 개수를 출력) (#238)

## 2026-12-17

### blockwriter
- Added a `WARN:` line of `render` on the rhwp route for a page that ends with only headings, □ lines or a summary box title while the content below starts on the next page (review item and adjustment criteria added to the Page fill section of references/layout.md, a page that ends with a summary box left out) (#231)
- Added a page fill level question to the step 1 plan, standard (default) or strict (strict fills every page except the cover and the TOC down to the bottom with tidy line ends and reports a per-page verdict table, the page bottom margin and its use, allow or reserve, asked together, criteria in the new references/page-fill-strict.md) (#232)
- Added a TOC page number method question to the step 1 plan, asked when both a TOC and page numbers are inserted: bookmark (default), renderer page numbers (rhwp) or renderer page numbers (LibreOffice) (`build --toc-pages rhwp|soffice` writes the page numbers calculated from that renderer's page layout as plain text without bookmarks and page reference fields, a document whose pages cannot be read is typeset with the bookmark method after an `INFO:` line, details in the Table of contents section of references/layout.md) (#233)

* rhwp 경로의 `render`에 제목, □, 요약 상자 제목만 쪽 끝에 놓이고 아래 내용이 다음 쪽에서 시작하는 쪽을 알리는 `WARN:` 줄 추가 (references/layout.md 쪽 채움 절에 검수 항목과 조정 기준 기재, 요약 상자로 끝난 쪽은 제외) (#231)
* 1단계 기획안에 쪽 채움 강도 질문 추가 (표준 기본, 엄격. 엄격은 표지와 목차를 제외한 모든 쪽의 쪽 아래 끝과 줄 끝을 채우고 쪽별 판정표를 보고, 쪽 아래 여유와 그 적용 방식(허용, 확보)을 함께 질문, 기준은 신규 references/page-fill-strict.md에 수록) (#232)
* 1단계 기획안에 목차 쪽번호 방식 질문 추가 (목차와 쪽번호를 모두 삽입하는 경우에 질문, 책갈피 기본, 렌더러 쪽번호(rhwp), 렌더러 쪽번호(LibreOffice). `build --toc-pages rhwp|soffice`는 그 렌더러의 쪽 배치로 계산한 쪽번호를 책갈피와 쪽 참조 필드 없이 일반 글자로 기록, 쪽을 조회하지 못한 문서는 `INFO:` 줄 출력 후 책갈피 방식으로 조판, 상세는 references/layout.md 목차 절에 수록) (#233)

### juja-builder
- Added a `WARN:` line of `render` on the rhwp route for a page that ends with only bands, titles, □ or captions while the content below starts on the next page (a page that ends with a summary box left out) (#231)
- Changed a title or □ left alone at the end of a page from an approximate display excluded from the render review to a page fill target adjusted by the page layout of rhwp (#231)
- Added a page fill level question to the kickoff questions, standard (default) or strict (strict fills every page except the cover, the table of contents and divider pages down to the bottom with tidy line ends and reports a per-page verdict table, the page bottom margin and its use, allow or reserve, asked together, criteria in the new references/page-fill-strict.md) (#232)
- Added a TOC page number method question to the kickoff questions, asked when both a table of contents and page numbers are inserted: bookmark (default), renderer page numbers (rhwp) or renderer page numbers (LibreOffice) (`build --toc-pages rhwp|soffice` writes the page numbers calculated from that renderer's page layout as plain text without bookmarks and page reference fields, a document whose pages cannot be read is typeset with the bookmark method after an `INFO:` line, details in the new TOC Page Number Method section of references/extras.md) (#233)

* rhwp 경로의 `render`에 밴드, 제목, □, 캡션만 쪽 끝에 놓이고 아래 내용이 다음 쪽에서 시작하는 쪽을 알리는 `WARN:` 줄 추가 (요약 상자로 끝난 쪽은 제외) (#231)
* 쪽 끝에 홀로 남은 제목과 □를 렌더링 검수의 제외 대상(근사 표시)에서 쪽 채움의 조정 대상으로 변경 (rhwp의 쪽 배치 기준으로 조정) (#231)
* 착수 질의에 쪽 채움 강도 질문 추가 (표준 기본, 엄격. 엄격은 표지, 목차, 간지를 제외한 모든 쪽의 쪽 아래 끝과 줄 끝을 채우고 쪽별 판정표를 보고, 쪽 아래 여유와 그 적용 방식(허용, 확보)을 함께 질문, 기준은 신규 references/page-fill-strict.md에 수록) (#232)
* 착수 질의에 목차 쪽번호 방식 질문 추가 (목차와 쪽번호를 모두 삽입하는 경우에 질의, 책갈피 기본, 렌더러 쪽번호(rhwp), 렌더러 쪽번호(LibreOffice). `build --toc-pages rhwp|soffice`는 그 렌더러의 쪽 배치로 계산한 쪽번호를 책갈피와 쪽 참조 필드 없이 일반 글자로 기록, 쪽을 조회하지 못한 문서는 `INFO:` 줄 출력 후 책갈피 방식으로 조판, 상세는 references/extras.md의 신규 목차 쪽번호 방식 절에 수록) (#233)

## 2026-12-14

### blockwriter
- Added the full names of SCR (Situation, Complication, Resolution) and WWH (Why, What, How) to the summary box guidance, with the Korean SCR stage names 상황, 전개(문제), 해결(해소) (#229)
- Changed the summary box width from the full body width to the table width cap (the body width minus the level indent), which leaves a small margin on both sides (#230)

* 요약 상자 지침에 SCR(Situation, Complication, Resolution)과 WWH(Why, What, How)의 풀이 추가 (SCR 단계의 한국어 이름은 상황, 전개(문제), 해결(해소)) (#229)
* 요약 상자 폭을 본문 폭 전체에서 표 폭 상한(계위 들여쓰기를 뺀 폭)으로 변경 (상자 좌우에 여유 확보) (#230)

### ieum-deck
- Changed the Korean stage names of the report frameworks to SCR(상황, 전개(문제), 해결(해소)) and SCQA(상황, 전개(문제), 질문, 답변) (acronym written before the stage names in both editions) (#229)

* 보고서 골격의 한국어 단계 이름을 SCR(상황, 전개(문제), 해결(해소))과 SCQA(상황, 전개(문제), 질문, 답변)로 변경 (두 언어판 모두 약칭 뒤 괄호에 단계 이름 기재) (#229)

### juja-builder
- Changed the Korean stage names of SCQA and SCR to the same names in SKILL.md, references/planning.md and references/report.md (전개(문제) for C, 답변 for A, 해결(해소) for R, acronym written before the stage names in the framework lists of both editions) (#229)
- Added the full name of SCR (Situation, Complication, Resolution) and its Korean stage names to the summary box guidance (#229)
- Added 전개(문제), 해결(해소) and `(A 답변)` to the framework stage name check of `check tone` (#229)

* SCQA와 SCR의 한국어 단계 이름을 SKILL.md, references/planning.md, references/report.md에서 같은 이름으로 변경 (C는 전개(문제), A는 답변, R은 해결(해소), 두 언어판 골격 나열의 약칭 뒤 괄호에 단계 이름 기재) (#229)
* 요약 상자 지침에 SCR(Situation, Complication, Resolution)의 풀이와 한국어 단계 이름 추가 (#229)
* `check tone`의 골격 단 이름 점검 대상에 전개(문제), 해결(해소), `(A 답변)` 표기 추가 (#229)

## 2026-12-13

### blockwriter
- Changed the python-hwpx requirement from the 6.12.0 pin to the range `"python-hwpx>=7.3.1,<8"` with `"python-hwpx-automation>=8.3.1,<9"` (scripts moved to the python-hwpx 7.x call names, Markdown export and table cell filling taken from python-hwpx-automation, a version outside the range stopped with the install command) (#218)
- Changed the order for getting the HWPX renderer to five options by adding `cargo install rhwp --locked --bin rhwp` after the release binary and making a partial clone the default for the source build (existing rhwp executable, release binary, cargo install, source build, LibreOffice with H2Orestart, with rhwp also searched in the cargo install folder) (#218)
- Changed the DeprecationWarning filter to show the warnings attributed to the skill scripts and the hwpx packages (no filter added when `-W` is given, and a step that quotes the warning text in the final report) (#218)
- Added steps for an HWPX step that stops with a python-hwpx error or shows a defect in the render review (reinstall of the lower-bound versions before a rerun, then a fix limited to the failing call) (#218)
- Changed header setting to also remove the `hp:headerApply` element left in a form made with python-hwpx 6.x (#218)
- Changed the Markdown that `export` writes without `--profile` to the to_markdown format of python-hwpx-automation (characters overlapping with Markdown syntax written as escapes) (#218)
- Added a note on what `replace` in fill changes (text within one character shape in body paragraphs, with table cells, headers and footnotes left as they are) (#218)
- Action needed: install `"python-hwpx>=7.3.1,<8"` and `"python-hwpx-automation>=8.3.1,<9"` before building or reading HWPX (#218)
- Changed the install guide to say where to install by execution environment (pip command without `--break-system-packages`, an isolated environment on a machine that persists, a system-level install after the user's consent on such a machine, operating system packages named as examples) (#220)
- Changed the steps for getting the HWPX renderer from five numbered options to principles for obtaining rhwp, with LibreOffice and H2Orestart as the fallback (official origin, check of the current distribution, route choice by time needed, access methods, integrity and placement, with example addresses and a cargo install item) (#220)
- Added a rule that builds rhwp with the default profile and chooses a faster profile from the package manifest when the user asks for a fast build (#220)
- Changed the version-pinned notes on renderer behavior to examples for a cross-check between the renderers and the XML (#220)
- Changed the order for obtaining rhwp to a fixed order (the prebuilt executable of the official release first, then a package manager install, then a source build, with the release route counted as failed only after the tag lookup and the direct asset download) (#221)
- Changed the install guide to use the packages and programs the execution environment already has when they meet the requirements (an existing rhwp that passes the render test used whatever its version, an unfit existing install kept and the required version installed in an isolated environment on a machine that persists, `-U` removed from the pip command) (#221)
- Added PNG mode, which builds the PDF of an HWPX from the page PNG output of rhwp (`render --png-mode`, off by default, a planning question, and steps for obtaining an rhwp that has the page PNG output feature) (#221)
- Added a rule for a read-only skill folder (the whole skill folder copied to a writable path when the scripts need changes, with the commands run from the copy) (#222)
- Changed the placement of the rhwp executable to scripts/rhwp/ first and a per-user path such as `~/.local/bin` when that folder is not writable (#222)
- Changed the rule on trying another access method to apply to the network failure of one method (a permission denial follows the permission denial handling) (#222)
- Changed the order of the HWPX style list of the built-in forms so that the shortcuts of the body level styles start at Ctrl+3 (바탕글, 장 제목 or 문서 제목, □, ○, -, ㆍ, ※, then the section, subsection and 가나다 headings in the first ten places) (#223)
- Changed the heading style names from the section level down to begin with the number notation (1.1 절, 1.1.1 소절, 가. 가나다 in chapter and 1. 절, 1.1 소절 in flat, with the earlier names still recognized by toc-static and skeleton) (#223)
- Changed the rhwp download to start at the release asset addresses (the checksum file first and then the asset named in it, a failure rule that lists the attempts in order with a record of the address and response of each attempt, attempts kept within the official repository addresses with the network settings left as they are) (#223)
- Added the `memo` command, which inserts memos into an HWPX at the places the user asks for (memo JSON with a phrase in the paragraph and the memo text, body paragraphs and table cells as targets, run only on user request and outside the planning questions, saved only when every entry can be inserted, memo list printed from the saved file) (#224)
- Added the merging with omission choice to source footnote inheritance (`build --footnote-merge scope --footnote-repeat omit`, a choice in the planning questions, the footnote kept at the first citation in the scope, neither a footnote nor a number at later citations of the same text, no cross-reference field written) (#225)
- Added the same-page footnote cleanup, which keeps only the first of the footnotes with the same text on one page (`build --footnote-page-dedupe`, off by default, a planning question, pages read from the rhwp page layout output for HWPX and from LibreOffice with pdfinfo for DOCX, the number of the kept footnote shown in a document with merging, an `INFO:` line and every footnote typeset without the means of reading pages) (#225)
- Added the summary box, an Executive Summary that typesets the summary lines of the whole document, a chapter or a section as a pale shaded box (off by default, a planning question with the unit, the placement scope and the position, the whole document as the default unit, `(요약 상자: sentence)` directive lines in the manuscript, three lines by default in the SCR or WWH order, left out of table numbering and the table of contents, adjustment lines applied per summary line, HWPX and DOCX in both built-in forms, the box count on the build completion line, restored as directive lines by `export --profile`, steps in references/manuscript.md) (#227)
- Added the summary box title (`(요약 상자 제목: text)` directive line, the 요약 제목 style, `< Executive Summary >` shown by default for the whole-document box at the top of a chapter document and at the bottom of a document) (#227)
- Added a rule that moves content corresponding to an Executive Summary in the text the user provides into the summary lines (judged by the context, the user's wording kept, no duplicate left in the original place) (#227)

* python-hwpx 요구 버전을 6.12.0 고정에서 `"python-hwpx>=7.3.1,<8"`과 `"python-hwpx-automation>=8.3.1,<9"` 범위로 변경 (스크립트의 python-hwpx 7.x 호출 이름 이전, Markdown 내보내기와 표 셀 채우기의 python-hwpx-automation 적용, 범위 밖 버전에서 설치 명령 출력 후 중단) (#218)
* HWPX 렌더러 확보 순서를 다섯 순위로 변경 (릴리스 바이너리 다음 순위에 `cargo install rhwp --locked --bin rhwp` 추가, 소스 빌드의 부분 클론 기본 적용, cargo 설치 폴더의 rhwp 탐색 추가) (#218)
* DeprecationWarning 필터를 경고의 귀속 모듈 기준으로 변경 (스킬 스크립트와 hwpx 패키지의 경고 표시, `-W` 옵션 지정 시 필터 미추가, 경고 문구의 최종 보고 기재 단계 추가) (#218)
* python-hwpx 오류나 렌더 검수 결함에 따른 HWPX 단계 실패의 대응 단계 추가 (하한 버전 재설치 후 재실행, 실패한 호출부 한정 수정) (#218)
* 머리말 설정의 제거 대상을 python-hwpx 6.x 양식에 남은 `hp:headerApply` 요소까지로 변경 (#218)
* `--profile` 없는 `export`의 Markdown을 python-hwpx-automation의 to_markdown 형식으로 변경 (Markdown 문법 중복 글자의 이스케이프 표기) (#218)
* fill의 `replace` 적용 범위 안내 추가 (본문 문단의 글자 모양이 같은 구간에 적용, 표 셀과 머리말과 각주는 적용 대상 외) (#218)
* HWPX 조판 및 읽기 전 `"python-hwpx>=7.3.1,<8"` 및 `"python-hwpx-automation>=8.3.1,<9"` 설치 필요 (#218)
* 설치 안내를 실행 환경별 설치 위치 기준으로 변경 (pip 명령의 `--break-system-packages` 삭제, 세션 뒤에도 유지되는 환경의 격리 환경 설치, 유저 허락 후 시스템 단위 설치, 운영체제 패키지 이름의 예시 표기) (#220)
* HWPX 렌더러 확보 절차를 다섯 순위에서 rhwp 확보 원칙으로 변경 (공식 출처, 배포 상태 확인, 소요 시간 기준의 경로 선택, 접근 수단, 무결성, 배치, 주소 예시와 cargo 설치 항목, LibreOffice와 H2Orestart의 대체 수단 유지) (#220)
* rhwp의 기본 프로파일 빌드와 유저 요청 시 매니페스트의 빠른 빌드 프로파일 선택 규칙 추가 (#220)
* 특정 버전 기준의 렌더러 동작 안내를 렌더러 간 교차 확인과 XML 확인의 예시로 변경 (#220)
* rhwp 확보 순서를 고정 순서로 변경 (공식 릴리스의 사전 빌드 실행 파일, 패키지 관리자 설치, 소스 빌드 순, 태그 조회와 자산 직접 수신 이후의 릴리스 경로 실패 판단) (#221)
* 설치 안내를 실행 환경의 기존 패키지와 프로그램 우선 사용 기준으로 변경 (렌더 시험을 통과한 기존 rhwp의 버전 무관 사용, 세션 뒤에도 유지되는 환경의 요구 조건 미충족 설치 유지와 격리 환경 설치, pip 명령의 `-U` 삭제) (#221)
* HWPX의 PDF를 rhwp 쪽 PNG 출력으로 구성하는 PNG 모드 추가 (`render --png-mode`, 기본 미적용, 기획안 질문 항목, 쪽 PNG 출력 기능을 갖춘 rhwp의 확보 절차) (#221)
* 읽기 전용 스킬 폴더 규칙 추가 (스크립트 수정이 필요한 경우 스킬 폴더 전체를 쓰기 가능한 경로에 복사, 사본 폴더에서 명령 실행) (#222)
* rhwp 실행 파일의 배치 위치를 scripts/rhwp/ 우선으로 변경 (이 폴더에 쓸 수 없는 경우 `~/.local/bin` 등 사용자 단위 경로에 배치) (#222)
* 다른 접근 수단의 시도 조건을 한 수단의 네트워크 실패로 변경 (권한 거부는 권한 거부 처리 적용) (#222)
* 내장 양식의 HWPX 스타일 목록 순서 변경 (1-10번째에 바탕글, 장 제목 또는 문서 제목, □, ○, -, ㆍ, ※, 절, 소절, 가나다 순 배치, 본문 계위 스타일의 단축키가 Ctrl+3부터 시작) (#223)
* 절 이하 제목 스타일의 이름을 번호 표기로 시작하는 이름으로 변경 (chapter의 1.1 절, 1.1.1 소절, 가. 가나다와 flat의 1. 절, 1.1 소절, 목차 정적화와 skeleton의 이전 이름 인식 유지) (#223)
* rhwp 내려받기의 시작 주소를 릴리스 자산 주소로 변경 (체크섬 파일 수신 후 자산 수신, 시도 순서를 정한 실패 기준과 시도별 주소 및 응답의 기록, 네트워크 설정을 유지한 공식 저장소 주소 범위의 시도) (#223)
* 유저가 요청한 위치에 HWPX 메모를 삽입하는 `memo` 명령 추가 (문단에 든 문구와 메모 내용을 적는 메모 JSON, 본문 문단과 표 셀 대상, 유저 요청 시에만 수행하며 기획안 질문에서 제외, 모든 항목을 삽입할 수 있는 경우에만 저장, 저장한 파일의 메모 목록 출력) (#224)
* 출처 각주 상속에 통합 생략 선택지 추가 (`build --footnote-merge 범위 --footnote-repeat omit`, 기획안 질문의 선택지, 범위 안 첫 인용 위치의 각주 유지, 문구가 같은 이후 인용 위치의 각주와 번호 표시 생략, 상호참조 필드 미기록) (#225)
* 같은 쪽에 놓인 문구가 같은 각주 중 첫 각주만 남기는 쪽 중복 각주 정리 추가 (`build --footnote-page-dedupe`, 기본 미적용, 기획안 질문 항목, HWPX는 rhwp 쪽 배치 출력과 DOCX는 LibreOffice와 pdfinfo로 쪽 판별, 통합을 고른 문서는 남긴 각주의 번호 표시, 쪽 판별 수단 부재 시 `INFO:` 줄 출력 후 모든 각주 조판) (#225)
* 문서 전체, 장, 절의 요약 줄을 옅은 음영 상자로 조판하는 요약 상자(Executive Summary) 추가 (기본 미적용, 기획안 질문 항목과 단위, 배치 범위, 위치 설정, 단위 기본값은 문서 전체, 원고의 `(요약 상자: 문장)` 지시 줄, 기본 3줄과 SCR 또는 WWH 순서, 표 번호와 목차 집계에서 제외, 요약 줄 단위의 조판 조정, 두 내장 양식의 HWPX와 DOCX, build 완료 줄의 상자 수 출력, `export --profile`의 지시 줄 복원, 절차는 references/manuscript.md) (#227)
* 요약 상자 제목 추가 (`(요약 상자 제목: 문구)` 지시 줄, 요약 제목 스타일, chapter 문서 맨 앞과 문서 맨 뒤의 문서 전체 상자에 `< Executive Summary >` 기본 표시) (#227)
* 유저가 준 글의 Executive Summary 대응 내용을 요약 줄로 옮기는 규칙 추가 (맥락에 따른 판단, 유저 문구 유지, 원래 자리의 중복 제외) (#227)

### ieum-deck
- Changed the python-hwpx requirement from the 6.12.0 pin to the range `"python-hwpx>=7.3.1,<8"` with `"python-hwpx-automation>=8.3.1,<9"` (HWPX input converted with to_markdown of python-hwpx-automation first, the later paths kept, a `WARN:` line printed when a later path is used, both ranges checked by `setup_deps.py --check`) (#218)
- Changed the HWPX conversion output to the escaped form that to_markdown writes for characters overlapping with Markdown syntax (`R&amp;D`, `3\~5` and the like, with a step that reads them as the original characters and tidies a leading `\- ` to `- ` before the text is used as a hierarchy manuscript) (#218)
- Changed the order for getting the PDF converter for HWPX to five options by adding `cargo install rhwp --locked --bin rhwp` after the release binary and making a partial clone the default for the source build (existing rhwp executable, release binary, cargo install, source build, LibreOffice with H2Orestart, with rhwp also searched in the cargo install folder) (#218)
- Added steps for an HWPX conversion that fails with a python-hwpx error and for DeprecationWarning lines in the run output (reinstall of the lower-bound versions before a rerun, a fix limited to the failing call, the warning text quoted in the completion report) (#218)
- Action needed: install `"python-hwpx>=7.3.1,<8"` and `"python-hwpx-automation>=8.3.1,<9"` before converting HWPX input (#218)
- Changed `setup_deps.py` to install only the pip and npm packages (no `--break-system-packages` and no apt-get, with NanumGothic, node, soffice and pdftoppm checked only) (#220)
- Changed the install guide to say where to install by execution environment (an isolated environment on a machine that persists, a system-level install after the user's consent on such a machine, operating system packages named as examples) (#220)
- Changed the steps for getting the PDF converter for HWPX from five numbered options to principles for obtaining rhwp, with LibreOffice and H2Orestart as the fallback (official origin, check of the current distribution, route choice by time needed, access methods, integrity and placement, with example addresses and a cargo install item) (#220)
- Added a rule that builds rhwp with the default profile and chooses a faster profile from the package manifest when the user asks for a fast build (#220)
- Changed the order for obtaining rhwp to a fixed order (the prebuilt executable of the official release first, then a package manager install, then a source build, with the release route counted as failed only after the tag lookup and the direct asset download) (#221)
- Changed the install guide to use the packages and programs the execution environment already has when they meet the requirements (packages marked `[OK]` by `setup_deps.py --check` used as they are, an existing rhwp that passes the conversion test used whatever its version, an unfit existing install kept and the required version installed in an isolated environment on a machine that persists) (#221)
- Added a step that builds a PDF from the page PNG output of rhwp when the user asks for PNG mode (#221)
- Changed the rule on trying another access method to apply to the network failure of one method (a permission denial follows the rhwp permission denial item) (#222)
- Fixed the PNG mode sentence that could be read as an output mode of the deck (the PDF conversion of an hwpx input named as its target) (#222)
- Changed the rhwp download to start at the release asset addresses (the checksum file first and then the asset named in it, a failure rule that lists the attempts in order with a record of the address and response of each attempt, attempts kept within the official repository addresses with the network settings left as they are) (#223)

* python-hwpx 요구 버전을 6.12.0 고정에서 `"python-hwpx>=7.3.1,<8"`과 `"python-hwpx-automation>=8.3.1,<9"` 범위로 변경 (python-hwpx-automation의 to_markdown을 hwpx 입력 변환 1순위로 적용, 기존 후순위 변환 방법 유지, 후순위 변환 시 `WARN:` 줄 출력, `setup_deps.py --check`의 두 범위 점검) (#218)
* HWPX 변환 결과의 Markdown 문법 중복 글자를 to_markdown의 이스케이프 표기로 변경 (`R&amp;D`, `3\~5` 등, 원문 글자로 읽는 단계와 계층 표기 원고 사용 전 줄머리 `\- `의 `- ` 정리 단계 추가) (#218)
* hwpx의 PDF 변환기 확보 순서를 다섯 순위로 변경 (릴리스 바이너리 다음 순위에 `cargo install rhwp --locked --bin rhwp` 추가, 소스 빌드의 부분 클론 기본 적용, cargo 설치 폴더의 rhwp 탐색 추가) (#218)
* python-hwpx 오류에 따른 HWPX 변환 실패와 실행 출력의 DeprecationWarning 줄에 대한 대응 단계 추가 (하한 버전 재설치 후 재실행, 실패한 호출부 한정 수정, 경고 문구의 완료 보고 기재) (#218)
* hwpx 입력 변환 전 `"python-hwpx>=7.3.1,<8"` 및 `"python-hwpx-automation>=8.3.1,<9"` 설치 필요 (#218)
* `setup_deps.py`의 설치 대상을 pip와 npm 패키지로 변경 (`--break-system-packages`와 apt-get 실행 삭제, 나눔고딕과 node, soffice, pdftoppm의 확인 전용 처리) (#220)
* 설치 안내를 실행 환경별 설치 위치 기준으로 변경 (세션 뒤에도 유지되는 환경의 격리 환경 설치, 사용자 허락 후 시스템 단위 설치, 운영체제 패키지 이름의 예시 표기) (#220)
* hwpx의 PDF 변환기 확보 절차를 다섯 순위에서 rhwp 확보 원칙으로 변경 (공식 출처, 배포 상태 확인, 소요 시간 기준의 경로 선택, 접근 수단, 무결성, 배치, 주소 예시와 cargo 설치 항목, LibreOffice와 H2Orestart의 대체 수단 유지) (#220)
* rhwp의 기본 프로파일 빌드와 사용자 요청 시 매니페스트의 빠른 빌드 프로파일 선택 규칙 추가 (#220)
* rhwp 확보 순서를 고정 순서로 변경 (공식 릴리스의 사전 빌드 실행 파일, 패키지 관리자 설치, 소스 빌드 순, 태그 조회와 자산 직접 수신 이후의 릴리스 경로 실패 판단) (#221)
* 설치 안내를 실행 환경의 기존 패키지와 프로그램 우선 사용 기준으로 변경 (`setup_deps.py --check`의 `[OK]` 패키지 사용, 변환 시험을 통과한 기존 rhwp의 버전 무관 사용, 세션 뒤에도 유지되는 환경의 요구 조건 미충족 설치 유지와 격리 환경 설치) (#221)
* 사용자의 PNG 모드 요청 시 rhwp 쪽 PNG 출력으로 PDF를 구성하는 단계 추가 (#221)
* 다른 접근 수단의 시도 조건을 한 수단의 네트워크 실패로 변경 (권한 거부는 rhwp 권한 거부 항목 적용) (#222)
* 덱의 출력 방식으로 읽힐 수 있는 PNG 모드 문장 수정 (적용 대상을 hwpx 입력의 PDF 변환으로 명시) (#222)
* rhwp 내려받기의 시작 주소를 릴리스 자산 주소로 변경 (체크섬 파일 수신 후 자산 수신, 시도 순서를 정한 실패 기준과 시도별 주소 및 응답의 기록, 네트워크 설정을 유지한 공식 저장소 주소 범위의 시도) (#223)

### juja-builder
- Changed the python-hwpx requirement from the 6.12.0 pin to the range `"python-hwpx>=7.3.1,<8"` with `"python-hwpx-automation>=8.3.1,<9"` (scripts moved to the python-hwpx 7.x call names, Markdown export and table cell filling taken from python-hwpx-automation, a version outside the range stopped with the install command) (#218)
- Changed the order for getting the HWPX renderer to five options by adding `cargo install rhwp --locked --bin rhwp` after the release binary and making a partial clone the default for the source build (existing rhwp executable, release binary, cargo install, source build, LibreOffice with H2Orestart, with rhwp also searched in the cargo install folder) (#218)
- Changed the DeprecationWarning filter to show the warnings attributed to the skill scripts and the hwpx packages (no filter added when `-W` is given, and a step that quotes the warning text in the final report) (#218)
- Added steps for an HWPX step that stops with a python-hwpx error or shows a defect in the render review (reinstall of the lower-bound versions before a rerun, then a fix limited to the failing call) (#218)
- Changed header setting to also remove the `hp:headerApply` element left in a form made with python-hwpx 6.x (#218)
- Changed the Markdown that `export` writes without `--profile` to the to_markdown format of python-hwpx-automation (characters overlapping with Markdown syntax written as escapes) (#218)
- Action needed: install `"python-hwpx>=7.3.1,<8"` and `"python-hwpx-automation>=8.3.1,<9"` before building or reading HWPX (#218)
- Fixed `skeleton` stopping with an XML syntax error on a template whose first paragraph holds a header (#219)
- Fixed `check numbers` reporting FAIL for a ratio in a total row (ratio columns left out of the total check, with the sum of composition ratios still reported as a warning) (#219)
- Changed the FAIL lines of `check tone` to show the matched word (#219)
- Changed the pip option guide to name the environment for `--break-system-packages` (a disposable execution environment, with a virtual environment and no option in an environment that persists after the session) (#219)
- Added a step that obtains only the files a renderer priority needs when a repository attach tool suggests cloning (#219)
- Added `--dpi` to the `render` command guide (a higher value for a review item that is hard to judge from the page PNGs) (#219)
- Changed the manuscript file name rules (type digit 3 for an original section not written as Module and Task, and a sequence prefix when the order of the default file names differs from the chapter order) (#219)
- Changed the module overview table steps (an adjustment line placed before the insert line in the manuscript, and a long-table directive written only for a table that runs past one page) (#219)
- Added a rule that a page count set by an RFP volume limit or specified by the user takes priority over the recommended character counts (number of units adjusted, requirement placement and the FAIL conditions of `check volume` kept, page count judged on the 한/글 screen) (#219)
- Added a rule for values the user designates as fictional (entered without `[확인]`, with the example mark following the user's designation) (#219)
- Added steps for judging cell merging (empty cells and repeated text as merge candidates, judged from the context of the whole table and reviewed at a higher `--dpi` or enlarged) (#219)
- Changed the install guide to say where to install by execution environment (pip command and the install hints printed by the scripts without `--break-system-packages` and apt-get, an isolated environment on a machine that persists, a system-level install after the user's consent on such a machine, operating system packages named as examples) (#220)
- Changed the steps for getting the HWPX renderer from five numbered options to principles for obtaining rhwp, with LibreOffice and H2Orestart as the fallback (official origin, check of the current distribution, route choice by time needed, access methods, integrity and placement, with example addresses and a cargo install item) (#220)
- Added a rule that builds rhwp with the default profile and chooses a faster profile from the package manifest when the user asks for a fast build (#220)
- Changed the lists of approximate displays of rhwp and H2Orestart to examples judged by a cross-check between the renderers (#220)
- Changed the order for obtaining rhwp to a fixed order (the prebuilt executable of the official release first, then a package manager install, then a source build, with the release route counted as failed only after the tag lookup and the direct asset download) (#221)
- Changed the install guide to use the packages and programs the execution environment already has when they meet the requirements (an existing rhwp that passes `selftest` used whatever its version, an unfit existing install kept and the required version installed in an isolated environment on a machine that persists, `-U` removed from the pip command) (#221)
- Added PNG mode, which builds the PDF of an HWPX from the page PNG output of rhwp (`render --png-mode` and `selftest --png-mode`, off by default, a kickoff question, and steps for obtaining an rhwp that has the page PNG output feature) (#221)
- Changed the rule on trying another access method to apply to the network failure of one method (a permission denial follows the rhwp permission denial item) (#222)
- Changed the order of the style list of the default skeleton (바탕글, 밴드 제목, □, ○, -, ·, ※, then the section, subsection and item headings in the first ten places with the shortcuts Ctrl+1 to Ctrl+0, the other template styles from the 11th place, the 한/글 base styles after them) (#223)
- Changed the style names of the default skeleton to begin with the notation of the level (body level styles with the bullet symbol such as □ 논점, heading styles from the section level down with the number notation of the output type such as 1. 절 or 1.1 절, 밴드 칸 renamed to 밴드 제목, with the earlier heading names still recognized by toc-static) (#223)
- Changed the rhwp download to start at the release asset addresses (the checksum file first and then the asset named in it, a failure rule that lists the attempts in order with a record of the address and response of each attempt, attempts kept within the official repository addresses with the network settings left as they are) (#223)
- Added the `memo` command, which inserts memos into an hwpx at the places the user asks for (memo JSON with a phrase in the paragraph and the memo text, body paragraphs and table cells as targets, run only on user request and outside the kickoff questions, saved only when every entry can be inserted, memo list printed from the saved file) (#224)
- Added the reference file references/extras.md for the features performed only on user request (table of contents static conversion steps moved from SKILL.md, memo insertion steps, one line kept in SKILL.md for each feature) (#224)
- Added the merging with omission choice to source footnote inheritance (`build --footnote-merge scope --footnote-repeat omit`, a choice in the kickoff questions, the footnote kept at the first citation in the scope, neither a footnote nor a number at later citations of the same text, no cross-reference field written) (#225)
- Added the same-page footnote cleanup, which keeps only the first of the footnotes with the same text on one page (`build --footnote-page-dedupe`, off by default, a kickoff question, pages read from the rhwp page layout output for hwpx and from LibreOffice with pdfinfo for docx, the number of the kept footnote shown in a document with merging, an `INFO:` line and every footnote typeset without the means of reading pages, the paragraph text comparison of `--format both` done on a pass before the cleanup) (#225)
- Added the summary box, an Executive Summary that typesets the summary lines of a chapter or section as a pale shaded box (off by default, a kickoff question with the unit, the placement scope and the position, `(요약 상자: sentence)` directive lines in the manuscript, three lines by default in the SCR or WWH order, left out of table numbering and the table of contents like bands, line tidying and the line spacing adjustment applied per summary line, hwpx and docx, steps in references/extras.md) (#226, #228)
- Changed `check tone` to report WWH as an exposed framework name (#226)
- Action needed: rewrite `◇` summary lines written with the package of #226 as `(요약 상자: sentence)` directive lines (a line that starts with ◇ is typeset as a ❍ statement) (#228)

* python-hwpx 요구 버전을 6.12.0 고정에서 `"python-hwpx>=7.3.1,<8"`과 `"python-hwpx-automation>=8.3.1,<9"` 범위로 변경 (스크립트의 python-hwpx 7.x 호출 이름 이전, Markdown 내보내기와 표 셀 채우기의 python-hwpx-automation 적용, 범위 밖 버전에서 설치 명령 출력 후 중단) (#218)
* HWPX 렌더러 확보 순서를 다섯 순위로 변경 (릴리스 바이너리 다음 순위에 `cargo install rhwp --locked --bin rhwp` 추가, 소스 빌드의 부분 클론 기본 적용, cargo 설치 폴더의 rhwp 탐색 추가) (#218)
* DeprecationWarning 필터를 경고의 귀속 모듈 기준으로 변경 (스킬 스크립트와 hwpx 패키지의 경고 표시, `-W` 옵션 지정 시 필터 미추가, 경고 문구의 최종 보고 기재 단계 추가) (#218)
* python-hwpx 오류나 렌더 검수 결함에 따른 HWPX 단계 실패의 대응 단계 추가 (하한 버전 재설치 후 재실행, 실패한 호출부 한정 수정) (#218)
* 머리말 설정의 제거 대상을 python-hwpx 6.x 양식에 남은 `hp:headerApply` 요소까지로 변경 (#218)
* `--profile` 없는 `export`의 Markdown을 python-hwpx-automation의 to_markdown 형식으로 변경 (Markdown 문법 중복 글자의 이스케이프 표기) (#218)
* HWPX 조판 및 읽기 전 `"python-hwpx>=7.3.1,<8"` 및 `"python-hwpx-automation>=8.3.1,<9"` 설치 필요 (#218)
* 첫 문단에 머리말이 있는 양식에서 `skeleton`이 XML 구문 오류로 중단되는 문제 수정 (#219)
* `check numbers`가 합계 행의 비율을 FAIL로 보고하는 문제 수정 (비율 열의 합계 검산 제외, 구성비 합계의 경고 유지) (#219)
* `check tone`의 FAIL 줄을 걸린 어휘 표시 형식으로 변경 (#219)
* pip 옵션 안내를 `--break-system-packages`의 사용 환경 명시 형식으로 변경 (일회용 실행 환경에서 사용, 세션 뒤에도 유지되는 환경에서는 가상환경 안에서 옵션 없이 설치) (#219)
* 저장소 연결 도구의 클론 안내 시 렌더러 확보 순위에 필요한 파일만 확보하는 단계 추가 (#219)
* `render` 명령 안내에 `--dpi` 추가 (쪽 PNG로 판별하기 어려운 검수 항목의 해상도 상향) (#219)
* 원고 파일명 규칙 변경 (Module과 Task 서술이 아닌 오리지널 절의 유형 숫자 3 지정, 기본 파일명 순서와 장 구성 순서가 다른 과업의 순번 접두 부여) (#219)
* 모듈총괄표 작성 단계 변경 (조판 조정 줄의 원고 삽입 줄 앞 기입, 한 쪽을 넘는 표에 한정한 장표 지시 줄 기입) (#219)
* RFP 분량 상한과 유저 지정 쪽수를 글자 수 권장보다 우선하는 규칙 추가 (구성 단위의 수 조정, 요구항목 배치와 `check volume` FAIL 조건 유지, 한/글 화면 기준의 쪽수 판단) (#219)
* 유저가 지정한 가상 값의 기입 규칙 추가 (`[확인]` 없이 기입, 예시 표기는 유저 지정 적용) (#219)
* 표 셀 병합의 판단 단계 추가 (빈칸과 같은 텍스트의 연속을 병합 후보로 지정, 표 전체의 맥락 판단, 해상도 상향이나 확대 검수) (#219)
* 설치 안내를 실행 환경별 설치 위치 기준으로 변경 (pip 명령과 스크립트 설치 안내 문구의 `--break-system-packages` 및 apt-get 삭제, 세션 뒤에도 유지되는 환경의 격리 환경 설치, 유저 허락 후 시스템 단위 설치, 운영체제 패키지 이름의 예시 표기) (#220)
* HWPX 렌더러 확보 절차를 다섯 순위에서 rhwp 확보 원칙으로 변경 (공식 출처, 배포 상태 확인, 소요 시간 기준의 경로 선택, 접근 수단, 무결성, 배치, 주소 예시와 cargo 설치 항목, LibreOffice와 H2Orestart의 대체 수단 유지) (#220)
* rhwp의 기본 프로파일 빌드와 유저 요청 시 매니페스트의 빠른 빌드 프로파일 선택 규칙 추가 (#220)
* rhwp와 H2Orestart의 근사 표시 목록을 렌더러 간 교차 확인으로 분류하는 예시로 변경 (#220)
* rhwp 확보 순서를 고정 순서로 변경 (공식 릴리스의 사전 빌드 실행 파일, 패키지 관리자 설치, 소스 빌드 순, 태그 조회와 자산 직접 수신 이후의 릴리스 경로 실패 판단) (#221)
* 설치 안내를 실행 환경의 기존 패키지와 프로그램 우선 사용 기준으로 변경 (`selftest`를 통과한 기존 rhwp의 버전 무관 사용, 세션 뒤에도 유지되는 환경의 요구 조건 미충족 설치 유지와 격리 환경 설치, pip 명령의 `-U` 삭제) (#221)
* HWPX의 PDF를 rhwp 쪽 PNG 출력으로 구성하는 PNG 모드 추가 (`render --png-mode`와 `selftest --png-mode`, 기본 미적용, 착수 질의 항목, 쪽 PNG 출력 기능을 갖춘 rhwp의 확보 절차) (#221)
* 다른 접근 수단의 시도 조건을 한 수단의 네트워크 실패로 변경 (권한 거부는 rhwp 권한 거부 항목 적용) (#222)
* 기본 스켈레톤의 스타일 목록 순서 변경 (Ctrl+1부터 Ctrl+0까지의 단축키가 배정되는 1-10번째에 바탕글, 밴드 제목, □, ○, -, ·, ※, 절, 항, 목 순 배치, 나머지 양식 스타일의 11번째 이후 배치, 한/글 기본 스타일의 후순위 배치) (#223)
* 기본 스켈레톤의 스타일 이름을 계위 표기로 시작하는 이름으로 변경 (본문 계위 스타일의 글머리 기호 표기 □ 논점 등, 절 이하 제목 스타일의 산출 유형별 번호 표기 1. 절과 1.1 절 등, 밴드 칸의 밴드 제목 이름 변경, 목차 정적화의 이전 제목 이름 인식 유지) (#223)
* rhwp 내려받기의 시작 주소를 릴리스 자산 주소로 변경 (체크섬 파일 수신 후 자산 수신, 시도 순서를 정한 실패 기준과 시도별 주소 및 응답의 기록, 네트워크 설정을 유지한 공식 저장소 주소 범위의 시도) (#223)
* 유저가 요청한 위치에 hwpx 메모를 삽입하는 `memo` 명령 추가 (문단에 든 문구와 메모 내용을 적는 메모 JSON, 본문 문단과 표 셀 대상, 유저 요청 시에만 수행하며 착수 질의에서 제외, 모든 항목을 삽입할 수 있는 경우에만 저장, 저장한 파일의 메모 목록 출력) (#224)
* 유저 요청 시에만 수행하는 기능의 참조 파일 references/extras.md 추가 (SKILL.md의 목차 정적화 절차 이동, 메모 삽입 절차 수록, SKILL.md에 기능별 안내 1줄 유지) (#224)
* 출처 각주 상속에 통합 생략 선택지 추가 (`build --footnote-merge 범위 --footnote-repeat omit`, 착수 질의의 선택지, 범위 안 첫 인용 위치의 각주 유지, 문구가 같은 이후 인용 위치의 각주와 번호 표시 생략, 상호참조 필드 미기록) (#225)
* 같은 쪽에 놓인 문구가 같은 각주 중 첫 각주만 남기는 쪽 중복 각주 정리 추가 (`build --footnote-page-dedupe`, 기본 미적용, 착수 질의 항목, hwpx는 rhwp 쪽 배치 출력과 docx는 LibreOffice와 pdfinfo로 쪽 판별, 통합을 고른 문서는 남긴 각주의 번호 표시, 쪽 판별 수단 부재 시 `INFO:` 줄 출력 후 모든 각주 조판, `--format both`의 문단 글자 대조는 정리 전 조판으로 수행) (#225)
* 장이나 절의 요약 줄을 옅은 음영 상자로 조판하는 요약 상자(Executive Summary) 추가 (기본 미적용, 착수 질의 항목과 단위, 배치 범위, 위치 설정, 원고의 `(요약 상자: 문장)` 지시 줄, 기본 3줄과 SCR 또는 WWH 순서, 밴드와 같이 표 번호와 목차 집계에서 제외, 요약 줄 단위의 줄 정리와 줄 간격 조정, hwpx와 docx, 절차는 references/extras.md) (#226, #228)
* `check tone`의 골격 명칭 노출 점검 대상에 WWH 추가 (#226)
* #226 패키지로 기입한 `◇` 요약 줄을 `(요약 상자: 문장)` 지시 줄로 교체 필요 (◇로 시작하는 줄은 ❍ 서술로 조판) (#228)

## 2026-12-12

### blockwriter
- Added a rule that cites one representative source when several sources carry the same information (sources of the same information when a sentence is supported well enough whichever of them is cited, the most reliable source selected first, and among equally reliable sources the one that covers the widest range of the cited content) (#212)
- Added a rule that keeps numbers in □ headings to a minimum and writes them in qualitative terms first (count declarations and numbers unrelated to the key message treated as noise, and a number kept after a conservative judgment when removing it would change what the heading refers to or weaken the key message) (#213)

* 같은 정보의 출처에 대표 출처 1개만 표기하는 규칙 추가 (어느 출처를 표기해도 문장의 근거가 충분한 경우의 같은 정보 판단, 신뢰도가 가장 높은 출처의 선정, 신뢰도가 같은 경우 인용 내용의 수록 범위가 가장 넓은 출처의 선정) (#212)
* □ 제목의 숫자 사용 최소화와 정성적 표현 우선 작성 규칙 추가 (핵심 메시지와 무관한 숫자 및 숫자 선언의 노이즈 판단, 지칭 대상 변경 또는 핵심 메시지 약화 시 보수적 판단에 따른 숫자 사용) (#213)

### ieum-deck
- Added a rule that cites one representative source when several sources carry the same information (sources of the same information when a sentence is supported well enough whichever of them is cited, the most reliable source selected first, and among equally reliable sources the one that covers the widest range of the cited content) (#212)
- Added a rule that keeps numbers in slide headlines to a minimum and writes them in qualitative terms first (number declarations and numbers unrelated to the key message treated as noise, and a number kept after a conservative judgment when removing it would change what the headline refers to or weaken the key message) (#213)
- Fixed the pillar head boxes of the strategy template to grow with the line count of the longest pillar title (the margin above and below the text kept as in a one-line head, every pillar head set to the same height, and the item boxes below shortened by the same amount) (#217)

* 같은 정보의 출처에 대표 출처 1개만 표기하는 규칙 추가 (어느 출처를 표기해도 문장의 근거가 충분한 경우의 같은 정보 판단, 신뢰도가 가장 높은 출처의 선정, 신뢰도가 같은 경우 인용 내용의 수록 범위가 가장 넓은 출처의 선정) (#212)
* 슬라이드 헤드라인의 숫자 사용 최소화와 정성적 표현 우선 작성 규칙 추가 (핵심 메시지와 무관한 숫자 및 숫자 선언의 노이즈 판단, 지칭 대상 변경 또는 핵심 메시지 약화 시 보수적 판단에 따른 숫자 사용) (#213)
* 추진전략 템플릿 기둥 머리 상자의 높이를 가장 긴 기둥 제목의 줄 수에 맞추는 조판 수정 (한 줄 머리와 같은 글줄 위아래 여백 유지, 모든 기둥 머리의 높이 통일, 늘어난 높이만큼 아래 항목 상자의 높이 축소) (#217)

### juja-builder
- Added a rule that cites one representative source when several sources carry the same information (sources of the same information when a sentence is supported well enough whichever of them is cited, the most reliable source selected first, and among equally reliable sources the one that covers the widest range of the cited content) (#212)
- Added a rule that keeps numbers in □ headings and bracketed subheadings to a minimum and writes them in qualitative terms first (count declarations and numbers unrelated to the key message treated as noise, a number in an official name or in the RFP wording kept, a number kept after a conservative judgment when removing it would change what the heading refers to or weaken the key message, and only the symbols and numbers a □ heading needs in the output check) (#213, #214)
- Removed the tilde from the symbols excluded by the sentence rules (the hyphen exception for ranges kept) (#215)
- Changed the ban on middle dots, slashes and joining hyphens in the sentence rules to a rule for joining symbols (words and sentences built as if the middle dot, the slash and the joining hyphen that list or link words did not exist, official notation written as in the original of an official name, conventional notation used rarely in documents formally submitted outside the organization after a conservative judgment, and the hyphen exception for ranges kept) (#216)

* 같은 정보의 출처에 대표 출처 1개만 표기하는 규칙 추가 (어느 출처를 표기해도 문장의 근거가 충분한 경우의 같은 정보 판단, 신뢰도가 가장 높은 출처의 선정, 신뢰도가 같은 경우 인용 내용의 수록 범위가 가장 넓은 출처의 선정) (#212)
* □ 제목과 괄호 소제목의 숫자 사용 최소화와 정성적 표현 우선 작성 규칙 추가 (핵심 메시지와 무관한 숫자 및 숫자 선언의 노이즈 판단, 공식 명칭이나 RFP 원문 표기에 포함된 숫자의 유지, 지칭 대상 변경 또는 핵심 메시지 약화 시 보수적 판단에 따른 숫자 사용, 결과물 점검 항목의 기호 및 숫자 기준) (#213, #214)
* 문장 규칙의 제외 기호 목록에서 물결표 삭제 (범위 표기의 하이픈 예외 유지) (#215)
* 문장 규칙의 가운뎃점, 빗금, 연결 하이픈 제한을 연결 기호 사용 규칙으로 변경 (낱말을 나열하거나 연결하는 가운뎃점, 빗금, 하이픈 없는 낱말 및 문장 구성, 공식 명칭 원문 표기의 유지, 보수적 판단에 따른 외부 공식 제출 문서의 관행 표기 사용, 범위 표기의 하이픈 예외 유지) (#216)

## 2026-12-11

### blockwriter
- Added a rule that keeps adnominal clauses (관형절) to a minimum in Korean noun-ending text (the same content written as a nominal clause or a predicate noun phrase, no modifier with an adnominal ending in headings, keyword-style □ lines and captions, another expression for a form that does not restore to a natural sentence) (#209, #210)
- Removed the keep exception from the adnominal clause (관형절) rule (keeping a clause that limits the modified noun) (#211)

* 한국어 명사형 종결 문장의 관형절 최소화 규칙 추가 (명사절이나 서술성 명사구로 전환, 장절 제목과 키워드형 □ 및 캡션의 관형사형 어미 수식어 미사용, 자연스러운 복원이 어려운 형태의 표현 대체) (#209, #210)
* 관형절 최소화 규칙의 유지 예외 삭제 (수식 대상을 한정하는 관형절의 유지) (#211)

### ieum-deck
- Added a rule that keeps adnominal clauses (관형절) to a minimum in Korean noun-ending text (the same content written as a nominal clause or a predicate noun phrase, no modifier with an adnominal ending in cell titles, panel headers and titles of tables and charts, with headlines under the sentence rule, another expression for a form that does not restore to a natural sentence) (#209, #210)
- Removed the keep exception from the adnominal clause (관형절) rule (keeping a clause that limits the modified noun) (#211)

* 한국어 명사형 종결 문장의 관형절 최소화 규칙 추가 (명사절이나 서술성 명사구로 전환, 칸 제목과 패널 헤더 및 표와 차트 제목의 관형사형 어미 수식어 미사용, 헤드라인은 문장 기준 적용, 자연스러운 복원이 어려운 형태의 표현 대체) (#209, #210)
* 관형절 최소화 규칙의 유지 예외 삭제 (수식 대상을 한정하는 관형절의 유지) (#211)

### juja-builder
- Added a rule that keeps adnominal clauses (관형절) to a minimum in Korean noun-ending text (the same content written as a nominal clause or a predicate noun phrase, no modifier with an adnominal ending in headings, keyword-type □ headings, parenthetical sub-labels and captions, another expression for a form that does not restore to a natural sentence) (#209, #210)
- Removed the keep exception from the adnominal clause (관형절) rule (keeping a clause that limits the modified noun) (#211)

* 한국어 명사형 종결 문장의 관형절 최소화 규칙 추가 (명사절이나 서술성 명사구로 전환, 항 이상 계위 제목과 키워드형 □ 및 괄호 소제목과 캡션의 관형사형 어미 수식어 미사용, 자연스러운 복원이 어려운 형태의 표현 대체) (#209, #210)
* 관형절 최소화 규칙의 유지 예외 삭제 (수식 대상을 한정하는 관형절의 유지) (#211)

## 2026-12-10

### blockwriter
- Fixed DOCX tables divided at page boundaries so that the unit row and header rows stay on the same page as the first body row and the source rows stay on the same page as the last body row (#206)
- Added render `WARN:` lines for HWPX tables divided at page boundaries that have a page with only header rows or only source rows (read from the page layout of rhwp, with an `INFO:` line that reports a skipped check when rhwp has no page layout command) (#206)
- Changed the cell fitting levels that adjust a divided table with a page of only header rows or only source rows to every level (per-table adjustment of those tables added to the fully automatic level, and a review item added for divided tables) (#206)

* 쪽 경계에서 나누는 DOCX 표의 단위 행과 머리글 행을 첫 본문 행과 같은 쪽에, 출처 행을 마지막 본문 행과 같은 쪽에 두는 조판 수정 (#206)
* 쪽 경계에서 나뉜 HWPX 표의 머리글 행만 놓인 쪽과 출처 행만 놓인 쪽을 알리는 render `WARN:` 줄 추가 (rhwp의 쪽 배치 기준, 쪽 배치 명령이 없는 rhwp에서는 `INFO:` 줄로 점검 생략 안내) (#206)
* 머리글 행만 놓인 쪽이나 출처 행만 놓인 쪽이 있는 나뉜 표의 조정 범위를 셀 맞춤의 모든 단계로 변경 (완전 자동 단계에 해당 표의 표별 조정 추가, 나뉜 표의 검수 항목 추가) (#206)

### ieum-deck
- Added an RFP-based pre-diagnosis report path to report-style PPTs (`references/diagnosis.md` with diagnosis design, RFP-first contents design, storyline approval, research with a source register, preliminary diagnosis slides marked "공개 자료 기준", direction (draft) headlines that end with "(안)", reader perspective rules and a self-review) (#207)
- Added the diagnosis sheet form and the pre-diagnosis storyline form that are copied to the work folder as 00_diagnosis.md and 00_storyline.md (#207)
- Changed the inputs of report-style PPTs from manuscripts only to manuscripts, RFPs, topics and material (the contents source now follows the writing method, conversion or direct writing) (#207)
- Added pre-diagnosis report request phrases to the skill description (#207)

* 보고서형 PPT에 RFP 기반 사전진단보고서 작성 절차 추가 (`references/diagnosis.md`의 진단 설계, RFP 우선 목차 설계, 스토리라인 승인, 자료대장 기반 자료 조사, "공개 자료 기준" 표기의 예비 진단 슬라이드, "(안)"으로 끝나는 방향(안) 헤드라인, 독자 관점 서술 규칙, 자체 검토) (#207)
* 작업 폴더에 00_diagnosis.md와 00_storyline.md로 복사하는 진단서 양식 및 사전진단보고서 스토리라인 양식 추가 (#207)
* 보고서형 PPT의 입력 범위를 원고에서 원고, RFP, 주제와 자료로 변경 (목차 원천을 원고 변환과 직접 작성으로 구분) (#207)
* 스킬 description에 사전진단보고서 요청 표현 추가 (#207)

### juja-builder
- Changed the numbers of a table width directive from ratios spread over the whole table width cap to column width values (a directive such as `(폭: 15, 20, 25)` sets the width of each column as % of the cap, the sum of the values is the table width, and the same value gives the same width in every table) (#204, #205)
- Added build `WARN:` lines for numeric width directives that are typeset by per-table calculation (a value with `%`, a value count that differs from the column count, a value narrower than one Hangul character, and a sum over 100) (#204)
- Added a manuscript rule that unifies same-layout tables with different numbers of columns, such as module overview tables, with column width values (the same value for columns with the same role and the same sum for every table) (#204, #205)
- Added build `INFO:` lines that show the current width and the no-wrap width of each table with a width directive or wrapped cells as % of the table width cap (#204)
- Fixed DOCX tables divided at page boundaries so that the unit row and header rows stay on the same page as the first body row and the source rows stay on the same page as the last body row (#206)
- Added render `WARN:` lines for HWPX tables divided at page boundaries that have a page with only header rows or only source rows (read from the page layout of rhwp, with an `INFO:` line that reports a skipped check when rhwp has no page layout command) (#206)
- Changed the cell fitting levels that adjust a divided table with a page of only header rows or only source rows to every level (per-table adjustment of those tables added to the fully automatic level, and a review item added for divided tables) (#206)
- Fixed the title rows of HWPX tables divided at page boundaries to include the unit row (repeated together with the header rows, the same as the DOCX output) (#206)
- Fixed the tone, vocabulary and figure-notation checks (`check tone`, `check wording`, `check density`) to exclude citation entries written as `organization or author (year), material name` in source lines, continuation lines of a source block and footnote definitions (entries divided at `;` and judged one by one, commentary on the same line still checked, em dash warning kept) (#208)
- Fixed the period rule to read the line with citation entries excluded (periods of bibliographic notation such as `p. 12` and `op. cit.` no longer reported) (#208)
- Added a hint at the end of findings on source lines and footnote definitions (fit the format and keep the names as published for a cited work, fix the flagged wording for commentary) (#208)
- Added a manuscript rule that keeps the organization, author and material names of cited works as published and places commentary in the body or in a ※ note (rewording a cited material name to clear a finding added to the failure patterns) (#208)

* 표 폭 지시 줄의 숫자 해석을 표 폭 상한 전체의 배분 비율에서 열 폭 값으로 변경 (`(폭: 15, 20, 25)` 등의 지시 줄은 열마다 폭을 상한 대비 %로 지정, 값의 합계가 표 폭, 같은 값은 표가 달라도 같은 폭) (#204, #205)
* 표마다 산정으로 조판하는 숫자 폭 지시에 대한 build `WARN:` 줄 추가 (`%`가 붙은 값, 열 수와 다른 값 개수, 한글 1자 폭보다 좁은 값, 100을 넘는 합계) (#204)
* 모듈 개요표처럼 열 수가 다른 같은 양식 표를 열 폭 값으로 통일하는 원고 규칙 추가 (역할이 같은 열에 같은 값 지정, 표마다 같은 합계 지정) (#204, #205)
* 폭 지시가 있는 표와 셀이 접힌 표의 현재 폭 및 줄바꿈 없는 폭을 표 폭 상한 대비 %로 보여주는 build `INFO:` 줄 추가 (#204)
* 쪽 경계에서 나누는 DOCX 표의 단위 행과 머리글 행을 첫 본문 행과 같은 쪽에, 출처 행을 마지막 본문 행과 같은 쪽에 두는 조판 수정 (#206)
* 쪽 경계에서 나뉜 HWPX 표의 머리글 행만 놓인 쪽과 출처 행만 놓인 쪽을 알리는 render `WARN:` 줄 추가 (rhwp의 쪽 배치 기준, 쪽 배치 명령이 없는 rhwp에서는 `INFO:` 줄로 점검 생략 안내) (#206)
* 머리글 행만 놓인 쪽이나 출처 행만 놓인 쪽이 있는 나뉜 표의 조정 범위를 셀 맞춤의 모든 단계로 변경 (완전 자동 단계에 해당 표의 표별 조정 추가, 나뉜 표의 검수 항목 추가) (#206)
* 쪽 경계에서 나누는 HWPX 표의 제목 행에 단위 행을 포함하도록 수정 (머리글 행과 함께 반복, DOCX 산출물과 같은 방식) (#206)
* 출처 줄, 출처 블록의 이어 읽는 줄, 각주 정의에 `기관명 또는 저자명(연도), 자료명` 형식으로 기재한 인용 항목을 어조, 어휘, 수치 표기 점검(`check tone`, `check wording`, `check density`) 대상에서 제외하도록 수정 (`;`로 구분한 항목 단위 판정, 같은 줄의 해설 문구는 계속 점검, em dash 경고 유지) (#208)
* 마침표 점검을 인용 항목을 제외한 문구에 적용하도록 수정 (`p. 12`, `op. cit.` 등 서지 표기의 마침표를 지적 대상에서 제외) (#208)
* 출처 줄과 각주 정의에서 나온 지적 문구 끝에 처리 안내 추가 (문헌 인용은 형식 보완과 원문 표기 유지, 해설 문구는 지적 항목 수정) (#208)
* 인용한 문헌의 기관명, 저자명, 자료명을 원문 표기로 유지하고 해설을 본문이나 ※ 부기에 기재하는 원고 규칙 추가 (점검 지적 해소 목적의 인용 자료명 변형을 실패 패턴에 추가) (#208)

## 2026-12-09

### blockwriter
- Added center alignment of body cells that hold only `-` because they have no value, applied automatically regardless of the column alignment (#203)
- Added a recommendation to add the ◦ cell bullet to the single-item cells of a column where most cells hold two or more items (decision from the column content, how the table reads, the context, and similar factors, and no cell bullets on header, unit, and source rows) (#203)
- Fixed the alignment of note rows that start with ※ or * below tables and figures so that the second line starts at the text after the mark (#203)
- Added the unit row, source rows, and ※ note rows attached to tables and figures to the line tidying targets (the paragraph margin, line breaking and the ratio and letter spacing adjustment recommended over shorter wording for unit and source rows, and the paragraph means for ※ note rows) (#203)
- Changed the scope of the ratio and letter spacing in an adjustment line before a table or figure (unit row, source rows, and ※ note rows attached to it included, and a hanging indent computed with the adjusted glyphs) (#203)
- Added forced line breaks with `<br>` in source lines and ※ note lines right after tables and figures, kept under every source line layout (#203)

* 빈 값 표기로 `-` 하나만 기재한 본문 셀의 가운데 정렬 추가 (열 정렬과 관계없이 자동 적용) (#203)
* 항목 2개 이상 셀이 대부분인 열의 항목 1개 셀에 ◦ 셀 글머리를 붙이는 표기 통일 권장 추가 (열의 내용, 표의 읽기 편의, 문맥 등에 따른 적용 판단 및 머리글 행, 단위 행, 출처 행의 셀 글머리 제외) (#203)
* 표와 그림 아래 ※, * 주석 행의 둘째 줄을 기호 뒤 문구의 시작 위치에 맞추는 정렬 수정 (#203)
* 줄 정리 대상에 표와 그림에 붙는 단위 행, 출처 행, ※ 주석 행 추가 (문단과 같은 여유 글자 수 적용, 단위 행과 출처 행에 문구 축약보다 줄바꿈 처리 및 장평과 자간 조정 권장, ※ 주석 행에 문단과 같은 수단 적용) (#203)
* 표와 그림 앞 조정 줄의 장평 및 자간 적용 범위 변경 (표와 그림에 붙는 단위 행, 출처 행, ※ 주석 행 포함 및 조정한 글자 폭에 따른 내어쓰기 산정) (#203)
* 표와 그림 바로 뒤 출처 줄 및 ※ 주석 줄의 `<br>` 강제 줄바꿈 추가 (출처 줄 나눔 방식과 관계없이 유지) (#203)

### ieum-deck
- Added a rule that adjacent sentences start with different words and end with different words (overlapping content merged into one sentence, a common element stated once in the parent item or in one sentence) (#202)

* 인접한 문장을 서로 다른 단어로 시작하고 종결하는 문장 작성 규칙 추가 (겹치는 내용은 한 문장으로 병합, 공통 요소는 상위 항목이나 한 문장에 한 번만 배치) (#202)

### juja-builder
- Added a manuscript rule that adjacent sentences start with different words and end with different words (overlapping content merged into one sentence, a common element stated once in the parent item or in one sentence) (#202)
- Changed the ․ and ※ levels from symbols typed as body text to bullets of the default skeleton, so that the second line of a wrapped item aligns with the text of the first line (symbol positions unchanged) (#203)
- Added center alignment of body cells that hold only `-` because they have no value, applied automatically regardless of the column alignment (#203)
- Added a recommendation to add `◦` to the single-item cells of a column where most cells hold two or more items (decision from the column content, how the table reads, the context, and similar factors, and no `◦` on header, unit, and source rows) (#203)
- Fixed the alignment of ※ note rows below tables and figures so that the second line starts at the text after ※ (#203)
- Changed the line estimate of the long-table alert to include the unit row, source rows, and ※ note rows attached to a table (#203)
- Added the unit row, source rows, and ※ note rows attached to tables and figures to the line tidying targets (the paragraph margin, line breaking and the ratio and letter spacing adjustment recommended over shorter wording for unit and source rows, and the paragraph means for ※ note rows) (#203)
- Changed the scope of the ratio and letter spacing in an adjustment line before a table or figure (unit row, source rows, and ※ note rows attached to it included, and a hanging indent computed with the adjusted glyphs) (#203)
- Added forced line breaks with `<br>` in source lines and ※ note lines right after tables and figures, kept under every source line layout (#203)

* 인접한 문장을 서로 다른 단어로 시작하고 종결하는 원고 문장 규칙 추가 (겹치는 내용은 한 문장으로 병합, 공통 요소는 상위 항목이나 한 문장에 한 번만 배치) (#202)
* ․ 및 ※ 계위의 기호를 본문 글자에서 기본 스켈레톤의 글머리 기호로 변경 (둘째 줄을 첫 줄 본문 시작선에 맞춘 정렬 및 기호 위치 유지) (#203)
* 빈 값 표기로 `-` 하나만 기재한 본문 셀의 가운데 정렬 추가 (열 정렬과 관계없이 자동 적용) (#203)
* 항목 2개 이상 셀이 대부분인 열의 항목 1개 셀에 `◦`를 붙이는 표기 통일 권장 추가 (열의 내용, 표의 읽기 편의, 문맥 등에 따른 적용 판단 및 머리글 행, 단위 행, 출처 행의 `◦` 제외) (#203)
* 표와 그림 아래 ※ 주석 행의 둘째 줄을 ※ 뒤 문구의 시작 위치에 맞추는 정렬 수정 (#203)
* 장표 알림의 추정 줄 수 산정 범위 변경 (표에 붙는 단위 행, 출처 행, ※ 주석 행 포함) (#203)
* 줄 정리 대상에 표와 그림에 붙는 단위 행, 출처 행, ※ 주석 행 추가 (문단과 같은 여유 글자 수 적용, 단위 행과 출처 행에 문구 축약보다 줄바꿈 처리 및 장평과 자간 조정 권장, ※ 주석 행에 문단과 같은 수단 적용) (#203)
* 표와 그림 앞 조정 줄의 장평 및 자간 적용 범위 변경 (표와 그림에 붙는 단위 행, 출처 행, ※ 주석 행 포함 및 조정한 글자 폭에 따른 내어쓰기 산정) (#203)
* 표와 그림 바로 뒤 출처 줄 및 ※ 주석 줄의 `<br>` 강제 줄바꿈 추가 (출처 줄 나눔 방식과 관계없이 유지) (#203)

## 2026-12-08

### blockwriter
- Added +3 characters, +4 characters, and a free input of plus or minus N characters to the line tidying margin choices (lower limit of -1 character, substitution of the limit for an input below it, and application of an input outside a sensible range with a notice of its expected effects) (#199)

* 줄 정리 여유 선택지에 +3자, +4자 및 자유 입력(±N자) 추가 (하한 -1자, 하한 미만 입력값의 하한 대체, 상식적인 범위를 벗어난 입력값의 적용 및 예상 영향 고지) (#199)

### ieum-deck
- Added a rule that replaces defensive expressions (rebutting an imagined objection set up as a straw man, conceding only half of a claim, offering an unrequested remedy, lowering commitment with passive wording, reluctantly following outside conditions such as requirements and constraints, and so on) and self-deprecating expressions (exposing an unrequested weakness, lowering the claim through modesty) with positive phrasing that states the claim, the evidence, and the scope in which the claim holds, and added the matching check to the review list (#198, #201)

* 방어적 표현(허수아비로 제시한 가상의 반론 반박, 주장의 절반 인정, 요청받지 않은 보완 방안, 실행 의지를 낮추는 소극적 서술, 외부 조건에 마지못해 따르는 서술 등) 및 자기비하적 표현(요청받지 않은 약점 노출, 겸양에 따른 주장의 가치 저하)의 긍정형 표현 대체 규칙 추가 (검수 확인 표현 목록 포함) (#198, #201)

### juja-builder
- Added a manuscript rule that replaces defensive expressions (rebutting an imagined objection set up as a straw man, conceding only half of a claim, offering a remedy the RFP does not require, lowering commitment with passive wording, reluctantly following outside conditions such as requirements and constraints, and so on) and self-deprecating expressions (exposing a weakness of the proposer the RFP does not ask about, lowering the proposal through modesty) with positive phrasing that states the proposed content, the evidence, and the scope of performance (#198, #201)
- Added +3 characters, +4 characters, and a free input of plus or minus N characters to the line tidying margin choices (lower limit of -1 character, substitution of the limit for an input below it, and application of an input outside a sensible range with a notice of its expected effects) (#199)
- Added a typesetting rule for diagram-like tables, tables that convey their content through the position, size, fill, and merging of cells, such as schedule charts, strategy system tables, roadmaps, and comparison matrices (columns with the same role at one width and rows with the same role at one height, adjustment in the manuscript through the width ratio, wording length, line breaks, merging, and the arrangement of rows and columns, use of the ratio and letter spacing items only under the kickoff choice, and a check of every such table in the rendered pages) (#200)
- Added a recommendation of left alignment for a column in which numbered phrases continue over several rows, such as the Task column of a schedule chart (#200)

* 방어적 표현(허수아비로 제시한 가상의 반론 반박, 주장의 절반 인정, RFP가 요구하지 않은 보완 방안, 실행 의지를 낮추는 소극적 서술, 외부 조건에 마지못해 따르는 서술 등) 및 자기비하적 표현(RFP가 요구하지 않은 제안사의 약점 노출, 겸양에 따른 제안의 가치 저하)의 긍정형 표현 대체 규칙 추가 (#198, #201)
* 줄 정리 여유 선택지에 +3자, +4자 및 자유 입력(±N자) 추가 (하한 -1자, 하한 미만 입력값의 하한 대체, 상식적인 범위를 벗어난 입력값의 적용 및 예상 영향 고지) (#199)
* 도식형 표(셀의 위치, 크기, 채움, 병합으로 내용을 전달하는 추진일정표, 전략 체계표, 로드맵, 비교 매트릭스 등)의 조판 규칙 추가 (역할이 같은 열의 폭 및 역할이 같은 행의 높이 통일, 원고의 폭 비율, 문구 길이, 줄 나눔, 병합, 행과 열 구성을 통한 조정, 착수 질의 선택에 따른 장평 및 자간 항목 사용, 렌더링 쪽의 전수 확인) (#200)
* 번호를 붙인 문구가 여러 행에 이어지는 열(추진일정표의 Task 열 등)의 좌측 정렬 권장 추가 (#200)

## 2026-12-07

### ieum-deck
- Added a provision citation rule for domestic or foreign rules that set compliance duties, such as statutes, administrative rules, guidelines, and certification standards (the rule name and the provision number are compared with the current original text, key terms are confirmed in the original text by string matching in code, and a provision whose original text cannot be obtained is not written) (#196)
- Added a rule that replaces a verb-form colloquialism, an action stated with a native verb in place of a predicative noun, with the predicative noun of the same meaning, and added 넓히다 (확대) and 줄이다 (축소, 절감) to the colloquial word list (#197)

* 준수 의무를 정한 국내외 규범(법령, 행정규칙, 지침, 인증 기준 등)의 조항 인용 규칙 추가 (규범 명칭 및 조항 번호의 현행 원문 대조, 핵심어의 코드 기반 문자열 대조, 원문을 확보하지 못한 조항의 미기재) (#196)
* 동사형 구어(서술성 명사 대신 고유어 동사로 행위를 서술한 표현)의 서술성 명사 대체 규칙 추가 (구어 어휘 목록의 넓히다와 줄이다 포함) (#197)

### juja-builder
- Added provisions of rules cited in the manuscripts to the rule on law articles quoted by the RFP, covering domestic or foreign rules that set compliance duties, such as statutes, administrative rules, guidelines, and certification standards (the rule name and the provision number are compared with the current original text, key terms are confirmed in the original text by string matching in code, and a provision whose original text cannot be obtained is not written) (#196)
- Added a rule that replaces a verb-form colloquialism, an action stated with a native verb in place of a predicative noun, with the predicative noun of the same meaning, and added 넓히다 (확대) and 줄이다 (축소, 절감) to the colloquial word list (#197)

* RFP 인용 법조문 규칙의 적용 대상에 준수 의무를 정한 국내외 규범(법령, 행정규칙, 지침, 인증 기준 등)의 원고 인용 조항 추가 (규범 명칭 및 조항 번호의 현행 원문 대조, 핵심어의 코드 기반 문자열 대조, 원문을 확보하지 못한 조항의 미기재) (#196)
* 동사형 구어(서술성 명사 대신 고유어 동사로 행위를 서술한 표현)의 서술성 명사 대체 규칙 추가 (구어 어휘 목록의 넓히다와 줄이다 포함) (#197)

## 2026-12-06

### ieum-deck
- Added the reason to the number declaration rule (a number declaration can answer "So what does it mean?" and "Why can you say that?" only after it is broken down further into its sub-items) (#194)
- Added the reason to the exaggerating modifier rule (an exaggerating modifier can answer "So what does it mean?" and "Why can you say that?" only after the content is made more specific) (#195)
- Added the reason to the rule that keeps content from being replaced with codes, numbers, abbreviations, or summary labels (such a replacement can answer "So what does it mean?" and "Why can you say that?" only after the reader consults the original or that location) (#195)

* 숫자 선언 규칙에 이유 추가 (숫자 선언은 하위 항목으로 더 분해해야 "그래서 무엇을 의미하는가"와 "왜 그렇게 말할 수 있는가"에 답할 수 있음) (#194)
* 과장 수식어 규칙에 이유 추가 (과장 수식어는 내용을 더 구체화해야 "그래서 무엇을 의미하는가"와 "왜 그렇게 말할 수 있는가"에 답할 수 있음) (#195)
* 내용을 코드, 번호, 약칭, 요약 문구로 치환하지 않는 규칙에 이유 추가 (치환한 표현은 원문이나 해당 위치를 확인해야 "그래서 무엇을 의미하는가"와 "왜 그렇게 말할 수 있는가"에 답할 수 있음) (#195)

### juja-builder
- Added the reason to the number declaration rule (a number declaration can answer "So what does it mean?" and "Why can you say that?" only after it is broken down further into its sub-items) (#194)
- Added the reason to the exaggerating modifier rule (an exaggerating modifier can answer "So what does it mean?" and "Why can you say that?" only after the content is made more specific) (#195)

* 숫자 선언 규칙에 이유 추가 (숫자 선언은 하위 항목으로 더 분해해야 "그래서 무엇을 의미하는가"와 "왜 그렇게 말할 수 있는가"에 답할 수 있음) (#194)
* 과장 수식어 규칙에 이유 추가 (과장 수식어는 내용을 더 구체화해야 "그래서 무엇을 의미하는가"와 "왜 그렇게 말할 수 있는가"에 답할 수 있음) (#195)

## 2026-12-04

### blockwriter
- Added itemized sentence rules to the content writing rules of the manuscript (one item at the □, ○, -, or ㆍ level holds one sentence, and sentences stay within the set hierarchy of levels) (#192)

* 원고의 내용 작성 규칙에 개조식 문장 규칙 추가 (□, ○, -, ㆍ 계위의 항목 하나에 문장 하나 작성, 정해진 계위 체계 준수) (#192)

### ieum-deck
- Added a rule that asks for a formal written style in headlines and body text to the writing rules (#192)
- Added a rule to the writing rules that describes the relation between concepts in words in place of formula-style notation joined with operator symbols ("security + operations = trust" and so on), with real formulas such as numeric calculations kept as they are (#192)
- Added a scope rule to the methods reference that fits the scope and method of modules and Tasks to the limits of the available resources (#192)

* 작성 규칙에 헤드라인과 본문의 격식 있는 문어체 작성 규칙 추가 (#192)
* 작성 규칙에 연산 기호로 개념을 연결한 산식형 표기("보안 + 운영 = 신뢰" 등)를 풀어서 서술하는 규칙 추가 (수치 계산식 등 실제 수식은 그대로 사용) (#192)
* 방법론 참조 문서에 모듈과 Task의 범위 및 방법을 가용 가능한 자원의 한계에 맞추어 설정하는 규칙 추가 (#192)

### juja-builder
- Added a rule to the sentence rules that keeps itemized sentences within the set hierarchy of levels (#192)
- Added a rule to the sentence rules that describes the relation between concepts in words in place of formula-style notation joined with operator symbols ("security + operations = trust" and so on), with real formulas such as numeric calculations kept as they are (#192)
- Added a scope rule to the methods reference that fits the scope and method of modules and Tasks to the limits of the available resources (#192)

* 문장 규율에 개조식 문장의 계위 체계 준수 규칙 추가 (#192)
* 문장 규율에 연산 기호로 개념을 연결한 산식형 표기("보안 + 운영 = 신뢰" 등)를 풀어서 서술하는 규칙 추가 (수치 계산식 등 실제 수식은 그대로 사용) (#192)
* 방법론 참조 문서에 모듈과 Task의 범위 및 방법을 가용 가능한 자원의 한계에 맞추어 설정하는 규칙 추가 (#192)

## 2026-12-03

### blockwriter
- Added a cell fitting item to the kickoff questions, which places a table that meets a page boundary so that no cell splits across two pages (off by default, with semi-automatic and fully automatic as choices, and semi-automatic used for a request that names no level) (#189)
- Added the `--cell-break` build option that splits every table by cell at page boundaries (#189)
- Added the page boundary line `(쪽 경계: 셀 단위 나눔 | 나눔 | 나누지 않음)` to the manuscript notation, which sets the division of one table (priority over `--cell-break`, label key `notation.pagesplit`) (#189)
- Added a line tidying margin item to the kickoff questions, which sets the number of characters kept at the line end when line tidying is on (base by default, with +1 character and +2 characters as choices) (#189)
- Added □ rules to the content writing rules of the manuscript (a □ uses a symbol only when convention or grammar requires it, states the higher concept that covers all its sub-items, and is not repeated at the level below) (#190)
- Changed the choice of □ style to follow what the section delivers to the reader (sentence style for sections that deliver claims; keyword style for sections that organize facts, composition, and procedures such as SWOT analysis and AHP analysis) (#191)

* 쪽 경계에 걸린 표의 셀이 두 쪽으로 나뉘지 않게 표를 배치하는 셀 맞춤 항목을 착수 질의에 추가 (기본 미적용, 선택 반자동 및 완전 자동, 범위 지정 없는 요청은 반자동으로 진행) (#189)
* 모든 표를 쪽 경계에서 셀 단위로 나누는 build 옵션 `--cell-break` 추가 (#189)
* 표 하나의 나눔 방식을 정하는 쪽 경계 줄 `(쪽 경계: 셀 단위 나눔 | 나눔 | 나누지 않음)`을 원고 표기에 추가 (`--cell-break`보다 우선 적용, 라벨 키 `notation.pagesplit`) (#189)
* 줄 정리 적용 시 줄 끝에 남길 글자 수를 정하는 줄 정리 여유 항목을 착수 질의에 추가 (기본 기준, 선택 +1자 및 +2자) (#189)
* 원고의 내용 작성 규칙에 □ 규칙 추가 (관행이나 문법이 요구하는 기호만 사용, 하위 항목 전체를 포괄하는 상위 개념 제시, 하위 계위에서 □ 내용의 반복 지양) (#190)
* □ 문체의 선택 기준을 절이 독자에게 전달하는 내용으로 변경 (주장을 전달하는 절은 문장형, 사실과 구성 및 절차를 정리하는 절은 키워드형, 절차 예시는 SWOT 분석과 AHP 분석 등) (#191)

### ieum-deck
- Added headline rules to the writing rules and a matching item to the expressions checked in review (a headline uses a symbol only when convention or grammar requires it, with the symbols in the original wording of an RFP name among the examples, states the higher concept that covers all the body items, and is not repeated by body titles, cell titles, panel headers and first lines) (#190)

* 작성 규칙과 검수 확인 표현에 헤드라인 규칙 추가 (관행이나 문법이 요구하는 기호만 사용, 기호 예시에 RFP 원문 표기의 기호 포함, 본문 항목 전체를 포괄하는 상위 개념 제시, 본문의 제목과 첫 줄에서 헤드라인 문구의 반복 지양) (#190)

### juja-builder
- Added a cell fitting item to the kickoff questions, which places a table that meets a page boundary so that no cell splits across two pages (off by default, with semi-automatic and fully automatic as choices, and semi-automatic used for a request that names no level) (#189)
- Added the `--cell-break` build option that splits every table by cell at page boundaries (#189)
- Added the page boundary directive `(쪽 경계: 셀 단위 나눔 | 나눔 | 나누지 않음)` to the manuscript notation, which sets the division of one table (priority over `--cell-break`) (#189)
- Added a line tidying margin item to the kickoff questions, which sets the number of characters kept at the line end when line tidying is on (base by default, with +1 character and +2 characters as choices) (#189)
- Changed the long-table HITL notice of build to leave out a table divided at page boundaries by `--cell-break` or the page boundary directive (#189)
- Added □ heading rules to the □ heading style section and a matching item to the deep review (a □ heading uses a symbol only when convention or grammar requires it, with the symbols in the original wording of an RFP name among the examples, states the higher concept that covers all its sub-items, and is not repeated at the level below) (#190)
- Changed the □ heading style to follow what the section delivers to the reader (argument sections that deliver claims add conclusions and recommendations; descriptive sections that organize facts, composition, and procedures add analysis and derivation procedures such as SWOT analysis and AHP analysis) (#191)
- Changed the (안) suffix in direction (draft) sections of the pre-diagnosis report to apply to sentence-type □ headings that state a strategy or initiative (#191)

* 쪽 경계에 걸린 표의 셀이 두 쪽으로 나뉘지 않게 표를 배치하는 셀 맞춤 항목을 착수 질의에 추가 (기본 미적용, 선택 반자동 및 완전 자동, 범위 지정 없는 요청은 반자동으로 진행) (#189)
* 모든 표를 쪽 경계에서 셀 단위로 나누는 build 옵션 `--cell-break` 추가 (#189)
* 표 하나의 나눔 방식을 정하는 쪽 경계 지시 줄 `(쪽 경계: 셀 단위 나눔 | 나눔 | 나누지 않음)`을 원고 표기에 추가 (`--cell-break`보다 우선 적용) (#189)
* 줄 정리 적용 시 줄 끝에 남길 글자 수를 정하는 줄 정리 여유 항목을 착수 질의에 추가 (기본 기준, 선택 +1자 및 +2자) (#189)
* `--cell-break`나 쪽 경계 지시 줄로 쪽 경계에서 나누는 표를 build의 장표 HITL 안내 대상에서 제외하도록 변경 (#189)
* □ 제목의 문체 절과 심층 검토에 □ 제목 규칙 추가 (관행이나 문법이 요구하는 기호만 사용, 기호 예시에 RFP 원문 표기의 기호 포함, 하위 항목 전체를 포괄하는 상위 개념 제시, 하위 계위에서 □ 제목 내용의 반복 지양) (#190)
* □ 제목의 문체 기준을 절이 독자에게 전달하는 내용으로 변경 (주장을 전달하는 논증 절에 결론 및 제언 추가, 사실과 구성 및 절차를 정리하는 정리 절에 SWOT 분석과 AHP 분석 등의 분석 및 도출 절차 추가) (#191)
* 사전진단보고서 방향(안) 절의 (안) 표기 대상을 전략이나 과제를 서술하는 문장형 □ 제목으로 변경 (#191)

## 2026-12-02

### blockwriter
- Added a tense rule to the grammar writing rule of sentence-style □ headings (the tense of each predicate matches the time of the event it describes) (#187)

* 문장형 □의 문법 작성 규칙에 시제 규칙 추가 (서술어의 시제와 서술하는 사건 시점의 일치) (#187)

### ieum-deck
- Changed the three-step grammar check to a four-step grammar check that runs restoration, agreement, tense and parallelism in order (the added tense step confirms that the tense of each predicate matches the time of the event it describes, with the past tense for a completed event, the present tense for an event in progress and a future expression for a scheduled event) (#187)
- Added a number rule to the figures section of the text rules (before using a number, the writer identifies which part of the message it supports and confirms that it fits the content of the whole deck and that deleting it would weaken the message, then checks every number against the same conditions again after writing the storyboard) (#188)

* 3단계 문법 점검을 복원, 호응, 시제, 병렬 순서의 4단계 문법 점검으로 변경 (추가한 시제 단계는 서술어의 시제와 사건 시점의 일치 확인, 완료된 사건의 과거 시제 작성, 진행 중인 사건의 현재 시제 작성, 예정된 사건의 미래 표현 작성) (#187)
* 텍스트 규범의 수치 절에 숫자의 메시지 규칙 추가 (숫자 사용 전 메시지 지지 부분, 덱 전체 내용과의 부합, 삭제 시 메시지 전달의 약화 여부 확인 및 storyboard 작성 후 재점검) (#188)

### juja-builder
- Changed the three-step grammar check to a four-step grammar check that runs restoration, agreement, tense and parallelism in order (the added tense step confirms that the tense of each predicate matches the time of the event it describes, with the past tense for a completed event, the present tense for an event in progress and a future expression for a scheduled event) (#187)
- Added a number rule to the sentence discipline section and a "message of numbers" item to the in-depth review, which the self-review of the planning report path and the pre-diagnosis report path also runs (before using a number, the writer identifies which part of the message it supports and confirms that it fits the content of the whole manuscript and that deleting it would weaken the message) (#188)

* 3단계 문법 점검을 복원, 호응, 시제, 병렬 순서의 4단계 문법 점검으로 변경 (추가한 시제 단계는 서술어의 시제와 사건 시점의 일치 확인, 완료된 사건의 과거 시제 작성, 진행 중인 사건의 현재 시제 작성, 예정된 사건의 미래 표현 작성) (#187)
* 문장 규율과 심층 검토 항목에 숫자의 메시지 규칙 추가 (숫자 사용 전 메시지 지지 부분, 원고 전체 내용과의 부합, 삭제 시 메시지 전달의 약화 여부 확인, 기획보고서 및 사전진단보고서 작성 경로의 자체 검토 항목에도 반영) (#188)

## 2026-11-29

### blockwriter
- Changed the restoration rule of sentence-style □ headings to a grammar writing rule that covers restoration, agreement and parallelism (restoration with the omitted particles, predicate, subject and ending, agreement of the predicate with the subject, object and adverbials, the same grammatical form for the sentence-style □ headings of one section and for joined parts, and "및" preferred by report convention) (#186)

* 문장형 □의 복원 규칙을 복원, 호응, 병렬을 다루는 문법 작성 규칙으로 변경 (생략된 조사, 서술어, 주어, 종결 어미의 복원, 서술어와 주어, 목적어, 부사어의 호응, 같은 절의 문장형 □와 접속 성분의 문법 형태 통일, 보고서 관행에 따른 "및" 우선 사용) (#186)

### ieum-deck
- Changed the grammar check that restores a Korean noun-ending sentence to a three-step grammar check that runs restoration, agreement and parallelism in order (restoring the omitted particles, predicate and subject, reading the predicate with each sentence part, and giving items at the same level and joined parts the same grammatical form, with "및" preferred by report convention) (#186)

* 명사형 종결 문장의 평서문 복원 점검을 복원, 호응, 병렬 순서의 3단계 문법 점검으로 변경 (생략된 조사, 서술어, 주어의 복원, 서술어와 각 성분의 호응 확인, 같은 계층 항목과 접속 성분의 문법 형태 통일, 보고서 관행에 따른 "및" 우선 사용) (#186)

### juja-builder
- Changed the grammar check that restores a Korean noun-ending sentence to a three-step grammar check that runs restoration, agreement and parallelism in order (restoring the omitted particles, predicate and subject, reading the predicate with each sentence part, and giving items at the same level and joined parts the same grammatical form, with "및" preferred by report convention) (#186)

* 명사형 종결 문장의 평서문 복원 점검을 복원, 호응, 병렬 순서의 3단계 문법 점검으로 변경 (생략된 조사, 서술어, 주어의 복원, 서술어와 각 성분의 호응 확인, 같은 계층 항목과 접속 성분의 문법 형태 통일, 보고서 관행에 따른 "및" 우선 사용) (#186)

## 2026-11-28

### blockwriter
- Added a rule to write each sentence-style □ heading so that it restores to a natural declarative sentence with the same meaning when the omitted particles and the ending are added (#182)
- Changed the wording of the instructions to name the actual act instead of stock words such as 판정, 평가 and 짝, keeping 평가 for institutional and established concepts (#183)

* 문장형 □가 생략된 조사와 종결 어미를 갖추었을 때 의미가 같은 자연스러운 평서문으로 복원되도록 작성하는 규칙 추가 (#182)
* 판정, 평가, 짝 등 상투 어휘 대신 실제 행위를 나타내는 어휘로 지침 문구 변경 (제도 용어와 확립된 개념의 평가는 유지) (#183)

### ieum-deck
- Added a grammar check that restores a Korean noun-ending sentence to a declarative sentence with the omitted particles and the ending in place (rewriting of sentences that do not restore naturally or that change meaning) (#182)
- Changed the agreement check of noun-style headlines from reading the result with "함" added to the declarative restoration check (#182)
- Added 판정 to the lint WARN words (#183)
- Added calques of English predicates to the review items that lint does not check (#183)
- Changed the wording of the instructions to name the actual act instead of stock words such as 판정, 평가 and 짝, keeping 평가 for institutional and established concepts (#183)
- Added 쓰다 and 잇다 to the colloquial markers, replaced with formal words such as 사용, 작성 and 연계 (#184)
- Added a rule that replaces words whose double consonant (ㄲ, ㄸ, ㅃ, ㅆ, ㅉ) gives a strong colloquial tone, such as 뽑다, 쓰다 and 짝, with formal words of the same meaning (#184)
- Changed the scope of the double-consonant rule to vocabulary words, keeping tense and grammar forms such as 하였음 and 있음 as they are (#185)

* 명사형 종결 문장을 생략된 조사와 종결 어미를 갖춘 평서문으로 복원하는 문법 점검 추가 (자연스럽게 복원되지 않거나 의미가 달라지는 문장의 재작성) (#182)
* 명사형 헤드라인의 호응 점검을 "함" 붙여 읽기에서 평서문 복원 점검으로 변경 (#182)
* lint WARN 어휘에 판정 추가 (#183)
* lint가 검사하지 않는 검수 항목에 영어 서술어 직역 추가 (#183)
* 판정, 평가, 짝 등 상투 어휘 대신 실제 행위를 나타내는 어휘로 지침 문구 변경 (제도 용어와 확립된 개념의 평가는 유지) (#183)
* 구어체 표지에 쓰다, 잇다 추가 (사용, 작성, 연계 등 격식 어휘로 대체) (#184)
* 쌍자음(ㄲ, ㄸ, ㅃ, ㅆ, ㅉ)이 들어 구어 어감이 강한 어휘(뽑다, 쓰다, 짝 등)를 같은 뜻의 격식 어휘로 대체하는 규칙 추가 (#184)
* 쌍자음 규칙의 적용 대상을 낱말 자체에 쌍자음이 든 어휘로 변경 (하였음, 있음 등 시제와 문법 표현은 그대로 사용) (#185)

### juja-builder
- Added a grammar check that restores a Korean noun-ending sentence to a declarative sentence with the omitted particles and the ending in place (rewriting of sentences that do not restore naturally or that change meaning) (#182)
- Added a `check tone` warning for 판정 (#183)
- Added calques of English predicates to the vocabulary notes outside code detection (#183)
- Renamed the 평가 column of 03_자료대장 to 검토 결과 (#183)
- Changed the wording of the instructions to name the actual act instead of stock words such as 판정, 평가 and 짝, keeping 평가 for institutional and established concepts (#183)
- Added 쓰다 and 잇다 to the vocabulary notes outside code detection, replaced with formal words such as 사용, 작성 and 연계 (#184)
- Added a rule that replaces words whose double consonant (ㄲ, ㄸ, ㅃ, ㅆ, ㅉ) gives a strong colloquial tone, such as 뽑다, 쓰다 and 짝, with formal words of the same meaning (#184)
- Changed the scope of the double-consonant rule to vocabulary words, keeping tense and grammar forms such as 하였음 and 있음 as they are (#185)

* 명사형 종결 문장을 생략된 조사와 종결 어미를 갖춘 평서문으로 복원하는 문법 점검 추가 (자연스럽게 복원되지 않거나 의미가 달라지는 문장의 재작성) (#182)
* `check tone`의 판정 경고 추가 (#183)
* 코드 색출 대상 밖의 어휘 안내에 영어 서술어 직역 추가 (#183)
* 03_자료대장의 평가 열 명칭을 검토 결과로 변경 (#183)
* 판정, 평가, 짝 등 상투 어휘 대신 실제 행위를 나타내는 어휘로 지침 문구 변경 (제도 용어와 확립된 개념의 평가는 유지) (#183)
* 코드 색출 대상 밖의 어휘 안내에 쓰다, 잇다 추가 (사용, 작성, 연계 등 격식 어휘로 대체) (#184)
* 쌍자음(ㄲ, ㄸ, ㅃ, ㅆ, ㅉ)이 들어 구어 어감이 강한 어휘(뽑다, 쓰다, 짝 등)를 같은 뜻의 격식 어휘로 대체하는 규칙 추가 (#184)
* 쌍자음 규칙의 적용 대상을 낱말 자체에 쌍자음이 든 어휘로 변경 (하였음, 있음 등 시제와 문법 표현은 그대로 사용) (#185)

## 2026-11-26

### ieum-deck
- Added a rule that describes the work, actions, procedures and guidelines of individuals, organizations and society through the actor and the actual action, without depicting them as the workings of a computer, machine or software architecture (input, processing, output, pass, gate and so on) (#181)

* 개인, 조직, 사회의 업무, 행동, 절차, 지침 등을 행위 주체와 실제 행위로 서술하는 규칙 추가 (컴퓨터, 기계, 소프트웨어 구조의 작동 방식처럼 묘사한 서술의 방지) (#181)

### juja-builder
- Changed the scope of the rule against writing materials and people's opinions as if machine-processed to cover the work, actions, procedures and guidelines of individuals, organizations and society (#181)

* 자료와 사람의 의견을 기계 처리처럼 적지 않는 규칙의 적용 범위를 개인, 조직, 사회의 업무, 행동, 절차, 지침 등으로 확대 변경 (#181)

## 2026-11-24

### ieum-deck
- Added a sentence rule that asks "So what does it mean?" and "Why can you say that?" after a sentence is written, and rewrites a sentence that cannot answer both questions right away (#180)
- Added an item to the expressions checked in review: a sentence that still reads naturally, with its meaning unchanged, when "the author", "to the author", "the model that wrote the text", or "the AI provider" is put in front of it, rewritten as content that reads naturally from the reader's point of view (#180)

* 문장을 쓴 뒤 "그래서 무엇을 뜻하는가"와 "왜 그렇게 말할 수 있는가"를 되묻는 문장 규칙 추가 (두 질문에 바로 답하지 못하는 문장의 재작성) (#180)
* 검수 확인 표현에 문장 앞에 '작성자가', '작성자에게', '글을 작성한 모델이', 'AI 제공자가'를 붙여도 원래 뜻 그대로 읽히는 문장 항목 추가 (독자 관점의 자연스러운 내용으로 재작성) (#180)

### juja-builder
- Added a sentence rule that asks "So what does it mean?" and "Why can you say that?" after a sentence is written, and rewrites a sentence that cannot answer both questions right away (#180)
- Added a step to the reader perspective rules that restores an omitted subject by putting "the author", "to the author", "the model that wrote the text", or "the AI provider" in front of the sentence, and rewrites a sentence that still reads naturally with its meaning unchanged (#180)
- Changed the fix for a sentence that fails the deletion test from replacing it with engagement content to rewriting it as content that reads naturally from the reader's point of view (#180)

* 문장을 쓴 뒤 "그래서 무엇을 뜻하는가"와 "왜 그렇게 말할 수 있는가"를 되묻는 문장 규칙 추가 (두 질문에 바로 답하지 못하는 문장의 재작성) (#180)
* 독자 관점 서술 규칙에 문장 앞에 '작성자가', '작성자에게', '글을 작성한 모델이', 'AI 제공자가'를 붙이는 생략 주어 복원 절차 추가 (원래 뜻 그대로 읽히는 문장의 재작성) (#180)
* 삭제 테스트에 해당하는 문장의 처리를 과업 내용 교체에서 독자 관점의 자연스러운 내용 재작성으로 변경 (#180)

## 2026-11-22

### Common
- Fixed HWPX processing broken by python-hwpx 7.0, which removed the style_id_ref argument of add_paragraph and moved export_markdown to a separate package, by pinning python-hwpx to 6.12.0 (HWPX builds stopping in blockwriter and juja-builder, tables missing from hwpx inputs in ieum-deck) (#178)

* python-hwpx 7.0의 add_paragraph style_id_ref 인자 삭제와 export_markdown 이동에 따른 HWPX 처리 오류 수정 (python-hwpx 6.12.0 고정, blockwriter와 juja-builder의 HWPX 생성 중단, ieum-deck의 hwpx 입력 표 누락) (#178)

### blockwriter
- Changed the error messages for a missing python-hwpx and a failed skeleton load to guide the reinstall of the pinned version (#178)

* python-hwpx 미설치 오류와 스켈레톤 로드 실패 오류의 안내를 고정 버전 재설치로 변경 (#178)

### ieum-deck
- Added a sentence rule that states the same content in the positive form, with the reason that a positive sentence states the target state directly (#177)
- Added a python-hwpx version check to `setup_deps.py --check`, which fails when a version other than 6.12.0 is installed (#178)

* 같은 내용의 긍정 표현 서술 규칙 추가 (목표 상태를 직접 나타내는 긍정 문장의 명료성을 근거로 명시) (#177)
* `setup_deps.py --check`의 python-hwpx 버전 판정 추가 (6.12.0 외 버전 설치 시 실패 처리) (#178)

### juja-builder
- Added a sentence rule that states the same content in the positive form, with the reason that a positive sentence states the target state directly (#177)
- Changed the error messages for a missing python-hwpx and a failed skeleton load to guide the reinstall of the pinned version (#178)

* 같은 내용의 긍정 표현 서술 규칙 추가 (목표 상태를 직접 나타내는 긍정 문장의 명료성을 근거로 명시) (#177)
* python-hwpx 미설치 오류와 스켈레톤 로드 실패 오류의 안내를 고정 버전 재설치로 변경 (#178)

## 2026-11-18

### Common
- Added the source omission judgment item to the kickoff questions, which lets the model leave out sources in sections where a source is not customary (business overview, summary, To-Be, future plans, expected effects, methodology and so on), off by default and with a notice of the risks of missing and untraceable sources when turned on (#174)
- Added security-restricted material, personal information and internal reasoning to the items never cited as sources, whether or not source omission judgment is on (#174)
- Added a rule that puts no source on form elements such as the cover, table of contents and dividers (cover, table of contents and page header in blockwriter), whether or not source omission judgment is on (#174)

* 관행상 출처 표기가 어울리지 않는 절(사업 개요, 요약, To-Be, 향후 계획, 기대효과, 방법론 등)의 출처를 모델 판단으로 생략하는 출처 생략 판단 항목을 착수 질의에 추가 (기본 미적용, 적용 시 출처 누락과 출처 추적 불가 위험 안내) (#174)
* 출처로 기재하지 않는 대상에 보안 자료, 개인정보 자료, 내부 추론 추가 (출처 생략 판단의 적용 여부와 관계없이 적용) (#174)
* 표지, 목차, 간지 등 양식 요소에 출처를 달지 않는 규칙 추가 (blockwriter는 표지, 목차, 머리말 등, 출처 생략 판단의 적용 여부와 관계없이 적용) (#174)

### ieum-deck
- Added a vocabulary-level rule that keeps jargon and software-design phrasing within the reader's level, with design phrasing limited to system architecture explanations, and prevents oversimplification that underestimates the reader (#176)
- Added a rule that states specialized and technical content accurately, plainly and clearly (#176)
- Added a grammar rule that applies regardless of headline style, technicality or plainness (#176)
- Added a self-contained slide rule that puts the needed content on the slide when referring to another slide, page, source, data and so on, without replacing content with codes, numbers, abbreviations or summary labels (#176)

* 독자 수준에 맞춘 어휘 규칙 추가 (전문용어와 소프트웨어 설계 어투의 남발 및 독자를 과소평가한 과잉 평이화 방지, 설계 어투는 시스템 아키텍처 설명에만 사용) (#176)
* 전문적, 기술적 내용의 정확하고 쉽고 명료한 서술 규칙 추가 (#176)
* 헤드라인 문체, 글의 전문성 및 평이함 정도와 무관한 문법 준수 규칙 추가 (#176)
* 슬라이드 자기완결 규칙 추가 (다른 슬라이드, 쪽, 문헌, 데이터 등의 언급 시 필요한 내용의 해당 슬라이드 기재 및 코드, 번호, 약칭, 요약 문구 등으로의 내용 치환 금지) (#176)

### juja-builder
- Added a rule against oversimplification that underestimates the reader (#176)
- Added a rule that states specialized and technical content accurately, plainly and clearly (#176)

* 독자를 과소평가한 과잉 평이화 방지 규칙 추가 (#176)
* 전문적, 기술적 내용의 정확하고 쉽고 명료한 서술 규칙 추가 (#176)

## 2026-11-17

### ieum-deck
- Changed the kickoff questions to collect only the inputs, constraints and choices that the user alone holds, with the table of contents first presented at step 3 structure confirmation for every output type (#172)
- Changed kickoff item 9 to check whether designated contents exist (RFP contents, evaluation item order, user-set contents and so on), with the table of contents of other decks designed at step 3 (previously a table of contents proposed at kickoff for general use) (#172)

* 착수 질의의 수집 대상을 사용자만 가진 입력, 제약, 선택지로 변경 (목차 첫 제시는 산출 대상과 관계없이 3단계 구성 확정) (#172)
* 착수 질의 9번을 지정 목차의 유무 확인으로 변경 (지정 목차가 없는 덱의 목차는 3단계에서 설계, 기존 일반 용도의 착수 시점 목차 제안) (#172)

### juja-builder
- Changed the kickoff questions to collect only the inputs, constraints and choices that the user alone holds, with the table of contents first presented at step 2 structure finalization for proposals and pre-diagnosis reports and at step 1 planning design for planning reports (#172)
- Changed the output range item of the pre-diagnosis report kickoff questions to full or partial, with a partial range given as RFP task item names (previously full table of contents or selected chapters) (#172)
- Changed the type items of the pre-diagnosis report and planning report kickoff questions to show type names only (previously the planning report example tables with chapter structures) (#172)

* 착수 질의의 수집 대상을 유저만 가진 입력, 제약, 선택지로 변경 (목차 첫 제시는 제안서와 사전진단보고서의 2단계 구성 확정, 기획보고서의 1단계 기획 설계) (#172)
* 사전진단보고서 착수 질의의 산출 범위를 전체 또는 일부로 변경 (일부 범위는 RFP 과업 내용의 항목명으로 지정, 기존 전체 목차 또는 선택 장) (#172)
* 사전진단보고서와 기획보고서 착수 질의의 유형 제시를 유형명으로 변경 (기존 기획보고서의 장 구성 포함 예시 표 제시) (#172)

## 2026-11-16

### ieum-deck
- Changed term notes of number-style decks to a sentence with the term as its subject (previously `(term) explanation`, which ※-style decks keep) (#170)
- Added a note rule that starts each note item of a number-style deck without an opening parenthesis (#170)
- Changed run-on notes (`footnoteInline`) to separate items with 3 spaces (previously 1 space) (#170)
- Changed notes with different labels on `footnoteInline` slides to keep one line each with its own label (previously run on in one paragraph) (#170)

* 번호 표기 덱의 용어 주석 형식을 "용어는 설명"으로 변경 (기존 `(용어) 설명`, ※ 표기 덱은 기존 형식 유지) (#170)
* 번호 표기 덱의 주석 항목을 괄호 없이 시작하는 기준 추가 (#170)
* 이어 쓴 주석(`footnoteInline`)의 항목 사이 간격을 공백 3칸으로 변경 (기존 1칸) (#170)
* `footnoteInline` 슬라이드에서 라벨이 다른 주석의 조판을 줄마다 각자의 라벨을 붙이는 형태로 변경 (기존 1문단 이어 쓰기) (#170)

## 2026-11-15

### ieum-deck
- Changed the contents template to take 2-12 chapters (previously 2-7), numbered Ⅰ-Ⅹ and then XI, XII (#156)
- Changed contents with 8 or more chapters to a narrower item step, with the list centered vertically on the slide (#156)
- Changed md2storyboard to number the 11th and 12th chapters XI and XII instead of 11 and 12 (#156)
- Added a lint FAIL for contents with more than 12 items that asks to merge chapters (#156)
- Fixed single-series bar charts with the first bar highlighted showing a category added in PowerPoint in the highlight color (#156)
- Changed the Harvey ball legend rule to place the legend next to the table (previously above the table) (#158)
- Changed the procedure to read references/methods.md before composing modules and Tasks, including conversions where the manuscript already has a structure (#160)
- Changed the methods.md reading scope to the Application rules, Type judgment, Common norms and engagement type sections (previously the engagement type section) (#160)
- Added a chart use rule that recommends item comparison and time series charts for data with 4 or more category items, as a conventional example (#162, #166)
- Added a table rule for data with 2 or fewer items and a bar chart rule for sources that give just 3 items (#162)
- Added a placement rule that puts a 3-item bar chart in a cell narrowed to its bar count (#162)
- Added a chart categories rule that keeps all source categories, consecutive source periods and whole compositions (#162)
- Changed the chart label adjustment step to keep only the series the message needs (previously the items and series) (#162)
- Changed the regional bar chart of the analysis_four sample to 5 categories (previously 3) (#162)
- Changed the image caption rule to cover any text that describes the image, such as a caption or a title (previously the caption field) (#164)
- Added an image caption rule that gives an image left without a caption no describing text in another form either (#164)
- Fixed the kickoff item 20 theme color option to describe the emphasized bar as a theme-family color deeper than the plain bars (previously deeper than the theme color) (#168)
- Changed the secondary gray of custom-color decks to the achromatic #595959 written in themeColors.textMuted (previously the navy theme's blue gray #52596C) (#168)

* 목차 템플릿의 장 범위를 Ⅰ-Ⅹ와 XI, XII 번호의 2-12개로 변경 (기존 2-7개) (#156)
* 8개 이상 장의 목차를 좁힌 항목 간격과 슬라이드 위아래 가운데 배치로 변경 (#156)
* md2storyboard의 11번째와 12번째 장 번호를 XI, XII로 변경 (기존 11, 12) (#156)
* 목차 항목 12개 초과 시 장 병합을 안내하는 lint FAIL 추가 (#156)
* 첫 막대를 강조한 단일 계열 막대 차트에서 PowerPoint로 추가한 범주의 강조색 표시 오류 수정 (#156)
* 하베이 볼 범례의 배치 규정을 표에 인접한 위치로 변경 (기존 표 위) (#158)
* 모듈과 Task 구성 전에 references/methods.md를 읽도록 절차 변경 (원고에 구성이 있는 변환 경로 포함) (#160)
* methods.md의 읽는 범위를 적용 규칙, 유형 판별, 공통 규범, 과업 유형 절로 변경 (기존 과업 유형 절) (#160)
* 항목 비교와 시계열 차트에 범주 축 항목 4개 이상을 관행적으로 권장하는 채택 기준 추가 (#162, #166)
* 항목 2개 이하 데이터의 표 제시 기준과 항목 3개만 제공하는 원자료의 막대 차트 기준 추가 (#162)
* 항목 3개 막대 차트를 막대 수에 맞춘 좁은 칸에 두는 배치 기준 추가 (#162)
* 원자료의 범주 전체, 연속 시점, 구성비 전체를 차트에 유지하는 범주 기준 추가 (#162)
* 차트 레이블 조정 단계에서 남기는 대상을 메시지에 필요한 계열로 변경 (기존 항목과 계열) (#162)
* analysis_four 견본의 지역별 막대 차트 범주를 5개로 변경 (기존 3개) (#162)
* 이미지 캡션 기준의 적용 대상을 캡션이나 제목 등 이미지를 설명하는 문구 전체로 변경 (기존 caption 필드) (#164)
* 캡션 생략 대상 이미지에 다른 형식의 설명 문구도 달지 않는 기준 추가 (#164)
* 착수 질의 20번 테마색 선택지의 강조 막대 설명을 일반 막대보다 짙은 테마 색 계열로 수정 (기존 테마 색보다 짙은 색) (#168)
* 사용자 지정 색 덱의 보조 회색을 themeColors.textMuted의 무채색 #595959로 변경 (기존 navy 테마의 청회색 #52596C) (#168)

## 2026-11-14

### Common
- Changed spoken-style phrases and placeholder nouns in the skill documents and script comments to formal wording in both Korean and English, with no change in behavior (#146)

* 한국어판과 영어판의 스킬 문서와 스크립트 주석에서 구어체 표현과 빈자리 명사를 격식체 문구로 변경 (동작 변화 없음) (#146)

### blockwriter
- Changed TOC page numbers from renderer estimates to bookmarks and page reference fields that Hangul and Word calculate, with `?` shown until the first calculation (#140)
- Added the `--toc-scope` build option that sets the items listed in the TOC, with chapters, sections, tables and figures as the default and subsections and 가나다 headings as additions (#140)
- Removed the `--toc-depth` build option and the `--rhwp` option of build (#140)
- Action needed: replace `--toc-depth` with `--toc-scope` in existing build commands (#140)
- Added a list of tables and a list of figures to the TOC of the chapter form (#140)
- Added the `toc-static` command that turns the TOC page numbers of chosen items into plain text and removes their bookmarks after delivery (#140)
- Added a TOC scope item and a bookmark notice to the planning questions (#140)
- Changed the DOCX TOC from a Word TOC field to ordinary paragraphs, so Word no longer asks to update fields on open (#140)
- Removed the TOC page check lines and the `[stranded TOC heading]` warning from the build output (#140)
- Added source rows written over several lines, where a source line that ends with `;` continues on the next line (#142)
- Changed source rows that start with a source label to a hanging indent, so lines after a break and wrapped lines start where the first source starts (#142)
- Added the `--source-layout` build option that fixes the line layout of source rows, with `auto` as the default and `break` and `inline` as choices (#142)
- Added adjustment lines such as `(조판 조정: 장평 -3, 자간 -2)` that change the ratio, letter spacing and line spacing of the next element or a range by %p against the style value (#142)
- Added source line layout, line tidying and line spacing adjustment items to the planning questions, with no tidying and no line spacing adjustment as the defaults (#142)
- Added page fill guidance for facing pages to the layout rules and review items (#142)
- Fixed literal asterisks such as `*p<0.05, **p<0.01` dropping an asterisk and the last character of the text (#144)
- Changed bold and italic to be recognized only when both inner ends of the asterisks touch a character, so asterisks with a space inside are written as they are (#144)
- Added backslash escapes that write a punctuation character after a backslash as it is, such as `\*` and `\|` (#144)
- Action needed: write the won sign as `원` or `₩` (U+20A9) in manuscripts, because a backslash before a punctuation character is now an escape (#144)
- Changed the planning question guidance so that every choice item shows all of its choices, including items listed outside the question tool (#144)
- Changed the renderer margin of line tidying from a range to 2 characters in a paragraph and 3 characters in a table cell (#144)
- Added a note to the TOC scope item of the planning questions that the list of tables and the list of figures are generated in the chapter form (#148)
- Fixed the planning questions presenting the TOC as optional in the flat form, which has no TOC styles and skips the TOC (#148)
- Fixed a TOC scope of only tables and figures leaving a page with the TOC title alone, so the list of tables or the list of figures now starts on the first TOC page (#150)
- Fixed the tables divided by `--long-table split` getting different column widths, so every divided table now shares the widths sized from the whole table and the column width WARN and INFO lines print once per table (#150)
- Fixed undocumented `--header` align values such as `MIDDLE` being accepted or ending in a traceback, so values other than `LEFT`, `CENTER` and `RIGHT` now stop build with an ERROR line (#150)
- Added a note that a footnote moved from a source line keeps its source label and stays apart from a `[^n]` footnote of the same source under footnote merging (#150)
- Changed the table cell renderer margin of line tidying from 3 characters to 1 character, keeping 2 characters in a paragraph (#152)
- Changed footnotes moved from source lines after body paragraphs to hold the source text without the source label such as `출처:` or `자료:` (#154)
- Changed footnote merging to join a footnote moved from a source line with a `[^n]` footnote of the same source text (#154)
- Added the footnote definition format to the manuscript rules, with a note that a footnote carries no source label (#154)
- Changed the source format to `기관명 또는 저자명(연도), 자료명` (organization or author (year), material name), naming the author beside the organization (#154)

* 목차 쪽번호를 렌더러 추정값에서 한/글과 Word가 계산하는 책갈피와 쪽 참조 필드로 변경 (첫 계산 전에는 `?` 표시) (#140)
* 목차 수록 항목을 정하는 build 옵션 `--toc-scope` 추가 (기본은 장, 절, 표, 그림이며 소절과 가나다 제목 추가 가능) (#140)
* build 옵션 `--toc-depth`와 build의 `--rhwp` 옵션 삭제 (#140)
* 기존 build 명령의 `--toc-depth`를 `--toc-scope`로 교체 필요 (#140)
* chapter 양식의 목차에 표 목차와 그림 목차 추가 (#140)
* 납품 뒤 선택한 항목의 목차 쪽번호를 일반 글자로 바꾸고 책갈피를 지우는 `toc-static` 명령 추가 (#140)
* 기획안 질문에 목차 수록 범위 항목과 책갈피 안내 추가 (#140)
* DOCX 목차를 Word 목차 필드에서 일반 문단으로 변경 (Word가 문서를 열 때 필드 갱신을 묻지 않음) (#140)
* build 출력의 목차 쪽번호 대조 줄과 `[목차 제목 고립]` 경고 삭제 (#140)
* `;`로 끝낸 출처 줄을 다음 줄에 이어 쓰는 출처 줄 나눔 표기 추가 (#142)
* 출처 표기로 시작하는 출처 행을 내어쓰기로 변경 (나눈 줄과 접힌 줄이 첫 출처의 시작 위치에서 시작) (#142)
* 출처 행의 줄 나눔 방식을 고정하는 build 옵션 `--source-layout` 추가 (기본 `auto`, 선택 `break`와 `inline`) (#142)
* 다음 요소나 구간의 장평, 자간, 줄 간격을 스타일 값 대비 증감(%p)으로 바꾸는 조판 조정 줄 `(조판 조정: 장평 -3, 자간 -2)` 추가 (#142)
* 기획안 질문에 출처 줄 나눔, 줄 정리, 줄 간격 조정 항목 추가 (줄 정리와 줄 간격 조정은 기본 미적용) (#142)
* 조판 규칙과 검수 항목에 펼쳐 본 두 쪽의 쪽 채움 지침 추가 (#142)
* `*p<0.05, **p<0.01` 등 글자 그대로 쓴 별표와 문구의 마지막 글자가 출력되지 않던 오류 수정 (#144)
* 굵게와 기울임의 인식 조건을 별표 안쪽 양끝이 글자에 붙은 표기로 변경 (안쪽에 빈칸을 둔 별표는 글자 그대로 출력) (#144)
* 백슬래시를 앞에 둔 문장부호를 글자 그대로 출력하는 이스케이프 표기 추가 (`\*`, `\|` 등) (#144)
* 원고의 원화 기호를 `원` 또는 `₩`(U+20A9)로 표기 필요 (문장부호 앞의 백슬래시는 이스케이프로 처리) (#144)
* 기획안 질문의 선택형 항목마다 선택지 전체를 제시하도록 안내 변경 (질문 도구에 담지 못한 항목 포함) (#144)
* 줄 정리의 렌더러 여유를 범위에서 문단 2글자, 표 셀 3글자의 기준값으로 변경 (#144)
* 기획안 질문의 목차 수록 범위 항목에 표 목차와 그림 목차가 chapter 양식에서 생성된다는 안내 추가 (#148)
* 기획안 질문에서 flat 양식의 목차를 선택 요소로 안내하던 문구 수정 (flat 양식은 목차 스타일이 없어 목차를 생략) (#148)
* 목차 수록 범위가 표와 그림뿐일 때 목차 제목만 있는 쪽이 생기던 오류 수정 (표 목차나 그림 목차가 목차 첫 쪽에서 시작) (#150)
* `--long-table split`으로 나눈 표마다 열 폭이 달라지던 오류 수정 (나눈 표 전체가 표 전체 기준의 열 폭을 공유하며 열 폭 WARN과 INFO 줄은 표마다 1회 출력) (#150)
* 문서에 없는 `--header` 정렬값(`MIDDLE` 등)을 오류 없이 받거나 트레이스백으로 멈추던 오류 수정 (`LEFT`, `CENTER`, `RIGHT` 외의 값은 ERROR로 중단) (#150)
* 출처 줄에서 옮긴 각주가 출처 표기를 유지하여 같은 출처의 `[^n]` 각주와 별도 각주로 남는다는 안내 추가 (#150)
* 줄 정리의 표 셀 렌더러 여유를 3글자에서 1글자로 변경 (문단 2글자는 유지) (#152)
* 본문 문단 뒤 출처 줄에서 옮긴 각주가 출처 표기(`출처:`, `자료:` 등) 없이 출처 문구만 담도록 변경 (#154)
* 출처 각주 통합에서 출처 줄에서 옮긴 각주와 출처 문구가 같은 `[^n]` 각주가 하나로 합쳐지도록 변경 (#154)
* 원고 규칙에 각주 정의 형식과 각주에 출처 표기를 붙이지 않는다는 안내 추가 (#154)
* 출처 형식을 저자명을 병기한 `기관명 또는 저자명(연도), 자료명`으로 변경 (#154)

### ieum-deck
- Changed the ISP items to stop naming the source document while keeping the procedure and work product names (#140)
- Changed the kickoff question guidance so that every choice item shows all of its choices, including items listed outside the question tool (#144)
- Changed the source item format to `기관명 또는 저자명(연도), 자료명` (organization or author (year), material name), naming the author beside the organization (#154)

* ISP 항목에서 출처 문헌의 이름을 빼도록 변경 (절차와 산출물명은 유지) (#140)
* 착수 질의의 선택형 항목마다 선택지 전체를 제시하도록 안내 변경 (질의 도구에 담지 못한 항목 포함) (#144)
* 출처 항목 형식을 저자명을 병기한 `기관명 또는 저자명(연도), 자료명`으로 변경 (#154)

### juja-builder
- Changed TOC page numbers from renderer estimates to bookmarks and page reference fields that 한/글 and Word calculate, with `?` shown until the first calculation (#140)
- Added the `--toc-scope` build option that sets the items listed in the TOC, with chapters, sections, tables and figures as the default and subsections, items, Module and Task as additions (#140)
- Removed the `--toc-depth` build option and the `toc_lists` profile key (#140)
- Action needed: replace `--toc-depth` with `--toc-scope` in existing build commands (#140)
- Changed the bookmarks of chapter, divider, Module and Task bands and of numbered tables and figures to sit inside the band or table so that they move with it (#140)
- Added the `toc-static` command that turns the TOC page numbers of chosen items into plain text and removes their bookmarks after delivery (#140)
- Added a TOC scope item and a bookmark notice to the kickoff questions (#140)
- Changed the ISP work product item to stop naming the source document while keeping the work product names (#140)
- Added source rows written over several lines, where a source line that ends with `;` continues on the next line (#142)
- Changed source rows that start with a source label to a hanging indent, so lines after a break and wrapped lines start where the first source starts (#142)
- Added the `--source-layout` build option that fixes the line layout of source rows, with `auto` as the default and `break` and `inline` as choices (#142)
- Added adjustment lines such as `(조판 조정: 장평 -3, 자간 -2)` that change the ratio, letter spacing and line spacing of the next element or a range by %p against the style value (#142)
- Added source line layout, line tidying and line spacing adjustment items to the kickoff questions, with no tidying and no line spacing adjustment as the defaults (#142)
- Added source line layout, line tidying and line spacing adjustment rows to the diagnosis and planning design templates (#142)
- Added page fill guidance for facing pages to the typesetting rules and render review items (#142)
- Fixed bullets that start with bold being typeset as ※ notes (#142)
- Fixed the paragraph mismatch warning printed for figures with a caption and a source row when both formats are built (#142)
- Fixed literal asterisks such as `*p<0.05, **p<0.01` dropping an asterisk and the last character of the text (#144)
- Fixed bullets and lines that start with italic text being typeset as ※ notes (#144)
- Changed bold and italic to be recognized only when both inner ends of the asterisks touch a character, so asterisks with a space inside are written as they are (#144)
- Added backslash escapes that write a punctuation character after a backslash as it is, such as `\*` and `\|` (#144)
- Action needed: write the won sign as `원` or `₩` (U+20A9) in manuscripts, because a backslash before a punctuation character is now an escape (#144)
- Changed the kickoff question guidance so that every choice item shows all of its choices, including items listed outside the question tool (#144)
- Changed the renderer margin of line tidying from a range to 2 characters in a paragraph and 3 characters in a table cell (#144)
- Changed the default TOC scope in the proposal kickoff questions to chapters and sections, because proposal captions have no numbers and get no list of tables or list of figures (#148)
- Added a TOC scope item and a bookmark notice to the pre-diagnosis report kickoff questions, with chapters, sections, tables and figures as the default (#148)
- Fixed a TOC scope of only tables and figures leaving a page with the TOC title alone, so the list of tables or the list of figures now starts on the first TOC page (#150)
- Fixed `figure --help` stopping with an error because of the percent sign in its help text (#150)
- Fixed `check volume` judging `※ 출처:` lines as ※ notes, which gave sources over 50 characters a line cap warning and counted them as evidence lines (#150)
- Fixed the tables divided by `--long-table split` or `(장표: split N)` getting different column widths, so every divided table now shares the widths sized from the whole table (#150)
- Fixed undocumented `--header` align values such as `MIDDLE` being accepted or ending in a traceback, so values other than `LEFT`, `CENTER` and `RIGHT` now stop build with an ERROR line (#150)
- Fixed tables with a `(장표: )` directive line getting the `[장표 HITL]` notice and stopping builds without `--long-table` (#150)
- Changed the `[장표 HITL]` notice of builds with `--long-table` to report the applied handling (#150)
- Changed `※ 출처:` lines under a body paragraph to move into a footnote like `출처:` lines, following the rule that body sources are footnotes (#150)
- Changed source lines under body text to attach only to a paragraph under the same heading or band, so a source line right after a heading or band prints as a ※ note paragraph (#150)
- Added the `[출처 줄 위치]` lint to build and `check density` for source lines with no paragraph before them under the same heading or band (#150)
- Added a note that a footnote moved from a source line keeps its source label and stays apart from a `[^n]` footnote of the same source under footnote merging (#150)
- Added the split unit of `--long-table split` (24 body rows) to the long table rules, with `(장표: split N)` as the way to even out a short last table (#150)
- Changed the table cell renderer margin of line tidying from 3 characters to 1 character, keeping 2 characters in a paragraph (#152)
- Changed footnotes moved from source lines under body paragraphs to hold the source text without the source label such as `출처:` or `자료:` (#154)
- Changed footnote merging to join a footnote moved from a source line with a `[^n]` footnote of the same source text (#154)
- Added the footnote definition format to the manuscript notation rules, with a note that a footnote carries no source label (#154)
- Changed the source format to `기관명 또는 저자명(연도), 자료명` (organization or author (year), material name), naming the author beside the organization (#154)

* 목차 쪽번호를 렌더러 추정값에서 한/글과 Word가 계산하는 책갈피와 쪽 참조 필드로 변경 (첫 계산 전에는 `?` 표시) (#140)
* 목차 수록 항목을 정하는 build 옵션 `--toc-scope` 추가 (기본은 장, 절, 표, 그림이며 항, 목, Module, Task 추가 가능) (#140)
* build 옵션 `--toc-depth`와 프로파일 키 `toc_lists` 삭제 (#140)
* 기존 build 명령의 `--toc-depth`를 `--toc-scope`로 교체 필요 (#140)
* 장, 간지, Module, Task 밴드와 번호 캡션이 붙은 표와 그림의 책갈피를 밴드와 표 안에 두어 함께 이동하도록 변경 (#140)
* 납품 뒤 선택한 항목의 목차 쪽번호를 일반 글자로 바꾸고 책갈피를 지우는 `toc-static` 명령 추가 (#140)
* 착수 질의에 목차 수록 범위 항목과 책갈피 안내 추가 (#140)
* ISP 산출물 항목에서 출처 문헌의 이름을 빼도록 변경 (산출물명은 유지) (#140)
* `;`로 끝낸 출처 줄을 다음 줄에 이어 쓰는 출처 줄 나눔 표기 추가 (#142)
* 출처 표기로 시작하는 출처 행을 내어쓰기로 변경 (나눈 줄과 접힌 줄이 첫 출처의 시작 위치에서 시작) (#142)
* 출처 행의 줄 나눔 방식을 고정하는 build 옵션 `--source-layout` 추가 (기본 `auto`, 선택 `break`와 `inline`) (#142)
* 다음 요소나 구간의 장평, 자간, 줄 간격을 스타일 값 대비 증감(%p)으로 바꾸는 조판 조정 줄 `(조판 조정: 장평 -3, 자간 -2)` 추가 (#142)
* 착수 질의에 출처 줄 나눔, 줄 정리, 줄 간격 조정 항목 추가 (줄 정리와 줄 간격 조정은 기본 미적용) (#142)
* 진단서와 기획설계 양식에 출처 줄 나눔, 줄 정리, 줄 간격 조정 행 추가 (#142)
* 조판 규칙과 렌더링 검수 항목에 펼쳐 본 두 쪽의 쪽 채움 지침 추가 (#142)
* 굵게로 시작하는 불릿이 ※ 주석으로 조판되던 오류 수정 (#142)
* 두 형식을 함께 산출할 때 캡션과 출처가 있는 그림에서 문단 불일치 경고가 출력되던 오류 수정 (#142)
* `*p<0.05, **p<0.01` 등 글자 그대로 쓴 별표와 문구의 마지막 글자가 출력되지 않던 오류 수정 (#144)
* 기울임으로 시작하는 불릿과 줄이 ※ 주석으로 조판되던 오류 수정 (#144)
* 굵게와 기울임의 인식 조건을 별표 안쪽 양끝이 글자에 붙은 표기로 변경 (안쪽에 빈칸을 둔 별표는 글자 그대로 출력) (#144)
* 백슬래시를 앞에 둔 문장부호를 글자 그대로 출력하는 이스케이프 표기 추가 (`\*`, `\|` 등) (#144)
* 원고의 원화 기호를 `원` 또는 `₩`(U+20A9)로 표기 필요 (문장부호 앞의 백슬래시는 이스케이프로 처리) (#144)
* 착수 질의의 선택형 항목마다 선택지 전체를 제시하도록 안내 변경 (질의 도구에 담지 못한 항목 포함) (#144)
* 줄 정리의 렌더러 여유를 범위에서 문단 2글자, 표 셀 3글자의 기준값으로 변경 (#144)
* 제안서 착수 질의의 목차 수록 범위 기본값을 장, 절로 변경 (제안서 캡션은 번호가 없어 표 목차와 그림 목차가 생기지 않음) (#148)
* 사전진단보고서 착수 질의에 목차 수록 범위 항목과 책갈피 안내 추가 (기본은 장, 절, 표, 그림) (#148)
* 목차 수록 범위가 표와 그림뿐일 때 목차 제목만 있는 쪽이 생기던 오류 수정 (표 목차나 그림 목차가 목차 첫 쪽에서 시작) (#150)
* 도움말의 퍼센트 기호 때문에 `figure --help`가 오류로 멈추던 오류 수정 (#150)
* `check volume`이 `※ 출처:` 줄을 ※ 부기로 판정하던 오류 수정 (50자를 넘는 출처의 줄 상한 경고와 근거 줄 집계 해소) (#150)
* `--long-table split`과 `(장표: split N)`으로 나눈 표마다 열 폭이 달라지던 오류 수정 (나눈 표 전체가 표 전체 기준의 열 폭을 공유) (#150)
* 문서에 없는 `--header` 정렬값(`MIDDLE` 등)을 오류 없이 받거나 트레이스백으로 멈추던 오류 수정 (`LEFT`, `CENTER`, `RIGHT` 외의 값은 ERROR로 중단) (#150)
* `(장표: )` 지시 줄을 붙인 표가 `[장표 HITL]` 알림과 build 중단 대상에 포함되던 오류 수정 (#150)
* `--long-table`을 지정한 build의 `[장표 HITL]` 알림을 택일 질의에서 적용 방식 보고로 변경 (#150)
* 본문 문단 아래 `※ 출처:` 줄을 `출처:` 줄과 같이 각주로 옮기도록 변경 (본문 출처의 각주 원칙 적용) (#150)
* 본문 출처 줄이 같은 제목이나 밴드 아래의 앞 문단에만 각주로 붙도록 변경 (제목이나 밴드 바로 뒤의 출처 줄은 ※ 주석 문단으로 출력) (#150)
* 같은 제목이나 밴드 아래에 앞 문단이 없는 출처 줄을 알리는 `[출처 줄 위치]` 린트를 build와 `check density`에 추가 (#150)
* 출처 줄에서 옮긴 각주가 출처 표기를 유지하여 같은 출처의 `[^n]` 각주와 별도 각주로 남는다는 안내 추가 (#150)
* 장표 처리 규칙에 `--long-table split`의 분할 단위(본문 행 24행)와 `(장표: split N)`으로 마지막 표의 행 수를 맞추는 방법 추가 (#150)
* 줄 정리의 표 셀 렌더러 여유를 3글자에서 1글자로 변경 (문단 2글자는 유지) (#152)
* 본문 문단 아래 출처 줄에서 옮긴 각주가 출처 표기(`출처:`, `자료:` 등) 없이 출처 문구만 담도록 변경 (#154)
* 출처 각주 통합에서 출처 줄에서 옮긴 각주와 출처 문구가 같은 `[^n]` 각주가 하나로 합쳐지도록 변경 (#154)
* 원고 표기 규칙에 각주 정의 형식과 각주에 출처 표기를 붙이지 않는다는 안내 추가 (#154)
* 출처 형식을 저자명을 병기한 `기관명 또는 저자명(연도), 자료명`으로 변경 (#154)

## 2026-11-13

### blockwriter
- Added a source footnote inheritance item to the planning questions (off by default) with a choice of short form or merging and a scope of □, section, chapter or whole document (#136)
- Added the `--footnote-merge` build option that replaces footnotes repeating the same text inside the scope with a cross-reference to the first footnote number (#136)
- Fixed DOCX figures that lost their right side in LibreOffice renders (#136)
- Changed figures wider than the body width to scale down to the body width (#136)
- Changed tables without a caption to the figure position style, which has a top margin (#136)
- Added an empty body-style paragraph before and after HWPX long tables handled in engine mode (#136)

* 기획안 질문에 출처 각주 상속 항목(기본 미적용, 약칭과 통합 중 선택, 범위는 □, 절, 장, 문서 전체) 추가 (#136)
* 범위 안에서 문구가 같은 각주를 첫 각주 번호의 상호참조로 대체하는 build 옵션 `--footnote-merge` 추가 (#136)
* LibreOffice 렌더에서 DOCX 그림의 오른쪽이 잘리던 현상 수정 (#136)
* 본문 폭을 넘는 그림의 크기를 본문 폭에 맞춰 줄이도록 변경 (#136)
* 캡션 없는 표의 문단 스타일을 위 여백이 있는 그림 위치 스타일로 변경 (#136)
* engine 방식으로 처리한 HWPX 장표의 앞뒤에 바탕글 빈 문단 추가 (#136)

### ieum-deck
- Added a naming rule that ends module and Task names with an action word, such as 정책환경 분석 or 이행과제 도출 (#138)
- Changed the skeleton module names to end with an action word (#138)
- Changed the skeleton module names that joined two nouns with 과 or 와 to use 및 (#138)
- Changed the ISP skeleton to the five stages of the institutional ISP, which include 정보화 비전 및 전략 수립 (#138)
- Changed the sample module names checked by lint to the renamed skeleton module names (#138)

* 모듈명과 Task명의 끝에 행위어를 붙이는 작명 규칙(예: 정책환경 분석, 이행과제 도출) 추가 (#138)
* 골격 모듈명의 끝에 행위어를 붙이도록 변경 (#138)
* 골격 모듈명에서 두 명사를 잇는 "과"와 "와"를 "및"으로 변경 (#138)
* ISP 골격을 제도적 ISP의 5단계 구성(정보화 비전 및 전략 수립 포함)으로 변경 (#138)
* lint가 검사하는 예시 모듈명을 바뀐 골격 모듈명으로 변경 (#138)

### juja-builder
- Added a source footnote inheritance item to the kickoff questions (off by default) with a choice of short form or merging and a scope of □, section, chapter or whole document (#136)
- Added the `--footnote-merge` build option that replaces footnotes repeating the same text inside the scope with a cross-reference to the first footnote number (#136)
- Fixed hwpx and docx figures that lost their right side by the width of the cell margins of the transparent figure table (#136)
- Fixed docx figures that lost their right side in LibreOffice renders (#136)
- Changed figures wider than the body width to scale down to the body width (#136)
- Changed tables without a caption to the figure position style for their paragraph margins (#136)
- Added an empty body-style paragraph before and after hwpx long tables handled by `(장표: engine)` (#136)
- Added a naming rule that ends Module and Task names with an action word, such as 정책환경 분석 or 이행과제 도출, and a matching storyline self-check item (#138)
- Changed the skeleton module names to end with an action word (#138)
- Changed the ISP skeleton to the five stages of the institutional ISP, which include 정보화 비전 및 전략 수립 (#138)
- Changed the standard ISP work product names to the work products of the institutional ISP (#138)

* 착수 질의에 출처 각주 상속 항목(기본 미적용, 약칭과 통합 중 선택, 범위는 □, 절, 장, 문서 전체) 추가 (#136)
* 범위 안에서 문구가 같은 각주를 첫 각주 번호의 상호참조로 대체하는 build 옵션 `--footnote-merge` 추가 (#136)
* 그림을 담는 투명 표의 셀 여백만큼 hwpx와 docx 그림의 오른쪽이 잘리던 현상 수정 (#136)
* LibreOffice 렌더에서 docx 그림의 오른쪽이 잘리던 현상 수정 (#136)
* 본문 폭을 넘는 그림의 크기를 본문 폭에 맞춰 줄이도록 변경 (#136)
* 캡션 없는 표의 문단 여백을 그림 위치 스타일 기준으로 변경 (#136)
* `(장표: engine)`으로 처리한 hwpx 장표의 앞뒤에 바탕글 빈 문단 추가 (#136)
* Module과 Task 명칭의 끝에 행위어를 붙이는 작명 규칙(예: 정책환경 분석, 이행과제 도출)과 스토리라인 자체 점검 항목 추가 (#138)
* 골격 모듈명의 끝에 행위어를 붙이도록 변경 (#138)
* ISP 골격을 제도적 ISP의 5단계 구성(정보화 비전 및 전략 수립 포함)으로 변경 (#138)
* ISP 표준 산출물명을 제도적 ISP의 산출물명으로 변경 (#138)

## 2026-11-12

### ieum-deck
- Changed headline phrase emphasis into a kickoff option (item 19, off by default) that accepts several phrases per headline (#133)
- Added a chart emphasis color option (kickoff item 20, off by default) that shows the bars a message points to in a theme color or a contrast color (#133)
- Changed the headline emphasis color from a fixed red to a color that follows the theme (#133)
- Changed the single-series bar color of the mono theme to a darker gray (#133)
- Fixed the emphasized bar of horizontal bar charts that differed from the bar set in highlight (#133)
- Added lint checks that report emphasis settings (accent, highlight) that the build does not typeset (#133)
- Removed the check_layout check that counted red emphasis text per slide (#133)
- Added the module structure overview slide recommendation to the references read when the modules and the table of contents are set (#133)
- Added a writing rule against repeating the marker text in body titles and first lines (#133)
- Added criteria for deciding whether to write a caption for each image (#133)
- Added a rule that excludes ribbon decorations from free layouts and visual adjustments (#133)
- Changed the review order of freely composed slides to the same priority as first-impression slides (#133)

* 헤드라인 어구 강조를 여러 어구 지정이 가능한 착수 질의 선택 항목(19번, 기본 미적용)으로 변경 (#133)
* 메시지가 가리키는 막대를 테마색이나 대비색으로 표시하는 차트 강조색 선택 항목(착수 질의 20번, 기본 미적용) 추가 (#133)
* 헤드라인 강조색을 고정 붉은색에서 테마를 따르는 색으로 변경 (#133)
* mono 테마의 단일 계열 막대 색을 짙은 회색으로 변경 (#133)
* highlight 로 지정한 막대와 다른 막대가 강조되던 가로 막대 차트의 강조 순번 오류 수정 (#133)
* 빌드가 조판하지 않는 강조 지정(accent, highlight)을 보고하는 lint 검사 추가 (#133)
* 슬라이드당 붉은 강조 글자 수를 세던 check_layout 검사 삭제 (#133)
* 모듈과 목차를 정하는 단계의 참조 문서에 모듈 구조 개관 슬라이드 권장 규칙 추가 (#133)
* 본문 제목과 첫 줄의 마커 문구 반복을 막는 작성 규칙 추가 (#133)
* 이미지별 캡션 작성 여부의 판단 기준 추가 (#133)
* 자유 조판과 시각 조정에서 리본 장식을 제외하는 규칙 추가 (#133)
* 자유 조판 슬라이드의 확인 순서를 첫인상 슬라이드와 같은 우선순위로 변경 (#133)

## 2026-11-11

### ieum-deck
- Removed the 120 dpi single PNG re-check of chart, first-impression and freely composed slides (#129)
- Added a chart zoom check that crops each chart with its labels and reviews it at a readable resolution (#129)
- Changed the slides checked first to first-impression slides that depend on the purpose of the work, followed by freely composed slides (#129, #131)
- Added visual check items and per-type responses for slice labels that cross a slice border or the circle outline, sit on a neighboring slice or have low text contrast (#129)
- Changed the completion report from viewed file names to review results with the defects found and their fixes (#129)
- Added a recommendation for a slide that gives an overview of all modules in decks with the module and Task structure (#129)

* 차트, 첫인상, 자유 조판 슬라이드의 120 dpi 단독 PNG 재확인 규칙 삭제 (#129)
* 레이블을 포함한 차트 영역을 잘라 판독 가능한 해상도로 확인하는 차트 확대 확인 절차 추가 (#129)
* 먼저 확인하는 슬라이드를 작업 목적에 따라 달라지는 첫인상 슬라이드와 자유 조판 슬라이드 순서로 변경 (#129, #131)
* 조각 경계선과 원 외곽선 걸침, 이웃 조각 침범, 글자색 대비 부족을 다루는 조각 레이블 확인 항목과 형식별 대응 추가 (#129)
* 완료 보고 기재 항목을 열람 파일명에서 검수 결과(발견 결함과 조치 내용)로 변경 (#129)
* 모듈과 Task 구조 덱의 모듈 구조 개관 슬라이드 배치 권장 규칙 추가 (#129)

## 2026-11-10

### ieum-deck
- Fixed the Korean alternating fill rule that could be read as covering only shapes beside table rows or columns (#127)
- Fixed the Korean table tint rule that named the attribute distinction use with 구분, the same word as the category column (#127)

* 표의 행이나 열과 나란한 도형만 대상으로 읽힐 수 있던 한국어판 교차 채움 금지 규칙 수정 (#127)
* 속성 구분 용도를 구분 열과 같은 단어인 "구분"으로 표기한 한국어판 표 셀 틴트 규칙 수정 (#127)

## 2026-11-09

### ieum-deck
- Changed the headline patterns of module overview, Task bundle and Task slides from patterns that start with the module or Task number to patterns that start with the module name or the work performed (#116)
- Changed the Task number in markers and body text from the Task 2 format to the Task 1-2 format that includes the module number (#116)
- Changed the base Task headline pattern from a survey-style pattern to a method and result pattern that fits any way of working (#116)
- Changed the Task slide items and the per-Task specification from survey items to work target, work scale and work method items (#116)
- Fixed the parametric template sample texts that counted institutions and departments with the placeholder noun 곳 (#117)
- Changed the default Key Point band from a "Key Point" label cell to a tint box without a label that centers the sentence (#119)
- Added the label cell format of the Key Point band as a kickoff option that shows a dedicated label for each band (#119)
- Added a lint warning for decks that mix the two Key Point band formats (#119)
- Added a writing rule that a Key Point band sentence fills at least half of the band width, with 70-80% or more recommended (#119)
- Changed the Key Point band on slide 13 of the ko and en demos from the label cell format to the default tint box format (#121)
- Added a check_layout warning for Key Point band sentences whose one-line width is below 50% of the inner width of the band text cell (#123)
- Fixed the check_layout overflow estimate for chevron and home plate text, which now uses the text area width without the points (#125)
- Added PowerPoint line breaks at spaces to the check_layout line count of word-unit decks (#125)
- Added a check_layout FAIL for text that starts inside a table area, such as a footnote covered by grown table rows (#125)
- Changed the roadmap note from a centered note under the roadmap to the first item of the slide footnote area (#125)
- Fixed bold settings that did not apply to composite boxes with two or more items (#125)
- Added a bold option to stack block boxes (#125)
- Added a marker rule for slides that bundle several Tasks (#125)
- Added a rule that sets the text of emphasized tinted boxes in bold (#125)
- Added a rule against alternating fills of table rows, table columns and side-by-side shapes (#125)
- Changed the result column text of the gap_analysis, strategy_derivation and org_redesign recipe demos to bold (#125)
- Added a single 120 dpi PNG re-check for chart, first-impression and freely composed slides (#125)

* 모듈 개요, Task 묶음, Task 슬라이드의 헤드라인 문형을 번호로 시작하는 문형에서 모듈명이나 수행 내용으로 시작하는 문형으로 변경 (#116)
* 마커와 본문의 Task 번호 표기를 Task 2 형식에서 모듈 번호를 포함한 Task 1-2 형식으로 변경 (#116)
* Task 헤드라인 기본 문형을 조사형 문형에서 모든 수행 방식에 맞는 수행 방식과 결과 문형으로 변경 (#116)
* Task 슬라이드 항목과 Task 별 특정 항목을 조사 항목에서 수행 대상, 수행 규모, 수행 방법 항목으로 변경 (#116)
* 기관과 부서의 수를 빈자리 명사 "곳"으로 표기한 파라메트릭 템플릿 견본 문구 수정 (#117)
* Key Point 밴드 기본 형식을 "Key Point" 라벨 칸에서 라벨 없이 문장을 가운데 정렬하는 틴트 상자로 변경 (#119)
* 밴드마다 전용 라벨을 표시하는 Key Point 밴드 라벨 칸 형식을 착수 질의 선택 항목으로 추가 (#119)
* 두 Key Point 밴드 형식이 한 덱에 섞인 경우의 lint 경고 추가 (#119)
* 띠 폭의 절반 이상(권장 70-80% 이상)을 채우는 Key Point 밴드 문장 분량 규칙 추가 (#119)
* ko, en 데모 13쪽의 Key Point 밴드를 라벨 칸 형식에서 기본 형식인 틴트 상자로 변경 (#121)
* 한 줄 폭이 밴드 문구 칸 안쪽 폭의 50% 미만인 Key Point 밴드 문장의 check_layout 경고 추가 (#123)
* 셰브론과 홈플레이트 글의 check_layout 넘침 추정 폭을 꼭짓점을 제외한 글 영역 폭으로 수정 (#125)
* 어절 단위 덱의 check_layout 줄 수 산정에 PowerPoint 공백 단위 줄바꿈 추가 (#125)
* 표 영역 안에서 시작하는 글(늘어난 표 행이 덮은 각주 등)의 check_layout FAIL 추가 (#125)
* 로드맵 주석 위치를 로드맵 아래 가운데에서 슬라이드 각주 영역 첫 항목으로 변경 (#125)
* 항목이 2개 이상인 composite 블록 상자에 적용되지 않던 굵은 글자 지정 수정 (#125)
* stack 블록 상자의 굵은 글자 옵션 추가 (#125)
* 여러 Task 를 묶은 슬라이드의 마커 표기 규칙 추가 (#125)
* 강조용 틴트 상자의 굵은 글자 적용 규칙 추가 (#125)
* 표의 행, 표의 열, 나란히 놓인 도형의 교차 채움 금지 규칙 추가 (#125)
* 격차 분석, 전략목표 도출, 조직 개편 레시피 견본의 결과 열 글자를 굵게 변경 (#125)
* 차트, 첫인상, 자유 조판 슬라이드의 120 dpi 단독 PNG 재확인 규칙 추가 (#125)

## 2026-11-08

### ieum-deck
- Fixed custom slide extraction stopping with an error on brightness-adjusted Text 1 and Background 1 colors when the source theme stores them as system colors (#106)
- Fixed Background 1 fills and default shape text in custom slides turning from white to black when the source theme stores Background 1 as a system color (#106)
- Added an extraction warning that lists the theme colors without a resolvable color code (#106)
- Action needed: extract custom slides again if own-deck.json contains the color name window or windowText (#106)
- Fixed custom slides from A4, 10.83 and 4:3 sources playing back with shifted positions and sizes even on a deck of the same page size (#107)
- Fixed the lint slot text overflow warning for custom slides from A4, 10.83 and 4:3 sources using the 16:9 scale (#107)
- Fixed lint failing RFP names registered as meta.rfp.wording standard on internal evaluation vocabulary such as 귀속 inside the name (#107)
- Changed the default note style from the ※ mark to numbers (#108)
- Changed multi-line notes and source lines to start every line after the label at the position of the first line's text (#108)
- Changed source lines that do not fit one line to list one source per line (#108)
- Added the slide setting footnoteInline that runs the notes and the source line on in one paragraph (#108)
- Changed number-style notes to keep labels the author writes, such as 출처: and 산식: (#108)
- Changed ※ mark decks to start sources and labeled notes with the label instead of ※ (#108)
- Added meta.footnoteSourceMark that puts ※ before sources in ※ mark decks (#108)
- Removed the * note notation (#108)
- Fixed slides with footnotes and no source line ending the body 0.2 inch early and leaving a blank band under the footnotes (#108)
- Added cash and in-kind rows and a Key Point to the R031 funding plan sample (#108)
- Added sub-issues, hypothesis rows and a module column to the R001 issue tree sample (#108)
- Changed the name of the ※ mark deck in the docs to the ※-style deck (#109)
- Fixed the second and later lines of multi-line source lines and numbered notes starting at the label position in PowerPoint (#110)
- Changed the RFP key wording guide to register only names that appear verbatim in the RFP, since registered standards are exempt from the lint sentence checks (#110)
- Changed the RFP key wording count from 5-15 to 15 or fewer (#110)
- Fixed the second and later lines of wrapped notes in ※-style decks starting under the ※ (#111)
- Changed the note guides to keep the note label and the source mark in one language pair across a deck, such as Note: with Source: or 참조: with 출처: (#111)
- Changed the source mark of the number card samples and the ko demo from 출처: to Source: (#111)
- Added a visual review step that re-checks text inside charts on single 120 DPI PNGs (#112)
- Changed the chart label overlap question to cover all chart elements (#112)
- Added a visual review question that cross-checks the numbers shown in charts against the storyboard values (#112)
- Added labelPos on chart series to move, offset or hide data labels per series or per point (#113)
- Added lint checks that fail on labelPos positions a chart type does not allow, unknown object keys, non-numeric offsets and arrays whose length differs from values (#113)
- Added a chart label resolution order to the guides that puts chart design first, then position codes and offsets, then hiding, and a table when hiding would drop figures the message needs (#113, #114)
- Changed the completion conditions to require fixing every defect noticed during the work and confirming the fixes on PNGs of the rebuilt deck (#115)
- Changed the visual review before delivery to repeat fixing, rebuilding and viewing again until no defects remain (#115)
- Removed unresolved issues and remaining defects from the completion report items (#115)

* 시스템 색으로 저장된 텍스트 1과 배경 1의 밝기 조정 색에서 커스텀 슬라이드 추출이 오류로 중단되는 현상 수정 (#106)
* 시스템 색으로 저장된 배경 1을 쓰는 커스텀 슬라이드의 채움과 기본 도형 글자가 흰색에서 검정으로 바뀌는 현상 수정 (#106)
* 색상 코드로 해소하지 못한 테마 색의 커스텀 슬라이드 추출 경고 추가 (#106)
* window 또는 windowText 색 이름이 기록된 own-deck.json 의 커스텀 슬라이드 재추출 필요 (#106)
* A4, 10.83, 4:3 원본에서 추출한 커스텀 슬라이드의 도형 위치와 크기가 같은 판형 덱에서도 어긋나는 현상 수정 (#107)
* A4, 10.83, 4:3 원본 커스텀 슬라이드의 치환 문구 넘침을 lint 가 16:9 배율로 판정하는 현상 수정 (#107)
* meta.rfp.wording 의 standard 로 등록한 RFP 명칭 안의 "귀속" 같은 평가 내부 어휘를 lint 가 FAIL 로 판정하는 현상 수정 (#107)
* 주석 표기 기본값을 ※ 기호에서 번호로 변경 (#108)
* 여러 줄 주석과 출처 행의 둘째 줄 이하 시작 위치를 첫 줄 내용의 시작 위치로 변경 (#108)
* 한 줄을 넘는 출처 행의 조판을 출처 1개 1줄로 변경 (#108)
* 주석과 출처 행을 한 문단으로 이어 쓰는 슬라이드 설정 footnoteInline 추가 (#108)
* 번호 표기 주석의 라벨을 작성자가 쓴 출처:, 산식: 등의 라벨 우선으로 변경 (#108)
* ※ 기호 덱의 출처와 라벨 주석의 시작 표기를 ※ 없는 라벨로 변경 (#108)
* ※ 기호 덱의 출처 앞에 ※ 를 붙이는 meta.footnoteSourceMark 추가 (#108)
* 주석의 * 표기 삭제 (#108)
* 출처 행 없이 각주만 있는 슬라이드에서 본문이 0.2인치 일찍 끝나 각주 아래에 빈 띠가 남는 현상 수정 (#108)
* R031 재원 조달 견본의 현금과 현물 행 및 Key Point 추가 (#108)
* R001 이슈 구조화 견본의 하위 이슈, 가설 행, 담당 모듈 열 추가 (#108)
* 문서의 ※ 기호 덱 명칭을 ※ 표기 덱으로 변경 (#109)
* PowerPoint 에서 여러 줄 출처 행과 번호 주석의 둘째 줄 이하가 라벨 위치에서 시작하는 현상 수정 (#110)
* lint 문장 검사에서 제외되는 RFP 핵심 워딩의 등록 대상을 RFP 원문에 그대로 나오는 명칭으로 변경 (#110)
* RFP 핵심 워딩의 개수 기준을 5-15개에서 15개 이내로 변경 (#110)
* ※ 표기 덱에서 줄을 넘긴 주석의 둘째 줄 이하가 ※ 아래 위치에서 시작하는 현상 수정 (#111)
* 주석 라벨과 출처 표기의 지침을 덱 전체의 같은 언어 짝(Note: 와 Source:, 참조: 와 출처:) 기준으로 변경 (#111)
* 수치 카드 견본과 ko 데모의 출처 표기를 출처: 에서 Source: 로 변경 (#111)
* 차트를 포함한 슬라이드의 120 DPI 단독 PNG 재확인 절차 추가 (#112)
* 차트 레이블 겹침 질문의 대상을 차트 요소 전체로 변경 (#112)
* 차트 표시 수치와 storyboard 값의 대조 질문 추가 (#112)
* 차트 데이터 레이블을 계열별, 항목별로 옮기거나 숨기는 labelPos 추가 (#113)
* 차트 형식에 맞지 않는 labelPos 위치, 정의되지 않은 객체 키, 숫자가 아닌 이동 거리, values 와 길이가 다른 배열의 lint 검사 추가 (#113)
* 차트 설계, 위치 조정, 숨김, 표 전환 순서의 차트 레이블 해결 지침 추가 (#113, #114)
* 작업 중 인지한 결함의 전량 조치와 재빌드 PNG 확인을 요구하는 완료 조건으로 변경 (#115)
* 결함 0건까지 조치, 재빌드, 재열람을 반복하는 납품 전 시각 검수로 변경 (#115)
* 완료 보고 항목의 미해결 사항과 남은 결함 삭제 (#115)

## 2026-11-07

### blockwriter
- Added a rule that sources and notes cite only external material the reader can look up (#92)
- Fixed the planning questions so that every choice item shows all of its choices with the default marked, including the page break and long table defaults (#96)
- Fixed chapter form DOCX captions continuing their numbers across chapters in LibreOffice renders and bundled PDFs (#103)

* 출처와 주석의 출처 대상을 독자가 찾아볼 수 있는 외부 자료로 한정하는 규칙 추가 (#92)
* 쪽 나눔과 장표처럼 기획안 질문에서 기본값과 선택지 설명이 빠지는 현상 수정 (#96)
* chapter 양식 DOCX의 LibreOffice 렌더와 동봉 PDF에서 표와 그림 번호가 장을 넘어 이어지는 현상 수정 (#103)

### ieum-deck
- Changed the muted text color for sources, notes, and axis end labels to 52596C (navy) and 595959 (mono) for at least 4.5:1 contrast with white (#92)
- Changed the contrast minimum for a custom textMuted theme color from 3.0 to 4.5 (#92)
- Added a rule that sources and notes cite only external material the reader can look up (#92)
- Changed the report-style source line rule to keep the source lines carried over from the manuscript instead of a source line on every slide (#92)
- Removed "(사용자 제공)" from the default image captions of the company slides and samples (#92)
- Changed the sample number-card notes that cited the proposer's analysis or internal material to a calculation basis or an external source placeholder (#92)
- Fixed finalize so that it whitens only the table cell fills that soffice adds during reserialization and keeps the fills the build wrote (#92)
- Changed the default Key Point band label from "수행 Point" to "Key Point" (#92)
- Fixed chart colors so that pie slices and bar and line series past the palette size no longer repeat the first color (#93)
- Added a note style setting (meta.footnoteStyle, kickoff question 17) that chooses ※ marks (default) or numbers (#93)
- Changed the default footnote mark from automatic 1), 2) numbering to ※ (#93)
- Added the number-style labels "참조:" for a single note and "출처:" for the source line, changeable per deck in meta.labels.common and per slide with footnoteLabel and sourceLabel (#93)
- Changed notes under boxes, number card notes, lead notes and any remaining ※ in custom slides, body text and titles to follow the note style (#93)
- Added note writing rules on the purpose of notes, simple sentences, no duplication or omission, the minimum count per slide and naming the target (#93)
- Changed six example-figure source lines in the recipe samples to footnotes (#93)
- Changed complex note sentences in the recipe samples to simple sentences (#93)
- Removed the note rule that asked to move caveats that cannot be cut into a body table or box (#94)
- Changed the ※ usage rule to cover note text such as evidence, sources, premises and caveats (#94)
- Changed the note target, Key Point band content and register scope lists to example lists that end in 등 (#94)
- Fixed the kickoff questions so that every choice item shows all of its choices, including the numbers choice of the note style question (#95)
- Fixed the note style kickoff question so that it shows the "참조:" and "출처:" labels inside the numbers choice description (#97)
- Changed the default number-style labels from "참조:" and "출처:" to "Note:" for a single note and "Source:" for the source line (#98)
- Added a rule that writes each source item as 기관명(연도), 자료명, the same format as juja-builder (#98)
- Changed notes that define a term, abbreviation or symbol to the "(term) explanation" format (#100)
- Added a rule that puts an abbreviation's full name in parentheses at the end of its definition note (#100)
- Fixed ※ mark decks leaving the source mark ("출처:", "자료:") out of source lines and source notes by adding a rule that writes it before the first source item and before notes that cite a source (#101)
- Changed the source placeholder note in the recipe samples to "※ 출처: 기관명(연도), 자료명" (#101)
- Fixed lint warning about a note mark in a body item when a slide sets footnoteLabel or sourceLabel, so decks with slide note labels pass lint (#102)
- Added a rule that terms and abbreviations readers use at work or in daily life (RFP, consulting, participation rate and so on) go without a definition note or full name (#102, #103)

* 출처, 각주, 축 양끝 표기의 보조 글자색을 흰색 대비 4.5:1 이상인 52596C(navy)와 595959(mono)로 변경 (#92)
* 사용자 지정 textMuted 테마 색의 대비 하한을 3.0에서 4.5로 변경 (#92)
* 출처와 주석의 출처 대상을 독자가 찾아볼 수 있는 외부 자료로 한정하는 규칙 추가 (#92)
* 보고서형 슬라이드의 출처 행 규칙을 원고에서 옮긴 출처 행의 유지로 변경 (#92)
* 회사 소개 슬라이드와 견본의 기본 이미지 캡션에서 "(사용자 제공)" 삭제 (#92)
* 제안사 분석이나 내부 자료를 출처로 단 견본 수치 카드 주석을 산정 근거와 외부 출처 자리 표기로 변경 (#92)
* finalize가 흰색으로 되돌리는 표 셀 채움을 soffice 재직렬화가 넣은 채움으로 한정하는 동작 수정 (#92)
* Key Point 밴드의 기본 라벨을 "수행 Point"에서 "Key Point"로 변경 (#92)
* 팔레트 색 수를 넘는 원형 조각과 막대, 꺾은선 계열의 첫 색 반복 수정 (#93)
* ※ 기호(기본)와 번호 중 하나를 고르는 주석 표기 설정(meta.footnoteStyle, 착수 질의 17번) 추가 (#93)
* 각주의 기본 표기를 1), 2) 자동 번호에서 ※ 로 변경 (#93)
* 번호 표기 덱의 단독 주석 라벨 "참조:" 와 출처 행 라벨 "출처:" 추가 (덱 단위 meta.labels.common, 슬라이드 단위 footnoteLabel 과 sourceLabel 로 변경 가능) (#93)
* 상자 아래 주석, 수치 카드 주석, 리드 주석과 커스텀 슬라이드, 본문, 제목에 남은 ※ 의 표기를 주석 표기 설정에 맞춰 변경 (#93)
* 주석의 용도, 단문 작성, 중복과 누락 없는 구성, 슬라이드별 최소 개수 판단, 대상 명시에 관한 주석 작성 규칙 추가 (#93)
* 레시피 견본의 예시 수치 출처 행 6건을 각주로 변경 (#93)
* 레시피 견본의 복문 주석을 단문으로 변경 (#93)
* 더 줄일 수 없는 단서를 본문의 표나 상자로 옮기는 주석 규칙 삭제 (#94)
* ※ 사용 범위를 근거, 출처, 전제, 단서 등 주석 성격의 문구로 변경 (#94)
* 주석 대상, Key Point 밴드 내용, 문체 적용 범위의 목록을 "등" 으로 끝나는 예시 목록으로 변경 (#94)
* 주석 표기의 번호처럼 착수 질의에서 기본값 외 선택지가 빠지는 현상 수정 (#95)
* 착수 질의 주석 표기 항목에서 "참조:" 와 "출처:" 라벨이 별도 선택지처럼 보이는 현상 수정 (#97)
* 번호 표기 덱의 기본 라벨을 "참조:" 와 "출처:" 에서 "Note:" 와 "Source:" 로 변경 (#98)
* 출처 항목을 juja-builder 와 같은 "기관명(연도), 자료명" 형식으로 표기하는 규칙 추가 (#98)
* 용어, 약어, 표식을 정의하는 주석의 형식을 "(용어) 설명"으로 변경 (#100)
* 약어 정의 주석의 설명 끝 괄호에 전체 명칭을 병기하는 규칙 추가 (#100)
* ※ 기호 덱의 출처 행과 출처 주석에서 "출처:", "자료:" 같은 출처 표기가 빠지는 현상 수정 (#101)
* 레시피 견본의 출처 자리 주석을 "※ 출처: 기관명(연도), 자료명"으로 변경 (#101)
* 슬라이드에 지정한 footnoteLabel 과 sourceLabel 을 lint 가 본문 주석 표기로 경고하는 현상 수정 (#102)
* 독자가 업무 및 일상에서 사용하는 용어와 약어(RFP, 컨설팅, 참여율 등)의 정의 주석과 전체 명칭 병기를 생략하는 규칙 추가 (#102, #103)

### juja-builder
- Added a rule that sources and notes cite only external material the reader can look up (#92)
- Changed the source rule for figures taken from the RFP body to cite only the external material they came from and never the RFP itself (#92)
- Removed "작성" from the first line of the preliminary diagnosis section (#92)
- Fixed the kickoff questions of all three output types so that every choice item shows all of its choices, including the band color theme (#96)
- Fixed image extraction from hwpx, pptx and docx files so that BMP images are converted to PNG and kept as insertion candidates (#99)
- Changed ※ notes that define a term, abbreviation or symbol to the "※ (term) explanation" format (#100)
- Added a rule that a ※ note defining an abbreviation gives only the meaning because the body carries the full name on first use (#100)
- Added a rule that terms and abbreviations readers use at work or in daily life (RFP, consulting, participation rate and so on) go without a term definition ※ note or the full name on first use (#102, #103)
- Fixed planning reports built with --title and divider pages getting a page that holds only the document title before the chapter 1 divider (#103)

* 출처와 주석의 출처 대상을 독자가 찾아볼 수 있는 외부 자료로 한정하는 규칙 추가 (#92)
* RFP 본문 그림의 출처 표기 대상을 그림의 원 출처인 외부 자료로 변경 (#92)
* 예비 진단 절 첫 줄 문구의 "작성" 삭제 (#92)
* 세 산출 유형의 착수 질의에서 밴드 색 테마처럼 기본값 외 선택지가 빠지는 현상 수정 (#96)
* hwpx, pptx, docx 안의 BMP 그림이 삽입 후보에서 모두 빠지는 현상 수정 (#99)
* 용어, 약어, 표식을 정의하는 ※ 부기의 형식을 "※ (용어) 설명"으로 변경 (#100)
* 본문에 정식 명칭을 병기한 약어의 ※ 부기에 뜻만 기재하는 규칙 추가 (#100)
* 독자가 업무 및 일상에서 사용하는 용어와 약어(RFP, 컨설팅, 참여율 등)의 용어 정의 ※ 부기와 최초 1회 정식 명칭 병기를 생략하는 규칙 추가 (#102, #103)
* 간지를 켠 기획보고서에서 문서 제목만 담은 쪽이 1장 간지 앞에 생기는 현상 수정 (#103)

## 2026-11-06

### ieum-deck
- Added informal style and a colloquial or informal tone to the colloquial style rule for headlines and body text (#91)
- Added a writing rule against placeholder nouns such as 것, 곳, 거, 셈, and 부분 (#91)

* 헤드라인 및 본문 구어체 규칙의 대상에 비격식체, 구어적 어감, 비격식적 어감 추가 (#91)
* 빈자리 명사(것, 곳, 거, 셈, 부분 등) 미사용 규칙 추가 (#91)

### juja-builder
- Added informal style and a colloquial or informal tone to the honorific and colloquial style rule for manuscripts (#91)
- Changed the colloquial "것" ending rule to cover all placeholder nouns such as 것, 곳, 거, 셈, and 부분 (#91)

* 원고 문체 규칙의 대상에 비격식체, 구어적 어감, 비격식적 어감 추가 (#91)
* 구어체 "것" 종결 규칙의 적용 범위를 빈자리 명사(것, 곳, 거, 셈, 부분 등) 전체로 변경 (#91)

## 2026-11-01

### blockwriter
- Added a rule that table cells take ◦ cell bullets only when they hold two or more items (#87)
- Added a rule that puts ◦ on the single-item cells of a comparison line (a row or column comparing subjects) when half or more of its cells hold two or more items, or when most list-type lines of the table carry ◦ (#87)
- Added a rule that a ◦ item with `- ` sub lines counts as a list (#87)
- Fixed the column width line description to state that each value is one column's width against the ○ level width, so the sum of the values is the table width (#88)
- Added column width defect steps that read the current table width from the rendered pages and divide the columns again within that width (#88)
- Changed the review rule so that a line break in the middle of a word counts as normal placement and no longer calls for a column width line (#89)
- Added a build `INFO:` line that reports the current width and the no-wrap width of tables whose cells wrap and tables with a column width line, as a percentage of the ○ level width (#89)
- Changed the column width defect steps to read the current width from the `INFO:` line and to cap a widened table at the no-wrap width sum (#89)
- Added a build warning for a column width line whose sum is 2 percentage points or more above the no-wrap width sum (#89)

* 항목이 2개 이상인 표 셀에만 ◦ 셀 글머리를 붙이는 규칙 추가 (#87)
* 비교 줄(대상을 나란히 비교하는 행이나 열)의 절반 이상이 여러 항목 셀이거나 표의 목록형 줄 대부분에 ◦가 붙은 경우의 항목 1개 셀 ◦ 규칙 추가 (#87)
* `- ` 셀 글머리가 딸린 ◦ 항목의 목록 판정 규칙 추가 (#87)
* 열 폭 줄 값의 의미를 ○ 계위 폭 대비 열 하나의 폭으로 밝히는 설명 수정 (#88)
* 렌더 쪽에서 읽은 현재 표 폭 안에서 열 폭을 다시 나누는 열 폭 결함 수정 순서 추가 (#88)
* 단어 중간 줄바꿈을 결함과 열 폭 줄 수정 대상에서 제외하는 검수 항목 변경 (#89)
* 셀이 접히는 표와 열 폭 줄이 있는 표의 현재 폭과 줄바꿈 없는 폭을 알리는 build `INFO:` 줄 추가 (#89)
* `INFO:` 줄의 현재 폭과 줄바꿈 없는 폭 합계 상한을 쓰는 열 폭 결함 수정 순서 변경 (#89)
* 합계가 줄바꿈 없는 폭 합계보다 2%p 이상 큰 열 폭 줄의 build 경고 추가 (#89)

### ieum-deck
- Added the bulletRows, bulletCols and labelCols table fields that put bullets on the single-item cells of the given rows or columns (#87)
- Added criteria for choosing those lines: half or more multi-item cells in a comparison line, or bullets on most list-type lines of the table (#87)
- Added a build warning for out-of-range or non-array numbers in bulletRows, bulletCols and labelCols (#87)
- Changed the rules on uniform item structure and uniform notation to apply per comparison line instead of per column (#87)
- Added a rule that an item with sub items counts as a list (#87)

* 지정한 행이나 열의 항목 1개 셀에 불릿을 붙이는 표 필드(bulletRows, bulletCols, labelCols) 추가 (#87)
* 비교 줄의 절반 이상이 여러 항목 셀이거나 표의 목록형 줄 대부분에 불릿이 붙은 경우의 줄 지정 기준 추가 (#87)
* bulletRows, bulletCols, labelCols 의 범위 밖 번호와 배열이 아닌 값의 빌드 경고 추가 (#87)
* 항목 구성 통일 규칙과 표기 방식 통일 규칙의 적용 단위를 열에서 비교 줄로 변경 (#87)
* 하위 항목(sub)이 딸린 항목의 목록 판정 규칙 추가 (#87)

### juja-builder
- Added a rule that puts ◦ on the single-item cells of a comparison line (a row or column comparing subjects) when half or more of its cells hold two or more items, or when most list-type lines of the table carry ◦ (#87)

* 비교 줄(대상을 나란히 비교하는 행이나 열)의 절반 이상이 여러 항목 셀이거나 표의 목록형 줄 대부분에 ◦가 붙은 경우의 항목 1개 셀 ◦ 규칙 추가 (#87)

## 2026-10-31

### blockwriter
- Changed the alignment marker rule so that manuscripts the agent writes or rewrites carry a marker on every table column, with quantity columns right and identifier and short text columns centered (#82)
- Changed number columns without a marker from right to center alignment (#82)
- Added a step 1 plan question on adding alignment markers to user manuscripts with unmarked tables (#82)
- Added alignment markers to the completion steps for manuscripts converted from DOCX, XLSX, and HWPX (#82)
- Action needed: add `---:` to the separator row of quantity columns in manuscripts written before this change before typesetting them again (#82)
- Changed table column alignment rules to judge each column by the role it plays in the whole table (quantity columns right, columns read as one expression such as names, periods and formulas centered, columns read line by line such as descriptive text left) (#84)
- Added a rule that quantities with a share or change in parentheses (○○건 (○○%), etc.) are quantity columns (#84)
- Added a rule that number-and-word expressions for a condition, a point in time or an order (○○점 이상, 4년차, 3단계, etc.) are columns read as one expression (#84)
- Added a rule that columns of the same nature use the same alignment in every table of a document (#84)
- Added center alignment for columns that are hard to judge (#84)
- Changed the left default for unmarked columns to bullet columns only, so long text and line break columns are centered (#84)
- Added review checklist items for mixed alignment within a column, quantity columns that are not right-aligned, number-and-word or formula columns that are right-aligned, and same-nature columns aligned differently across tables (#84)

* 정렬 표기 기입 범위를 에이전트가 작성하거나 고친 원고의 모든 표 열로 변경 (수량 열 우측, 식별값 열과 짧은 문구 열 가운데) (#82)
* 정렬 표기가 없는 숫자 열 정렬을 우측에서 가운데로 변경 (#82)
* 정렬 표기가 없는 유저 원고 표의 표기 추가 여부 질문을 1단계 기획안에 추가 (#82)
* DOCX, XLSX, HWPX 변환 원고의 보완 항목에 정렬 표기 추가 (#82)
* 기존 원고의 재조판 전 수량 열 구분 행의 `---:` 추가 필요 (#82)
* 표 열 정렬 판정 기준을 표 전체에서 열이 하는 역할로 변경 (수량 열 우측, 이름, 기간, 산식 등 한 덩어리로 읽는 열 가운데, 서술형 설명 등 줄을 따라 읽는 열 좌측) (#84)
* 괄호 안에 비중이나 증감을 덧붙인 수량(○○건 (○○%) 등)의 수량 열 판정 규칙 추가 (#84)
* 조건, 시점, 순서를 나타내는 글자와 섞인 수치 표현(○○점 이상, 4년차, 3단계 등)의 한 덩어리 열 판정 규칙 추가 (#84)
* 같은 문서에서 성격이 같은 열의 정렬 통일 규칙 추가 (#84)
* 판정이 어려운 열의 가운데 정렬 규칙 추가 (#84)
* 정렬 표기가 없는 열의 좌측 기본 정렬을 글머리 열로 한정하도록 변경 (장문 열과 줄바꿈 셀 열은 가운데) (#84)
* 같은 열 안 정렬 혼재, 수량 열의 우측 정렬 누락, 글자와 섞인 수치 표현 열과 산식 열의 우측 정렬, 표 간 정렬 불일치의 검수 항목 추가 (#84)

### ieum-deck
- Fixed horizontal and vertical lines that PowerPoint drew slanted by 0.01 mm because soffice reserialization stored their zero height or width as 360 EMU (#79)
- Added a finalize.py failure with exit code 1 when slanted lines remain after processing (#79)
- Added low and high end labels in vertical text on the y axis of the matrix block (y.low, y.high) (#79)
- Added the low and high labels on the y axis of the priority_matrix recipe sample (#79)
- Changed table column alignment to the per-table storyboard field (align), with quantity columns right and identifier and short text columns centered (#80)
- Changed number-shaped table columns without align from right to center alignment (#80)
- Added a build warning when the align length of a table differs from its column count (#80)
- Changed the company common slide tables to set align by column order, with the months and contract amount of the track record and the yearly amounts of the finance table right-aligned (#80)
- Changed the staff and share columns of the orgchart staff table to right alignment (#80)
- Fixed md2storyboard.py reading Markdown separator rows with alignment colons (|:---:|) as data rows (#80)
- Added align to the recipe and template sample tables that have quantity columns (#80)
- Changed table column alignment rules to judge each column by the role it plays in the whole table (quantity columns right, columns read as one expression such as periods and formulas centered, columns read line by line such as multi-sentence descriptions left) (#83)
- Changed columns of number-and-word values (○○% (2030년), ○○점 이상, 4년차, etc.) from right to center alignment (#83)
- Added a rule that columns of the same nature use the same alignment in every table of a deck (#83)
- Added center alignment for columns that are hard to judge (#83)
- Added review checklist items for quantity columns that are not right-aligned, number-and-word or formula columns that are right-aligned, and same-nature columns aligned differently across tables (#83)
- Changed the target value columns of the recipe samples and the payback period column of the scenario sample to center alignment (#83)
- Changed the left-aligned column example from multi-sentence descriptions to descriptive text columns (content, details, main activities, etc.) (#84)
- Added a rule that quantities with a share or change in parentheses (○○건 (○○%), etc.) are quantity columns (#84)
- Changed the number-and-word rule to cover expressions for a condition, a point in time or an order (○○점 이상, ○○% (2030년), 4년차, 3단계, etc.) (#84)
- Changed the sample table note from "참고용 예시 (미확정)" to "참고용 예시" (#85)
- Changed module overview slides to typeset process, data and output boxes with a single item as left-aligned bullets for consistency across Task columns (#86)

* soffice 재직렬화의 360 EMU 크기 기록으로 PowerPoint 의 가로선과 세로선이 0.01mm 기울어지는 현상 수정 (#79)
* 처리 후 남은 기울어진 직선의 finalize.py 실패 판정(종료 코드 1) 추가 (#79)
* matrix 블록 y 축 양끝의 세로 글자 표기(y.low, y.high) 추가 (#79)
* priority_matrix 레시피 견본의 y 축 양끝 표기(낮음, 높음) 추가 (#79)
* 표 열 정렬을 storyboard 의 표별 지정(align)으로 변경 (수량 열 우측, 식별값 열과 짧은 문구 열 가운데) (#80)
* align 이 없는 표의 숫자 모양 열 정렬을 우측에서 가운데로 변경 (#80)
* 표 align 개수와 열 수 불일치의 빌드 경고 추가 (#80)
* 회사 공통 슬라이드 표의 정렬을 열 순서 기준 align 으로 변경 (수행 실적의 개월과 계약금액, 재무 현황의 연도별 금액 우측) (#80)
* 조직도 인력 구성 표의 인원과 비중 열 정렬을 우측으로 변경 (#80)
* 정렬 콜론이 있는 마크다운 구분 행(|:---:|)을 md2storyboard.py 가 데이터 행으로 읽는 현상 수정 (#80)
* 수량 열이 있는 레시피와 템플릿 견본 표의 align 추가 (#80)
* 표 열 정렬 판정 기준을 표 전체에서 열이 하는 역할로 변경 (수량 열 우측, 기간과 산식 등 한 덩어리로 읽는 열 가운데, 여러 문장 설명 등 줄을 따라 읽는 열 좌측) (#83)
* 글자와 섞인 수치 표현 열(○○% (2030년), ○○점 이상, 4년차 등)의 정렬을 우측에서 가운데로 변경 (#83)
* 같은 덱에서 성격이 같은 열의 정렬 통일 규칙 추가 (#83)
* 판정이 어려운 열의 가운데 정렬 규칙 추가 (#83)
* 수량 열의 우측 정렬 누락, 글자와 섞인 수치 표현 열과 산식 열의 우측 정렬, 표 간 정렬 불일치의 검수 항목 추가 (#83)
* 레시피 견본 목표값 열과 시나리오 표 투자 회수기간 열의 정렬을 가운데로 변경 (#83)
* 좌측 정렬 열 예시를 여러 문장 설명에서 서술형 설명 열(내용, 세부 내용, 주요 활동 열 등)로 변경 (#84)
* 괄호 안에 비중이나 증감을 덧붙인 수량(○○건 (○○%) 등)의 수량 열 판정 규칙 추가 (#84)
* 글자와 섞인 수치 표현 규칙의 대상을 조건, 시점, 순서 표현(○○점 이상, ○○% (2030년), 4년차, 3단계 등)으로 변경 (#84)
* 견본 표 부기를 "참고용 예시 (미확정)"에서 "참고용 예시"로 변경 (#85)
* 모듈 개요 슬라이드에서 항목이 1개인 추진과정, 활용자료, 산출물 상자의 표기를 불릿 좌측 정렬로 변경 (#86)

### juja-builder
- Changed table column alignment to separator-row markers set per table in the manuscript, with quantity columns right and identifier and short text columns centered (#81)
- Changed number columns without a marker that have thousands separators or decimal points from right to center alignment (#81)
- Added alignment markers to the example and common part template tables that have quantity columns (#81)
- Action needed: add `---:` to the separator row of quantity columns in manuscripts written before this change before typesetting them again (#81)
- Changed table column alignment rules to judge each column by the role it plays in the whole table (quantity columns right, columns read as one expression such as names, periods and formulas centered, columns read line by line such as descriptive text left) (#84)
- Added a rule that quantities with a share or change in parentheses (○○건 (○○%), etc.) are quantity columns (#84)
- Added a rule that number-and-word expressions for a condition, a point in time or an order (○○점 이상, 4년차, 3단계, etc.) are columns read as one expression (#84)
- Added a rule that columns of the same nature use the same alignment in every table of a document (#84)
- Added center alignment for columns that are hard to judge (#84)
- Changed the left default for unmarked columns to bullet columns only, so long text and line break columns are centered (#84)
- Added render review items for mixed alignment within a column, quantity columns that are not right-aligned, number-and-word or formula columns that are right-aligned, and same-nature columns aligned differently across tables (#84)
- Changed the 과업명 column of the track record template and examples and the 산식 column of the data quality example to center alignment (#84)
- Changed the sample table note from "참고용 예시 (미확정)" to "참고용 예시" (#85)
- Changed the module overview table to bullet cells with a single item for consistency across Task columns (#86)

* 표 열 정렬을 원고 구분 행의 표별 정렬 표기로 변경 (수량 열 우측, 식별값 열과 짧은 문구 열 가운데) (#81)
* 정렬 표기가 없는 표의 천 단위 쉼표나 소수점이 있는 숫자 열 정렬을 우측에서 가운데로 변경 (#81)
* 수량 열이 있는 예시 표와 공통 파트 서식 표의 정렬 표기 추가 (#81)
* 기존 원고의 재조판 전 수량 열 구분 행의 `---:` 추가 필요 (#81)
* 표 열 정렬 판정 기준을 표 전체에서 열이 하는 역할로 변경 (수량 열 우측, 이름, 기간, 산식 등 한 덩어리로 읽는 열 가운데, 서술형 설명 등 줄을 따라 읽는 열 좌측) (#84)
* 괄호 안에 비중이나 증감을 덧붙인 수량(○○건 (○○%) 등)의 수량 열 판정 규칙 추가 (#84)
* 조건, 시점, 순서를 나타내는 글자와 섞인 수치 표현(○○점 이상, 4년차, 3단계 등)의 한 덩어리 열 판정 규칙 추가 (#84)
* 같은 문서에서 성격이 같은 열의 정렬 통일 규칙 추가 (#84)
* 판정이 어려운 열의 가운데 정렬 규칙 추가 (#84)
* 정렬 표기가 없는 열의 좌측 기본 정렬을 글머리 열로 한정하도록 변경 (장문 열과 줄바꿈 셀 열은 가운데) (#84)
* 같은 열 안 정렬 혼재, 수량 열의 우측 정렬 누락, 글자와 섞인 수치 표현 열과 산식 열의 우측 정렬, 표 간 정렬 불일치의 렌더링 검수 항목 추가 (#84)
* 수행실적 서식과 예시 표의 과업명 열, 데이터 품질 예시 표의 산식 열 정렬을 가운데로 변경 (#84)
* 견본 표 부기를 "참고용 예시 (미확정)"에서 "참고용 예시"로 변경 (#85)
* 모듈 개요표에서 항목이 1개인 셀의 표기를 셀 글머리로 변경 (#86)

## 2026-10-30

### ieum-deck
- Fixed table rows and text boxes whose height did not match the rendered text because the width estimate missed the gap LibreOffice adds between Hangul and Latin text and the real widths of symbols such as ×, … and “ ” (#78)
- Fixed one-line table rows that rendered taller than their siblings when the text filled 99-100% of the column width (#78)
- Added the tasks derived from the history to the history_timeline recipe sample (#78)
- Changed check_layout and lint to measure text width and line breaks with the same rules as the build (#78)
- Added a check_layout warning for line breaks inside a word at the line end, such as '60|분' and '가|정)' (#78)
- Fixed custom slide text that overflowed its box because the line height estimate was 17% below the rendered height (#78)
- Fixed words such as '60|분' split across lines in table cells of narrow page sizes (#78)
- Added SKILL.md guidance on rewriting text to clear line break warnings inside words in narrow page sizes (#78)

* 한글과 라틴 문자 사이 간격과 ×, …, “ ” 등 기호의 실제 폭을 빠뜨린 폭 추정으로 표 행과 글상자 높이가 렌더와 어긋나는 현상 수정 (#78)
* 문구가 열 폭의 99-100% 에 놓인 1줄 표 행이 형제 행보다 높게 렌더되는 현상 수정 (#78)
* history_timeline 레시피 견본에 경과에서 도출한 과제 추가 (#78)
* check_layout 과 lint 의 글 폭과 줄바꿈 계산을 빌드와 같은 규칙으로 변경 (#78)
* 줄 끝 어절 안 줄바꿈('60|분', '가|정)')의 check_layout 경고 추가 (#78)
* 렌더보다 17% 낮은 줄 높이 추정으로 커스텀 슬라이드 글이 상자를 넘치는 현상 수정 (#78)
* 좁은 판형 표 셀에서 '60|분' 등 어절이 줄 끝에서 나뉘는 현상 수정 (#78)
* 좁은 판형의 어절 안 줄바꿈 경고를 해소하는 고쳐 쓰기 지침을 SKILL.md 에 추가 (#78)

## 2026-10-29

### ieum-deck
- Changed the competitor candidate search criteria (#76)
- Fixed sibling boxes with the same amount of text, such as labeled and grid rows, that got different heights because the line count estimate counted text at 90-100% of the width as two lines (#77)
- Fixed box text that dropped to 11pt because the line count estimate counted text at 90-100% of the width as two lines (#77)

* 경쟁 후보 탐색 기준 변경 (#76)
* 폭 90-100% 문구의 2줄 판정으로 labeled 행, grid 행 등 분량이 같은 형제 상자의 높이가 달라지는 현상 수정 (#77)
* 폭 90-100% 문구의 2줄 판정으로 상자 글꼴이 11pt로 내려가는 현상 수정 (#77)

### juja-builder
- Changed the competitor candidate search criteria (#76)

* 경쟁 후보 탐색 기준 변경 (#76)

## 2026-10-28

### ieum-deck
- Changed two nouns that form a relation in the headline patterns and sample slides back to "와" and "과", such as "성과지표와 성과목표의 연계" (#73)
- Added 연계, 연동, 정렬, 비교, 구분, 분리 and 협력 to the relation words that keep "와" and "과" (#73)
- Fixed sibling boxes in stack, grid and vertical flow blocks that got different heights from a one-line error in the line count estimate (#75)

* "성과지표와 성과목표의 연계"처럼 관계를 나타내는 헤드라인 문형 및 견본 슬라이드의 두 명사 연결을 "와", "과"로 변경 (#73)
* "와", "과"를 유지하는 관계어에 연계, 연동, 정렬, 비교, 구분, 분리, 협력 추가 (#73)
* 줄 수 추정의 한 줄 오차로 stack, grid, 세로 flow 블록의 형제 상자 높이가 달라지는 현상 수정 (#75)

### juja-builder
- Added 연계, 연동, 정렬, 비교, 구분, 분리 and 협력 to the relation words that keep "와" and "과" (#73)

* "와", "과"를 유지하는 관계어에 연계, 연동, 정렬, 비교, 구분, 분리, 협력 추가 (#73)

## 2026-10-27

### ieum-deck
- Added a rule that strategy names end with an action noun such as 수립, 연계, 운영 or 제시, with rewrite examples for names that end with an output, meeting body or methodology name (#50, #52)
- Changed the strategy headline to substitute the strategy names as written in the pillar titles (#50)
- Changed the S07 strategy sample to pillar names that end with 정렬, 확보 and 설계 (#50)
- Changed the S17 roadmap sample lane "환류 체계" to "환류 체계 운영" so that every lane name ends with an action noun (#52)
- Added a rule that keeps tables listing risks or values secured by strategy, such as the strategy derivation table, out of the Sample of strategy slides, with a deep review item for such tables (#58)
- Changed the sample table note from "참고용 시안, 확정치 아님" to "참고용 예시 (미확정)" (#58, #60)
- Fixed the build record file name in the English templates.md that GitHub hid (#62)
- Fixed paragraph spacing that differed between sibling bullet areas on the same tier, such as the pillars in one row or the cells of a grid, by sharing the smallest spacing within each group (#64)
- Added a rule against colloquial style in headlines and body text, with example markers (#66)
- Changed the "및" rule for two listed nouns from labels only to all text, including headlines and body text (#66)
- Added exceptions that keep "와" and "과" in RFP original names, established names such as "학습과 성장", relations between two nouns and partners of an action (#66)
- Changed two-noun lists in the headline patterns, reference examples and sample slides to "및" (#66, #68)
- Added a rule that polite headlines end in 하십시오체, such as "수립합니다", "보유하고 있습니다" and "추진하겠습니다" (#70, #72)

* 산출물명, 회의체명, 방법론명으로 끝나는 전략명의 재작성 예를 갖춘 동작 명사(수립, 연계, 운영, 제시 등) 종결 규칙 추가 (#50, #52)
* 기둥 제목의 전략명을 그대로 쓰는 추진전략 헤드라인 치환 방식 변경 (#50)
* S07 추진전략 견본을 정렬, 확보, 설계로 끝나는 기둥 이름으로 변경 (#50)
* S17 추진 로드맵 견본의 "환류 체계" 레인명을 "환류 체계 운영"으로 변경 (#52)
* 전략별 위험 요인이나 확보하는 가치를 정리한 표를 견본 표(Sample)에서 제외하는 규칙과 심층 검토 항목 추가 (#58)
* 견본 표 부기를 "참고용 시안, 확정치 아님"에서 "참고용 예시 (미확정)"으로 변경 (#58, #60)
* GitHub 화면에서 영어판 templates.md의 빌드 기록 파일명이 사라지던 오류 수정 (#62)
* 묶음 안 최솟값 공유로 같은 계층 형제 불릿 영역마다 문단 간격이 다르던 오류 수정 (#64)
* 구어체 표지 예시를 갖춘 헤드라인 및 본문의 구어체 미사용 규칙 추가 (#66)
* 두 명사 나열의 "및" 연결 적용 범위를 라벨 전용에서 텍스트 전체로 변경 (#66)
* RFP 원문 명칭, 관용 명칭(학습과 성장 등), 두 명사 사이의 관계, 동작의 상대에 쓰인 "와", "과"를 유지하는 예외 추가 (#66)
* 헤드라인 문형, 참조 문서 예시, 견본 슬라이드의 두 명사 나열을 "및" 연결로 변경 (#66, #68)
* 예시(수립합니다, 보유하고 있습니다, 추진하겠습니다 등)를 갖춘 존댓말 헤드라인의 하십시오체 종결 규칙 추가 (#70, #72)

### juja-builder
- Added a rule that strategy names end with an action noun such as 수립, 연계, 운영 or 제시, with rewrite examples in content-models.md and a failure pattern for names that end with an output, meeting body or methodology name (#50, #52)
- Added a kickoff question for the narrative length of the proposal background (detailed or brief), with a recommended value by engagement type (#54)
- Removed the background framework form name attached to the engagement type result in the kickoff questions (#54)
- Added a rule that keeps tables listing risk factors or values secured by strategy, such as the strategy derivation table, out of the manuscript (#56, #58)
- Added a row-by-row expansion definition of the derivation table (□ judgment statements and ❍), with a deep review item and a failure pattern for a leaked table (#56, #58)
- Changed the sample table note from "참고용 시안, 확정치 아님" to "참고용 예시 (미확정)" (#58, #60)
- Added exceptions to the two-item "A 및 B" rule that keep "와" and "과" in established names such as "학습과 성장", relations between two nouns and partners of an action (#66)

* 산출물명, 회의체명, 방법론명으로 끝나는 전략명의 실패 패턴과 재작성 예를 갖춘 동작 명사(수립, 연계, 운영, 제시 등) 종결 규칙 추가 (#50, #52)
* 과업 유형별 추천값을 갖춘 제안 배경의 서술 분량(상세, 간결) 착수 질의 추가 (#54)
* 착수 질의에서 과업 유형 판정 결과에 붙던 배경 골격의 구분 명칭 삭제 (#54)
* 추진전략 도출 표처럼 전략별 위험 요인이나 확보하는 가치를 정리한 표의 원고 미반영 규칙 추가 (#56, #58)
* 도출 표의 행 단위 전개 정의(□ 판단문과 ❍), 도출 표 유출의 심층 검토 항목, 실패 패턴 추가 (#56, #58)
* 견본 표 부기를 "참고용 시안, 확정치 아님"에서 "참고용 예시 (미확정)"으로 변경 (#58, #60)
* 2개 나열 "A 및 B" 규칙에 관용 명칭(학습과 성장 등), 두 명사 사이의 관계, 동작의 상대에 쓰인 "와", "과"를 유지하는 예외 추가 (#66)

## 2026-10-26

### ieum-deck
- Added kickoff question 16 that sets the line break unit (`meta.lineBreak`), with word-level breaking as the default and character-level breaking as the opt-out (#43)
- Added a finalize.py check that fails when slide paragraphs lack the line break unit, because LibreOffice review images cannot show PowerPoint line breaks (#43)
- Fixed the missing latinLnBrk attribute so that PowerPoint keeps English words whole at line ends along with Korean words (#43)
- Changed the proposal strategy format so that strategy pillars derive from a task trait, risk, strategy and value table while differentiation points feed only the features tiles, with a slot mapping, a duty removal test and a self-check in strategy.md (#45)
- Added a rule that pillar titles, items and results on the strategy slide take the positive form of the measure and the value, keeping risk wording in 00_strategy.md (#45, #47)
- Added the duty removal question to the distinctiveness row of the deep review (#45)
- Changed the S07 strategy sample to three output design principles with pillar items that fit one line (#45)

* 단어 단위 기본값과 글자 단위 선택지를 갖춘 줄바꿈 단위 착수 질의 16번(`meta.lineBreak`) 추가 (#43)
* LibreOffice 검수 이미지로 확인할 수 없는 PowerPoint 줄바꿈 단위의 미기록 문단 검사를 finalize.py에 추가 (#43)
* PowerPoint에서 한글 어절과 함께 영문 단어를 줄 끝에서 나누지 않기 위한 latinLnBrk 속성 누락 수정 (#43)
* 전략 기둥의 원천을 차별화 포인트에서 추진전략 도출 표(과업 특성, 위험 요인, 추진전략, 확보하는 가치)로 바꾼 제안전략 양식 변경 (#45)
* 전략 슬라이드의 기둥 제목, 항목, result 를 위험 어휘 없이 수단과 가치의 긍정형으로 쓰는 규칙 추가 (#45, #47)
* 심층 검토 변별력 항목에 의무 삭제 시험 질문 추가 (#45)
* S07 추진전략 견본을 결과물 설계 원칙 3개와 1줄 분량 기둥 항목으로 변경 (#45)

## 2026-10-25

### blockwriter
- Removed the description instruction that preferred blockwriter over a general docx skill for report-style Word documents (#41)

* 보고서형 Word 문서에서 일반 docx 스킬보다 blockwriter를 우선하도록 한 description 지시 삭제 (#41)

### ieum-deck
- Removed the reference to juja-builder and blockwriter from the font setting of the hwpx conversion test (#41)

* hwpx 변환 시험의 글꼴 지정 안내에서 juja-builder와 blockwriter 참조 삭제 (#41)

## 2026-10-23

### blockwriter
- Changed the start of document work to obtain the HWPX and DOCX renderers and run their render tests before the planning questions (#35)
- Added a test that renders a one-line DOCX sample after LibreOffice is installed (#35)
- Added the rhwp repository address and its tag query, asset list, download, source build and run check commands to the HWPX renderer item of SKILL.md (#36, #38)
- Added a procedure for rhwp commands refused by a permission check: stop other download routes, test rendering with LibreOffice and H2Orestart, and ask in the planning questions whether to allow rhwp (#36)
- Changed the handling of refused rhwp commands to ask whether to allow rhwp before falling back to LibreOffice and H2Orestart (#37)
- Added the rhwp permission question to the top of the planning questions, kept even when the user asks to run immediately (#37)

* 기획안 질문 전 HWPX 및 DOCX 렌더러의 확보와 렌더 시험을 마치도록 착수 순서 변경 (#35)
* LibreOffice 설치 후 한 줄 분량 DOCX 예시로 렌더링을 확인하는 시험 추가 (#35)
* SKILL.md의 HWPX 렌더러 항목에 rhwp 저장소 주소와 태그 조회, 자산 목록 수신, 내려받기, 소스 빌드, 동작 확인 명령 추가 (#36, #38)
* rhwp 명령의 권한 거부 시 다른 수신 경로의 중단, LibreOffice와 H2Orestart 렌더 시험, 기획안 질문의 rhwp 허용 질의로 이어지는 처리 절차 추가 (#36)
* rhwp 명령의 권한 거부 시 LibreOffice와 H2Orestart 대체 전에 rhwp 허용 여부를 묻는 처리 순서로 변경 (#37)
* 바로 실행 요청에도 생략하지 않는 rhwp 허용 질문을 기획안 질문 목록 맨 앞에 추가 (#37)

### ieum-deck
- Added a procedure that stops obtaining rhwp and asks whether to allow it when a permission check refuses an rhwp command during input conversion (#37)

* 입력 변환 중 rhwp 명령의 권한 거부 시 적용할 rhwp 확보 중단 및 허용 질의 절차 추가 (#37)

### juja-builder
- Added a procedure that stops obtaining rhwp and asks whether to allow it when a permission check refuses an rhwp command (#37)
- Added the rhwp permission question to the top of the kickoff questions (#37)

* rhwp 명령의 권한 거부 시 적용할 rhwp 확보 중단 및 허용 질의 절차 추가 (#37)
* 착수 질의 목록 맨 앞에 rhwp 허용 질의 추가 (#37)

## 2026-10-22

### Common
- Added a planning question that asks whether to deliver a PDF with the output file, together with a notice that the PDF is an approximate rendering (#34)

* 산출 파일과 함께 PDF를 전달할지 묻는 기획 질의와 근사 렌더링 안내 추가 (#34)

### juja-builder
- Changed the default delivery to HWPX or DOCX files without a PDF (#34)
- Changed the location of review PDFs and page PNGs to outside the delivery folder (#34)

* PDF 없이 HWPX 또는 DOCX 파일만 전달하는 방식으로 기본 납품 구성 변경 (#34)
* 검수용 PDF와 쪽 PNG의 저장 위치를 납품 폴더 밖으로 변경 (#34)

## 2026-10-21

### blockwriter
- Fixed the HWPX page number control being written before the column definition, which made Hangul drop the section page setup and shrink the body width after a re-save (#33)

* HWPX 쪽번호 컨트롤을 단 정의 앞에 기록하여 한/글 재저장 후 구역 쪽 설정이 풀리고 본문 폭이 줄던 결함 수정 (#33)

## 2026-10-18

### Common
- Added a step that attaches the rhwp and fonts repositories before accessing GitHub (#20)

* GitHub 접근 전 rhwp 및 fonts 저장소 연결 단계 추가 (#20)

### blockwriter
- Added a test that renders a one-line HWPX sample right after each HWPX renderer is obtained (#21)
- Changed runs to show the deprecation warnings of python-hwpx (#21)

* HWPX 렌더러 확보 직후 한 줄 분량 HWPX 예시로 렌더링을 확인하는 시험 추가 (#21)
* 실행 중 python-hwpx의 사용 중단 예고 경고를 표시하도록 변경 (#21)

### ieum-deck
- Added a test that converts a one-line HWPX sample right after each HWPX converter is obtained (#21)
- Added a LibreOffice conversion for layout-check PDFs whose pages come out blank (#21)

* HWPX 변환기 확보 직후 한 줄 분량 HWPX 예시로 변환을 확인하는 시험 추가 (#21)
* 배치 확인용 PDF의 빈 쪽 발생 시 LibreOffice로 변환하는 단계 추가 (#21)

### juja-builder
- Changed runs to show the deprecation warnings of python-hwpx (#21)
- Fixed python-hwpx calls that python-hwpx 7.0 removes, which would stop HWPX builds after the upgrade (#22)

* 실행 중 python-hwpx의 사용 중단 예고 경고를 표시하도록 변경 (#21)
* python-hwpx 7.0 삭제 예정 호출의 사용으로 업그레이드 이후 HWPX 파일 생성이 중단될 수 있는 오류 수정 (#22)

## 2026-10-17

### Common
- Added SHA256SUMS.txt files with the checksums of the install packages to each skill folder (#16)
- Added a README note on building a dependency skill with offline-deps-builder where network access is blocked (#17)

* 스킬 폴더별 설치용 패키지의 체크섬을 담은 SHA256SUMS.txt 파일 추가 (#16)
* 네트워크 차단 환경에서 offline-deps-builder로 의존성 스킬을 생성하는 README 안내 추가 (#17)

## 2026-10-16

### ieum-deck
- Fixed hyphen bullets that showed as empty boxes in PowerPoint (#13)

* PowerPoint에서 줄표 불릿이 빈 사각형으로 표시되는 오류 수정 (#13)

## 2026-10-15

### Common
- Added label settings that replace the fixed Korean labels printed in documents and slides (#9)

* 문서와 슬라이드의 고정 한국어 레이블을 변경할 수 있는 레이블 설정 추가 (#9)

### blockwriter
- Fixed flat HWPX documents that failed the skill's own schema check (#9)

* flat 양식 HWPX 문서가 스킬 자체 스키마 검사를 통과하지 못하는 오류 수정 (#9)

### juja-builder
- Fixed DOCX output that tagged Latin text as Korean and split English words and numbers in LibreOffice renders (#9)
- Fixed the default skeleton that kept the template author and dates in the HWPX document properties (#9)

* DOCX 출력에서 라틴 문자의 한국어 언어 태그로 LibreOffice 렌더링 시 영어 단어와 숫자가 분리되는 오류 수정 (#9)
* 기본 스켈레톤의 HWPX 문서 속성에 템플릿 작성자와 날짜가 잔존하는 오류 수정 (#9)

## 2026-10-14

### blockwriter
- Changed footnotes to left alignment so that long URLs no longer stretch the spacing of a line (#8)

* 긴 URL로 각주 줄의 간격이 벌어지지 않도록 각주를 왼쪽 정렬로 변경 (#8)

## 2026-10-13

### Common
- Added the first public release with the Korean and English editions of the skills

* 한국어판 및 영어판 스킬을 담은 최초 공개 버전 추가
