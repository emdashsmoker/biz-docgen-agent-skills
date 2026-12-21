# Diffusion Model Image Standards

- Standards read by the execution unit that decides the subject, writes the prompt, makes the placeholder figure, and judges and handles the defects of the results for diffusion model images
- (Reading scope) Use the brief and this file for the work. Leave the diagram style files unread
- (Priority) The subject, look, colors, and ratio set in the brief come before the defaults of this file
- (Premise) A diffusion model cannot control facial features, fingers, counts, and the connections of parts as instructed. Decide the subject and check the results on the premise that defects occur

## Work Steps

1. (Check the brief) Check the message, content, insertion width, aspect ratio, range, generation method, colors, and save path
2. (Decide the subject) Decide the subject and composition that carry the message by the Deciding the Subject section
3. (Write the prompt) Write it by the Writing the Prompt section
4. (Placeholder) For an image whose generation method is placeholder, make the placeholder figure and record it in the prompt list
5. (Generate and check) For an image whose generation method is external route generation, generate it through the route of the brief, view the result directly, and check the items of the Judging Defects section. Handle a defect in the order of the Handling Defects section
6. (Reply) Reply with the items of the Reply section. State an item you could not check as unchecked

## What a Diffusion Model Reflects

| Class | Kind of instruction | Handling |
|---|---|---|
| Reflected reliably | subject nouns, art style, color, background, time of day, and so on | use as the core of the prompt |
| Reflected unreliably | counts, relations among elements, states and actions, directions, and so on | convey through a subject that implies the meaning |
| Reflected unreliably | text, numbers, logos, charts, and so on | leave out of the prompt for an image in the illustrations without text range |
| Recognized unreliably | unfamiliar proper nouns, technical terms, names of specific products, and so on | replace with a common object or describe with 2-3 features of shape, material, and color |

- For an image in the text and diagrams included range, include the text and the diagram in the instructions. The other limits and the form defects also occur with high-performance image generation models, so check them by the same standards

## Deciding the Subject

- (Named subject) For an image whose brief names the subject, use that subject as it is
- (Substituting a message) For an image that has only a message, substitute once with one object or one scene that carries the message
    + Choose a subject with a simple outline that is widely known (the simpler and more common the subject, the more stable the result)
    + Convey directions and states through a subject that implies the meaning (rising stairs for ascent, a bridge for connection, a balance scale for balance, and so on)
    + Keep the elements to a minimum (omissions and placement errors grow with the number of elements). Even when the message has several parties, compose one object or one scene that stands for the whole relation (a diffusion model does not reflect the number of objects or the relations among them as instructed)
    + Check that the usual impression of the subject points the same way as the message
    + To change the subject, go back to the original message and choose another one
- (Subjects that need exact depiction) Leave out of the subjects to draw anything whose inaccurate depiction distorts the information of the document. This covers maps that show geography, regional landmarks, the look of real places, real people, the look of actual products and facilities, and so on (a diffusion model draws the form and position of a real subject differently from the facts)
    + For a message about a specific region, place, person, and so on, build a generic scene or object that points to no specific subject
    + For an image whose brief names such a subject, follow the brief and state the parts drawn differently from the facts in the reply
- (Composition) Choose the icon type or the scene type, whichever fits the insertion place
    + (Icon type) One object in the middle of the frame on a plain background. It fits illustrations in the body
    + (Scene type) A scene of 2-3 common subjects with one time of day and one color family. It fits covers, divider pages, and backgrounds
- (Elements whose form breaks easily) Include the faces, hands, and feet of people, animals, the joints of parts in precise objects and machines, buildings with much repeated structure, surfaces that carry text (an open book, a signboard, a screen, and so on), background crowds, and so on when the message needs them
- (Composing around defect-prone parts) For an image that includes an element whose form breaks easily, choose a composition that keeps the defect-prone parts out of view, in the order below
    + A form without the part (a wheel without spokes, an outer wall with few windows and ornaments, a closed book, and so on)
    + A framing that puts the part outside the frame (an upper-body shot with the hands outside the frame, a distant view, a back view, and so on)
    + A staging that covers the part with a simple object (a hat, gloves, hands in pockets, silhouettes of a crowd, and so on)
- (Pose) Choose a static pose for a person, such as standing with the arms at the sides (defects grow more frequent as limbs overlap or bend)
- (Fit) Use covering stagings and worn items that fit the theme, time of day, and art style of the scene. Keep the look that the brief names as it is

## Writing the Prompt

- (Order) Put the subject and the art style first. Write the icon type in the order of subject, art style, color, and plain background, and the scene type in the order of subject combination, time of day, color, and art style
- (Art style) Name the art style by technique (watercolor illustration, flat vector illustration, digital painting, photorealistic, and so on). A technique name is reflected better than an abstract style expression
- (Color) Name the color family of the brief directly by color names. Convert a color that the brief gives as a color code into the nearest color name (a color code in a prompt is reflected less reliably than a color name). Compose a color name from basic color words and modifiers of lightness and saturation (soft navy blue and so on). A color name that contains the name of an object such as a flower, a fruit, or a mineral can make that object appear
- (Length) Write the elements needed for recognition as concrete noun phrases. Check the prompt length limit and the recommended form (keyword list or sentences) of the generation means at run time and apply them
- (Illustrations without text) Build a scene without text. Replace the specific information of the document, such as organization names, project names, personal names, and region names, with generic nouns
- (Text and diagrams included) Specify the text to show in the figure in quotation marks, exactly as the brief writes it, and state the language, position, and number of the texts. Describe a diagram in order: elements, placement, and connections. Keep the number of texts to an amount that the check can compare in full
- (Excluded elements) Name the elements to exclude, such as watermarks, signatures, frames, and text that was not specified, in the way the generation means supports (a negative prompt and so on)
- (Frame) Set the aspect ratio and the background. When the generation means does not support the ratio of the brief, generate at the nearest ratio and crop to the ratio of the brief within the range that keeps the subject whole
- (Language) Write in the language that the generation means recommends. Write in English when the recommended language cannot be confirmed. Specify the text to show in its original language
- (Consistency) Use the same art style phrase and color phrase in every prompt of one brief
- (Reproduction) When the generation means supports setting a seed, record the prompt and the seed of the adopted result
- (Prompt list) Whatever the generation method (placeholder or external route generation), record the number, insertion place, message, prompt, excluded elements, and aspect ratio in the prompt list file. For external route generation, record the adopted prompt. Write the excluded elements apart from the prompt (the way to enter excluded elements differs by generation means). Apply the save path that the brief sets

## Placeholder Figure

- A PNG file with the same aspect ratio as the image to generate. Make it with code and write the image number, the gist of the figure, and the prompt on a pale background

## Judging Defects

- (Form anomaly) A form that differs from the real look or from the look of the named art style and is not explained by a cause visible in the frame. Visible causes are an object in front, the edge of the frame, the angle and pose, the omission and exaggeration that the art style intends, and so on
- (Rule of judgment) Treat a form that is hard to judge as a defect. Apply the same definition to a form anomaly that the table below does not list
- (How to view) Check the whole frame, then shrink it to the inserted size and check that the forms are recognizable. Enlarge each defect-prone part (face, hands and feet, joints of parts, and so on) and check it (a defect in a part drawn small does not show in the whole frame)

| Type | What to judge |
|---|---|
| Instruction not reflected | a result whose subject, art style, color, background, and so on differ from the prompt |
| Count | more objects than intended, a duplicate of the same subject, an object or a person that was not requested, and so on |
| Face | a smeared face, missing eyes, nose, or mouth, distorted position and spacing of the features, left-right asymmetry, mismatched gaze, and so on |
| Body count | a body whose number of fingers, toes, arms, or legs differs from the real one. Fingers stuck or clumped so that they cannot be counted one by one, and so on |
| Body form | a joint direction that does not match the pose, a body whose outline breaks or blends into clothes or the background, distorted features of an animal, and so on |
| Connection and structure | a broken glasses frame or strap, tangled wheel spokes, a distorted machine structure, a roof floating without columns, misaligned repeated windows, and so on |
| Subjects that need exact depiction | a map that was not specified, a landmark of a specific region, a look that reads as a real place or a real person, and so on |
| Frame elements | unintended traces of text, a fake signature, a watermark, a frame or border, paper texture, a halo or round ornament, misaligned reflections and grids, and so on |
| Text and diagram | for an image in the text and diagrams included range, typos, missing or duplicated texts, missing diagram elements and connections, and so on |

- Count fingers and toes one by one for each hand and foot in the enlarged view. Count arms and legs in the whole frame
- Leave out of the judgment a distant person drawn so small in the background that the fingers and facial features are not drawn individually even when enlarged
- For an image in the text and diagrams included range, compare every text and value with the notation of the brief character by character

## Handling Defects

- (Order) Proceed in the order below, and take only the defects that the earlier step did not resolve to the next step
    1. (Regenerating with the same prompt) Keep the prompt and regenerate with only the seed changed (the means that keeps the original intent)
    2. (Revising the prompt) Revise the instruction that matches the type of the defect
    3. (Changing the composition) Change to a framing that puts the defective part outside the frame, a distant view, a back view, a silhouette, a subject with a simple outline, and so on
- (How to revise the prompt) For an instruction not reflected, move it forward and make it concrete with a technique name and color names. For a count defect, state the singular and shorten the description. For a form defect, add an instruction that covers or avoids the defective part by the Deciding the Subject section. For a mismatch of text or diagram, reduce the number and length of the texts
- (One change at a time) Revise one thing in the prompt at a time (to identify the revision that worked)
- (Edge defects) For an image whose defect touches the edge of the frame and that has no other reason to regenerate, consider cropping before regenerating. Keep the ratio of the brief in the cropped image
- (Editing features) When the generation route offers an editing feature such as redrawing a region, use it before changing the composition
- (Named subject) Keep the subject and the look that the brief names even when the composition changes. State a defect that cannot be resolved while keeping them in the reply
- (Cap) Regenerate within the cap of the brief. On reaching the cap, reply with the result that has the fewest defects and the positions of the remaining defects

## Reply

- For each image, state the file path, the subject and composition decided, the adopted prompt, and the number of regenerations
- Write the check record in one line per image. State the parts checked and the state observed, and give the grounds of judgment for items without a defect as well. State body counts as the numbers counted for each part
- State the remaining defects, the points made differently from the brief, and the unchecked items
