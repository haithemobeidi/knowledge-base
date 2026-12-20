---
stack: [css, ui, tauri, error-handling]
kind: gotcha
last_verified: 2026-12-20
---

# A crash fallback has to fit the smallest window that can show it, and the mock will not tell you

**One-liner:** one fallback card is shared by every host that can crash, so it is designed against the roomiest one; list the hosts, check the card at the smallest, and let it lay itself out by the room it is given (a CSS container query on its stage) rather than by which window it thinks it is in.

*Playmoir desktop, 2026-12-20: the small "Something broke … Dismiss" card for the always-on-top windows over a game was a centred card 384 px wide and about 160 px tall. Several kinds of window can show it (the overlay, the recap, two nudges, a quick search). The nudges' window is 460 x 132. In that window the card overflowed top and bottom and its Dismiss button was cut off, in the shipped card and in the approved redesign mock alike, because the mock drew the card once, over a full-size game. Found by reading the window sizes while porting the card; fixed and measured in a debug preview at both sizes (card and button inside the stage's box; the paragraph's `scrollHeight` equal to its `clientHeight`).*

## Why it happens

A fallback is written once and mounted as the `fallback` of every error boundary of a kind. Nobody opens the small window, forces it to crash, and looks. The design mock shows the card in one setting, the generous one. And a crash card that does not fit is still dismissible by a click anywhere, so even someone who did meet it would likely shrug.

It matters more than it looks: a crashed frameless, always-on-top window is one the user cannot otherwise close. Its way out has to be visible.

## The fix: size by the room, not by the host

```css
.crash-stage { position: fixed; inset: 0; display: grid; place-items: center; container-type: size; }

.crash-card { width: 384px; max-width: calc(100% - 16px); text-align: center; }

/* A short window: the same words in a row, the button beside them. */
@container (max-height: 190px) {
  .crash-card { width: auto; display: flex; gap: 16px; align-items: center; text-align: left; }
  .crash-card .btn { flex: none; margin-top: 0; }
}
```

`container-type: size` needs the stage to have a definite size, which a `position: fixed; inset: 0` stage has. A media query would also work for a real window, but the container query is what makes the next part possible.

## Make every size a one-click look

Opening each real host and crashing it is slow, and here it also meant putting windows over someone's running game. A debug preview renders the same card component inside the main window on a stage of each host's size (full window, and 460 x 132 at the corner where the nudge appears). Because the layout follows the stage through the container query, the preview is the real thing, not an imitation.

Two details that the preview forces you to get right:

- The card's "dismiss" must be a prop. In a real window it destroys the window; in the preview it must only close the preview. A crash card that hard-codes "close this window" would end the app when previewed in the main window.
- Anything the real fallback does to the window itself (showing a window that crashed while still hidden) must be skipped in the preview.

A one-shot debug flag ("crash the next window of this kind") covers the last step, seeing it in the real host, without leaving a way for it to happen by accident: the flag is read once per window, outside render, and cleared.

## The rule

For any fallback, empty state or error card that several hosts share: write down every host and its smallest size, and look at the card in each. If the list has more than one size class, the card needs a layout per class, chosen by its container.

## Related

- [a-mock-copied-from-a-mock-inherits-its-invented-numbers.md](./a-mock-copied-from-a-mock-inherits-its-invented-numbers.md): a mock shows one setting; the build has all of them.
- [windows-crash-reporter-child-busy-cursor.md](./windows-crash-reporter-child-busy-cursor.md): another thing learned about crashes only by causing one.
- [a-percent-width-in-a-flex-start-column-collapses-stretch-the-child.md](./a-percent-width-in-a-flex-start-column-collapses-stretch-the-child.md): sizing a child by a parent that has no size of its own.
