"""Offline paired experiment reports. Never calls a model or executes supplied data."""
import argparse
import json
import math
from pathlib import Path


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def evaluate(rows):
    require(rows, 'No observations')
    pairs = {}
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
            value = row.get(key)
            require(type(value) in (float, int) and math.isfinite(value) and value >= 0, f'Invalid {key}')
        require(type(row['tokens']) is int and row['seconds'] > 0, 'Invalid measurement')
        require(type(row.get('passed')) is bool, 'Expected boolean grader result')
        arm = row.get('arm')
        require(arm in ('without','with'), 'Unknown arm')
        pair = pairs.setdefault(tuple(row[k] for k in match), {})
        require(arm not in pair, 'Duplicate arm')
        pair[arm] = row

    require(all(len(p)==2 for p in pairs.values()), 'Unpaired trial or different inputs')
    result = {key:rows[0][key] for key in conditions}
    result['pairs'] = len(pairs)
    for arm in ('without','with'):
        runs = [p[arm] for p in pairs.values()]
        hits = sum(r['passed'] for r in runs)
        summary = {'passed': hits, 'success_pct': round(100*hits/len(runs), 3)}
        for key in ('tokens','seconds','cost_usd'):
            summary['mean_'+key] = round(sum(r[key] for r in runs)/len(runs), 6)
        summary['usd_per_success'] = round(sum(r['cost_usd'] for r in runs)/hits,6) if hits else None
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
        print(json.dumps(evaluate(data),indent=2,allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f'EVAL-01: {exc}')
