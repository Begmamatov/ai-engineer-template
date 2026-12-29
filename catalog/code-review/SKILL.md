---
name: code-review
description: Review the active change independently against the approved specification.
---
Read the diff, files.txt and acceptance criteria. Map each change to a requirement.
Check shared-file edits, deletions, error handling and changes to validators. Run python3 tools/engine.py verify.
Example: verify a retry returns one result. Flag a missing duplicate-request test with file and line.
Return findings ordered by impact, reproduction steps, verification evidence and untested risks. Do not self-approve.
