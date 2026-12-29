"""Versioned run records for paired experiments. Never calls a model or fills in missing usage."""
import argparse
import json
import math
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

Record = dict[str, Any]

SCHEMAS = (1, 2)  # 2 adds interventions
EXPERIMENT = ('dataset', 'model', 'harness', 'skill', 'version', 'budget')
FIXTURE = ('revision', 'prompt_id', 'grader')
LABELS = (*EXPERIMENT, *FIXTURE, 'run_id', 'task', 'trial', 'evidence')
CHOICES = {
    'dataset': ('fixture', 'observed'),
    'arm': ('without', 'with'),
    'outcome': ('passed', 'failed', 'timeout', 'error'),
    'token_unit': ('total', 'uncached', 'unavailable'),
    'cost_source': ('billed', 'estimated', 'unavailable'),
}
USAGE = {'tokens': 'token_unit', 'cost_usd': 'cost_source'}
FIELDS = {'schema', 'attempt', 'seconds', *LABELS, *CHOICES, *USAGE}
# The same credential patterns as tools/context.py.
SECRET = re.compile(r'(?i)bearer\s+\S+|-----BEGIN .*PRIVATE KEY|(?:password|api[_-]?key|secret|token)\s*[:=]\s*\S+')


def require(ok: object, reason: str) -> None:
    if not ok:
        raise ValueError(f'OBS-01 {reason}')


def check(row: Record) -> None:
    require('schema' in row, 'Missing field: schema')
    require(type(row['schema']) is int and row['schema'] in SCHEMAS, f'Invalid schema: expected one of {SCHEMAS}')
    fields = FIELDS | ({'interventions'} if row['schema'] == 2 else set())
    for key in sorted(fields - set(row)):
        require(False, f'Missing field: {key}')
    for key in sorted(set(row) - fields):
        require(False, f'Unknown field: {key}')
    for key in LABELS:
        value = row[key]
        require(isinstance(value, str) and 0 < len(value.strip()) <= 1000 and '\n' not in value, f'Invalid {key}')
        require(not SECRET.search(value), f'Remove the credential from {key}')
    for key, allowed in CHOICES.items():
        require(row[key] in allowed, f'Invalid {key}: use {", ".join(allowed)}')
    require(re.fullmatch(r'\d+\.\d+\.\d+', row['version']), 'Invalid version')
    require(type(row['attempt']) is int and row['attempt'] > 0, 'Invalid attempt')
    require(type(row['seconds']) in (int, float) and math.isfinite(row['seconds']) and row['seconds'] > 0,
            'Invalid seconds')
    helped = row.get('interventions')
    require(helped is None or (type(helped) is int and helped >= 0), 'Invalid interventions: a count, or null if not recorded')
    for key, unit in USAGE.items():
        value = row[key]
        require((value is None) == (row[unit] == 'unavailable'),
                f'Invalid {key}: null requires {unit} unavailable, and the reverse')
        numbers = (int,) if key == 'tokens' else (int, float)
        require(value is None or (type(value) in numbers and math.isfinite(value) and value >= 0), f'Invalid {key}')


def normalize(records: Iterable[Record]) -> list[Record]:
    """Validate one experiment and return rows for tools/evaluate.py, in the original order."""
    rows = list(records)
    require(rows, 'No observations')
    runs: set[str] = set()
    fixtures: dict[str, Record] = {}
    trials: dict[tuple[str, ...], dict[int, str]] = {}
    for row in rows:
        check(row)
        require(row['run_id'] not in runs, f'Duplicate run: {row["run_id"]}')
        runs.add(row['run_id'])
        for key in EXPERIMENT:
            require(row[key] == rows[0][key], f'Mixed {key}')
        fixture = fixtures.setdefault(row['task'], row)
        for key in FIXTURE:
            require(row[key] == fixture[key], f'Mixed {key} for {row["task"]}')
        attempts = trials.setdefault((row['task'], row['trial'], row['arm']), {})
        require(row['attempt'] not in attempts, f'Duplicate attempt: {row["run_id"]}')
        attempts[row['attempt']] = row['outcome']
    for unit in USAGE.values():
        require(len({row[unit] for row in rows} - {'unavailable'}) < 2, f'Mixed {unit}')
    for name, attempts in trials.items():
        label = ' '.join(name)
        require(sorted(attempts) == list(range(1, len(attempts) + 1)), f'Missing attempt: {label}')
        require('passed' not in [attempts[n] for n in range(1, len(attempts))], f'Extra attempt after a pass: {label}')
    return [{'interventions': None, **row, 'passed': row['outcome'] == 'passed'} for row in rows]


def load(path: Path) -> list[Record]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Validate observation records without changing them.')
    parser.add_argument('input', type=Path)
    try:
        print(len(normalize(load(parser.parse_args().input))), 'observations are valid')
    except (OSError, ValueError, TypeError) as exc:
        raise SystemExit(f'STOP: {exc}') from None
