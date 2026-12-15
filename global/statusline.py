#!/usr/bin/env python3
"""Two-row powerline status line (icons need a Nerd Font).

Row 1: project > model + effort > session cost (> context %, once it gets high)
Row 2: 5h limit > 7d limit > tokens used this week
"""
import glob, json, os, re, sys, time
from datetime import datetime

DAY = 86400
WEEK = 7 * DAY
CONFIG_DIR = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
CACHE = os.path.join(CONFIG_DIR, "cache", "statusline-tokens.json")

CAP_L, CAP_R, ARROW = "", "", ""
ROCKET, BRAIN, HOURGLASS = "", "", ""
CALENDAR, RESET, FIRE = "", "", ""

INK = (28, 28, 28)
WHITE, GREY, GREEN = (238, 238, 238), (168, 168, 168), (135, 215, 135)
YELLOW, BLUE, BLACK, RED = (255, 215, 95), (95, 175, 255), (0, 0, 0), (255, 110, 100)
YELLOW_TRACK, BLUE_TRACK, GREY_TRACK = (255, 240, 180), (175, 215, 255), (200, 200, 200)
ORANGE, SOFT = (255, 95, 0), (190, 190, 190)

EFFORTS = ["low", "medium", "high", "xhigh", "max"]
BAR_WIDTH = 10


def fg(c): return "\033[38;2;%d;%d;%dm" % c
def bg(c): return "\033[48;2;%d;%d;%dm" % c


def is_num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


def segment(color, *spans):
    """spans: (text, text color, bold)"""
    return color, spans


def width(segments):
    return 1 + sum(3 + sum(len(s[0]) for s in spans) for _, spans in segments)


def render(segments):
    out = fg(segments[0][0]) + CAP_L
    for i, (color, spans) in enumerate(segments):
        out += bg(color) + " "
        for text, ink, bold in spans:
            out += fg(ink) + ("\033[1m" if bold else "") + text + "\033[22m"
        out += " "
        if i + 1 < len(segments):
            out += fg(color) + bg(segments[i + 1][0]) + ARROW
        else:
            out += "\033[0m" + fg(color) + CAP_R + "\033[0m"
    return out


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


def limit_segment(limit, icon, label, color, track, bar):
    pct = limit.get("used_percentage")
    if not is_num(pct):
        return None
    spans = [(f"{icon} {label} ", INK, False)]
    if bar:
        filled = min(bar, round(bar * pct / 100))
        spans += [("━" * filled, INK, False), ("━" * (bar - filled), track, False), (" ", INK, False)]
    spans.append((f"{pct:.0f}%", INK, True))
    if is_num(limit.get("resets_at")):
        spans.append((f" {RESET} {countdown(limit['resets_at'])}", INK, False))
    return segment(color, *spans)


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


def top_row(d):
    ws = d.get("workspace") or {}
    path = ws.get("project_dir") or ws.get("current_dir") or d.get("cwd") or os.getcwd()
    name = (os.path.basename(path.rstrip("/")) or path).upper()
    row = [segment(WHITE, (f"{ROCKET} {name}", INK, True))]

    model = [(f"{BRAIN} {model_name(d.get('model') or {})}", INK, False)]
    effort = (d.get("effort") or {}).get("level")
    if effort in EFFORTS:
        n = EFFORTS.index(effort) + 1
        model += [("  " + "●" * n, INK, False), ("●" * (5 - n), GREY_TRACK, False),
                  (f" {effort}", INK, False)]
    row.append(segment(GREY, *model))

    cost = (d.get("cost") or {}).get("total_cost_usd")
    row.append(segment(GREEN, ("$ ", INK, True), (f"{cost if is_num(cost) else 0:.2f}", INK, False)))

    ctx = (d.get("context_window") or {}).get("used_percentage")
    if is_num(ctx) and ctx >= 60:
        row.append(segment(RED if ctx >= 80 else YELLOW, (f"ctx {ctx:.0f}%", INK, True)))
    return row


def bottom_row(d, tokens, bar):
    limits = d.get("rate_limits") or {}
    row = [
        limit_segment(limits.get("five_hour") or {}, HOURGLASS, "5h", YELLOW, YELLOW_TRACK, bar),
        limit_segment(limits.get("seven_day") or {}, CALENDAR, "7d", BLUE, BLUE_TRACK, bar),
        segment(BLACK, (f"{FIRE} ", ORANGE, False), (human(tokens), WHITE, True),
                (" this week", SOFT, False)),
    ]
    return [s for s in row if s]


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
