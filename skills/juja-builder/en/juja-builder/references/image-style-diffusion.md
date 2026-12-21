# Diffusion Model Style

- The criteria read by the producer assigned the diffusion model image style. For each image request, the producer writes a prompt to feed a diffusion model and produces a placeholder image and a prompt list
- (Reading scope) The producer reads only the one style file assigned to it. Mixing the criteria of two styles breaks the consistency of the images in one document
- (Generation stage) A producer that generates images through an external route works from the prompt list and the Generation Review section of this file
- (Priority) Values specified in the request (colors, rendering style, composition and so on) take precedence over the defaults of this file

## Suitable Places

- Use diffusion model images as illustrations that show scenes, objects, spaces and atmosphere. Scenes of the project's target users, concept images of facilities and spaces, theme images for covers and dividers and so on qualify
- Images the user submitted or collected images cover places that prove real track records, sites and facilities. A generated image is not evidence, however real it looks
- For places whose message is text, figures or exact structure (diagrams, charts, organization charts, process charts and so on), judge whether the message can be conveyed without text in the image. Write a place that cannot be conveyed as unsuitable in the return report, with the reason and an alternative (table, shape diagram and so on)

## Limits and Responses

| Limit of diffusion models | Response in the prompt |
|---|---|
| Text, Hangul above all, is not drawn accurately | Compose without text in the image, including text on signs, documents and screens. The caption and body hold labels and descriptions |
| Counts, figures and size ratios are unstable | Keep exact counts and size comparisons out of the message and express them in a composition where the count carries no meaning |
| Positions and interactions of several subjects get mixed up | Reduce the subjects to one or two and describe a simple composition of a foreground subject and a background |
| Hands, faces and body details are distorted | Describe people at a distance, from behind or as silhouettes, and choose a composition where hands are not the center |
| Real people, logos, trademarks and specific buildings are reproduced inaccurately and raise rights issues | Describe anonymous, generic objects |
| Rendering style and colors drift between images | Put the same rendering style phrase and color phrase in every prompt |
| Abstract words are read differently by each model | Turn abstract words such as innovation, synergy and future into visible objects, actions, materials and light |

## Writing Prompts

- (Structure) Describe in the order of subject, action or state, place and background, composition and viewpoint, rendering style, colors and lighting. Put more important elements earlier
- (Length) Write short phrases separated by commas or one or two sentences, within the length range the generation route recommends
- (Language) Follow the guidance of the generation route, and write in English when there is none. Most diffusion models are trained on English descriptions and reflect English prompts consistently
- (Rendering style phrase) Set one phrase shared by all images of the document. The default is a restrained editorial illustration that suits the document page (for example: clean editorial illustration, soft even lighting, uncluttered composition). If the request specifies a photographic look, use a photographic phrase
- (Color phrase) Describe the colors of the request by color names (for example: deep navy blue, pale sky blue, a single warm orange accent). Color names are reflected more consistently by diffusion models than color codes
- (Background) A light, simple background that continues the document page is the default. If the request names a place meant to leave an impression, such as a cover or divider, a dark background is allowed
- (Negative prompt) If the generation route supports it, put text, watermarks, logos, signatures, distorted fingers, distorted faces and so on in the negative prompt
- (Ratio) Generate at the ratio the route supports that is closest to the requested ratio, and crop to the requested ratio afterward. Describe a composition that places the subject toward the center with the crop margin in mind
- (Resolution) Generate at the pixel size of the request or larger. If the maximum resolution of the route falls short, use the upscaling feature of the route and record that it was used
- (Reproduction record) Record in the prompt list the values the route provides, such as the prompt, negative prompt, ratio, generation route, model name and seed

## Placeholder Images

- Make a PNG file by running code at the path and pixel size of the request. The final image replaces it at the same path and size, so the layout of the document holds
- The composition is a pale gray background, a thin gray border, the image number and a one-line description (in the document language) in the middle, and the full prompt below them
- Keep the text at a size that reads at the placed size. If the prompt is too long to fit, write its beginning and a note that the full text is in the prompt list

## Prompt List

- Record each image at the path the request sets in the format below

```
### IMG-03
- Place: {manuscript file and position}
- Save path: {PNG path}
- Ratio and size: {width:height}, {width px} × {height px}
- Shared rendering style phrase: {phrase shared by the whole document}
- Prompt: {full prompt}
- Negative prompt: {when the route supports it}
- Generation record: {route, model name, seed, upscaling. When generated through an external route}
```

## Generation Review

Check the items below before saving an image generated through an external route.

- Is there no text or text-like pattern in the image
- Are the hands, faces and body proportions of people natural
- Do the subject and composition of the prompt appear, matching the message of the request
- Do the colors and rendering style match the shared phrases and the other generated images of the same document
- Is there no element that looks like a logo, trademark or real person
- After cropping to the requested ratio, is the pixel size at least that of the request

- If there are defects, revise the prompt and generate again. Regenerate the same image up to three times and state the remaining defects in the return report. For an image with remaining defects, keep the placeholder image and store the result file in the same folder under a separate name

## Checks

- Did each place go through the judgment of the Suitable Places section, with unsuitable places written in the return report
- Do all prompts have the same rendering style phrase and color phrase
- Do the prompts call for no text in the image and describe abstract words as visible objects
- Do the path, ratio and pixel size of the placeholder images match the request
- Does the prompt list record every item of the format for each image
