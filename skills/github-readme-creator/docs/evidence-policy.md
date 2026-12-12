# Evidence Policy

## What counts as evidence

Every claim in a generated README must be traceable to a file in the repository or to explicit user confirmation. Acceptable sources:

- Code files and their public API surface.
- Manifests (`package.json`, `Cargo.toml`, `go.mod`, `pyproject.toml`, …) and their entry points, scripts, and dependencies.
- Scripts and tests — commands shown in the README must correspond to real scripts or test files.
- CI workflows (`.github/workflows/`) — justify CI-related badges.
- Config files and schemas — justify configuration sections.
- Community-health files (`LICENSE`, `CONTRIBUTING`, `SECURITY`, `CHANGELOG`) — justify license, contributing, and security sections.
- Repository metadata (owner, repo name, description) when a trustworthy source provides it.

## What never counts as evidence

Never invent:

- Commands, APIs, or links that do not exist in the repo.
- Badges for features the repo lacks (e.g., a coverage badge without test config).
- Performance claims, compatibility promises, or release data.
- Community locations (Discord, Discourse, Twitter) unless linked from the repo.
- License terms beyond what `LICENSE` states.
- Architecture components or data flows not visible in the code.
- Broken image links, fake image paths, or references to visual assets that do not exist in `assets/`, `docs/`, `images/`, or `.github/`.

## Badges and visual header

A badge is evidence only when its slug matches a real repo feature:

- GitHub Actions badge → `.github/workflows/` must exist.
- Coverage badge → test configuration must exist.
- Version badge → a manifest with a version field must exist.
- License badge → `LICENSE` must exist.

If a badge cannot be verified from repository evidence, omit it. Maximum 3–5 badges in the header.

## Public surface findings

Cover the README, the repository metadata, and the community-health files the README links to. An audit never authorizes a file change on its own.