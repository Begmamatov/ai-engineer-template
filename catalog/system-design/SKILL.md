---
name: system-design
description: Plan a feature or select a stack before implementation.
---
Read vision, current decisions and the active spec. Trace one request from UI to storage.
Compare two approaches on cost, failure recovery and latency. Record the chosen boundary and a condition for revisiting it.
Example: a retry must reuse the same order ID. If the owner has not specified retention, mark it unresolved.
Return an ADR, an acceptance test and a list of affected paths. Do not write product code. Run python3 tools/engine.py plan.
