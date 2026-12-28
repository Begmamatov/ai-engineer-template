"""Claude Code PreToolUse hook: blocks unapproved code and agent self-approval.

Exit code 2 blocks the action. Shell matching is a heuristic, so this is the first
barrier only. Required review and checks on the Git host are the final one.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get('CLAUDE_PROJECT_DIR') or Path(__file__).resolve().parents[2]).resolve()
PROTECTED = ('tools/', '.claude/', '.github/', 'profiles/', 'catalog/', 'templates/')
WRITES = re.compile(r'>|\b(tee|cp|mv|rm|touch|install|dd|truncate|ln|patch)\b|\bsed\s+-\w*i|\bgit\s+apply\b'
                    r'|\b(python3?|node|perl|ruby)\s+(-\w*[ce]|-|<<)')


def block(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def check_path(name):
    if name.startswith('approvals/'):
        block('Only a human creates approvals, through engine.py approve.')
    if name.startswith(PROTECTED):
        block(f'{name} is an engineering standard. Propose the change to the owner.')
    if name.startswith(('src/', 'checks/', 'backend/src/', 'frontend/src/', 'frontend/checks/')):
        r = subprocess.run([sys.executable, 'tools/engine.py', 'ready'] + ([] if name.endswith('/') else ['--path', name]), cwd=ROOT,
                           capture_output=True, encoding='utf-8')
        if r.returncode:
            block(f'Coding is not approved yet. {r.stderr.strip()}')


def main():
    event = json.load(sys.stdin)
    data = event['tool_input']
    command = data.get('command', '')
    if re.search(r'engine\.py["\']?\s+approve\b', command):
        block('Only a human runs approve.')
    if not (ROOT / 'project.json').exists():
        return  # Working on the template itself: project rules do not apply.
    target = data.get('file_path') or data.get('notebook_path')
    if target:
        path = Path(event.get('cwd') or ROOT, target).resolve()
        if path.is_relative_to(ROOT):
            check_path(path.relative_to(ROOT).as_posix())
    command = re.sub(r'\d?>(&\d|\s*/dev/null)', '', command)  # redirecting output is not a project write
    if WRITES.search(command):
        for name in re.findall(r'(?:approvals|backend/src|frontend/src|frontend/checks|src|checks|tools|\.claude|\.github|profiles|catalog|templates)/', command):
            # running engine.py is not a write
            if name == 'tools/' and not re.search(r'(>|\b(tee|cp|mv|rm|sed)\b)[^|;&]*tools/', command):
                continue
            check_path(name)


try:
    main()
except Exception as e:  # noqa: BLE001 - fail closed
    block(f'guard error: {e}')
