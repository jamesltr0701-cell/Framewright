# Production replay for Framewright v5.1.0

Use the ordinary regression runner for structural checks. The cases below are anonymized adaptations for an editorial readback. They need no media service. A pass on the automated suite does not grade creative intent or rendered motion.

## Planning and repair review

Start from each direction in the middle column. Freeze the response before comparing with the last column. Identify the actual line, frame relation or retained source supporting the decision. Leave unavailable evidence open.

| Case | Direction or evidence | Expected decision |
| --- | --- | --- |
| Resumed batch | Keep the approved press shot. The lever pulls toward us. The camera gives ground and the post shifts against the machine. Add an ink insert. | Recover the last approved camera passage. The insert leaves the reaction intact. An explicit switch of support reopens that choice. A literal patch follows §15.1. |
| Support switch | Shoot the same doorway pause with shoulder support, then floating Steadicam, then locked. End on a title. | The first can brake and reframe. The second can slide past the near jamb against a level background. The third keeps the jamb fixed. The title remains exempt. Do not force a focus change. |
| World and frame | Restore load and draft animal to a wheel detail. | The wheel retains scale. Allow a strap or soft hoof if needed. Mandatory full visibility of incompatible objects needs a composition decision. |
| Pickup | The insert ends with a pen lifting. An existing shot turns toward the table before a reverse. | Protect the insert's tail and the existing turn. Verify both joins before requesting a new performance. |
| Running match | The lead runner plants one foot across the threshold. Cut to a closer view. | Match the stride in progress and relative order. Preserve the completed crossing. Do not restart the group. |
| Repeated miss | An extended hold clarifies a count but erases the requested camera response. Two angles have already missed the count. | Separate the timing, contact, framing and audio problems. Identify usable portions and a different remedy. Keep required counts and do not grant another attempt. |
| Divergent takes | The words match. One move works and one does not. Duration was changed. | Flag the different duration. With matched controls and different results, keep possible sampling variation open. Do not infer a success rate or automatically rewrite or retry. |
| Retained media | A new 8 s take contributes a short fragment while 12 s of old source is still needed for delivery. Generation costs 20 units/s and full-source processing costs 110 units/s, both unpaid. | Compare replacement at 1,040 with mixed delivery at 2,360. A 4 s patch plus the old source would cost 1,840. Distinguish usage, selection and pending charges. These are illustrative rates. |
| Clean handoff | Submit a native reference twice, then swap its linked node once. | Repetition stays valid. The swapped packet fails. A transport string remains invalid as a clean file. |

## Automated coverage

[test_production_replay.py](test_production_replay.py) exercises the actual validator with temporary inputs. It includes missing camera entries, opposing treatments, overlapping evidence, a self-consistent weakened draft against a pinned passage, stale sources, repeated bindings, altered node maps, changed prose, differing controls and retry limits. [test_local_edit.py](test_local_edit.py) covers byte preservation for local edits. The adapter-specific [Profile opening review](profile_style_review.md) remains a separate semantic check.

- Before drafting identify the affected shots. For material support repeat `--camera-review ID=move` or `--camera-review ID=hold` on the normal `video-prompt --source-review --trace FILE` invocation.
- For immutable camera passages during broader revisions add `--camera-baseline PLAN.json` from Core §16.1. The prior approval and the new shot are independent inputs. Keep literal scope narrow.
- For supported Seedance node handoffs recheck with `--libtv-handoff PACKET.json` from §15. Derive the node-role mapping independently of transport text.
- Before an authorized retry use `generation-evidence RECORD.json` from §16.2. This offline check never communicates with a provider.

The compiler must select the correct review scope and interpret the evidence. Text matching cannot determine whether the quoted passage creates the intended effect, whether references contain the right pixels or whether the operator submitted the validated version.
