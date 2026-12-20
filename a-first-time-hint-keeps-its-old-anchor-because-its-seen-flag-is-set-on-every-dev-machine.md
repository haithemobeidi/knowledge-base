---
stack: [ui, testing, onboarding, react]
kind: gotcha
last_verified: 2026-12-20
---

# One-shot UI rots unseen: when a control moves, whatever was anchored to it and shows only once stays where it was

**One-liner:** a first-time hint, a coach mark, a "what's new" callout is seen exactly once per machine, so on every developer's and tester's machine its flag is already set and it never appears again; when the thing it points at moves, re-arm every one-shot flag and look, or the hint ships pointing at where the control used to be.

*Playmoir desktop, found 2026-12-20, in the shipped app for months: the navigation moved from a bottom bar to a rail at the window's side. The status panel that opens from the rail's mark was re-aimed sideways in that change. The first-time hint on the same mark was not: it still opened above the mark, centred on it, as it had over a bottom bar. On a side rail that put a 320 px card from 112 px left of the window to x=208: its words cut off by the window's edge, and it sat over three of the rail's four destinations until dismissed (measured: the card's box, and what `elementFromPoint` returned at each button's centre). A new user would meet it the first time the mark showed a badge; nobody on the team ever did. It was found only because a test list happened to include "reset feature hints" for an unrelated reason, and a tester's click on a rail button then landed on the hint.*

## Why it survives

- The seen-flag is the whole point of the feature, and it is persistent. After the first run on a machine the hint is invisible to that machine forever, so it drops out of every later look at the screen.
- A layout change is reviewed by looking at the layout. The hint is not part of what anyone sees.
- The component still "supports" the new place. The hint's callout already had a `side: 'right'` option, documented as "for anchors hugging the window's left edge, where a centred card would clip off-screen", but it was opt-in and the caller was never touched.

## The rule

When an anchor moves, list everything anchored to it, not only what is visible: the panel or menu it opens, its tooltip, its badge, its first-time hint, its keyboard focus ring, anything that measures it. Then, before the walk:

1. **Re-arm every one-shot flag** (a debug "reset hints" button exists for exactly this; put it in the test list of any navigation or layout change).
2. **Check reachability, not appearance:** for each control near the hint, ask the browser what is under its centre and its edges (`document.elementFromPoint`). A hint drawn over a button is found at once this way and can be missed by eye in a screenshot.
3. **Check both sides** of any setting that mirrors the layout.

A placement that depends on where the anchor is should be passed by the caller that knows (here the rail knows which side it is on), never left to a default tuned for the anchor's old home.

## Related

- [a-one-shot-signal-in-shared-state-must-name-its-recipient.md](./a-one-shot-signal-in-shared-state-must-name-its-recipient.md): the other way one-shot state goes wrong.
- [webview2-react-render-traps.md](./webview2-react-render-traps.md): "persistent chrome isn't a screen, and partial overlap hides for months".
- [a-feature-accepted-late-leaves-signed-off-screens-out-of-date.md](./a-feature-accepted-late-leaves-signed-off-screens-out-of-date.md): the same blindness at the scale of a plan.
