# Copy Failure

If the copy fails — permissions, cross-filesystem, destination exists:

- **MUST NOT** abort silently.
- Tell the user the exact error and the current location of the skill.
- Offer to retry with a different staging root, or leave the skill in the install root and mark the session as "not delivered" in Step 4.
- If delivery is marked `not delivered`, **MUST** record the skill's actual location as `final_location` and report that staging was not completed.
- If the existing-skill decision was "replace" and the session is marked "not delivered", ask the user whether to restore the original skill by replacing the newly scaffolded `<install_root>/<name>/` with `<found root>/<name>.replaced/`; **MUST NOT** delete either copy without that confirmation.
- **MUST NOT** delete `<install_root>/<name>/` without confirmation.
