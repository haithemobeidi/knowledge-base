---
stack: [ios, xcode, swift, testing, tooling]
kind: gotcha
last_verified: 2026-12-15
---

# Xcode 27 from the command line: devices without Simulator.app, wireless pairing, XcodeGen, and XCUITest under Swift 6

**One-liner:** Xcode 27 ships no Simulator.app (the simulator shows through **DeviceHub**), a wireless iPad pairs via a prompt found under Settings → Developer, and a CLI-only workflow needs a handful of exact commands. Testing from the CLI has six traps: XCUITest targets must be `nonisolated` by default under a MainActor-default app; a computed `XCUIApplication` property drops launch arguments; iOS 26's search bar says "Close", not "Cancel"; `simctl spawn defaults write` outlives the app's own UserDefaults reset; an iPhone app in its window on an iPad fools hit-testing and whole-screen swipes; and every action waits for idle, so screenshots after a tap never catch an animation.

*Playmoir iOS, M5 MacBook Air + iPad Pro M4, 2026-09-29 to 2026-10-13. Xcode 27.0, Swift 6.4, XcodeGen 2.46.*

## Devices

- **No Simulator.app:** open `Xcode.app/Contents/Applications/DeviceHub.app` to see simulators. `xcrun simctl` still works for everything else.
- **Wireless iPad:** "Pair Nearby Device" from DeviceHub; the code prompt on the iPad is under **Settings → Developer**, not Privacy & Security → Developer Mode. Accept the Program License Agreement on the developer site first or signing fails.
- **A new device from the CLI** (an iPhone 15 on iOS 27.3, 2026-12-15): `xcrun devicectl manage pair --device <UDID>` pairs one that `devicectl list devices` shows as only "available"; turn on Settings → Privacy & Security → **Developer Mode** (the phone restarts and asks again); then unplug and it stays reachable (`Transport Type: localNetwork`). The first build for it needs **`-allowProvisioningDeviceRegistration`** besides `-allowProvisioningUpdates`, or it fails with "Device … isn't registered in your developer account"; an unaccepted Program License Agreement fails first with "PLA Update available". Then `xcrun devicectl device process launch --device <UDID> <bundle id>` runs it.
- **Build + install, no Xcode UI:**

```bash
xcodebuild -project App.xcodeproj -scheme App -destination 'id=<UDID>' \
  -allowProvisioningUpdates -allowProvisioningDeviceRegistration build
xcrun devicectl device install app --device <UDID> build/Build/Products/Debug-iphoneos/App.app
xcrun devicectl list devices      # if the iPad vanishes, re-pair from DeviceHub
```

- **XcodeGen:** the binary loses its presets when run through a symlink; call it from where it was installed (or a wrapper that `cd`s there). Valid `SWIFT_VERSION` values are 4, 4.2, 5, 6: "6.2" is rejected (the compiler is 6.4; the language mode is 6).

## Swift 6 settings that work

```yaml
SWIFT_VERSION: "6.0"
SWIFT_DEFAULT_ACTOR_ISOLATION: MainActor
SWIFT_UPCOMING_FEATURE_NONISOLATED_NONSENDING_BY_DEFAULT: YES
SWIFT_UPCOMING_FEATURE_INFER_ISOLATED_CONFORMANCES: YES
SWIFT_UPCOMING_FEATURE_MEMBER_IMPORT_VISIBILITY: YES
```

`SWIFT_APPROACHABLE_CONCURRENCY` does nothing in Swift 6 mode (Xcode's template uses Swift 5 + that flag). With MainActor default, types used inside an `actor` (Codable DTOs, value caches) need `nonisolated struct`; member-import visibility means `import AuthenticationServices` / `import Nuke` where a member is used, not just where the type is.

## Testing from the CLI

- **Unit tests:** Swift Testing (`import Testing`, `@Test`, `#expect`) in a `bundle.unit-test` target that depends on the app; XcodeGen sets `TEST_HOST` so `@testable import` works.
- **UI tests:** a `bundle.ui-testing` target with `SWIFT_DEFAULT_ACTOR_ISOLATION: nonisolated`. Under a MainActor default, `XCTestCase`'s initialisers and `setUp` can't be overridden (they're nonisolated); mark test methods `@MainActor` instead.
- **One `XCUIApplication` per test, stored:** `private var app: XCUIApplication { XCUIApplication() }` builds a new handle per use, so `app.launchArguments = [...]` and `app.launch()` hit different objects and the arguments never arrive. Store it (`nonisolated(unsafe) private var app: XCUIApplication!`, set in a `@MainActor` launch helper).
- **iOS 26 search bar:** the dismiss control is an ✕ labelled **"Close"**; query `label IN {'Close','Cancel'}`.
- **System prompts** (e.g. ASWebAuthenticationSession's "wants to use … to sign in") belong to SpringBoard: `XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts`.
- **Reset hooks:** a `-uiTestReset` launch argument that clears the app's UserDefaults domain, Keychain item and files gives each test a fresh install. But a value written from outside with `xcrun simctl spawn <dev> defaults write <bundle> key …` survives `removePersistentDomain`; delete it with `simctl spawn … defaults delete <bundle>` after manual experiments.
- **An iPhone app on an iPad** (an iPhone-only app runs in an iPhone-sized window, 375×667 here): `isHittable` answers yes for elements past the window's edge, tapping them fails with "Failed to compute hit point … Activation point invalid", `swipeLeft()` on an element can fail with "visible frame is empty", and `app.swipeUp()` aimed at the screen can miss the window entirely. Filter candidates by `app.windows.firstMatch.frame` and the tab bar's `frame.minY`, scroll by dragging coordinates inside the window (`window.coordinate(withNormalizedOffset:).press(forDuration:thenDragTo:)`, or from a known element with offsets beyond it), and identify elements by `accessibilityIdentifier`.
- **Every action waits for idle:** screenshots taken right after `tap()` start once the animation is over. To see motion on a device, keep the test's screen recording (`verify-motion-frame-by-frame.md`).
- **Errors you'll see:** `xcodebuild … test` output is huge; grep `Test Case.*(passed|failed)|error:|TEST ` and export screenshots with `xcrun xcresulttool export attachments --path <xcresult> --output-path <dir>`.

## Four more from a long device session (2026-12-15)

- **A UI test written on one device is not proven on another.** Before blaming today's change for a failing device test, run the same test on the pre-change commit: `git worktree add /tmp/before <commit>`, build it with its own `-derivedDataPath`, run the one test. A test written on an iPad failed identically on the old build on an iPhone (a half-height sheet behaved differently), which made it a standing bug, not a regression.
- **The first asset catalog breaks the build** when the app has no icon set yet: "None of the input catalogs contained a matching ... app icon set named AppIcon". `ASSETCATALOG_COMPILER_APPICON_NAME` defaults to `AppIcon`; set it to `""` until the icon exists.
- **Never edit sources while a test run is going on the same checkout.** `xcodebuild test` rebuilds, so a later test in the batch compiles the half-written change and fails for a reason that has nothing to do with it. Build once with `build-for-testing`, run with `test-without-building`, and edit only between runs.
- **"The connection was invalidated" mid-run is the wireless link**, not the app: rerun the one test before reading anything into it. A person using the device during a run has the same effect.
- **Accessibility frames report where a view will end up, not where it is mid-animation.** To see motion, launch with a slow-motion flag the app honours and take a burst of screenshots; do not query the hierarchy between frames (each query costs about a second).

## Related

- `verify-motion-frame-by-frame.md` (recording + slow motion), `wireless-adb-refused-means-unpaired.md` (the Android pairing equivalent).
