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
