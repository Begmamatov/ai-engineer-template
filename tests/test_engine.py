import tempfile, unittest, subprocess, shutil, sys
from pathlib import Path as P

class TestEngine(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=P(d.name)
        for x in ['profiles','catalog','tools','templates','.github']:
            shutil.copytree(x,self.root/x)
        for x in ['AGENTS.md','CLAUDE.md','SKILLS.md']:
            shutil.copy(x,self.root)
        for f in P('templates').glob('*.md'):
            if f.stem=='spec':
                continue
            path=self.root/('docs/decisions' if f.stem.startswith('0') else 'docs')/f.name
            path.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy(f,path)

    def call(self,*args,ok=True):
        r=subprocess.run([sys.executable,'tools/engine.py',*args],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(r.returncode==0,ok,r.stderr+str(args))
        return r.stderr

    def setup_project(self,kind='api',stack='python'):
        self.call('init','Example',kind,stack)
        self.assertIn('Tugallanmagan',self.call('plan',ok=False))
        for folder in ['docs','specs']:
            for f in (self.root/folder).rglob('*.md'):
                f.write_text(f.read_text().replace('TODO',f'Fixture for [{stack}] and [{"modular" if kind=="api" else "simple"}].'))
        self.call('plan')
        self.call('ready',ok=False)
        self.call('approve','fixture')
        self.call('ready')
        self.call('verify',ok=False)

    def test_api(self):
        self.setup_project()
        f=self.root/'src/domain/core.py'
        f.write_text('value = 1')
        t=self.root/'checks/test_core.py'
        t.write_text('import unittest\nfrom src.domain.core import value\nclass T(unittest.TestCase):\n def test_value(self): self.assertEqual(value,1)')
        self.call('verify')
        f.write_text('import src.adapters')
        self.assertIn('ARCH-01',self.call('verify',ok=False))
        f.write_text('value = 2')
        self.assertIn('AssertionError',self.call('verify',ok=False))
        (self.root/'docs/vision.md').open('a').close()
        with (self.root/'docs/vision.md').open('a') as out:
            out.write('changed')
        self.assertIn('eskirgan',self.call('ready',ok=False))

    def test_web(self):
        self.setup_project('web','javascript')
        (self.root/'src/core.mjs').write_text('export const x = 1')
        (self.root/'checks/core.test.mjs').write_text("import test from 'node:test'; import {x} from '../src/core.mjs'; import assert from 'node:assert/strict'; test('x',()=>assert.equal(x,1))")
        self.call('verify')
        (self.root/'package.json').write_text('{}')
        self.assertIn('konfiguratsiyasi',self.call('plan',ok=False))

    def test_cli(self):
        self.setup_project('cli')
        shutil.rmtree(self.root/'src')
        self.assertIn('Papka',self.call('ready',ok=False))

    def test_skill(self):
        self.setup_project('api','javascript')
        (self.root/'.agents/skills/api-design/SKILL.md').unlink()
        self.assertIn('yetishmaydi',self.call('ready',ok=False))

    def test_invalid(self):
        self.call('init','X','web','python',ok=False)
        self.assertFalse((self.root/'project.json').exists())
