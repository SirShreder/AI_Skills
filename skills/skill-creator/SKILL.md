---
name: skill-creator
description: >
  Use when the user wants to create, scaffold, validate, test, or refine an agent skill in the open SKILL.md format (a directory containing SKILL.md and optional docs/, templates/, or scripts/ directories). This skill runs a guided interview to extract trigger conditions and procedural steps, scaffolds the required structure, performs static and behavioral validation, and iterates on trigger accuracy and output fidelity. Do not use for writing .clinerules files, general-purpose prompting, or modifying an agent itself.
---

# Skill Creator

A skill is a contextual playbook that the agent loads on demand.

- It consists of a `SKILL.md` file (required) and optional `docs/`, `templates/`, and `scripts/` directories.
- This skill helps the user produce a *correct*, *discoverable*, and *behaviorally effective* skill through a repeatable loop.

## The Loop

Every skill-creation session follows five phases. **MUST NOT** skip a phase unless the user explicitly asks to.

1. **Guided Interview** — extract intent and trigger conditions.
2. **Scaffold** — create the fixed structure and only the optional pieces the interview justified.
3. **Validate (Static)** — catch format errors before behavioral testing.
4. **Test & Refine** — measure trigger accuracy and output fidelity, then rewrite what failed.
5. **Exit** — confirm all gates pass and hand the finished skill to the user.

## Two Different `templates/` Directories

**MUST NOT** confuse them:

- The **skill-creator's own** `templates/` directory holds two static skeletons, `SKILL.md.tmpl` and `evals.json.tmpl`. Who reads each is listed in "Bundled Resources". These are internals of this skill.
- A **created skill's** `templates/` directory holds reusable output assets that the new skill will emit (Dockerfiles, configs, document skeletons). It is created only if the guided interview justifies it, and it is left empty for the user to populate.

The scaffold script **never** copies the skill-creator's internal templates into a created skill's `templates/` directory. When in doubt about which template is meant, say so explicitly.

## Single Source of Truth

- **`SKILL.md`** describes intent, procedure, and decision points.
- **`templates/`** defines the exact shape of generated artifacts.
- **`scripts/`** enforces constraints and executes deterministic work.

Nothing is duplicated across the three. If a schema, skeleton, or format is needed, read it from the template or script at the moment it is needed—**MUST NOT** restate it in this file.

---

## Phase 1: Guided Interview

Ask **one question at a time**.

- Offer 3–4 concrete, mutually exclusive options plus a free-text path.
- Adapt later questions based on earlier answers.
- **MUST NOT** dump a questionnaire.

Throughout the interview you build a **requirements block** — a short running summary of decisions and extracted answers. It is not a file on disk. It is presented to the user for confirmation at the end of Phase 1, and the confirmed block is the single input to Phase 2.

**Before asking anything, establish two roots.** Look for them in this precedence order, and announce which source each was taken from.

### 1. Read the memory bank (primary)

The memory bank is the primary source. Two files usually carry the relevant facts; if one is missing, use the other:

- **`memory-bank/progress.md`, section `## What Works`** — the preferred source, because that section records stable facts about the workspace.
- **`memory-bank/activeContext.md`** — scan the whole file, but weight it lower: it is updated frequently, so a root mentioned there is more likely a transient note than a stable convention.

Look for an **install root** (the directory the agent discovers skills from, such as `.agents/skills/`) and a **staging root** (where generated skills are delivered uninstalled, such as `skills/`).

- Extract the values as written.
- Do not expect a particular format.
- If both files declare a root and they disagree, **MUST** prefer `progress.md` `## What Works` and note the disagreement in the requirements block.

**MUST NOT** audit, reformat, or add to the memory bank.

- Read it as evidence.
- Leave it as you found it.

### 2. Ask the user

If the memory bank does not declare one or both roots, **MUST** ask directly.

- **MUST NOT** guess from the filesystem.
- A workspace may have several populated skill directories.
- Which one is "the install root" is a convention, not a fact the AI can infer.

Propose these defaults to make confirmation cheap:

- **Install root:** `.agents/skills/` (the workspace convention visible in `progress.md`, if present) or the agent's documented default skill directory.
- **Staging root:** `./skills/` (the convention used by this workspace).

Present the proposal, ask the user to confirm or override, and record the result as described below. If a proposed root does not exist on disk, ask before creating it.

### Record the result

Record both roots, with their sources, in the requirements block. The source is one of `memory-bank/progress.md`, `memory-bank/activeContext.md`, or `user`. Later phases pass the two values explicitly; they never re-derive them.

**Then check for an existing skill with the chosen `<name>` under either root.** If either `<install_root>/<name>/` or `<staging_root>/<name>/` exists, **MUST** ask the user to choose one of:

- **(a) Refine** the existing skill. The existing `evals.json` and its prompts are preserved and **MUST NOT** be overwritten by the interview draft. Phase 2's exception clause applies. Refining an uninstalled staged skill requires temporarily installing it for trigger tests; see Phase 5, "After handoff".
- **(b) Create a differently named skill.** Proceed as a creation session under the new name.
- **(c) Replace** the existing skill after explicit confirmation. Proceed as a creation session; **MUST NOT** overwrite the existing directory unless the user confirms.

If both roots contain a directory with the chosen name, **MUST** ask which one the choice applies to.

- **MUST NOT** merge.

### Required outputs of the interview

- **Skill name** — kebab-case, 1–64 chars; **MUST** exactly match the directory name.
- **Trigger conditions** — populate the `description` field. This is the most critical output: it determines whether the agent ever loads the skill.
- **Procedural steps** — populate the `SKILL.md` body. These **MUST** come from the user or an authoritative source, never from assumptions.
- **Optional-resource decision** — from the user's answer to Question 5, record for each of `docs/`, `templates/`, `scripts/` whether it is included or excluded, with a one-sentence justification taken from that answer. **MUST** exclude by default; **MUST** include only when the user named a concrete need.
- **Draft eval manifest content**:

  - Read `templates/evals.json.tmpl` first (never draft from memory).
  - Prepare the manifest content using the template's fields and the interview answers.
  - The trigger examples populate the `should_trigger` and `should_not_trigger` sets.
  - The success criteria populate the eval prompts.
  - Leave the assertion arrays empty; Phase 4a fills them.
  - Include this drafted content in the requirements block.
  - **MUST NOT** write it to disk in Phase 1 — the skill directory does not exist yet.
  - Phase 2 writes it after the scaffold creates the directory.

### Questions to ask, in order

1. **Problem and audience.** What specific problem should the skill solve, and who is the target user (beginner, advanced, expert)?
2. **Trigger phrasing.** When should the agent load this skill? Ask for 3–5 example user requests that *should* trigger it, and 2–3 that *should not* (near-misses from adjacent tools or skills).
3. **Steps.** Ask the user to describe the workflow once end-to-end, then confirm the order of steps.
4. **Prerequisites and dependencies.** Does the skill require MCP servers, CLIs, packages, or network access? If yes, note them; the user is responsible for the runtime.
5. **Optional resources.** Does the workflow need reference material too detailed for `SKILL.md` (`docs/`), file-shaped outputs (`templates/`), or executable logic that prose cannot reproduce reliably (`scripts/`)?
6. **Success criteria.** How will the user know the skill worked? This seeds the fidelity assertions in Phase 4.

At the end of the interview, present the completed requirements block to the user. It contains:

- `install_root` and `staging_root`, each with its source.
- The confirmed interview answers: name, trigger conditions, procedural steps, optional-resource decisions.
- The drafted `evals.json` content.

- Ask the user to confirm it before scaffolding.
- The confirmed block is the single input to Phase 2.
- Nothing is written to disk before confirmation.
- Later phases update the block in place when a decision changes (for example, the `final_location` recorded in Phase 5).

---

## Phase 2: Scaffold

Use the bundled `scripts/scaffold.py`.

- **MUST NOT** improvise the structure with native file-writing tools by default.

**Refinement sessions skip the script step.** If Phase 1's existing-skill check returned "refine", the skill directory already exists; **MUST NOT** run `scaffold.py`. Edit the existing `SKILL.md` in place and preserve the existing `evals.json` (see the exception bullet below). Every other instruction in this phase still applies.

### If the script fails

If `scaffold.py` exits non-zero, cannot be located, or its runtime is missing, **MUST NOT** silently fall back to native file operations. Instead:

1. Capture the exact failure: exit code, stderr, or the missing dependency.
2. Report it to the user in plain language, without hiding the cause.
3. Offer three options and wait for the user to choose:
   - **Repair the script.** Propose a targeted fix, apply it only after the user approves, then re-run. Prefer this when the cause is obvious, such as a missing argument, a wrong path, or a Python version mismatch.
   - **Fall back to native tools.** Create the files manually, but reproduce every check the script would have performed: validate the name before writing, create only the optional directories the interview justified, **MUST NOT** overwrite without confirmation, and invoke the static validator immediately after writing. Then write `evals/evals.json` as described in "What the AI does after the script".
   - **Abort.** Stop the scaffold phase and keep the requirements block from Phase 1 so the session can resume later.
4. Tell the user which path was taken, and note it in the requirements block. Phase 3's first invocation is only needed if the validator has not already run — that is, if you chose Repair and the repaired script has not yet run successfully, or if you chose Abort. A successful Repair or a manual validator run under "Fall back to native tools" counts as the first invocation.

### What the script does

- Validates the `name` argument **before** writing, applying the same rules the validator's Group A checks (see Phase 3).
- The duplication exists so that `scaffold.py` fails fast without invoking the validator on invalid input.
- If you change the rules in one place, change them in both.
- Creates `<install_root>/<name>/`, where `<install_root>` is the value recorded in Phase 1 (chosen by the memory bank or the user, never auto-detected). The AI passes it to the script as `--skills-root`; the script does not detect or default it.
- Reads `templates/SKILL.md.tmpl` from the **skill-creator's own** templates directory, substitutes the skill name and the interview-derived description, and writes the result to the new skill's `SKILL.md`.
- Creates **only** the optional directories the interview justified.
- **MUST** refuse to overwrite an existing directory without explicit confirmation.
- Invokes the static validator immediately after writing.

### What the AI does after the script

- Fill the `SKILL.md` body using the interview's procedural steps.
- **Write `evals/evals.json`.** Concretely:
  1. Read `templates/evals.json.tmpl` for the schema and the allowed field names. **MUST NOT** write from memory.
  2. Take the drafted manifest content from the confirmed requirements block (the `skill_name`, the two trigger arrays, and the `evals` prompts).
  3. Create `evals/` and write `evals.json` with that content and empty `assertions` arrays. The scaffold script deliberately does not create either — this step is the only writer of `evals/evals.json`. Phase 4a fills the assertions.
  4. This is a first write, not a regeneration. The directory was just created by the script and no manifest exists yet.

- **Exception: refinement session.** If Phase 1's existing-skill check returned "refine", read the existing manifest and preserve its prompts. **MUST NOT** overwrite it with the interview draft.
- Order the body with the most common case first. Put edge cases and detailed reference material last, or move them to `docs/` if that directory was created.
- Populate any optional files, or note their intended purpose.

---

## Phase 3: Validate (Static)

There is **one** static validator, bundled as `scripts/validate.py`. **MUST** invoke it at four points:

1. Immediately after scaffold.
2. Immediately before trigger testing.
3. After every refinement iteration.
4. Once more in Phase 5 as the formal exit run.

- A failure at any invocation blocks the next phase until fixed.
- In a refinement session the scaffold step was skipped, so only points 2–4 apply.

### Checks the validator performs

Checks are grouped by field. Each bullet is a separate assertion with its own error message. **MUST NOT** merge them in the implementation.

**`name` (must match the directory name exactly)**
- Equals the parent directory name, case-sensitive.
- Kebab-case, 1–64 chars, no leading, trailing, or consecutive hyphens.

**`description` (the activation surface)**
- Present, 1–1,024 characters, and contains no `<` or `>`.
- Contains a positive trigger phrase (`Use when`).
- Contains a negative trigger phrase (`Do not use`).

**`SKILL.md` body**
- Within the configured line budget.

**`evals/evals.json`**
- Exists and parses as valid JSON.
- At scaffold only: report a missing manifest as informational and **MUST NOT** exit non-zero. A missing manifest at scaffold is expected because the AI writes it after the script returns (see Phase 2, "What the AI does after the script").
- At every later invocation, a missing manifest is a failure.
- Contains `skill_name`, `should_trigger`, `should_not_trigger`, and `evals`, with the expected types.
- `skill_name` equals the `name` field in `SKILL.md`.

**`docs/` and `scripts/`**
- Exist only if they contain at least one file.

**`templates/`**
- **MAY** exist empty. It is populated by the user with the skill's output assets, so an empty `templates/` is valid and **MUST NOT** fail validation.

**Links and footprint**
- All internal links resolve.
- An estimated token footprint is reported.

Passing the trigger-phrase checks means the phrases are present, not that the description triggers well. Description quality is judged in Phase 4d.

Passing the validator proves the skill is *well-formed*, not that it is *good*. Behavioral quality is Phase 4.

---

## Phase 4: Test & Refine

Two nested loops: an **outer iteration** over skill versions and an **inner optimization** of the `description` field.

### 4a. Define the eval manifest

The `evals/evals.json` file was written in Phase 2 from the confirmed requirements block, with `should_trigger`, `should_not_trigger`, and the `evals` prompts already populated. **MUST NOT** re-draft them here. This is the created skill's manifest, not the skill-creator's own, which ships with this skill and is described in "Bundled Resources".

This phase adds the **assertions**. Read the current manifest, review the prompts with the user, and write assertions while the with-skill and baseline runs are in progress. Base assertions on the manifest, prompts, and runs, not on `SKILL.md` alone. Read `templates/evals.json.tmpl` for the allowed assertion types and the field schema. **MUST NOT** restate the schema here.

When an assertion uses `file_reference`, choose the value by location:

- **Inside the skill** (`SKILL.md`, `evals/evals.json`, `docs/…`, anything the skill ships): write the path **relative to the skill's own directory**, with no root prefix. The skill is created in `<install_root>` and delivered in `<staging_root>`, so any absolute or root-prefixed path will be wrong in one of the two locations.
- **Outside the skill** (files the skill writes into the project tree): write the path **relative to the project root**, which is also the CWD the skill runs in. Those paths do not move, so they stay valid after delivery.

`run_evals.py` resolves `file_reference` by trying the skill directory first, then CWD, so both forms work. Write the form that is stable for the path's location, not the form that happens to pass today.

### 4b. Run with-skill vs. baseline

For each fidelity eval, run the prompt twice in subagents: once with the skill installed, once without (or against a snapshot of the previous version if improving an existing skill). Score the assertions programmatically.

Definition: the file recorded as `with_skill.txt` is the skill's output artifact itself (for example, the README draft for a README skill), not the conversation transcript or the skill's summary report — `contains`, `not_contains`, and `regex` assertions score that artifact only.

### 4c. Compute the gate metrics

- **Trigger accuracy** — `hits / (hits + misses)` across both trigger classes; gate is ≥ 80% on the **held-out** set.
- **Precision** — `hits / (hits + false_alarms)`; report it, and **MUST NOT** let it drop below the prior version.
- **Assertion pass rate** — passed assertions divided by total assertions; gate is ≥ 80%, or human acceptance for qualitative outputs.
- **Variance** — spread across repeated runs; a high spread means the skill is unreliable even if its average score is acceptable.

### 4d. Refine the description (trigger loop)

Split the trigger set into a **training** set and a **held-out test** set.

Rewrite the `description` on the training set only, following these rules:

- Be **"pushy"**: list contexts that **SHOULD** trigger, not just what the skill does.
- Put all trigger context in the description, not the body.
- Cover cases where the user does not name the skill.
- Use active phrasing such as "Use this skill when ...".
- **MUST** stay within the 1,024-character limit and be free of `<` and `>`.

Re-run the trigger tests. When training accuracy improves, evaluate on the **held-out** set. Held-out accuracy is the only honest measure. Repeat until it crosses 80%.

### 4e. Refine the body (fidelity loop)

When an assertion fails or the user judges the output insufficient:

- Tighten the failing step.
- Add error handling if the failure was caused by an unhandled condition.
- Reorder the body so a common failing case is addressed earlier.
- **MUST** re-run the **full** eval suite, not only the failed eval, to catch regressions.
- **MUST** re-run the static validator after every body change.

### 4f. Exit condition

The phase ends only when all three are true simultaneously:

1. Held-out trigger accuracy is ≥ 80%.
2. Fidelity assertion pass rate is ≥ 80%, or the human has signed off on qualitative output.
3. No regression against the previous version's passing assertions.

If any condition fails, return to 4d or 4e. **MUST NOT** declare the skill done on the basis of the training set alone.

---

## Phase 5: Exit

The exit phase confirms that the skill is proven, records the measured results, and hands the finished artifact to the user. Enter it only when the Phase 4f conditions are met; **MUST NOT** use it to continue refining.

### Move to staging

For a **creation session**, Phase 4f passing is the trigger to move the skill out of the install root. For a **refinement session** (Phase 1 option (a)), skip this step: the skill stays in the root where it was found, and final validation runs against that location.

Creation-session move:

1. Confirm `<install_root>/<name>/` still exists and `<staging_root>/<name>/` does not.
2. Move the directory: `<install_root>/<name>/` to `<staging_root>/<name>/`.

   - If both paths are on the same filesystem, a rename is sufficient.
   - If they are on different filesystems, copy the tree to the new location, verify the copy, then delete the original.
   - In a Python implementation, `shutil.move` from the standard library performs both cases correctly and works on Windows as well as POSIX systems.
3. After the move, verify `<install_root>/<name>/` no longer exists and `<staging_root>/<name>/SKILL.md` does exist.
4. If the move fails — permissions, cross-filesystem, destination exists — **MUST NOT** abort silently. Tell the user the exact error and the current location of the skill. Offer to retry with a different staging root, or leave the skill in the install root and mark the session as "not delivered" in the handoff. **MUST NOT** delete the install-root copy without confirmation.

Record the resulting location as `final_location` in the requirements block before final validation runs. Later steps reference it rather than re-deriving the path.

### Final static validation

Run `scripts/validate.py --path <final_location>` once after the move (or after the final refinement, for a refinement session that skips the move). This is the same validator invoked throughout Phase 3; the exit-phase run is the formal record that the skill as shipped passes every check. If it fails, return to the phase responsible for the failure — **MUST NOT** ship a skill that fails validation. The exit run is not redundant with the last Phase 3 invocation. It also catches changes made outside the loop, such as a manual edit to `SKILL.md` or a stale file left in `evals/`.

### Deliverable

The session ends with the skill on disk at `<final_location>`:

    <final_location>/
    ├── SKILL.md
    ├── evals/
    │   └── evals.json
    ├── docs/        (only if justified)
    ├── scripts/     (only if justified)
    └── templates/   (only if justified)

For a **creation session**, `<final_location>` is `<staging_root>/<name>/` (for this workspace: `./skills/<name>/`). The skill is now **uninstalled** — the agent will not discover it until the user installs it. This is deliberate and matches the workspace convention.

For a **refinement of an already-installed skill**, `<final_location>` is `<install_root>/<name>/`, and the skill remains installed. The refinement did not change its install state.

Directory-content rules for `docs/`, `scripts/`, and `templates/` are defined in Phase 3 and are not restated here.

### Handoff

Report to the user, in plain language:

- The skill name, its final location (`<final_location>`), and a one-sentence summary of what it does and when it triggers.
- The measured results from Phase 4c: held-out trigger accuracy, precision, assertion pass rate, and any variance worth noting.
- Which optional directories were created and why, based on the interview's optional-resource decision.
- Whether the skill is installed or uninstalled, and how to change that:
  - For a creation session, the skill is uninstalled at `<staging_root>`. Provide the exact command to install it, confirmed against the agent's current documentation rather than stated from memory. **MUST NOT** assume the user wants it installed now — many teams deliberately stage until review.
  - For a refinement of an installed skill, the skill remains installed and discoverable by the agent. Confirm that the user does not want it staged.

**MUST NOT** claim the skill is "done" or "good" without citing the measured numbers. A skill that has not been through Phase 4 is a draft, not a deliverable.

### After handoff

If the user requests changes after this point:

- The session becomes a refinement session.
- Re-enter at Phase 1's existing-skill check.
- Preserve the existing `evals.json` and its prompts.
- Run only the phases affected by the change.
- **MUST NOT** re-scaffold a skill that already exists.

If the refinement requires trigger tests and the skill is uninstalled (currently in `<staging_root>`), it **MUST** be temporarily installed: symlink or copy `<staging_root>/<name>/` to `<install_root>/<name>/`, run Phases 4b–4f, then remove the link or copy and leave the original in staging. **MUST NOT** move the staged copy — it is the deliverable.

---

## Responsibilities

`scripts/scaffold.py` creates the skill directory and the pre-filled `SKILL.md`. `scripts/validate.py` performs static format checks. `scripts/run_evals.py` runs tests and aggregates metrics. The AI orchestrates every phase, including writing the manifest that `scaffold.py` deliberately leaves to it, moves the skill to staging after Phase 4f, and hands off the deliverable. The human approves requirements and judges qualitative output.

**MUST NOT** ask a script to judge what it cannot see. **MUST NOT** ask the AI to enforce a constraint a script can enforce exactly.

---

## Bundled Resources

This skill expects the following internal layout:

    skill-creator/
    ├── SKILL.md
    ├── templates/
    │   ├── SKILL.md.tmpl
    │   └── evals.json.tmpl
    ├── scripts/
    │   ├── scaffold.py
    │   ├── validate.py
    │   └── run_evals.py
    └── evals/
        └── evals.json

- `templates/SKILL.md.tmpl` — frontmatter and body skeleton consumed by the scaffold script.
- `templates/evals.json.tmpl` — empty eval manifest schema. Read by the AI in Phase 1 (drafting) and Phase 2 (writing), and read again in Phase 4a (adding assertions). Not read by `scaffold.py`.
- `scripts/scaffold.py` — creates the skill structure from `SKILL.md.tmpl`.
- `scripts/validate.py` — the single static validator.
- `scripts/run_evals.py` — runs trigger and fidelity tests and computes metrics.
- `evals/evals.json` — this skill's own test manifest. It ships with the skill; the end user never creates or edits it. It is the dogfooded counterpart of the manifests this skill writes into the skills it creates. Edited only by whoever develops the skill-creator, when this skill's behavior changes.

If a script is unavailable, follow the fallback procedure defined in "Phase 2: Scaffold → If the script fails". Do not fall back silently, and do not relax the checks the script would have performed.

---

## Anti-Patterns

- **Scaffolding empty optional directories "just in case."** Exclude by default.
- **Writing the description as a summary of the skill instead of a trigger.** The description is the activation surface, not the README.
- **Duplicating schemas or skeletons in `SKILL.md`.** Reference the template instead; it is the single source of truth.
- **Confusing the skill-creator's templates with a created skill's templates.** State which one is meant every time.
- **Testing only on the prompts used to tune the description.** Always use a held-out set.
- **Treating a passing static validator as proof of quality.** It proves format, not behavior.
- **Letting the AI invent procedural steps.** Steps must come from the user or an authoritative source.