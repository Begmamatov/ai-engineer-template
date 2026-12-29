import json
import os
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path as P
from unittest import mock

PY_TEST = 'import unittest\nfrom src.domain.core import value\nclass T(unittest.TestCase):\n def test_value(self): self.assertEqual(value,1)'
JS_TEST = "import test from 'node:test'; import {x} from '../src/core.mjs'; import assert from 'node:assert/strict'; test('x',()=>assert.equal(x,1))"


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = P(d.name).resolve()
        for x in ['profiles', 'catalog', 'tools', 'templates', '.github', '.claude/hooks']:
            shutil.copytree(x, self.root / x, ignore=shutil.ignore_patterns('__pycache__'))
        for x in ['AGENTS.md', 'CLAUDE.md', 'SKILLS.md']:
            shutil.copy(x, self.root)
        for f in P('templates').glob('*.md'):
            if f.stem != 'spec':
                folder = 'docs/decisions' if f.stem.startswith('0') else 'docs'
                self.put(f'{folder}/{f.name}', f.read_text())

    def put(self, path, data):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data)

    def call(self, *args, ok=True):
        r = subprocess.run([sys.executable, 'tools/engine.py', *args], cwd=self.root,
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr + str(args))
        return r.stdout + r.stderr

    def stop(self, code, action='verify'):
        self.assertIn(code, self.call(action, ok=False))

    def install(self):
        """A placeholder lockfile. The smoke tests replace this with a real npm install."""
        stack = json.loads((self.root / 'project.json').read_text())['stack']
        lock = json.loads((self.root / f'profiles/{stack}.json').read_text()).get('lock')
        if lock and not (self.root / lock).exists():
            self.put(lock, '{}')

    def approve(self, scope):
        """Simulates a human terminal with a pty."""
        if scope == 'base':
            self.install()
        master, slave = pty.openpty()
        os.write(master, (scope + '\n').encode())
        r = subprocess.run([sys.executable, 'tools/engine.py', 'approve', scope, 'fixture'], cwd=self.root,
                           stdin=slave, capture_output=True, text=True)
        os.close(master)
        os.close(slave)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def fill(self, folder, stack='python', arch='modular'):
        for f in (self.root / folder).rglob('*.md'):
            parts = f.read_text().split('TODO')
            f.write_text(''.join(f'{x}Fixture {i} text for [{stack}] and [{arch}].' if i < len(parts) - 1 else x
                                 for i, x in enumerate(parts)))

    def project(self, kind='api', stack='python', approved=True):
        self.call('init', 'Example', kind, stack)
        paths = ('src/domain/core.py src/domain/a.py src/domain/bad.py src/application/ok.py checks/test_core.py'
                 if stack == 'python' else 'src/core.mjs src/domain/core.mjs src/domain/bad.mjs checks/core.test.mjs')
        self.put('specs/001/files.txt', paths.replace(' ', '\n'))
        self.stop('Incomplete', 'plan')
        for folder in ['docs', 'specs']:
            self.fill(folder, stack, 'modular' if kind == 'api' else 'simple')
        self.call('plan')
        if approved:
            self.approve('base')
            self.approve('001')
            self.call('ready')

    def python_api(self):
        self.project()
        self.put('src/domain/core.py', 'value = 1')
        self.put('checks/test_core.py', PY_TEST)
        self.call('verify')


class TestApproval(Base):
    def test_agent_cannot_approve_without_terminal(self):
        self.project(approved=False)
        self.assertIn('human', self.call('approve', 'base', 'Agent', ok=False))
        self.assertFalse((self.root / 'approvals').exists())

    def test_spec_and_base_are_separate(self):
        self.python_api()
        self.put('specs/002/spec.md', (self.root / 'templates/spec.md').read_text())
        self.assertIn('002', self.call('verify'))  # a draft does not block approved work
        spec = self.root / 'specs/001/spec.md'
        spec.write_text(spec.read_text() + 'changed')
        self.stop('stale: 001', 'ready')
        self.approve('001')
        self.call('ready')
        self.put('docs/vision.md', (self.root / 'docs/vision.md').read_text() + 'changed')
        self.stop('stale: base', 'ready')

    def test_filler(self):
        self.project(approved=False)
        vision = (self.root / 'templates/vision.md').read_text()
        self.put('docs/vision.md', vision.replace('TODO', 'bla bla bla bla bla'))
        self.stop('no substance', 'plan')
        self.put('docs/vision.md', vision.replace('TODO', 'the same text in every section'))
        self.stop('Duplicate', 'plan')


class TestCode(Base):
    def test_layers(self):
        self.python_api()
        bad = {
            'import src.adapters': 'ARCH-01',
            'from src import adapters': 'ARCH-01',
            'from ..adapters import db': 'ARCH-01',
            'import sqlite3': 'ARCH-03',
            'import urllib.request': 'ARCH-03',
            'import importlib': 'ARCH-02',
            'x = __import__("src.adapters")': 'ARCH-02',
        }
        for body, code in bad.items():
            with self.subTest(body):
                self.put('src/domain/bad.py', body)
                self.stop(code)
        self.put('src/domain/bad.py', 'from dataclasses import dataclass\nfrom .core import value\nfrom src.domain import core')
        self.call('verify')
        self.put('src/application/ok.py', 'def f():\n    from requests.adapters import HTTPAdapter')
        self.call('verify')

    def test_places(self):
        self.python_api()
        self.put('app/main.py', 'def (((')
        self.stop('CODE-01')
        shutil.rmtree(self.root / 'app')
        self.put('src/adapters/x.ts', 'let')
        self.stop('CODE-02')

    def test_failed_test(self):
        self.python_api()
        self.put('src/domain/core.py', 'value = 2')
        self.stop('AssertionError')

    def test_javascript_layers(self):
        self.project('api', 'javascript')
        self.put('src/core.mjs', 'export const x = 1')
        self.put('checks/core.test.mjs', JS_TEST.replace('src/core', 'src/domain/core'))
        self.stop('Missing layer')
        (self.root / 'src/core.mjs').unlink()
        self.put('src/domain/core.mjs', "// import from '../adapters/db.mjs'\nexport const x = 1")
        self.call('verify')
        self.put('src/domain/bad.mjs', "import '../adapters/db.mjs'")
        self.stop('ARCH-01')
        self.put('src/domain/bad.mjs', "import fs from 'node:fs'")
        self.stop('ARCH-03')


class TestCi(Base):
    def test_stages(self):
        self.assertIn('template', self.call('ci'))
        self.project(approved=False)
        self.assertIn('ci plan', self.call('ci'))  # a plan PR passes without approval
        self.put('src/domain/core.py', 'value = 1')
        self.stop('Approval', 'ci')
        self.put('checks/test_core.py', PY_TEST)
        self.approve('base')
        self.approve('001')
        self.assertIn('ci code', self.call('ci'))
        (self.root / 'project.json').unlink()
        self.stop('project.json', 'ci')

    def test_code_outside_plan(self):
        self.project(approved=False)
        self.put('app/main.py', 'x = 1')
        self.stop('Approval', 'ci')


class TestGuard(Base):
    def guard(self, blocked, tool='Write', **data):
        r = subprocess.run([sys.executable, '.claude/hooks/guard.py'], cwd=self.root, capture_output=True, text=True,
                           env={**os.environ, 'CLAUDE_PROJECT_DIR': str(self.root)},
                           input=json.dumps(dict(tool_name=tool, tool_input=data, cwd=str(self.root))))
        self.assertEqual(r.returncode, 2 if blocked else 0, str(data) + r.stderr)

    def test_guard(self):
        self.guard(False, file_path=str(self.root / 'tools/engine.py'))  # working on the template
        self.project(approved=False)
        src = str(self.root / 'src/domain/a.py')
        self.guard(True, file_path=src)
        self.guard(True, 'Bash', command='echo x > src/domain/a.py')
        self.guard(True, 'Bash', command='python3 tools/engine.py approve base Owner')
        self.guard(True, file_path='approvals/base.json')
        self.guard(True, 'Bash', command='echo {} > approvals/base.json')
        self.guard(False, file_path=str(self.root / 'docs/vision.md'))
        self.guard(False, 'Bash', command='python3 tools/engine.py plan')
        self.guard(False, 'Bash', command='ls src/ 2>/dev/null')
        self.approve('base')
        self.approve('001')
        self.guard(False, file_path=src)
        self.guard(True, file_path='src/domain/other.py')
        self.guard(False, 'Bash', command='echo x > src/domain/a.py')
        self.guard(False, 'Bash', command='python3 tools/engine.py verify 2>&1 | tail -3')
        self.guard(True, file_path=str(self.root / 'tools/engine.py'))
        self.guard(True, 'Bash', command='sed -i s/a/b/ tools/engine.py')

    def test_broken_input_blocks(self):
        r = subprocess.run([sys.executable, '.claude/hooks/guard.py'], input='x', capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


class TestProfile(Base):
    def test_web(self):
        self.project('web', 'javascript')
        self.put('src/core.mjs', 'export const x = 1')
        self.put('checks/core.test.mjs', JS_TEST)
        self.call('verify')
        self.put('package.json', '{}')
        self.stop('configuration', 'plan')

    def test_folder(self):
        self.project('cli')
        shutil.rmtree(self.root / 'src')
        self.stop('directory', 'ready')

    def test_skill(self):
        self.project('api', 'javascript')
        (self.root / '.agents/skills/api-design/SKILL.md').unlink()
        self.stop('Missing file', 'ready')

    def test_invalid(self):
        self.call('init', 'X', 'web', 'python', ok=False)
        self.assertFalse((self.root / 'project.json').exists())

class TestScope(Base):
    def test_draft_code(self):
        self.python_api()
        self.put('specs/002/spec.md', (self.root / 'templates/spec.md').read_text())
        self.put('specs/002/files.txt', 'src/domain/feature002.py')
        self.put('src/domain/feature002.py', 'def feature002(): return 2')
        self.stop('SCOPE-01', 'ci')
        self.stop('SCOPE-01', 'verify')
        self.fill('specs/002')
        self.approve('002')
        self.call('ci')
        self.put('specs/002/files.txt', 'src/domain/another.py')
        self.stop('stale: 002','ready')

    def test_root_code(self):
        self.put('unexpected.py','x = 1')
        self.stop('CODE-01','ci')

    def test_cli(self):
        for stack, source, check, body, test in [
            ('python', 'src/core.py', 'checks/test_core.py', 'value = 1', PY_TEST.replace('src.domain','src')),
            ('javascript', 'src/core.mjs', 'checks/core.test.mjs', 'export const x = 1', JS_TEST),
        ]:
            with self.subTest(stack):
                fixture = Base()
                fixture.setUp()
                self.addCleanup(fixture.doCleanups)
                fixture.project('cli', stack, approved=False)
                fixture.put('specs/001/files.txt', source + '\n' + check)
                fixture.approve('base')
                fixture.approve('001')
                fixture.call('ready', '--path', source)
                fixture.put(source, body)
                fixture.put(check, test)
                fixture.call('ci')

class TestFrameworks(Base):
    def test_strict_react(self):
        self.project('web', 'react', approved=False)
        self.put('tsconfig.json', '{"compilerOptions":{"strict":false}}')
        self.stop('Strict TypeScript', 'plan')

    def test_next(self):
        self.project('web', 'next', approved=False)
        self.assertIn('ci plan', self.call('ci'))
        page, test = 'src/app/orders/[id]/page.tsx', 'checks/home.spec.ts'
        for name in (page, 'src/app/[...path]/page.tsx', 'src/app/[[...path]]/page.tsx', 'src/app/(shop)/page.tsx'):
            self.put('specs/001/files.txt', name + '\n' + test)
            self.call('plan')
        for name in ('src/app/*/page.tsx', 'src/app/[a-z]*/page.tsx', 'src/[id]/page.tsx', 'src/app/[id/page.tsx'):
            self.put('specs/001/files.txt', name + '\n' + test)
            self.stop('Invalid scope path', 'plan')
        self.put('specs/001/files.txt', page + '\n' + test)
        self.approve('base')
        self.approve('001')
        self.call('ready', '--path', page)
        self.put('next-env.d.ts', '// written by next build')
        self.put(page, 'export default function Page() { return null }')
        (self.root / 'package-lock.json').unlink()
        self.stop('stale: base')
        self.put('package-lock.json', '{}')
        self.put('middleware.ts', 'export {}')
        self.stop('CODE-01', 'ci')
        (self.root / 'middleware.ts').unlink()
        self.put('next.config.mjs', 'export default {typescript: {ignoreBuildErrors: true}}')
        self.stop('stale: base', 'ready')
        self.stop('Next.js configuration', 'plan')

    def test_vite_profile_rejects_next_files(self):
        self.project('web', 'react', approved=False)
        self.put('next-env.d.ts', '')
        self.stop('CODE-01', 'ci')

    def test_spring_domain(self):
        self.project('api', 'spring', approved=False)
        java = 'src/main/java/example/domain/Entity.java'
        test = 'src/test/java/example/AppTest.java'
        self.put('specs/001/files.txt', java + '\n' + test)
        self.approve('base')
        self.approve('001')
        self.put(java, 'import org.springframework.stereotype.Component;')
        self.put(test, 'class AppTest {}')
        self.stop('ARCH-03')

class TestSettings(Base):
    def test_dependencies_need_approval(self):
        for kind, stack, name in [('api', 'python', 'requirements.txt'), ('api', 'python', 'requirements-dev.txt'),
                                  ('cli', 'javascript', 'package-lock.json'), ('web', 'react', 'package-lock.json'),
                                  ('web', 'react', '.npmrc'), ('web', 'react', 'vite.config.ts'),
                                  ('web', 'next', 'package-lock.json'), ('api', 'spring', '.mvn/maven.config'),
                                  ('fullstack', 'fullstack', 'frontend/package-lock.json'),
                                  ('fullstack', 'fullstack', 'frontend/vite.config.ts'),
                                  ('fullstack', 'fullstack', 'backend/.mvn/maven.config')]:
            with self.subTest(stack=stack, name=name):
                f = Base()
                f.setUp()
                self.addCleanup(f.doCleanups)
                f.call('init', 'Example', kind, stack)
                f.put('specs/001/files.txt', 'src/main.tsx')
                for folder in ('docs', 'specs'):
                    f.fill(folder, stack, {'api': 'modular', 'fullstack': 'monorepo'}.get(kind, 'simple'))
                f.approve('base')
                f.approve('001')
                f.call('ready')
                f.put(name, '# added')
                f.stop('stale: base', 'ready')
                f.approve('base')
                f.call('ready')
                f.put(name, '# edited')
                f.stop('stale: base', 'ready')

    def test_lockfile_comes_before_approval(self):
        self.project('web', 'react', approved=False)
        self.assertIn('npm install first', self.call('approve', 'base', 'Owner', ok=False))

    def test_only_known_settings_at_root(self):
        self.project('web', 'react', approved=False)
        self.put('vite.config.ts', 'export default {}')
        self.assertIn('ci plan', self.call('ci'))
        self.put('vite.config.js', 'export default {}')
        self.stop('CODE-01', 'ci')

    def test_maven_must_run_tests(self):
        self.project('api', 'spring', approved=False)
        java, test = 'src/main/java/example/App.java', 'src/test/java/example/AppTest.java'
        self.put('specs/001/files.txt', java + '\n' + test)
        self.approve('base')
        self.approve('001')
        self.put(java, 'package example; class App {}')
        self.put(test, 'package example; class AppTest {}')
        for name in ('mvn', 'java'):
            self.put(f'bin/{name}', '#!/bin/sh\necho "$@" > call.txt\nrm -rf target\n[ -d reports ] && mkdir target && cp -r reports target/surefire-reports\nexit 0\n')
            (self.root / 'bin' / name).chmod(0o755)
        path = f'{self.root / "bin"}:{os.environ["PATH"]}'
        report = '<testsuite tests="{}" skipped="{}"/>'
        with mock.patch.dict(os.environ, PATH=path):
            self.stop('JAVA-01 the architecture test')
            self.assertIn('-DskipTests=false', (self.root / 'call.txt').read_text())
            self.put('reports/TEST-standards.ArchitectureTest.xml', report.format(1, 0))
            self.stop('JAVA-01 no project tests')
            self.put('reports/TEST-example.AppTest.xml', report.format(2, 2))
            self.stop('JAVA-01 no project tests')
            self.put('reports/TEST-example.AppTest.xml', report.format(2, 1))
            self.call('verify')

    def test_samples_are_built_only_in_the_template(self):
        steps = P('.github/workflows/ci.yml').read_text().split('      - ')
        samples = [s for s in steps if '-p smoke_' in s]
        self.assertEqual(len(samples), 3)
        for step in samples:
            self.assertIn("if: hashFiles('project.json') == ''", step)


class Fullstack(Base):
    def setup_stack(self):
        self.call('init','Example','fullstack','fullstack')
        for folder in ('docs','specs'):
            self.fill(folder,'fullstack','monorepo')
        self.assertIn('ci plan',self.call('ci'))
        self.stop('Approval missing','starter')
        self.approve('base')
        self.approve('001')
        self.call('starter')

    def test_starter(self):
        self.setup_stack()
        self.stop('already exists','starter')
        self.put('frontend/src/other.ts','export const test = 0')
        self.stop('SCOPE-01','ready')
        self.put('contracts/openapi.json','{}')
        self.stop('stale: base','ready')

    def test_fullstack_boundaries(self):
        self.setup_stack()
        path = 'backend/src/main/java/example/domain/Bad.java'
        manifest = self.root/'specs/001/files.txt'
        self.put('specs/001/files.txt', manifest.read_text() + path + '\n')
        self.approve('001')
        for target, rule in [('example.adapters.Store', 'ARCH-01'),
                             ('org.springframework.stereotype.Component', 'ARCH-03')]:
            self.put(path, f'package example.domain; import {target};')
            self.stop(rule)

class Routing(Base):
    def test_scope(self):
        self.call('init','App','fullstack','fullstack')
        def names(*args):
            return [x['skill'] for x in json.loads(self.call('skills',*args))]
        self.assertEqual(names('plan'), ['system-design'])
        self.assertEqual(names('bug','--area','frontend'), ['debug-regression','web-design','react-check'])
        self.assertEqual(names('review','--area','backend'), ['code-review','api-design','spring-check'])
        self.assertEqual(names('feature')[-5:], ['api-design','spring-check','web-design','react-check','fullstack-check'])

    def test_next(self):
        self.call('init','App','web','next')
        self.assertEqual([x['skill'] for x in json.loads(self.call('skills','bug'))],
                         ['debug-regression','web-design','next-check'])

    def test_cycle(self):
        self.call('init','App','web','react')
        data = json.loads((self.root/'catalog/registry.json').read_text())
        data['react-check']['requires']=['react-check']
        self.put('catalog/registry.json',json.dumps(data))
        self.stop('SKILL-04','plan')

    def test_incompatible(self):
        self.call('init','App','web','react')
        data = json.loads((self.root/'catalog/registry.json').read_text())
        data['react-check']['requires']=['spring-check']
        self.put('catalog/registry.json',json.dumps(data))
        self.stop('SKILL-03','plan')
