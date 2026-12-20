**Problem.** A design tier could release 131 screens and dialogs without a single mockup and queue 144 issues
from them, with `check` passing and coverage silent (SRC-24): the policies asked for "a mockup when one helps",
no skill step asked for one, `check` said nothing about a screen without one, and the site could not render
mockitdown at all. The gap was found only by reading the site.

**Change.** A mockup is now required, or a one-line reason why a screen has none. The design tier names the
mockitdown pack its mockups are drawn in; once it does, a screen with neither is a check error, and issues
citing it are not ready (F-ISSUE-10). A tier that names no pack keeps building with warnings: that is the
migration path for existing design tiers. A tier with many undrawn screens names its pack after one bulk
exemption, and the design audit then backfills real mockups and drops the exemptions as it goes.

mockitdown is not on PyPI; the site installs it from a source the environment names (`MOCKITDOWN_SOURCE`), so
the developer's checkout can be used locally while the generated files stay free of machine paths.
