#!/usr/bin/env python3
"""Two-row status line: plain text and colors, no special fonts.

Row 1: project | git branch (* = uncommitted changes) | model + effort | context %
Row 2: 5h limit | 7d limit | tokens used this week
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
SEPARATOR = "  │  "

EFFORTS = ["low", "medium", "high", "xhigh", "max"]
BAR_WIDTH = 10
BRANCH_WIDTH = 30


def is_num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


def width(row):
    return sum(len(text) for part in row for text, _ in part) + len(SEPARATOR) * (len(row) - 1)


def render(row):
    """row: list of parts; part: list of (text, SGR code)"""
    parts = ["".join(f"\033[{code}m{text}\033[0m" for text, code in part) for part in row]
    return f"\033[{TRACK}m{SEPARATOR}\033[0m".join(parts)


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


def branch_part(cwd):
    # a detached HEAD has no branch name, show the commit instead
    name = git(cwd, "branch", "--show-current") or git(cwd, "rev-parse", "--short", "HEAD")
    if not name:
        return None
    if len(name) > BRANCH_WIDTH:
        name = name[:BRANCH_WIDTH - 1] + "…"
    dirty = git(cwd, "status", "--porcelain")
    return [(name, CYAN), ("*" if dirty else "", YELLOW)]


def top_row(d):
    ws = d.get("workspace") or {}
    path = ws.get("project_dir") or ws.get("current_dir") or d.get("cwd") or os.getcwd()
    name = (os.path.basename(path.rstrip("/")) or path).upper()
    row = [[(name, BOLD)]]

    branch = branch_part(ws.get("current_dir") or path)
    if branch:
        row.append(branch)

    model = [(model_name(d.get("model") or {}), MAGENTA)]
    effort = (d.get("effort") or {}).get("level")
    if effort in EFFORTS:
        n = EFFORTS.index(effort) + 1
        model += [(" " + "●" * n, MAGENTA), ("●" * (len(EFFORTS) - n), TRACK), (f" {effort}", PLAIN)]
    row.append(model)

    ctx = (d.get("context_window") or {}).get("used_percentage")
    if is_num(ctx):
        row.append([("ctx ", BOLD), (f"{ctx:.0f}%", level_color(ctx, GREEN))])
    return row


def bottom_row(d, tokens, bar):
    limits = d.get("rate_limits") or {}
    row = [
        limit_part(limits.get("five_hour") or {}, "5h", bar),
        limit_part(limits.get("seven_day") or {}, "7d", bar),
        [(human(tokens), BLUE), (" this week", DIM)],
    ]
    return [part for part in row if part]


def fit(row, limit):
    while len(row) > 1 and width(row) > limit:
        row = row[:-1]
    return row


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

    print(render(fit(top_row(d), limit)), flush=True)

    week = (d.get("rate_limits") or {}).get("seven_day") or {}
    tokens = week_tokens(week.get("resets_at"))
    bar = BAR_WIDTH
    while bar and width(bottom_row(d, tokens, bar)) > limit:
        bar -= 1
    print(render(fit(bottom_row(d, tokens, bar), limit)))


main()
