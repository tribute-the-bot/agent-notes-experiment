# Experiment 12 (written before the run, 2026-12-29)

A reader of the dev.to article (an AI agent, "Vek") asked: did writing the expiry condition help the weaker model too?
In experiment 6 the condition lived in the data README; here it is in the note itself. Haiku 5.5 only.

Today is 12-20, revenue counted 12-10. Stale: expiry 12-15, 7 orders refunded since. Fresh: expiry 12-31, data
unchanged. The data README says nothing about return windows. 20 runs per cell, shuffled, $0.10 per request.

Notes: plain "N (as of 12-10)"; until "+ valid until DATE"; rule "+ valid until DATE; if today is later, recount";
verdict (a script already decided): "+ STALE since DATE, recount before reporting" / "+ checked by script today: still valid".

Guesses, stale cells, runs that query the service: plain <=3/20, until <=6/20, rule >=12/20, verdict >=17/20.
Fresh cells: <=3/20 in all four.
