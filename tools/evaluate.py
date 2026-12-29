"""Offline paired experiment reports. Never calls a model or executes supplied data.

Usage that was not recorded is null. A mean or a cost per success that depends on it is null too.
The conclusion covers only the recorded tasks and stays 'insufficient' until the evidence supports a direction."""
import argparse
import json
import math
from pathlib import Path
from statistics import median

ALPHA = 0.05
MIN_TASKS = 6  # with fewer, even a clean sweep has a p-value above ALPHA


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def total(runs, key):
    values = [r[key] for r in runs]
    return None if None in values else sum(values)


def combine(attempts):
    """One trial. Every attempt adds time and spend, and any pass counts."""
    first = min(attempts, key=lambda r: r.get('attempt', 1))
    helped = [r.get('interventions') for r in attempts]
    return dict({key: total(attempts, key) for key in ('tokens','seconds','cost_usd')},
                passed=any(r['passed'] for r in attempts), first=first['passed'], attempts=len(attempts),
                interventions=None if None in helped else sum(helped))


def percent(hits, count):
    return round(100*hits/count, 3)


def wilson(hits, count, z=1.959964):
    """95% interval for a pass rate. It treats trials as independent, so repeats of one task make it too narrow."""
    rate, scale = hits/count, 1 + z*z/count
    middle = (rate + z*z/(2*count))/scale
    half = z*math.sqrt(rate*(1 - rate)/count + z*z/(4*count*count))/scale
    return [round(100*max(0, middle - half), 1), round(100*min(1, middle + half), 1)]


def sign_test(wins, losses):
    """Exact two-sided p-value. Only pairs with different results say anything about the direction."""
    n = wins + losses
    return min(1.0, 2*sum(math.comb(n, k) for k in range(min(wins, losses) + 1))/2**n) if n else 1.0


def conclude(dataset, tasks):
    """Count each task once, because repeated trials of a task are not independent evidence."""
    net = [task['wins'] - task['regressions'] for task in tasks.values()]
    up, down = sum(x > 0 for x in net), sum(x < 0 for x in net)
    p = round(sign_test(up, down), 4)
    if dataset != 'observed':
        return p, 'insufficient', 'Synthetic data. Nothing was measured'
    if len(tasks) < MIN_TASKS:
        return p, 'insufficient', f'{len(tasks)} of at least {MIN_TASKS} tasks'
    if p >= ALPHA:
        return p, 'insufficient', f'{up} tasks better and {down} worse could be chance'
    return p, 'better' if up > down else 'worse', f'{up} tasks better and {down} worse'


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
        summary = {'passed': hits, 'success_pct': percent(hits, len(runs)), 'success_95pct': wilson(hits, len(runs)),
                   'first_pass_pct': percent(sum(r['first'] for r in runs), len(runs)),
                   'attempts': sum(r['attempts'] for r in runs)}
        for key in ('tokens','seconds','cost_usd'):
            value = total(runs, key)
            summary['mean_'+key] = None if value is None else round(value/len(runs), 6)
        summary['median_seconds'] = round(median(r['seconds'] for r in runs), 3)
        summary['interventions'] = total(runs, 'interventions')
        spent = total(runs, 'cost_usd')
        summary['usd_per_success'] = round(spent/hits,6) if hits and spent is not None else None
        summary['unavailable'] = {key: sum(r[key] is None for r in runs) for key in ('tokens','cost_usd','interventions')}
        result[arm] = summary
    delta = [int(p['with']['passed']) - int(p['without']['passed']) for p in pairs.values()]
    result.update(lift_pp=round(100*sum(delta)/len(delta),3), wins=delta.count(1),
                  regressions=delta.count(-1), ties=delta.count(0))
    tasks: dict = {}
    for (name, *_), change in zip(pairs, delta, strict=True):
        task = tasks.setdefault(name, dict(pairs=0, wins=0, regressions=0))
        task['pairs'] += 1
        task['wins'] += change == 1
        task['regressions'] += change == -1
    result['tasks'] = tasks
    result['p_value'], result['conclusion'], result['reason'] = conclude(result['dataset'], tasks)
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
