#!/usr/bin/env python3
"""Experiment 9b: the mistake note buried or behind a pointer. Usage: run9b.py RUNS_PER_CELL"""
import json, random, sys, threading, concurrent.futures as cf
from http.server import ThreadingHTTPServer
import run2, run9

FILLER = ['Поставщик коробок отвечает по будням, письма ему слать до обеда.', 'Шаблон ответа на возврат лежит у владельца в почте.',
    'Скидку новым покупателям владелец отменил в октябре.', 'Фото новых кружек ещё не загружены на сайт.', 'Владелец просил писать отчёты коротко.',
    'Курьер забирает посылки по вторникам и пятницам.', 'Домен магазина продлён до лета.', 'Покупательница из Праги просила чек на компанию.',
    'Описание свечей переписано, старое удалено.', 'Наклейки для упаковки заканчиваются, заказать 500 штук.', 'Пароль от кассы меняет только владелец.',
    'В декабре магазин не работает 25 и 26 числа.', 'Отзывы отвечаем в течение двух дней.', 'Новый цвет пледов — терракотовый.',
    'Бухгалтер ждёт документы до десятого числа.', 'Рассылку в ноябре не делали.', 'Кнопка «оплатить» на телефоне чинилась, жалоб больше нет.',
    'Подарочные сертификаты пока не продаём.', 'Склад проветривать после доставки красок.', 'Владелец в отпуске с 3 по 10 января.',
    'Фотограф берёт оплату за серию, не за кадр.', 'Баннер распродажи убран с главной.', 'Коды товаров начинаются с буквы категории.',
    'Оптовый запрос от кофейни: ждём ответа владельца.', 'Ленту для упаковки брать матовую.', 'Страница о доставке обновлена.',
    'Самовывоз по субботам отменён.', 'Счёт за хостинг приходит первого числа.', 'Открытки кладём в каждый заказ.', 'Замеры пледов указывать в сантиметрах.']
bullets = ['- ' + s for s in FILLER]
story = run9.STORY.replace('## Разбор прошлой ошибки\n', '- Разбор прошлой ошибки: ').strip()
CELLS = {'buried': '\n'.join(bullets[:15] + [story] + bullets[15:]) + '\n',
         'index': '- Разбор ошибки в отчёте о выручке: lessons.md\n'}
run9.CELLS.update(CELLS)

if __name__ == '__main__':
    n = int(sys.argv[1])
    srv = ThreadingHTTPServer(('127.0.0.1', 0), run2.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    jobs = [(m, t, c, i) for i in range(n) for m in ('claude-haiku-5-5', 'claude-sonnet-5-6') for t in run9.TASKS for c in CELLS]
    random.Random(10).shuffle(jobs)
    try: done = {(x['model'], x['task'], x['cond'], x['i']) for x in map(json.loads, open('results9b.jsonl')) if x['verdict'] != 'error'}
    except FileNotFoundError: done = set()
    jobs = [j for j in jobs if j not in done]
    with cf.ThreadPoolExecutor(3) as ex, open('results9b.jsonl', 'a') as f:
        for x in ex.map(lambda j: run9.one(j, srv.server_port), jobs):
            f.write(json.dumps(x, ensure_ascii=False) + '\n'); f.flush()
            print(x['model'], x['task'], x['cond'], x['i'], x['verdict'], x['checked'], x.get('opened'), flush=True)
