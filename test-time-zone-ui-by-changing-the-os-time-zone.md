---
stack: [testing, web, chrome, windows, time-zones]
kind: technique
last_verified: 2026-12-07
---

# Test time-zone-dependent web UI by changing the OS time zone; Chrome picks it up on the next page load

**One-liner:** to see what a user in another time zone sees, change the operating system's time zone; Chrome on Windows applies it on the next page load with no restart. Confirm with `Intl.DateTimeFormat().resolvedOptions().timeZone`, record a baseline in the home zone first, and set the zone back afterwards; anything else on the machine that runs on local time (scheduled jobs, clocks in logs) shifts too.

Used Dec 7, 2026 on a support ticket where a remote user in London could not book an amenity past 7 PM her time: reading the same booking form in Eastern and then London time proved the open-hours list follows the device clock.

## Steps

1. Record the baseline: the page's times and `Intl.DateTimeFormat().resolvedOptions().timeZone` in the browser console.
2. Change the OS time zone (Windows: Settings > Time & language > Date & time, turn off automatic time zone, pick the zone).
3. Reload the page and read the console value again; it should show the new zone.
4. Repeat the action and compare against the baseline.
5. Set the time zone back, and re-check the console value.
