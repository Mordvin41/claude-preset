#!/usr/bin/env bash
# Adds the preset's MCP servers to Claude Code at user scope (all projects).
# Idempotent: servers that already exist are skipped. Run: ./mcp.sh
# Optional env: CONTEXT7_API_KEY (higher rate limits, free at context7.com).
set -uo pipefail

say() { printf '\033[36m•\033[0m %s\n' "$*"; }
command -v claude >/dev/null 2>&1 || { say "MCP: claude CLI не найден — пропуск"; exit 0; }

have() { claude mcp get "$1" >/dev/null 2>&1; }

add() { # add <name> <claude mcp add args...>
  local name="$1"; shift
  if have "$name"; then say "MCP: $name уже есть"; return; fi
  if claude mcp add -s user "$@" >/dev/null 2>&1; then say "MCP: добавлен $name"; else say "MCP: не удалось добавить $name"; fi
}

# context7 — up-to-date docs for libraries/frameworks ("use context7" in a prompt)
if [ -n "${CONTEXT7_API_KEY:-}" ]; then
  add context7 -t http context7 https://mcp.context7.com/mcp -H "CONTEXT7_API_KEY: $CONTEXT7_API_KEY"
else
  add context7 -t http context7 https://mcp.context7.com/mcp
fi

# playwright — drive a real browser: open pages, click, screenshot, check UI
if command -v npx >/dev/null 2>&1; then
  add playwright playwright -- npx -y @playwright/mcp@latest
else
  say "MCP: playwright пропущен — нужен Node.js с npx (установи node/npm и запусти ./mcp.sh снова)"
fi
