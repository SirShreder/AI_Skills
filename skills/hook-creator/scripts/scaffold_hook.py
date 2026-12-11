#!/usr/bin/env python3
"""Scaffold a new Cline hook script from template."""

import argparse
import re
import stat
import sys
from pathlib import Path

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_EXISTS = 2
EXIT_TEMPLATE = 3

HOOK_TYPES = (
    "PreToolUse",
    "PostToolUse",
    "UserPromptSubmit",
    "TaskStart",
    "TaskResume",
    "TaskCancel",
    "TaskComplete",
    "PreCompact",
)

ACTIONS = ("block", "allow", "context-only", "none")

TEMPLATE_MAP = {
    ("windows", ".ps1"): "hook.ps1.tmpl",
    ("linux", ""): "hook.tmpl",
    ("macos", ""): "hook.tmpl",
}

PLACEHOLDER_RE = re.compile(
    r"\{\{HOOK_TYPE\}\}|"
    r"\{\{DESCRIPTION\}\}|"
    r"\{\{TRIGGER_CONDITIONS\}\}|"
    r"\{\{ACTION\}\}|"
    r"\{\{ACTION_CODE\}\}|"
    r"\{\{CANCEL_BOOL\}\}|"
    r"\{\{ERROR_MESSAGE_BLOCK\}\}|"
    r"\{\{CONTEXT_MODIFICATION_BLOCK\}\}|"
    r"\{\{ERROR_MESSAGE_JSON\}\}|"
    r"\{\{CONTEXT_MODIFICATION_JSON\}\}"
)


def err(msg):
    sys.stderr.write(f"error: {msg}\n")


def validate_hook_type(hook_type):
    if hook_type not in HOOK_TYPES:
        err(f"invalid hook type '{hook_type}'. Valid: {', '.join(HOOK_TYPES)}")
        return False
    return True


def validate_action(action):
    if action not in ACTIONS:
        err(f"invalid action '{action}'. Valid: {', '.join(ACTIONS)}")
        return False
    return True


def build_ps1_blocks(action, error_message, context_modification):
    """Build PowerShell-specific template blocks."""
    if action == "block":
        cancel_bool = "$true"
        error_block = f'    errorMessage = "{error_message}"' if error_message else ""
        context_block = f'    contextModification = "{context_modification}"' if context_modification else ""
        action_code = "# Block execution when trigger conditions are met"
    elif action == "context-only":
        cancel_bool = "$false"
        error_block = ""
        context_block = f'    contextModification = "{context_modification}"' if context_modification else ""
        action_code = "# Add context modification when trigger conditions are met"
    elif action == "allow":
        cancel_bool = "$false"
        error_block = ""
        context_block = ""
        action_code = "# Always allow execution"
    else:  # none
        cancel_bool = "$false"
        error_block = ""
        context_block = ""
        action_code = "# No action defined — hook observes only"

    return {
        "{{CANCEL_BOOL}}": cancel_bool,
        "{{ERROR_MESSAGE_BLOCK}}": error_block,
        "{{CONTEXT_MODIFICATION_BLOCK}}": context_block,
        "{{ACTION_CODE}}": action_code,
    }


def build_bash_blocks(action, error_message, context_modification):
    """Build Bash-specific JSON blocks with proper comma handling."""
    json_parts = []

    if action == "block":
        cancel_bool = "true"
        if error_message:
            json_parts.append(f',\n  "errorMessage": "{error_message}"')
        if context_modification:
            json_parts.append(f',\n  "contextModification": "{context_modification}"')
        action_code = "# Block execution when trigger conditions are met"
    elif action == "context-only":
        cancel_bool = "false"
        if context_modification:
            json_parts.append(f',\n  "contextModification": "{context_modification}"')
        if error_message:
            json_parts.append(f',\n  "errorMessage": "{error_message}"')
        action_code = "# Add context modification when trigger conditions are met"
    elif action == "allow":
        cancel_bool = "false"
        action_code = "# Always allow execution"
    else:  # none
        cancel_bool = "false"
        action_code = "# No action defined — hook observes only"

    return {
        "{{CANCEL_BOOL}}": cancel_bool,
        "{{ERROR_MESSAGE_JSON}}": "".join(json_parts),
        "{{CONTEXT_MODIFICATION_JSON}}": "",
        "{{ACTION_CODE}}": action_code,
    }


def render_template(template_path, hook_type, description, trigger_conditions, action, error_message, context_modification):
    try:
        template = template_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        err(f"cannot read template {template_path}: {e}")
        return None

    is_ps1 = template_path.name.endswith(".ps1.tmpl")

    if is_ps1:
        extra = build_ps1_blocks(action, error_message, context_modification)
    else:
        extra = build_bash_blocks(action, error_message, context_modification)

    values = {
        "{{HOOK_TYPE}}": hook_type,
        "{{DESCRIPTION}}": description,
        "{{TRIGGER_CONDITIONS}}": trigger_conditions,
        "{{ACTION}}": action,
        "{{CANCEL_BOOL}}": "",
        "{{ERROR_MESSAGE_BLOCK}}": "",
        "{{CONTEXT_MODIFICATION_BLOCK}}": "",
        "{{ERROR_MESSAGE_JSON}}": "",
        "{{CONTEXT_MODIFICATION_JSON}}": "",
        "{{ACTION_CODE}}": "",
    }
    values.update(extra)

    content = PLACEHOLDER_RE.sub(lambda m: values[m.group(0)], template)
    return content if content.endswith("\n") else content + "\n"


def build_parser():
    p = argparse.ArgumentParser(description="Create a new Cline hook script.")
    p.add_argument("--name", required=True, help="Hook type (e.g., PreToolUse)")
    p.add_argument("--description", required=True, help="Hook description")
    p.add_argument("--environment", required=True, choices=["windows", "linux", "macos"],
                   help="Target environment")
    p.add_argument("--action", required=True, choices=ACTIONS,
                   help="Hook action when triggered: block, allow, context-only, none")
    p.add_argument("--error-message", default=None,
                   help="Error message when blocking (required for block action)")
    p.add_argument("--context-modification", default=None,
                   help="Context modification text (for context-only action)")
    p.add_argument("--trigger-conditions", default="",
                   help="Description of trigger conditions to check in JSON stdin")
    p.add_argument("--hooks-root", required=True, help="Hooks output directory")
    p.add_argument("--template-dir", default=None, help="Templates directory")
    p.add_argument("--force", action="store_true", help="Overwrite existing hook")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)

    if not validate_hook_type(args.name):
        return EXIT_INVALID

    if not validate_action(args.action):
        return EXIT_INVALID

    if args.action == "block" and not args.error_message:
        err("error-message is required when action is 'block'")
        return EXIT_INVALID

    template_dir = Path(args.template_dir) if args.template_dir else Path(__file__).resolve().parent / "templates"

    ext = ".ps1" if args.environment == "windows" else ""
    template_name = TEMPLATE_MAP.get((args.environment, ext))
    if not template_name:
        err(f"no template for environment '{args.environment}' with extension '{ext}'")
        return EXIT_TEMPLATE

    template_path = template_dir / template_name
    if not template_path.is_file():
        err(f"template not found: {template_path}")
        return EXIT_TEMPLATE

    content = render_template(
        template_path, args.name, args.description,
        args.trigger_conditions, args.action,
        args.error_message or "", args.context_modification or "",
    )
    if content is None:
        return EXIT_TEMPLATE

    hooks_root = Path(args.hooks_root).expanduser().resolve()
    hooks_root.mkdir(parents=True, exist_ok=True)

    target = hooks_root / f"{args.name}{ext}"
    if target.exists() and not args.force:
        err(f"target file already exists: {target} (use --force to overwrite)")
        return EXIT_EXISTS

    try:
        target.write_text(content, encoding="utf-8", newline="\n")
    except OSError as e:
        err(f"filesystem operation failed: {e}")
        return EXIT_INVALID

    if ext != ".ps1":
        target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    sys.stdout.write(f"Created hook '{args.name}{ext}' at {target}\n")
    sys.stdout.write("Wrote hook script\n")
    sys.stdout.flush()

    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())