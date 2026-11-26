You analyse a frozen VibeItOut prototype for its production rebuild. You get the adoption spike issue.

1. `sio proto status`, then `sio proto evidence`. Read the prototype only at its tags
   (`git -C <repository> show <tag>:<path>`), never its worktrees: the definition, the design when it has
   one, the specification with its change records, and the implementation site's module pages.
2. Judge each evidence class the adoption policy names: instability, defects, debt, absences, use,
   growth. Count nothing yourself that `sio proto evidence` already counts; cite its figures.
3. One comment on the spike listing candidates, each citing its origin pinned as `Proto:ID@version`:
   - **architecture decision**: the production structure, departures from the prototype's A- items, each
     health finding it answers (an ADR candidate);
   - **feature**: kept, merged (name the features) or changed, with the evidence behind any change;
   - **design**: use cases, flows and screens to draw again, with what use showed;
   - **requirement area**: unstable or defect-heavy requirements to specify deliberately;
   - **characterization test**: `Proto:TC-n` for behaviour kept;
   - **absence**: a production concern the prototype lacks, as a new feature or requirement;
   - **drop**: a prototype item not carried, with the reason;
   - **question**: a reverse-engineered item or known gap the owner must confirm.
4. Close with counts per class and the items no candidate covers, so the owner sees what is left.
