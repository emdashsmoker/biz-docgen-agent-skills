# Image Generation and Collection

This file applies to work where the user chose on for image generation or image collection in the step 1 plan questions. For image generation, read the Image Generation section and the Image Review and Insertion section. For image collection, read the Image Collection section and the Image Review and Insertion section.

## Image Generation

- Image generation is the extra feature that makes new figures (diagrams, charts, illustrations, and so on) that carry the message of the body text and inserts them in the manuscript
- (Condition) Perform it only in work where the user chose on in the step 1 plan questions. The default is off. In work with it off, build figures from the files and URLs the user provided. When the user asks for it during the work, ask at that point only the setting items below that the request leaves out
- (Setting items) Ask the production location, image style, prompt handling, and image color at once as choices in the same question set as on or off. Take the values that the user enters, such as the name of a means, the name of a generation route, and color values, in the same question set. Apply the default choice to an item the user leaves unanswered, and ask once more only for the entered values that the answer leaves out, all together
    - (Volume note) With the on choice, state that figures count toward the page count of the document
- (Production location) Subagent delegation (default, recommended) or main session production (not recommended). A subagent is a separate execution unit that does not share the current conversation history (the subagent feature of the execution environment, a separate session, and so on)
    - (Note for delegation) Give the reason for the recommendation with the delegation choice. The records of drawing code, rendering, and redrawing stay in the separate execution unit, so the working context of the main session stays on the manuscript and typesetting
    - (Note for main session production) Give the reason it is not recommended with the main session production choice. The records of image production take up the working context of the main session, so the quality of text, figures, and typesetting can drop together
    - (Checking the means) Check the delegation means before asking and reflect it in the choices (the image production location item of step 1 in SKILL.md). When the delegation means becomes unusable during the work, tell the user and proceed with main session production or off, whichever the user chooses
- (Image style) Choose one of flat (default), dimensional, diffusion model, and user-designated means. Ask with a one-line explanation of the look and the fitting content of each choice
    - (Flat) Flat diagrams and charts built from solid fills and simple geometric shapes. The production standards are in references/image-flat.md
    - (Dimensional) Diagrams that show depth with wide color areas, overlapping shapes, soft shadows, and 3D shapes. The production standards are in references/image-dimensional.md
    - (Diffusion model) Photo-like or illustration-like images drawn by an image generation model. They fit scenes, objects, and moods without text or values
    - (User-designated means) Figures made in the style of a production means that the user names (a drawing skill or tool installed in the execution environment, and so on). Take the name of the means from the answer to the step 1 questions
- (Reading the style files) image-flat.md and image-dimensional.md are files read by the execution unit that makes images in that style
    - (Delegated work) The main session leaves both files unread and writes the path of the one file of the chosen style in the brief
    - (Main session production) The main session reads the one file of the chosen style right before making the first image
    - (Reason) The style standards are needed only for production. An execution unit that reads the standards of both styles can mix the looks of the figures
- (Prompt handling) Applies when the user chose the diffusion model. Placeholder (default) or external route generation
    - (Placeholder) Insert a placeholder figure at the figure position and provide the generation prompt. The user generates the image with the prompt and replaces the placeholder figure
    - (External route generation) Generate the image by entering the prompt into the generation route that the user names (an image generation skill of the execution environment, an MCP tool, an API, and so on). Take the name of the route and the cap on regeneration attempts from the answer to the step 1 questions. The default cap is three attempts per image
    - (Note for the external route) With the external route generation choice, state the call cost of the external service and that the prompt is sent outside
- (Image color) Choose one of default palette (default), form color, and user-specified colors
    - (Default palette) Apply the default colors of the style file. The built-in forms consist of black text and gray shading, so write default palette in the color item of the brief
    - (Form color) A choice presented in work on a user form. Write the main color of the form in the brief as the base color
    - (User-specified colors) Apply the color or palette that the user names. A free palette of several colors is allowed. Take the color values from the answer to the step 1 questions
- (Fixing the targets) Fix the places for images as an image list in step 2, after the chapter and section structure of the manuscript is set
    - (Image list) The columns are number, location (section name), message, and form (diagram, chart, illustration, and so on). Present the list to the user and make the images after approval. In work where the user named the places and content, use that as the list
    - (Selection criteria) Assign an image to a place where a figure shows the relation of the content (system, procedure, transition, structure, and so on) more directly than a table or text. One figure carries one message
    - (Message) One judgment statement derived from the □ heading of that place or the conclusion of the section
    - (Number) Set it to fit the volume of the document
    - (Places for diffusion model images) Assign them to illustration places that show a concept or a mood. For evidence places that show the real thing, such as track records, sites, people, and products, use photos that the user submitted (a generated scene can be read as evidence of the real thing)
- (Production timing) Make an image after the manuscript of its place is complete (the order that keeps the terms and values of the figure equal to the body text). Finish the review of every image before the step 3 typesetting
- (Brief) The document handed to the execution unit in delegation, external route generation, and production with a user-designated means. The execution unit cannot see the current conversation history, so write every item below. Several images can go in one brief

| Item | What to write |
|------|---------------|
| Number and save path | Image number, absolute path for saving the PNG file (the figure folder in the folder of the manuscript file) |
| Message | The one judgment statement that the figure carries |
| Content | The items to put in the figure, the relations among them, values and units. Write them exactly as in the body text |
| Insertion place | Gist of the text before and after, caption, insertion width (mm), aspect ratio |
| Text | Font, minimum font size (pt), recommended size of plain labels (pt), document language |
| Color | The chosen one of the default palette, the base color of the form, and the user-specified colors, accent color, background color |
| Style | For flat and dimensional, the absolute path of the one style file and the instruction to read only that file. For the diffusion model, the prompt, the generation route, and the cap on regeneration attempts. For a user-designated means, the name of the means |
| Output | PNG format, pixel width, saving of the drawing source |
| Reply | File path, defaults applied, result for each review item of the style file, points made differently from the brief, unchecked items |

- (Values for the brief) Choose the insertion width and ratio from the figure layout rules of references/layout.md. The font is the body font of the form. The minimum font size is the font size of the source row, and the recommended size of plain labels is the font size of table content (look up the values in the form table of references/layout.md). The pixel width is about 300 dpi at the insertion width (`insertion width (mm) ÷ 25.4 × 300`)
- (Diffusion model prompt) The main session writes the prompt from the message of the image list
    - (Composition) List concrete noun phrases in the order of subject, composition, art style, color, and background. Build one scene from 1-3 subjects
    - (Reflecting the limits of diffusion models) A diffusion model does not draw text, numbers, logos, charts, or exact counts and placements accurately. Build the prompt as a scene without text, and put the information that needs text in the caption and the body text
    - (Excluded elements) Name the elements to exclude, such as text, watermarks, and signatures, in the way the generation means supports (a negative prompt and so on)
    - (Color and art style) Name the color family of the image color item by color names. Use the same art style phrase and color phrase in every prompt of one document (one look across the figures)
    - (Frame) Set the aspect ratio and the background (a plain background and so on)
    - (Language) Write in the language that the generation means recommends. Write in English when the recommended language cannot be confirmed
    - (Generic nouns) Write the prompt with generic nouns. Put the specific information of the document, such as organization names, project names, and personal names, in the caption and the body text
- (Placeholder figure) A PNG file with the same aspect ratio as the image to generate. Make it with code and write the image number, the gist of the figure, and the prompt on a pale background
    - Insert it in the manuscript with the same notation as a normal figure (the inserted size is the same, so the page layout holds when the user replaces the figure)
    - Deliver the prompt list file (image_prompts.md in the figure folder) with the output files. The columns are number, insertion place, message, prompt, and aspect ratio
- (External route generation) The execution unit generates the image by entering the prompt of the brief into the named route
    - The execution unit views the result and compares it with the elements of the prompt. When a defect exists (traces of text, distorted forms, a cut-off subject, and so on), it adjusts the prompt and regenerates within the cap
    - When the route cannot be used (missing means, permission denial, failed call, and so on), switch that image to a placeholder and tell the user the reason
- (User-designated means) The execution unit loads the named means and makes the figure from the message and content of the brief. The look follows the standards of that means, and the inserted size, minimum font size, and document language follow the brief
    - When the named means is missing from the execution environment, tell the user and proceed with flat or off, whichever the user chooses
- (Main session production) The main session arranges the items of the brief in the same form and then makes the figures. The production standards and the review are the same as in delegated work
- Review, insertion, and the final report are in the Image Review and Insertion section

## Image Collection

- Image collection is the extra feature that collects outside images that support the statements of the body text (statistical charts, project concept diagrams, policy system diagrams, site photos, maps, and so on) during material research and inserts them in the manuscript. It is an item separate from image generation. The two items can be applied together
- (Condition) Perform it only in work where the user chose on in the step 1 plan questions. The default is off. Collection uses web search, so state the use of web search with the on choice. In an execution environment without a web search means, skip collection and tell the user
- (Setting item) Ask the collection location at once as choices in the same group of questions as on or off. Subagent delegation (default) or main session collection. The meaning of a subagent and the check of the means are the same as for the production location in the Image Generation section
    - (Note for delegation) Give the reason with the delegation choice. The records of search results and image viewing stay in the separate execution unit, so the working context of the main session stays on the manuscript and typesetting
- (Collection targets) Collect the images needed for the places of the target list. Write the target list before material research. The columns are number, location (section name), statement to support, and content of the image needed
- (Collection criteria) Check every criterion below for each image
    - (Source quality) Confirm the publisher of the material that carries the image and collect from primary materials with editorial and fact-checking procedures. Such materials are official publications of central and local governments, public agencies, official statistics, public research institutes, international organizations, peer-reviewed journals, standards bodies, professional research firms, and so on
    - (Tracing the original source) For an image carried in press reports, statistics aggregation services, or secondary materials, find the original source and collect the image of the original source. List only images whose original source is confirmed as candidates
    - (Excluded from candidates) Sites whose publisher cannot be confirmed, personal posts, anonymous communities, user-generated content, promotional content, images presumed to be automatically generated, and preview images of search results whose source page was not opened
    - (Content check) Compare the values, units, and reference dates of the image with the body text of the source page. Check that the content of the image supports the statement of the target list
    - (Representative image) When several images carry the same content, select the one image of the original source
    - (Usage terms) Confirm and record the usage terms (the license type of public works, an open license, a copyright notice, and so on) from the source page and the usage guide of the publisher. Record an image whose terms could not be confirmed as unconfirmed
    - (Image quality) Collect the original file at a resolution usable for print. Prefer an image extracted from the source file over a screen capture
- (Collection list) For each image, record the file path, publisher, year of publication, material name, full URL of the page that carries the image, location in the material (page or figure number), usage terms, and number in the target list in image_sources.md in the figure folder. Write the year of publication and the URL as confirmed in the source that was opened
- (Delegation) Write in the brief the target list, the collection criteria and collection list items of this section, the absolute path of the save folder, and the reply format (path of the collection list file, result for each target number, targets not collected and the reasons). Give the collection criteria by copying the wording of this section or by naming the absolute path of this file and the section name
- (Targets not collected) Build a place with no image that meets the criteria from text and tables without an image (an image below the criteria stays out of the candidates)
- Review, insertion, and the final report are in the Image Review and Insertion section

## Image Review and Insertion

- Insert a generated or collected image in the manuscript after it passes the review below. The section applies to both image generation and image collection
- (Reviewer) The main session reviews by viewing the image file directly. The reply of the execution unit is reference material. Confirm the match between the figure and the body text by viewing the image
- (Review items) Compare each image with the manuscript of its insertion place
    - (Message) Does the figure carry one message and point to the same conclusion as the □ heading or the surrounding text of its place
    - (Content match) Do the terms, organization names, values, units, and reference dates of the figure match the notation of the body text
    - (Editing) Do the aspect ratio and inserted size fit the place, and does the text read at or above the minimum font size at the inserted size. Do the caption and the content of the figure complement each other without overlap
    - (Look) Are the chosen style, colors, font, and document language applied, and is the look unified with the other figures of the document
    - (Defects) Is the image free of overflowing or clipped text, overlapping elements, broken characters, and low resolution. Is a diffusion model image free of traces of text, distorted forms, and watermarks
    - (Collected images) Is every item of the collection list recorded, and does the content of the image support the statement of its insertion place
- (Action) For an image that does not pass, request or make it again with the defect and the direction of the fix. Build a place that still does not pass after that from a table or text and tell the user
- (Handling) Handle an image that passed the review by the same rules as an image file the user provided. Apply the Figures section of references/manuscript.md to the insertion notation, path, and caption, and the figure layout rules of references/layout.md to the size and placement
- (Source line) Insert a generated image without a source line. A collected image is a figure taken from outside, so write `출처: 기관명 또는 저자명(연도), 자료명` (source: organization or author (year), material name) on the line after the figure (after the caption line, if there is one)
- (Check after typesetting) Check the pages that hold figures in the render PNGs of the step 4 review. The items are the four sides of the figure, the figure and its caption on the same page, the gap from the text before and after, and the balance between the text size in the figure and the body text
- (Final report) Write each item below in one line
    - The number of generated images, the style, and the production location
    - The number of placeholder figures and the path of the prompt list file. Guide the user to replace each figure with the generated image in Hangul or Word
    - The number of collected images and the path of the collection list file. The numbers of the images whose usage terms are unconfirmed. The note that the user makes the final confirmation of usage rights
    - The places built from a table or text because the image did not pass the review
