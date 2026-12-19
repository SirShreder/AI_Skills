# Scaffold Failure

- **If the script fails** — it exits non-zero, cannot be located, or its runtime is missing — **MUST NOT** silently fall back to native file operations. Route first:
  - Exit 2: the target directory exists and `--force` was not given — a refusal, not a malfunction; re-check the name against both roots and return to Phase 1 Step 3 if the collision was missed.
  - Exit 2 when the collision is the unselected-root copy recorded in Phase 1: do not return to Phase 1; ask the user whether to remove that copy, rename it, or abort, and **MUST NOT** delete it without confirmation.
  - Exit 3: the template is unreadable or missing a placeholder — offer only the Repair and Abort options below.
  - Exit 4: the validator ran and failed — go to Phase 3 Step 3 and fix the reported checks; the numbered procedure below does not apply.
  - Exit 1: route by cause:
    - Invalid name, description or arguments: correct the requirements block or arguments and retry.
    - Filesystem error: diagnose the path, permissions or filesystem condition; **MUST NOT** fall back to native tools automatically.
    - Actual script defect or a missing script or runtime: follow the numbered procedure below.
  1. Capture the exact failure: exit code, stderr, or the missing dependency.
  2. Report it to the user in plain language, without hiding the cause.
  3. Offer three options and wait for the user to choose:
     - **Repair the script.** Propose a targeted fix, apply it only after the user approves, then re-run. Prefer this when the cause is obvious, such as a missing argument, a wrong path, or a Python version mismatch.
     - **Fall back to native tools.** Create the files manually, reproducing every behavior of the script listed in Phase 2, Step 2 — including writing `SKILL.md` from `SKILL.md.tmpl` — and invoke the static validator immediately after writing. Then write `evals/evals.json` as described in Step 3.
     - **Abort.** Stop the scaffold phase and keep the requirements block from Phase 1 so the session can resume later.
  4. Tell the user which path was taken, and note it in the requirements block.
  5. The first validator invocation is whichever run happens first under the chosen path: a manual run under "Fall back to native tools", or the script's own invocation after a successful Repair.
  6. If you chose Abort, nothing was written and no validator run happens; when the session resumes, scaffold starts over and the normal sequence applies.
