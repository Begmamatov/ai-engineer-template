---
name: node-check
description: Use for JavaScript ESM changes.
---
# JavaScript ESM changes
Read the current spec, project profile and relevant diff.
Stay within the current task. Do not write code during planning.
Use node:test and node:assert/strict in checks/*.test.mjs. Await asynchronous calls.

Example — A valid request resolves. Check failures with assert.rejects.

Report the criteria, evidence and any gaps in verification.
Run python3 tools/engine.py ready before coding and python3 tools/engine.py verify afterward.
