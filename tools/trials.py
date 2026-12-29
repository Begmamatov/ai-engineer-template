"""Run paired trials of one skill. Each attempt gets a new repository, home folder and process group.

This isolates sessions, not permissions: the harness and its code run as the current user."""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any
from uuid import uuid4
from evaluate import evaluate
from observations import check, normalize
from registry import registry, resolve

LOCAL = Path('evals/local')
SUPPORT = Path('evals/support')
ARMS = ('without', 'with')
NAME = r'[a-z0-9][a-z0-9-]*'
SKILL_ROOTS = ('.agents', '.claude')
FIELDS = {'dataset', 'model', 'harness', 'skill', 'command', 'tasks', 'trials', 'attempts', 'timeout_seconds',
          'limit_usd', 'reserve_usd', 'pass_env'}
GRADER_SECONDS = 60
NO_USAGE = dict(tokens=None, token_unit='unavailable', cost_usd=None, cost_source='unavailable')
# Fixed values give the same case the same commit ID on every machine.
GIT = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1',
       **{f'GIT_{who}_{key}': value for who in ('AUTHOR', 'COMMITTER')
          for key, value in dict(NAME='case', EMAIL='case@example.invalid', DATE='2026-01-01T00:00:00Z').items()}}


def require(ok: object, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def usd(value: float) -> float:
    return round(value, 9)  # sums of cents must not cross the limit through float error


def git(folder: Path, *args: str) -> str:
    # Inherited settings such as GIT_DIR from a hook would redirect these commands to the caller's repository.
    clean = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    return subprocess.run(['git', *args], cwd=folder, env={**clean, **GIT}, check=True,
                          stdout=subprocess.PIPE, encoding='utf-8', errors='replace').stdout


def environment(home: Path, **extra: str) -> dict[str, str]:
    for name in ('home', 'tmp'):
        (home / name).mkdir(parents=True, exist_ok=True)
    return {'PATH': os.environ['PATH'], 'LANG': 'C.UTF-8', 'HOME': str(home / 'home'), 'TMPDIR': str(home / 'tmp'), **extra}


def read_experiment(path: Path) -> dict[str, Any]:
    c = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(c, dict) and set(c) == FIELDS, f'The experiment needs exactly: {", ".join(sorted(FIELDS))}')
    require(c['dataset'] in ('fixture', 'observed'), 'Set dataset to fixture or observed')
    for key in ('model', 'harness'):
        require(isinstance(c[key], str) and c[key].strip(), f'Invalid {key}')
    for key in ('command', 'tasks', 'pass_env'):
        require(isinstance(c[key], list) and all(isinstance(x, str) and x for x in c[key]), f'{key} must list strings')
    require(c['command'] and c['tasks'] and len(set(c['tasks'])) == len(c['tasks']), 'List a command and unique tasks')
    for key in ('trials', 'attempts'):
        require(type(c[key]) is int and c[key] > 0, f'{key} must be a positive integer')
    for key in ('timeout_seconds', 'limit_usd', 'reserve_usd'):
        require(type(c[key]) in (int, float) and math.isfinite(c[key]) and c[key] > 0, f'{key} must be above zero')
    require(c['skill'] in registry(), f'Unknown skill: {c["skill"]}')
    for name in c['command']:
        require(not name.startswith('{root}/') or Path(name.removeprefix('{root}/')).is_file(), f'Script not found: {name}')
    require(shutil.which(c['command'][0]), f'Command not found: {c["command"][0]}')
    # Without credentials a fixture cannot spend money, so it does not need the owner's confirmation.
    require(c['dataset'] == 'observed' or not c['pass_env'], 'Only observed runs may pass environment variables')
    for name in c['pass_env']:
        require(name in os.environ, f'Set the environment variable {name}')
    return c


def read_files(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).with_suffix('').as_posix(): p.read_bytes() for p in sorted(folder.rglob('*.in'))}


def harness_id(command: list[str]) -> str:
    """The command and the scripts it names hold the tool permissions. Paths and the model stay out of the digest."""
    scripts = [Path(x.removeprefix('{root}/')).read_bytes().hex() for x in command if x.startswith('{root}/')]
    return digest(json.dumps([command, *scripts] if scripts else command).encode())[:12]


def expand(c: dict[str, Any]) -> list[str]:
    return [x.replace('{root}', str(Path.cwd())).replace('{model}', c['model']) for x in c['command']]


def read_case(task: str, skill: str) -> dict[str, Any]:
    require(re.fullmatch(NAME, task), f'Invalid task: {task}')
    folder = Path('evals/cases', task)
    grader = Path('evals/graders', task + '.py.in').read_bytes()
    prompt = (folder / 'prompt.md').read_bytes()
    files = read_files(folder / 'start')
    require(files, f'No starting files for {task}')
    # Skills refer to the spec, the profile and engine.py. Both arms start with the same small versions of them.
    extra = {**read_files(SUPPORT), 'specs/001/spec.md': prompt,
             'specs/001/files.txt': '\n'.join([*files, f'checks/test_{task.replace("-", "_")}.py', '']).encode(),
             'project.json': (json.dumps(dict(name=task, kind='cli', stack='python', architecture='simple')) + '\n').encode()}
    require(not set(files) & set(extra), f'{task} redefines {sorted(set(files) & set(extra))}')
    files.update(extra)
    require(not any(f'/skills/{skill}/' in name for name in files), f'{task} already contains the skill')
    return dict(task=task, prompt=prompt, files=files, grader=grader)


def create(case: dict[str, Any], repo: Path) -> str:
    """A repository of its own. Linked worktrees would share branches and stashes between attempts."""
    for name, data in case['files'].items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_bytes(data)
    git(repo, 'init', '-q', '-b', 'main')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'start')
    require(not git(repo, 'status', '--porcelain', '--ignored'), f'The worktree is not clean: {case["task"]}')
    return git(repo, 'rev-parse', 'HEAD').strip()


def install(repo: Path, skill: str, arm: str) -> None:
    """Required skills go to both arms. Only the measured skill differs."""
    for name in resolve(registry(), [skill]):
        if name != skill or arm == 'with':
            for root in SKILL_ROOTS:
                target = repo / root / 'skills' / name
                target.mkdir(parents=True, exist_ok=True)
                shutil.copy(Path('catalog', name, 'SKILL.md'), target)


def execute(command: list[str], cwd: Path, env: dict[str, str], prompt: bytes, log: Path, timeout: float) -> tuple[str, float]:
    with tempfile.TemporaryFile() as stdin, log.open('wb') as output:
        stdin.write(prompt)
        stdin.seek(0)
        start = time.monotonic()
        process = subprocess.Popen(command, cwd=cwd, env=env, stdin=stdin, stdout=output, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            outcome = 'finished' if process.wait(timeout) == 0 else 'error'
        except subprocess.TimeoutExpired:
            outcome = 'timeout'
        except KeyboardInterrupt:
            outcome = 'interrupted'
        seconds = time.monotonic() - start
        try:
            os.killpg(process.pid, signal.SIGKILL)  # also ends children that outlive the harness
        except (ProcessLookupError, PermissionError):
            pass
        process.wait()
    return outcome, max(round(seconds, 3), 0.001)


def read_usage(path: Path) -> dict[str, Any]:
    """Only what the harness reported. Anything it left out stays unavailable."""
    if not path.exists():
        return dict(NO_USAGE)
    data = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(data, dict) and set(data) <= set(NO_USAGE), 'unknown usage fields')
    return {**NO_USAGE, **data}


def grade(grader: Path, repo: Path, home: Path) -> bool:
    """The grader sees the files, not the arm. A missing verdict is an error and never a failed trial."""
    r = subprocess.run([sys.executable, '-I', str(grader), str(repo)], cwd=home, env=environment(home / 'grader'),
                       capture_output=True, encoding='utf-8', timeout=GRADER_SECONDS)
    require(r.returncode == 0, f'exit code {r.returncode}: {r.stderr.strip()[-300:]}')
    verdict = json.loads(r.stdout)
    require(isinstance(verdict, dict) and type(verdict.get('passed')) is bool, 'no boolean verdict')
    return verdict['passed']


def attempt(c: dict[str, Any], case: dict[str, Any], identity: dict[str, Any], out: Path) -> tuple[dict[str, Any], str]:
    """One record and, if the experiment cannot continue, the reason."""
    run_id = uuid4().hex
    logs = out / run_id
    logs.mkdir()
    stop = ''
    with tempfile.TemporaryDirectory(prefix='trial-', ignore_cleanup_errors=True) as temporary:
        base = Path(temporary).resolve()
        repo, usage, grader = base / 'work', base / 'usage.json', base / 'grader' / 'grader.py'
        repo.mkdir()
        revision = create(case, repo)
        install(repo, c['skill'], identity['arm'])
        env = environment(base, TRIAL_USAGE=str(usage), **{name: os.environ[name] for name in c['pass_env']})
        record = dict(schema=2, dataset=c['dataset'], run_id=run_id, revision=revision, model=c['model'],
                      harness=c['harness'], skill=c['skill'], seconds=1, outcome='error', evidence=run_id,
                      interventions=0,  # nobody can answer the harness during an attempt
                      **identity, **NO_USAGE)
        check(record)  # before spending anything
        outcome, seconds = execute(expand(c), repo, env, case['prompt'], logs / 'output.txt', c['timeout_seconds'])
        record['seconds'] = seconds
        try:
            reported = {**record, **read_usage(usage)}
            check(reported)
            record = reported
        except (ValueError, OSError, TypeError) as exc:
            stop = f'Invalid usage report: {exc}'
        for root in SKILL_ROOTS:
            shutil.rmtree(repo / root, ignore_errors=True)
        if outcome == 'interrupted':
            stop, outcome = 'Interrupted', 'error'
        if outcome == 'finished':
            grader.parent.mkdir(exist_ok=True)
            grader.write_bytes(case['grader'])
            try:
                outcome = 'passed' if grade(grader, repo, base) else 'failed'
            except KeyboardInterrupt:
                stop, outcome = 'Interrupted', 'error'
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                stop, outcome = f'The grader for {case["task"]} is broken: {exc}', 'error'
        record['outcome'] = outcome
        try:
            patch = changes(case, repo, base / 'fresh')
            (logs / 'changes.patch').write_bytes(patch)
            record['evidence'] = f'{run_id} patch sha256:{digest(patch)}'
        except (OSError, subprocess.SubprocessError) as exc:
            stop = stop or f'The changes could not be saved: {exc}'
        return record, stop


def changes(case: dict[str, Any], repo: Path, fresh: Path) -> bytes:
    """Compare the files with a new copy of the start, because the agent may have rewritten its history."""
    fresh.mkdir()
    create(case, fresh)
    start = (f'--git-dir={fresh / ".git"}', f'--work-tree={repo}')
    git(repo, *start, 'add', '-A', '--force')
    return git(repo, *start, 'diff', '--cached', '--no-ext-diff', 'HEAD').encode()


def confirm(c: dict[str, Any]) -> None:
    require(sys.stdin.isatty(), 'A human must start observed runs from an interactive terminal')
    most = len(c['tasks']) * c['trials'] * c['attempts'] * len(ARMS)
    print(f'Command: {expand(c)}\nModel: {c["model"]}\nVariables passed: {c["pass_env"]}\n'
          f'At most {most} paid attempts, {c["reserve_usd"]} USD reserved for each. Limit: {c["limit_usd"]} USD.',
          file=sys.stderr)
    print('Type the limit in USD to start: ', end='', file=sys.stderr, flush=True)
    require(sys.stdin.readline().strip() == str(c['limit_usd']), 'Cancelled')


def append(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open('a', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row) + '\n')


def run(c: dict[str, Any], out: Path) -> tuple[list[dict[str, Any]], int, str]:
    """Matched observations, the number of unmatched attempts and the reason for an early stop."""
    cases = [read_case(task, c['skill']) for task in c['tasks']]
    version = registry()[c['skill']]['version']
    if c['dataset'] == 'observed':
        confirm(c)
    out.mkdir(parents=True)
    c = {**c, 'harness': f'{c["harness"]} command:{harness_id(c["command"])}'}
    budget = f'timeout={c["timeout_seconds"]}s attempts={c["attempts"]}'
    matched: list[dict[str, Any]] = []
    charged = 0.0
    for trial in range(c['trials']):
        for index, case in enumerate(cases):
            if usd(charged + c['reserve_usd'] * c['attempts'] * len(ARMS)) > c['limit_usd']:
                return matched, 0, 'The next pair could exceed the spending limit'
            pair: list[dict[str, Any]] = []
            for arm in ARMS if (trial + index) % 2 == 0 else ARMS[::-1]:
                for number in range(1, c['attempts'] + 1):
                    if usd(charged + c['reserve_usd']) > c['limit_usd']:
                        return matched, len(pair), 'The next attempt could exceed the spending limit'
                    identity = dict(task=case['task'], trial=f'{trial + 1:02}', arm=arm, attempt=number, version=version,
                                    budget=budget, prompt_id=digest(case['prompt'])[:12], grader=digest(case['grader'])[:12])
                    row, stop = attempt(c, case, identity, out)
                    append(out / 'attempts.jsonl', [row])
                    pair.append(row)
                    charged += c['reserve_usd'] if row['cost_usd'] is None else row['cost_usd']
                    if stop:
                        return matched, len(pair), stop
                    if row['outcome'] == 'passed':
                        break
            append(out / 'observations.jsonl', pair)
            matched += pair
    return matched, 0, ''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('experiment', type=Path)
    parser.add_argument('name', help=f'New folder below {LOCAL}')
    a = parser.parse_args()
    require(re.fullmatch(NAME, a.name), 'Use lowercase letters, digits and hyphens for the name')
    out = LOCAL / a.name
    require(not out.exists(), f'Results already exist: {out}')
    matched, unmatched, stop = run(read_experiment(a.experiment), out)
    if matched:
        print(json.dumps(evaluate(normalize(matched)), indent=2, allow_nan=False))
    if stop:
        noun = 'attempt' if unmatched == 1 else 'attempts'
        raise ValueError(f'{stop}. {unmatched} {noun} without a pair. See {out}/attempts.jsonl')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f'STOP: {error}')
