# Framewright v5.0.0

Framewright can now fold intake into the first textual shot proposal when the brief and the director's grant are sufficient. A decision that changes the plan or its authority still warrants a question. The optional Ran Profile uses the audience's order of discovery to guide open narrative shot choices and ties naturalistic camera responses to visible action, timing and framing.

Core carries an approved camera choice through to the specific shot in the final prompt, including deliberate stillness. For a pivotal beat that admits two different readings, a reader can use the clean text to check who notices what and when. For a rough-cut revision, Framewright checks the actual edit slot, neighboring shots and available takes before proposing a pickup.

For a local text revision, the applicable prompt command accepts `--build-local-edit PLAN.json` and a fresh output path. It replays the requested substitutions on the pinned approved text, checks the resulting prompt and creates the new file only on success. `--local-edit PLAN.json` checks a revision that is already staged. Ordinary stage and adapter checks still apply.

## Verification

The regression suite checks 140 fixtures, 65 focused tests and three command-line smoke cases. In an offline camera rehearsal each of the four registered video adapters serialized two approved shot plans, including a fixed insert, and passed the shot-local source review. Rehearsals cover text and routing. Camera motion, timing and focus on screen require reviewing generated footage.

The [v5.0.0 Core snapshot](../releases/framewright-v5.0.0.md) and the [v4.2.7 Core snapshot](../releases/framewright-v4.2.7.md) preserve both specifications. The previous full package is available at [commit adab666](https://github.com/jamesltr0701-cell/Framewright/tree/adab666).
