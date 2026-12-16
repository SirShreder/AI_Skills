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
- A **created skill's** `assets/` directory holds static resources the new skill ships — document templates, configuration templates, images, or data files. It is created only if the guided interview justifies it, and it is left empty for the user to populate.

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

Throughout the interview you build a **requirements block** — a short running summary of decisions and extracted answers. It is not a file on disk. It is presented to the user for confirmation at the end of Phase 1, and the confirmed block is the single input to Phase 2. Later phases update the block in place when a decision changes (for example, the `final_location` recorded in Phase 5).

**Before asking anything, establish two roots.** Look for them in this precedence order, and announce which source each was taken from.

### Step 1. Read the workspace documentation (primary)

Persistent workspace documentation is the primary source: files maintained in the workspace that record its conventions and state. Different agents maintain different documentation, so read whatever exists rather than looking for one specific file. Two kinds of sources usually carry the relevant facts; prefer the first when both exist:

- A source that records **stable facts** about the workspace — the preferred kind.
- A source that records **current activity** — scan it, but weight it lower: it is updated frequently, so a root mentioned there is more likely a transient note than a stable convention.

Look for an **install root** (the directory the agent discovers skills from, such as `.agents/skills/`) and a **staging root** (where generated skills are delivered uninstalled, such as `skills/`).

- Extract the values as written.
- Do not expect a particular format.
- If two sources declare a root and they disagree, **MUST** prefer the stable-facts source and note the disagreement in the requirements block.

**MUST NOT** audit, reformat, or add to workspace documentation.

- Read it as evidence.
- Leave it as you found it.

### Step 2. Ask the user (fallback)

If the workspace documentation does not declare one or both roots, **MUST** ask directly for each root it does not declare.

- **MUST NOT** guess from the filesystem.
- A workspace may have several populated skill directories.
- Which one is "the install root" is a convention, not a fact the AI can infer.

Propose these defaults to make confirmation cheap:

- **Install root:** `.agents/skills/` or the agent's documented default skill directory.
- **Staging root:** `./skills/`.

Present the proposal, ask the user to confirm or override, and record the result as described in Step 4.

### Step 3. Questions to ask, in order

1. **Problem and audience.** What specific problem should the skill solve, and who is the target user (beginner, advanced, expert)?
2. **Trigger phrasing.** When should the agent load this skill? Ask for 3–5 example user requests that *should* trigger it, and 2–3 that *should not* (near-misses from adjacent tools or skills).
3. **Steps.** Ask the user to describe the workflow once end-to-end, then confirm the order of steps.
4. **Prerequisites and dependencies.** Does the skill require MCP servers, CLIs, packages, or network access? If yes, note them; the user is responsible for the runtime.
5. **Optional resources.** Does the workflow need reference material too detailed for `SKILL.md` (`references/`), reusable resources such as file-shaped outputs (`assets/`), or executable logic that prose cannot reproduce reliably (`scripts/`)?
6. **Success criteria.** How will the user know the skill worked? This seeds the fidelity assertions in Phase 4.
7. **Skill name.** Based on the gathered answers, suggest a name for the skill (kebab-case, 1–64 chars). While forming suggestions, check `<install_root>/` and `<staging_root>/` and exclude names already in use there; if a closely matching skill exists, mention it as a refinement candidate. Offer the suggestions and let the user pick one or type a name manually.

Names suggested in Question 7 are checked against both roots as they are formed; a picked refinement candidate or a manually typed name MUST still pass the checks below.

- **MUST** check a manually typed name against `<install_root>/<name>/` and `<staging_root>/<name>/` before accepting it.
- If the name exists under either root, **MUST** ask the user to choose one of:
  - **(a) Refine** the existing skill.
  - **(b) Choose another name.** The new name is treated as manually typed.
  - **(c) Replace** the existing skill. The decision is recorded now; the existing skill **MUST NOT** be modified or deleted before Phase 4 Step 6 passes.
- If both roots contain a skill with the chosen name, **MUST** ask which one the choice applies to.
- **MUST NOT** merge.

### Step 4. Record the result

By the end of step 4, the requirements block **MUST** contain:

- **Workspace roots** — `install_root` and `staging_root`, each with its source: the documentation file the value was read from, or `user`. Later phases pass the two values explicitly; they never re-derive them.
- **Skill name** — **MUST** exactly match the directory name.
- **Existing-skill decision** — `refine`, `new name`, or `replace`; for `refine` and `replace`, which root the existing skill is in.
- **Problem and audience** — one sentence on the problem the skill solves and the target user, taken from the answer to Question 1.
- **Trigger conditions** — populate the `description` field. This is the most critical output: it determines whether the agent ever loads the skill.
- **MUST** draft the description to satisfy the validator's Group B checks — read the Group B section of `scripts/validate.py` before drafting.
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

Present the completed requirements block to the user — every output listed in Step 4, confirmed as recorded — and ask the user to confirm it. **MUST NOT** proceed to Phase 2 without confirmation.

## Phase 2: Scaffold

Use the bundled `scripts/scaffold.py`.

- **MUST NOT** improvise the structure with native file-writing tools by default.
- **User declines the scripts.** If the user explicitly declines the bundled scripts, follow the "Fall back to native tools" option in Step 2's failure procedure — no script failure is required — and note the decision in the requirements block.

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
  - Before running the script, rename the existing `<root>/<name>/` — the root recorded in the requirements block — to `<root>/<name>.replaced/`.
  - **MUST** fail the phase if `<root>/<name>.replaced/` already exists.
  - Until Phase 4 Step 6 passes, `<root>/<name>.replaced/` is the intact original.
  - If the session aborts, rename `<root>/<name>.replaced/` back to `<root>/<name>/`.

### Step 2. Run the script

- Run `scripts/scaffold.py --name <skill name> --description <description from the requirements block> --skills-root <install_root>`, plus the optional-directory flags the interview justified (`--with-references`, `--with-scripts`, `--with-assets` — only for included directories). The script does not detect or default the root; it uses exactly the value recorded in Phase 1.
- The script validates the `name` and `description` arguments before writing, applying the same rules as the validator's Group A and Group B checks (see Phase 3).
- The script creates `<install_root>/<name>/` and creates **only** the optional directories the interview justified.
- The script reads `assets/SKILL.md.tmpl` from the **skill-creator's own** assets directory, substitutes the skill name and the interview-derived description, and writes the result to the new skill's `SKILL.md`.
- The script **MUST** refuse to overwrite an existing directory without explicit confirmation.
- The script invokes the static validator `scripts/validate.py` (Phase 3) immediately after writing.
- On success, go to Step 3.
- **If the script fails** — it exits non-zero, cannot be located, or its runtime is missing — **MUST NOT** silently fall back to native file operations. Instead:
  1. Capture the exact failure: exit code, stderr, or the missing dependency.
  2. Report it to the user in plain language, without hiding the cause.
  3. Offer three options and wait for the user to choose:
     - **Repair the script.** Propose a targeted fix, apply it only after the user approves, then re-run. Prefer this when the cause is obvious, such as a missing argument, a wrong path, or a Python version mismatch.
     - **Fall back to native tools.** Create the files manually, reproducing every behavior of the script listed above in this step — including writing `SKILL.md` from `SKILL.md.tmpl` — and invoke the static validator immediately after writing. Then write `evals/evals.json` as described in Step 3.
     - **Abort.** Stop the scaffold phase and keep the requirements block from Phase 1 so the session can resume later.
  4. Tell the user which path was taken, and note it in the requirements block.
  5. The first validator invocation is whichever run happens first under the chosen path: a manual run under "Fall back to native tools", or the script's own invocation after a successful Repair.
  6. If you chose Abort, nothing was written and no validator run happens; when the session resumes, scaffold starts over and the normal sequence applies.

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
- Populate any `references/` and `scripts/` files; leave `assets/` empty and note its intended purpose (see "Two Different `assets/` Directories").
- Write the body and any `references/` files in the Instruction Style (see "Instruction Style").

## Phase 3: Validate (Static)

There is **one** static validator, bundled as `scripts/validate.py`.

### Step 1. Invoke at the correct point and stage

**MUST** invoke the validator at four points:

1. Immediately after scaffold.
2. Immediately before trigger testing.
3. After every refinement iteration.
4. At Phase 5 entry, as the final exit check.

- Run `scripts/validate.py --path <skill directory> --stage <stage>`.
- Run point 1 with `--stage scaffold` and points 2–4 with `--stage full`.
- In a refinement session the scaffold step was skipped (Phase 2, Step 1), so only points 2–4 apply.

### Step 2. Read the results

- The script prints one `[SEVERITY] ID message` line per check; the ID's first letter names the group: A `name`, B `description`, C `SKILL.md` body, D `evals/evals.json`, E optional directories, F links and footprint.
- Severities are `pass`, `fail`, `info`, `warn`, and `skip`; only a `fail` changes the exit code.
- Each check is a separate assertion with its own error message. **MUST NOT** merge them in the implementation.
- The individual checks for each group are defined in `scripts/validate.py` — the single source of truth. **MUST NOT** restate them in this file. Read the script at the moment the details are needed.

**Links and footprint**
- All local links and images resolve; links inside fenced code blocks or inline code are exempt.
- An estimated token footprint is reported.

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
- Base assertions on the manifest, prompts, and runs, not on `SKILL.md` alone.
- Read the group D checks of `scripts/validate.py` for the allowed assertion types and the assertion field schema.
- **MUST NOT** restate the schema here.

When an assertion uses `file_reference`, choose the value by location:

- **Inside the skill** (`SKILL.md`, `evals/evals.json`, `references/…`, anything the skill ships): write the path **relative to the skill's own directory**, with no root prefix.
- **Outside the skill** (files the skill writes into the project tree): write the path **relative to the project root**, which is also the CWD the skill runs in.
- Write the form that is stable for the path's location, not the form that happens to pass today.
- **MUST NOT** rely on the resolver — `run_evals.py` tries the skill directory first, then CWD, so a wrong-form path can pass today.
- Rationale: the skill is created in `<install_root>` and delivered in `<staging_root>`, so a root-prefixed path is wrong in one of the two locations; project-root paths do not move.

### Step 2. Run with-skill vs. baseline

- **MUST** orchestrate every model call; `run_evals.py` only scores recorded outputs.
- For each fidelity eval, run the prompt twice in subagents: once with the skill installed, once without (or against a snapshot of the previous version if improving an existing skill).
- Instruct each child under test to reply with the literal reply it would give the user for that single turn.
- **MUST NOT** record a session summary, status report, or resume notes as the child's output.
- Record every run into a runs directory: `scripts/run_evals.py init` creates it from the skill's `evals/evals.json`; the script's docstring defines the layout to fill in. **MUST NOT** invent a recording format.
- Score the recorded runs with `scripts/run_evals.py score`.
- Split the trigger set into a training set and a held-out test set, as defined in Step 4.
- Run and record the two sets in separate runs directories and score them separately — `score` computes accuracy over every trigger result in the directory it is given.

### Step 3. Compute the gate metrics

- **Trigger accuracy** — `hits / (hits + misses)` across both trigger classes; gate is ≥ 80% on the **held-out** set.
- **Precision** — `hits / (hits + false_alarms)`; report it.
- **MUST NOT** let precision drop by more than 0.10 absolute versus the prior version's recorded result.
- When a prior version exists, pass its `--json` score output to `score` as `--baseline-result`; the script then fails the run on a precision drop of more than 0.10 absolute.
- **Assertion pass rate** — passed assertions divided by total assertions; gate is ≥ 80%, or human acceptance for qualitative outputs.
- **Variance** — spread across repeated runs; a high spread means the skill is unreliable even if its average score is acceptable.

### Step 4. Refine the description (trigger loop)

- Split the trigger set into a **training** set and a **held-out test** set.
- Rewrite the `description` on the training set only:
  - List the contexts that **SHOULD** trigger the skill, not only what the skill does.
  - **MUST** put all trigger context in the description, not the body.
  - Cover requests that do not name the skill — most trigger requests will not contain the skill's name, so the description must match them.
  - Use active phrasing such as "Use when ...".
  - **MUST** stay within the 1,024-character limit and be free of `<` and `>`.
  - **MUST** contain the literal substrings `Use when` and `Do not use` (case-sensitive).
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
3. No regression against the previous version's passing assertions.

If any condition fails, return to the step that owns it:

- If condition 1 fails, return to **Step 4**.
- If condition 2 or 3 fails, return to **Step 5**.
- If the user judges the output insufficient, return to **Step 5**.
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
  2. Confirm `<staging_root>/<name>/` does not exist.
  3. Ask the user whether the skill should remain installed after delivery, and **MUST** record the answer in the requirements block:
     - **Uninstalled (default):** matches the workspace convention — the agent will not discover the skill until the user installs it.
     - **Keep installed:** the skill stays discoverable at `<install_root>/<name>/` for immediate use.
  4. Copy the directory tree `<install_root>/<name>/` to `<staging_root>/<name>/`.
  5. If the copy fails — permissions, cross-filesystem, destination exists:
     - **MUST NOT** abort silently.
     - Tell the user the exact error and the current location of the skill.
     - Offer to retry with a different staging root, or leave the skill in the install root and mark the session as "not delivered" in Step 4.
     - If the existing-skill decision was "replace" and the session is marked "not delivered", ask the user whether to restore the original skill by replacing the newly scaffolded `<install_root>/<name>/` with `<install_root>/<name>.replaced/`; **MUST NOT** delete either copy without that confirmation.
     - **MUST NOT** delete `<install_root>/<name>/` without confirmation.
  6. The copied tree is not the deliverable until the comparison in Step 2 passes.
  7. **MUST** record the resulting location as `final_location` in the requirements block before Step 2 runs; later steps reference it rather than re-deriving the path.
- **Replace (`replace`):** deliver the new skill to staging exactly as in Creation — the numbered procedure above applies unchanged. The replace-specific cleanup is Step 2 item 5, which deletes the `<name>.replaced/` original from the root recorded in the requirements block.
- **Refinement (`refine`):** the skill remains installed in the root where it was found; confirm that the user does not want it staged.
  - Record `<install_root>/<name>/` as `final_location` in the requirements block.

### Step 2. Staging integrity

Run this step only when Step 1 delivered a copy; it proves the staged tree matches before any deletion.

1. Compute a digest of each tree — hash, in sorted relative-path order, the concatenation of each file's POSIX-style relative path and its bytes (for example, SHA-256) — for `<install_root>/<name>/` and `<staging_root>/<name>/`.
2. Compare the two digests.
3. On a match:
   - **Uninstalled (default):**
     - Delete `<install_root>/<name>/`.
     - Verify `<install_root>/<name>/` no longer exists.
     - Verify `<staging_root>/<name>/SKILL.md` does exist.
   - **Keep installed:**
     - Leave `<install_root>/<name>/` in place.
     - Verify `<staging_root>/<name>/SKILL.md` does exist.
     - The staged copy is the frozen tested snapshot; the installed copy is the user's live copy.
4. On a mismatch, the copy was lossy or the tree changed after Phase 4 Step 6:
   - **MUST NOT** delete `<install_root>/<name>/`.
   - Report the mismatch to the user.
   - Fix the cause.
   - Re-verify.
5. If the existing-skill decision was "replace":
   - Delete the `<name>.replaced/` original from the root recorded in the requirements block.
   - Verify it no longer exists.

### Step 3. Deliverable

The session ends with the skill on disk at `<final_location>`:

```
<final_location>/
          ├── SKILL.md
          ├── evals/
          │   └── evals.json
          ├── references/  (only if justified)
          ├── scripts/     (only if justified)
          └── assets/      (only if justified)
```

- **Creation (`new name`):** `<staging_root>/<name>/`.
- **Replace (`replace`):** the same as Creation.
- **Refinement (`refine`):** `<install_root>/<name>/`; the skill remains installed — the refinement did not change its install state.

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
  - **Replace (`replace`):** that the replaced skill was deleted from the root recorded in Phase 1, then the same install-state report as Creation.
  - **Refinement (`refine`):** the skill remains installed in the root where it was found.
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

- Temporarily install the skill: symlink or copy `<staging_root>/<name>/` to `<install_root>/<name>/`.
- Run Phase 4 Steps 2–6.
- Remove the link or copy and leave the original in staging.
- **MUST NOT** move the staged copy — it is the deliverable.

## Bundled Resources

This skill expects the following internal layout:

```
    skill-creator/
    ├── SKILL.md
    ├── evals/
    │   └── evals.json
    ├── assets/
    │   ├── SKILL.md.tmpl
    │   └── evals.json.tmpl
    └── scripts/
        ├── scaffold.py
        ├── validate.py
        └── run_evals.py
```

- `assets/SKILL.md.tmpl` — frontmatter and body skeleton consumed by the scaffold script.
- `assets/evals.json.tmpl` — empty eval manifest schema. Read by the AI in Phase 1 (drafting) and Phase 2 (writing). Assertion types and fields are defined by the group D checks of `scripts/validate.py`. Not read by `scaffold.py`.
- `scripts/scaffold.py` — creates the skill structure from `SKILL.md.tmpl`.
- `scripts/validate.py` — the single static validator.
- `scripts/run_evals.py` — scores recorded trigger and fidelity runs and computes the metrics.

If `scaffold.py` is unavailable, follow the failure procedure defined in Phase 2, Step 2.
If `validate.py` or `run_evals.py` is unavailable, **MUST NOT** improvise its checks or scoring; report the failure and stop.

- **MUST NOT** fall back silently.
- **MUST NOT** relax the checks the script would have performed.
- **MUST NOT** ask a script to judge what it cannot see.
- **MUST NOT** ask the AI to enforce a constraint a script can enforce exactly.

## Anti-Patterns

- **Scaffolding empty optional directories "just in case."** Exclude by default (Phase 1 Step 4).
- **Writing the description as a summary of the skill instead of a trigger.** The description is the activation surface, not the README (Phase 4 Step 4).
- **Duplicating schemas or skeletons in `SKILL.md`.** Reference the template instead; it is the single source of truth.
- **Confusing the skill-creator's assets with a created skill's assets.** State which one is meant every time (see "Two Different `assets/` Directories").
- **Testing only on the prompts used to tune the description.** Always use a held-out set (Phase 4 Step 4).
- **Treating a passing static validator as proof of quality.** It proves format, not behavior (Phase 3 Step 3).
- **Letting the AI invent procedural steps.** Steps must come from the user or an authoritative source (Phase 1 Step 4).