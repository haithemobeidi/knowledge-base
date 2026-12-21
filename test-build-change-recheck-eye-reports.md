---
stack: [process, android, compose, testing, ledger, debugging]
kind: process
last_verified: 2026-12-20
---

# When the test build changes, re-check every open item that was reported by eye under the old build before carrying it forward

**One-liner:** a perception report ("the animation is jagged", "it lags", "it flashes") is a report about a build, not about the code; when the build under test changes in a way that touches rendering (debug → release/R8, a profiler on or off, a cache or decode change), every open eye-reported item gets one deliberate re-look before the next wrap carries it, or the ledger fills with items whose symptom is already gone and a session gets planned around a fix for nothing.

## Symptom

- An animation was reported as "a cut, not a flight" under the debug build and logged with a hypothesis (fixed tempo, too little travel) and a planned fix. Two sessions later the test build switched to release code because a *different* surface measured laggy on debug and smooth on release. Three wraps carried the animation item forward verbatim. When the fix finally came up, the user opened the surface and said "it works, how'd that not get recorded?" Nothing had been built; the debug build's overhead was the symptom.
- The tell: the item's text describes a *feel* and names a build state ("the Fold runs the debug build") in the same session's handoff line.

## Cause

The ledger's discipline is "an item stays open until someone dispositions it", which is right for facts. Perception items are facts *about a build*. The wrap protocol has no step that asks "did the thing this item was seen on change?", so a build switch, which is itself logged as a win, silently invalidates a class of open items without anyone re-reading them.

## Fix

1. When a wrap records a test-build change (debug → release, a perf build becoming the test build, a decode/cache change on the surface under test, a profiler removed), **list the open items that were reported by eye** (feel, lag, jank, flash, jag, shimmer) and re-check each with one deliberate look on the new build before the next wrap. Close the ones that are gone as "not reproducible on <build>, nothing built", with the hypothesis marked unproven, not confirmed.
2. When minting an eye-reported item, **name the build it was seen on** in the line ("seen on the debug build"), so the re-check can be found by grep later.
3. A closed-as-not-reproducible item names the surface AND the build in its closing line, so a recurrence is a fresh line with both, not a reopen with neither.

## Android: the build to measure on (2026-09-20)

Compose on a debuggable build is not the app's real speed. Measured with `dumpsys gfxinfo` over twelve swipes on a Pixel Fold: the Memoir list had 42–54% of frames over 16 ms on debug and 14% on release code; the library wall 19% vs 3%. Two code changes made on debug measurements "changed nothing", because the debug build was the cost. The fix was a `perf` build type: release code under the debug key, so it installs in place over the debug build.

```kotlin
create("perf") {
    initWith(getByName("release"))
    signingConfig = signingConfigs.getByName("debug")
    matchingFallbacks += "release"
}
```

Costs: logs stripped by the release rules, minified crash traces (the mapping is under `build/outputs/mapping/perf/`), and about 2 minutes per install. A "grey until it loads" report that remained on perf was a different question entirely, network and cache-window (`LazyLayoutCacheWindow` ahead/behind, a bigger image memory cache), not frame time.

## Finding what an eye-only bug depends on: one held change at a time (2026-12-20)

Some bugs exist only on the owner's screen: here one screen of a desktop app looked dim on an HDR monitor, and no screenshot, page capture or desktop capture showed it ([webview2-react-render-traps.md](./webview2-react-render-traps.md), Trap 15). The only instrument was the owner's eyes, and the first way of using them failed three times over.

**What failed: a timed sequence.** A script switched off one piece of the screen every few seconds, with a numbered label, and the owner was to say which number made it bright.

- They were not watching when it ran.
- When they were, they saw "it got bright for a second and then dark again" and could not say which step.
- **Two wrong causes were inferred from when the flash happened.** First "the animations" (every step of that run also paused them), then "the screen captures" (every step took one). Each was a common factor of the run, not the cause, and each cost a round trip to rule out.

**What worked: change ONE thing, leave it on, ask, wait.** "The motes are off and nothing else is changed. Is the screen bright or dark?" The owner answers when they look, the state is still there when they do, and a wrong candidate costs one word. Four held changes found it (the fourth: three logo images hidden).

- **Order the candidates by evidence** and start with groups, then split the group that answers.
- **Say plainly each time what is on**, including what was put back. A state left over from the last question poisons the next answer.
- **A toggle must change nothing visible by itself.** Removing a dimming layer makes a screen brighter for the dull reason, so "it got brighter" proves nothing unless the toggle is invisible apart from the bug. Hiding three small logos qualified; removing the page's dark tint would not have.
- **Confirm with the inverse and with the fix.** The cause was then tested the other way round (the same images shown with the suspect property removed) and the fix was tried with no code change before any was written.
- **If the owner is away, park it.** Do not ask again until they are back; write down exactly which looks are owed.

The same reasoning as this article's main rule: an observation made by eye is tied to the exact state it was made in, so hold the state still and name it.

## Related

- `instrument-before-patching.md` — measure before building the fix; this is its calendar-shaped cousin.
- `negative-control-before-trusting-a-probe.md` — the same instinct for probes.
