# Adopting a graduated prototype

A project made by VibeItOut's `vio graduate --to` has `graduated_from` and a reference `Proto` in its
manifest, sources SRC-1 to SRC-3 (SRC-4 with a design) and the `fast-track` preset. The prototype is
frozen at its tags; `sio proto` reads it there and never writes it.

## Evidence, not migration

The prototype's documents are evidence of what the product must do and of what went wrong building it,
never a design to copy. Nothing is copied across: every production item is written fresh and approved.
`sio proto evidence` lists what a tool can count; the analysis judges it:
- **Instability**: items with many change records or as-built corrections. Design these deliberately; the
  prototype never settled them.
- **Defects**: bug issues per requirement. A requirement with several bugs is under-specified.
- **Debt**: refactor commits and the health snapshot taken at freeze (churn, large files, duplication).
- **Absences**: security, scale, accessibility, localisation, observability, upgrade paths. A prototype
  rarely has them; production must.
- **Use**: the design's use cases, flows and screens as the prototype was actually used, with its
  as-built screenshots. The production design is drawn again in the design stage from them.
- **Growth**: deferred issues and the known gaps accepted at freeze. Each known gap becomes a
  clarification question in the new definition.
- **Reverse-engineered items** (`reverse_engineered: true`) record what the code did, not what anyone
  decided. Confirm each with the owner before keeping it.

## Order

1. Architecture first: the production structure, with an ADR wherever it departs from the prototype's
   A- items, and one for each health finding it answers.
2. Then features, design and requirements, each approved, in one sitting per work item (`fast-track`).
3. Every prototype item is carried, merged into another, or dropped. Record each drop or merge with its
   reason on the adoption issue, where the owner decides.

## Trace and oracle

- Each production item cites its origin in `source`, qualified and pinned to the version the prototype
  froze (`Proto:F-12@0.9.0`, `Proto:SCR-GEN-02@0.4.0`, `Proto:R-SYNC-004@1.3.0`), or `source: [new]`.
- `sio proto coverage` must report no unresolved and no re-pinned citations. An item it lists as not carried
  is either still to adopt or dropped on the adoption issue.
- Prototype test cases (`Proto:TC-n`) for kept behaviour become characterization tests. The rebuild passes
  them, or an ADR says why the behaviour changed.
- Promoting the prototype's code in place is allowed only as a recorded decision (ADR) after a code-quality
  review. The default is a rebuild.
