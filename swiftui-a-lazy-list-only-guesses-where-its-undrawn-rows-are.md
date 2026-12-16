---
stack: [swiftui, ios, swift, scrolling, xcuitest]
kind: gotcha
last_verified: 2026-12-16
---

# A SwiftUI lazy list only guesses where its undrawn rows are: never place, scroll or measure by that guess

**One-liner:** `LazyVStack` knows the real size of the rows it is drawing and guesses the rest, correcting as it draws. Anything built on the guess goes wrong in a way that passes a casual look: a scroll view that stops part-way down, a `scrollTo` that lands off screen, a scroll thumb that skips. Go by measured things only: which rows are on screen, a row's own frame in the list's coordinate space, and the scroll's offset from rest.

*Playmoir iOS (iOS 27.3, Xcode 27, iPhone 15), 2026-12-15: five separate bugs on two screens, each reproduced by a UI test on the device before it was fixed and asserted by one after.*

## The five ways it showed up

1. **A false bottom.** A `LazyVStack` around several `LazyVGrid`s guessed the height of grids it had not built, and the scroll view stopped at the guess: a finger, and XCUITest swipes, reached 68 of 414 items; only dragging the scroll indicator went further. **Fix:** a plain `VStack` around the lazy grids. The grids stay lazy, so nothing is lost.
2. **`ScrollViewReader.scrollTo` lands wrong** for a row whose neighbours are changing height in the same animation (an accordion row opening while another folds). It also resolves only the stack's own rows: an id on a view *inside* a row is treated as the row.
3. **A thumb placed from `contentSize` skips.** `offset / (contentSize - containerSize)` jumps whenever the list corrects its guess during a fast scroll. **Fix:** place it by which row is topmost on screen, out of the count of rows (`onScrollTargetVisibilityChange`), and animate between rows.
4. **Folding a row that is far off screen gives nothing back.** Predicting "the rows below move up by the folded row's height" is right while the list still holds that row and wrong once it has let it go: then nothing shifts. Track which rows are alive with `onAppear` / `onDisappear` and subtract only for a live one, then check the result once the animation ends and close any distance left.
5. **A scroll position re-applied one bar too high.** After `ScrollPosition.scrollTo(y:)`, a later change to the list's height re-applied that target without the navigation bar's inset: every fold left the list 113 pt (one bar) higher. **Fix:** once the scroll has landed, make the list forget it: `position = ScrollPosition()`. With nothing remembered, a height change moves nothing. (The first cure, an explicit `scrollTo(y:)` of where the list already was inside the fold's animation, kept the resting place right and threw the whole list 226 pt up for one refresh and back: see the next section.)

## Scrolling by measured distance

```swift
// Not observed: only a tap reads them, so a scroll redraws nothing.
@ObservationIgnored var offsetY: CGFloat = 0          // from rest
@ObservationIgnored var rows: [String: CGRect] = [:]  // in the list's own space
@ObservationIgnored var live: Set<String> = []

ScrollView { LazyVStack { ... row
        .onGeometryChange(for: CGRect.self) { $0.frame(in: .named("list")) } action: { tracker.rows[id] = $0 }
        .onAppear { tracker.live.insert(id) }.onDisappear { tracker.live.remove(id) }
    }.coordinateSpace(.named("list")) }
.scrollPosition($position)
.onScrollGeometryChange(for: CGFloat.self) { $0.contentOffset.y + $0.contentInsets.top } action: { _, y in tracker.offsetY = y }

// Bring a row to `gap` points under the bar:
position.scrollTo(y: row.minY - givenBackByALiveRowFoldingAbove - gap)
```

Three details that each cost a wrong fix:

- `ScrollPosition.scrollTo(y:)` is measured **from the list's resting place** (0 at the top), not in raw `contentOffset`, which starts at minus the bar. Store `contentOffset.y + contentInsets.top`.
- A row's place in the list's named space, less that offset, is how far under the bar it sits. No global frames needed, which avoids the next trap.
- **A `ScrollView`'s global frame was seen starting both at the screen's top and at the bar's end**, so `frame.minY + safeAreaInsets.top` counted the bar twice some of the time. If you need "where the bar ends", take the larger of the two.

And one rule: **one `ScrollPosition` drives every programmatic scroll of a scroll view.** Mixed with a `ScrollViewReader` on the same view, the reader's `scrollTo` calls were ignored after the position had been used.

## `scrollTo(y:)` itself lands wrong first, every call

*Recorded on the same app the next day (2026-12-16), after the user kept seeing cards "pop up and back" on a fold and the page "flash" on an open, while slow-motion screenshots looked clean.*

Logging the offset on every `onScrollGeometryChange` showed that **every `ScrollPosition.scrollTo(y:)` first puts the list one top content inset (the bar, 113 pt) past the target and corrects it a few milliseconds later**, animated or not. Walking a list there in small un-animated steps produced the pair on every step (`113, 0, 255, 142, 369, 256 ...`). In the same `withAnimation` as a row changing height it was far worse: the offset read target + about one screen for ~20 ms, snapped back to the start, and only then animated. Separating the scroll from the height change into different transactions shrank it to one inset for ~5 ms; nothing got it to zero. A row growing with **no** scroll was perfectly clean.

**Fix for an animated scroll to a measured offset:** do not use `scrollTo(y:)`. Find the `UIScrollView` (a `UIViewRepresentable` in the content's background walks up its superviews in `didMoveToWindow`) and write `contentOffset.y` each frame from a `CADisplayLink`, along the same curve as the SwiftUI animation (`UnitCurve.bezier(...).value(at:)`). That is what a finger does, so the lazy stack keeps up and nothing is guessed. Three details:

- Start the clock at the **first tick**, not at the tap: the frames spent building the opening row were otherwise skipped, and the first drawn frame had covered two thirds of the distance.
- Read the list's end each frame (`contentSize` is growing) and clamp to it; stop the moment `isTracking` is true.
- Keep `ScrollPosition` for plain jumps (a month, the top), where a one-frame wrong place cannot be seen, and as the fallback when no scroll view is found.

After the change the recorded offset only ever rises through an open and does not change at all through a fold.

**How it was found, which is the part to reuse:** a one-refresh jump does not stretch when you slow your own animations, so frame-by-frame screenshots at one-tenth speed never show it. Log the scroll offset on every change with a timestamp to a file in the app's container (debug builds, behind a launch argument), pull it with `xcrun devicectl device copy from --domain-type appDataContainer`, and read the numbers: a value that goes the wrong way and comes back is the bug. Put the candidate fixes behind a second launch argument and one build compares them all in one run.

## Tests that would have caught each one first

A test that an element *exists* passes through all five. Assert where things are:

- **Swipe to the end and count** the items seen against the known total (catches 1).
- **After anything moves by itself, assert where it rests**, in points from the bar, near the top of the list and far down it, with the previously open row near, far above and below (catches 2, 4).
- **After a fold, assert the row is where its top was** (catches 5).
- **None of these catch a one-refresh jump:** every resting place was right while the list flashed. Only the offset log does.

## Related

- [swiftui-layout-and-animation-traps.md](./swiftui-layout-and-animation-traps.md): fill images that size their parent, safe-area origins.
- [xcode-27-cli-device-and-test-setup.md](./xcode-27-cli-device-and-test-setup.md): running these walks on a real device.
