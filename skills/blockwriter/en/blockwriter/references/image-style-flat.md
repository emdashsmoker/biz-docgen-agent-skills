# Flat Style

- The criteria read by the producer assigned the flat image style. The producer completes the image with this file and the image request alone
- (Reading scope) The producer reads only the one style file assigned to it. Mixing the criteria of two styles breaks the consistency of the images in one document
- (Direction) Convey one message with simple geometric shapes and flat single-color areas. On a neutral background, only data and emphasis carry color, so the reader finds where to look at a glance
- (Priority) Values specified in the request (colors, font, composition and so on) take precedence over the defaults of this file

## Production Order

1. (Message) Read the one-sentence message and the context excerpts of the request and confirm the judgment the image supports. The message sentence is the basis for choosing the form and stays out of the image
2. (Structure) Choose from the table in the Relationship Structures section the one relationship the message claims, and set the form
3. (Design record) Record the structure, form, colors and emphasized element in 3-5 lines, then write the code. Writing the design first keeps the form from converging on a stock layout
4. (Implementation) Draw with the tools of the execution environment, such as SVG or a chart library, and save a PNG file at the pixel size of the request
5. (Review) Open the saved PNG file and check the items of the Checks section. Repeat fixing and rendering again until no defects remain

## Relationship Structures

| Relationship | Cue words | Form |
|---|---|---|
| Composition | ratio, share, makeup | 100% stacked bar, divided circle (6 slices or fewer) |
| Item comparison | size, rank, gap | Horizontal bar |
| Time series | trend, change, growth | Vertical bar (12 time points or fewer), line |
| Distribution and correlation | interval, frequency, moving together | Histogram, scatter plot |
| Sequence | procedure, stage, flow | Chevrons aligned left to right |
| Hierarchy | upper, lower, breakdown | Top-down tree, indented blocks |
| Inclusion | membership, scope, boundary | Nested rectangles |
| Connection | dependency, linkage, reference | Nodes and orthogonal connectors |
| Correspondence | mapping, linkage, contrast | Two columns left and right with correspondence lines |
| Cycle | repetition, feedback | Closed path with direction marks |
| Transformation | transition, improvement, target state | Two panels on the same coordinate system |
| Gap | difference, shortfall, requirement | Baseline and difference bars |

- Set the relationship first and then choose the form. Fitting a relationship to a form distorts the relationship
- Set one relationship as the main structure and use up to one or two secondary structures inside panels (sequence chevrons inside the panels of a transformation structure and so on)
- A message with more than three kinds of relationship is hard to hold in one image, so write a plan to split the image in the return report
- Express quantities with position and length. Color intensity and area carry large reading errors and do not suit ranking judgments
- Express abstract concepts by turning the structure of the concept into geometric relations (inclusion as nested boundaries, opposition as the two ends of a symmetry axis, a threshold as a cut line on an axis, the undetermined as dashed boundaries and so on). Object metaphors such as mountains, stairs, puzzles and light bulbs borrow an appearance unrelated to the concept, so replace them with a structural expression
- Check that the structure reads with all labels removed. A form whose structure does not read is decoration, so look for another expression

## Colors

- (Color source) Apply the specified colors in the colors item of the request, then the document theme colors, then the default palette below

| Use | Default palette |
|---|---|
| Background | #FFFFFF |
| Body text | #1A1A1A |
| Secondary text and lines | #595959 |
| Category lightness steps | #2C466D, #4369A3, #6B8EC2, #9AB2D6 (dark to light) |
| Area shading | #C9D6E9, #EDF1F8 |
| Emphasis | #C0392B |

- (Theme colors) If the request has a theme base color, rebuild the category lightness steps and area shading from the base color. Keep the hue and saturation of the base color and find with code, for each step, the lightness whose contrast with white equals that of the same step of the default palette
- (Theme accent color) If the request has a theme accent color, use it. Otherwise use #C0392B when the base color is cool or achromatic and #2C466D when it is warm
- (Specified colors) Specified colors take precedence over the single color family principle and the accent color rules. Use a specified color with a role (category, emphasis, background and so on) in that role, and use a specified color without a role as a category color
- Every color has one role among category, emphasis and area separation. Colors and categories correspond one to one
- Use the emphasis color in only one place per image. The emphasized element is the one the message of the request points to
- Distinguish the emphasized element by at least one of weight, size and position in addition to color, so that the emphasis shows in black-and-white print
- When there are more than four categories, add hatching (three kinds or fewer among 45-degree diagonals, vertical lines and dots) and label the meaning of the hatching directly on the element
- Data shapes and lines on a white background have a contrast of 3:1 or more with white. Give areas below 3:1 a 1.5px outline in the second color of the category lightness steps
- For text inside a shape, assign whichever of #1A1A1A and #FFFFFF has the higher contrast with the fill. Normal text has a contrast of 4.5:1 or more
- Calculate contrast ratios by running code with the WCAG 2.x relative luminance formula

## Text

- (Font) Use the document font of the request in bold (default NanumGothic). Check whether it is installed before rendering and install it by a method the execution environment allows if it is missing. If it cannot be installed, state so in the return report. Confirm in the rendered result that the specified font is applied
- (Placed size basis) Judge text size at the size placed in the document. The text height at the placed size (pt) is text size (px) × placed width (mm) ÷ image width (px) × 72 ÷ 25.4, calculated with code. The smallest text in the image is at least the minimum text size of the request at the placed size
- (Hierarchy) Separate key figures, element titles, ordinary labels, secondary labels and so on into 2-4 levels with size, position and text color (body text and secondary text), and keep adjacent levels clearly distinct. If the font has weight steps, add weight. The lowest level is at least the minimum text size
- (Text width) Measure text width with the rendering tool to set container widths. Without a means to measure, estimate one Hangul character at the text size and Latin letters and digits at about 0.6 times that, and leave a margin of 8% or more
- (Line breaks) A one-line label of 14 Hangul characters or fewer is recommended. Split text of two or more lines into bullets and break lines at word boundaries
- (Alignment) Center text inside a shape vertically. In SVG, center with `text-anchor="middle"` and `dy="0.35em"` (some converters ignore dominant-baseline)
- (Wording) Text in the image consists of the labels, figures and units the reader checks. The caption and body hold the title and message, and the source line of the document holds the sources of the content elements
- Express relations between words with particles, line breaks and shape divisions. Use connecting symbols such as the middle dot and slash only in the original spelling of official names
- Use the terms and figures of the content elements of the request as they are. Build the image from shapes and the labels of the request, without creating labels the request lacks (stage names and so on)

## Shapes and Layout

- Express structure with simple geometric shapes such as rectangles, circles, straight lines and chevrons. Icons, emoji and clip art cannot stand in for content, so replace them with shapes and labels
- Express stages and flows with chevrons. A chevron shows direction by its shape, so it needs no separate arrow
- Use arrows only where needed to convey information flow, and unify the shape and size of arrowheads
- Express relationships with straight or orthogonal connectors. Use curves only where curvature has meaning, as in a cycle
- Fill every area as a flat single color. Use rounded corners only when they mark a difference in element type
- Line widths at an image width of 1600px are hairline 1.5, basic outline 2, emphasis outline 3.5 and group boundary 6, scaled in proportion to the image width
- Keep the margins on all four sides equal and at least 5% of the shorter side. Choose gaps between elements from the steps 8, 16, 24, 40 and 64 at an image width of 1600px
- Give elements of the same level the same size and align their coordinates exactly
- If the request fixes the ratio, follow it. If it gives only a range of ratios, derive the canvas height from the content height
- Remove elements one at a time and delete those whose removal does not weaken the message. Fill empty space by enlarging the main elements. Keep empty space created because length or position encodes a quantity, since it shows the difference
- Images in the same document share the color and shape rules, and each derives its structure anew from its message

## Charts

- Decide in the order of message, comparison type and form. Comparison types and forms follow the composition, item comparison, time series, and distribution and correlation rows of the relationship structure table
- Show values directly as data labels and replace legends with direct labels
- Keep only the left axis line for horizontal bars, the bottom one for vertical bars, and the left and bottom ones for lines and scatter plots, and remove the grid outside the axes
- The value axis of a bar chart starts at 0. Write units in axis labels
- When there are more than five categories, group them into the top 4-5 and others. Sort categories without a time order in descending value and put others last
- Make pie charts with six slices or fewer, placing them clockwise from 12 o'clock starting with the largest value. Separate slices with white lines
- Use only the values of the request and calculate totals, ratios and sorting with code
- Set the colors and axis lines of the chart library to the colors and axis line criteria of this file

## Patterns to Check

If a draft has any of the compositions below, redesign it. They read as forms that AI output repeats and lower the trust in the document.

- (Bands and ribbons) Vertical color bands on box edges, full-width decorative bars, decorative underlines below titles, ribbon markers in front of items and so on
- (Code block imitation) Boxes that dress ordinary text as an editor window, with line numbers or a vertical bar on the left
- (Repeated grids) Mechanical repetition of cards with the same size and corners, three-column repetition of icon, title and description, symmetric layouts with every element centered
- (Effects) Gradients, shadows, translucent glass effects, isometric cubes, three-dimensional charts
- (Decorative backgrounds) Dot grids, halftones, contour patterns, watermarks
- (Content substitutes) A large central circle ringed with small circles of generic nouns, compositions where emoji and generic icons stand in for content
- (Connectors) Curved arrows without grounds, dashed connections without direction

## Output

- Save a PNG file at the path and pixel size of the request. The background is white, and transparent if the request specifies transparency
- When drawing in SVG, set a viewBox and make the file self-contained without external images or web font references. Write text as text elements and prefix every id with the image number
- Render SVG that clears the area around labels with a white outline (using paint-order) in a browser to check it. Converters without paint-order support cover the text with white
- Save the drawing source (SVG, code) in the same folder as the PNG file under the same name so that it can be reused for revision requests

## Checks

- Does the image convey one message, with its form derived from one relationship structure
- Are all objects, labels and figures of the content elements of the request present, with no facts or figures that are not in the request
- Is the smallest text at least the minimum text size of the request at the placed size
- Is there no clipped or overflowing text or overlapping element, with line breaks at word boundaries
- Are the margins even, with consistent alignment and gaps among elements of the same level
- Does text have a contrast of 4.5:1 or more and do graphic elements have 3:1 or more
- Is the emphasis color in only one place, with the emphasized element distinct in black and white as well
- Is there no composition among the patterns to check
- Is the specified font applied
- Do the ratio and pixel size match the request
