#!/usr/bin/env python3
"""Validate a generated README.md against repository evidence.

Read-only checker: never writes files, never uses the network. Exits
non-zero when any check fails so it can gate the "write after confirmation"
step in the github-readme-creator skill.

Checks:
  1. Required sections present, inferred from repo evidence:
     - title (first H1) and description (first paragraph under it) are
       always required;
     - install/usage-equivalent sections are required only when the repo
       actually supports them (manifest present -> install path; no-build
       repo -> How to Use / Integration path).
  2. No invented commands -- command tokens are checked against a whitelist
     of standard tools, tools installed by the README itself (e.g. the
     binary produced by `pip install mytool`), and real files in the repo;
     package names and arguments are never treated as commands.
  3. Badges match actual repo features: CI badge requires
     .github/workflows/, coverage badge requires a coverage config or a
     codecov/coveralls step in a GitHub Actions workflow, version badge
     requires a manifest version field or git tags. The maximum-5 check
     counts only badge-service images (shields.io, badgen.net, star-history,
     CI/coverage services); other inline images (banners, logos) do not
     count toward the badge budget. Semantic CI/coverage/version checks run
     on every badge image URL. Note: only the FIRST token of each command
     line is validated as a command; shell syntax later in a line (pipes,
     redirections, substitutions) is not validated.
  4. Internal Markdown links and image paths resolve to existing files.
  5. Mermaid fences use `flowchart` or `sequenceDiagram` only.
  6. Configuration tables use the `Variable | Required | Default |
     Description` header.
  7. No placeholder text (TODO, PLACEHOLDER, Lorem ipsum, unsubstituted
     template variables) outside deliberate HTML comments.
"""

import re
import sys
from pathlib import Path

BADGE_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)[^)]*\)")
LINK_RE = re.compile(r"!?\[([^\]]*)\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+[^)]*)?\s*\)")
FENCE_RE = re.compile(r"```([\w+-]*)[ \t]*\r?\n(.*?)```", re.S)
H1_RE = re.compile(r"^# +(\S.*)$", re.M)
HEADING_RE = re.compile(r"^(#{1,6}) +(.*)$", re.M)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
CONFIG_TABLE_RE = re.compile(
    r"^\|\s*Variable\s*\|\s*Required\s*\|\s*Default\s*\|\s*Description\s*\|",
    re.I | re.M,
)

# Executables that are standard tools, not repo files. Only these (plus
# real repo files) may lead a shell command in a code block.
KNOWN_COMMANDS = {
    "npm", "npx", "pnpm", "yarn", "bun", "node", "deno",
    "pip", "pip3", "python", "python3", "poetry", "uv", "conda", "pipx",
    "cargo", "rustc",
    "go",
    "git", "gh",
    "docker", "docker-compose", "podman", "kubectl", "helm",
    "make", "cmake", "ninja", "meson",
    "dotnet", "mvn", "gradle", "sbt",
    "gem", "bundle", "rake",
    "composer", "php", "phpunit",
    "swift", "swiftlint",
    "dotnet-script",
    "sh", "bash", "zsh", "fish", "pwsh", "powershell", "cmd",
    "sudo", "curl", "wget", "echo", "cd", "ls", "cat", "cp", "mv", "mkdir",
    "rm", "rmdir", "touch", "chmod", "source", "export", "set", "unset",
    "tar", "zip", "unzip", "grep", "find", "sed", "awk",
    # Python tooling
    "pytest", "tox", "nox", "hatch", "ruff", "mypy", "pylint", "flake8",
    "isort", "black",
    # JS tooling
    "eslint", "prettier", "tsc", "jest", "vitest", "mocha",
    # Build systems / JVM / native
    "bazel", "gcc", "g++", "clang", "javac", "java",
    # Package managers (system)
    "brew", "apt", "apt-get", "dnf", "yum", "pacman", "choco", "winget",
    "scoop",
    # Infrastructure / config management
    "terraform", "ansible", "ansible-playbook", "vagrant",
    # Mobile / other language toolchains
    "flutter", "mix", "lein", "stack", "cabal", "perl",
}

# Shell keywords that may legally lead a command line after line
# continuation or in multi-line blocks; not commands, never flagged.
SHELL_KEYWORDS = {
    "if", "then", "else", "elif", "fi", "for", "while", "until", "do",
    "done", "case", "esac", "function", "time", "in", "[", "[[", "{", "}",
}

SHELL_LANGS = {"sh", "bash", "shell", "console", "powershell", "pwsh", "bat", "cmd", "zsh", "fish"}

INSTALL_HEADING = re.compile(
    r"\b(installation?|quick install|installing|build from source|"
    r"getting started|quick start|how to use|integration|setup)\b", re.I)
USAGE_HEADING = re.compile(
    r"\b(usage|quick start|getting started|how to use|integration|"
    r"examples?|using .*)\b", re.I)
CONFIG_HEADING = re.compile(r"\b(configuration|environment variables?|config)\b", re.I)

MANIFESTS = ("package.json", "pyproject.toml", "setup.py", "Cargo.toml",
             "go.mod", "Makefile", "pom.xml", "build.gradle", "Gemfile",
             "composer.json", "*.csproj")
COVERAGE_CONFIGS = (".codecov.yml", ".codecov.yaml", "codecov.yml",
                    ".coveralls.yml")
VERSION_MANIFESTS = ("package.json", "pyproject.toml", "Cargo.toml",
                     "setup.cfg", "composer.json", "Gemfile")


class Failure(Exception):
    pass


def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except OSError as e:
        raise Failure(f"cannot read {path}: {e}")


def strip_fences(text):
    return FENCE_RE.sub(lambda m: "```" + (m.group(1) or "") + "```", text)


def headings(text):
    return [(len(m.group(1)), m.group(2).strip()) for m in HEADING_RE.finditer(text)]


def has_title_and_description(text):
    m = H1_RE.search(text)
    if not m:
        raise Failure("no H1 title (a line starting with '# ') found")
    after = text[m.end():]
    # Skip blank lines, badge/image lines, and HTML comments; the first
    # remaining non-heading text is the description.
    in_fence = False
    for line in after.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped:
            continue
        if stripped.startswith("#"):
            break  # next heading reached without a description
        if re.match(r"!\[", stripped) or stripped.startswith("<!--"):
            continue
        if re.match(r"\[!\[", stripped):
            continue
        if stripped.startswith(("-", "*", ">", "|", "[")) and not re.match(r"\[.+\]:", stripped):
            break  # list/quote/table/definition reached: no description
        return  # found a description paragraph
    raise Failure("no description paragraph found under the H1 title")


def repo_evidence(repo_root):
    manifests = [p for p in MANIFESTS
                 if not p.startswith("*") and (repo_root / p).exists()]
    manifests += [p.name for p in repo_root.glob("*.csproj")]
    coverage = any((repo_root / c).exists() for c in COVERAGE_CONFIGS)
    wf_dir = repo_root / ".github" / "workflows"
    workflows = wf_dir.is_dir() and any(wf_dir.iterdir())
    if not coverage and workflows:
        # A coverage upload step in CI is evidence of a coverage service.
        try:
            for wf in wf_dir.iterdir():
                if wf.suffix.lower() not in (".yml", ".yaml"):
                    continue
                try:
                    content = wf.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                if re.search(r"codecov|coveralls", content, re.I):
                    coverage = True
                    break
        except OSError:
            pass
    tags = (repo_root / ".git" / "refs" / "tags").is_dir() and any(
        (repo_root / ".git" / "refs" / "tags").iterdir())
    packed_refs = repo_root / ".git" / "packed-refs"
    if not tags and packed_refs.is_file():
        try:
            tags = " refs/tags/" in packed_refs.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            tags = False
    return {
        "manifest": bool(manifests),
        "coverage": coverage,
        "workflows": workflows,
        "tags": tags,
    }


def required_sections_present(text, evidence):
    """Adaptive section requirement.

    Always: H1 title + description. Install/usage sections are required
    only when the repo supports them:
    - manifest present (installable): require an install/getting-started
      heading AND a usage-equivalent heading;
    - no manifest (no-build repo): require a How to Use / Integration /
      Usage heading.
    """
    has_title_and_description(text)
    heads = [h for _, h in headings(text)]
    missing = []
    if evidence["manifest"]:
        if not any(INSTALL_HEADING.search(h) for h in heads):
            missing.append("installation / quick start / build from source")
        if not any(USAGE_HEADING.search(h) for h in heads):
            missing.append("usage / how to use")
    else:
        if not any(USAGE_HEADING.search(h) for h in heads):
            missing.append("how to use / integration / usage")
    if missing:
        raise Failure(f"missing required sections: {'; '.join(missing)}")


def command_tokens(block):
    """Yield leading command tokens from a shell-style code block."""
    for raw in block.splitlines():
        line = raw.strip()
        # strip common prompt prefixes and continuation operators
        line = re.sub(r"^(?:[A-Za-z]:[^>]*>)?\s*(?:[$#>]\s+|PS>\s*)", "", line)
        if not line or line.startswith("#"):
            continue
        for part in re.split(r"&&|\|\||;|\|", line):
            part = part.strip()
            if not part:
                continue
            # strip leading env-var assignments: FOO=bar cmd ...
            while re.match(r"^[A-Za-z_][\w]*=\S*\s+", part):
                part = part.split(None, 1)[1]
            tokens = part.split()
            if tokens and tokens[0] not in SHELL_KEYWORDS:
                yield tokens[0].strip("'\"")


# Install commands whose operand becomes an executable (pip install X ->
# `X` is a real command afterwards).
INSTALL_PATTERNS = (
    re.compile(r"\b(?:pip3?|uv|pipx)\s+install\s+([A-Za-z0-9._-]+)"),
    re.compile(r"\b(?:npm|bun)\s+(?:install|i|add)\s+(?:-g\s+|global\s+)?([A-Za-z0-9@/._-]+)"),
    re.compile(r"\byarn\s+(?:global\s+)?add\s+([A-Za-z0-9@/._-]+)"),
    re.compile(r"\bpnpm\s+(?:add|install)\s+(?:-g\s+)?([A-Za-z0-9@/._-]+)"),
    re.compile(r"\bcargo\s+install\s+([A-Za-z0-9_-]+)"),
    re.compile(r"\bgo\s+install\s+(?:github\.com/)?[\w./-]*?/([\w.-]+)(?:@[\w.]+)?"),
    re.compile(r"\bdotnet\s+tool\s+install\s+(?:-g\s+|--global\s+)?([\w.-]+)"),
    re.compile(r"\bgem\s+install\s+([\w-]+)"),
    re.compile(r"\bcomposer\s+(?:global\s+)?require\s+([\w/-]+)"),
    re.compile(r"\bconda\s+install\s+-[cy]\s+\S+\s+([\w-]+)"),
)


PIP_INSTALL_RE = re.compile(r"\b(?:pip3?|uv|pipx)\s+install\b")
EDITABLE_INSTALL_RE = re.compile(r"(?:^|\s)(?:-e|--editable)(?:=(\S+)|\s+(\S+))")


def manifest_script_names(text):
    """Console script names declared in a pyproject.toml ([project.scripts],
    [project.gui-scripts], [project.entry-points."console_scripts"])."""
    names = set()
    script_tables = {
        "project.scripts",
        "project.gui-scripts",
        'project.entry-points."console_scripts"',
    }
    current = None
    for line in text.splitlines():
        header = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
        if header:
            current = header.group(1)
            continue
        if current in script_tables:
            key = re.match(r"^\s*([A-Za-z0-9._-]+)\s*=", line)
            if key:
                names.add(key.group(1))
    return names


def installed_names(text, repo_root):
    """Names of tools installed by install commands in the README itself.

    Editable/local installs (pip install -e .) register the console scripts
    declared in the target directory's pyproject.toml.
    """
    names = set()
    for _, block in FENCE_RE.findall(text):
        for line in block.splitlines():
            line = re.sub(r"^(?:[A-Za-z]:[^>]*>)?\s*(?:[$#>]\s+|PS>\s*)", "", line.strip())
            for pattern in INSTALL_PATTERNS:
                for m in pattern.finditer(line):
                    for part in re.split(r"&&|\|\||;|\|", line[m.start():]):
                        pm = pattern.search(part)
                        if pm:
                            name = pm.group(1).split("/")[-1].split("@")[0]
                            name = name.replace(".exe", "")
                            if name and not name.startswith("-"):
                                names.add(name)
            if PIP_INSTALL_RE.search(line):
                editable = EDITABLE_INSTALL_RE.search(line)
                if editable:
                    operand = editable.group(1) or editable.group(2)
                    target = repo_root if operand in (".", "./") else repo_root / operand
                    manifest = target / "pyproject.toml"
                    if manifest.is_file():
                        try:
                            names |= manifest_script_names(manifest.read_text(encoding="utf-8"))
                        except OSError:
                            pass
    return names


def no_invented_commands(text, repo_root):
    known = KNOWN_COMMANDS | installed_names(text, repo_root)
    for lang, block in FENCE_RE.findall(text):
        if lang and lang.lower() not in SHELL_LANGS:
            continue
        if not lang:
            # No language hint: only check if the first line looks like a
            # shell command (starts with a prompt, known command, or ./path).
            first = block.strip().splitlines()[0] if block.strip() else ""
            if not (re.match(r"^[$#>]\s", first) or
                    first.split()[0].strip("./") in known or
                    first.startswith("./")):
                continue
        for cmd in command_tokens(block):
            cmd = cmd.strip("./")
            if not cmd or cmd in known:
                continue
            if cmd.endswith((".sh", ".ps1", ".py", ".js", ".bat", ".cmd")) \
                    and (repo_root / cmd).exists():
                continue
            if (repo_root / cmd).exists():
                continue
            raise Failure(
                f"unrecognized command {cmd!r} (not a standard tool, not "
                f"installed by the README, and no matching file in the repo)")


def badges_match_repo(text, repo_root, evidence):
    badges = [m.group(1) for m in BADGE_RE.finditer(strip_fences(text))]
    # Only badge-service images count toward the maximum-5 budget; a banner
    # or logo hosted elsewhere is not a badge.
    badge_service_re = re.compile(
        r"shields\.io|badgen\.net|badge|star-history\.com|circleci|"
        r"travis-ci|codecov|coveralls", re.I)
    badge_images = [b for b in badges if badge_service_re.search(b)]
    if len(badge_images) > 5:
        raise Failure(f"{len(badge_images)} badges found; maximum is 5")
    for target in badges:
        low = target.lower()
        if ("actions" in low or "/workflows/" in low) and not evidence["workflows"]:
            raise Failure(f"CI badge present but .github/workflows/ is missing: {target}")
        if ("coverage" in low or "codecov" in low or "coveralls" in low) and not evidence["coverage"]:
            raise Failure(f"coverage badge present but no coverage config found: {target}")
        if ("/v/" in low or "version" in low) and not evidence["tags"]:
            raise Failure(
                f"version badge present but no git tags (a manifest version field alone does not justify a registry badge): {target}")


def links_resolve(text, repo_root):
    for m in LINK_RE.finditer(strip_fences(text)):
        target = m.group(2)
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        if target.lower().startswith(("http://", "https://", "mailto:", "#")):
            continue
        rel = target.split("#")[0].split("?")[0]
        if not rel:
            continue
        if not (repo_root / rel).exists():
            raise Failure(f"unresolved link: {target}")


def mermaid_syntax(text):
    for lang, block in FENCE_RE.findall(text):
        if lang.lower() != "mermaid":
            continue
        first = block.strip().split()
        if not first or first[0] not in ("flowchart", "sequenceDiagram"):
            raise Failure(
                f"invalid Mermaid block: must start with 'flowchart' or "
                f"'sequenceDiagram', got {first[0]!r}" if first else
                "empty Mermaid block")


def config_table_format(text):
    """If a Configuration/Environment section contains a table, its header
    must follow `Variable | Required | Default | Description`."""
    heads = headings(text)
    for i, (level, title) in enumerate(heads):
        if not CONFIG_HEADING.search(title):
            continue
        start = text.find("#" * level + " " + title)
        end = len(text)
        for level2, _ in heads[i + 1:]:
            pos = text.find("#" * level2 + " " + _)
            if pos > start:
                end = pos
                break
        section = text[start:end]
        tables = re.findall(r"^\|.*$", section, re.M)
        if tables and not CONFIG_TABLE_RE.search(section):
            raise Failure(
                "configuration table must use header "
                "'Variable | Required | Default | Description'")


def no_placeholders(text):
    """Placeholder tokens are checked outside HTML comments only: a manual
    `<!-- TODO -->` marker is a deliberate deliverable of Tier 3 skeletons
    and is reported by the handover summary, not a validation failure."""
    visible = COMMENT_RE.sub("", text)
    for token in ("TODO", "PLACEHOLDER", "Lorem ipsum", "{{", "}}"):
        if token.lower() in visible.lower():
            raise Failure(f"placeholder text found: {token}")


def main(argv=None):
    argv = list(argv if argv is not None else sys.argv[1:])
    if len(argv) != 2:
        sys.stderr.write("usage: validate-readme.py <README.md> <repo_root>\n")
        return 1
    readme_path = Path(argv[0]).expanduser().resolve()
    repo_root = Path(argv[1]).expanduser().resolve()

    if not readme_path.is_file():
        sys.stderr.write(f"error: README not found: {readme_path}\n")
        return 1
    if not repo_root.is_dir():
        sys.stderr.write(f"error: repo root not found: {repo_root}\n")
        return 1

    text = read_text(readme_path)
    evidence = repo_evidence(repo_root)

    checks = (
        ("required sections (adaptive)", lambda: required_sections_present(text, evidence)),
        ("no invented commands", lambda: no_invented_commands(text, repo_root)),
        ("badges match repo", lambda: badges_match_repo(text, repo_root, evidence)),
        ("links resolve", lambda: links_resolve(text, repo_root)),
        ("mermaid syntax", lambda: mermaid_syntax(text)),
        ("config table format", lambda: config_table_format(text)),
        ("no placeholders", lambda: no_placeholders(text)),
    )

    failed = False
    for name, check in checks:
        try:
            check()
            print(f"[PASS] {name}")
        except Failure as e:
            print(f"[FAIL] {name}: {e}")
            failed = True

    if failed:
        return 1
    print("All README validation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
