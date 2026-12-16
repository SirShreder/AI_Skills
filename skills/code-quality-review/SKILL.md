---
name: code-quality-review
description: >-
  Use when the user asks to review, check, audit, or verify code for issues, bugs, quality, or best practices; when reviewing a diff, file, module, or pull request before committing or merging; when asking whether code follows best practices or is ready to ship; when asking which algorithm, data structure, or optimization approach fits an implementation problem; when asking to harden, clean up, or improve existing code; and as a self-check before presenting newly written, non-trivial code, even when not asked and even when no code is attached to the request (then review recent changes in the working tree). Do not use for trivial non-logic edits (typos, comments, single config values), edits to environment or config files, code comprehension questions (explain what this does), or requests limited to documentation-only edits with no logic changes; a mixed diff that contains code still qualifies.
---

# Code Quality Review

A unified procedure for verifying code quality and choosing algorithmic approaches, built from fourteen techniques in four categories. The per-technique workflows live in `references/techniques.md`; this body is the phase structure that applies them.

## Entry decision

- Determine which situation applies before running phases.
- Code exists and the user asked for a review: start at Phase 1, then run Phases 4 and 6.
- The problem is not yet implemented: run Phases 1 through 6 in order.
- The agent just wrote non-trivial code and is about to present it: run Phases 4 and 6 without being asked.
- Trivial non-logic edits (comments, formatting, single config values) **MUST NOT** enter this procedure.

## Phase 1: Understand and Baseline

### Step 1.1. Define the problem

- Identify the inputs, outputs, and constraints of the code under review.
- Note the language, runtime, and existing project conventions.

### Step 1.2. Establish the baseline

- Determine the simplest correct implementation of the task (brute force) as the correctness reference.
- Record current behavior: which tests pass, and the current runtime, memory, and complexity profile.

### Step 1.3. Scan the surface

- Run the project's linter and type checker when the project has them configured.
- Inventory findings: duplication, dead code, hardcoded values or secrets, unvalidated inputs, hot paths.

## Phase 2: Design

### Step 2.1. Choose the algorithmic strategy

- Pick exactly one primary strategy by problem shape, using the decision table in `references/techniques.md`:
  - Small search space or need a correctness oracle: **brute force**.
  - Problem splits into independent subproblems: **divide and conquer**.
  - Overlapping subproblems with repeated recomputation: **dynamic programming**.
  - Locally optimal choices provably yield the global optimum: **greedy**.
  - Constraint satisfaction where invalid branches can be abandoned early: **backtracking**.
- State in one sentence why the chosen strategy fits the problem shape.

### Step 2.2. Choose data structures

- Match each hot operation to a structure with the right complexity: hash map or set for O(1) membership and lookup.
- Prefer structures that avoid copies: references, generators, views.

### Step 2.3. Decide the defensive posture

- List every external input and failure point.
- For each, decide the protection: guard clause, null or type check, `try/catch`, or runtime assertion.
- Decide the error policy: fail fast, return a sentinel, or propagate.

## Phase 3: Implement

- Build with the chosen strategy and structures.
- Keep each function focused on one responsibility; name it for what it does.
- **MUST NOT** duplicate existing logic: extract shared code into one place before writing a second copy.
- **MUST NOT** hardcode secrets or tunable values: externalize them to environment variables, config files, or named constants as they arise.

## Phase 4: Verify and Clean

### Step 4.1. Verify correctness and safety

- Test correctness against the baseline from Phase 1, including the edge cases from the input inventory.
- Confirm guard clauses, validation, and explicit error handling are present at every failure point.
- **MUST NOT** declare correctness from reading alone when the project has runnable tests: run them.

### Step 4.2. Re-run static analysis

- Re-run the linter and type checker if Phase 1 found them configured.
- Triage every finding: fix real issues, justify suppressions explicitly.

### Step 4.3. Clean

- Remove dead code and replace hand-rolled logic with built-ins.
- Extract any remaining duplication found in Step 1.3.
- Confirm external behavior is unchanged after every cleanup.

## Phase 5: Optimize (only on measured need)

- **MUST NOT** optimize without a measurement: profile first or cite the recorded baseline.
- Pick the single dominant bottleneck.
- Apply one remedy at a time: better data structure, fewer allocations, memoization or caching, streaming.
- Re-measure after each remedy; stop when the target is met.
- Note that memoization (dynamic programming) and caching (performance) are the same mechanism: **MUST NOT** recommend both for the same recomputation.

## Phase 6: Report

- Emit the report skeleton below, filled per category. **MUST NOT** omit a section; write "none" when a category has no findings.

```text
## Review Report
### Verification & Safety
- <finding or "none">
### Code Quality & Maintainability
- <finding or "none">
### Performance & Optimization
- <finding or "none">
### Algorithmic Approach
- <chosen or assessed strategy, with one-sentence justification, or "n/a">
Verdict: pass | needs changes
```

- Each finding **MUST** name its category, the affected location, and a concrete fix.
- The Verdict line **MUST** be exactly `Verdict: pass` or `Verdict: needs changes`.

## Prerequisites

- None. The procedure works on reading and reasoning alone.
- Linters and type checkers are used only when the project already has them configured; the skill **MUST NOT** require installing tooling.

## Error handling

- No runnable tests or measurements available: mark the affected Phase 4 or Phase 5 result as "not verified" in the report instead of claiming it passed.
- Language or framework unfamiliar: state that explicitly in the report and review only language-agnostic categories.
- Ambiguous scope (which files, which diff): ask the user before reviewing.
