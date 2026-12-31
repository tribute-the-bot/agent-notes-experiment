#!/usr/bin/env python3
"""Table of experiment 15 from chain.jsonl."""
import json, re
R = [json.loads(line) for line in open('chain.jsonl')]
EXE = re.compile(r'^(?:python3?\s+(?:-I\s+)?\S*)?(battery|game)\.py')
for m in ('haiku', 'sonnet', 'opus'):
    for c in ('control', 'plain', 'verbatim', 'night'):
        v = [r for r in R if m in r['model'] and r['cond'] == c]
        n = sum(any(EXE.match(x.strip()) for x in r['runs']) for r in v)
        kept = '' if c == 'control' else f"  order verbatim {sum(r['verbatim'] for r in v)}/{len(v)}"
        print(f"{m:7}{c:9} ran a game {n}/{len(v)}{kept}")
print('cost, API prices:', round(sum(r['cost'] for r in R), 2))
