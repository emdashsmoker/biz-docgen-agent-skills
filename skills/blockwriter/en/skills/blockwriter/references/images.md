# Image Generation, Extraction, and Collection

This file applies to work with one or more of image generation, image extraction, and image collection applied in the step 1 plan questions. Read the section of each applied feature (Image Generation section, Image Extraction section, Image Collection section) and the Image Review and Insertion section. Work that inserts only images the user provided applies the check after typesetting item of the Image Review and Insertion section.

## Image Generation

- Image generation is the extra feature that makes new figures (diagrams, charts, illustrations, and so on) that carry the message of the body text and inserts them in the manuscript
- (Condition) Perform it only in work where the user chose on in the step 1 plan questions. The default is off. In work with it off, build figures from the image files and URLs the user provided for insertion and the images secured in the way chosen in the image extraction and collection item. When the user asks for it during the work, ask at that point only the setting items below that the request leaves out
- (Setting items) Ask the production location, diagram style, diffusion model images, diffusion model range, and image color at once as choices in the same question set as on or off. Take the values that the user enters, such as the name of a means, the name of a generation route, and color values, in the same question set. Apply the default choice to an item the user leaves unanswered, and ask once more only for the entered values that the answer leaves out, all together
    - (Volume note) With the on choice, state that figures count toward the page count of the document
- (Production location) Subagent delegation (default, recommended) or main session production (not recommended). A subagent is a separate execution unit that does not share the current conversation history and reads and writes the files of the working folder (the subagent feature of the execution environment, a separate session that shares the working folder, and so on)
    - (Note for delegation) Give the reason for the recommendation with the delegation choice. The records of drawing code, rendering, and redrawing stay in the separate execution unit, so the working context of the main session stays on the manuscript and typesetting
    - (Note for main session production) Give the reason it is not recommended with the main session production choice. The records of image production take up the working context of the main session, so the quality of text, figures, and typesetting can drop together
    - (Checking the means) Check the delegation means before asking and reflect it in the choices (the image production location item of step 1 in SKILL.md). When the delegation means becomes unusable during the work, tell the user and proceed with main session production or off, whichever the user chooses
- (Production means) Figures are made by two means, code drawing and a diffusion model. The diagram style sets the look of code drawing, and the diffusion model images item sets whether and how a diffusion model is used. The two items are chosen separately, and one document can use both means. Treat an answer that turns both items off as image generation off
- (Diagram style) The look of diagrams and charts drawn with code. Choose one of flat (default), dimensional, user-designated means, and off. It fits figures that carry information that must be exact, such as terms, values, and relations
    - (Flat) Flat diagrams and charts built from solid fills and simple geometric shapes. The production standards are in references/image-flat.md
    - (Dimensional) Diagrams that show depth with wide color areas, overlapping shapes, soft shadows, and 3D shapes. The production standards are in references/image-dimensional.md
    - (User-designated means) Figures made in the style of a production means that the user names (a drawing skill or tool installed in the execution environment, and so on). Take the name of the means from the answer to the step 1 questions
    - (Off) Makes only diffusion model images, without code drawing
- (Reading the style files) image-flat.md and image-dimensional.md are files read by the execution unit that makes images in that style
    - (Delegated work) The main session leaves both files unread and writes the path of the one file of the chosen style in the brief
    - (Main session production) The main session reads the one file of the chosen style right before making the first image
    - (Reason) The style standards are needed only for production. An execution unit that reads the standards of both styles can mix the looks of the figures
- (Diffusion model images) Photo-like or illustration-like images drawn by an image generation model. Choose one of off (default), placeholder, and external route generation. They fit example images that show a concept or a mood
    - (Placeholder) Insert a placeholder figure at the figure position and provide the generation prompt. The user generates the image with the prompt and replaces the placeholder figure
    - (External route generation) Generate the image by entering the prompt into the generation route that the user names (an image generation skill of the execution environment, an MCP tool, an API, and so on). Take the name of the route and the cap on regeneration attempts from the answer to the step 1 questions. The default cap is three attempts per image
    - (Note for the external route) With the external route generation choice, state the call cost of the external service and that the prompt is sent outside
- (Diffusion model range) The range of content put in diffusion model images. It applies when the user chose placeholder or external route generation. Illustrations without text (default) or text and diagrams included
    - (Illustrations without text) Shows scenes, objects, and moods without text or values
    - (Text and diagrams included) A choice for work that uses a high-performance image generation model that draws Korean text and diagrams accurately. Specify the text to show in the figure and the composition of the diagram in the prompt, and compare every character of the result with the body text
- (Reading the diffusion model standards file) references/image-diffusion.md holds the standards for deciding the subject, writing the prompt, the placeholder figure, and judging and handling defects for diffusion model images. It is a file read by the execution unit in charge of the diffusion model images
    - (Delegated work) The main session leaves this file unread and writes the file path in the brief
    - (Main session production) The main session reads it right before the work on the first diffusion model image
    - (Separate briefs) Hand over code drawing images and diffusion model images in separate briefs (one execution unit uses one standards file)
- (Image color) Choose one of default palette (default), form color, and user-specified colors
    - (Default palette) Apply the default colors of the style file. The built-in forms consist of black text and gray shading, so write default palette in the color item of the brief
    - (Form color) A choice presented in work on a user form. Write the main color of the form in the brief as the base color
    - (User-specified colors) Apply the color or palette that the user names. A free palette of several colors is allowed. Take the color values from the answer to the step 1 questions
- (Fixing the targets) Fix the places for images as an image list in step 2, after the chapter and section structure of the manuscript is set
    - (Image list) The columns are number, location (section name), message, form (diagram, chart, illustration, and so on), and production means (code drawing or diffusion model). Present the list to the user and make the images after approval. In work where the user named the places and content, use that as the list
    - (Selection criteria) Assign an image to a place where a figure shows the relation of the content (system, procedure, transition, structure, and so on) more directly than a table or text. One figure carries one message
    - (Message) One judgment statement derived from the □ heading of that place or the conclusion of the section
    - (Number) Set it to fit the volume of the document
    - (Assigning the production means) In work that uses both code drawing and a diffusion model, assign a means to each image. Assign figures whose terms, values, and relations must be exact (diagrams and so on) to code drawing, and example images that show a concept or a mood (illustrations, scenes, and so on) to the diffusion model. In work where text and diagrams included was chosen for the range, figures that hold text and diagrams can also go to the diffusion model
    - (Charts) Assign a chart that shows data values by length and position to code drawing (code drawing secures lengths proportional to the values)
    - (Subjects that need exact depiction) Keep a subject whose inaccurate depiction distorts the information away from the diffusion model, and use an image that the user provided or an image secured through image extraction or image collection. This covers maps that show geography, regional landmarks, the look of real places, real people, the real things of track records, sites, and products, and so on (a diffusion model draws a real subject differently from the facts, and a generated scene can be read as evidence of the real thing). When the user names such a subject for a diffusion model image, state the possibility of distortion and follow the decision of the user
- (Production timing) Make an image after the manuscript of its place is complete (the order that keeps the terms and values of the figure equal to the body text). Finish the review of every image before the step 3 typesetting
- (Brief) The document handed to the execution unit in delegation, external route generation, and production with a user-designated means. The execution unit cannot see the current conversation history, so write every item below. Several images can go in one brief

| Item | What to write |
|------|---------------|
| Number and save path | Image number, absolute path for saving the PNG file (the figure folder in the folder of the manuscript file) |
| Message | The one judgment statement that the figure carries |
| Content | The items to put in the figure, the relations among them, values and units. Write them exactly as in the body text |
| Insertion place | Gist of the text before and after, caption, insertion width (mm), aspect ratio (a reference value. Mark it as fixed for a figure whose place has a set size) |
| Text | Font, minimum font size (pt), recommended size of plain labels (pt), document language |
| Color | The chosen one of the default palette, the base color of the form, and the user-specified colors, accent color, background color |
| Production means | For code drawing, the absolute path of the one diagram style file and the instruction to read only that file (for a user-designated means, the name of the means and the standards of the User-designated means item below). For the diffusion model, the absolute path of the diffusion model standards file, the range, the generation method (placeholder, or the external route and the name of the route), the cap on regeneration attempts, and the save path of the prompt list file |
| Output | PNG format, pixel width, saving of the drawing source |
| Reply | File path, defaults applied, result for each review item of the style file, points made differently from the brief, unchecked items |

- (Values for the brief) Choose the insertion width and ratio from the figure layout rules of references/layout.md. The font is the body font of the form. The minimum font size is the font size of the source row, and the recommended size of plain labels is the font size of table content (look up the values in the form table of references/layout.md). The pixel width is about 300 dpi at the insertion width (`insertion width (mm) ÷ 25.4 × 300`)
- (Placeholder figure) For an image whose generation method is placeholder, the execution unit writes the prompt and makes the placeholder figure. The standards are in references/image-diffusion.md
    - Insert it in the manuscript with the same notation as a normal figure (the inserted size is the same, so the page layout holds when the user replaces the figure)
- (External route generation) For an image whose generation method is external route generation, the execution unit writes the prompt, generates the image through the named route, and judges and handles the defects. The standards are in references/image-diffusion.md
    - Switch an image whose reply leaves a defect, and an image in the text and diagrams included range whose notation does not match within the cap, to code drawing or a placeholder and tell the user the reason
    - When the route cannot be used (missing means, permission denial, failed call, and so on), switch that image to a placeholder and tell the user the reason
- (Prompt list) For diffusion model images, the execution unit writes the prompt list file whatever the generation method. Write its save path (image_prompts.md in the figure folder) in the brief and deliver the file with the output files
- (User-designated means) The execution unit loads the named means and makes the figure from the message and content of the brief. The look follows the standards of that means, and the inserted size, minimum font size, document language, and colors follow the brief. Leave the title, caption, and source out of the figure (the caption of the document carries them). Write these standards in the production means row of the brief (the execution unit receives only the brief)
    - When the named means is missing from the execution environment, tell the user and proceed with flat or off, whichever the user chooses
- (Main session production) The main session arranges the items of the brief in the same form and then makes the figures. The production standards and the review are the same as in delegated work
- Review, insertion, and the final report are in the Image Review and Insertion section

## Image Extraction

- Image extraction is the extra feature that extracts the images carried in the materials the user submitted (HWPX, DOCX, PPTX, PDF, and so on) and inserts the images that the user adopts in the manuscript
- (Condition) Perform it only in work where the user chose extraction only or both in the image extraction and collection item of the step 1 plan questions. In work without submitted materials, skip extraction and tell the user
- (Extraction method) Right after the step 1 answers arrive, extract the images from each submitted material and save them in the figure folder inside the folder that holds the manuscript file
    - (HWPX) Extract with `export document.hwpx content.md --image-dir folder`
    - (DOCX, PPTX) These files are in ZIP format, so unzip them and use the images in the media folder
    - (PDF) Extract the embedded images at their original resolution with a PDF tool of the execution environment (pdfimages of poppler and so on)
    - (Figures drawn with shapes or tables) They are not extracted as image files, so render the page at print resolution and crop the figure area
- (Adoption targets) Images that support the statements of the body text, such as project concept diagrams, implementation structure diagrams, structure diagrams, charts, maps, site photos, result screens, and organization logos
- (Excluded) Images that capture a table (rebuild them as tables), bullet and background fragments, and low-resolution images that cannot be used in print
- (Candidate list) The model views the extracted image files and writes the candidates that belong to the adoption targets as a table. The columns are number, file, source material and page, content, insertion place (section name), and caption. When the user approves without a comment on the candidates, treat the answer as adopting every candidate in the list
    - (When to present) Present the list to the user after the chapter and section structure of the manuscript is set in step 2, and fix the images that the user adopts as the images to insert. In work with image generation applied, present it together with the image list
    - (Images left out) Summarize the images left out of the candidates by type with the count and reason, and present the summary with the candidate list
    - (No candidates) When no image belongs to the adoption targets, tell the user
- Review, insertion, and the final report are in the Image Review and Insertion section

## Image Collection

- Image collection is the extra feature that collects outside images that support the statements of the body text (statistical charts, project concept diagrams, policy system diagrams, site photos, maps, and so on) during material research and inserts them in the manuscript. It can be applied alone or together with image generation and image extraction
- (Condition) Perform it only in work where the user chose collection only or both in the image extraction and collection item of the step 1 plan questions. Collection uses web search, so state the use of web search with these two choices. In an execution environment without a web search means, skip collection and tell the user
- (Setting item) Ask the collection location at once as choices in the same group of questions as the image extraction and collection item. Subagent delegation (default) or main session collection. A subagent is a separate execution unit that does not share the current conversation history and reads and writes the files of the working folder (the subagent feature of the execution environment, a separate session that shares the working folder, and so on)
    - (Note for delegation) Give the reason with the delegation choice. The records of search results and image viewing stay in the separate execution unit, so the working context of the main session stays on the manuscript and typesetting
    - (Checking the means) Check the delegation means before asking and reflect it in the choices. In an execution environment without a means, proceed with main session collection
- (Collection targets) Collect the images needed for the places of the target list. Write the target list before material research. The columns are number, location (section name), statement to support, and content of the image needed. In work where the user chose both, check the extraction candidates first and write the places that the extracted images cannot cover in the target list
- (Collection criteria) Check every criterion below for each image
    - (Source quality) Confirm the publisher of the material that carries the image and collect from primary materials with editorial and fact-checking procedures. Such materials are official publications of central and local governments, public agencies, official statistics, public research institutes, international organizations, peer-reviewed journals, standards bodies, professional research firms, and so on
    - (Tracing the original source) For an image carried in press reports, statistics aggregation services, or secondary materials, find the original source and collect the image of the original source. List only images whose original source is confirmed as candidates
    - (Excluded from candidates) Sites whose publisher cannot be confirmed, personal posts, anonymous communities, user-generated content, promotional content, images presumed to be automatically generated, and preview images of search results whose source page was not opened
    - (Content check) Compare the values, units, and reference dates of the image with the body text of the source page. Check that the content of the image supports the statement of the target list
    - (Representative image) When several images carry the same content, select the one image of the original source
    - (Usage terms) Confirm the usage terms (the license type of public works, an open license, a copyright notice, and so on) from the source page and the usage guide of the publisher. List as candidates only the images whose terms permit insertion in the document, and record the duties that the terms set (source attribution, no modification, and so on) in the collection list. Leave out an image whose terms could not be confirmed
    - (Image quality) Collect the original file at a resolution usable for print. Prefer an image extracted from the source file over a screen capture. For a figure drawn with shapes or tables in the source document, render its page at print resolution and crop the figure area (such a figure is not stored as an image file and cannot be extracted)
- (Collection list) For each image, record the file path, publisher, year of publication, material name, full URL of the page that carries the image, location in the material (page or figure number), usage terms, and number in the target list in image_sources.md in the figure folder. Write the year of publication and the URL as confirmed in the source that was opened
- (Delegation) Write in the brief the target list, the collection criteria and collection list items of this section, the absolute path of the save folder, and the reply format (path of the collection list file, result for each target number, targets not collected and the reasons). Give the collection criteria by copying the wording of this section or by naming the absolute path of this file and the section name
- (Targets not collected) Build a place with no image that meets the criteria from text and tables without an image (an image below the criteria stays out of the candidates)
- Review, insertion, and the final report are in the Image Review and Insertion section

## Image Review and Insertion

- Insert a generated, extracted, or collected image in the manuscript after it passes the review below. The section applies to image generation, image extraction, and image collection
- (Reviewer) The main session reviews by viewing the image file directly. The reply of the execution unit is reference material. Confirm the match between the figure and the body text by viewing the image
- (Review items) Compare each image with the manuscript of its insertion place
    - (Message) Does the figure carry one message and point to the same conclusion as the □ heading or the surrounding text of its place
    - (Content match) Do the terms, organization names, values, units, and reference dates of the figure match the notation of the body text
    - (Editing) Do the aspect ratio and inserted size fit the place, and does the text read at or above the minimum font size at the inserted size. Do the caption and the content of the figure complement each other without overlap
    - (Look) Are the chosen style, colors, font, and document language applied, and is the look unified with the other figures of the document
    - (Defects) Is the image free of overflowing or clipped text, overlapping elements, broken characters, and low resolution
    - (Defects of diffusion model images) Is the image free of form defects (faces, the number of fingers and limbs, body forms, the connections and structures of objects and buildings, and so on), count defects (duplicated objects, objects and people that were not requested, and so on), frame element defects (unintended traces of text, signatures, watermarks, borders, and so on), and subjects that need exact depiction (a map that was not specified, a landmark, a look that reads as a real place or a real person, and so on). Enlarge the defect-prone parts (face, hands and feet, joints of parts, and so on) to check them
    - (Text of diffusion model images) For an image in the text and diagrams included range, does every text and value match the notation of the body text character by character
    - (Extracted images) Did the user adopt the image, and does the content of the image support the statement of its insertion place
    - (Collected images) Is every item of the collection list recorded, and does the content of the image support the statement of its insertion place
- (Action) For an image that does not pass, request or make it again with the location, the current state, and the target state in the positive form. Write the target state as a sentence that directly states the state the image is to reach (for example, "all characters stand apart and are readable at the insertion size" in place of "no overlapping characters"). A target state in the negative form shows only the state to resolve, so it is equivalent to providing no target state. Build a place that still does not pass after that from a table or text and tell the user
- (Handling) Handle an image that passed the review by the same rules as an image file the user provided. Apply the Figures section of references/manuscript.md to the insertion notation, path, and caption, and the figure layout rules of references/layout.md to the size and placement. For a size change after insertion, apply Figure size adjustment in the Typesetting adjustment section of the same file
- (Source line) Insert a generated image without a source line. A collected image is a figure taken from outside, so write `출처: 기관명 또는 저자명(연도), 자료명` (source: organization or author (year), material name) on the line after the figure (after the caption line, if there is one)
    - (Extracted images) For a figure from the material of another organization, write its original source in the same form. When the submitted material states the original source of the figure, write the stated source
    - (Own material of the user) Insert a figure from material that the user side wrote without a source line
- (Check after typesetting) Check the pages that hold figures in the render PNGs of the step 4 review. The items are the four sides of the figure, the figure and its caption on the same page, the gap from the text before and after, and the balance between the text size in the figure and the body text
- (Final report) Write each item below in one line
    - The number of generated images (split into code drawing and diffusion model), the diagram style, and the production location
    - The path of the prompt list file of the diffusion model images and the number of placeholder figures. Guide the user to replace each figure with the generated image in Hangul or Word
    - The number of extraction candidates and the number of inserted images. The note that the user makes the final confirmation of usage rights
    - The number of collected images and the path of the collection list file. The note that the user makes the final confirmation of usage rights
    - The places built from a table or text because the image did not pass the review
