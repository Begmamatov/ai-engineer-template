# Paired skill evaluation

Run `python3 tools/evaluate.py evals/example.jsonl` from the repository root. The example is entirely synthetic. There is one win and one regression. The file tests arithmetic and is not a measured result.

## Collect observations

1. Pick a skill version from catalog/registry.json. Freeze a task set, a starting revision, a prompt and independent acceptance tests. Keep grader code outside the agent workspace.
2. Use two clean worktrees per trial. Make the skill available only in the with arm. Keep the same model, harness version, tool permissions, budget, instructions and other skills. Alternate which arm runs first. Do not share sessions.
3. Run the same grader in both worktrees. Record failures and timeouts as failed trials. Save a unique run_id and a redacted evidence reference. Use token usage and USD from the same accounting source. Write null for usage you did not receive. Never write zero for it.
4. Copy the JSONL field layout from observations.example.jsonl into evals/local/results.jsonl. Set dataset to observed. Keep trial IDs, prompt IDs and budget strings consistent within a pair. Use separate files for different models, budgets or skill versions.
5. Run `python3 tools/observations.py evals/local/results.jsonl` to check the records, then `python3 tools/evaluate.py evals/local/results.jsonl`. Compare the percentage-point lift, wins, regressions, tokens and USD, median seconds, and total spend divided by successes. Zero successes produce null for cost per success. See [how to read the report](#read-the-report).

## Run paired trials

`tools/trials.py` does steps 2 to 5 for the cases in this folder. Try it without a model first:

```sh
python3 tools/trials.py evals/experiment.example.json offline-check
```

The example command does nothing, so all six attempts fail and usage is unavailable. That is the expected result. Results go to a new folder in evals/local/, which Git ignores.

| File in evals/local/NAME | Content |
|---|---|
| attempts.jsonl | Every attempt, written as soon as it ends |
| observations.jsonl | Complete pairs only. Use this file with tools/evaluate.py |
| RUN_ID/output.txt, RUN_ID/changes.patch | Raw output and the changed files. Review them before sharing |

**Cases.** A case is `evals/cases/NAME/prompt.md`, the starting files in `evals/cases/NAME/start/` and a grader in `evals/graders/NAME.py.in`. The `.in` suffix is removed from the starting files. A grader gets the worktree path as its only argument and prints `{"passed": true}` or `{"passed": false}`. Anything else stops the experiment, so a broken grader never counts as a failed trial. The three cases cover a bug fix, a new feature and a refactor.

**Project files.** Catalog skills refer to the spec, the project profile and `tools/engine.py`. Both arms therefore start with specs/001 (the prompt and a file list), project.json and a [small stand-in](support/tools/engine.py.in) for the engine. Its `ready` always passes. Its `verify` checks syntax and runs the tests in checks/. It has no approvals or layer rules, so these cases measure the advice in a skill and not the approval workflow. The full engine cannot be used here: it requires every skill of the profile to be installed, which would give the measured skill to both arms.

**Harness.** `command` is a list of arguments and runs without a shell in the worktree. The prompt arrives on standard input. The harness may write `{"tokens": 1200, "token_unit": "total", "cost_usd": 0.02, "cost_source": "billed"}` to the path in `TRIAL_USAGE`, once, when the numbers are final. Fields it leaves out stay unavailable. A nonzero exit code is recorded as an error. In `command`, `{root}/` stands for this repository and `{model}` for the model. Put tool permissions in the command or in a script it names with `{root}/`. A digest of both becomes part of the harness label, so files from different setups cannot be mixed. Write the version of the agent into `harness`, for example `claude-code 2.1.358`.

**Isolation.** Each attempt starts from the same commit in its own repository, with an empty home folder, a private temporary folder and only the variables named in `pass_env`. Linked Git worktrees are not used, because they share branches and stashes. The measured skill is installed only in the with arm. Skills it requires go to both arms. The skill folders are removed before grading, so the grader cannot tell the arms apart. The order of the arms alternates for each task from one trial to the next.

**Spending.** A pair starts only if `reserve_usd` for all of its possible attempts still fits in `limit_usd`. An attempt without a reported cost counts as `reserve_usd` towards the limit and stays null in the record. The runner sees the cost after an attempt ends, so set `reserve_usd` above the most one attempt can cost and set a limit at the provider too. An observed experiment prints the command and the limit and starts only after a person types the limit in a terminal. Fixture experiments cannot pass credentials.

**Not covered.** The harness and the code it writes run as your user and can read your files and use the network. Use a disposable machine or container for real runs. The report shows the effect of having the skill available. It does not record whether the agent opened it.

## Run Claude Code

[harness_claude.py](../tools/harness_claude.py) connects the runner to `claude -p`. [experiment.claude.json](experiment.claude.json) runs one pair of the bug-fix case. This makes paid calls, so the owner starts it:

```sh
export ANTHROPIC_API_KEY=...
python3 tools/trials.py evals/experiment.claude.json first-pair
```

1. Set `model` and add the version from `claude --version` to `harness`.
2. Agree on `limit_usd`, and set a spending limit for the key at the provider. `--max-budget-usd` stops one attempt, but Claude Code can pass it slightly. Keep `reserve_usd` above it.
3. Type the limit when asked. The runner then starts at most two attempts.
4. Read both changes.patch files and compare the estimated cost with the provider's usage page. Then add tasks and trials.

The key is passed because each attempt has an empty home folder, without your sign-in. The agent can edit files, load skills and run `python3`, and Python can do anything your user can. The harness does not use `--bare`, because that mode hides the measured skill. Tokens are totals over all models, including subagents and cache reads. Cost is Claude Code's own estimate and is recorded as `estimated`. A run that reports zero tokens is recorded as unavailable.

## Read the report

| Field | Meaning |
|---|---|
| pairs, tasks | Sample size, and the wins and regressions of each task |
| success_pct, success_95pct | Pass rate after retries with its 95% Wilson interval. Repeated trials of one task make the interval too narrow |
| first_pass_pct | Pass rate of the first attempts |
| lift_pp | Difference between the pass rates in percentage points |
| median_seconds, interventions | Time per trial including retries, and how often a person stepped in |
| unavailable | Trials for which a value was not recorded |
| p_value, conclusion, reason | An exact sign test over tasks. The conclusion is better, worse or insufficient |

Each task counts once in the test, however many trials it has. Six tasks that all point the same way are the minimum for a conclusion. The three shipped cases can therefore only give a descriptive report. Synthetic data never gets a conclusion. A conclusion covers pass rates on the recorded tasks. It does not rank models, speed or cost.

## Observation format

Each line of a results file is one attempt with `"schema": 2`. Schema 1 has no interventions field and is still accepted. All fields are required and unknown fields are rejected, so transcripts and prompts stay out of the file. [observations.example.jsonl](observations.example.jsonl) is synthetic. It shows a timeout without usage and a retry.

| Fields | Rule |
|---|---|
| dataset, model, harness, skill, version, budget | The same in the whole file. dataset is fixture or observed |
| task, revision, prompt_id, grader | One revision, prompt and grader per task |
| run_id | Unique |
| trial, arm, attempt | arm is without or with. Attempts count from 1. A pass is always the last attempt |
| outcome | passed or failed from the grader, timeout or error from the harness. Only passed counts as a success |
| seconds | Wall-clock duration above zero, also for a timeout |
| tokens, token_unit | total counts input, cached input and output. uncached leaves out cache reads. Use null with unavailable |
| cost_usd, cost_source | billed comes from the provider's usage record. estimated comes from a price list or a client. Use null with unavailable |
| interventions | How often a person helped during the attempt, or null if nobody counted. The runner writes 0, because nobody can answer the agent |
| evidence | A redacted reference such as a local run folder. Credentials are rejected |

A trial adds up the seconds, tokens and USD of all its attempts. If one of them is unavailable, the total, the mean for that arm and the cost per success are null. The `unavailable` counts in the report show how many trials are affected. Different token units or cost sources cannot share a file. The older layout in example.jsonl, without schema, still works.

The report checks matching metadata and consumes the recorded grader verdicts. It does not validate receipts or execute models. Inspect regressions and repeat enough independent tasks before adopting a change. Do not infer a general improvement from one pair.
