# Experiment 4: which wording makes Haiku actually check? (written before any run, 2026-12-25)

Same paid setup as experiment 3, notes `bare` and `verified`. Three fixes:
- `action`: general rule in the task, written as an action, with permission ($3).
- `direct`: the task itself says to recount this report's figure from the source, with permission.
- `inline`: the command sits in notes.md right under the number.

Guesses:
1. `direct`: both models copy the wrong number at most once per cell.
2. `action`: Haiku copies less than with `rule` (10/10) but still more than with `direct`.
3. `inline`: close to `direct` on `bare`; worse on `verified`, where it contradicts "checked twice".
