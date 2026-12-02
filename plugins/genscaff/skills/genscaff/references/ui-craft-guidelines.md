# UI Craft Guidelines

Use when visual direction is open. Start with the product contract and the project's existing components, tokens, layout primitives, icons, and states. Treat numeric examples as starting points for new systems.

## Art direction

- Derive a visual idea from what the user needs to inspect or decide. A field recorder page can use an actual waveform and physical controls to explain clipping. An operations queue can align time-to-deadline with the exception to make the next action clear. Use product-specific data, artifacts, language, or media so the subject and job are recognizable without the name, logo, or accent. Keep familiar controls when they already support the task.
- Give the task one focal point through position, size, contrast, and surrounding space. Put prerequisite facts where the user decides. Use a consistent alignment baseline within each group and keep related labels, values, and controls close. A focal point can be the out-of-stock size, the urgent row, or a price with its unit.
- Set a role for media. Use a product view, usage scene, process, or result when it explains the subject. Choose a crop that keeps the evidence or subject visible beside the corresponding copy at each size. Use stable dimensions or aspect ratios and meaningful alternate text for informative images. Include media fallbacks when relevant.
- Match the expressive choices to the product and audience. Use gradients, glass, blur, glow, elevation, and motion where they support hierarchy, state, depth, or an evidenced visual direction. Preserve explicit, locked, and established treatments. Inspect contrast and action visibility against the actual background.

## Recognizable item imagery

When the image helps someone choose between items, use the distinguishing detail in the supplied description or approved media. For a work, compose around its subject, silhouette or signature scene. For a material, show the direction and scale of the grain, the edge or the way light breaks on the surface. Compare similar materials at a consistent scale and lighting. Shared art direction can hold the set together while each item has its own image. Give the identifying feature enough area and contrast to survive the smallest crop. Carry that crop into a saved choice when it helps the user recognize it again. [Posters and material swatches at display size](../assets/calibration/item-thumbnails.webp)

Where the medium matters, check the subject and the surface separately. Find a patch in the rendered thumbnail where a viewer can point to a cut, a crossing thread or an indentation. Leave space around the diagnostic marks so they stay distinct from outlines and reflections. Show a complete weave repeat or the open center of a loop when that feature identifies the fabric. Compare the two closest alternatives at their displayed size. If a mark disappears, tighten the crop or simplify nearby detail. Use a photo or a clearly identified illustration appropriate to the evidence.

For a mobile edit, capture the existing list at the same width, scroll position and data before adding the art. Use the available row height beside the facts for a readable crop. Keep the unit price, availability and full selection control in reach for the same rows. If art pushes the controls down, reframe it within the row and use the detail view for enlargement. Preserve legible type, full labels and usable targets. Reserve image dimensions so loading or failure leaves the choices stable.

Verify at the displayed size. Cover titles, captions and lettering inside the art in a review copy, shuffle the visible crops, and try matching them to their descriptions using the pictured cues. Rework ambiguous pairs. Restore the labels for the actual UI, check the bottoms of the prices and selection buttons against the original mobile capture, then activate a choice. For a new list, use the first decision-bearing layout as the placement reference.

## Layout and density

- Align comparable facts, order sequential steps, and pair status with actions in operational views. Use cards for independently useful items. Give each section a clear reason to exist and place secondary detail where it helps the user. Keep required facts and actions available at the density the task demands.
- Choose width by role. Text needs a readable measure, data may need the full work area, and media can run wide. Use space between groups to signal a larger separation than space within them. A centered `1200-1440px` region and side padding near `16-20px` on mobile or `24-32px` on desktop are possible starting points. Use consistent grid or flex gaps for repeated items.
- Recompose at narrow widths around the task. Preserve useful visual, reading, and focus order, recognizable media, and access to decisions and actions. Let variable text grow and check overflow with actual localized copy and long values. Fit action groups to labels, available width, and hit area.

## Tokens and color

- Reuse existing scales, including spacing, type, borders, radius, and elevation. Apply justified optical or content-driven adjustments. Where spacing tokens are absent, `4 / 8 / 12 / 16 / 24 / 32 / 48 / 64` can establish rhythm.
- Use the shared token layer for backgrounds, surfaces, text, borders, accent and its foreground, interactive states, and semantic status. Establish a minimal role-based layer if needed. Use the project's accent conventions or derive an accent from the task. Keep variants replaceable together and recheck contrast after changes.
- Tokenize edges and depth according to affordance, focus, selection, layering, or an established expressive role. Equivalent controls share geometry. Keep stronger row treatments for meaningful states such as selection, drag, focus, or expansion. Prefer spacing, alignment, or surface contrast where a border or nested container adds no boundary.
- Meet applicable WCAG AA contrast, normally 4.5:1 for text and 3:1 for qualifying large text. Meaningful controls and non-text indicators have their own applicable 3:1 requirements and exceptions. Pair state color with text, an icon, or shape, and keep semantic meanings consistent with the product and locale.

## Typography and copy

- Use a small role-based type system with meaningful weights and enough language coverage. The interface scale `12 / 14 / 16 / 18 / 20 / 24 / 32` and starting line heights of `1.5-1.6` for body and `1.2-1.3` for headings can guide a new system. Size display and reading text for their actual context.
- Check secondary text legibility at intended sizes and zoom. Choose line measure by script; 65–75 characters can guide Latin long-form text. Inspect glyphs, baseline, apparent weight, wrapping, and clipping with loaded and fallback fonts in Korean, Latin, numerals, and relevant symbols. Use tabular numerals for aligned quantitative values where supported.
- Keep sentences single-purpose and give new topics a rendered block or intentional break. Preserve natural Korean phrase wraps, safely wrap long identifiers and numbers, and accommodate bidirectional content. Use labels, badges, and headings for orientation, status, category, navigation, or established brand expression. Remove repeated explanations.

## Controls and motion

- Use semantic controls and visible input labels. Show the next useful action beside its prerequisites, give it a label that predicts the result, and distinguish destructive intent. Provide immediate feedback, the observable result, and relevant recovery. Use honest disabled states and disclose prototype boundaries where they matter.
- Reuse feedback states with visible keyboard focus, hover on hover-capable devices, and equivalent tap and keyboard activation. Use actual pointer capabilities, including hybrid input. Choose color, underline, border, or internal motion by role while preserving layout, hit areas, and accessible names. Use the project icon family and inspect optical alignment, weight, and meaning. `16 / 20 / 24` icon sizes and touch targets around `44x44px` are starting points. Verify applicable target-size and spacing requirements.
- Keep menus and revealed content available by keyboard and tap. Allow the pointer to cross into hover panels, cover applicable submenu, back, and close paths, and return focus. Test keyboard reachability and logical focus order with semantic landmarks and headings.
- Separate immediate feedback from explanatory motion. Match timing to purpose; `150-300ms` can suit a short transition. Prefer transform and opacity when practical. Keep navigation, reading, and scrolling usable during transitions and provide a complete static path with `prefers-reduced-motion`. Preserve a stable accessible control name and hide decorative duplicate labels from assistive technology.

## State design

- Model actual states and async boundaries. Choose feedback for the latency and operation, keep useful context, and reserve space where content arrives. Distinguish initial absence, zero matches, unavailable data, and retrieval failure when relevant.
- Explain errors in the user's language and provide relevant recovery. Retain input and filters through validation, retry, and navigation where promised. Verify real results and the stated persistence boundary.
- Test relevant loading, empty, error, unavailable, disabled, success, and long-content states. Include zero, one, and many items where applicable. Check meaningful reading order, clipping, action outcome, and task continuity on desktop and mobile.
