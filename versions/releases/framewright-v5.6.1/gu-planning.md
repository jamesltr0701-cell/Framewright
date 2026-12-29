# Plan generation units from scene references

The Prompt role owns the plan. Use the director's words and existing records. Do not ask the director for identifiers, a spreadsheet or JSON. At first contact show the whole film in scene order with the action range, approximate duration, proposed number of units and the reason for each extra unit. Keep draft shot counts out until a breakdown exists.

## First proposal

1. Group the uploads for each continuous scene. Identify the location references first, then check who and what must coexist. Multiple views may describe one space. One scene heading may require incompatible uploads. Preserve a later return to the same place as a separate scene. Limit extra blocks to a distinct space or a real conflict of references. Document the concrete reason. Never create blocks for reaction shots, reverse angles, dialogue turns, edit points, convenient retries or the number of pictures.
2. Put one source in each compatible block first. For a rough Chinese dialogue estimate use the selected production rate, initially 75 spoken Han characters per 30 seconds. The suggested planning capacity is 30 seconds when the route is unknown. Use the actual route limit when known. Rough timing includes ordinary pauses. Near the limit keep one candidate for rehearsal. At two capacities or more the tool shows a provisional count for a long scene. A rough estimate never establishes a cut. Use a read or actual audio for other languages, long holds, narration and action. Silent scenes take real time.
3. Rehearse the whole scene before deciding where to break. Supply non-overlapping elapsed spans in story order. Count simultaneous action and speech once. Include consequential waits. Mark impossible cuts. Allow pickup footage at boundaries only when it will be shot. The checker finds the fewest legal contiguous units, respects atomic actions, checks every proposed unit individually and rejects unexplained extra splits. It cannot judge acting, physical playability or whether plates actually belong together. Inspect the pictures and timing. Preserve a director's explicit grouping through a scoped decision record. If a lock cannot fit the route, return for resolution. Never rewrite a lock to satisfy the check.

## Operation

Use scripts/gu_plan.py from this Skill. The operator prepares gu-plan.json in the project version root next to director.txt. Register the project through direction_intake.py register with --production (also available through the Slatewright preflight wrapper). Registering with a plan already present automatically selects production mode. The mode persists if files disappear. A standalone draft without a plan binds to its first scene and GU, including subsequent takes of that GU. To expand a standalone test, register the project with --production and the exact previous brief digest. Preserve earlier approved material.

### Before showing any counts

Once authorized to plan, pin the actual script and collect the current scene order and upload evidence. Include short action descriptions in beat.action and a useful scene title where available. Use the production-approved text or script excerpt already on file. Unavailable images can have provisional IDs. Report those references as pending. Respect read-only standby. Never invent an approval or ask the director for a digest.

~~~sh
python3 -B scripts/gu_plan.py suggest PROJECT
python3 -B scripts/gu_plan.py show PROJECT
~~~

Run suggest first. It creates gu-proposal.json and returns all blocks in story order. Present the returned PROVISIONAL count and rows. Explain each extra group from timing, a documented upload conflict or a director decision. Keep pending timing visible. Use show for a read-only replay when continuing a conversation or handing off through Slatewright. It recomputes and compares the rows. An unofficial chat estimate, a draft plan or a later board provides no evidence. If the replay fails, stop before presenting numbers. Never summarize a partial preview as the whole plan.

The receipt binds the project, resolved script, available asset versions, scene sequence, upload sets, ordered actions, route and timing known at the proposal. Add numeric rehearsal timing, legal cut constraints, units and shots later. A subsequent check preserves the initial estimate and can produce a different measured count. If the source facts, existing times or a director lock change, first inspect the change. Run suggest with --previous and the exact SHA-256 of the current proposal to produce a revision. Superseded suggestions remain in gu-proposal-DIGEST.json. Do not delete, edit or silently replace past evidence.

### After rehearsal and review

~~~sh
python3 -B scripts/gu_plan.py check PROJECT
python3 -B scripts/gu_plan.py record PROJECT
python3 -B scripts/gu_plan.py verify PROJECT
~~~

Run check before presenting timed boards. It requires the proposal, validates current approvals and writes a replaceable gu-check.json bound to the full timed plan. After actual review, record requires both earlier receipts. A revised gu-review.json requires --previous and its existing SHA-256. Neither action rewrites the plan or authorizes a submission. Use --full for detailed diagnostics. verify is read-only. Missing receipts must be resolved at the original stage. Never create them retroactively on a director's behalf.

Preparation, final compilation and Slatewright verification reread the evidence. Use fresh direction receipts for affected units. Keep the target model, ordered shots and booked duration consistent. Unchanged units can reuse current evidence after the plan is reviewed again. For legacy projects, preserve the old decisions and run a new proposal from current sources before continuing production. Retain older files unchanged until the corresponding revision is authorized.

## Input

An illustrative shape follows. Use actual SHA-256 values. A location is a reviewed upload role, not one mandatory file per angle. Build provisional blocks from the planned roles before files are available. Import existing indexes with {"$file":"assets.json","keys":["approved"]} from the project root, optionally pinned by sha256. For role handoffs prefer asset_indexes, an array of {"$file":"locations.json"} and other role indexes. Each index contains project, role (location, cast or prop), ledger (path and sha256) and approved rows. Only approved records from the pinned ledger can supply that role. Check their allowed scene IDs in scope, source of approval and intended use against the actual pictures. Keep any separate view or take exceptions in effect. A script_index may supply project, script and ordered scenes with id and han for scene coverage and rough timing.

~~~json
{
  "project":"sample/v1",
  "limit":30,
  "model":"seedance_2_5",
  "script":{"path":"script.txt","sha256":"SCRIPT_DIGEST"},
  "assets":[{"id":"hall","version":"v1","status":"approved","path":"hall.png","sha256":"IMAGE_DIGEST"}],
  "scenes":[{"id":"S1","blocks":[{
    "locations":["hall"],
    "refs":[],
    "beats":[{"id":"enter","seconds":8},{"id":"reply","seconds":12,"cut_before":false}],
    "units":[{"id":"GU01","beats":["enter","reply"],"seconds":20,"shots":["01","02"]}]
  }]}]
}
~~~

- Set han_per_30s for a measured production rate. Provide dialogue only when it is already available as plain speech. A missing count needs timing.
- Use seconds or {"frames":901,"fps":"30"} for exact elapsed time. Optional lead and tail use the same units and are charged at the beginning and end of a generated source. Extra booking padding must fit. Never round before solving the partition.
- Each block after the first in the same scene needs separate with kind space or incompatible_assets and why. Reusing identical file bytes under new names cannot justify a new block. Match each approved asset by ID, version and actual file digest. Unit IDs are unique across the film version. Scenes, ordered actions and unit coverage cannot be duplicated or skipped.
- For a director lock give the block a lock object with path and sha256 of an independent decision JSON. It contains project, scene, source (the actual approval locator) and units with id and exact ordered beats. Keep the lock even when a shorter plan is possible. Do not generate a decision from a proposed split.
