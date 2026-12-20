---
stack: [chrome-extension, debugging]
kind: gotcha
last_verified: 2026-11-29
---

# A "disabled" Chrome extension can still be running as a second installed copy

**One-liner:** the store copy and an unpacked copy of the same extension install side by side under different ids, each with its own storage and settings, so switching one off leaves the other running. Before debugging live behaviour, check the page for the extension's own markers and `chrome://extensions` for a second card.

*AutoScroller, 2026-11-29: on a Shorts page its CSS was applied and its MAIN-world flag (`__ytasBridgeLoaded`) was set while the user believed the extension was disabled. Most likely the unpacked copy beside the store one (not confirmed at the time).*

**Make the check one query:** have the content script leave a marker named by its own id, for example `document.documentElement.setAttribute('data-myext-' + chrome.runtime.id, chrome.runtime.getManifest().version)`. Then "which copies are running, and which versions" is one look at the `<html>` element's attributes: two copies leave two attributes, where one shared name would let the last writer hide the other.

## Related
- [[a-looping-video-never-fires-ended]]: a Shorts helper that made its content script announce itself on the page; the same marker, named by the extension's id, shows every copy that is running.
