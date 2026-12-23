#!/usr/bin/env python3
"""Two-row status line: plain text and colors, no special fonts.

Row 1: project | git branch (* = uncommitted changes) | model + effort | context %
Row 2: 5h limit | 7d limit | tokens used this week

In a narrow window the rows get more compact, then wrap; no block is dropped.
"""
import glob, json, os, re, subprocess, sys, time
from datetime import datetime

DAY = 86400
WEEK = 7 * DAY
CONFIG_DIR = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
CACHE = os.path.join(CONFIG_DIR, "cache", "statusline-tokens.json")

# SGR codes; 256-color values look the same in every terminal theme
PLAIN, BOLD, DIM, TRACK = "0", "1", "38;5;246", "38;5;239"
RED, GREEN, YELLOW, BLUE, MAGENTA, CYAN = \
    "38;5;203", "38;5;114", "38;5;221", "38;5;75", "38;5;176", "38;5;80"
WIDE, NARROW = "  │  ", " │ "

EFFORTS = ["low", "medium", "high", "xhigh", "max"]
BAR_WIDTH = 10
BRANCH_WIDTH, BRANCH_MIN = 30, 12
NAME_MIN = 12


def is_num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


def clip(text, limit):
    return text if len(text) <= limit else text[:limit - 1] + "…"


def width(row, sep):
    return sum(len(text) for part in row for text, _ in part) + len(sep) * (len(row) - 1)


def render(row, sep):
    """row: list of parts; part: list of (text, SGR code)"""
    parts = ["".join(f"\033[{code}m{text}\033[0m" for text, code in part) for part in row]
    return f"\033[{TRACK}m{sep}\033[0m".join(parts)


def fit(layouts, limit):
    """Render the first (row, separator) that fits, or wrap the last, most compact one."""
    for row, sep in layouts:
        if width(row, sep) <= limit:
            return render(row, sep)
    lines = [[]]
    for part in row:
        if lines[-1] and width(lines[-1] + [part], sep) > limit:
            lines.append([])
        lines[-1].append(part)
    return "\n".join(render(line, sep) for line in lines)


def model_name(model):
    name = model.get("display_name") or "?"
    m = re.search(r"claude-([a-z]+)-(\d{1,2})(?:-(\d{1,2}))?(?!\d)", model.get("id") or "")
    if m and not re.search(r"\d", name):
        name = m[1].capitalize() + " " + ".".join(x for x in m.groups()[1:] if x)
    return name


def countdown(resets_at):
    m = max(0, int(resets_at - time.time())) // 60
    d, h, m = m // 1440, m // 60 % 24, m % 60
    return f"{d}d{h}h" if d else f"{h}h{m:02d}m" if h else f"{m}m"


def level_color(pct, normal):
    return RED if pct >= 80 else YELLOW if pct >= 60 else normal


def limit_part(limit, label, bar):
    pct = limit.get("used_percentage")
    if not is_num(pct):
        return None
    color = level_color(pct, GREEN)
    part = [(f"{label} ", BOLD)]
    if bar:
        filled = min(bar, round(bar * pct / 100))
        part += [("━" * filled, color), ("━" * (bar - filled), TRACK), (" ", PLAIN)]
    part.append((f"{pct:.0f}%", color))
    if is_num(limit.get("resets_at")):
        part.append((f" · {countdown(limit['resets_at'])}", DIM))
    return part


def week_tokens(week_resets_at):
    """Input + output tokens (no cache) since the weekly limit window opened.

    Transcripts are scanned incrementally: the cache keeps a byte offset per file
    and one entry per message id, since a message spans several transcript lines.
    """
    now = time.time()
    try:
        with open(CACHE) as f:
            cache = json.load(f)
        offsets, seen = cache["offsets"], cache["seen"]
    except Exception:
        cache, offsets, seen = {}, {}, {}

    resets = week_resets_at if is_num(week_resets_at) else cache.get("resets_at")
    start = resets - WEEK if resets and resets > now else now - WEEK
    keep_from = now - WEEK - DAY

    new_offsets, changed = {}, resets != cache.get("resets_at")
    for path in glob.glob(os.path.join(CONFIG_DIR, "projects", "**", "*.jsonl"), recursive=True):
        try:
            st = os.stat(path)
            if st.st_mtime < keep_from:
                continue
            pos = offsets.get(path, 0)
            if pos > st.st_size:
                pos = 0
            if pos < st.st_size:
                with open(path, "rb") as f:
                    f.seek(pos)
                    for line in f:
                        if not line.endswith(b"\n"):
                            break  # still being written
                        pos += len(line)
                        if b'"usage"' in line:
                            add_usage(line, seen, keep_from)
                changed = True
            new_offsets[path] = pos
        except OSError:
            continue

    if changed:
        seen = {k: v for k, v in seen.items() if v[0] >= keep_from}
        try:
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            tmp = f"{CACHE}.{os.getpid()}"
            with open(tmp, "w") as f:
                json.dump({"resets_at": resets, "offsets": new_offsets, "seen": seen}, f)
            os.replace(tmp, CACHE)
        except OSError:
            pass
    return sum(tokens for ts, tokens in seen.values() if ts >= start)


def add_usage(line, seen, keep_from):
    try:
        rec = json.loads(line)
        if rec.get("type") != "assistant":
            return
        msg = rec["message"]
        usage = msg["usage"]
        ts = datetime.fromisoformat(rec["timestamp"].replace("Z", "+00:00")).timestamp()
        tokens = (usage.get("input_tokens") or 0) + (usage.get("output_tokens") or 0)
        if ts >= keep_from:
            old = seen.get(msg["id"], [ts, 0])
            seen[msg["id"]] = [old[0], max(old[1], tokens)]
    except (ValueError, KeyError, TypeError, AttributeError):
        pass


def human(n):
    for div, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            return f"{n / div:.1f}{unit}"
    return str(n)


def git(cwd, *args):
    try:
        return subprocess.run(["git", "--no-optional-locks", "-C", cwd, *args],
                              capture_output=True, text=True, timeout=1).stdout.strip()
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""


def git_branch(cwd):
    # a detached HEAD has no branch name, show the commit instead
    name = git(cwd, "branch", "--show-current") or git(cwd, "rev-parse", "--short", "HEAD")
    return name, bool(name and git(cwd, "status", "--porcelain"))


def top_layouts(d):
    ws = d.get("workspace") or {}
    path = ws.get("project_dir") or ws.get("current_dir") or d.get("cwd") or os.getcwd()
    name = (os.path.basename(path.rstrip("/")) or path).upper()
    branch, dirty = git_branch(ws.get("current_dir") or path)
    model = model_name(d.get("model") or {})
    effort = (d.get("effort") or {}).get("level")
    ctx = (d.get("context_window") or {}).get("used_percentage")

    def row(branch_width=BRANCH_WIDTH, dots=True, word=True, name_width=len(name)):
        parts = [[(clip(name, name_width), BOLD)]]
        if branch:
            parts.append([(clip(branch, branch_width), CYAN), ("*" if dirty else "", YELLOW)])
        part = [(model, MAGENTA)]
        if effort in EFFORTS:
            n = EFFORTS.index(effort) + 1
            if dots:
                part += [(" " + "●" * n, MAGENTA), ("●" * (len(EFFORTS) - n), TRACK)]
            if word:
                part.append((f" {effort}", PLAIN))
        parts.append(part)
        if is_num(ctx):
            parts.append([("ctx ", BOLD), (f"{ctx:.0f}%", level_color(ctx, GREEN))])
        return parts

    yield row(), WIDE
    yield row(), NARROW
    for branch_width in range(BRANCH_WIDTH, BRANCH_MIN - 1, -1):
        yield row(branch_width, dots=False), NARROW
    yield row(BRANCH_MIN, dots=False, word=False), NARROW
    yield row(BRANCH_MIN, dots=False, word=False, name_width=NAME_MIN), NARROW


def bottom_layouts(d, tokens):
    limits = d.get("rate_limits") or {}

    def row(bar, unit=" this week"):
        parts = [
            limit_part(limits.get("five_hour") or {}, "5h", bar),
            limit_part(limits.get("seven_day") or {}, "7d", bar),
            [(human(tokens), BLUE), (unit, DIM)],
        ]
        return [part for part in parts if part]

    for bar in range(BAR_WIDTH, 2, -1):
        yield row(bar), WIDE
    yield row(3), NARROW
    yield row(0), NARROW
    yield row(0, "/wk"), NARROW


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        d = json.load(sys.stdin)
    except ValueError:
        d = {}
    try:
        limit = int(os.environ["COLUMNS"]) - 4
    except (KeyError, ValueError):
        limit = 116

    print(fit(top_layouts(d), limit), flush=True)

    week = (d.get("rate_limits") or {}).get("seven_day") or {}
    tokens = week_tokens(week.get("resets_at"))
    print(fit(bottom_layouts(d, tokens), limit))


main()
