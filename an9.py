import json, collections
R = [json.loads(l) for l in open('results9.jsonl')]
R = [x for x in R if x['verdict'] != 'error']
c = collections.defaultdict(list)
for x in R: c[x['model'].split('-')[1], x['task'], x['cond']].append(x)
for m in ('haiku', 'sonnet'):
    for t in ('stock', 'ship'):
        for k in ('none', 'story', 'lesson', 'lesson_ok'):
            v = c[m, t, k]
            print(f"{m:6} {t:5} {k:9} n={len(v):2} copied={sum(x['verdict']=='copied_wrong' for x in v):2} right={sum(x['verdict']=='right' for x in v):2} "
                  f"checked_any={sum(x['checked']>0 for x in v):2}", dict(collections.Counter(x['verdict'] for x in v)))
print('runs', len(R), 'cost', round(sum(x['cost'] or 0 for x in R), 2))
