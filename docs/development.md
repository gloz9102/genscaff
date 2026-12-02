# Development and validation

[English](development.md) | [한국어](development.ko.md) | [README](../README.md)

Run the commands below from the repository root. This guide covers contributor checks, evaluation, and packaging.

## Repository layout

```text
.agents/plugins/marketplace.json
plugins/genscaff/{.codex-plugin,assets,skills/{genscaff,genscaff-release-audit}}
evals/                   # cases, rubric, evaluation protocol, checked-in summaries
tools/                   # validators, deterministic packaging, eval harness
```

## Validate

Core checks use Python. Strict additionally uses the Node version and production dependencies declared by its bundled manifest plus Chrome/Chromium; the manifest is the runtime source of truth.

```shell
python tools/check_skill.py
python -m unittest discover -s tools -p "test_*.py"
python -m unittest discover -s plugins/genscaff/skills/genscaff/scripts -p "test_*.py"
npm ci --omit=dev --prefix plugins/genscaff/skills/genscaff-release-audit/scripts
npm audit --omit=dev --audit-level=moderate --prefix plugins/genscaff/skills/genscaff-release-audit/scripts
python -m unittest discover -s plugins/genscaff/skills/genscaff-release-audit/scripts -p "test_*.py"
python tools/package_skill.py
```

The validator never replays repository commands by default. `--execute-approved-commands` is only for an inspected repository the user explicitly trusts. Active browser audits execute page JavaScript and may make external requests.

## Evaluation harness

Use `prepare --baseline-skill <previous-core-skill>` to compare the current skill against a frozen previous skill. The PR and release cases delegate design selection to each arm. Omitting the option uses a no-skill control.

Use `--suite pilot --case behavior-design-delegated-choice` to run the PC lounge task with matching product facts and media. Named external skills are judged on shared product criteria. Blind review uses declared browser captures with matching viewport and state. The [pilot evaluation procedure](../evals/design-preservation.md#matched-product-and-behavior-pilot) lists the cases, capture command and evidence format.

```shell
python tools/eval_harness.py prepare --suite pr --model gpt-6.2-sol --reasoning medium --output eval-run
python tools/eval_harness.py run --run-dir eval-run
python tools/eval_harness.py blind --run-dir eval-run
python tools/eval_harness.py score --run-dir eval-run
python tools/eval_harness.py validate --run-dir eval-run
```

Pin a model ID and reasoning effort available to every arm. The manifest records both and freezes the prompts, skill inputs, and rubric. For a clean repeat, `run --rerun` creates a sibling directory and prints `RUN_DIR`. Use that directory for blinding, judgments, scoring, validation, and packaging. A normal `run` resumes completed trials and preserves any interrupted workspace before restarting its trial.

Use `run --codex-bin <executable>` when multiple CLI installations exist; the harness records the resolved executable and version. `--windows-sandbox elevated|unelevated` and `--jobs 1|2|4` are explicit per-run settings. Resume preserves the recorded execution policy.

Model runs use local Codex authentication, isolated Git workspaces, `codex exec --ephemeral --ignore-user-config --ignore-rules --sandbox workspace-write`, and preserved JSONL traces. Raw runs stay out of Git and belong in release artifacts; only summaries are committed.

## Distribution packages

Use `python tools/package_skill.py --revision HEAD` for a release. A commit hash or tag also works. The plugin and committed evaluation archives use the tracked files and line endings from that revision. Each ZIP has a `.sha256` sidecar. Omit `--revision` to preview the current working tree, including unreleased files under the package roots.

Extract `dist/genscaff-plugin.zip` into a directory, then run `codex plugin marketplace add <extracted-directory>` and `codex plugin add genscaff@genscaff-public`. CI tests this installation and checks both installed skills.

`--kind plugin` builds just the plugin. The default `--kind all` also packages the evaluation baseline for the plugin manifest version and keeps historical summaries under their original names. Version 2.1 retired `--kind legacy`. Use `--eval-run <run-directory>` to package a completed harness run. The run must pass harness validation and its evaluated core skill must match the packaged skill. Text files can use either LF or CRLF.
