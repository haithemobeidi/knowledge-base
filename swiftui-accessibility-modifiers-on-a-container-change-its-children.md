---
stack: [swiftui, ios, swift, accessibility, xcuitest]
kind: gotcha
last_verified: 2026-12-15
---

# SwiftUI accessibility modifiers on a container are not neutral: an identifier replaces its children's, and `accessibilityHidden(false)` changes what is reachable

**One-liner:** `accessibilityIdentifier` on a stack answers for every identified control inside it, so a UI test cannot find a child by its own name; and adding `.accessibilityHidden(false)` to a container or a sibling layer is not a no-op: it changed which covered elements VoiceOver and XCUITest could reach, with nothing different on screen. Put identifiers on leaves, and hide only where the condition lives.

*Playmoir iOS (iOS 27.3, iPhone 15), 2026-12-15: both found by device walks that had passed before the change.*

## An identifier on a container replaces the ones inside

```swift
VStack {
    Text("Your entries")
    Button("View all") { ... }.accessibilityIdentifier("game.allEntries")
}
.accessibilityIdentifier("game.entries")   // "View all" now answers to game.entries
```

The test's `buttons["game.allEntries"]` found nothing; the hierarchy dump showed the button under the section's identifier. The same happens to a `Button` whose label holds an identified `Text`: the button is one element, and the inner identifier is gone.

**Fix:** identifiers on leaves, or on the section's title, never on a stack that wraps identified children. A row that should read as one thing gets `.accessibilityElement(children: .combine)` first and then its one identifier (which also gives a test the whole row's label to assert on).

## `accessibilityHidden(false)` is not "leave it alone"

A screen sat under an overlay. An inner view already carried `.accessibilityHidden(true)` while covered. Adding `.accessibilityHidden(covered)` one level up, and so `false` in the uncovered case, changed which elements under the overlay were reachable: a walk that tapped a row in the overlay began to find the covered list's rows instead.

**Fix:** apply the modifier only at the level where the condition lives; do not "also" set it on a parent or a sibling for tidiness. After touching any accessibility modifier, rerun the walks that drive the screen through accessibility: nothing on screen will tell you.

## Related

- [xcode-27-cli-device-and-test-setup.md](./xcode-27-cli-device-and-test-setup.md): XCUITest on a real device.
