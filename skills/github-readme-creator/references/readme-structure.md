# README Structure Reference

## Header block

Every README opens with a header block:

1. **Visual assets** — check `assets/`, `docs/`, `images/`, and `.github/` for a logo, banner, or demo screenshot/GIF (`.png`, `.svg`, `.gif`, `.webp`); when one exists, place it above the title. If none exists, **MUST NOT** insert broken image links or fake paths, and **MUST** use a clean typographic header instead.
2. **Title** — the repository/project name, as an H1 (`#`).
3. **One-line description** — what the project does, in a single sentence; it sits directly under the H1.
4. **Badges** — optional, evidence-gated (CI, license, version, coverage) or user-confirmed vanity tier (stars, downloads, Star History), within the cap owned by `evidence-policy.md` → "Badges and visual header".
5. **Routing Bar** — a single horizontal navigation line placed after the badges when the repository has a documentation site or four or more sections (e.g., `Quick Start · Documentation · Build from Source · Contributing`).

## Section order (adaptive)

**MUST** keep this order near the beginning when the sections apply:

1. Highlights — short, scannable value propositions.
   - **MUST NOT** present Highlights as a component inventory.
2. (optional) How it works — prose, a linked architecture image, or a plain-text component tree.
3. (optional) Usage Example — a short, verified example.
4. Quick Install — the shortest verified install command.
5. Quick Start — the shortest verified path from installation to a useful result.
6. Usage — deeper examples and options.
7. Troubleshooting — common failure symptoms and verified fixes (only when evidence exists).
8. Configuration — environment variables, config files, schemas.
9. Deployment — verified deploy path (only when evidenced).
10. Project Status — maintenance status (only when evidenced, e.g. deprecation or end-of-life notice).
11. Contributing — how to contribute (links to CONTRIBUTING.md if present).
12. License — license identifier and link.
13. Community & support — links to issues, discussions, Discord, etc.; support-channel guidance only when channels are linked from the repo.

**Definition:** the per-archetype guides in `archetypes.md` refine this order; where they differ, the archetype guide wins.

### Purpose emphasis

The README purpose confirmed in Phase 1 tunes emphasis within the adaptive order above. **MUST** apply exactly one:

- **Onboard New Users (default):** Quick Start directly after the intro and Highlights; prerequisites explicit; jargon minimized; Features kept brief.
- **Reference for Experienced Users:** Configuration and usage recipes elevated to sit right after a short Quick Start; explanatory prose trimmed.
- **Attract / Evaluate Visitors:** Highlights, demo/visual, and Features & Use Cases emphasized immediately after the header; Quick Start kept short but present.

## Section overlap

- **MUST** keep exactly one section that lists the repository's components with a description per component.
- **MUST NOT** add another section whose body lists the same components again in a different format (for example, a components table plus a file tree of the same components).
- **MUST** fold an extra inventory listing, including one carried over from an existing `README.md`, into the archetype's designated inventory section.
- **MUST** keep the inventory in one format within that section.
- Definition: component inventory — a listing of the repository's top-level components (skills, packages, modules, templates, entries) with a description per component.
- *Why:* two views of the same inventory lengthen the README without adding information and read as duplication; carried-over sections are the most common source of the second view.

## Section gating rules

- How it works, Installation, Build from Source, and Deployment are **conditional sections**: include them only when repository evidence supports them; never force a section the repo does not support.
- Configuration is **conditional**: include it only when config files, environment variables, or a config schema exist.
- Contributing is **conditional**: include it only when `CONTRIBUTING.md` exists or the repository accepts contributions.
- Community & support is **conditional**: include it only when the repository links issues, discussions, or chat.
- A Mermaid diagram **MUST NOT** be added unless the user asks for one.
- The hub shape test and its minimum contents are owned by `archetypes.md` → "Hub shape"; when it applies, the per-archetype section set stands down and omitted sections are reported under Not Included.
- The section budget (`archetypes.md` → "Section budget") **MUST** gate decomposition: over-budget material moves to `docs/` per `section-split.md`.
- Project Status and Troubleshooting are **recommended when evidenced**: a deprecation, end-of-life, or maintenance-mode notice in the repo, or known-issues/FAQ content, must be reflected in the README rather than omitted silently.

## Configuration table format

Configuration sections use a Markdown table whose columns come from the artifact being documented:

- environment variables: `Variable | Required | Default | Description`
- command options: `Option | Default | Description`
- action or plugin inputs: `Input | Required | Default | Description`
- declared outputs: `Output | Description`

Every row **MUST** come from `.env.example`, a config schema, a manifest, or real command help output.

## Archetype structure

**MUST** apply the confirmed archetype's structure guide in `archetypes.md` — per-archetype section set, order, example types, and anti-patterns.