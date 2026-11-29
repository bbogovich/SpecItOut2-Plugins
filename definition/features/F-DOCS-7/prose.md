**Problem.** A change upstream (a feature) silently invalidates what cites it downstream (a use case, a
requirement).

**Change.** Pins record what each item was written against; `suspects` computes what to revisit, and `repin`
records a review that found nothing to change.
