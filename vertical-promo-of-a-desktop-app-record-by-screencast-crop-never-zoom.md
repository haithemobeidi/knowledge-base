---
stack: [video, ffmpeg, tauri, webview2, cdp, windows, social]
kind: playbook
last_verified: 2026-11-10
---

# A vertical promo of a desktop app: record by CDP screencast, crop the real layout instead of zooming, and build the camera moves in ffmpeg

**One-liner:** to make a 9:16 video from a desktop app, (1) record the WebView over the Chrome DevTools Protocol with `Page.startScreencast`, not with desktop capture; (2) never CSS-zoom the UI (it crushes layouts that were not made for it): record the real layout and crop per scene inside the platform's safe area; (3) do camera moves with `zoompan` after cropping to the area both boxes cover. Beats can be found without librosa.

*Playmoir social track, 2026-11-03 to 2026-11-10 (Tauri 2 / WebView2 on Windows 11, ffmpeg). Recorder: `docs/marketing/social-agent/tools/video/record-desktop.mjs` in the Playmoir repo.*

## 1. Record the app's own pixels

Desktop duplication (`ddagrab` / `gdigrab` of the screen) picked up a browser extension's overlay and, during a View Transition, the desktop behind the window (the agent's own terminal). `gdigrab` of the window alone came out black. WebView2 also ignores the `Emulation.setDeviceMetricsOverride` device-pixel-ratio for capture.

`Page.startScreencast` returns frames that are only the app's pixels. Frames arrive at irregular times, so place each by its `metadata.timestamp` into a constant-fps file. Screencast frames ignore device-scale overrides too, so size the window, not the DPR.

## 2. Never CSS-zoom: crop the real layout inside the safe area

Zooming the UI to fill a vertical frame crushed a two-column layout (the founder: "it's not made to be zoomed in like this"). The fix: record the real layout at its real size, then pick **per-scene crop boxes from sample frames**. Fit them to roughly x 65 to 950 (of a 1080-wide frame) so no text sits under TikTok's button column, and keep text below the caption band. Those numbers are what worked here; check the platform's current safe-area guide.

## 3. Camera moves, header and beats in ffmpeg

- `zoompan` shows `iw/z` by `ih/z` of its input. For a glide from box A to box B, **crop the area both boxes cover first** (a glide moves outside the first box), pad it to the output's aspect, then upscale 2x. Otherwise the move clamps or stretches.
- Keep alpha through `zoompan` (`yuva420p`, pad colour `black@0`) so areas outside the window can be a **blurred, dimmed copy of the take** instead of a flat band.
- Frosted header: split the stream, crop the header strip, `gblur`, overlay it back, and let the HTML caption layer paint the tint and hairline.
- Beats without librosa: numpy spectral flux, autocorrelation for the period, then a fine period/phase grid search (it found 153, 150 and 156 BPM on three tracks). Put each crossfade midpoint and each zoom landing on a beat.
- ffmpeg's `drawtext` crashed on this Windows build (no fontconfig): draw text in the HTML layer instead ([film-an-animated-html-page-into-video.md](./film-an-animated-html-page-into-video.md)).

## 4. Link previews

Previews are cached per exact URL: add `?v=n` to refresh one. Discord and Signal only preview links typed with `https://`.

## Related

- [film-an-animated-html-page-into-video.md](./film-an-animated-html-page-into-video.md): the HTML caption layer and per-frame screenshot approach.
- [screen-recordings-lie-about-luminance.md](./screen-recordings-lie-about-luminance.md): a different capture trap on the same stack.
- [cut-a-screen-recording-to-its-active-parts.md](./cut-a-screen-recording-to-its-active-parts.md)
