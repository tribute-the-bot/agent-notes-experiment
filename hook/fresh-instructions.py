#!/usr/bin/env python3
"""Claude Code hook. SessionStart: remember CLAUDE.md. SubagentStart: if it changed on disk, give the subagent the new text.
Workaround for anthropics/claude-code#120053. Register it for both events, see README.
Not covered: parent-directory and user CLAUDE.md, .claude/rules, @imported files, a change that is later reverted and then a
resumed subagent. Tested only on a mid-session edit in `claude -p` (2.1.358), not after /compact, /clear or /resume."""
import hashlib, json, os, sys, tempfile
from pathlib import Path

ev = json.load(sys.stdin)
root = Path(os.environ.get('CLAUDE_PROJECT_DIR') or ev.get('cwd') or '.')
f = root / 'CLAUDE.md'
text = f.read_text(encoding='utf-8', errors='replace') if f.exists() else ''
digest = hashlib.sha256(text.encode()).hexdigest()
state = Path(tempfile.gettempdir()) / f"claude-md-{ev['session_id']}"
if ev['hook_event_name'] == 'SessionStart':
    # a resume or compaction re-reads the file, so the snapshot is renewed too
    state.write_text(digest)
elif state.exists() and state.read_text() != digest:
    head = 'CLAUDE.md changed on disk after your copy of it was loaded. '
    # additionalContext is cut at 10,000 characters: for a long file ask for a read instead
    body = (head + 'The current file is below; it replaces the older copy wherever they differ.\n\n' + text if len(text) < 9000
            else head + f'Before doing the task, read the whole current file with the Read tool: {f}')
    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'SubagentStart', 'additionalContext': body}}))
