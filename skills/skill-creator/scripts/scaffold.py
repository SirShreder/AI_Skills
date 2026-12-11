#!/usr/bin/env python3
"""Scaffold a new Cline skill directory."""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_EXISTS = 2
EXIT_TEMPLATE = 3
EXIT_VALIDATOR = 4

PLACEHOLDERS = ("{{SKILL_NAME}}", "{{SKILL_TITLE}}", "{{SKILL_DESCRIPTION}}")
PLACEHOLDER_RE = re.compile(r"\{\{SKILL_(?:NAME|TITLE|DESCRIPTION)\}\}")
NAME_RE = re.compile(r"[a-z0-9-]+")
OPTIONAL_DIRS = (
    ("with_docs", "docs"),
    ("with_scripts", "scripts"),
    ("with_templates", "templates"),
)


def err(msg):
    sys.stderr.write(f"error: {msg}\n")


def resolve_path(value):
    return Path(value).expanduser().resolve()


def path_exists(path):
    return path.exists(follow_symlinks=False)


def validate_name(name):
    problems = []
    if not NAME_RE.fullmatch(name):
        problems.append(
            "name must contain only lowercase ASCII letters, digits, and hyphens"
        )
    if not 1 <= len(name) <= 64:
        problems.append("name length must be between 1 and 64 characters")
    if name.startswith("-"):
        problems.append("name must not start with a hyphen")
    if name.endswith("-"):
        problems.append("name must not end with a hyphen")
    if "--" in name:
        problems.append("name must not contain consecutive hyphens")
    return problems


def validate_description(desc):
    problems = []
    if not 1 <= len(desc.strip()) <= 1024:
        problems.append(
            "description length must be between 1 and 1024 characters "
            "after stripping whitespace"
        )
    if "<" in desc or ">" in desc:
        problems.append('description must not contain "<" or ">"')
    if "Use when" not in desc:
        problems.append('description must contain the substring "Use when"')
    if "Do not use" not in desc:
        problems.append('description must contain the substring "Do not use"')
    return problems


def derive_title(name):
    return " ".join(w[:1].upper() + w[1:] for w in name.split("-") if w)


def missing_placeholders(template):
    found = set(PLACEHOLDER_RE.findall(template))
    return [ph for ph in PLACEHOLDERS if ph not in found]


def render_skill_md(template, name, title, description):
    desc = description.replace("\r\n", "\n").replace("\r", "\n")
    desc = desc.strip().replace("\n", "\n  ")
    values = {
        "{{SKILL_NAME}}": name,
        "{{SKILL_TITLE}}": title,
        "{{SKILL_DESCRIPTION}}": desc,
    }
    content = PLACEHOLDER_RE.sub(lambda m: values[m.group(0)], template)
    return content if content.endswith("\n") else content + "\n"


def write_skeleton(target, content, optional_dirs):
    if path_exists(target):
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
        else:
            target.unlink()
    target.mkdir(parents=True)
    (target / "SKILL.md").write_text(content, encoding="utf-8", newline="\n")
    for d in optional_dirs:
        (target / d).mkdir()


def forward(stream, text, prefix):
    for line in text.splitlines():
        stream.write(f"{prefix}{line}\n")
    stream.flush()


def run_validator(validator, target):
    try:
        proc = subprocess.run(
            [sys.executable, validator, "--path", target, "--stage", "scaffold"],
            capture_output=True,
            text=True,
        )
    except OSError as e:
        err(f"could not run validator: {e}")
        return EXIT_VALIDATOR

    forward(sys.stdout, proc.stdout, "[validate] ")
    forward(sys.stderr, proc.stderr, "[validate] ")

    if proc.returncode == 0:
        sys.stdout.write("Validator result: pass\n")
        return EXIT_OK
    sys.stdout.write("Validator result: fail\n")
    return EXIT_VALIDATOR


def build_parser():
    p = argparse.ArgumentParser(description="Create a new Cline skill skeleton.")
    p.add_argument("--name", required=True)
    p.add_argument("--description", required=True)
    p.add_argument("--with-docs", action="store_true")
    p.add_argument("--with-scripts", action="store_true")
    p.add_argument("--with-templates", action="store_true")
    p.add_argument("--title", default=None)
    p.add_argument("--skills-root", required=True)
    p.add_argument("--template-dir", default=None)
    p.add_argument("--validator", default=None)
    p.add_argument("--no-validator", action="store_true")
    p.add_argument("--force", action="store_true")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    script_dir = Path(__file__).resolve().parent

    problems = validate_name(args.name) + validate_description(args.description)
    if problems:
        for prob in problems:
            err(prob)
        return EXIT_INVALID

    skills_root = resolve_path(args.skills_root)
    template_dir = resolve_path(args.template_dir or script_dir.parent / "templates")
    validator = resolve_path(args.validator or script_dir / "validate.py")

    template_path = template_dir / "SKILL.md.tmpl"
    try:
        template = template_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        err(f"cannot read template {template_path}: {e}")
        return EXIT_TEMPLATE

    missing = missing_placeholders(template)
    for ph in missing:
        err(f"template {template_path} is missing placeholder {ph}")
    if missing:
        return EXIT_TEMPLATE

    target = skills_root / args.name
    if path_exists(target) and not args.force:
        err(f"target directory already exists: {target} (use --force to overwrite)")
        return EXIT_EXISTS

    title = args.title if args.title is not None else derive_title(args.name)
    content = render_skill_md(template, args.name, title, args.description)
    optional_dirs = [d for attr, d in OPTIONAL_DIRS if getattr(args, attr)]

    try:
        write_skeleton(target, content, optional_dirs)
    except OSError as e:
        err(f"filesystem operation failed: {e}")
        return EXIT_INVALID

    out = sys.stdout
    out.write(f"Created skill '{args.name}' at {target}\n")
    out.write("Wrote SKILL.md\n")
    for d in optional_dirs:
        out.write(f"Created {d}/\n")
    out.flush()

    if args.no_validator:
        out.write("Validator: skipped (--no-validator)\n")
        return EXIT_OK

    if not validator.is_file():
        sys.stderr.write(f"validator not found at {validator}; skipping\n")
        return EXIT_OK

    return run_validator(validator, target)


if __name__ == "__main__":
    sys.exit(main())
