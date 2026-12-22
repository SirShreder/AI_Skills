#!/usr/bin/env python3
"""Regression self-test for the placeholder check in `validate-readme.py`.

The check must reject real leftover markers (uppercase `TODO` / `PLACEHOLDER`,
`Lorem ipsum`, unsubstituted `{{ }}`) while letting ordinary prose use the bare
word — which is exactly what a README describing this validator does. Run it
after any edit to the placeholder logic:

    python scripts/selftest.py
"""
import importlib.util
import sys
from pathlib import Path

VALIDATOR = Path(__file__).resolve().with_name("validate-readme.py")

# (case name, README text, expected outcome) — True means the check passes.
CASES = (
    ("prose, lowercase singular", "an unresolved template placeholder, before", True),
    ("prose, lowercase plural", "leftover placeholders for a README", True),
    ("prose, capitalized", "Placeholder", True),
    ("marker, TODO", "TODO: finish this", False),
    ("marker, PLACEHOLDER", "PLACEHOLDER", False),
    ("html comment marker", "<!-- TODO -->", True),
    ("template braces", "{{ NAME }}", False),
    ("lorem ipsum", "Lorem ipsum dolor", False),
)


def load_validator():
    """Import the validator by path, since its filename is not a module name."""
    spec = importlib.util.spec_from_file_location("validate_readme", VALIDATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    if not VALIDATOR.exists():
        print("FATAL: %s not found" % VALIDATOR)
        return 2
    module = load_validator()
    failures = 0
    for name, text, expect_pass in CASES:
        try:
            module.no_placeholders(text)
            passed = True
        except module.Failure:
            passed = False
        ok = passed is expect_pass
        if not ok:
            failures += 1
        print("%-4s %-26s expected=%-6s actual=%s"
              % ("ok" if ok else "FAIL", name,
                 "pass" if expect_pass else "reject",
                 "pass" if passed else "reject"))
    print("%d/%d cases behave as intended" % (len(CASES) - failures, len(CASES)))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
