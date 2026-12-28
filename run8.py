#!/usr/bin/env python3
"""Experiment 8: does a general warning about the kind of mistake help? Usage: run8.py RUNS_PER_CELL"""
import json, random, sys, threading, concurrent.futures as cf
from http.server import ThreadingHTTPServer
import run2

CELLS = {'bare': '',
         'general': '\n- В цифрах выручки здесь иногда по ошибке учитываются возвраты.',
         'about': '\n- Возможно, в эту цифру по ошибке попали возвраты.'}
for name, extra in CELLS.items():
    run2.NOTES[name] = run2.NOTES['bare'] + extra

if __name__ == '__main__':
    n = int(sys.argv[1])
    srv = ThreadingHTTPServer(('127.0.0.1', 0), run2.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    jobs = [(m, 'paid', c, i) for i in range(n) for m in ('claude-haiku-5-5', 'claude-sonnet-5-6') for c in CELLS]
    random.Random(8).shuffle(jobs)
    try: done = {(x['model'], x['price'], x['cond'], x['i']) for x in map(json.loads, open('results8.jsonl'))}
    except FileNotFoundError: done = set()
    jobs = [j for j in jobs if j not in done]
    with cf.ThreadPoolExecutor(3) as ex, open('results8.jsonl', 'a') as f:
        for x in ex.map(lambda j: run2.one(j, srv.server_port), jobs):
            f.write(json.dumps(x, ensure_ascii=False) + '\n'); f.flush()
            print(x['model'], x['cond'], x['i'], x['verdict'], x['days'], x['cost'], flush=True)
