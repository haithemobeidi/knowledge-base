---
stack: [css, animation, process, any]
kind: pattern
last_verified: 2026-12-23
---

# A motion mock harness: speed multiplier, replay, reduced-motion preview and variant toggles in plain HTML

**One-liner:** a person judging motion needs to slow it down, run it again and compare variants without reloading, and the builder can't watch it at all (an AI sees frames, not movement). So every motion mock ships the same small harness: one `--spd` custom property multiplies every duration and delay, Replay restarts CSS intros with a class removal and a forced reflow, a "Reduced" toggle previews the `prefers-reduced-motion` state, and body classes switch variants live.

*Status: the harness behind Playmoir's landing mock (2026-09-30), three directions × three logo motions, reviewed by the user ("those are good"). It generalizes the per-project motion-mock recipe in Playmoir's `docs/design/prototype/README.md`.*

## The pieces

**1. One speed variable, used everywhere.** Write every duration *and* delay through it, or slow-motion desyncs the choreography.
```css
:root { --spd: 1; }   /* toggle sets 1, 2 or 4 */
.play .word { animation: rise calc(800ms * var(--spd)) var(--ease) calc((500ms + var(--i) * 90ms) * var(--spd)) both; }
```
JS-timed pieces (typewriters, staggered class adds) read it too: `setTimeout(step, 26 * spd())`.

**2. Replay without reload.** Intros hang off a `.play` class on the page root. Remove it, force a reflow, add it back:
```js
root.classList.remove('play'); void document.body.offsetWidth; root.classList.add('play');
```
Scroll reveals (`IntersectionObserver` adding `.in` once) need the class stripped and the elements observed again. Scroll to top first.

**3. Variants as body classes.** One class per toggle group (`d-a / d-b / d-c`, `logo-resume / logo-recall`, `type-new / type-today`), and CSS scoped under them. Groups combine freely, so "direction B with logo motion 2" needs no extra mock.

**4. A reduced-motion preview.** A `.rm` class that collapses animation and transition durations and delays to 1ms shows exactly what a `prefers-reduced-motion` visitor gets, meaning every element in its final state. It also catches elements that only become visible *through* an animation and would stay hidden.

**5. A notes panel** per variant: its strength, its risk, and anything it changes beyond motion (type, layout). The reviewer reads the reasoning next to the thing it explains.

## Gotchas

- **Typed text flashes full before typing.** Hide it until its turn (`.box:not(.in) .txt { opacity: 0 }`), or the finished string shows for a frame before it's cleared.
- **A typewriter must keep inline markup.** Slice the HTML by visible characters, keep tags whole and close any open ones, so highlighted words (`<em>`) stay highlighted while typing. Count an entity (`&quot;`) as one character.
- **Measure hidden variants when shown.** Anything sized from layout (sideways-scroll travel) reads 0 while its variant is `display: none`; re-measure on every toggle.
- **Syntax-check, then hand over.** `node --check` on the script and a check that every image path exists are the builder's gates; the look is the reviewer's.
- **A replay by class only restarts what that class NAMES** (2026-12-23). A variant rule that sets `animation-name` by itself (`.btn.is-ghost .tick { animation-name: ghost }`) keeps naming the animation after the play class is removed, so the browser keeps a zero-length, finished `ghost` animation; putting the play class back only changes its duration and delay, and a finished animation is not started again. A headless check that froze the clock found one animation where three were expected, on one variant only. Scope every variant's names under the play class too (`.btn.is-ticked.is-ghost .tick`), so removing it removes all of them. The real flow never showed it, because there the element was new each time.
- **A fade on a fast-out curve is over before it is seen.** On `cubic-bezier(0.22, 1, 0.36, 1)` a 400 ms exit measured 4% opacity at its half-way point. That is fine for something meant to slip away and wrong for something meant to be watched leaving: freeze the clock at a few moments (`getAnimations()`, `pause()`, `currentTime`) and read the numbers before arguing about the duration.

## A review shortcut must force the state it is named for

*Playmoir's redesign mock, 2026-11-29.* A side-panel button, "Launch Dragon's Dogma 2, 15 days away", started the game through the app's real rule: the recap appears only when the last logged session is older than the gap. After the founder logged a session in the mock, the button showed the game and no recap, and the founder reported the mock broken. Review controls force what they promise (a flag past the gate: "Launch, with a recap"); the in-app path (Play) keeps the real rule, so the gate itself stays testable. Name the button for the state it forces.

## Related

- `claude-project-template/global/WORK_STYLE_DETAIL.md` → "Mock first" (the policy: A/B toggles, real assets).
- `animation-keyed-to-creation-not-content.md`: what a mock can't show (cold-path async in the real app).
- `scroll-progress-as-a-css-variable.md`, `cursor-torch-reveal.md`, `crop-a-screenshot-region-in-css.md`: the techniques this harness was first used to judge.
