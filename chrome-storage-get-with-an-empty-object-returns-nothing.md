---
stack: [chrome-extension, javascript]
kind: gotcha
last_verified: 2026-12-20
---

# chrome.storage `get({})` returns nothing, so an extension's settings snap back to their defaults

**One-liner:** `chrome.storage.local.get({})` does not mean "everything". Chrome's `StorageArea.get()` reference: "An empty list or object will return an empty result object." An extension that reads its settings that way always sees `{}` and falls back to its defaults. Pass the key names, an object of defaults, or `null` for the whole area.

*LLM Hub, 2026-12-20: a YouTube Shorts skipper written by a local model (Muse Glimmer 1.5) read and saved its settings with `get({})`. Checked against Chrome's reference ("Pass in `null` to get the entire contents of storage"); the fixed extension, reading named keys, worked in the user's Chrome.*

## What it looks like

- **The popup snaps back.** The user picks an option and the save itself works, but the save fires `storage.onChanged`, the popup re-reads with `get({})`, gets `{}` and redraws the default. It looks as if the click never registered.
- **The content script ignores the setting.** It reads with `get({})` at page load, so every page starts on the defaults whatever is stored; only a change made while the page is open reaches it, through `onChanged`.
- **A read-merge-write save resets the rest.** `get({})` then `set({ ...stored, ...patch })` writes the defaults back for every key except the one being changed.

## The fix

- `chrome.storage.local.get({ enabled: true, mode: 'both', seconds: 15 })`: an object of defaults; stored values win and missing keys get the default, which also replaces a hand-written fallback.
- `chrome.storage.local.get(['enabled', 'mode', 'seconds'])`: just the named keys.
- `chrome.storage.local.get(null)`: everything in the area.

## Related
- [[a-disabled-extension-can-still-run-as-a-second-installed-copy]]: each installed copy keeps its own storage, another way the settings you look at are not the ones running.
