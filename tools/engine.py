"""AI Engineer 0.7.1. Run from the project root."""
import argparse
import ast
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path as P
from registry import registry, route
import context as brief

LAYERS = ['domain', 'application', 'adapters']
FORBIDDEN = {'domain': {'application', 'adapters'}, 'application': {'adapters'}, 'adapters': set()}
ENTRYPOINTS = ['__init__.py', 'main.py', 'main.mjs']
CODE_EXT = {'.java', '.py', '.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx', '.mts', '.cts'}
CODE_DIRS = {'src', 'checks', 'tools', 'tests', '.claude'}
SKIP_DIRS = {'target', '.next', '.git', 'node_modules', '.venv', 'venv', 'dist', 'build', '__pycache__'}
DECISIONS = {'stack': '001-stack', 'architecture': '002-architecture'}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def text(path):
    return P(path).read_text(encoding='utf-8')


def read(path):
    return json.loads(text(path))


def dump(x):
    return json.dumps(x, ensure_ascii=False, indent=2) + '\n'


def write(path, data):
    p = P(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x', encoding='utf-8') as f:
        f.write(data)


# --- Profiles and folders ---

def profiles():
    return {p.stem: read(p) for p in P('profiles').glob('*.json')}


def architecture(kind):
    if kind == 'fullstack':
        return 'monorepo'
    return 'modular' if kind == 'api' else 'simple'


def skills(profile, kind):
    if kind == 'fullstack':
        return ['system-design', 'code-review', 'feature-delivery', 'debug-regression', 'api-design', 'web-design',
                'spring-check', 'react-check', 'fullstack-check']
    return ['system-design', 'code-review', 'feature-delivery', 'debug-regression', profile['skill'], kind + '-design']


def folders(arch):
    return ['src', 'checks'] + ([f'src/{x}' for x in LAYERS] if arch == 'modular' else [])


FULL_ROOTS = ('backend/src', 'frontend/src', 'frontend/checks')
GENERATED = 'frontend/src/generated/api.ts'


def starter_files():
    root = P('profiles/fullstack/starter')
    return {p.relative_to(root).with_suffix('').as_posix(): text(p)
            for p in sorted(root.rglob('*.in'))}


def init(a):
    require(not P('project.json').exists(), 'Profile already selected')
    profile = profiles()[a.stack]
    require(a.kind in profile['kinds'], 'Unsupported project type for this profile')
    require(a.name.strip(), 'Enter a project name')
    config = dict(name=a.name, kind=a.kind, stack=a.stack, architecture=architecture(a.kind))
    targets = {f'{root}/{s}/SKILL.md': text(f'catalog/{s}/SKILL.md')
               for s in skills(profile, a.kind) for root in ['.agents/skills', '.claude/skills']}
    targets.update(profile['config'])
    for path in profile.get('files', []):
        targets[path] = text(P('profiles', a.stack, path + ('.in' if P(path).suffix in CODE_EXT else '')))
    targets['specs/001/spec.md'] = text('templates/spec.md')
    targets['specs/001/files.txt'] = '# List exact src/ and checks/ paths, one per line.\n'
    if a.stack == 'fullstack':
        targets['specs/001/files.txt'] = '\n'.join([*starter_files(), GENERATED]) + '\n'
    targets['project.json'] = dump(config)
    for path in targets:
        require(not P(path).exists(), f'File already exists: {path}')
    for path, data in targets.items():
        write(path, data)
    for d in profile.get('folders', folders(config['architecture'])):
        P(d).mkdir(parents=True, exist_ok=True)
        P(d, '.gitkeep').touch()
    print(dump(config), 'Skills:', *skills(profile, a.kind))


# --- Documents and approvals ---

def base_docs():
    return sorted(P('docs').rglob('*.md'))


def spec_ids():
    ids = sorted(p.parent.name for p in P('specs').glob('*/spec.md'))
    require('001' in ids and all(re.fullmatch(r'[0-9]{3,}', x) for x in ids), 'Expected numeric specs including 001')
    return ids


# Next.js route folders such as [id], [...path] and [[...path]] are literal names, not patterns.
ROUTE_FOLDER = re.compile(r'(?<=/)(?:\[[\w-]+\]|\[\.\.\.[\w-]+\]|\[\[\.\.\.[\w-]+\]\])(?=/)')


def paths_for(scope):
    path = P('specs', scope, 'files.txt')
    names = [line.strip() for line in text(path).splitlines()
             if line.strip() and not line.strip().startswith('#')]
    require(names, f'List source and test paths in {path}')
    for name in names:
        target = P(name)
        literal = ROUTE_FOLDER.sub('', name) if name.startswith('src/app/') else name
        require(name.startswith(('src/', 'checks/', 'backend/src/', 'frontend/src/', 'frontend/checks/')) and name == target.as_posix()
                and '..' not in target.parts and not re.search(r'[?*\[\]\\]', literal)
                and target.resolve() == P.cwd() / target, f'Invalid scope path: {name}')
    return set(names)


def check_scope(config, extra=None):
    allowed = set()
    for spec in ready(config):
        allowed.update(paths_for(spec))
    actual = {p.as_posix() for root in (*FULL_ROOTS, 'src', 'checks') for p in P(root).rglob('*')
              if (p.is_file() or p.is_symlink()) and p.name != '.gitkeep'
              and '__pycache__' not in p.parts}
    if extra:
        actual.add(extra)
    require(not actual - allowed, f'SCOPE-01 unapproved paths: {sorted(actual - allowed)}')


def optional_files(profile):
    """Dependency and build settings a project may add. Adding, editing or removing one needs a new base approval."""
    return [p for pattern in profile.get('optional', []) for p in sorted(P('.').glob(pattern)) if p.is_file()]


def scope_files(scope, config):
    """base covers product, stack and architecture. Each spec is approved on its own."""
    if scope == 'base':
        profile = profiles()[config['stack']]
        lock = [P(profile['lock'])] if 'lock' in profile and P(profile['lock']).exists() else []
        extra = sorted({P(x) for x in profile.get('files', [])} | set(optional_files(profile)) | set(lock))
        return base_docs() + extra + [P('project.json'), P(f"profiles/{config['stack']}.json")]
    return [P('specs', scope, name) for name in ('spec.md', 'files.txt')]


def digest(scope, config):
    h = hashlib.sha256()
    for p in sorted(scope_files(scope, config)):
        require(p.is_file(), f'Missing file: {p}')
        h.update(dump([p.as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()]).encode())
    return h.hexdigest()


def approval(scope, config):
    """'missing', 'stale' or 'current'."""
    path = P('approvals', f'{scope}.json')
    if not path.is_file():
        return 'missing'
    data = read(path)
    return 'current' if data['owner'].strip() and data['digest'] == digest(scope, config) else 'stale'


def check_doc(path):
    """Checks structure only. A human assesses the content."""
    body = text(path)
    require('TODO' not in body and len(body.strip()) > 80, f'Incomplete: {path}')
    template = P('templates', path.name)
    if not template.exists():
        return
    seen = {}
    for heading in re.findall(r'^## .+$', text(template), re.M):
        parts = body.split(heading + '\n', 1)
        section = parts[1].split('\n## ', 1)[0].strip() if len(parts) == 2 else ''
        require(len(section) >= 15, f'{path}: {heading}')
        words = set(re.findall(r'\w+', section.lower()))
        require(len(words) >= 3, f'Section has no substance: {path}: {heading}')
        require(section not in seen, f'Duplicate section: {path}: {heading} = {seen.get(section)}')
        seen[section] = heading


def validate(specs):
    c = read('project.json')
    p = profiles()[c['stack']]
    require(c['kind'] in p['kinds'] and c['architecture'] == architecture(c['kind']),
            'Architecture or profile mismatch')
    require(c['name'].strip(), 'Project name required')
    for d in p.get('folders', folders(c['architecture'])):
        require(P(d).is_dir(), f'Missing directory: {d}')
    needed = ['docs/vision.md', 'docs/architecture.md'] + [f'docs/decisions/{x}.md' for x in DECISIONS.values()]
    for path in needed + [f'specs/{s}/spec.md' for s in specs]:
        require(P(path).is_file(), f'Missing file: {path}')
    for path in base_docs() + [P('specs', s, 'spec.md') for s in specs]:
        check_doc(path)
    for spec in specs:
        paths_for(spec)
    for key, name in DECISIONS.items():
        require(f'[{c[key]}]' in text(f'docs/decisions/{name}.md'), f'The decision record must include [{c[key]}]')
    for s in skills(p, c['kind']):
        for root in ['.agents/skills', '.claude/skills']:
            copy = P(root, s, 'SKILL.md')
            require(copy.is_file(), f'Missing file: {copy}')
            require(text(copy) == text(f'catalog/{s}/SKILL.md'), f'Skill mismatch: {copy}')
    for path, data in p['config'].items():
        require(all(read(path).get(k) == v for k, v in json.loads(data).items()),
                f'Profile configuration changed: {path}')
    if c['stack'] in ('fullstack', 'react', 'next'):
        root = P('frontend' if c['stack'] == 'fullstack' else '.')
        baseline = P('profiles', c['stack']) / root
        require(text(root/'eslint.config.mjs') == text(baseline/'eslint.config.mjs.in'), 'Lint configuration changed')
        expected = read(baseline/'package.json')['scripts']
        require(read(root/'package.json')['scripts'].items() >= expected.items(), 'Required scripts changed')
    if c['stack'] == 'fullstack':
        require(read('frontend/tsconfig.json')['compilerOptions'].get('strict') is True, 'Strict TypeScript required')
        require('spring-boot-starter-jdbc' in text('backend/pom.xml'), 'Spring JDBC required')
        require(read('contracts/openapi.json')['paths'], 'Empty API contract')
        require(read('frontend/package.json')['scripts']['generate'] == read('profiles/fullstack/frontend/package.json')['scripts']['generate'], 'Client generation changed')
    if c['stack'] == 'react':
        package = read('package.json')
        expected = read('profiles/react/package.json')
        require(package['scripts'].items() >= expected['scripts'].items(), 'Missing React scripts')
        require(read('tsconfig.json')['compilerOptions'].get('strict') is True, 'Strict TypeScript required')
        require('/src/main.tsx' in text('index.html'), 'Missing React entry point')
    if c['stack'] == 'next':
        require(read('tsconfig.json')['compilerOptions'].get('strict') is True, 'Strict TypeScript required')
        require('ignoreBuildErrors' not in text('next.config.mjs'), 'Next.js configuration must not ignore type errors')
    if c['stack'] == 'spring':
        require('spring-boot-starter-webmvc' in text('pom.xml'), 'Missing Spring MVC')
    return c, p


def ready(c):
    """Permission to code: a current base and at least one current spec."""
    require(approval('base', c) != 'missing', 'Approval missing: base')
    require(approval('base', c) == 'current', 'Approval is stale: base')
    states = {s: approval(s, c) for s in spec_ids()}
    stale = [s for s, x in states.items() if x == 'stale']
    require(not stale, f'Approval is stale: {", ".join(stale)}')
    approved = [s for s, x in states.items() if x == 'current']
    require(approved, 'No approved spec')
    drafts = [s for s, x in states.items() if x == 'missing']
    if drafts:
        print('Unapproved drafts:', *drafts)
    return approved


def approve(a):
    require(a.scope == 'base' or a.scope in spec_ids(), f'Unknown spec: {a.scope}')
    c, p = validate([] if a.scope == 'base' else [a.scope])
    if a.scope == 'base' and 'lock' in p:
        folder = P(p['lock']).parent.as_posix()
        command = 'npm install' if folder == '.' else f'npm --prefix {folder} install'
        require(P(p['lock']).is_file(), f'Run {command} first, so that base covers {p["lock"]}')
    require(a.owner.strip(), 'Owner required')
    require(sys.stdin.isatty(), 'A human must approve from an interactive terminal')
    print(f'Files covered by {a.scope}:', *scope_files(a.scope, c), sep='\n  ')
    require(input(f'Type "{a.scope}" to confirm that you reviewed them: ').strip() == a.scope, 'Approval cancelled')
    path = P('approvals', f'{a.scope}.json')
    path.parent.mkdir(exist_ok=True)
    path.write_text(dump(dict(owner=a.owner, digest=digest(a.scope, c))), encoding='utf-8')


# --- Code rules ---

def java_boundaries(root):
    for path in root.rglob('*.java'):
        source = re.sub(r'/\*.*?\*/|//[^\n]*', ' ', text(path), flags=re.S)
        imports = re.findall(r'(?:^|;)\s*import\s+(?:static\s+)?([\w.]+)', source, re.M)
        package = re.search(r'\bpackage\s+([\w.]+)', source)
        layers = set(path.relative_to(root).parts)
        if package:
            layers.update(package[1].split('.'))
        for layer in layers.intersection({'domain', 'application'}):
            for item in imports:
                require(not FORBIDDEN[layer].intersection(item.split('.')), f'ARCH-01 {path}: {item}')
                if layer == 'domain':
                    require(not item.startswith('org.springframework.'), f'ARCH-03 {path}: {item}')


def code_files():
    for root, dirs, names in os.walk('.'):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = P(root, name)
            if path.suffix in CODE_EXT:
                yield path


def tool_files(profile):
    """Configuration covered by the base approval, and files that a framework writes itself."""
    return profile.get('files', []) + profile.get('generated', []) + [p.as_posix() for p in optional_files(profile)]


def check_places(profile):
    """No code may sit outside the checks."""
    for path in code_files():
        if path.as_posix() in tool_files(profile):
            continue
        if profile['kinds'] == ['fullstack'] and path.parts[0] in ('backend', 'frontend'):
            java = path.parts[:4] in [('backend','src','main','java'), ('backend','src','test','java')]
            web = path.parts[:2] in [('frontend','src'), ('frontend','checks')]
            require((java and path.suffix == '.java') or (web and path.suffix in ('.ts','.tsx')),
                    f'CODE-02 unsupported monorepo file: {path}')
            continue
        require(len(path.parts) > 1, f'CODE-01 code at root: {path}')
        require(path.parts[0] in CODE_DIRS, f'CODE-01 code outside src: {path}')
        if path.parts[0] in ('src', 'checks'):
            extensions = {'.tsx', '.ts'} if profile['ext'] == 'tsx' else {'.' + profile['ext']}
            if profile['ext'] == 'java':
                require(path.parts[:3] in [('src','main','java'), ('src','test','java')], f'CODE-02 Java path: {path}')
            require(path.suffix in extensions, f'CODE-02 profile does not check this file type: {path}')


def python_imports(path, body):
    """Full dotted names. Relative imports are resolved from the file location."""
    result = []
    for n in ast.walk(ast.parse(body, filename=str(path))):
        if isinstance(n, ast.Import):
            result += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            base = list(path.parent.parts[:len(path.parent.parts) - n.level + 1]) if n.level else []
            module = '.'.join(base + ([n.module] if n.module else []))
            result += [module] + [f'{module}.{a.name}' for a in n.names]
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == '__import__':
            result.append('importlib')
    return result


JS_TOKEN = re.compile(r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/""", re.S)
JS_IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\s*\(\s*)['"]([^'"]+)['"]""")


def js_imports(path, body):
    clean = JS_TOKEN.sub(lambda m: m.group(1) or ' ', body)
    return [posixpath.normpath(posixpath.join(path.parent.as_posix(), x)) if x.startswith('.') else x
            for x in JS_IMPORT.findall(clean)]


def layer_of(name):
    parts = re.split(r'[./]', name)
    if parts[0] == 'src':
        parts = parts[1:]
    return parts[0] if parts and parts[0] in LAYERS else None


def check_layers(path, imports, profile):
    if path.name in ENTRYPOINTS and len(path.parts) == 2:
        return
    layer = path.parts[1]
    require(layer in LAYERS and len(path.parts) > 2, f'Missing layer: {path}')
    for item in imports:
        target = layer_of(item)
        require(target not in FORBIDDEN[layer], f'ARCH-01 {path}: {item}')
        if layer != 'adapters':
            require(item.split('.')[0] != 'importlib', f'ARCH-02 dynamic import: {path}')
        if layer == 'domain' and target != 'domain' and item not in ('', 'src'):
            require(item.split('.')[0] in profile['domain_allow'], f'ARCH-03 domain depends on an external module {path}: {item}')


def run(*cmd):
    subprocess.run(cmd, check=True)


def maven(*args, target):
    """Settings in .mvn can skip or filter tests, so check the reports instead of trusting the exit code."""
    run('mvn', '-B', '-ntp', '-DskipTests=false', '-Dmaven.test.skip=false', *args, 'clean', 'verify')
    reports = {p.name: ET.parse(p).getroot() for p in (target / 'surefire-reports').glob('TEST-*.xml')}
    ran = {name: int(r.get('tests', 0)) - int(r.get('skipped', 0)) for name, r in reports.items()}
    require(ran.pop('TEST-standards.ArchitectureTest.xml', 0) > 0, 'JAVA-01 the architecture test did not run')
    require(sum(ran.values()) > 0, 'JAVA-01 no project tests ran')


def verify(c, p):
    for cmd in p['commands']:
        require(shutil.which(cmd), f'Tool not found: {cmd}')
    check_places(p)
    if c['stack'] == 'fullstack':
        check_scope(c, GENERATED)
        java_boundaries(P('backend/src/main/java'))
        require(P('frontend/package-lock.json').is_file(), 'Run npm --prefix frontend install')
        require(any(P('frontend/checks').rglob('*.test.ts*')), 'No UI tests')
        require(any(P('backend/src/test/java').rglob('*.java')), 'No Java tests')
        run('docker', 'compose', 'config', '-q')
        maven('-f', 'backend/pom.xml', target=P('backend/target'))
        for script in ('contract', 'generate', 'lint', 'typecheck', 'test', 'build'):
            run('npm', '--prefix', 'frontend', 'run', script)
        return
    if c['stack'] == 'spring':
        check_scope(c)
        require(any(P('src/test/java').rglob('*.java')), 'No Java tests')
        java_boundaries(P('src/main/java'))
        maven(target=P('target'))
        return
    if c['stack'] == 'react':
        check_scope(c)
        require(P('package-lock.json').is_file(), 'Run npm install and commit package-lock.json')
        require(P('src/main.tsx').is_file(), 'Missing src/main.tsx')
        require(any(P('checks').rglob('*.test.ts*')), 'No TypeScript tests')
        for script in ('lint', 'typecheck', 'test', 'build'):
            run('npm', 'run', script)
        return
    if c['stack'] == 'next':
        check_scope(c)
        require(P('package-lock.json').is_file(), 'Run npm install and commit package-lock.json')
        require(P('src/app/layout.tsx').is_file() and P('src/app/page.tsx').is_file(), 'Missing src/app/layout.tsx or page.tsx')
        require(any(P('checks').rglob('*.spec.ts')), 'No browser tests')
        for script in ('lint', 'typecheck', 'build', 'test'):
            run('npm', 'run', script)
        return
    python = p['ext'] == 'py'
    sources = sorted(P('src').rglob('*.' + p['ext']))
    require(sources, 'No source files in src')
    tests = sorted(P('checks').rglob('test_*.py' if python else '*.test.mjs'))
    require(tests, 'No tests found')
    for path in sources + tests:
        if not python:
            run('node', '--check', str(path))
        imports = (python_imports if python else js_imports)(path, text(path))
        if c['architecture'] == 'modular' and path.parts[0] == 'src':
            check_layers(path, imports, p)
    check_scope(c)
    (python_tests if python else node_tests)(tests)


def python_tests(_):
    with tempfile.TemporaryDirectory() as cache:
        sys.pycache_prefix = cache
        sys.dont_write_bytecode = True
        suite = unittest.defaultTestLoader.discover('checks')
        require(suite.countTestCases(), '0 tests')
        result = unittest.TextTestRunner().run(suite)
    require(result.wasSuccessful() and result.testsRun > len(result.skipped), 'Tests failed')


def node_tests(tests):
    result = subprocess.run(['node', '--test', '--test-reporter=tap', *map(str, tests)],
                            encoding='utf-8', stdout=subprocess.PIPE)
    print(result.stdout)
    require(result.returncode == 0 and re.search(r'^# pass [1-9]', result.stdout, re.M), 'JS tests failed')


# --- Commands ---

def ci():
    """Plan PR: documents. Code PR: approvals and code. Template: no project leftovers."""
    if not P('project.json').exists():
        left = [x for x in ['src', 'checks', 'specs', 'approvals', 'frontend', 'backend'] if P(x).exists()]
        require(not left, f'project.json is missing but project files exist: {left}')
        for path in code_files():
            require(path.parts[0] in CODE_DIRS, f'CODE-01 project not initialized: {path}')
        return 'template'
    config_files = tool_files(profiles()[read('project.json')['stack']])
    has_code = any(x.parts[0] in ('src', 'checks') or x.parts[0] not in CODE_DIRS
                   for x in code_files() if x.as_posix() not in config_files) or any(
        f.is_file() and f.name != '.gitkeep' and '__pycache__' not in f.parts
        for root in (*FULL_ROOTS, 'src', 'checks') for f in P(root).rglob('*'))
    require(not any(len(x.parts) == 1 and x.as_posix() not in config_files for x in code_files()), 'CODE-01 root source')
    if not has_code:
        validate(spec_ids())
        return 'plan'
    c, p = validate(ready(read('project.json')))
    verify(c, p)
    return 'code'


def main():
    sys.path.insert(0, str(P.cwd()))
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(required=True, dest='action')
    i = sub.add_parser('init')
    i.add_argument('name')
    i.add_argument('kind', choices=['api', 'cli', 'web', 'fullstack'])
    i.add_argument('stack', choices=profiles())
    x = sub.add_parser('approve')
    x.add_argument('scope', help='base or a spec folder such as 001')
    x.add_argument('owner')
    for name in ['plan', 'ready', 'verify', 'ci', 'starter']:
        command = sub.add_parser(name)
        if name == 'ready':
            command.add_argument('--path')
    r = sub.add_parser('skills')
    r.add_argument('task', choices=['plan', 'feature', 'bug', 'review'])
    r.add_argument('--area', choices=['backend', 'frontend', 'all'], default='all')
    brief.register(sub)
    a = parser.parse_args()
    if a.action == 'revise':
        return brief.revise(a)
    if a.action == 'remember':
        return brief.remember(a)
    if a.action == 'knowledge':
        return brief.audit()
    if a.action == 'ci':
        brief.audit()
    if a.action in ('context', 'handoff'):
        c = read('project.json')
        selected = route(c, getattr(a, 'task', 'plan'), a.area, skills(profiles()[c['stack']], c['kind']))
        return brief.session(a, c, selected, scope_files('base', c),
                             lambda key: approval(key, c), profiles())
    if a.action in ('init', 'plan', 'ci', 'verify', 'ready', 'approve', 'starter'):
        registry()
    if a.action == 'skills':
        c = read('project.json')
        print(dump(route(c, a.task, a.area, skills(profiles()[c['stack']], c['kind']))))
        return
    note = ''
    if a.action == 'init':
        return init(a)
    if a.action == 'approve':
        approve(a)
    elif a.action == 'ci':
        note = ci()
    elif a.action == 'plan':
        validate(spec_ids())
    else:
        c, p = validate(ready(read('project.json')))
        if a.action == 'starter':
            require(c['stack'] == 'fullstack', 'Starter requires the fullstack profile')
            files = starter_files()
            check_scope(c, GENERATED)
            for path in files:
                check_scope(c, path)
                require(not P(path).exists(), f'File already exists: {path}')
            for path, body in files.items():
                write(path, body)
        if a.action == 'ready':
            check_scope(c, a.path)
        if a.action == 'verify':
            verify(c, p)
    print('PASS', a.action, note)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, SyntaxError, subprocess.CalledProcessError) as e:
        sys.exit(f'STOP: {e}')
