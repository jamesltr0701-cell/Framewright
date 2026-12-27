# Camera, action, and performance — Framewright craft reference

Read the relevant section for integrated camera movement, performance or still-image optics (Core §§8.4–8.6 and 8.11). Use the approved Spine and the selected adapter.

## Distinguish the movements that look similar in words

Plan the camera path, lens direction and subject movement separately when the difference matters. In the final prompt describe the visible change directly. For example, the frame slides sideways, a near shoulder clears and focus lands on the pair beyond. Keep an implied operator out of the cast. Retain a photographer who actually belongs in the scene. In a fall with a camera roll, world verticals turn while the body keeps its specified direction. In a rising orbit around a turning figure, changing height and background parallax reveal whether camera and body rotations cancel. For a tighter view, distinguish approach, zoom, crop and focus.

Handheld may remain in place. For a chosen observation, give the event and the actual change in the frame. In a pursuit or impact, a subject may slip out of frame and return as the operator catches up. Preserve deliberate occlusion, a withheld contact, or an approved fixed view.

Compare the same pause at a doorway. Under strong handheld observation the operator brakes late, a cheek grazes the edge and a corrective reframe recovers the eyes. With a floating Steadicam choice the operator glides laterally past the stop, the near jamb clears the cheek against a level distant wall. With a locked frame the jamb stays pinned as the actor steps into the gap. Choose only the directed behavior. A readable hold can retain breathing movement if support allows it. Do not force a new move, shake or focus hunt at every beat.

## Rehearse a critical shot from the lens side

For a directed handheld follow connect gait or weight transfer to subject distance, the event that changes the framing and where it settles. Goal example: “贴身手持跟到闸口，急停时画框冲过肩线再找回侧脸。” Shot example: “离她后肩一步，手持随脚步交替压低抬起。她在闸口刹住，机位多迈半步，门柱擦过画边，回收停在她望向右侧的侧脸。” No extra person enters. For a locked view the actor can cross a pinned jamb. For a smooth glide the jamb can clear her face without a footfall bounce.

At the critical instant, check who faces where with the torso, where the eyes land and which side of frame receives movement. Reproject after changing camera side. Looking back need not reverse travel. For a lever, check which hand can reach the visible grip, the joint limit, pivot, push direction and reaction. Does a sleeve hide the release that must be seen? Keep a deliberately hidden release hidden until the reveal. Carry hand, prop orientation, state and destination into the next usable shot. A page facing its writer appears rotated across the table, never mirrored. If geometry fails, propose a shifted angle or a combined contact reference for approval. Do not silently change anatomy, mechanism or blocking.

## Check still-frame optical relationships when they matter

For a locked crop, compression or focus hierarchy, establish viewpoint and foreground–subject–background spacing. At a fixed viewpoint, focal length and cropping change framing while perspective stays the same. Holding subject size while changing perspective requires moving the camera. Aspect ratio alone specifies neither sensor size nor anamorphic optics.

Check supplied focal length and distance against format and desired shot size. Ask about incompatible director locks; correct an inferred number yourself. If the format is unknown, describe the required relative sizes and crop. Specify what must be sharp and which other layers remain recognizable. A nearby background can remain legible with a long lens. Separate perspective exaggeration, edge projection, optical distortion and generated geometry errors before proposing a repair.

## Couple action to camera coverage

Derive reverse views, over-the-shoulder foregrounds and widened frames from world positions. If A sits by the wall and B by the window, reversing the camera reverses their screen order while both keep their seats. Check the location of their common target as well as their backgrounds. Distinguish anatomical side from screen side.

Keep concurrent actions concurrent. When a garment or device comes off, show the required release, separation, body state and destination in order; intermediate steps can stay offscreen. For a recoil, protect the meaningful contact, abrupt change of momentum or settling. A precise force or speed needs a production source. The actor may stop while existing rain, breath or camera motion continues into the cut.

## Performance without a gesture template

Choose a readable action at the actual shot size and time it to what the character hears, realizes or does. A comic realization might bring one finger up as speech begins. A guarded one might interrupt a hand already working. Check that the hand is free and in frame. If the director locked a tiny gesture in a distant shot, surface the conflict. If you chose it, use a readable equivalent.

Preserve the transition when the audience needs it: the smile can survive the news for a beat before fading. Allow listeners to keep working, finish a breath or withhold a response according to the scene. Give different people their own timing. For ordinary movement, let visible fabric, hair and balance follow the action without detailing every secondary motion. Specify a strand blocking an eye, the weight of a wet garment, or the release of a strap only when it changes performance, visibility or continuity. Respect deliberate stillness, ritual, simultaneous action and empty frames.

## Translate and compress without redesigning

After compression or a local revision, read the affected shot against the approved action and camera choice. Check the timing of a response, what remains legible, and the landing or purposeful loss. If the model cannot carry the combination, return the smallest material choice to the director. Preserve the existing generation-unit boundary.

## Visible handheld on the first draft

Every video prompt needs a project record and a derived direction.json. Whichever role receives the direction records it. Use the same Python commands below even when another role started the project. On receiving the brief, save the relevant director words verbatim in director.txt at the project version root, including scope, exclusions and negation. Keep this local. Never reconstruct the brief from the model prompt. The tools have no access to unsaved conversations.

### Selected camera default

Before the first draft, resolve the active Profile selection and its applicable shooting style. Read only common, directing and the selected project line. The receiving assistant records the decision locally. Never search an entire private file for a trigger. Do not infer a choice from a preference example, a condition, an unrelated line, a historical take or a missing source. Keep the director's actual words in director.txt even when they say nothing about camera support.

When the chosen view explicitly defaults the applicable shots to visible handheld, save **one** reviewed, complete rule in profile-camera.json beside director.txt. This file is the opt-in for this project revision. Use the source locator with revision, the selected line (null when absent) and the actual section, which must be common, directing or that line. The following synthetic example applies to one shot only.

~~~json
{"project":"film/v1","source":"guide@2","line":"strand","section":"strand","quote":"本组实拍默认采用明显手持。","default":"visible","applies":{"S1/G1":["01"]}}
~~~

Use "all" as the value of applies only when the entire film qualifies. A unit value can also be "all". For mixed footage list only eligible shots. Register intentional rests under holds. Omit the file for unselected or inapplicable defaults. Other styles still use the approved camera and visual goal checks. Invalid evidence stops registration for review. The parser verifies the supplied decision and its fingerprint. It cannot see an unrecorded selection, authenticate a quotation or detect upstream changes without a refreshed excerpt.

Current explicit direction and approved shot support govern. Distinguish restrained handheld, disabled handheld, locked and stabilized setups. The existing --mode none says no positive director request. An applicable selected default still binds unless an actual override applies. A named-only visible request uses --mode scoped. For one-shot exceptions use the existing fixed map below or a unit's exceptions map. Use the exact director clause including the GU and shot with source "director.txt". For a separately approved shot use its actual approval locator prefixed by "approved:". Kinds are fixed, stabilized, restrained and off. Resolve contradictory or unfamiliar instructions against the source before drafting.

~~~json
{"S1/G1":{"exceptions":{"02":{"kind":"stabilized","source":"approved:board-r2/02","quote":"稳定器沿窗滑行。"}}}}
~~~

Register and prepare using the same commands below, including through a coordinator forwarding these arguments. Read the prepared rules before writing. Check origin, effective shots and exceptions. Preserve explicit feedback under director_shots. A change of selection, scope or source requires reviewed registration and fresh receipts with --previous. Work in a new revision for frozen material. Never rewrite earlier drafts in bulk.

### Registration and preparation

From the skill directory, register once and prepare each draft in its own existing directory before writing. Use project/version/scene/GU/take as the scope. Keep one root per project version. Nested roots stop validation.

~~~sh
python3 -B scripts/direction_intake.py register PROJECT_DIR --project film/v1
python3 -B scripts/direction_intake.py prepare PROJECT_DIR/TAKE_DIR --scope film/v1/S1/G1/T1
~~~

A positive instruction such as “Use pronounced handheld throughout” sets visible automatically. Where no special handheld instruction applies, review the original words and explicitly register with --mode none. If the wording is unfamiliar, use --mode visible for a confirmed strong request. Never default an unknown decision to none. If the request applies only to named units, use --mode scoped with --units units.json, for example {"S1/G1":{"handheld":["01","03"]}} for “Only G1 shots 01 and 03 use visible handheld.”

For an exception to a project-wide request, keep the exact sentence “G1 shot 02 is locked off” in the source and supply --units units.json at registration. Example unit table with an optional hold and a literal action lock follows.

~~~json
{"S1/G1":{"fixed":{"02":"G1 shot 02 is locked off"},"holds":["03"],"must":{"01":["releases the latch"]}}}
~~~

The project record director-brief.json pins the source bytes and stores reviewed unit rules. The draft receipt binds this record, the relative directory and scope. Revalidation re-reads the words and derives the rules again. Keep the returned direction_sha256 in the approved board. Changed instructions require a reviewed update using --previous with the previous output file’s SHA-256. Preserve prior decisions in version history. Re-prepare affected drafts and refresh the approved board before handoff. Missing files or obsolete receipts stop validation. For legacy drafts migrate from the actual source. An old standalone rules object cannot establish intake.

Run video-prompt on the saved draft. Its optional --direction argument may point only at the adjacent direction.json. Use separate numbered shot lines such as `01 …` or supply exact unnumbered trace blocks. Keep approved shot IDs. Do not include project records or review fields in the prompt. A visible handheld goal still triggers shot checks when the brief carries no special requirement.

Say how the frame moves in the goal. In each affected shot connect a cause to visible movement and its consequence in the same sentence. For example, “The frame drifts with her turn and reveals the sill at the edge.” Vary this by distance, blocking and attention. A planted viewpoint can sway. At a marked resting beat describe continued frame movement even when the subject stops. Keep anatomical stillness, focus and screen readability separate. Describe the image directly. Avoid naming an operator anywhere in this treatment, including negatives. A visible crew role needs separate review.

Use `must` only for literal approved words or action anchors. Preserve timing choices and overlaps. Let a glance, weight transfer or breath carry a transition where appropriate. Avoid choreographing every syllable. The check recognizes a bounded English and Chinese vocabulary. Review exceptions, negation, performance and generated motion by eye.

### Current shot feedback

On a clear instruction to strengthen handheld in the shot under discussion, record it **in this conversation before revising**. Use the verified working draft directory and its five-part scope. Read the words from stdin. Do not insert guessed identifiers into the quotation.

~~~sh
printf '%s\n' '这条手持再明显一点' | python3 -B scripts/direction_intake.py note TAKE_DIR --scope film/v1/S1/G1/T1
~~~

A unique shot or the current active_shot_id in trace.json or board.json supplies the target. For a multi-shot draft with a single shot clearly selected in the conversation, the receiving assistant passes --focus with that shot's existing ID from the current work. Never use the last shot by position or carry a selection over from another draft. If several shots are plausible, ask which action or image the director means. Do not require an ID or another conversation. Resolve conflicts with a locked shot or stale trace before writing. Questions and examples do not constitute decisions.

The command appends the original line to director.txt, records scope separately in director-brief.json and refreshes this draft's direction.json. It leaves the prompt, approved board and other units untouched. Preserve the appended lines at the end of director.txt when updating the base brief. Other drafts of the same unit must be prepared again. Revalidate the revised words and refresh the board digest through the normal approval process. Do not change a frozen deliverable or infer submission authority. The check catches unchanged recognized camera wording. Actual intensity still needs review.

Use register for project-wide changes and the reviewed unit table for other constraints. Do not turn a local instruction into a project default. The commands read only supplied words and local files.
