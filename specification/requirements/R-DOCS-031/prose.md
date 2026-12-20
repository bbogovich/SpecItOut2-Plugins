The migration path for a design tier made before mockups were required (issue #6). HackCAD has 131 screens
and dialogs and no mockup: hand-editing 131 items is not a migration. The developer (or `design-auditor`) runs

    vio-docs mockups exempt --missing --reason "designed before mockups were required; the design audit backfills it" --issue <n>
    vio-docs release --bump patch --tier design --summary "mockup exemptions"
    vio-docs mockups pack swiftui

and the design tier is gated from then on. Each exemption is an honest record that the screen has no picture
yet, and `design-auditor` replaces exemptions with real mockups at each audit (R-VIBE-026). An exemption is
`editorial` and released as a patch: it changes nothing the product must do.

`mockups pack` refuses while screens are missing, because naming the pack turns each of them into a check
error, and `vio commit` refuses a failing check.
