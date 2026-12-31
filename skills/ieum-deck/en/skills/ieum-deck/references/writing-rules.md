# Text norms

- The rules below target Korean deck text, and the quoted words are the Korean patterns lint checks

## Sentences

- One message per sentence
- Each 5W1H element appears once in a sentence
- After writing a sentence, check it by asking "So what does it mean?" and "Why can you say that?"
- A sentence that must be made more specific or broken down before it can answer the two questions is vague, so rewrite it until it answers them right away
- Resolve connectives (그리고, 그러나, 하며, 이는) and compound sentences by splitting sentences
- Use commas for lists of items
- Write list commas without omission
- Body text uses noun endings
- In Korean headlines and body text, keep adnominal clauses (관형절, a clause whose predicate ends in -는, -(으)ㄴ, -(으)ㄹ, -던, or a similar ending and modifies the noun that follows) to a minimum, and write the same content as a nominal clause (-(으)ㅁ, -기, and so on) or a predicate noun phrase
    + An adnominal clause adds one more subject-predicate relation to the sentence and puts the content to deliver in a modifier position
    + (Conversion examples) Write "달성할 필요" as "달성 필요", "승인 절차가 중복되는 구조" ("a structure in which approval steps overlap") as "승인 절차가 중복됨" ("approval steps overlap"), and "이용자가 감소한 사실을 확인" ("confirmed the fact that users decreased") as "이용자 감소를 확인" ("confirmed the user decrease")
- In Korean cell titles, panel headers, and titles of tables and charts, use no modifier that ends in an adnominal ending (-는, -(으)ㄴ, -(으)ㄹ, -던, and so on), and write a noun phrase (e.g. "시장 환경 변화" in place of "변화하는 시장 환경", and "신규 지원 제도" in place of "새로운 지원 제도")
- When the form left after deleting only the adnominal ending does not restore to a natural sentence, replace it with another expression of the same meaning. For example, "건강한 산업 생태계" ("a healthy industrial ecosystem") reads as "the ecosystem of the health industry" once only the ending is deleted, so write it as "산업 생태계의 건전성" ("the soundness of the industrial ecosystem")
- A form with the predicate cut off ("수립하는 것을 목적") is a grammar error
- Rewrite a sentence with the predicate cut off in the "수립을 목적으로 추진" form (noun-ending conversion rules in `references/headline-patterns.md`)
- Start adjacent sentences with different words and end them with different words
    + A shared first or last word signals that the sentences overlap in content or repeat a common element, so divide the content again
    + Merge overlapping content into one sentence and state a common element once, in the parent item or in one sentence
- Check the grammar of each sentence for restoration, agreement, tense, and parallelism, in that order
    + (Restoration) Add back the omitted particles, predicate, and subject, and confirm that the result is a natural, complete sentence with the intended meaning. Restore a noun-ending sentence to a plain declarative sentence by adding an ending such as "-이다", "-한다", or "-다", or by changing the ending to such a form (e.g. "달성 필요" restores to "달성이 필요하다", and so on)
    + (Agreement) Read the predicate of the restored sentence with the subject, the object, and each adverbial, one at a time, as short sentences. For coordinated parts, attach the predicate to each part in turn. Confirm that the predicate agrees naturally with each part
    + (Tense) Confirm that the tense of each predicate matches the time of the event it describes. Write a completed event in the past tense, an event in progress in the present tense, and a scheduled event with a future expression
    + (Parallelism) Confirm that items at the same level share the same grammatical form. Confirm the same for parts joined by '및', '와/과', 'and', or 'or'. General Korean reports conventionally prefer '및' as the connective
- A sentence that fails any step is a grammar error, so rewrite it
- The headline style is chosen in kickoff question 5 (noun style by default, polite style optional)
- Polite headlines end in the formal 하십시오체 style (e.g. "수립합니다", "확보합니다", "보유하고 있습니다", "추진하겠습니다" and similar forms)
- Body style is noun-ending regardless of the headline style
- Write headlines and body text in a formal written style
- Headlines and body text use no colloquial or informal style (including a colloquial or informal tone in endings, words, expressions and similar elements)
- Colloquial markers are hedged and softened endings (-듯, -듯함, -인 셈, -하는 편, -할 만함, -로 봄, -로 보임, -로 여겨짐), explanatory endings (-는데, -인데, -더라, -거든, -잖아), spoken contractions (-하는 게, -할 거, -한 걸, -하는 건), colloquial adverbs (일단, 약간, 좀, 꽤, 딱, 그냥, 나름) and similar forms
- Delete colloquial markers or replace them with formal expressions
- Words with a strong colloquial tone also count as colloquial markers. Replace 쓰다 (use or write) with a word such as 사용, 활용, 작성 or 기재 (use, apply, draft, enter), 잇다 (join) with a word such as 연계 (link), 넓히다 (widen) with 확대 (expand), and 줄이다 (cut down) with 축소 or 절감 (reduce, save). A verb-form colloquialism states an action with a native verb in place of a predicative noun, as in 씀, 넓힘, and 줄임. Replace it with a predicative noun of the same meaning. A vocabulary word whose own double consonant (ㄲ, ㄸ, ㅃ, ㅆ, ㅉ) gives it a strong colloquial tone, such as 뽑다 (pick), 쓰다 and 짝 (pair), is replaced with a formal word of the same meaning. Tense and grammar forms such as 하였음 and 있음 stay as they are
- Name the referent with a concrete noun instead of a placeholder noun (것, 곳, 거, 셈, 부분 and similar nouns)
- Do not use formula-style notation that joins concepts with operator symbols (+, =, x and so on), such as "security + operations = trust" or "planning x analysis x execution". It does not read as a sentence written by a person, so describe the relation between the concepts in words. Real formulas such as numeric calculations and estimation formulas stay as they are
- Secure formality through vocabulary and endings. Do not overuse jargon beyond the reader's level or engineering and software-design phrasing (input value, output, mapping, interface, pipeline, and so on) as a substitute for formality (use software-design phrasing only where a system architecture is explained)
- Describe organic and complex matters such as the work, actions, procedures, and guidelines of individuals, organizations, and society through the actor and the actual action. Do not depict them as the workings of a computer, machine, or software architecture (input, processing, output, pass, gate, function-like code schemes, and so on)
- Plain writing must not underestimate the reader's level through oversimplification (vague catch-all words, childish wording, analogies that distort the substance, and so on)
- State specialized and technical content accurately, plainly, and clearly, without distorting its meaning
- Keep grammar correct regardless of the headline style, technicality, or plainness
- When the content is the same, state it in the positive form (e.g. "정형 데이터 확보 시 전환 가능" in place of "데이터 준비도 부족")
- A positive sentence states the target state directly, so it is clear and easy to revise and combine sentence by sentence
- A negative sentence describes problems case by case, so it is complex and the reader has to infer the target state
- 갭 분석 (gap analysis) is the name of the problem-solving methodology that finds causes and alternatives from the gap between the current state and the goal. Apply the method as it is in the analysis, and in headlines, body text, section titles, markers and the names of modules and Tasks use "핵심이슈 도출" (key issue derivation) or another positive expression that fits the content there. "갭분석" and "격차분석" easily read as a negative account that lists shortcomings, so convention refrains from showing them
- Replace defensive expressions and self-deprecating expressions with positive phrasing that states the claim, the evidence, and the scope in which the claim holds
- A defensive expression responds in advance to criticism that no one has raised (for example, rebutting an imagined objection set up as a straw man, conceding only half of a claim such as "반만 맞다" (half right), offering a remedy that no one requested, lowering commitment with passive wording such as "반영하도록 노력" (will make efforts to reflect it), following outside conditions such as requirements, constraints, premises, and evaluations reluctantly such as "RFP 요구로 포함" (included at the RFP's request), "규제에 따라 적용" (applied in line with the regulation), "평가 대응을 위해 추가" (added to address the evaluation))
- A self-deprecating expression exposes a weakness that no one asked about or lowers the value of the claim through modesty (e.g. "분야별 전문가 자문단과 공동 수행" in place of "유사 실적은 부족하나 전문가 자문으로 보완")
- Headline limits are 50 characters for 1 line and 100 for 2 lines (over 50 is a lint WARN, over 100 is a lint FAIL)
- The 1-line limit is 43 characters on the A4 page size, 40 on 10.83×7.5 and 37 on 4:3 (the 2-line limit is double the 1-line limit)
- Character limits count Hangul-equivalent characters (text width divided by the width of one Hangul syllable; Latin letters and spaces count less, by their width)
- Write headlines as conclusion sentences (lint WARNs a topic label of 2-12 characters with no space, such as "추진배경")
- Aim to keep commas and other symbols in a headline to a minimum. Use a symbol only when convention or grammar requires it (a year in parentheses, quotation marks, or the symbols in the original wording of an RFP name)
- Write a headline in qualitative terms first and keep numbers in it to a minimum. A number in a headline carries a stronger message than qualitative wording, is read first and sets the direction of the slide, so a number unrelated to the key message or a number declaration becomes noise. Judging conservatively, use a number when deleting it or replacing it with a qualitative expression would change what the headline refers to or weaken the key message (a number in an official name or in the original wording of an RFP, a figure that carries the key message, etc.). For example, write "Survey of 1,200 companies confirms demand for wider support" as "Company survey confirms demand for wider support" or similar, and state the survey size in the body
- State in a headline the higher concept or direction that covers all the body items, and avoid listing the items. State the concept clearly enough that the reader does not ask "So what does it mean?" or "Why can you say that?" (a listing set by a pattern in `references/headline-patterns.md` follows the pattern)
- Body titles, cell titles, panel headers, first lines and similar text do not repeat the headline text or nearly the same text. Sub-items of a cell title or panel header do not use the keyword of that title as the subject

## lint FAIL expressions

- Em dashes and en dashes
- Contrast constructions ("X가 아닌 Y")
- Number declarations (a number with "대" followed by 전략, 방안, 과제, 축, 원칙, 목표 or 영역. e.g. "3대 전략")
    + A number declaration can answer "So what does it mean?" and "Why can you say that?" only after it is broken down further into its sub-items
    + (Exception) Counts set by the RFP are excluded from the number declaration check with the slide's `allowCount` field
- Empty filler expressions (이러한 맥락에서, 시사하는 바가 큼, 주지하다시피, 말할 것도 없이)
- Exaggerating modifiers (획기적, 혁신적인, 압도적, 매우, 탁월한)
    + An exaggerating modifier can answer "So what does it mean?" and "Why can you say that?" only after the content is made more specific
- Meta narration (본 절에서는, 앞서 제시한, 앞에서 살펴본, 다음 슬라이드에서)
- Internal evaluation vocabulary (배점, 채점, 방어 논리, 결정 장소, 귀속)
- Internal skill vocabulary (히어로, 흐린 눈, hero element, hero slide, squint check)
- Coverage declarations ("누락 없이 반영", "빠짐없이 반영")
- Connectives (그리고, 그러나, 하지만, 그러므로, 그렇기 때문에, 이는)
- Noun forms with the predicate cut off ("수립하는 것을 목적")
- Polite endings in body text (합니다, 입니다, 됩니다, 습니다, 십시오)
- Headline endings that differ from the chosen headline style
- Unreplaced pattern slots (`{{ }}`)
- Variants of RFP key wording (engagement names, output names, stage names, subject names) (when registered in `meta.rfp.wording`)

## Expressions checked in review

- Expressions lint does not check are checked in the in-depth review and visual review
    + Self-posed questions answered by the writer
    + Literal translations of English predicates (-로 기능한다 "functions as", 중요한 역할을 한다 "plays an important role", 방어 가능하다 "defensible", 강해진다 and 약해진다 "strengthens, weakens"), rewritten as the actual act or the property that changes
    + Exposed framework names (MECE, pyramid)
    + The subject term repeated in every section ("본 과업은")
    + Adjacent sentences that start with the same word or end with the same word (correct them by the criteria in the Sentences section)
    + Sentences implying shortcomings in the contracting agency's policies or RFP (turn them into positive statements)
    + Defensive expressions and self-deprecating expressions (correct them by the criteria in the Sentences section)
    + Colloquial markers (correct them by the list in the Sentences section)
    + Two nouns joined with "와" or "과" (change to "및")
    + Headlines that list the body items, and body first lines that repeat the headline text (correct them by the headline rules in the Sentences section)
    + Sentences that read naturally, with their meaning unchanged, when "the author", "to the author", "the model that wrote the text", or "the AI provider" is put in front (unneeded meta information, so rewrite them as content that reads naturally from the reader's point of view)

## lint WARN vocabulary

- 맥락, 패러다임, 인사이트, 함의, 축, 층위, 정립, 선제, 선점, 게이트, 매핑, 컨틴전시, 딥다이브, 판정
- The check targets these words when no other Hangul is attached before or after them

## Content composition

- Use a single dimension as the classification criterion
- Classification items are mutually exclusive and collectively exhaustive
- 3-4 items per tier are recommended
- Group items when there are more than 5
- One message per slide
- Write each slide so it reads on its own. When referring to another slide, page, source, data, and so on, put the needed content on that slide so the reader does not have to consult it
- Do not replace content with codes, numbers, abbreviations, or summary labels, and so on. Such a replacement can answer "So what does it mean?" and "Why can you say that?" only after the reader consults the original or that location. Where a number is used, write the name with it
- Cite provisions of rules, with numbers, only after comparing them with the current original text obtained in this task. A provision number or its wording becomes a different fact when a single character differs, just as a figure does
    + (Scope) Provisions of domestic or foreign rules that set compliance duties, such as statutes, administrative rules, guidelines, and certification standards
    + (Location check) Compare the name of the rule and the provision number (article, paragraph, subparagraph, and so on) with those of the original provision that holds the supporting wording
    + (Wording check) Use string matching in code to confirm that the key terms the citing sentence relies on (the party, requirement, effect, figure, and so on) appear in the original text of that provision
    + (Mismatch handling) Correct a citation that does not match so that it follows the original. Do not write a provision whose original text cannot be obtained or any statement that rests only on that provision
- 3-4 or fewer components support the message
- Among the components, make the one that directly holds the conclusion of the headline the hero element and build the others as its grounds or conditions (selection criteria and the assignment of emphasis are in the Hero elements section of SKILL.md)
- Resolve department-store listing by splitting slides
- The message of a Task bundle slide is one module-level sentence
- On a Task bundle slide, Tasks are components of the message
- Items in boxes and table cells hold 1 item per line
- If an item runs to 2 lines, cut characters
- On overflow, cut characters and items (the font size stays)
- When a box is large, check how specific each item is before adding items
- A lead in background and purpose consists of a one-sentence title and 2-3 evidence items
- If a box has only 1-2 items, add items to reach a 70% fill ratio
- Write bullet item text at 80-95% of one line of the box width (if the longest line is under 80%, every line looks empty on the right)
- Write synthesis box item text at similar lengths filling 90-100% of one line (the judgment criterion is horizontal fill in the SKILL.md design system)
- Table cell text carries whichever of subject, criterion and figures is needed (enough to fill the column width)
- If there is nothing to add, shrink the box and gather it to the center
- If it still looks awkward after shrinking, change the form of expression or merge it with a neighboring box
- Decide for each image whether to give it text that describes it, such as a caption or a title, by the slide message and the role of the image (criteria in the image captions item of the SKILL.md design system)
    + (Write) Images whose nature readers could mistake without a caption, such as deliverable examples and drafts
    + (Omit) Decorative images, analogy illustrations, sets of example images, images whose content the body or text inside the image already conveys and so on (no describing text in another form either)
- Write the Key Point band only for judgment criteria, formulas, follow-up links, selection reasons, timing, principles or similar content that is not in the headline or body
- Delete a band that only repeats the headline or summarizes the body
- Put one-line formulas or caveats in `footnotes`
- Write the Key Point band sentence long enough to fill at least half of one line of the inner band width (a short sentence leaves wide empty space on both sides of the centered tint box)
    + (Check threshold) A sentence whose one-line width is below 50% of the inner width of the text cell is a `scripts/check_layout.py` warning (short Key Point sentence. The text cell is the whole band in the tint box format and the band minus the label cell in the label cell format)
    + (Recommended length) 70-80% or more of one line of the inner band width
    + (How to lengthen) Make the subject, criterion, timing and owner the sentence carries more specific
    + (What not to add) Do not lengthen the sentence with modifiers, evaluative words or connectives
    + (Sentence structure) Write one simple sentence with one predicate within one line of the band
- When a short band has nothing to add, delete the band or move the content to `footnotes`

## Key Point labels

- Write labels only in a deck that sets the Key Point band in the label cell format (the default tint box format has no label)
- A label is a short noun phrase that tells the reader the kind of information in the band sentence
- Do not use an evaluative word that declares importance as a label
- When the RFP, the manuscript or the client form has an expression with the same role, use that expression first
- Keep the label length within one line of the label cell
- Use the same label for the same kind of content within a deck
- Set the deck-level label (`meta.pointLabel`) only when the user specifies one label for the whole deck

## Notation

- Space long names word by word (a word wider than the inner box width is cut in the middle)
- Two listed nouns are joined with "및" in labels, headlines and body text alike (e.g. 전략과제 및 세부과제)
    + (Exception) RFP original names (engagement names, output names, stage names, subject names) keep the original wording
    + (Exception) Established names in a field keep their customary wording (e.g. the BSC perspective name "학습과 성장")
    + (Exception) "와" and "과" marking a relation between two nouns (사이, 간, 격차, 차이, 일치, 불일치, 연계, 연동, 정렬, 비교, 구분, 분리, 협력) stay (e.g. 현행과 기준의 격차, 성과지표와 성과목표의 연계)
    + (Exception) "와" and "과" marking the partner of an action stay (e.g. 발주기관과 공유, 사유와 함께 관리, 지역 대학과 공동 운영)
- Write section numbers as a number and a period (e.g. "1.")
- The builder corrects the period of section numbers automatically
- Write numbers and symbols once
- Leave out of the text the numbers and symbols the builder adds
    + Write section without the secNo number ("1.")
    + Write slot text without symbols such as "-" or "·" (the builder typesets bullets)
    + Write steps titles without prefixes such as "STEP 1." (set stepLabel to "" if no prefix is needed)
    + A grid cell that carries inherited numbering (1-1.) sets numbered so the number replaces the bullet
    + Write note and footnotes items without ※ or a mark such as "1)" (the mark comes from `meta.footnoteStyle`, content type labels from the Notes section below, and source marks from the source mark rule below)
    + Write process module names without numbers such as "M1" (the module number goes in the id field)
- Body titles, cell titles, panel headers, first lines and similar text do not repeat the marker text or nearly the same text (the marker is the subtitle of the slide, so the same text adds no information)
    + (Remove) Remove a title or first line whose content equals the marker
    + (Replace) In a cell that needs a title, use text with information the marker lacks (target, scope, criterion, time and so on)
- The symbol repetition rule targets symbols typed directly (bullets drawn by the builder stay)
- Keep bullets when there are 2 or more items
- An item with sub items (sub) counts as a list even when it is the only one (it keeps its bullet like 2 or more items)
- A single item is written as a sentence without a bullet, even when it wraps onto several lines
    + (Table cells) Lines that receive bullets by the comparison line condition or the whole table condition in the tables section below are an exception
    + (Module overview slides) The process, data used and deliverables boxes are an exception and take bullets (treated as a table where both conditions always hold)
- Items in the same tier are consistent in having or not having numbers and symbols
- Write each source item as `기관명 또는 저자명(연도), 자료명` (organization or author (year), material name)
- When several sources carry the same information, cite one representative source only (citing several sources for the same information lowers readability and adds to the reader's cognitive load)
    + (How to judge) When a sentence is supported well enough whichever of the sources is cited, treat them as sources of the same information
    + (Selection criteria) Select the most reliable source (whether it is the original source, whether it has editing and verification, and so on); among equally reliable sources select the one that covers the widest range of the cited content
- Separate several sources with semicolons (the build joins a `source` array)
    + (Line-broken source line) The build sets one source per line only when the source line passes one line (the semicolon stays at the line end)
    + (Alignment of line-broken sources) The second source onward aligns with the start of the first source, after the source mark (in a ※-style deck with footnoteSourceMark, after the width of ※ and the source mark, as in "※ Source:")
    + (Source numbers) Sources get no numbers (readers take source numbers as the pair of citation numbers in the body)
- (Source position) Write each source by the range it supports, whichever source placement is chosen (the sources in the storyboard stay as they are when the placement changes)
    + (Element source) Write the ground of one element in the `source` of that element. The positions are `regions[]` of composite, `chart` of chart_text, `left.chart` and `right.chart` of chart_two, and `leads[]` of purpose
    + (Slide source) Write the ground of the headline, the ground shared by several elements and the ground of other templates in the slide `source`
    + (Number of times) Write the same source once per slide
- (Source placement) Sources are set at the position chosen in kickoff item 22 (`meta.sourcePlacement`)
    + (Slide bottom, bottom) The build gathers slide sources and element sources in the bottom source line
    + (Under each element, element and elementInline) The build sets element sources right under the element and slide sources in the bottom source line (the `note` of the element is set above its sources)
    + (One source per line, element) A new line starts for each element source (a slide with `footnoteInline` runs them on)
    + (Run-on, elementInline) Element sources are joined with semicolons and break at the width of the element
    + (Sources of number cards) A source written in the `note` of the composite numbers block is set inside the card whichever placement is chosen
    + (Checking bottom sources) In an under-element deck, check on each slide listed as INFO by lint that the bottom sources are shared grounds
- Quote document titles and material names in sources (`source`, `factSource`) as in the original (replace only em dashes and en dashes with hyphens)
- Notes and sources start with the `meta.footnoteStyle` mark
    + (Build marks) The build adds the mark (※, number, label) before note-type slots, footnotes and source per `meta.footnoteStyle`
    + (Notes in body cells) Notes written directly in body cells get ※ by hand (a note that starts with a label such as a source or formula starts with the label without ※)
    + (Conversion of manual ※) In a number-style deck, the build turns a ※ added by hand into the deck mark
    + (Labels in a number-style deck) Only an item without a label gets the note label, footnoteLabel (a label the author wrote, such as 출처: or 산식:, is typeset as is)
    + (Same-label notes in a number-style deck) Two or more notes with the same label or none carry the label on the first line only and are told apart by 1) 2) (from the second number on, items align with the start of the first)
    + (Source-label notes in a number-style deck) Two or more notes that start with the same source mark get no numbers and are separated with semicolons
    + (Different-label notes in a number-style deck) Notes with different labels keep their own labels line by line without numbers
    + (Marks written by hand) The build removes a ※, * or number written before an item and adds the deck mark (superscript numbers or * marks paired with spots in the body are not supported)
- Start the first source item and any note item that cites a source with the same source mark as the deck sourceLabel ("Source:" in a default deck)
    + (Both styles) The source mark the author writes is typeset as is, without ※ (e.g. "Source: organization (year), material name; author (year), material name")
    + (Added label) The build adds sourceLabel to a source line without a source mark
    + (※ on sources) A ※-style deck with `meta.footnoteSourceMark` true adds ※, as in "※ Source:" (set when the user asks for it, for example to follow an RFP template)
    + (※ written before a source) In a ※-style deck, an item where the author wrote ※ before the source keeps the ※
    + (source array) Write the source mark on the first item only (the build separates the items with semicolons)
- Keep the note label and the source mark in one language pair across the deck (default "Note:" with "Source:", Korean example "참조:" with "출처:", client practice example "주:" with "자료:")
    + (Deck labels) Change footnoteLabel and sourceLabel together as a pair in one language
    + (Author source marks) A source mark the author writes uses the same mark as the deck sourceLabel
    + (Slide labels) Slide footnoteLabel and sourceLabel use the same language as the deck labels
    + (Content labels) Content labels such as "Formula:" and "Basis:" are recommended in the same language as the deck labels (the author decides for a label that reads more naturally in the other language by convention)
- Use ※ only for note text such as evidence, premises and caveats (a note that starts with a label such as a source or formula starts with the label)
- Put evidence, caveats and similar content in note slots or footnotes (the build adds the mark)
- ※ paragraphs in sample slides are example positions
    + Used as a note, start it with ※
    + Used as a normal item, write it without ※
- Shortened body sentences, item descriptions and labels have no ※ and use the font size of their tier
- All bullets in one box use the same font size
- The subject term rules follow the subject term section of `references/headline-patterns.md`
- Module section titles use the `[Module 1] 모듈명` format (to avoid clashing with the period after the section number)
- Task markers use the `Task 1-2. Task명` format, which includes the module number
- A marker that bundles several Tasks follows the form in the SKILL.md Task slides section
- References to a Task in body text also use the `Task 1-2` format
- Module items in organization charts and the table of contents also use the `[Module 1] 모듈명` format

## Notes

- Notes (footnotes, note slots) carry the supplementary information readers need to read or check the body correctly (example targets: figures, terms, judgments, scope and similar parts)
    + (Figures) Calculation basis such as formula, unit, reference date or conversion basis
    + (Terms) Definitions of terms, abbreviations, symbols and similar items unfamiliar to readers
    + (Judgments) Grounds such as the governing law or a higher-level guideline
    + (Scope) Conditions under which the content holds, such as assumptions, scope, exceptions, or whether figures are examples or provisional
- Write content that forms the body message in the body
- Write the material that figures, facts and similar content come from in `source`
- Write each note item as a simple sentence with one subject-predicate pair (judge a simple sentence by its structure regardless of length)
- Merge caveats on the same target into one item
- A note that supplements a specific word, figure or similar item names that item in its sentence (e.g. "Revenue is based on the 2024 settled accounts")
- Omit the definition note and the full name for terms and abbreviations readers use at work or in daily life (RFP, consulting, participation rate and so on)
- In a number-style deck, start each note item with text, without an opening parenthesis (so the closing parenthesis of the number `1)` does not meet the opening parenthesis of the item)
- Within one deck, use the same item form for single notes, multiple notes and run-on notes (in a number-style deck a single note, which takes no number, also starts without a parenthesis)
- The form of a note that defines a term, abbreviation or symbol follows the note style of the deck (`meta.footnoteStyle`) (the term names the target)
    + (Number-style deck) Write a sentence with the term as its subject (e.g. "Location quotient is the share of an industry in a region divided by the share of the same industry nationwide")
    + (※-style deck) Write `(term) explanation` (e.g. "(Location quotient) Share of an industry in a region divided by the share of the same industry nationwide")
    + (Notes in body slots) In a number-style deck, a definition note written directly in a body slot also takes the term as its subject (the build converts the hand-written ※ to the deck style)
    + (Colon form) Do not write a definition note as `Term: explanation`, because the build sets the word before the colon as a content label
- In both forms, write the term and the explanation as below
    + Write the term exactly as the body writes it
    + Write the explanation as one noun phrase that spells out the meaning
    + Do not repeat the defined term or use other technical terms in the explanation
    + For an abbreviation, add the full name in parentheses at the end of the explanation. When the full name already gives the meaning, write the full name alone (e.g. "TTL is travel, transport, and logistics" in a number-style deck, "(TTL) Travel, transport, and logistics" in a ※-style deck)
- Write note items without a label by default
    + (Number-style deck) The build adds the note label, so legends, bases, caveats and similar notes share one style
    + (Items citing a source) An item that cites a source follows the source mark rule
- Starting with a content label is recommended for an explanation that sits inside a box right under a figure or item name (a label is one word without spaces followed by a colon)
    + (Where, for example) Text read as part of the box, such as the note of a number card (numbers), which does not suit the footnote label "Note:"
    + (Label examples) "Formula:" (the calculation of a figure), "Basis:" (the reference point of a figure) and similar labels (the material a figure comes from starts with the deck source mark)
- In a ※-style deck, the build adds no ※ to a note that starts with a label
    + (Reason) The label already tells what the line is
    + (Customization) When ※ is needed, for example by a client template, the author writes ※ before that item (the build keeps it)
- Each symbol and label in the note area has one role
    + (Number) `1)` starts an item
    + (Space) A space or a line break is the gap between items
    + (Comma) Lists things inside an item
    + (Semicolon) Marks the boundary between sources
    + (Label) Sits only at the head of a line and tells what the line is (a label is never set mid-paragraph)
- Compose note items without duplication or omission
- Do not repeat in a note what the headline, body, Key Point band or similar parts already say
- Keep the number of notes per slide to the minimum the body needs
    + (Default count for ※ style) Write one item by default
    + (Two or more ※ items) Use two or more items when caveats on different targets are needed together (stacked ※ lines stand out more than the body)
    + (Number style) Apply the same minimum as the ※ style (with two or more items the build numbers them and sets one item per line)
    + (Judgment per slide) These counts are common practice, so make the final judgment from the content and context of the slide
- (Footnote superscript) In a deck that chose numbers with body superscripts in kickoff question 17 (`meta.footnoteRef` true), mark what each item of the slide `footnotes` supplements in the body with a superscript
    + (Format) Write `[^N]` right after what the note supplements, without a space (N is the position in the `footnotes` array, from 1). The build typesets it as the superscript `N)`
    + (Position) After the word or figure when the note supplements a word or figure (in Korean text, before the particle. Example: "매출액[^1]은"), at the end of the item for a whole item, at the end of the table header or cell title for a whole table or cell, at the end of the marker for the whole slide
    + (Where to write) Text in the body area such as the marker, cell titles, body items, table headers and cells, and the Key Point band (the headline, section title, source line, and chart category and series names are outside the target)
    + (Order) Arrange the items of `footnotes` in the order their superscripts first appear in the body (left to right, top to bottom)
    + (Full matching) Every note item matches at least one superscript (superscripts pointing to the same note may appear in several places)
    + (Numbering) Slide footnotes get a number even with one item, and a label in front of an item is typeset as content after the number, so write the items without labels
    + (Place of numbered notes) Collect numbered notes in the slide footnotes (`footnotes`). Write a box note (`note`) as one item; when two or more items are needed, move them to the slide footnotes and link them with superscripts (the numbers in a slide point to one note list)
    + (Roadmap notes) The `note` slot of the roadmap template is typeset as the first footnote and raises the typeset number of each `footnotes` item by one, so in a footnote superscript deck write its content in `footnotes`
    + (Sources) Write sources in `source` without superscripts
    + (Decks without superscripts) `[^N]` is not typeset in number-style decks without footnote superscripts and in ※-style decks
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

## Tables

- When a cell has two or more items, look at the cell content and the whole table and choose whichever reads more easily: bullets or a comma list
- The default is a comma list for short noun phrases and bullets for descriptive items
- A comparison line is a line of cells that sets the same attribute side by side across subjects. In a table with subjects in columns (module overview table, alternative comparison table), rows are the comparison lines. In a table with subjects in rows (track record table, etc.), columns are
- Decide whether a comparison line uses one notation by comparing the nature of its cells
- A cell written with bullets takes a bullet per item. A single item takes no bullet, even when it wraps onto several lines
- Bullets on single-item cells are judged per comparison line
    + (Comparison line condition) When half or more of the cells in a comparison line hold two or more items, every single-item cell in that line also takes a bullet. Header rows and label columns are not counted
    + (Whole table condition) When most list-type lines of a table carry bullets, the remaining list-type lines may also take bullets as whole lines. Judge by how the whole table reads. A list-type line is one whose cells can hold several items (lines with one value per cell, such as amounts, periods and years, are excluded)
    + (Line-level application) Added bullets apply to a whole line. Within a line that receives added bullets, do not mix cells with and without bullets
    + (Context judgment) The conditions above do not fit every table mechanically. Make the final call from the context of the whole table
    + (Module overview table) Treated as a table where both conditions always hold, so all three rows take bullets (applied by the builder)
- Judge the lines that receive added bullets at the storyboard stage and give them with `bulletRows` and `bulletCols` (format in `references/templates.md` table typesetting)
- Horizontal alignment is set per column
- Column alignment is judged from the whole table by the role the column plays in it
    + (Quantity columns) Columns of numbers and units (amounts, counts, ratios, scores, weights, etc.) are right-aligned so digits compare easily
    + (Columns read as one expression) Columns whose cells each read as one expression (categories, names, years, serial numbers, periods, formulas, short text, etc.) are centered
    + (Columns read line by line) Bullet lists, diagnostic questions and descriptive text (content, details and main activities columns, etc.) are left-aligned
- A quantity with a share or change added in parentheses (○○ cases (○○%), etc.) makes a quantity column
- An expression that mixes numbers with words for a condition, a point in time or an order (○○ points or more, ○○% (2030), year 4, stage 3, etc.) makes a column read as one expression even though it contains numbers
- Columns of the same nature use the same alignment in every table of a deck
- A column that is hard to judge is centered
- The cells of a comparison line are all single-item or all multi-item (when the item counts are hard to match, bullets in that line follow the comparison line condition above)
- Vertical alignment is centered for the whole table
- Cell fills use only the theme color, tint, gray and white (usage criteria in the color item of the SKILL.md design system)
- Set white even on cells without a fill
- With many rows, split the table or reduce the row height so it ends within the body area
- Merge cells repeating the same value only when the higher category actually continues
- Decide on merging by the meaning of the table and the relation of neighboring rows

## Figures

- Quantitative figures carry the source organization and reference date
- Check totals and ratios with code
- Mark unconfirmed figures with the placeholder `[확인 필요]` (lint WARN if left, FAIL with `meta.final`)
- A number draws the reader's eye first in a sentence and carries a stronger message than qualitative wording, so one minor number can shift the direction of the message the slide conveys. Before writing a number, identify which part of the slide's message it supports, and confirm that it fits the content of the whole deck and that deleting it would weaken the message. Write only numbers that meet these conditions
- After writing the storyboard, check every number against the same conditions again
