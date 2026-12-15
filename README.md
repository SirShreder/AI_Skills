<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset=".github/assets/banner-light.svg">
  <img src=".github/assets/banner-dark.svg" alt="AI_Skills — Ready-to-Use Agent Skills">
</picture>

# AI_Skills

A collection of ready-to-use agent skills in the open SKILL.md format — copy a skill folder into your workspace and your coding agent loads it on demand when your request matches.

> [!NOTE]
> New to skills? A **skill** is a contextual playbook — a folder with a `SKILL.md` (plus optional helpers) that your agent loads on demand: the frontmatter states when the skill should trigger, and the body is the procedure the agent follows.

<p align="center">
  <a href="#-whats-inside">What's inside</a> · <a href="#-why-trust-these">Why trust these</a> · <a href="#-how-to-use">How to use</a> · <a href="#-getting-help">Getting Help</a>
</p>

## ✨ Highlights

- **Plug-and-play.** Each skill is a folder with a `SKILL.md`; agents that load the SKILL.md format read its frontmatter and activate the skill automatically when a request matches.
- **Validated structure.** Every skill ships a behavioral test manifest (`evals/`), and skills that generate files also ship static validation scripts, so the workflow is enforced, not just described.
- **Zero dependencies.** Helper scripts are Python 3 standard library only; nothing to install beyond Python itself.
- **Windows-first.** Hook scripts and workflows are written for Windows (`.ps1`), and PowerShell 5.1+ is built into Windows.
- **For agent users and skill authors.** Copy a ready-made workflow, or use the collection as a validated pattern for authoring your own skills — no prior experience with the SKILL.md format is required.

## 🛠️ What's inside

| Skill | What it does |
|-------|--------------|
| `skill-creator` | Creates new agent skills through a guided five-phase loop — interview, scaffold, static validation, behavioral testing, exit |
| `hook-creator` | Creates Cline hooks as executable scripts (`.ps1` on Windows, extensionless with shebang on Linux/macOS) that respond to lifecycle events such as `PreToolUse` |
| `code-quality-review` | Reviews code for bugs, quality issues, and best practices — diffs before commit, modules, pull requests, and self-checks of newly written code |
| `github-readme-creator` | Writes `README.md` files for public GitHub repositories using only evidence found in the repository |

Each skill follows the [Agent Skills open standard (SKILL.md format)](https://agentskills.io) — a directory with a `SKILL.md` at its root and optional supporting folders.

## ⚙️ Requirements

- **Python 3.x** — for the bundled helper scripts (standard library only, nothing to install)
- **PowerShell 5.1+** — for Windows hook scripts (built into Windows)

## 🛡️ Why trust these

Every skill in this collection meets a common quality bar:

- **Validation scripts** — skills that generate files (`skill-creator`, `hook-creator`, `github-readme-creator`) ship deterministic Python checkers that catch format errors and invented claims before output reaches you.
- **Evidence-gated behavior** — the skills are instructed not to invent commands, APIs, or links; claims must trace back to files they can read.

### What's in `evals/`

Every skill ships an `evals/evals.json` manifest — the record of how the skill was behaviorally tested, and executable documentation of when it should fire:

- `should_trigger` — example requests that must activate the skill.
- `should_not_trigger` — near-miss requests that must stay silent.
- `evals` — single-turn output prompts, each with assertions (must-contain / must-not-contain phrases) the reply is scored against.

The folder is inert at run time: your agent loads `SKILL.md`, never the manifest, so it costs nothing to install. It matters when you modify a skill — after an edit, re-check it with `skill-creator`'s bundled `scripts/validate.py` (static structure) and `scripts/run_evals.py` (scores recorded runs against these assertions) so you know you didn't break what was tested.

## 📖 How to use

1. **Pick a skill** from the table above that matches what you want to do.
2. **Fetch that skill's folder from this repository and copy it into your agent's skills directory.** Swap `skill-creator` for the skill you picked:

    **Windows (PowerShell)**

    ```powershell
    git clone --depth 1 --filter=blob:none --sparse https://github.com/SirShreder/AI_Skills.git
    cd AI_Skills
    git sparse-checkout set skills/skill-creator
    cp -Recurse skills/skill-creator C:\path\to\your\workspace\.agents\skills\skill-creator
    ```

    **Linux / macOS (bash)**

    ```bash
    git clone --depth 1 --filter=blob:none --sparse https://github.com/SirShreder/AI_Skills.git
    cd AI_Skills
    git sparse-checkout set skills/skill-creator
    cp -r skills/skill-creator /path/to/your/workspace/.agents/skills/
    ```

    The sparse clone downloads only the chosen skill folder, not the whole repository. Alternatively, if you already have a full clone of this repository, just run the `cp` line from the repository root.

    Replace the destination with your actual workspace path. Keep `SKILL.md` at the skill folder root. The install root is a convention, not a fixed path: `.agents/skills/` matches this repository's layout, and other agents use their own skills directories (for example, `.cline/skills/` is Cline's default) — any location your agent discovers skills from works.

3. **Ask your agent for something that matches the skill.** For example: *"Create a skill that formats my commit messages."* The `skill-creator` skill activates and walks you through the process.

> [!IMPORTANT]
> Results depend on your agent and model. A skill is a procedure the agent follows — a stronger model executes it more faithfully (fewer skipped steps, fewer invented details), while the same skill can underperform elsewhere. Always check the output with the skill's bundled validation scripts where they exist — and see your agent's documentation for how it discovers skills.

## 📚 Project Context

### Why This Exists

Agent users need a reliable way to create, share, and execute skills. This workspace builds skills in the open SKILL.md format, so a skill is written once and used in any agent that supports the format. Agent names appear only as tested environments — this project targets Cline on Windows, but the SKILL.md format itself is agent-agnostic.

### Problems It Solves

- **Agent lock-in:** Skills written for one agent's format do not transfer to other agents; [the open SKILL.md format](https://agentskills.io) removes the format barrier.
- **Lack of standardized skill generation:** No consistent framework for creating SKILL.md-format skills.

## 💬 Getting Help

Questions about installing or using a skill, or an idea for a new one?
Ask in [GitHub Discussions](https://github.com/SirShreder/AI_Skills/discussions).