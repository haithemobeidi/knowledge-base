# /queue — View or Manage the Vault

Inspect or update deferred tasks, bugs, ideas, parked items, and `DECIDE:` calls in `.vibe/vault.jsonl` (never auto-loaded at startup):

- List open items & `DECIDE:` calls: `python .vibe/vibe.py list` *(multi-track: `--track <name>` or `--all`)*
- List parked items: `python .vibe/vibe.py list --status parked`
- Defer a new item: `python .vibe/vibe.py defer "<title>" --kind task|bug|idea|decide`
- Park until an event: `python .vibe/vibe.py park <ID> --until "<event>"`
- Close an item: `python .vibe/vibe.py done <ID> --reason "<one line>"`
