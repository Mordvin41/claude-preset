#!/usr/bin/env python3
"""PreToolUse hook: blocks obviously destructive shell commands.
Exit code 2 = block the call and show stderr to Claude."""
import json, re, sys

try:
    cmd = json.load(sys.stdin).get("tool_input", {}).get("command", "")
except Exception:
    sys.exit(0)

RULES = [
    (r"\brm\s+-[a-zA-Z]*[rR][a-zA-Z]*f?[a-zA-Z]*\s+(-\S+\s+)*(/|~|\$HOME|/\*|\.\.?/?)(\s|$)", "rm -rf on /, ~, . or .."),
    (r"\bgit\s+push\b.*(\s--force(?!-with-lease)\b|\s-f\b)", "git push --force (use --force-with-lease and ask the user)"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard (ask the user first)"),
    (r"\bgit\s+clean\s+-[a-zA-Z]*f", "git clean -f (ask the user first)"),
    (r"\bmkfs(\.\w+)?\b", "mkfs"),
    (r"\bdd\s+.*\bof=/dev/(sd|nvme|hd|disk)", "dd to a block device"),
    (r":\(\)\s*\{\s*:\|:&\s*\};:", "fork bomb"),
    (r"\bchmod\s+-R\s+777\s+/", "chmod -R 777 /"),
    (r"(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z)?sh\b", "piping a download straight into a shell"),
]

for pattern, why in RULES:
    if re.search(pattern, cmd):
        print(f"Blocked by guard-bash hook: {why}. If this is really needed, ask the user to run it manually.", file=sys.stderr)
        sys.exit(2)
sys.exit(0)
