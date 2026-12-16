---
name: hook-creator
description: >-
  Use when the user wants to create a new Cline hook as an executable script with JSON stdin/stdout protocol for Windows VS Code (.ps1) or Linux/macOS (extensionless with shebang). Do not use for creating Cline skills, general automation scripts without hook lifecycle events, or non-hook scripting tasks.
---

# Hook Creator

## Instructions

1. Ask target environment — Windows VS Code (`.ps1` PowerShell script) or Linux/macOS (extensionless script with shebang `#!/usr/bin/env bash`).

   - **MUST NOT** infer from the current platform.
   - **MUST** pause and wait for explicit user answer before creating any file.
2. Ask hook type — which official Cline hook type (`PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `TaskStart`, `TaskResume`, `TaskCancel`, `TaskComplete`, `PreCompact`).
3. Ask trigger conditions — what to check in the JSON stdin input.
4. Ask hook actions — when trigger conditions are met, what should the hook do?
   - Block execution? (cancel: true, with errorMessage explanation)
   - Add context? (contextModification text injected into conversation)
   - Just observe? (cancel: false, no modification)
   - Combination of the above?
   - **MUST NOT** proceed to Step 5 until the user explicitly chooses one.
   - **MUST** wait for confirmation.
5. Scaffold — create exactly ONE executable script at `.clinerules/hooks/<HookType>[.ps1]` matching the user's chosen environment.

   - **MUST NOT** create both `.ps1` and extensionless variants for the same hook.
6. Confirm:

   - **MUST** verify file exists.
   - **MUST** verify file is executable (or `.ps1`).
   - **MUST** verify file returns valid JSON input/output format when tested with sample JSON payload.

## Prerequisites

None — Cline hooks are file-based scripts executed by Cline directly via JSON stdin/stdout. No MCP servers, CLIs, packages, or network access required.

## Error handling

- Hook file already exists at `.clinerules/hooks/<HookType>[.ps1]` — **MUST** ask user to confirm overwrite or choose a different hook type before proceeding.
- Invalid hook type provided — **MUST** re-prompt with the valid list (`PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `TaskStart`, `TaskResume`, `TaskCancel`, `TaskComplete`, `PreCompact`).
- Generated script returns invalid JSON on test:

  - **MUST** report the exact error.
  - **MUST** show the expected output schema (`{"cancel": true/false, "errorMessage": "...", "contextModification": "..."}`).
  - **MUST** ask the user to correct the trigger conditions.

## Examples

- User: "Create a PreToolUse hook that blocks writes to package.json" → scaffolds `.clinerules/hooks/PreToolUse.ps1` (Windows) or `.clinerules/hooks/PreToolUse` (Linux/macOS) that reads stdin JSON, checks `tool_call.name` and `tool_call.input.path`, returns `{"cancel": true, "errorMessage": "Blocked: package.json"}` for blocked operations, `{"cancel": false}` otherwise.
- User: "Create a UserPromptSubmit hook on Linux" → scaffolds extensionless `.clinerules/hooks/UserPromptSubmit` with shebang `#!/usr/bin/env bash` that reads prompt from stdin and returns `{"cancel": false}`.
