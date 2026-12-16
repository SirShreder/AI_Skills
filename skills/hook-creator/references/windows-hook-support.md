# Windows Hook Support — Documentation Conflict Resolution

## Conflict

The official Cline hooks README (`.clinerules/hooks/README.md` on GitHub `main` branch) states:

> **Windows: Not currently supported.**

However, GitHub issue #14767 ("CLI on Windows: `.ps1` hooks for TaskStart and other non-blocking events never run") confirms that the **Cline VS Code extension does support `.ps1` hooks on Windows** via `HookProcess.ts`, which starts PowerShell hooks with `detached: false` and `-NoProfile -NonInteractive -ExecutionPolicy Bypass -File`.

## Resolution

- **Windows VS Code extension**: `.ps1` hooks are supported. Blocking hooks (`PreToolUse`, `PostToolUse`) work reliably. Non-blocking hooks (`TaskStart`, `TaskResume`, `TaskCancel`, `TaskComplete`, `UserPromptSubmit`, `PreCompact`) work in the VS Code extension but have a known CLI bug with `detached: true` spawn (fixed in PRs #14817/#14818).
- **Cline CLI on Windows**: Non-blocking `.ps1` hooks may not execute due to the `detached: true` bug. This is a CLI issue, not an extension issue.
- **Linux/macOS**: Extensionless scripts with shebang (`#!/usr/bin/env bash`) are fully supported on both extension and CLI.

## Hook Format

- Filename = hook type exactly (e.g., `PreToolUse`, `PostToolUse`)
- Windows: `.ps1` extension required (e.g., `PreToolUse.ps1`)
- Linux/macOS: no extension, shebang required
- Reads JSON from stdin, writes JSON to stdout
- Output schema: `{"cancel": true/false, "errorMessage": "...", "contextModification": "..."}`
- Stdout reserved for JSON only; use stderr for logging

## Hook Types

`PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `TaskStart`, `TaskResume`, `TaskCancel`, `TaskComplete`, `PreCompact` (PreCompact not wired for file hooks per SDK docs)

## Source

- Official README: https://github.com/cline/cline/blob/main/.clinerules/hooks/README.md
- Issue #14767: https://github.com/cline/cline/issues/14767