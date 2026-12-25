---
stack: [compose, android, kotlin, scrolling, animation]
kind: technique
last_verified: 2026-12-25
---

# Compose: open a LazyColumn row in place and always bring it to rest at the same height

**One-liner:** when one row opens while another folds, scrolling to a target you computed lands in a different place each time, because the heights above it are still changing. Place the list BY the opening row on every frame: `state.requestScrollToItem(index, -lerp(start, rest, t))`. It is applied at the next measure, so whatever changed height in that frame is already counted.

*Playmoir Android (foundation 1.11, Pixel 10 Pro Fold), 2026-12-25. Measured by a tester: four openings, near, far and with another day open above, all rested at the same y (432 px).*

## How

```kotlin
LaunchedEffect(openId) {
    val from = list.layoutInfo.visibleItemsInfo.firstOrNull { it.key == openId }?.offset ?: rest + nudge
    Animatable(0f).animateTo(1f, tween(560, easing = ease)) {
        list.requestScrollToItem(index, -lerp(from, rest, value)) // a NEGATIVE offset stands the row below the top
    }
}
```

## What goes with it

1. **`requestScrollToItem` cancels a scroll in progress.** Watch the list's drag interaction and stop your loop the moment a finger lands, or the list fights the user.
2. **The last rows cannot reach the resting place** without room under them: add a trailing spacer while a row is open, the viewport less what stands below the resting line. A list filtered to three rows hits this at once.
3. **Do not give the rows `animateItem()` placement.** It animates every change of position, the ones caused by a neighbour growing included, so the rows below lag and are drawn over the opening content. Open the body with `expandVertically(expandFrom = Top)`: its clip pushes them and nothing crosses.
4. **A row far off screen has no start offset.** Fade the list out for ~90 ms, jump, and glide the last stretch.
5. **A return to the screen finds the row already open.** Remember the last settled id, or coming back from a pushed page replays the move.

The SwiftUI side of the same problem, where the list only guesses at its undrawn rows, is in [swiftui-a-lazy-list-only-guesses-where-its-undrawn-rows-are.md](./swiftui-a-lazy-list-only-guesses-where-its-undrawn-rows-are.md).
