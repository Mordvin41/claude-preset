---
name: commit
description: Create clean git commits from the current changes - reviews the diff, splits unrelated changes into separate logical commits, writes Conventional Commit messages. Use when the user says "commit", "закоммить", "сделай коммит".
---

# Commit

1. Run `git status` and `git diff` (staged and unstaged). If on `main`/`master` and the user did not say otherwise, create a branch first (`feat/...`, `fix/...`).
2. Check the diff for things that must not be committed: secrets, `.env`, debug prints, large binaries, unrelated junk. Stop and tell the user if found.
3. Group changes into logical commits (one purpose per commit). If everything is one change, make one commit.
4. For each group: `git add <specific files>` (never blindly `git add -A` when there are unrelated changes), then commit with a message:
   - Subject: `type(scope): summary` — types: feat, fix, refactor, perf, test, docs, build, ci, chore. Imperative, ≤ 72 chars, no trailing period.
   - Body (only when useful): WHY the change was made, not a restatement of the diff.
5. Show `git log --oneline -n <count>` at the end. Do NOT push unless the user asked ("$ARGUMENTS" containing "push" counts as asking).
