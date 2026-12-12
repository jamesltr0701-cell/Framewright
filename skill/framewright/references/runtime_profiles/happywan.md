---
profile_name: "Framewright HappyWan Standard Runtime Profile"
profile_version: "0.1.0"
profile_role: "subordinate_video_prompt_adapter"
target_model: "happywan"
overflow_language_strategy: "lossless_zh_payload"
---

# HappyWan Standard

Select only for an explicit HappyWan / Happy Wan Standard request. Prime has its own model ID and is outside this adapter. Core owns the approved plan, unit boundaries and material authority. This adapter writes one Chinese prompt by default. Load no external prompt-writing skill.

## From an approved shot to a prompt

Open the first visual sentence of each applicable live-action unit with the selected Profile look and one visible way this shot achieves it. Preserve fixed frames, aerials, graphics and mixed-unit scope. With no applicable look, start with the approved scene or change. State who is where, what changes first, what the camera can see and what remains visible at the end. Use plain prose. No invented model headings are required.

For an edited sequence, distinguish each approved cut from movement within a shot. For a continuous take, identify the action that motivates the camera and its landing. A longer scene may use ranges for the approved beats, such as an entrance, a discovery and the reaction. Derive durations from action, delivery and edit handles. Never fill 45 seconds by stretching a short scene, inserting cuts or joining approved units.

Bind each reference to the detail it supplies. A blocking rehearsal may control paths and timing while the cast photos control identity. Say which background, pose or temporary surface to disregard when it could contaminate the shot. For an admitted storyboard, specify panel order and where cuts actually occur. For a sound cue, attach the speaker or source, event and timing to the relevant action. Preserve silence and approved text. If a performance recording owns delivery, do not add a polished transcript. Audio reference alone does not establish sample-exact voice or lip sync. Core currently qualifies the locked recorded-dialogue contract only for Seedance 2.5 Omni Reference. Return an unresolved exact-performance requirement to the director; never silently downgrade it to voice inspiration.

Example of an opening for a scene with an observational Profile and an approved continuous camera move:

> 贴身纪实手持。售票员弯腰去够落在窗台下的票，镜头随他的肩膀降到台沿以下；他的手停住，画面也停在票角露出的那一刻。窗外的脚步声继续，屋里无人说话。

## Input routes

| Route | How the prompt uses the inputs |
| --- | --- |
| Text only | Describe the image, motion and sound without reference labels. |
| First / last / first and last | Describe motion away from the first state or into the last. With both, protect the transition between them. Keep frame inputs separate from the reference pool. |
| Multimodal reference | Bind only admitted images, video and audio, by type and order. The API uses references such as 图1, 视频1 and 音频1. For LibTV keep a Run Card mapping from each admitted asset and its role to the actual node. In the canvas handoff use the real node mentions and links so the service resolves numbering. Keep transport placeholders outside the saved model-facing prose. |
| Whole-video edit | Identify the source video, requested change, scope, and what stays. Keep source timing. Core's verbatim local prompt revision is a different operation. |
| Extend | Identify the source video, authorized direction, boundary state, continuing motion/sound and new end state. On LibTV use adaptive aspect. Never imply a physically seamless join is guaranteed. |

## Limits and operator setup

The standard model supports generated durations from 2 to 45 seconds and up to 1080p. The API allows up to 50 reference images, 10 videos and 10 audio clips; the reference videos together may total up to 45 seconds, and the audio clips separately may total up to 45 seconds. Check the active surface before upload. Preserve the Core planning rhythm. Use 45 seconds only for a scene that needs it.

LibTV's read-only standard-model contract on 2026-12-10 offered 2–45 seconds (default 5) on generate, interpolate, reference and extend, and source timing on edit. The frame schemas exposed one start frame or a start/end pair. A tail-only API route needs independent surface confirmation on LibTV. Both LibTV and the API list a 25,000-character prompt ceiling. The API can truncate excess text. Keep Core's normal 10,000-character working budget unless a larger verified budget is selected; honor a smaller director or surface budget. Keep resolution, duration setting, audio switch, uploads and any unverified surface support in the Run Card.

## Pre-save check

Use the registered owner with `video-prompt`, its required compiler sources and the current Core trace. Include a `happywan` mapping with `route` (text, first, last, first_last, reference, edit or extend), `input_roles` (one entry per input) and `duration_seconds` (planned whole seconds or `source` for edit). Use the provider role names from the input table: `first_frame`, `last_frame`, `reference_image`, `reference_video`, `reference_audio`. Place an explicit working character budget in the trace and pass the matching `--character-limit` when changing it. Apply Core source review when required. The check covers declared roles, counts, duration and prompt ownership. It cannot confirm actual attachments, render timing or image quality.

## Evidence

- [HappyWan official user manual](https://alidocs.dingtalk.com/i/nodes/gvNG4YZ7Jnxop15OCoMx7Ye7W2LD0oRE), linked as “提示词与创作技巧” by the [product homepage](https://www.happywan.cn/). Manual contents were cross-checked through the [public reproduction](https://www.dreamto.ai/zh-CN/happywan/guide).
- [Alibaba Cloud model card](https://help.aliyun.com/zh/model-studio/happywan) and [API reference with worked examples](https://help.aliyun.com/zh/model-studio/happywan-video-generation-api-reference). Use the model documentation for capability and the active platform contract for available controls.
