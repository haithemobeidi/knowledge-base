---
stack: [tauri, rust, windows]
kind: technique
last_verified: 2026-12-24
---

# A tray menu can show live rows with the native menu; a web-view popup costs half a second a press

**One-liner:** on Windows, put status and recent items in the system's own tray menu and rebuild it when the data changes, but never while it is open: replacing an open menu destroys it under the pointer.

Found building Playmoir's tray (Tauri 2.10.3, muda 0.17.2, tray-icon 0.21.3, Windows 11), checked on the running app.

## Native or a web view

A custom popup drawn in a web view took 468 to 663 ms from press to shown when made on demand; the alternative is a hidden window held in memory all day. The native menu opens at once and can hold plain rows: what needs attention, an action, the last few items. Choose the web view only when the design needs something a menu row cannot draw.

## Traps

- **Replacing the menu while it is open** drops the old one, and it vanishes under the pointer. Before replacing, on the main thread, call `GetGUIThreadInfo` and look for `GUI_INMENUMODE`. If it is set, refuse, tell the sender, and have the sender retry.
- **`&` in a label** marks an access key: write it as `&&`, or a game called "A & B" loses its ampersand.
- **Width follows the longest row.** Cut long names (30 characters here) and leave out a shortcut column nobody needs: 384 px became 268.
- **Send updates through one ordered queue**, so an older set of rows cannot land after a newer one.

## Testing it without a mouse

Post the tray icon's window its own right-button message to open the menu, read the rows from the popup with `MN_GETHMENU`, and send the chosen row's `WM_COMMAND`. This proves the rows, the actions and the open-menu refusal with nobody at the keyboard. How it looks is still for a person.
