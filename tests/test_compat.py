import copy
import json
import unittest
from pathlib import Path

from tools.compat import compatible


class Compatibility(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(Path('profiles/fullstack/contracts/openapi.json').read_text())
        self.changed = copy.deepcopy(self.doc)

    def test_deleted_endpoint(self):
        self.changed['paths'].clear()
        self.assertIn('GET /api/status', compatible(self.doc,self.changed))

    def test_response(self):
        schema = self.changed['paths']['/api/status']['get']['responses']['200']['content']['application/json']['schema']
        schema['properties']['database']['type'] = 'integer'
        self.assertTrue(compatible(self.doc,self.changed))

    def test_addition(self):
        self.changed['paths']['/new'] = {}
        self.assertEqual(compatible(self.doc,self.changed),[])

    def test_migrations(self):
        import subprocess
        from contextlib import chdir
        from tempfile import TemporaryDirectory
        from tools.compat import baseline, MIGRATIONS

        with TemporaryDirectory() as directory, chdir(directory):
            def git(*args):
                subprocess.run(['git',*args],check=True,capture_output=True)
            git('init','-q')
            root = Path(MIGRATIONS)
            root.mkdir(parents=True)
            first = root/'V1__first.sql'
            first.write_text('select 1;')
            git('add','.')
            git('-c','user.name=Fixture','-c','user.email=test@example.invalid','commit','-m','baseline')
            (root/'V2__next.sql').write_text('select 2;')
            self.assertEqual(baseline('HEAD'),[])
            first.write_text('select 3;')
            self.assertTrue(baseline('HEAD'))
            first.unlink()
            self.assertTrue(baseline('HEAD'))
