# Archetype Structure Guides

**Definition:** This file is the single owner of the archetype → README structure mapping. `SKILL.md` step 3 owns classification; this file owns the section set, order, example types, and anti-patterns per archetype. `readme-structure.md` → "Section order (adaptive)" and "Purpose emphasis" apply within each archetype.

**MUST** apply the guide of the archetype confirmed in `SKILL.md` step 3. **MUST** combine it with the consumption mechanism (installable vs no-build, per `SKILL.md` step 4) and the purpose emphasis. **MUST** omit any section the repository does not support.

## End-User Tool / CLI / App

Focus: visual demo, installation methods, practical command recipes.

Section set (in order):

1. Header block (title, one-line description, demo screenshot/GIF if available, badges, Routing Bar).
2. Highlights.
3. Demo or Usage Example — a short verified command session.
4. Quick Install — each installation method the evidence supports (package manager, binary release, one-liner), with its verified command.
5. Quick Start (End Users) — first useful command sequence.
6. Usage — command recipes for the main tasks.
7. Build from Source / Development (installable only).
8. Configuration, Contributing, License, Community & support — evidence-gated.

**Definition:** "Examples" means copy-pasteable command recipes grounded in real entry points and scripts.

Anti-patterns:

- **MUST NOT** include API or interface listings (that is the Library guide).
- **MUST NOT** add an architecture diagram for a single-binary tool without multi-component evidence.

## Library / SDK / API

Focus: package installation, public interfaces, code examples, version compatibility.

Section set (in order):

1. Header block.
2. Highlights.
3. Installation — registry install per supported ecosystem (npm, pip, cargo, …) with verified commands.
4. Quick Start — minimal working code example using the real public interface.
5. Usage — one snippet per major public interface; parameter tables where useful.
6. Version compatibility — supported language/runtime versions, from manifests or the CI matrix.
7. Build from Source / Development.
8. Configuration, Contributing, License, Community & support — evidence-gated.

**Definition:** "Examples" means minimal code snippets per public interface, adapted from tests or existing documentation — never invented APIs.

Anti-patterns:

- **MUST NOT** list private or internal APIs.
- **MUST NOT** promise version compatibility beyond what manifests or the CI matrix show.

## Service / Backend / Monorepo

Focus: system architecture (Mermaid), environment variables, deployment; per-package navigation for monorepos.

Section set (in order):

1. Header block.
2. Highlights.
3. Architecture — Mermaid `flowchart` or `sequenceDiagram` for multi-component systems.
4. Quick Start — fastest path to a running instance (docker run, compose, dev server).
5. Configuration — `Variable | Required | Default | Description` table from `.env.example` or schemas.
6. Deployment — the verified deployment path (Dockerfile, compose, manifests, CI deploy steps).
7. Monorepo only: per-package table or list with links and one-line descriptions.
8. Build from Source / Development — running tests locally.
9. Contributing, License, Community & support — evidence-gated.

**Definition:** "Examples" means real run and deploy commands, plus a configuration table derived strictly from config evidence.

Anti-patterns:

- **MUST NOT** invent architecture components or data flows not visible in the code.
- **MUST NOT** present a monorepo as a single package — structure and navigation **MUST** reflect the workspace layout.

## Knowledge Base / Awesome List / Course

Focus: Table of Contents, navigation, selection criteria, usage instructions.

Section set (in order):

1. Header block.
2. Highlights — why this collection matters and for whom.
3. Table of Contents — compact, near the top, with anchor links.
4. Entry sections — grouped lists where each entry carries a one-line description.
5. Selection criteria — how items were chosen or how to judge quality.
6. How to Use — how to navigate and consume the collection.
7. How to Contribute — how to add entries (only if contributions are accepted).
8. License, Community & support — evidence-gated.

**Definition:** "Examples" means one fully described sample entry that shows the expected entry format.

Anti-patterns:

- **MUST NOT** include install or build sections (this is a no-build archetype).
- **MUST NOT** list entries without a one-line description.

## Templates / Dotfiles / Configs / Prompts

Focus: file structure, direct copy/template integration.

Section set (in order):

1. Header block.
2. Highlights — why this template set is worth copying.
3. Repository structure — a file tree built from the actual files, with a one-line purpose per entry.
4. How to Use / Integration — exact file paths to copy, "Use this template" button usage, or import/reference instructions.
5. Customization — which values or files the user is expected to change.
6. Requirements — tools or runtimes the copied files assume, if any.
7. License, Community & support — evidence-gated.

**Definition:** "Examples" means exact copy commands or path references grounded in the real file tree.

Anti-patterns:

- **MUST NOT** include install, build, or package steps (this is a no-build archetype).
- **MUST NOT** show a file tree containing files that do not exist in the repository.
