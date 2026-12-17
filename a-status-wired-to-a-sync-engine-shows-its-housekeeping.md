---
stack: [sync, powersync, ui, react]
kind: gotcha
last_verified: 2026-12-16
---

# A status wired straight to a sync engine shows the engine's housekeeping as news

**One-liner:** a sync engine drops and reopens its own connection on a schedule, and runs tiny downloads to check nothing changed. Wire the words on screen to its raw flags and an idle app flashes "Connecting…" and "Backing up now…" every few minutes over nothing. Record the raw flags through one idle cycle first, then hold a drop for seconds and ignore a lone, very short download.

## What was measured

PowerSync in Playmoir's desktop app, left idle (2026-12-16). With each new token, every 4 min 40 s, the stream closed for about 230 ms and then reported a 12 ms download. The backup card read "Connecting…" and then "Backing up now…" each time, with nothing to back up.

## Do

- **Log first.** Print every change of `connected`, `connecting`, `downloading` and `uploading` with a timestamp for longer than one token's life, with the app untouched. The thresholds come from that log, not from a guess.
- **Hold a drop.** Report "not connected" only after it has lasted (5 s here). Report a download that comes alone only after 400 ms. An upload is the user's own work and shows at once.
- **One hook, every surface.** The card, the nav mark and the notification panel read the same steadied value, or one of them still flickers.

## The trap in the fix

Any effect that now skips the blip must still watch the raw flag. An effect keyed only on the steadied value never re-runs when the raw one comes back inside the hold, so a "failed, retrying" state set during the drop stays on screen for good.

## Related

- [powersync-steam-backend-architecture.md](./powersync-steam-backend-architecture.md)
- [derive-dont-track-ui-flags.md](./derive-dont-track-ui-flags.md)
