---
stack: [swiftui, ios, swift, state]
kind: gotcha
last_verified: 2026-12-15
---

# `@SceneStorage` with a `RawRepresentable` struct loses any field its raw form leaves out, the moment it is set

**One-liner:** `@SceneStorage` round-trips the value through its raw form on every change, so a field you deliberately left out of `rawValue` (a filter that should not survive a relaunch) is reset as soon as you set it. Keep the live value in `@State` and write the raw form to a separate `@SceneStorage` string when it changes.

*Playmoir iOS (iOS 27.3), 2026-12-15: a "Pick back up" filter that was meant to be temporary could not be switched on at all; a UI test showed the chip never appearing.*

## The shape that fails

```swift
struct Filters: RawRepresentable {            // rawValue omits `pickBackUp` on purpose
    var status: Status?; var pickBackUp = false
}
@SceneStorage("library.filters") private var filters = Filters()

filters.pickBackUp = true    // written as raw (without it), read back: false again
```

## The shape that works

```swift
@State private var filters = Filters()
@SceneStorage("library.filters") private var kept = ""

.onAppear { filters = Filters(rawValue: kept) ?? Filters() }
.onChange(of: filters) { _, next in kept = next.rawValue }
```

The rule generalises: a property wrapper that stores a *serialised* form is the source of truth, so anything not in the serialised form does not exist.
