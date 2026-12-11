# Cline Hook: PreToolUse
# Runs BEFORE a tool executes (blocking lifecycle hookEvent).
# Windows VS Code: .ps1 extension required; executed by Cline via JSON stdin/stdout.
# stdout is reserved for JSON output only; write diagnostics to stderr only.
#
# Input schema (stdin): { clineVersion, hookName, timestamp, taskId, workspaceRoots, userId,
#   tool_call: { name, input } }   (tool_call present for PreToolUse / PostToolUse)
# Output schema (stdout): { "cancel": bool, "errorMessage": string?, "contextModification": string? }

# Read stdin as a single string (PowerShell 5.1: $input is a pipeline enumerator, not raw text)
$stdin = ($input | Out-String)

# Parse JSON input; on malformed input, fail open (allow execution)
try {
    $hookEvent = $stdin | ConvertFrom-Json -ErrorAction Stop
} catch {
    [Console]::Error.WriteLine("PreToolUse: failed to parse hook input: " + $_.Exception.Message)
    Write-Output '{"cancel": false}'
    exit 0
}

# Extract tool call information (present for PreToolUse / PostToolUse hooks)
$toolName = if ($null -ne $hookEvent.tool_call) { $hookEvent.tool_call.name } else { $null }
$toolInput = if ($null -ne $hookEvent.tool_call) { $hookEvent.tool_call.input } else { $null }
$targetPath = if ($null -ne $toolInput -and $toolInput.PSObject.Properties.Name -contains 'path') { $toolInput.path } else { $null }

# --- Diagnostics (stderr only; does not affect hook output) -----------------
[Console]::Error.WriteLine("PreToolUse: tool=" + $toolName + " path=" + $targetPath)

# --- Trigger conditions ------------------------------------------------------
# Block write/edit operations on .md files
$writeTools = @("Write", "Edit", "MultiEdit")
$isWrite = $toolName -in $writeTools
$isMdFile = $null -ne $targetPath -and $targetPath -match '\.md$'
$blocked = $isWrite -and $isMdFile

# --- Build output JSON -------------------------------------------------------
if ($blocked) {
    $result = @{
        cancel = $true
        errorMessage = "Blocked by PreToolUse hook: rewriting .md files is not allowed (" + $targetPath + ")."
    }
} else {
    $result = @{
        cancel = $false
    }
}

$result | ConvertTo-Json | Write-Output
exit 0
