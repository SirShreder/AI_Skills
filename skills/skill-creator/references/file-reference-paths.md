# File Reference Paths

When an assertion uses `file_reference`, choose the value by location:

- **Inside the skill** (`SKILL.md`, `evals/evals.json`, `references/`, anything the skill ships): write the path **relative to the skill's own directory**, with no root prefix.
- **Outside the skill** (files the skill writes into the project tree): write the path **relative to the project root**, which is also the CWD the skill runs in.
- Write the form that is stable for the path's location, not the form that happens to pass today.
- **MUST NOT** rely on the resolver — `run_evals.py` tries the skill directory first, then CWD, so a wrong-form path can pass today.
- Rationale: the skill is created in `<install_root>` and delivered in `<staging_root>`, so a root-prefixed path is wrong in one of the two locations; project-root paths do not move.
