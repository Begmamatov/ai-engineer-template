# Paired skill evaluation

Run `python3 tools/evaluate.py evals/example.jsonl` from the repository root. The example is entirely synthetic. There is one win and one regression. The file tests arithmetic and is not a measured result.

## Collect observations

1. Pick a skill version from catalog/registry.json. Freeze a task set, a starting revision, a prompt and independent acceptance tests. Keep grader code outside the agent workspace.
2. Use two clean worktrees per trial. Make the skill available only in the with arm. Keep the same model, harness version, tool permissions, budget, instructions and other skills. Alternate which arm runs first. Do not share sessions.
3. Run the same grader in both worktrees. Record failures and timeouts as failed trials. Save a unique run_id and a redacted evidence reference. Use actual billed USD and token usage from the same accounting source. Do not invent missing usage.
4. Copy the JSONL field layout from example.jsonl into evals/local/results.jsonl. Set dataset to observed. Keep trial IDs, prompt IDs and budget strings consistent within a pair. Use separate files for different models, budgets or skill versions.
5. Run `python3 tools/evaluate.py evals/local/results.jsonl`. Compare the percentage-point lift, wins, regressions, mean seconds, tokens and USD, and total spend divided by successes. Zero successes produce null for cost per success.

The report checks matching metadata and consumes the recorded grader verdicts. It does not validate receipts or execute models. Inspect regressions and repeat enough independent tasks before adopting a change. Do not infer a general improvement from one pair.
