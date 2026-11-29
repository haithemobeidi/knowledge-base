---
stack: [linux, python, handheld, timers, suspend]
kind: gotcha
last_verified: 2026-11-14
---

# On a device that sleeps, `time.monotonic()` stops: time "is this stale?" checks on CLOCK_BOOTTIME

**One-liner:** on Linux, Python's `time.monotonic()` reads CLOCK_MONOTONIC, which does not advance while the machine is suspended. After a night asleep, a sync that ran yesterday reads as seconds old, so a "refresh if older than 2 minutes" check never fires on wake. `time.clock_gettime(time.CLOCK_BOOTTIME)` counts the time asleep. Use it for anything that asks "how long ago, in the user's time?".

*Playmoir's Decky plugin (Steam Deck), 2026-11-14, found while designing the throttle for its "pull when a screen opens" sync. The behaviour of the two clocks is Linux's documented one (`clock_gettime(2)`).*

## Why it bites handhelds and laptops

Handhelds and laptops spend most of their life suspended, not off. A process started at boot keeps running across every sleep, so any interval measured on CLOCK_MONOTONIC silently leaves out the hours asleep:

- "Pull at most every 2 minutes": after waking, the last pull looks recent, so the first open of the screen does nothing.
- "Retry in 5 minutes": the timer counts only awake time, so it can run hours or days late in wall-clock terms.
- "Check for updates every 6 hours": on a device awake an hour a day, that is roughly every six days.

## The fix

```python
import time

def _now_boot() -> float:
    """Seconds since boot, counting time asleep (Linux)."""
    try:
        return time.clock_gettime(time.CLOCK_BOOTTIME)
    except (AttributeError, OSError):
        return time.monotonic()  # not Linux (tests on Windows/macOS): no suspend there to count
```

Pick the clock by the question:

- **"How long has it been, as the user lived it?"** (throttles, staleness, backoff): CLOCK_BOOTTIME. It never jumps when the user or NTP changes the wall clock.
- **"How long did this game session run?"**: CLOCK_MONOTONIC can be the honest answer, since a session suspended mid-game was not being played. Decide it on purpose.
- **"Is it past 6 pm?"** or a check that must survive a reboot: wall-clock time (`time.time()`), stored.

`asyncio.sleep` and most event-loop timers run on the monotonic clock too, so a long sleep in a loop drifts the same way. For long intervals, store a deadline on the right clock and re-check it on wake (or when a screen opens) rather than trusting one long sleep.

## Related

- [hidden-tab-timers-slow-to-one-a-minute.md](./hidden-tab-timers-slow-to-one-a-minute.md): the browser's version of timers that do not run when you think.
