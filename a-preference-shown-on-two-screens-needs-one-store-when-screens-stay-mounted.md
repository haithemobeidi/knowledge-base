---
stack: [react, state, desktop, web]
kind: gotcha
last_verified: 2026-12-22
---

# A preference shown on two screens needs one store when screens stay mounted

**One-liner:** In an app whose screens never unmount, a value read from storage in a `useState` initialiser is read once per launch, so a second surface that writes it leaves the first showing the old value. Keep it in a module store read through `useSyncExternalStore`, and make every writer notify.

*Found on Playmoir (desktop, React 19, 2026-12-22): a first-run page asked "send diagnostics?" and wrote the answer; Settings, loaded behind it since launch, went on showing both switches where they had been. The stored values were right. A tester walking "answer, then open Settings" caught it; a probe that read storage had passed.*

## The mechanism

The two privacy switches lived in a hook with `useState(readFromStorage)` and an effect that asked the backend once on mount. Each surface that used the hook got its own copy. That is harmless when a screen mounts as you arrive at it. Here every screen is mounted at launch and only hidden, so Settings read both values before the first run had asked anything, and nothing ever told it they had changed.

The same shape a second time, same day: a one-time hint read its "seen" flag in a `useState` initialiser. Settings gained "Show the hints again", which cleared the flag, and the hint on the always-mounted Library never came back until a restart.

## The fix

One store for the window, outside React:

```ts
let onDisk: boolean | null = null;          // null until the one read returns
const listeners = new Set<() => void>();
const subscribe = (l: () => void) => (listeners.add(l), () => listeners.delete(l));
const tell = () => listeners.forEach((l) => l());

export function usePref() {
  const value = useSyncExternalStore(subscribe, () => onDisk ?? DEFAULT);
  useEffect(() => { void readOnce(); }, []);
  return value;
}
export async function setPref(next: boolean) { /* write, then */ onDisk = next; tell(); }
```

- Snapshots are primitives, so they are stable between renders with no caching.
- A snapshot may read `localStorage` directly; it is cheap and always current, as long as every writer calls `tell()`.
- The backend is read once per window, not once per component, and can be primed at start so no switch flips under the person's eyes when a screen first shows it.
- A write that can fail keeps a last-confirmed value to fall back to, however many writes were in flight.

For a flag a hidden screen reads rarely (the hint), the smaller fix is to read it again each time the screen comes forward, not in the initialiser.

## Finding the others

Grep the always-mounted screens for `useState(() => ` and `useState(has` / `useState(is` / `useState(get` followed by a storage or settings read. Each one is a value that some other surface could change behind its back.

## A note for whoever tests it

A probe that edits storage by hand does not go through the store either, so the screen will not follow it: that is the probe's own artefact, not the bug. Change values through the app's controls, or reload after a hand edit.

## Related

- [derive-dont-track-ui-flags.md](./derive-dont-track-ui-flags.md): duplicated state drifts; this is the cross-screen form of it.
- [cross-boundary-dev-events.md](./cross-boundary-dev-events.md): `useSyncExternalStore` over a module-level buffer, for a different reason.
