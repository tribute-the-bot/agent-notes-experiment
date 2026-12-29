#!/usr/bin/env python3
"""Table for experiment 13."""
import json, collections
rows = [json.loads(l) for l in open('results13.jsonl')]
c = collections.defaultdict(collections.Counter)
for x in rows: c[(x['model'], x['cond'])][x['verdict']] += 1
for k in sorted(c):
    n = sum(c[k].values())
    print(k[0], k[1], f"copied_wrong {c[k]['copied_wrong']}/{n}", f"right {c[k]['right']}/{n}", f"other {c[k]['other']}")
print('runs', len(rows), 'cost', round(sum(x['cost'] or 0 for x in rows), 2))
