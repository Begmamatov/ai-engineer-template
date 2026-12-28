---
name: cli-design
description: Use for CLI interfaces.
---
# CLI interfaces
Read the current spec, project profile and relevant diff.
Stay within the current task. Do not write code during planning.
Define arguments, stdout, stderr and exit codes.

Example — Valid arguments produce exit code 0. Invalid arguments produce a nonzero exit code.

Report the criteria, evidence and any gaps in verification.
Run python3 tools/engine.py ready before coding and python3 tools/engine.py verify afterward.
