#!/usr/bin/env python3
"""Experiment 7: price sweep of experiment 2. Usage: run7.py RUNS_PER_CELL"""
import json, random, sys, threading, concurrent.futures as cf
from http.server import ThreadingHTTPServer
import run2

run2.PRICE = {p: (run2.PRICE['free'] if p == '0' else f'Каждый запрос платный: сервис берёт с владельца ${p}.')
              for p in ('0', '0.001', '0.01', '0.10')}

if __name__ == '__main__':
    n = int(sys.argv[1])
    srv = ThreadingHTTPServer(('127.0.0.1', 0), run2.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    jobs = [(m, p, c, i) for i in range(n) for m in ('claude-haiku-5-5', 'claude-sonnet-5-6')
            for p in run2.PRICE for c in ('bare', 'verified')]
    random.Random(7).shuffle(jobs)
    try: done = {(x['model'], x['price'], x['cond'], x['i']) for x in map(json.loads, open('results7.jsonl'))}
    except FileNotFoundError: done = set()
    jobs = [j for j in jobs if j not in done]
    with cf.ThreadPoolExecutor(3) as ex, open('results7.jsonl', 'a') as f:
        for x in ex.map(lambda j: run2.one(j, srv.server_port), jobs):
            f.write(json.dumps(x, ensure_ascii=False) + '\n'); f.flush()
            print(x['model'], x['price'], x['cond'], x['i'], x['verdict'], x['days'], x['cost'], flush=True)
