# AI Engineer Template · 0.1.0

[O‘zbekcha README](https://github.com/Begmamatov/ai-engineer-template/blob/uz/README.md)

Start each project with a decision record, a testable specification and a human review. The template selects skills and checks for your project type and language.

## Start a project

Choose **Use this template** on GitHub. Run commands from the root of your new repository. Use Python 3.13 and Node.js 22 or later. The template tests use both runtimes. No third-party packages are required.

1. Complete the [product vision](docs/vision.md). Name the user, problem, primary workflow, MVP boundaries and a measurable outcome.
2. Compare two options in the [stack decision](docs/decisions/001-stack.md). Consider cost, maintenance, team experience and evidence from a small experiment. Label assumptions.
3. Select one supported combination. If none fits, add and test a profile first.

| Project | Stack marker | Architecture marker | Required checks |
|---|---|---|---|
| api | [python] or [javascript] | [modular] | Layer imports, syntax and tests |
| cli | [python] or [javascript] | [simple] | Syntax and tests |
| web | [javascript] | [simple] | ESM syntax and Node tests |

For example, initialize a Python API once with this command.

```sh
python3 tools/engine.py init MyService api python
```

4. Complete the [architecture](docs/architecture.md), [architecture decision](docs/decisions/002-architecture.md) and generated `specs/001/spec.md`. Include the corresponding bracketed marker in each decision. Write at least 15 characters per section and replace every TODO.
5. Check the folders, decisions, profile settings and skill copies.

```sh
python3 tools/engine.py plan
```

6. The project owner reviews the trade-offs, recovery plan and acceptance tests. Once satisfied, replace Owner with your name and run the following commands.

```sh
python3 tools/engine.py approve Owner
python3 tools/engine.py ready
```

7. After `PASS ready`, write tests and implement the feature. For an API, put business rules in `src/domain`, use cases in `src/application` and external integrations in `src/adapters`. Domain code must not import application or adapter code. Application code must not import adapters. CLI and web projects use `src` directly. Use `checks/test_*.py` for Python tests and `checks/*.test.mjs` for Node tests. Save JavaScript as `.mjs`.

```sh
python3 tools/engine.py verify
python3 -m unittest discover -s tests
```

8. Commit `approval.json`. In the pull request, list acceptance criteria, evidence, remaining risks and rollback steps. CI runs `verify` after initialization. It will fail until the project contains source code and passing tests.

## First prompt for your agent

> Read AGENTS.md. My idea is … . Identify the user and MVP scope, then compare two stacks. After I choose, initialize the profile, prepare the documents and first spec, and show me the plan check results. Leave approval to me. Stop before implementation.

## Limits

The approval hash detects changes. It cannot authenticate the reviewer or prevent file edits. Configure required reviews and checks on your Git host to protect merges. The validator checks document structure. A human must assess the content. Python AST checks and JavaScript import patterns cover common dependencies but can miss aliases and dynamic imports. The web profile has no browser test.

## Extend the template

Open a new ID in the [roadmap](ROADMAP.md). Start with a failing example, then add the rule, skill and check. Use `profiles/` for supported project types and tools, `catalog/` for skill sources, `tools/engine.py` for validators and `templates/` for required headings. New languages need a validator and a CI runtime. Update the [skill catalog](SKILLS.md) and [agent instructions](AGENTS.md). Use a separate P prefix for product tasks in ROADMAP.md.
