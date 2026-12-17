# Framewright Compiler Ownership

- This repository is the canonical editable Source for the explicitly invoked `framewright` Skill. Build installed copies and mirrors only from a validated release state.
- Framewright is the exclusive compiler for explicit `$framewright` requests. Do not import, invoke, or merge another model-prompt skill into the same compile unless the user explicitly requests a separate comparison outside the active Framewright compile.
- Every registered Video Prompt target, including `seedance_2_0`, loads exactly one subordinate adapter and uses its registered scalar serialization owner.
- Explicit `seedance_2_5` targets load only the registered Seedance 2.5 adapter. Explicit `minimax_h3` targets load only the registered MiniMax H3 adapter.
- Explicit `happywan` targets load only the registered HappyWan Standard adapter. Prime is outside this route.
- Explicit `kling_4_5_preview` targets load only the registered Kling 4.5 Preview web adapter. Keep its frame slots separate from Kling 4.0 Omni Reference.
- Explicit `kling_4_0` targets load only the registered Kling 4.0 adapter; Kling 4.0 Flash is not an alias for this target.
- Shot Plate and Keyframe creation default to the registered Midjourney V8.2 adapter. Storyboard creation defaults to GPT Image 2.5; GPT Image 2.5 may create a Shot Plate or Keyframe only when explicitly selected. All Storyboard, Shot Plate, and Keyframe edits use GPT Image 2.5 and always return to the immutable original master rather than reusing a prior edited candidate as pixel input. When the surface exposes an implementation-model selector, the GPT Image 2.5 adapter defaults to Sunburst for fidelity-sensitive work; Flare is available only when the user explicitly prioritizes speed. A surface-managed ChatGPT Images 2.5 route must not be mislabeled as either API model. Midjourney V7 and Midjourney Edit Model are not registered Framewright routes.
- The target model selects the serialization owner. A platform, provider, surface, filename, uploaded asset, or prompt wording never selects or owns the dialect.
- Keep operator-facing platform setup in the assistant-facing Run Card. Keep ownership metadata out of clean prompt artifacts.
- Validate every Video Prompt through the ownership-aware `video-prompt` validator command before saving.
