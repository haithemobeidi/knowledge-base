---
stack: [typescript, vite, windows, macos]
kind: gotcha
last_verified: 2026-12-20
---

# On a case-insensitive disk, a new `toast.ts` beside `Toast.tsx` hijacks `import … from './Toast'`

**One-liner:** resolvers try extensions in order (`.ts` before `.tsx` in Vite and TypeScript), and Windows and default macOS disks ignore case, so a new lower-case sibling with the earlier extension silently becomes what every existing extensionless import of the capitalised file resolves to.

Caught before it shipped on Playmoir's desktop (2026-12-02): a plan named `components/toast.ts` (the call side of the toast) beside the existing `components/Toast.tsx` (its host component), imported everywhere as `@/components/Toast`. On Windows, `Toast` + `.ts` matches `toast.ts`, so `ToastProvider` would have vanished from the import; Linux CI would have resolved it the other way, so the bug would not even reproduce everywhere. TypeScript's `forceConsistentCasingInFileNames` catches some of these, not the resolution order.

**Fix:** never create a file whose name differs from a sibling's only by case or extension. Name it for what it exports (`showToast.ts`, `confirm.ts`).

**Same trap in build output (Dec 2026):** a build that wrote `Covie-Web-Chat-Review-2026-11.html` next to its source `covie-web-chat-review-2026-11.html` overwrote the source on Windows; default macOS disks behave the same. Give generated files a distinct stem (`-built`), not a different capitalization.

**It outlives the rename in a running Vite (2026-12-15).** `entryCaptures.ts` was written beside `EntryCaptures.tsx`, `tsc` said so at once (TS1261, "differs only in casing"), and the new file was renamed within a minute. The dev page still came up blank: a 404 for `entryCaptures.ts`, a name nothing in the source used any more. Vite had resolved `./EntryCaptures` to the new file while it existed and kept that answer in its transform of every file that imports it. Nothing shows in the page's console unless you listen from before the load; the Network and Log domains over CDP name the file. **Fix:** re-save each IMPORTER (here one component that had not been touched at all), not the renamed file. A dev-server restart does it too.

*Seen again 2026-12-19, same project: a new `splash.ts` (shared timings) written beside a new `Splash.tsx` in the same sitting. Caught by reading the folder listing before the first run, and renamed `splashTiming.ts`. A helper module beside a component should never share its base name in another case; the habit of naming the non-component half after the component is what produces the pair.*
