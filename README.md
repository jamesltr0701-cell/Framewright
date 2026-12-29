# Framewright

<p align="center"><img src="docs/public-release/assets/framewright-hero-banner.png" alt="Framewright — Shot design and prompt compilation" width="100%"></p>

[Wright Family](https://github.com/jamesltr0701-cell/Wright-Family)　·　[简体中文](README.zh-CN.md)

> A director-steered, asset-aware, intent-preserving cinematic compiler for AI filmmaking.

## Try a scene

```text
$framewright Plan the handoff in three shots. Keep 407 hidden until the clerk turns the tag. Show me the cut points before writing video prompts.
```

**You direct. Framewright compiles.**

Framewright turns approved director intent, production assets, and shot decisions into structured storyboard, Shot Plate, Keyframe, and video-generation prompts. It keeps the director's creative authority intact: story, blocking, performance, framing, aesthetics, and final production decisions remain human decisions.

Framewright is not a one-click filmmaking system and it is not an autonomous AI director. It is a production tool for translating a resolved creative direction into clear, model-facing artifacts.

**v5.6.1** · Codex Skill · Source available

**[v5.6.1](versions/iterations/framewright-v5.6.1-release-report.md)** keeps the [first grouping proposal](skill/framewright/references/gu-planning.md) separate from later timing and review. Every production step verifies its prerequisites. Reopening a proposal or verifying a review leaves the project unchanged.

**[v5.6.0](versions/iterations/framewright-v5.6.0-release-report.md)** adds [scene-first generation planning](skill/framewright/references/gu-planning.md). Group compatible location references, rehearse duration and preserve approved boundaries. Production intake and the compiler both recheck the chosen unit.

**[v5.5.0](versions/iterations/framewright-v5.5.0-release-report.md)** requires [director intake](skill/framewright/references/craft/camera-motion.md#visible-handheld-on-the-first-draft) before every video draft. The same project instruction follows each take through the [offline compiler handoff](skill/framewright/references/review.md). The six video routes are unchanged.

**[v5.2.2](versions/iterations/framewright-v5.2.2-release-report.md)** tests whether a scene can stay together before splitting a generation. It protects the timing of locked cuts and adds Kling 4.5 Preview alongside Kling 4.0 Standard.

**[v5.2.1](versions/iterations/framewright-v5.2.1-release-report.md)** checks when the audience learns a fact, whether an exchange reads across the cut and where the editor needs extra frames. It scopes character references and separates generated cues from work reserved for post.

**[v5.2.0](versions/iterations/framewright-v5.2.0-release-report.md)** preserves permissions per decision, separates edit positions from generated takes and checks that the requested route matches its review. See the [review checklist](testing/next-local/scoped_work.md). Install the whole package including the [image](skill/framewright/references/image-stages.md) and [verification](skill/framewright/references/review.md) chapters.

**[v5.1.0](versions/iterations/framewright-v5.1.0-release-report.md)** adds HappyWan Standard and checks approved camera passages, shot-specific movement or stillness, retry controls and Seedance canvas handoffs. See the [production replay](testing/next-local/production_replay.md).

## What is Framewright?

Most prompt workflows begin with syntax. Framewright begins with a director's approved reading of a scene.

It organizes intent, assets, shot decisions, continuity, and reference authority into a recoverable Production Spine. From that shared state, it compiles one active stage at a time into a storyboard, Shot Plate, Keyframe, or video-generation prompt. The output is structured enough to use in production while leaving room for the filmmaker's judgment.

**v5.0.0** streamlines shot planning, preserves approved camera behavior in the shot that carries it, and builds local revisions directly from approved prompt text. When an active project or director Profile specifies a visual style, each applicable live-action generation unit opens its goal with that style and how the shot shows it. A directed camera setup keeps its assigned role. See the [release notes](versions/iterations/framewright-v5.0.0-release-report.md).

In v4.2, material performance keeps its trigger, visible emotional process, and aftermath through prompt compilation. Framewright can devise low-risk bodily detail within approved character meaning, and can add a specific brief vocal response when the director has granted that scope. The release validates prompt behavior; it does not claim a measured improvement in generated video quality.

The v4.2.1 patch strengthens source-to-prompt checks for scoped performance changes and camera returns, preserves directed voice placement and lip synchronization, and supports validation from a standalone Skill installation. Prompt checks do not establish generated-video quality or long-term reliability.

The **v4.2.2 release** adds selective blocking establishment: a retained establishing view when suitable, an explicitly accepted removable setup when needed, and explicit reference transfer for separate generations. It preserves approved shot structure, withheld information, state handoffs, and generated-versus-retained timing. v4.2.1 remains the complete rollback release. [Validation and limits](versions/iterations/framewright-v4.2.2-blocking-establishment-release-report.md) cover planning behavior; improved generated-video continuity has not been measured.

The same-version [opening-anchor correction](versions/iterations/framewright-v4.2.2-opening-anchor-correction.md) requires a needed generated blocking anchor to be the first shot of each applicable generation unit. A later wide shot can re-establish changed positions but cannot replace the opening baseline. This correction carries forward into v4.2.3; the original `v4.2.2` tag remains preserved.

The **v4.2.3 release** adds Kling 4.0 Standard prompt compilation and support for explicitly selected director profiles. It retains the existing blocking rules. See [validation and limits](versions/iterations/framewright-v4.2.3-kling-profile-release-report.md).

The **v4.2.4 patch** recommends a concrete treatment when an open shot choice changes what viewers learn, notice, or feel. It grounds performance cues in the established dramatic intent. The update was reviewed with shot-planning examples and regression checks.

The **v4.2.5 patch** derives each camera view from the approved fixed-position arrangement and rechecks spatial continuity when the view reverses or widens. It keeps blocking establishment selective. [Validation and limits](versions/iterations/framewright-v4.2.5-spatial-continuity-release-report.md) distinguish source-text checks from geometric review and generated-video results.

The **v4.2.6 patch** brings Framewright into the first textual shot plan. It estimates playable time, keeps feasible continuous scenes together, and checks the cut between retained shots when a scene spans separate generations. Prompt prose defaults to Chinese, with the director's selected language and locked text preserved. See the [release notes and validation](versions/iterations/framewright-v4.2.6-shot-planning-release-report.md).

The **v4.2.7 patch** lets one approved dialogue recording drive wording, delivery, timing, and each character's voice on Seedance 2.5 Omni Reference. The first shot plan also places visible body actions against the speaking or listening beat that motivates them. See the [release notes and validation](versions/iterations/framewright-v4.2.7-recorded-dialogue-release-report.md).

## You direct. Framewright compiles.

| You decide | Framewright handles |
| --- | --- |
| Story and meaning | Intent preservation |
| Blocking and performance | Production-state organization |
| Shot design and framing | Reference authority |
| Aesthetic choices | Continuity checks |
| Final production decisions | Prompt compilation and target-model adaptation |

The compiler can clarify, organize, and serialize a decision. It does not become the author of that decision.

## How it works

Framewright does not treat production artifacts as a forced funnel. A single approved Production Spine can be compiled into the artifact needed at the current stage, while the stages remain independent.

<p align="center"><img src="docs/public-release/assets/framewright-workflow-diagram.svg" alt="Approved director intent, production assets, and shot decisions enter the central Production Spine, which branches independently to Storyboard, Shot Plate, Keyframe, and Video Prompt; Video Prompt continues to Target Adapter. One active stage at a time." width="100%"></p>

Completing one stage may inform a later stage, but it never starts that stage automatically. The target adapter serializes an approved prompt for a model; it does not direct the scene.

## Current model routes

These are the registered Framewright 5.6.1 routes. Select a listed route for the active artifact and operation.

### Image

| Artifact | Default create | Alternative create | Edit |
| --- | --- | --- | --- |
| Storyboard | GPT Image 2.5 | — | GPT Image 2.5 |
| Shot Plate | Midjourney V8.2 | GPT Image 2.5 | GPT Image 2.5 |
| Keyframe | Midjourney V8.2 | GPT Image 2.5 | GPT Image 2.5 |

When the active surface exposes an implementation-model selector, the GPT Image 2.5 route uses Sunburst by default for fidelity-sensitive production assets and precise edits. Flare is an explicit speed-priority option inside the same adapter family, not a second Framewright workflow. A surface-managed ChatGPT Images 2.5 route remains labeled as surface-managed rather than being falsely identified as either API model.

### Video

| Artifact | Supported target routes |
| --- | --- |
| Video Prompt | Seedance 2.0 · Seedance 2.5 · MiniMax H3 · Kling 4.0 Standard · [Kling 4.5 Preview](skill/framewright/references/runtime_profiles/kling_4_5_preview.md) · [HappyWan Standard](skill/framewright/references/runtime_profiles/happywan.md) |

Framewright compiles prompts for these registered routes. It does not bundle or require an external Seedance skill pack.

The [Kling 4.0 adapter](skill/framewright/references/runtime_profiles/kling_4_0.md) covers the official Standard web workflow: Omni Reference generation/editing and the separate Keyframes entry. Flash and API integrations are not registered. Entry compatibility, shared video quotas and voice-profile bindings are checked; text validation does not establish generated-video quality.

For `$framewright` with **Kling 4.5 Preview**, select the official web Keyframes entry. Start with text alone, one first frame or first and last frames. The [Preview guide](https://kling.ai/feature/kling-4-5-preview) covers 3–45 seconds, 480p Draft, 1080p and a 16,000-token prompt limit. Use a different approved route if the job requires Omni Reference, intermediate frames or recorded audio input.

## Optional director profile

Keep your director profile outside the Framewright package. Select it in your request or project rules. Framewright applies the selected preferences to open choices and respects instructions and shots you have already approved.

Example request — `$framewright Use the director profile selected by this project and write a Kling 4.0 prompt for this scene.`

## Quick Start

1. Install `skill/framewright/` as a Codex Skill.
2. Invoke it with `$framewright`.
3. Give it a scene, screenplay fragment, or visual brief.
4. Resolve the director intent and production reading.
5. Choose one active stage and compile it.

Start with the result you need now. Learn the deeper Production Spine structure as your project becomes more complex.

## Personal by design

Framewright grew out of my own filmmaking practice. It is not intended to define a universal way to make films with AI.

Use it as-is, study its logic, or adapt its defaults, adapters, and heuristics to fit the way you direct. Treat it less like a standard and more like a tuned instrument.

## Design principles

- The director stays in control.
- Intent comes before syntax.
- One active stage runs at a time.
- Assets carry explicit authority.
- The compiler should know when to stop.
- Model-specific adapters serialize; they do not direct.

## Installation

Install the current Skill from the [`skill/framewright/`](skill/framewright/) directory, or from the [Framewright `main` branch on GitHub](https://github.com/jamesltr0701-cell/framewright/tree/main/skill/framewright).

After installation, invoke the Skill explicitly with `$framewright`.

## Repository structure

- [`skill/framewright/`](skill/framewright/) — installable Codex Skill
- [`skill/framewright/references/framewright.md`](skill/framewright/references/framewright.md) — authoritative Framewright specification
- [`skill/framewright/references/runtime_profiles/`](skill/framewright/references/runtime_profiles/) — target-versioned Video Prompt adapters
- [`skill/framewright/references/keyframe_profiles/`](skill/framewright/references/keyframe_profiles/) — image creation and editing adapters
- [`skill/framewright/references/craft/`](skill/framewright/references/craft/) — on-demand camera, identity/material, light/sound, and repair guidance
- [`versions/releases/`](versions/releases/) — immutable, version-numbered release snapshots
- [`versions/iterations/`](versions/iterations/) — preserved development iterations
- [`versions/beta/`](versions/beta/) — preserved historical beta experiments
- [`docs/product-vision.md`](docs/product-vision.md) — clean-room product evaluation brief

## Versioning and development

GitHub `main` is the source of truth for the synchronized current release. The [editable Core](skill/framewright/references/framewright.md) matches the [v5.6.1 archive with linked chapters](versions/releases/framewright-v5.6.1/framewright.md). The [previous v5.2.2 archive](versions/releases/framewright-v5.2.2/framewright.md) remains available. The [v5.2.1 archive](versions/releases/framewright-v5.2.1/framewright.md) remains available. The [v5.2.0 archive](versions/releases/framewright-v5.2.0/framewright.md) remains available. The [v5.1.0 snapshot](versions/releases/framewright-v5.1.0.md) remains available. The [v5.0.0 snapshot](versions/releases/framewright-v5.0.0.md) includes the Profile correction. The [initial v5.0.0 Core](versions/releases/framewright-v5.0.0-initial.md) remains available. The [v4.2.7 snapshot](versions/releases/framewright-v4.2.7.md) preserves an earlier release. The archive includes the [4.2.6 snapshot](versions/releases/framewright-v4.2.6.md), the [4.2.5 snapshot](versions/releases/framewright-v4.2.5.md), the [4.2.4 snapshot](versions/releases/framewright-v4.2.4.md), the [4.2.3 snapshot](versions/releases/framewright-v4.2.3.md), the corrected [4.2.2 snapshot](versions/releases/framewright-v4.2.2.md), and the [initial 4.2.2 snapshot](versions/releases/framewright-v4.2.2-initial.md). The original `v4.2.2` tag preserves the pre-correction release. The `v4.2.1` tag preserves the complete earlier Skill, including its adapters and validator.

Promoted releases preserve older snapshots. Experimental candidates may remain isolated on local branches and do not become stable releases until separately approved. Desktop mirror and local-install synchronization are maintainer concerns; they do not change the public Skill interface.

## License, attribution, and third-party notices

Framewright is **source available**, not “open source” in the OSI sense. The proposed license for original Framewright material is the Apache License 2.0 with the Commons Clause License Condition v1.0. It is intended to keep Framewright free to use, study, modify, fork, and integrate into a larger creative workflow, while restricting the sale of Framewright itself or a product or service whose value derives entirely or substantially from Framewright's functionality.

The license and attribution files in this release package are drafts for human legal review and are not legal advice:

- [`LICENSE`](LICENSE) — proposed Apache 2.0 + Commons Clause terms for original Framewright material
- [`NOTICE`](NOTICE) — Framewright authorship and redistribution attribution
- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — required notice for identified adapted MIT material

Redistributing the Framewright source or Skill should preserve the project attribution and applicable notices. Using Framewright to make a film, advertisement, or other creative work does not require Tairan Li to be credited in the final work's credits.

Certain third-party adapted materials remain subject to their original licenses. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and the related [craft provenance record](skill/framewright/references/craft/PROVENANCE.md).

Release-presentation structure, briefs, and the final readiness checklist live in [`docs/public-release/`](docs/public-release/).
