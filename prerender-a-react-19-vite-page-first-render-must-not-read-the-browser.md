---
stack: [react-19, vite, ssr, prerender, hydration, seo]
kind: gotcha
last_verified: 2026-11-03
---

# Prerendering a React 19 + Vite page: anything the first render reads from the browser breaks hydration

**One-liner:** to give crawlers and link previews real HTML from a Vite single-page site, prerender it at build time and hydrate it on load. That only works if the first render yields the same tree on the server and in the browser, so **nothing the first render reads from the browser** (`localStorage`, the user agent, `document`, the clock) may be read during render: move each into an effect. Give `useSyncExternalStore` a `getServerSnapshot`, and fail the build if the injection marker is missing.

*Playmoir's landing site, 2026-11-03 (React 19, Vite, `prerenderToNodeStream`). Build shape checked against the site's own scripts; the causes of hydration mismatch are the standard React ones.*

## The build shape

```
vite build
&& vite build --ssr src/entry-server.jsx --outDir dist-ssr
&& node scripts/prerender.mjs
```

- The server entry calls `prerenderToNodeStream` (from `react-dom/static`) on the same `<App />` the client hydrates, and collects the stream's `prelude` into a string.
- The page template carries a **marker comment** (`<!--app-html-->`). The prerender script replaces it with the HTML and writes `dist/index.html`.
- **Fail the build if the marker is missing**, and if the output is implausibly short (the script here throws under 1000 characters). Without these checks, a template change silently ships an empty page.

## What breaks hydration

Any value that differs between build time and the first browser render:

- `localStorage` / `sessionStorage` (absent on the server, set in the browser),
- the user agent or any `navigator` value,
- `document` / `window` access,
- the clock (`Date.now()`, "good morning").

Move each into an effect so the first render matches the server and the real value arrives right after. For state kept outside React, `useSyncExternalStore` needs a **`getServerSnapshot`**, or it throws during the server render.

## One visual extra

If the app window is transparent, make `::view-transition` opaque, or a page transition shows what is behind the window.

## Related

- [crossfade-luminance-gap-and-view-transitions.md](./crossfade-luminance-gap-and-view-transitions.md)
