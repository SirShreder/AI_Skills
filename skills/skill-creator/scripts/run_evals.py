#!/usr/bin/env python3
"""Score and aggregate recorded behavioral-test results for a Cline skill.

Subcommands:
    init    create an empty runs directory for the AI to fill in
    score   read a filled-in runs directory and compute the metrics

This script never runs a model, never invokes Cline, and never touches the
network. It only reads recorded outputs from disk.

Note on --baseline-result: the spec names the keys result.trigger.accuracy,
result.trigger.precision and result.fidelity.pass_rate, where "result" means
the whole JSON object emitted by `score --json`. In that object the "trigger"
and "fidelity" blocks sit at the top level, so the keys actually read are
trigger.accuracy, trigger.precision and fidelity.pass_rate.

Recorded outputs larger than MAX_OUTPUT_CHARS characters are not loaded; the
eval is reported as not-run instead of exhausting memory.
"""

import argparse
import json
import math
import re
import shutil
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_THRESHOLD = 0.80
MAX_PRECISION_DROP = 0.10
EPSILON = 1e-9
MIN_PROMPTS_GUIDANCE = 8
PROMPT_HEAD_CHARS = 60
MAX_OUTPUT_CHARS = 10_000_000
VERDICTS = frozenset(("trigger", "silent"))
TRIGGER_SOURCES = (("should_trigger", "trigger"), ("should_not_trigger", "silent"))
BASELINE_FIELDS = (
    ("trigger", "accuracy"),
    ("trigger", "precision"),
    ("fidelity", "pass_rate"),
)


class CliError(Exception):
    """A controlled failure: print each message as 'error: ...' and exit 1."""

    def __init__(self, messages):
        self.messages = [messages] if isinstance(messages, str) else list(messages)
        super().__init__("; ".join(self.messages))


class ArgParser(argparse.ArgumentParser):
    def error(self, message):
        sys.stderr.write(f"error: {message}\n")
        sys.exit(1)


@dataclass(slots=True)
class Context:
    bases: tuple
    infos: list
    eval_id: int = 0
    probes: dict = field(default_factory=dict)


@dataclass(slots=True)
class EvalResult:
    id: int
    prompt_head: str
    assertions_total: int
    assertions_passed: int = 0
    status: str = "pass"
    failures: list = field(default_factory=list)
    note: str = ""

    def as_dict(self):
        return {
            "id": self.id,
            "prompt_head": self.prompt_head,
            "assertions_passed": self.assertions_passed,
            "assertions_total": self.assertions_total,
            "status": self.status,
            "failures": self.failures,
        }


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def is_unit(value):
    return is_number(value) and 0.0 <= value <= 1.0


def is_str_list(value):
    return isinstance(value, list) and all(isinstance(s, str) for s in value)


def ratio(numerator, denominator):
    return numerator / denominator if denominator else 1.0


def gate(value, threshold):
    return "pass" if value >= threshold else "fail"


def clip(text, limit=80):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def prompt_head(prompt):
    return " ".join(prompt.split())[:PROMPT_HEAD_CHARS]


def resolve(value):
    return Path(value).expanduser().resolve()


def load_json(path, what):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CliError(f"{what} not found at {path}")
    except (OSError, UnicodeDecodeError) as e:
        raise CliError(f"cannot read {what} at {path}: {e}")
    except (ValueError, RecursionError) as e:
        raise CliError(f"{what} at {path} is not valid JSON: {e}")


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")


def evals_problems(data):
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
        if not isinstance(ev.get("assertions", []), list):
            problems.append(f"{label}.assertions must be an array")
    return problems


def load_evals(skill_path):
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
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()


def guard_force_target(runs, skill):
    protected = {Path(runs.anchor), Path.home().resolve(), Path.cwd().resolve()}
    if runs in protected or runs == skill or runs in skill.parents:
        raise CliError(f"refusing to remove {runs} with --force")


def cmd_init(args):
    skill = resolve(args.skill_path)
    runs = resolve(args.runs_dir)
    doc = load_evals(skill)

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


def compute_trigger_metrics(results):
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
    return (True, "") if ok else (False, reason)


def score_contains(value, output, ctx, label):
    if not isinstance(value, str):
        return False, "contains value must be a string"
    return verdict(value in output, f"text not found in output: {clip(value)}")


def score_not_contains(value, output, ctx, label):
    if not isinstance(value, str):
        return False, "not_contains value must be a string"
    return verdict(value not in output, f"forbidden text found in output: {clip(value)}")


def score_contains_any(value, output, ctx, label):
    if not value or not is_str_list(value):
        return False, "contains_any value must be a non-empty array of strings"
    return verdict(
        any(s in output for s in value),
        f"none of the candidates found in output: {clip(value)}",
    )


def score_regex(value, output, ctx, label):
    if not isinstance(value, str):
        return False, "regex value must be a string"
    try:
        found = re.search(value, output)
    except re.error as e:
        return False, f"scoring error: regex failed to compile: {e}"
    except (RecursionError, OverflowError) as e:
        return False, f"scoring error: regex failed to run: {e}"
    return verdict(found, f"regex did not match: {clip(value)}")


def probe_path(ctx, base, value):
    """Return (resolved target, exists, outside_base), cached per (base, value)."""
    key = (base, value)
    hit = ctx.probes.get(key)
    if hit is None:
        target = (base / value).resolve()
        hit = ctx.probes[key] = (target, target.exists(), not target.is_relative_to(base))
    return hit


def score_file_reference(value, output, ctx, label):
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
    return False, (
        f"path does not exist (tried skill directory: {tried[0]}; "
        f"tried working directory: {tried[1]})"
    )


SCORERS = {
    "contains": score_contains,
    "not_contains": score_not_contains,
    "contains_any": score_contains_any,
    "regex": score_regex,
    "file_reference": score_file_reference,
}


def assertion_label(assertion, index):
    aid = assertion.get("id") if isinstance(assertion, dict) else None
    return str(aid) if aid is not None else f"#{index}"


def score_assertion(assertion, output, ctx, label):
    """Return (passed, reason). reason is empty on pass."""
    if not isinstance(assertion, dict):
        return False, "assertion is not an object"
    a_type = assertion.get("type")
    scorer = SCORERS.get(a_type) if isinstance(a_type, str) else None
    if scorer is None:
        return False, f"unknown assertion type: {a_type!r}"
    return scorer(assertion.get("value"), output, ctx, label)


def read_output(path):
    """Return (text, note); exactly one of them is None."""
    try:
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
    path = runs / "meta.json"
    try:
        data = load_json(path, "meta.json")
    except CliError as e:
        if path.exists():
            notes.append(f"WARN: ignoring unreadable meta.json: {e}")
        return None
    if not isinstance(data, dict):
        notes.append(f"WARN: ignoring meta.json at {path}: expected an object")
        return None
    return data


def check_threshold(name, value):
    if not is_unit(value):
        raise CliError(f"{name} must be a number between 0 and 1")


def render_text(result, evals, notes, baseline_path, baseline, reasons):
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
    nulls = [r for r in results if r["actual"] is None]
    if nulls:
        raise CliError(
            [f'trigger result id {r["id"]} has "actual": null '
             f"(prompt: {clip(r['prompt'], PROMPT_HEAD_CHARS)})" for r in nulls]
        )

    notes = [
        f"INFO: {key} has {len(doc[key])} prompt(s); guidance is 8-10, not enforced"
        for key, _ in TRIGGER_SOURCES
        if len(doc[key]) < MIN_PROMPTS_GUIDANCE
    ]
    trig = compute_trigger_metrics(results)

    infos = []
    ctx = Context((skill, Path.cwd().resolve()), infos)
    evals = [evaluate_eval(ev, runs, ctx) for ev in doc["evals"]]
    total = sum(e.assertions_total for e in evals)
    passed = sum(e.assertions_passed for e in evals)
    if total == 0:
        notes.append("WARN: no assertions defined")
    pass_rate = ratio(passed, total)
    notes.extend(f"INFO: {i}" for i in infos)

    acc_thr, pass_thr = args.accuracy_threshold, args.passrate_threshold
    reasons = []
    if gate(trig["accuracy"], acc_thr) == "fail":
        reasons.append(f"accuracy {trig['accuracy']:.3f} below threshold {acc_thr:.2f}")
    if gate(pass_rate, pass_thr) == "fail":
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
            "gate": gate(pass_rate, pass_thr),
            "evals": [e.as_dict() for e in evals],
        },
        "baseline_delta": delta,
        "exit_code": 1 if reasons else 0,
    }
    if meta is not None:
        result["meta"] = meta

    if args.json:
        for note in notes:
            sys.stderr.write(note + "\n")
        sys.stdout.write(json.dumps(result, indent=2) + "\n")
    else:
        sys.stdout.write(render_text(result, evals, notes, baseline_path, baseline, reasons))
    return result["exit_code"]


def build_parser():
    parser = ArgParser(
        prog="run_evals.py",
        description="Score and aggregate recorded behavioral-test results for a Cline skill.",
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
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:
        sys.stderr.write(f"error: unexpected failure: {exc}\n")
        sys.exit(1)
