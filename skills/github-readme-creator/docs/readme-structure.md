# README Structure Reference

## Header block

Every README opens with a header block:

1. **Title** — the repository/project name, as an H1 (`#`).
2. **One-line description** — what the project does, in a single sentence.
3. **Visual assets** — check `assets/`, `docs/`, `images/`, and `.github/` for existing visuals (`.png`, `.svg`, `.gif`, `.webp`). If visual assets exist, include the logo, banner, or demo screenshot/GIF at the top. If no visual assets exist, do **not** insert broken image links or fake paths; use a clean typographic header instead.
4. **Badges** — optional, maximum 3–5, only for features the repo actually has (CI, license, version). See `evidence-policy.md`.
5. **Audience Routing Bar** — a single horizontal navigation line tailored to project roles (e.g., `Quick Start · Documentation · Build from Source · Contributing`).

## Section order (adaptive)

Keep this order near the beginning when the sections apply:

1. Highlights — short, scannable value proposition.
2. (optional) Architecture — Mermaid diagram (`flowchart` or `sequenceDiagram`) for multi-component services, APIs, or pipelines.
3. (optional) Usage Example — a short, verified example.
4. Quick Install — the shortest verified install command.
5. Quick Start — the shortest verified path from installation to a useful result.
6. Usage — deeper examples and options.
7. Configuration — environment variables, config files, schemas.
8. Contributing — how to contribute (links to CONTRIBUTING.md if present).
9. License — license identifier and link.
10. Community & support — links to issues, discussions, Discord, etc.

## Start and integration scenarios (consumption-aware)

Tailor start/integration sections to the repository's actual consumption mechanism:

- **Installable software / libraries / services:** split into **Quick Start (End Users)** (package manager installs, `docker run`, GitHub Releases + 1–2 working examples) and **Build from Source / Development** (prerequisites, `git clone`, dependency installation, local build, running tests).
- **No-build repositories** (templates, configs, scripts, prompts): omit build/package steps completely. Create a **How to Use / Integration** section explaining exact file paths to copy, GitHub "Use this template" button usage, or how to reference/import the files directly.

Omit any section the repository does not support. Do not add sections just to fill space.

## Volume decomposition

- If README exceeds ~250–300 lines, generate a compact Table of Contents near the top and add `⬆ Back to top` anchor links at the end of major sections.
- Move exhaustive API references, long CLI flag lists, or large tables into `docs/` and link to them from README with a brief summary.
- Keep `License`, `Contributing`, and `Security` sections brief (1–2 sentences) linking directly to `LICENSE`, `CONTRIBUTING.md`, and `SECURITY.md` if present.

## Configuration table format

Configuration sections use a Markdown table with columns `Variable | Required | Default | Description`, derived strictly from `.env.example` or config schemas.

## Adaptive template

Use `templates/README.md.tmpl` as the shape guide. Substitute placeholders with repository evidence. If a section grows too large, move it to its own page under `docs/` per `section-split.md`, leaving a summary behind.

## Ecosystem specifics

- **Library**: emphasize installation, quick start, and API usage examples.
- **CLI**: emphasize installation, command reference, and common flags.
- **Application**: emphasize quick start, configuration, and screenshots/demo.
- **Service**: emphasize deployment, configuration, and health checks.
- **Monorepo**: emphasize structure, per-package navigation, and how to contribute.