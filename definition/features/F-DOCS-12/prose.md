**Problem.** A design tier could release 131 screens and dialogs without a single mockup and queue 144 issues
from them, with `check` passing and coverage silent (SRC-24): the policies asked for "a mockup when one helps",
no skill step asked for one, `check` said nothing about a screen without one, and the site could not render
mockitdown at all. The gap was found only by reading the site.

**Change.** A mockup is now required, or a one-line reason why a screen has none. The design tier names the
mockitdown pack its mockups are drawn in; once it does, a screen with neither is a check error, and issues
citing it are not ready (F-ISSUE-10). A tier that names no pack keeps building with warnings: that is the
migration path for existing design tiers. A tier with many undrawn screens names its pack after one bulk
exemption, and the design audit then backfills real mockups and drops the exemptions as it goes.

mockitdown is on PyPI (0.1.0 to 0.5.0 when checked); the site installs it from there, pinned to the minor version
(`mockitdown[markdown]>=0.5,<0.6`), so no source variable or machine path is involved. SRC-24 first assumed it was not on PyPI; the
developer corrected that in SRC-25.
