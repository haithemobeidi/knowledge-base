# /finish — Complete Active Thread & Pick Next From Vault

Run when the active feature/thread on your Baton is shipped and verified:

1. Graduate any **permanent** rules, architecture choices, or design tokens from temporary working context into `AGENTS.md`, `DECISIONS.md`, or design docs.
2. Close the Baton thread and list open Vault items + `DECIDE:` calls:
   ```bash
   python .vibe/vibe.py finish --summary "<what shipped>"
   ```
   *(Multi-track: add `--track <yours>`; pass `--activate <ID>` if the user already picked the next Vault item.)*
3. Present the ready Vault options (and any `DECIDE:` calls) so the user can choose the next active thread.
