---
stack: [swiftui, ios, swift, animation, uikit]
kind: gotcha
last_verified: 2026-12-15
---

# Five SwiftUI traps that break shared-element flights and fades: self-measuring loops, already-finished insertions, fill images that size their parent, a safe-area layer's shifted origin, and faded blurs

**One-liner:** (a) a view that sizes its children from its own measured width loops forever; measure the space *offered* instead. (b) a view inserted in the same transaction its animation starts appears already finished; start on the next tick and drive geometry through an `Animatable` modifier. (c) a `scaledToFill` image laid out directly in a stack sets the stack's size, silently widening pages and moving art; lay art in an `.overlay` on a fixed frame. (d) a stack that ignores the safe area inside a GeometryReader that keeps it has its origin one inset off, so global frames converted with the reader's origin land a status bar's height wrong; add the insets back in one shared helper. (e) `.opacity` under 1 on anything that contains a UIKit blur (a navigation bar's frosting, a material) breaks the blur for the whole fade; fade with a veil of the page colour instead.

*Playmoir iOS, 2026-10-13: (a) and (b) in the reviewed sketch, (c) twice in the real build; 2026-11-14 on an iPad Pro M4 (iOS 26): (d) and (e) filmed frame by frame, and (b)'s interrupted-completion case.*

## (a) Measuring yourself loops

Reading your own width with `onGeometryChange` and sizing children from it feeds back: children change the width, which re-measures. Measure the offered space instead: put `.frame(maxWidth: .infinity)` *before* `onGeometryChange`, so the measured box is the parent's offer, not the content.

## (b) Insert, then animate on the next tick

```swift
flight.game = game        // the flying layer is inserted at progress 0
Task { @MainActor in      // next tick: it now exists at 0
    withAnimation(.timingCurve(0.22, 1, 0.36, 1, duration: 0.52)) { flight.progress = 1 }
}
```

Animating in the same transaction as the insert renders the inserted view at its end state: a view that did not exist before the transaction has no "from" value, so its animatable modifiers are simply drawn at the new value. The same holds on the way back. Create the flying copy (set the flag that shows it) *before* the return trip's animation, never inside the same block that starts the trip, or the page just vanishes and the art is already home (a fold that "just disappears", user, 2026-11-14). And when a back can interrupt an arrival mid-flight, the arrival's `withAnimation { } completion:` still fires; guard it (`if !closing { inFlight = false }`) or it removes the copy the return now owns. And interpolate the frame yourself with an `Animatable` modifier (`animatableData = progress`, `lerp(from, to, progress)`): SwiftUI tweening two layouts bends the path and can skip the start. Under Swift 6 with MainActor default isolation, the modifier must be `nonisolated`.

## (c) Fill images size their parent

`image.resizable().scaledToFill()` reports the *filled* size (a 3840×1240 banner in a 402×161 slot reports ~498 wide). Placed directly in a `VStack`/`ZStack`, that size wins: the page grew wider than the screen (its pills ran off the right edge), and the flying copy and the page's copy of the same banner landed ~45 pt apart, so the art jumped sideways the instant the page took over. The fix, everywhere art is drawn:

```swift
Color.clear                         // takes exactly the offered size
    .frame(height: bandHeight)
    .overlay(alignment: .top) { image.resizable().scaledToFill() }
    .clipped()
```

An overlay never contributes to its host's size, so the same art lands identically in every container. Found by recording the flight and stepping through frames (see `verify-motion-frame-by-frame.md`), not by eye at full speed. A landing that is off *vertically* by about the status bar's height, then snaps, is (d), not this.

## (d) A safe-area-ignoring layer's origin is one inset off

The usual flight layer is a `GeometryReader` (which keeps the safe area) holding a `ZStack` that `.ignoresSafeArea()`, so the art can bleed under the status bar. The reader's `geo.frame(in: .global).origin` is its *safe-area* origin (y = the top inset); the stack inside starts at the screen's top (y = 0). Converting a tile's global frame with the reader's origin alone puts it one inset too high in the stack's coordinates: the returning art parked a status bar's height above its tile for the last stretch of the flight, then snapped down when the real tile reappeared ("comes back slightly above where it should be then has another animation to land", every tile in the grid).

```swift
extension CGRect {
    /// A global frame in a stack that ignores the safe area inside a reader that keeps it.
    func inFlightLayer(readerOrigin origin: CGPoint, insets: EdgeInsets) -> CGRect {
        offsetBy(dx: insets.leading - origin.x, dy: insets.top - origin.y)
    }
}
```

One helper, used by every flight layer: the bug lived in two copies of the same sum.

## (e) A faded blur draws wrong

Apple's UIVisualEffectView documentation: "Setting the alpha to less than 1 on the visual effect view or any of its superviews causes many effects to look incorrect or not show up at all." SwiftUI hosts the navigation bar's frosting and `Material` backgrounds as visual effects, so `.opacity(x)` on a view that *contains* them breaks them for as long as x < 1. Filmed on iOS 26: a tab faded in with `.opacity` showed its scrolled navigation bar as a thin frosted strip, then the full-height bar snapped in on the frame the fade reached 1 ("the top header bar starts off smaller vertically and then expands"). Fading only the content under the bar fixed the bar but not a frosted pinned header inside the content.

The fix that leaves every blur alone: never fade, veil.

```swift
tabContent
    .overlay {
        pageBackground.opacity(1 - alpha)   // a veil of the page colour lifts off
            .ignoresSafeArea()
            .allowsHitTesting(false)
    }
```

On a solid page colour it looks the same as a fade. Likewise switch a material on or off rather than animating its opacity.

## Related

- `clip-path-shared-element-morph.md`, `compose-shared-element-overlay-covers-your-button.md` (the Compose versions of shared-element pitfalls).
- `webview2-react-render-traps.md` Trap 11 (the web's twin of (e): an ancestor's opacity cuts a child's `backdrop-filter` off from its backdrop).
- `animation-cleanup-needs-a-timer-not-only-the-finish-event.md` (the opposite failure of (b)'s completion: a finish that never comes leaves a stray copy).
