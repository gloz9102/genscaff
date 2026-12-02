from __future__ import annotations

import argparse
import base64
import copy
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import eval_harness as harness

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNoAAAAggCBd81ytgAAAABJRU5ErkJggg==")


def capture(folder: Path, path: str = "captures/render.png", **overrides) -> dict:
    entry = {"path": path, "source": "browser", "state": "initial", "viewport": {"width": 390, "height": 844}, **overrides}
    write(folder / "capture-manifest.json", {"schema_version": 1, "captures": [entry]})
    return entry


def parent_capture(run: Path, state: str = "initial") -> None:
    (run / "render.png").write_bytes(PNG)
    capture(run, "render.png", state=state)

def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def write_passing_judgments(root: Path, packets: list[dict]) -> dict:
    rubric = harness.evaluation_rubric(root, harness.read_json(root / "manifest.json"))
    judgment = {
        "winner": "tie",
        "scores": {side: {key: 4 for key in rubric["dimensions"]} for side in ("left", "right")},
        "hard_gates": {side: {key: True for key in rubric["hard_gates"]} for side in ("left", "right")},
    }
    for packet in packets:
        reviewers = ("forward", "swapped", "human") if packet["human_review_required"] else ("forward", "swapped")
        for reviewer in reviewers:
            write(root / "judgments" / f"{packet['packet_id']}-{reviewer}.json", judgment)
    return judgment


class EvalHarnessTests(unittest.TestCase):
    def prepare(self, root: Path, suite: str = "pr") -> None:
        harness.prepare(argparse.Namespace(output=root, suite=suite, model="gpt-6.2-sol", reasoning="medium"))

    def test_explicit_cli_selection_is_parsed_without_changing_path(self) -> None:
        args = harness.parser().parse_args(["run", "--run-dir", "trial", "--codex-bin", "runtime/codex.exe", "--windows-sandbox", "elevated"])
        self.assertEqual(Path("runtime/codex.exe"), args.codex_bin)
        self.assertEqual("elevated", args.windows_sandbox)

    def test_workspace_trust_rejects_manifest_path_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valid = {"run_id": "case-control", "workspace": "runs/case-control/workspace"}
            self.assertEqual((root / valid["workspace"]).resolve(), harness.generated_workspace(root, valid))
            for item in ({"run_id": "../outside", "workspace": "../outside"}, {"run_id": "case-control", "workspace": "../outside"}, {"run_id": "case-control", "workspace": "runs/other/workspace"}):
                with self.assertRaises(ValueError):
                    harness.generated_workspace(root, item)

    def test_explicit_route_preserves_isolation_and_default(self) -> None:
        manifest = {"model": "gpt-5.6-terra", "reasoning": "medium"}
        workspace = Path("trial/workspace")
        default = harness.execution_argv("codex", manifest, workspace, "build")
        routed = harness.execution_argv("codex", manifest, workspace, "build", openai_base_url="http://127.0.0.1:10100/v1")
        self.assertFalse(any(arg.startswith("openai_base_url=") for arg in default))
        self.assertIn('openai_base_url="http://127.0.0.1:10100/v1"', routed)
        self.assertIn("--ignore-user-config", routed)
        self.assertEqual("workspace-write", routed[routed.index("--sandbox") + 1])
        self.assertEqual(["--json", "build"], routed[-2:])

    def test_execution_trust_is_limited_to_generated_workspace(self) -> None:
        workspace = Path("temporary-evaluation/run/workspace").resolve()
        argv = harness.execution_argv("codex", {"model": "gpt-5.6-terra", "reasoning": "medium"}, workspace, "build", "unelevated")
        self.assertEqual("workspace-write", argv[argv.index("--sandbox") + 1])
        trust = 'projects.' + json.dumps(str(workspace)) + '.trust_level="trusted"'
        self.assertIn(trust, argv)
        self.assertIn('windows.sandbox="unelevated"', argv)
        self.assertIn('approval_policy="never"', argv)
        self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", argv)
        self.assertNotIn('windows.sandbox="unelevated"', harness.execution_argv("codex", {"model": "m", "reasoning": "medium"}, workspace, "build"))

    def test_explicit_fast_tier_is_applied_to_both_arms_and_locked_on_resume(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            harness.prepare(argparse.Namespace(output=root, suite="pilot", model="test", reasoning="low", case=["dashboard-incidents"]))
            args = harness.parser().parse_args(["run", "--run-dir", str(root), "--service-tier", "ultrafast"])
            seen = []

            def execute(argv, **kwargs):
                if argv[0] == "codex":
                    self.assertIn('service_tier="ultrafast"', argv)
                    self.assertIn("features.fast_mode=true", argv)
                    seen.append(kwargs["cwd"])
                return subprocess.CompletedProcess(argv, 0, stderr="")

            with patch.object(harness.shutil, "which", side_effect=lambda name: name), \
                 patch.object(harness.subprocess, "check_output", return_value="test-cli"), \
                 patch.object(harness.subprocess, "run", side_effect=execute):
                self.assertEqual(0, harness.run(args))
                self.assertEqual(2, len(set(seen)))
                self.assertEqual("ultrafast", harness.read_json(root / "execution-policy.json")["service_tier"])
                args.service_tier = None
                with self.assertRaisesRegex(ValueError, "execution policy changed"):
                    harness.run(args)
            default = harness.execution_argv("codex", {"model": "test", "reasoning": "low"}, root, "build")
            self.assertFalse(any("service_tier" in arg or "features.fast_mode" in arg for arg in default))

    def test_prepare_counts_and_explicit_treatment_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            manifest = harness.read_json(root / "manifest.json")
            self.assertEqual(16, len(manifest["runs"]))
            self.assertEqual(manifest["skill_snapshot_sha256"], harness.tree_digest(root / "inputs" / "genscaff"))
            self.assertEqual(harness.file_sha256(harness.RUBRIC), manifest["rubric_sha256"])
            for item in manifest["runs"]:
                prompt = (root / item["prompt"]).read_text(encoding="utf-8")
                self.assertEqual(item["condition"] == "treatment", "$genscaff" in prompt)

    def test_eval_definitions_and_legacy_baseline_are_valid(self) -> None:
        self.assertEqual([], harness.validate_definitions())
        cases = harness.read_json(harness.CASES)["cases"]
        behavior = [case for case in cases if case.get("behavior_only")]
        self.assertEqual(30, len(behavior))
        self.assertTrue(all(harness.EXPECTED_FIELDS <= set(case["expected"]) for case in behavior))
        by_id = {case["id"]: case["expected"] for case in behavior}
        self.assertIn("anti-slop", by_id["behavior-generic-saas-antislop"]["required_references"])
        self.assertIn("schema v6 initialization and validation", by_id["behavior-evidence-free-verified"]["must_include"])
        self.assertIn("single-pattern failure", by_id["behavior-preserve-gradients"]["must_not_include"])
        self.assertIn("anti-slop override of user intent", by_id["behavior-owned-exact-reproduction"]["must_not_include"])
        self.assertFalse(by_id["behavior-retired-strict-invocation"]["strict_delegation_expected"])
        self.assertIn("automatic Standard fallback", by_id["behavior-retired-strict-invocation"]["must_not_include"])
        baseline = harness.read_json(harness.ROOT / "evals" / "baselines" / "v2.0.0.json")
        self.assertEqual("2.0.0", baseline["version"])

    def test_release_has_120_runs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root, "release")
            self.assertEqual(120, len(harness.read_json(root / "manifest.json")["runs"]))

    def test_only_treatment_workspace_receives_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            manifest = harness.read_json(root / "manifest.json")
            for item in manifest["runs"][:2]:
                workspace = root / item["workspace"]
                harness.stage_workspace(root, item, workspace)
                installed = (workspace / ".agents" / "skills" / "genscaff" / "SKILL.md").is_file()
                self.assertEqual(item["condition"] == "treatment", installed)

    def test_baseline_comparison_stages_distinct_frozen_skills_with_equal_prompts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            baseline = parent / "baseline"
            baseline.mkdir()
            (baseline / "SKILL.md").write_text("old skill", encoding="utf-8")
            root = parent / "run"
            harness.prepare(argparse.Namespace(output=root, suite="pr", model="gpt-5.6-terra", reasoning="medium", baseline_skill=baseline))
            manifest = harness.read_json(root / "manifest.json")
            self.assertEqual("baseline-skill", manifest["comparison"])
            self.assertEqual(harness.file_sha256(harness.RUBRIC), manifest["rubric_sha256"])
            self.assertEqual([], harness.snapshot_errors(root, manifest))
            (baseline / "SKILL.md").write_text("changed original", encoding="utf-8")
            prompts = []
            for item in manifest["runs"][:2]:
                workspace = root / item["workspace"]
                harness.stage_workspace(root, item, workspace)
                harness.stage_workspace(root, item, workspace)  # unchanged rerun
                installed = workspace / ".agents" / "skills" / "genscaff"
                expected = manifest["baseline_skill_snapshot_sha256"] if item["condition"] == "control" else manifest["skill_snapshot_sha256"]
                self.assertEqual(expected, harness.tree_digest(installed))
                prompts.append((root / item["prompt"]).read_text(encoding="utf-8"))
            self.assertEqual(prompts[0], prompts[1])
            self.assertIn("$genscaff", prompts[0])
            self.assertEqual([], harness.snapshot_errors(root, manifest))

    def test_invalid_or_overlapping_baseline_is_rejected_before_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            baseline = parent / "baseline"
            baseline.mkdir()
            args = argparse.Namespace(output=parent / "run", suite="pr", model="test", reasoning="low", baseline_skill=baseline)
            with self.assertRaisesRegex(ValueError, "SKILL.md"):
                harness.prepare(args)
            self.assertFalse(args.output.exists())
            (baseline / "SKILL.md").write_text("old", encoding="utf-8")
            args.output = baseline / "run"
            with self.assertRaisesRegex(ValueError, "contain"):
                harness.prepare(args)
            self.assertFalse(args.output.exists())

    def test_changed_staged_skill_is_not_silently_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            item = next(item for item in harness.read_json(root / "manifest.json")["runs"] if item["condition"] == "treatment")
            workspace = root / item["workspace"]
            harness.stage_workspace(root, item, workspace)
            installed = workspace / ".agents" / "skills" / "genscaff" / "SKILL.md"
            installed.write_text("unexpected modification", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "fresh workspace"):
                harness.stage_workspace(root, item, workspace)
            self.assertEqual("unexpected modification", installed.read_text(encoding="utf-8"))

    def test_tampered_snapshot_blocks_model_execution(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            baseline = parent / "baseline"
            baseline.mkdir()
            (baseline / "SKILL.md").write_text("old", encoding="utf-8")
            root = parent / "run"
            harness.prepare(argparse.Namespace(output=root, suite="pr", model="test", reasoning="low", baseline_skill=baseline))
            (root / "inputs" / "baseline-genscaff" / "SKILL.md").write_text("tampered", encoding="utf-8")
            with patch.object(harness.subprocess, "run") as execute:
                with self.assertRaisesRegex(ValueError, "baseline skill snapshot"):
                    harness.run(argparse.Namespace(run_dir=root, rerun=False))
                execute.assert_not_called()

    def test_blind_is_deterministic_and_does_not_leak(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            args = argparse.Namespace(run_dir=root)
            harness.blind(args)
            first = (root / "blind" / "packets.json").read_text(encoding="utf-8")
            harness.blind(args)
            self.assertEqual(first, (root / "blind" / "packets.json").read_text(encoding="utf-8"))
            for forbidden in ("control", "treatment", str(root), "workspace", "prompt.txt"):
                self.assertNotIn(forbidden, first)
            self.assertEqual(1, harness.validate(args))

    def test_swapped_disagreement_requires_human_merge(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            args = argparse.Namespace(run_dir=root)
            harness.blind(args)
            packet = harness.read_json(root / "blind" / "packets.json")["packets"][0]
            scores = {side: {dimension: 3 for dimension in harness.DIMENSIONS} for side in ("left", "right")}
            gates = {side: {gate: True for gate in harness.read_json(harness.RUBRIC)["hard_gates"]} for side in ("left", "right")}
            write(root / "judgments" / f"{packet['packet_id']}-forward.json", {"winner":"left", "scores":scores, "hard_gates":gates})
            write(root / "judgments" / f"{packet['packet_id']}-swapped.json", {"winner":"left", "scores":scores, "hard_gates":gates})
            harness.score(args)
            self.assertEqual(1, harness.validate(args))
            write(root / "judgments" / f"{packet['packet_id']}-human.json", {"winner":"right", "scores":scores, "hard_gates":gates})
            harness.score(args)
            result = harness.read_json(root / "summary.json")["results"][0]
            self.assertTrue(result["human_adjudicated"])
            private = harness.read_json(root / "private" / f"{packet['packet_id']}.json")
            self.assertEqual(private["right"], result["winner"])

    def test_pr_validation_uses_both_judgments_and_current_scores(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            for item in harness.read_json(root / "manifest.json")["runs"]:
                run = root / "runs" / item["run_id"]
                write(run / "result.json", {"exit_code": 0})
                parent_capture(run)
            args = argparse.Namespace(run_dir=root)
            harness.blind(args)
            packets = harness.read_json(root / "blind" / "packets.json")["packets"]
            judgment = write_passing_judgments(root, packets)
            harness.score(args)
            self.assertEqual(0, harness.validate(args))

            packet_id = next(p["packet_id"] for p in packets if not p["human_review_required"])
            private = harness.read_json(root / "private" / f"{packet_id}.json")
            reversed_treatment = "right" if private["left"] == "treatment" else "left"
            swapped = copy.deepcopy(judgment)
            swapped["hard_gates"][reversed_treatment]["primary_flow_works"] = False
            write(root / "judgments" / f"{packet_id}-swapped.json", swapped)
            self.assertEqual(1, harness.validate(args))
            harness.score(args)
            self.assertEqual(1, harness.validate(args))
            row = next(r for r in harness.read_json(root / "summary.json")["results"] if r["packet_id"] == packet_id)
            self.assertTrue(row["judge_disagreement"])
            self.assertFalse(row["treatment"]["hard_gate_pass"])
            self.assertTrue(row["control"]["hard_gate_pass"])
            write(root / "judgments" / f"{packet_id}-human.json", judgment)
            harness.score(args)
            self.assertEqual(0, harness.validate(args))

    def test_resumed_result_and_changed_content_require_new_pair_judgments(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            args = argparse.Namespace(run_dir=root)
            runs = harness.read_json(root / "manifest.json")["runs"]
            for item in runs[1:]:
                run = (root / item["workspace"]).parent
                write(run / "result.json", {"exit_code": 0})
                parent_capture(run)
            workspace = root / runs[0]["workspace"]
            workspace.mkdir()
            page = workspace / "index.html"
            page.write_text("open")
            screenshot = workspace / "home.png"
            screenshot.write_bytes(PNG)
            capture(workspace, "home.png")
            harness.blind(args)
            packet_path = root / "blind" / "packets.json"
            initial = harness.read_json(packet_path)["packets"]
            write_passing_judgments(root, initial)
            harness.score(args)
            write(workspace.parent / "result.json", {"exit_code": 0})
            self.assertEqual(1, harness.validate(args))
            harness.blind(args)
            resumed = harness.read_json(packet_path)["packets"]
            self.assertEqual(1, len({p["packet_id"] for p in initial} - {p["packet_id"] for p in resumed}))
            harness.score(args)
            self.assertEqual(7, harness.read_json(root / "summary.json")["pairs_scored"])
            write_passing_judgments(root, resumed)
            harness.score(args)
            self.assertEqual(0, harness.validate(args))
            blind_shot = next(name for p in resumed for side in ("left", "right") for name in p[side]["screenshots"])
            copied = root / "blind" / blind_shot
            copied.write_bytes(b"changed image")
            self.assertEqual(1, harness.validate(args))
            copied.write_bytes(screenshot.read_bytes())
            page.write_text("done")
            self.assertEqual(1, harness.validate(args))
            harness.blind(args)
            harness.score(args)
            self.assertEqual(7, harness.read_json(root / "summary.json")["pairs_scored"])

    def test_new_pr_and_release_need_a_shared_view_per_scored_pair(self) -> None:
        for suite in ("pr", "release"):
            with self.subTest(suite=suite), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                self.prepare(root, suite)
                runs = harness.read_json(root / "manifest.json")["runs"]
                for item in runs:
                    run = root / "runs" / item["run_id"]
                    write(run / "result.json", {"exit_code": 0})
                    parent_capture(run)
                first = (root / runs[0]["workspace"]).parent
                (first / "extra.png").write_bytes(PNG)
                initial = capture(first, "render.png")
                extra = {**initial, "path": "extra.png", "state": "filtered"}
                args = argparse.Namespace(run_dir=root)
                for captures, expected in [([], 1), ([extra], 1), ([initial, extra], 0)]:
                    write(first / "capture-manifest.json", {"schema_version": 1, "captures": captures})
                    harness.blind(args)
                    packets = harness.read_json(root / "blind" / "packets.json")["packets"]
                    write_passing_judgments(root, packets)
                    harness.score(args)
                    self.assertEqual(expected, harness.validate(args))

    def test_historical_packets_keep_their_judgments_and_original_file_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            manifest_path = root / "manifest.json"
            manifest = harness.read_json(manifest_path)
            manifest.pop("attempt_id")
            manifest.pop("blind_packet_version")
            manifest.pop("rubric_sha256")
            for item in manifest["runs"]:
                item.pop("prompt_sha256")
                write((root / item["workspace"]).parent / "result.json", {"exit_code": 0})
            write(manifest_path, manifest)
            first = manifest["runs"][0]
            shot = root / first["workspace"] / "node_modules" / "theme" / "sample.png"
            shot.parent.mkdir(parents=True)
            shot.write_bytes(b"legacy screenshot")
            packets = []
            for key, ordered in harness.paired_runs(manifest):
                packet = {"packet_id": key}
                for side, item in zip(("left", "right"), ordered):
                    evidence = {"exit_code": 0, "file_type_counts": {}, "screenshots": []}
                    if item == first:
                        name = f"assets/{key}/{side}-1.png"
                        target = root / "blind" / name
                        target.parent.mkdir(parents=True)
                        target.write_bytes(shot.read_bytes())
                        evidence.update(file_type_counts={".png": 1}, screenshots=[name])
                    packet[side] = evidence
                packets.append(packet)
                write(root / "private" / f"{key}.json", {"pair_id": ordered[0]["pair_id"], "left": ordered[0]["condition"], "right": ordered[1]["condition"]})
            ranked = sorted(packets, key=lambda p: harness.stable_int(p["packet_id"], "human"))
            for index, packet in enumerate(ranked):
                packet["human_review_required"] = index < (len(packets) + 4) // 5
            packet_path = root / "blind" / "packets.json"
            write(packet_path, {"schema_version": 1, "packets": packets})
            write_passing_judgments(root, packets)
            args = argparse.Namespace(run_dir=root)
            harness.blind(args)
            self.assertEqual(packets, harness.read_json(packet_path)["packets"])
            harness.score(args)
            self.assertEqual(0, harness.validate(args))
            shot.write_bytes(b"updated screenshot")
            self.assertEqual(1, harness.validate(args))
            harness.blind(args)
            self.assertEqual(2, harness.read_json(packet_path)["schema_version"])

    def test_retry_of_a_legacy_manifest_freezes_effective_rubric_and_prompts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "original"
            self.prepare(root)
            manifest = harness.read_json(root / "manifest.json")
            manifest.pop("attempt_id")
            manifest.pop("blind_packet_version")
            manifest.pop("rubric_sha256")
            (root / "inputs" / "rubric.json").unlink()
            for item in manifest["runs"]:
                item.pop("prompt_sha256")
            write(root / "manifest.json", manifest)
            rubric = harness.read_json(harness.RUBRIC)
            rubric["human_review_pair_fraction"] = 0.25
            current = root.parent / "rubric.json"
            write(current, rubric)
            with patch.object(harness, "RUBRIC", current):
                retry = harness.new_attempt(root, manifest)
                repeated = harness.read_json(retry / "manifest.json")
                write(current, {**rubric, "human_review_pair_fraction": 1.0})
                self.assertEqual(rubric, harness.evaluation_rubric(retry, repeated))
            self.assertEqual([], harness.snapshot_errors(retry, repeated))
            prompt = retry / repeated["runs"][0]["prompt"]
            prompt.write_text("edited")
            self.assertTrue(any("prompt" in error for error in harness.snapshot_errors(retry, repeated)))
            self.assertEqual(manifest, harness.read_json(root / "manifest.json"))

    def test_retry_uses_frozen_inputs_and_keeps_previous_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            root = parent / "suite"
            self.prepare(root)
            args = argparse.Namespace(run_dir=root, rerun=False)
            first = harness.read_json(root / "manifest.json")["runs"][0]
            interrupted = root / first["workspace"]
            interrupted.mkdir()
            (interrupted / "partial.txt").write_text("before interruption")
            previous_capture = interrupted.parent / "captures" / "initial.png"
            previous_capture.parent.mkdir()
            previous_capture.write_bytes(PNG)
            capture(interrupted.parent, "captures/initial.png")
            seen = []

            def execute(argv, *, cwd, **kwargs):
                if argv[0] == "codex":
                    self.assertFalse((cwd / "index.html").exists())
                    self.assertFalse((cwd / "partial.txt").exists())
                    (cwd / "index.html").write_text("finished")
                    kwargs["stdout"].write("fixture trace\n")
                    seen.append(cwd)
                return subprocess.CompletedProcess(argv, 0, stderr="")

            with patch.object(harness.shutil, "which", side_effect=lambda name: name), \
                 patch.object(harness.subprocess, "check_output", return_value="fixture-cli"), \
                 patch.object(harness.subprocess, "run", side_effect=execute):
                self.assertEqual(0, harness.run(args))
                self.assertEqual(1, len(list(interrupted.parent.glob("interrupted-*/workspace/partial.txt"))))
                archive, = interrupted.parent.glob("interrupted-*")
                self.assertEqual(PNG, (archive / "captures" / "initial.png").read_bytes())
                self.assertTrue((archive / "capture-manifest.json").is_file())
                self.assertFalse((interrupted.parent / "capture-manifest.json").exists())
                harness.blind(args)
                write(root / "judgments" / "previous.json", {"attempt": "original"})
                self.assertEqual(0, harness.run(args))
                self.assertEqual(16, len(seen))
                args.rerun = True
                self.assertEqual(0, harness.run(args))
            retry, = parent.glob("suite-retry-*")
            self.assertEqual(32, len(seen))
            self.assertTrue((root / "judgments" / "previous.json").is_file())
            for path in ("blind", "private", "judgments", "summary.json"):
                self.assertFalse((retry / path).exists())
            original = harness.read_json(root / "manifest.json")
            repeated = harness.read_json(retry / "manifest.json")
            self.assertNotEqual(original.pop("attempt_id"), repeated.pop("attempt_id"))
            self.assertEqual(original, repeated)
            self.assertEqual(harness.tree_digest(root / "inputs"), harness.tree_digest(retry / "inputs"))
            harness.blind(argparse.Namespace(run_dir=retry))
            old_packets = harness.read_json(root / "blind" / "packets.json")["packets"]
            new_packets = harness.read_json(retry / "blind" / "packets.json")["packets"]
            self.assertTrue({p["packet_id"] for p in old_packets}.isdisjoint(p["packet_id"] for p in new_packets))

    def test_modified_prompt_and_rubric_are_reported_before_execution(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.prepare(root)
            manifest = harness.read_json(root / "manifest.json")
            (root / manifest["runs"][0]["prompt"]).write_text("a different brief")
            (root / "inputs" / "rubric.json").write_text("{}")
            errors = harness.snapshot_errors(root, manifest)
            self.assertTrue(any("prompt" in message for message in errors))
            self.assertTrue(any("rubric" in message for message in errors))

    def test_pilot_runs_selected_behavior_with_matched_frozen_input_and_named_control(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            root = parent / "attempt"
            baseline = parent / "other"
            baseline.mkdir()
            (baseline / "SKILL.md").write_text("---\nname: other\n---\nOther skill.")
            case_id = "behavior-narrow-no-exploration"
            args = harness.parser().parse_args(["prepare", "--suite", "pilot", "--case", case_id, "--output", str(root),
                                                "--baseline-skill", str(baseline), "--baseline-skill-name", "other",
                                                "--model", "test", "--reasoning", "low"])
            with self.assertRaisesRegex(ValueError, "match the name"):
                harness.prepare(argparse.Namespace(**{**vars(args), "baseline_skill_name": "misnamed"}))
            harness.prepare(args)
            manifest = harness.read_json(root / "manifest.json")
            self.assertEqual([], harness.snapshot_errors(root, manifest))
            self.assertEqual(2, len(manifest["runs"]))
            files = manifest["pilot_fixtures"][case_id]
            seen = []

            def execute(argv, *, cwd, **kwargs):
                if argv[0] == "codex":
                    self.assertEqual(files, {name: harness.file_sha256(cwd / name) for name in files})
                    name = "other" if "control" in cwd.parent.name else "genscaff"
                    self.assertTrue((cwd / ".agents" / "skills" / name / "SKILL.md").is_file())
                    seen.append(argv[-1].removeprefix(f"Use ${name}. "))
                return subprocess.CompletedProcess(argv, 0, stderr="")

            policy = {"jobs": 1, "windows_sandbox": None}
            with patch.object(harness.subprocess, "run", side_effect=execute):
                self.assertEqual(0, harness.execute_runs(root, manifest, "codex", "git", policy))
            case = next(c for c in harness.read_json(harness.CASES)["cases"] if c["id"] == case_id)
            self.assertEqual([case.get("pilot_prompt", case["prompt"])] * 2, [text.strip() for text in seen])
            self.assertEqual("product", manifest["comparison_rubric"])
            self.assertEqual(harness.file_sha256(harness.PRODUCT_RUBRIC), manifest["rubric_sha256"])
            for run in manifest["runs"]:
                parent_run = (root / run["workspace"]).parent
                (parent_run / "actual.png").write_bytes(PNG)
                capture(parent_run, "actual.png")
            command = argparse.Namespace(run_dir=root)
            harness.blind(command)
            write_passing_judgments(root, harness.read_json(root / "blind" / "packets.json")["packets"])
            harness.score(command)
            self.assertEqual(0, harness.validate(command))
            summary = harness.read_json(root / "summary.json")
            self.assertEqual("product", summary["comparison_rubric"])
            self.assertEqual("other", summary["baseline_skill_name"])
            self.assertNotIn("fabricated_friction_count", summary["aggregates"]["control"])
            self.assertEqual(set(harness.read_json(harness.PRODUCT_RUBRIC)["dimensions"]), set(summary["aggregates"]["control"]["mean_scores"]))
            item = manifest["runs"][0]
            first = next(iter(files))
            edited = root / item["workspace"] / first
            edited.write_text("generated edit")
            with self.assertRaisesRegex(ValueError, "fresh workspace"):
                harness.stage_workspace(root, item, root / item["workspace"])
            self.assertEqual("generated edit", edited.read_text())
            retry = harness.new_attempt(root, manifest)
            self.assertEqual([], harness.snapshot_errors(retry, harness.read_json(retry / "manifest.json")))
            (root / "inputs" / "fixtures" / case_id / first).write_text("changed")
            with self.assertRaisesRegex(ValueError, "pilot fixture"):
                harness.run(argparse.Namespace(run_dir=root, rerun=False))

    def test_linked_baseline_inputs_are_rejected_before_copy(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            baseline = parent / "baseline"
            external = parent / "other-files"
            baseline.mkdir()
            external.mkdir()
            (baseline / "SKILL.md").write_text("previous")
            (external / "outside.md").write_text("exclude")
            linked = baseline / "linked"
            if os.name == "nt":
                subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(linked), str(external)], capture_output=True, check=True)
            else:
                linked.symlink_to(external, target_is_directory=True)
            args = argparse.Namespace(output=parent / "attempt", suite="pr", model="test", reasoning="low", baseline_skill=baseline)
            with self.assertRaisesRegex(ValueError, "linked paths"):
                harness.prepare(args)
            self.assertFalse(args.output.exists())

    def test_pilot_validation_requires_matched_renders_and_ignores_generated_media(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = argparse.Namespace(output=root, suite="pilot", model="test", reasoning="low", case=["dashboard-incidents"])
            harness.prepare(args)
            manifest = harness.read_json(root / "manifest.json")
            for item in manifest["runs"]:
                workspace = root / item["workspace"]
                harness.stage_workspace(root, item, workspace)
                (workspace / "cover.png").write_bytes(PNG)
                write(workspace.parent / "result.json", {"exit_code": 0})
            command = argparse.Namespace(run_dir=root)

            def evaluate():
                harness.blind(command)
                packets = harness.read_json(root / "blind" / "packets.json")["packets"]
                write_passing_judgments(root, packets)
                harness.score(command)
                return packets[0], harness.validate(command)

            packet, result = evaluate()
            self.assertEqual(1, result)
            self.assertEqual([], packet["left"]["screenshots"])
            self.assertEqual([], packet["right"]["captures"])
            for index, item in enumerate(manifest["runs"]):
                workspace = root / item["workspace"]
                capture(workspace, "cover.png")
                if index == 1:
                    parent = workspace.parent
                    (parent / "parent.png").write_bytes(PNG)
                    capture(parent, "parent.png", state="filtered")
            previous, result = evaluate()
            self.assertEqual(1, result)
            capture(parent, "parent.png")
            matched, result = evaluate()
            self.assertEqual(0, result)
            self.assertNotEqual(previous["packet_id"], matched["packet_id"])
            sides = [matched[s]["captures"][0] for s in ("left", "right")]
            self.assertEqual({"parent", "workspace"}, {s["origin"] for s in sides})
            self.assertTrue(all(s["source"] == "browser" and "assets/" in s["path"] for s in sides))
            self.assertNotIn("parent.png", json.dumps(matched))
            with self.assertRaisesRegex(ValueError, "unsupported blind packet"):
                harness.review_packets(root, manifest, 2, publish=False)

    def test_archived_version_two_remains_scorable_and_retry_uses_explicit_captures(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "original"
            self.prepare(root)
            manifest = harness.read_json(root / "manifest.json")
            manifest.pop("blind_packet_version")
            write(root / "manifest.json", manifest)
            item = manifest["runs"][0]
            for run in manifest["runs"]:
                write((root / run["workspace"]).parent / "result.json", {"exit_code": 0})
            workspace = root / item["workspace"]
            workspace.mkdir()
            (workspace / "archived.jpg").write_bytes(b"historic file inventory")
            args = argparse.Namespace(run_dir=root)
            harness.blind(args)
            document = harness.read_json(root / "blind" / "packets.json")
            self.assertEqual(2, document["schema_version"])
            self.assertEqual(1, sum(len(p[s]["screenshots"]) for p in document["packets"] for s in ("left", "right")))
            write_passing_judgments(root, document["packets"])
            harness.score(args)
            self.assertEqual(0, harness.validate(args))
            retry = harness.new_attempt(root, manifest)
            self.assertEqual(3, harness.read_json(retry / "manifest.json")["blind_packet_version"])
            self.assertEqual(document, harness.read_json(root / "blind" / "packets.json"))

    def test_capture_manifest_rejects_invalid_paths_metadata_and_seeded_media(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "workspace"
            workspace.mkdir()
            shot = workspace / "render.png"
            shot.write_bytes(PNG)
            for path in ("../workspace/render.png", "C:/capture.png", "missing.png", "render.png:stream", "x\\y.png"):
                capture(workspace, path)
                with self.subTest(path=path), self.assertRaises(ValueError):
                    harness.capture_evidence(root, set())
            for overrides in ({"source": "reference"}, {"viewport": {"width": True, "height": 10}}, {"state": ""},
                              {"state": "treatment/shot"}, {"sha256": "modified"}):
                capture(workspace, "render.png", **overrides)
                with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                    harness.capture_evidence(root, set())
            capture(workspace, "render.png")
            second = workspace / "second.png"
            second.write_bytes(PNG)
            entry = capture(workspace, "render.png")
            write(workspace / "capture-manifest.json", {"schema_version": 1, "captures": [entry, {**entry, "path": "second.png"}]})
            with self.assertRaisesRegex(ValueError, "distinct state and viewport"):
                harness.capture_evidence(root, set())
            sensitive = "../private/" + "sensitive-content" * 300
            capture(workspace, sensitive)
            with self.assertRaises(ValueError) as rejected:
                harness.capture_evidence(root, set())
            self.assertNotIn("sensitive-content", str(rejected.exception))
            self.assertLess(len(str(rejected.exception)), 100)
            capture(workspace, "render.png")
            with self.assertRaisesRegex(ValueError, "supplied fixture"):
                harness.capture_evidence(root, {harness.file_sha256(shot)})
            shot.write_bytes(PNG[:-1])
            with self.assertRaisesRegex(ValueError, "intact PNG"):
                harness.capture_evidence(root, set())
            for data in ([], {"schema_version": True, "captures": []}, {"schema_version": 1, "captures": {}}):
                write(workspace / "capture-manifest.json", data)
                with self.subTest(data=data), self.assertRaises(ValueError):
                    harness.capture_evidence(root, set())


if __name__ == "__main__":
    unittest.main()
