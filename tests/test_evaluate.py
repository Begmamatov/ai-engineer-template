import json
from pathlib import Path
import unittest
from tools.evaluate import evaluate


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.rows = [json.loads(s) for s in Path('evals/example.jsonl').read_text().splitlines()]

    def test_balanced(self):
        r = evaluate(self.rows)
        self.assertEqual((r['wins'], r['regressions'], r['lift_pp']), (1,1,0))
        self.assertEqual(r['with']['usd_per_success'],0.022)

    def test_zero_success(self):
        self.assertIsNone(evaluate(self.rows[:2])['without']['usd_per_success'])

    def test_unmatched(self):
        for key in ['revision','model','budget','trial','grader','prompt_id','version','dataset']:
            with self.subTest(key):
                with self.assertRaises(ValueError):
                    evaluate([self.rows[0],{**self.rows[1],key:'different'}])

    def test_invalid(self):
        for data in [[],self.rows[1:], self.rows*2, [*self.rows,dict(self.rows[0],run_id='other')]]:
            with self.assertRaises(ValueError):
                evaluate(data)
        for key,value in [('cost_usd',-1),('tokens',False),('seconds',float('nan')),('passed','false')]:
            with self.assertRaises(ValueError):
                evaluate([{**self.rows[0], key:value},self.rows[1]])

    def test_first_pass_median_and_interventions(self):
        a, b = self.rows[:2]
        rows = [{**a, 'arm': 'without', 'passed': True, 'seconds': 10, 'attempt': 1, 'interventions': 0},
                {**b, 'arm': 'with', 'passed': False, 'seconds': 5, 'attempt': 1, 'interventions': 1},
                {**b, 'arm': 'with', 'passed': True, 'seconds': 7, 'attempt': 2, 'interventions': 2, 'run_id': 'again'}]
        for trial, seconds in (('x', 1000), ('y', 20)):
            rows += [{**r, 'trial': trial, 'run_id': f'{trial}-{r["arm"]}', 'seconds': seconds} for r in rows[:2]]
        r = evaluate(rows)
        self.assertEqual((r['with']['passed'], r['with']['success_pct'], r['with']['first_pass_pct']), (1, 33.333, 0))
        self.assertEqual((r['without']['median_seconds'], r['with']['median_seconds']), (20, 20))
        self.assertEqual((r['without']['interventions'], r['with']['interventions']), (0, 5))
        rows[1]['interventions'] = None
        self.assertIsNone(evaluate(rows)['with']['interventions'])
        self.assertEqual(evaluate(rows)['with']['unavailable']['interventions'], 1)

    def report(self, results, repeats=1, dataset='observed'):
        """results lists (without, with) for each task."""
        return evaluate([{**self.rows[0], 'dataset': dataset, 'task': f't{n}', 'trial': str(k), 'arm': arm,
                          'passed': passed, 'run_id': f'{n}-{k}-{arm}'}
                         for n, pair in enumerate(results) for k in range(repeats)
                         for arm, passed in zip(('without', 'with'), pair, strict=True)])

    def test_conclusion_needs_evidence(self):
        win, loss, tie = (False, True), (True, False), (True, True)
        for results, repeats, expected in [
            ([win], 50, 'insufficient'),          # many trials of one task are still one task
            ([win] * 5, 1, 'insufficient'),
            ([win] * 6, 1, 'better'),
            ([loss] * 6, 1, 'worse'),
            ([win] * 6 + [loss], 1, 'insufficient'),
            ([win] * 9 + [loss], 1, 'better'),
            ([tie] * 20, 1, 'insufficient'),
        ]:
            with self.subTest(results=len(results), repeats=repeats, expected=expected):
                r = self.report(results, repeats)
                self.assertEqual(r['conclusion'], expected, r['reason'])
        self.assertEqual(self.report([win] * 6)['p_value'], 0.0312)
        # Fifty wins on one task and five unchanged tasks are one piece of evidence.
        self.assertEqual(self.report([win] + [tie] * 5, 50)['p_value'], 1)
        self.assertEqual(self.report([win] * 6, dataset='fixture')['conclusion'], 'insufficient')

    def test_interval(self):
        self.assertEqual(self.report([(False, True)] * 10)['with']['success_95pct'], [72.2, 100.0])
        self.assertEqual(self.report([(False, True)] * 10)['without']['success_95pct'], [0.0, 27.8])

    def test_order_does_not_change_the_report(self):
        rows = [{**r, 'interventions': 0} for r in self.rows]
        a, b = evaluate(rows), evaluate(rows[::-1])
        self.assertEqual(a, b)
