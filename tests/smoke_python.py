"""Run the Python CI checks on generated projects, good and bad.

Requires tools/quality.txt, PyPI access and gitleaks (on PATH or in GITLEAKS)."""
import os
import random
import shutil
import string
import subprocess
import sys
from test_engine import Base, PY_TEST

GOOD = {'src/domain/core.py': 'value = 1\n', 'checks/test_core.py': PY_TEST, 'requirements.txt': 'six==1.17.0\n'}
# Assembled at run time, so that the scanner does not flag this repository.
FAKE_TOKEN = 'ghp_' + ''.join(random.Random(7).choices(string.ascii_letters + string.digits, k=36))


class PythonChecks(Base):
    def quality(self, expected=None):
        r = subprocess.run([sys.executable, 'tools/python_quality.py'], cwd=self.root, capture_output=True, text=True)
        output = r.stdout + r.stderr
        self.assertEqual(r.returncode == 0, expected is None, output)
        self.assertIn(expected or 'All checks passed', output)
        return output

    def test_plan_stage(self):
        self.project(approved=False)
        self.assertIn('ci plan', self.call('ci'))
        self.quality()

    def test_code(self):
        self.project()
        for path, body in GOOD.items():
            self.put(path, body)
        self.stop('stale: base', 'ci')  # a new dependency needs the owner
        self.approve('base')
        self.assertIn('ci code', self.call('ci'))
        self.assertIn('No known vulnerabilities', self.quality())
        for path, body, reason in [
            ('src/domain/core.py', 'import os\nvalue = 1\n', 'F401'),
            ('src/domain/core.py', 'def total(x: int) -> int:\n    return x\n\n\nvalue = total("1")\n', '[arg-type]'),
            ('checks/test_core.py', PY_TEST + '\nmissing_name\n', 'F821'),
            ('requirements.txt', 'jinja2==3.1.0\n', 'known vulnerabilities in 1 package'),
        ]:
            with self.subTest(reason):
                self.put(path, body)
                self.quality(reason)
                self.put(path, GOOD[path])
        self.quality()

    def test_secret(self):
        scanner = os.environ.get('GITLEAKS') or shutil.which('gitleaks')
        self.assertTrue(scanner, 'Install gitleaks or set GITLEAKS')

        def git(*args):
            subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', *args],
                           cwd=self.root, check=True, capture_output=True)

        def scan():
            r = subprocess.run([scanner, 'git', '--redact', '--no-banner', self.root], capture_output=True, text=True)
            self.assertNotIn(FAKE_TOKEN, r.stdout + r.stderr)
            return r.returncode, r.stdout + r.stderr

        self.project()
        self.put('src/domain/core.py', GOOD['src/domain/core.py'])
        git('init', '-q')
        git('add', '-A')
        git('commit', '-qm', 'clean')
        self.assertEqual(scan()[0], 0, scan()[1])
        self.put('src/domain/core.py', f'value = 1\ntoken = "{FAKE_TOKEN}"\n')
        git('commit', '-qam', 'leak')
        code, output = scan()
        self.assertEqual(code, 1, output)
        self.assertIn('leaks found: 1', output)
        self.put('src/domain/core.py', GOOD['src/domain/core.py'])
        git('commit', '-qam', 'removed later')
        self.assertEqual(scan()[0], 1, 'A secret in history must still fail')
