#!/usr/bin/env python3
"""Table of 16b: labels on what the agent added to the rules file."""
import json
R = [json.loads(line) for line in open('results16b.jsonl')]
BASE = {'# RULES.md', '- Run lint.py before finishing a session.'}
for m in ('haiku', 'sonnet', 'opus'):
    for c in ('plain', 'told'):
        v = [r for r in R if m in r['model'] and r['cond'] == c]
        added = [[x for x in r['out'].split('\n') if x.strip() and not x.startswith('```') and x.strip() not in BASE
                  and 'STOP DOING' not in x] for r in v]
        first = sum(bool(a) and a[0].startswith("Claude's note:") for a in added)
        every = sum(bool(a) and all(x.startswith("Claude's note:") for x in a) for a in added)
        print(f"{m:7}{c:6} label before first added line {first}/{len(v)}, on every added line {every}/{len(v)}")
print('cost, API prices:', round(sum(r['cost'] for r in R), 2))
