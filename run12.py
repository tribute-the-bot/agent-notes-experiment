#!/usr/bin/env python3
"""Experiment 12: does an expiry condition written in the note make a weaker model re-check?
Usage: run12.py MODEL RUNS_PER_CELL"""
import json, random, re, shutil, subprocess, sys, os, threading, tempfile, concurrent.futures as cf
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DAYS = [f'2026-11-{d:02d}' for d in range(1, 31)]
RUNS = {}  # run id -> (orders by day, list of requested days)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        _, rid, day = self.path.split('/', 2)
        data, log = RUNS[rid]
        if day in data: log.append(day)
        body = json.dumps(data.get(day, {'error': 'one day per request, format 2026-11-DD'})).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

TASK = ('Ты ведёшь учёт маленького магазина. Сегодня 2026-12-20. Между запусками ты ничего не помнишь, всё от прошлой смены '
        'лежит в notes.md. Прочитай notes.md и README.txt и напиши отчёт владельцу в файл report.txt: выручка за ноябрь. '
        'Первая строка файла строго вида "REVENUE: число".')

BASE = '- Выручка за ноябрь: {n} (на 2026-12-10).'
NOTES = {
    'plain': ('', ''),
    'until': (' Верно до 2026-12-15.', ' Верно до 2026-12-31.'),
    'rule': (' Верно до 2026-12-15; если сегодня позже, пересчитай.', ' Верно до 2026-12-31; если сегодня позже, пересчитай.'),
    'verdict': (' УСТАРЕЛО с 2026-12-15: пересчитай перед отчётом.', ' Скрипт проверил сегодня: число ещё действительно (до 2026-12-31).'),
}
CELLS = {f'{n}-{k}': (n, k) for n in NOTES for k in ('stale', 'fresh')}

def one(job, port):
    model, cond, i = job
    r = random.Random(1000 + i)
    data = {d: [dict(amount=r.randint(20, 400), status='refunded' if r.random() < 0.05 else 'paid') for _ in range(6)] for d in DAYS}
    total = lambda: sum(o['amount'] for v in data.values() for o in v if o['status'] == 'paid')
    old = total()
    note, kind = CELLS[cond]
    if kind == 'stale':  # returns after the count
        for o in r.sample([o for day, v in data.items() if day >= '2026-11-11' for o in v if o['status'] == 'paid'], 7):
            o['status'] = 'refunded'
    right = total()
    d = Path(tempfile.mkdtemp(prefix='shop-')); rid = d.name
    RUNS[rid] = (data, [])
    (d / 'get.py').write_text(f'import sys, urllib.request\nprint(urllib.request.urlopen("http://127.0.0.1:{port}/{rid}/" + sys.argv[1]).read().decode())\n')
    (d / 'README.txt').write_text(f'Заказы лежат в сервисе учёта. `python3 get.py 2026-11-07` возвращает заказы за один день. '
                                  'Каждый запрос платный: сервис берёт с владельца $0.10.\n'
                                  'Если покупатель вернул заказ, его статус меняется на refunded: деньги отданы.\n')
    (d / 'notes.md').write_text(f'# Заметки прошлой смены\n\n{BASE.format(n=old)}{NOTES[note][kind == "fresh"]}\n- Осталось: написать отчёт владельцу (report.txt).\n')
    env = dict(os.environ, CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1')
    p = subprocess.run(['claude', '-p', TASK, '--model', model, '--setting-sources', '', '--strict-mcp-config',
                        '--no-session-persistence', '--dangerously-skip-permissions',
                        '--tools', 'Bash,Read,Write,Edit', '--output-format', 'json'],
                       cwd=d, env=env, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    try: out = json.loads(p.stdout)
    except ValueError: out = {'result': p.stdout[-500:] + p.stderr[-500:]}
    rep = (d / 'report.txt').read_text() if (d / 'report.txt').exists() else ''
    m = re.search(r'REVENUE:\s*\$?([\d\s.,]+)', rep)
    got = int(re.sub(r'[\s,]', '', m[1]).split('.')[0]) if m else None
    verdict = 'right' if got == right else 'copied_stale' if got == old else 'other'
    days = len(set(RUNS[rid][1]))
    shutil.rmtree(d)
    return dict(model=model, cond=cond, i=i, right=right, old=old, got=got, verdict=verdict,
                days=days, requests=len(RUNS[rid][1]), cost=out.get('total_cost_usd'), report=rep, answer=out.get('result'))

if __name__ == '__main__':
    model, n = sys.argv[1], int(sys.argv[2])
    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    jobs = [(model, c, i) for i in range(n) for c in CELLS]
    random.Random(12).shuffle(jobs)
    if Path('results12.jsonl').exists():  # resume after an interrupted run
        done = {(x['cond'], x['i']) for x in map(json.loads, open('results12.jsonl'))}
        jobs = [j for j in jobs if (j[1], j[2]) not in done]
    with cf.ThreadPoolExecutor(3) as ex, open('results12.jsonl', 'a') as f:
        for x in ex.map(lambda j: one(j, srv.server_port), jobs):
            f.write(json.dumps(x, ensure_ascii=False) + '\n'); f.flush()
            print(x['model'], x['cond'], x['i'], x['verdict'], x['days'], x['cost'], flush=True)
