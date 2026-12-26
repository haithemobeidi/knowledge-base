---
stack: [android, compose, foldables, tablets]
kind: platform-change
last_verified: 2026-12-25
---

# From Android 16, a phone-only layout can't stay phone-shaped on a tablet or an opened foldable; plan wide layouts before you target API 37

**One-liner:** for apps targeting API 36, Android ignores `screenOrientation`, `resizeableActivity`, `minAspectRatio` and `maxAspectRatio` on any display at least 600 dp across (tablets, the inner screen of a book-style foldable, desktop windows). An opt-out property still works at 36 and disappears at 37. An app with no wide layout therefore gets its phone layout stretched across the big screen, and letterboxing is a temporary escape, not a plan.

*Found while mocking Playmoir's redesign for the Pixel 10 Pro Fold (2026-12-01): the app targets 36, has no width-aware layout anywhere, and the founder's rule became "always target the latest". Verified on Android's own pages, quotes below.*

## What changes, exactly

- **Ignored on large screens** (blog, Jan 2025): "The following manifest attributes and APIs will be ignored for apps targeting Android 16 (SDK 36) on large screens": `screenOrientation`, `setRequestedOrientation()`, `resizeableActivity` (all values), `minAspectRatio`, `maxAspectRatio`. The guide adds `getRequestedOrientation()`.
- **Where:** "the smaller dimension of the display is greater than or equal to 600dp". **Not** on phones: "these changes won't apply for screens that are smaller than sw600dp (e.g. most phones, flippables, outer displays on large screen foldables)". A Fold's closed cover screen keeps the phone behaviour; opened, it does not.
- **Exempt:** "Games will be excluded from these changes, based on the android:appCategory flag." A game *companion* or tracker is not a game.
- **The opt-out:** `<property android:name="android.window.PROPERTY_COMPAT_ALLOW_RESTRICTED_RESIZABILITY" android:value="true" />` on an `<activity>` or the `<application>`. The guide: "The Android framework will eliminate the opt-out capability in API level 37."
- **The clock:** "Google Play will require apps to target API level 36 as of August 2026" (guide); the blog adds "targeting API 37 will be required in August 2027".

Sources: [Android Developers Blog, "Orientation and resizability changes in Android 16"](https://android-developers.googleblog.com/2025/01/orientation-and-resizability-changes-in-android-16.html) and [App orientation, aspect ratio, and resizability](https://developer.android.com/develop/adaptive-apps/guides/app-orientation-aspect-ratio-resizability).

## What to do instead

1. **Lay out by window width, never by device.** Compose's `currentWindowAdaptiveInfo()` gives the window size class (compact under 600 dp, medium 600 to 840, expanded above). Square foldables, wide foldables, tablets in either orientation and desktop windows then all come out of the same rules, including devices nobody on the team owns.
2. **Use the width rather than stretching the phone screen.** A navigation rail replaces the bottom bar; grids flow with fixed item widths (`GridCells.Adaptive`) so more items fit instead of each one growing; list and detail sit side by side; bottom sheets cap their width and full-screen editors become dialogs (Material's large-screen behaviour). If the app also has a desktop version, its layouts are usually the right starting point for the wide case.
3. **Test the widths you don't own** on the emulator's foldable and tablet profiles, and resize the window, rather than trusting the one foldable on the desk.
4. **Bump the target deliberately:** read the new level's behaviour-change page, then test closed and opened. Don't flip `targetSdk` on its own as a one-line change.

## Two traps on a real foldable (Pixel 10 Pro Fold, 2026-12-25)

- **Split screen draws a handle over your page and does not always report it.** Each app in a split gets a small drag handle at the top of its window. The window has no status bar, so `WindowInsets.statusBars` is about 0, and `captionBar` was not reported either: content that starts at the inset sat under the handle, reported as "can't see it, because of the line on Android". Take the larger of the two insets, and when it is near zero (under 16 dp) start at a floor instead; 44 dp cleared it. Put that in one helper that every page uses.
- **`adb shell cmd device_state state 2` makes a closed Fold act opened, and turns off the cover screen its owner is looking at.** It holds until `cmd device_state state reset` or a real fold. It is good for seeing the opened layout without touching the phone, but only while nobody is using it. Reset it in the same short command: at the end of a long script it stays forced for as long as the script takes, or for good if the script stops. A real fold can also cancel it mid-run, which restarts the screen under your taps.
