---
stack: [swiftui, ios, swift, tabview, search]
kind: gotcha
last_verified: 2026-12-15
---

# iOS 26+ search tab: `Tab(role: .search)` only detaches and morphs with `.tabViewSearchActivation(.searchTabSelection)`, and `.searchable` goes inside the tab

**One-liner:** on the iOS 27 SDK, `Tab(role: .search)` alone is an ordinary fifth tab with a search field at the top. Declare `.tabViewSearchActivation(.searchTabSelection)` on the `TabView` and it becomes the separate trailing button that morphs into the field at the bottom. Put `.searchable` **inside the search tab's own `NavigationStack`**: on the `TabView` (as Apple's sample has it) every tab with a navigation bar grew a search field under its title.

*Playmoir iOS (Xcode 27, iOS 27.3, iPhone 15), 2026-12-15: three arrangements built and walked on the device before this one held.*

## What each arrangement did

| Arrangement | Result |
|---|---|
| `Tab(role: .search)` + `.searchable` on the `TabView` | every tab with a navigation bar shows a search field |
| `Tab(role: .search)` + `.searchable` inside the tab | an ordinary fifth tab, the field at the top |
| the above + `.tabViewSearchActivation(.searchTabSelection)` on the `TabView` | the detached trailing button; selecting it morphs the bar into the field |

```swift
TabView(selection: $tab) {
    Tab("Home", systemImage: "house", value: .home) { ... }
    Tab(value: .search, role: .search) {
        NavigationStack { SearchScreen() }   // SearchScreen holds .searchable(text:)
    }
}
.tabViewSearchActivation(.searchTabSelection)
```

## Also true there

- The search text belongs in shared state (a router), so another screen can open the tab with a query.
- SwiftUI tab badges take no colour: a badge is the system's red oval.

## Related

- [swiftui-layout-and-animation-traps.md](./swiftui-layout-and-animation-traps.md)
