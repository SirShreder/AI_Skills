#!/usr/bin/env python3
"""Score and aggregate recorded behavioral-test results for an agent skill.

This script produces the gate metrics used by the skill-creator loop: trigger
accuracy, precision and recall, the assertion pass rate and a per-eval
breakdown. It never runs a model, never calls a subagent, never invokes
an agent and never uses the network. It only reads outputs that an AI or a
human already recorded in a "runs directory".

Subcommands:
    init   Create an empty runs directory from <skill>/evals/evals.json:
           trigger_results.json (every "actual" null), an empty
           fidelity/eval_<id>/ directory per eval, and an empty meta.json.
    score  Read a filled-in runs directory, compute the metrics, print a
           report (or one JSON object with --json) and exit 0 only if every
           gate passes.

Runs directory layout:
    trigger_results.json          {"results": [{id, prompt, expected,
                                  actual}, ...]}
    fidelity/eval_<id>/with_skill.txt   model output with the skill
    fidelity/eval_<id>/baseline.txt     model output without it (not scored)
    meta.json                     optional free-form object, echoed in the
                                  result for auditability

Gates (all must pass for exit 0):
    1. accuracy >= --accuracy-threshold
    2. assertion pass rate >= --passrate-threshold (a run with zero
       assertions cannot pass this gate)
    3. every trigger result has a non-null "actual" (otherwise abort)
    4. every eval has a readable with_skill.txt
    5. with --baseline-result: precision dropped by at most 0.10 (absolute)
    Precision and recall are otherwise reported only.

Architecture decisions made during design:
    * file_reference assertions are resolved in two steps: first against the
      skill's own directory (files the skill ships), then against the current
      working directory (files the skill writes elsewhere in the project).
      A failure names both locations that were tried.
    * A missing or unusable with_skill.txt marks the eval "not-run" and
      counts all its assertions as failed, but scoring continues so the
      operator sees the whole picture.
    * --baseline-result reads the object this script emits with --json. The
      spec's keys "result.trigger.accuracy" etc. mean that whole object, so
      the keys actually read are trigger.accuracy, trigger.precision and
      fidelity.pass_rate.
    * Guards against hostile or runaway inputs: recorded outputs larger than
      MAX_OUTPUT_CHARS are not loaded, regex assertions are length-limited
      and time-limited, and a runs directory whose prompts no longer match
      evals.json produces a staleness warning.
    * In --json mode stdout carries exactly one JSON object; INFO and WARN
      notes go to stderr.
    * Every malformed input becomes a clear "error:" message and exit 1;
      there are no uncaught exceptions.

Requires Python 3.12 or newer; written to run unchanged on 3.14.
"""

import argparse
import json
import math
import multiprocessing
import re
import shutil
import signal
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

# Default for both --accuracy-threshold and --passrate-threshold. A float in
# [0, 1]; 0.80 matches the gates defined in the workflow (SKILL.md, Phase 4 Step 3).
DEFAULT_THRESHOLD = 0.80

# Largest allowed absolute drop in precision versus --baseline-result before
# the gate fails. Relative drops are reported as INFO only.
MAX_PRECISION_DROP = 0.10

# Tolerance for float comparisons, so a drop of exactly 0.10 (which can be
# stored as 0.1000000000000001) does not fail the gate.
EPSILON = 1e-9

# Recommended prompt ranges from the spec: should_trigger 8-10 and
# should_not_trigger 2-3. Only counts below the lower bound produce an
# INFO line; the ranges are not enforced.
TRIGGER_GUIDANCE = {
    "should_trigger": (8, 10),
    "should_not_trigger": (2, 3),
}

# Number of prompt characters shown in the per-eval report lines.
PROMPT_HEAD_CHARS = 60

# Largest recorded output (in characters) that will be loaded. Bigger files
# make the eval "not-run" instead of exhausting memory.
MAX_OUTPUT_CHARS = 10_000_000

# Longest regex assertion pattern accepted, in characters.
MAX_REGEX_CHARS = 2000

# Wall-clock limit for one regex match, in seconds. Stops catastrophic
# backtracking such as (a+)+$ from hanging the scorer.
REGEX_TIMEOUT_SECONDS = 2.0

# True where signal.setitimer exists (POSIX). Elsewhere (Windows) the match
# runs in a separate process joined with a timeout instead.
HAS_ALARM = hasattr(signal, "SIGALRM") and hasattr(signal, "setitimer")

# The only legal values of "expected" and "actual" in trigger results. A
# frozenset gives O(1) membership tests.
VERDICTS = frozenset(("trigger", "silent"))

# Pairs of (evals.json key, expected verdict) in the order ids are assigned.
# Prompts in should_trigger expect "trigger"; should_not_trigger, "silent".
TRIGGER_SOURCES = (("should_trigger", "trigger"), ("should_not_trigger", "silent"))

# Fields read from a --baseline-result file, as (block, key) pairs.
BASELINE_FIELDS = (
    ("trigger", "accuracy"),
    ("trigger", "precision"),
    ("fidelity", "pass_rate"),
)


class CliError(Exception):
    """A controlled failure: print each message as 'error: ...' and exit 1.

    Attributes:
        messages: One or more message lines, each printed with the prefix.
    """

    def __init__(self, messages):
        """Store the message line(s).

        Args:
            messages: A string or an iterable of strings.
        """
        self.messages = [messages] if isinstance(messages, str) else list(messages)
        super().__init__("; ".join(self.messages))


class RegexTimeout(Exception):
    """Raised when a regex match runs too long: by the SIGALRM handler on
    POSIX, or by the process-join timeout on Windows."""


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


@dataclass(slots=True)
class Context:
    """Scoring state shared by all assertions in one score run.

    Attributes:
        bases: Directories tried in order for file_reference: the skill
            directory, then the working directory (both resolved once).
        infos: Collected INFO messages, for example paths that resolve
            outside their base.
        eval_id: Id of the eval currently being scored (for messages).
        probes: Cache of resolved paths keyed by (base, value), so repeated
            file_reference values are resolved and stat'ed once.
    """

    bases: tuple
    infos: list
    eval_id: int = 0
    probes: dict = field(default_factory=dict)


@dataclass(slots=True)
class EvalResult:
    """Scoring outcome for one eval.

    Attributes:
        id: The eval id.
        prompt_head: First characters of the prompt, whitespace collapsed.
        assertions_total: Number of assertions in the eval.
        assertions_passed: Number that passed.
        status: "pass", "fail" or "not-run".
        failures: List of {"assertion_id", "reason"} dicts.
        note: Why the eval was not run (empty otherwise). Omitted from
            as_dict(), but copied into each failure's reason in the not-run
            path.
    """

    id: int
    prompt_head: str
    assertions_total: int
    assertions_passed: int = 0
    status: str = "pass"
    failures: list = field(default_factory=list)
    note: str = ""

    def as_dict(self):
        """Return the eval in the --json output shape.

        Returns:
            A dict without the internal note field, so no copying or
            key-stripping is needed later.
        """
        return {
            "id": self.id,
            "prompt_head": self.prompt_head,
            "assertions_passed": self.assertions_passed,
            "assertions_total": self.assertions_total,
            "status": self.status,
            "failures": self.failures,
        }


def is_int(value):
    """Tell whether a value is a real integer (booleans excluded).

    Args:
        value: Any object.

    Returns:
        True for an int that is not a bool.
    """
    return isinstance(value, int) and not isinstance(value, bool)


def is_number(value):
    """Tell whether a value is a finite int or float (booleans excluded).

    Args:
        value: Any object.

    Returns:
        True for finite numbers (ints of any size); False for bools, NaN and infinities.
    """
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True  # ints are always finite, however large
    return isinstance(value, float) and math.isfinite(value)


def is_unit(value):
    """Tell whether a value is a finite number between 0 and 1 inclusive.

    Args:
        value: Any object.

    Returns:
        True for numbers usable as thresholds or rates.
    """
    return is_number(value) and 0.0 <= value <= 1.0


def is_str_list(value):
    """Tell whether a value is a list whose items are all strings.

    Args:
        value: Any object.

    Returns:
        True for a (possibly empty) list of strings.
    """
    return isinstance(value, list) and all(isinstance(s, str) for s in value)


def ratio(numerator, denominator):
    """Divide, returning 1.0 when there is nothing to divide by.

    Args:
        numerator: The count of successes.
        denominator: The count of opportunities.

    Returns:
        numerator / denominator, or 1.0 when the denominator is zero.
        Precision, recall and the pass rate are 1.0 when their denominator
        is empty. Callers must not treat that 1.0 as a passed gate: a zero
        denominator means there was nothing to measure.
    """
    return numerator / denominator if denominator else 1.0


def gate(value, threshold):
    """Compare a metric against its threshold.

    Args:
        value: The measured metric.
        threshold: The minimum acceptable value.

    Returns:
        "pass" if value >= threshold, otherwise "fail".
    """
    return "pass" if value >= threshold else "fail"


def _collapse(text):
    """Collapse all whitespace runs in text to single spaces.

    Args:
        text: Any object; converted with str().

    Returns:
        The text with whitespace collapsed to single spaces.
    """
    return " ".join(str(text).split())


def clip(text, limit=80):
    """Shorten text to one line of at most limit characters.

    Args:
        text: Any object; converted with str().
        limit: Maximum length, including the "..." suffix.

    Returns:
        The text with whitespace collapsed, truncated with "..." if needed.
    """
    text = _collapse(text)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def prompt_head(prompt):
    """Return the first PROMPT_HEAD_CHARS characters of a prompt.

    Args:
        prompt: The prompt text.

    Returns:
        The prompt with whitespace collapsed, cut to PROMPT_HEAD_CHARS.
    """
    return _collapse(prompt)[:PROMPT_HEAD_CHARS]


def resolve(value):
    """Expand "~" and resolve a path to an absolute one.

    Args:
        value: A path string or Path.

    Returns:
        The absolute, resolved Path (all printed paths are absolute).
    """
    return Path(value).expanduser().resolve()


def load_json(path, what):
    """Read and parse a JSON file.

    Args:
        path: File to read (UTF-8).
        what: Human-readable name used in error messages.

    Returns:
        The parsed JSON value.

    Raises:
        CliError: If the file is missing, unreadable or not valid JSON.
    """
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CliError(f"{what} not found at {path}")
    except (OSError, UnicodeDecodeError) as e:
        raise CliError(f"cannot read {what} at {path}: {e}")
    except (ValueError, RecursionError) as e:
        raise CliError(f"{what} at {path} is not valid JSON: {e}")


def write_json(path, payload):
    """Write a JSON file (UTF-8, indented, LF newline, trailing newline).

    Args:
        path: Destination file.
        payload: A JSON-serialisable value.

    Raises:
        OSError: If the file cannot be written.

    Side effects:
        Creates or overwrites the file.
    """
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")


def evals_problems(data):
    """List structural problems in a parsed evals.json object.

    Mirrors validate.py checks D3 and D6, so a skill that validates also
    loads here.

    Args:
        data: The parsed top-level object (a dict).

    Returns:
        A list of problem messages, empty when the structure is valid.
    """
    problems = []
    if not isinstance(data.get("skill_name"), str):
        problems.append("skill_name must be a string")
    for key, _ in TRIGGER_SOURCES:
        if not is_str_list(data.get(key)):
            problems.append(f"{key} must be an array of strings")
    evals = data.get("evals")
    if not isinstance(evals, list):
        problems.append("evals must be an array")
        return problems
    seen = set()
    for i, ev in enumerate(evals):
        label = f"evals[{i}]"
        if not isinstance(ev, dict):
            problems.append(f"{label} must be an object")
            continue
        if not is_int(ev.get("id")):
            problems.append(f"{label}.id must be an integer")
        elif ev["id"] in seen:
            problems.append(f"{label} has duplicate id {ev['id']}")
        else:
            seen.add(ev["id"])
        if not isinstance(ev.get("prompt"), str):
            problems.append(f"{label}.prompt must be a string")
        assertions = ev.get("assertions", [])
        if not isinstance(assertions, list):
            problems.append(f"{label}.assertions must be an array")
        else:
            for j, a in enumerate(assertions):
                if not isinstance(a, dict):
                    problems.append(f"{label}.assertions[{j}] must be an object")
    return problems


def load_evals(skill_path):
    """Load and validate <skill>/evals/evals.json.

    Args:
        skill_path: The skill directory.

    Returns:
        The parsed evals.json dict.

    Raises:
        CliError: If the skill path is not a directory, the file is missing
            or malformed, or its structure is invalid.
    """
    if not skill_path.is_dir():
        raise CliError(f"skill path is not a directory: {skill_path}")
    path = skill_path / "evals" / "evals.json"
    data = load_json(path, "evals.json")
    if not isinstance(data, dict):
        raise CliError(f"evals.json at {path} is malformed: top level must be an object")
    problems = evals_problems(data)
    if problems:
        raise CliError([f"evals.json at {path} is malformed:", *("  - " + p for p in problems)])
    return data


def remove_path(path):
    """Delete a directory tree, file or symlink.

    Args:
        path: The Path to remove.

    Raises:
        OSError: If the removal fails.

    Side effects:
        Deletes the path. A symlink is unlinked, never followed.
    """
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()


def guard_force_target(runs, skill):
    """Refuse to delete a directory that --force must never remove.

    Args:
        runs: The resolved runs directory about to be deleted.
        skill: The resolved skill directory.

    Raises:
        CliError: If runs is a filesystem root, the home or working
            directory, an ancestor of the working directory, the skill
            itself, or one of the skill's parents.
    """
    cwd = Path.cwd().resolve()
    protected = {Path(runs.anchor), Path.home().resolve(), cwd}
    if (
        runs in protected
        or runs == skill
        or runs in skill.parents
        or runs in cwd.parents
    ):
        raise CliError(f"refusing to remove {runs} with --force")


def cmd_init(args):
    """Implement "init": create an empty runs directory.

    Args:
        args: Parsed arguments (skill_path, runs_dir, force).

    Returns:
        0 on success.

    Raises:
        CliError: If evals.json is unusable, the runs directory exists
            without --force, --force targets a protected path, or a
            filesystem operation fails.

    Side effects:
        Optionally deletes the existing runs directory, creates
        trigger_results.json, meta.json and fidelity/eval_<id>/ directories,
        and prints each created absolute path.
    """
    skill = resolve(args.skill_path)
    runs = resolve(args.runs_dir)
    doc = load_evals(skill)

    # follow_symlinks=False so a dangling symlink also counts as existing.
    exists = runs.exists(follow_symlinks=False)
    if exists:
        if not args.force:
            raise CliError(f"runs directory already exists: {runs} (use --force to overwrite)")
        guard_force_target(runs, skill)

    prompts = [(p, exp) for key, exp in TRIGGER_SOURCES for p in doc[key]]
    results = [
        {"id": i, "prompt": prompt, "expected": expected, "actual": None}
        for i, (prompt, expected) in enumerate(prompts, start=1)
    ]
    trigger_path = runs / "trigger_results.json"
    meta_path = runs / "meta.json"
    fidelity = runs / "fidelity"
    eval_dirs = [fidelity / f"eval_{ev['id']}" for ev in doc["evals"]]
    try:
        if exists:
            remove_path(runs)
        # parents=True also creates the runs directory itself.
        fidelity.mkdir(parents=True)
        write_json(trigger_path, {"results": results})
        write_json(meta_path, {})
        for d in eval_dirs:
            d.mkdir()
    except OSError as e:
        raise CliError(f"filesystem operation failed: {e}")

    for path in (runs, trigger_path, meta_path, *eval_dirs):
        sys.stdout.write(f"Created {path}\n")
    return 0


def load_trigger_results(runs):
    """Load and validate trigger_results.json.

    Args:
        runs: The runs directory.

    Returns:
        The list of result dicts. "actual" may still be None here; the
        caller aborts on nulls.

    Raises:
        CliError: If the file is missing, malformed, empty, or contains
            entries with wrong types or illegal verdicts.
    """
    path = runs / "trigger_results.json"
    data = load_json(path, "trigger_results.json")
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise CliError(f"trigger_results.json at {path} must be an object with a 'results' array")
    problems = []
    for i, r in enumerate(data["results"]):
        label = f"results[{i}]"
        if not isinstance(r, dict):
            problems.append(f"{label} must be an object")
            continue
        if not is_int(r.get("id")):
            problems.append(f"{label}.id must be an integer")
        if not isinstance(r.get("prompt"), str):
            problems.append(f"{label}.prompt must be a string")
        if r.get("expected") not in VERDICTS:
            problems.append(f'{label}.expected must be "trigger" or "silent"')
        if "actual" not in r:
            problems.append(f"{label}.actual is missing (use null if not yet recorded)")
        elif r["actual"] is not None and r["actual"] not in VERDICTS:
            problems.append(f'{label}.actual must be "trigger", "silent" or null')
    if problems:
        raise CliError([f"trigger_results.json at {path} is malformed:", *problems])
    if not data["results"]:
        raise CliError(f"trigger_results.json at {path} contains no results")
    return data["results"]


def stale_results_notes(doc, results):
    """Warn when recorded prompts no longer match evals.json.

    Scoring an old runs directory against an edited evals.json would
    otherwise pass silently.

    Args:
        doc: The parsed evals.json.
        results: The recorded trigger results.

    Returns:
        A list with one WARN line describing the mismatch, or an empty list
        when the (prompt, expected) pairs match as multisets. Never gates.
    """
    expected = Counter((p, exp) for key, exp in TRIGGER_SOURCES for p in doc[key])
    recorded = Counter((r["prompt"], r["expected"]) for r in results)
    # Counter subtraction keeps only positive counts, i.e. true differences.
    missing = expected - recorded
    extra = recorded - expected
    parts = []
    if missing:
        sample = clip(next(iter(missing))[0], 40)
        parts.append(
            f"{sum(missing.values())} prompt(s) in evals.json not recorded (e.g. {sample!r})"
        )
    if extra:
        sample = clip(next(iter(extra))[0], 40)
        parts.append(
            f"{sum(extra.values())} recorded prompt(s) not in evals.json (e.g. {sample!r})"
        )
    if not parts:
        return []
    return [
        "WARN: trigger_results.json does not match evals.json: "
        + "; ".join(parts) + "; results may be stale"
    ]


def compute_trigger_metrics(results):
    """Compute accuracy, precision and recall from trigger results.

    Args:
        results: Result dicts whose "actual" values are all non-null. Must be
            non-empty; the loader rejects an empty result set.

    Returns:
        A dict with total, correct, accuracy, precision and recall.
        TP/FP/FN/TN follow the standard confusion-matrix definitions;
        precision and recall are 1.0 when their denominator is zero.
    """
    counts = Counter((r["expected"], r["actual"]) for r in results)
    tp = counts["trigger", "trigger"]
    fn = counts["trigger", "silent"]
    fp = counts["silent", "trigger"]
    correct = tp + counts["silent", "silent"]
    total = len(results)
    return {
        "total": total,
        "correct": correct,
        "accuracy": correct / total,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
    }


def verdict(ok, reason):
    """Build a scorer result tuple.

    Args:
        ok: Whether the assertion passed (any truthy value).
        reason: Failure explanation used when ok is falsy.

    Returns:
        (True, "") on pass, otherwise (False, reason).
    """
    return (True, "") if ok else (False, reason)


def score_contains(value, output, ctx, label):
    """Score a "contains" assertion.

    Args:
        value: Text that must appear in the output.
        output: The recorded model output.
        ctx: Shared Context (unused).
        label: Assertion label (unused).

    Returns:
        (passed, reason). Fails if value is not a string or is absent.
    """
    if not isinstance(value, str):
        return False, "contains value must be a string"
    return verdict(value in output, f"text not found in output: {clip(value)}")


def score_not_contains(value, output, ctx, label):
    """Score a "not_contains" assertion.

    Args:
        value: Text that must not appear in the output.
        output: The recorded model output.
        ctx: Shared Context (unused).
        label: Assertion label (unused).

    Returns:
        (passed, reason). Fails if value is not a string or is present.
    """
    if not isinstance(value, str):
        return False, "not_contains value must be a string"
    return verdict(value not in output, f"forbidden text found in output: {clip(value)}")


def score_contains_any(value, output, ctx, label):
    """Score a "contains_any" assertion.

    Args:
        value: A non-empty list of strings; at least one must appear.
        output: The recorded model output.
        ctx: Shared Context (unused).
        label: Assertion label (unused).

    Returns:
        (passed, reason). Fails on an empty or non-string-list value.
    """
    if not value or not is_str_list(value):
        return False, "contains_any value must be a non-empty array of strings"
    return verdict(
        any(s in output for s in value),
        f"none of the candidates found in output: {clip(value)}",
    )


def _raise_timeout(signum, frame):
    """SIGALRM handler that aborts a running regex match.

    Args:
        signum: Signal number (unused).
        frame: Interrupted stack frame (unused).

    Raises:
        RegexTimeout: Always.
    """
    raise RegexTimeout()


def _regex_worker(pattern, text, conn):
    """Child-process worker for timed_search's non-alarm path.

    Args:
        pattern: Regular expression source.
        text: Text to search.
        conn: The send end of the parent's pipe.

    Side effects:
        Sends one (kind, value) tuple and closes the pipe. "ok" carries a
        bool ("pattern matched"); the other kinds carry an error message:
        "re.error", "RecursionError" or "OverflowError".
    """
    try:
        conn.send(("ok", re.search(pattern, text) is not None))
    except re.error as e:
        conn.send(("re.error", str(e)))
    except (RecursionError, OverflowError) as e:
        conn.send((type(e).__name__, str(e)))
    finally:
        conn.close()


def _search_in_process(pattern, text):
    """Run re.search in a short-lived daemon process with a join timeout.

    A worker thread cannot be used: the regex engine holds the GIL for the
    whole match, so a catastrophic pattern in a thread would freeze the
    waiting thread too. On Windows the per-call spawn cost (a few hundred
    milliseconds) is the price of the timeout actually working.

    Args:
        pattern: Regular expression source.
        text: Text to search.

    Returns:
        True if the pattern matched, False otherwise.

    Raises:
        RegexTimeout: If matching exceeds REGEX_TIMEOUT_SECONDS.
        re.error: If the pattern does not compile or the worker died
            before reporting a result.
    """
    ctx = multiprocessing.get_context("spawn")
    recv, send = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_regex_worker, args=(pattern, text, send), daemon=True)
    try:
        proc.start()
    except OSError as e:
        send.close()
        recv.close()
        raise re.error(f"cannot run regex worker: {e}")
    send.close()  # the parent keeps only the receive end
    proc.join(REGEX_TIMEOUT_SECONDS)
    if proc.is_alive():
        proc.terminate()
        proc.join()
        raise RegexTimeout()
    try:
        kind, value = recv.recv()
    except (EOFError, OSError):
        raise re.error(f"regex worker exited with code {proc.exitcode}")
    finally:
        recv.close()
    if kind == "ok":
        return value
    if kind == "re.error":
        raise re.error(value)
    if kind in ("RecursionError", "OverflowError"):
        raise {"RecursionError": RecursionError, "OverflowError": OverflowError}[kind](value)
    raise re.error(f"regex worker reported unknown status: {kind}")


def timed_search(pattern, text):
    """Run re.search with a wall-clock limit on every platform.

    POSIX uses a SIGALRM interval timer. Windows has no setitimer, and a
    worker thread would not work either (the regex engine holds the GIL for
    the whole match), so the match runs in a separate daemon process joined
    with a timeout.

    Args:
        pattern: Regular expression source.
        text: Text to search.

    Returns:
        True if the pattern matched, False otherwise (both paths).

    Raises:
        RegexTimeout: If matching exceeds REGEX_TIMEOUT_SECONDS.
        re.error: If the pattern does not compile.

    Side effects:
        Under the alarm path, temporarily installs a SIGALRM handler and an
        interval timer and restores the previous handler and timer
        afterwards. Under the process path, spawns one short-lived daemon
        process per call.
    """
    if HAS_ALARM:
        try:
            previous = signal.signal(signal.SIGALRM, _raise_timeout)
        except ValueError:
            # signal.signal only works in the main thread; fall through to
            # the process path.
            pass
        else:
            previous_timer = signal.getitimer(signal.ITIMER_REAL)
            signal.setitimer(signal.ITIMER_REAL, REGEX_TIMEOUT_SECONDS)
            try:
                return re.search(pattern, text) is not None
            finally:
                signal.setitimer(signal.ITIMER_REAL, previous_timer)
                signal.signal(signal.SIGALRM, previous)
    return _search_in_process(pattern, text)


def score_regex(value, output, ctx, label):
    """Score a "regex" assertion.

    Args:
        value: A Python regular expression searched in the output.
        output: The recorded model output.
        ctx: Shared Context (unused).
        label: Assertion label (unused).

    Returns:
        (passed, reason). A pattern that is too long, fails to compile or
        times out is a scoring error and counts as a failure.
    """
    if not isinstance(value, str):
        return False, "regex value must be a string"
    if len(value) > MAX_REGEX_CHARS:
        return False, f"scoring error: regex longer than {MAX_REGEX_CHARS} characters"
    try:
        found = timed_search(value, output)
    except RegexTimeout:
        return False, (
            f"scoring error: regex timed out after {REGEX_TIMEOUT_SECONDS:g}s "
            "(possible catastrophic backtracking)"
        )
    except re.error as e:
        return False, f"scoring error: regex failed to compile: {e}"
    except (RecursionError, OverflowError) as e:
        return False, f"scoring error: regex failed to run: {e}"
    return verdict(found, f"regex did not match: {clip(value)}")


def probe_path(ctx, base, value):
    """Resolve a file_reference value against one base, with caching.

    Args:
        ctx: Shared Context holding the probe cache.
        base: Directory to join the value to.
        value: The relative path from the assertion.

    Returns:
        A (resolved target, exists, outside_base) tuple, cached per
        (base, value) so repeated references cost one stat call.

    Raises:
        OSError, ValueError, RuntimeError: If the path cannot be resolved;
            the caller turns these into a scoring error.
    """
    key = (base, value)
    hit = ctx.probes.get(key)
    if hit is None:
        target = (base / value).resolve()
        hit = ctx.probes[key] = (target, target.exists(), not target.is_relative_to(base))
    return hit


def score_file_reference(value, output, ctx, label):
    """Score a "file_reference" assertion with two-step resolution.

    The value is tried relative to the skill's directory first (files the
    skill ships), then relative to the working directory (files the skill
    writes elsewhere in the project).

    Args:
        value: A relative path.
        output: The recorded model output (unused).
        ctx: Shared Context; its bases give the two directories.
        label: Assertion label, used in the INFO message.

    Returns:
        (passed, reason). A failure names both locations that were tried.

    Side effects:
        Appends an INFO message to ctx.infos for each candidate that
        resolves outside its base (path traversal is allowed, not gated).
    """
    if not isinstance(value, str) or not value:
        return False, "file_reference value must be a non-empty string"
    tried = []
    try:
        for base in ctx.bases:
            target, exists, outside = probe_path(ctx, base, value)
            tried.append(target)
            if outside:
                ctx.infos.append(
                    f"file_reference assertion {label!r} in eval {ctx.eval_id} "
                    f"resolves outside the project tree: {target}"
                )
            if exists:
                return True, ""
    except (OSError, ValueError, RuntimeError) as e:
        return False, f"scoring error: cannot resolve path: {e}"
    tried_text = "; ".join(
        f"tried {base}: {target}" for base, target in zip(ctx.bases, tried)
    )
    return False, f"path does not exist ({tried_text})"


# Dispatch table from assertion type to scorer. Each scorer takes
# (value, output, ctx, label) and returns (passed, reason). The keys must
# match ALLOWED_ASSERTION_TYPES in validate.py; any other type fails.
SCORERS = {
    "contains": score_contains,
    "not_contains": score_not_contains,
    "contains_any": score_contains_any,
    "regex": score_regex,
    "file_reference": score_file_reference,
}


def assertion_label(assertion, index):
    """Name an assertion for reports.

    Args:
        assertion: The assertion (any object).
        index: Its position within the eval.

    Returns:
        The assertion's id as a string, or "#<index>" if it has none.
    """
    aid = assertion.get("id") if isinstance(assertion, dict) else None
    return str(aid) if aid is not None else f"#{index}"


def score_assertion(assertion, output, ctx, label):
    """Score one assertion against a recorded output.

    Args:
        assertion: The assertion object from evals.json.
        output: The recorded model output.
        ctx: Shared Context.
        label: The assertion's report label.

    Returns:
        (passed, reason); reason is empty on pass. An unknown or
        non-string type fails with the type named.
    """
    if not isinstance(assertion, dict):
        return False, "assertion is not an object"
    a_type = assertion.get("type")
    # Guard the lookup: an unhashable type (such as a list) would raise.
    scorer = SCORERS.get(a_type) if isinstance(a_type, str) else None
    if scorer is None:
        return False, f"unknown assertion type: {a_type!r}"
    return scorer(assertion.get("value"), output, ctx, label)


def read_output(path):
    """Read a recorded with_skill.txt, within the size limit.

    Args:
        path: Path to the output file.

    Returns:
        A (text, note) tuple where exactly one is None. note explains why
        the eval is "not-run": file missing, unreadable, not UTF-8, or
        longer than MAX_OUTPUT_CHARS.
    """
    try:
        # Text mode with a bounded read: universal newlines are applied and
        # at most MAX_OUTPUT_CHARS + 1 characters are ever loaded.
        with open(path, encoding="utf-8") as f:
            text = f.read(MAX_OUTPUT_CHARS + 1)
    except FileNotFoundError:
        return None, f"not-run: with_skill.txt missing at {path}"
    except (OSError, UnicodeDecodeError) as e:
        return None, f"not-run: cannot read {path}: {e}"
    if len(text) > MAX_OUTPUT_CHARS:
        return None, f"not-run: with_skill.txt at {path} exceeds {MAX_OUTPUT_CHARS} characters"
    return text, None


def evaluate_eval(ev, runs, ctx):
    """Score every assertion of one eval.

    Args:
        ev: The eval dict from evals.json.
        runs: The runs directory.
        ctx: Shared Context (its eval_id is updated).

    Returns:
        An EvalResult. If the output cannot be read the status is
        "not-run" and every assertion counts as failed, but scoring of the
        other evals continues. An eval passes only if all assertions pass.
    """
    assertions = ev.get("assertions", [])
    result = EvalResult(ev["id"], prompt_head(ev["prompt"]), len(assertions))
    ctx.eval_id = ev["id"]
    output, note = read_output(runs / "fidelity" / f"eval_{ev['id']}" / "with_skill.txt")
    if note is not None:
        result.status = "not-run"
        result.note = note
        result.failures = [
            {"assertion_id": assertion_label(a, i), "reason": note}
            for i, a in enumerate(assertions)
        ]
        return result

    for i, a in enumerate(assertions):
        label = assertion_label(a, i)
        passed, reason = score_assertion(a, output, ctx, label)
        if passed:
            result.assertions_passed += 1
        else:
            result.failures.append({"assertion_id": label, "reason": reason})
    if result.failures:
        result.status = "fail"
    return result


def load_baseline(path):
    """Load a previous result written with --json, for delta reporting.

    Args:
        path: The baseline file.

    Returns:
        A dict with accuracy, precision and pass_rate floats.

    Raises:
        CliError: If the file is unreadable or not in the shape this
            script emits (a "result" of pass/fail, trigger.accuracy,
            trigger.precision and fidelity.pass_rate in [0, 1]).
    """
    data = load_json(path, "baseline result")
    problems = []
    values = {}
    if not isinstance(data, dict) or data.get("result") not in ("pass", "fail"):
        problems.append("top-level 'result' must be \"pass\" or \"fail\"")
        data = {}
    for block, key in BASELINE_FIELDS:
        section = data.get(block)
        value = section.get(key) if isinstance(section, dict) else None
        if is_unit(value):
            values[key] = float(value)
        else:
            problems.append(f"{block}.{key} must be a number between 0 and 1")
    if problems:
        raise CliError(
            [f"baseline result at {path} is not in the --json format emitted by this script:",
             *("  - " + p for p in problems)]
        )
    return values


def load_meta(runs, notes):
    """Load the optional meta.json for echoing into the result.

    Args:
        runs: The runs directory.
        notes: List that receives a WARN if the file exists but is unusable.

    Returns:
        The meta dict, or None if absent or unusable. A bad meta.json never
        fails scoring.
    """
    path = runs / "meta.json"
    try:
        data = load_json(path, "meta.json")
    except CliError as e:
        # Only warn when the file is there; a missing file is normal.
        if path.exists():
            notes.append(f"WARN: ignoring unreadable meta.json: {e}")
        return None
    if not isinstance(data, dict):
        notes.append(f"WARN: ignoring meta.json at {path}: expected an object")
        return None
    return data


def check_threshold(name, value):
    """Validate a threshold option.

    Args:
        name: Option name for the message.
        value: The parsed float.

    Raises:
        CliError: If the value is not a finite number between 0 and 1
            (this also rejects NaN, which argparse's float type accepts).
    """
    if not is_unit(value):
        raise CliError(f"{name} must be a number between 0 and 1")


def render_text(result, evals, notes, baseline_path, baseline, reasons):
    """Format the human-readable report.

    Args:
        result: The result dict built by cmd_score.
        evals: The EvalResult objects (used directly, so no re-parsing).
        notes: INFO and WARN lines to print first.
        baseline_path: Path of the baseline file, or None.
        baseline: The loaded baseline values, or None.
        reasons: Gate failure reasons; empty when all gates passed.

    Returns:
        The full report text ending with the Summary and Exit lines.
    """
    t, f = result["trigger"], result["fidelity"]
    lines = list(notes)
    if notes:
        lines.append("")
    lines += [
        "Trigger tests:",
        f"    total: {t['total']}",
        f"    correct: {t['correct']}",
        f"    accuracy: {t['accuracy']:.3f}   (threshold {t['threshold']:.2f}, {t['gate'].upper()})",
        f"    precision: {t['precision']:.3f}",
        f"    recall: {t['recall']:.3f}",
        "",
        "Fidelity tests:",
    ]
    for ev in evals:
        suffix = " [not-run]" if ev.status == "not-run" else ""
        lines.append(
            f'    eval {ev.id} (prompt: "{ev.prompt_head}"): '
            f"{ev.assertions_passed}/{ev.assertions_total} assertions passed{suffix}"
        )
        if ev.status == "not-run":
            lines.append(f"        {ev.note}")
        else:
            lines.extend(f"        - {x['assertion_id']}: {x['reason']}" for x in ev.failures)
    lines.append(
        f"    pass rate: {f['pass_rate']:.3f} (threshold {f['threshold']:.2f}, {f['gate'].upper()})"
    )
    if baseline is not None:
        delta = result["baseline_delta"]
        lines += ["", f"Regression vs baseline at {baseline_path}:"]
        for label, key, new in (
            ("accuracy ", "accuracy", t["accuracy"]),
            ("precision", "precision", t["precision"]),
            ("pass rate", "pass_rate", f["pass_rate"]),
        ):
            lines.append(f"    {label}  {baseline[key]:.3f} -> {new:.3f} ({delta[key]:+.3f})")
    meta = result.get("meta")
    if meta:
        lines += ["", "Meta: " + ", ".join(f"{k}={clip(v, 120)}" for k, v in meta.items())]
    lines.append("")
    lines.append(f"Summary: FAIL. {'; '.join(reasons)}." if reasons else "Summary: PASS.")
    lines.append(f"Exit: {result['exit_code']}")
    return "\n".join(lines) + "\n"


def cmd_score(args):
    """Implement "score": compute metrics, apply gates and print the report.

    Args:
        args: Parsed arguments (skill_path, runs_dir, thresholds, json,
            baseline_result).

    Returns:
        0 if every gate passed, otherwise 1.

    Raises:
        CliError: For bad thresholds, unusable evals.json, baseline or
            trigger results, a missing runs directory, or any trigger
            result whose "actual" is null (reported without scoring).

    Side effects:
        Reads the runs directory and writes the report to stdout. In --json
        mode the INFO and WARN notes go to stderr instead.
    """
    skill = resolve(args.skill_path)
    runs = resolve(args.runs_dir)
    check_threshold("--accuracy-threshold", args.accuracy_threshold)
    check_threshold("--passrate-threshold", args.passrate_threshold)

    doc = load_evals(skill)
    baseline_path = resolve(args.baseline_result) if args.baseline_result else None
    baseline = load_baseline(baseline_path) if baseline_path else None
    if not runs.is_dir():
        raise CliError(f"runs directory does not exist or is not a directory: {runs}")

    results = load_trigger_results(runs)
    # A null "actual" is a hard error: list every one and score nothing.
    nulls = [r for r in results if r["actual"] is None]
    if nulls:
        raise CliError(
            [f'trigger result id {r["id"]} has "actual": null '
             f"(prompt: {clip(r['prompt'], PROMPT_HEAD_CHARS)})" for r in nulls]
        )

    notes = [
        f"INFO: {key} has {len(doc[key])} prompt(s); guidance is "
        f"{TRIGGER_GUIDANCE[key][0]}-{TRIGGER_GUIDANCE[key][1]}, not enforced"
        for key, _ in TRIGGER_SOURCES
        if len(doc[key]) < TRIGGER_GUIDANCE[key][0]
    ]
    notes.extend(stale_results_notes(doc, results))
    trig = compute_trigger_metrics(results)

    infos = []
    # Both file_reference bases are resolved once for the whole run.
    ctx = Context((skill, Path.cwd().resolve()), infos)
    evals = [evaluate_eval(ev, runs, ctx) for ev in doc["evals"]]
    total = sum(e.assertions_total for e in evals)
    passed = sum(e.assertions_passed for e in evals)
    if total == 0:
        notes.append("WARN: no assertions defined")
    pass_rate = ratio(passed, total)
    notes.extend(f"INFO: {i}" for i in infos)

    acc_thr, pass_thr = args.accuracy_threshold, args.passrate_threshold
    # A zero-assertion run has nothing to measure: its gate cannot pass,
    # even though ratio() reports 1.0 for the empty denominator.
    pass_gate = "fail" if total == 0 else gate(pass_rate, pass_thr)
    reasons = []
    if gate(trig["accuracy"], acc_thr) == "fail":
        reasons.append(f"accuracy {trig['accuracy']:.3f} below threshold {acc_thr:.2f}")
    if total == 0:
        reasons.append(
            "assertion pass-rate gate cannot pass with zero assertions; "
            "define assertions or record human acceptance for qualitative outputs"
        )
    elif pass_gate == "fail":
        reasons.append(f"assertion pass rate {pass_rate:.3f} below threshold {pass_thr:.2f}")
    not_run = [str(e.id) for e in evals if e.status == "not-run"]
    if not_run:
        reasons.append(
            f"{len(not_run)} eval(s) not run (missing or unusable with_skill.txt): "
            f"{', '.join(not_run)}"
        )

    delta = None
    if baseline is not None:
        delta = {
            "accuracy": round(trig["accuracy"] - baseline["accuracy"], 6),
            "precision": round(trig["precision"] - baseline["precision"], 6),
            "pass_rate": round(pass_rate - baseline["pass_rate"], 6),
        }
        drop = baseline["precision"] - trig["precision"]
        # Absolute drop gates (with EPSILON slack); relative drop is INFO.
        if drop > MAX_PRECISION_DROP + EPSILON:
            reasons.append(f"precision regression: dropped {drop:.3f} (limit {MAX_PRECISION_DROP:.2f})")
        if drop > EPSILON and baseline["precision"] > 0:
            notes.append(f"INFO: precision relative drop {100.0 * drop / baseline['precision']:.1f}% vs baseline")

    meta = load_meta(runs, notes)
    result = {
        "skill_name": doc["skill_name"],
        "result": "fail" if reasons else "pass",
        "trigger": {**trig, "threshold": acc_thr, "gate": gate(trig["accuracy"], acc_thr)},
        "fidelity": {
            "total_assertions": total,
            "passed": passed,
            "pass_rate": pass_rate,
            "threshold": pass_thr,
            "gate": pass_gate,
            "evals": [e.as_dict() for e in evals],
        },
        "baseline_delta": delta,
        "exit_code": 1 if reasons else 0,
    }
    if meta is not None:
        result["meta"] = meta

    if args.json:
        # stdout must hold exactly one JSON object, so notes use stderr.
        for note in notes:
            sys.stderr.write(note + "\n")
        sys.stdout.write(json.dumps(result, indent=2) + "\n")
    else:
        sys.stdout.write(render_text(result, evals, notes, baseline_path, baseline, reasons))
    return result["exit_code"]


def build_parser():
    """Create the command-line parser with its init and score subcommands.

    Returns:
        An ArgParser whose subcommands set args.func to cmd_init or
        cmd_score.
    """
    parser = ArgParser(
        prog="run_evals.py",
        description="Score and aggregate recorded behavioral-test results for an agent skill.",
    )
    sub = parser.add_subparsers(dest="command", metavar="{init,score}", required=True)

    p_init = sub.add_parser("init", help="create an empty runs directory")
    p_init.add_argument("--skill-path", required=True)
    p_init.add_argument("--runs-dir", required=True)
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_score = sub.add_parser("score", help="score a filled-in runs directory")
    p_score.add_argument("--skill-path", required=True)
    p_score.add_argument("--runs-dir", required=True)
    p_score.add_argument("--accuracy-threshold", type=float, default=DEFAULT_THRESHOLD)
    p_score.add_argument("--passrate-threshold", type=float, default=DEFAULT_THRESHOLD)
    p_score.add_argument("--json", action="store_true")
    p_score.add_argument("--baseline-result")
    p_score.set_defaults(func=cmd_score)
    return parser


def main(argv=None):
    """Parse arguments, run the chosen subcommand and map errors to exit 1.

    Args:
        argv: Argument list for testing; defaults to sys.argv[1:].

    Returns:
        The subcommand's exit code, or 1 after printing "error: ..." lines
        for a CliError or OSError.

    Side effects:
        Writes error messages to stderr.
    """
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except CliError as e:
        for message in e.messages:
            sys.stderr.write(f"error: {message}\n")
    except OSError as e:
        sys.stderr.write(f"error: filesystem operation failed: {e}\n")
    return 1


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
