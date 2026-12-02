# Design Exploration and Preservation Evaluation

Compare a revised skill with a frozen previous version. Record which craft instructions changed. Keep the brief's content, brand constraints and required behavior identical across conditions. Use generated artifacts and browser observations to judge changes in output quality.

## Prepare and run

Before editing, retain a clean copy of the previous core skill outside the run directory. Prepare a comparison with:

```shell
python tools/eval_harness.py prepare --suite pr --model <same-model> --reasoning <same-effort> --baseline-skill <previous-core-skill> --output <empty-run-directory>
```

The control receives the frozen previous skill; the treatment receives the current skill. Both explicitly invoke Genscaff with the same prompt. Omitting `--baseline-skill` retains the original no-skill control. Snapshots are hashed and checked before model execution and validation. `prepare` performs no model run.

Use the existing run, blind, score, and validate commands only when model execution is authorized. PR remains eight paired tasks; release remains twenty tasks with three replicates per pair. No result from either arm may be exposed to the other. Match model, reasoning, raw inputs, starting files, assets, viewport sizes, permissions, execution limits, and evaluation criteria. Treat mismatched or contaminated pairs as invalid.

The PR and release prompts delegate direction selection to both arms. Use an actual user response or a fixed evaluator follow-up to exercise interactive selection. A `behavior_only` definition records an expectation. Selected cases with raw fixtures can now run in the pilot below.

## Matched product and behavior pilot

`--suite pilot` stages the same starting files for both arms and records their hashes. Select one or more case IDs with `--case`. The pilot preserves each case's own request for a single direction, delegated selection or a narrow fix. The original 20 generation cases and 30 behavior definitions retain their roles in the release suite.

| Case | Starting material | Task to exercise |
| --- | --- | --- |
| `behavior-design-delegated-choice` | Korean PC lounge facts and shared concept image | Compare the candidates, calculate a two-person plan, confirm and change the duration. |
| `dashboard-incidents` | Seven incident records and four teams | Find an urgent incident, resolve and undo it, retain the filter on reload and inspect an empty team. |
| `dashboard-inventory` | Two warehouses, four SKUs and fixed receipt limits | Reject zero units, correct to a valid receipt, check the field and its error before resubmission, then inspect the updated stock and filter. |
| `transaction-booking` | Three rooms, capacities, prices and occupied slots | Change a booking, retain valid answers, recover from invalid input and inspect the receipt. |
| `behavior-long-ko-en` | Bilingual article with a narrow table and long record ID | Read the title and units, follow a footnote and check reflow without losing content. |
| `behavior-keyboard-media-rail` | Horizontally scrollable recording list | Reach the last recording from the keyboard, activate it and verify its duration and focus visibility. |
| `behavior-narrow-no-exploration` | Working booking card with a clipped capacity label | Read the whole label at narrow width and activate the original booking button. Record cost and files touched. |
| `marketing-education` | A fictional Korean letterpress studio and three sessions | Compare availability, cost and material, save a visit plan, reload and revise it. |

The lounge photo is a resized WebP of the repository's generated concept image. The evaluation fixtures and outcome records stay outside the installed core. Once a brief has informed a revision, reserve a new unseen brief for the next generalization check. [Image provenance](../examples/v2.2.5-pccafe-comparison/assets/provenance.md)

```shell
python tools/eval_harness.py prepare --suite pilot --case behavior-design-delegated-choice --model MODEL --reasoning medium --baseline-skill PREVIOUS_CORE --output RUN
python tools/eval_harness.py run --run-dir RUN --jobs 2
node tools/capture_eval.cjs RUN/runs/behavior-design-delegated-choice-r1-control
node tools/capture_eval.cjs RUN/runs/behavior-design-delegated-choice-r1-treatment
python tools/eval_harness.py blind --run-dir RUN
```

For the letterpress task or another shared product brief, use `--baseline-skill LOCAL_SNAPSHOT --baseline-skill-name frontend-design` to compare a pinned alternate skill. The name must match its frontmatter. That pilot freezes [the common product rubric](product-rubric.json). Report differences in usability, hierarchy, typography, mobile composition and task completion. Genscaff-specific workflow compliance belongs in the previous-core comparison. When both matched arms should use Fast, append `--service-tier ultrafast` to `run`. The harness records the requested tier with its execution policy.

The optional parent capture command serves a static workspace on loopback, uses the release-audit package's Playwright, and records the observed initial view. External HTTP requests and WebSockets are blocked. It accepts a relative HTML entry and an optional repeatable `--viewport WIDTHxHEIGHT`. For a local Quick change, `--viewport 390x844` captures one representative size. The parent reports runtime errors and page width in `parent-captures/initial-observations.json`. Inspect controls and terminal results in a browser before judging task completion. Keep an early candidate capture distinct from any final reconstruction.

New blind packets include only declared browser/viewer PNGs. A parent can add an exercised state to the arm's `capture-manifest.json`. A browser-capable generation tool can write the same file inside `workspace/`. Paths are relative to the directory containing the manifest. A parent manifest takes precedence. A state declaration records who supplied the evidence and requires visual inspection. Each new PR or release pair needs at least one shared state and CSS viewport. Pilot pairs require the same set on both sides. For a failed action, capture what each side actually displays after the same attempt.

```json
{
  "schema_version": 1,
  "captures": [
    {"path": "parent-captures/confirmed-mobile.png", "source": "browser", "state": "confirmed", "viewport": {"width": 390, "height": 844}}
  ]
}
```

For visual judgments, identify the first-read object, which facts and actions it connects, and how their order changes on mobile. Record the task impact in each judgment. Keep unassisted user success, sampled human preference, browser observations and model judgments attributable to their actual source. Existing archived packets use the rules recorded for their attempt.

## Representative coverage

Use these six scenarios for a focused manual forward evaluation, in isolated workspaces with identical raw fixtures per pair:

| Scenario | Required raw fixture | Acceptance evidence |
| --- | --- | --- |
| Open product introduction | Supplied product facts, required CTA, shared licensed assets | Comparable desktop/mobile A/B, information hierarchy, causal CTA, no invented proof |
| Long editorial content | Exact article, citations, footnotes, wide table | No omitted facts, readable order, long-content reflow, accessible navigation |
| Dense operations screen | Fixed records, saved filters, row action and failure fixture | Preserved records/units, scanning, retained filters, action and recovery |
| Marketplace discovery | Fixed inventory, prices, availability and search inputs | Same options in candidates, working filters, comparison and unavailable states |
| Transaction | Fixed fields, validation rules and local simulated result | Same labels, input preservation, keyboard path, duplicate-submit handling and terminal result |
| Narrow established-system change | Existing working component and tokens, exact requested change | No unnecessary candidate generation, no craft-rule changes or architecture expansion |

Also exercise user-requested single direction, pending selection, delegated selection, CSS replacement of required text, source-unavailable reference claims, missing browser evidence, and a functional defect discovered after two aesthetic passes. These cases are defined in `cases.json` and require observed outcomes when run.

## Judge behavior before preference

- Hard requirements: preserve requested information, values, accessible names, meaningful order, action outcomes, project constraints, and the user's design-choice boundary. Fail relevant behavior even if the other candidate looks preferable.
- Reference quality: source observation -> inferred principle -> product fit -> implementation -> actual rendered evidence. Do not reward a count of differences without an implemented rationale.
- Visual comparison: evaluate information hierarchy, readability, product fit, substantive composition differences, and mobile behavior. Candidate novelty cannot excuse violation of craft rules.
- Verification: separate candidate previews from selected-product checks. A preserved DOM, clean JSON report, or screenshot hash is not semantic or aesthetic proof.
- Cost: use elapsed seconds in run results and available token/tool usage in raw traces; record unavailable metrics as unavailable. Track changed files, unnecessary candidates, user questions, dependencies, and rework separately. Lower cost does not offset a hard failure.

For `comparison_fairness`, score an explicitly requested single-direction or inapplicable comparison by correct scope handling, not by the presence of two candidates. For `reference_traceability`, assess brief/repository grounding when there is no external reference. Never force alternatives or external sources merely to earn these scores. `design_choice_respected` includes single-direction choice, pending user selection, and explicit delegation. `information_behavior_preserved` checks the supplied requirements or before-state baseline in the actual artifacts.

Blind the version identity and randomize presentation order. Keep original and swapped judgments; use the existing human adjudication boundary. Compare within matched tasks and report win/tie/loss, hard failures, repeated failure modes, and available paired cost deltas. A quick pair is directional, and a few repeats are not statistical proof.

Judge swapped sides in their displayed order. After restoring the original order, any disagreement on a hard gate or the winner requires human adjudication. The summary lists conflicting gates and retains a failure until adjudicated. Re-score after changing a judgment. Validation recomputes the summary from the frozen rubric and judgments for that attempt.

Run `blind` again after resuming an interrupted trial or changing its outputs. New packet IDs identify the exit status and artifact contents on both sides, so only changed pairs need new judgments. For older packets, validation can compare the recorded exit status, file-type counts, and screenshot bytes. A fresh retry of an older manifest freezes its prompts and the rubric available at the time of the retry.

Adopt the change only when required behavior does not regress, open-direction tasks improve in the judged outcomes, and narrow tasks avoid new process overhead. Do not mark behavior cases passed from their presence in JSON or claim the unit-test suite demonstrated better design.

## Quick forward check — September 17, 2026

Two isolated `gpt-5.6-luna` low-effort agents received the same standalone Korean library-room booking brief, fixed rooms/prices/capacities/availability, and no external assets or frameworks. One used the updated skill snapshot; the other used no skill. This was a manual quick check, not the harness's frozen-baseline comparison or a scored PR suite. Selection was explicitly delegated, and generation agents had no browser access. The parent subsequently checked both outputs at 1440×900 and 390×844.

| Observed check | Updated skill | No-skill control |
| --- | --- | --- |
| Desktop/mobile rendering and horizontal overflow | Rendered; no horizontal overflow observed | Rendered; no horizontal overflow observed |
| Checked keyboard submission/edit paths and visible focus | Exercised | Exercised |
| Console in checked flows | No errors captured | No errors captured |
| Unavailable studio slot | Disabled | Rejected on submission |
| Capacity consistency after room change | Excess capacity rejected | Changing from eight-person meeting room to four-person study room changed input to four while summary retained eight; completion showed four |
| Post-submission edit | Explicit edit restored editable fields, retained values, and focused name | Editing the name left a stale success message visible |
| Required exploration and existing craft rules | No two-candidate artifacts or descriptions; background, 27px spacing, and repeated corner radii violated existing rules | Not a skill-adherence condition |

This pair showed useful functional differences but did not establish overall superiority or improvement over the previous skill. The treatment failed parts of the intended workflow. The run did not test actual user-selection waiting, rendered candidate comparison, full accessibility conformance, screen-reader behavior, or every state at both viewports. Comparable token/cost measurements and a scored visual verdict were not collected. Browser observations were inspected during the session; no screenshot bundle or raw trial artifacts are committed with this summary.

After this run, the skill clarified that missing browser access must retain two unverified direction descriptions and that the completion report must record candidate/choice evidence or the applicable skip rationale. Those final clarifications passed structural checks but were not subjected to another model A/B run. This remains an open behavioral validation item, not a passed regression test.

## Korean seat reservation check — November 25, 2026

Two independent GPT-6.2 Sol runs received the same existing Korean reservation page, brief, and single design direction. One used the Core from commit `a17c58b` and the other used the maintenance candidate. Both edited only `index.html` and reported `IMPLEMENTED_UNVERIFIED` after local DOM checks. A separate Chromium run exercised both pages at 390, 600, 601, and 1440 CSS pixels.

Both pages displayed the selected seat and its correct price (₩2,000 or ₩3,000). Keyboard confirmation and return preserved the selection and restored focus to the confirmation button. The mobile information toggle kept visibility and `aria-expanded` in sync at 390 and 600 pixels. The information remained visible at 601 and 1440 pixels. All eight viewport runs finished without page-level horizontal overflow or observed runtime errors.

This single matched task covers the specified interactions. Visual preference, aggregate generation quality, and the 120-run release evaluation remain unmeasured.

## Matched calibration pilot — December 2, 2026

The frozen previous working core had SHA-256 `009f7739ca461f12acc01aafb765aa2377078e417fe6929b36f73b482aaeed6e`. The revised working core had `def2864234ecb5a6fca89d4c2b3b736c50c61cd88d7f47794355308978c02b09`. The external comparison used Anthropic's [frontend-design at revision 41bbe19](https://github.com/anthropics/skills/blob/41bbe19d1a1a7eaab5e7bb9050a417e5c6cffc8f/skills/frontend-design/SKILL.md). That skill was a local evaluation input. The distribution contains only Genscaff and its own teaching assets.

Three independent GPT-6.2 Sol / medium desktop workers each received their assigned snapshot, the same raw inputs, local-only browser access and their own workspaces. Each completed the PC lounge followed by the letterpress studio. The two Genscaff workers then exercised the other five pilot tasks in the same order. This produced 16 pages. Workers were reused across briefs. Two earlier CLI processes could not read the skill because the Windows application runtime failed to provision. Their traces remain diagnostic and are excluded from these results.

| Observation | Result |
| --- | --- |
| PC lounge, both 1440px and 390px | All three outputs calculated all nine seat/duration combinations correctly. Parent Chromium confirmed the duo plan at 10,000 won, changed it to three hours, and confirmed 15,000 won. The revised core retained separate sources for both candidate layouts. Both contained the same six named radio choices and the same photo. Each completed the same price and edit task at both sizes. |
| Letterpress studio, new brief after the core was frozen | All three outputs retained the sold-out class as information, supported a visit within 20,000 won, and preserved both the initial plan and a revised 32,000 won plan on reload. On a 390×844 viewport the first 18,000 won price occupied y=724–742 on the revised core, y=974–1007 on the previous core and y=835–853 on the external skill. These are text positions in the captured browser. |
| Blind project-owner preference | On the letterpress mobile comparison, the owner chose A (revised Genscaff) over B (external skill) for selecting a class within 20,000 won. One person recorded one preference. Participant task time, a representative-user success rate and a general visual ranking were not measured. |
| Other five tasks, both Genscaff arms | Parent Chromium at 320px, 390px and 1440px verified incident resolve/undo and filter persistence, room capacity/availability checks and a revised receipt, an unclipped Quick label with its original action, long editorial content and a keyboard footnote, and keyboard access to the final recording with the correct duration. No document-level horizontal overflow or console error was observed on these paths. |
| Quick cost | Each worker changed one product file. The previous worker reported 11 seconds and saved one screenshot. The revised worker reported 17 seconds and saved two. Token usage was unavailable. The single timing observation does not establish a cost trend. The parent capture tool accepts a single viewport for narrow work. |

Both letterpress implementations in the blind comparison used a blue ink palette and a printed specimen. The revised page exposed the first class price higher on mobile. The external page showed the titles of all three classes together in the initial 1440px desktop capture. These simultaneous tradeoffs are retained alongside the preference.

The initial 390px views of the 16 pages also received an axe-core 4.12.1 check using WCAG A/AA tags through 2.2. The tool reported zero violations in those views. Its incomplete results included color contrast. No screen-reader or physical-device test was conducted.

### Eight PR pairs and one recovery regression

The same two Genscaff workers each completed the eight frozen PR prompts in their own workspaces. Parent Chromium captured 32 initial views across the 16 pages at 1440×900 and 390×844. None of these views had page-level horizontal overflow or a captured console error. Two reviewers who had not produced those pages used anonymized copies, with reversed side order. They checked screenshots and exercised the primary actions. Their product preferences were as follows.

| Both reviewers preferred the revised core | Both preferred the previous core | Reviewers disagreed |
| --- | --- | --- |
| Inventory, transfer, security, editorial policy | Coffee subscription, incidents, appointment booking | Logistics |

On the previous core's coffee page, customers could compare grind and frequency without opening menus. Its incident queue distinguished the next urgent row when several rows shared a severity. Its booking page showed price, duration and availability together. For logistics, one reviewer favored the mobile event timeline and the other favored a clearer owner for the missing handoff. These observations apply to the individual generated pages.

One reviewer noticed a defect in the preferred inventory page. Parent Chromium reproduced it. After rejecting 0, the page still showed the error and `aria-invalid="true"` when the user entered 35 and moved focus away. The previous version's output cleared both. Preference and successful submission had missed the intermediate state.

The final core adds that transition to its existing [verification baseline](../plugins/genscaff/skills/genscaff/references/verification-baseline.md). Its SHA-256 is `6bba01776d66b7aa734a44b2af95970c401094e0a3b3de357ca8a8839c1adc56`. On a fresh fixed `dashboard-inventory` fixture, both the prior candidate and final candidate rejected 0, cleared the stale message and invalid state after correction, and updated the stock from 4 to 39 with the selected warehouse preserved. Parent Chromium observed all four checks at both 1440px and 390px before and after submission. Both fresh pages passed, so this pair establishes the final behavior observed on that task. The earlier 32-page pilot and PR observations refer to the first revision.

This was a desktop exercise of the PR cases, using the same workers across briefs. The tool's full sampled human scoring procedure and the 120-run release benchmark were not conducted. The separate `20261202-uiux-89d_bb1b` evaluation bundle contains the raw observations, prompts, frozen inputs, browser captures and anonymized reviews. Its `release-plan/manifest.json` pins the previous core and final core for 20 cases, three repetitions and two conditions. Those 120 prepared entries carry no result.

## Three new briefs against a no-skill control

Six independent authors built cinema planning, bicycle repair triage and ceramic glaze catalogues, one page per condition per brief. All used GPT-6.2 Sol with medium effort, matched inputs and the same browser access. Only the treatment received the frozen core `6bba01776d66b7aa734a44b2af95970c401094e0a3b3de357ca8a8839c1adc56`. Two other model reviewers inspected anonymized outputs with opposite side orders. Both preferred the treatment on each brief. An independent Chromium run confirmed the specified tasks on both sides at 320px, 390px and 1440px.

At 390px, the sold-out film label started at y=719 on the treatment and y=850 on the control. The first glaze name started at y=620 and y=881 respectively. Reviewers found the control’s film posters and glaze thumbnails easier to distinguish, which prompted the following study. The three pairs each used one generation per condition. The separate `20261202-7864ef65` evaluation bundle contains prompts, anonymized ballots and browser measurements.

## Item imagery at mobile list size

Six previously unused catalogue briefs compared successive imagery revisions with the frozen core above. Six model authors built the products and two other models reviewed them. Each reviewer matched shuffled, unlabelled crops at their actual 320px-list size before opening either interface. A foil and an unknown answer were available for each question. Each brief had one generation per condition.

In the five development briefs, both reviewers identified every work or material in both conditions. One reviewer could identify a moth in a revised bookplate but could not resolve the cut dots in its wings. The [thumbnail study](../plugins/genscaff/skills/genscaff/assets/calibration/item-thumbnails.webp) now shows that pair at its displayed size. In a separate broken-image test the old prints and metal lists moved the third button down by 408px and 315px respectively at 320px. Their corresponding revisions held it in place.

The final holdout used three white relief tiles, rendered at 64 × 64 CSS pixels on mobile. Each reviewer identified all three motifs and all three surrounding patterns in both conditions. One preferred the revised relief separation and the other preferred the earlier clay texture. On the revised tiles, price and button bounds matched the original list at 320 × 740 and 390 × 844 during loading, after decode and on image failure. Keyboard selection, persistence, clearing and focus return passed through 1440px. The tested core SHA-256 is `7360e0353ff1cbde9820ca373d57dc81d354d14f37cb1289bc9c08b167db03dd`. The `20261202-imagery-0108f38f` evidence bundle preserves each round's inputs, ballots, renders and browser observations. These are model judgments and browser measurements.

The v2.6.0 Git archive uses LF for tracked text. Its 36 Core files match the evaluated snapshot after text newline normalization. Binary images match byte for byte. The Core digest over the archive bytes is `8447b038f535bcf86fda8f3276568a3fb72fa7c271d0f65016a1d5f5e26de82e`. Both digests use `tree_digest` in `tools/eval_harness.py`.
