---
stack: [android, compose, performance]
kind: gotcha
last_verified: 2026-12-25
---

# On Android a tiny endless animation costs a third of a core: the price is the frame, not what is in it

**One-liner:** a few faint drifting lights kept a third of a processor core busy for as long as the page stood open, however they were drawn. Scroll-jank numbers did not show it. Let ambient motion run for a while when the page opens, then stop it completely.

*Playmoir Android, 2026-12-25, a Pixel 10 Pro Fold, a release-like build (R8, not debuggable). Eight radial-gradient dots of 3 to 5 dp behind Home, stepped about 30 times a second.*

## What was measured

Processor time of the app over 8 idle seconds, nobody touching the screen:

| Build | One core, idle |
|---|---|
| No motes | 0.0% |
| All drawn in one `drawBehind` | 36% |
| Each on its own `graphicsLayer`, only translation and alpha changing | 37% |
| One layer each, and the nav bar's backdrop blur removed | 34% |
| Drift for 20 s, then stop; measured after they rest | 0.5% |

Most of it was the RenderThread. The two usual suspects, redrawing the page around the moving thing and a backdrop blur that has to run again, were both wrong here: any change on screen makes a new frame, and thirty frames a second cost about this much on this phone whatever changes in them.

## Why the usual check misses it

`dumpsys gfxinfo` while scrolling was as good with the motes as without (1.7% janky frames against 2.3%). Jank asks whether frames are late. A cheap frame that never needed to exist is on time every time. Ask the other question, with the screen untouched:

```bash
p=$(adb shell pidof <package>)
adb shell "cut -d' ' -f14,15 /proc/$p/stat; sleep 8; cut -d' ' -f14,15 /proc/$p/stat"
# (user + system ticks after - before) / 8 = percent of one core, at 100 ticks a second
```

## What to do

- **End it.** Run on arrival (`repeatOnLifecycle(RESUMED)`), fade out, and leave the loop, so no frame is asked for at rest. Setting alpha to 0 while the clock keeps running saves nothing.
- Stop it on Battery Saver (`PowerManager.isPowerSaveMode` and its broadcast) and when the animator duration scale is 0.
- Stepping at 30 instead of the display's 120 is worth doing for slow motion, but it only lowers the price.
- The same goes for an endless shimmer, a breathing glow or a pulsing dot. Measure the page at rest.

## Related

- [[film-it-adb-screenrecord]]: seeing motion on the device.
- [[instrument-before-patching]]: the second fix here was a guess and changed nothing; removing one suspect at a time found the answer.
