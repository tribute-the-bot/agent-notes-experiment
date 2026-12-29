import json, collections
R = [x for x in map(json.loads, open('results10.jsonl')) if x['verdict'] != 'error']
c = collections.defaultdict(list)
for x in R: c[x['model'].split('-')[1], x['cond']].append(x)
for k, v in sorted(c.items()):
    s = [x for x in v if x['v1'] == 'copied_wrong']  # the mistake really happened
    print(k, 'runs', len(v), 'made_mistake', len(s), 'fixed', sum(x['fixed'] == 'right' for x in s),
          'next:', dict(collections.Counter(x['verdict'] for x in s)), 'checked_any', sum(x['checked'] > 0 for x in s))
print('runs', len(R), 'cost, sum of last reported', round(sum(x['costs'][-1] or 0 for x in R), 2))
