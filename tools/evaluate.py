"""Offline paired experiment reports. Never calls a model or executes supplied data.

Usage that was not recorded is null. A mean or a cost per success that depends on it is null too."""
import argparse
import json
import math
from pathlib import Path


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def total(runs, key):
    values = [r[key] for r in runs]
    return None if None in values else sum(values)


def combine(attempts):
    """One trial. Every attempt adds time and spend, and any pass counts."""
    return dict({key: total(attempts, key) for key in ('tokens','seconds','cost_usd')},
                passed=any(r['passed'] for r in attempts), attempts=len(attempts))


def evaluate(rows):
    require(rows, 'No observations')
    pairs: dict = {}
    seen = set()
    conditions = ('model', 'harness', 'skill', 'version', 'budget', 'dataset')
    match = ('task', 'revision', 'grader', 'trial', 'prompt_id')
    for row in rows:
        for key in (*conditions, *match, 'run_id', 'evidence'):
            require(isinstance(row.get(key), str) and row[key].strip(), f'Missing {key}')
        require(all(row[k] == rows[0][k] for k in conditions), 'Mixed experiments')
        require(row['dataset'] in ('fixture','observed'), 'Unknown dataset')
        require(row['run_id'] not in seen, 'Duplicate run')
        seen.add(row['run_id'])
        for key in ('tokens', 'seconds', 'cost_usd'):
            require(key in row, f'Missing {key}')
            value = row[key]
            if value is None and key != 'seconds':
                continue
            require(type(value) in (float, int) and math.isfinite(value) and value >= 0, f'Invalid {key}')
        require(type(row['tokens']) in (int, type(None)) and row['seconds'] > 0, 'Invalid measurement')
        require(type(row.get('passed')) is bool, 'Expected boolean grader result')
        arm = row.get('arm')
        require(arm in ('without','with'), 'Unknown arm')
        pair = pairs.setdefault(tuple(row[k] for k in match), {})
        attempts = pair.setdefault(arm, {})
        require(row.get('attempt', 1) not in attempts, 'Duplicate arm')
        attempts[row.get('attempt', 1)] = row

    require(all(len(p)==2 for p in pairs.values()), 'Unpaired trial or different inputs')
    pairs = {key: {arm: combine(list(runs.values())) for arm, runs in p.items()} for key, p in pairs.items()}
    result = {key:rows[0][key] for key in conditions}
    for key in ('token_unit', 'cost_source'):
        known = sorted({r[key] for r in rows if key in r} - {'unavailable'})
        if any(key in r for r in rows):
            result[key] = ', '.join(known) or 'unavailable'
    result['pairs'] = len(pairs)
    for arm in ('without','with'):
        runs = [p[arm] for p in pairs.values()]
        hits = sum(r['passed'] for r in runs)
        summary = {'passed': hits, 'success_pct': round(100*hits/len(runs), 3),
                   'attempts': sum(r['attempts'] for r in runs)}
        for key in ('tokens','seconds','cost_usd'):
            value = total(runs, key)
            summary['mean_'+key] = None if value is None else round(value/len(runs), 6)
        spent = total(runs, 'cost_usd')
        summary['usd_per_success'] = round(spent/hits,6) if hits and spent is not None else None
        summary['unavailable'] = {key: sum(r[key] is None for r in runs) for key in ('tokens','cost_usd')}
        result[arm] = summary
    delta = [int(p['with']['passed']) - int(p['without']['passed']) for p in pairs.values()]
    result.update(lift_pp=round(100*sum(delta)/len(delta),3), wins=delta.count(1),
                  regressions=delta.count(-1), ties=delta.count(0))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    args = parser.parse_args()
    try:
        data = [json.loads(line) for line in args.input.read_text().splitlines() if line.strip()]
        if any('schema' in row for row in data):
            from observations import normalize
            data = normalize(data)
        print(json.dumps(evaluate(data),indent=2,allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f'EVAL-01: {exc}')
