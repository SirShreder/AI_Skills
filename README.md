# AI_Skills

Cline Skill and Hook Development Framework — a workspace for building portable Cline skills and hooks that run on Windows VS Code and Cline CLI, with Linux as an aspirational secondary target.

## Project purpose

Create AI skills and hooks for the Cline Agent, primarily targeting Windows VS Code, with a unified design so skills are portable across any Cline-supported environment — including Cline CLI, other IDEs on Windows, and Linux systems with native Cline Agent support.

## Target audience

Cline users and developers who create, share, and execute Cline skills and hooks across VS Code (Windows), Cline CLI, and Linux.

## Primary capabilities

| Skill | Purpose | Status |
|-------|---------|--------|
| `skill-creator` | Creates new Cline skills programmatically | Validated (14/14 checks) |
| `hook-creator` | Creates new Cline hooks programmatically | Validated (19/19 checks) |
| `github-readme-creator` | Generates README.md files for public open-source GitHub repositories | Validated (20/20 static checks) |

## Repository layout

```text
AI_Skills/
├── skills/              # Output folder: generated skills (staging, uninstalled)
├── hooks/               # Output folder: generated hooks
├── .agents/skills/      # Installed Cline skills (skill-creator, hook-creator, github-readme-creator)
├── .clinerules/         # Cline rules (memory-bank, rule-authoring, error-protocols, git-workflow, hooks)
├── memory-bank/         # Cline Memory Bank (project brief, product context, system patterns, tech context, active context, progress)
└── .gitignore
```

- `.agents/`, `.clinerules/`, and `memory-bank/` are gitignored and are not tracked in version control.
- `skills/` and `hooks/` are the delivery/staging folders for generated skills and hooks.
- Creator skills live in `.agents/skills/`; generated output goes to `skills/` and `hooks/`.

## Memory Bank

The workspace maintains a six-file Memory Bank that Cline rebuilds its context from each session:

| File | Purpose |
|------|---------|
| `memory-bank/projectbrief.md` | Scope, purpose, constraints, and tech stack policy (source of truth) |
| `memory-bank/productContext.md` | Rationale, problems solved, and how the framework should work |
| `memory-bank/systemPatterns.md` | Directory structure, naming formats, and critical implementation paths |
| `memory-bank/techContext.md` | Technologies, versions, dependencies, and tool usage patterns |
| `memory-bank/activeContext.md` | Current session focus, recent changes, and next steps |
| `memory-bank/progress.md` | Completion status, validation results, and known issues |

## Tech stack

- **Python 3.x** — cross-platform skill and hook code (standard library only; no external packages required initially)
- **PowerShell 5.1** — Windows-only hook automation (built into Windows; hooks only)

## Quick start

1. Open the workspace in VS Code with the Cline extension installed.
2. Read `memory-bank/projectbrief.md` to confirm scope before creating a skill or hook.
3. Use the `skill-creator` skill to create a new Cline skill, or `hook-creator` to create a new Cline hook.
4. Validate the new skill or hook, then deliver it to `skills/` or `hooks/`.
5. Update the Memory Bank after significant changes.

## Contributing

This is a personal AI_Skills workspace. There is no `CONTRIBUTING.md`, `SECURITY.md`, or `CHANGELOG.md` in the repository.

## License

No license file is present in this repository.

## Community & support

No community locations or support channels are declared in this repository.
