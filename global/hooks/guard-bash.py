#!/usr/bin/env python3
"""PreToolUse hook for Bash: dangerous commands and access to secrets always
require the user's explicit confirmation, even if permissions would allow them."""
import json, re, sys

try:
    cmd = json.load(sys.stdin).get("tool_input", {}).get("command", "")
except Exception:
    sys.exit(0)

DANGER = [
    (r"\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*\s+(-\S+\s+)*(/|~|\$HOME|/\*|\.\.?/?)(\s|$)", "rm -rf on /, ~, . or .."),
    (r"\bgit\s+push\b.*(\s--force\S*|\s-f\b|\s\+\S)", "git push --force"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard"),
    (r"\bgit\s+clean\s+-[a-zA-Z]*f", "git clean -f"),
    (r"\bgit\s+branch\s+-D\b", "git branch -D"),
    (r"\bfind\b.*\s-(delete|exec|execdir|ok)\b", "find with -delete/-exec"),
    (r"\bgit\s+stash\s+(drop|clear)\b", "git stash drop/clear"),
    (r"\bmkfs(\.\w+)?\b", "mkfs"),
    (r"\bdd\s+.*\bof=/dev/(sd|nvme|hd|disk|mmcblk)", "dd to a block device"),
    (r":\(\)\s*\{\s*:\|:&\s*\};:", "fork bomb"),
    (r"\bchmod\s+-R\s+777\s+/", "chmod -R 777 /"),
    (r"(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z)?sh\b", "piping a download straight into a shell"),
]

SECRETS = r"(\.env\b(?!\.(example|sample|template))|\.ssh/|id_rsa|id_ed25519|id_ecdsa|\.pem\b|\.key\b|\.aws/|\.credentials\.json|\.netrc|\.pgpass)"

def ask(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": reason,
    }}))
    sys.exit(0)

for pattern, why in DANGER:
    if re.search(pattern, cmd):
        ask(f"⚠ Опасная команда: {why}")
if re.search(SECRETS, cmd):
    ask("🔑 Команда обращается к секретам (.env / ключи / ~/.ssh)")
sys.exit(0)
