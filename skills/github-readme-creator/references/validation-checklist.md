# Validation Checklist

**MUST** run these checks before handing a generated README to the user. Each item **MUST** pass before the draft is presented:

### Required sections (adaptive)
- [ ] Title (H1) present.
- [ ] One-line description present.
- [ ] Installable repo: Quick Start / Installation / Build from Source present (shortest verified path from install to a useful result).
- [ ] No-build repo: How to Use / Integration section present instead of build/package steps.
- [ ] Any section the repository does not support is omitted.
- [ ] Section order reflects the README purpose confirmed in Phase 1 (see `readme-structure.md` → "Purpose emphasis").
- [ ] Section set and emphasis match the detected archetype (see `archetypes.md`).
- [ ] If the archetype includes a component inventory, it appears in exactly one section (see `readme-structure.md` → "Section overlap").

### No invented claims
- [ ] Every code block maps to a real file or script in the repo.
- [ ] No invented APIs, commands, or links.
- [ ] No performance claims, compatibility promises, or release data.

### Badges
- [ ] Every badge is evidence-gated (CI, version, license, coverage — see `evidence-policy.md`) or user-confirmed vanity tier (stars, downloads, Star History).
- [ ] No badges for features the repo lacks; no static badges asserting unverified state.
- [ ] No more than 5 badges.

### Links
- [ ] All internal links resolve to real files in the repo (links to planned section-split pages are the expected exception until Phase 5 Step 3).
- [ ] No broken or placeholder links.
- [ ] No broken image links — every image path resolves to an existing file in `assets/`, `docs/`, `images/`, or `.github/`.

### Mermaid diagrams
- [ ] Mermaid diagram syntax is valid (`flowchart` or `sequenceDiagram` blocks only).

### Configuration table
- [ ] Configuration table (if present) follows `Variable | Required | Default | Description` format.

### Placeholders
- [ ] No `TODO`, `PLACEHOLDER`, `Lorem ipsum`, or unsubstituted template variables — outside deliberate `<!-- TODO -->` markers, which are permitted (Tier 3 skeletons) and listed in the handover summary.

### Tone and length
- [ ] README reads well and is scannable — a landing page, not a documentation dump.
- [ ] Tone appropriate for open-source maintainers.
- [ ] Short — carries the reader from "what is this" to "first successful use or integration" quickly.

## Handover summary

**MUST** match the structured summary shape defined in `SKILL.md` Phase 5 Step 1 exactly:

- [ ] Every item listed in `SKILL.md` Phase 5 Step 1 is present (Audit Only omits the items `SKILL.md` Phase 5 Step 1 excludes).
- [ ] The **Optional Visual Asset Offer** item is present in every draft-mode summary — repeating the offer presented in Phase 3 Step 1 (no visual assets found, per the Phase 3 Step 1 record) or an explicit "not applicable" (visual assets exist).

## Audit report (Audit Only mode)

Instead of a draft, output a gap analysis containing:

- **Sections missing or outdated** — measured against the repo's archetype and evidence.
- **Claims contradicted by evidence** — each with the file that contradicts it.
- **Broken links and images** — each with what was checked.
- **Structural issues** — length, missing TOC, weak header, wrong start path for the consumption mechanism.
- **Prioritized recommendations** — what to fix first and why.

Audit Only **MUST NOT** draft or write any file; Phases 3–4 do not apply.