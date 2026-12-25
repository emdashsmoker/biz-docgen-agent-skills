# In-depth review

## Criteria

- Run it right after check_layout passes in procedure step 7
- Run it once
- Review the slides attributed to detailed evaluation items worth 10 points or more (by `evalItems`)
- The scope is defects that lint and check_layout cannot catch
- Judgment and adjustment of defects outside the rules follow the SKILL.md sections on judging defects outside the rules and on visual adjustment discretion
- The reviewer plays an evaluation committee member
- Review by comparing the current state of the slides with the target states of the review items
- For each place that falls short of its target state, write the slide ID, the current state and the target state in the positive form in the review item of `state.json`, and merge places that share a target state into one
- Write the target state as a sentence that directly states the state the slide is to reach (for example, "each growth rate shows its source and reference date" in place of "no missing sources"). A target state in the negative form shows only the state to resolve, so it is equivalent to providing no target state
- Warning handling follows the SKILL.md completion conditions
- File delivery timing follows the SKILL.md procedure section

## Review items

| Item | Target state | Defect example |
|---|---|---|
| Numeric integrity | The numerator and denominator of a ratio share the same reference date. The product or quotient of two indicators matches the third. Figures that point to the same fact have the same value throughout the deck | Execution rate for 2025 against the 2023 budget. A total of 120 tasks against a detailed sum of 118 |
| Source reliability | Every cited figure comes from material that can be submitted as an attachment (replace paid reports and press figures without a source with public statistics). An industry top list includes all well-known organizations | Market size taken from press coverage. Growth rate without a source |
| Logical leaps | The slide shows the intermediate steps from the data to the conclusion. Two facts described as equal are under the same conditions (stock and flow, amount and count, and so on). Each cited figure supports the conclusion of its slide | Treating growth in patent filings as proof of technological competitiveness |
| Underlying needs | Each underlying needs hypothesis in 00_strategy.md has a slide that answers it | No module responding to audit findings |
| Distinctiveness | Each claim carries evidence only the bidder can offer (track record, data, staff), which sets it apart from a competitor's sentence. Each strategy pillar has a measure of the bidder's own beyond the RFP task items and statutory duties | "풍부한 경험을 바탕으로". "요구 산출물의 충실한 작성" |
| Leaked derivation table | The risks and the values secured by each strategy are described in the sentences of that strategy, and the tables on the strategy slides show how the strategy is carried out | A three-column table of strategy, risk and value secured |
| RFP response | The slide content holds every requirement of the matching RFP work item text. The output names and key wording required by the RFP appear in their standard spellings | Part of the survey targets set by the work item text missing. Altered output names |
| Respect for the contracting agency | Sentences about the contracting agency's policies and RFP describe the intent of the policy and the outcome the engagement will achieve | "기존 지표가 부실하여" |
| Name check | Each name repeated in the deck is the wording the reader uses (the grounds are the RFP, the announcement, laws, the contracting agency's public documents, terms in common use in the field, and so on). A thing without such a wording is spelled out, and the criteria that determined it are stated | A name coined during the work, repeated across slides without an explanation |

## Checks after fixing

- Revise the storyboard to match the target states, and keep wording that already meets its target state as it is
- Rerun lint and the build after fixing
- Also rerun lint and the build after bulk style edits (to keep lint FAIL expressions from coming back)
- If the project organization chart and the project lead profile are both present, check that the leader title is consistent
- After editing an existing slide, contrast the shape coordinates with the original
- The coordinate contrast should show only the intended changes
- check_layout also reads `<file name>.build.json` in the same folder as the pptx
- Keep the pptx and `<file name>.build.json` in the same folder
