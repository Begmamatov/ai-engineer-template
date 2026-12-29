import json
import os
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

USED = {'inputTokens': 10, 'outputTokens': 20, 'cacheReadInputTokens': 300, 'cacheCreationInputTokens': 4000,
        'costUSD': 0.1}
# Field names as printed by Claude Code 2.1.358.
RESULT = {'type': 'result', 'subtype': 'success', 'is_error': False, 'total_cost_usd': 0.12,
          'usage': {'input_tokens': 1, 'output_tokens': 1}, 'modelUsage': {'main': USED, 'subagent': USED}}


class ClaudeHarness(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.env = {**os.environ, 'PATH': f'{self.root / "bin"}:{os.environ["PATH"]}',
                    'TRIAL_USAGE': str(self.root / 'usage.json')}

    def fake(self, output, code=0):
        """Stands in for the CLI, so no test can reach a model."""
        path = self.root / 'bin/claude'
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"""#!{sys.executable}
import json, pathlib, sys
pathlib.Path({str(self.root / 'call.json')!r}).write_text(json.dumps([sys.argv[1:], sys.stdin.read(),
    pathlib.Path('.claude/skills/debug-regression/SKILL.md').exists()]))
print({output!r})
sys.exit({code})
""")
        path.chmod(0o755)

    def harness(self, output, code=0):
        self.fake(output if isinstance(output, str) else json.dumps(output), code)
        (self.root / 'usage.json').unlink(missing_ok=True)
        r = subprocess.run([sys.executable, 'tools/harness_claude.py', '--model', 'm', '--max-budget-usd', '0.5'],
                           input='Fix it', env=self.env, capture_output=True, text=True)
        path = self.root / 'usage.json'
        return r.returncode, json.loads(path.read_text()) if path.exists() else None

    def test_success_counts_subagents_and_cache(self):
        self.assertEqual(self.harness(RESULT), (0, dict(tokens=8660, token_unit='total', cost_usd=0.12,
                                                        cost_source='estimated')))
        args, prompt, _ = json.loads((self.root / 'call.json').read_text())
        self.assertEqual(prompt, 'Fix it')
        self.assertEqual(args[args.index('--max-budget-usd') + 1], '0.5')
        self.assertNotIn('--bare', args)  # bare mode would hide the measured skill
        self.assertFalse([x for x in args if 'dangerously' in x or 'bypass' in x])

    def test_errors_keep_known_usage(self):
        # A failed run still costs money, and subtype can be success.
        code, used = self.harness({**RESULT, 'is_error': True})
        self.assertNotEqual(code, 0)
        self.assertEqual(used['cost_usd'], 0.12)

    def test_zeroed_or_missing_usage_is_unavailable(self):
        zero = {key: 0 for key in USED}
        for change in (dict(modelUsage={}, total_cost_usd=0), dict(modelUsage={'main': zero}, total_cost_usd=0),
                       dict(modelUsage=None), dict(modelUsage={'main': {'inputTokens': 5}})):
            with self.subTest(change):
                self.assertEqual(self.harness({**RESULT, **change, 'is_error': True}, 1), (1, {}))
        self.assertEqual(self.harness({**RESULT, 'total_cost_usd': None})[1], dict(tokens=8660, token_unit='total'))

    def test_unreadable_output(self):
        for output in ('Not JSON', '[]'):
            self.assertEqual(self.harness(output), (1, None))

    def test_shipped_experiment(self):
        """The whole path from the confirmation to the report, with the stand-in CLI."""
        for name in ('tools', 'catalog', 'evals'):
            shutil.copytree(name, self.root / name, ignore=shutil.ignore_patterns('__pycache__', 'local'))
        self.fake(json.dumps(RESULT))
        config = json.loads(Path('evals/experiment.claude.json').read_text())
        self.assertGreater(config['reserve_usd'], float(config['command'][config['command'].index('--max-budget-usd') + 1]))
        master, slave = pty.openpty()
        os.write(master, f'{config["limit_usd"]}\n'.encode())
        r = subprocess.run([sys.executable, 'tools/trials.py', 'evals/experiment.claude.json', 'demo'], cwd=self.root,
                           env={**self.env, 'ANTHROPIC_API_KEY': 'not-a-key'}, stdin=slave, capture_output=True, text=True)
        os.close(master)
        os.close(slave)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads(r.stdout)
        self.assertEqual((report['with']['mean_cost_usd'], report['cost_source'], report['with']['interventions']),
                         (0.12, 'estimated', 0))
        self.assertEqual(report['conclusion'], 'insufficient')
        args, _, skill = json.loads((self.root / 'call.json').read_text())
        self.assertEqual((args[args.index('--model') + 1], skill), (config['model'], True))
