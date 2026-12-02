#!/usr/bin/env python3
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import contextlib
import hashlib
import json
import math
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import uuid
import zlib
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases.json"
RUBRIC = ROOT / "evals" / "rubric.json"
PRODUCT_RUBRIC = ROOT / "evals" / "product-rubric.json"
CORE_SKILL = ROOT / "plugins" / "genscaff" / "skills" / "genscaff"
FIXTURES = ROOT / "evals" / "fixtures"
DIMENSIONS = tuple(json.loads(RUBRIC.read_text(encoding="utf-8"))["dimensions"])
EXPECTED_FIELDS = {
    "profile", "project_mode", "reference_mode", "experience_archetype",
    "surface_types", "required_references", "required_states", "must_include",
    "must_not_include", "verification_ceiling", "strict_delegation_expected",
    "legacy_compatibility_expected",
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def stable_int(*parts: str) -> int:
    return int(hashlib.sha256("\0".join(parts).encode()).hexdigest()[:16], 16)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def reject_snapshot_links(folder: Path, *, exclude_dependencies: bool = False) -> None:
    def check(path: Path) -> None:
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("linked paths are not permitted in evaluation snapshots")

    check(folder)
    for current, directories, names in os.walk(folder):
        if exclude_dependencies:
            directories[:] = [name for name in directories if name not in {"node_modules", "__pycache__"}]
        for name in directories + names:
            check(Path(current) / name)


def tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted((path for path in root.rglob("*") if path.is_file() and not any(part in {"__pycache__", "node_modules"} for part in path.parts)), key=lambda value: value.as_posix()):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def safe_name(value: str) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[a-z0-9][a-z0-9-]*", value)) and not PureWindowsPath(value).is_reserved()


def relative_path(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not 0 < len(name) <= 4096 or any(char in '\\:<>"|?*' or ord(char) < 32 for char in name):
        raise ValueError("invalid relative path")
    path = root
    for part in name.split("/"):
        if part in {"", ".", ".."} or len(part) > 255 or part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved():
            raise ValueError("invalid relative path")
        path = path / part
        try:
            linked = path.is_symlink() or path.resolve() != root.resolve() / path.relative_to(root)
        except (OSError, RuntimeError, ValueError):
            raise ValueError("cannot resolve relative path") from None
        if linked:
            raise ValueError("linked paths are not permitted")
    return path


def fixture_inventory(folder: Path) -> dict[str, str]:
    if not folder.is_dir():
        raise ValueError(f"missing pilot fixture: {folder.name}")
    files = {}
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        relative_path(folder, name)
        if any(part.lower() in {".agents", ".git", "node_modules", "__pycache__", "capture-manifest.json"} for part in name.split("/")):
            raise ValueError("reserved pilot fixture path")
        if path.is_file():
            files[name] = file_sha256(path)
        elif not path.is_dir():
            raise ValueError("unsupported pilot fixture entry")
    if not files:
        raise ValueError(f"empty pilot fixture: {folder.name}")
    return files


def validate_definitions() -> list[str]:
    errors = []
    data = read_json(CASES)
    cases = data.get("cases")
    if data.get("schema_version") != 2 or not isinstance(cases, list):
        return ["evals/cases.json must use schema_version 2 with a cases list"]
    ids = [case.get("id") for case in cases if isinstance(case, dict)]
    if not all(safe_name(value) for value in ids) or len(ids) != len(set(ids)):
        errors.append("eval case ids must be unique non-empty strings")
    for case in cases:
        if not isinstance(case, dict):
            errors.append("every eval case must be an object")
            continue
        if "pilot_fixture" in case:
            prompt = case.get("pilot_prompt", case.get("prompt", case.get("brief")))
            if not safe_name(case["pilot_fixture"]) or not isinstance(prompt, str) or not prompt.strip():
                errors.append(f"{case.get('id')}: invalid pilot fixture or prompt")
            else:
                try:
                    fixture_inventory(relative_path(FIXTURES, case["pilot_fixture"]))
                except (OSError, ValueError) as error:
                    errors.append(str(error))
        if case.get("behavior_only"):
            expected = case.get("expected")
            if not isinstance(expected, dict):
                errors.append(f"{case.get('id')}: behavior case requires expected")
                continue
            missing = EXPECTED_FIELDS - set(expected)
            if missing:
                errors.append(f"{case.get('id')}: missing expected fields {sorted(missing)}")
            for field in ("surface_types", "required_references", "required_states", "must_include", "must_not_include"):
                if not isinstance(expected.get(field), list):
                    errors.append(f"{case.get('id')}: expected.{field} must be a list")
        elif not all(key in case for key in ("type", "pr", "brief")):
            errors.append(f"{case.get('id')}: runnable case requires type, pr, and brief")
    errors.extend(rubric_errors(RUBRIC))
    errors.extend(rubric_errors(PRODUCT_RUBRIC))
    baseline = read_json(ROOT / "evals" / "baselines" / "v2.0.0.json")
    if baseline.get("version") != "2.0.0" or baseline.get("schema_version") != 1:
        errors.append("v2.0.0 baseline format changed unexpectedly")
    return errors


def rubric_errors(path: Path) -> list[str]:
    rubric = read_json(path)
    errors = []
    if not isinstance(rubric, dict):
        return [f"{path.name} requires a rubric object"]
    if rubric.get("schema_version") != 2:
        errors.append(f"{path.name} must use schema_version 2")
    for field in ("hard_gates", "dimensions"):
        values = rubric.get(field)
        if not isinstance(values, list) or not values or not all(isinstance(name, str) and name for name in values) or len(values) != len(set(values)):
            errors.append(f"{path.name}: {field} must be a unique list of non-empty names")
    fraction = rubric.get("human_review_pair_fraction")
    if type(fraction) not in (int, float) or not 0 <= fraction <= 1:
        errors.append(f"{path.name}: human_review_pair_fraction must be between 0 and 1")
    bounds = rubric.get("score_range")
    if not isinstance(bounds, list) or len(bounds) != 2 or any(type(n) is not int for n in bounds) or bounds[0] > bounds[1]:
        errors.append(f"{path.name}: score_range must contain the minimum and maximum integer score")
    return errors


def prepare(args: argparse.Namespace) -> int:
    definition_errors = validate_definitions()
    if definition_errors:
        raise ValueError("; ".join(definition_errors))
    output = args.output.resolve()
    if output.is_relative_to(CORE_SKILL.resolve()):
        raise ValueError("output must be outside the current skill")
    baseline = getattr(args, "baseline_skill", None)
    baseline_name = getattr(args, "baseline_skill_name", None)
    if baseline_name is not None and (baseline is None or not safe_name(baseline_name) or args.suite != "pilot"):
        raise ValueError("--baseline-skill-name requires a valid skill name, --baseline-skill and --suite pilot")
    if baseline is not None:
        if baseline.exists() or baseline.is_symlink():
            reject_snapshot_links(baseline, exclude_dependencies=True)
        baseline = baseline.resolve()
        if not (baseline / "SKILL.md").is_file():
            raise ValueError("baseline skill must contain SKILL.md")
        if baseline_name:
            frontmatter = (baseline / "SKILL.md").read_text(encoding="utf-8-sig").split("---", 2)
            declaration = re.search(r"^name:[ \t]*([^\r\n]+)", frontmatter[1], re.MULTILINE) if len(frontmatter) == 3 and not frontmatter[0].strip() else None
            if not declaration or declaration[1].strip().strip("\"'") != baseline_name:
                raise ValueError("--baseline-skill-name must match the name in the supplied SKILL.md frontmatter")
        if output == baseline or baseline in output.parents or output in baseline.parents:
            raise ValueError("output and baseline skill must not contain one another")
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"output directory is not empty: {output}")
    cases = read_json(CASES)["cases"]
    filters = set(getattr(args, "case", None) or [])
    if args.suite == "pilot":
        selected = [case for case in cases if case.get("pilot_fixture") and (not filters or case["id"] in filters)]
        unknown = filters - {case["id"] for case in selected}
        if not selected or unknown:
            raise ValueError(f"no matching pilot fixture for selection: {sorted(unknown)}")
        if output.is_relative_to(FIXTURES.resolve()):
            raise ValueError("output must be outside the fixture directory")
    else:
        if filters:
            raise ValueError("--case is available only for --suite pilot")
        selected = [case for case in cases if not case.get("behavior_only") and (args.suite == "release" or case.get("pr"))]
    reject_snapshot_links(CORE_SKILL, exclude_dependencies=True)
    output.mkdir(parents=True, exist_ok=True)
    snapshot = output / "inputs" / "genscaff"
    shutil.copytree(CORE_SKILL, snapshot, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    rubric_path = output / "inputs" / "rubric.json"
    product_only = bool(baseline_name and baseline_name != "genscaff")
    shutil.copyfile(PRODUCT_RUBRIC if product_only else RUBRIC, rubric_path)
    baseline_digest = None
    if baseline is not None:
        baseline_snapshot = output / "inputs" / "baseline-genscaff"
        shutil.copytree(baseline, baseline_snapshot, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        baseline_digest = tree_digest(baseline_snapshot)
    extra = {}
    if baseline_name:
        extra["baseline_skill_name"] = baseline_name
    if product_only:
        extra["comparison_rubric"] = "product"
    if args.suite == "pilot":
        fixtures = {}
        for case in selected:
            source = relative_path(FIXTURES, case["pilot_fixture"])
            target = output / "inputs" / "fixtures" / case["id"]
            shutil.copytree(source, target)
            fixtures[case["id"]] = fixture_inventory(target)
        extra["pilot_fixtures"] = fixtures
    repeats = 3 if args.suite == "release" else 1
    runs = []
    for case in selected:
        for replicate in range(1, repeats + 1):
            pair_id = f"{case['id']}-r{replicate}"
            for condition in ("control", "treatment"):
                run_id = f"{pair_id}-{condition}"
                run_dir = output / "runs" / run_id
                run_dir.mkdir(parents=True)
                if args.suite == "pilot":
                    instruction = case.get("pilot_prompt", case.get("prompt", case.get("brief")))
                    if condition == "treatment" or baseline is not None:
                        name = baseline_name if condition == "control" and baseline_name else "genscaff"
                        instruction = f"Use ${name}. " + instruction
                else:
                    instruction = case["brief"] + " For this non-interactive evaluation, choose any needed design direction yourself and record the rationale; do not wait for a user selection. Do not inspect sibling runs or skill snapshots outside this workspace."
                    if condition == "treatment" or baseline is not None:
                        instruction = "Use $genscaff in Standard mode. " + instruction
                prompt_path = run_dir / "prompt.txt"
                prompt_path.write_text(instruction + "\n", encoding="utf-8")
                runs.append({
                    "run_id": run_id, "pair_id": pair_id, "case_id": case["id"],
                    "page_type": case.get("type", "behavior"), "replicate": replicate,
                    "condition": condition, "workspace": f"runs/{run_id}/workspace",
                    "prompt": f"runs/{run_id}/prompt.txt",
                    "prompt_sha256": hashlib.sha256(prompt_path.read_bytes()).hexdigest(),
                })
    write_json(output / "manifest.json", {
        "schema_version": 1, "attempt_id": uuid.uuid4().hex, "suite": args.suite, "model": args.model,
        "reasoning": args.reasoning, "skill_snapshot_sha256": tree_digest(snapshot),
        "rubric_sha256": hashlib.sha256(rubric_path.read_bytes()).hexdigest(),
        "comparison": "baseline-skill" if baseline is not None else "no-skill",
        "baseline_skill_snapshot_sha256": baseline_digest, "blind_packet_version": 3, "runs": runs, **extra
    })
    print(f"PREPARED_RUNS={len(runs)}")
    return 0


def stage_workspace(root: Path, item: dict, workspace: Path) -> None:
    workspace.mkdir(parents=True, exist_ok=True)
    manifest = read_json(root / "manifest.json")
    if manifest.get("suite") == "pilot":
        files = manifest["pilot_fixtures"][item["case_id"]]
        source = relative_path(root, "inputs/fixtures/" + item["case_id"])
        if fixture_inventory(source) != files:
            raise ValueError(f"pilot fixture differs from the prepared inputs: {item['case_id']}")
        for name, expected_hash in files.items():
            target = relative_path(workspace, name)
            if target.exists():
                if not target.is_file() or file_sha256(target) != expected_hash:
                    raise ValueError("staged fixture changed; use a fresh workspace")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, target)
    if item["condition"] == "treatment":
        source = root / "inputs" / "genscaff"
    elif manifest.get("comparison") == "baseline-skill":
        source = root / "inputs" / "baseline-genscaff"
    else:
        return
    name = manifest.get("baseline_skill_name", "genscaff") if item["condition"] == "control" else "genscaff"
    if not safe_name(name):
        raise ValueError("invalid baseline skill name")
    target = relative_path(workspace, ".agents/skills/" + name)
    if target.exists():
        if tree_digest(target) != tree_digest(source):
            raise ValueError("staged skill differs from the prepared snapshot; use a fresh workspace")
        return
    shutil.copytree(source, target)


def snapshot_errors(root: Path, manifest: dict) -> list[str]:
    errors = []
    if "baseline_skill_name" in manifest and (manifest.get("comparison") != "baseline-skill" or not safe_name(manifest["baseline_skill_name"])):
        errors.append("invalid baseline skill name")
    if manifest.get("suite") == "pilot":
        fixtures = manifest.get("pilot_fixtures")
        if not isinstance(fixtures, dict) or not fixtures or manifest.get("blind_packet_version") != 3:
            errors.append("pilot requires fixed fixtures and explicit capture evidence")
        else:
            expected_runs = {(key, arm, f"{key}-r1", 1) for key in fixtures for arm in ("control", "treatment")}
            actual_runs = {(item.get("case_id"), item.get("condition"), item.get("pair_id"), item.get("replicate")) for item in manifest["runs"]}
            if actual_runs != expected_runs or len(actual_runs) != len(manifest["runs"]):
                errors.append("pilot runs do not match the prepared fixture pairs")
            for case_id, files in fixtures.items():
                if not safe_name(case_id):
                    errors.append("invalid pilot case id")
                    continue
                try:
                    if fixture_inventory(relative_path(root, "inputs/fixtures/" + case_id)) != files:
                        errors.append(f"pilot fixture does not match the prepared digest: {case_id}")
                except (OSError, ValueError) as error:
                    errors.append(str(error))
    snapshots = [("genscaff", "skill_snapshot_sha256", "treatment")]
    if manifest.get("comparison", "no-skill") not in {"no-skill", "baseline-skill"}:
        errors.append("invalid comparison mode")
    if manifest.get("comparison") == "baseline-skill":
        snapshots.append(("baseline-genscaff", "baseline_skill_snapshot_sha256", "baseline"))
    for folder, key, label in snapshots:
        try:
            snapshot = relative_path(root, f"inputs/{folder}")
            reject_snapshot_links(snapshot)
        except (OSError, ValueError) as error:
            errors.append(str(error))
            continue
        if not (snapshot / "SKILL.md").is_file() or tree_digest(snapshot) != manifest.get(key):
            errors.append(f"{label} skill snapshot does not match the prepared digest")
    if "rubric_sha256" in manifest:
        rubric = root / "inputs" / "rubric.json"
        if not rubric.is_file() or hashlib.sha256(rubric.read_bytes()).hexdigest() != manifest["rubric_sha256"]:
            errors.append("rubric does not match the prepared digest")
    for item in manifest["runs"]:
        prompt = generated_workspace(root, item).parent / "prompt.txt"
        if (root / item["prompt"]).resolve() != prompt or not prompt.is_file():
            errors.append(f"missing or misplaced prompt: {item['run_id']}")
        elif "prompt_sha256" in item and hashlib.sha256(prompt.read_bytes()).hexdigest() != item["prompt_sha256"]:
            errors.append(f"prompt does not match the prepared digest: {item['run_id']}")
    return errors


def generated_workspace(root: Path, item: dict) -> Path:
    run_id = item["run_id"]
    if not isinstance(run_id, str) or not run_id or any(char in run_id for char in "/\\") or run_id in {".", ".."}:
        raise ValueError("invalid generated run id")
    run_root = (root / "runs").resolve()
    workspace = (root / item["workspace"]).resolve()
    expected = root.resolve() / "runs" / run_id / "workspace"
    if workspace != expected or not run_root.is_relative_to(root.resolve()) or not workspace.is_relative_to(run_root):
        raise ValueError("evaluation workspace must remain inside its generated run")
    return workspace


def execution_argv(codex: str, manifest: dict, workspace: Path, prompt: str,
                   windows_sandbox: str | None = None, openai_base_url: str | None = None,
                   service_tier: str | None = None) -> list[str]:
    # Trust only the disposable workspace created by this harness, never a parent.
    trust = "projects." + json.dumps(str(workspace.resolve())) + '.trust_level="trusted"'
    command = [codex, "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules",
               "--sandbox", "workspace-write", "--model", manifest["model"],
               "-c", f"model_reasoning_effort={manifest['reasoning']}",
               "-c", 'approval_policy="never"', "-c", trust]
    if windows_sandbox is not None:
        command += ["-c", f'windows.sandbox="{windows_sandbox}"']
    if openai_base_url is not None:
        command += ["-c", "openai_base_url=" + json.dumps(openai_base_url)]
    if service_tier is not None:
        command += ["-c", "service_tier=" + json.dumps(service_tier), "-c", "features.fast_mode=true"]
    return command + ["--json", prompt]


@contextlib.contextmanager
def run_lock(root: Path):
    with (root / ".run.lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError(f"another evaluation is using {root}") from error
        yield


def new_attempt(source: Path, manifest: dict) -> Path:
    reject_snapshot_links(source / "inputs")
    root = Path(tempfile.mkdtemp(prefix=f"{source.name}-retry-", dir=source.parent))
    shutil.copytree(source / "inputs", root / "inputs")
    retry = {**manifest, "attempt_id": uuid.uuid4().hex, "blind_packet_version": 3, "runs": []}
    if "rubric_sha256" not in retry:
        rubric = root / "inputs" / "rubric.json"
        shutil.copyfile(RUBRIC, rubric)
        retry["rubric_sha256"] = file_sha256(rubric)
    for item in manifest["runs"]:
        run_dir = generated_workspace(root, item).parent
        run_dir.mkdir(parents=True)
        prompt = run_dir / "prompt.txt"
        shutil.copyfile(source / item["prompt"], prompt)
        run_item = item.copy()
        if "prompt_sha256" not in run_item:
            run_item["prompt_sha256"] = file_sha256(prompt)
        retry["runs"].append(run_item)
    errors = snapshot_errors(root, retry)
    if errors:
        raise ValueError("; ".join(errors))
    write_json(root / "manifest.json", retry)
    return root


def run(args: argparse.Namespace) -> int:
    root = args.run_dir.resolve()
    manifest = read_json(root / "manifest.json")
    errors = snapshot_errors(root, manifest)
    if errors:
        raise ValueError("; ".join(errors))
    selected_codex = getattr(args, "codex_bin", None)
    codex, git = shutil.which(str(selected_codex) if selected_codex else "codex"), shutil.which("git")
    if not codex or not git:
        raise RuntimeError("codex and git must be available on PATH")
    codex_version = subprocess.check_output([codex, "--version"], text=True, encoding="utf-8").strip()
    policy = {"codex_binary": str(Path(codex).resolve()), "codex_version": codex_version,
              "windows_sandbox": getattr(args, "windows_sandbox", None),
              "jobs": getattr(args, "jobs", 1), "sandbox": "workspace-write",
              "approval_policy": "never", "trust": "generated-workspace-only"}
    if getattr(args, "openai_base_url", None) is not None:
        policy["openai_base_url"] = args.openai_base_url
    if getattr(args, "service_tier", None) is not None:
        policy["service_tier"] = args.service_tier
    if args.rerun:
        policy_path = root / "execution-policy.json"
        if policy_path.exists() and read_json(policy_path) != policy:
            raise ValueError("execution policy changed; prepare a fresh run directory")
        root = new_attempt(root, manifest)
        manifest = read_json(root / "manifest.json")
    print(f"RUN_DIR={root}", flush=True)
    with run_lock(root):
        current_policy = root / "execution-policy.json"
        if current_policy.exists() and read_json(current_policy) != policy:
            raise ValueError("execution policy changed; prepare a fresh run directory")
        write_json(current_policy, policy)
        return execute_runs(root, manifest, codex, git, policy)


def execute_runs(root: Path, manifest: dict, codex: str, git: str, policy: dict) -> int:
    def run_one(item: dict) -> int:
        workspace = generated_workspace(root, item)
        run_root = workspace.parent
        if (run_root / "result.json").exists():
            return int(read_json(run_root / "result.json")["exit_code"] != 0)
        trace = run_root / "trace.jsonl"
        if workspace.exists() or trace.exists() or (run_root / "capture-manifest.json").exists():
            previous = [path for path in run_root.iterdir() if path.name != "prompt.txt" and not path.name.startswith("interrupted-")]
            interrupted = Path(tempfile.mkdtemp(prefix="interrupted-", dir=run_root))
            for path in previous:
                path.rename(interrupted / path.name)
        stage_workspace(root, item, workspace)
        subprocess.run([git, "init", "--quiet"], cwd=workspace, check=True)
        prompt = (root / item["prompt"]).read_text(encoding="utf-8")
        command = execution_argv(codex, manifest, workspace, prompt, policy["windows_sandbox"],
                                 policy.get("openai_base_url"), policy.get("service_tier"))
        started = time.monotonic()
        with trace.open("w", encoding="utf-8") as stream:
            completed = subprocess.run(command, cwd=workspace, stdin=subprocess.DEVNULL,
                                       stdout=stream, stderr=subprocess.PIPE, text=True,
                                       encoding="utf-8", errors="replace", check=False)
        write_json(run_root / "result.json", {
            "schema_version": 1, "exit_code": completed.returncode,
            "stderr": completed.stderr[-4000:], "argv": command[1:-1],
            "elapsed_seconds": round(time.monotonic() - started, 3)
        })
        print(f"FINISHED={item['run_id']} EXIT={completed.returncode}", flush=True)
        return int(completed.returncode != 0)

    with concurrent.futures.ThreadPoolExecutor(max_workers=policy["jobs"]) as pool:
        failures = sum(pool.map(run_one, manifest["runs"]))
    print(f"RUN_FAILURES={failures}")
    return 1 if failures else 0


def verify_capture_png(path: Path) -> None:
    with path.open("rb") as stream:
        if stream.read(8) == b"\x89PNG\r\n\x1a\n":
            remaining = path.stat().st_size - 8
            first, has_pixels = True, False
            while remaining >= 12:
                length, kind = struct.unpack(">I4s", stream.read(8))
                if length > remaining - 12:
                    break
                data = stream.read(length)
                crc = stream.read(4)
                if crc != struct.pack(">I", zlib.crc32(data, zlib.crc32(kind))):
                    break
                if first and (kind != b"IHDR" or length != 13 or not all(struct.unpack(">II", data[:8]))):
                    break
                first = False
                remaining -= length + 12
                if kind == b"IDAT" and length:
                    has_pixels = True
                if kind == b"IEND":
                    if length == 0 and remaining == 0 and has_pixels:
                        return
                    break
    raise ValueError("capture requires an intact PNG image")


def capture_evidence(run_root: Path, input_hashes: set[str]) -> list[tuple[Path, str, dict]]:
    for origin, folder in (("parent", run_root), ("workspace", run_root / "workspace")):
        manifest = relative_path(folder, "capture-manifest.json")
        if manifest.exists():
            break
    else:
        return []
    data = read_json(manifest)
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1 or not isinstance(data.get("captures"), list):
        raise ValueError("capture manifest requires schema_version 1 and a captures list")
    shots = []
    seen = set()
    seen_views = set()
    for entry in data["captures"]:
        if not isinstance(entry, dict) or entry.get("source") not in ("browser", "viewer"):
            raise ValueError("each capture must declare a browser or viewer source")
        source = relative_path(folder, entry.get("path"))
        if source in seen or source.suffix.lower() != ".png" or not source.is_file():
            raise ValueError("capture requires a distinct, existing relative PNG file")
        seen.add(source)
        viewport, state = entry.get("viewport"), entry.get("state")
        if not isinstance(viewport, dict) or any(type(viewport.get(key)) is not int or viewport[key] <= 0 for key in ("width", "height")):
            raise ValueError("capture viewport requires positive integer width and height")
        if not isinstance(state, str) or not state.strip() or len(state) > 160 or any(ord(char) < 32 for char in state):
            raise ValueError("capture state must identify the rendered state")
        if any(token in state.lower() for token in ("control", "treatment", "genscaff", "workspace", "prompt.txt", "/", "\\")):
            raise ValueError("capture state contains an internal identifier or path")
        view = (state.strip(), viewport["width"], viewport["height"])
        if view in seen_views:
            raise ValueError("each capture must have a distinct state and viewport")
        seen_views.add(view)
        verify_capture_png(source)
        content_hash = file_sha256(source)
        if "sha256" in entry and entry["sha256"] != content_hash:
            raise ValueError("capture does not match its declared SHA-256")
        if content_hash in input_hashes:
            raise ValueError("a supplied fixture cannot be submitted as a render capture")
        metadata = {"origin": origin, "source": entry["source"], "state": state,
                    "viewport": {key: viewport[key] for key in ("width", "height")}, "sha256": content_hash}
        shots.append((source, content_hash, metadata))
    return shots


def artifact_summary(run_root: Path, *, version: int, ignored_dirs: set[str], input_hashes: set[str]) -> tuple[dict, list]:
    workspace = (run_root / "workspace").resolve()
    files = []
    for current, directories, names in os.walk(workspace):
        directories[:] = [name for name in directories if name not in ignored_dirs]
        for name in names:
            path = Path(current) / name
            if path.is_file() and path.resolve().is_relative_to(workspace):
                files.append(path.relative_to(workspace).as_posix())
    files.sort()
    counts = collections.Counter(Path(name).suffix.lower() or "[no-extension]" for name in files)
    result = read_json(run_root / "result.json") if (run_root / "result.json").is_file() else {"exit_code": None}
    summary = {"exit_code": result.get("exit_code"), "file_type_counts": dict(sorted(counts.items()))}
    digest = hashlib.sha256()
    shots = []
    for name in files:
        path = workspace / name
        screenshot = version < 3 and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        if version >= 2 or screenshot:
            content_hash = file_sha256(path)
            if version >= 2:
                digest.update(name.encode() + b"\0" + bytes.fromhex(content_hash))
            if screenshot:
                shots.append((path, content_hash, {}))
    if version == 3:
        shots = capture_evidence(run_root, input_hashes)
        for _, _, metadata in shots:
            digest.update(json.dumps(metadata, sort_keys=True).encode() + b"\0")
    if version >= 2:
        summary["artifacts_sha256"] = digest.hexdigest()
    return summary, shots


def paired_runs(manifest: dict):
    by_pair: dict[str, list[dict]] = {}
    for item in manifest["runs"]:
        by_pair.setdefault(item["pair_id"], []).append(item)
    for pair_id, items in sorted(by_pair.items()):
        if len(items) != 2 or {item["condition"] for item in items} != {"control", "treatment"}:
            raise ValueError(f"pair must contain two conditions: {pair_id}")
        ordered = sorted(items, key=lambda item: item["condition"])
        identity = f"{manifest['attempt_id']}:{pair_id}" if "attempt_id" in manifest else pair_id
        if stable_int(identity, "v2") % 2:
            ordered.reverse()
        yield hashlib.sha256(identity.encode()).hexdigest()[:12], ordered


def evaluation_rubric(root: Path, manifest: dict) -> dict:
    return read_json(root / "inputs" / "rubric.json" if "rubric_sha256" in manifest else RUBRIC)


def human_sample(packet_ids, rubric: dict) -> set[str]:
    count = math.ceil(len(packet_ids) * rubric["human_review_pair_fraction"])
    return set(sorted(packet_ids, key=lambda packet_id: stable_int(packet_id, "human"))[:count])


def review_packets(root: Path, manifest: dict, version: int, *, publish: bool) -> tuple[list, dict]:
    if version not in (1, 2, 3) or ("blind_packet_version" in manifest and version != manifest["blind_packet_version"]):
        raise ValueError(f"unsupported blind packet version: {version}")
    ignored_dirs = {".git", ".agents"}
    if version >= 2 or "attempt_id" in manifest:
        ignored_dirs.update({"node_modules", ".next", "__pycache__"})
    packets = []
    assignments = {}
    for pair_key, ordered in paired_runs(manifest):
        sides = [
            artifact_summary(generated_workspace(root, item).parent, version=version, ignored_dirs=ignored_dirs,
                             input_hashes=set(manifest.get("pilot_fixtures", {}).get(item["case_id"], {}).values()))
            for item in ordered
        ]
        packet_id = pair_key
        if version >= 2:
            identity = [pair_key, *[(side["exit_code"], side["artifacts_sha256"]) for side, _ in sides]]
            packet_id = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:12]
        packet = {"packet_id": packet_id}
        for side, (summary, shots) in zip(("left", "right"), sides):
            summary["screenshots"] = []
            if version == 3:
                summary["captures"] = []
            for index, (source, expected_hash, metadata) in enumerate(shots, start=1):
                name = f"assets/{packet_id}/{side}-{index}{source.suffix.lower()}"
                target = relative_path(root, "blind/" + name)
                if publish:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                if not target.is_file() or file_sha256(target) != expected_hash:
                    raise ValueError(f"blind screenshot is missing or changed: {name}; regenerate the packets")
                summary["screenshots"].append(name)
                if version == 3:
                    summary["captures"].append({**metadata, "path": name})
            packet[side] = summary
        packets.append(packet)
        assignments[packet_id] = ordered
    if version == 1 and "attempt_id" not in manifest:
        rubric = {"human_review_pair_fraction": 0.2}
    else:
        rubric = evaluation_rubric(root, manifest)
    sample = human_sample([p["packet_id"] for p in packets], rubric)
    for packet in packets:
        packet["human_review_required"] = packet["packet_id"] in sample
    return packets, assignments


def blind(args: argparse.Namespace) -> int:
    root = args.run_dir.resolve()
    manifest = read_json(root / "manifest.json")
    packet_path = root / "blind" / "packets.json"
    saved = read_json(packet_path) if packet_path.is_file() else {}
    version = manifest.get("blind_packet_version", 2)
    if version == 2 and saved.get("schema_version") == 1:
        try:
            packets, assignments = review_packets(root, manifest, 1, publish=False)
            if packets == saved["packets"]:
                version = 1
        except (OSError, ValueError):
            pass
    if version != 1:
        packets, assignments = review_packets(root, manifest, version, publish=True)
    for packet_id, (left, right) in assignments.items():
        write_json(root / "private" / f"{packet_id}.json", {"left": left["condition"], "right": right["condition"], "pair_id": left["pair_id"]})
    write_json(packet_path, {"schema_version": version, "packets": packets})
    print(f"BLIND_PACKETS={len(packets)}")
    return 0


def valid_judgment(value: dict, rubric: dict | None = None) -> bool:
    if not isinstance(value, dict) or value.get("winner") not in ("left", "right", "tie"):
        return False
    if rubric is None:
        rubric = read_json(RUBRIC)
    low, high = rubric["score_range"]
    for side in ("left", "right"):
        scores = value.get("scores")
        gates = value.get("hard_gates")
        if not isinstance(scores, dict) or not isinstance(scores.get(side), dict):
            return False
        if not isinstance(gates, dict) or not isinstance(gates.get(side), dict):
            return False
        for dimension in rubric["dimensions"]:
            score = scores[side].get(dimension)
            if type(score) is not int or not low <= score <= high:
                return False
        if any(not isinstance(gates[side].get(gate), bool) for gate in rubric["hard_gates"]):
            return False
    return True


def scored_summary(root: Path, manifest: dict, packet_document: dict) -> dict:
    rubric = evaluation_rubric(root, manifest)
    gates = rubric["hard_gates"]
    packets = packet_document["packets"]
    expected, assignments = review_packets(root, manifest, packet_document["schema_version"], publish=False)
    by_id = {packet["packet_id"]: packet for packet in expected}
    if len(packets) != len(expected) or {packet["packet_id"]: packet for packet in packets} != by_id:
        raise ValueError("blind evidence has changed; regenerate the packets and judge the changed pairs")
    rows = []
    for packet in packets:
        packet_id = packet["packet_id"]
        forward_path = root / "judgments" / f"{packet_id}-forward.json"
        swapped_path = root / "judgments" / f"{packet_id}-swapped.json"
        if not forward_path.is_file() or not swapped_path.is_file():
            continue
        forward, swapped = read_json(forward_path), read_json(swapped_path)
        if not valid_judgment(forward, rubric) or not valid_judgment(swapped, rubric):
            raise ValueError(f"invalid judgment: {packet_id}")
        inverted = {"left": "right", "right": "left", "tie": "tie"}[swapped["winner"]]
        conflicts = [
            f"{side}.{gate}"
            for side, opposite in (("left", "right"), ("right", "left"))
            for gate in gates if forward["hard_gates"][side][gate] != swapped["hard_gates"][opposite][gate]
        ]
        disagreement = forward["winner"] != inverted or bool(conflicts)
        human_path = root / "judgments" / f"{packet_id}-human.json"
        human = read_json(human_path) if human_path.is_file() else None
        if human is not None and not valid_judgment(human, rubric):
            raise ValueError(f"invalid human judgment: {packet_id}")
        winner = human.get("winner") if human else (None if disagreement else forward["winner"])
        chosen = human if human else forward
        private = read_json(root / "private" / f"{packet_id}.json")
        left, right = assignments[packet_id]
        if (private["pair_id"], private["left"], private["right"]) != (left["pair_id"], left["condition"], right["condition"]):
            raise ValueError(f"judgment sides do not match the prepared pair: {packet_id}")
        by_condition = {private[side]: side for side in ("left", "right")}
        condition_winner = None if winner is None else ("tie" if winner == "tie" else private[winner])
        row = {"packet_id": packet_id, "winner": condition_winner, "judge_disagreement": disagreement, "human_adjudicated": bool(human)}
        if conflicts:
            row["hard_gate_disagreements"] = conflicts
        for condition in ("control", "treatment"):
            side = by_condition[condition]
            resolved_gates = chosen["hard_gates"][side].copy()
            if conflicts and not human:
                opposite = "right" if side == "left" else "left"
                for gate in gates:
                    resolved_gates[gate] &= swapped["hard_gates"][opposite][gate]
            row[condition] = {
                "hard_gate_pass": all(resolved_gates[gate] for gate in gates),
                "scores": chosen["scores"][side],
            }
            if "no_fabricated_friction" in gates:
                row[condition]["fabricated_friction"] = not resolved_gates["no_fabricated_friction"]
        rows.append(row)
    aggregates = {}
    for condition in ("control", "treatment"):
        available = [row[condition] for row in rows]
        aggregates[condition] = {
            "hard_gate_pass_rate": sum(item["hard_gate_pass"] for item in available) / len(available) if available else None,
            "mean_scores": {dimension: (sum(item["scores"][dimension] for item in available) / len(available) if available else None) for dimension in rubric["dimensions"]},
        }
        if "no_fabricated_friction" in gates:
            aggregates[condition]["fabricated_friction_count"] = sum(item["fabricated_friction"] for item in available)
    summary = {"schema_version": 1, "suite": manifest["suite"], "comparison": manifest.get("comparison", "no-skill"), "pairs_scored": len(rows), "aggregates": aggregates, "results": rows}
    if "baseline_skill_name" in manifest:
        summary["baseline_skill_name"] = manifest["baseline_skill_name"]
    if "comparison_rubric" in manifest:
        summary["comparison_rubric"] = manifest["comparison_rubric"]
    return summary


def score(args: argparse.Namespace) -> int:
    root = args.run_dir.resolve()
    manifest = read_json(root / "manifest.json")
    packet_document = read_json(root / "blind" / "packets.json")
    summary = scored_summary(root, manifest, packet_document)
    write_json(root / "summary.json", summary)
    print(f"SCORED_PAIRS={summary['pairs_scored']}")
    return 0


def validate(args: argparse.Namespace) -> int:
    root = args.run_dir.resolve()
    errors = []
    manifest = read_json(root / "manifest.json")
    suite = manifest.get("suite")
    if suite not in {"pr", "release", "pilot"}:
        raise ValueError(f"unsupported evaluation suite: {suite}")
    expected = 2 * len(manifest.get("pilot_fixtures") or {}) if suite == "pilot" else (16 if suite == "pr" else 120)
    if len(manifest.get("runs", [])) != expected:
        errors.append(f"expected {expected} runs")
    if any(item.get("condition") not in {"control", "treatment"} for item in manifest.get("runs", [])):
        errors.append("invalid condition")
    errors.extend(snapshot_errors(root, manifest))
    run_ids = set()
    for item in manifest.get("runs", []):
        if item["run_id"] in run_ids:
            errors.append(f"duplicate run: {item['run_id']}")
        run_ids.add(item["run_id"])
        result_path = generated_workspace(root, item).parent / "result.json"
        if not result_path.is_file():
            errors.append(f"missing run result: {item['run_id']}")
        elif read_json(result_path).get("exit_code") != 0:
            errors.append(f"run failed: {item['run_id']}")
    blind_path = root / "blind" / "packets.json"
    packet_list = []
    if blind_path.is_file():
        packet_document = read_json(blind_path)
        serialized = json.dumps(packet_document)
        if packet_document.get("schema_version") == 3:
            serialized = serialized.replace('"origin": "workspace"', "")
        forbidden = ("control", "treatment", str(root), "workspace", "prompt.txt")
        if any(value in serialized for value in forbidden):
            errors.append("blind packet leaks condition or internal path")
        expected_pairs = expected // 2
        packet_list = packet_document.get("packets", [])
        if len(packet_list) != expected_pairs:
            errors.append(f"expected {expected_pairs} blind packets")
        if packet_document.get("schema_version") == 3:
            for packet in packet_list:
                try:
                    views = [{(c["state"], c["viewport"]["width"], c["viewport"]["height"]) for c in packet[side]["captures"]}
                             for side in ("left", "right")]
                except (KeyError, TypeError):
                    views = [set(), set()]
                if not views[0].intersection(views[1]):
                    errors.append("visual pairs require at least one shared captured viewport and state")
                elif suite == "pilot" and views[0] != views[1]:
                    errors.append("pilot requires identical captured viewports and states on both sides")
    else:
        errors.append("missing blind packets")
    summary_path = root / "summary.json"
    if not summary_path.is_file():
        errors.append("missing score summary")
    elif blind_path.is_file():
        try:
            recorded = read_json(summary_path)
            summary = scored_summary(root, manifest, packet_document)
            if any(recorded.get(key) != value for key, value in summary.items()):
                errors.append("score summary is stale; score the current judgments again")
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(f"cannot verify score summary: {error}")
            summary = {}
        packets = {packet["packet_id"]: packet for packet in packet_list}
        for row in summary.get("results", []):
            if row.get("judge_disagreement") and not row.get("human_adjudicated"):
                errors.append(f"human adjudication required: {row.get('packet_id')}")
            if packets.get(row.get("packet_id"), {}).get("human_review_required") and not row.get("human_adjudicated"):
                errors.append(f"sampled human review required: {row.get('packet_id')}")
        expected_pairs = expected // 2
        if summary.get("pairs_scored") != expected_pairs:
            errors.append(f"expected {expected_pairs} scored pairs")
        treatment = summary.get("aggregates", {}).get("treatment", {})
        control = summary.get("aggregates", {}).get("control", {})
        if summary.get("suite") == "pr" and summary.get("pairs_scored") == 8:
            if treatment.get("hard_gate_pass_rate") != 1.0:
                errors.append("PR treatment contains a hard-gate failure")
        if summary.get("suite") == "release" and summary.get("pairs_scored") == 60:
            if treatment["hard_gate_pass_rate"] < 0.95:
                errors.append("treatment hard-gate pass rate is below 95%")
            if treatment["hard_gate_pass_rate"] + 0.05 < control["hard_gate_pass_rate"]:
                errors.append("treatment hard-gate pass rate trails control by more than 5 percentage points")
            if treatment["fabricated_friction_count"]:
                errors.append("treatment contains FABRICATED_FRICTION")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("EVAL_RUN_VALID")
    return 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description="Prepare, run, blind, score, and validate Genscaff evaluations")
    commands = root.add_subparsers(dest="command", required=True)
    p = commands.add_parser("prepare")
    p.add_argument("--suite", choices=("pr", "release", "pilot"), required=True)
    p.add_argument("--case", nargs="+", action="extend", metavar="CASE_ID", help="select pilot cases with fixed starting fixtures")
    p.add_argument("--model", required=True)
    p.add_argument("--reasoning", choices=("low", "medium", "high", "xhigh", "max", "ultra"), required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--baseline-skill", type=Path, help="compare an immutable snapshot of an older skill against the current skill instead of a no-skill control")
    p.add_argument("--baseline-skill-name", help="pilot control skill name used in its prompt and installation directory (default: genscaff)")
    p.set_defaults(func=prepare)
    p = commands.add_parser("run")
    p.add_argument("--run-dir", type=Path, required=True)
    p.add_argument("--rerun", action="store_true", help="run a fresh sibling attempt using the frozen inputs; use the printed RUN_DIR for subsequent commands")
    p.add_argument("--codex-bin", type=Path, help="explicit Codex executable; recorded with its version for reproducible runtime selection")
    p.add_argument("--openai-base-url", help="explicit API route shared by both arms and locked on resume; user config remains ignored")
    p.add_argument("--service-tier", choices=("ultrafast", "priority"), help="explicit Fast service tier shared by both arms and locked on resume")
    p.add_argument("--windows-sandbox", choices=("elevated", "unelevated"), help="explicit native Windows sandbox mode; no global config is changed")
    p.add_argument("--jobs", type=int, choices=(1, 2, 4), default=1, help="concurrent isolated runs")
    p.set_defaults(func=run)
    for name, function in (("blind", blind), ("score", score), ("validate", validate)):
        p = commands.add_parser(name)
        p.add_argument("--run-dir", type=Path, required=True)
        p.set_defaults(func=function)
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        return args.func(args)
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
