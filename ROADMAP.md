# AI Engineer • v0.7.0
| ID | Status | Depends on | Acceptance criterion |
|---|---|---|---|
| T01 | Done | — | Record evidence for product, stack and architecture decisions |
| T02 | Done | T01 | The profile selects folders, skills and checks |
| T03 | Done | T02 | Reject missing approval, stale decisions and invalid projects |
| T04 | Done | T03 | Run CI and test temporary projects |
| T05 | Done | T04 | Verify the public GitHub template URL |
| T10 | Done | T05 | English main branch with a link to the original Uzbek README on uz |
| T11 | Done | T05 | Approve base and each spec separately |
| T12 | Done | T11 | CI separates plan and code stages, installs dependencies and scans for secrets |
| T13 | Done | T11 | Hook blocks unapproved code and agent self-approval |
| T14 | Done | T05 | Failing examples cover ARCH-01 to ARCH-03, CODE-01 and CODE-02 |
| T15 | Done | T11, T14 | Enforce approved file lists in local checks and CI |
| T16 | Done | T15 | Spring Boot API and React TypeScript web profiles pass clean build tests |
| T17 | Done | T16 | Fullstack profile, generated client and PostgreSQL integration smoke test |
| T18 | Done | T17 | Apply Java boundaries to both stacks, lint React, check Python and contracts |
| T19 | Done | T18 | Validate versioned skills, resolve dependencies and route by task |
| T20 | Done | T18 | Java bytecode, style, bug and migration checks |
| T21 | Done | T18 | Baseline contract regression and security scans |
| T22 | Done | T19 | Offline paired evaluator with independent fixtures |
| T23 | Done | T19 | Bounded context by spec, task and area, with decisions and approvals |
| T24 | Done | T23 | Source-linked knowledge, handoff history and freshness checks |

## Work log
Codex • T23–T24 • tools, tests, agent instructions, knowledge and guides • 42 local tests passed, including 9 session, isolation and freshness checks
Codex • T20–T22 • 33 local tests passed. Java, Flyway, Chrome and repository scans passed in [CI](https://github.com/Begmamatov/ai-engineer-template/actions/runs/52454722260). T08 still requires measured runs.
Codex • T20–T22 • profiles, tools, tests, CI, guides • regression suite, clean builds and paired fixtures
Codex • T18–T19 • engine, profiles, skills, tests, CI, guides • regression tests and live framework builds
Codex • T17 • profiles, engine, guard, skills, tests, workflow and guides • template suite and Docker smoke.
Codex • T16 • profiles, catalog, engine, tests, CI and guides • run template and stack tests.
React build • Use Node 24 with npm 11 after npm 10.9.9 failed while resolving the dependency tree.
Codex • T15 • tools, hooks, tests, docs, CI • 18 local tests passed, including the draft 002 regression and both CLI profiles.
Codex • T01–T04 • docs, profiles, catalog, tools, tests, .github • python3.13 -m unittest discover -s tests

T01–T04 • All five local tests passed. Fixed a Python cache regression.

T05 • Verified Public template and Use this template at https://github.com/Begmamatov/ai-engineer-template.

T10 • Codex • Translate root documents, templates, skills, validators and tests. Verify with the template suite and compare the Uzbek README against its original revision.

## Upcoming releases
| ID | Status | Depends on | Acceptance criterion |
|---|---|---|---|
| T06 | Planned | T04 | Strict type checking, lint, build and browser tests for TypeScript and Next.js |
| T07 | In review | T04 | Ruff, mypy, dependency and secret checks for Python |
| T08 | Planned | T06, T07 | Compare quality, time, tokens and cost on identical tasks with and without skills |
| T09 | Planned | T05 | Test a protected merge with required review and CI |
