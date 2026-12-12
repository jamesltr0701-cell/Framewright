# Framewright Core · Storyboard, Shot Plate and Keyframe rules

### 8.2 Storyboard Color Isolation

Storyboard panels are production-safe planning drawings:

- monochrome;
- line-only;
- contour-first;
- free of final color and material finish;
- free of cinematic grading or final lighting treatment.

Board titles and metadata are typographic exterior board elements. The resolved `BOARD TITLE` must appear once as a readable masthead outside the panel image areas. Panel interiors must not encode final-video color, lighting, texture, atmosphere, or finish.

Redirect requests for colored storyboard imagery to final-look planning or the Keyframes stage.

### 8.2.1 Storyboard Layout Contract

Every storyboard is one landscape `16:9` board with a declared, model-facing layout contract.

- Every panel is an identical landscape `16:9` rectangle.
- Resolve panel count from the approved Panel Evidence Plan, pass Board Feasibility, and only then declare the grid: exact rows, exact columns, the copied panel count, and the location of every unused cell.
- The grid may never originate shot, phase, or panel count. Do not add filler panels to fill cells or remove required panels to preserve a familiar grid.
- Use equal panel dimensions, uniform gutters, and a consistent outer margin.
- Unused grid cells are intentional blank board space. Leave them empty; never stretch, crop, rotate, merge, shrink, or introduce portrait, square, strip, or irregular panels merely to fill the sheet.
- A camera term such as `vertical overhead` describes camera angle only. It never changes the fixed landscape `16:9` panel orientation.
- Render one readable typographic masthead at the top exterior of the board. Its visible text is the resolved `BOARD TITLE` value exactly; do not replace it with a generic title or omit it.
- Render the resolved `SCENE TITLE` and `GENERATION UNIT` as compact exterior metadata only. Board title, metadata, and any panel headers remain outside panel image areas.
- Do not add any other board-level text, captions, notes, diagrams, UI, or production paperwork.

### 8.2.2 Storyboard Asset Use

Use every supplied visual asset that has a safe, useful storyboard role. Resolve its storyboard authority before compiling; do not merely inspect it internally and then omit its visual information from the prompt.

- Character, subject, creature, vehicle, mechanical, prop, and object assets contribute only the relevant identity, silhouette, proportions, key geometry, orientation, count, contact, and continuity facts to the panels where they appear.
- Identity or style authority never silently imports the source pose, camera angle, crop, framing, or composition. Use those source properties only when the director explicitly grants them structural authority for the current panel.
- When direct image reference is useful for that structural fidelity, state its natural-language binding in the prompt, for example: `Use the attached dragon character board only for the creature's long horned head, serpentine proportions, four-limbed anatomy, and silhouette.` Do not expose raw internal IDs.
- Environment and location assets are text-extraction sources by default. Convert them into only the spatial anchors needed for action, path, obstruction, scale, geography, or continuity; attach or describe direct visual matching only when the director explicitly requires it.
- Style, lighting, material, texture, and atmosphere assets do not control storyboard panel rendering. Preserve only any structural geometry they safely provide.
- Keep asset-derived final color, material, texture, lighting, grade, and finish out of storyboard panels.
- Omit assets that have no safe useful storyboard role. An omitted asset must not leave an empty reference instruction behind.
- Storyboard asset use is for the current planning image only. It does not admit the resulting storyboard as a downstream video reference.

### 8.2.4 Panel Evidence Plan

Keep these five quantities distinct:

```yaml
storyboard_structure_counts:
  shot_count:
  phase_count:
  panel_count:
  board_count: 1
  grid_cell_count:
```

`shot_count` describes edits; `phase_count` describes recognizable states within continuous takes; `panel_count` describes the frozen instants required to prove the structure; `board_count` is fixed to one per approved generation unit; and `grid_cell_count` is layout capacity. No quantity automatically equals another.

After the committed Shot / Phase Spine and before layout, build:

```yaml
panel_evidence_plan:
  count_source: director_locked | shot_spine_derived | phase_sampling
  shot_count:
  phase_count:
  panel_count:
  board_count: 1
  mappings:
    - panel_id:
      maps_to_shot_or_phase:
      proof_obligation:
      frozen_instant:
      camera_carriers:
      state_before:
      state_after:
```

Panel Evidence Plan is the sole internal source of truth for `panel_count`; the Layout Contract copies it exactly. Derive panels in this order:

1. lock or infer the Shot / Phase Spine;
2. list required proof of action, state, information, geography, contact, performance, and camera change;
3. choose one drawable frozen instant for each necessary proof sample;
4. remove only true duplication, never required state evidence;
5. resolve `panel_count` and its provenance;
6. run Board Feasibility;
7. choose grid capacity and blank cells last.

Do not derive panel count from total duration, scene grammar, a preferred grid, or a default number. Do not serialize continuous-take phases as cuts. Counts such as 5, 7, 8, 13, or 20 are all valid when evidence-derived. Eight panels are defective only when provenance is missing, required states are under-sampled, filler was added, the grid drove the count, or director intent was violated.

### 8.2.5 Board Feasibility

One approved generation unit produces exactly one storyboard board. Board series are unsupported.

After panel count is content-derived, verify that equal landscape `16:9` panels, camera carriers, masthead, metadata, gutters, and outer margins remain legible on one landscape `16:9` board. Board pressure may request a Generation-Unit Feasibility review, but it cannot create a split, change panel provenance, or delete critical proof.

A generation-unit split is valid only when a natural content boundary exists and the director explicitly approves it. Each approved child unit then receives its own single board. If the director keeps the original unit, retain one board, preserve all required panels, and report the residual legibility risk assistant-facing; never create a second board or a hidden board batch.

### 8.3 Image-Prompt Beat Rewrite

Rewrite every storyboard panel and keyframe as one drawable frozen instant.

Do not use unresolved temporal sequences such as `begins to`, `then`, `continues`, `ends up`, or multiple incompatible moments in one image.

For each image beat, resolve:

- subject and count;
- pose and action state;
- framing and camera relationship;
- environment and object state;
- relevant continuity;
- exact production purpose.

## 11. Storyboard Stage

Generate a production-safe storyboard prompt that proves structure, geography, blocking, action, and continuity.

Storyboard remains both a formal Framewright stage and the Production Spine's structure-inspection surface. It is a planning view derived from the current approved Spine, not a source of truth, a final-look authority, or automatic runtime authority. This architectural role does not change one generation unit / one board, panel evidence provenance, layout geometry, or the one-initial-generation boundary.

One approved generation unit receives one prompt and one initial board image. Save the resolved prompt first, then generate the initial image exactly once from that saved prompt. Do not create a board series or automatic variants. A failed-generation retry, regeneration after any prompt revision, or extra variant requires fresh user authorization.

Serialize the Storyboard image prompt through the registered GPT Image 2.5 base-create adapter. The adapter may express the approved board contract in model-facing language, but it may not alter panel evidence, count, geometry, title, asset authority, monochrome planning style, or the one-board boundary.

Required opening and layout declaration:

```text
Create a 16:9 production-safe line-only blocking storyboard sheet. Treat every panel as a monochrome line drawing for shot planning, not as a final cinematic image.

LAYOUT CONTRACT:
- Board canvas: one landscape 16:9 storyboard board.
- Grid: [resolved rows] rows x [resolved columns] columns; [resolved panel count] occupied cells; unused cells: [resolved positions], intentionally blank.
- Panels: equal-size landscape 16:9 rectangles only; uniform gutters and outer margins; no portrait, square, strip, merged, or irregular panels.
- BOARD TITLE: render the resolved title value once as the readable top masthead, outside all panels.
- SCENE TITLE and GENERATION UNIT: compact exterior metadata only, outside all panels.

STORYBOARD ASSET BINDINGS:
- [resolved natural-language binding for each relevant supplied visual asset, with its limited storyboard authority]
```

Include resolved:

- `BOARD TITLE`
- `SCENE TITLE`
- `GENERATION UNIT`
- a resolved grid and any intentional blank cells;
- resolved storyboard asset bindings for every relevant supplied visual asset;
- ordered external panel labels;
- shot scale or camera relationship;
- one frozen visible beat per panel;
- continuity and object-state proof;
- only production-relevant annotations.

Storyboard panels must:

- be drawable frozen moments;
- preserve committed order;
- show useful geography and contact;
- avoid final color, lighting, texture, materials, grading, and atmosphere finish;
- contain no unresolved instructional placeholders.

Use the following resolved board organization in every storyboard prompt:

```text
BOARD TITLE: [resolved board title]
SCENE TITLE: [resolved scene title]
GENERATION UNIT: [resolved generation-unit label]

Panel plan:
P01 | SHOT 01 or PHASE 01 | [resolved shot scale or camera relationship] | [resolved concise beat title] — [one resolved frozen drawable visual beat]
P02 | SHOT 02 or PHASE 02 | [resolved shot scale or camera relationship] | [resolved concise beat title] — [one resolved frozen drawable visual beat]
```

The compiler resolves every bracketed field before saving. The title, metadata, panel labels, and any permitted panel headers are exterior sheet organization, not panel-interior text.

Asset bindings must be direct model-facing instructions, not compiler notes. Use natural asset descriptions and limited authority language; omit the section entirely when no supplied asset has a relevant storyboard role.

The storyboard prompt and generated board remain planning-only unless the director later admits the generated image as a structural runtime reference. Generating the board does not itself authorize attachment to a video job.

## 12. Keyframes Stage

Generate keyframe prompts only when Keyframes is the active stage.

Keyframes are shot- or function-scoped production images, never one vague beauty-image pass for an entire scene. Classify every requested block as exactly one role:

```text
look_anchor
Establishes scene-level light, color, material, atmosphere, and image texture without pretending to be a runtime endpoint.

shot_first_frame
Defines the opening composition and state for one named committed shot and is the default runtime candidate for first-frame image-to-video.

endpoint_frame
Defines a specifically locked arrival composition or state only when the director needs endpoint control and the target route can use it.
```

Before authoring blocks, run the `Keyframe Eligibility Gate` over camera-path complexity, blocking complexity, occlusion and contact, topology or object-state change, perspective change, and identity or style risk:

- For a simple locked, subtly handheld, micro push or pull, light orbit, gentle zoom, or focus-led continuous shot, prefer one `shot_first_frame`.
- For a continuous shot with a small number of meaningful major states, a target-documented ordered multi-keyframe route may be recommended. Each anchor owns one state, not a cut or every in-between frame.
- For complex choreography, severe occlusion, large perspective travel, unstable contact, or simultaneous subject and camera complexity, do not add more frames merely to force control. Prefer one first frame plus motion or blockout authority, or request an approved natural split.
- For `edited_sequence_single_generation`, Keyframes remain optional and low-priority; do not use them to encode cuts.
- For `shot_by_shot`, every Keyframe block must support only `active_shot_scope`. No block may describe or bind another shot.

Each block begins:

```text
KEYFRAME_01
```

Each keyframe:

- depicts one resolved frozen instant;
- has a clear downstream job;
- identifies the supported shot, state, transition, identity, object, environment, or look;
- carries final-image color, lighting, texture, material, atmosphere, and composition when relevant;
- preserves count, identity, pose, object state, and geography;
- avoids storyboard sheet language;
- receives an assistant-facing downstream status.

Default Keyframe serialization uses the registered Midjourney V8.2 base-create adapter. GPT Image 2.5 may create a new Keyframe only when the director explicitly selects it. Keep target syntax and reference bindings adapter-owned; Core owns the frozen instant, downstream job, look contract, shot scope, continuity, and reference authority. Save one `prompt_keyframes.txt` per active generation unit, with independently copyable blocks. Under `shot_by_shot`, that file contains only the active shot.

Do not generate generic beauty images with no production function.

Normal keyframes are planning-only until explicitly admitted as active runtime references.

### Shot Plate Exploration

Retain Shot Plate as an optional visual-discovery artifact inside the existing Keyframes / material workflow, not as a fourth stage or a required asset type. A Plate may explore composition, light, atmosphere, spatial depth, or a specific visual relationship before the director decides whether a shot needs a formal Keyframe. Its default creator is Midjourney V8.2; GPT Image 2.5 may create it only when the director explicitly selects that target.

An approved Plate may proceed directly to the selected Video Prompt strategy as a limited runtime reference when its actual required properties and target support are clear. Do not force it through another Keyframe generation, promote it automatically to canonical identity, or assume it is a first frame. If the director assigns it as a `shot_first_frame`, endpoint, or another stronger role, record that explicit role and its denied authority through the normal Material Registry. A Plate that is sufficient for the current job is not incomplete merely because no additional Keyframe was created.

### 12.1 Image Adapter Routing and Clean-Master Edit Loop

Image creation and editing are separate actions. The registered defaults are fixed: Midjourney V8.2 creates Shot Plates and Keyframes; GPT Image 2.5 creates Storyboards. GPT Image 2.5 may instead create a Shot Plate or Keyframe only after explicit target selection. GPT Image 2.5 is the sole registered editor for Storyboards, Shot Plates, and Keyframes. When the active surface exposes an implementation-model selector, its adapter defaults to Sunburst for fidelity-sensitive work and permits Flare only after an explicit speed-priority instruction. A surface-managed ChatGPT Images 2.5 route must not be mislabeled as either API model. Framewright does not register GPT Image 2, Midjourney V7, or a separate Midjourney Edit Model route.

A user instruction such as `modify the current storyboard`, `change this shot plate`, `modify the current keyframe`, or an equivalent bounded edit request explicitly authorizes one GPT Image 2.5 edit attempt for the supplied current scope. Do not turn that request into automatic retries or variants.

For a GPT Image 2.5 editing loop, preserve one immutable `original_master`: the user-uploaded or user-selected clean Storyboard, Shot Plate, or Keyframe that existed before GPT Image 2.5 edits. Maintain a cumulative semantic edit specification containing the still-active approved edits, but render every new candidate directly from `original_master`. Never feed a rejected or previously edited candidate back as the next attempt's pixel source.

```yaml
clean_master_edit:
  original_master:
  cumulative_edit_spec:
  current_attempt_authorized_by:
  base_input: original_master
  candidate_output:
  previous_candidates: disposable
  automatic_retry: false
  based_on_previous_candidate: false
```

Editing intent may accumulate; edited pixels may not accumulate. If the first request changes a coat and a later request also protects the face, re-render from the original master with both requirements. A candidate becomes a deliverable only after user acceptance, but acceptance alone does not replace `original_master`. Reset the master only when the user explicitly says to use a named new image as the new base. Record that reset assistant-facing before another edit.
