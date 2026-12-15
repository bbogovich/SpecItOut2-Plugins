# Review policy

Each stage's gate is `required` (a person decides), `auto` (approved by policy, recorded as
`policy:<workspace>/<gate>`), or `none`. The manifest's `review` names a preset and per-tier
overrides `define`, `design`, `specify` and `default`: `"review": {"preset": "standard", "specify": "auto"}`.
`change apply` takes the gate of each tier with a pending record or new item, the strictest winning; an
unknown value, or a tier it cannot tell, counts as `required`.

| Preset | Gates | Reviewer agents | Use |
|---|---|---|---|
| `standard` | all required | all run | The default |
| `fast-track` | approvals batched: one sitting per work item for definition and specification | all run | Production rebuild of a graduated VibeItOut prototype |
| `full-automatic` | auto, except release go/no-go | all run; understanding check on | Trusted, well-specified work |

**Floors** no preset removes: spec-reviewer and challenger run on every change; release go/no-go
stays human (automatic only by an explicit, warned opt-in). Prototypes are VibeItOut's, outside these
presets.

An agent may carry out a minor decision only when this policy makes the gate automatic, and records
it on the issue. A required gate is never approved by an agent; `sio` refuses `approved` from an
`agent:` actor. An agent never rewrites an issue body or an earlier comment, its own included: a
correction is a new comment, so the thread stays the record of how a decision was reached.
