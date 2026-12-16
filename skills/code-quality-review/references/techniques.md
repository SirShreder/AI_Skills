# Technique Catalog

Reference for the fourteen techniques behind the phase structure in `SKILL.md`. Each entry gives the individual workflow the technique follows. Read the entry for the technique in play; **MUST NOT** apply a technique without reading its workflow here.

## Category 1: Algorithmic Problem-Solving

### Decision table

- Small search space, or a correctness oracle is needed: brute force.
- The problem splits into independent subproblems that merge cleanly: divide and conquer.
- Subproblems overlap and are recomputed: dynamic programming.
- Each local choice provably leads to a global optimum: greedy.
- Candidates are built incrementally and invalid prefixes can be abandoned: backtracking.

### Brute Force

- Define the full search space of candidate solutions.
- Enumerate candidates systematically, typically with nested loops.
- Test each candidate against the constraints.
- Keep the valid or best candidate found.
- Use as the correctness baseline for smarter approaches.

### Divide and Conquer

- Identify the base case solvable directly.
- Split the problem into independent subproblems of the same shape.
- Solve each subproblem recursively.
- Merge the subproblem results into the final answer.

### Dynamic Programming

- Define the state that summarizes a subproblem.
- Write the recurrence relating each state to smaller states.
- Set the base cases.
- Memoize top-down or tabulate bottom-up.
- Extract the answer from the computed states.

### Greedy

- Define the local choice criterion.
- Order the problem, often by sorting.
- Repeatedly take the locally optimal choice.
- Justify with an exchange argument that local choices yield the global optimum.
- If no justification exists, the approach is a heuristic: say so.

### Backtracking

- Extend the partial solution by one decision.
- Check feasibility constraints on the extended prefix.
- Abandon the branch immediately when a constraint is violated.
- Recurse deeper when feasible.
- Undo the decision and try the next option at a dead end.

## Category 2: Code Quality & Maintainability

### DRY (Don't Repeat Yourself)

- Find logic duplicated across functions, classes, or modules.
- Extract the shared logic into one reusable unit.
- Replace every copy with a call to the extracted unit.
- Confirm identical behavior before and after.

### Externalized Configuration

- Inventory hardcoded values: secrets, URLs, thresholds, magic numbers.
- Move secrets to environment variables; move tunables to config files or named constants.
- Load the values at runtime.
- Confirm no secrets remain in source or version control.

### Refactoring & Dead Code Removal

- Detect unused variables, unreachable branches, and hand-rolled logic with built-in equivalents.
- Delete dead code; replace hand-rolled logic with built-ins.
- Keep external behavior unchanged: re-run tests after each removal.

### SOLID & Clean Code

- Inspect components for mixed responsibilities, unclear names, and tight coupling.
- Split components until each has one responsibility.
- Rename until the name states what the unit does.
- Decouple: remove dependencies between units that do not need each other.

## Category 3: Performance & Optimization

### Data Structure Optimization

- Identify the hot operation and its current Big O.
- Swap in a structure that fits the operation mix: hash map or set for O(1) lookup and membership.
- Confirm the complexity drop against the recorded baseline.

### Memory & Reference Management

- Find unnecessary allocations, object duplication, and eager materialization.
- Switch to pass-by-reference, pointers, generators, or immutable views.
- Confirm the memory footprint drops against the baseline.

### Profiling, Caching & Streaming

- Profile the workload to locate the real bottleneck.
- Choose one remedy: memoize pure functions, add a cache layer, or stream large inputs instead of loading them.
- Apply the remedy, then re-profile to confirm the improvement.

## Category 4: Verification & Safety

### Static Code Analysis (Linting)

- Confirm a linter and type checker are configured for the project.
- Run them without fixing anything first.
- Triage every finding: real issue, style nit, or suppression candidate.
- Fix real issues; justify every suppression explicitly.

### Defensive Programming & Assertions

- Enumerate all inputs, boundary values, and failure points.
- Add guard clauses that reject invalid input early.
- Add null and type checks at the boundaries.
- Wrap recoverable failures in explicit `try/catch` handling; **MUST NOT** swallow errors silently.
- Assert invariants that must hold at key points.

## Known Overlaps

- Assessment precedes action in every category: understand the problem, scan for smells, profile, or enumerate inputs before changing anything.
- Every change ends in proof: tests, re-measurement, or tooling.
- Brute force, profiling, and refactoring all rely on a baseline established first.
- Algorithm selection and data-structure choice are the same complexity reasoning applied at design time and review time.
- Memoization (dynamic programming) and caching (performance) are one mechanism; recommend it once per recomputation.
- Dead-code removal, DRY extraction, and SOLID splitting are behavior-preserving transformations; one test-passing check covers all three.
- Edge-case enumeration serves both algorithmic correctness testing and defensive programming.
