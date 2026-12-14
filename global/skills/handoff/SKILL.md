---
name: handoff
description: Save the current session state to HANDOFF.md so work can continue in a fresh session (after /clear, on another machine, or the next day). Use when the user says "handoff", "сохрани прогресс", or the context is getting full.
disable-model-invocation: true
---

# Handoff

Write (overwrite) `HANDOFF.md` in the project root with:

```
# Handoff — <date>
## Goal
<what we are trying to achieve, 1-3 lines>
## Done
- <completed items, with key files>
## Current state
<what works, what is broken right now, failing tests if any>
## Next steps
1. <concrete next action>
## Decisions & gotchas
- <decisions made and why; traps discovered; commands that matter>
```

Be specific (file paths, commands, error messages) and short. Do not include secrets.
Then tell the user: "Сохранено в HANDOFF.md. Новая сессия: `/clear` и затем `продолжи по HANDOFF.md`." Suggest adding HANDOFF.md to .gitignore if it is not ignored.
