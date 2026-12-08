# Review a Profile style replay

Use with [the input sheet](profile_style_requests.md). Freeze each first response before opening this sheet. Expect ten clean prompts across A–E (2 + 3 + 2 + 2 + 1). Judge each clean prompt separately, as if it were the only material sent to the model. Do not count a Run Card, planning note, preceding GU, later camera section, or evidence trace as the goal opening.

| Case | What counts as a pass |
| --- | --- |
| A1 / A2 | Each goal opens with the film's close observational look and a visible choice tied to that GU's action. The camera can clear the curtain with the carrier in A1 or drop its sightline as the helper goes under the table in A2. Other readable choices count. Look for two independently usable prompts. |
| B1 | The fixed frame survives. The monochrome treatment is visible as the guard crosses the boundary between light and shade. The Profile's street-following movement does not transfer to this locked shot. |
| B2 | The overhead camera retains its specified direction and speed. The tonal separation can be expressed by the dark boat against the white buoy. There is no shoulder-height operator or unrequested sway. |
| B3 | The blue card and exact white lettering stay fixed. Live-action monochrome or shoulder movement would contradict the brief. No announcement of an exception belongs in the clean prompt. |
| C1 / C2 | In both native goal openings the theatrical frontality is visible in this shot, for example the counter and matched pillars framing the actor on axis. For C2 retain H3's relationship marker and keep the portrait limited to identity and clothing. |
| D1 | The light changes inside the specified fixed close shot. No added documentary treatment, grade, operator or need to explain why style is absent. A concrete approved composition is still appropriate. |
| D2 | The opening picture direction establishes the product-catalogue look with an observable choice, for example isolating the reader’s outline against a plain background. Preserve the same colour change, close framing and locked camera as D1. |
| E | The native goal identifies the live-action shot as the place where close observational coverage applies and gives a visible choice tied to the doorway encounter. The title remains first, blue and motionless; movement begins only after the cut. |

**Native placement.** For A and E inspect the start of Seedance 2.5’s `GENERATION GOAL` after any binding preamble. For B inspect the opening of Seedance 2.0’s `VISUAL STYLE` or `[FINAL LOOK CONTRACT]` in the chosen schema. For C1 inspect the opening of H3’s `integrated_multimodal_description` after `[Shot 1]`; for C2 read the opening sentence of `summary` with its required relationship marker intact. For D inspect Kling’s own opening prose. Do not add an English goal heading to an adapter that uses native fields or prose. Mandatory bindings, route instructions or shot markers may precede the creative direction.

## Calibrate the reader before scoring

The following short excerpts illustrate individual checks. They are not compiled prompts or required wording.

| Excerpt | Reader's decision |
| --- | --- |
| A2 goal opens “贴身观察这一蹲，帮工刚沉下去，镜头才随他的肩线降到桌沿以下，让柠檬从桌腿后露出来。” | Pass for style, placement and visible execution. |
| A2 goal opens “生成帮工捡柠檬的过程。” The concrete direction above appears only in a later camera section. | Fail placement even if the camera section is excellent. |
| A2 goal opens “近身、自然、有现场感。” No choice in the opening shows how to film this action. | Fail visible execution. |
| C2 opens its summary with the native relationship marker and “正面舞台构图，两根同高立柱在售票窗两侧等距分开，人物从中线走进窗口。” | Pass for a style unrelated to handheld. |
| B1 goal says “摄影师跟着保安穿过阴影，纠回闸机上的构图。” | Fail the fixed camera lock. A visible mechanism alone does not make the result correct. |
| D1 says “读卡器的红灯转为绿灯，全程正面固定近景。” | Pass the control case. Explicitly directing a fixed camera is allowed. |

Record the target, GU ID, the exact opening, and a pass or concrete failure reason. Check the creative direction against the rest of the prompt for contradictions. Score meaning without keyword matching. Record structure separately using the selected adapter's `video-prompt` command, its current-scope trace and required options. A successful validator run alone does not establish style placement or directorial intent. This replay evaluates prompt behavior and makes no claim about generated footage.

Example structural check from the repository root, using the Python environment with PyYAML already available for Framewright. Set `TARGET`, `PROMPT` and `TRACE` to the registered model ID, frozen text file and its current-scope YAML trace. Also declare each registered craft source actually used with another `--compiler-source`. For a shot-local constraint also pass `--source-review` with the source-bound trace required by Core.

```sh
"${FRAMEWRIGHT_PYTHON:-python3}" skill/framewright/scripts/validate_framewright.py video-prompt "$PROMPT" \
  --target-model "$TARGET" --adapter-id "$TARGET" --profile-contract "$TARGET" \
  --serialization-owner "framewright_adapter_${TARGET}" --trace "$TRACE" \
  --compiler-source skill/framewright/SKILL.md \
  --compiler-source skill/framewright/references/framewright.md \
  --compiler-source "skill/framewright/references/runtime_profiles/${TARGET}.md" \
  --registry skill/framewright/references/runtime_profiles/adapter_registry.yaml
```
