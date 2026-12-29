"""Deterministic skill selection. No network requests or LLM calls."""
import json
import re
from pathlib import Path


def registry():
    root = Path('catalog')
    entries = json.loads((root / 'registry.json').read_text())
    if set(entries) != {p.parent.name for p in root.glob('*/SKILL.md')}:
        raise ValueError('SKILL-01 catalog and registry differ')
    for key, entry in entries.items():
        body = (root / key / 'SKILL.md').read_text()
        if not (re.fullmatch('[a-z0-9-]+', key) and body.startswith('---\nname: '+key+'\n')
                and re.search(r'^description: .+', body, re.M) and '\n---\n' in body
                and 'tools/engine.py' in body and re.fullmatch(r'\d+\.\d+\.\d+', entry['version'])):
            raise ValueError(f'SKILL-02 invalid metadata: {key}')
        for dep in entry['requires']:
            if dep not in entries or not set(entry['profiles']) <= set(entries[dep]['profiles']):
                raise ValueError(f'SKILL-03 incompatible dependency: {key} -> {dep}')
    resolve(entries, entries)
    return entries


def resolve(entries, roots):
    ordered: list[str] = []
    active: set[str] = set()

    def visit(key):
        if key in active:
            raise ValueError(f'SKILL-04 dependency cycle at {key}')
        if key in ordered:
            return
        active.add(key)
        for dep in entries[key]['requires']:
            visit(dep)
        active.remove(key)
        ordered.append(key)

    for key in roots:
        visit(key)
    return ordered


def route(config, task, area, installed):
    entries = registry()
    stack, kind = config['stack'], config['kind']
    if area != 'all' and kind != 'fullstack':
        raise ValueError('Select an area only for fullstack')
    roots = [{'feature':'feature-delivery', 'bug':'debug-regression', 'review':'code-review',
              'plan':'system-design'}[task]]
    if task != 'plan':
        if kind == 'fullstack':
            roots += {'backend':['api-design','spring-check'], 'frontend':['web-design','react-check'],
                      'all':['fullstack-check']}[area]
        else:
            roots += [kind + '-design', stack + '-check' if stack != 'javascript' else 'node-check']
    result = []
    for key in resolve(entries, roots):
        if key not in installed or stack not in entries[key]['profiles']:
            raise ValueError('SKILL-05 unsupported skill: ' + key)
        path = Path('catalog', key, 'SKILL.md')
        for folder in ['.agents/skills', '.claude/skills']:
            if (Path(folder)/key/'SKILL.md').read_bytes() != path.read_bytes():
                raise ValueError('Skill mismatch: ' + key)
        result.append(dict(skill=key, version=entries[key]['version'], path=str(path)))
    return result
