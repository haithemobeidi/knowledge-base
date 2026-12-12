# /start — Load the Baton (vibe-harness)

**Normally you never type this.** The `SessionStart` hook already ran: it fetched origin, printed the start (single track: the Baton; several tracks: one line per track) and the session rules card. Typing `/start` on top pays for it twice. Use it only when the hook did not fire (no "Vibe Session Start" or "Active Baton" in context), or to switch tracks.

1. `python .vibe/vibe.py start` (single track), or `python .vibe/vibe.py load <track>` once the track is known (several tracks: take it from the user's message, or ask with the picker, one option per track).
2. If `UNWRAPPED WORK DETECTED` is at the top, read those commits (`git show <sha>`) before trusting the next step.
3. Give a **3-line read-back**: (1) the active thread and its key working context; (2) the next step **in your own words**, the Confirm item restated, and what would make it wrong; (3) sync and working-tree status. Wait if anything is ambiguous. Open a Vault item only when the work calls for it (`vibe show <ID>`); never load the whole Vault.
