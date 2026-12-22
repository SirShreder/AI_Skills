# Archetype Structure Guides

**Definition:** This file is the single owner of the archetype → README structure mapping. `SKILL.md` Phase 2 Step 2 owns the classification call; this file owns the matching criteria, the section set, the section budget, the license guidance, and the anti-patterns per archetype. `readme-structure.md` → "Section order (adaptive)" and "Purpose emphasis" apply within each archetype.

**Definition:** "Required" = include whenever repository evidence supports it. "Optional" = include only with direct evidence. "Conditional" = gated by a named artifact (file or manifest field).

**MUST** apply the guide of the archetype recorded in `SKILL.md` Phase 2 Step 2. **MUST** combine it with the consumption mechanism (installable vs no-build, per `SKILL.md` Phase 2 Step 1) and the purpose emphasis. **MUST** omit any section the repository does not support.

## Archetype matching criteria

Apply the following criteria in priority order to classify the repository into exactly one archetype:

- **Action / Integration / Plugin:** primary consumption mechanism is declaring the repository inside another tool's configuration. Evidence: `action.yml` or `action.yaml` at the repository root, another host platform's plugin manifest, or a documented `uses:`-style reference. Users reference the repository from a configuration file instead of installing a package or copying files.
- **End-User Tool / CLI / App:** primary consumption mechanism is running a tool. Evidence: an entry point (`cli.*`, `main.*`, `app.*`), a `bin` field in `package.json`, `[project.scripts]` console scripts, Click/Cobra/Argparse usage, or pre-built binary releases. Users install and run commands.
- **Library / SDK / API:** primary consumption mechanism is importing or depending on the code. Evidence: the published or documented artifact is an importable module or a public API surface, and the README instructs consumers to add a dependency. When a library also ships a `bin` or console script, the archetype stays **Library** if the manifest's primary name and entry point describe the importable artifact; it becomes **End-User Tool** only when the installed command is the documented product.
- **Service / Backend:** runs as a long-running service. Evidence: a server or API entry point together with `Dockerfile`, `docker-compose.yml`, deployment manifests, environment-variable configuration, or a dev server command.
- **Knowledge Base / Awesome List / Course:** a list-of-links or lesson repository with little or no functional code (a "documentation repository" per the standard-readme definition). Evidence: content files dominate the tree, every top-level section is an entry list or lesson, and no build manifest produces a redistributable artifact.
- **Templates / Dotfiles / Configs / Prompts:** files intended to be copied or referenced directly into the user's environment. Evidence: dotfiles, config files, prompt files, templates, starter kits, and a bootstrap or "use this template" flow.

**Monorepo attribute (orthogonal):** if the repository is a monorepo — evidence: `packages/`, `workspaces`, or multiple language manifests at the top level — **MUST** record `monorepo: true` and add per-package navigation (table or list with links and one-line descriptions) under any archetype. The monorepo attribute never replaces an archetype.

**Hybrid tiebreaker:** when a repository fits more than one archetype, classify by the **primary consumption mechanism** — install-and-run points to **End-User Tool / CLI / App**; import-or-depend points to **Library / SDK / API**.

## Hub shape

**Definition:** hub shape — the README is a short pointer sheet where each section is one to five sentences plus a verified link to deeper documentation.

- **MUST** apply hub shape when the repository has a documentation site URL or a `docs/` tree linked from the README.
- **MUST** keep in the hub README: title, one-line description, a documentation link that leads to the start path, and License when a license file exists.
- **MUST** confirm the linked documentation page actually contains a start path — the validator accepts the Documentation heading alone (see `validation-checklist.md` → "Manual-only checks").
- **MUST NOT** copy a documentation page's body into a hub README.
- **MUST NOT** pad a hub README to satisfy an archetype's section set.
- **MUST** report every section omitted this way under Not Included in the handover summary.
- *Why:* well-maintained large repositories keep install, configuration, and architecture depth in `docs/`; reproducing them in the README creates a second copy that drifts.

## Section budget

**Definition:** the section budget is the soft maximum README length for an archetype after decomposition.

| Archetype | Budget (lines) | Decompose first |
|---|---|---|
| Action / Integration / Plugin | 150 | example matrix, advanced inputs |
| End-User Tool / CLI / App | 250 | flag reference, shell completions, per-platform installs |
| Library / SDK / API | 200 | API reference, migration guides |
| Service / Backend | 200 | configuration matrix, deployment guides |
| Knowledge Base / Awesome List / Course | 400 | out-of-scope material, per-category pages |
| Templates / Dotfiles / Configs / Prompts | 250 | per-tool configuration detail |

- **MUST** apply the budget of the archetype confirmed in `SKILL.md` Phase 2 Step 2.
- **MUST** keep a hub-shaped README at or below 200 lines regardless of archetype; a hub typically runs 60–200 lines.
- **MUST** move over-budget reference material to `docs/` per `section-split.md`.
- **MUST NOT** shorten a knowledge list to meet its budget by dropping entries; split by category instead.

## License handling

- **MUST** include a License section only when a license file exists in the repository.
- **MUST NOT** state license terms the license file does not contain.
- **MUST NOT** create or author a license file.
- When no license file exists, **MUST** report "No license file found" under Needs Confirmation in the handover summary.
- When no license file exists, **MUST** suggest the license family typical for the archetype without choosing one for the user:

| Archetype | Family to suggest |
|---|---|
| Action / Integration / Plugin, End-User Tool, Library / SDK / API, Service / Backend | A permissive code license (MIT or Apache-2.0); dual licensing is common for tools |
| Knowledge Base / Awesome List / Course | A content license (CC0-1.0 or CC-BY-4.0); code licenses are a poor fit for link lists |
| Templates / Dotfiles / Configs / Prompts | MIT for code-bearing configuration; CC0-1.0 for prompt or text corpora |

- *Why:* a missing license blocks reuse, but license choice is a legal decision the maintainer must make.

## End-User Tool / CLI / App

Focus: visual demo, installation methods, practical command recipes.

Section set (in order):

1. Header block (title, one-line description, demo screenshot/GIF if available, badges, Routing Bar).
2. Highlights — bullet list where each item states a specific capability, supported input/output, or concrete constraint.
3. Quick Start (End Users) — each installation method the evidence supports (package manager, binary release, one-liner, from source), with its verified command, plus one verified first-use command session.
4. Usage — copy-pasteable command recipes for the main tasks; document shell completions only if the repo ships completion files; document integrations with other tools only with repo evidence.
5. Troubleshooting — common failure symptoms and verified fixes, only if evidence exists (known issues, FAQ, error messages in code or docs).
6. Build from Source / Development (installable only) — prerequisites, `git clone`, dependency installation, local build, running tests.
7. Project Goals / Alternatives — only if evidenced (e.g., a goals document or an alternatives comparison page).
8. Maintainers — only if the repository lists maintainers.
9. Security — only if `SECURITY.md` exists; link to it, do not summarize policy beyond the file.
10. Documentation / manual link, Configuration, Contributing, License, Community & support — evidence-gated.

**Definition:** "Examples" means copy-pasteable command recipes grounded in real entry points and scripts.

Anti-patterns:

- **MUST NOT** include API or interface listings (that is the Library guide).
- **MUST NOT** add an architecture diagram for a single-binary tool without multi-component evidence.
- **MUST NOT** invent shell completions, integrations, maintainers, or security policies the repo does not evidence.

## Library / SDK / API

Focus: package installation, public interfaces, code examples, version compatibility.

Section set (in order):

1. Header block.
2. Highlights — bullet list where each item states a specific capability, supported input/output, or concrete constraint.
3. Installation — registry install per supported ecosystem (npm, pip, cargo, …) with verified commands; include ONLY when the package is consumable from a registry, release, or source build evidenced in the repo; otherwise link to install documentation or omit. A manifest `version` field alone does not justify a registry install section.
4. Quick Start — minimal working code example using the real public interface, adapted from tests or existing documentation — never invented APIs.
5. Usage — one snippet per major public interface; parameter tables where useful.
6. Version compatibility — supported language/runtime versions from manifests or the CI matrix (e.g., minimum supported Rust version, Python versions).
7. Build from Source / Development — include ONLY when the repo expects source builds (build scripts, tests); otherwise link to contributing documentation or omit.
8. Getting Help / Support — support-channel guidance (chat, forum, Stack Overflow, Discourse) only when channels are linked from the repo.
9. Documentation / API reference link, Configuration, Contributing, License, Community & support — evidence-gated.

**Definition:** "Examples" means minimal code snippets per public interface, adapted from tests or existing documentation — never invented APIs.

Anti-patterns:

- **MUST NOT** list private or internal APIs.
- **MUST NOT** promise version compatibility beyond what manifests or the CI matrix show.
- **MUST NOT** force a Build from Source or Installation section on a library whose README defers to documentation (top library READMEs commonly defer both).

## Service / Backend

Focus: what the service does (prose), environment variables, deployment; per-package navigation for monorepos.

Section set (in order):

1. Header block.
2. Highlights / Key Capabilities — what the service does and for whom.
3. About — plain-language description of what the service does and its core value.
4. Quick Start — fastest path to a running instance (install script, `docker run`, compose, dev server) with verified commands.
5. Configuration — an environment-variable table in the column set owned by `readme-structure.md` → "Configuration table format", derived strictly from `.env.example` or config schemas; omit when no config evidence exists.
6. Deployment — the verified deployment path (Dockerfile, compose, manifests, CI deploy steps), only if evidenced.
7. Project Status — maintenance status (actively maintained, deprecated, end-of-life, maintenance mode) when evidenced by the repository.
8. Monorepo only: per-package table or list with links and one-line descriptions — applies to any archetype when `monorepo: true`, not only services.
9. Build from Source / Development — running tests locally.
10. Resources / documentation links, Getting Help / Support, Contributing, License, Community & support — evidence-gated.

**Definition:** "Examples" means real run and deploy commands, plus a configuration table derived strictly from config evidence.

Anti-patterns:

- **MUST NOT** force a Mermaid architecture diagram; top service READMEs describe architecture in prose or link to docs.
- **MUST** use only `flowchart` or `sequenceDiagram` blocks once a diagram is requested (request rule owner: `readme-structure.md` → "Section gating rules").
- **MUST NOT** invent components or flows in a diagram.
- **MUST NOT** present a monorepo as a single package — structure and navigation **MUST** reflect the workspace layout.
- **MUST NOT** present environment variables the repo does not configure.

## Action / Integration / Plugin

Focus: the invocation snippet, then inputs and outputs.

Section set (in order):

1. Header block.
2. What it does — one to three sentences, with the repository's own usage image when one exists.
3. Usage — the smallest copy-pasteable invocation block for the host platform.
4. Examples — per-scenario invocation blocks, only when the repository documents scenarios.
5. Inputs — an action-input table in the column set owned by `readme-structure.md` → "Configuration table format", taken from the action or plugin manifest.
6. Outputs — an output table in the column set owned by `readme-structure.md` → "Configuration table format", only when the manifest declares outputs.
7. Customizing — advanced inputs and environment toggles, only when the manifest exposes them.
8. Troubleshooting — known failures with verified fixes, only when documented.
9. Documentation / reference link, Contributing, License, Security, Community & support — evidence-gated.

**Definition:** "Examples" means invocation blocks copied from the repository's own workflows or docs, never invented.

Anti-patterns:

- **MUST NOT** document an input, output, or default the manifest does not declare.
- **MUST NOT** add a package-manager installation section unless the repository also publishes a package.
- **MUST NOT** restate the host platform's own documentation as if it were this repository's content.

## Knowledge Base / Awesome List / Course

Focus: Table of Contents, navigation, selection criteria, usage instructions.

Section set (in order):

1. Header block.
2. Highlights — why this collection matters and for whom.
3. Table of Contents — compact, near the top, with anchor links (recommended for long lists; note GitHub auto-generates a page TOC).
4. Entry sections — grouped lists where each entry carries a one-line description; include a `[Source Code]` link and `LICENSE` / stack tags when evidenced by the entry.
5. Scope / Selection Criteria — how items were chosen, what is in scope, and what is out of scope (out-of-scope material may live on a separate page per `section-split.md`).
6. How to Use — how to navigate and consume the collection.
7. How to Contribute — how to add entries (only if contributions are accepted); document CI checks (e.g., dead-link or unmaintained-project checks) only if evidenced by workflows.
8. License, Community & support — evidence-gated.

**Definition:** "Examples" means one fully described sample entry that shows the expected entry format.

Anti-patterns:

- **MUST NOT** include install or build sections (this is a no-build archetype).
- **MUST NOT** list entries without a one-line description.
- **MUST NOT** assign licenses or tech stacks to entries the repo does not label.

## Templates / Dotfiles / Configs / Prompts

Focus: file structure, direct copy/template integration.

Section set (in order):

1. Header block.
2. Highlights — why this template set is worth copying.
3. Repository structure — a file tree built from the actual files, with a one-line purpose per entry.
4. Requirements — tools or runtimes the copied files assume, if any.
5. How to Use / Integration — exact file paths to copy, "Use this template" button usage, or import/reference instructions; include a risk warning when files overwrite user configuration (evidenced by bootstrap or setup scripts).
6. Customization — which values or files the user is expected to change.
7. Attribution / Thanks — only if evidenced by a credits or thanks section.
8. License, Community & support — evidence-gated.

**Definition:** "Examples" means exact copy commands or path references grounded in the real file tree.

Anti-patterns:

- **MUST NOT** include compile, bundle, or package-manager steps (this is a no-build archetype).
- **MUST** document the copy, symlink, or template step as the install path when the repository documents one.
- **MUST NOT** show a file tree containing files that do not exist in the repository.
- **MUST NOT** omit a risk warning when the repository's own setup scripts overwrite user files.
