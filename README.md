# AI Engineer Template · 0.7.1

[O‘zbekcha README](https://github.com/Begmamatov/ai-engineer-template/blob/uz/README.md)

Start each project with a decision record, a testable specification and a human review. The template selects skills and checks for your project type and language.

[Release plan](ROADMAP.md#release-plan) · [Next task](ROADMAP.md#start-here) · [v0.8](ROADMAP.md#v08) · [v0.9](ROADMAP.md#v09) · [v1.0](ROADMAP.md#v10) · [Proposals](ROADMAP.md#v11)

## Resume work in another agent

After initialization, run `python3 tools/engine.py context 001 plan`. For a monorepo frontend fix use `python3 tools/engine.py context 001 bug --area frontend --budget 8000`. This prepares a brief with approval status, selected skills, relevant documents and the last matching handoff.

Before switching tools, record the work and the next step:

```sh
python3 tools/engine.py handoff 001 --done "Reviewed the API" --next "Add error tests" --evidence "Tests pending"
python3 tools/engine.py context 001 review
```

Use the same spec and area in both sessions. The default budget is 12,000 UTF-8 bytes. The brief does not grant approval. See [project knowledge](knowledge/README.md) for notes, conflicts, freshness checks and privacy limits.

## Engineering checks and skill experiments

- Maven verify runs Checkstyle, ArchUnit and high-priority SpotBugs checks in Spring and fullstack projects. Keep tools/java and tools/checkstyle.xml alongside the generated project.
- Fullstack uses Flyway. Add a new versioned SQL file under backend/src/main/resources/db/migration instead of editing a published file. The starter test checks the migration history in disposable PostgreSQL.
- Run `python3 tools/compat.py origin/main` against a fetched baseline before merging. CI compares the PR base or preceding push. The check flags removed routes, selected parameter and schema changes, and edits to existing SQL migrations. Shared schema changes require review even when additive. This is a conservative subset of OpenAPI compatibility.
- The scan job runs three local Semgrep rules and Trivy secret and configuration scans. Review the rules before extending the scope. Require scan and verify in repository settings to enforce merge checks.
- Run `python3 tools/evaluate.py evals/example.jsonl` for a **synthetic** paired report. See the [experiment protocol](evals/README.md) for recording real measurements. No paid calls are made.
- Run `python3 tools/observations.py FILE` to check recorded runs before reporting them. The [versioned format](evals/README.md#observation-format) keeps failures, retries and timeouts. Usage that was not recorded is null in the record and in the report, never zero.
- Run `python3 tools/trials.py evals/experiment.example.json offline-check` to try [paired trials](evals/README.md#run-paired-trials) without a model. Each attempt gets a clean repository and an external grader. Failures, retries and timeouts are kept, and the run stops at the spending limit. Observed runs need a person to confirm the limit. [Claude Code](evals/README.md#run-claude-code) is connected and ready for a first paid pair.
- The [report](evals/README.md#read-the-report) shows sample size, uncertainty and missing data. It names a better or worse skill only when at least six tasks support it.

## Quality checks and skill selection

After initialization, run `python3 tools/engine.py skills plan`. For a monorepo frontend bug use `python3 tools/engine.py skills bug --area frontend`. The [skill guide](SKILLS.md) explains the four tasks, versions and dependency checks.

Spring and fullstack share Java layer checks. React, Next.js and fullstack run ESLint, Hooks checks and strict TypeScript. Fullstack validates OpenAPI before generating types. For the Python CI checks, install `python3 -m pip install -r tools/quality.txt` in a virtual environment and run `python3 tools/python_quality.py`. Python projects with requirements.txt also run pip-audit. To see each check pass and fail on a generated project, install gitleaks and run `python3 -m unittest discover -s tests -p smoke_python.py` in the same environment.

These instructions target new projects. For an existing project, try the new template in a separate copy, compare the generated configs and skill copies, update the lockfile and review the resulting changes before renewing approvals. Do not reinitialize a live project. Version 0.7.1 covers more files with base, so every existing project needs a new base approval.

## Spring Boot + React monorepo

Use a fresh copy with Python 3.13, Java 21, Maven 3.9, Node 24 and Docker Compose v2+. Run from the repository root.

```sh
python3 tools/engine.py init MyApp fullstack fullstack
npm --prefix frontend install
```

Complete docs/vision.md, docs/architecture.md, the two decisions and specs/001/spec.md. Use [fullstack] and [monorepo] as the decision markers. Review the proposed paths in specs/001/files.txt. The initial example displays the PostgreSQL database name. The owner runs both approval commands interactively, confirming base and 001 in turn.

```sh
python3 tools/engine.py plan
python3 tools/engine.py approve base Owner
python3 tools/engine.py approve 001 Owner
python3 tools/engine.py ready
python3 tools/engine.py starter
```

Run starter once. It refuses to overwrite files. Set DB_PASSWORD in a private .env file. For a fresh project without one, use the following command once.

```sh
(umask 077; set -C; echo "DB_PASSWORD=$(openssl rand -hex 24)" > .env)
python3 tools/engine.py verify
docker compose up -d
```

Open http://127.0.0.1:8080 after startup. Nginx serves the Vite build and proxies /api/ to Spring Boot. Only the web port is published. Stop with `docker compose down` to retain database data. Keep the same password for that volume. For rebuilds, stop Compose first, verify and start again.

Edit contracts/openapi.json first. Run `npm --prefix frontend run generate` to regenerate frontend/src/generated/api.ts. The openapi-fetch client uses those generated types. Commit the lockfile and generated types. Contract or framework configuration changes require fresh base approval. Use a separate numeric spec and files.txt for new features. CI checks the starter in Chrome with a disposable database. Replace the demo endpoint before deployment.

## Start a project

Choose **Use this template** on GitHub. Run commands from the root of your new repository. Use Python 3.13 and Node.js 24. The template tests use both runtimes. Framework builds also require Maven Central and npm access. Use Java 21, Maven 3.9 and Node 24 (npm 11) for the full suite.

1. Complete the [product vision](docs/vision.md). Name the user, problem, primary workflow, MVP boundaries and a measurable outcome.
2. Compare two options in the [stack decision](docs/decisions/001-stack.md). Consider cost, maintenance, team experience and evidence from a small experiment. Label assumptions.
3. Select one supported combination. If none fits, add and test a profile first.

| Project | Stack marker | Architecture marker | Required checks |
|---|---|---|---|
| api | [spring] | [modular] | Java 21, Spring Boot 4.2, JUnit, Maven clean verify |
| web | [react] | [simple] | Strict TypeScript, Vitest, Vite build |
| web | [next] | [simple] | ESLint, strict TypeScript, Next.js build, Playwright in Chrome |
| api | [python] or [javascript] | [modular] | Layer imports, syntax and tests |
| cli | [python] or [javascript] | [simple] | Syntax and tests |
| web | [javascript] | [simple] | ESM syntax and Node tests |

### Framework quick start

Use a separate template copy for each app. Choose **one** initialization command per copy.

- Spring Boot API: `python3 tools/engine.py init MyApi api spring`. Use `src/main/java/example/App.java` and `src/test/java/example/AppTest.java` in files.txt. Put domain, application and adapters packages below your application package. Use Java imports on separate lines. Maven runs JUnit and builds the executable JAR in target/.
- React web: `python3 tools/engine.py init MyWeb web react`. Run `npm install` and commit package-lock.json. List `src/main.tsx`, `src/components/App.tsx` and `checks/App.test.tsx` in files.txt. Mount to #root. Use `npm run dev` for local development. Add an optional `vite.config.ts` at the root for aliases, plugins or a proxy. In the monorepo it goes in `frontend/`.
- Next.js web: `python3 tools/engine.py init MySite web next`. Run `npm install` and commit package-lock.json. List `src/app/layout.tsx`, `src/app/page.tsx` and at least one browser test such as `checks/home.spec.ts` in files.txt. Write route folders such as `src/app/orders/[id]/page.tsx` as they are. `verify` builds the app and tests that build in your installed Chrome on port 3100. Set PORT to use another one. Next.js collects anonymous usage data unless you set NEXT_TELEMETRY_DISABLED=1.

Choose [react] for a client-only app served as static files. Choose [next] when you need server rendering or server routes and can run Node in production.

Initialization creates configuration and empty source folders. Follow steps 4–8 before implementing features. The [build examples](tests/smoke_stacks.py) show working source and tests. Run `python3 -m unittest discover -s tests -p smoke_stacks.py` for all three builds in temporary projects. It needs Chrome for the Next.js tests. The Vite React tests render static markup without a browser. The Java import check is a convention check, not a full dependency analysis.

Alternatively, initialize a Python API.

```sh
python3 tools/engine.py init MyService api python
```

4. Complete the [architecture](docs/architecture.md), [architecture decision](docs/decisions/002-architecture.md) and generated `specs/001/spec.md`. Include the corresponding bracketed marker in each decision. Write at least 15 characters per section and replace every TODO.
   List every planned source and test file in `specs/001/files.txt`, one exact repository path per line. For the Python API example:

   ```text
   src/domain/core.py
   checks/test_core.py
   ```

   For JavaScript, use paths such as `src/domain/core.mjs` and `checks/core.test.mjs`. For a CLI or web project, omit `domain/`. Use unique sections with at least three distinct words. For feature 002, copy `templates/spec.md` to `specs/002/spec.md` and create its own `files.txt`. Use numeric IDs of at least three digits.

5. Check the folders, decisions, profile settings and skill copies.

```sh
python3 tools/engine.py plan
```

6. At each interactive approval prompt, type the scope shown (`base`, then `001`). The project owner reviews the trade-offs, recovery plan and acceptance tests. Once satisfied, run these commands yourself in a terminal, with your name in place of Owner.

```sh
python3 tools/engine.py approve base Owner
python3 tools/engine.py approve 001 Owner
python3 tools/engine.py ready
```

`base` covers `docs/`, `project.json`, the selected profile, framework configuration and dependencies: `package-lock.json`, `requirements*.txt`, `.npmrc`, `vite.config.ts` and Maven settings in `.mvn/`. Run `npm install` before you approve base. Adding or updating a dependency needs a new base approval. Each spec has its own approval, so adding or editing a spec does not invalidate `base`.

7. After `PASS ready`, write tests and implement the feature. For a Python or JavaScript API, put business rules in `src/domain`, use cases in `src/application` and external integrations in `src/adapters`. Domain code must not import application or adapter code. Application code must not import adapters. CLI and web projects use `src` directly. Use `checks/test_*.py` for Python tests and `checks/*.test.mjs` for Node tests. Save JavaScript as `.mjs`. CI installs Python packages from `requirements.txt` and Node packages from `package-lock.json`.

```sh
python3 tools/engine.py verify
python3 -m unittest discover -s tests
```

8. Commit `approvals/`. In the pull request, list acceptance criteria, evidence, remaining risks and rollback steps. CI detects the stage: it checks documents while there is no code, and requires approvals and `verify` once there is.

Run `python3 tools/engine.py ready --path src/domain/core.py` before editing a file. Run `python3 tools/engine.py ci` to reproduce the project stage locally. Template tests require macOS or Linux (PTY). For a v0.1 project, replace the old approval.json with fresh base and spec approvals after listing existing source and test paths. Review all changed standards before upgrading.

The approved file lists are combined. Drafts may coexist with approved features. New files outside the approved lists fail validation. Reviewers must check changes within shared files and deletions against the active spec. The gate does not infer feature intent.

## Rule codes

| Code | Meaning |
|---|---|
| SCOPE-01 | A source or test path has no current approval |
| ARCH-01 | A lower layer imports a higher one |
| ARCH-02 | Dynamic import inside domain or application |
| ARCH-03 | Domain imports a module outside the profile's `domain_allow` list |
| JAVA-01 | Maven finished without running the architecture test or the project tests |
| CODE-01 | Code outside `src`, `checks`, `tools` and `tests` |
| CODE-02 | A file type in `src` that the profile does not check |

## First prompt for your agent

> Read AGENTS.md. My idea is … . Identify the user and MVP scope, then compare two stacks. After I choose, initialize the profile, prepare the documents and first spec, and show me the plan check results. Leave approval to me. Stop before implementation.

## Limits

The approval hash detects changes. It cannot authenticate the reviewer. `approve` requires an interactive terminal, and `.claude/hooks/guard.py` blocks unapproved code and edits to the standards inside Claude Code. Shell matching is a heuristic and other agents do not run this hook. Configure required reviews and checks on your Git host to protect merges. The validator checks document structure. A human must assess the content. JavaScript imports are matched by pattern, so unusual syntax can be missed. The [react] and [javascript] web profiles have no browser test.

## Extend the template

Open a new ID in the [roadmap](ROADMAP.md). Start with a failing example, then add the rule, skill and check. Use `profiles/` for supported project types and tools, `catalog/` for skill sources, `tools/engine.py` for validators and `templates/` for required headings. New languages need a validator and a CI runtime. Update the [skill catalog](SKILLS.md) and [agent instructions](AGENTS.md). Use a separate P prefix for product tasks in ROADMAP.md.
