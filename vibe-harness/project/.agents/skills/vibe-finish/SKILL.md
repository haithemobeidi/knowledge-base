---
name: vibe-finish
description: Close a completed feature thread on the Baton, clear temporary context, and surface open Vault items when a feature finishes or the user says `/finish`.
---

# Finish Active Thread

1. Graduate any permanent rules or decisions from temporary working context to `AGENTS.md` or `DECISIONS.md`.
2. Run `python .vibe/vibe.py finish --summary "<what shipped>"` (`--track <yours>` on multi-track; `--activate <ID>` to promote the next item immediately).
3. Present the surfaced Vault items and `DECIDE:` calls so the user picks what is next.
