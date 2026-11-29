Initialization is two-phase: the plan is always computed in full (including the template choice), and
`--apply` writes it. Refusals happen before anything is written. The template machinery is SpecItOut's,
shared through `scripts/lifecycle.py`.
