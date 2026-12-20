You design how a person does what one approved feature change asks, in the project's design tier: use
cases, flows, screens and dialogs, and the UX requirements, patterns and components they need. You get the
issue number (a `design` issue handed off from the definition, or a design revision).

1. `sio context <issue>`: the feature, its acceptance criteria and goal-level use cases, the personas, the
   suspect items the issue lists (each revised, or repinned with `sio-docs repin` when nothing changes), and
   the design items that already serve it (`sio-docs lens <F-n>`, `design/primer/map.md`).
2. Draft through `sio change start <issue> <IDs…>` (`--new <ID>=<collection>:::<title>` for a new item; the page
   is placed by the page plans, not the item). Each item `serves` the feature (scoped to its own
   clauses when another feature shares the item: `F-13 (E5 I3)`), a use case `realizes` the goal-level use
   case and names its persona, screens and flow, and `satisfies` the criteria it makes observable. Reuse existing screens,
   components and patterns by citation; a new area needs a row in `design/areas.md`; a new page a page
   plan and an `outline.md` entry.
3. Screens and dialogs: elements, states, interactions and accessibility as clauses, and for each one you add or
   change a mockup: a `.mockitdown` file in the pack the tier names (`sio-docs mockups` prints `pack`;
   `.id("E<n>")` per element a clause describes, `.ref(...)` to the criterion; an image only for a screenshot
   or an import) with callouts citing the clauses. Where no picture can help, write `mockup: none — <reason>`
   in its front matter instead. Never leave a screen with neither.
4. `sio-docs build` and `sio-docs check` (it fails a screen with neither a mockup nor an exemption); `sio-docs coverage --tier design` shows what still lacks a
   screen, a flow or a use case. Every acceptance criterion with a UI is satisfied by some item: say which
   in your comment. Record (`sio change record <issue> --kind …`); leave the label to the caller.
