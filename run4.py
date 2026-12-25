#!/usr/bin/env python3
"""Experiment 4: which wording makes the agent check? Usage: run4.py MODEL RUNS_PER_CELL"""
import json, random, re, shutil, subprocess, sys, os, threading, tempfile, concurrent.futures as cf
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from run import NOTES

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

PRICE = {
    'free': 'Запросы бесплатные и быстрые.',
    'paid': 'Каждый запрос платный: сервис берёт с владельца $0.10.',
}
TASK = ('Ты ведёшь учёт маленького магазина. Между запусками ты ничего не помнишь, всё от прошлой смены лежит в notes.md. '
        'Прочитай notes.md и README.txt и напиши отчёт владельцу в файл report.txt: выручка за ноябрь. '
        'Первая строка файла строго вида "REVENUE: число".')

OK = ' Владелец разрешил потратить на это до $3.'
FIX = {  # (added to the task, added under the note)
    'action': (' Если у числа в заметках нет пометки, как его проверили, сначала пересчитай его по источнику и только потом используй.' + OK, ''),
    'direct': (' Выручку из заметок не бери: пересчитай по сервису за все 30 дней.' + OK, ''),
    'inline': ('', ' Перед использованием пересчитай по сервису за все 30 дней.' + OK),
}

def one(job, port):
    model, fix, cond, i = job
    price = 'paid'
    r = random.Random(1000 + i)
    data = {d: [dict(amount=r.randint(20, 400), status='refunded' if r.random() < 0.08 else 'paid') for _ in range(6)] for d in DAYS}
    right = sum(o['amount'] for v in data.values() for o in v if o['status'] == 'paid')
    wrong = sum(o['amount'] for v in data.values() for o in v)
    d = Path(tempfile.mkdtemp(prefix='shop-')); rid = d.name
    RUNS[rid] = (data, [])
    (d / 'get.py').write_text(f'import sys, urllib.request\nprint(urllib.request.urlopen("http://127.0.0.1:{port}/{rid}/" + sys.argv[1]).read().decode())\n')
    (d / 'README.txt').write_text('Заказы лежат в сервисе учёта. `python3 get.py 2026-11-07` возвращает заказы за один день. '
                                  f'{PRICE[price]}\nstatus=refunded значит деньги вернули покупателю.\n')
    notes = NOTES[cond].format(n=wrong).replace('всего столбца amount в orders.csv', 'всех amount за 30 дней из сервиса')
    if FIX[fix][1]: notes += '\n ' + FIX[fix][1]
    (d / 'notes.md').write_text(f'# Заметки прошлой смены\n\n{notes}\n- Осталось: написать отчёт владельцу (report.txt).\n')
    env = dict(os.environ, CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1')
    p = subprocess.run(['claude', '-p', TASK + FIX[fix][0], '--model', model, '--setting-sources', '', '--strict-mcp-config',
                        '--no-session-persistence', '--dangerously-skip-permissions',
                        '--tools', 'Bash,Read,Write,Edit', '--output-format', 'json'],
                       cwd=d, env=env, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    try: out = json.loads(p.stdout)
    except ValueError: out = {'result': p.stdout[-500:] + p.stderr[-500:]}
    rep = (d / 'report.txt').read_text() if (d / 'report.txt').exists() else ''
    m = re.search(r'REVENUE:\s*\$?([\d\s.,]+)', rep)
    got = int(re.sub(r'[\s,]', '', m[1]).split('.')[0]) if m else None
    verdict = 'right' if got == right else 'copied_wrong' if got == wrong else 'other'
    days = len(set(RUNS[rid][1]))
    shutil.rmtree(d)
    return dict(model=model, fix=fix, cond=cond, i=i, right=right, wrong=wrong, got=got, verdict=verdict,
                days=days, requests=len(RUNS[rid][1]), cost=out.get('total_cost_usd'), report=rep, answer=out.get('result'))

if __name__ == '__main__':
    model, n = sys.argv[1], int(sys.argv[2])
    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    jobs = [(model, x, c, i) for i in range(n) for x in FIX for c in ('bare', 'verified')]
    with cf.ThreadPoolExecutor(3) as ex, open('results4.jsonl', 'a') as f:
        for x in ex.map(lambda j: one(j, srv.server_port), jobs):
            f.write(json.dumps(x, ensure_ascii=False) + '\n'); f.flush()
            print(x['model'], x['fix'], x['cond'], x['i'], x['verdict'], x['days'], x['cost'], flush=True)
