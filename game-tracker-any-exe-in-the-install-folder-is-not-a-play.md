---
stack: [windows, desktop, steam, process-detection, tauri]
kind: gotcha
last_verified: 2026-11-19
---

# "Any .exe from the game's folder is running" counts helper programs as play

**One-liner:** a Windows game tracker that says "the game is running" whenever any `.exe` inside the install folder runs will count the game's helper programs (an update's downloader, a crash reporter, a launcher) as a play session. Name-based skip lists keep leaking. Steam's own per-app `Running` registry value is a better corroborating signal, with limits still to be tested.

*Playmoir desktop (track `desktop`), 2026-11-19, ledger item D-109. The failure was observed on real installs. The Steam registry signal is a proposed fix; its limits were still untested at the time of the entry (see below).*

## What happened

After a Steam update, Call of Duty's content downloader (`ccsdownloader.exe`) ran for about 25 seconds. The tracker treated it as the game: it opened a session, stamped "last played", and raised the end-of-game prompt, though the game was never launched. The stamp also travels to the cloud.

## Why a skip list does not hold

Excluding names such as installer, crash, launcher and updater keeps missing new ones: `CODBrokerService`, an attestation wizard, and KOTOR's `swupdate.exe` all slipped through. Every game ships its own helper names, so the list is never finished.

## A better signal (verify before relying on it)

Steam records what it is running under `HKCU\Software\Valve\Steam\Apps\<appid>`: a `Running` value and a `RunningAppID` value. Requiring that signal in addition to a matching process means a helper in the folder is not a play. Limits the entry said still had to be tested:

- games Steam never sees (non-Steam shortcuts, other stores);
- a launcher that relaunches the game under a different process.

## Rules

- Define "playing" as a process **plus** a second signal, not as any file in a folder.
- Prefer a platform's own state (here, Steam's) over guessing from names.
- Test on the awkward cases (updaters, launchers that hand off to another executable) before trusting the new rule.
- A false stop or start does not stay local when sessions sync: check what the false event writes elsewhere.

## Related

- [steam-library-integration.md](./steam-library-integration.md)
- [derive-dont-track-ui-flags.md](./derive-dont-track-ui-flags.md)
