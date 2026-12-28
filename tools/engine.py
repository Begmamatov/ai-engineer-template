"""AI Engineer 0.1.0. Run from project root."""
import argparse, ast, hashlib, json, re, subprocess, sys, shutil
from pathlib import Path as P

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def write(path, data):
    p = P(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x') as f:
        f.write(data)

def dump(x):
    return json.dumps(x, ensure_ascii=False, indent=2) + '\n'

def read(p):
    return json.loads(P(p).read_text())

def profiles():
    return {p.stem: read(p) for p in P('profiles').glob('*.json')}

def skills(profile, kind=None):
    return ['feature-delivery', 'debug-regression', profile['skill'], (kind or read('project.json')['kind'])+'-design']

def docs():
    return sorted(P('docs').rglob('*.md')) + [P('specs/001/spec.md')]

def files(profile):
    return [P(x) for x in ['AGENTS.md','CLAUDE.md','SKILLS.md','project.json','tools/engine.py',
            '.github/workflows/ci.yml','docs/vision.md','docs/architecture.md','docs/decisions/001-stack.md',
            'docs/decisions/002-architecture.md','specs/001/spec.md']] + list(P('profiles').glob('*.json')) + docs() + list(P('specs').glob('*/spec.md')) + [
            P(root)/s/'SKILL.md' for root in ['.agents/skills','.claude/skills'] for s in skills(profile)] + [P(x) for x in profile['config']]

def digest(profile):
    h = hashlib.sha256()
    for p in sorted(set(files(profile))):
        require(p.is_file(), f'Missing file: {p}')
        h.update(dump([str(p),p.read_text()]).encode())
    return h.hexdigest()

def init(a):
    require(not P('project.json').exists(), 'Profile already selected')
    profile = profiles()[a.stack]
    require(a.kind in profile['kinds'], 'Unsupported project type for this profile')
    arch = 'modular' if a.kind == 'api' else 'simple'
    config = dict(name=a.name,kind=a.kind,stack=a.stack,architecture=arch)
    require(a.name.strip(), 'Enter a project name')
    targets = {f'{root}/{s}/SKILL.md':P(f'catalog/{s}/SKILL.md').read_text()
               for s in skills(profile,a.kind) for root in ['.agents/skills','.claude/skills']}
    targets.update(profile['config'])
    targets['specs/001/spec.md'] = P('templates/spec.md').read_text()
    targets['project.json'] = dump(config)
    for path in targets:
        require(not P(path).exists(),f'File already exists: {path}')
    for path,data in targets.items():
        write(path,data)
    for d in folders(config):
        P(d).mkdir(parents=True, exist_ok=True)
        P(d,'.gitkeep').touch()
    print(dump(config), 'Skills:',*skills(profile))

def folders(c):
    return ['src','checks'] + (['src/domain','src/application','src/adapters'] if c['architecture']=='modular' else [])

def validate():
    c = read('project.json')
    p = profiles()[c['stack']]
    require(c['kind'] in p['kinds'] and c['architecture']==('modular' if c['kind']=='api' else 'simple'), 'Architecture or profile mismatch')
    require(c['name'].strip(),'Project name required')
    for d in folders(c):
        require(P(d).is_dir(),f'Missing directory: {d}')
    value = digest(p)
    for path in set(docs() + list(P('specs').glob('*/spec.md'))):
        body = path.read_text()
        require('TODO' not in body and len(body.strip())>80,f'Incomplete: {path}')
        template = P('templates',path.name)
        if template.exists():
            for heading in re.findall(r'^## .+$',template.read_text(),re.M):
                section = body.split(heading+'\n',1)
                require(len(section)==2 and len(section[1].split('\n## ',1)[0].strip())>=15,f'{path}: {heading}')
    for key,path in [('stack','001-stack'),('architecture','002-architecture')]:
        require('['+c[key]+']' in P(f'docs/decisions/{path}.md').read_text(),f'The decision record must include [{c[key]}]')
    for s in skills(p):
        content = P(f'.agents/skills/{s}/SKILL.md').read_text()
        require(content==P(f'catalog/{s}/SKILL.md').read_text()==P(f'.claude/skills/{s}/SKILL.md').read_text() and f'name: {s}\n' in content and 'description:' in content,f'Skill mismatch: {s}')
    for path,data in p['config'].items():
        require(all(read(path).get(k)==v for k,v in json.loads(data).items()),f'Profile configuration changed: {path}')
    for cmd in p['commands']:
        require(shutil.which(cmd),f'Tool not found: {cmd}')
    return c,p,value

def run(*cmd):
    subprocess.run(cmd,check=True)

def verify(c,p):
    ext = p['ext']
    files = list(P('src').rglob('*.'+ext))
    require(files,'No source files in src')
    pattern = 'test_*.py' if ext=='py' else '*.test.mjs'
    tests = list(P('checks').rglob(pattern))
    require(tests,'No tests found')
    for path in files+tests:
        body = path.read_text()
        if ext=='py':
            tree = ast.parse(body,filename=str(path))
            imports = [n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
            imports += [a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names]
            imports += [a.name for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) for a in n.names]
        else:
            run('node','--check',str(path))
            imports = re.findall(r"""(?:from\s*|import\s*\(?\s*|require\s*\(\s*)['"]([^'"]+)""",body)
        if c['architecture']=='modular' and path.parts[0]=='src':
            require(path.parts[1] in ['domain','application','adapters'] or path.name in ['__init__.py','main.py','main.mjs'],f'Missing layer: {path}')
            forbidden = {'domain':{'adapters','application'},'application':{'adapters'}}.get(path.parts[1],set())
            for item in imports:
                require(not forbidden.intersection(re.split(r'[./]',item)),f'ARCH-01 {path}: {item}')
    if ext=='py':
        import unittest, tempfile
        cache = tempfile.TemporaryDirectory()
        sys.pycache_prefix = cache.name
        sys.dont_write_bytecode = True
        suite = unittest.defaultTestLoader.discover('checks')
        require(suite.countTestCases(),'0 tests')
        result = unittest.TextTestRunner().run(suite)
        cache.cleanup()
        require(result.wasSuccessful() and result.testsRun>len(result.skipped),'Tests failed')
    else:
        result = subprocess.run(['node','--test','--test-reporter=tap',*map(str,tests)],text=True,stdout=subprocess.PIPE)
        print(result.stdout)
        require(result.returncode == 0 and re.search(r'^# pass [1-9]',result.stdout,re.M),'JS tests failed')

def main():
    sys.path.insert(0,str(P.cwd()))
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(required=True,dest='action')
    i = sub.add_parser('init')
    i.add_argument('name')
    i.add_argument('kind',choices=['api','cli','web'])
    i.add_argument('stack',choices=profiles())
    sub.add_parser('approve').add_argument('owner')
    for name in ['plan','ready','verify']:
        sub.add_parser(name)
    a = parser.parse_args()
    if a.action=='init':
        return init(a)
    c,p,value = validate()
    if a.action=='approve':
        require(a.owner.strip(),'Owner required')
        P('approval.json').write_text(dump(dict(owner=a.owner,digest=value)))
    elif a.action!='plan':
        approval = read('approval.json')
        require(approval['owner'].strip() and approval['digest']==value,'Approval is stale')
        if a.action=='verify':
            verify(c,p)
    print('PASS',a.action,c['name'])

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,SyntaxError,subprocess.CalledProcessError) as e:
        sys.exit(f'STOP: {e}')
