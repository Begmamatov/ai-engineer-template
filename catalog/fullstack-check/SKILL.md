---
name: fullstack-check
description: Coordinate Spring, React, PostgreSQL and the shared OpenAPI contract.
---
Read the active spec, its approved paths and contracts/openapi.json. Run ready before writing code.
Update the contract first, regenerate with npm --prefix frontend run generate and use the typed client.
Never hand-edit generated types. Test a valid response and an unavailable API. Run python3 tools/engine.py verify.
Report contract changes, migration impact and test evidence. Never delete an existing database volume.
