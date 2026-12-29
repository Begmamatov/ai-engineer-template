"""Run in CI after installing tools/quality.txt."""
import json
import subprocess
import sys
from pathlib import Path


def run(module: str, *args: str) -> None:
    subprocess.run([sys.executable, '-m', module, *args], check=True)


config = Path('project.json')
project = config.exists() and json.loads(config.read_text())['stack'] == 'python'
targets = ['tools/registry.py', 'tools/python_quality.py', 'tools/observations.py']
if project:
    targets += ['src', 'checks']
run('ruff', 'check', '--select', 'E9,F,B', *targets)
run('mypy', '--check-untyped-defs', '--explicit-package-bases', *targets)
if project and Path('requirements.txt').exists():
    run('pip_audit', '-r', 'requirements.txt')
