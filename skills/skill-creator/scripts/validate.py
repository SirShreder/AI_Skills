#!/usr/bin/env python3
"""Static, read-only validator for agent skills.

Inspects a skill directory on disk and reports every check on its own line
with its own verdict. It never runs tests, never calls a model, never writes
a file and never uses the network. It is run by scaffold.py right after
scaffolding, by the AI before trigger testing, after every refinement and as
the final exit check.

Checks, in output order:
    A  name        frontmatter field, matches the parent directory,
                   kebab-case, 1-64 characters
    B  description field present, 1-1024 characters, no angle brackets,
                   contains "Use when" and "Do not use" (case-sensitive)
    C  body        SKILL.md body is within BODY_BUDGET (500) lines
    D  evals       evals/evals.json exists, parses, has the expected
                   top-level shape, matches the frontmatter name, uses only
                   allowed assertion types, and has well-formed eval entries
    E  directories references/ and scripts/ must not be empty; assets/ may be
    F  links       local Markdown links resolve; rough token estimate (INFO)

Severities: pass, fail, info, warn and skip. Only "fail" changes the exit
code (0 if none, otherwise 1). A bad --path also exits 1.

Architecture decisions made during design:
    * Stages. At "--stage scaffold" a missing evals/evals.json is INFO and
      empty references/ or scripts/ are WARN, because a freshly scaffolded skill
      has neither yet. At "--stage full" both are FAIL.
    * Frontmatter is parsed by a small purpose-built parser (no PyYAML). It
      supports plain and quoted scalars and folded/literal block scalars;
      anything else (nested maps, lists, anchors, flow collections) is
      reported as an unsupported construct on A1 and B1 instead of guessed.
    * Link checking runs on the body with fenced code blocks and inline code
      removed, so example links in code are not reported.
    * The description rules (Group B) intentionally duplicate scaffold.py,
      and the eval-entry rules (D6) mirror run_evals.py. Change them together.
    * The body is kept as a list of lines end to end to avoid repeated
      join/split copies.
    * No uncaught exceptions: every IO or parse problem becomes a FAIL, INFO,
      WARN or SKIP line.

Requires Python 3.12 or newer; written to run unchanged on 3.14.
"""

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from itertools import chain
from pathlib import Path
from urllib.parse import unquote

# Assertion types that evals.json may use (check D5). A frozenset gives O(1)
# membership tests. Must stay in sync with the scorers in run_evals.py.
ALLOWED_ASSERTION_TYPES = frozenset(
    {"contains", "contains_any", "not_contains", "regex", "file_reference"}
)

# Link targets that are not local files and are therefore skipped by check
# F1: web URLs, mailto links and bare-hash in-page anchors. Format: lowercase
# prefixes, matched with str.startswith().
EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "#")

# Top-level evals.json keys that must be arrays of strings (check D3).
LIST_OF_STR_FIELDS = ("should_trigger", "should_not_trigger")

# Maximum allowed SKILL.md body lines (check C1). Always 500; there is no
# CLI override — the workflow and scaffold.py never pass one.
BODY_BUDGET = 500

# Optional directories checked in group E, as (check id, directory name,
# severity when empty at the full stage). references/ and scripts/ fail when empty;
# assets/ is valid empty and only warns. At the scaffold stage every empty
# directory is downgraded to a warning (see check_optional_dirs).
OPTIONAL_DIRS = (
    ("E1", "references", "fail"),
    ("E2", "scripts", "fail"),
    ("E3", "assets", "warn"),
)

# Kebab-case skill name: lowercase letters/digits separated by single
# hyphens, so no leading, trailing or consecutive hyphens (check A3). Used
# with fullmatch() so no end-of-string newline can sneak through.
NAME_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# A top-level "key: value" frontmatter line; group 1 is the key, group 2 the
# optional value. Requires a space after the colon, as in YAML.
KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_.-]*)[ \t]*:(?:[ \t]+(.*))?$")

# A single- or double-quoted scalar, optionally followed by a comment. Group
# 1 is the quoted text including its quotes. Anything that does not match
# (for example a multi-line quoted scalar) is rejected as unsupported.
QUOTED_RE = re.compile(r"""^("(?:[^"\\]|\\.)*"|'(?:[^']|'')*')[ \t]*(?:#.*)?$""")

# Opening line of a fenced code block: three or more backticks or tildes,
# optionally indented. Group 1 is the fence, group 2 the info string.
FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")

# Inline code span: a run of backticks, text, then a run of the same length.
# The text may not cross a blank line, matching Markdown's paragraph rule;
# an unbounded span let one stray backtick swallow later links and scanned to
# the end of the file (quadratic behaviour).
INLINE_CODE_RE = re.compile(
    r"(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)+?)(?<!`)\1(?!`)", re.S
)

# Inline Markdown link or image: group 1 is the text, group 2 the target
# (angle-bracketed targets allowed), with an optional quoted title ignored.
# Limitation: a target containing balanced parentheses (for example
# [label](foo(bar).md)) is truncated at the first ")", which can cause a
# false F1 missing-file failure. Such links are rare in SKILL.md files.
LINK_RE = re.compile(
    r'!?\[([^\]\n]*)\]\(\s*(<[^>\n]*>|[^)\s]*)(?:\s+(?:"[^"]*"|\'[^\']*\'))?\s*\)'
)

# Reference-style definition such as "[label]: path". Group 1 is the label,
# group 2 the target.
REFDEF_RE = re.compile(r"^[ ]{0,3}\[([^\]\n]+)\]:[ \t]*(<[^>\n]*>|\S+)", re.M)


@dataclass(frozen=True, slots=True)
class Check:
    """One reported check: an id, a severity and a one-line message."""

    id: str
    severity: str
    message: str

    def as_dict(self):
        """Return the check in the --json output shape.

        Returns:
            A dict with group (first letter of the id), id, severity and
            message keys.
        """
        return {"group": self.id[0], "id": self.id,
                "severity": self.severity, "message": self.message}


class Report:
    """Ordered collection of checks plus summary counting."""

    def __init__(self):
        """Create an empty report."""
        self.checks = []

    def add(self, check_id, severity, message):
        """Append one check line.

        Args:
            check_id: Id such as "A1" or "F1" (a check may repeat its id).
            severity: One of pass, fail, info, warn or skip.
            message: One-line description of the outcome.
        """
        self.checks.append(Check(check_id, severity, message))

    def skip(self, ids, reason):
        """Append a SKIP line for each id.

        Args:
            ids: Iterable of check ids that cannot run.
            reason: Why they were skipped. SKIP lines are printed but count
                in none of the pass, fail, info or warn categories.
        """
        for check_id in ids:
            self.add(check_id, "skip", reason)

    def range_check(self, check_id, label, value, lo, hi):
        """Record a pass/fail for an inclusive numeric range.

        Args:
            check_id: Id of the check being reported.
            label: What was measured, e.g. "name length".
            value: The measured number.
            lo: Lowest allowed value.
            hi: Highest allowed value.
        """
        ok = lo <= value <= hi
        verb = "is within" if ok else "is outside"
        self.add(check_id, "pass" if ok else "fail", f"{label} {value} {verb} {lo}-{hi}")

    def summary(self):
        """Count the checks by severity.

        Returns:
            A dict with passed, failed, informational, warned and skipped
            counts.
        """
        c = Counter(ch.severity for ch in self.checks)
        return {"passed": c["pass"], "failed": c["fail"], "informational": c["info"],
                "warned": c["warn"], "skipped": c["skip"]}


@dataclass(frozen=True, slots=True)
class Skill:
    """Parsed SKILL.md.

    Attributes:
        frontmatter: Dict of parsed keys, or None if unusable.
        error: Why the frontmatter is unusable, or None.
        body_lines: Body as a list of lines (never joined), or None when the
            body could not be determined (file missing, no frontmatter).
    """

    frontmatter: dict | None
    error: str | None
    body_lines: list | None


class FrontmatterError(ValueError):
    """Raised internally when frontmatter uses an unsupported construct."""


class ArgParser(argparse.ArgumentParser):
    """Argument parser that reports usage errors with exit code 1."""

    def error(self, message):
        """Print "error: <message>" and exit 1.

        Args:
            message: Description of the usage problem from argparse.

        Side effects:
            Writes to stderr and terminates the process via sys.exit().
        """
        sys.stderr.write(f"error: {message}\n")
        sys.exit(1)


def reject(index, why):
    """Abort frontmatter parsing with a located message.

    Args:
        index: Zero-based index into the frontmatter lines.
        why: Short reason the construct is unsupported.

    Raises:
        FrontmatterError: Always. The file line number is index + 2 because
            the opening "---" occupies line 1.
    """
    raise FrontmatterError(f"line {index + 2}: {why}")


def is_indented(line):
    """Tell whether a line starts with a space or tab.

    Args:
        line: A single line of text.

    Returns:
        True for a non-empty line beginning with whitespace.
    """
    return bool(line) and line[0] in " \t"


def parse_block_scalar(lines, start, header):
    """Parse a folded (>) or literal (|) block scalar.

    Args:
        lines: All frontmatter lines.
        start: Index of the "key: >" line.
        header: The indicator: ">", ">-", "|" or "|-".

    Returns:
        A (text, next_index) tuple. Folded text joins lines with single
        spaces; literal text joins with newlines. Without the trailing
        hyphen one trailing newline is kept.
    """
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or is_indented(lines[end])):
        end += 1
    block = [line.rstrip() for line in lines[start + 1:end]]
    # Trailing blank lines belong to the document, not the scalar.
    while block and not block[-1]:
        block.pop()
    indent = min((len(b) - len(b.lstrip()) for b in block if b), default=0)
    dedented = [b[indent:] for b in block]
    if header[0] == ">":
        text = " ".join(d.strip() for d in dedented if d)
    else:
        text = "\n".join(dedented)
    if text and not header.endswith("-"):
        text += "\n"
    return text, end


def parse_scalar(index, val):
    """Parse a plain or quoted single-line scalar value.

    Args:
        index: Frontmatter line index, used in error messages.
        val: The already-stripped text after "key:".

    Returns:
        The scalar text: quotes removed and simple escapes undone for quoted
        values, trailing " # comment" removed for plain values. A plain value
        that is only a comment (starts with "#") is an empty scalar.

    Raises:
        FrontmatterError: If a quoted value is malformed or spans lines.
    """
    if val.startswith("#"):
        # A comment-only value is an empty (null) scalar in YAML.
        return ""
    if val[0] in "'\"":
        match = QUOTED_RE.match(val)
        if not match:
            reject(index, "malformed or multi-line quoted scalar")
        quoted = match.group(1)
        inner = quoted[1:-1]
        if quoted[0] == "'":
            return inner.replace("''", "'")
        return re.sub(r'\\(["\\])', r"\1", inner)
    return re.split(r"\s+#", val, maxsplit=1)[0].strip()


def parse_frontmatter(lines):
    """Parse the lines between the two "---" delimiters.

    Only the shapes an agent skill's SKILL.md may use are handled; everything else is
    rejected rather than guessed at. Keys other than name and description
    are accepted and ignored by the callers.

    Args:
        lines: Frontmatter lines, without the delimiters.

    Returns:
        A dict mapping keys to string values.

    Raises:
        FrontmatterError: For nested maps, lists, anchors, tags, flow
            collections, multi-line scalars or malformed lines.
    """
    data = {}
    i = 0
    while i < len(lines):
        raw = lines[i].rstrip()
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if raw[0] in " \t":
            reject(i, "unexpected indentation (nested map or list)")
        if stripped == "-" or stripped.startswith("- "):
            reject(i, "list item")
        match = KEY_RE.match(raw)
        if not match:
            reject(i, "not a simple 'key: value' pair")
        key = match.group(1)
        val = (match.group(2) or "").strip()
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        # An indented non-comment line after a scalar means a nested value.
        nested = is_indented(nxt) and bool(nxt.strip()) and not nxt.strip().startswith("#")

        if not val:
            if nested:
                reject(i, f"nested map or list under '{key}'")
            data[key] = ""
        elif val[0] in ">|":
            if val not in (">", ">-", "|", "|-"):
                reject(i, f"unsupported block scalar header '{val}'")
            data[key], i = parse_block_scalar(lines, i, val)
            continue
        elif val[0] in "&*!":
            reject(i, "anchor, alias, or tag")
        elif val[0] in "[{":
            reject(i, "flow collection")
        elif nested:
            reject(i, f"multi-line scalar for '{key}'")
        else:
            data[key] = parse_scalar(i, val)
        i += 1
    return data


def load_skill(skill_md):
    """Read SKILL.md and split it into frontmatter and body.

    Args:
        skill_md: Path to the SKILL.md file.

    Returns:
        A Skill. frontmatter is None with a message in error when the file
        is missing, unreadable, lacks or does not terminate its frontmatter,
        or uses an unsupported construct (the body is still returned in the
        last case so groups C and F can run).
    """
    try:
        # Text mode already translates CRLF and CR to LF.
        text = skill_md.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return Skill(None, f"SKILL.md not found at {skill_md}", None)
    except (OSError, UnicodeDecodeError) as e:
        return Skill(None, f"cannot read SKILL.md: {e}", None)

    lines = text.split("\n")
    if lines[0].rstrip() != "---":
        return Skill(None, "frontmatter is missing (SKILL.md must start with ---)", None)
    close = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
    if close is None:
        return Skill(None, "frontmatter is unterminated (no closing ---)", None)

    body_lines = lines[close + 1:]
    # Drop the empty element produced by the file's final newline, and treat
    # a body that is a single blank line as empty (0 lines).
    if body_lines and body_lines[-1] == "":
        body_lines.pop()
    if body_lines == [""]:
        body_lines = []
    try:
        return Skill(parse_frontmatter(lines[1:close]), None, body_lines)
    except FrontmatterError as e:
        return Skill(None, f"frontmatter uses an unsupported construct ({e})", body_lines)


def check_name(report, skill, parent_name):
    """Run group A: the name field.

    Args:
        report: Report receiving the A1-A4 lines.
        skill: The parsed Skill.
        parent_name: Name of the skill's directory.

    Returns:
        The frontmatter name, or None if unavailable (A2-A4 are then
        skipped), so later checks can compare against it.
    """
    group = ("A2", "A3", "A4")
    if skill.frontmatter is None:
        report.add("A1", "fail", skill.error)
        report.skip(group, "name unavailable")
        return None
    if "name" not in skill.frontmatter:
        report.add("A1", "fail", "name field missing")
        report.skip(group, "name field missing")
        return None
    name = skill.frontmatter["name"]
    report.add("A1", "pass", "name field present")
    if name == parent_name:
        report.add("A2", "pass", f'name "{name}" matches parent dir')
    else:
        report.add("A2", "fail", f'name "{name}" != parent dir "{parent_name}"')
    if NAME_RE.fullmatch(name):
        report.add("A3", "pass", "name is kebab-case")
    else:
        report.add("A3", "fail", f'name "{name}" is not kebab-case (^[a-z0-9]+(-[a-z0-9]+)*$)')
    report.range_check("A4", "name length", len(name), 1, 64)
    return name


def check_description(report, skill):
    """Run group B: the description field.

    Duplicates the rules in scaffold.py so the two stay consistent.

    Args:
        report: Report receiving the B1-B5 lines.
        skill: The parsed Skill.
    """
    group = ("B2", "B3", "B4", "B5")
    if skill.frontmatter is None:
        report.add("B1", "fail", skill.error)
        report.skip(group, "description unavailable")
        return
    if "description" not in skill.frontmatter:
        report.add("B1", "fail", "description field missing")
        report.skip(group, "description field missing")
        return
    desc = skill.frontmatter["description"].strip()
    report.add("B1", "pass", "description field present")
    report.range_check("B2", "description length", len(desc), 1, 1024)
    bad = [ch for ch in "<>" if ch in desc]
    if bad:
        report.add("B3", "fail", "description contains " + " and ".join(bad))
    else:
        report.add("B3", "pass", 'description has no "<" or ">"')
    for check_id, needle in (("B4", "Use when"), ("B5", "Do not use")):
        if needle in desc:
            report.add(check_id, "pass", f'description contains "{needle}"')
        else:
            report.add(check_id, "fail", f'description missing "{needle}"')


def check_body_budget(report, body_lines, budget):
    """Run check C1: the body must fit the line budget.

    Args:
        report: Report receiving the C1 line.
        body_lines: Body lines, or None if the body is unavailable.
        budget: Maximum allowed number of lines; BODY_BUDGET in production,
        kept as a testing seam.
    """
    if body_lines is None:
        report.add("C1", "skip", "body unavailable")
        return
    count = len(body_lines)
    if count <= budget:
        report.add("C1", "pass", f"body is {count} lines (budget {budget})")
    else:
        report.add("C1", "fail", f"body is {count} lines, over budget {budget}")


def top_level_problems(data):
    """List the top-level evals.json fields that are missing or mistyped.

    Args:
        data: The parsed evals.json object (a dict).

    Returns:
        A list of "field (expected type)" strings, empty when valid.
    """
    problems = []
    if not isinstance(data.get("skill_name"), str):
        problems.append("skill_name (string)")
    for key in LIST_OF_STR_FIELDS:
        value = data.get(key)
        if not isinstance(value, list) or not all(isinstance(s, str) for s in value):
            problems.append(f"{key} (array of strings)")
    if not isinstance(data.get("evals"), list):
        problems.append("evals (array)")
    return problems


def eval_entry_problems(evals):
    """List structural problems in the evals array (check D6).

    Mirrors the loader in run_evals.py so a file that validates also loads
    there: integer and unique ids, string prompts, array assertions made of
    objects.

    Args:
        evals: The "evals" array from evals.json.

    Returns:
        A list of located problem messages, empty when well-formed.
    """
    problems = []
    seen = set()
    for i, ev in enumerate(evals):
        label = f"evals[{i}]"
        if not isinstance(ev, dict):
            problems.append(f"{label} must be an object")
            continue
        ev_id = ev.get("id")
        # bool is an int subclass, so exclude it explicitly.
        if not isinstance(ev_id, int) or isinstance(ev_id, bool):
            problems.append(f"{label}.id must be an integer")
        elif ev_id in seen:
            problems.append(f"{label} has duplicate id {ev_id}")
        else:
            seen.add(ev_id)
        if not isinstance(ev.get("prompt"), str):
            problems.append(f"{label}.prompt must be a string")
        assertions = ev.get("assertions", [])
        if not isinstance(assertions, list):
            problems.append(f"{label}.assertions must be an array")
            continue
        for j, a in enumerate(assertions):
            if not isinstance(a, dict):
                problems.append(f"{label}.assertions[{j}] must be an object")
    return problems


def iter_assertions(evals):
    """Yield (eval id, assertion id, assertion type) for every assertion.

    Args:
        evals: The "evals" array; malformed entries are skipped here and
            reported separately by D6.

    Yields:
        Tuples of the eval id, assertion id and assertion type (any may be
        None or of an unexpected type).
    """
    for ev in evals:
        assertions = ev.get("assertions") if isinstance(ev, dict) else None
        if not isinstance(assertions, list):
            continue
        for a in assertions:
            if isinstance(a, dict):
                yield ev.get("id"), a.get("id"), a.get("type")


def check_evals(report, root, stage, fm_name):
    """Run group D: evals/evals.json.

    Args:
        report: Report receiving the D1-D6 lines.
        root: The skill directory.
        stage: "scaffold" or "full"; a missing file is INFO at scaffold and
            FAIL at full.
        fm_name: The frontmatter name for D4, or None if unavailable.

    Side effects:
        Reads evals/evals.json. D2-D6 are SKIPped when the file is missing,
        and D3-D6 when it does not parse.
    """
    rest = ("D2", "D3", "D4", "D5", "D6")
    read_error = None
    text = None
    try:
        text = (root / "evals" / "evals.json").read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError):
        if stage == "scaffold":
            report.add("D1", "info", "evals/evals.json missing (expected at scaffold stage)")
        else:
            report.add("D1", "fail", "evals/evals.json missing")
        report.skip(rest, "evals.json does not exist")
        return
    except (OSError, UnicodeDecodeError) as e:
        # The file exists but cannot be read: report it under D2.
        read_error = e
    report.add("D1", "pass", "evals/evals.json exists")

    try:
        if read_error is not None:
            report.add("D2", "fail", f"cannot read evals.json: {read_error}")
            report.skip(rest[1:], "evals.json did not parse")
            return
        data = json.loads(text)
    except (ValueError, RecursionError) as e:
        report.add("D2", "fail", f"evals.json is not valid JSON: {e}")
        report.skip(rest[1:], "evals.json did not parse")
        return
    report.add("D2", "pass", "evals.json parses as JSON")

    if not isinstance(data, dict):
        report.add("D3", "fail", f"top level is {type(data).__name__}, expected object")
        data = {}
    else:
        problems = top_level_problems(data)
        if problems:
            report.add("D3", "fail", "missing or wrong-typed: " + ", ".join(problems))
        else:
            report.add("D3", "pass", "top-level fields present with expected types")

    skill_name = data.get("skill_name")
    if fm_name is None:
        report.add("D4", "skip", "frontmatter name unavailable")
    elif not isinstance(skill_name, str):
        report.add("D4", "skip", "skill_name unavailable")
    elif skill_name == fm_name:
        report.add("D4", "pass", f'skill_name "{skill_name}" matches frontmatter name')
    else:
        report.add("D4", "fail", f'skill_name "{skill_name}" != frontmatter name "{fm_name}"')

    evals = data.get("evals")
    if not isinstance(evals, list):
        report.skip(("D5", "D6"), "evals array unavailable")
        return
    found = list(iter_assertions(evals))
    # A non-string type (for example a list) is unknown, and must not reach
    # the frozenset lookup because it is unhashable.
    unknown = [f for f in found
               if not (isinstance(f[2], str) and f[2] in ALLOWED_ASSERTION_TYPES)]
    for eval_id, assertion_id, a_type in unknown:
        report.add("D5", "fail",
                   f"eval id {eval_id!r} assertion id {assertion_id!r} has unknown type {a_type!r}")
    if not unknown:
        report.add("D5", "pass", f"all {len(found)} assertion type(s) are allowed")

    entry_problems = eval_entry_problems(evals)
    for problem in entry_problems:
        report.add("D6", "fail", problem)
    if not entry_problems:
        report.add("D6", "pass", f"{len(evals)} eval(s) are well-formed")


def dir_state(path):
    """Classify an optional directory.

    Args:
        path: The directory path to inspect.

    Returns:
        A (state, detail) tuple. state is "absent", "notdir", "empty",
        "nonempty" or "error"; detail carries the OS message for "error".
    """
    try:
        if not path.exists():
            return "absent", ""
        if not path.is_dir():
            return "notdir", ""
        # next() on the iterator avoids listing the whole directory.
        return ("empty" if next(path.iterdir(), None) is None else "nonempty"), ""
    except OSError as e:
        return "error", str(e)


def check_optional_dirs(report, root, stage):
    """Run group E: references/, scripts/ and assets/.

    Args:
        report: Report receiving the E1-E3 lines.
        root: The skill directory.
        stage: "scaffold" or "full".
    """
    for check_id, name, full_severity in OPTIONAL_DIRS:
        # A freshly scaffolded skill has empty references/ and scripts/; only the
        # full stage requires them to be filled.
        empty_severity = "warn" if stage == "scaffold" else full_severity
        state, detail = dir_state(root / name)
        if state == "absent":
            report.add(check_id, "pass", f"{name}/ not present (optional)")
        elif state == "nonempty":
            report.add(check_id, "pass", f"{name}/ present and non-empty")
        elif state == "empty":
            report.add(check_id, empty_severity, f"{name}/ present but empty")
        elif state == "notdir":
            report.add(check_id, "fail", f"{name} exists but is not a directory")
        else:
            report.add(check_id, "fail", f"cannot inspect {name}/: {detail}")


def strip_code(lines):
    """Remove fenced code blocks and inline code from the body.

    Args:
        lines: Body lines.

    Returns:
        The remaining text as one string, so links that only appear in
        code examples are not reported by check F1. Fenced lines are
        replaced by empty lines to keep paragraph structure.
    """
    out = []
    fence = None
    for line in lines:
        if fence is None:
            m = FENCE_OPEN_RE.match(line)
            # A backtick fence cannot carry backticks in its info string;
            # such a line is inline code, not a fence.
            if m and not (m[1][0] == "`" and "`" in m[2]):
                fence = (m[1][0], len(m[1]))
                out.append("")
            else:
                out.append(line)
            continue
        s = line.strip()
        # Closing fence: same character, at least as long as the opener.
        if s and len(s) >= fence[1] and not s.strip(fence[0]):
            fence = None
        out.append("")
    return INLINE_CODE_RE.sub(" ", "\n".join(out))


def iter_links(text):
    """Yield every Markdown link and reference definition in the text.

    Args:
        text: Body text with code already stripped.

    Returns:
        An iterator of (link text, raw target) tuples, inline links and
        images first, then reference-style definitions.
    """
    return chain(
        ((m[1], m[2]) for m in LINK_RE.finditer(text)),
        ((m[1], m[2]) for m in REFDEF_RE.finditer(text)),
    )


def local_target(target):
    """Reduce a raw link target to a local relative path.

    Args:
        target: The raw target from a link.

    Returns:
        The percent-decoded path without any "#fragment" or "?query", or
        None when the target is empty or external (http, https, mailto or a
        bare anchor) and so needs no file check.
    """
    target = target.strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1].strip()
    if not target or target.lower().startswith(EXTERNAL_PREFIXES):
        return None
    rel = target.partition("#")[0].partition("?")[0]
    return unquote(rel) or None


def resolve_link(root, rel):
    """Resolve a relative link target against the skill directory.

    Args:
        root: The skill directory (SKILL.md's directory).
        rel: The local relative path from local_target().

    Returns:
        A (resolved path, exists) tuple. Resolution errors (for example a
        NUL byte or a symlink loop) report the file as missing.
    """
    try:
        resolved = (root / rel).resolve()
        return resolved, resolved.exists()
    except (OSError, ValueError, RuntimeError):
        return root / rel, False


def check_links(report, root, body_lines):
    """Run check F1: local links and images must point at existing files.

    Args:
        report: Report receiving the F1 lines (one FAIL per missing link).
        root: The skill directory.
        body_lines: Body lines, or None if the body is unavailable.
    """
    if body_lines is None:
        report.add("F1", "skip", "body unavailable")
        return
    # Cache per target so a link repeated many times costs one stat call.
    # Every occurrence is still reported when missing.
    resolved_cache = {}
    checked = missing = 0
    for label, target in iter_links(strip_code(body_lines)):
        rel = local_target(target)
        if rel is None:
            continue
        checked += 1
        probe = resolved_cache.get(rel)
        if probe is None:
            probe = resolved_cache[rel] = resolve_link(root, rel)
        resolved, found = probe
        if not found:
            missing += 1
            report.add("F1", "fail", f'link "{label or target}" -> missing file {resolved}')
    if not missing:
        report.add("F1", "pass",
                   f"{checked} local link(s) resolve" if checked else "no local links to check")


def check_footprint(report, body_lines):
    """Run check F2: a rough token estimate of the body (INFO only).

    Args:
        report: Report receiving the F2 line.
        body_lines: Body lines, or None if the body is unavailable.
    """
    if body_lines is None:
        report.add("F2", "skip", "body unavailable")
        return
    # Length of the lines joined by newlines, computed without joining.
    chars = sum(map(len, body_lines)) + max(len(body_lines) - 1, 0)
    # Integer ceiling of chars / 4; never gates the exit code.
    report.add("F2", "info", f"estimated body tokens: {(chars + 3) // 4}")


def run_checks(root, stage, budget):
    """Run every check group in output order.

    Args:
        root: The resolved skill directory.
        stage: "scaffold" or "full".
        budget: Body line budget for C1 (BODY_BUDGET in production; testing seam).

    Returns:
        The populated Report.
    """
    report = Report()
    skill = load_skill(root / "SKILL.md")
    fm_name = check_name(report, skill, root.name)
    check_description(report, skill)
    check_body_budget(report, skill.body_lines, budget)
    check_evals(report, root, stage, fm_name)
    check_optional_dirs(report, root, stage)
    check_links(report, root, skill.body_lines)
    check_footprint(report, skill.body_lines)
    return report


def render_text(report, summary, code):
    """Format the human-readable report.

    Args:
        report: The Report to print.
        summary: Severity counts from Report.summary().
        code: The exit code to print.

    Returns:
        One "[SEVERITY] ID message" line per check, then the summary and
        exit lines.
    """
    lines = [f"[{c.severity.upper()}] {c.id} {c.message}" for c in report.checks]
    lines.append(
        f"Summary: {summary['passed']} passed, {summary['failed']} failed, "
        f"{summary['informational']} informational, {summary['warned']} warned, "
        f"{summary['skipped']} skipped."
    )
    lines.append(f"Exit: {code}")
    return "\n".join(lines) + "\n"


def render_json(root, stage, report, summary, code):
    """Format the --json report.

    Args:
        root: The resolved skill directory (shown as an absolute path).
        stage: "scaffold" or "full".
        report: The Report to serialise.
        summary: Severity counts from Report.summary().
        code: The exit code.

    Returns:
        A single JSON object followed by a newline.
    """
    payload = {"path": str(root), "stage": stage,
               "checks": [c.as_dict() for c in report.checks],
               "summary": summary, "exit_code": code}
    return json.dumps(payload, indent=2) + "\n"


def build_parser():
    """Create the command-line parser.

    Returns:
        An ArgParser for --path, --stage and --json.
    """
    p = ArgParser(description="Validate an agent skill directory (read-only).")
    p.add_argument("--path", required=True)
    p.add_argument("--stage", choices=("scaffold", "full"), default="full")
    p.add_argument("--json", action="store_true", dest="as_json")
    return p


def main(argv=None):
    """Validate a skill directory and print the report.

    Args:
        argv: Argument list for testing; defaults to sys.argv[1:].

    Returns:
        0 if no check failed, 1 if any failed or --path is not a directory.

    Side effects:
        Reads the skill directory and writes the report to stdout (or an
        error to stderr). Never modifies any file.
    """
    args = build_parser().parse_args(argv)
    try:
        root = Path(args.path).expanduser().resolve()
        is_dir = root.is_dir()
    except (OSError, RuntimeError, ValueError):
        root, is_dir = Path(args.path).absolute(), False
    if not is_dir:
        sys.stderr.write(f"error: path does not exist or is not a directory: {root}\n")
        return 1

    report = run_checks(root, args.stage, BODY_BUDGET)
    summary = report.summary()
    code = 1 if summary["failed"] else 0
    out = (render_json(root, args.stage, report, summary, code) if args.as_json
           else render_text(report, summary, code))
    sys.stdout.write(out)
    return code


if __name__ == "__main__":
    # Last-resort guard: a script bug must still end in a clean error line
    # and exit 1, never a traceback.
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:
        import traceback
        sys.stderr.write(f"error: unexpected failure: {exc}\n")
        traceback.print_exc()
        sys.exit(1)
