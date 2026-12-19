# Staging Integrity

- Before deleting `<install_root>/<name>/` or `<found root>/<name>.replaced/`, **MUST** obtain explicit user confirmation identifying the deletion.

1. Run `scripts/digest.py <install_root>/<name>/ <staging_root>/<name>/` — the script hashes, in sorted relative-path order, each entry's POSIX-style relative path and its per-file SHA-256 hex digest of a type-tagged representation (regular file or symlink) for each tree and compares the two.
2. Exit code 0 means the trees match, 1 means a mismatch with the differing paths printed, and 2 means a filesystem or usage error. Exit code 2 is not a match: **MUST NOT** delete `<install_root>/<name>/`; report the error and stop.
3. On a match:
   - Before any deletion, **MUST** verify that every justified optional directory exists in `<staging_root>/<name>/`; the digest comparison does not detect missing empty directories.
   - **Uninstalled (default):**
     - Delete `<install_root>/<name>/`.
     - Verify `<install_root>/<name>/` no longer exists.
     - Verify `<staging_root>/<name>/SKILL.md` does exist.
   - **Keep installed:**
     - Leave `<install_root>/<name>/` in place.
     - Verify `<staging_root>/<name>/SKILL.md` does exist.
     - The staged copy is the frozen tested snapshot; the installed copy is the user's live copy.
4. On a mismatch, the copy was lossy or the tree changed after Phase 4 Step 6:
   - **MUST NOT** delete `<install_root>/<name>/`.
   - Report the mismatch to the user.
   - Fix the cause.
   - Re-verify.
5. If the existing-skill decision was "replace":
   - Delete `<found root>/<name>.replaced/`.
   - Verify it no longer exists.
