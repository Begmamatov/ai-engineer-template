# Paired skill evaluation

Run `python3 tools/evaluate.py evals/example.jsonl` from the repository root. The example is entirely synthetic. There is one win and one regression. The file tests arithmetic and is not a measured result.

## Collect observations

1. Pick a skill version from catalog/registry.json. Freeze a task set, a starting revision, a prompt and independent acceptance tests. Keep grader code outside the agent workspace.
2. Use two clean worktrees per trial. Make the skill available only in the with arm. Keep the same model, harness version, tool permissions, budget, instructions and other skills. Alternate which arm runs first. Do not share sessions.
3. Run the same grader in both worktrees. Record failures and timeouts as failed trials. Save a unique run_id and a redacted evidence reference. Use token usage and USD from the same accounting source. Write null for usage you did not receive. Never write zero for it.
4. Copy the JSONL field layout from observations.example.jsonl into evals/local/results.jsonl. Set dataset to observed. Keep trial IDs, prompt IDs and budget strings consistent within a pair. Use separate files for different models, budgets or skill versions.
5. Run `python3 tools/observations.py evals/local/results.jsonl` to check the records, then `python3 tools/evaluate.py evals/local/results.jsonl`. Compare the percentage-point lift, wins, regressions, mean seconds, tokens and USD, and total spend divided by successes. Zero successes produce null for cost per success.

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
