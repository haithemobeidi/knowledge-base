---
stack: [javascript, typescript, react, performance]
kind: gotcha
last_verified: 2026-12-15
---

# `toLocaleDateString` in a list builds a formatter per row: keep one `Intl.DateTimeFormat` per shape

**One-liner:** `date.toLocaleDateString('en-US', {...})` sets up an `Intl.DateTimeFormat` on each call; in a list of a few hundred rows that is the most expensive JavaScript on the page. Make the formatter once at module level and call `.format(date)` per row.

Playmoir's Memoir page (2026-12-15): 261 rows, each asking for a short weekday. CPU profile of opening the page with the processor slowed four times, dev build: 137 ms in that one helper, ahead of every other function of ours. With one shared formatter it left the profile, and the page's second long task went from 247-267 ms to 95-123 ms over three visits.

```ts
const WEEKDAY = new Intl.DateTimeFormat('en-US', { weekday: 'short' });
export const weekday = (d: Date): string => WEEKDAY.format(d);
```

- It hides because each call is fast and the cost sits under a harmless-looking helper name. Profile with the CPU slowed (`Emulation.setCPUThrottlingRate`) and sort by self time.
- It repeats: a page that reads its data again each time it is shown pays again on every visit.
- The same goes for `toLocaleTimeString`, `toLocaleString` on numbers, and `Intl.NumberFormat` or `Intl.Collator` made inside a sort's compare function.
- A formatter made once keeps the locale and time zone it was made with. Fine for a fixed locale; make it again if the user can change either while the app runs.
