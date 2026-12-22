# Validation Checklist

**MUST** run these checks before handing a generated README to the user. Each item **MUST** pass before the draft is presented:

### Required sections (adaptive)
- [ ] Title (H1) present.
- [ ] One-line description present.
- [ ] Installable repo: Quick Start / Installation / Build from Source present (shortest verified path from install to a useful result), unless the hub shape applies (`archetypes.md` → "Hub shape").
- [ ] No-build repo: How to Use / Integration section present instead of compile or package steps.
- [ ] Hub-shaped repo: the README stays within the hub line cap and keeps the minimum contents listed in `archetypes.md` → "Hub shape".
- [ ] No license file found: "No license file found" appears under Needs Confirmation, and the README states no license terms.
- [ ] Action or plugin repo: Inputs and Outputs tables use the column sets in `readme-structure.md` → "Configuration table format", both taken from the manifest.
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
- [ ] Badge count stays within the cap owned by `evidence-policy.md` → "Badges and visual header".

### Links
- [ ] All internal links resolve to real files in the repo (links to planned section-split pages are the expected exception until Phase 5 Step 3).
- [ ] No broken or placeholder links.
- [ ] No broken image links — every image path resolves to an existing file in `assets/`, `docs/`, `images/`, or `.github/`.

### Mermaid diagrams
- [ ] Any Mermaid diagram is valid (`flowchart` or `sequenceDiagram` blocks only).

### Configuration table
- [ ] Configuration table (if present) follows one of the formats in `readme-structure.md` → "Configuration table format".

### Placeholders
- [ ] No `TODO`, `PLACEHOLDER`, `Lorem ipsum`, or unsubstituted template variables — outside deliberate `<!-- TODO -->` markers, which are permitted (Tier 3 skeletons) and listed in the handover summary.

### Tone and length
- [ ] README reads well and is scannable — a landing page, not a documentation dump.
- [ ] Tone appropriate for open-source maintainers.
- [ ] Short — carries the reader from "what is this" to "first successful use or integration" quickly.

### Manual-only checks

The validator cannot verify these; **MUST** confirm each by reading the repository and the draft:

- [ ] Hub start path — the hub documentation link leads to a page that actually contains the start path (`archetypes.md` → "Hub shape"); the validator prints `[INFO] hub shape:` whenever this waiver applied.
- [ ] Registry publication — a version badge justified only by a manifest registry declaration is confirmed as published, or the badge is dropped (`evidence-policy.md` → "Badges and visual header").

The items above that are also manual-only: archetype match, purpose emphasis, tone, and the handover summary shape.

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