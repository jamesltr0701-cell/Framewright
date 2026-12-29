#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
VALIDATOR="$REPO_ROOT/skill/framewright/scripts/validate_framewright.py"
PYTHON_BIN=${FRAMEWRIGHT_PYTHON:-python3}
export PYTHONPATH="$REPO_ROOT/skill/framewright/scripts${PYTHONPATH:+:$PYTHONPATH}"

# A project may supply a profile at runtime. Keep those inputs out of the package.
if [ -n "$(find "$REPO_ROOT/skill/framewright" \
    \( -iname director_profiles -o -iname '*_director_profile.md' -o -iname profile-camera.json \) -print)" ]; then
  echo 'Move personal director profiles and camera excerpts outside the Skill package.' >&2
  exit 1
fi

if ! "$PYTHON_BIN" -c "import yaml"; then
  echo 'Use a project-local Python environment with PyYAML and set FRAMEWRIGHT_PYTHON to its interpreter.' >&2
  exit 1
fi
"$PYTHON_BIN" "$VALIDATOR" core \
  --core "$REPO_ROOT/skill/framewright/references/framewright.md" \
  --skill "$REPO_ROOT/skill/framewright/SKILL.md" \
  --profile "$REPO_ROOT/skill/framewright/references/runtime_profiles/seedance_2_0.md" \
  --profile "$REPO_ROOT/skill/framewright/references/runtime_profiles/seedance_2_5.md" \
  --profile "$REPO_ROOT/skill/framewright/references/runtime_profiles/minimax_h3.md" \
  --profile "$REPO_ROOT/skill/framewright/references/runtime_profiles/kling_4_0.md" \
  --profile "$REPO_ROOT/skill/framewright/references/runtime_profiles/kling_4_5_preview.md" \
  --profile "$REPO_ROOT/skill/framewright/references/runtime_profiles/happywan.md" \
  --image-profile "$REPO_ROOT/skill/framewright/references/keyframe_profiles/midjourney_v8_2.md" \
  --image-profile "$REPO_ROOT/skill/framewright/references/keyframe_profiles/gpt_image_2_5.md" \
  --image-profile "$REPO_ROOT/skill/framewright/references/keyframe_profiles/gpt_image_2_5_edit.md" \
  --registry "$REPO_ROOT/skill/framewright/references/runtime_profiles/adapter_registry.yaml" \
  --image-registry "$REPO_ROOT/skill/framewright/references/keyframe_profiles/adapter_registry.yaml" \
  --manifest "$SCRIPT_DIR/expected/protected_anchors.yaml"
"$PYTHON_BIN" "$VALIDATOR" regression "$SCRIPT_DIR/fixtures"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_gu_plan.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_source_review.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_production_replay.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_slate_handoff.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_scoped_work.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_local_edit.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_spatial_source_review.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_edit_delivery.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_kling_4_0.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_kling_4_5_preview.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_happywan.py"
PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" "$SCRIPT_DIR/test_recorded_dialogue.py"

DRAFT_DIR=$(mktemp -d "${TMPDIR:-/tmp}/framewright-seedance20-adapter.XXXXXX")
PROMPT_PATH="$DRAFT_DIR/prompt.txt"
"$PYTHON_BIN" "$SCRIPT_DIR/sample_direction.py" "$DRAFT_DIR"
KEYFRAME_PROMPT_PATH=$(mktemp "${TMPDIR:-/tmp}/framewright-midjourney-v82-adapter.XXXXXX")
STORYBOARD_PROMPT_PATH=$(mktemp "${TMPDIR:-/tmp}/framewright-image25-storyboard-adapter.XXXXXX")
trap 'rm -f -- "$PROMPT_PATH" "$KEYFRAME_PROMPT_PATH" "$STORYBOARD_PROMPT_PATH" "$DRAFT_DIR/director.txt" "$DRAFT_DIR/director-brief.json" "$DRAFT_DIR/direction.json"; rmdir "$DRAFT_DIR"' EXIT HUP INT TERM
printf '%s\n' 'A woman crosses the room. Quiet ventilation and synchronized footsteps; no music.' > "$PROMPT_PATH"
"$PYTHON_BIN" "$VALIDATOR" video-prompt "$PROMPT_PATH" \
  --target-model seedance_2_0 \
  --serialization-owner framewright_adapter_seedance_2_0 \
  --adapter-id seedance_2_0 \
  --profile-contract seedance_2_0 \
  --registry "$REPO_ROOT/skill/framewright/references/runtime_profiles/adapter_registry.yaml"

printf '%s\n' 'A woman motionless at the rain-lit window, medium close-up, spherical 50mm perspective, quiet blue-grey dawn, wet glass reflections, restrained natural texture --ar 16:9 --v 8.2' > "$KEYFRAME_PROMPT_PATH"
"$PYTHON_BIN" "$VALIDATOR" keyframe-prompt "$KEYFRAME_PROMPT_PATH" \
  --adapter-id midjourney_v8_2 \
  --artifact-kind keyframe \
  --image-registry "$REPO_ROOT/skill/framewright/references/keyframe_profiles/adapter_registry.yaml"

printf '%s\n' 'Create one landscape 16:9 monochrome storyboard board with four equal landscape 16:9 panels, a readable exterior board title, uniform gutters, and one frozen blocking beat per panel.' > "$STORYBOARD_PROMPT_PATH"
"$PYTHON_BIN" "$VALIDATOR" keyframe-prompt "$STORYBOARD_PROMPT_PATH" \
  --adapter-id gpt_image_2_5 \
  --artifact-kind storyboard \
  --image-registry "$REPO_ROOT/skill/framewright/references/keyframe_profiles/adapter_registry.yaml"

"$PYTHON_BIN" "$SCRIPT_DIR/test_direction.py"
"$PYTHON_BIN" "$SCRIPT_DIR/test_shot_note.py"
"$PYTHON_BIN" "$SCRIPT_DIR/test_profile_camera.py"
