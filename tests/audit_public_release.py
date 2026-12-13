"""Audit tracked and unignored Git release candidates, not local private files."""

from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_SUFFIXES = {'.dta', '.xlsx', '.xls', '.parquet', '.feather', '.sav', '.rds', '.pkl', '.pickle', '.zip'}
FORBIDDEN_DIRS = {'raw', 'derived', 'private', 'paper', 'submission'}
FORBIDDEN_NAME_TOKENS = ('.env', 'credential', 'secret', 'token', 'id_rsa')
CONTENT_SUFFIXES = {'.csv', '.md', '.txt', '.py', '.yml', '.yaml', '.json'}


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE)


def git_paths(root, *args):
    return {Path(raw.decode("utf-8")).as_posix() for raw in git(root, *args).split(b"\0") if raw}


def check_text(path, text, violations, source):
    if path.suffix.lower() == '.csv':
        header = text.splitlines()[:1]
        if header and re.search(r'(^|,)(firm_id|stockcode|股票代码)(,|$)', header[0], flags=re.I):
            violations.append(f'row-level identifier in {source} CSV header: {path}')
    elif re.search(r'gh[puo]_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_]{20,}', text):
        violations.append(f'potential credential value in {source}: {path}')


def audit(root):
    if Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve() != root.resolve():
        raise ValueError("Run the release audit from this repository's Git checkout")
    tracked = git_paths(root, "ls-files", "--cached", "-z")
    unignored = git_paths(root, "ls-files", "--others", "--exclude-standard", "-z")
    worktree_diff = git_paths(root, "diff", "--name-only", "-z", "--")
    violations = []
    for relative in sorted(tracked | unignored):
        path = Path(relative)
        checkout_path = root / path
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            violations.append(f'forbidden data/archive suffix: {path}')
        if any(part.lower() in FORBIDDEN_DIRS for part in path.parts):
            violations.append(f'forbidden private directory: {path}')
        if any(token in path.name.lower() for token in FORBIDDEN_NAME_TOKENS):
            violations.append(f'forbidden sensitive filename: {path}')
        if checkout_path.is_symlink() or not checkout_path.resolve().is_relative_to(root.resolve()):
            violations.append(f'unsafe symlink in public release candidate: {path}')
            continue
        if path.suffix.lower() in CONTENT_SUFFIXES:
            if checkout_path.is_file():
                check_text(path, checkout_path.read_text(encoding="utf-8", errors="ignore"),
                           violations, "working")
            if relative in tracked and (relative in worktree_diff or not checkout_path.is_file()):
                staged = git(root, "show", f":{relative}").decode("utf-8", errors="ignore")
                check_text(path, staged, violations, "staged")
    return violations


if __name__ == "__main__":
    try:
        violations = audit(ROOT)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"PUBLIC RELEASE AUDIT COULD NOT RUN: {exc}") from exc
    if violations:
        raise SystemExit("PUBLIC RELEASE AUDIT FAILED:\n" +
                         "\n".join(f"- {problem}" for problem in violations))
    print("PASS: release candidates contain no raw archives, row-level IDs, private manuscript files, or token-like credentials.")
