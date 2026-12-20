---
stack: [ui, react, dialogs, tauri]
kind: gotcha
last_verified: 2026-12-19
---

# A yes/no dialog that treats Escape as its cancel button is wrong the moment the cancel button does something

**One-liner:** `confirm()` returning a boolean folds three endings into two (the confirm button, the cancel button, and letting go of the question with Escape or a click away); that is harmless while "cancel" means "do nothing", and a bug as soon as one caller's cancel button acts.

*Playmoir desktop, found 2026-12-19 while mocking a dialog, shipped for months before: the first time you close the window, a notice says the app keeps running in the tray, with "Got it" and "Quit instead". Pressing Escape, or clicking outside it, closed the whole app, because the host resolved `false` for a dismissal and the caller read `false` as "Quit instead". Fixed in the shared handler, so both UI trees got it; proven by real key and mouse events over the debug port, including the window's own close button.*

## Why nobody saw it

Every other question in the app had a cancel that meant "leave things as they are", so dismissal and cancel were the same outcome and the boolean was honest. The tray notice was the one dialog that relabelled the cancel button into an action. Nothing about `confirm(message, { cancelLabel: 'Quit instead' })` looks wrong at the call site.

It was found only when the dialog was drawn in a mock and each way out was written down as its own row: what does this button do, what does that one do, what does Escape do. The third row had no good answer.

## The fix

Let the question end three ways, and keep the boolean for everyone who does not care:

```ts
export type ConfirmAnswer = 'yes' | 'no' | 'dismissed';

export function confirmAnswer(message, options): Promise<ConfirmAnswer> { … }

export function confirm(message, options): Promise<boolean> {
  return confirmAnswer(message, options).then((answer) => answer === 'yes');
}
```

- The host answers `'yes'` and `'no'` from its two buttons, and `'dismissed'` from Escape, an outside click, a close glyph, and a newer question taking its place.
- Every existing caller keeps `confirm()` and is untouched: a dismissal is still "not yes".
- The one caller whose cancel acts reads `'dismissed'` as "never mind": nothing happens, nothing is marked as seen, and the next time it asks again.

## Decide the fallback on purpose

What should the ask resolve when no dialog host is mounted (it was called too early, or the UI has crashed and taken the host with it)? For a boolean confirm the usual answer is "decline". With three endings there is a choice, and it matters: here `'dismissed'` would have meant the window's close button did nothing at all in a crashed app, a window that cannot be closed. The fallback answers `'no'`, so the close still quits. Pick the answer whose failure is the least bad, and write the reason beside it.

## The audit

Grep every custom cancel label in the codebase and ask, for each, "what happens on Escape?". A label like "Keep it" or "Not now" is fine. A label that is a verb with an object ("Quit instead", "Discard", "Sign out anyway") is a second action wearing the cancel button's clothes, and needs the three-way ask.

## Related

- [derive-dont-track-ui-flags.md](./derive-dont-track-ui-flags.md): a dialog has more exits than its buttons.
- [radix-dialog-with-a-popover-list-inside.md](./radix-dialog-with-a-popover-list-inside.md): where a dialog library's own dismissal comes from.
