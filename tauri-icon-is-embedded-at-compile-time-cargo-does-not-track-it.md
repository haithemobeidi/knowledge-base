---
stack: [tauri, rust, cargo, windows, icons]
kind: gotcha
last_verified: 2026-11-19
---

# Tauri 2: regenerated icon files are embedded at compile time, and cargo does not track them, so the dev run keeps the old icon

**One-liner:** `tauri icon` rewrites the icon files, but they are embedded at compile time (`generate_context!` and the build script's Windows resource) and cargo does not track them as inputs. The dev watcher restarts the OLD executable, still wearing the old icon. Touch `build.rs` and the file that holds `generate_context!` to force a re-embed, then verify by extracting the icon from the built exe, not by eye.

*Playmoir desktop (track `desktop`), 2026-11-19. The mechanism is stated in the entry; whether Windows' icon cache can also mislead was named as a risk, not measured.*

## What happened

New icon files were generated and the dev build was restarted, but the running app and its exe still showed the old icon. The files on disk were right; the binary had not been rebuilt with them.

## The mechanism

- `generate_context!` reads the icons into the binary at compile time, and the build script embeds the Windows icon resource.
- Cargo rebuilds only when something it tracks changes. Icon files are not declared as inputs, so changing them alone does not invalidate the build.
- The dev watcher sees no source change and restarts the previous exe.

## The fix

1. Touch `build.rs` and the source file containing `generate_context!` (a timestamp change is enough) so cargo rebuilds both.
2. Verify against the **built program**: extract the icon from the exe, for example with PowerShell's `ExtractAssociatedIcon`, and look at that.
3. Do not trust a glance at Explorer or the taskbar alone: Windows' icon cache can also show the old icon after the exe is correct.

## Related

- [tauri-hidden-window-reveal-needs-show-and-a-grant.md](./tauri-hidden-window-reveal-needs-show-and-a-grant.md): another case where the Tauri shell behaves differently from what the files suggest.
- [verify-the-artifact-your-user-receives.md](./verify-the-artifact-your-user-receives.md)
