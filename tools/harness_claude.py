"""Run one paired-trial attempt with Claude Code and report its usage to tools/trials.py.

Reads the prompt from standard input. Needs Claude Code 2.1.259 or later and one credential in pass_env."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

TOKENS = ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens')
TOOLS = 'Read,Edit,Write,Glob,Grep,Skill,Bash(python3 *)'


def command(model: str, budget: str) -> list[str]:
    # Not --bare: it hides .claude/skills, and then both arms would be the same.
    return ['claude', '-p', '--output-format', 'json', '--model', model, '--max-budget-usd', budget,
            '--permission-mode', 'acceptEdits', '--allowedTools', TOOLS, '--permission-prompts', 'none',
            '--setting-sources', 'project', '--strict-mcp-config', '--no-session-persistence']


def usage(result: dict[str, Any]) -> dict[str, Any]:
    """Whole-run usage including subagents. A crash can report zeros, so no tokens means unavailable."""
    models = result.get('modelUsage')
    models = list(models.values()) if isinstance(models, dict) else []
    if not models or not all(type(m.get(key)) is int for m in models for key in TOKENS):
        return {}
    tokens = sum(m[key] for m in models for key in TOKENS)
    if not tokens:
        return {}
    found: dict[str, Any] = dict(tokens=tokens, token_unit='total')
    cost = result.get('total_cost_usd')
    if isinstance(cost, (int, float)) and cost > 0:
        found.update(cost_usd=cost, cost_source='estimated')  # a client-side price table, not a bill
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True)
    parser.add_argument('--max-budget-usd', required=True, help='Per attempt. Keep it below reserve_usd')
    a = parser.parse_args()
    r = subprocess.run(command(a.model, a.max_budget_usd), stdin=sys.stdin.buffer, stdout=subprocess.PIPE)
    sys.stdout.buffer.write(r.stdout)
    sys.stdout.flush()
    try:
        result = json.loads(r.stdout)
    except ValueError:
        return r.returncode or 1
    if not isinstance(result, dict):
        return 1
    Path(os.environ['TRIAL_USAGE']).write_text(json.dumps(usage(result)), encoding='utf-8')
    # subtype can be "success" while is_error is true, for example after a failed sign-in.
    if result.get('is_error') is not False:
        print(f'Claude Code did not finish: {result.get("api_error") or result.get("subtype")}', file=sys.stderr)
        return r.returncode or 1
    return r.returncode


if __name__ == '__main__':
    sys.exit(main())
