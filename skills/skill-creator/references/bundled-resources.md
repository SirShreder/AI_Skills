# Bundled Resources

This skill expects the following internal layout:

```
    skill-creator/
    ├── SKILL.md
    ├── evals/
    │   └── evals.json
    ├── references/
    │   ├── scaffold-failure.md
    │   ├── staging-integrity.md
    │   ├── bundled-resources.md
    │   ├── eval-execution.md
    │   ├── name-collision.md
    │   ├── file-reference-paths.md
    │   └── copy-failure.md
    ├── assets/
    │   ├── SKILL.md.tmpl
    │   └── evals.json.tmpl
    └── scripts/
        ├── scaffold.py
        ├── validate.py
        ├── run_evals.py
        └── digest.py
```

- `assets/SKILL.md.tmpl` — frontmatter and body skeleton consumed by the scaffold script.
- `assets/evals.json.tmpl` — empty eval manifest schema. Read by the AI in Phase 1 (drafting) and Phase 2 (writing). Assertion types and fields are defined by the group D checks of `scripts/validate.py`. Not read by `scaffold.py`.
- `scripts/scaffold.py` — creates the skill structure from `SKILL.md.tmpl`.
- `scripts/validate.py` — the single static validator.
- `scripts/run_evals.py` — scores recorded trigger and fidelity runs and computes the metrics.
- `scripts/digest.py` — computes and compares deterministic tree digests for Phase 5 staging integrity.
- `references/scaffold-failure.md` — detailed failure routing for `scripts/scaffold.py`.
- `references/staging-integrity.md` — digest comparison and post-copy cleanup procedure.
- `references/bundled-resources.md` — this internal layout and resource inventory.
- `references/eval-execution.md` — model-call orchestration, run recording, and scoring procedure for Phase 4 Step 2.
- `references/name-collision.md` — root collision choices and replace/refine safeguards.
- `references/file-reference-paths.md` — path forms for eval assertions.
- `references/copy-failure.md` — delivery copy failure recovery.
