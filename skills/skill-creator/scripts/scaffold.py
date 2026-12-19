#!/usr/bin/env python3
"""Scaffold a new agent skill directory.

An agent skill is a directory that contains a required SKILL.md plus optional
references/, scripts/ and assets/ subdirectories. This script creates that
skeleton from assets/SKILL.md.tmpl and then runs validate.py on it.

Workflow:
    1. Validate --name, --description and --title before touching the disk,
       so bad input fails fast without invoking the validator.
    2. Read SKILL.md.tmpl from the template directory (default: assets/)
       and confirm it holds all three placeholders (SKILL_NAME, SKILL_TITLE,
       SKILL_DESCRIPTION).
    3. Refuse to overwrite an existing target unless --force is given.
    4. Build the skill in a hidden staging directory and swap it into place.
    5. Run validate.py with "--stage scaffold" and report its verdict.

--check-name mode:
    With --check-name <name> the script only reports whether
    <skills-root>/<name> is free. It validates the name, prints
    "free: <path>" or "exists: <path>", and never writes anything or invokes
    the validator. --description is not required in this mode. Run it once
    per root; the caller combines the two verdicts.

Architecture decisions made during design:
    * The script writes only SKILL.md and the optional directories the
      caller asked for. It never creates evals/ from scratch; the calling
      agent owns that directory because only it knows the manifest contents.
      With --force an existing evals/evals.json is carried over into the new
      tree, which creates evals/ only for that copy.
    * --skills-root is required and has no default, and there is no --scope
      option. A fallback location would be a second source of truth for the
      write path and could silently write somewhere the caller did not mean.
    * The name, description and title rules intentionally duplicate
      validate.py (name rules and Group B). Changing one copy means changing
      the other.
    * With --force, the new skill is built next to the old one and swapped
      in only once complete, so a failed write never destroys the old copy.
    * Placeholders are substituted in a single pass, so a description that
      contains a literal placeholder string is left alone.
    * argparse usage errors exit 1 (not argparse's default 2), so exit code
      2 always means "target directory already exists".

Exit codes:
    0  success (validator passed, was skipped, or was not found), or the
       --check-name target is free
    1  invalid input or a filesystem error
    2  target directory already exists (with --check-name: the name is taken)
    3  template unreadable or missing a placeholder
    4  validator ran and exited non-zero

Requires Python 3.12 or newer (Path.exists(follow_symlinks=...)); written
to run unchanged on 3.14.
"""

import argparse
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

# Process exit codes. Kept as named constants because callers (agents)
# branch on them; see the module docstring for their meanings.
EXIT_OK = 0  # success, or validator skipped/not found
EXIT_INVALID = 1  # bad name/description, usage error, filesystem error
EXIT_EXISTS = 2  # target exists and --force was not given
EXIT_TEMPLATE = 3  # template unreadable or missing a placeholder
EXIT_VALIDATOR = 4  # validator ran and exited non-zero

# Placeholder tokens that SKILL.md.tmpl must contain, in the order they are
# reported when missing. Format: literal "{{NAME}}" strings.
PLACEHOLDERS = ("{{SKILL_NAME}}", "{{SKILL_TITLE}}", "{{SKILL_DESCRIPTION}}")

# Matches any one placeholder token. Used for a single-pass substitution so
# that substituted text is never rescanned (a description may legitimately
# contain "{{SKILL_NAME}}"), and to find which placeholders a template has.
PLACEHOLDER_RE = re.compile(r"\{\{SKILL_(?:NAME|TITLE|DESCRIPTION)\}\}")

# Matches a whole HTML comment on its own lines, including one newline on
# each side. Used to strip the authoring comment from SKILL.md.tmpl so it
# never reaches a generated SKILL.md. Non-greedy, so each match stops at
# the first "-->".
AUTHORING_COMMENT_RE = re.compile(r"\r?\n<!--.*?-->\r?\n", re.DOTALL)

# Characters allowed in a skill name: lowercase ASCII letters, digits and
# hyphens. Applied with fullmatch(); an anchored "^...$" pattern would let a
# name with a trailing newline slip through. Hyphen placement and length are
# checked separately so every failed rule can be reported at once.
NAME_RE = re.compile(r"[a-z0-9-]+")

# Optional subdirectories: (argparse attribute, directory name). Only the
# ones the caller requested are created; evals/ is never an optional
# directory (it is only carried over under --force, see write_skeleton).
OPTIONAL_DIRS = (
    ("with_references", "references"),
    ("with_scripts", "scripts"),
    ("with_assets", "assets"),
)


class ArgParser(argparse.ArgumentParser):
    """Argument parser whose usage errors exit with EXIT_INVALID.

    argparse exits with status 2 by default, which would collide with
    EXIT_EXISTS. The message text stays the standard argparse wording.
    """

    def error(self, message):
        """Print usage and the standard error line, then exit with 1.

        Args:
            message: Description of the usage problem from argparse.

        Side effects:
            Writes to stderr and terminates the process via sys.exit().
        """
        self.print_usage(sys.stderr)
        sys.stderr.write(f"{self.prog}: error: {message}\n")
        sys.exit(EXIT_INVALID)


def err(msg):
    """Write one error line to stderr.

    Args:
        msg: Message text without a prefix.

    Side effects:
        Writes "error: <msg>" to stderr; the prefix lets callers grep.
    """
    sys.stderr.write(f"error: {msg}\n")


def resolve_path(value):
    """Expand "~" and resolve a path to an absolute one.

    Args:
        value: A path string or Path.

    Returns:
        The absolute, resolved Path. All paths shown to the user go through
        this so they are absolute.
    """
    return Path(value).expanduser().resolve()


def path_exists(path):
    """Report whether anything exists at a path, including a broken symlink.

    Args:
        path: The Path to test.

    Returns:
        True if the path exists or is a symlink, even a dangling one.
    """
    return path.exists(follow_symlinks=False)


def validate_name(name):
    """Check a skill name against every naming rule.

    Duplicates the name rules in validate.py (A3 and A4); keep both in sync.

    Args:
        name: The proposed skill name.

    Returns:
        A list of human-readable problems, empty if the name is valid. All
        failed rules are reported together so the caller can fix them at once.
    """
    problems = []
    # fullmatch, not match: "abc\n" must be rejected.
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
    """Check a skill description against every description rule.

    Duplicates validate.py Group B on purpose, so this script can fail fast
    without invoking the validator on invalid input.

    Args:
        desc: The proposed description text.

    Returns:
        A list of human-readable problems, empty if the description is valid.
    """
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


def validate_title(title):
    """Check a --title value before it is substituted into the template.

    The title becomes the H1 heading of the generated SKILL.md, so line
    breaks are rejected (they would inject body content) and the length and
    character rules mirror validate_description.

    Args:
        title: The title text as passed by the caller.

    Returns:
        A list of human-readable problems, empty if the title is valid.
    """
    problems = []
    if not 1 <= len(title.strip()) <= 256:
        problems.append(
            "title length must be between 1 and 256 characters "
            "after stripping whitespace"
        )
    if "<" in title or ">" in title:
        problems.append('title must not contain "<" or ">"')
    if "\n" in title or "\r" in title:
        problems.append("title must not contain line breaks")
    return problems


def derive_title(name):
    """Build a human-readable title from a skill name.

    Args:
        name: A kebab-case skill name, e.g. "docker-healthcheck".

    Returns:
        The name split on hyphens, each word capitalised, joined by spaces,
        e.g. "Docker Healthcheck".
    """
    return " ".join(w[:1].upper() + w[1:] for w in name.split("-") if w)


def check_name(name, skills_root):
    """Report whether a skill name is free under a skills root.

    Args:
        name: The proposed skill name.
        skills_root: The skills root whose <name>/ entry is tested.

    Returns:
        EXIT_INVALID when the name fails a naming rule or the root does not
        exist, EXIT_EXISTS when something already sits at
        <skills_root>/<name>, EXIT_OK when the name is free.

    Side effects:
        Prints "exists: <path>" or "free: <path>" to stdout, or the problems
        to stderr. Never writes anything and never runs the validator.
    """
    problems = validate_name(name)
    if problems:
        for prob in problems:
            err(prob)
        return EXIT_INVALID
    # A missing root must not read as "every name is free": scaffold would
    # happily create the mistyped root later, so report it here instead.
    if not skills_root.is_dir():
        err(f"skills root does not exist: {skills_root}")
        return EXIT_INVALID
    target = skills_root / name
    if path_exists(target):
        sys.stdout.write(f"exists: {target}\n")
        return EXIT_EXISTS
    sys.stdout.write(f"free: {target}\n")
    return EXIT_OK


def missing_placeholders(template):
    """List the required placeholders absent from a template.

    Args:
        template: The template text.

    Returns:
        The missing placeholders, in PLACEHOLDERS order. The check looks at
        the template only; substituted output is never scanned, because a
        description may legitimately contain a placeholder string.
    """
    found = set(PLACEHOLDER_RE.findall(template))
    return [ph for ph in PLACEHOLDERS if ph not in found]


def render_skill_md(template, name, title, description):
    """Substitute name, title and description into the template.

    Args:
        template: Template text containing all three placeholders.
        name: The skill name.
        title: The human-readable title.
        description: The raw description text.

    Returns:
        The finished SKILL.md text, newline-terminated.
    """
    # Strip the template's authoring comment so it never reaches a
    # generated SKILL.md, whichever path produced the file.
    template = AUTHORING_COMMENT_RE.sub("", template)
    # Normalise CRLF/CR first so the YAML stays valid on every platform.
    desc = description.replace("\r\n", "\n").replace("\r", "\n")
    # Indent continuation lines so they stay inside the folded scalar
    # ("description: >-") used by the template.
    desc = desc.strip().replace("\n", "\n  ")
    values = {
        "{{SKILL_NAME}}": name,
        "{{SKILL_TITLE}}": title,
        "{{SKILL_DESCRIPTION}}": desc,
    }
    # Single pass: inserted text is never rescanned for placeholders.
    content = PLACEHOLDER_RE.sub(lambda m: values[m.group(0)], template)
    return content if content.endswith("\n") else content + "\n"


def remove_path(path):
    """Delete a directory tree, file or symlink.

    Args:
        path: The Path to remove.

    Raises:
        OSError: If the removal fails.

    Side effects:
        Deletes the path from disk. A symlink is unlinked, never followed.
    """
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()


def write_skeleton(target, content, optional_dirs):
    """Build the skill in a staging directory, then swap it into place.

    The previous target (with --force) is only removed after the new one is
    complete, so a failed write leaves the old directory untouched.

    Args:
        target: Final skill directory path.
        content: SKILL.md text to write.
        optional_dirs: Names of the optional subdirectories to create.

    Raises:
        OSError: If any filesystem step fails. The old target is restored
            and the staging directory is removed first.

    Side effects:
        Creates the skills root if needed, then the skill directory. Hidden
        ".<name>.new-*" and ".<name>.old-*" siblings exist only transiently.
        Creates evals/ only to carry over an existing evals/evals.json
        under --force; otherwise never creates it.
    """
    parent = target.parent
    parent.mkdir(parents=True, exist_ok=True)
    # mkdir (not mkdtemp) so permissions follow the umask like any other
    # directory; mkdtemp would leave the skill at mode 0700.
    token = uuid.uuid4().hex[:8]
    staging = parent / f".{target.name}.new-{token}"
    backup = parent / f".{target.name}.old-{token}"
    try:
        staging.mkdir()
        (staging / "SKILL.md").write_text(content, encoding="utf-8", newline="\n")
        for d in optional_dirs:
            (staging / d).mkdir()
        replaced = path_exists(target)
        if replaced:
            # Carry over the caller-owned evals/evals.json: only the calling
            # agent writes it, and --force must not destroy it.
            evals_src = target / "evals" / "evals.json"
            if evals_src.is_file():
                (staging / "evals").mkdir()
                shutil.copyfile(evals_src, staging / "evals" / "evals.json")
            target.rename(backup)
        try:
            staging.rename(target)
        except OSError:
            # Put the old copy back so a failed swap loses nothing.
            if replaced:
                backup.rename(target)
            raise
        if replaced:
            try:
                remove_path(backup)
            except OSError as e:
                sys.stderr.write(f"warning: could not remove previous copy {backup}: {e}\n")
    finally:
        # Clean up the staging directory on any failure path.
        if path_exists(staging):
            remove_path(staging)


def forward(stream, text, prefix):
    """Copy captured child output to a stream, prefixing every line.

    Args:
        stream: Destination text stream (sys.stdout or sys.stderr).
        text: Captured output; may be empty.
        prefix: String put in front of each line.

    Side effects:
        Writes to and flushes the stream. Output is not parsed.
    """
    for line in text.splitlines():
        stream.write(f"{prefix}{line}\n")
    stream.flush()


def run_validator(validator, target):
    """Run validate.py on the new skill and translate its result.

    Args:
        validator: Path to validate.py.
        target: Path of the skill directory to validate.

    Returns:
        EXIT_OK if the validator exited 0, otherwise EXIT_VALIDATOR (also
        used when the validator could not be started).

    Side effects:
        Runs a subprocess with the current interpreter (sys.executable, so
        both scripts share one Python), forwards its stdout and stderr with a
        "[validate] " prefix, and prints "Validator result: pass|fail".
    """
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
    """Create the command-line parser.

    Returns:
        An ArgParser. --skills-root is required with no default and there
        is no --scope option; both were removed so the caller always names
        the write location explicitly.
    """
    p = ArgParser(description="Create a new agent skill skeleton.")
    p.add_argument("--name", default=None)
    p.add_argument("--description", default=None)
    # Optional value: "--check-name <name>" names the target directly;
    # a bare "--check-name" falls back to --name.
    p.add_argument("--check-name", nargs="?", const=True, default=False,
                   metavar="NAME")
    p.add_argument("--with-references", action="store_true")
    p.add_argument("--with-scripts", action="store_true")
    p.add_argument("--with-assets", action="store_true")
    p.add_argument("--title", default=None)
    p.add_argument("--skills-root", required=True)
    p.add_argument(
        "--template-dir",
        default=None,
        help="override the template directory for test runs; default: assets/ at the skill root",
    )
    p.add_argument("--no-validator", action="store_true")
    p.add_argument("--force", action="store_true")
    return p


def main(argv=None):
    """Run the scaffold workflow.

    Args:
        argv: Argument list for testing; defaults to sys.argv[1:].

    Returns:
        The process exit code (see the module docstring).

    Side effects:
        Creates the skill directory, prints the success report to stdout and
        errors to stderr, and may run the validator subprocess.
    """
    args = build_parser().parse_args(argv)
    script_dir = Path(__file__).resolve().parent

    if args.check_name:
        name = args.check_name if isinstance(args.check_name, str) else args.name
        if not name:
            err("--check-name requires a name (or pass one via --name)")
            return EXIT_INVALID
        return check_name(name, resolve_path(args.skills_root))

    # Validate before any write so invalid input never touches the disk.
    if args.name is None:
        err("--name is required")
        return EXIT_INVALID
    if args.description is None:
        err("--description is required unless --check-name is given")
        return EXIT_INVALID
    problems = validate_name(args.name) + validate_description(args.description)
    if args.title is not None:
        problems += validate_title(args.title)
    if problems:
        for prob in problems:
            err(prob)
        return EXIT_INVALID

    skills_root = resolve_path(args.skills_root)
    template_dir = resolve_path(args.template_dir or script_dir.parent / "assets")
    validator = resolve_path(script_dir / "validate.py")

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

    # The report must not mention evals/: the caller creates it.
    out = sys.stdout
    out.write(f"Created skill '{args.name}' at {target}\n")
    out.write("Wrote SKILL.md\n")
    for d in optional_dirs:
        out.write(f"Created {d}/\n")
    out.flush()

    if args.no_validator:
        out.write("Validator: skipped (--no-validator)\n")
        return EXIT_OK

    # A missing validator is a warning, not a failure: the script may run
    # outside the skill-creator tree.
    if not validator.is_file():
        sys.stderr.write(f"validator not found at {validator}; skipping\n")
        return EXIT_OK

    return run_validator(validator, target)


if __name__ == "__main__":
    sys.exit(main())
