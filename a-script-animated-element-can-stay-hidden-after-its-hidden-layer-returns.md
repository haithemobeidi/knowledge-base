---
stack: [webview2, chromium, css, web-animations, react, debugging]
kind: gotcha
last_verified: 2026-12-15
---

# An element animated by script can stay "hidden, inert" for good after its hidden screen comes back

**One-liner:** In a shell that keeps screens mounted and hides the inactive ones with inherited state (`visibility: hidden` plus `inert` on the layer), WebView2 can leave that state on a descendant that `element.animate()` has animated: computed `visibility: hidden` with a visible parent and no rule setting it. An element whose own style refers to a custom property (`var()`) never sticks.

*Playmoir desktop, 2026-12-14/15. Seen once by the owner, not reproduced, put on hold; seen again and caught live.*

## The symptom

Two headings in a list (the ones on screen when you return to that screen) are simply missing. Everything else is there, including the cards next to them, which are animated by the same code. It does not heal: 2.5 s later, and minutes later, they are still gone. A reload fixes it.

## What the live state said

Read before touching anything, over the debugging port:

- The headings: computed `visibility: hidden`, `interactivity: inert`, `opacity: 1`, `getAnimations()` empty, no inline style, no class, and **no matched rule** that sets visibility (`CSS.getMatchedStylesForNode`).
- Their parent and the screen's layer: `visible`, `auto`. The layer had `data-active="true"` and no `inert`.
- A diff of every computed property between a broken heading and a healthy one further down the page: exactly two differences, `visibility` and `interactivity`. That pair is what the layer has while inactive, so the headings were holding the inactive state after the layer had left it.
- The experiment that settled "stale, not styled": set and remove an inline custom property on the *first* heading only. It came back and stayed back; the untouched second one stayed hidden.

## The trigger, as far as it was proven

The screen switch runs inside `document.startViewTransition`; in the same commit the layer becomes active and a layout effect starts Web Animations (`opacity`, `translate`, `fill: 'backwards'`, staggered delays) on what is in view. Counted by a tester in a loop, per 12 returns: 10 and 12 from another screen, 6 back from an overlay page after 3 s, 2 after 0.15 s. Always the headings in view, never a card.

The difference between heading and card: the card's style contains a `var()` (its width), the heading's did not. With a page-only patch that gave the heading's style a `var()` reference: 0 of 12, against 12 of 12 beside it without. On the real code afterwards: **0 of 60**.

Why (not proven, consistent with all of the above): Chromium hands inherited-only changes (visibility among them) to simple descendants by a shortcut, and keeps a cached "base style" for elements with script animations; an element that takes the shortcut and has that cache can end up with the old inherited values. A style that refers to a custom property always gets the full recalculation.

## The fix

```css
/* The custom property is deliberate; nothing sets it. */
.room h2 { margin: 0 0 var(--room-title-gap, 20px); }
```

Put the reason in the stylesheet: the declaration looks pointless without it. Then audit every `element.animate()` in the app: only long-lived elements inside a hidden-by-inheritance layer, with no `var()` in their own style, are exposed. Throwaway clones (a flight, a ghost) are not.

## Detecting it

Any element that reads `visibility: hidden` while the layer it lives in is the active one. As a loop check: `[...els].filter(el => getComputedStyle(el).visibility === 'hidden')` after each return, un-sticking between trials with the inline-property nudge so every trial starts clean.

## How to investigate the next "seen once" bug

1. When it shows again, **read the live state first**: no reload, no click, no fix. The state is the only evidence and anything destroys it.
2. Diff a broken element against a healthy sibling, every computed property. Two differing properties named the cause here in one read.
3. One experiment, with a control (nudge one, leave one).
4. A counting loop before any fix, so the fix is measured against a number (12 of 12 to 0 of 60) and not against "I couldn't reproduce it".
5. A tester's single sample is not a measurement: "is the arrival animating 60 ms after the click?" read 0 in 48 trials because the work starts inside the view transition's callback, about 60 ms after the click. Sample in-page on an interval (30 ms for 2 s) installed before the click.
