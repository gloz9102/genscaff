#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path

from check_skill import MARKETPLACE_PATH, PLUGIN_PATH, REPO_ROOT, files_under, validate

FIXED_TIME = (2026, 1, 1, 0, 0, 0)
SKILL_NAMES = ("genscaff", "genscaff-release-audit")


def archive(output: Path, roots: list[tuple[Path, Path]]) -> str:
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.unlink(missing_ok=True)
    entries = []
    for source, prefix in roots:
        if source.is_file():
            entries.append((prefix, source))
        else:
            entries.extend((prefix / path.relative_to(source), path) for path in files_under(source))
    with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as target:
        for relative, path in sorted(entries, key=lambda pair: pair[0].as_posix()):
            info = zipfile.ZipInfo(relative.as_posix(), FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o644 & 0xffff) << 16
            target.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    os.replace(temporary, output)
    checksum = hashlib.sha256()
    with output.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    digest = checksum.hexdigest()
    output.with_suffix(output.suffix + ".sha256").write_bytes(f"{digest}  {output.name}\n".encode("utf-8"))
    return digest


def verify_plugin_archive(path: Path) -> list[str]:
    errors = []
    with zipfile.ZipFile(path) as source:
        names = set(source.namelist())
        for manifest in (MARKETPLACE_PATH, PLUGIN_PATH / ".codex-plugin/plugin.json"):
            if manifest.as_posix() not in names:
                errors.append(f"{path.name}: missing {manifest.as_posix()}")
        for skill in SKILL_NAMES:
            root = PLUGIN_PATH / "skills" / skill
            for required in ("SKILL.md", "agents/openai.yaml", "LICENSE", "NOTICE"):
                expected = (root / required).as_posix()
                if expected not in names:
                    errors.append(f"{path.name}: missing {expected}")
            skill_file = (root / "SKILL.md").as_posix()
            if skill_file not in names:
                continue
            content = source.read(skill_file).decode("utf-8")
            for target in set(re.findall(r"(?:references|scripts)/[A-Za-z0-9._/-]+", content)):
                expected = (root / target).as_posix()
                if expected not in names:
                    errors.append(f"{path.name}: non-self-contained reference {expected}")
    return errors


def export_revision(repo: Path, revision: str, destination: Path, *, include_evals: bool) -> None:
    git = ["git", "-C", str(repo)]
    commit = subprocess.check_output(
        [*git, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"], text=True
    ).strip()
    paths = [MARKETPLACE_PATH.as_posix(), PLUGIN_PATH.as_posix()]
    if include_evals:
        paths.append("evals")
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "source.zip"
        subprocess.run(
            [*git, "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive", "--format=zip",
             f"--output={snapshot}", commit, "--", *paths], check=True
        )
        with zipfile.ZipFile(snapshot) as source:
            source.extractall(destination)


def comparable_skill_files(root: Path) -> dict[str, bytes]:
    result = {}
    for path in files_under(root):
        data = path.read_bytes()
        if path.suffix.lower() in {".md", ".py", ".yaml", ".yml", ".js", ".json", ".txt"} or path.name in {"LICENSE", "NOTICE"}:
            data = data.replace(b"\r\n", b"\n")
        result[path.relative_to(root).as_posix()] = data
    return result


def validate_run(run: Path, core: Path) -> None:
    import eval_harness

    if eval_harness.validate(argparse.Namespace(run_dir=run)):
        raise ValueError("evaluation run failed validation")
    if comparable_skill_files(run / "inputs" / "genscaff") != comparable_skill_files(core):
        raise ValueError("evaluated skill snapshot differs from the plugin being packaged")


@contextmanager
def publication_lock(output_dir: Path):
    busy = f"another package build is publishing to {output_dir}"
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateMutexW
        create.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
        create.restype = wintypes.HANDLE
        key = hashlib.sha256(os.fsencode(os.path.normcase(output_dir.resolve()))).hexdigest()
        # Only the first process that opens this named object may publish.
        ctypes.set_last_error(0)
        handle = create(None, False, "Global\\Genscaff.Package." + key)
        error = ctypes.get_last_error()
        if not handle:
            raise ctypes.WinError(error)
        try:
            if error == 183:  # ERROR_ALREADY_EXISTS
                raise OSError(busy)
            yield
        finally:
            kernel.CloseHandle(wintypes.HANDLE(handle))
    else:
        import fcntl

        fd = os.open(output_dir, os.O_RDONLY)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise OSError(busy) from error
            yield
        finally:
            os.close(fd)


def publish(staged: Path, output_dir: Path) -> None:
    artifacts = sorted(staged.iterdir())
    backups = staged / "previous"
    backups.mkdir()
    with publication_lock(output_dir):
        for artifact in artifacts:
            target = output_dir / artifact.name
            if os.path.lexists(target):
                backup = backups / target.name
                try:
                    os.link(target, backup, follow_symlinks=False)
                except OSError:
                    shutil.copy2(target, backup, follow_symlinks=False)

        replaced = []
        try:
            for artifact in artifacts:
                target = output_dir / artifact.name
                os.replace(artifact, target)
                replaced.append(target)
        except BaseException:
            unrestored = []
            for target in reversed(replaced):
                backup = backups / target.name
                try:
                    if os.path.lexists(backup):
                        os.replace(backup, target)
                    else:
                        target.unlink(missing_ok=True)
                except OSError:
                    unrestored.append(target.name)
            if unrestored:
                recovery = output_dir / f".genscaff-recovery-{staged.name}"
                backups.rename(recovery)
                raise OSError(f"could not restore {', '.join(unrestored)}. Previous files are in {recovery}")
            raise


def build(source: Path, output_dir: Path, kind: str, eval_run: Path | None) -> None:
    errors = validate(repo_root=source, allow_generated=True)
    if errors:
        raise ValueError("\n".join(errors))
    plugin = source / PLUGIN_PATH
    version = json.loads((plugin / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    archives = [("genscaff-plugin.zip", [(source / MARKETPLACE_PATH, MARKETPLACE_PATH), (plugin, PLUGIN_PATH)])]
    eval_name = f"genscaff-eval-v{version}"
    summary = None
    if kind == "all":
        if eval_run is not None:
            run = eval_run.resolve()
            validate_run(run, plugin / "skills" / "genscaff")
            summary = run / "summary.json"
            roots = [(run, Path(eval_name))]
        else:
            summary = source / "evals" / "baselines" / f"v{version}.json"
            baseline = json.loads(summary.read_text(encoding="utf-8"))
            if not isinstance(baseline, dict) or baseline.get("version") != version:
                raise ValueError(f"evaluation baseline does not match plugin version {version}")
            roots = [(source / "evals", Path(eval_name) / "evals")]
        archives.append((f"{eval_name}.zip", roots))
    output_dir = output_dir.resolve()
    if any(root.is_dir() and output_dir.is_relative_to(root.resolve()) for _, roots in archives for root, _ in roots):
        raise ValueError("the output directory must be outside the files being archived")
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_dir) as directory:
        staged = Path(directory)
        checksums = [(filename, archive(staged / filename, roots)) for filename, roots in archives]
        errors = verify_plugin_archive(staged / "genscaff-plugin.zip")
        if errors:
            raise ValueError("\n".join(errors))
        if summary is not None:
            (staged / f"{eval_name}-summary.json").write_bytes(summary.read_bytes())
        publish(staged, output_dir)
        for filename, digest in checksums:
            print(f"{filename} {digest}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Genscaff plugin and evaluation archives")
    parser.add_argument("--kind", choices=("all", "plugin"), default="all")
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "dist")
    parser.add_argument("--eval-run", type=Path)
    parser.add_argument("--revision", help="package this Git commit or tag (defaults to the working tree)")
    args = parser.parse_args()
    if args.kind == "plugin" and args.eval_run:
        parser.error("--eval-run requires --kind all")
    try:
        if args.revision is None:
            build(REPO_ROOT, args.output_dir, args.kind, args.eval_run)
        else:
            with tempfile.TemporaryDirectory() as directory:
                source = Path(directory)
                export_revision(REPO_ROOT, args.revision, source, include_evals=args.kind == "all" and not args.eval_run)
                build(source, args.output_dir, args.kind, args.eval_run)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
