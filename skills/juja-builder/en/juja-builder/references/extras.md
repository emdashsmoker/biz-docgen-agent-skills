# Extra Features

- Features performed only when the user asks for them. They are not part of the kickoff questions
- Commands are called as in SKILL.md: `python3 <SKILL>/scripts/proposal.py command arguments`

## Memo Insertion

- Post-processing that inserts memos into an hwpx at the places the user specifies
- (Scope of the request) Insert only the memos the user specified, at the places the user specified. The review renderers do not show memos, so a memo the user did not ask for stays in the document without the user knowing
- (Checking the request) If the request lacks the place or the text of a memo, ask only for the missing item
- (Target places) Body paragraphs and table cells. The text of chapter, Module, and Task bands is in table cells. If the user names another place such as a caption, header, footer or footnote, offer a nearby body paragraph or table cell instead and insert the memo at the place the user chooses
- (1 Timing) For a document typeset with this skill, run it after the step 6 render review is finished. Make the review render and the bundled PDF from the file as it was before the memos. A paragraph with a memo can be laid out differently by a review renderer. For an existing hwpx the user submitted, run it when the request arrives
- (2 Memo JSON) Write the memos the user asked for as a list of entries

    ```json
    [
      {"at": "phrase in the paragraph that takes the memo", "text": "memo text"},
      {"at": "phrase in the paragraph", "match": "characters the memo covers", "nth": 2, "text": "memo text", "author": "author"}
    ]
    ```

    + (`at`) Required. A phrase in the paragraph that takes the memo. Choose a phrase found in only one paragraph of the document
    + (`text`) Required. The memo text. Write a line break as `\n`
    + (`match`) Optional. The characters in the paragraph that the memo covers. Choose characters within one stretch of the same character shape. When omitted, the memo covers the whole paragraph
    + (`nth`) Optional. Which paragraph to use when several hold the same phrase (document order, from 1). In a document with a table of contents, a heading phrase appears in both the table of contents entry and the heading paragraph, so point `nth` at the heading paragraph
    + (`author`) Optional. Name of the memo author. Fill it in only when the user gives one
- (3 Run) `memo document.hwpx memos.json [-o output.hwpx]`. Without an output path the input file is saved. For a file the user submitted, save a copy with `-o`
- (4 Errors) If the output has an `ERROR:` line, the command ends without changing the file. Fix the memo JSON according to the reason and the candidate paragraphs in the output, then run it again. For an entry whose phrase was not found, set `at` again from the paragraph text without bullet symbols and automatic numbers
- (5 Check) The command reads the saved file again and prints the memos in the document. Compare the memo count, the paragraph of each memo, and each memo text in this list with the user's request
- (6 Report) Give the user the memo count and the place of each memo. The review render and the PDF do not show memos, so add one line asking the user to check the memos in 한/글
- (Rebuild) build makes a new file without memos. If the manuscript is fixed and rebuilt after memos were inserted, finish the review and then run memo again with the same memo JSON
- (Request for more memos) The command skips an entry when the paragraph already has a memo with the same text. Add the new entries to the existing memo JSON and run it
- (Listing memos) `memo document.hwpx` prints the memos in the document without changing the file
- (docx) memo is hwpx only. Say so when the user asks for memos in a docx
