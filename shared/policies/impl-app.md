# Applications

**Layers.** Views render state and send intents; a model (view model or store) holds state and calls
the core; the core holds domain logic and talks to storage and network through interfaces it owns.
State flows one way: intent → model → state → view. No domain logic in views.

**Every screen** a design item (`SCR-`/`DLG-`, or an older `UX-n`) describes exists with the elements its E clauses name, in the
states its S clauses name; tests cover the model's state for each S clause.

**Accessibility** from the first screen: every control has an accessible label; keyboard navigation
works on desktop; text scales; contrast meets WCAG AA. **Localization**: no user-visible string in code
outside the platform's string catalogue.

**Settings and data** live in the platform's per-user locations, never beside the executable. The app
works offline unless a requirement says otherwise, and reports failures in the UI with a next step —
never a silent failure, never a raw exception.

**Startup** shows a window within one second on a typical machine; long work runs off the UI thread
with progress and cancellation.
