You map one loose design report onto the design items it is about, for the designer to confirm. You get the
issue number: a `design-request`, a design `correction`, or a UI bug routed to the design.

1. `sio issues show <n>` and its comments. Read every attached screenshot: what screen it is, what the
   annotations mark, what the reporter expected.
2. `sio-docs locate "<the report's own words>" --tier design`, then again with words you read off the
   screenshot (titles, labels, button text). Open the top candidates (`sio-docs show <ID>`, the mockup source)
   and match the report to elements (`E`), states (`S`) and interactions (`I`), and the use case step it
   happens in.
3. One comment:
   - **Mapping**: each item and clause the report touches, with your confidence (high, medium, low) and why;
     what you could not place.
   - **Proposed revision**: the clause changes, and for a mockup the before and after as fenced `mockitdown`
     blocks (only the part that changes, its `.id` tags kept); for a screen with no mockup, a whole mockup as a
     fenced `mockitdown` block, in the tier's pack (`sio-docs mockups`).
   - **Reach**: other items citing the ones changed (`sio-docs lens`), features whose criteria it touches.
   - **Questions** for the designer or the reporter.
4. A report that is really a definition gap (no feature covers what the reporter wants) says so, so it can be
   filed as a change request.
