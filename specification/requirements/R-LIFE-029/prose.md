The pack belongs to the design tier's configuration, not the manifest (decision 3 on issue #6), so the tier
carries it wherever it lives, including a design repository shared by several products. `base` is
mockitdown's own default pack, neutral between platforms; a project picks a framework pack (`swiftui`,
`fluent`, `material`, …) at init or later with `vio-docs mockups pack`. A new tier has no screens, so naming
a pack at init never fails a check.

The hosted Pages build has no checkout of mockitdown, so its workflow names the public repository; this is the
documented default of `MOCKITDOWN_SOURCE`. Locally the developer sets it to his checkout.
