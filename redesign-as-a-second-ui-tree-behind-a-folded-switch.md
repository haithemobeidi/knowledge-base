---
stack: [react, vite, tauri, knip, monorepo]
kind: technique
last_verified: 2026-12-02
---

# Port a redesign as a second UI tree behind a build-folded switch, not a long-lived branch

**One-liner:** when several sessions share one checkout and the old app must keep shipping, build the redesign on `main` as a second UI tree behind a switch that the build folds to `false` (so release bundles drop it), share logic by extracting it rather than copying it, and keep a removal manifest plus a boundary script so the eventual cut-over is a set of deletions that tooling can check.

## Where it was proven

Playmoir's desktop 2.0 port (2026-12-02, plan `docs/notes/desktop-2.0-port-plan-2026-12-01.md`). Five tracks work in one checkout on `main`, so a redesign branch would have drifted from every other session's work within days.

## The pieces

1. **The switch.** `REDESIGN_AVAILABLE = import.meta.env.DEV || import.meta.env.VITE_REDESIGN === 'true'`; the choice itself in localStorage (per device). The entry reads it once and lazy-imports the new shell when on; flipping it reloads, so the two trees' stylesheets never share a page load. A failed chunk falls back to the old app.
2. **Proof the release drops it.** The new shell carries a sentinel string used at runtime (so it survives minification); the release script pins `VITE_REDESIGN` empty and aborts if any built `dist/assets/*.js` contains the sentinel, read from the source file so the two never disagree. Proven with three local builds: unset and empty carried no redesign chunk or CSS, `true` carried it. Without the positive control, a check that greps for a string can be blind.
3. **Extract, never copy.** Each surface's port opens with one commit that moves logic out of the old screen into a shared module (the old screen now calls it) with **no visible change**, checked before any new UI lands. Byte-identical moves can be diffed against the old file to prove it.
4. **A removal manifest** (`REMOVAL.md`): per surface, the old paths deleted at the cut-over, each marked "borrowed until sub-phase N" if the new tree may still use it. Paths must exist.
5. **A boundary script in the check** reads the manifest and fails when a new-tree file imports a listed path that is not borrowed, or a listed path has vanished. Make it fail on purpose once per rule before trusting it.
6. **Dead-code tooling ignores folders you told it to** (knip ignored `components/ui/**`), so list those explicitly in the manifest rather than trusting the tool to flag them at the cut-over.
7. **Names.** Every class and custom property in the new tree is prefixed (`rd-`, `--rd-`), and its global rules are scoped under an attribute on `<html>`, so the old CSS (always loaded) and the new never fight. The new tree reuses the old file names, so the cut-over move is mechanical; tell the file-cap twin check that this repeat is by design.

## What NOT to do

- Don't export helpers from the lazily imported shell component: the entry re-runs on every edit in dev (`tauri-multiwindow-dev-hmr-stranding.md`).
- Don't restyle shared primitives for the new look: anything the old tree also renders leaks the redesign into the shipping app. New look, new components.
