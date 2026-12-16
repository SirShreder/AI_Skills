# Evidence Policy

## What counts as evidence

Every claim in a generated README **MUST** be traceable to a file in the repository or to explicit user confirmation. Acceptable sources:

- Code files and their public API surface.
- Manifests (`package.json`, `Cargo.toml`, `go.mod`, `pyproject.toml`, …) and their entry points, scripts, and dependencies.
- Scripts and tests — commands shown in the README **MUST** correspond to real scripts or test files.
- CI workflows (`.github/workflows/`) — justify CI-related badges.
- Config files and schemas — justify configuration sections.
- Community-health files (`LICENSE`, `CONTRIBUTING`, `SECURITY`, `CHANGELOG`) — justify license, contributing, and security sections.
- Repository metadata (owner, repo name, description) when a trustworthy source provides it.

## What never counts as evidence

The agent **MUST NOT** invent:

- Commands, APIs, or links that do not exist in the repo.
- Badges for features the repo lacks (e.g., a coverage badge without test config).
- Performance claims, compatibility promises, or release data.
- Community locations (Discord, Discourse, Twitter) unless linked from the repo.
- License terms beyond what `LICENSE` states.
- Architecture components or data flows not visible in the code.
- Broken image links, fake image paths, or references to visual assets that do not exist in `assets/`, `docs/`, `images/`, or `.github/`.

## Badges and visual header

Badges come in two tiers:

**Evidence-gated (agent decides from repo evidence):**

- CI badge → `.github/workflows/` **MUST** exist. **SHOULD** prefer GitHub's native workflow badge over a shields.io intermediary (exception: no native badge URL is available).
- Version badge → the package **MUST** be published to a registry (npm, PyPI, crates.io, …) or carry git tags. A manifest `version` field alone does not justify a registry badge.
- License badge → `LICENSE` **MUST** exist.
- Coverage badge → a coverage service **MUST** be configured (e.g., `.codecov.yml` or a coverage upload step in the CI workflow).

**Vanity tier (user confirmation required; auto-inclusion prohibited):**

- Stars, downloads, and Star History charts show traction, not repo features; a near-zero count reads worse than none. **MUST NOT** be auto-included. **MUST** be offered only when the user asked for or confirmed them. **MUST** warn the user when traction is visibly low.
- Star History chart: embed the static image `https://api.star-history.com/svg?repos=OWNER/REPO&type=Date` (optionally in a `<picture>` block for light/dark themes). This is an allowed template URL: the agent never fetches it — GitHub's image proxy renders it client-side, so no network access is needed to write the snippet. The `<iframe>` variant **MUST NOT** be used (GitHub Flavored Markdown does not render iframes).
- **MUST NOT** use static shields.io badges that assert a state no service verifies (e.g., a static "tests passing" badge with no CI behind it).

If a badge cannot be verified from repository evidence or user confirmation, the agent **MUST** omit it. The header **MUST NOT** exceed 5 badges.

## Audit scope

An Audit Only review covers the README, the repository metadata available locally, and the community-health files the README links to. An audit never authorizes a file change on its own.