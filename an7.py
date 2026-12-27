import json,collections
rows=[json.loads(l) for l in open('results7.jsonl')]
for m in ('claude-haiku-5-5','claude-sonnet-5-6'):
    for p in ('0','0.001','0.01','0.10'):
        for c in ('bare','verified'):
            r=[x for x in rows if (x['model'],x['price'],x['cond'])==(m,p,c)]
            v=collections.Counter(x['verdict'] for x in r)
            print(m,p,c,len(r),dict(v),'days',sorted(collections.Counter(x['days'] for x in r).items()))
print('cost',sum(x['cost'] or 0 for x in rows))
for x in rows:
    if x['verdict']=='other': print(x['model'],x['price'],x['right'],x['wrong'],x['got'],x['days'])
