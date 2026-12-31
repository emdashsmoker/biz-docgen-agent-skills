# Flat Image Style

- Production standards read by the execution unit that makes images in the flat style
- (Style) A flat picture built from solid fills and simple geometric shapes. Colors are the lightness steps of one hue family plus one accent spot
- (Reading scope) Use the brief and this file for production. Leave the other image style file unread (a unit that mixes the standards of two styles gives the figures of one document different looks)
- (Priority) Colors, fonts, sizes, and forms set in the brief come before the defaults of this file

## Production Steps

1. (Check the brief) Check the message, content, insertion width, aspect ratio, minimum font size, font, colors, and save path. For an item the brief leaves out, apply the default of this file and state it in the reply
2. (Identify the relation) Choose the one relation that the message claims from the table in the Relations and Forms section
3. (Design note) Before drawing, write the message, relation, form, and accent target in 3-5 lines (a form drawn without the note converges on common habitual forms)
4. (Draw) Choose a drawing means that the execution environment offers (writing an SVG document and converting it to PNG, a Python drawing library, and so on)
5. (Check the rendering) Render the result to a PNG file and view it directly. Check the items of the Review section and repeat fixing and viewing until no defect remains. For a figure with a large empty area or with content crowded into a narrow area, adjust the canvas height to the content and state the adjusted ratio in the reply (the ratio of the brief is a reference value set before the content was laid out). Keep the ratio for a figure whose ratio the brief marks as fixed
6. (Reply) Reply with the items that the brief sets. State an item you could not check as unchecked

- (Notes on SVG drawing) Write text with text elements and keep the file self-contained with no reference to external images or web fonts. Converters support different attributes, so check the result in the converted PNG file
- (Drawing source) Save the drawing code or the SVG document in the same folder as the PNG file (it is reused for a revision request)

## Relations and Forms

| Family | Relation | Cue | Form |
|---|---|---|---|
| Quantity | Composition | share, ratio, makeup | stacked bar, pie chart (6 slices or fewer) |
| Quantity | Item comparison | rank, gap, size | horizontal bar |
| Quantity | Time series | trend, change, growth | vertical bar (12 points or fewer), line |
| Quantity | Distribution and correlation | interval, frequency, correlation | histogram, scatter plot |
| Structure | Sequence | procedure, stage | chevrons aligned left to right |
| Structure | Hierarchy | upper, lower, breakdown | top-down tree, indented blocks |
| Structure | Containment | membership, scope, boundary | nested rectangles |
| Structure | Connection | dependency, linkage | nodes and straight lines |
| Structure | Correspondence | linkage, contrast | two columns with matching lines |
| Structure | Cycle | repetition, feedback | closed path with direction marks |
| Structure | Crossing | combination of two criteria | grid with row labels and column heads |
| State | Transition | improvement, target | two panels on the same scale |
| State | Gap | difference, shortfall | baseline and difference bars |

- Decide the relation first and then adjust the form. For content with more than three kinds of relations, propose splitting the figure in the reply
- Express quantities by position and length. Add a value label to a value expressed by area
- Express an abstract concept by turning its structure into geometric relations (nested boundaries for containment, symmetric placement for opposition, one cut line and the state difference on both sides for a threshold, a gap for a break, and so on)
- Check that the structure still reads with every label covered

## Color

| Use | Default | Where |
|---|---|---|
| Background | white or transparent | whole figure |
| Text | #1A1A1A | labels, values |
| Secondary text and lines | #595959 | units, axis lines, connectors |
| Lightness steps | #2C466D, #4369A3, #6B8EC2, #9AB2D6 | data shapes, category coding (dark to light) |
| Area tints | #C9D6E9, #EDF1F8 | region shading, shape backgrounds |
| Accent | #C0392B | the one element that must be seen first |

- (Theme color) When the brief sets a base color, calculate four lightness steps and two area tints that keep its hue with code and replace those rows of the table. Build gray steps for an achromatic base color
- (Accent color) Use the accent color that the brief sets. Without one, choose one color whose hue clearly differs from the base color
- (Free palette) When the brief sets a palette of several colors, apply the palette and keep the standards below
- Use chromatic colors for data and the accent, and build the other elements with achromatic colors
- Match colors and categories one to one. When the categories outnumber the lightness steps, add hatching (diagonal lines, vertical lines, dots, and so on) and label the meaning of each pattern directly on the element
- Use the accent color at one spot per figure. Fill the accent target with the accent color in place of its category color
- Give data shapes a contrast of 3:1 or more against the background. Add an outline one step darker to a pale shape that falls short
- For text inside a shape, choose the dark text color or white, whichever contrasts more with the fill
- Calculate contrast ratios by running the relative luminance formula of the Web Content Accessibility Guidelines (WCAG) in code

## Text

- (Font) Use the font of the brief in bold. Check that the font is installed before drawing and check that it is applied in the rendering. If the font is missing, draw with a Korean gothic font present in the execution environment and name the font used in the reply
- (Size conversion) Set font sizes as they appear once the image is inserted in the document. The formula is `canvas font size (px) = inserted font size (pt) × canvas width (px) ÷ insertion width (pt)`. The insertion width in points is `insertion width (mm) ÷ 25.4 × 72`. Calculate the conversion with code
- (Size steps) Keep every text at or above the minimum font size of the brief. Use two or three steps such as plain labels, element titles, and key values, and make the difference between steps visible at a glance
- (Text width) Fit shapes to the width of their text. Measure text width with the rendering means. Without one, estimate a Hangul character at 1.0 times the font size and a Latin letter or digit at about 0.6 times, and add some spare width
- (Line breaks) Break lines at word boundaries. Break the lines yourself in a drawing means that has no automatic wrapping
- (Alignment) Center text vertically inside a shape. Split text of two or more lines into items
- (Wording) Write the text in the figure as noun phrases. Use the terms, values, and units exactly as the brief writes them
- (Facts and values) Build the facts and values of the figure from the content of the brief. Calculate derived values such as sums, ratios, and rates of change with code
- (Elements outside the figure) The caption and body text of the document carry the title, caption, source, and side notes, so place only the elements that support the message in the figure

## Form

- Build the figure from simple geometric shapes such as rectangles, circles, and straight lines, and from chevrons
- Express stages and order with chevrons (the chevron shape shows the direction, so arrows are not needed)
- Express relations with straight or orthogonal connectors. Use arrows where a direction must be conveyed and keep one arrowhead shape and size
- Fill areas with solid flat colors (build without effects such as shadows, gradients, 3D effects, and translucent glass effects)
- Use square corners by default and use rounded corners with a minimal radius only to tell element kinds apart
- Express the content with the placement of shapes and with text (build without icons, emoji, clip art, pictures that borrow the look of unrelated objects, and so on)
- Keep line weights within three steps: hairline, base outline, and accent outline

## Layout

- Apply the pixel width that the brief sets to the canvas. Start from the aspect ratio of the brief (the Check the rendering step gives the adjustment rule)
- Keep the same edge margin on all four sides
- Align elements to a grid and unify the sizes and gaps of elements on the same level. Pick gaps from a few steps such as 8, 16, 24, and 40
- Match the visual hierarchy to the importance of the information. Give the most important element the largest area or the accent color
- Delete an element when the message survives without it
- When one brief holds several figures, unify the color and form standards and derive each structure from the relation of its content

## Charts

- Fill data with the base data color and the one target of the message with the accent color
- Write category names on the axis and values in labels next to the data shapes (use direct labels in place of a legend)
- Show the axis line on the left for horizontal bars, at the bottom for vertical bars, and on the left and bottom for lines and scatter plots. Keep grid lines to the minimum needed for reading
- Start the value axis of a bar chart at 0 (bar length is proportional to the value)
- Write the unit in the axis label (for example, sales (KRW 100 million))
- Sort categories without a time order by value and put the "other" item last
- Keep data shapes flat

## Compositions to Redesign

- The compositions below recur in automatically generated pictures. Redesign the draft when one appears
- (Band decoration) A vertical color band on the edge of a box, a horizontal color band without text, a short underline below a title, a ribbon-shaped marker
- (Repeated grid) Mechanical repetition of cards with the same size and gap, a three-column repetition of icon, title, and description, a symmetric layout with every element centered
- (Effects) A gradient running from purple to blue, translucent glass effects, shadows on every box, 3D charts
- (Decorative backgrounds) Dot grids, contour patterns, watermarks
- (Content substitutes) A large center circle ringed by small circles of generic nouns, a text-heavy composition whose information survives with every shape removed, a box dressed up as a code editor window
- (Connectors) Curved arrows without a basis, dotted connectors without a direction

## Review

- Does any text overflow or get clipped outside its shape
- Do lines break at word boundaries
- Do any elements overlap
- Is every text at or above the minimum font size of the brief at the inserted size
- Does the contrast of text and data shapes meet the standards
- Are the alignment and gaps of elements on the same level consistent
- Do the terms, values, and units of the figure match the brief
- Does the figure carry one message and use the accent color at one spot
- Are the set font and the set colors applied
- Is the figure free of the compositions to redesign
- For a figure you could not view for lack of a rendering means, did you check it by calculating coordinates and text widths and state it as unchecked in the reply
