#!/usr/bin/env bash
# Claude Code preset installer.
#   ./install.sh                 — install the global preset into ~/.claude (symlinks + settings merge)
#   ./install.sh --project [dir] — add CLAUDE.md + .claude/ template to a project (default: current dir)
#   ./install.sh --mcp           — only (re)add MCP servers (see mcp.sh)
#   ./install.sh --uninstall     — remove symlinks created by this preset
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$REPO/global"
DEST="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
BACKUP="$DEST/backups/preset-$(date +%Y%m%d-%H%M%S)"

say() { printf '\033[36m•\033[0m %s\n' "$*"; }

need() { command -v "$1" >/dev/null 2>&1 || { echo "Нужен $1, установи его и запусти снова." >&2; exit 1; }; }

link() { # link <src> <dst>: back up a real file/dir, then symlink
  local src="$1" dst="$2"
  mkdir -p "$(dirname "$dst")"
  if [ -L "$dst" ]; then
    rm "$dst"
  elif [ -e "$dst" ]; then
    mkdir -p "$BACKUP/$(dirname "${dst#$DEST/}")"
    mv "$dst" "$BACKUP/${dst#$DEST/}"
    say "бэкап: $dst → $BACKUP/${dst#$DEST/}"
  fi
  ln -s "$src" "$dst"
}

each_item() { # list preset items as "src dst" pairs
  echo "$SRC/CLAUDE.md $DEST/CLAUDE.md"
  echo "$SRC/statusline.py $DEST/statusline.py"
  for f in "$SRC"/agents/*.md;  do echo "$f $DEST/agents/$(basename "$f")"; done
  for d in "$SRC"/skills/*/;    do d="${d%/}"; echo "$d $DEST/skills/$(basename "$d")"; done
  for f in "$SRC"/hooks/*;      do echo "$f $DEST/hooks/$(basename "$f")"; done
}

merge_settings() {
  local target="$DEST/settings.json"
  if [ -f "$target" ] && [ ! -L "$target" ]; then
    mkdir -p "$BACKUP"; cp "$target" "$BACKUP/settings.json"
  fi
  python3 - "$SRC/settings.json" "$target" <<'PY'
import json, os, sys
preset_path, target_path = sys.argv[1], sys.argv[2]
preset = json.load(open(preset_path))
user = {}
if os.path.exists(target_path):
    try: user = json.load(open(target_path))
    except Exception: print("! settings.json не парсится — будет заменён (копия в бэкапе)")

def merge(u, p):
    # dicts: deep merge; lists: union keeping order; scalars: the user's value wins if set
    if isinstance(u, dict) and isinstance(p, dict):
        out = dict(u)
        for k, v in p.items():
            out[k] = merge(u[k], v) if k in u else v
        return out
    if isinstance(u, list) and isinstance(p, list):
        out = list(u)
        for item in p:
            if item not in out: out.append(item)
        return out
    return u

merged = merge(user, preset)
if os.path.islink(target_path): os.remove(target_path)
with open(target_path, "w") as f:
    json.dump(merged, f, indent=2, ensure_ascii=False); f.write("\n")
PY
  say "settings.json объединён (твои существующие значения сохранены)"
}

install_global() {
  need python3; need git
  mkdir -p "$DEST"
  while read -r src dst; do link "$src" "$dst"; done < <(each_item)
  chmod +x "$SRC"/hooks/* "$SRC"/statusline.py
  merge_settings
  bash "$REPO/mcp.sh"
  say "Готово. Пресет установлен в $DEST (обновление: cd $REPO && git pull)"
}

uninstall_global() {
  while read -r src dst; do
    if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then rm "$dst"; say "удалён $dst"; fi
  done < <(each_item)
  say "Симлинки удалены. settings.json не трогал — правь вручную или верни из $DEST/backups/"
}

install_project() {
  local dir="${1:-$PWD}"
  dir="$(cd "$dir" && pwd)"
  [ "$dir" = "$REPO" ] && { echo "Это сам репозиторий пресета, укажи папку проекта." >&2; exit 1; }
  for rel in CLAUDE.md .claude/settings.json; do
    if [ -e "$dir/$rel" ]; then say "пропуск (уже есть): $rel"
    else mkdir -p "$(dirname "$dir/$rel")"; cp "$REPO/project-template/$rel" "$dir/$rel"; say "создан $rel"; fi
  done
  local gi="$dir/.gitignore"
  for line in ".claude/settings.local.json" "CLAUDE.local.md" "HANDOFF.md"; do
    grep -qxF "$line" "$gi" 2>/dev/null || { echo "$line" >> "$gi"; say ".gitignore += $line"; }
  done
  say "Дальше: открой claude в $dir и попроси «заполни CLAUDE.md по этому проекту» (или /init)."
}

case "${1:-}" in
  --project)   install_project "${2:-}" ;;
  --mcp)       bash "$REPO/mcp.sh" ;;
  --uninstall) uninstall_global ;;
  ""|--global) install_global ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
