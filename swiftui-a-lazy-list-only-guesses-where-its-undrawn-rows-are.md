---
stack: [swiftui, ios, swift, scrolling, xcuitest]
kind: gotcha
last_verified: 2026-12-15
---

# A SwiftUI lazy list only guesses where its undrawn rows are: never place, scroll or measure by that guess

**One-liner:** `LazyVStack` knows the real size of the rows it is drawing and guesses the rest, correcting as it draws. Anything built on the guess goes wrong in a way that passes a casual look: a scroll view that stops part-way down, a `scrollTo` that lands off screen, a scroll thumb that skips. Go by measured things only: which rows are on screen, a row's own frame in the list's coordinate space, and the scroll's offset from rest.

*Playmoir iOS (iOS 27.3, Xcode 27, iPhone 15), 2026-12-15: five separate bugs on two screens, each reproduced by a UI test on the device before it was fixed and asserted by one after.*

## The five ways it showed up

1. **A false bottom.** A `LazyVStack` around several `LazyVGrid`s guessed the height of grids it had not built, and the scroll view stopped at the guess: a finger, and XCUITest swipes, reached 68 of 414 items; only dragging the scroll indicator went further. **Fix:** a plain `VStack` around the lazy grids. The grids stay lazy, so nothing is lost.
2. **`ScrollViewReader.scrollTo` lands wrong** for a row whose neighbours are changing height in the same animation (an accordion row opening while another folds). It also resolves only the stack's own rows: an id on a view *inside* a row is treated as the row.
3. **A thumb placed from `contentSize` skips.** `offset / (contentSize - containerSize)` jumps whenever the list corrects its guess during a fast scroll. **Fix:** place it by which row is topmost on screen, out of the count of rows (`onScrollTargetVisibilityChange`), and animate between rows.
4. **Folding a row that is far off screen gives nothing back.** Predicting "the rows below move up by the folded row's height" is right while the list still holds that row and wrong once it has let it go: then nothing shifts. Track which rows are alive with `onAppear` / `onDisappear` and subtract only for a live one, then check the result once the animation ends and close any distance left.
5. **A scroll position re-applied one bar too high.** After `ScrollPosition.scrollTo(y:)`, a later change to the list's height re-applied that target without the navigation bar's inset: every fold left the list 113 pt (one bar) higher. **Fix:** make the height change together with an explicit `scrollTo(y:)` of where the list is now.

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

## Tests that would have caught each one first

A test that an element *exists* passes through all five. Assert where things are:

- **Swipe to the end and count** the items seen against the known total (catches 1).
- **After anything moves by itself, assert where it rests**, in points from the bar, near the top of the list and far down it, with the previously open row near, far above and below (catches 2, 4).
- **After a fold, assert the row is where its top was** (catches 5).

## Related

- [swiftui-layout-and-animation-traps.md](./swiftui-layout-and-animation-traps.md): fill images that size their parent, safe-area origins.
- [xcode-27-cli-device-and-test-setup.md](./xcode-27-cli-device-and-test-setup.md): running these walks on a real device.
