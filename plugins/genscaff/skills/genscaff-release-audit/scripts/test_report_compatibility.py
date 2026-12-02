from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from auditlib.hard_api import internal_artifact_paths
from auditlib.provenance import validate_action_and_state_evidence
from auditlib.report_api import validate
from auditlib.source import calculate_source_fingerprint, validate_source_audit


def run_cli(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(Path(__file__).with_name("quality_gate.py")), *map(str, args)],
        capture_output=True, text=True, check=False,
    )


class ReportCompatibilityTests(unittest.TestCase):
    def test_unknown_and_missing_profiles_fail_in_both_profile_schemas(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            report_path = Path(directory) / "report.json"
            for version in (4, 5):
                for fields in ({}, {"profile": "Strict"}, {"profile": []}):
                    with self.subTest(version=version, fields=fields):
                        report = {"schema_version": version, **fields}
                        report_path.write_text(json.dumps(report), encoding="utf-8")
                        expected = "profile must be one of ['standard', 'strict']"
                        self.assertIn(expected, validate(report, report_path))
                        result = run_cli("--report", report_path)
                        self.assertEqual(1, result.returncode, result.stderr)
                        self.assertIn(expected, result.stdout)
                        self.assertNotIn("GENSCAFF_STANDARD_REPORT_VALID", result.stdout)

    def test_report_fingerprint_round_trips_with_served_data_and_gate_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "site"
            source = project / "src"
            rendered = project / "dist"
            source.mkdir(parents=True)
            rendered.mkdir()
            (source / "entry.ts").write_text("export const catalog = [];", encoding="utf-8")
            (project / "package.json").write_text("{}", encoding="utf-8")
            (rendered / "index.html").write_text("<title>Catalog</title>", encoding="utf-8")
            catalog = rendered / "catalog.json"
            catalog.write_text('{"items": []}', encoding="utf-8")
            (rendered / "sitemap.xml").write_text("<urlset/>", encoding="utf-8")
            capture_manifest = rendered / "captures.json"
            capture_manifest.write_text("{}", encoding="utf-8")
            report_path = rendered / "report.json"
            audit = {
                "project_root": str(project),
                "source_roots": ["../src"],
                "rendered_roots": [str(rendered)],
                "capture_manifest": capture_manifest.name,
            }
            report = {"schema_version": 5, "profile": "strict", "implementation_audit": audit}
            report_path.write_text(json.dumps(report), encoding="utf-8")
            result = run_cli("--report", report_path, "--fingerprint")
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            fields = dict(line.split("=", 1) for line in result.stdout.splitlines())
            self.assertEqual("4", fields["SOURCE_FILE_COUNT"])
            audit["source_fingerprint"] = fields["SOURCE_FINGERPRINT"]
            report_path.write_text(json.dumps(report), encoding="utf-8")
            capture_manifest.write_text('{"captures": []}', encoding="utf-8")
            errors = []
            files, digest = validate_source_audit(
                report, rendered, errors, excluded_artifacts=internal_artifact_paths(report, report_path),
            )
            self.assertEqual([], errors)
            self.assertEqual({"entry.ts", "index.html", "catalog.json", "sitemap.xml"}, {file.name for file in files})
            self.assertEqual(audit["source_fingerprint"], digest)
            catalog.write_text('{"items": ["new"]}', encoding="utf-8")
            updated = run_cli("--fingerprint", "--report", report_path)
            self.assertEqual(0, updated.returncode, updated.stdout + updated.stderr)
            self.assertNotEqual(result.stdout, updated.stdout)

    def test_standalone_fingerprint_preserves_authored_source_roots(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "entry.ts"
            source.write_text("export const seats = [];", encoding="utf-8")
            (root / "package.json").write_text("{}", encoding="utf-8")
            result = run_cli("--fingerprint", root, source)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual(
                ["SOURCE_FILE_COUNT=1", f"SOURCE_FINGERPRINT={calculate_source_fingerprint([source])}"],
                result.stdout.splitlines(),
            )

    def test_report_can_use_its_own_directory_for_all_audit_roots(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            page = root / "index.html"
            page.write_text("<title>Seats</title>", encoding="utf-8")
            catalog = root / "catalog.json"
            catalog.write_text("[]", encoding="utf-8")
            report_path = root / "report.json"
            audit = {"project_root": ".", "source_roots": ["."], "rendered_roots": ["."]}
            report = {"implementation_audit": audit}
            report_path.write_text(json.dumps(report), encoding="utf-8")
            result = run_cli("--report", report_path, "--fingerprint")
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            audit["source_fingerprint"] = calculate_source_fingerprint([page, catalog])
            self.assertIn(f"SOURCE_FINGERPRINT={audit['source_fingerprint']}", result.stdout)
            errors = []
            validate_source_audit(report, root, errors, excluded_artifacts=internal_artifact_paths(report, report_path))
            self.assertEqual([], errors)
            audit["source_roots"] = [".."]
            report_path.write_text(json.dumps(report), encoding="utf-8")
            self.assertEqual(1, run_cli("--report", report_path, "--fingerprint").returncode)

    def test_korean_primary_actions_must_share_a_domain_term(self) -> None:
        cases = (
            ("방문 계획 확인", "방문 계획을 확인", ["계획"], True),
            ("좌석 예약", "좌석을 지정", ["좌석을"], True),
            ("주문 확인", "방문 계획 확인", ["방문", "계획"], False),
        )
        for label, task, objects, matches in cases:
            with self.subTest(label=label):
                report = {
                    "context": {"primary_cta": label, "primary_task": task, "domain_objects": objects},
                    "action_trace": {"control_inventory": [{"label": label, "role": "primary", "behavior": "functional"}]},
                }
                errors = []
                validate_action_and_state_evidence(report, Path(__file__).parent, {}, errors)
                self.assertEqual(matches, "context.primary_cta must name a product object or task outcome" not in errors)


if __name__ == "__main__":
    unittest.main()
