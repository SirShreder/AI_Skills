---
name: skill-creator
description: >
  Use when the user wants to create, scaffold, validate, test, or refine an agent skill in the open SKILL.md format (a directory containing SKILL.md and optional references/, assets/, or scripts/ directories). This skill runs a guided interview to extract trigger conditions and procedural steps, scaffolds the required structure, performs static and behavioral validation, and iterates on trigger accuracy and output fidelity. Do not use for writing workspace rule files, general-purpose prompting, or modifying an agent itself.
---

# Skill Creator

A skill is a contextual playbook that the agent loads on demand.

- It consists of a `SKILL.md` file (required) and optional `references/`, `assets/`, and `scripts/` directories — the names the open Agent Skills specification uses for documentation, reusable resources, and executable code.
- This skill helps the user produce a *correct*, *discoverable*, and *behaviorally effective* skill through a repeatable loop.

## The Loop

Every skill-creation session follows five phases. **MUST NOT** skip a phase or a step unless the workflow explicitly requires it.

1. **Guided Interview** — extract intent and trigger conditions.
2. **Scaffold** — create the fixed structure and only the optional pieces the interview justified.
3. **Validate (Static)** — catch format errors before behavioral testing.
4. **Test & Refine** — measure trigger accuracy and output fidelity, then rewrite what failed.
5. **Exit** — confirm all gates pass and hand the finished skill to the user.

## Two Different `assets/` Directories

**MUST NOT** confuse them:

- The **skill-creator's own** `assets/` directory holds two static skeletons, `SKILL.md.tmpl` and `evals.json.tmpl`. Who reads each is listed in "Bundled Resources". These are internals of this skill.
- A **created skill's** `assets/` directory holds the new skill's own static resources. It is created only if the guided interview justifies it.

The scaffold script **never** copies the skill-creator's internal skeletons into a created skill's `assets/` directory. When in doubt which `assets/` is meant, name the owner: "skill-creator's own" or "created skill's".

## Single Source of Truth

- **`SKILL.md`** describes intent, procedure, and decision points.
- **`assets/`** defines the exact shape of generated artifacts.
- **`scripts/`** enforces constraints and executes deterministic work.

Nothing is duplicated across the three. If a schema, skeleton, or format is needed, read it from the template or script at the moment it is needed—**MUST NOT** restate it in this file.

## Instruction Style

All `SKILL.md` bodies and `references/` files this skill produces follow the workspace instruction style:

- Instructions are bullet lists; prose paragraphs carry context and rationale only.
- Each bullet is atomic: exactly one fact or one instruction.
- Normative force uses bold RFC 2119 keywords — **MUST**, **MUST NOT**, **SHOULD** — and never lowercase forms.
- Procedural how-to uses plain imperative sentences.
- Everything else states plain facts.
- A body whose workflow has distinct sequential stages is structured as `## Phase N: Title` sections containing `### Step N. Title` subsections.
- A single-stage body uses flat sections; **MUST NOT** add Phase or Step headings that wrap a single step.

## Phase 1: Guided Interview

Ask **one question at a time**.

- Offer 3–4 concrete, mutually exclusive options plus a free-text path.
- Adapt later questions based on earlier answers.
- When re-entering this phase for a refinement (see Phase 5, Step 5), re-ask only the questions the requested change touches; carry the rest of the confirmed requirements block forward unchanged.
- **MUST NOT** dump a questionnaire.
- If the user supplies an answer to a Phase 1 question, the agent **MUST** use that answer for the corresponding requirements-block field.
- The agent **MUST NOT** re-ask a Phase 1 question whose answer the user already supplied.

Throughout the interview you build a **requirements block** — a short running summary of decisions and extracted answers. It is not a file on disk. It is presented to the user for confirmation at the end of Phase 1, and the confirmed block is the single input to Phase 2. Later phases update the block in place when a decision changes (for example, the `final_location` recorded in Phase 5).

**Before Question 1, establish and announce both roots.** Do not skip Step 1 or ask Question 2 before Question 1 is answered. Look for them in this precedence order, and announce which source each was taken from.

### Step 1. Read the workspace documentation (primary)

Persistent workspace documentation is the primary source: files maintained in the workspace that record its conventions and state. Different agents maintain different documentation, so read whatever exists rather than looking for one specific file. Two kinds of sources usually carry the relevant facts; prefer the first when both exist:

- A source that records **stable facts** about the workspace — the preferred kind.
- A source that records **current activity** — scan it, but weight it lower: it is updated frequently, so a root mentioned there is more likely a transient note than a stable convention.

Look for an **install root** (the directory the agent discovers skills from, such as `.agents/skills/`) and a **staging root** (where generated skills are delivered uninstalled, such as `skills/`).

- Extract the values as written.
- Do not expect a particular format.
- If two sources declare a root and they disagree, **MUST** prefer the stable-facts source and note the disagreement in the requirements block.
- If the disagreeing sources have the same stability class, **MUST** ask the user to resolve the disagreement.

**MUST NOT** audit, reformat, or add to workspace documentation.

- Read it as evidence.
- Leave it as you found it.

### Step 2. Ask the user (fallback)

If the workspace documentation does not declare one or both roots, **MUST** ask directly for each root it does not declare.

- If a declared root is not an existing directory, **MUST** treat it as undeclared.

- **MUST NOT** guess from the filesystem.
- A workspace may have several populated skill directories.
- Which one is "the install root" is a convention, not a fact the AI can infer.

Present a candidate for each undeclared root — for example, the current agent's conventional skill directory — ask the user to confirm or override it, and record the result as described in Step 4.

### Step 3. Questions to ask, in order

1. **Problem and trigger scenario.** What specific problem should this skill solve, and in what exact situation will a user ask for it?
2. **Trigger phrasing.** When should the agent load this skill? Ask for 8–10 example user requests that *should* trigger it. In a separate follow-up, ask for 2–3 example user requests that *should not* trigger it, from adjacent tools or skills. Do not skip either request when the user supplies only a general trigger phrase.
3. **Steps.** Ask the user to describe the workflow once end-to-end, then confirm the order of steps.
4. **Prerequisites and dependencies.** Does the skill require MCP servers, CLIs, packages, or network access? If yes, note them; the user is responsible for the runtime.
5. **Optional resources.** Does the workflow need reference material too detailed for `SKILL.md` (`references/`), reusable resources such as file-shaped outputs (`assets/`), or executable logic that prose cannot reproduce reliably (`scripts/`)?
6. **Success criteria.** What concrete artifact, state change, or output proves the skill worked? This seeds the fidelity assertions in Phase 4.
7. **Skill name.** Based on the gathered answers, suggest a name for the skill (kebab-case, 1–64 chars). While forming suggestions, check `<install_root>/` and `<staging_root>/` and exclude names already in use there; if a closely matching skill exists, mention it as a refinement candidate. Offer the suggestions and let the user pick one or type a name manually.

Names suggested in Question 7 are checked against both roots as they are formed; a picked refinement candidate or a manually typed name **MUST** still pass the checks below.

- **MUST** check a manually typed name against `<install_root>/<name>/` and `<staging_root>/<name>/` before accepting it.
- Run `scripts/scaffold.py --check-name <name> --skills-root <root>` once per root (`install_root`, then `staging_root`) for every candidate or manually typed name.
- In that check, exit code 0 means the name is free, 2 means it is taken, and 1 means the name fails a naming rule or the root does not exist.
- If exit code 1 reports a missing root, **MUST** return to Step 2.
- If the name exists under either root, follow `references/name-collision.md` in the **skill-creator's own** references directory.
- If no skill with the chosen name exists under either root, **MUST** record the existing-skill decision as `new name`.

### Step 4. Record the result

By the end of step 4, the requirements block **MUST** contain:

- **Workspace roots** — `install_root` and `staging_root`, each with its source: the documentation file the value was read from, or `user`. Later phases pass the two values explicitly; they never re-derive them.
- **Skill name** — **MUST** exactly match the directory name.
- **Existing-skill decision** — `refine`, `new name`, or `replace`; for `refine` and `replace`, which root the existing skill is in.
- **Problem and trigger scenario** — one sentence on the problem the skill solves and the exact situation a user asks for it, taken from the answer to Question 1.
- **Trigger conditions** — populate the `description` field. This is the most critical output: it determines whether the agent ever loads the skill.
- **MUST** draft the description; the scaffold script validates it before writing.
- **Procedural steps** — populate the `SKILL.md` body. These **MUST** come from the user or an authoritative source, never from assumptions.
- **Prerequisites and dependencies** — any MCP servers, CLIs, packages, or network access the skill requires. These **MUST** appear in the SKILL.md body.
- **Optional-resource decision** — from the user's answer to Question 5, record for each of `references/`, `assets/`, `scripts/` whether it is included or excluded, with a one-sentence justification taken from that answer. **MUST** exclude by default; **MUST** include only when the user named a concrete need.
- **Draft eval manifest content**:

  - Read `assets/evals.json.tmpl` first (never draft from memory).
  - Prepare the manifest content using the template's fields and the interview answers.
  - The trigger examples populate the `should_trigger` and `should_not_trigger` sets.
  - The success criteria populate the eval prompts.
  - Leave the assertion arrays empty; Phase 4 Step 1 fills them.
  - Include this drafted content in the requirements block.
  - **MUST NOT** write it to disk in Phase 1 — the skill directory does not exist yet.

**MUST NOT** end Phase 1 with any output in this list missing or unconfirmed.

### Step 5. Present and confirm

- **MUST** present the completed requirements block to the user.
- **MUST** ask the user to confirm the requirements block.
- **MUST NOT** proceed to Phase 2 without user confirmation.
- **MUST NOT** produce a complete `SKILL.md` artifact draft before Phase 1 Step 5 confirmation.
- **MUST NOT** treat a literal reply as an exception to the Phase 1 Step 5 artifact prohibition before confirmation.
- **MUST NOT** include Phase 2–5 instructions in the Phase 1 reply.

## Phase 2: Scaffold

Use the bundled `scripts/scaffold.py`.

- **MUST NOT** improvise the structure with native file-writing tools by default.
- **User declines the scripts.** If the user explicitly declines the bundled scripts, follow the "Fall back to native tools" option in the **skill-creator's own** `references/scaffold-failure.md` — no script failure is required — and note the decision in the requirements block.
- The decline affects scaffolding only: **MUST** continue the Phase 1 interview unchanged, one question at a time, and acknowledge the native-tools fallback in the next reply.

### Step 1. Prepare the target directory

What to prepare depends on the existing-skill decision recorded in Phase 1:

- **Creation (`new name`):** nothing to prepare — the script creates the directory itself. Go to Step 2.
- **Refinement (`refine`):** the skill directory already exists; **MUST NOT** run `scaffold.py`.
  - Edit the existing `SKILL.md` in place (Step 3).
  - Preserve the existing `evals.json` (see the refinement bullets in Step 3).
  - Skip the rest of this step and all of Step 2.
  - Every other instruction in this phase still applies.
  - If the interview's optional-resource decision calls for a directory the existing skill lacks, create it with native tools and populate it — the script that would create it does not run.
- **Replace (`replace`):**
  - **MUST NOT** scaffold over the existing directory.
  - Before running the script, rename the existing `<found root>/<name>/` — the root recorded with the existing-skill decision — to `<found root>/<name>.replaced/`.
  - **MUST** fail the phase if `<found root>/<name>.replaced/` already exists.
  - Until Phase 4 Step 6 passes, `<found root>/<name>.replaced/` is the intact original.
  - If the session aborts, rename `<found root>/<name>.replaced/` back to `<found root>/<name>/`.

### Step 2. Run the script

- Run `scripts/scaffold.py --name <name> --description <description from the requirements block> --skills-root <install_root>`, plus the optional-directory flags the interview justified (`--with-references`, `--with-scripts`, `--with-assets` — only for included directories). The script does not detect or default the root; it uses exactly the value recorded in Phase 1.
- The script validates the `name` and `description` arguments before writing, applying the same rules as the validator's Group A and Group B checks (see Phase 3).
- The script creates `<install_root>/<name>/` and creates **only** the optional directories the interview justified.
- The script reads `assets/SKILL.md.tmpl` from the **skill-creator's own** assets directory, substitutes three values — the skill name, the human-readable title, and the interview-derived description — and writes the result to the new skill's `SKILL.md`.
- The title is derived from the name unless a `--title` argument is passed.
- The script **MUST** refuse to overwrite an existing directory without explicit confirmation.
- The workflow never passes `--force`.
- With `--force`, the script replaces the existing tree and preserves only `evals/evals.json`.
- The script invokes the static validator `scripts/validate.py` immediately after writing; this is Phase 3, Step 1, point 1.
- Treat exit code 0 as success only when the script's output ends with `Validator result: pass`; on success, go to Step 3.
- Exit code 0 without that line means validation did not run: the validator was skipped (`--no-validator`) or not found. **MUST NOT** proceed to Step 3 until `scripts/validate.py` has been run successfully on the new skill; report that to the user and stop.
- **If the script fails**, follow `references/scaffold-failure.md` in the **skill-creator's own** references directory.

### Step 3. After the script

- Fill the `SKILL.md` body using the interview's procedural steps.
- **Write `evals/evals.json`.** Concretely:

  1. Read `assets/evals.json.tmpl` for the schema and the allowed field names. **MUST NOT** write from memory.
  2. Take the drafted manifest content from the confirmed requirements block (the `skill_name`, the two trigger arrays, and the `evals` prompts).
  3. Create `evals/` and write `evals.json` with that content and empty `assertions` arrays. The scaffold script deliberately does not create either — this step is the only writer of `evals/evals.json`.
  4. This is a first write, not a regeneration. The directory was just created by the script and no manifest exists yet.

- **Exception: refinement session.** If Phase 1's existing-skill check returned "refine", read the existing manifest and preserve its prompts. **MUST NOT** overwrite it with the interview draft.
- **Refinement with a missing manifest.** If the existing skill has no `evals/evals.json`, write it from the interview draft as in a creation session.
- Order the body with the most common case first. Put edge cases and detailed reference material last, or move them to `references/` if that directory was created.
- Populate any `references/` and `scripts/` files; if the optional-resource decision includes `assets/`, populate it with the concrete resources the user named in Question 5, and otherwise leave it empty and note its intended purpose (see "Two Different `assets/` Directories").
- Write the body and any `references/` files in the Instruction Style (see "Instruction Style").

## Phase 3: Validate (Static)

There is **one** static validator, bundled as `scripts/validate.py`.

### Step 1. Invoke at the correct point and stage

**MUST** account for validator execution at four points:

1. Immediately after scaffold, through Phase 2, Step 2's script invocation.
2. Immediately before trigger testing.
3. After every refinement iteration, including description rewrites.
4. At Phase 5 entry, as the final exit check.

- For points 2–4, run `scripts/validate.py --path <skill directory> --stage full`.
- For point 1, use the script's `--stage scaffold` invocation; **MUST NOT** repeat it.
- In a refinement session, point 1 does not occur; only points 2–4 apply.

### Step 2. Read the results

- The script prints one `[SEVERITY] ID message` line per check; the ID's first letter names the group: A `name`, B `description`, C `SKILL.md` body, D `evals/evals.json`, E optional directories, F links and footprint.
- Severities are `pass`, `fail`, `info`, `warn`, and `skip`; only a `fail` changes the exit code.
- Each check is a separate assertion with its own error message. **MUST NOT** merge them in the implementation.
- The individual checks for each group are defined in `scripts/validate.py` — the single source of truth. **MUST NOT** restate them in this file. Read the script at the moment the details are needed.

### Step 3. Block on failure

- A failure at any invocation **MUST** block the next phase until fixed; fix the cause and re-run the validator until it passes.

Passing the validator proves the skill is well-formed, not that it is good; description quality and behavior are judged in Phase 4.

## Phase 4: Test & Refine

Two nested loops: an **outer iteration** over skill versions and an **inner optimization** of the `description` field.

### Step 1. Define the eval manifest

- The `evals/evals.json` file was written in Phase 2 from the confirmed requirements block, with `should_trigger`, `should_not_trigger`, and the `evals` prompts already populated.
- **MUST NOT** re-draft its prompts or trigger sets here — this is the created skill's manifest, not the skill-creator's own.

Then add the **assertions**:

- Read the current manifest.
- **MUST** review the prompts with the user.
- Draft the assertions before the first runs, from the manifest and prompts.
- Revise them after the runs from score reports and failing-eval output excerpts, not on `SKILL.md` alone.
- **MUST NOT** load full recorded outputs into context; keep complete outputs on disk.
- Read the group D checks of `scripts/validate.py` for the allowed assertion types and the assertion field schema.
- **MUST NOT** restate the schema here.

When an assertion uses `file_reference`, follow `references/file-reference-paths.md` in the **skill-creator's own** references directory.

### Step 2. Run with-skill vs. baseline

- Follow `references/eval-execution.md` in the **skill-creator's own** references directory for model-call orchestration, run recording, and scoring.

### Step 3. Compute the gate metrics

- **Hit** — a trigger result that matches its expectation: the skill loaded on a `should_trigger` prompt or stayed silent on a `should_not_trigger` prompt.
- **False alarm** — the skill loading on a `should_not_trigger` prompt.
- **Trigger accuracy** — hits divided by the total number of trigger results, across both trigger classes; gate is ≥ 80% on the **held-out** set.
- **Precision** — of all prompts the skill loaded for, the fraction that are `should_trigger` prompts; report it.
- **MUST NOT** let precision drop by more than 0.10 absolute versus the prior version's recorded result.
- When a prior version exists, pass its `--json` score output to `score` as `--baseline-result`; the script then fails the run on a precision drop of more than 0.10 absolute.
- When a prior version exists, preserve its `evals/evals.json` and `--json` score output for assertion-regression comparison.
- For each eval ID and assertion ID present in both manifests, compare `fidelity.evals[].failures[].assertion_id` in the corresponding prior and current outputs.
- For each assertion present in both versions, **MUST NOT** claim no assertion regression when it is absent from the prior `failures` array and present in the current `failures` array.
- When an assertion has no explicit `id`, **MUST** compare it manually rather than using its positional label.
- If a prior version exists but its recorded result is unavailable, **MUST** reconstruct it before claiming the regression gate.
- For a first version there is no prior result; precision is report-only, with no minimum gate.
- **Assertion pass rate** — passed assertions divided by total assertions; gate is ≥ 80%, or human acceptance for qualitative outputs.
- Record human acceptance in the requirements block, with who accepted and when.
- **Variance** — spread across repeated runs; a reported diagnostic, not a release gate: a high spread means the skill is unreliable even if its average score is acceptable.

### Step 4. Refine the description (trigger loop)

- **MUST** follow `references/eval-execution.md` in the **skill-creator's own** references directory for the stratified training/held-out split procedure.
- Rewrite the `description` on the training set only:
  - List the contexts that **SHOULD** trigger the skill, not only what the skill does.
  - **MUST** put all trigger context in the description, not the body.
  - Cover requests that do not name the skill — most trigger requests will not contain the skill's name, so the description must match them.
  - Use active phrasing such as "Use when ...".
- After each rewrite, re-run the trigger tests.
- When training accuracy improves, evaluate on the **held-out** set.
- Held-out accuracy is the only honest measure.

### Step 5. Refine the body (fidelity loop)

- Tighten the failing step.
- Add error handling if the failure was caused by an unhandled condition.
- Reorder the body so a common failing case is addressed earlier.
- **MUST** re-run the **full** eval suite, not only the failed eval, to catch regressions.
- **MUST** re-run the static validator after every body change.

### Step 6. Exit condition

The phase ends only when all three are true simultaneously:

1. Held-out trigger accuracy is ≥ 80%.
2. Fidelity assertion pass rate is ≥ 80%, or the human has signed off on qualitative output.
3. No regression against the previous version's passing assertions, or `not applicable` when no previous version exists.

If any condition fails or `score` exits nonzero, return to the step that owns the failure:

- If condition 1 fails, return to **Step 4**.
- If condition 2 or 3 fails, return to **Step 5**.
- If `score` exits nonzero because `with_skill.txt` is missing or unusable, return to **Step 2**.
- If `score` exits nonzero because precision regressed by more than 0.10 absolute, return to **Step 4**.
- If `score` exits nonzero because there are zero assertions, return to **Step 1** unless human acceptance for qualitative output is recorded.
- For other malformed input or filesystem errors, correct the input or recording and re-run `score`.
- If the user judges the output insufficient, return to **Step 5**.
- Recorded human acceptance for qualitative output **MUST** satisfy condition 2 even when `score` exits nonzero.
- **MUST NOT** declare the skill done on the basis of the training set alone.

## Phase 5: Exit

The exit phase:

- **MUST** be entered only when the Phase 4 Step 6 conditions are met.
- **MUST** record the measured results.
- **MUST** hand the finished artifact to the user.
- **MUST NOT** be used to continue refining.

If the skill changes after Phase 4 Step 6 — by the user or the agent:

- The tested status is void.
- **MUST NOT** stage the changed skill.
- The session becomes a refinement session.
- Re-enter Phase 4, and **MUST NOT** stage until the full eval suite passes again.

### Step 1. Delivery to staging

What to deliver depends on the existing-skill decision recorded in Phase 1:

- **Creation (`new name`):** deliver the skill to staging once Phase 4 Step 6 passes.
  1. Confirm `<install_root>/<name>/` still exists.
  2. Confirm `<staging_root>/<name>/` does not exist; if it does, **MUST NOT** copy over it — ask the user whether to remove it, rename it, or abort delivery.
  3. Ask the user whether the skill should remain installed after delivery, and **MUST** record the answer in the requirements block:
     - **Uninstalled (default):** matches the workspace convention — the agent will not discover the skill until the user installs it.
     - **Keep installed:** the skill stays discoverable at `<install_root>/<name>/` for immediate use.
  4. Copy the directory tree `<install_root>/<name>/` to `<staging_root>/<name>/`.
  5. If the copy fails — permissions, cross-filesystem, destination exists: follow `references/copy-failure.md` in the **skill-creator's own** references directory.
  6. The copied tree is not the deliverable until the comparison in Step 2 passes.
  7. **MUST** record the resulting location as `final_location` in the requirements block before Step 2 runs; later steps reference it rather than re-deriving the path.
- **Replace (`replace`):** deliver the new skill to staging exactly as in Creation — the numbered procedure above applies unchanged. The replace-specific cleanup is item 5 of the **skill-creator's own** `references/staging-integrity.md`, which deletes `<found root>/<name>.replaced/`.
- **Refinement (`refine`):** if the user does not want it staged, leave the skill installed in the root where it was found and record `<found root>/<name>/` as `final_location`.
- If the user wants a refinement staged, **MUST** follow the Creation delivery procedure, including the install-state question, copy, and staging-integrity check.

### Step 2. Staging integrity

Run this step only when Step 1 delivered a copy; it proves the staged tree matches before any deletion. Follow `references/staging-integrity.md` in the **skill-creator's own** references directory.

### Step 3. Deliverable

The session ends with the skill on disk at the `final_location` recorded in the requirements block:

```
<final_location>/
          ├── SKILL.md
          ├── evals/
          │   └── evals.json
          ├── references/  (only if justified)
          ├── scripts/     (only if justified)
          └── assets/      (only if justified)
```

- **Creation (`new name`):** `<staging_root>/<name>/` when delivered; otherwise the actual `final_location`.
- **Replace (`replace`):** the same as Creation.
- **Refinement (`refine`):** `<found root>/<name>/` when not staged; otherwise the actual `final_location`.

Directory-content rules for `references/`, `scripts/`, and `assets/` are defined in Phase 3 and are not restated here.

### Step 4. Handoff

The handoff **MUST** report to the user, in plain language:

- The skill name.
- The final location (`<final_location>`).
- A one-sentence summary of what the skill does and when it triggers.
- The held-out trigger accuracy, precision, and assertion pass rate measured in Phase 4 Step 3.
- Any variance worth noting from the repeated runs.
- Which optional directories were created, and why — as recorded in the optional-resource decision in Phase 1 Step 4.
- The outcome of the existing-skill decision, per its branch in Phase 5 Step 1:
  - **Creation (`new name`):** the install state recorded in Step 1 item 3:
    - **Uninstalled (default):** the exact command to install the skill.
    - Confirm that command against the agent's current documentation rather than stating it from memory.
    - **Keep installed:** the skill remains installed and discoverable, and the staged snapshot exists at `<staging_root>/<name>/`.
  - **Replace (`replace`):** report the actual cleanup state of `<found root>/<name>.replaced/`; report deletion only after `staging-integrity.md` item 5 completes, then the same install-state report as Creation.
  - **Refinement (`refine`):** report the actual install state and `final_location`; if staged, use the same install-state report as Creation.
- **MUST NOT** assume the user wants the skill installed now — many teams deliberately stage until review.

**MUST NOT** claim the skill is "done" or "good" without citing the measured numbers — a skill that has not been through Phase 4 is a draft, not a deliverable.

### Step 5. After handoff

If the user requests changes after this point:

- The session becomes a refinement session.
- Re-enter at Phase 1's existing-skill decision in Step 3.
- Preserve the existing `evals.json` and its prompts.
- Run only the phases affected by the change.
- **MUST NOT** re-scaffold a skill that already exists.

If the refinement requires trigger tests and the skill is uninstalled (currently in `<staging_root>`):

- **MUST** run Phase 4 Steps 2–6 with the temporary-install lifecycle in `references/eval-execution.md` in the **skill-creator's own** references directory.
- **MUST NOT** move the staged copy — it is the deliverable.

## Bundled Resources

See `references/bundled-resources.md` in the **skill-creator's own** references directory for the internal layout and resource descriptions.

- All bundled scripts require Python 3.12 or newer.
- Run them with Python 3.12 or newer; check `python --version` before the first run.

If `scaffold.py` is unavailable, follow `references/scaffold-failure.md` in the **skill-creator's own** references directory.
If `validate.py`, `run_evals.py`, or `digest.py` is unavailable, **MUST NOT** improvise its checks, scoring, or hashing; report the failure and stop.

- **MUST NOT** fall back silently.
- **MUST NOT** relax the checks the script would have performed.
- **MUST NOT** ask a script to judge what it cannot see.
- **MUST NOT** ask the AI to enforce a constraint a script can enforce exactly.

## Anti-Patterns

- **Testing only on the prompts used to tune the description.** Always use a held-out set (Phase 4 Step 4).
- **Treating a passing static validator as proof of quality.** It proves format, not behavior (Phase 3 Step 3).