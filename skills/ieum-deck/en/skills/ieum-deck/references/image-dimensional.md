# Dimensional Image Style

- Production standards read by the execution unit that makes images in the dimensional style
- (Style) A picture that shows depth and scale with wide color areas, overlapping shapes, soft shadows, gentle gradients, and 3D shapes. Colors follow a role palette of a primary, a secondary, and an accent color
- (Reading scope) Use the brief and this file for production. Leave the other image style file unread (a unit that mixes the standards of two styles gives the figures of one document different looks)
- (Priority) Colors, fonts, sizes, and forms set in the brief come before the defaults of this file
- (Principles for judgment) Judge a case this file does not cover by the principles below
    + One figure carries one message
    + The strength of an effect follows the order of importance of the information
    + Every element points to a specific subject that the brief covers
    + The reader's eye is the final standard. When a result that departs from this file reads more easily than one that keeps to it, choose the one that reads more easily

## Production Steps

1. (Check the brief) Check the message, content, insertion width, aspect ratio, minimum font size, font, colors, and save path. For an item the brief leaves out, apply the default of this file and state it in the reply
2. (Identify the relation) Choose the relation among the contents that support the message from the table in the Relations and Forms section
3. (Assign effects) Decide the color roles, the lead element, one gradient method, and one shadow method
4. (Design note) Before drawing, write the message, relation, lead element, and effect assignment in 3-5 lines (drawing without the note lets elements multiply on impulse)
5. (Draw) Choose a drawing means that the execution environment offers (writing an SVG document and converting it to PNG, a Python drawing library, and so on)
6. (Check the rendering) Render the result to a PNG file and view it directly. Check the items of the Review section and repeat fixing and viewing until no defect remains. For a figure with a large empty area or with content crowded into a narrow area, adjust the canvas height to the content and state the adjusted ratio in the reply (the ratio of the brief is a reference value set before the content was laid out). Keep the ratio for a figure whose ratio the brief marks as fixed
7. (Reply) Reply with the items that the brief sets. State an item you could not check as unchecked

- (Notes on SVG drawing) Write text with text elements and keep the file self-contained with no reference to external images or web fonts. Converters differ in their support for shadows and gradients, so check the result in the converted PNG file
- (Drawing source) Save the drawing code or the SVG document in the same folder as the PNG file (it is reused for a revision request)

## Relations and Forms

| Relation | Cue | Form |
|---|---|---|
| Transition | existing and future, reorganization | two panels side by side with a thick arrow. Make the future side wider and darker |
| Opposition | competition, two-way comparison | symmetric panels with an opposition marker in the middle. Give the two sides different colors |
| Stages | order, procedure, maturity | a chevron band or steps. Give the current or final stage the accent color |
| Parallel | equal tasks, fields | panels or circles side by side. Attach a marker to each item |
| System | hierarchy of vision, goals, strategies, and tasks | layers stacked top to bottom. Put row labels on the left |
| Convergence | several factors leading to one conclusion | items side by side, a downward marker, a conclusion box |
| Center and surroundings | one subject and its components | a center circle and surrounding elements. Write a specific name on each surrounding element |
| Matrix | crossing of two criteria | grid with row labels and column heads |
| Schedule | yearly rollout, staged implementation | span bars on a time scale |
| Implementation structure | roles among organizations | organization chart. Put the lead organization at the top |
| Quantity comparison | size, trend, composition | chart (Values and Charts section) |

- Set one main structure per figure. Use up to one or two supporting structures inside panels
- Place a shape that shows the relation (an arrow, an opposition marker, a plus sign, and so on) between panels (panels set side by side without a relation mark are no more than a list)
- Use the center and surroundings structure for content whose surrounding elements are specific subjects of the brief

## Color

| Role | Where | How to choose |
|---|---|---|
| Primary | panel labels, main shapes, base series of charts | the base color of the brief |
| Secondary | a second category, the other side of an opposition | a bright, clear color of a hue next to the primary |
| Accent | final stage, changed value, focus series of a chart | the accent color of the brief. Without one, a warm color that clearly contrasts with the primary |
| Achromatic | text, lines, panel backgrounds, comparison series | white, gray steps, dark gray |

- (Default palette) When the brief has no base color, use a dark navy family for the primary, a teal or sky blue family for the secondary, and a vermilion close to orange for the accent
- (Achromatic theme) When the base color is achromatic, use gray steps as the primary and limit chromatic color to one accent color
- (Free palette) When the brief sets a palette of several colors, assign the palette to the roles and keep the standards below
- (Lightness steps) Prepare a dark step, a vivid middle step, and a pale step for each role color. Calculate the steps with code by keeping the saturation and changing the lightness. Keep chromatic colors clear and vivid
- (Order of color areas) Give a color area more contrast against the background as its importance rises. Fill the lead element darkest, the panel labels next, and the panel backgrounds pale
- (Partition) Make panels stand apart from the background at a glance (a background one step darker, a border, a header band, a soft shadow, and so on)
- (Color bands) Use a color band where it holds text such as a label or a conclusion phrase
- (Accent) Use the accent color at one or two spots per figure
- (Categories) Match colors and categories one to one. Code four or more categories with the lightness steps of the primary
- (Contrast) Give normal text 4.5:1 or more against its background, and give large text and elements that carry meaning without text (arrows, lines, chart shapes, and so on) 3:1 or more. Print and projection lower contrast, so aim at about 7:1 for body text
- (Text color assignment) Decide vivid colors first and meet the contrast standard through the choice of text color. For each color area, assign white or dark text, whichever contrasts more
- (Text on a gradient) Calculate at the point of lowest contrast in the span where the text sits
- Calculate contrast ratios by running the relative luminance formula of the Web Content Accessibility Guidelines (WCAG) in code

## Effects

- (Lead element) Name the one element that carries the message directly as the lead (a center circle, a transition arrow, the final stage, a conclusion box, and so on). Give the lead element the largest area, the strongest contrast, and the clearest depth, and build the other elements as calm solid areas
- (Richness) Use two or three kinds of shapes of different character together (rectangular panels, circles, chevrons, arrows, and so on). Let chromatic areas take a clear share of the figure. When the draft looks like a table or a list, enlarge the size and contrast of the color areas and the weight of the lead element before adding elements
- (Effect methods) Apply one gradient method and one shadow method repeatedly to every figure of one brief (more methods make the figures look like pieces made by different people)
- (Gradients) Fill areas with solid colors by default. Use a gradient on wide, long areas such as the lead band or an arrow that shows direction. Let the color change slowly and gently between two neighboring colors and keep one direction. Fill small shapes such as labels and round markers with a solid color (a top-to-bottom lightness gradient on a small shape gives the look of an old button)
- (Depth) Design depth within three levels: the background, the content areas, and the elements floating above them. Express depth with overlapping shapes and wide, soft shadows. Set the shadow color close to a dark step of the primary and keep one direction and distance. Apply the same shadow to elements on the same depth level
- (3D shapes) Use 3D for the object that takes the lead (a base, blocks, steps, and so on). Shade each face with a solid color and keep one projection method. Keep the labels, bands, arrows, and panels that carry information flat. Put the text that belongs to a 3D shape in a flat label next to the shape
- (Quantity misreading of 3D) The height and size of a 3D shape drawn without data can be read as a quantity, so show only the direction of increase or decrease, without scales or values
- (Text) Write text in solid flat color (build without effects on text such as gradients, outlines, and shadows)

## Form

- Build the figure from rounded rectangular panels, pill-shaped labels, circles, hexagons, chevrons, thick arrows, dotted partitions, and so on
- Apply the same form, color, and effect to elements with the same role (a reader takes a different form as a different role)
- Keep corner radii and line weights within two steps each
- Use arrows where a real relation exists, such as order, cause, or transition. Use the thick arrow for the one main direction of the figure and thin arrows for supporting relations
- Align elements to a grid and unify the gaps between elements on the same level (alignment is the largest difference between a rich figure and a cluttered one)
- Size a shape that holds text to its block of text. Unify equal shapes on the same row to the size of the shape that holds the longest text
- Attach simple shape markers to equal items. Use number markers for items that have an order and for items that the brief writes with numbers (a number reads as an order). Use icons when one set with the same line weight and fill method is available in the execution environment (build without emoji)
- Use the background color of the brief or a transparent background. Without one, apply white. Keep the same edge margin on all four sides
- When one brief holds several figures, unify the color roles, effect methods, and font, and derive each main structure from the relation of its content

## Text

- (Font) Use the font of the brief. Write labels in bold and the other text in regular weight. Check that the font is installed before drawing and check that it is applied in the rendering. If the font is missing, draw with a Korean gothic font present in the execution environment and name the font used in the reply
- (Size conversion) Set font sizes as they appear once the image is inserted in the document. The formula is `canvas font size (px) = inserted font size (pt) × canvas width (px) ÷ insertion width (pt)`. The insertion width in points is `insertion width (mm) ÷ 25.4 × 72`. Calculate the conversion with code
- (Size steps) Keep every text at or above the minimum font size of the brief. Use two or three steps such as panel labels, body noun phrases, and notes, and make the difference between steps visible at a glance
- (Text width) Measure text width with the rendering means. Without one, estimate a Hangul character at 1.0 times the font size and a Latin letter or digit at about 0.6 times, and add some spare width
- (Line breaks) Break lines at word boundaries where the meaning holds together. Break the lines yourself in a drawing means that has no automatic wrapping
- (Alignment) Center text vertically inside a shape. Center a one-line label horizontally, and split text of several lines into items aligned left
- (Wording) Write the text in the figure as noun phrases. Use the terms, values, and units exactly as the brief writes them. Include the names of the subjects, regions, technologies, and so on that the brief covers
- (Facts and values) Build the facts and values of the figure from the content of the brief. Calculate derived values such as sums, ratios, and rates of change with code
- (Elements outside the figure) The caption and body text of the document carry the title, caption, source, and side notes, so place only the elements that support the message in the figure

## Values and Charts

- Place values inside charts, tables, and noun phrases, and write the unit and the comparison target (previous year, target, total, and so on) with them
- Emphasize a value with color and weight and enlarge it by up to one or two steps over the surrounding text (a composition that makes a lone number the lead of the figure, or a row of large-number tiles, plays up the number without its grounds)
- Show a change as a pair of the existing value and the target value with a direction marker
- Keep the data shapes of a chart flat. Apply the same effects to the panel around a chart as to the other panels
- Write values in labels next to the data shapes (use direct labels in place of a legend)
- Fill the one series to notice with the accent color and the other series with lightness steps of the primary or with achromatic colors
- Start the value axis of a bar chart at 0. Write the unit in the axis label. Sort categories without a time order by value

## Compositions to Redesign

- Redesign the draft when one of the compositions below appears
- (Dated effects) Shadows and gloss of the same strength on every element, a palette that mixes four or more high-saturation primary colors, gradients, outlines, and shadows on text, metal and glass-bead textures, a highlight band on the top of a shape and a thick slab under it, round markers with a white border, 3D bar charts and 3D pie charts, shadows in different directions
- (Compositions that recur in automatically generated pictures) Same-size cards listed with no relation mark, a row of large-number tiles, a vertical color band on the edge of a box, a horizontal color band without text, a ribbon-shaped marker, a gradient running from purple to blue, translucent glass panels, neon glow, emoji, generic pictures such as a handshake, a light bulb, or a globe, a large center circle ringed by generic nouns
- (Logic defects) Panels set side by side with no relation mark, a panel set that mixes classification criteria, a text-heavy composition whose information survives with every shape removed

## Review

### Legibility

- Does any text overflow or get clipped outside its shape
- Do lines break at word boundaries
- Does any overlap of elements hide text
- Is every text at or above the minimum font size of the brief at the inserted size
- Does the contrast of every text, including text on a gradient, and of every graphic element meet the standards
- Are the alignment and gaps of elements on the same level consistent
- Are the set font and the set colors applied

### Effects

- (Blur check) When the figure is shrunk or blurred, is the lead element seen first
- (Era check) When one shape is taken out on its own, does any shape look like a button of an old operating system
- (Removal check) Does any decoration remain whose removal leaves the message and the impression unchanged
- (Swap check) Does any generic element remain that would still hold if moved to another document with only the document name changed
- Do the shadows and gradients read as one direction
- Is the accent color used only at the chosen spots
- Is the figure free of the compositions to redesign

### Content

- Do the terms, values, and units of the figure match the brief
- Does the figure carry one message
- For a figure you could not view for lack of a rendering means, did you check it by calculating coordinates and text widths and state it as unchecked in the reply
