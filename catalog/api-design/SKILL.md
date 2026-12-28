---
name: api-design
description: Use for API contracts.
---
# API contracts
Read the current spec, project profile and relevant diff.
Stay within the current task. Do not write code during planning.
Specify requests, responses, permissions, retries and errors. Keep the domain independent of external adapters.

Example — Creation returns 201. An unauthenticated request returns 401.

Report the criteria, evidence and any gaps in verification.
Run python3 tools/engine.py ready before coding and python3 tools/engine.py verify afterward.
