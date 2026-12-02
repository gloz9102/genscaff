# Version history and evaluation context

[English](version-history.md) | [한국어](version-history.ko.md) | [README](../README.md)

Version changes and evaluation context moved from the README. Historical claims retain their original scope. Published versions are listed in [GitHub Releases](https://github.com/gloz9102/genscaff/releases).

## 2.6.5

December 2, 2026. Quick and Standard now consult the Korean typography guide when selecting or changing type for Hangul. The guide compares UI sans and editorial serif candidates using the product’s own labels, prices and paragraphs. The accompanying study identifies the faces actually rendered on six Korean pages. A specimen sets the same content in Pretendard, SUIT and Noto Serif KR. [Field study (한국어)](korean-web-typography.ko.md) · [Packaged guide](../plugins/genscaff/skills/genscaff/references/korean-web-typography.md)

In a bookstore pickup card, Quick corrected the CSS family used for an existing SUIT file. Independent Chromium checks covered three viewport widths, two root text sizes and both successful and blocked font requests. All 12 combinations kept the price and action visible and returned keyboard focus after changing the pickup date. [Evaluation summary](../evals/baselines/v2.6.5.json)

## 2.6.0

December 2, 2026. Standard compares two working designs with the same facts, source media, controls and starting state. Three illustrated examples cover seat pricing, an exception queue and editing a reservation. Verification follows the user through correction, cancellation and focus return. [Calibration examples](../examples/uiux-calibration/README.md)

For posters and material samples, the skill checks the subject and its distinguishing surface detail separately at the displayed list size. It also checks mobile price and selection-button bounds while images load and when an image fails. The thumbnail study shows how cut dots can disappear into a moth’s wing outline. [Thumbnail study](../plugins/genscaff/skills/genscaff/assets/calibration/item-thumbnails.webp)

Two blind model reviewers each preferred the pre-imagery core on three new tasks against a no-skill control. Both conditions passed the task flows. Six further paired briefs tested imagery across revisions. On the final unseen tile brief, both reviewers identified all three motifs and all three background patterns in both versions. Overall preference split 1–1. Mobile price and button bounds moved 0 CSS pixels at 320px and 390px in both versions. The 120-run release benchmark was not run. [Evaluation record](../evals/design-preservation.md#item-imagery-at-mobile-list-size) · [Versioned summary](../evals/baselines/v2.6.0.json)

Strict keeps reviewed captures under their original run ID, checks responsive controls in their declared viewports, and accepts a recovery that restores the starting screen. Standard reads in-directory absolute captures from v5 reports. Release builds package the marketplace layout from a Git revision. Paired evaluations preserve the previous attempt and flag conflicting hard-gate judgments for review.

The Strict runtime locks Lighthouse’s transitive `ws` dependency to 7.5.14, which includes the fix for the automatic pong response advisory. [GitHub security advisory](https://github.com/advisories/GHSA-37g9-w4hg-h9qr)

## Version 2.5.0 product-grounded anti-slop prevention

Anti-slop guidance now applies before layout and copy decisions and separates visual sameness, product specificity, and experience completeness. Concrete task, content, functional, and accessibility defects require correction without waiting for a cluster of visual patterns. Familiar conventions and evidenced style choices remain valid; rigid style and product-signal quotas are replaced with task-based criteria.

Design contracts, responsive state coverage, and verification guidance now require evidence for represented action outcomes, promised persistence, relevant recovery, and accessible use. Findings stay in existing schema v6 fields. The evaluation harness adds an explicit `--openai-base-url` option, records it in the execution policy, and preserves runtime isolation and resume consistency.

Behavioral expectations and regression coverage are updated. A repeated v2.5.0 generation evaluation has not run; structural validation and unit tests do not establish improved generated-output quality. Source versioning does not publish a release.

## Version 2.2.5 mobile and hover guidance

Mobile layouts now explicitly recompose content, media crops, and action groups around task priority. Hover feedback follows control roles while preserving layout, hit areas, and accessible names. Menus require applicable submenu, back/close, and focus-return paths with non-hover alternatives.

Verification distinguishes viewport resizing, touch emulation, and real devices, and compares normal, hover, and pointer-out states. These changes supplement the six product-expression principles. Quick retains its affected-scope checks; one v2.2.5 paired PC cafe demonstration is documented in the [comparison record](v2.2.5-pccafe-comparison.md); the repeated release evaluation has not run. The [mobile and hover observation record](design-reference-mobile-hover.ko.md) documents the sampled references and limitations.

## Version 2.2.0 UI defaults

- Keep screens focused and allow whitespace instead of packing everything into one viewport. Dashboards, back offices, other information-intensive pages, and explicit user requests may use higher density.
- Separate changes of context or topic into rendered lines or paragraphs.
- Provide hover and press/click feedback for direct actions, with keyboard/touch equivalents and reduced-motion support. Ask the user when the appropriate reaction is unclear.
- Choose a primary accent by default and centralize its foreground and interaction variants in shared theme tokens for quick replacement.

These defaults apply to Quick and Standard. Version 2.2.0 behavioral A/B evaluation has not run; earlier evaluation results remain historical evidence. Source versioning does not publish a release.

## Version 2.1.0 transition

The legacy source tree, legacy ZIP, and `$genscaff strict` compatibility route are removed. Retired invocations provide migration guidance without starting an audit or a Standard task. Existing report-schema compatibility is preserved. Version 2.1.0 was published as a prerelease; its evaluation limitations remain historical evidence.

## Retained v2.0.1 loading contract

- Any user-visible asynchronous boundary must follow a wait-removal-first loading contract, preserve usable context, expose honest status and recovery, and document the observed boundary instead of treating a spinner as completion.
- Standard and Strict reports reject incomplete loading-boundary records; `async` and `generation` Strict work must declare and evidence the loading experience.

## Retained workflow: instruction consolidation and audit internals

Core instructions now reuse one product/design contract and route detailed requirements to existing references. The general UI craft file, its enforcement, and its loading condition are unchanged. Strict internals are separated by responsibility while preserving CLI entrypoints, report schemas, and validation rules.

Windows patch writes were recovered using the app-bundled CLI 0.155.0-alpha.2.6 with workspace-write isolation. The revised PR rerun completed all 16 processes after credits were restored, and the affected no-browser pair completed both runs. Eight blind/order-swapped comparisons and the user’s sampled booking/transfer preferences produced 6 treatment preferences and 2 control preferences. These include instruction compliance, not just visual quality. Both dashboard pairs still overflow at 390px; full behavioral acceptance remains withheld. PR median input tokens increased despite a shorter median runtime, so no cost-reduction claim is made. The [v2.1 evaluation record](../evals/v2.1-transition.md) separates original failures, reruns, model scores, user preferences, and observed defects. The 120-run release evaluation was not run. [Earlier blocked trials and Strict equivalence evidence](../evals/instruction-refactor.md) remain preserved.
