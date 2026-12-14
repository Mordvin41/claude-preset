#!/usr/bin/env python3
"""Status line: model | dir | git branch(*dirty) | context % | session cost."""
import json, os, subprocess, sys

try:
    d = json.load(sys.stdin)
except Exception:
    d = {}

model = (d.get("model") or {}).get("display_name", "?")
cwd = (d.get("workspace") or {}).get("current_dir") or d.get("cwd") or os.getcwd()
parts = [f"\033[35m{model}\033[0m", f"\033[34m{os.path.basename(cwd) or cwd}\033[0m"]

try:
    br = subprocess.run(["git", "-C", cwd, "branch", "--show-current"],
                        capture_output=True, text=True, timeout=1).stdout.strip()
    if br:
        dirty = subprocess.run(["git", "-C", cwd, "status", "--porcelain", "-uno"],
                               capture_output=True, text=True, timeout=1).stdout.strip()
        parts.append(f"\033[32m⎇ {br}{'*' if dirty else ''}\033[0m")
except Exception:
    pass

ctx = d.get("context_window") or {}
pct = ctx.get("used_percentage")
if isinstance(pct, (int, float)):
    color = "31" if pct >= 80 else "33" if pct >= 60 else "37"
    parts.append(f"\033[{color}mctx {pct:.0f}%\033[0m")

cost = (d.get("cost") or {}).get("total_cost_usd")
if isinstance(cost, (int, float)) and cost > 0:
    parts.append(f"${cost:.2f}")

print("  ".join(parts))
