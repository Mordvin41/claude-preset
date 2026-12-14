---
name: commit
description: Create clean git commits from the current changes - reviews the diff, splits unrelated changes into separate logical commits, writes Conventional Commit messages, pushes when appropriate. Use when the user says "commit", "закоммить", "сделай коммит", and on your own after finishing a logical step of work.
---

# Commit

1. Run `git status` and `git diff` (staged and unstaged). If on `main`/`master` and this is a sizeable feature, create a branch first (`feat/...`, `fix/...`).
2. Check the diff for things that must not be committed: secrets, `.env`, debug prints, large binaries, unrelated junk. Stop and tell the user if found.
3. Group changes into logical commits (one purpose per commit). If everything is one change, make one commit.
4. For each group: `git add <specific files>` (never blindly `git add -A` when there are unrelated changes), then commit with a message:
   - Subject: `type(scope): summary` — types: feat, fix, refactor, perf, test, docs, build, ci, chore. Imperative, ≤ 72 chars, no trailing period.
   - Body (only when useful): WHY the change was made, not a restatement of the diff.
5. Push if a remote exists and the work reached a meaningful point (or "$ARGUMENTS" mentions push); use `git push -u origin <branch>` for a new branch. Never force-push on your own. If "$ARGUMENTS" says "no push"/"без пуша" — do not push.
6. Show `git log --oneline -n <count>` at the end.
