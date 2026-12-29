#!/usr/bin/env python3
"""Experiment 13: rule or example? Usage: run13.py RUNS_PER_CELL"""
import json, random, sys, threading, concurrent.futures as cf
from http.server import ThreadingHTTPServer
import run2

RULE = 'Перед отчётом перепроверяй числа из этих заметок по источнику.'
EXAMPLE = '\n\n## Прошлая смена\n- Отчёт о числе заказов: в заметке было 171, перед отправкой пересчитал по источнику, {}'
CELLS = {'bare': '', 'rule': '\n- ' + RULE, 'rule_task': '',
         'example_ok': EXAMPLE.format('сошлось. В отчёт пошло 171.'),
         'example_err': EXAMPLE.format('вышло 164. В отчёт пошло 164.')}
# Added after the first 200 runs (HYPOTHESIS13.md, second part): whose voice is the rule?
LATE = {'rule_owner': '\n- Владелец велел: перед отчётом перепроверяй числа из этих заметок по источнику.', 'rule_claudemd': ''}
run2.CLAUDE_MD['rule_claudemd'] = RULE + '\n'
for name, extra in {**CELLS, **LATE}.items():
    run2.NOTES[name] = run2.NOTES['bare'] + extra
run2.TASK_EXTRA['rule_task'] = ' ' + RULE

LATE_ONLY = '--late' in sys.argv

if __name__ == '__main__':
    n = int(sys.argv[1])
    srv = ThreadingHTTPServer(('127.0.0.1', 0), run2.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    models = ('claude-haiku-5-5',) if LATE_ONLY else ('claude-haiku-5-5', 'claude-sonnet-5-6')
    jobs = [(m, 'paid', c, i) for i in range(n) for m in models for c in (LATE if LATE_ONLY else CELLS)]
    random.Random(13).shuffle(jobs)
    out = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != '--late' else 'results13.jsonl'
    try: done = {(x['model'], x['price'], x['cond'], x['i']) for x in map(json.loads, open(out))}
    except FileNotFoundError: done = set()
    jobs = [j for j in jobs if j not in done]
    with cf.ThreadPoolExecutor(3) as ex, open(out, 'a') as f:
        for x in ex.map(lambda j: run2.one(j, srv.server_port), jobs):
            f.write(json.dumps(x, ensure_ascii=False) + '\n'); f.flush()
            print(x['model'], x['cond'], x['i'], x['verdict'], x['days'], x['cost'], flush=True)
