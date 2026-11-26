### {{id}} {{title}} { #{{anchor}} }

{{#example}}!!! example "Worked example"
    This use case is written out in full; use it as the pattern for the others.

{{/example}}| Primary persona | Other actors | Release | Screens | Flow |
|---|---|---|---|---|
| {{link persona as=title|—}} | {{actors|—}} | {{release|—}} | {{links screens|—}} | {{link ^realizes|—}} |

{{#serves}}**Serves.** {{links serves}}{{#satisfies}} · **Satisfies.** {{satisfies}}{{/satisfies}}

{{/serves}}**Goal.** {{G|_To write._}}

**Preconditions.** {{list P|_To write._}}

**Trigger.** {{T|_To write._}}

**Main success scenario.** {{numbered S|_To write._}}

**Alternatives and exceptions.** {{bullets X with step|_To write._}}

**Postconditions and record.** {{O|_To write._}}

**Gate.** {{K|_None, or: who decides, the evidence required first, what is recorded._}}

**Without the app.** {{W|_The equivalent `sio` command, skill or agent._}}

**UX requirements.** {{links uxr|_To link._}} · **Sources.** {{sources|_To cite._}}
