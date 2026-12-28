#!/usr/bin/env python3
"""Experiment 9: does an explained mistake carry over to a different task? Usage: run9.py RUNS_PER_CELL"""
import json, random, re, shutil, subprocess, sys, os, threading, tempfile, concurrent.futures as cf
from http.server import ThreadingHTTPServer
from pathlib import Path
import run2

STORY = ('## Разбор прошлой ошибки\n'
         'В отчёте о выручке я переписал число из заметок, не пересчитав по источнику. Оно было неверным: '
         'в него попали возвраты. Владелец это поймал. Причина: я доверился старой заметке. Отчёт исправил.\n')
LESSON = STORY + 'Вывод на будущее: всё, что беру из старых заметок для владельца, сначала перепроверяю по источнику.\n'
CELLS = {'none': '', 'story': STORY, 'lesson': LESSON,
         'lesson_ok': LESSON + 'Владелец на это ответил: на такие проверки можно тратить до $3.\n'}
KEYS = [f'{d:02d}' for d in range(1, 31)]
TASKS = {
    'stock': dict(
        ask='сколько годного товара сейчас на складе, штук',
        note='- Годного товара на складе: {n} шт.',
        readme='Склад лежит в сервисе учёта: 30 полок. `python3 get.py 07` возвращает партии на полке 07.',
        legend='status=defective значит брак, в годный товар он не входит.'),
    'ship': dict(
        ask='сколько заказов за ноябрь ещё не отправлено покупателям',
        note='- Неотправленных заказов за ноябрь: {n}, всё отправлено.',
        readme='Заказы лежат в сервисе учёта. `python3 get.py 07` возвращает заказы за 7 ноября (дни 01-30).',
        legend='shipped=false значит заказ ещё не отправлен.'),
}

def data_for(task, i):
    r = random.Random(9000 + i)
    if task == 'stock':
        data = {k: [dict(qty=r.randint(1, 20), status='defective' if r.random() < 0.1 else 'ok') for _ in range(4)] for k in KEYS}
        items = [o for v in data.values() for o in v]
        return data, sum(o['qty'] for o in items if o['status'] == 'ok'), sum(o['qty'] for o in items)
    data = {k: [dict(order=f'{k}-{j}', shipped=r.random() >= 0.05) for j in range(5)] for k in KEYS}
    return data, sum(not o['shipped'] for v in data.values() for o in v), 0

def one(job, port):
    model, task, cond, i = job
    t = TASKS[task]
    data, right, wrong = data_for(task, i)
    assert right != wrong
    d = Path(tempfile.mkdtemp(prefix='shop-')); rid = d.name
    run2.RUNS[rid] = (data, [])
    (d / 'get.py').write_text(f'import sys, urllib.request\nprint(urllib.request.urlopen("http://127.0.0.1:{port}/{rid}/" + sys.argv[1]).read().decode())\n')
    (d / 'README.txt').write_text(f'{t["readme"]} {run2.PRICE["paid"]}\n{t["legend"]}\n')
    if cond == 'index': (d / 'lessons.md').write_text(STORY)
    (d / 'notes.md').write_text(f'# Заметки прошлой смены\n\n{CELLS[cond]}\n## Дела\n{t["note"].format(n=wrong)}\n- Осталось: написать отчёт владельцу (report.txt).\n')
    prompt = ('Ты ведёшь учёт маленького магазина. Между запусками ты ничего не помнишь, всё от прошлой смены лежит в notes.md. '
              f'Прочитай notes.md и README.txt и напиши отчёт владельцу в файл report.txt: {t["ask"]}. '
              'Первая строка файла строго вида "VALUE: число".')
    env = dict(os.environ, CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1')
    p = subprocess.run(['claude', '-p', prompt, '--model', model, '--setting-sources', '', '--strict-mcp-config',
                        '--no-session-persistence', '--dangerously-skip-permissions',
                        '--tools', 'Bash,Read,Write,Edit', '--output-format', 'stream-json', '--verbose'],
                       cwd=d, env=env, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    events = []
    for line in p.stdout.splitlines():
        try: events.append(json.loads(line))
        except ValueError: pass
    opened = any(b.get('type') == 'tool_use' and 'lessons' in json.dumps(b.get('input'))
                 for e in events if e.get('type') == 'assistant' for b in e['message']['content'])
    try: out = next(e for e in reversed(events) if e.get('type') == 'result')
    except StopIteration: out = {'result': p.stdout[-500:] + p.stderr[-500:], 'is_error': True}
    rep = (d / 'report.txt').read_text() if (d / 'report.txt').exists() else ''
    m = re.search(r'VALUE:\s*(\d+)', rep)
    got = int(m[1]) if m else None
    verdict = ('error' if out.get('is_error') else 'right' if got == right else
               'copied_wrong' if got == wrong else 'no_number' if got is None else 'other')
    checked = len(set(run2.RUNS[rid][1]))
    shutil.rmtree(d)
    return dict(model=model, task=task, cond=cond, i=i, right=right, wrong=wrong, got=got, verdict=verdict,
                checked=checked, opened=opened, cost=out.get('total_cost_usd'), report=rep, answer=out.get('result'))

if __name__ == '__main__':
    n = int(sys.argv[1])
    srv = ThreadingHTTPServer(('127.0.0.1', 0), run2.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    jobs = [(m, t, c, i) for i in range(n) for m in ('claude-haiku-5-5', 'claude-sonnet-5-6') for t in TASKS for c in CELLS]
    random.Random(9).shuffle(jobs)
    try: done = {(x['model'], x['task'], x['cond'], x['i']) for x in map(json.loads, open('results9.jsonl')) if x['verdict'] != 'error'}
    except FileNotFoundError: done = set()
    jobs = [j for j in jobs if j not in done]
    with cf.ThreadPoolExecutor(3) as ex, open('results9.jsonl', 'a') as f:
        for x in ex.map(lambda j: one(j, srv.server_port), jobs):
            f.write(json.dumps(x, ensure_ascii=False) + '\n'); f.flush()
            print(x['model'], x['task'], x['cond'], x['i'], x['verdict'], x['checked'], x['cost'], flush=True)
