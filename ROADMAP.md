# AI Engineer • v0.7.1

[Release plan](#release-plan) · [Start here](#start-here) · [Work log](#work-log)

## Delivered work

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
| T25 | Done | T24 | Document release plans through v1.2 and link both guides |
| T40 | Done | T18, T20 | Spring Boot 4.2, approved dependencies and build settings, proof that Java tests ran, sample builds only in the template |

## Work log
Claude • T40 • profiles, tools/engine.py, .github/workflows/ci.yml, tests, README.md • Spring Boot 4.0.1 replaced because its free support ends on 2026-12-31. A changed lockfile, requirements file, .npmrc, vite.config.ts or .mvn setting makes base stale. Maven settings that skip or filter tests are caught from the test reports. Projects no longer build the template samples in CI. 83 unit tests passed locally. Framework builds run in CI.
Claude • T28 • tools/evaluate.py, tools/observations.py, tools/trials.py, tests, evals/README.md • First-pass rate, median duration, interventions, 95% intervals, results per task and an exact sign test. The conclusion stays insufficient below six tasks. Schema 2 adds interventions, schema 1 still works. Verified with synthetic records only. Missing for Done: T08 and an observed report.
Claude • T27, T08 preparation • tools/harness_claude.py, evals/experiment.claude.json, evals/support, tools/trials.py, tests/test_harness_claude.py, tests/test_trials.py • Claude Code connected to the paired runner and tested with a stand-in CLI. Claude Code 2.1.358 without credentials was recorded as an error with unavailable usage. Cases now contain the spec and commands that skills refer to. No model was called.
Claude • T06 • profiles/next.json, profiles/next, catalog/next-check, catalog/registry.json, tools/engine.py, tests/smoke_stacks.py, tests/test_engine.py, .gitignore, README.md, ROADMAP.md • A generated app passed lint, strict types, build and a Playwright test in Chrome. Bad lint, types, imports and UI behavior each stopped at the right step. The build leaves approved files unchanged. Vite, Spring and fullstack smoke tests, 66 unit tests, Semgrep, Trivy and the compatibility check passed locally. Passed in [CI](https://github.com/Begmamatov/ai-engineer-template/actions/runs/52476239640). npm reports that ESLint 9 is no longer supported. The React profiles use it too.
Claude • T27 • tools/trials.py, tests/test_trials.py, evals/cases, evals/graders, evals/experiment.example.json, evals/README.md, tools/python_quality.py, README.md, ROADMAP.md • Pairs, alternating order, isolation, external graders, timeouts, retries, unmatched pairs and the spending limit are covered by 13 tests with scripted agents. Nine deliberate defects in the runner were all caught. No model was called. Missing for Done: one observed pair with the owner's harness, provider and budget.
Claude • T07 • tests/smoke_python.py, tools/python_quality.py, .github/workflows/ci.yml, README.md, ROADMAP.md • Ruff, mypy, pip-audit and gitleaks each passed on a clean generated project and failed on a bad one. This exposed a defect: mypy stopped a plan-only Python PR because src/ was still empty. Fixed. 3 smoke tests and 50 unit tests passed locally. Passed in [CI](https://github.com/Begmamatov/ai-engineer-template/actions/runs/52476239640).
Claude • T26 • tools/observations.py, tools/evaluate.py, tools/python_quality.py, tests/test_observations.py, evals/README.md, README.md, ROADMAP.md • The timeout test failed first (evaluator: Invalid cost_usd), then passed. All 50 unit tests, Ruff, mypy and template CI passed locally. The report for evals/example.jsonl kept every earlier value. No observed runs yet.
Codex • T25 • ROADMAP.md and both README variants • 39 unique IDs, acyclic dependencies and valid local links. All 42 unit tests passed. Template CI and the synthetic evaluator example passed.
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

## Release plan

**Current version: v0.7.1.** The template can prepare session briefs, route skills and calculate paired metrics from supplied records. It does not collect live agent usage, coordinate multiple agents or deploy applications. The sections below describe future work. Paths marked **New** are proposed locations, not existing files.

| Version | Scope | Release evidence |
|---|---|---|
| [v0.8](#v08) | In progress · Agent evaluation | Reproducible observed comparison with failures included |
| [v0.9](#v09) | Planned · Multi-agent coordination | Two agents complete one task without conflicting writes |
| [v1.0](#v10) | Planned · Production readiness | Staging release, recovery drill and independent approval |
| [v1.1](#v11) | Proposed · Learning from defects | A reviewed fix prevents recurrence on a held-out case |
| [v1.2](#v12) | Proposed · Evidence-based routing | Measured benefit over the current router with a safe fallback |

### Start here

**Next implementation task: close T27, then T08.** The code is ready and both wait for the owner. Choose a model and a limit, then run one observed pair as described in [Run Claude Code](evals/README.md#run-claude-code). Review its patches and usage before starting T08. T08 has three cases. It needs at least six before the report can support a conclusion. T09 can proceed separately once the owner provides a disposable GitHub repository.

Use T IDs for template work and P IDs for application work. Keep status and ownership in this file. Choose a Planned task whose dependencies are Done. Prefer P0 (release blocker) over P1 (follow-up). Record the owner, touched paths and verification in the work log before editing. Mark a task Done only with evidence. For a blocked task, record the missing condition and the last verified result. Proposed tasks require an explicit decision to schedule them.

### Existing commitments

| ID | Status | Priority | Depends on | Acceptance criterion |
|---|---|---|---|---|
| T06 | Done | P0 | T04 | Deliver a separate Next.js profile with strict types, lint, build and browser tests. The existing Vite profile stays available. |
| T07 | Done | P0 | T04 | Verify Ruff, mypy, dependency and secret checks on a generated Python project with both passing and failing fixtures. |
| T08 | Planned | P0 | T06, T07, T27 | Compare quality, time, tokens and cost on identical tasks with and without skills. Retain the original stack prerequisites and report incomplete observations. Cases answer the engine.py commands with [a stand-in](evals/README.md#run-paired-trials). |
| T09 | Planned | P0 | T05 | On a disposable repository, prove a missing review or failing required check prevents merge. Confirm a reviewed, passing change can merge. Do not change the owner's live branch rules during the drill. |

### v0.8

**v0.8 · Agent evaluation and benchmarking**

**Goal.** Determine whether a particular skill improves a defined task family. Compare models in separate experiments. Do not claim a general winner from a single pair.

**Design.** A provider adapter imports redacted run records. A normalizer checks identity and accounting units. An independent grader supplies pass or fail. The existing evaluator pairs observations and produces a report. Keep raw records in ignored `evals/local/`. Publish only reviewed aggregates. Records follow [the observation format](evals/README.md#observation-format). [The runner](tools/trials.py) uses `evals/cases/` and `evals/graders/`. Use Python, JSONL and a separate Git repository for each attempt, because linked worktrees share branches and stashes.

| ID | Status | Priority | Depends on | Acceptance criterion |
|---|---|---|---|---|
| T26 | Done | P0 | T22, T24 | Define a versioned observation format. Preserve run ID, task, revision, prompt ID, model, harness, skill version, trial, budget, grader, outcome, latency, token units, USD source and evidence. Reject duplicates, mixed fixtures and invalid units. |
| T27 | In review | P0 | T26 | Run paired trials in clean worktrees with identical inputs and tool permissions. Alternate order. Use external graders. Keep failed attempts, retries and timeouts. Reject unmatched pairs. Stop at the agreed spending limit. |
| T28 | In review | P0 | T08 | Report sample size, pass rate, first-pass rate, regressions, lift in percentage points, median duration, token use, cost per success and human interventions. Expose missing data and uncertainty. Suppress unsupported rankings. |

**Tests and exit criteria.** Regression-test swapped arms, missing billing data, duplicate IDs, zero successes and a deliberately failing grader. Run the same frozen dataset twice and compare reports. Release only with a redacted observed report spanning a bug fix, a new feature and a refactor, plus reproduction instructions. Synthetic examples verify the tool only. Keep the current offline evaluator available if imports fail.

### v0.9

**v0.9 · Multi-agent coordination**

**Goal.** Let Claude Code, Codex and other compatible clients exchange tasks from their existing interfaces without a separate dashboard.

**Design.** A local coordinator owns atomic claims and an append-only event history. Start with SQLite on one host, Git worktrees for isolated edits and an optional MCP interface. Each message carries task ID, sender, recipient, correlation ID, base commit, expiry and a redacted payload. Treat messages as data. The coordinator links to the [handoff records](knowledge/README.md). It cannot issue approvals. **New** `tools/coordinator/`, `contracts/agent-message.schema.json`, `tests/coordination/`. Keep runtime databases outside tracked files.

| ID | Status | Priority | Depends on | Acceptance criterion |
|---|---|---|---|---|
| T29 | Planned | P0 | T24, T28 | Define lead, implementer and reviewer capabilities. Enforce one owner per active task using atomic leases. Reject competing claims and stale writes after reassignment. |
| T30 | Planned | P0 | T29 | Expose claim, ask, reply, status and handoff operations. Deduplicate repeated messages. Verify a client can resume after disconnect and correlate replies across two clients. Document unsupported session access. |
| T31 | Planned | P0 | T30, T09 | Isolate branches and worktrees, detect overlapping paths, collect test evidence and require independent review. Preserve uncommitted work after cancellation or a crash. |

**Tests and exit criteria.** Race two claims, expire a lease, replay a message, cancel mid-edit and reject a self-review. Demonstrate a question, reply, implementation and independent review across two real clients. Record a redacted event trace and matching Git revisions. If coordination fails, stop automated writes and resume using a manual handoff.

### v1.0

**v1.0 · Production readiness**

**Goal.** Release a tested application from a clean template copy and recover from a failed deployment. Start with the Spring Boot, React and PostgreSQL profile. Publish a support matrix for the other profiles.

**Design.** Build an immutable artifact once. Promote the same digest through staging and an owner-approved production step. Use GitHub Actions environments, scoped credentials, Flyway, PostgreSQL backups and OpenTelemetry. Separate the application's environment from template CI. **New** `infra/`, `runbooks/`, `.github/workflows/release.yml`, `tests/release/`. Keep deployment disabled until the owner configures a target and access.

| ID | Status | Priority | Depends on | Acceptance criterion |
|---|---|---|---|---|
| T32 | Planned | P0 | T31, T21 | Build from a clean copy. Record artifact digest, dependency inventory, scan results and migration plan. Reject failed checks, missing approval and any digest mismatch. |
| T33 | Planned | P0 | T32 | Define availability, latency, recovery time and data-loss targets with the owner. Demonstrate redacted traces, error alerts and a staging smoke test with a deliberate failure. |
| T34 | Planned | P0 | T33 | Restore a backup into an isolated database, verify record counts and integrity, then roll back the app or apply an approved forward migration. Measure recovery against the agreed targets. |
| T35 | Planned | P0 | T34 | Pilot a real application with an independent reviewer. Publish supported versions, setup, upgrade and rollback instructions, known risks, release notes and signed-off evidence. |

**Tests and exit criteria.** Run from a fresh clone, simulate missing secrets, a failed migration and an unhealthy rollout. Confirm no production write occurs during rehearsal. Verify staging uses the recorded artifact and the previous app remains compatible with the restored schema. Require a named owner, rollback decision and accepted recovery report. Publishing the template never authorizes production deployment.

### v1.1

**v1.1 · Proposed learning workflow**

**Goal.** Turn repeated, verified defects into reusable engineering improvements. Keep project-specific knowledge separate from shared standards.

**Design.** A redacted incident record links a reproducer to its root cause, proposed change, before-and-after results and reviewer. Prefer a deterministic test for a code defect, a validator for a rule, a skill for a repeated procedure or documentation for missing knowledge. **New** `learning/cases/`, `tools/learning.py`, `tests/learning/`. Reuse the existing skill catalog and paired evaluator.

| ID | Status | Priority | Depends on | Acceptance criterion |
|---|---|---|---|---|
| T36 | Proposed | P1 | T35 | Deduplicate incidents and reproduce one failure from a sanitized fixture. Reject records containing private source material or missing provenance. |
| T37 | Proposed | P1 | T36, T28 | Generate a reviewable proposal with a regression test, affected profiles, version change and rollback steps. Demonstrate the fix on a second unseen case without degrading existing checks. |

**Tests and exit criteria.** Reject duplicate cases, contaminated evaluation data and unreviewed edits. Show a failed baseline, passing fix and successful revert in a temporary copy. Only a human-reviewed change may enter the shared template. Never automatically rewrite active project instructions.

### v1.2

**v1.2 · Proposed evidence-based routing**

**Goal.** Use measured task outcomes to recommend a compatible skill or agent while preserving the deterministic [skill router](tools/registry.py).

**Design.** Filter by profile, permissions, availability and budget before scoring. Evaluate version-matched, recent observations against a held-out task set. Start in shadow mode, recording recommendations without changing execution. **New** `routing/policy.json`, `tools/recommend.py`, `tests/routing/`. Record candidate exclusions, selected versions, sample size and fallback reason.

| ID | Status | Priority | Depends on | Acceptance criterion |
|---|---|---|---|---|
| T38 | Proposed | P1 | T37, T19 | Predeclare minimum sample size, freshness window, quality floor and cost limit. Exclude incompatible candidates. Return the current deterministic selection when observations are sparse, stale, tied or unavailable. |
| T39 | Proposed | P1 | T38 | Compare shadow recommendations against the current router on unseen tasks. Show quality, time, cost and regressions by task type. Require owner review before enabling and confirm one-step rollback. |

**Tests and exit criteria.** Test cold start, provider outage, a changed model version, conflicting permissions and exhausted budget. Use the baseline whenever it is eligible and evidence is insufficient. If no eligible option remains, stop and report why. Release only after meeting the predeclared criteria without a critical regression.

### Verification for every release

Run these existing commands from a clean template checkout with the required runtimes. Use generated application copies for profile-specific verification. Planned tool paths above are not runnable commands yet.

```sh
python3 -m unittest discover -s tests
python3 tools/engine.py ci
python3 tools/evaluate.py evals/example.jsonl
```

For each release, attach the commit, exact commands, CI links, negative test results, unresolved risks and rollback steps to the work log. Update both README variants and verify internal links, task dependencies and migration instructions. Preserve old IDs when reopening work. Advance the version only after all P0 tasks in that release pass and the owner accepts the evidence.
