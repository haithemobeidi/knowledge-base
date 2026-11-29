---
stack: [steamos, decky, python, packaging, updates]
kind: playbook
last_verified: 2026-11-28
---

# Shipping a Decky Loader plugin outside its store: the zip Decky accepts, and the only update path there is

**One-liner:** outside the store a Decky plugin installs through Developer mode's "Install Plugin from URL / ZIP", from a zip with exactly one wrapper folder holding `plugin.json`, and the file must be named exactly `<plugin.json name>.zip`. Decky never offers updates to a sideload. A plugin updates itself by downloading and checking the next zip, then calling `window.DeckyBackend.call('utilities/install_plugin', 'file://…', name, version, sha256, 2)`, which always shows Decky's own confirm dialog. Decky calls the plugin's `_uninstall` on every update, and a bad hash is found only after the old copy is gone, so check the zip yourself first.

*Playmoir's Decky plugin, 2026-11-14 to 11-28: read at source in decky-loader v3.3.1 (`backend/decky_loader/browser.py`, `utilities.py`, `frontend/src/store.tsx`), then run on a real Steam Deck (stock SteamOS, Decky 3.3.1): installed by URL, then updated 0.2.3 → 0.2.4 through the plugin's own card, Cancel and Update both, signed in and data intact.*

## Why not the store

Decky's store rules bar closed-source plugins and plugins with LLM-written code, and list a self-update system as a reason to refuse one. Read the store's wiki and PR template before planning a store release; if either rule applies, plan the sideload from day one.

## The zip

- **One top-level folder, `plugin.json` directly inside it.** The installer accepts only zip entries ending `/plugin.json` with exactly one `/`; files at the zip root, or two `plugin.json`, fail. The folder is extracted as-is under `~/homebrew/plugins/`.
- **Name the file exactly `<plugin.json name>.zip`** (case-sensitive). Both UI buttons take the install name from the file name (`last path segment minus ".zip"`) and decide "already installed?" from it, before reading `plugin.json`. With any other name Decky does not see the old copy: it extracts over it and adds a second plugin-order entry.
- **The version is `package.json`'s `"version"`**, not `plugin.json`'s. Use semver.
- **The Decky CLI's zip has this layout but drops folders it does not know**: anything not in `py_modules/`, `defaults/`, `bin/` or a top-level `*.py` is left out (a `backend/` Python package, for one). A hand-built zip is fine if it follows the two rules above.
- **Python packages ship inside the zip** in `py_modules/`; Decky runs no `pip`.
- **Install through Decky, never by copying over SSH.** Decky extracts as root and leaves the folder root-owned with its contents owned by the user, so a copy made as the user cannot replace files later.

The UI installs check no hash. They live under Decky → gear → General → Developer mode → Developer → "Install Plugin from URL" (Decky's field adds `https://` itself, so a short host is easy to type on a handheld) or "from ZIP File".

## Updates: Decky offers none, so the plugin does it

Decky's update check asks its store for `GET <store>/versions` and offers updates only for plugins whose `name` is a key there. A sideload has no key, so it never sees an update. (The match is on `name` alone: if a store plugin ever takes your name, Decky will offer *its* build as an update to yours. Check the store for the name before shipping.) A "Custom" store URL replaces the default store, it does not add to it.

What works, and what other sideloaded plugins do (Game Glance, Unifideck):

1. The plugin's backend fetches a small manifest you host (version, zip URL, size, SHA-256) and compares versions.
2. It downloads the zip to its own data folder and checks **size and SHA-256 itself**.
3. On the user's press, the frontend calls the loader's install route with a `file://` path to that checked zip:

   ```ts
   await window.DeckyBackend.call('utilities/install_plugin', `file://${zipPath}`, 'MyPlugin', version, sha256, 2);
   ```

   Positional: artifact, name (must equal `plugin.json` `name` exactly), version (display only; the installed version is whatever the zip's `package.json` says), SHA-256, install type (2 = update). It must be the global `window.DeckyBackend`: `@decky/api`'s `call` is scoped to the plugin and cannot reach `utilities/*`, and neither can the plugin's Python.
4. Decky shows its own "Update MyPlugin / Are you sure…?" dialog. Nothing installs until the user presses Update; Cancel leaves everything as it was.

Why a `file://` path rather than the zip's URL: an install with a real version POSTs the install to Decky's store server (`/plugins/<name>/versions/<version>/increment`). From a local file, no store ping appeared in Decky's log.

## Traps in the update

- **The installed version runs the update.** A version without the updater cannot update itself, and a bug in version N's updater can only be fixed by installing N+1 by hand. Ship the updater one release before you need it.
- **`_uninstall` runs on every update, not only on removal.** The installer stops the old copy with `uninstall=True` before unpacking the new one (seen in the device's journal). Decky does not delete the plugin's settings or data folders, so data survives an update, but a plugin that cleans up in `_uninstall` wipes its user at every update. Keep `_uninstall` free of data deletion.
- **A hash mismatch is found after the old copy is removed**, which leaves the user with no plugin. Never hand Decky a zip you have not checked.
- **Most install failures only log.** A missing `plugin.json` or a failed download ends with a `logger.fatal` and no message to the user. Read `~/homebrew/logs/` when an install does nothing.
- **Host the manifest and zip where Python can fetch them.** Decky's installer and the plugin's backend are Python clients, and a Cloudflare-proxied host answers them 403 (see the related article). A DNS-only name pointing straight at the origin works.

## Related

- [decky-plugin-runtime-traps.md](./decky-plugin-runtime-traps.md): the frontend side, including what happens to open screens when the update lands.
- [bot-challenge-blocks-your-auto-updater.md](./bot-challenge-blocks-your-auto-updater.md): why a proxied host 403s the installer.
- [decky-python-trusts-no-certificates-on-fedora.md](./decky-python-trusts-no-certificates-on-fedora.md): the backend's TLS trap on Fedora-based images.
- [verify-the-artifact-your-user-receives.md](./verify-the-artifact-your-user-receives.md): checking the served bytes, not the local build.
