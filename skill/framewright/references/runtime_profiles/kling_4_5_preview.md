---
profile_name: "Framewright Kling 4.5 Preview Runtime Profile"
profile_version: "0.1.0"
profile_role: "subordinate_video_prompt_adapter"
target_model: "Kling 4.5 Preview"
maximum_declared_duration_seconds: 45
prompt_token_limit: 16000
overflow_language_strategy: "lossless_zh_payload"
verified_surface: "Kling web Video Generation / Keyframes"
source_checked: "2026-12-17"
---

# Kling 4.5 Preview

## Scope and admission

Read this adapter for an explicitly selected Kling 4.5 Preview or 可灵 4.5 预览版 target. Confirm a bare version if the Preview choice is unclear. Use `kling_4_5_preview` as target, adapter ID and profile contract, with `framewright_adapter_kling_4_5_preview` as sole owner. Use the approved Core job and its exact editorial order. The 45-second ceiling does not change an approved boundary. A long scene still needs time for its performance, holds and cut room.

This route qualifies the official web Video Generation workspace in Keyframes mode. A different provider, LibTV or API needs its actual controls verified separately. Enterprise Precision Mode is outside the web contract. Do not inherit Kling 4.0 or Flash controls.

| Approved input | Web slots | What to describe |
|---|---|---|
| Text | Leave both empty | Establish identities, positions, opening action and the intended change. |
| Opening image | First frame | Start from the visible state. Specify the first movement, its trigger, camera response and result. |
| Two endpoints | First frame then Last frame | Give a physically playable path between states. Preserve the approved cuts or continuous movement and any final hold. |

An uploaded image fixes a boundary only within its approved authority. A costume card or pose reference has no automatic first-frame status. Do not promote a storyboard, pack references into a collage or invent a lead-in. Keyframes here describes the video workspace. It does not request an image stage.

A last-only image, intermediate frame, Omni input, voice profile, reference audio or video, edit base or extension is unsupported on this route. When an approved requirement depends on one, identify the affected beat and the authority that would be lost. Offer an approved endpoint workflow or a separately qualified target for the director to choose. Do not silently convert a recorded performance into scripted dialogue. Independent planning and approved post-only sound can continue.

## Clean prompt

- Default to Chinese unless directed otherwise. Open with the approved visual goal and its visible execution when Core §13.1 calls for it. Describe the actual scene without upload instructions, slot labels, numbered asset mentions, workflow commentary or settings.
- For an edited sequence, write the shots in viewing order. Mark each cut in ordinary prose, then give the new viewpoint, the action phase it receives and what it reveals. A camera reframe inside a shot remains a move. Do not leave a locked shot order to automatic expansion.
- For a continuous shot, describe the uninterrupted change in the subject, camera and background. Keep intentional stillness. With two frames, articulate how the body reaches its final support, where the lens lands and what must stay visible between them. Flag impossible interpolation before compilation.
- Preserve the approved timing. Prefer relative action cues unless the direction or sync calls for precise times. Keep the signed-off wording, speaker, language, accent and turn timing of authorized generated speech. Respect silence and post assignments. Carry scene sound through the cut where needed. Core's no-music default holds.
- If length is tight, preserve physical proof, information order, camera behavior, continuity, sound and locked words under §8.7. Treat 16,000 tokens as a ceiling. Do not estimate a pass from a character count.

## Operator Run Card

Keep the chosen output and measured constraints outside the prompt. Set whole seconds from 3 through 45. Use Auto, 21:9, 16:9, 4:3, 1:1, 3:4 or 9:16. Check availability of 480p Draft or 1080p for the account. Draft consumes credits. A draft, a second sample and a final render each require scoped authorization. Never auto-promote. Before a requested final from a draft, verify the actual selected take, available upgrade control and cost.

Show the two slot assignments as applicable, with material locator, version, responsibility and exclusions. Each image must fit 30 MB and a width/height of 0.4 to 2.5. Report missing media measurements or unknown token count. Verify them at the surface before claiming the input fits. A local pass cannot certify account access, cost, timing or visual adherence.

## Validation

Use the Core trace with the exact final prompt, current Core version, explicit target, owner and adapter. The following qualification is for a first-frame example. For text alone use `input_bindings: []`. For both frames append an image with role `last_frame`. Use nonempty text for each key and authority. Omit unknown measurements. Supply `prompt_token_count` only when measured for this exact text by a trusted Kling counter.

```yaml
target_model: kling_4_5_preview
serialization_owner: framewright_adapter_kling_4_5_preview
adapter_id: kling_4_5_preview
adapter_profile_contract: kling_4_5_preview
kling45_preview:
  explicit_target_selection: true
  entry: keyframes
  task: generate
  duration_seconds: 12
  resolution: 480p_draft
  aspect_ratio: "9:16"
  input_bindings:
    - kind: image
      role: first_frame
      material_key: doorway_opening_v1
      allowed_authority: opening position and lighting
      denied_authority: later pose and camera movement
      size_mb: 4.2
      aspect_ratio: 0.5625
```

Use `480p_draft` or `1080p` in the trace. Validate the actual file through `video-prompt --target-model kling_4_5_preview --serialization-owner framewright_adapter_kling_4_5_preview --adapter-id kling_4_5_preview --profile-contract kling_4_5_preview --trace TRACE.json` with the prompt path, registered compiler sources and any Core evidence flags. An explicit `--character-limit` adds an independent text constraint.

The [official workspace guide and FAQ](https://kling.ai/feature/kling-4-5-preview) document the frame slots, prompt strategy, limits and account distinctions. The [release notes](https://kling.ai/release-note/release-notes/Kling_4_5_Preview) describe Draft and final output.
