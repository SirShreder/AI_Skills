# README Structure Reference

## Header block

Every README opens with a header block:

1. **Title** — the repository/project name, as an H1 (`#`).
2. **One-line description** — what the project does, in a single sentence.
3. **Visual assets** — check `assets/`, `docs/`, `images/`, and `.github/` for existing visuals (`.png`, `.svg`, `.gif`, `.webp`). If visual assets exist, include the logo, banner, or demo screenshot/GIF at the top. If no visual assets exist, **MUST NOT** insert broken image links or fake paths. **MUST** use a clean typographic header instead.
4. **Badges** — optional, maximum 5, evidence-gated (CI, license, version, coverage) or user-confirmed vanity tier (stars, downloads, Star History). See `evidence-policy.md`.
5. **Routing Bar** — a single horizontal navigation line placed after the badges, before the first section (e.g., `Quick Start · Documentation · Build from Source · Contributing`).

## Section order (adaptive)

**MUST** keep this order near the beginning when the sections apply:

1. Highlights — short, scannable value propositions.
   - **MUST NOT** present Highlights as a component inventory.
2. (optional) Architecture — Mermaid diagram (`flowchart` or `sequenceDiagram`) for multi-component services, APIs, or pipelines.
3. (optional) Usage Example — a short, verified example.
4. Quick Install — the shortest verified install command.
5. Quick Start — the shortest verified path from installation to a useful result.
6. Usage — deeper examples and options.
7. Configuration — environment variables, config files, schemas.
8. Contributing — how to contribute (links to CONTRIBUTING.md if present).
9. License — license identifier and link.
10. Community & support — links to issues, discussions, Discord, etc.

**Definition:** the per-archetype guides in `archetypes.md` refine this order; where they differ, the archetype guide wins.

### Purpose emphasis

The README purpose confirmed in step 1 tunes emphasis within the adaptive order above. **MUST** apply exactly one:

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

## Configuration table format

Configuration sections use a Markdown table with columns `Variable | Required | Default | Description`, derived strictly from `.env.example` or config schemas.

## Adaptive template

Use `templates/README.md.tmpl` as the shape guide. Substitute placeholders with repository evidence.

## Archetype structure

**MUST** apply the confirmed archetype's structure guide in `archetypes.md` — per-archetype section set, order, example types, and anti-patterns.