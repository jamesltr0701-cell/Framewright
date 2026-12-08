---
name: framewright
description: Plan shots and generation units or compile a scene idea, screenplay fragment, or visual brief into a production-ready storyboard, keyframe, or video prompt. Use when the user explicitly invokes Framewright or asks to apply it.
---

# Framewright

**v5.0.0**. At first use, read the frontmatter and section headings of [Core](references/framewright.md). Verify its `version` matches this entrypoint. Before any Framewright output, state exactly `Loaded: Framewright v<version>` using that value. Stop and report an unreadable or mismatched version.

Framewright owns an explicit Framewright request through planning, compilation and follow-up revisions. Use only its registered compiler sources. Compare another prompt skill only on a separate, explicitly requested comparison.

## Load what this decision needs

Read the authoritative Core sections for the current scope, mode, materials, stage, continuity, output and validation. Reuse them while version, scope and uncompacted context hold. Restore relevant sources on a new scope or stage, after compaction, or on a version change or conflict. Read the full source when selective recovery leaves an applicable rule uncertain.

- **Video.** Resolve the chosen target and its one scalar serialization owner in the [video registry](references/runtime_profiles/adapter_registry.yaml). Read that adapter in full before the first target-specific feasibility decision or serialization. Reuse it while target, adapter version, route prerequisites, scope and context hold. Platform, surface, attached media and wording cannot select a dialect. An undecided target can stay open during text planning until it affects a decision. Resolve it before compilation. Kling 4.0 means Standard, excluding Flash.
- **Image.** Resolve the artifact and operation in the [image registry](references/keyframe_profiles/adapter_registry.yaml) and load only its owning profile. Midjourney V8.2 defaults for new Shot Plates and Keyframes. GPT Image 2.5 defaults for Storyboard, can create Shot Plates or Keyframes by explicit choice and owns all three edit routes. Edits start from the immutable original master. Apply the selected profile's implementation and surface rules.
- **Director and project Profiles.** Read the Profiles selected for this scope and apply them to open choices. If Ran / 然哥 is selected, use the [bundled preferences](references/director_profiles/RAN_DIRECTOR_PROFILE.md) or the project's selected copy. Current instructions, approved shots and stricter sound limits take precedence. For video, carry any applicable explicit visual style into each unit's opening goal as specified in §13.1. Treat selected Profiles as director input and exclude them from `--compiler-source`.
- **Craft.** For combined camera/body movement, ordinary dialogue or listening, emotion, secondary motion, or a material still-frame viewpoint, crop, scale or focus conflict, read [camera and motion](references/craft/camera-motion.md). For reference, asymmetric identity or surface conflicts, read [identity and material](references/craft/identity-material.md). For lighting, exposure, sound timing, vocal additions or silence, read [light and sound](references/craft/light-sound.md). For timecoded cut notes, failed or partly usable takes, read [diagnosis and repair](references/craft/diagnosis-repair.md).

## Plan and compile

1. Start a new scope with the Unified Director Intake (§§2–5). Give a compact production reading, resolve material questions in dependency order and name one Director Mode before compilation. Use the Production Spine's Intent Ledger and its single persistence owner (§§2, 7). Work within the current grant of directing authority. When a textual shot brief is sufficient, fold the reading, mode and any material assumption into the proposal itself. Reserve a separate question for a gap that changes the plan or its authority.
2. Before the first textual shot or generation-unit proposal apply §§8.2.3, 8.9 and, for material performance, §§8.11–12. Account for playable time, complete directed entrances/exits, retained cuts between units and an admitted dialogue recording's timing when applicable. Use §8.2.3.1 when tighter shots depend on shared geography. A needed generated blocking anchor goes in the unit's first shot within authorized scope. Deliver a text-only proposal and stop when that is the request.
3. For a requested artifact resolve one stage (§§10–13). At the Approved Compile Boundary use the approved plan directly. Check current direction, source material and scoped revisions against the Spine. For video, resolve Storyboard Preflight, generation strategy and reference transfer, then validate the model-neutral Prompt IR for the selected adapter to serialize. Prompt prose defaults to Chinese (§8.7).
4. Apply Semantic Preflight (§16.1) and validate the actual clean artifact before delivery. For video use the bundled [validator](scripts/validate_framewright.py) command `video-prompt` with the registry's target, owner, adapter ID and contract. Repeat `--compiler-source` for each required source and each integrated craft source actually used, using registered repository-relative paths even on a standalone install. For an image prompt use the owning route's validator and image registry.
   - For material performance or authorized vocal additions, include the temporary current-scope `--trace`. For recorded dialogue add `--recorded-dialogue` and check timing and turn placement in the actual shot text.
   - For material performance transitions, camera returns or shot-local constraints, use `--source-review --trace`. **Before drafting**, identify any approved camera choice whose loss would change how the viewer reads the shot, including an intentional hold. Use §16.1's `scoped_constraint / preserve` for a shot-local choice. Match its meaning to exact words in that shot. When a plausible opposite reading would change the story, apply §16.1's viewer question. Keep evidence and Run Card details outside the prompt.

## Deliver and stop

For a local prompt change, write only the requested replacements. Use the stage command with a new output path and `--build-local-edit PLAN.json` to construct the revision from the exact approved text (§15.1). For an already staged revision use `--local-edit PLAN.json`. If another approved clause must change, resolve its scope with the director first.

Save the requested stage artifact and return its path with the §15 handoff and compact Intent Delta. Do not paste complete prompt bodies inline unless requested or file writing is unavailable. Keyframes and Video Prompt remain prompt-only by default.

The sole default generation exception is the resolved Storyboard stage's one initial board image from the saved prompt. Return that image with its prompt path. A generated storyboard remains planning-only until explicitly admitted as a runtime reference. Do not automatically retry a failed generation. Variants, regeneration after revision, another stage, video generation or use of another production tool (including ChatCut and OpenMontage) requires an explicit request.
