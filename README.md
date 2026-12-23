<div align="center">

# Claude Code preset

**A personal Claude Code preset: rules, permissions, guard hooks, status line, subagents, skills and MCP.**<br>
One command, and every machine is set up the same way.

**English** · [Русский](README.ru.md)

![Claude Code](https://img.shields.io/badge/Claude_Code-preset-D97757?style=flat-square)
[![Release](https://img.shields.io/github/v/release/Mordvin41/claude-preset?style=flat-square&color=88c0d0)](https://github.com/Mordvin41/claude-preset/releases)
![Platform](https://img.shields.io/badge/Linux_·_macOS_·_WSL-4c566a?style=flat-square)
![Python](https://img.shields.io/badge/Python-3-3776AB?style=flat-square&logo=python&logoColor=white)
![Bash](https://img.shields.io/badge/Bash-4EAA25?style=flat-square&logo=gnubash&logoColor=white)
[![License](https://img.shields.io/badge/license-works_on_my_machine,_bro-b48ead?style=flat-square)](LICENSE)

<img src="docs/statusline.png" alt="Status line: project, branch, model, context, limits and weekly tokens" width="760">

[Install](#install) ·
[What's inside](#whats-inside) ·
[Status line](#status-line) ·
[Projects](#add-to-a-project) ·
[MCP](#mcp) ·
[Permissions](#permissions) ·
[Tips](#getting-the-most-out-of-it) ·
[Customize](#customize)

</div>

---

> [!IMPORTANT]
> This is a real personal setup, so check two things before installing:
> - **Claude replies in Russian and commits and pushes on its own.** Both rules live in `global/CLAUDE.md`; change them if that is not what you want.
> - **Some commands run without asking**, including `git push`, `cat` and `WebFetch`. See [Permissions](#permissions).
>
> Installer, hook and notification messages are in Russian too.

## What's inside

```
global/                    → installed into ~/.claude (symlinks, updated with git pull)
├── CLAUDE.md              global rules for Claude in every project
├── settings.json          permissions, hooks, status line, Opus 5.5 advisor (merged into yours)
├── statusline.py          status line: branch, model, context, limits (see below)
├── hooks/
│   ├── guard-bash.py      asks before known dangerous commands and access to secrets
│   └── notify.sh          desktop notification when Claude needs you or is done
├── agents/                subagents
│   ├── code-reviewer      independent diff review (read-only)
│   ├── debugger           root cause: reproduce → hypotheses → fix → verify
│   ├── test-writer        tests in the project's style, written and run
│   └── security-auditor   security audit (read-only)
└── skills/                skills (call with /name, or Claude picks them by meaning)
    ├── commit             /commit: logical Conventional Commits + push
    ├── tdd                /tdd <task>: red → green → refactor
    ├── plan               /plan <task>: study the code and write PLAN.md first
    └── handoff            /handoff: save the session state to HANDOFF.md
project-template/          → copied into a project by ./install.sh --project
├── CLAUDE.md              project description template
└── .claude/settings.json  project permissions shared by the team
install.sh                 installer
mcp.sh                     MCP servers (called by install.sh)
docs/                      README image
```

> [!NOTE]
> Built-in Claude Code features are not duplicated: `/code-review`, `/simplify`, `/security-review`, `/init`, `/loop` and the Explore and Plan subagents already ship with it.

## Install

```bash
# 1. Claude Code (if you don't have it yet)
curl -fsSL https://claude.ai/install.sh | bash     # or: npm i -g @anthropic-ai/claude-code
# 2. The preset
git clone https://github.com/Mordvin41/claude-preset.git ~/claude-preset
cd ~/claude-preset && ./install.sh
```

Requires `git` and `python3` (the playwright MCP also needs Node.js with `npx`). The installer:
- symlinks files from the repo into `~/.claude` (your own agents and skills with other names are left alone);
- merges `settings.json`: lists are combined, values you already set (theme, model and so on) are kept;
- backs up the files it replaces to `~/.claude/backups/preset-<date>/`;
- adds the MCP servers (see below).

**Update**: `cd ~/claude-preset && git pull` (run `./install.sh` again if `settings.json` changed).<br>
**Uninstall**: `./install.sh --uninstall` removes the symlinks. `settings.json` and MCP servers stay; restore or remove those by hand.

> [!TIP]
> Files are symlinked, so `git pull` changes your live setup immediately. Fork the repo if you want to control what lands on your machine.

## Status line

Plain coloured text, no special fonts needed.

| Block | What it shows |
|---|---|
| `MY-PROJECT` | project folder |
| `main*` | active git branch; `*` means uncommitted changes; a commit hash when HEAD is detached |
| `Opus 5.5 ●●●○○ high` | model and effort level |
| `ctx 34%` | how full the context is |
| `5h ━━━ 42% · 2h51m` | five-hour limit and time until reset |
| `7d ━━━ 18% · 4d6h` | weekly limit and time until reset |
| `1.2M this week` | input + output tokens, excluding cache, on this machine since the weekly limit started |

Percentages are green, yellow from 60% and red from 80%. Limits exist only on a subscription and appear after the first reply. The line adapts to the window width: bars, spacing, branch name and effort shrink first, then blocks wrap to the next line. No block ever disappears.

## Add to a project

```bash
cd ~/code/my-project
~/claude-preset/install.sh --project
claude
> fill in CLAUDE.md for this project      # or /init
```

Creates `CLAUDE.md` and `.claude/settings.json` (existing ones are not overwritten) and adds personal files to `.gitignore`. Commit `CLAUDE.md` and `.claude/` to the project: they are shared rules for everyone who uses Claude there.

What lives where:

| File | Scope | In the project's git? |
|---|---|---|
| `~/.claude/CLAUDE.md`, `~/.claude/settings.json` | all projects, only you | no (this repo) |
| `<project>/CLAUDE.md`, `<project>/.claude/settings.json` | the project, whole team | yes |
| `<project>/CLAUDE.local.md`, `.claude/settings.local.json` | the project, only you | no |
| `<project>/.claude/agents/`, `.claude/skills/` | agents and skills for this project only | yes |

## MCP

| Server | What it gives you | How to use it |
|---|---|---|
| **context7** | current docs for libraries and frameworks, so less code against outdated APIs | automatic through a rule in CLAUDE.md, or say "use context7" |
| **playwright** | a real browser: open pages, click, fill in forms, take screenshots, check your frontend | "open localhost:3000 with playwright and check the login form" |

- Installed at user scope (all projects) by `./mcp.sh`, which `install.sh` calls; to run it alone, use `./install.sh --mcp`. Playwright is skipped without `npx`.
- A context7 key is optional and gives higher limits: `CONTEXT7_API_KEY=... ./mcp.sh`. It is stored only locally in `~/.claude.json`, never in the repo.
- claude.ai connectors (Gmail, Drive, Slack, Notion, Linear, Figma...) come from your account after login. Authorize them with `/mcp` → pick a server.
- For a single project: `claude mcp add -s project <name> ...` creates `.mcp.json` in the project root. Commit it, and the whole team gets the server.
- Manage: `/mcp` inside a session, `claude mcp list`, `claude mcp remove <name> -s user`.
- Don't add MCP servers "just in case": their tools take up context. For GitHub the `gh` CLI is enough; for files and the web, the built-in tools are.

## Permissions

| What | Behaviour |
|---|---|
| Reading: ls, cat, grep, find, git status/diff/log, gh pr/issue view, web pages... | no prompt |
| `git add / commit / push`, creating branches | no prompt, Claude decides |
| Other commands and file edits | standard Claude Code behaviour: asks you |
| `push --force*`, `reset --hard`, `clean -f`, `branch -D`, `stash drop`, `rm -rf` on `/ ~ . ..`, `find -delete/-exec`, `curl \| sh` | asks with a ⚠, even if permissions allow it (hook) |
| `.env`, `*.pem`, `*.key`, `~/.ssh`, `~/.aws` through Read or a shell command | asks with a 🔑; CLAUDE.md also tells Claude to stay out unless you ask |

> [!WARNING]
> `guard-bash.py` matches known patterns in the command text. It catches accidents, but it is **not a sandbox** and can be bypassed. Use a container or VM for untrusted code, and for `claude --dangerously-skip-permissions`.

> [!TIP]
> To let Claude read a secret, ask for it directly ("read .env and check DATABASE_URL") and confirm the 🔑 prompt.

## Getting the most out of it

**A working loop for a task**
1. Big or risky task → `/plan <what to do>` (or `Shift+Tab` to plan mode). Check PLAN.md, fix it, say "go".
2. Implementation → plain words, or `/tdd <task>` to go through tests.
3. Review → "ask code-reviewer to check the changes" or the built-in `/code-review`; `/simplify` for cleanup.
4. Claude commits and pushes along the way (or explicitly: `/commit`, `/commit without push`).

**Subagents** work in their own context and return only the conclusion, so your main context stays clean. Just ask: "use debugger: `pytest tests/test_api.py` fails", "run security-auditor on src/auth". List and create them with `/agents`.

**Context** is the main resource. Watch `ctx %` in the status line:
- new unrelated task → `/clear`;
- long session → `/compact` (with a hint if you like: `/compact keep only the API decisions`);
- ctx > 70% or end of the day → `/handoff`, then `/clear` and "continue from HANDOFF.md";
- `claude -c` continues the last session, `claude -r` lets you pick one.

**Handy keys and commands**
- `Shift+Tab`: switch between permission modes, including auto-accept edits and plan mode.
- `Esc`: interrupt; `Esc Esc`: go back to an earlier message.
- `!command`: run a shell command and put its output into the context.
- `@path/to/file`: attach a file.
- `/memory`: edit CLAUDE.md, or just say "remember in CLAUDE.md: ...".
- `/rewind`: roll back the conversation, the code or both.
- `/model`, `/config`, `/permissions`, `/hooks`, `/cost`, `/doctor`: model, settings, permissions, hooks, spending, diagnostics.
- `/fewer-permission-prompts`: Claude suggests permissions based on your history.
- Images and screenshots: drag into the terminal or press `Ctrl+V`.

## Customize

- **Rules**: `global/CLAUDE.md` (the reply language, for example). Keep it short: every line costs context in every session.
- **Advisor**: `global/settings.json` → `advisorModel`. The installer keeps an advisor you already chose; change that one with `/advisor`.
- **Permissions**: `global/settings.json` → `permissions.allow` / `ask` / `deny`. `Bash(npm test:*)` allows the command with any arguments.
- **Your own skill**: `global/skills/<name>/SKILL.md` with `name` and `description` in the frontmatter (Claude uses the description to decide when to apply it; `disable-model-invocation: true` makes it manual only). `$ARGUMENTS` is the text after the command. Then run `./install.sh`.
- **Your own agent**: `global/agents/<name>.md` with `name`, `description`, `tools`, `model` in the frontmatter. Then run `./install.sh`.
- **Your own MCP for all projects**: add an `add <name> ...` line to `mcp.sh`.
- **Guard hook**: add a pattern to `DANGER` or `SECRETS` in `global/hooks/guard-bash.py`.

## Contributors

- [@Mordvin41](https://github.com/Mordvin41): author, ideas, final say
- [Claude](https://claude.com/claude-code): code, docs, no weekends

Issues and pull requests are welcome.

## License

[The "Works On My Machine, Bro" License](LICENSE): do whatever you want, keep the license file, no warranty.
