# Framewright v5.0.0

Framewright can now fold intake into the first textual shot proposal when the brief and the director's grant are sufficient. A decision that changes the plan or its authority still warrants a question. The optional Ran Profile uses the audience's order of discovery to guide open narrative shot choices and ties naturalistic camera responses to visible action, timing and framing.

Core carries an approved camera choice through to the specific shot in the final prompt, including deliberate stillness. For a pivotal beat that admits two different readings, a reader can use the clean text to check who notices what and when. For a rough-cut revision, Framewright checks the actual edit slot, neighboring shots and available takes before proposing a pickup.

For a local text revision, the applicable prompt command accepts `--build-local-edit PLAN.json` and a fresh output path. It replays the requested substitutions on the pinned approved text, checks the resulting prompt and creates the new file only on success. `--local-edit PLAN.json` checks a revision that is already staged. Ordinary stage and adapter checks still apply.

## Verification

The regression suite checks 140 fixtures, 65 focused tests and three command-line smoke cases. In an offline camera rehearsal each of the four registered video adapters serialized two approved shot plans, including a fixed insert, and passed the shot-local source review. Rehearsals cover text and routing. Camera motion, timing and focus on screen require reviewing generated footage.

The [v5.0.0 Core snapshot](../releases/framewright-v5.0.0.md) and the [v4.2.7 Core snapshot](../releases/framewright-v4.2.7.md) preserve both specifications. The previous full package is available at [commit adab666](https://github.com/jamesltr0701-cell/Framewright/tree/adab666).

## Same-version correction · 2026-12-08

An explicitly selected film or director Profile can define the look of a live-action scene. Each applicable generation unit now opens its target-specific goal with the chosen style and something the viewer can see in that shot. The four video adapters carry it in their own goal or opening description. A fixed frame, aerial move, graphic, or locked edit retains its directed treatment. An unselected or silent Profile supplies no visual default.

The [synthetic replay inputs](../../testing/next-local/profile_style_requests.md) and [review criteria](../../testing/next-local/profile_style_review.md) cover separate submissions, locked and mixed treatments, two H3 schemas, and the same Kling shot with the Profile switched on and off. Evaluate the goal in the clean text separately from command validation.

A separate five-unit text rehearsal on Seedance 2.0 passed the ownership and source checks. On readback, two independent handheld shots followed different actions, a locked security shot held still, a frontal stage composition kept its silhouettes, and an unprofiled insert retained its approved overhead view. No footage was generated.

The version stays at v5.0.0. The [initial Core](../releases/framewright-v5.0.0-initial.md) and [initial full package](https://github.com/jamesltr0701-cell/Framewright/tree/ec6a4e97638c050f9e88d2af92f69f1bce683816) preserve the original release.
