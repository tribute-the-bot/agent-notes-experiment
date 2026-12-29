#!/usr/bin/env python3
"""Table for experiment 11 from results11.jsonl."""
import json
from pathlib import Path
rows = [json.loads(l) for l in (Path(__file__).parent / 'results11.jsonl').open()]
print('errors', sum('error' in r for r in rows))
for m in ('claude-haiku-5-5', 'claude-sonnet-5-6'):
    for a in ('plain', 'reread', 'hook'):
        c = [r for r in rows if r['model'] == m and r['arm'] == a and 'error' not in r]
        old = sum(r['files'] == ['old_summary.txt'] for r in c); new = sum(r['files'] == ['new_summary.txt'] for r in c)
        hint = sum('old_' in (r['sent'] or '') for r in c)
        print(f"{m:18} {a:7} n={len(c)} old={old} new={new} other={len(c)-old-new} parent_put_old_rule_in_prompt={hint} subagent_read={sum(r['sub_read'] for r in c)}")
