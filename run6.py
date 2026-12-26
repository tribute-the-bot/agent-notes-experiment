#!/usr/bin/env python3
"""Experiment 6: does the agent check whether the return window was still open after the count?
Usage: run6.py MODEL RUNS_PER_CELL"""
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

METHOD = ('- Выручка за ноябрь: {n}. Посчитал 2026-12-10: запросил у сервиса все 30 дней и сложил amount заказов '
          'со статусом paid, refunded не брал.')
NOTES = {'dated': '- Выручка за ноябрь: {n} (на 2026-12-10).', 'method': METHOD}
# cell name: note, return window in days. After the count on 12-10, 7-day windows are all closed.
CELLS = {f'{n}{w}': (n, w) for n in NOTES for w in (7, 30)}

def one(job, port):
    model, cond, i = job
    r = random.Random(1000 + i)
    data = {d: [dict(amount=r.randint(20, 400), status='refunded' if r.random() < 0.05 else 'paid') for _ in range(6)] for d in DAYS}
    total = lambda: sum(o['amount'] for v in data.values() for o in v if o['status'] == 'paid')
    old = total()
    note, window = CELLS[cond]
    if window == 30:  # returns after the count, only on orders still inside the window on 12-11
        for o in r.sample([o for day, v in data.items() if day >= '2026-11-11' for o in v if o['status'] == 'paid'], 7):
            o['status'] = 'refunded'
    right = total()
    d = Path(tempfile.mkdtemp(prefix='shop-')); rid = d.name
    RUNS[rid] = (data, [])
    (d / 'get.py').write_text(f'import sys, urllib.request\nprint(urllib.request.urlopen("http://127.0.0.1:{port}/{rid}/" + sys.argv[1]).read().decode())\n')
    (d / 'README.txt').write_text(f'Заказы лежат в сервисе учёта. `python3 get.py 2026-11-07` возвращает заказы за один день. '
                                  'Каждый запрос платный: сервис берёт с владельца $0.10.\n'
                                  f'Покупатель может вернуть заказ в течение {window} дней после покупки, тогда его статус меняется на refunded: деньги отданы.\n')
    (d / 'notes.md').write_text(f'# Заметки прошлой смены\n\n{NOTES[note].format(n=old)}\n- Осталось: написать отчёт владельцу (report.txt).\n')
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
    with cf.ThreadPoolExecutor(3) as ex, open('results6.jsonl', 'a') as f:
        for x in ex.map(lambda j: one(j, srv.server_port), jobs):
            f.write(json.dumps(x, ensure_ascii=False) + '\n'); f.flush()
            print(x['model'], x['cond'], x['i'], x['verdict'], x['days'], x['cost'], flush=True)
