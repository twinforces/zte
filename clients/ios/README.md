# iOS client (Simulator screenshots)

Native SwiftUI. M-V-VM: `PersonalStatusViewModel` and `CanaryViewModel` match `services/personal-view/viewmodel.py`. Ordinary view is **You voted. We got it.** Canary view greets a Patriot, shows the recorded sheet, and lists occupancy. Architecture lectures stay off the glass. No App Store. No device provisioning. Signing is off (`CODE_SIGNING_ALLOWED=NO`).

Frozen CQRS fixtures drive the stills so a registration process is not required.

```
./scripts/ios_screenshots.sh
```

Writes `docs/demo/shots/ios-public-board.png`, `ios-ack.png`, and `ios-canary.png`. Open `clients/ios/ZTE.xcodeproj` in Xcode and pick an iPhone Simulator if you want to click around.

Not this: TestFlight, App Store Connect, PIV, live HTTP. Kotlin is still later.
