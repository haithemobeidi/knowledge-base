---
stack: [chrome-extension, javascript, dom, content-script, youtube, video]
kind: gotcha
last_verified: 2026-12-20
---

# A host attribute can cancel the spec event your whole feature hangs on: watch the state, not the event

**One-liner:** A YouTube Shorts helper that skipped to the next clip on the `<video>`'s `ended` event never once ran, because YouTube sets `loop` on that element and **a looping media element never fires `ended`** — it seeks back to 0, which the user saw as "it just restarted my video". Nothing was broken and nothing logged: the code was correct against the spec and wrong about the host. Two things made it expensive. First, my own 18-check suite was green the whole time, because the fake `<video>` in the harness was built from my assumption about the player (no `loop`) — **a test double built from your belief about a platform reproduces your belief, not the platform.** Second, the mechanism and the trigger were tangled: the fix was only 20 minutes once one probe showed the Next-button click worked fine on the live page and `loop: true` was set. The rule: on third-party pages, drive the decision from the underlying state (`currentTime`) and treat the event as an optimisation, never as the truth — and put the platform's real attributes into the double. (Shorts Auto-Next, 2026-12-20, Chrome 159, Windows 11.)

## The symptom

A content script that clicks "Next video" when a Short ends did nothing at all. No error in the page console, no error on the extension card at `chrome://extensions`, the toggle was on, and the same script's other rule (skip after N seconds) was off for that test, so there was no second path to compare against. Then the user turned it on again, watched a Short to the end, and it **restarted the same video** — which reads like a crash or like the extension itself replaying the clip. It was neither: that restart was YouTube's own loop, and the extension was simply never running its only rule.

The "it restarted" phrasing is the expensive part. It points at the code doing the wrong thing, when the actual bug was the code never being reached.

## The mechanism

The original code subscribed to the one event the spec says means "finished":

```js
video.addEventListener('ended', onEnded);   // onEnded clicks the Next button
```

On YouTube Shorts the element carries `loop`, read live off the user's own tab:

```
loop: true, duration: 96.2, ended: false, readyState: 4
```

Per the HTML media spec, a looping element **does not reach the ended state**: at the end of the media it seeks back to the loop start and keeps playing, so `ended` never fires and `ended` stays `false`. The subscription was valid JavaScript on an element that would never dispatch it. There is no error and no warning for subscribing to an event that can't happen on the element in front of you.

So the whole feature hung off one event whose firing was switched off by an attribute on the element, set by the site, invisible to a spec-level reading of the code.

## The diagnosis pattern (transferable)

Two probes, in this order, and both are cheap:

1. **Separate the mechanism from the trigger before touching code.** Ask: "is the click broken, or is the decision never being made?" I clicked the button from the page's own world (`browser_evaluate`) — the reel advanced cleanly (`VLmc4e9grJA` → `PFZyvrqmcBs`). The mechanism was fine, so every minute spent on selectors would have been wasted and the bug was in the trigger. One probe, one answer.
2. **Read the host's actual attributes, not the docs.** The same probe returned `loop: true`, which is the whole bug in one word. `duration`, `readyState` and `paused` cost nothing to dump at the same time and rule out the boring explanations.

Then the second, quieter bug surfaced while fixing the first. The code also had a permanent one-shot guard:

```js
if (fired) return;      // "we've already handled this Short"
```

`fired` was set after the first attempt whether or not that attempt actually left the Short, so one click that landed nowhere silenced every rule for the rest of that clip, silently. Same family as [[coalesced-sync-pass-starves-a-second-queue]]: a "skip, the work's done" fast path whose notion of "the work" is stale, silent by construction because skipping *is* the success path.

**Neither bug was visible from the page.** A content script runs in the **isolated world**, so nothing the user can see in DevTools — Console, Network, Elements — shows whether the file loaded or what it last did. Any "it did nothing" report is unanswerable from outside. The fix is to make the script announce itself, which took two lines and answered every later question without me:

```js
document.documentElement.dataset.sanLoaded = '1';
// every tick:
d.sanState = `attempts=${attempts} last=${lastAction} t=${Math.round(v.currentTime)} `
  + `dur=${Math.round(v.duration || 0)} loop=${v.loop} enabled=${settings.enabled ? 1 : 0}`;
```

The user's report is now "F12, inspect `<html>`, read `data-san-state`", which says in one line whether the file loaded, what rule last fired, and what the player looks like. This is the same move as [[negative-control-before-trusting-a-probe.md]] — a probe you cannot see is a probe that didn't run.

## The fix and the rule

"Finished" is now read from `currentTime`, with `ended` demoted to one more signal that is welcome if it ever arrives:

```js
const END_LEAD_MS = 700, RESTART_ARM_S = 3, LAND_NEAR_START_S = 2;

const nearEnd = (v) => v.duration > 0 && v.currentTime >= v.duration - END_LEAD_MS / 1000;

// Backstop for a tick that fell between the lead window and the wrap.
const restarted = (v) => v.duration > 0 && v.currentTime <= LAND_NEAR_START_S
  && lastTime >= v.duration - RESTART_ARM_S;

const atEnd = (v) => v.ended || nearEnd(v);
```

- **Act before the loop point, not after it** (700 ms early). Waiting for the wrap to be observable means the user watches the clip restart every time — the exact complaint, only now with the extension working.
- The `restarted` backstop needs both halves. A viewer scrubbing backwards also moves `currentTime` down, but they stop wherever they drop the handle, not at 0 after a near-end sample, so a mid-video scrub cannot read as a wrap.
- `lastTime` is captured **before** the branch, so the next tick sees the previous sample whether or not this one acted.
- The one-shot flag became a budget keyed to the thing the click was meant to leave: up to 3 attempts per Short, retried only while `currentSrc` is unchanged, reset when it changes. Ineffective clicks self-heal; a click storm stays impossible.

Three host details that cost time and are not obvious from a spec reading — a Shorts reel keeps several `<video>` elements around, and only the one with a non-zero `getBoundingClientRect().height` is the live one; YouTube **reuses the same element across swipes**, so a new Short is detected by a change of `currentSrc`, never by element identity (keying on identity leaves the script tracking a dead clip); and the button was found by `button[aria-label="Next video"]` with an `ArrowDown` keydown as fallback — an `aria-label` match is a fragile handle worth naming in a comment, since it moves with the site's own i18n.

**The rule:** on someone else's page, do not build a feature's only trigger on a single standard event. Read the state the event reports (`currentTime`, not `ended`), treat the event as a fast path, and act *before* the moment the host can steal. When a feature on a third-party page "does nothing", dump the element's attributes and test the mechanism separately before reading your own code — and when a fake-DOM test passes on a feature the user says is dead, the double, not the feature, is the first suspect.

**Same shape, same class of bug** (only the first is verified in this session; the rest are known neighbours, listed because they read like the same mistake): `loop` suppresses `ended` on a media element; a `transitionend` never fires when the element is removed mid-transition, when `transition-duration` is `0s`, or when the property changes across `display: none`; `requestAnimationFrame` stops in a hidden tab; an element removed from under a still pointer never fires `mouseleave` ([[a-removed-hover-target-sends-no-mouseleave.md]]). A script that loops during load means `DOMContentLoaded` never fires either, which is how a load-time test banner hides itself ([[a-window-that-opens-blank-with-no-error-is-often-a-script-that-never-stops.md]]).

## What a second Shorts extension had already measured (AutoScroller, live page, 2026-11-29)

AutoScroller, a store-published Shorts extension, met the same loop months earlier and checked the page live during an audit. Its facts fill the gaps above:

- **Turning `loop` off is not a fix.** YouTube sets `video.loop = true` again about every 0.5 s after anything turns it off. AutoScroller does it anyway, twice a second, so that `ended` fires; its audit lists that tug-of-war as an unconfirmed suspect in Shorts that froze (picture stuck, sound playing) and recommends reading `currentTime` instead, which is this lesson's rule.
- **Which video is the Short:** one `<video>` inside `#shorts-player` is reused for every Short, its `blob:` src changing per Short. `#shorts-inner-container` holds a sliding window of nine `.reel-video-in-sequence-new` slots, and only the active one holds the player (the rest show a still thumbnail). When a page has several `<video>` elements, `#shorts-player video` is the Short, a steadier handle than measuring heights.
- **Advancing:** the Next button (`#navigation-button-down button`, aria-label "Next video") changes the URL and the video in about 0.25 s, and `yt-navigate-finish` fires on each Short. A synthetic ArrowDown `keydown` and a scroll of `#shorts-container` by its own height also advance. `player.nextVideo()`, called from the MAIN world on `#shorts-player`, does nothing on Shorts. Confirm an advance by a change of URL or src before trying another method, or a slow first skip becomes a double skip.
- **One case the `restarted` backstop does not rule out:** dragging the progress bar from near the end all the way back to the start lands near 0 right after a near-end sample, exactly like a wrap (AutoScroller's own position check fires on it). The 700 ms lead makes the backstop rare; telling the two apart needs the user's own input on the progress bar, because a looping element's restart is itself a seek.

## What this session proved and what it didn't

Written honestly, because the next session will otherwise trust more than it should.

**Proven live in the user's real Chrome:** `loop: true` on the Shorts `<video>`; the `ended` listener could not fire; the Next-button click works (it advanced the user's reel); `data-san-state` shows up on `<html>`.

**Proven only in the Node harness** (which loads the real `content.js` off disk and drives a fake DOM whose `makeVideo` now sets `loop: true` and never sets `ended`): 18 checks, all green — including the regression for this bug: `1 looping short advances: true | clicks: 1 | ended: false`.

**Not proven anywhere:** the end rule firing on its own at the true end of a Short in the real player. The user's confirmation was a near-end manual click, and the seconds-cap rule was never exercised live. The 700 ms lead is a guess about where a 500 ms tick lands against YouTube's buffering, so if a future report is "it sometimes lets the clip restart", start there (`END_LEAD_MS`) rather than re-litigating the trigger.

Also: **content scripts do not re-inject into an already-open tab after a code change.** A fix tested without clicking Reload on the extension card *and* reloading the tab tests the old file. This is the extension version of "prove the new code is loaded" ([[a-debounced-autosave-hook-must-cancel-on-clear-flush-with-its-own-flag-and-compare-values.md]] — Vite strips comments, so prove it with an identifier).

## Related

- [[coalesced-sync-pass-starves-a-second-queue]] — the one-shot `fired` flag: a silent "already done" guard. This session re-found it inside a five-minute fix.
- [[a-removed-hover-target-sends-no-mouseleave.md]] — the sibling: a DOM event the browser decides not to send.
- [[negative-control-before-trusting-a-probe.md]] — an invisible probe is indistinguishable from a passing one; hence `data-san-loaded`.
- [[catch-a-frozen-video-picture-by-counting-drawn-frames]]: how AutoScroller tested that its skips never froze the picture.
- [[a-disabled-extension-can-still-run-as-a-second-installed-copy]]: before debugging "it does nothing", check which copy is running; a `data-` marker named by the extension's id answers that and this lesson's "did it load" at once.
- [[a-content-script-that-guesses-names-from-capitals-freezes-the-tab.md]] and [[mv3-service-worker-fetch-bridge.md]] — the Chrome-extension family: isolated worlds, frames, and what a content script can and cannot see.
