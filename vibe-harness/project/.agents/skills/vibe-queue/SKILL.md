---
name: vibe-queue
description: Inspect, defer, park, or close tasks, bugs, ideas, and DECIDE items in `.vibe/vault.jsonl` when the user asks about the backlog/queue or says `/queue`.
---

# Manage Vault Queue

Use `python .vibe/vibe.py`:
- `list` (`--track <name>`, `--status open|parked|done|all`, `--all`)
- `defer "<title>" --kind task|bug|idea|decide [--until "<event>"] [--blocker]`
- `done <ID> --reason "..."`, `park <ID> --until "..."`, `unpark <ID>`, `retag <ID> --to <track>`
