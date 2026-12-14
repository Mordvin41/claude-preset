---
name: plan
description: Research the codebase and write an implementation plan for a feature or change into PLAN.md before any code is written. Use for large or risky tasks, or when the user says "спланируй", "plan".
disable-model-invocation: true
---

# Plan

Task: $ARGUMENTS

Do NOT write production code in this step.

1. Explore the relevant code (use the Explore subagent for broad searches). Identify the files, modules, data flow and existing patterns involved.
2. If a requirement is genuinely ambiguous and changes the design, ask up to 3 focused questions first.
3. Write `PLAN.md`:
   - **Goal** and non-goals.
   - **Approach** — chosen design and why; alternatives rejected in one line each.
   - **Steps** — numbered, each small and verifiable, with files to touch.
   - **Testing** — how each step is verified.
   - **Risks** — migrations, breaking changes, performance, security.
4. Show a short summary and wait for approval. After approval, implement step by step, checking items off in PLAN.md.
