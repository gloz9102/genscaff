---
name: genscaff
description: "Build, modernize, or review production browser frontends in new or existing web projects. Use when Codex must inspect the current stack and design system, translate product requirements or visual references into an original responsive UI, implement complete user flows and relevant UI states, and verify rendering, interaction, keyboard and focus behavior, accessibility, and runtime integrity. Use Quick for narrow changes and Standard for broad work; delegate exhaustive release auditing to genscaff-release-audit."
---

# Genscaff

Run only when the user explicitly invokes `$genscaff` or `$genscaff quick`.

The retired `$genscaff strict` invocation is unsupported in v2.1. Explain its retirement and direct the user to `$genscaff-release-audit`; do not automatically start Standard or Strict work for that invocation.

Create and modernize browser frontends, preserve user and project intent, and make evidence-bounded verification claims. Do not impose a house style or claim originality, authorship, legal clearance, full WCAG conformance, or representative-user success.

## Priority

Apply rules in this order:

1. Explicit user requirements and explicitly locked reference details
2. Existing product behavior, content model, and design system
3. Accessibility, functional honesty, and runtime integrity
4. Selected experience archetype and surface type
5. Genscaff craft and anti-slop heuristics

Record conflicts, repository facts, and assumptions. A lower rule never silently replaces a higher one.

## Profiles

- **Quick:** copy, one component, or local styling with a narrow affected path. Inspect affected code and conventions; preserve required information, accessible names, and action outcomes; apply the anti-slop requirements below to that path and verify changed behavior and one representative viewport when rendering changed. Record requested changes and unverified risks. No broad contract, alternative designs, JSON, Lighthouse, independent review, or command replay. A small diff alone does not establish suitability. Read `references/loading-ux.md` for an affected user-visible async boundary and report its boundary record; read `references/anti-slop.md` for an explicit slop complaint, keeping its review local.
- **Standard:** default for ordinary generation, redesign, routes, or multi-component work. Follow the workflow below. JSON is needed only when requested or required by a loaded validator/workflow.
- **Strict:** never escalate automatically. An explicit Strict or release-critical request delegates to `$genscaff-release-audit`. Missing audit skill, runtime, or reviewer makes Strict incomplete; continue safe implementation and separately bounded Standard checks where possible.

## Standard workflow

1. Inspect project facts without executing project code. Read the contract's inspection guidance before editing broad or new UI.
2. Record `project_mode`, `reference_mode`, archetype, surfaces, and change scope using `references/task-type-craft-router.md`. Select only the directly applicable references below.
3. Complete `references/visual-target-template.md` once and update it with evidence as work proceeds. When routed, apply `references/anti-slop.md` before composition or copy decisions.
4. For new surfaces or major redesigns with open direction, use `references/design-exploration.md` before drafting candidates. Compare two representative directions under shared conditions when routed. The user chooses before expansion unless they delegate selection or request one direction.
5. Preserve architecture and implement the selected direction, primary flow, and relevant states using routed craft guidance. For interactive work, apply `references/product-specificity-and-action-gate.md` while wiring controls.
6. Inspect the selected product's first render for product flow and routed anti-slop dimensions. Record concrete findings before edits, batch aesthetic corrections, and recheck desktop and mobile once. Correct and re-verify affected content, functionality, accessibility, and runtime defects whenever found.
7. Use `references/verification-baseline.md` to verify desktop and mobile rendering, primary flow, critical keyboard path, visible unobscured focus, relevant states, console, and overflow/clipping. Update the existing contract with preservation and reference evidence. Report the highest evidenced status up to `VERIFIED_STANDARD_BASELINE` and any unresolved findings.

## Anti-slop requirements for every profile

Apply these requirements within the authorized change scope, including Quick.

- Derive structure and emphasis from the user's job, domain objects, decisions, and observable result. Give each section one message or decision. Align comparisons and order steps. Use familiar patterns where they fit and allow dense layouts when the task needs them. Use whitespace to group information and allow scrolling or disclosure for secondary detail.
- Write concrete, truthful copy and place prerequisites where the user needs them. Use real or labeled sample data. Claims, metrics, charts, testimonials, and trust marks need traceable support. Use imagery to show the product, its use, a process, or a result. Disclose concept imagery and follow the applicable reference and asset permissions.
- Verify the represented action through its actual result and relevant recovery. Disclose prototype limits at the point of use. Design for relevant non-happy states and realistic content extremes. Keep informational surfaces free of invented failure, recovery, and disabled controls (`FABRICATED_FRICTION`).
- Match type, spacing, geometry, color, icons, media, and motion to their roles, the product, and its audience. Prefer established values. Recompose mobile around the task and keep visual, reading, and focus order coherent. Verify meaningful crops, responsive text, contrast, keyboard controls, and announcements.
- Correct each observable failure. Record the location, observation, task impact, correction, and recheck. A style exception cannot waive a functional or accessibility defect. Base claims on evidence about the specific behavior or presentation observed.

## UI defaults for every profile

- Start a new rendered block when text changes topic. Let phrases wrap naturally and handle long values. Check Korean line breaks and loaded and fallback fonts in the affected layout.
- Give direct-action controls hover feedback where supported, immediate activation feedback for each supported input, and visible keyboard focus. Choose feedback that preserves layout, hit areas, and accessible names. Fit actions to labels, space, and target size. Base touch and hover behavior on input capabilities.
- Keep interactions usable during media and motion, with a static or reduced-motion path. Revealed content needs click and keyboard access, applicable submenu and back or close paths, and focus return. Reuse established states. If feedback remains unclear from the action and conventions, ask about that control while independent work continues.
- Choose an accent from the existing system or product context. Keep the accent, foreground, and interaction variants in shared tokens and recheck contrast when they change.

## Korean production copy

For user-facing Korean sentences, default to professional 존댓말 (`-합니다` / `-습니다`); never ship 반말 or 음슴체 endings unless explicitly requested or established by the product. Use natural noun/stem labels for headings, buttons, tables, and statuses. This is a release requirement: inspect source and rendered desktop/mobile copy, fix violations, and record evidenced exceptions. The assistant's conversational tone does not determine product copy.

## Reference routing

Read only the references that apply. In Quick, keep loading, imagery, typography, and explicitly requested slop reviews local to the edited surface.

| Condition | Read directly |
| --- | --- |
| External image or named-site reference | `references/reference-intent.md` |
| New or broad UI | `references/visual-target-template.md` |
| New surface or major redesign with open visual direction; user may choose a single direction | `references/design-exploration.md` |
| Standard task classification or legacy page type | `references/task-type-craft-router.md` |
| Product or interactive flow | `references/product-specificity-and-action-gate.md` |
| Visual direction is open | `references/ui-craft-guidelines.md` |
| Choosing type for a new Korean UI, or changing Hangul typography, mixed-script alignment, or font fallback in an existing component | [Korean web typography](references/korean-web-typography.md) |
| People choose a work or material by its poster, cover, or swatch, including a local thumbnail edit | [Recognizable item imagery](references/ui-craft-guidelines.md#recognizable-item-imagery) |
| New landing/page/surface, major redesign, aesthetic inspiration conversion, or user-reported generic/bland/AI-looking/template-like/slop output: read before layout/copy decisions, then reuse at render and flow review | `references/anti-slop.md` |
| Product editorial | `references/craft-product-editorial.md` |
| Marketplace discovery | `references/craft-marketplace-discovery.md` |
| Media discovery | `references/craft-media-discovery.md` |
| Workflow application | `references/craft-workflow-application.md` |
| Content editorial | `references/craft-content-editorial.md` |
| Transaction | `references/craft-transaction.md` |
| Broad responsive or state work | `references/responsive-state-matrix.md` |
| Async user-visible boundary | `references/loading-ux.md` |
| Standard verification | `references/verification-baseline.md` |
| Standard JSON report requested | `references/quality-report-schema.md` |
| Strict requested | delegate to `$genscaff-release-audit` |

Do not load `references/anti-slop.md` by default for a small bug fix, accessibility-only change, RTL/i18n-only change, single-component logic change, or Strict release audit. The always-loaded requirements still apply to the affected scope; an explicit slop complaint loads the reference without widening that scope.

Do not make one reference require a chain of other references.

## Reports and verification

Use the status definitions and evidence requirements in `references/verification-baseline.md`. Keep result, method, coverage, evidence, issues, and limitations distinct; browser, keyboard, automation, assistive-technology, and representative-user validation are not interchangeable.

Report visual sameness, product specificity, and experience completeness separately when the anti-slop review is routed. Record supported style exceptions and unresolved defects independently. Neither a valid report nor a technical verification status proves the absence of slop; do not report the requested remediation complete while an in-scope finding remains unresolved.

Before creating any Standard JSON report, including one required by another loaded workflow, read `references/quality-report-schema.md`. Initialize and validate with the current `scripts/quality_gate.py`; do not copy an older report shape. The current schema takes precedence over historical shapes. Keep visual findings in existing issues/limitations, not clean booleans.

## Execution safety

Read-only inspection does not require project-command approval. Before running project code, inspect the exact command and referenced script. An explicit request to modify and test the current workspace may authorize relevant non-destructive lint, type-check, test, and build commands; it does not authorize dependency installation, deployment, migration, credential use, network access, or destructive cleanup.

Keep repository command approval, dependency installation, active browser, network, and destructive-operation permissions separate. Validator-owned command replay still requires its explicit flag. Preserve executable allowlists, shell-metacharacter rejection, root boundaries, path-traversal rejection, and timeouts. Do not actively audit an untrusted page with credentials or secrets present. An approval flag is an operator assertion, not cryptographic proof.

## Runtime degradation

Inspect the bundled manifest for exact Skill runtime versions and preserve target-project runtime declarations. Do not upgrade a target project for Genscaff.

- Missing browser runtime blocks browser evidence, not safe source implementation.
- Missing Lighthouse blocks its performance audit only.
- Missing optional report tooling blocks only that report.
- Missing target dependencies may block runtime validation but not safe edits.
- Missing Strict-only runtime or reviewer makes Strict incomplete.
- Stop the whole task only when continuing is unsafe or the deliverable itself cannot be produced.

## Completion

Report profile and evidenced status, actual changes and commands, observations/artifacts, affected preservation results, and unresolved issues or skipped checks. Refer to the existing contract for classification and decisions rather than copying it. When exploration applies, give candidate locations or unverified descriptions and the user's choice or explicit delegation; otherwise identify the single-direction choice or inapplicability. Summarize implemented reference traces using actual evidence.

`GENSCAFF_STANDARD_REPORT_VALID` validates report structure and local evidence only; it does not certify semantic preservation, aesthetic quality, authorship, originality, legal clearance, full accessibility, or representative-user success.
