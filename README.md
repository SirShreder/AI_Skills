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
  <a href="#-whats-inside">What's inside</a> · <a href="#-validation--testing">Validation & testing</a> · <a href="#-quick-start">Quick Start</a> · <a href="#-community--support">Community & Support</a>

</p>

## ✨ Highlights

- **Plug-and-play.** Each skill is a folder with a `SKILL.md`; agents that load the SKILL.md format read its frontmatter and activate the skill automatically when a request matches.
- **Zero dependencies.** Helper scripts are Python 3 standard library only; nothing to install beyond Python itself.
- **Cross-platform.** `hook-creator` writes a Windows `.ps1` hook or a Linux/macOS script with a shebang, chosen from the target environment.
- **For agent users and skill authors.** Copy a ready-made workflow, or use the collection as a validated pattern for authoring your own skills — no prior experience with the SKILL.md format is required.

## 🛠️ What's inside

| Skill | What it does |
|-------|--------------|
| `skill-creator` | Creates new agent skills through a guided five-phase loop — interview, scaffold, static validation, behavioral testing, exit |
| `hook-creator` | Creates Cline hooks as executable scripts (`.ps1` on Windows, extensionless with shebang on Linux/macOS) that respond to lifecycle events such as `PreToolUse` |
| `code-quality-review` | Reviews code for bugs, quality issues, and best practices — diffs before commit, modules, pull requests, and self-checks of newly written code |
| `github-readme-creator` | Writes or audits a repository's `README.md` from evidence in the repo, and shows the draft before writing it |

Each skill follows the [Agent Skills open standard (SKILL.md format)](https://agentskills.io) — a directory with a `SKILL.md` at its root and optional supporting folders — so one skill folder works in any agent that supports the format.

## ⚙️ Requirements

- **Python 3.x** — for the bundled helper scripts (standard library only, nothing to install)
- **PowerShell 5.1+** — to run the `.ps1` hooks `hook-creator` produces on Windows (built in, nothing to install)

## 🧪 Validation & testing

Each skill ships checks you can run against it, so the workflow is enforced rather than just described:

- **Output validation** — `skill-creator` and `github-readme-creator` check what they produce: frontmatter fields, body length, and local links for a skill; invented commands, unevidenced badges, broken links, and leftover template variables for a README.
- **Input validation** — `hook-creator` rejects an unknown hook type or action, or an unresolved template variable, before it writes anything.
- **Behavioral tests** — every skill ships an `evals/` manifest (`should_trigger`, `should_not_trigger`, assertion-scored prompts), and recorded runs are scored against it.
- **Evidence-gating** — `github-readme-creator` is instructed to write nothing it cannot trace to a file in the repository.

## 📖 Quick Start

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

    Replace the destination with your actual workspace path. Keep `SKILL.md` at the skill folder root. The install root is a convention, not a fixed path — put the skill folder wherever the agent you use looks for skills (see its documentation); any location it discovers skills from works.

3. **Ask your agent for something that matches the skill.** For example: *"Create a skill that formats my commit messages."* The `skill-creator` skill activates and walks you through the process.

> [!IMPORTANT]
> Results depend on your agent and model. A skill is a procedure the agent follows — a stronger model executes it more faithfully (fewer skipped steps, fewer invented details), while the same skill can underperform elsewhere. Always check the output with the skill's bundled validation scripts where they exist — and see your agent's documentation for how it discovers skills.

## 📄 License

GPL-3.0 — see [LICENSE](LICENSE).

## 💬 Community & Support

Questions about installing or using a skill, or an idea for a new one?
Ask in [GitHub Discussions](https://github.com/SirShreder/AI_Skills/discussions).
