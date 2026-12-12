# Validation Checklist

Run these checks before handing a generated README to the user:

### Required sections
- [ ] Title (H1) present.
- [ ] One-line description present.
- [ ] Quick Start section present — shortest verified path from install to a useful result.
- [ ] Installation section present.
- [ ] Usage section present.

### No invented claims
- [ ] Every code block maps to a real file or script in the repo.
- [ ] No invented APIs, commands, or links.
- [ ] No performance claims, compatibility promises, or release data.

### Badges
- [ ] Every badge references an actual repo feature (CI badge requires `.github/workflows/`).
- [ ] No badges for features the repo lacks.

### Links
- [ ] All internal links resolve to real files in the repo.
- [ ] No broken or placeholder links.
- [ ] No broken image links — every image path resolves to an existing file in `assets/`, `docs/`, `images/`, or `.github/`.

### Mermaid diagrams
- [ ] Mermaid diagram syntax is valid (`flowchart` or `sequenceDiagram` blocks only).

### Configuration table
- [ ] Configuration table (if present) follows `Variable | Required | Default | Description` format.

### Placeholders
- [ ] No `TODO`, `PLACEHOLDER`, `Lorem ipsum`, or unsubstituted template variables.

### Tone and length
- [ ] README reads well and is scannable — a landing page, not a documentation dump.
- [ ] Tone appropriate for open-source maintainers.
- [ ] Short — carries the reader from "what is this" to "first successful use" quickly.

## Handover summary

After writing, report:

- **Files changed:** each path and purpose (or "None — draft shown in conversation only").
- **Mode & Archetype Used:** e.g., Create from Scratch / Targeted Update / Full Overwrite / Audit Only, plus detected archetype.
- **Sections Created / Updated:** list of sections added or modified.
- **Removed Outdated Sections:** sections removed (if Full Overwrite mode was used).
- **Verified:** facts, commands, paths, links, or badge sources checked.
- **Needs confirmation:** unverified public information or manual checks.
- **Manual `<!-- TODO -->` Items:** items requiring user input.
- **Not included:** sections, badges, images, or charts omitted because unverified or declined.
- **Optional Visual Asset Offer:** offer to generate `.github/assets/banner.svg` or image-generation prompts if no visual assets were found.