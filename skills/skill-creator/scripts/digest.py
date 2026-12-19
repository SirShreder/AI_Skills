#!/usr/bin/env python3
"""Compute and compare deterministic digests of skill directory trees.

A tree digest is a SHA-256 hash over, in sorted relative-path order, each
entry's POSIX-style relative path and its per-entry SHA-256 hex digest of a
type-tagged representation (regular file or symlink). Two trees therefore
match only when they contain exactly the same entries with exactly the same
contents. Phase 5 staging integrity uses the two-tree comparison to prove a
staged copy matches before anything is deleted.

Usage:
    digest.py <tree>           Print the digest of one tree and exit 0.
    digest.py <tree> <tree>    Compare two trees: exit 0 on a match, exit 1
                               on a mismatch with the differing paths listed.

Exit codes:
    0  digest printed, or the two trees match
    1  the two trees differ (differences are listed)
    2  usage error or a filesystem error

Rules:
    * Regular files and symlinks hash different type-tagged representations,
      so a symlink cannot pass as a regular file with crafted contents.
    * Traversal is fail-closed: any directory scan, stat, link resolution or
      read failure raises to the caller instead of omitting the entry.
    * Empty directories contribute nothing; a tree with no files has the
      digest of the empty concatenation.

Requires Python 3.12 or newer (same floor as scaffold.py); written to run
unchanged on 3.14.
"""

import argparse
import hashlib
import os
import stat
import sys
from pathlib import Path

# Process exit codes. Kept as named constants because callers (agents)
# branch on them; see the module docstring for their meanings.
EXIT_OK = 0  # digest printed, or trees match
EXIT_MISMATCH = 1  # the two trees differ
EXIT_ERROR = 2  # usage error or filesystem error

# Separates the path from the file bytes, and one entry from the next, so
# that ("ab", "c") and ("a", "bc") never hash the same.
SEPARATOR = b"\x00"

# Type tags for per-entry representations, so a regular file can never hash
# identically to a symlink with crafted contents.
FILE_MARKER = b"F\x00"
SYMLINK_MARKER = b"L\x00"


def err(msg):
    """Write one error line to stderr.

    Args:
        msg: Message text without a prefix.

    Side effects:
        Writes "error: <msg>" to stderr; the prefix lets callers grep.
    """
    sys.stderr.write(f"error: {msg}\n")


def _raise(error):
    """Re-raise a traversal error so os.walk cannot suppress it."""
    raise error


def file_digests(root):
    """Map every file in a tree to a hash of its type-tagged contents.

    Args:
        root: Directory to walk. Must exist.

    Returns:
        A dict mapping each entry's POSIX-style relative path to a SHA-256
        hex digest of a type-tagged representation. Regular files and
        symlinks can never collide. Empty directories contribute nothing on
        their own.

    Raises:
        OSError: If the walk, any stat, link resolution or read fails, or an
            entry has an unsupported type.
    """
    digests = {}
    for dirpath, dirnames, filenames in os.walk(root, onerror=_raise):
        for name in sorted(dirnames + filenames):
            path = Path(dirpath) / name
            mode = path.lstat().st_mode  # raises OSError on failure
            if stat.S_ISLNK(mode):
                data = SYMLINK_MARKER + path.readlink().as_posix().encode("utf-8")
            elif stat.S_ISREG(mode):
                data = FILE_MARKER + path.read_bytes()
            elif stat.S_ISDIR(mode):
                continue
            else:
                raise OSError(f"unsupported entry type: {path}")
            digests[path.relative_to(root).as_posix()] = hashlib.sha256(data).hexdigest()
    return digests


def tree_digest(digests):
    """Combine per-file digests into one tree digest.

    Args:
        digests: A mapping from relative paths to hex digests, as returned
            by file_digests().

    Returns:
        The SHA-256 hex digest of, in sorted relative-path order, each path
        followed by its per-file digest, each separated by SEPARATOR.
    """
    combined = hashlib.sha256()
    for rel in sorted(digests):
        combined.update(rel.encode("utf-8"))
        combined.update(SEPARATOR)
        combined.update(digests[rel].encode("ascii"))
        combined.update(SEPARATOR)
    return combined.hexdigest()


def compare(digests_a, digests_b):
    """Describe the difference between two per-file digest maps.

    Args:
        digests_a: Per-file digests of the first tree.
        digests_b: Per-file digests of the second tree.

    Returns:
        Three sorted lists of relative paths: files only in the first tree,
        files only in the second tree, and files present in both with
        different digests.
    """
    only_a = sorted(set(digests_a) - set(digests_b))
    only_b = sorted(set(digests_b) - set(digests_a))
    changed = sorted(
        rel
        for rel in set(digests_a) & set(digests_b)
        if digests_a[rel] != digests_b[rel]
    )
    return only_a, only_b, changed


def build_parser():
    """Create the command-line parser.

    Returns:
        An argparse.ArgumentParser taking one tree (digest mode) or two
        trees (compare mode) as positional arguments.
    """
    p = argparse.ArgumentParser(description="Digest or compare skill directory trees.")
    p.add_argument("tree", help="directory to digest (first of two when comparing)")
    p.add_argument("compare_to", nargs="?", help="second directory to compare against")
    return p


def main(argv=None):
    """Run the digest or comparison workflow.

    Args:
        argv: Argument list for testing; defaults to sys.argv[1:].

    Returns:
        The process exit code (see the module docstring).

    Side effects:
        Prints a digest or a difference report to stdout and errors to
        stderr. Never writes anything.
    """
    args = build_parser().parse_args(argv)

    # A missing or non-directory argument is an error, not an empty tree:
    # walking a non-existent path yields nothing, which would silently
    # report every file as "only in" the other tree.
    roots = [Path(args.tree)] + ([Path(args.compare_to)] if args.compare_to else [])
    for root in roots:
        if not root.is_dir():
            err(f"not a directory: {root}")
            return EXIT_ERROR

    try:
        first = file_digests(roots[0])
        second = file_digests(roots[1]) if len(roots) > 1 else None
    except OSError as e:
        err(f"filesystem operation failed: {e}")
        return EXIT_ERROR

    if second is None:
        sys.stdout.write(tree_digest(first) + "\n")
        return EXIT_OK

    only_a, only_b, changed = compare(first, second)
    if not only_a and not only_b and not changed:
        return EXIT_OK
    out = sys.stdout
    out.write(f"mismatch: {args.tree} vs {args.compare_to}\n")
    for rel in only_a:
        out.write(f"only in {args.tree}: {rel}\n")
    for rel in only_b:
        out.write(f"only in {args.compare_to}: {rel}\n")
    for rel in changed:
        out.write(f"differs: {rel}\n")
    out.flush()
    return EXIT_MISMATCH


if __name__ == "__main__":
    sys.exit(main())
