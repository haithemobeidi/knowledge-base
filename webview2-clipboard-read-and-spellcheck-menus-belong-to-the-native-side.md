---
stack: [tauri, webview2, windows, rust]
kind: gotcha
last_verified: 2026-12-11
---

# WebView2: reading the clipboard and spellcheck in a custom menu both belong to the native side

**One-liner:** in a Tauri app on Windows, `navigator.clipboard.readText()` raises a browser permission prompt ("localhost wants to see text and images copied to the clipboard"); read it through `tauri-plugin-clipboard-manager` instead. And a custom HTML right-click menu cannot show WebView2's own spelling suggestions: owning the menu means owning spellcheck.

*Playmoir desktop 2.0, 2026-12-09 and 12-10: the paste-a-key field and the composer's right-click menu. The clipboard swap was tester-proven (no permission target appeared over CDP afterwards); the spellcheck finding is in Playmoir's `docs/notes/webview2-custom-context-menu-2026-12-09.md`.*

## Reading the clipboard
Call the plugin's command directly: `invoke('plugin:clipboard-manager|read_text')` with the capability `clipboard-manager:allow-read-text`; no JS package is needed. Check the plugin's own floor before adding it: `cargo info tauri-plugin-clipboard-manager@<ver>`. Versions 2.4 and 2.5 require tauri 2.12, which would have dragged a Tauri upgrade into a one-line fix, so Playmoir pinned `~2.3` (it asks `^2.10`). See `resolve-versions-from-the-registry-not-a-search-index.md`.

## Spellcheck in a custom context menu
`ContextMenuRequested` hands the spellcheck items over with blank labels (WebView2Feedback #2340). Microsoft's fix exists only as a spec (`ICoreWebView2ContextMenuTarget2`), not in a shipped runtime. So either keep the native menu where the user is spelling, or turn the field's `spellcheck` off and run a local engine (`harper-core` in Rust) behind your own menu. A middle path that worked: open the custom menu only when text is selected, and let Windows' menu, spelling and all, handle a plain right-click.
