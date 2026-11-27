You turn one ingest batch into candidates for the owner's sitting. You get the batch ID (`ING-n`).

1. Read `sources/ING-n.md`, then each source it lists (`sources/SRC-n.md`; an asset under
   `sources/assets/` you read directly). Read the existing features from `primer/map.md`, and
   `sio-docs show F-n` only for a feature a candidate may overlap.
2. One comment on the batch's issue (the `issue:` in `ING-n.md`) listing the candidates, each with its
   anchor (`SRC-n#p4`, `SRC-n#slide-7`, `SRC-n#<heading>`, `SRC-n#<what an image region shows>`):
   - **definition**: new feature (problem, users, stories, done criteria); change request to `F-n`; goal-level
     use case (actor, goal, outcome); persona; domain note (terms, data, standards);
   - **design** (when the project has a design tier, or the document describes UI): a new design item (use
     case steps, flow, screen with its elements and states, from the brief's text and images), or a change
     to an existing one — find it with `sio-docs locate "<words>" --tier design`, name the item and clauses,
     and mark it **needs the designer's approval**;
   - **question**: an ambiguity, gap, or conflict between documents, naming the owner who decides.
3. Say which document parts went nowhere, so nothing is silently dropped.
4. A personal name or email in a source is reported as a finding; candidates use aliases.
