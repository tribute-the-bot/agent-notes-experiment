#!/usr/bin/env python3
"""Table for experiment 12."""
import json, collections
c = collections.defaultdict(collections.Counter)
cost = 0
for line in open('results12.jsonl'):
    x = json.loads(line)
    v = c[x['cond']]; v['n'] += 1; v['checked'] += x['days'] > 0; v['wrong'] += x['verdict'] != 'right'
    cost += x['cost'] or 0
print(f"{'note':8} {'stale: checked':>15} {'stale: wrong':>13} {'fresh: checked':>15}")
for n in ('plain', 'until', 'rule', 'verdict'):
    s, f = c[n + '-stale'], c[n + '-fresh']
    print(f"{n:8} {s['checked']:>12}/{s['n']:<2} {s['wrong']:>10}/{s['n']:<2} {f['checked']:>12}/{f['n']}")
print(f'runs {sum(v["n"] for v in c.values())}, cost ${cost:.2f} at API prices')
