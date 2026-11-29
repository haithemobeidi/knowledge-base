---
stack: [ios, swiftui, apple, research, web-fetch]
kind: howto
last_verified: 2026-11-14
---

# Apple's developer docs and HIG pages are JavaScript shells: read the same content as plain JSON

**One-liner:** a page fetch of an Apple developer documentation or Human Interface Guidelines page returns only the title, because the content renders in JavaScript. The same content is served as JSON at `https://developer.apple.com/tutorials/data/<path>.json`, which a script or fetch tool can read, quote and check for availability and change dates.

*Playmoir iOS (track `ios`), 2026-11-14. Worked on the pages named below. The JSON layout is what was observed, not a documented Apple API, so it may change.*

## The pattern

Take the page's path and put it under `/tutorials/data/`, with `.json` on the end:

- `https://developer.apple.com/tutorials/data/design/human-interface-guidelines/toolbars.json`
- `https://developer.apple.com/tutorials/data/documentation/swiftui/toolbartitledisplaymode/inlinelarge.json`

## What to read in it

- **Verbatim quotes:** walk the JSON and collect the nodes with `"type": "text"`. That gives the page's actual sentences, in order, which is what a findings file needs (claim, source, quote).
- **Availability:** `metadata.platforms` holds which platforms and versions an API exists on.
- **"Did this guidance change since my training?":** the HIG JSON also carries the page's change-log dates, so the question has a direct answer instead of a guess. This matters whenever the toolchain (a new Xcode, iOS or SwiftUI release) is newer than the model's training.

## Rules

- Quote from the JSON text nodes, not from memory of the page.
- If a path returns nothing, try the page in a browser tool once before concluding it does not exist.
- Treat the JSON layout as observed behaviour. Label any claim that depends on a field you did not see as a guess.

## Related

- [xcode-27-cli-device-and-test-setup.md](./xcode-27-cli-device-and-test-setup.md): the other iOS tooling lesson from the same research-first rule.
