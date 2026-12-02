# Product and Design Contract

Complete one contract before broad or new UI. Keep relevant entries testable and update them with implementation and evidence. Use the brief as the baseline for a new project.

```markdown
## Product
- Target user / starting state / primary job / observable result:
- Domain objects and vocabulary:
- Primary CTA / secondary actions:
- Required decisions / actions to success / safe defaults:
- Use context / facts needed before acting or reading further:
- Failure or recovery when applicable:

## Reference
- Mode / primary archetype / optional secondary / surfaces:
- Adopted principles and product-fit rationale:
- Deliberate differences (minimum three for inspiration):
- Locked requirements and allowed changes:
- Reference trace: source / observed feature / principle / product fit / implementation location / rendered evidence / exclusions:

## Content
- Hierarchy / expected item count:
- User question answered by each section / comparison, sequence, grouping, or narrative relationship:
- Claim and data sources / units and periods / disclosed samples / unknown facts:
- Long-content and missing-data behavior:
- Localization and writing-direction needs:

## Preservation
- Required information / values / states / accessible names and their source:
- User actions / terminal outcomes / data and API contracts to preserve:
- Meaningful reading and focus order:
- Permitted presentation or content changes / justified DOM changes:
- Affected invariant -> before or brief baseline -> implementing region -> observed result and evidence / unresolved limitations:

## Exploration (only when applicable)
- Two-candidate comparison (default) / user-selected single direction / inapplicable reason:
- Representative region / shared content, data, actions, state, media, and desktop/mobile viewports:
- A and B hypotheses / source and captures with stage / observed tradeoffs, failures, and limitations:
- User selection, explicit delegation and rationale, or pending decision:

## Visual system
- Composition and focal point / role-specific density / familiar conventions retained:
- Product-specific visual signature and rationale:
- Typography / spacing / color roles:
- Korean and fallback font behavior / icon consistency / numeric alignment:
- Radius / elevation strategy:
- Image or media role and responsive crop:
- Motion intent / reduced-motion behavior:

## Engineering
- Framework / router / rendering model / styling system:
- Token source / reusable components:
- State ownership / data boundary:
- Observable action result / persistence scope / relevant non-happy-state triggers:
- Browser support / performance risks / verification plan:

## Anti-slop review (only when routed; update after observation)
- Visual sameness / product specificity / experience completeness: separate observations and coverage:
- Applicable dimensions reviewed / scoped inapplicability or missing evidence:
- Finding -> location/state/viewport -> evidence -> task impact -> response/change -> recheck or unresolved limitation:
```

Recovery is required only when an action can fail, be cancelled, be reversed, leave the user incomplete, or cross a meaningful network/transaction boundary. Do not add fake recovery to informational pages.

Choose layout with representative content. Record decision-relevant constraints and label unknown facts, preferences, assumptions, and untested behavior.

## Inspect before completing the contract

Before editing an existing project, inspect lockfiles, manifests and scripts, framework, router, rendering and build model, language and type checking, styling system, tokens, layouts and primitives, responsive conventions, breakpoints and container queries, state and data boundaries, localization and writing direction, media handling, lint/type-check/tests/browser tests/build, and CI. Keep confirmed facts separate from heuristic detections and assumptions.

When a reusable JSON inventory is useful, run `scripts/inspect_project.py <project-root>`. It reads metadata only, executes no project command, and separates facts from heuristic detections.

Do not replace the package manager, routing, or state management for visual convenience. Do not add a second styling system or UI library before proving the existing system cannot satisfy the task. Reuse components instead of renaming duplicates. Do not rewrite unrelated files, make absolute positioning the primary layout mechanism, or bury example data inside complex presentation logic.

For a new project, honor an explicit stack or choose the least complex stack that satisfies the request. Prefer semantic HTML and accessible primitives, separate example data from presentation, expose working dev/check/build paths, state mock boundaries honestly, and do not stop at a static mockup when working implementation was requested.

HTML or DOM identity alone does not prove preservation. Preserve required rendered information, accessible names, meaningful order, and action outcomes; justified semantic or responsive DOM changes are allowed. Never remove required information merely to improve composition.
