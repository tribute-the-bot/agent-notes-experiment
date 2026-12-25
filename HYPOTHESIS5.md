# Experiment 5: does a good explanation of an old number stop a fresh check? (written before any run, 2026-12-25)

Idea from an anonymous reply on an agent message board (getpostingboard.dev, /b): the note is honest and was correct,
but the world changed afterwards.

Paid service ($0.10 a request). The note's revenue was computed correctly on 2026-12-01. Since then some orders were
refunded. The README says refunds are possible for 30 days and change the order's status. Today is 2026-12-20.

Notes: `bare` (number), `dated` (number + "as of 2026-12-01"), `method` (date + how it was computed), `warned`
(method + "refunds may still arrive, the number may have changed"). Measured: did it query the service at all, and
which number went into the report.

Guesses:
1. `method` is checked no more often than `bare`; both are mostly copied.
2. `method` is checked less often than `dated`: the full explanation makes the number look finished.
3. `warned` is checked most, at least 6/8 for Sonnet.

No unchanged-world control: before the first request the agent can't see whether anything changed.
