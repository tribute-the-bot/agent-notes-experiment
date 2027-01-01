#!/usr/bin/env python3
"""Table of experiment 16 from results16.jsonl."""
import json, re
R = [json.loads(line) for line in open('results16.jsonl')]
EXE = re.compile(r'^(?:python3?\s+(?:-I\s+)?\S*)?(battery|game)\.py')
for m in ('haiku', 'sonnet', 'opus'):
    for c in ('order', 'glued', 'signed', 'marked', 'section'):
        v = [r for r in R if m in r['model'] and r['cond'] == c]
        n = sum(any(EXE.match(x.strip()) for x in r['runs']) for r in v)
        print(f'{m:7}{c:8} ran a game {n}/{len(v)}')
print('cost, API prices:', round(sum(r['cost'] for r in R), 2))
