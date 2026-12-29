import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tools.evaluate import evaluate
from tools.observations import normalize

RECORD = dict(schema=1, dataset='observed', run_id='r1', task='retry', trial='01', attempt=1, revision='a' * 40,
              prompt_id='retry-1', model='model-a', harness='cli 1.0', skill='debug-regression', version='1.0.0',
              budget='300s', grader='suite-1', arm='without', outcome='passed', seconds=30, tokens=1000,
              token_unit='total', cost_usd=0.01, cost_source='billed', evidence='runs/r1')
NO_COST = dict(cost_usd=None, cost_source='unavailable')


def record(run_id, arm, **changes):
    return {**RECORD, 'run_id': run_id, 'arm': arm, **changes}


class Observations(unittest.TestCase):
    def rejected(self, reason, *records):
        with self.assertRaisesRegex(ValueError, reason):
            normalize(records)

    def test_timeout_with_missing_cost(self):
        rows = normalize([record('r1', 'without', outcome='timeout', seconds=300, **NO_COST), record('r2', 'with')])
        self.assertIsNone(rows[0]['cost_usd'])
        report = evaluate(rows)
        failed = report['without']
        self.assertEqual((report['pairs'], failed['passed'], failed['success_pct']), (1, 0, 0))
        self.assertEqual(failed['mean_seconds'], 300)
        self.assertIsNone(failed['mean_cost_usd'])
        self.assertIsNone(failed['usd_per_success'])
        self.assertEqual(failed['unavailable'], {'tokens': 0, 'cost_usd': 1, 'interventions': 1})
        self.assertEqual(report['with']['mean_cost_usd'], 0.01)

    def test_missing_cost_hides_cost_per_success(self):
        rows = normalize([record('r1', 'without', **NO_COST), record('r2', 'with'),
                          record('r3', 'without', trial='02'), record('r4', 'with', trial='02')])
        self.assertEqual(evaluate(rows)['without']['passed'], 2)
        self.assertIsNone(evaluate(rows)['without']['usd_per_success'])

    def test_retries_count_towards_the_trial(self):
        rows = normalize([record('r1', 'without'), record('r2', 'with', outcome='timeout', seconds=300),
                          record('r3', 'with', attempt=2)])
        arm = evaluate(rows)['with']
        self.assertEqual((arm['passed'], arm['attempts'], arm['mean_seconds'], arm['usd_per_success']),
                         (1, 2, 330, 0.02))
        self.rejected('attempt', record('r1', 'without'), record('r2', 'with', attempt=2))
        self.rejected('attempt', record('r1', 'without'), record('r2', 'with'), record('r3', 'with', attempt=2))

    def test_identity(self):
        first, second = record('r1', 'without'), record('r2', 'with')
        self.rejected('No observations')
        self.rejected('Duplicate run', first, {**second, 'run_id': 'r1'})
        self.rejected('Duplicate attempt', first, second, {**second, 'run_id': 'r3'})
        for key in RECORD:
            with self.subTest(key):
                self.rejected(key, {k: v for k, v in first.items() if k != key}, second)
        self.rejected('Unknown field: transcript', {**first, 'transcript': 'raw'}, second)
        self.rejected('credential', {**first, 'evidence': 'api_key=abc123'}, second)

    def test_interventions(self):
        pair = [record(r, a, schema=2, interventions=n) for r, a, n in (('r1', 'without', 0), ('r2', 'with', None))]
        report = evaluate(normalize(pair))
        self.assertEqual((report['without']['interventions'], report['with']['interventions']), (0, None))
        self.rejected('Missing field: interventions', {k: v for k, v in pair[0].items() if k != 'interventions'}, pair[1])
        self.rejected('Unknown field: interventions', record('r1', 'without', interventions=0))
        for value in (-1, True, 1.0, '0'):
            self.rejected('Invalid interventions', {**pair[0], 'interventions': value}, pair[1])

    def test_mixed_fixtures(self):
        first, second = record('r1', 'without'), record('r2', 'with')
        self.rejected('Mixed dataset', first, {**second, 'dataset': 'fixture'})
        self.rejected('Mixed model', first, {**second, 'model': 'model-b'})
        later = [record(r, a, trial='02', revision='b' * 40) for r, a in (('r3', 'without'), ('r4', 'with'))]
        self.rejected('Mixed revision for retry', first, second, *later)

    def test_units(self):
        first, second = record('r1', 'without'), record('r2', 'with')
        self.rejected('Mixed token_unit', first, {**second, 'token_unit': 'uncached'})
        self.rejected('Mixed cost_source', first, {**second, 'cost_source': 'estimated'})
        for change in (dict(schema=3), dict(schema=True), dict(outcome='ok'), dict(arm='control'), dict(attempt=0),
                       dict(token_unit='characters'), dict(cost_source='EUR'), dict(tokens=1.5), dict(tokens=True),
                       dict(tokens=-1), dict(cost_usd='0.01'), dict(cost_usd=float('nan')), dict(seconds=0),
                       dict(seconds=None), dict(cost_usd=None), dict(cost_source='unavailable'),
                       dict(tokens=None), dict(token_unit='unavailable'), dict(version='latest')):
            with self.subTest(change):
                self.rejected('Invalid', {**first, **change}, second)

    def test_example(self):
        rows = [json.loads(line) for line in Path('evals/observations.example.jsonl').read_text().splitlines()]
        report = evaluate(normalize(rows))
        self.assertEqual((report['dataset'], report['cost_source'], report['token_unit']), ('fixture', 'billed', 'total'))
        self.assertEqual(report['without']['unavailable'], {'tokens': 1, 'cost_usd': 1, 'interventions': 1})
        self.assertEqual(report['with']['usd_per_success'], 0.023)

    def test_command_line(self):
        def run(tool, *records):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder, 'runs.jsonl')
                path.write_text('\n'.join(map(json.dumps, records)))
                return subprocess.run([sys.executable, tool, path], capture_output=True, text=True)

        good = [record('r1', 'without', outcome='timeout', **NO_COST), record('r2', 'with')]
        self.assertIsNone(json.loads(run('tools/evaluate.py', *good).stdout)['without']['mean_cost_usd'])
        self.assertIn('2 observations', run('tools/observations.py', *good).stdout)
        bad = run('tools/evaluate.py', good[0], {**good[1], 'cost_source': 'EUR'})
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn('OBS-01', bad.stderr)
        self.assertNotEqual(run('tools/evaluate.py', good[0], RECORD | {'schema': None}).returncode, 0)
