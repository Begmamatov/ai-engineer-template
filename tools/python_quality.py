"""Run in CI after installing tools/quality.txt."""
import json
import subprocess
import sys
from pathlib import Path


def run(module: str, *args: str) -> None:
    subprocess.run([sys.executable, '-m', module, *args], check=True)


config = Path('project.json')
project = config.exists() and json.loads(config.read_text())['stack'] == 'python'
targets = ['tools/registry.py', 'tools/python_quality.py', 'tools/observations.py', 'tools/harness_claude.py']
if project:
    # mypy fails on a folder without Python files, which is normal before the plan is approved.
    targets += [folder for folder in ('src', 'checks') if any(Path(folder).rglob('*.py'))]
run('ruff', 'check', '--select', 'E9,F,B', 'tools/trials.py', *targets)
run('mypy', '--check-untyped-defs', '--explicit-package-bases', *targets)
run('mypy', '--check-untyped-defs', 'tools/trials.py')  # imports its neighbors by plain name
if project and Path('requirements.txt').exists():
    run('pip_audit', '-r', 'requirements.txt')
