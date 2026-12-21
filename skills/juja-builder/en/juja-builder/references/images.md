# Image Generation and Collection

- (When to apply) Applies to work where the user chose image generation or image collection in the kickoff questions. Both are off by default
- (Reading scope) Right after receiving the kickoff answers, the main session reads the Common section, the Intake section, and the section of each chosen feature
- (Reason for separation) Image work uses up the working context (context window) quickly through opening image files and repeated revisions. Handing production and collection to a subagent keeps the main session's working context on the manuscripts and typesetting, so the quality of all three tasks holds

## Terms

| Term | Meaning |
|------|---------|
| Main session | The execution unit that talks with the user and writes the manuscripts and typesets |
| Subagent | An independent execution unit that does not share the current conversation history and performs only its assigned task (a subagent, a separate session and so on) |
| Producer | The execution unit that makes or collects images. A subagent in work where the user chose delegation, the main session in work where the user chose the main session |
| Image request | A record of the place, message, content, specification and colors of one image to generate |
| Style file | Production criteria per image style. references/image-style-flat.md (flat), image-style-depth.md (depth), image-style-diffusion.md (diffusion model) |
| Placeholder image | A PNG file that carries a diffusion model prompt and stands in the place of the final image first |

## Common

### Production Location

- (Subagent delegation) The main session writes the image requests or the collection place list, hands them to the producer, and receives only the return report and the result files
- (Main session) The main session reads the assigned style file or the Collection Criteria section and produces or collects directly
- (Checking the means) If the execution environment has no means to run a subagent, offer only the main session choice in the kickoff questions and state the reason
- (Items to hand over) A subagent cannot see the conversation history, so hand over all of the items below
    + The task goal and the list of output files
    + The image request path or the collection place list
    + The files to read. For generation, the one assigned style file. For collection, the Collection Criteria section of this file
    + The save folder and the return format (number, path, pixel size, review result, remaining defects, unsuitable places)
- (Unit of work) By default, hand all images of one style to one subagent. If there are many images and the work is split, hand over the same style file, the same color values and the same shared effect values
- (Checking the results) On receiving the return report, check with code that the reported files exist at their paths before using them in the next step. A subagent may report work it did not perform as complete

### Reading Scope of Style Files

- Only the producer reads a style file. In delegated work, the main session works from the image requests and the return reports, so its working context stays on the manuscripts and typesetting
- The producer reads only the one style file assigned to it. The same rule is also at the top of each style file

## Image Generation

### Fixing the Places

- Fix the image places at the stage that first presents the structure (step 2 structure finalization for the proposal and the pre-diagnosis report, step 1 planning design for the planning report, step 2 project design for the R&D plan)
- Write the image place list in the file presented at that stage (02_스토리라인.md, 00_기획설계.md, 00_과제설계.md) and include it in the approval. The list columns are number, manuscript file, place, message and style
- (Place criteria) Choose places where a figure conveys the message faster than text and tables, such as structure, flow, relationships, space and scenes. Express lists of figures and item-by-item comparisons as tables
- For each place in the list, write the message the image conveys at that place

### Image Requests

- At the manuscript writing step (step 3 for the proposal and the R&D plan, step 4 for the pre-diagnosis report, step 2 for the planning report), record a request for each place in `그림/요청서.md` while writing the manuscript files, and put the insertion notation `![caption](../그림/생성/IMG-NN.png)` in the manuscript

| Item | Content |
|------|---------|
| Number | Numbered from IMG-01 in manuscript order |
| Place | Manuscript file, section heading, □ judgment sentence |
| Message | One judgment sentence the image conveys |
| Context | Excerpts of the paragraphs before and after the place |
| Content elements | Objects, labels and figures to put in the image, with the sources of the figures (the sources go in the source line of the document). Use the same terms as the manuscript |
| Specification | Form (landscape, near square, portrait), ratio, placed size (mm), pixel size |
| Minimum text size | pt value at the placed size |
| Font | Document font |
| Colors | Values of the theme base color and theme accent color, or the user-specified colors and their roles |
| Style | Kickoff answer among flat, depth and diffusion model |
| Shared effects | For the depth style, the gradient, shadow and light methods set by earlier images |
| Save path | `그림/생성/IMG-NN.png` |
| Caption | The caption written in the manuscript |

- (Specification) Set the placed size from the figure rules in the Reusing Source Images section of SKILL.md (landscape width 140mm, near square width 90mm, portrait height 110mm. The ratio thresholds that separate the forms are the figure size constants in scripts/hwpx_report.py) and calculate with code the pixel size that gives 300dpi or more at the placed size
- (Minimum text size) The text size of the document's table body style. Check the value in the style table of scripts/proposal.py
- (Colors) For work where the user chose theme colors, write the base value of the theme chosen in the kickoff questions from `THEMES` in the settings part of scripts/proposal.py as the theme base color. The band color themes have no accent value, so leave the theme accent color empty. For work where the user chose user-specified colors, write the colors and roles the user gave as they are
- (Font) NanumGothic

### Production

- Hand the requests of a manuscript file to the producer once they are collected, and let the main session go on writing manuscripts. Finish production before the first `build` of the typesetting step
- The producer makes the images with the assigned style file, runs the production review with the Checks section of the style file, and returns them
- (Return report) Number, save path, pixel size, review result, remaining defects, unsuitable places. For the depth style, include the effect methods set, and the main session writes those values into the shared effects item of the next requests
- (Unsuitable places) For a place the producer reports it cannot convey with the style, the main session decides a plan to switch to a table or another style and confirms it with the user

### Diffusion Model Route

- If the style is the diffusion model, the producer creates a prompt list (`그림/프롬프트.md`) and placeholder images at the save paths
- (Placeholder) The default route. Typeset with the placeholder images, and state the prompt list path and how to replace the images in the final report. The ways to replace are to swap the file at the same path for the generated image and typeset again, or to replace it with the change picture feature of 한/글 or Word
- (Generation through an external route) After the prompts are written, a separate subagent generates the images through the route the user named. Separating the prompt writer from the generator keeps the instructions of the external route and the style criteria out of one working context
    + (Items to hand over) The prompt list path, the generation route and how to use it (an image generation skill, MCP tool, API, code drawing skill and so on that the user named), the Generation Review section of image-style-diffusion.md, the save paths
    + (Code drawing skill) If the user names a skill that draws figures with code as the route, hand over the image requests along with the prompts and draw by that skill's criteria
    + (Credentials) Use credentials such as API keys in the way the execution environment manages them, and keep them out of files and replies
    + (Saving) Save the results at the same paths as the placeholder images. For an image whose generation failed, keep the placeholder image and state the reason in the return report
- In work where the user chose the main session, the main session writes the prompts and generates the images in turn

## Image Collection

- (When to apply) Applies to work where web search is allowed
- (Fixing the places) Write the collection places in the image place list of the same stage as in Fixing the Places for image generation, marked as collection. Collection targets places that show real things, such as track records, sites, facilities, maps and original diagrams of issuing organizations
- (Timing) Collect after the structure approval and before writing the manuscripts. For the pre-diagnosis report, collect together with step 3 research. Collect places that become necessary while writing in the same way
- (Items to hand over) Engagement name and topic, the collection place list (number COL-NN, manuscript file and place, the image needed, context excerpt, form), the Collection Criteria section, the save folder `그림/수집/`, the collection list path `그림/수집목록.md`

### Collection Criteria

- (Source quality) Collect from postings whose issuer and editorial responsibility can be confirmed. Governments, public institutions, local governments, international organizations, statistical agencies, academic publications, and the official websites and press releases of the target organizations and companies are examples
- (Original source) For images found in reposts, aggregator sites, personal blogs, communities and search result thumbnails, find the original source page and download from it. Leave out images whose original source cannot be found
- (Usage conditions) Keep as candidates only images whose usage conditions are confirmed through a KOGL (Korea Open Government License) type, a CC license, a public domain mark, the terms of the posting site and so on. Record conditions such as attribution, no derivatives and no commercial use in the list
- (Authenticity) For places that show real things, collect photographs and original diagrams made by the issuer. Images presumed to be AI generated and composite images cannot serve as evidence of real things
- (Collection targets) Objects, facilities, spaces, maps and diagrams. Use files the user provided for photos of people and organization logos
- (Content fit) Choose images that show what the message and context of the place point to. For places that show the current state, check that the time of shooting or posting matches the reference time of the document
- (Quality) Choose images without watermarks or compression damage, with a resolution of about 300dpi at the placed size
- (Source record) Record the issuer, year of issue, material name, and the full URL of the page that carries the image

### Collection List

| Number | File | Place | Content | Source notation | Page URL | Usage conditions | Pixel size | Fit |
|--------|------|-------|---------|-----------------|----------|------------------|------------|-----|
| COL-01 | 그림/수집/COL-01.jpg | {manuscript file, place} | {object shown and time} | organization (year), material name | {full URL} | {license and conditions} | {width × height} | {one line on why it matches the message} |

- For a place where no image meets the conditions, record no candidate
- (User confirmation) The main session presents the collection list to the user in the same way as the candidate list of the Reusing Source Images section. Place only the images the user adopts in the manuscripts

## Placement Review

- In the review of the Render Review section of SKILL.md, check the page PNGs that hold generated and collected images with the items below
    + (Message) Does the image convey the message of the request or the collection list, and does it point to the same object as the paragraphs before and after it, the □ judgment sentence and the caption
    + (Content) Do the terms, names and figures in the image match the manuscript, and are all facts and figures in the image found in the manuscript
    + (Layout) Do the size and ratio of the figure suit the place, without clipping, overlap or blur, and is the text in the image readable on the page PNG
    + (Consistency) Do the generated images share one style and color scheme that matches the theme or the user-specified colors
    + (Source) Does each collected image have a source line below it and the marks its usage conditions require
- For an image with defects, write the defects and the direction of the fix, request it again from the producer, replace it, typeset again and check the same items again
- If the same subagent cannot take a follow-up request, hand the image request, the existing file path and the defects to a new subagent
- For placeholder images, check only the placement and the ratio

## Intake

- Generated images that passed the review and collected images the user adopted are handled in the same way as image files the user submitted. Apply the insertion notation, size and placement rules, caption and source rules, and copyright confirmation rules of the Reusing Source Images section of SKILL.md
- (Confirmation of generated images) The approval of the image place list stands in for the user confirmation of the Reusing Source Images section
- (Source of generated images) Generated images are not external material, so they get no source line. If an image holds figures from external material, cite that material as the source
- (Source of collected images) Use the source notation of the collection list as the source line, and add the marks the usage conditions require (license name and so on) on the same line
- (Final report) State the number of generated images, the number of collected images with a summary of their usage conditions, the list of placeholder images and the prompt list path, and the remaining defects
