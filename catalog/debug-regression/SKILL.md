---
name: debug-regression
description: Use for bug fixes.
---
# Bug fixes
Read the current spec, project profile and relevant diff.
Stay within the current task. Do not write code during planning.
Reproduce the failure, write a failing test and fix the cause.

Example — The test fails before the fix and passes afterward. If reproduction fails, label any explanation as a hypothesis.

Report the criteria, evidence and any gaps in verification.
Run python3 tools/engine.py ready before coding and python3 tools/engine.py verify afterward.
