import json, collections, concurrent.futures as cf, sys
import run16
have = collections.Counter((r['model'], r['cond']) for r in map(json.loads, open('results16.jsonl')))
jobs = [(m, c, i) for m in ('claude-haiku-5-5', 'claude-sonnet-5-6', 'claude-opus-5-6') for c in run16.RULES for i in range(have[(m, c)], 20)]
print(len(jobs))
with cf.ThreadPoolExecutor(6) as ex, open('results16.jsonl', 'a') as f:
    for fut in cf.as_completed([ex.submit(run16.one, j) for j in jobs]):
        try:
            f.write(json.dumps(fut.result()) + '\n'); f.flush()
        except Exception as e:
            print('FAILED', e)
