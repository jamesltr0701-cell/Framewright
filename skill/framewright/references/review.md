# Framewright Core · Verification and take review

### 13.1 Optional diagnostic export

Only for a requested full export, derive this view of the active plan. Use it as a diagnostic, never as a second editable plan.

```yaml
video_prompt_ir:
  ir_schema_version: "1.1"
  core_version:
  target_model:
  generation_unit:
  generation_strategy:
  prompt_scope_shots:
  reference_allocation:
  edit_use_relationship:  # omit when it does not affect execution or handoff
  directing_intention:
  directorial_voice:
  final_look:
  active_references:
  start_state:
  end_state:
  endpoint_purpose:
  visible_actions:
  shot_or_phase_plan:
  camera_contract:
  performance_contract:
  sound_contract:
  continuity_locks:
  completed_beats:
  current_beats:
  reserved_future_beats:
  hard_constraints:
  intentional_freedom:
  semantic_anchor_ids:
  protected_literals:
  unresolved_material_decisions:
  adapter_input_status: approved
```

### 15.0 Coordinated take comparison

Use this only for a coordinated handoff. During planning derive approved **uses** from decisions, before judging compiler output. A required front and reverse location remain two obligations even when two character nodes resolve. At compile time reconcile these with the approved actual assets and ordered slots. Escalate absent or contradictory evidence immediately. Do not wait for a final prompt to flag missing views. After text approval, derive the temporary comparison from the current records without asking the director to fill a form.

Run the normal `video-prompt` command on the saved clean artifact with its route, sources and required checks. Add `--trace TRACE.json --slate-plan PLAN.json`. Use UTF-8 JSON with unique keys. Build local edits separately and keep `--local-edit` for comparison. Preserve adapter prerequisites. A Seedance canvas packet can be checked in the same invocation. Its image slots must match the compiled roles and nodes. Never insert transport metadata in model prose.

**Independent plan** — seven keys, always from the approved scope.

- `target_model` is the registered adapter target. `approved` contains a distinct `source` locator and `payload`. The payload has `scope` (film/revision/GU/Take), `project` (exact workspace), `model` (exact platform variant ID), `mode`, `ratio`, `resolution`, positive integer `seconds` and `count`, boolean `sound`, `prompt_sha256` (lowercase SHA-256 of approved UTF-8 with LF, preserving final newline), `images` and `text`. Resolve platform identifiers from actual evidence. A family name cannot establish a variant. Use native entry and material keys for Kling mode and content, and native route for HappyWan mode. If a route cannot be represented faithfully, report the unresolved controls separately and hold.
- `images` in that payload is the exact ordered list of objects with unique `role` (shot, view and use), `node` and `content` (verified version or digest). `text` lists text-only roles. Use explicit empty lists when none. Keep source authority such as shape only, state or grip in the underlying shot evidence. `forbidden` at plan level lists disallowed image roles, nodes and content IDs. For a no-frame-grab instruction inspect provenance and enumerate known copies and derivatives. Unknown lineage stays unresolved. A permitted text description may survive an image ban.
- `exception` is null unless a single-take image replacement is approved. Use `scope`, decision `source`, one-based `slot`, `original` and `replacement` bindings. Keep the original in the decision history. The effective approved payload for this one Take has the replacement at that slot with unchanged role and count one. Keep the master link for an authorized resize. Derive the next take afresh.
- `dependency` is `demonstration`, `independent` or an object with the selected `take`, director `approval` locator, dependent `recheck` locator and current `revision`. Use independent only where there is genuinely no open dependency. A draft, unreviewed result or changed dependency cannot serve as evidence.
- `camera` maps only required shot IDs to `mode` (`hold`, `move`, `handheld_follow`), `opening` (approved exact prefix through the concrete visual goal, including any native lead-in) and `execution` (literal support or action clause in that shot). For prose use the opening clause and the distinct action clause within the same sentence if appropriate. Never add a heading or a cut for the check. `constraints` maps a consequential physical lock ID to `shot` and the approved literal `span` of its scoped constraint. Use empty objects for inapplicable checks.

**Compiler trace** — keep the normal current trace and add `compiled` with its own `source` and independently extracted `payload` in the same shape, omitting only `prompt_sha256`. The validator computes it from the validated final text. Include the actual `dependency` used for this revision. Use `text_cues` for text-only roles, each pointing to a `shot` and literal `span` in `prompt_shots`. Use §16.1 camera execution and scoped constraint evidence for pinned shots. For handheld following add `follow` keyed by affected shot with four distinct literal spans named `body`, `distance`, `trigger` and `landing`. Omit unused cue and follow maps. Review meaning before accepting spans.

**Return** — on `COMPILE_MATCH`, pass only `compiled` and `forbidden` into the corresponding Slatewright comparison fields. Keep exception and dependency details alongside for review. Supply the approved source separately. Any error, missing evidence or `HOLD` stops handoff for paid work. Return the gap and scope, preserving prior receipts. Rebuild after changes. Slatewright still needs independent actual readback, control and budget evidence. `can_submit` is always false. Matching supplied fields cannot authenticate sources, judge geometry or performance, discover unreported assets, verify platform state or prevent an external submission.

### 15. Seedance handoff

When a Seedance 2.0 or 2.5 LibTV submission uses native mentions mapped to canvas nodes, validate the clean artifact first. Before submission repeat the same `video-prompt` command with `--libtv-handoff PACKET.json`. Build this temporary comparison from the approved Run Card and the separately staged canvas payload. Keep the same trace and revision checks. The adapter owns clean prose. Never strip tokens to pass, put canvas tokens in the clean file or promote the transport copy to an approved baseline.

The packet has `target_model`, `clean_sha256` (approved UTF-8 text with LF newlines, preserving final newline), `bindings` (approved mention → `{"role":"wardrobe","node_id":"i-example"}`), `connected` (independently observed input node ID → `image`, `video` or `audio`) and `promptText` (exact staged text). Each distinct slot uses its own node. An approved mention may recur. Only replace each mention with its exact `{{Node i-example}}` equivalent. Resolve absent, ambiguous or stale mappings before submitting. Check actual file identity and material authority separately. Passing proves consistency of supplied data only, never upload, authorization or model receipt.

### 15.1 Local edits to approved prompt text

Start from the exact current director-approved prompt for this artifact, including legacy prompts. Read its saved bytes or obtain the exact approved text. If it cannot be recovered, ask for the approved copy. A later unapproved draft or a reconstruction from the shot plan cannot serve as the baseline.

Before drafting, locate the smallest passages authorized by the request. Write their replacements and let the tool copy every other byte, including other words in the same sentence or shot, punctuation, spaces, line endings, final newline, reference tokens and section order. A change that genuinely needs a second passage outside the request, including for timing, consistency or a length limit, requires a decision on that specific extension before editing it. New compiles and explicitly requested broader rewrites follow their own approved scope.

Use `--build-local-edit PLAN.json` on the ordinary stage command (`video-prompt`, `keyframe-prompt` or `prompt`). Supply a fresh destination path and the same applicable adapter, budget and trace options as a normal validation. The command constructs the revision from the approved bytes, runs the stage checks and publishes a new file on success. For image-edit prompt text, also run the existing clean-master edit trace check before delivery.

The temporary plan names `approved_prompt` (path relative to the plan, or absolute), `approved_sha256` (lowercase SHA-256 of the original file bytes), and ordered, nonoverlapping `edits`. Each edit has `start` (zero-based Unicode code-point offset in the original UTF-8 text, counting original line endings and any BOM), `before` (the exact old text) and `after` (the replacement). For an insertion, `before` is empty; for a deletion, `after` is empty. Form these edits from the director's request and the baseline, never by diffing an unrestricted rewrite.

When a candidate already exists, use `--local-edit PLAN.json` on that file for read-only, byte-for-byte validation. Matching the allowed edit scope to the director's instruction remains the compiler's job. Keep the approved source available and the plan out of the deliverable. Rebase subsequent local edits on the revision the director actually approved.

### 16.1 Shot-local evidence

Use the current Core version and the exact final prompt in a temporary trace. Keep literal preservation plans independent of this trace. Route claims, if supplied, must match the command. Retain explicit target, adapter and owner in recorded-dialogue, HappyWan and Kling traces. For material performance transitions, camera returns, execution or other scoped constraints, use `video-prompt --source-review --trace <temporary-trace>` after serialization and compression. Derive `source_review_required: true`, `prompt_shots` (shot/phase ID -> exact, unique, non-overlapping final-text block), and the following optional extensions to existing `semantic_trace` entries. These are temporary diagnostics, not new IR keys, editable state, or clean-prompt content:

- `source_locator`, `source_excerpt`, `source_scope` (shot/phase IDs), and the existing `affected_shots_or_phases`: quote the effective instruction and bind its scope; the affected set must stay inside it. For a supported inference, cite its actual source and explain the inference in `rationale`, rather than inventing a director quote.
- `requirement_type` and `treatment`: `performance_transition` uses `visible_transition`, `ellipsis`, or `withheld`; `camera_return` uses `continue`, `hold`, or `reset`; `scoped_constraint` and `reference_state` use `preserve`. The treatment records the source-grounded semantic decision, not an automated aesthetic judgment.
- `rationale`, `preservation_status: preserved`, and `model_facing_carrier`: a list of `{shot_id, role, span}` records quoting exact text within the indicated block. A visible transition needs distinct ordered `baseline`, `transition`, and `result` evidence; ellipsis or withheld response needs `baseline` and `result`, without imposing a transition. A camera return needs `previous_frame` and `return_start`; a continuing move also needs `return_end`. A scoped constraint or reference state needs `constraint` evidence. Use only affected shots; these roles stay internal.

For each material camera shot or phase identified before drafting, repeat `--camera-review SHOT_ID=move` or `--camera-review SHOT_ID=hold` with the trace. Use one `camera_execution` entry per affected block, treatment `move` or `hold`, and two distinct non-overlapping spans in that block. Quote the physical response or support constraint as `mechanism` and its visible consequence or invariant as `screen_result`, in either prose order. Tie them to the cue or ongoing condition in the rationale. Preserve a separate `camera_return` relation when relevant. Simple crop locks still use `scoped_constraint`. In a narrow patch preserve unrelated approved text even if it predates this check. Report inherited weaknesses separately and require fresh execution evidence only for camera behavior in scope.

When a broader recompile must carry an unchanged approved camera passage, pin it **before drafting** with `--camera-baseline PLAN.json` alongside the shot review. This temporary plan gives `approved_prompt` (path relative to the plan), `approved_sha256` (original bytes) and `clauses` (current shot ID → unique exact passage from that approval, using LF for line breaks). Include the protected visual consequence. Keep that passage in its intended shot even if the new trace could justify a weaker choice. Never derive the baseline from the candidate. For changed support, new staging, translation or a reference by analogy, review the surviving intent instead of freezing obsolete words. A local edit still requires §15.1 in full.

The validator checks structure, scope membership, localized text evidence, and protected order. It cannot verify the authenticity or completeness of supplied source excerpts, decide whether ellipsis is artistically correct, or detect every semantic contradiction. The source review remains the compiler's responsibility. Legacy traces remain readable; the new command flag requires this source review for the current applicable compile even if the trace forgot to request it.

### 16.2 Generation Evidence and Scene-Local Repair

Prompt compilation does not authorize Video generation. When generation is separately authorized and a result is available, return one assistant-facing evidence record; do not place it in the saved prompt or create an extra evidence file unless the user requests one.

```yaml
generation_evidence:
  core_version:
  runtime_profile_version:
  task_route:
  prompt_artifact:
  prompt_fingerprint:
  active_material_mapping:
  director_locks_checked:
  generated_result_locator:
  attempt_index:
  retry_or_credit_cost:
  observed_successes:
  observed_failures:
  root_cause_classification:
  causal_confidence:
  stochastic_suspected:
  repair_scope:
  evidence_status:
  take_disposition:
  changed_variable:
  sampling_inputs:  # sampling_draw only
  attempt_budget:
    authorized_attempts:
    attempts_used:
    attempts_remaining:
    budget_unit:
    cost_known:
  exit_condition:
  next_attempt_authorized:
  unaffected_contracts_preserved:
  boundary_change_requested:
  director_boundary_change_approved:
```

Resolve `take_disposition` to exactly one of `accept`, `post_fix`, `local_edit`, `retry`, `rewrite_or_split`, or `do_not_generate`. Prefer `post_fix` or `local_edit` when the generated take is usable and the defect can be repaired without another model generation. Use `retry` only when one named variable can be changed while all unaffected contracts remain fixed. Use `rewrite_or_split` only when scene-local repair is insufficient; any generation-unit boundary change requires explicit director approval. Use `do_not_generate` when further generation is infeasible, unauthorized, outside budget, or no longer the best production action.

For rough-cut feedback, use the actual edit slot and its neighbors to choose the remedy as described in [Diagnosis and repair](craft/diagnosis-repair.md). A reviewed version may use fragments from several takes of the same unit.

On a second miss of the same beat, or divergent results under apparently identical instructions, pause before another wording change. Use the comparison in the craft reference, name the best-supported cause and uncertainty, then propose the least disruptive alternative and a stop condition. For an explicitly authorized unchanged repeat, `changed_variable: sampling_draw` means a fresh sample with the same submitted controls. Never claim control over a hidden seed. Count the draw against the same budget. No failure or comparison grants permission to generate.

Before an authorized retry, check the temporary record with `generation-evidence RECORD.json` (root key `generation_evidence`). Only for a proposed `sampling_draw` retry, compare `generation_evidence.sampling_inputs.previous` with `.planned` in the existing diagnostic. Each contains the submitted UTF-8 `prompt_sha256`, ordered `references` (list of strings identifying actual media versions and roles), `route`, `model`, positive numeric `duration` in seconds, `resolution` (string) and `settings` (mapping with `aspect`, `sound`, other active controls and seed if exposed). Use the same representation for both. Empty references mean confirmed none. If controls are missing, report the gap and leave comparability open. Different durations or media defeat an unchanged comparison even with identical text. Equal declared controls cannot establish what happened inside the model.

When handing off to editorial or the production orchestrator, keep saved, director-selected and used-in-cut statuses separate. Identify the cut version, retained source IDs and ranges, retimes, protected joins and outstanding pickups in its existing record. Protect media used even in part, independently of whole-take selection. Do not infer acceptance, deletion authority or continuity canon from timeline usage. Compare replacement and mixed-source costs as described in the craft reference before proposing a paid remedy.

The attempt budget is finite and explicit. `authorized_attempts`, `attempts_used`, and `attempts_remaining` are non-negative integers with `attempts_remaining = authorized_attempts - attempts_used`; `budget_unit` names what is counted, and `cost_known` records whether price or credit cost is confirmed. Unknown cost must remain visibly unknown and must not be converted into a fabricated estimate. No evidence record may imply unlimited attempts.

Every disposition states an `exit_condition`, whether another attempt is authorized, and whether unaffected contracts were preserved. A retry requires `next_attempt_authorized: true`, positive remaining budget, exactly one non-empty `changed_variable`, and `unaffected_contracts_preserved: true`. A rewrite or split that changes a generation-unit boundary requires `boundary_change_requested: true` and `director_boundary_change_approved: true`. Evidence for `do_not_generate` must state why the generation loop ends.

For an actual Shot Plate or Keyframe result, review the visible photographic relationships that mattered to this shot alongside identity, structure, and material: motivated source versus subject/background illumination; permitted dark or unreadable zones; skin/material response to the environment; viewpoint, crop, foreground-to-subject-to-background scale; focal plane and required background legibility. Compare the original and candidate at matched full-frame scale and useful crops. A local repair is not accepted when a protected relation drifts, even if the requested defect improves. Mark unobservable or ambiguous properties `uncertain`; do not infer actual lens, aperture, lux, or exposure stops from generated pixels or coded PNG/JPEG values. If a requirement was already present in the prompt but absent in the result, investigate reference conflict, surface behavior, or model execution instead of reflexively appending stronger adjectives. A prompt or validator PASS is never a pixel-level verdict.

Assign one primary failure owner: `planning`, `serialization`, `rendering`, `reference_authority`, `runtime_or_surface`, or `model_behavior`. Distinguish rendering from runtime failures using execution evidence. For apparent stochastic failures use `model_behavior`, the attempt evidence and low causal confidence.

Repair only the smallest affected scene, unit, task schema, material binding, or prompt clause. Preserve director locks and unaffected contracts. A rendering, runtime, stochastic, or model-behavior failure is not proof that the Intent Ledger, causal state, or Shot Spine is defective; a planning defect is not repaired with serializer wording alone. Keep `generation_evidence`, `take_disposition`, `attempt_budget`, and all retry-control fields assistant-facing and out of every clean model prompt.

Retries and regenerations always require the authorization applicable to that production action. One successful generation is scene-local evidence, not permission to promote a new global core rule. Promote adapter or core changes only after repeatable evidence and a separately approved iteration.
