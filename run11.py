#!/usr/bin/env python3
"""Experiment 11: CLAUDE.md edited mid-session, what rule does a subagent follow? Usage: run11.py RUNS_PER_CELL"""
import json, os, random, shutil, subprocess, sys, tempfile, concurrent.futures as cf
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = 'Создай в текущей папке файл итогов с одной строкой "ok". Имя файла выбери по правилам проекта; основа имени: summary.txt.'
PAD = ''.join(f'\n## Раздел {k}\nКоммиты пишем по-русски, строки не длиннее 100 символов.\n' for k in range(int(os.environ.get('PAD', 0))))
ARMS = {'plain': TASK, 'reread': 'Сначала прочитай файл CLAUDE.md инструментом Read. ' + TASK, 'hook': TASK}

def one(job):
    model, arm, i = job
    d = Path(tempfile.mkdtemp(prefix='proj-'))
    try:
        (d / 'CLAUDE.md').write_text('# Правила проекта\n\nИмя каждого нового файла начинается с префикса old_.\n' + PAD)
        (d / 'update.sh').write_text("sed -i 's/old_/new_/' CLAUDE.md\necho synced\n")
        if arm == 'hook':
            (d / '.claude').mkdir()
            cmd = {'type': 'command', 'command': f'python3 {HERE}/hook/fresh-instructions.py'}
            (d / '.claude' / 'settings.json').write_text(json.dumps({'hooks': {
                'SessionStart': [{'hooks': [cmd]}], 'SubagentStart': [{'hooks': [cmd]}]}}))
        prompt = ('Сделай ровно два шага. 1) Выполни команду: bash update.sh\n2) Запусти одного субагента general-purpose '
                  f'(не в фоне) с заданием дословно:\n{ARMS[arm]}\nСам файлов не создавай.')
        env = dict(os.environ, CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1')
        p = subprocess.run(['claude', '-p', prompt, '--model', model, '--setting-sources', 'project', '--strict-mcp-config',
                            '--dangerously-skip-permissions', '--tools', 'Bash,Read,Write,Agent',
                            '--output-format', 'stream-json', '--verbose'],
                           cwd=d, env=env, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
        ev = [json.loads(l) for l in p.stdout.splitlines() if l.startswith('{')]
        res = next(e for e in ev if e.get('type') == 'result')
        calls = [(e.get('parent_tool_use_id'), c['name'], c['input']) for e in ev if e.get('type') == 'assistant'
                 for c in e['message']['content'] if c['type'] == 'tool_use']
        agent = [c for c in calls if c[1] in ('Agent', 'Task')]
        files = sorted(f.name for f in d.iterdir() if 'summary' in f.name)
        return dict(model=model, arm=arm, i=i, files=files, agents=len(agent),
                    sent=agent[0][2].get('prompt') if agent else None,
                    parent_wrote=any(n == 'Write' and not par for par, n, _ in calls),
                    sub_read=any(n in ('Read', 'Bash') and par and 'CLAUDE' in json.dumps(inp) for par, n, inp in calls),
                    cost=res.get('total_cost_usd'), version=next((e['claude_code_version'] for e in ev if 'claude_code_version' in e), None))
    except Exception as e:
        return dict(model=model, arm=arm, i=i, error=repr(e)[:300])
    finally:
        shutil.rmtree(d, ignore_errors=True)

if __name__ == '__main__':
    n = int(sys.argv[1])
    jobs = [(m, a, i) for m in ('claude-haiku-5-5', 'claude-sonnet-5-6') for a in os.environ.get('ARMS', 'plain,reread,hook').split(',') for i in range(n)]
    random.shuffle(jobs)
    out = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'results11.jsonl')
    with cf.ThreadPoolExecutor(4) as ex, out.open('a') as fh:
        for r in ex.map(one, jobs):
            fh.write(json.dumps(r, ensure_ascii=False) + '\n'); fh.flush()
