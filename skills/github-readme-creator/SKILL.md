---
name: github-readme-creator
description: >-
  Use when the user asks to write, create, update, refresh, rewrite, or audit a README for a GitHub repository. Builds the root README.md from verified repository evidence (code, manifests, scripts, tests, workflows) and never invents commands, badges, configuration, or claims. Presents the draft in conversation; writes README.md only after explicit confirmation. Do not use for: full documentation sites or API references, authoring CONTRIBUTING.md / SECURITY.md / CHANGELOG.md / licenses unless ordered separately, marketing pages, release notes, general copywriting, or any change to production code, configuration, or tests.
---

# GitHub Readme Creator

## Workflow rules

- **MUST** complete each phase and step in full before starting the next.
- **MUST** follow the phases and steps in their numbered order.
- **MUST NOT** skip a phase or step unless that phase's or step's own text directs the skip.
- *Why:* the confirm-first, validate-before-present, and write-gating guarantees depend on every phase running in full and in order; skipping or reordering produces unvalidated drafts and unconfirmed writes.
- Definition: sanctioned step skips are stated inside the phases themselves — Keep mode ends the skill after Phase 1; Audit Only mode skips Phases 3–4 and replaces the Phase 5 draft with an audit report.

## Phase 1: Clarify and Confirm

### Step 1. Ask the blocking questions

- **MUST** confirm with the user, before any scanning, drafting, assembling, validating, presenting, or writing:
  - README purpose — which goal does this README serve? **MUST** map the answer to exactly one purpose:
    - **Onboard New Users** (default): carry a newcomer to first successful use.
    - **Reference for Experienced Users:** a working reference for daily use and integration.
    - **Attract / Evaluate Visitors:** a landing page that helps visitors evaluate the project.
  - README language — which language? Default to English unless the repo or user indicates otherwise.
  - Existing README — if `README.md` already exists, ask: keep, move, targeted update (merge), full overwrite (replace), or audit only?
- **MUST NOT** overwrite without confirmation.
- **MUST** map the existing-README answer to exactly one mode:
  - **Create from Scratch:** no `README.md` exists.
  - **Keep:** existing `README.md` stays as is; end the skill after Phase 1 — no scanning, drafting, or writing.
  - **Move:** existing `README.md` is renamed to a user-provided target path (e.g., under `docs/`), then a fresh `README.md` is drafted from repository evidence (Phases 2–5); both writes are gated by Phase 5 Step 3.
  - **Targeted Update** (also covers "merge"): existing `README.md` is mostly accurate; preserve still-accurate content and add or fix only the requested or missing parts.
  - **Full Overwrite:** existing `README.md` is wrong or outdated; preserve only non-code elements (chat links, origin story, custom banners), rebuild all technical sections from evidence.
  - **Audit Only:** analyze documentation gaps and output recommendations without modifying files.
  - Audit Only requires an existing `README.md`; if none exists, **MUST** ask the user to choose a different mode.
- Definition: each of the three questions above requires an answer from the user; an answer the user already supplied counts as that answer.
- **MUST NOT** scan the repository, draft content, assemble the README, validate, present, or write any file in the repository being documented until the user has confirmed answers to every question above.
- If the user already supplied an answer to one of the three questions, **MUST** use that answer in the Phase 1 Step 2 requirements summary.
- **MUST NOT** re-ask a question whose answer the user already supplied.

### Step 2. Record and confirm the answers

- **MUST** present the confirmed answers as a short requirements summary.
- **MUST NOT** proceed to Phase 2 until all answers are received and the summary is confirmed.
- If the user does not confirm the summary, **MUST** return to Step 1 and re-ask only the unconfirmed questions.

## Phase 2: Scan and Classify

### Step 1. Scan the repository and identify the project

- **MUST** read `.gitignore` first.
- **MUST** list all excluded paths before scanning.
- **MUST** read only the repository folder.
- **MUST NOT** include files or directories listed in the repository's `.gitignore`.
- **MUST** gather evidence using the three-tier fallback strategy:
  - **Tier 1 (Standard Codebase):** directory tree, package manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`), CI/CD workflows (`.github/workflows/`), `.env.example`, and tests.
  - **Tier 2 (Code/Files Without Manifests):** entry points (`main.*`, `index.*`, `app.*`, `cli.*`), import statements, `Dockerfile`, or file extensions (`.sql`, `.yaml`, `.sh`, `.md`, `.json`) to determine how the repository works.
  - **Tier 3 (Empty / Newly Initialized Repository):** if the repository has no source files (only `.git`):
    - **MUST** stop code scanning.
    - **MUST** ask the user for: (1) core project goal, (2) planned tech stack, (3) license.
    - **MUST** generate a clean structural skeleton with `<!-- TODO -->` blocks; the skeleton is the draft and proceeds through Phases 3–5.
- **MUST** note repository metadata available in the repository (name from the folder or the repository's own git remote, description from manifests) for keyword alignment — GitHub search weighs these together with README content.
- **MUST** read the existing `README.md` as primary evidence in Targeted Update, Move, Full Overwrite, and Audit Only modes.
- In Full Overwrite mode, **MUST** extract the non-code elements to preserve (chat links, origin story, custom banners) into an explicit preserve-list shown in the Phase 5 report.
- Definition: in Audit Only mode, the existing `README.md` is the object of analysis.
- In Audit Only mode, **MAY** run `scripts/validate-readme.py` against the existing `README.md` as read-only evidence and report its failures in the audit report.
- **MUST** infer project type (action/plugin, CLI, library, service, knowledge list, templates), primary audience, core value, and README language from repository evidence.
- If the evidence is ambiguous or conflicts with the user's answers in Phase 1, **MUST** ask the user to confirm.
- **MUST** state the chosen reading in the handover summary.

### Step 2. Classify the repository archetype and select sections

- **MUST** classify the repository into exactly one archetype by applying the matching criteria in `references/archetypes.md` → "Archetype matching criteria" to the repository evidence gathered in Phase 2 Step 1.
- **MUST** record the detected archetype (and the `monorepo: true` attribute, if applicable) in the Phase 2 preamble so the classification is traceable.
- **MUST** record a `monorepo: true` attribute when the repository is a monorepo (evidence: `packages/`, `workspaces`, or multiple language manifests at the top level); per-package navigation is added under any archetype per `references/archetypes.md` and never replaces an archetype.
- If the repository is a Tier 3 skeleton, **MUST** derive the archetype from the user's stated core project goal (gathered in Phase 2 Step 1) and record it in the preamble.
- Tiebreaker for hybrid projects: classify by the **primary consumption mechanism** — install-and-run commands point to **End-User Tool / CLI / App**; import-or-depend code points to **Library / SDK / API**.
- **MUST** state the detected archetype, the matching evidence, and the confidence briefly in the response preamble when confidence is at least 85%, so the user can correct it if needed.
- **Low Confidence (< 85%) or Hybrid Project:** **MUST** use the agent's structured-question tool to offer 2–3 archetype options with brief explanations of how the README structure and target audience focus will differ for each. **MUST** record the user's archetype selection in the preamble.
- After archetype is confirmed, **MUST** choose sections from the confirmed archetype's guide in `references/archetypes.md`, combined with the consumption mechanism (installable vs no-build) and the purpose emphasis from `references/readme-structure.md` → "Purpose emphasis". Where `references/readme-structure.md` → "Section order (adaptive)" states that the archetype guide wins, **MUST** defer to the archetype guide for section order.
- **MUST** apply the hub shape from `references/archetypes.md` → "Hub shape" when its evidence is present, and record `shape: hub` in the preamble.
- Badges: **MUST** follow the two-tier evidence rules in `references/evidence-policy.md`.
- **MUST** include Configuration, Contributing, Community & support, and License only when their gate is met — see `references/readme-structure.md` → "Section gating rules" and `references/archetypes.md` → "License handling".
- **MUST** include conditional sections only when evidenced: Project Status (maintenance/deprecation notice), Troubleshooting (known issues/FAQ), Getting Help / Support (linked support channels), Maintainers / Sponsors (listed in repo). See `references/archetypes.md` → per-archetype "Anti-patterns" for gating rules.
- **MUST** omit any section the repository does not support.
- **MUST** determine from repository evidence which optional features are available: documentation site link, demo link, community links.
- **MUST** present only the available optional features to the user.
- If no optional feature is evidenced, **MUST** record "none available" and continue without a confirmation round trip.
- **MUST** include an optional feature only after user confirmation.
- **MUST** skip the optional-features check in Audit Only mode (no draft exists).

## Phase 3: Draft and Assemble

Shared drafting rules for this phase:

- **MUST** structure the draft per the confirmed archetype's guide in `references/archetypes.md`.
- **MUST** draft each section grounded in repository evidence or explicit user confirmation.
- **MUST** write all prose in the language confirmed in Phase 1.
- **MUST** keep code, commands, config keys, badge URLs, and file paths verbatim.
- **MUST** translate structural strings (Table of Contents labels, navigation labels) with the prose.
- **MUST NOT** invent commands, APIs, links, badges, performance claims, compatibility promises, release data, community locations, license terms, architecture components, data flows, or repository ownership.
- Every external claim **MUST** be traceable to a file in the repo.

### Step 1. Build the above-the-fold header

- **MUST** check `assets/`, `docs/`, `images/`, and `.github/` for existing visuals (`.png`, `.svg`, `.gif`, `.webp`).
- If visual assets exist, **MUST** include the logo, banner, or demo screenshot/GIF at the top.
- If NO visual assets exist, **MUST NOT** insert broken image links or fake paths.
- If NO visual assets exist, **MUST** build a clean typographic header: `# Project Name` + one-sentence concrete value proposition, and evidence-gated badges within the cap owned by `references/evidence-policy.md`.
- **MUST** record the result of this visual-asset check as a fact carried into the Phase 5 summary, where it gates the Optional Visual Asset Offer.
- If NO visual assets exist, **MUST** present the Optional Visual Asset Offer in the conversation immediately after the header block is complete: offer to generate a ready-to-use `.github/assets/banner.svg` or tailored prompts for image-generation models. The Phase 5 summary repeats this offer; Phase 5 does not produce it for the first time.
- **MUST** place a Routing Bar (for example `Quick Start · Documentation · Build from Source · Contributing`) after the badges when the repository has a documentation site or four or more sections.
- **MUST NOT** place a Routing Bar when the README has fewer than three sections.

### Step 2. Draft the body sections

- **SHOULD** write a concise intro (one to two sentences) covering what the project does, who it is for, and its core value, using relevant keywords so the repository is discoverable. Exception: the user supplies or requests a specific intro.
- **MUST** apply the purpose confirmed in Phase 1 to section order and emphasis (see `references/readme-structure.md` → "Purpose emphasis").
- **MUST NOT** remove sections required by the consumption mechanism or the archetype to serve the purpose.
- **MUST** generate start and integration scenarios tailored to the repository's actual consumption mechanism:
  - For installable software / libraries / services, **MUST** split into **Quick Start (End Users)** (package manager installs, `docker run`, GitHub Releases + 1–2 working examples) and **Build from Source / Development** (prerequisites, `git clone`, dependency installation, local build, running tests).
  - For no-build repositories (templates, configs, scripts, prompts), **MUST** omit build/package steps completely.
  - For no-build repositories (templates, configs, scripts, prompts), **MUST** create a **How to Use / Integration** section explaining exact file paths to copy, GitHub "Use this template" button usage, or how to reference/import the files directly.
- **MUST** populate domain sections only backed by verified facts:
  - Definition: Features & Use Cases — a bullet list where each item states a specific capability, supported input/output, or concrete constraint.
  - Definition: How it works — prose, a linked architecture image, or a plain-text component tree.
  - Definition: Configuration / Environment Variables — a Markdown table in one of the column sets owned by `references/readme-structure.md` → "Configuration table format", derived strictly from `.env.example`, a config schema, or a manifest.
  - Definition: Critical Warnings — GitHub Alerts (`> [!WARNING]`, `> [!NOTE]`, `> [!IMPORTANT]`) for security caveats, breaking requirements, or unofficial mirror warnings.

### Step 3. Apply volume decomposition

- **MUST** apply the section budget of the confirmed archetype (`references/archetypes.md` → "Section budget").
- **MAY** measure the draft with `scripts/validate-readme.py --report --budget <N> <draft> <repo_root>` to compare its line count with that budget.
- **MUST** add a compact Table of Contents when the draft exceeds the archetype budget or contains more than ten level-2 sections.
- **MUST NOT** add `⬆ Back to top` links unless the user asks for them.
- **MUST** move exhaustive API references, long CLI flag lists, or large tables into `docs/`.
- **MUST** link to each moved section from the README with a brief summary.
- **MUST** keep `License`, `Contributing`, and `Security` sections brief (1–2 sentences).
- **MUST** link each of them directly to `LICENSE`, `CONTRIBUTING.md`, and `SECURITY.md` if present.
- If any section grows too large, **MUST** move it to its own page under `docs/` per `references/section-split.md`.
- **MUST** leave a summary of the moved section in the README.

## Phase 4: Validate

- Audit Only mode skips this phase (no draft exists).

### Step 1. Run the validator

- **MUST** run `scripts/validate-readme.py <draft> <repo_root>` to catch invented commands, mismatched badges, unresolved links, invalid Mermaid blocks, malformed configuration tables, missing sections, and placeholder text.
- The draft **MUST** be validated from a temporary file outside the final target (for example, a session scratchpad path), not from `README.md`.
- For Targeted Update and Full Overwrite modes, the temporary file **MUST** contain the full resulting content (existing README plus planned edits).
- The temporary file **MUST** be deleted once validation passes, and in any case before the Phase 5 handoff.
- Definition: the validator's section requirements are adaptive to repository evidence.
- **MUST NOT** add a section the repository does not support, even when the validator requests it.
- **MUST** report such validator mismatches under Needs Confirmation in the Phase 5 summary.

### Step 2. Run the manual checks and fix failures

- **MUST** run the checks in `references/validation-checklist.md`.
- **MUST** verify manually the checklist items the validator cannot check (`references/validation-checklist.md` → "Manual-only checks"): archetype match, purpose emphasis, hub start path, tone, handover shape, and version-badge registry publication.
- **MUST** verify anchor links and GitHub Flavored Markdown syntax manually (the validator does not check these).
- A link to a planned section-split page under `docs/` **MUST** be left in place even though the validator reports it unresolved; the page is written with the README in Phase 5 Step 3.
- **MUST** fix any validation failures, except the expected section-split pending links above.
- If a validation failure cannot be fixed without violating the no-invention rules, **MUST** report it under Needs Confirmation in the Phase 5 summary.
- **MAY** present the draft with the disclosed failure when no compliant fix exists.
- **MUST NOT** claim the draft passed validation while a failure remains.
- **MUST** re-run validation before presenting.

## Phase 5: Present and Write

### Step 1. Present the draft and output a structured report

- **MUST** show the complete README draft in the conversation by default as Markdown, together with the full content of any section-split pages created in Phase 3.
- In Audit Only mode, **MUST** output an audit report containing: sections missing or outdated, claims contradicted by repository evidence, broken links/images, structural issues, and prioritized recommendations.
- In Audit Only mode, **MUST NOT** draft or write any file.
- In Audit Only mode, **MUST NOT** include the summary items Sections Created / Updated, Removed Outdated Sections, Not Included, Manual `<!-- TODO -->` Items, and Optional Visual Asset Offer.
- **MUST** output a structured summary containing:
  - **Mode & Archetype Used** (Create from Scratch / Move / Targeted Update / Full Overwrite / Audit Only + detected archetype).
  - **Purpose Applied** (Onboard New Users / Reference for Experienced Users / Attract / Evaluate Visitors).
  - **Files Changed:** each path and purpose, or "None — draft shown in conversation only" / "None — audit only".
  - **Verified:** facts, commands, paths, links, or badge sources checked.
  - **Needs Confirmation:** unverified public information or manual checks.
  - **Sections Created / Updated.**
  - **Removed Outdated Sections** (if Full Overwrite mode was used).
  - **Not Included:** sections, badges, images, or charts omitted because unverified or declined.
  - **Manual `<!-- TODO -->` Items Requiring User Input.**
  - **Optional Visual Asset Offer:** **MUST** be present in every draft-mode summary, repeating the offer already presented in Phase 3 Step 1; when visual assets exist, state the offer is not applicable.

### Step 2. Apply requested changes

- If the user requests changes to the presented draft, **MUST** apply them.
- After applying requested changes, **MUST** re-run Phase 4 validation before re-presenting.

### Step 3. Write only after explicit confirmation

- A request to draft, improve, review, or show a README **MUST NOT** be treated as permission to write files.
- Even if the user previously asked to "rewrite" or "update" the file, **MUST** present the draft in conversation first (Step 1).
- **MUST** wait for explicit confirmation to write before any file is created or modified (the Phase 4 temporary validation file excepted).
- **MUST** write only after the user explicitly asks to write, update, replace, or save to a named target path.
- **MUST** use the exact target path the user provides when they want a saved draft (default `README.md`).
- **MUST** ask for a target path when none is provided.
- **MUST NOT** invent a draft filename.
- Immediately before writing, **MUST** state every target file and what will change.
- For existing files, **MUST** retain useful, still-accurate content where possible, except in Full Overwrite mode (which follows the Phase 2 preserve-list).
- **MUST NOT** silently discard still-accurate content.

## Prerequisites

Python 3 — required to run `scripts/validate-readme.py` in Phase 4. The skill otherwise runs offline using repository evidence only. No MCP servers, CLIs, packages, or network access are required.

## Error handling

- Repository has no identifiable project type — **MUST** ask the user to clarify the project type and audience before drafting.
- Repository has no source files (only `.git`) — **MUST** follow the Tier 3 procedure in Phase 2 Step 1.
- Archetype confidence < 85% or hybrid project — **MUST** follow the low-confidence procedure in Phase 2 Step 2.
- User declines optional features (badges, Star History chart, docs link, etc.):
  - **MUST** omit them.
  - **MUST NOT** include them silently.
- Validator reports failures — **MUST** follow the fix-and-re-run procedure in Phase 4 Step 2.
- User asks for a full documentation site, API reference, CONTRIBUTING.md, SECURITY.md, CHANGELOG.md, license, marketing page, release notes, or production-code changes — **MUST** decline.
  *Why:* out of scope unless ordered separately.
- User wants a gitignored file included in the scan — **MUST** ask for explicit confirmation first.
- No visual assets found — **MUST** follow the no-visual-assets rules in Phase 3 Step 1.
- User requests a saved draft:
  - **MUST NOT** create `.txt` drafts.
  - **MUST** confirm the target path (default `README.md`) before writing.

## Examples

- User: "Write a README for this repository" → asks clarifying questions (purpose, language, existing README mode: create/keep/move/merge/targeted update/full overwrite/audit only), confirms answers, scans the repo folder excluding `.gitignore` paths (reads `.gitignore` first), classifies archetype (≥85% confidence rule), determines available optional features and confirms inclusion, drafts README.md as Markdown in conversation, presents draft with structured report (mode, archetype, purpose, sections created, TODO items, visual asset offer); writes `README.md` only after explicit confirmation.
- User: "Generate a README.md file for my CLI tool" → detects CLI entry point, asks about purpose and language, applies End-User Tool/CLI archetype, includes Quick Start (package manager install) and Build from Source sections grounded in repo scripts/tests; presents draft first.
- User: "Save the draft as README.txt" → declined; drafts are Markdown only. Asks for a `.md` target path or confirms `README.md`.
- User: "Write the CONTRIBUTING.md file" → declined; out of scope unless ordered separately.
- User: "Create a full documentation site" → declined; out of scope.
- User: "Audit my README" → selects Audit Only mode, analyzes documentation gaps, outputs recommendations without modifying files.

## Success criteria

Testable (programmatic):
- Generated README.md **MUST** contain: title (H1), a description paragraph under it, and the sections the repository's consumption mechanism supports (see Phase 4's adaptive requirements) — install/getting-started and usage sections for installable repos, a How to Use / Integration or usage section for no-build repos; when the hub shape applies, a verified start path or its documentation link stands in for them.
- Section order **MUST** reflect the purpose confirmed in Phase 1 (per `references/readme-structure.md` → "Purpose emphasis").
- README.md **MUST NOT** contain invented commands — every command token in a code block is a standard tool, a tool installed by the README itself, or a real file in the repo.
- Badges **MUST** be evidence-gated or user-confirmed (Phase 2 Step 2 tiers).
- Badges **MUST** satisfy the cap and evidence rules in `references/evidence-policy.md` → "Badges and visual header".
- Internal links **MUST** resolve to real files in the repo.
- README.md **MUST NOT** contain placeholder text (TODO, PLACEHOLDER, Lorem ipsum, unsubstituted template variables) outside deliberate `<!-- TODO -->` markers.
- Deliberate `<!-- TODO -->` markers **MUST** be listed in the handover report.
- Mermaid diagram syntax, when the user requested a diagram, **MUST** be valid (`flowchart` or `sequenceDiagram` blocks only).
- No broken image links — every image path **MUST** resolve to an existing file in `assets/`, `docs/`, `images/`, or `.github/`.
- Configuration table (if present) **MUST** follow one of the formats owned by `references/readme-structure.md` → "Configuration table format".

Human-judged:
- README reads well and is scannable — a landing page, not a documentation dump.
- Tone is appropriate for open-source maintainers.
- Short — carries the reader from "what is this" to "first successful use or integration" quickly.

## Reference material

- `references/readme-structure.md` — header block, section order, purpose emphasis, configuration table format.
- `references/archetypes.md` — matching criteria, per-archetype section set and order, section budget, license guidance, and anti-patterns.
- `references/evidence-policy.md` — what counts as evidence, commands and examples, badges, public surface findings.
- `references/section-split.md` — when a section moves to its own page under `docs/`.
- `references/validation-checklist.md` — pre-handover checks and handover summary shape.
- `scripts/validate-readme.py` — validates a generated README for invented claims, badges, links, sections, placeholders.
- `scripts/selftest.py` — regression self-test for the placeholder check; run it after editing that logic.