# Paired skill evaluation

Run `python3 tools/evaluate.py evals/example.jsonl` from the repository root. The example is entirely synthetic. There is one win and one regression. The file tests arithmetic and is not a measured result.

## Collect observations

1. Pick a skill version from catalog/registry.json. Freeze a task set, a starting revision, a prompt and independent acceptance tests. Keep grader code outside the agent workspace.
2. Use two clean worktrees per trial. Make the skill available only in the with arm. Keep the same model, harness version, tool permissions, budget, instructions and other skills. Alternate which arm runs first. Do not share sessions.
3. Run the same grader in both worktrees. Record failures and timeouts as failed trials. Save a unique run_id and a redacted evidence reference. Use token usage and USD from the same accounting source. Write null for usage you did not receive. Never write zero for it.
4. Copy the JSONL field layout from observations.example.jsonl into evals/local/results.jsonl. Set dataset to observed. Keep trial IDs, prompt IDs and budget strings consistent within a pair. Use separate files for different models, budgets or skill versions.
5. Run `python3 tools/observations.py evals/local/results.jsonl` to check the records, then `python3 tools/evaluate.py evals/local/results.jsonl`. Compare the percentage-point lift, wins, regressions, mean seconds, tokens and USD, and total spend divided by successes. Zero successes produce null for cost per success.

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

**Harness.** `command` is a list of arguments and runs without a shell in the worktree. The prompt arrives on standard input. The harness may write `{"tokens": 1200, "token_unit": "total", "cost_usd": 0.02, "cost_source": "billed"}` to the path in `TRIAL_USAGE`, once, when the numbers are final. Fields it leaves out stay unavailable. A nonzero exit code is recorded as an error. Put tool permissions in `command`. A digest of the command becomes part of the harness label, so files from different commands cannot be mixed.

**Isolation.** Each attempt starts from the same commit in its own repository, with an empty home folder, a private temporary folder and only the variables named in `pass_env`. Linked Git worktrees are not used, because they share branches and stashes. The measured skill is installed only in the with arm. Skills it requires go to both arms. The skill folders are removed before grading, so the grader cannot tell the arms apart. The order of the arms alternates for each task from one trial to the next.

**Spending.** A pair starts only if `reserve_usd` for all of its possible attempts still fits in `limit_usd`. An attempt without a reported cost counts as `reserve_usd` towards the limit and stays null in the record. The runner sees the cost after an attempt ends, so set `reserve_usd` above the most one attempt can cost and set a limit at the provider too. An observed experiment prints the command and the limit and starts only after a person types the limit in a terminal. Fixture experiments cannot pass credentials.

**Not covered.** The harness and the code it writes run as your user and can read your files and use the network. Use a disposable machine or container for real runs. The catalog skills also tell the agent to run `python3 tools/engine.py`, which the small cases do not contain. Decide how to handle that before measuring a skill (T08).

## Observation format

Each line of a results file is one attempt with `"schema": 1`. All fields are required and unknown fields are rejected, so transcripts and prompts stay out of the file. [observations.example.jsonl](observations.example.jsonl) is synthetic. It shows a timeout without usage and a retry.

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
| evidence | A redacted reference such as a local run folder. Credentials are rejected |

A trial adds up the seconds, tokens and USD of all its attempts. If one of them is unavailable, the total, the mean for that arm and the cost per success are null. The `unavailable` counts in the report show how many trials are affected. Different token units or cost sources cannot share a file. The older layout in example.jsonl, without schema, still works.

The report checks matching metadata and consumes the recorded grader verdicts. It does not validate receipts or execute models. Inspect regressions and repeat enough independent tasks before adopting a change. Do not infer a general improvement from one pair.
