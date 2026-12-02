from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tempfile
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import eval_harness
import package_skill


class PackageTests(unittest.TestCase):
    def test_plugin_archive_is_self_contained(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "genscaff-plugin.zip"
            package_skill.build(package_skill.REPO_ROOT, Path(directory), "plugin", None)
            self.assertEqual([], package_skill.verify_plugin_archive(output))
            extracted = Path(directory) / "unpacked"
            with zipfile.ZipFile(output) as source:
                names = set(source.namelist())
                source.extractall(extracted)
            marketplace = json.loads((extracted / ".agents/plugins/marketplace.json").read_bytes())
            plugin = extracted / marketplace["plugins"][0]["source"]["path"]
            manifest = json.loads((plugin / ".codex-plugin/plugin.json").read_bytes())
            self.assertEqual("genscaff-public", marketplace["name"])
            self.assertEqual("genscaff", manifest["name"])
            self.assertIn("plugins/genscaff/skills/genscaff-release-audit/scripts/auditlib/report_api.py", names)
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            for skill, profile in (("genscaff", "standard"), ("genscaff-release-audit", "strict")):
                self.assertTrue((plugin / manifest["skills"] / skill / "SKILL.md").is_file())
                cli = plugin / manifest["skills"] / skill / "scripts" / "quality_gate.py"
                report = Path(directory) / f"{profile}.json"
                initialized = subprocess.run([sys.executable, str(cli), "--init", str(report), "--profile", profile], cwd=extracted, env=env, capture_output=True, text=True)
                self.assertEqual(0, initialized.returncode, initialized.stderr)
                checked = subprocess.run([sys.executable, str(cli), "--report", str(report)], cwd=extracted, env=env, capture_output=True, text=True)
                self.assertEqual(1, checked.returncode, checked.stdout + checked.stderr)
                self.assertNotIn("Traceback", checked.stderr)
                if profile == "strict":
                    self.assertIn("ACTIVE_BROWSER_AUDIT_SKIPPED_UNTRUSTED", checked.stdout)

    def test_legacy_kind_is_rejected_before_creating_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, str(Path(package_skill.__file__)), "--kind", "legacy", "--output-dir", directory], capture_output=True, text=True)
            self.assertEqual(2, result.returncode)
            self.assertIn("invalid choice", result.stderr)
            self.assertEqual([], list(Path(directory).iterdir()))

    def test_versioned_archives_use_current_manifest_and_keep_history(self) -> None:
        version = json.loads((package_skill.REPO_ROOT / package_skill.PLUGIN_PATH / ".codex-plugin/plugin.json").read_bytes())["version"]
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, str(Path(package_skill.__file__)), "--output-dir", directory], capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            files = {path.name for path in Path(directory).iterdir()}
            self.assertEqual({"genscaff-plugin.zip", "genscaff-plugin.zip.sha256", f"genscaff-eval-v{version}.zip", f"genscaff-eval-v{version}.zip.sha256", f"genscaff-eval-v{version}-summary.json"}, files)
            summary = json.loads((Path(directory) / f"genscaff-eval-v{version}-summary.json").read_bytes())
            self.assertEqual(version, summary["version"])
            self.assertTrue((package_skill.REPO_ROOT / "evals/baselines/v2.0.0.json").is_file())
            with zipfile.ZipFile(Path(directory) / "genscaff-plugin.zip") as source:
                self.assertFalse(any("/skill/genscaff/" in name for name in source.namelist()))

    def test_plugin_only_does_not_package_evaluation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, str(Path(package_skill.__file__)), "--kind", "plugin", "--output-dir", directory], capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual({"genscaff-plugin.zip", "genscaff-plugin.zip.sha256"}, {path.name for path in Path(directory).iterdir()})

    def test_revision_packages_ignore_local_edits_newlines_and_untracked_files(self) -> None:
        if not shutil.which("git"):
            self.skipTest("revision packaging needs Git")
        info = subprocess.run(["git", "-C", str(package_skill.REPO_ROOT), "rev-parse", "--absolute-git-dir"],
                              capture_output=True, text=True)
        if info.returncode:
            self.skipTest("revision packaging needs a Git checkout")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkout = root / "checkout"
            checkout.mkdir()
            (checkout / ".git").write_text(f"gitdir: {info.stdout.strip()}\n", encoding="utf-8")
            package_skill.export_revision(checkout, "HEAD", checkout, include_evals=True)
            expected = root / "expected"
            package_skill.build(checkout, expected, "all", None)

            plugin = checkout / package_skill.PLUGIN_PATH
            notice = plugin / "skills/genscaff/NOTICE"
            notice.write_bytes(notice.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            (plugin / "preview.txt").write_text("working tree", encoding="utf-8")
            (checkout / "evals/draft.md").write_text("working tree", encoding="utf-8")
            manifest = plugin / ".codex-plugin/plugin.json"
            metadata = json.loads(manifest.read_bytes())
            metadata["version"] = "90.0.1-rc.2"
            manifest.write_text(json.dumps(metadata), encoding="utf-8")
            baseline = checkout / "evals/baselines/v90.0.1-rc.2.json"
            preview = root / "preview"
            baseline.write_text(json.dumps({"version": "89.0.0"}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "baseline does not match"):
                package_skill.build(checkout, preview, "all", None)
            self.assertFalse(preview.exists())
            baseline.write_text(json.dumps({"version": "90.0.1-rc.2"}), encoding="utf-8")
            package_skill.build(checkout, preview, "all", None)
            with zipfile.ZipFile(preview / "genscaff-plugin.zip") as source:
                self.assertIn("plugins/genscaff/preview.txt", source.namelist())
                self.assertIn(b"\r\n", source.read("plugins/genscaff/skills/genscaff/NOTICE"))
            with zipfile.ZipFile(preview / "genscaff-eval-v90.0.1-rc.2.zip") as source:
                self.assertIn("genscaff-eval-v90.0.1-rc.2/evals/draft.md", source.namelist())

            captured = root / "captured"
            package_skill.export_revision(checkout, "HEAD", captured, include_evals=True)
            release = root / "release"
            package_skill.build(captured, release, "all", None)
            self.assertEqual({p.name: p.read_bytes() for p in expected.iterdir()},
                             {p.name: p.read_bytes() for p in release.iterdir()})
            self.assertNotIn(b"\r", (release / "genscaff-plugin.zip.sha256").read_bytes())

    def test_incomplete_eval_run_cannot_replace_release_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory) / "run"
            output = Path(directory) / "out"
            output.mkdir()
            previous = output / "genscaff-plugin.zip"
            previous.write_bytes(b"previous release")
            eval_harness.prepare(argparse.Namespace(output=run, suite="pr", model="fixture", reasoning="low"))
            eval_harness.blind(argparse.Namespace(run_dir=run))
            eval_harness.score(argparse.Namespace(run_dir=run))
            result = subprocess.run([sys.executable, str(Path(package_skill.__file__)), "--eval-run", str(run),
                                     "--output-dir", str(output)], capture_output=True, text=True)
            self.assertNotEqual(0, result.returncode)
            self.assertIn("failed validation", result.stderr)
            self.assertEqual([previous], list(output.iterdir()))
            self.assertEqual(b"previous release", previous.read_bytes())

    def test_valid_run_must_match_packaged_skill_except_for_text_newlines(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = root / "run"
            snapshot = run / "inputs/genscaff"
            snapshot.mkdir(parents=True)
            (snapshot / "SKILL.md").write_bytes(b"one\r\ntwo\r\n")
            (snapshot / "image.png").write_bytes(b"x\r\ny")
            core = root / "core"
            shutil.copytree(snapshot, core)
            (core / "SKILL.md").write_bytes(b"one\ntwo\n")
            with patch.object(eval_harness, "validate", return_value=0):
                package_skill.validate_run(run, core)
                (core / "image.png").write_bytes(b"x\ny")
                with self.assertRaisesRegex(ValueError, "differs"):
                    package_skill.validate_run(run, core)
                (core / "image.png").write_bytes(b"x\r\ny")
                (core / "SKILL.md").write_bytes(b"stale skill\n")
                with self.assertRaisesRegex(ValueError, "differs"):
                    package_skill.validate_run(run, core)

    def test_failed_publication_restores_checksums_and_leaves_history_intact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "output"
            package_skill.build(package_skill.REPO_ROOT, output, "all", None)
            staged = root / "staged"
            staged.mkdir()
            for artifact in output.iterdir():
                (staged / artifact.name).write_bytes(b"next release")
            (staged / "00-new-file").write_bytes(b"new")
            (output / "genscaff-eval-v1.zip").write_bytes(b"historical evaluation")
            previous = {p.name: p.read_bytes() for p in output.iterdir()}

            replace = os.replace
            def fail_on_plugin_checksum(source, target):
                if source == staged / "genscaff-plugin.zip.sha256":
                    self.assertEqual(b"next release", (output / "genscaff-plugin.zip").read_bytes())
                    raise OSError("simulated replacement failure")
                replace(source, target)

            with patch.object(package_skill.os, "replace", side_effect=fail_on_plugin_checksum):
                with self.assertRaisesRegex(OSError, "simulated replacement failure"):
                    package_skill.publish(staged, output)
            self.assertEqual(previous, {p.name: p.read_bytes() for p in output.iterdir()})
            for sidecar in output.glob("*.sha256"):
                digest, name = sidecar.read_text(encoding="utf-8").strip().split("  ")
                self.assertEqual(digest, hashlib.sha256((output / name).read_bytes()).hexdigest())

    def test_concurrent_publisher_is_rejected_and_can_retry(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            command = [sys.executable, str(Path(package_skill.__file__)), "--kind", "plugin", "--output-dir", str(output)]
            with package_skill.publication_lock(output):
                blocked = subprocess.run(command, capture_output=True, text=True)
                self.assertNotEqual(0, blocked.returncode)
                self.assertIn("another package build is publishing", blocked.stderr)
                self.assertEqual([], list(output.iterdir()))
            retried = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(0, retried.returncode, retried.stderr)
            self.assertEqual({"genscaff-plugin.zip", "genscaff-plugin.zip.sha256"}, {p.name for p in output.iterdir()})


if __name__ == "__main__":
    unittest.main()
