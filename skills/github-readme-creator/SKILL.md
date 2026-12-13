---
name: github-readme-creator
description: >-
  Use when the user asks to write, create, update, refresh, rewrite, or audit a README for a GitHub repository. Builds the root README.md from verified repository evidence (code, manifests, scripts, tests, workflows) and never invents commands, badges, configuration, or claims. Presents the draft in conversation; writes README.md only after explicit confirmation. Do not use for: full documentation sites or API references, authoring CONTRIBUTING.md / SECURITY.md / CHANGELOG.md / licenses unless ordered separately, marketing pages, release notes, general copywriting, or any change to production code, configuration, or tests.
---

# Github Readme Creator

## Instructions

- **MUST** complete each step in full before starting the next step.
- **MUST** follow the steps in their numbered order.
- **MUST NOT** skip a step unless that step's own text directs the skip.
- *Why:* the confirm-first, validate-before-present, and write-gating guarantees depend on every step running in full and in order; skipping or reordering produces unvalidated drafts and unconfirmed writes.
- Definition: sanctioned step skips are stated inside the steps themselves — Keep mode ends the skill after step 1; Audit Only mode skips steps 4–5 and replaces the step 6 draft with an audit report.

1. **Ask clarifying questions first (blocking step).** **MUST** confirm with the user before any scanning, drafting, assembling, validating, presenting, or writing:
   - README purpose — which goal does this README serve? **MUST** map the answer to exactly one purpose:
     - **Onboard New Users** (default): carry a newcomer to first successful use.
     - **Reference for Experienced Users:** a working reference for daily use and integration.
     - **Attract / Evaluate Visitors:** a landing page that helps visitors evaluate the project.
   - README language — which language? Default to English unless the repo or user indicates otherwise.
   - Existing README — if `README.md` already exists, ask: keep, move, merge, replace, or audit only?
   - **MUST NOT** overwrite without confirmation.
   - **MUST** map the answer to exactly one mode:
     - **Create from Scratch:** no `README.md` exists.
     - **Keep:** existing `README.md` stays as is; confirm no action is needed and end the skill after step 1 — no scanning, drafting, or writing.
     - **Move:** existing `README.md` is renamed to a user-provided target path (e.g., under `docs/`), then a fresh `README.md` is drafted from repository evidence (steps 2–6); both writes are gated by step 7.
     - **Targeted Update** (also covers "merge"): existing `README.md` is mostly accurate; preserve still-accurate content and add or fix only the requested or missing parts.
     - **Full Overwrite:** existing `README.md` is wrong or outdated; preserve only non-code elements (chat links, origin story, custom banners), rebuild all technical sections from evidence.
     - **Audit Only:** analyze documentation gaps and output recommendations without modifying files.
   **MUST NOT** scan the repository, draft content, assemble the README, validate, present, or write any file until the user has confirmed answers to every question above.
   Definition: each of the three questions above requires a separate confirmation from the user.
   **MUST NOT** proceed to step 2 until all answers are received.
   **MUST** present the confirmed answers as a short requirements summary before proceeding to step 2.

2. **Scan the repository and identify the project.**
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
       - **MUST** generate a clean structural skeleton with `<!-- TODO -->` blocks; the skeleton is the draft and proceeds through steps 4–6.
   - **MUST** note repository metadata available in the repository (name from the folder or git remote, description from manifests) for keyword alignment — GitHub search weighs these together with README content.
   - **MUST** read the existing `README.md` as primary evidence in Targeted Update, Move, and Full Overwrite modes.
   - In Full Overwrite mode, **MUST** extract the non-code elements to preserve (chat links, origin story, custom banners) into an explicit preserve-list shown in the step 6 report.
   - Definition: in Audit Only mode, the existing `README.md` is the object of analysis.
   - **MUST** infer project type (library, CLI, application, service, monorepo), primary audience, core value, and README language from repository evidence.
   - If the evidence is ambiguous or conflicts with the user's answers in step 1, **MUST** ask the user to confirm.
   - **MUST** state the chosen reading in the handover summary.

3. **Classify repository archetype (≥85% confidence rule).**
   - **MUST** classify the repository into one of five archetypes:
     - **End-User Tool / CLI / App:** focus on visual demo, installation methods, and practical command recipes.
     - **Library / SDK / API:** focus on package installation, public interfaces, code examples, and version compatibility.
     - **Service / Backend / Monorepo:** focus on system architecture (Mermaid), environment variables, and deployment.
     - **Knowledge Base / Awesome List / Course:** focus on Table of Contents, navigation, selection criteria, and usage instructions.
     - **Templates / Dotfiles / Configs / Prompts:** focus on file structure and direct copy/template integration.
   - If the repository is a Tier 3 skeleton, **MUST** derive the archetype from the user's stated core project goal.
   - **MUST** state the detected archetype and reasoning briefly in the response preamble when confidence is at least 85%, so the user can correct it if needed.
   - **Low Confidence (< 85%) or Hybrid Project:** **MUST** use the agent's structured-question tool to offer 2–3 archetype options with brief explanations of how the README structure and target audience focus will differ for each.
   - After archetype is confirmed, **MUST** choose sections based on repository contents (per GitHub README best practices — answer "what is this," "why use it," "how to get started"):
     - Badges: **MUST** follow the two-tier evidence rules in `docs/evidence-policy.md`.
     - Configuration — requires config files, environment variables, or a config schema.
     - Contributing — requires `CONTRIBUTING.md` or an indication that the repo accepts contributions.
     - License — requires a `LICENSE` file.
     - Community & support — requires links to issues, discussions, or chat.
     - **MUST** omit any section the repository does not support.
   - **MUST** determine from repository evidence which optional features are available: documentation site link, demo link, community links.
   - **MUST** present only the available optional features to the user.
   - **MUST** include an optional feature only after user confirmation.
   - **MUST** skip the optional-features check in Audit Only mode (no draft exists).

4. **Draft and assemble the README.**
   - **MUST** structure the draft per the confirmed archetype's guide in `docs/archetypes.md`.
   - **MUST** draft each section grounded in repository evidence or explicit user confirmation.
   - **MUST** write all prose in the language confirmed in step 1.
   - **MUST** keep code, commands, config keys, badge URLs, and file paths verbatim.
   - **MUST** translate structural strings (Table of Contents labels, `⬆ Back to top`) with the prose.
   - **MUST NOT** invent commands, APIs, links, badges, performance claims, compatibility promises, release data, community locations, license terms, architecture components, data flows, or repository ownership.
   - Every external claim **MUST** be traceable to a file in the repo.
   - **MUST** use `templates/README.md.tmpl` as the shape guide.
   - **MUST** build the above-the-fold header:
     - **MUST** check `assets/`, `docs/`, `images/`, and `.github/` for existing visuals (`.png`, `.svg`, `.gif`, `.webp`).
     - If visual assets exist, **MUST** include the logo, banner, or demo screenshot/GIF at the top.
     - If NO visual assets exist, **MUST NOT** insert broken image links or fake paths.
     - If NO visual assets exist, **MUST** build a clean typographic header: `# Project Name` + one-sentence concrete value proposition, and up to five evidence-gated badges.
     - **MUST** record the result of this visual-asset check as a fact carried into the step 6 summary, where it gates the Optional Visual Asset Offer.
     - If NO visual assets exist, **MUST** present the Optional Visual Asset Offer in the conversation immediately after the header block is complete: offer to generate a ready-to-use `.github/assets/banner.svg` or tailored prompts for image-generation models. The step 6 summary repeats this offer; step 6 does not produce it for the first time.
     - **MUST** place a Routing Bar (for example `Quick Start · Documentation · Build from Source · Contributing`) after the badges, before the first section.
   - **SHOULD** write a concise intro (one to two sentences) covering what the project does, who it is for, and its core value, using relevant keywords so the repository is discoverable. Exception: the user supplies or requests a specific intro.
   - **MUST** apply the purpose confirmed in step 1 to section order and emphasis (see `docs/readme-structure.md` → "Purpose emphasis").
   - **MUST NOT** remove sections required by the consumption mechanism or the archetype to serve the purpose.
   - **MUST** generate start and integration scenarios tailored to the repository's actual consumption mechanism:
     - For installable software / libraries / services, **MUST** split into **Quick Start (End Users)** (package manager installs, `docker run`, GitHub Releases + 1–2 working examples) and **Build from Source / Development** (prerequisites, `git clone`, dependency installation, local build, running tests).
     - For no-build repositories (templates, configs, scripts, prompts), **MUST** omit build/package steps completely.
     - For no-build repositories (templates, configs, scripts, prompts), **MUST** create a **How to Use / Integration** section explaining exact file paths to copy, GitHub "Use this template" button usage, or how to reference/import the files directly.
   - **MUST** populate domain sections only backed by verified facts:
     - Definition: Features & Use Cases — a bullet list where each item states a specific capability, supported input/output, or concrete constraint.
     - Definition: Architecture / Data Flow — a concise Mermaid diagram (`flowchart` or `sequenceDiagram`) for multi-component services, APIs, or pipelines.
     - Definition: Configuration / Environment Variables — a Markdown table (`Variable | Required | Default | Description`) derived strictly from `.env.example` or config schemas.
     - Definition: Critical Warnings — GitHub Alerts (`> [!WARNING]`, `> [!NOTE]`, `> [!IMPORTANT]`) for security caveats, breaking requirements, or unofficial mirror warnings.
   - **MUST** apply volume decomposition:
     - If README exceeds ~250–300 lines, **MUST** generate a compact Table of Contents near the top.
     - If README exceeds ~250–300 lines, **MUST** add `⬆ Back to top` anchor links at the end of major sections.
     - **MUST** move exhaustive API references, long CLI flag lists, or large tables into `docs/`.
     - **MUST** link to each moved section from the README with a brief summary.
     - **MUST** keep `License`, `Contributing`, and `Security` sections brief (1–2 sentences).
     - **MUST** link each of them directly to `LICENSE`, `CONTRIBUTING.md`, and `SECURITY.md` if present.
   - If any section grows too large, **MUST** move it to its own page under `docs/` per `docs/section-split.md`.
   - **MUST** leave a summary of the moved section in the README.

5. **Validate the draft.** **MUST** run `scripts/validate-readme.py <draft> <repo_root>` to catch invented commands, mismatched badges, unresolved links, invalid Mermaid blocks, malformed configuration tables, missing sections, and placeholder text.
   - The draft **MUST** be validated from a temporary file outside the final target (for example, a session scratchpad path), not from `README.md`.
   - For Targeted Update and Full Overwrite modes, the temporary file **MUST** contain the full resulting content (existing README plus planned edits).
   - The temporary file **MUST** be deleted once validation passes.
   - Definition: the validator's section requirements are adaptive to repository evidence.
   - **MUST NOT** add a section the repository does not support, even when the validator requests it.
   - **MUST** report such validator mismatches under Needs Confirmation in the step 6 summary.
   - **MUST** run the checks in `docs/validation-checklist.md`.
   - **MUST** verify manually the checklist items the validator cannot check: archetype match, purpose emphasis, tone, handover shape, and version-badge registry publication.
   - **MUST** verify anchor links and GitHub Flavored Markdown syntax manually (the validator does not check these).
   - A link to a planned section-split page under `docs/` **MUST** be left in place even though the validator reports it unresolved; the page is written with the README in step 7.
   - **MUST** fix any validation failures, except the expected section-split pending links above.
   - **MUST** re-run validation before presenting.
   - **Audit Only** mode skips this step (no draft exists).

6. **Present the draft and output a structured report.**
   - **MUST** show the complete README draft in the conversation by default as Markdown, together with the full content of any section-split pages created in step 4.
   - In Audit Only mode, **MUST** output an audit report containing: sections missing or outdated, claims contradicted by repository evidence, broken links/images, structural issues, and prioritized recommendations.
   - In Audit Only mode, **MUST NOT** draft or write any file.
   - In Audit Only mode, **MUST NOT** include the summary items Sections Created / Updated, Removed Outdated Sections, Not Included, and Manual `<!-- TODO -->` Items.
   - If the user requests changes to the presented draft, **MUST** apply them.
   - After applying requested changes, **MUST** re-run step 5 validation before re-presenting.
   - **MUST** output a structured summary containing:
     - **Mode & Archetype Used** (Create from Scratch / Keep / Move / Targeted Update / Full Overwrite / Audit Only + detected archetype).
     - **Purpose Applied** (Onboard New Users / Reference for Experienced Users / Attract / Evaluate Visitors).
     - **Files Changed:** each path and purpose, or "None — draft shown in conversation only".
     - **Verified:** facts, commands, paths, links, or badge sources checked.
     - **Needs Confirmation:** unverified public information or manual checks.
     - **Sections Created / Updated.**
     - **Removed Outdated Sections** (if Full Overwrite mode was used).
     - **Not Included:** sections, badges, images, or charts omitted because unverified or declined.
     - **Manual `<!-- TODO -->` Items Requiring User Input.**
     - **Optional Visual Asset Offer:** **MUST** be present in every draft-mode summary, repeating the offer already presented in step 4; when visual assets exist, state the offer is not applicable.
   - **MUST NOT** create or modify any file until the user explicitly asks to write or update it (the step-5 temporary validation file excepted).
   - **MUST NOT** write any file before step 7 confirmation, regardless of what was presented in step 6 (the step-5 temporary validation file excepted).
   - **MUST** use the exact target path the user provides when they want a saved draft (default `README.md`).
   - **MUST** ask for a target path when none is provided.
   - **MUST NOT** invent a draft filename.

7. **Write only after explicit confirmation.**
   - A request to draft, improve, review, or show a README **MUST NOT** be treated as permission to write files.
   - Even if the user previously asked to "rewrite" or "update" the file, **MUST** present the draft in conversation first (step 6).
   - **MUST** wait for explicit confirmation to write before any file is created or modified (the step-5 temporary validation file excepted).
   - **MUST** write only after the user explicitly asks to write, update, replace, or save to a named target path.
   - Immediately before writing, **MUST** state every target file and what will change.
   - For existing files, **MUST** retain useful, still-accurate content where possible, except in Full Overwrite mode (which follows the step-2 preserve-list).
   - **MUST NOT** silently discard still-accurate content.

## Prerequisites

Python 3 — required to run `scripts/validate-readme.py` in step 5. The skill otherwise runs offline using repository evidence only. No MCP servers, CLIs, packages, or network access are required.

## Error handling

- Repository has no identifiable project type — **MUST** ask the user to clarify the project type and audience before drafting.
- Repository has no source files (only `.git`):
  - **MUST** stop code scanning.
  - **MUST** ask the user for: (1) core project goal, (2) planned tech stack, (3) license.
  - **MUST** generate a clean structural skeleton with `<!-- TODO -->` blocks.
- Archetype confidence < 85% or hybrid project — **MUST** offer 2–3 archetype options to the user before proceeding.
- User declines optional features (badges, Star History chart, docs link, etc.):
  - **MUST** omit them.
  - **MUST NOT** include them silently.
- Validator reports invented commands, mismatched badges, unresolved links, invalid Mermaid blocks, malformed configuration tables, missing sections, or placeholders:
  - **MUST** fix each failure.
  - **MUST** re-run validation before presenting the draft.
- User asks for a full documentation site, API reference, CONTRIBUTING.md, SECURITY.md, CHANGELOG.md, license, marketing page, release notes, or production-code changes — **MUST** decline.
  *Why:* out of scope unless ordered separately.
- User wants a gitignored file included in the scan — **MUST** ask for explicit confirmation first.
- No visual assets found:
  - **MUST NOT** insert broken image links.
  - **MUST** build a clean typographic header.
  - **MUST** offer to generate an inline SVG banner/logo or image-generation prompts.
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
- Generated README.md **MUST** contain: title (H1), a description paragraph under it, and the sections the repository's consumption mechanism supports (see step 5's adaptive requirements) — install/getting-started and usage sections for installable repos, a How to Use / Integration or usage section for no-build repos.
- Section order **MUST** reflect the purpose confirmed in step 1 (per `docs/readme-structure.md` → "Purpose emphasis").
- README.md **MUST NOT** contain invented commands — every command token in a code block is a standard tool, a tool installed by the README itself, or a real file in the repo.
- Badges **MUST** be evidence-gated or user-confirmed (step 3 tiers).
- Badges **MUST NOT** exceed 5.
- Internal links **MUST** resolve to real files in the repo.
- README.md **MUST NOT** contain placeholder text (TODO, PLACEHOLDER, Lorem ipsum, unsubstituted template variables) outside deliberate `<!-- TODO -->` markers.
- Deliberate `<!-- TODO -->` markers **MUST** be listed in the handover report.
- Mermaid diagram syntax **MUST** be valid (`flowchart` or `sequenceDiagram` blocks only).
- No broken image links — every image path **MUST** resolve to an existing file in `assets/`, `docs/`, `images/`, or `.github/`.
- Configuration table (if present) **MUST** follow `Variable | Required | Default | Description` format.

Human-judged:
- README reads well and is scannable — a landing page, not a documentation dump.
- Tone is appropriate for open-source maintainers.
- Short — carries the reader from "what is this" to "first successful use or integration" quickly.

## Reference material

- `docs/readme-structure.md` — header block, section order, purpose emphasis, configuration table format.
- `docs/archetypes.md` — per-archetype section set, order, example types, and anti-patterns.
- `docs/evidence-policy.md` — what counts as evidence, commands and examples, badges, public surface findings.
- `docs/section-split.md` — when a section moves to its own page under `docs/`.
- `docs/validation-checklist.md` — pre-handover checks and handover summary shape.
- `scripts/validate-readme.py` — validates a generated README for invented claims, badges, links, sections, placeholders.
- `templates/README.md.tmpl` — standard README skeleton with placeholders.
