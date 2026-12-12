#!/usr/bin/env python3
"""Validate a generated README.md against repository evidence.

Read-only checker: never writes files, never uses the network. Exits
non-zero when any check fails so it can gate the "write after confirmation"
step in the github-readme-creator skill.

Checks:
  1. Required sections present (title, description, quick start,
     installation, usage).
  2. No invented commands -- every fenced code block maps to a real file
     or script in the repo.
  3. Badges match actual repo features (CI badge requires
     .github/workflows/, coverage badge requires test config, etc.).
  4. Internal Markdown links resolve to existing files.
  5. No placeholder text (TODO, PLACEHOLDER, Lorem ipsum, unsubstituted
     template variables like {{TITLE}}).
"""

import os
import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = ("title", "description", "quick start", "installation", "usage")
PLACEHOLDER_TOKENS = ("TODO", "PLACEHOLDER", "Lorem ipsum", "{{", "}}")
BADGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]*)\)")
LINK_RE = re.compile(r"!?\[([^\]]*)\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+[^)]*)?\s*\)")
FENCE_RE = re.compile(r"^```")


class Failure(Exception):
    pass


def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except OSError as e:
        raise Failure(f"cannot read {path}: {e}")


def has_required_sections(text, repo_root):
    lower = text.lower()
    missing = []
    for section in REQUIRED_SECTIONS:
        if section not in lower:
            missing.append(section)
    if missing:
        raise Failure(f"missing required sections: {', '.join(missing)}")


def no_invented_commands(text, repo_root):
    """Every fenced code block should reference a real repo file/script."""
    blocks = re.findall(r"```(?:\w+)?\n(.*?)```", text, re.S)
    for block in blocks:
        first_line = block.strip().splitlines()[0] if block.strip() else ""
        # Heuristic: if the block looks like a shell command, check the
        # first token against repo files.
        tokens = first_line.split()
        if not tokens:
            continue
        cmd = tokens[0].strip("./")
        if cmd and not (repo_root / cmd).exists():
            # Not every code block is a command; only flag obvious ones.
            if first_line.startswith(("$", "#", "npm", "pip", "cargo", "go ", "python", "git ")):
                raise Failure(
                    f"possible invented command: {first_line!r} (no repo file '{cmd}')"
                )


def badges_match_repo(text, repo_root):
    for m in BADGE_RE.finditer(text):
        target = m.group(1)
        if "actions" in target.lower() and not (repo_root / ".github" / "workflows").exists():
            raise Failure(f"CI badge present but .github/workflows/ is missing: {target}")
        if "coverage" in target.lower():
            test_configs = ["pytest.ini", "setup.cfg", "pyproject.toml", "package.json", "Cargo.toml"]
            if not any((repo_root / c).exists() for c in test_configs):
                raise Failure(f"coverage badge present but no test config found: {target}")


def links_resolve(text, repo_root):
    for m in LINK_RE.finditer(text):
        target = m.group(2)
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        if target.lower().startswith(("http://", "https://", "mailto:", "#")):
            continue
        rel = target.split("#")[0].split("?")[0]
        if not (repo_root / rel).exists():
            raise Failure(f"unresolved link: {target}")


def no_placeholders(text):
    for token in PLACEHOLDER_TOKENS:
        if token in text:
            raise Failure(f"placeholder text found: {token}")


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) != 2:
        sys.stderr.write("usage: validate-readme.py <README.md> <repo_root>\n")
        return 1
    readme_path = Path(argv[0]).expanduser().resolve()
    repo_root = Path(argv[1]).expanduser().resolve()

    if not readme_path.is_file():
        sys.stderr.write(f"error: README not found: {readme_path}\n")
        return 1
    if not repo_root.is_dir():
        sys.stderr.write(f"error: repo root not found: {repo_root}\n")
        return 1

    text = read_text(readme_path)
    checks = (
        ("required sections", lambda: has_required_sections(text, repo_root)),
        ("no invented commands", lambda: no_invented_commands(text, repo_root)),
        ("badges match repo", lambda: badges_match_repo(text, repo_root)),
        ("links resolve", lambda: links_resolve(text, repo_root)),
        ("no placeholders", lambda: no_placeholders(text)),
    )

    for name, check in checks:
        try:
            check()
            print(f"[PASS] {name}")
        except Failure as e:
            print(f"[FAIL] {name}: {e}")
            return 1

    print("All README validation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())