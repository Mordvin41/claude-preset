---
name: tdd
description: Implement a feature or bugfix with strict test-driven development (red → green → refactor). Use when the user asks for TDD or says "через тесты".
---

# TDD

Task: $ARGUMENTS

1. Find the test framework and conventions; find how to run a single test fast.
2. **Red**: write the smallest test(s) describing the desired behaviour (or reproducing the bug). Run them and confirm they FAIL for the right reason. Show the failure.
3. **Green**: write the minimal production code to make them pass. Do not touch the tests to make them pass. Run them.
4. **Refactor**: clean up code and tests while keeping them green. Run the full related suite.
5. Repeat for the next slice of behaviour until the task is done.

Finish with: list of tests added, final test run summary.
