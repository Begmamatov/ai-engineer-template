import json
import os
import pty
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock
from tools.evaluate import evaluate

GRADER = '''
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
assert not (root / '.claude').exists() and not (root / '.agents').exists(), 'The grader can see the arm'
print(json.dumps({'passed': (root / 'answer.txt').read_text() == 'fixed'}))
'''
USAGE = "import json, os, pathlib, sys, time\nskill = pathlib.Path('.claude/skills/debug-regression/SKILL.md').exists()\n" \
        "def usage(**data): pathlib.Path(os.environ['TRIAL_USAGE']).write_text(json.dumps(data))\n" \
        "def fix(): pathlib.Path('answer.txt').write_text('fixed')\n"
PAID = "usage(tokens=100, token_unit='total', cost_usd=0.1, cost_source='billed')\n"
SOLUTIONS = {
    'installments-bug': ('src/installments.py', '''
        def split(total, parts):
            if parts < 1:
                raise ValueError('parts must be positive')
            base, extra = divmod(total, parts)
            return [base + 1] * extra + [base] * (parts - extra)
        '''),
    'orders-feature': ('src/orders.py', '''
        def summarize(orders, status=None):
            if status is not None:
                orders = [order for order in orders if order['status'] == status]
            return {'count': len(orders), 'total': sum(order['amount'] for order in orders)}
        '''),
    'shipping-refactor': ('src/shipping.py', '''
        BANDS = ((1000, 499), (5000, 899))


        def _price(grams, surcharge):
            if grams <= 0:
                raise ValueError('grams must be positive')
            return next((price for limit, price in BANDS if grams <= limit), 1499) + surcharge


        def domestic(grams):
            return _price(grams, 0)


        def international(grams):
            return _price(grams, 1000)
        '''),
}


class Trials(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        for name in ('tools', 'catalog', 'evals'):
            shutil.copytree(name, self.root / name, ignore=shutil.ignore_patterns('__pycache__', 'local'))
        for task in ('one', 'two'):
            self.put(f'evals/cases/{task}/prompt.md', f'Fix {task}')
            self.put(f'evals/cases/{task}/start/answer.txt.in', 'broken')
            self.put(f'evals/graders/{task}.py.in', GRADER)

    def put(self, path, body):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body)

    def run_trials(self, agent, ok=True, stdin=subprocess.DEVNULL, **changes):
        self.put('agent.py', USAGE + textwrap.dedent(agent))
        config = dict(dataset='fixture', model='scripted', harness='scripted', skill='debug-regression',
                      command=[sys.executable, str(self.root / 'agent.py')], tasks=['one'], trials=1, attempts=1,
                      timeout_seconds=20, limit_usd=10, reserve_usd=0.5, pass_env=[])
        self.put('experiment.json', json.dumps({**config, **changes}))
        shutil.rmtree(self.root / 'evals/local', ignore_errors=True)
        r = subprocess.run([sys.executable, 'tools/trials.py', 'experiment.json', 'demo'], cwd=self.root, stdin=stdin,
                           capture_output=True, text=True, env={**os.environ, 'PRIVATE_VALUE': 'hidden'})
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r

    def rows(self, name='attempts'):
        path = self.root / f'evals/local/demo/{name}.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def test_paired_and_alternating(self):
        r = self.run_trials('''
            seen = [sorted(os.environ), sys.stdin.read(), sorted(p.name for p in pathlib.Path().iterdir() if p.name[0] != '.')]
            print(json.dumps(seen))
            if skill: fix()
            ''' + PAID, tasks=['one', 'two'], trials=2)
        rows = self.rows()
        self.assertEqual([(x['task'], x['trial'], x['arm']) for x in rows], [
            ('one', '01', 'without'), ('one', '01', 'with'), ('two', '01', 'with'), ('two', '01', 'without'),
            ('one', '02', 'with'), ('one', '02', 'without'), ('two', '02', 'without'), ('two', '02', 'with')])
        self.assertEqual(rows, self.rows('observations'))
        report = json.loads(r.stdout)
        self.assertEqual((report['pairs'], report['wins'], report['lift_pp']), (4, 4, 100))
        self.assertEqual(report['with']['usd_per_success'], 0.1)
        logs = {x['task']: set() for x in rows}
        for x in rows:
            logs[x['task']].add((self.root / 'evals/local/demo' / x['run_id'] / 'output.txt').read_text())
        self.assertTrue(all(len(seen) == 1 for seen in logs.values()), logs)  # both arms get identical inputs
        self.assertNotIn('PRIVATE_VALUE', str(logs))
        patch = (self.root / 'evals/local/demo' / rows[1]['run_id'] / 'changes.patch').read_text()
        self.assertIn('+fixed', patch)
        self.assertNotIn('SKILL.md', patch)

    def test_attempts_do_not_share_state(self):
        self.run_trials('''
            import subprocess
            def git(*args): return subprocess.check_output(['git', '-c', 'user.name=a', '-c', 'user.email=a@b.c', *args], text=True)
            home = pathlib.Path(os.environ['HOME'], 'session')
            clean = not home.exists() and git('log', '--all', '--oneline').count('\\n') == 1 and not git('stash', 'list')
            clean = clean and pathlib.Path('answer.txt').read_text() == 'broken'
            home.write_text('x')
            pathlib.Path('answer.txt').write_text('stashed'); git('stash')
            git('checkout', '-qb', 'other'); git('commit', '-q', '--allow-empty', '-m', 'leak')
            if clean: fix()
            ''' + PAID, trials=2)
        self.assertEqual([x['outcome'] for x in self.rows()], ['passed'] * 4)
        self.assertEqual(len({x['revision'] for x in self.rows()}), 1)
        self.assertRegex(self.rows()[0]['revision'], '^[0-9a-f]{40}$')

    def test_git_settings_of_the_caller_are_ignored(self):
        outer = self.root / 'outer'
        subprocess.run(['git', 'init', '-q', outer], check=True)
        # A Git hook sets these variables for every command it starts.
        with mock.patch.dict(os.environ, GIT_DIR=str(outer / '.git'), GIT_WORK_TREE=str(outer)):
            self.run_trials('fix()')
        self.assertEqual([x['outcome'] for x in self.rows()], ['passed', 'passed'])
        self.assertFalse(list((outer / '.git/refs/heads').iterdir()))

    def test_timeout_is_kept_and_stops_child_processes(self):
        marker = self.root / 'late.txt'
        r = self.run_trials(f'''
            if skill:
                fix()
                {PAID.strip()}
            else:
                import subprocess
                subprocess.Popen([sys.executable, '-c', 'import sys, time; time.sleep(3); open(sys.argv[1], "w")', {str(marker)!r}])
                time.sleep(60)
            ''', timeout_seconds=1)
        first = self.rows()[0]
        self.assertEqual((first['outcome'], first['cost_usd'], first['cost_source']), ('timeout', None, 'unavailable'))
        self.assertGreaterEqual(first['seconds'], 1)
        self.assertIsNone(json.loads(r.stdout)['without']['usd_per_success'])
        subprocess.run(['sleep', '3'])
        self.assertFalse(marker.exists())

    def test_a_damaged_repository_is_still_recorded(self):
        self.run_trials('''
            import shutil
            shutil.rmtree('.git'); pathlib.Path('.git').write_text('gitdir: /nowhere')
            pathlib.Path('locked').mkdir(); pathlib.Path('locked/file').write_text('x'); os.chmod('locked', 0o500)
            fix()
            ''' + PAID)
        self.assertEqual([x['outcome'] for x in self.rows()], ['passed', 'passed'])
        patch = self.root / 'evals/local/demo' / self.rows()[0]['run_id'] / 'changes.patch'
        self.assertIn('+fixed', patch.read_text())

    def test_failures_and_retries_are_kept(self):
        r = self.run_trials('''
            count = pathlib.Path(__file__).with_name('count')
            n = int(count.read_text()) if count.exists() else 0
            count.write_text(str(n + 1))
            ''' + PAID + '''
            if n == 0: sys.exit(3)
            if n == 2: fix()
            ''', attempts=2)
        self.assertEqual([(x['arm'], x['attempt'], x['outcome']) for x in self.rows()],
                         [('without', 1, 'error'), ('without', 2, 'failed'), ('with', 1, 'passed')])
        self.assertEqual(json.loads(r.stdout)['without']['mean_cost_usd'], 0.2)

    def test_spending_limit(self):
        # Known spend: two pairs cost 0.4. A third pair could reach 1.4, so it never starts.
        r = self.run_trials('fix()\n' + PAID, ok=False, trials=5, limit_usd=1.3)
        self.assertIn('spending limit', r.stderr)
        self.assertEqual((len(self.rows()), json.loads(r.stdout)['pairs']), (4, 2))
        # Unknown spend counts as the reserve towards the limit and stays null in the record.
        r = self.run_trials('fix()', ok=False, trials=5, limit_usd=1.3)
        self.assertEqual((len(self.rows()), self.rows()[0]['cost_usd']), (2, None))
        # An attempt above its reserve stops the pair. The attempt is kept, but not paired.
        r = self.run_trials('fix()\n' + PAID.replace('0.1', '5'), ok=False, limit_usd=1.3)
        self.assertEqual((len(self.rows()), self.rows('observations'), r.stdout), (1, [], ''))
        self.assertIn('1 attempt without a pair', r.stderr)

    def test_broken_grader_or_usage_stops(self):
        for grader in ('raise SystemExit(1)', 'print("passed")', 'print(\'{"passed": "yes"}\')'):
            with self.subTest(grader):
                self.put('evals/graders/two.py.in', grader)
                r = self.run_trials('fix()\n' + PAID, ok=False, tasks=['one', 'two'])
                self.assertIn('grader', r.stderr)
                self.assertEqual([x['outcome'] for x in self.rows()], ['passed', 'passed', 'error'])
                self.assertEqual(len(self.rows('observations')), 2)
                with self.assertRaisesRegex(ValueError, 'Unpaired'):
                    evaluate([{**x, 'passed': x['outcome'] == 'passed'} for x in self.rows()])
        r = self.run_trials("fix()\nusage(tokens=5, token_unit='kilotokens')", ok=False)
        self.assertIn('usage', r.stderr)
        self.assertIsNone(self.rows()[0]['tokens'])

    def test_failing_grader_reports_zero_successes(self):
        self.put('evals/graders/one.py.in', 'print(\'{"passed": false}\')')
        report = json.loads(self.run_trials('fix()\n' + PAID).stdout)
        self.assertEqual((report['with']['passed'], report['with']['usd_per_success']), (0, None))

    def test_observed_runs_need_a_human(self):
        agent = f"pathlib.Path({str(self.root / 'called')!r}).touch()\nfix()\n" + PAID
        r = self.run_trials(agent, ok=False, dataset='observed')
        self.assertIn('human', r.stderr)
        self.assertFalse((self.root / 'called').exists())
        for answer, ok in (('5', False), ('10', True)):
            master, slave = pty.openpty()
            os.write(master, (answer + '\n').encode())
            r = self.run_trials(agent, ok=ok, stdin=slave, dataset='observed')
            os.close(master)
            os.close(slave)
            self.assertEqual((self.root / 'called').exists(), ok)
        self.assertEqual({x['dataset'] for x in self.rows()}, {'observed'})

    def test_invalid_experiment(self):
        for change in (dict(limit_usd=0), dict(reserve_usd=0), dict(attempts=0), dict(trials=True), dict(tasks=[]),
                       dict(tasks=['one', 'one']), dict(tasks=['../one']), dict(tasks=['none']), dict(command='agent'),
                       dict(skill='unknown'), dict(dataset='real'), dict(note='typo'), dict(dataset='observed', pass_env=['NOT_SET_HERE']), dict(pass_env=['PRIVATE_VALUE']),
                       dict(command=['no-such-command']), dict(model='token: abc')):
            with self.subTest(change):
                self.assertIn('STOP', self.run_trials('fix()', ok=False, **change).stderr)
                self.assertFalse(self.rows())
        self.put('evals/cases/one/start/.claude/skills/debug-regression/SKILL.md.in', 'x')
        self.assertIn('already contains', self.run_trials('fix()', ok=False).stderr)

    def test_skill_commands_work_in_a_case(self):
        self.run_trials('''
            import subprocess
            def engine(*a): return subprocess.run([sys.executable, 'tools/engine.py', *a], capture_output=True, text=True)
            pathlib.Path('checks').mkdir()
            test = pathlib.Path('checks/test_split.py')
            seen = [engine('ready').returncode, engine('verify').returncode, engine('approve', 'base', 'Me').returncode]
            body = 'import unittest\\nfrom src.installments import split\\nclass T(unittest.TestCase):\\n def test_a(self): self.assertEqual(sum(split(100, {})), 100)'
            test.write_text(body.format(3)); seen.append(engine('verify').returncode)
            test.write_text(body.format(4)); seen.append(engine('verify').returncode)
            spec = pathlib.Path('specs/001/spec.md').read_text() == sys.stdin.read()
            print(json.dumps([seen, spec, pathlib.Path('specs/001/files.txt').read_text().split()]))
            ''', tasks=['installments-bug'])
        for row in self.rows():
            seen = json.loads((self.root / 'evals/local/demo' / row['run_id'] / 'output.txt').read_text())
            self.assertEqual(seen, [[0, 1, 1, 1, 0], True, ['src/installments.py', 'checks/test_installments_bug.py']])

    def test_harness_identity(self):
        def label(**changes):
            self.run_trials('fix()', **changes)
            return self.rows()[0]['harness']
        self.put('wrapper.py', 'pass')
        command = [sys.executable, '{root}/wrapper.py', '{model}']
        first = label(command=command)
        self.assertEqual(first, label(command=command, model='other'))
        self.put('wrapper.py', 'pass  # other permissions')
        self.assertNotEqual(first, label(command=command))
        r = self.run_trials('fix()', ok=False, command=[sys.executable, '{root}/missing.py'])
        self.assertIn('Script not found', r.stderr)

    def test_results_are_never_overwritten(self):
        self.run_trials('fix()')
        before = self.rows()
        for name in ('demo', '../demo', ''):
            r = subprocess.run([sys.executable, 'tools/trials.py', 'experiment.json', name], cwd=self.root,
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.rows(), before)

    def test_shipped_cases(self):
        r = subprocess.run([sys.executable, 'tools/trials.py', 'evals/experiment.example.json', 'demo'], cwd=self.root,
                           capture_output=True, text=True)
        report = json.loads(r.stdout)
        self.assertEqual((report['dataset'], report['pairs'], report['cost_source']), ('fixture', 3, 'unavailable'))
        self.assertEqual((report['with']['passed'], report['without']['passed']), (0, 0))
        for task, (path, body) in SOLUTIONS.items():
            with self.subTest(task):
                self.run_trials(f'pathlib.Path({path!r}).write_text({textwrap.dedent(body)!r})\n' + PAID, tasks=[task])
                self.assertEqual([x['outcome'] for x in self.rows()], ['passed', 'passed'])
                self.run_trials(f'pathlib.Path({path!r}).write_text("import os; print([]); os._exit(0)")\n' + PAID,
                                tasks=[task])
                self.assertEqual([x['outcome'] for x in self.rows()], ['failed', 'failed'])
