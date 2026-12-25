---
stack: [css, react, animation, web-platform]
kind: gotcha
last_verified: 2026-12-25
---

# A cross-fade "flash" is a luminance gap, not a visibility problem

**One-liner:** two transparent layers cross-fading at the same rate never sum to full coverage, so your page background shows through the middle of every screen transition and reads as a flash — speeding up the outgoing layer doesn't fix it, making both layers opaque does but trades the flash for apparent input latency, and the View Transitions API removes the trade entirely because it composites opaque snapshots instead of live layers.

## The setup that produces it

The standard SPA screen-switcher: every screen is an absolutely-positioned sibling, all mounted (so state and scroll survive), the active one at `opacity: 1` and the rest at `0`, all sharing one transition.

```jsx
<div className={`absolute inset-0 transition-all duration-280 ease-out
                 ${active ? 'opacity-100' : 'opacity-0 translate-y-1'}`}>
```

This looks correct and is what almost everyone writes.

## The math

The containers are **transparent**, so the page background is a third participant. Compositing top-to-bottom:

```
result = C_in·α_in  +  (1 − α_in)·[ C_out·α_out  +  (1 − α_out)·C_bg ]
```

With both layers on the same curve, at the midpoint `α_in ≈ 0.56`, `α_out ≈ 0.44`:

```
result = 0.56·C_in + 0.19·C_out + 0.25·C_bg
```

**A quarter of the page background is showing through the middle of every transition.** If your background is near-black and your screens have content brighter than it (they do), the composite dips darker and then recovers. That pulse is the "flash." It is a *luminance* artifact, not a visibility one.

## The diagnostic that separates the two defects

There are genuinely two things wrong with the naive cross-fade, and they need different fixes. Tell them apart by shortening **only the outgoing** layer:

- **Ghost clears sooner, pulse gone** → you only had the visibility problem.
- **Ghost clears sooner, pulse remains** → the luminance gap, which timing cannot fix.

Worth computing per frame rather than eyeballing — and if you are eyeballing a *recording*, check first that the recorder isn't adding a luminance step of its own (`screen-recordings-lie-about-luminance.md`). With both layers at `duration-280 ease-out`, the visible ghost of the outgoing screen — `(1 − α_in)·α_out` — runs 0.64 at frame 1, 0.19 at frame 4, 0.03 at frame 8, and is still nonzero at frame 10 (~167ms at 60fps).

**Where it becomes obvious:** when the destination doesn't occupy the same area as the source. A centred/narrow screen (a settings page, a modal-ish view) leaves margins where the outgoing full-width screen is completely unmasked, and the wider the display the larger those margins. The same transition is invisible on a laptop and glaring on an ultrawide — which is why it survives review for years.

## Fix A — asymmetric durations (partial)

Drop the outgoing layer to ~120ms, keep the incoming at 280ms:

```jsx
active ? 'duration-280 opacity-100' : 'duration-120 opacity-0'
```

Ghost clears by frame 5 instead of frame 10. Cheap, no structural change, and a real improvement. **It does not remove the flash**, because the gap is still there — it's just narrower.

## Fix B — opaque and stacked (fixes the flash, introduces latency)

Paint the containers opaque and put the incoming one on top, so the outgoing holds at full opacity underneath until it's covered:

```jsx
const base = 'absolute inset-0 bg-[var(--background)] transition-all ease-out';
active ? `${base} z-10 duration-280 opacity-100`
       : `${base} z-0 duration-0 delay-280 opacity-0`   // holds, then drops hidden
```

Total coverage is 1 at every instant. No background bleed, no dip, only one pair of layers ever blending. **The flash is genuinely gone.**

**And it feels broken.** Reported immediately in testing as: *"the transition takes too long to even start now, feels like latency — it's like I click and then a quarter second later it changes."*

The cause is inherent, not a tuning miss: with the outgoing layer held at `opacity: 1`, the first frames are ~80% old screen (the incoming is only at 0.20 by frame 1 on a 280ms ease-out), so **nothing appears to happen for ~4 frames**. The transparent version changed the frame immediately precisely *because* the old layer was already dropping — the same property that caused the flash was also what made it feel responsive.

### The trade, stated plainly

| Approach | Flash | Perceived start |
|---|---|---|
| Transparent cross-fade | ✗ background gap | ✓ instant |
| Opaque cover-up | ✓ none | ✗ dead first beat |

**Untried middle worth trying before reaching for Fix C:** keep opaque + stacked (which kills the gap structurally) but drop the *incoming* duration to ~140–160ms so the change registers within 2–3 frames. The failed attempt above kept 280ms in, and that is what made it feel slow.

## Fix C — View Transitions API (removes the trade)

```js
document.startViewTransition(() => updateTheDOM());
```

The browser snapshots the old and new states as **opaque full-frame images** and cross-fades *those* above the live DOM. That gives both properties at once:

- **No background gap** — the old snapshot is an opaque picture of the entire viewport, so there's nothing to punch through. (Fix B's goal.)
- **Immediate perceived start** — the old snapshot begins fading at frame 1. (Fix B's casualty.)

It's also compositor-work on textures rather than two animating DOM trees, which matters on low-end integrated graphics.

**Same-document, not cross-document.** These are different features and the names mislead. *Cross-document* (`@view-transition { navigation: auto }`) fires only on real URL navigation between two documents — irrelevant to an SPA, and completely irrelevant to a desktop shell with no URLs at all. *Same-document* is `document.startViewTransition()`, and that's the one for a state-driven screen switcher.

**Caveats worth knowing before you commit:**

1. **The DOM update must be synchronous inside the callback.** Frameworks that batch state updates need an escape hatch — in React that's `flushSync(() => setScreen(s))` inside the callback, and it is a justified use (the API's own contract), not a smell. **Correction (2026-09-02):** an earlier version of this lesson said React 19 ships a `<ViewTransition>` component that removes the workaround. It does not, yet — as of 2026-09-01 the component is **canary/experimental only**, absent from stable 19.2.8 (verified by unpacking the tarball: react-dom's stable build contains no `startViewTransition` at all). Plan on the native API behind one small wrapper. When the component does land, note that React calls `startViewTransition` itself and **interrupts any other view transition on the page**, so that wrapper must be the only caller until you swap it out.
2. **Remove your existing CSS transitions on those containers**, or both animations run and fight. Make the swap itself instant; the snapshots do all the animating.
3. **Only the duration is yours — keep both halves symmetric.** The UA cross-fade puts `mix-blend-mode: plus-lighter` on the old/new image pair, which is what makes it gap-free: `fade-out(t) = 1 − fade-in(t)`, so old + new sum to full coverage on every frame. The Fix-A instinct (shorter out, longer in) applied to `::view-transition-old(root)` / `::view-transition-new(root)` re-creates the dip in a new costume. Set one `animation-duration` on both pseudo-elements — from your motion token so a "reduced" preference halves it — and leave the UA keyframes and curve alone.
4. **Gate it in JS, not only CSS.** The universal motion-kill selectors (`html[data-motion-pref='off'] *, *::before, *::after`) do not reach the `::view-transition-*` pseudo-elements — they hang off the root, not off `*`. Skip the API entirely for "off" / OS-reduced by checking the preference synchronously before calling it.
5. **Swallow the rejection of a skipped transition.** A second navigation landing before the first finished skips it and rejects its `ready` promise; if your app files unhandled rejections to a crash reporter, rapid clicks become crash reports. `transition.ready.catch(() => {})` — the update has already been applied by then.
6. **Reduced motion needs explicit wiring.** The default cross-fade is animation; if your app has its own motion-preference system (not just the media query), bridge it — see `motion-design-token-system.md`, which covers why a media query alone under-covers.
7. Availability: same-document view transitions reached **Baseline "Newly available" on 2025-10-14**. Chromium (Chrome/Edge) from 111, WebKit from Safari 18, Gecko later still — sources disagree on the exact Firefox version, so check before relying on it there. Chromium-based webviews (Electron, Tauri's WebView2) inherit it, so desktop shells have had it since well before the web-at-large baseline. Note Firefox's initial implementation omitted view-transition *types*.

## Keeping one element live through the cross-fade

The screen cross-fade shows two frozen snapshots, so anything you start animating at the click (Playmoir's ghost rising out of a clicked cover, 2026-12-03) is hidden behind the old snapshot for the whole transition. Give the moving element (or its still frame) its own `view-transition-name`, then hide its old copy and let its new copy be the live rendering:

```css
.ghost { view-transition-name: ghost; }
::view-transition-old(ghost) { display: none; }
::view-transition-new(ghost) { animation: none; }
```

The new view of a named element is a live rendering, so its own Web Animation plays through the screen's fade, the same way a nav bar that must not fade is excluded. One name per element on the page at a time, or the transition is skipped.

## The opposite error: a half-transparent layer faded in over another makes the pair brighter, then darker

The luminance gap above is two layers adding up to LESS than full coverage. The mirror case adds up to MORE light. Take a glow, scrim or tint that is meant to sit at 0.5 opacity and change its source by fading the new one in over the old one: while both are present, two layers at 0.5 stack to 0.75 (`1 − 0.5 × 0.5`), so the glow gets brighter mid-change, then drops back when the old layer is removed. On the Playmoir site (social track, 2026-11-14) the user saw the glow "settle" after a switch.

**Fix:** put the opacity (and any blur) on ONE container and keep the children solid. The new child covering the old one then cannot add light, because the container applies the 0.5 once to the already-composited result. The same applies to any glow, scrim or tint that changes its source.

**Check:** the sum rule works both ways. Write down the alphas of every layer present at the midpoint; if the stacked result is not the resting value, the change will pulse.

## One dialog taking another's place is the same gap (Radix, 2026-12-22)

Close dialog A and open dialog B in the same tick (a paywall whose link opens a second dialog) and each brings its own overlay: A's fades out while B's fades in. Two 72% smokes at half strength cover `1 − (1 − 0.36)² = 59%`, not 72%, so the page behind lightens for a moment, and the two glass sheets go see-through together. It reads as a blink between two dialogs.

The fix that measured steady (Playmoir desktop, `redesign/language/Dialog.tsx`: one overlay on every frame and the wash at 72% throughout, over 105 frames) is a **handover**, declared by the caller on both dialogs:

- **The one leaving** gets `animation: none` on `[data-state='closed']`, for both its overlay and its content. Radix's `Presence` keeps a closing element mounted only while a CSS animation runs, so with none it unmounts at once.
- **The one arriving** gets `animation: none` on its overlay (the smoke is simply there) and only the pop, with no opacity keyframe, on its content.
- Scope the arriving rule with `:not([data-state='closed'])`, so the same dialog still fades normally when it later closes on its own.

Measure it; the eye cannot tell 59% from 72% for one frame, only that something flickered. An in-page `requestAnimationFrame` loop that records, per frame, every overlay's computed opacity and the most opaque sheet gives the answer as numbers, and the same loop is the regression check afterwards. The Radix-side traps of a layer inside a dialog are in [radix-dialog-with-a-popover-list-inside.md](./radix-dialog-with-a-popover-list-inside.md).

## The meta-lesson

The instinct on a transition artifact is to reach for timing — make it faster, change the curve, add a delay. Both of the first two fixes here are timing fixes and neither solves the actual problem, because **the problem is compositing**. When an animation artifact survives every duration you try, stop tuning and write down what is actually on screen at the midpoint, layer by layer, with alphas. The arithmetic usually names the bug in one line.

And it's worth asking early whether the platform already does this, because for the "swap one full-screen view for another" case it now does, natively and better.

## What NOT to do

## Stacked layers each need an opaque base, or the one beneath leaks through and its removal is a second event

Fix B's "incoming on top, outgoing held underneath" has a trap when the incoming layer is not fully opaque everywhere. Playmoir's backdrop (2026-12-03) faded a new game's art in over the old one and dropped the old layer 900 ms later; but the art fades out at its bottom into a translucent glow and tint, so 3-7% of the *old* game's colours showed through that band until the drop, then shifted in one frame. Measured on the founder's recording with ffmpeg `signalstats` on cropped regions: the step sat 27 frames (0.9 s) after every swap, only in the fade-out band; an amplified difference image (`blend=difference`, ×12) showed the previous game's streak. Fix: give every layer the page colour as its background. The resting look is identical, and nothing beneath can show.

- **Don't fix a cross-fade flash with timing.** If shortening the outgoing layer clears the ghost but leaves the pulse, no duration will help — the gap is structural.
- **Don't hold the outgoing layer at full opacity to close the gap** without checking perceived responsiveness. It works, and it converts your flash into apparent input lag, which is worse.
- **Don't test screen transitions only on the display you develop on.** A centred destination on a wide monitor unmasks the outgoing screen in the margins; the identical code looks fine on a laptop.
- **Don't reach for cross-document view transitions in an SPA.** They require real URL navigation between documents. Same-document is the SPA feature.
- **Don't assume `startViewTransition` composes with your existing CSS transitions.** Take yours out, or you'll be debugging two animation systems arguing about one property.

## What steps aside for a transition comes back on the content's beat, not the animation's end

Playmoir's game page (2026-12-14): a row above the composer sheet was hidden while the sheet was open. The sheet closes in two parts: about 160 ms in, the page's own content comes back under the retracting sheet (one state flag, set on a timer); about a second in, the sheet is gone and an `onClosed` callback fires. The row's visibility was tied to "a sheet is open", which only turns false in `onClosed`, so the row appeared about 850 ms after everything else: "the rest of the page is loaded already as the form is retracting but the row pops back in after". Measured after the fix with a per-frame sampler started just before Esc (four runs, two pages): the content and the row back in the same frame, 177 to 192 ms in, and the sheet gone at about 1,030 ms, which is when the row used to appear.

It is the late second event again, made by wiring rather than by loading. The fix was not a fade: the row now reads the SAME flag the content does ("the sheet has the page", false once the content is back), so there is one event. When something is put away for an animated surface, find the state that brings the rest of the page back and reuse it; the animation's end callback is for cleanup, never for showing things.

### The same rule when a shape shrinks back into its button (2026-12-25)

Playmoir's composer shrinks into the button that opened it: 600 ms on a strong ease-out, `cubic-bezier(0.22, 1, 0.36, 1)`, then the real button is shown and the shape fades. Recorded per frame, the shape was within 6 px of the button about 440 ms in, and the button came back only when the animation ended: an empty, button-sized pill stood still for about 180 ms. The founder saw "a little pause ... an extra frame". A strong ease-out is all but over long before its duration is.

Show the real element during the settle, on a timer (here at 60% of the travel, the shape 9 to 15 px off and fading over it), and leave the animation's end for removal. To find the moment, log both boxes each frame and compare "shape is button-sized" with "button is visible"; the gap between them is the pause. Measured after the change: no empty wait. **But it did not pass by eye:** the founder saw the button "transparent and then less so" as it settled, and a flash on a second page. Early hand-back removes the wait and does not by itself make the swap invisible: check that the shape and the button have the same density and colour before fading one over the other. The cause is not yet confirmed and no final fix is recorded here.

## Clicks during a view transition go to the root, and CSS cannot give them back

Found 2026-12-12 (Playmoir 2.0 in WebView2 / Edge 158): a click in the first ~235 ms after a screen switch missed its button; `document.elementFromPoint` at the button's centre returned `HTML` for the whole window (measured 229 to 240 ms in five runs), then the button from ~300 ms. `::view-transition { pointer-events: none }` changed nothing, nor did `pointer-events: none !important` on every `::view-transition-*` pseudo: input targets the root while the transition renders by design (CSSWG #7797, web-platform-tests `css-view-transitions/input-targets-root-while-render-blocked.html`; re-enabling pointer events is an open spec issue, #11596). So a page that opens through `startViewTransition` swallows clicks for the transition's length. Accept it (a human rarely clicks a quarter second after a switch) or drop the transition; do not spend time on pointer-events rules. A test script must wait out the transition before clicking.

## A hover label on a control whose click starts a transition blinks out and back (2026-12-19)

The input gap above has a second cost that is not about clicks. A nav item shows a CSS `:hover` label; clicking the item switches screens through `startViewTransition`. For the transition's length the pointer is over the root, not the item, so `:hover` is lost; when the transition ends the browser finds the item under the still pointer again, with no mouse move. Measured per frame on Playmoir's nav (WebView2): the label's opacity went 1 → 0 by 305 ms → back to 1 by 622 ms. A label that fades out and straight back in on every click is a blink.

The fix is the behaviour native tooltips already have: **the label leaves with the click and stays away until the pointer has really left the item.**

- Keep the "hushed" item in state on click and mark it (`data-quiet`); the CSS that shows the label excludes it.
- Clear it from a `pointermove` listener on the **window**, comparing the pointer's place with the item's rect. Do not use the item's own `pointerleave`: the lost hover of the transition is not a trustworthy leave, and a real leave during the transition can be missed altogether.
- Skip it for keyboard activation (`event.detail === 0`): no pointer will ever leave to bring the label back, and a focused item should keep showing its name.
- Let the label keep the words it had at the click. If the click also changes what the label would say, the change otherwise shows mid-fade as the pill snapping to a new width.

Two things about building such a label, found on the same day. Keep it **out of the element that scales on hover** (scale the icon, not the button the label is a child of), or its text is scaled and softened with it. And give it a **fixed whole-pixel top and height** rather than `top: 50%` with `translate(-50%)`, which lands on a half pixel whenever the text's height comes out odd ([crisp-small-round-ui-in-chromium.md](./crisp-small-round-ui-in-chromium.md)). The general rule that pointing is the pointer moving, not an element being under it, is in [a-removed-hover-target-sends-no-mouseleave.md](./a-removed-hover-target-sends-no-mouseleave.md).

## Calling a cross-fade off once the update has landed: `skipTransition()` (2026-12-20)

Some updates may turn out to change nothing: a "Try again" on an error card that fails leaves the same card standing. The transition still runs, and it cross-fades the old picture into an identical new one. If the new element also replays a mount animation (React mounts a fresh fallback each time an error boundary catches again), the result is the card fading out and back in.

`ViewTransition.skipTransition()` may be called from inside the update callback, after the synchronous state change, before the new snapshot is taken: the DOM update stays, no animation runs, and `ready` rejects (already swallowed by the wrapper). So the one wrapper takes an optional second argument:

```js
export function transitionScreen(update, changed) {
  if (typeof document.startViewTransition !== 'function' || isMotionOff()) { update(); return; }
  const transition = document.startViewTransition(() => {
    flushSync(update);
    if (changed && !changed()) transition.skipTransition();
  });
  transition.ready.catch(() => {});
  transition.finished.catch(() => {});
}
```

`changed()` has to be answerable synchronously after `flushSync`. A reliable way: render a tiny component beside the content the update is meant to bring back, and let its layout effect set a flag. Layout effects run inside the same commit, so the flag is set before `changed()` is asked, and only if the content really mounted. What the unchanged case should do instead of fading (a small shake of the solid card) is in [a-recovery-screen-should-not-perform-work-that-is-not-happening.md](./a-recovery-screen-should-not-perform-work-that-is-not-happening.md).
