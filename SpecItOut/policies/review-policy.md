# Review policy

Each stage's gate is `required` (a person decides), `auto` (approved by policy, recorded as
`policy:<workspace>/<gate>`), or `none`. The manifest's `review` names a preset and per-stage
overrides: `"review": {"preset": "standard", "specify": "required"}`.

| Preset | Gates | Reviewer agents | Use |
|---|---|---|---|
| `standard` | all required | all run | The default |
| `fast-track` | approvals batched: one sitting per work item for definition and specification | all run | Production rebuild of a finished prototype |
| `full-automatic` | auto, except release go/no-go | all run; understanding check on | Trusted, well-specified work |
| `prototype` | none | none | The prototype workflow (`sio-policy need prototype`) |

**Floors** no preset except `prototype` removes: spec-reviewer and challenger run on every change;
release go/no-go stays human (automatic only by an explicit, warned opt-in). `prototype` waives every
floor and says so on every release record.

An agent may carry out a minor decision only when this policy makes the gate automatic, and records
it on the issue. A required gate is never approved by an agent; `sio` refuses `approved` from an
`agent:` actor. An agent never rewrites an issue body or an earlier comment, its own included: a
correction is a new comment, so the thread stays the record of how a decision was reached.
