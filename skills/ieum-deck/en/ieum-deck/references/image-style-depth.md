# Depth style

- The criteria read by the producer assigned the depth image style. The producer completes the image with this file and the image request alone
- (Reading scope) The producer reads only the one style file assigned to it. Mixing the criteria of two styles breaks the consistency of the images in one document
- (Direction) A formal image that shows the scale and readiness of the project with role colors, broad color areas, restrained gradients and light, and three-dimensional objects. The richer the staging, the stricter the structure and alignment
- (Priority) Values specified in the request (colors, font, composition and so on) take precedence over the defaults of this file

## Principles

- (One message) One image conveys the one message of the request. All staging and elements draw the eye to that message
- (Staging by importance) Keep the kinds of effects few and apply the same effect to the same role. Match the strength of effects to the order of importance of the information
- (Project-specific elements) Every element points to the project and objects of the request. Replace an element that would still work if moved as it is into an image for another project with an object of this project
- (Confirmed facts) Use only the values of the request for facts, figures and names
- When judgment is hard, check with the methods below
    + (Squint check) When the image is shrunk or blurred, is the element seen first the one that holds the message
    + (Swap check) Is there an element that would not look out of place in another document if only the project name changed
    + (Subtraction check) Remove decorations one at a time and delete any whose removal leaves the message and impression unchanged
    + (Era check) If a single shape taken alone looks like a button of a 2000s operating system, strip the surface effects and return it to a single-color area

## Production order

1. (Message) Read the one-sentence message and the context excerpts of the request and confirm the judgment the image supports. The message sentence is the basis for choosing the form and stays out of the image
2. (Relationship) Choose one main structure from the table in the Expression by relationship section
3. (Staging) Set the background, role colors, hero element and effect methods (gradient, shadow, light). If the request has shared effect values for the same document, follow them
4. (Design record) Record the structure, colors, hero element and effect methods in 3-5 lines, then write the code
5. (Implementation) Draw with the tools of the execution environment, such as HTML, SVG or an image library, and save a PNG file at the pixel size of the request
6. (Review) Open the saved PNG file and check the items of the Checks section. Repeat fixing and rendering again until no defects remain

## Expression by relationship

| Relationship | Cues | Expression |
|---|---|---|
| Transition | before and after, reorganization | Two panels left and right with a thick arrow. The after side gets a larger area and a darker label |
| Opposition | competition, two-way comparison, conflict | Symmetric panels left and right with an opposition mark in the middle. Different colors for the two sides |
| Stages | order, procedure, maturity | Chevron band or steps. Only the current or final stage in the emphasis color |
| Parallel | equal items without order | Side-by-side panels or circles. A number marker for each item |
| Framework | top-down relation of vision, goals, strategies and tasks | Layered table stacked from top to bottom with row labels on the left |
| Convergence | several factors gather into one conclusion | Side-by-side items, a downward mark, a conclusion band |
| Center and periphery | one object and its components | A central circle and surrounding elements. A project-specific name for each surrounding element |
| Matrix | intersection of two criteria | A grid with a row label column on the left and column heads on top |
| Schedule | yearly implementation, phased execution | Interval bars on a time scale with outputs |
| Implementation structure | roles and reporting lines among organizations | Organization chart with the lead organization on top and roles inside the boxes |
| Location | position, distance, area | Map with markers, radius circles, distances |
| Quantity comparison | size, trend, composition | Flat chart (Data expression section) |

- Set one main structure and use up to one or two secondary structures inside panels
- Express with stages when order and the end point are the message, and with a schedule when the length of periods and points in time are the message
- Place shapes that show relationships between panels, such as arrows, opposition marks and plus signs. Panels lined up without relationship marks are the same as a list

## Background

- Images inserted in documents have a light background by default. A light background continues the document page and holds its quality in print and black-and-white output
- Use a dark background when the request names a place meant to leave an impression, such as a cover, divider or vision image. Put the content on a dark background into light content areas
- Use background staging (a gentle gradient of the primary color, a broad color area on one side, a large shape partly outside the canvas, line drawings related to the subject, a faint glow on a dark background and so on) for images with little text and images meant to leave an impression
- For images dense with diagrams and charts, use a single-color background or a division into pale color areas
- Keep background staging weaker than the content yet at a visible strength, and keep the contrast of text over it

## Colors

| Role | Use | Default |
|---|---|---|
| Primary color | Panel labels, main shapes, base series of charts and so on | Deep navy family |
| Secondary color | Second category, the other side of an opposition and so on | Teal or sky blue family |
| Accent color | Final stage, changed figures, the series to watch in a chart and so on | Vermilion close to orange |
| Neutrals | Body text, lines, panel backgrounds, comparison series and so on | White, gray steps, dark gray |

- (Color source) Apply the specified colors in the colors item of the request, then the document theme colors, then the defaults above
- (Theme colors) Use the theme base color as the primary color. Use the secondary and accent colors of the request when it has theme values, and otherwise set them from the default families by the criteria of the Contrast section
- (Achromatic theme) If the theme base color is achromatic, make the primary and secondary colors from gray lightness steps and use the theme accent color (a red family when there is no value) as the accent color
- (Warm primary color) If the primary color is warm, such as red, vermilion or orange, set the accent color to a deep navy family and state so in the return report
- (Specified colors) Specified colors take precedence over the theme and the defaults. Use a specified color with a role in that role, and assign a specified color without a role to the primary and then the secondary color
- Give each role color a dark step, a vivid middle step and a light step. Make the steps by changing only lightness while keeping saturation, and make the light step a clear color mixed with white
- Set the secondary color as a clear color lighter than the primary color, and the accent color as a highly saturated color of middle lightness
- The more important a color area, the higher its contrast with the background. Separate panels from the background with a background one step darker, a border, a header band, a pale shadow and so on
- Use the accent color in only one or two spots per image
- Distinguish the emphasized element by at least one of weight, size and position in addition to color, so that the emphasis shows in black-and-white print
- With four or more categories, separate them with lightness steps of the primary color. Assign neutrals to categories that step back, such as the existing way or comparison targets
- Use color bands where they hold text, such as chapter names, labels and conclusion sentences

## Contrast

- Text on its background has 4.5:1 or more for normal text and 3:1 or more for large text (18pt or more, or bold 14pt or more). Aim at about 7:1 for body text
- Graphic elements such as icons, arrows, lines and chart shapes have 3:1 or more against the colors they touch
- For each color area, assign whichever of white text and dark text (the darkest step of the primary color) has the higher contrast
- To put text on a color area where both text colors fall below 4.5:1, fix the hue and saturation and find with code the lightness closest to the original color among those that meet the criterion
- Calculate text on gradients, light and photos at the point of lowest contrast in the stretch where the text sits
- Calculate the contrast of a graphic element with the color of the area around it, leaving broad, faint shadow areas out of the calculation
- Calculate contrast ratios by running code with the colors that actually touch. Reading the background color of each text box from the rendered pixels also covers text on gradients and light

## Staging

### Richness criteria

- Place one or more hero elements. The largest shape with the highest contrast on the canvas, a central composition of overlapping shapes, a three-dimensional object and so on qualify
- Give equal items a number marker or icon so that each item has a face
- Mix two or three kinds of shapes with different character, such as square panels, circles, chevrons and arrows, to create rhythm
- Let chromatic areas take a clear share of the canvas. A composition left with thin lines and pale gray on white reads as a minimal style
- If a draft looks flat, first enlarge the size and contrast of the color areas and the share of the hero element before adding elements

### Allocation

- Give the hero element the largest area, the highest contrast and the clearest depth, and keep the other elements as calm single-color areas
- Set one gradient method, one shadow method and one light method and repeat them. Record the methods set in the return report so that the other images of the same document follow them

### Gradients

- The faces of shapes are single colors by default. Use gradients on broad and long areas such as the background, the hero band and arrows that show direction
- A gradient between different hues runs long and gently between two neighboring colors, such as the primary and secondary colors
- Fill small shapes such as labels, header bands and round markers with single colors. A top-to-bottom lightness gradient on a small shape creates the impression of a button
- Keep the direction of gradients the same within the image

### Depth

- Design depth within three levels: background, content areas, and elements floating above them
- Express depth with overlapping shapes and broad, faint shadows. Keep the shadow color close to a dark step of the primary color
- On a dark background, create depth with the lightness difference that lifts content areas brighter than the background
- Keep the direction, distance and blur of shadows the same within the image so that one light source reads. Express differences in depth level with the strength of the shadow

### Light

- Place light behind the background and the hero element. Broadly spreading bright colors and light rays qualify
- Use light on dark backgrounds. On light backgrounds, pale color areas or shadows take the same role
- Choose the light color from a light step of the secondary or primary color
- Keep light where text sits at a strength that preserves the text contrast

### Three-dimensional objects

- Use three-dimensional rendering for hero objects (plinths, blocks, steps, building models and so on) and divide light and shade with single colors per face
- If the shading of the faces alone does not give a 3:1 contrast with the background or neighboring faces, draw lines in a dark step of the primary color along the outline and the face edges
- Keep shapes that hold information, such as labels, bands, arrows and panels, flat. Put the text attached to a three-dimensional object in a flat label beside it
- For three-dimensional objects drawn without data, show only the direction of increase or decrease in height and size, without scales or figures
- Use only one projection method in one image

## Shapes

- Use rounded square panels, pill labels, circles, hexagons, chevrons, thick arrows, brackets, dashed sections and so on
- Use the same shape for the same role, and keep corner radii and line widths to two steps each
- Use arrows where a real relationship exists, such as order, cause or transition, and use a thick arrow only for the one main direction
- Align elements to a grid and keep gaps equal within the same level. Leave margins on all four edges
- Size shapes that hold text to the text block, and unify the size of equal shapes in the same row to the longest text
- Center text inside shapes vertically. Center one-line labels horizontally and left-align multi-line text with bullets

## Text

- (Font) Use the document font of the request (default NanumGothic). Separate the hierarchy with weight steps. Check whether it is installed before rendering and install it by a method the execution environment allows if it is missing. If it cannot be installed, state so in the return report
- (Placed size basis) The text height at the placed size (pt) is text size (px) × placed width (mm) ÷ image width (px) × 72 ÷ 25.4, calculated with code. The smallest text in the image is at least the minimum text size of the request at the placed size
- Write text as flat single colors. Express emphasis with weight and color
- Divide sizes into about three levels of labels, body noun phrases and notes, and keep adjacent levels clearly distinct. When the minimum text size leaves only small size differences, add weight and text color to separate them
- Measure text width with the rendering tool to set shape sizes. Without a means to measure, estimate one Hangul character at the text size and Latin letters and digits at a little over half of that, and leave a margin
- Write wording as noun phrases in note style that use the terms of the request as they are. Keep the text of one box within three lines and break lines at word boundaries
- The caption and body hold the title and message sentence, and the source line of the document holds the sources of the content elements. Text in the image consists of labels, noun phrases and figures
- Express relations between words with particles, line breaks and shape divisions. Use connecting symbols such as the middle dot and slash only in the original spelling of official names

## Data expression

- Put figures inside charts, tables and noun phrases together with units, points in time and comparison targets. Enlarge a figure by at most one or two steps above the surrounding text
- Show change as a pair of the existing figure and the target figure, with an arrow or change mark for direction
- Draw the data shapes of charts flat and start the value axis at 0. Write data labels directly near the shapes
- Color only the one series to watch in the accent color and the other series in lightness steps of the primary color or neutrals
- Use only the values of the request for figures, and calculate derived figures such as multiples and rates of change with code

## Image materials

- Use only photos the request provides (images the user submitted, collected images and so on). The same applies to photos of real people and organization logos, and logos keep their ratio and colors
- Match the tone and brightness of the photos in one image, and lay a color veil under text on a photo to secure contrast
- Choose icons from one set with the same line width and fill method, in colors within the role colors. If the execution environment has no usable set, use number markers or simple shapes
- Use icons and backgrounds in combinations with ample contrast, such as a white icon on a dark role color circle

## Patterns to check

If a draft has any of the compositions below, redesign it.

- (Dated staging) Shadows and gloss applied at the same strength to every element, color schemes of four or more highly saturated primary colors, rainbow gradients, gradients, outlines and shadows on text, metal and glass bead textures, highlight bands at the top of shapes, thick bases under shapes, round markers with white borders, shadows in different directions, three-dimensional charts and exploded pie charts, starburst shapes
- (Repeated AI compositions) Compositions of same-size cards lined up without relationship marks, metric tiles pairing a big number with a short description, vertical color bands on one side of cards, decorative bands without text, ribbon markers, boxes dressed as code editor windows, purple to blue gradients, translucent glass panels, neon glow, emoji, generic images such as handshakes, light bulbs and globes, a large central circle ringed with generic nouns, centered symmetric layouts of every element
- (Logic defects) Panels placed side by side without relationship marks, panels with mixed classification criteria, text-heavy compositions whose information stays the same with all shapes removed

## Output

- Save a PNG file at the path and pixel size of the request
- When drawing in HTML, capture after the fonts finish loading. When drawing in SVG, set a viewBox, write text as text elements and prefix every id with the image number
- Save the drawing source (HTML, SVG, code) in the same folder as the PNG file under the same name so that it can be reused for revision requests

## Checks

- (Readability) Is there no overflowing, clipped or overlapping text, with line breaks at word boundaries
- (Readability) Is the smallest text at least the minimum text size of the request at the placed size
- (Readability) Do all text and graphic elements, including text on gradients and light, meet the contrast criteria
- (Readability) Are elements of the same level aligned with equal gaps, and is the specified font applied
- (Staging) In the squint check, is the hero element seen first, and does the image look like something other than a table or list
- (Staging) Do shadows and gradients read in one direction, with one method for each effect
- (Staging) Are the secondary and accent colors clear and vivid, with the accent color only at the set spots
- (Staging) Does the emphasized element stand out when viewed in black and white
- (Staging) Is there no composition among the patterns to check
- (Content) Are all objects, labels and figures of the content elements of the request present, with no facts or figures that are not in the request
- (Content) Is there no generic element caught by the swap check
- (Specification) Do the ratio and pixel size match the request
