# Image generation and collection

- (When to apply) Applies to work where the user chose image generation or image collection in the kickoff questions. Both are off by default
- (Reading scope) Right after receiving the kickoff answers, the main session reads the Common section, the Intake section and the section of each chosen feature
- (Reason for separation) Image work uses up the working context (context window) quickly through opening image files and repeated revisions. Handing production and collection to a subagent keeps the main session's working context on storyboard writing and typesetting, so the quality of all three tasks holds

## Terms

| Term | Meaning |
|---|---|
| Main session | The execution unit that talks with the user and writes the storyboard and typesets |
| Subagent | An independent execution unit that does not share the current conversation history and performs only its assigned task (a subagent, a separate session and so on) |
| Producer | The execution unit that makes or collects images. A subagent in work where the user chose delegation, the main session in work where the user chose the main session |
| Image request | A record of the place, message, content, specification and colors of one image to generate |
| Style file | Production criteria per image style. `references/image-style-flat.md` (flat), `image-style-depth.md` (depth), `image-style-diffusion.md` (diffusion model) |
| Placeholder image | A PNG file that carries a diffusion model prompt and stands in the place of the final image first |

## Common

### Production location

- (Subagent delegation) The main session writes the image requests or the collection place list, hands them to the producer, and receives only the return report and the result files
- (Main session) The main session reads the assigned style file or the Collection criteria section and produces or collects directly
- (Checking the means) If the runtime environment has no means to run a subagent, offer only the main session choice in the kickoff questions and state the reason
- (Items to hand over) A subagent cannot see the conversation history, so hand over all of the items below
    + The task goal and the list of output files
    + The image request path or the collection place list
    + The files to read. For generation, the one assigned style file. For collection, the Collection criteria section of this file
    + The save folder and the return format (number, path, pixel size, review result, remaining defects, unsuitable places)
- (Unit of work) By default, hand all images of one style to one subagent. If there are many images and the work is split, hand over the same style file, the same color values and the same shared effect values
- (Checking the results) On receiving the return report, check with code that the reported files exist at their paths before using them in the next step. A subagent may report work it did not perform as complete

### Reading scope of style files

- Only the producer reads a style file. In delegated work, the main session works from the image requests and the return reports, so its working context stays on storyboard writing and typesetting
- The producer reads only the one style file assigned to it. The same rule is also at the top of each style file

## Image generation

### Fixing the places

- Fix the image places at step 3 structure confirmation. Write the image place list in `00_storyline.md` and include it in the approval. The list columns are number, slide, place (cell), message and style
- (Native typesetting first) Typeset tables, charts, process diagrams, framework diagrams and module and Task structure diagrams that templates and recipes can draw as editable shapes. Generation targets concept diagrams that recipes cannot express, scenes and illustrations, three-dimensional objects, theme images for covers and dividers and so on
- (Place criteria) Choose places where a figure conveys the message faster than text and shapes, such as structure, relationships, space and scenes
- For each place in the list, write the message the image conveys at that place

### Image requests

- At step 4, record a request for each place in `images/requests.md` while writing the storyboard, and set the save path (`images/generated/IMG-NN.png`) in the `src` of the image block

| Item | Content |
|---|---|
| Number | Numbered from IMG-01 in slide order |
| Place | Slide number, template or recipe, cell position |
| Message | One judgment sentence the image conveys |
| Context | Excerpts of the slide headline and the text of the other cells on the same slide |
| Content elements | Objects, labels and figures to put in the image, with the sources of the figures (the sources go in the source line of the document). Use the same terms as the storyboard |
| Specification | Ratio, placed size (mm), pixel size |
| Minimum text size | pt value at the placed size |
| Font | Document font |
| Colors | Values of the theme base color and theme accent color, or the user-specified colors and their roles |
| Style | Kickoff answer among flat, depth and diffusion model |
| Shared effects | For the depth style, the gradient, shadow and light methods set by earlier images |
| Save path | `images/generated/IMG-NN.png` (relative to the folder of the storyboard file) |
| Caption | The caption of the image block (whether to write one follows the image caption criteria of `references/writing-rules.md`) |

- (Specification) The image block fits the image into the cell while keeping its original ratio, so request the same ratio as the cell. Estimate the width and height of the cell from the layout and the grid rules, and calculate with code the pixel size that gives 200dpi or more at the placed size. Slides are mainly shown on screen, and 200dpi stays sharp in printed handouts as well
- (Minimum text size) The lower bound of the slide body text sizes. Check the value in SIZE of `scripts/tokens.js`
- (Colors) For work where the user chose theme colors, write the navy key value of the color theme chosen in kickoff question 6 as the theme base color and the chartAccent key value as the theme accent color. The values of navy and mono are in THEMES of `scripts/tokens.js`, and the values of a user-specified color theme are the result of deriveTheme in the same file. For work where the user chose user-specified colors, write the colors and roles the user gave as they are
- (Font) NanumGothic

### Production

- Hand the requests to the producer chapter by chapter, and let the main session go on writing the storyboard. Finish production before the step 6 build
- The producer makes the images with the assigned style file, runs the production review with the Checks section of the style file, and returns them
- (Return report) Number, save path, pixel size, review result, remaining defects, unsuitable places. For the depth style, include the effect methods set, and the main session writes those values into the shared effects item of the next requests
- (Unsuitable places) For a place the producer reports it cannot convey with the style, the main session decides a plan to switch to recipe typesetting or another style and confirms it with the user

### Diffusion model route

- If the style is the diffusion model, the producer creates a prompt list (`images/prompts.md`) and placeholder images at the save paths
- (Placeholder) The default route. Typeset with the placeholder images, and state the prompt list path and how to replace the images in the completion report. The ways to replace are to swap the file at the same path for the generated image and rebuild, or to replace it with the change picture feature of PowerPoint
- (Generation through an external route) After the prompts are written, a separate subagent generates the images through the route the user named. Separating the prompt writer from the generator keeps the instructions of the external route and the style criteria out of one working context
    + (Items to hand over) The prompt list path, the generation route and how to use it (an image generation skill, MCP tool, API, code drawing skill and so on that the user named), the Generation review section of `image-style-diffusion.md`, the save paths
    + (Code drawing skill) If the user names a skill that draws figures with code as the route, hand over the image requests along with the prompts and draw by that skill's criteria
    + (Credentials) Use credentials such as API keys in the way the runtime environment manages them, and keep them out of files and replies
    + (Saving) Save the results at the same paths as the placeholder images. For an image whose generation failed, keep the placeholder image and state the reason in the return report
- In work where the user chose the main session, the main session writes the prompts and generates the images in turn

## Image collection

- (When to apply) Applies to work where the user chose image collection in the kickoff questions. This choice includes permission for web search to find images
- (Fixing the places) Write the collection places in the same image place list as in Fixing the places for image generation, marked as collection. Work that did not choose image generation writes a collection place list in the same way. Collection targets places that show real things, such as track records, sites, facilities, maps and original diagrams of issuing organizations
- (Timing) Collect after the step 3 approval and before the step 4 storyboard writing. Collect places that become necessary while writing in the same way
- (Items to hand over) Engagement name and topic, the collection place list (number COL-NN, slide and cell, the image needed, context excerpt, ratio), the Collection criteria section, the save folder `images/collected/`, the collection list path `images/collected.md`

### Collection criteria

- (Source quality) Collect from postings whose issuer and editorial responsibility can be confirmed. Governments, public institutions, local governments, international organizations, statistical agencies, academic publications, and the official websites and press releases of the target organizations and companies are examples
- (Original source) For images found in reposts, aggregator sites, personal blogs, communities and search result thumbnails, find the original source page and download from it. Leave out images whose original source cannot be found
- (Usage conditions) Keep as candidates only images whose usage conditions are confirmed through a KOGL (Korea Open Government License) type, a CC license, a public domain mark, the terms of the posting site and so on. Record conditions such as attribution, no derivatives and no commercial use in the list
- (Authenticity) For places that show real things, collect photographs and original diagrams made by the issuer. Images presumed to be AI generated and composite images cannot serve as evidence of real things
- (Collection targets) Objects, facilities, spaces, maps and diagrams. Use files the user provided for photos of people and organization logos
- (Content fit) Choose images that show what the message and context of the place point to. For places that show the current state, check that the time of shooting or posting matches the reference time of the deck
- (Quality) Choose images without watermarks or compression damage, with a resolution of about 200dpi at the placed size
- (Source record) Record the issuer, year of issue, material name, and the full URL of the page that carries the image

### Collection list

| Number | File | Place | Content | Source notation | Page URL | Usage conditions | Pixel size | Fit |
|---|---|---|---|---|---|---|---|---|
| COL-01 | images/collected/COL-01.jpg | {slide and cell} | {object shown and time} | organization (year), material name | {full URL} | {license and conditions} | {width × height} | {one line on why it matches the message} |

- For a place where no image meets the conditions, record no candidate
- (User confirmation) The main session presents the collection list to the user in the same way as the candidate list of the Reusing source images section. Place only the images the user adopts in the storyboard

## Placement review

- In the step 8 visual review, check the slide PNGs that hold generated and collected images with the items below
    + (Message) Does the image convey the message of the request or the collection list, and does it point to the same object as the headline, the other cells of the same slide and the caption
    + (Content) Do the terms, names and figures in the image match the storyboard, and are all facts and figures in the image found in the storyboard
    + (Layout) Does the ratio of the image match the cell without large empty bands above, below or at the sides, without clipping, overlap or blur, and is the text in the image readable on the slide PNG
    + (Consistency) Do the generated images share one style and color scheme that matches the color theme of the deck or the user-specified colors
    + (Source) Does the slide carry the source notation of each collected image and the marks its usage conditions require
- For an image with defects, write the defects and the direction of the fix, request it again from the producer, replace it, rebuild and check the same items again
- For an image that leaves empty bands because the actual cell ratio differs from the request, measure the cell ratio on the rendered PNG and request the image again with that ratio
- If the same subagent cannot take a follow-up request, hand the image request, the existing file path and the defects to a new subagent
- For placeholder images, check only the placement and the ratio

## Intake

- Generated images that passed the review and collected images the user adopted are handled in the same way as image files the user submitted. Apply the way adopted images are set in the Reusing source images section of SKILL.md (the `src` of image blocks in composite and free, the `img{k}` slots of extracted slides), the basis of relative paths, and the copyright confirmation rule
- (Confirmation of generated images) The approval of the image place list stands in for the human adoption of the Reusing source images section
- (Source of generated images) Generated images are not external material, so they get no source. If an image holds figures from external material, cite that material as the slide source
- (Source of collected images) Use the source notation of the collection list as the slide source and add the marks the usage conditions require (license name and so on)
- (Completion report) State the number of generated images, the number of collected images with a summary of their usage conditions, the list of placeholder images and the prompt list path, and the remaining defects
