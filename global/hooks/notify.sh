#!/usr/bin/env bash
# Desktop notification when Claude needs input (Notification) or finishes (Stop).
# Silent no-op if no notifier is available (e.g. over SSH).
input=$(cat)
if [ "$1" = "done" ]; then
  msg="Готово"
else
  msg=$(printf '%s' "$input" | python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("message","Нужен твой ответ"))
except Exception: print("Нужен твой ответ")' 2>/dev/null)
fi
title="Claude Code — $(basename "$PWD")"
if command -v notify-send >/dev/null 2>&1 && [ -n "$DISPLAY$WAYLAND_DISPLAY" ]; then
  notify-send -a "Claude Code" "$title" "$msg" 2>/dev/null
elif command -v osascript >/dev/null 2>&1; then
  osascript -e "display notification \"$msg\" with title \"$title\"" 2>/dev/null
elif command -v powershell.exe >/dev/null 2>&1; then
  powershell.exe -NoProfile -Command "[console]::beep(880,150)" 2>/dev/null
else
  printf '\a' > /dev/tty 2>/dev/null
fi
exit 0
