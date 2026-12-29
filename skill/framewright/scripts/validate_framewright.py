#!/usr/bin/env python3
"""Deterministic Framewright artifact, state, and regression validation."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover - explicit runtime diagnostic
    raise SystemExit(
        "PyYAML is required. Run this validator with the project's declared Python "
        "environment or the approved shared YAML runtime."
    ) from exc


MODE_RE = re.compile(r"^\[MODE: (AUTEUR|APPRENTICE|SCREENWRITER)\]$")
NATIVE_MENTION_RE = re.compile(r"@(Image|Video|Audio)\s+\d+")
H3_LABEL_RE = re.compile(r"<(Subject|Picture|Video|Audio)\s+\d+>")
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
UNRESOLVED_RE = re.compile(
    r"\[(?:resolved|required|insert|todo|tbd)[^\]\n]*\]", re.IGNORECASE
)
FORBIDDEN_PROMPT_TERMS = (
    "INTENT DELTA",
    "UNRESOLVED DECISION",
    "WHY IT MATTERS",
    "FRAMEWRIGHT INFERENCES",
    "RESIDUAL RISK",
    "semantic_trace",
    "intent_ledger",
    "framewright_state",
    "generation_evidence",
    "take_disposition",
    "attempt_budget",
    "RUN CARD",
)
STATE_REQUIRED = (
    "schema_version",
    "core_version",
    "project_slug",
    "current_scope",
    "active_stage",
    "approved_generation_units",
    "active_artifacts",
    "active_intent_entries",
    "unresolved_material_decisions",
    "active_material_roles",
    "last_approved_revision",
    "last_updated",
)
ARTIFACT_REQUIRED = (
    "artifact_id",
    "stage",
    "generation_unit",
    "revision",
    "locator",
    "change_class",
)
PROMPT_IR_REQUIRED = (
    "ir_schema_version",
    "core_version",
    "target_model",
    "generation_unit",
    "generation_strategy",
    "prompt_scope_shots",
    "reference_allocation",
    "directing_intention",
    "final_look",
    "active_references",
    "start_state",
    "end_state",
    "endpoint_purpose",
    "visible_actions",
    "shot_or_phase_plan",
    "camera_contract",
    "performance_contract",
    "sound_contract",
    "continuity_locks",
    "completed_beats",
    "current_beats",
    "reserved_future_beats",
    "hard_constraints",
    "intentional_freedom",
    "semantic_anchor_ids",
    "protected_literals",
    "unresolved_material_decisions",
    "adapter_input_status",
)
CHANGE_CLASSES = {
    "director_refinement",
    "compiler_inference",
    "repair",
    "model_workaround",
}
RISKS = {"low", "medium", "high"}
OBSERVATION_PROVENANCE = {"observed", "reported"}
OBSERVATION_CONFIDENCE = {"low", "medium", "high"}
CONTINUATION_TYPES = {"seamless_extension", "next_shot", "bridge", "tail_repair", "re_anchor"}
TAKE_DISPOSITIONS = {"accept", "post_fix", "local_edit", "retry", "rewrite_or_split", "do_not_generate"}
ROOT_CAUSE_CLASSES = {"planning", "serialization", "rendering", "reference_authority", "runtime_or_surface", "model_behavior"}
SEEDANCE_ROUTES = {"omni_reference", "smart_edit", "long_video", "first_last_frames", "extend"}
SEEDANCE_CONTROLS = {"multi_keyframe", "blockout_coarse", "blockout_fine", "seamless_transition"}
H3_ROUTES = {"t2va", "i2va", "fl2va", "l2va", "ref2va"}
H3_API_ROLES = {"first_frame", "last_frame", "reference_image", "reference_video", "reference_audio"}
H3_VISIBLE_RELATIONSHIPS = {"fully_preserved", "partially_preserved", "attribute_transfer", "weak_reference"}
H3_AUDIO_RELATIONSHIPS = {"fully_copy", "partially_copy", "reference", "weak_reference"}
VOCAL_EVENT_TYPES = {"locked_dialogue", "authorized_short_response", "authorized_nonlexical"}
VOCAL_AUTH_SOURCES = {"user_scope", "production_preference", "user_preference"}
VOCAL_PLACEMENT_SYNC = {
    "on_screen": {"required", "not_visible"},
    "off_screen": {"not_visible"},
    "voiceover": {"forbidden", "not_visible"},
}
RECORDED_AUDIO_ROLE = {
    "zh": "所有对白只按这段录音表演，保留原话、语气、节奏、停顿和各角色音色。",
    "en": "Use only this recording for dialogue. Match its words, delivery, pacing, pauses, and each character's voice.",
}
RECORDED_TURN_RE = re.compile(
    r".+在画[内外](?:开始|继续)录音第[0-9]+轮对白.*"
    r"|.+ (?:starts|continues) recorded turn [0-9]+ (?:off-screen|on screen).*"
)
DRAMATIC_LENSES = {
    "turn_or_progression",
    "objective_obstacle_tactic",
    "subtext_contradiction",
    "power_or_information_change",
}
INSTRUMENT_RELATIONSHIPS = {"support", "counterpoint", "neutral"}
ENDPOINT_PURPOSES = {
    "resolve",
    "extension_anchor",
    "loop_seam",
    "hero_hold",
    "edit_point",
    "reveal_or_payoff",
}
NATIVE_BINDING_ADAPTERS = {"seedance_2_0", "seedance_2_5", "minimax_h3", "kling_4_0", "kling_4_5_preview", "happywan"}
GENERATION_STRATEGIES = {
    "single_shot_continuous",
    "edited_sequence_single_generation",
    "shot_by_shot",
}
GENERATION_EDIT_USES = {
    "shot_segment",
    "complete_edit_shot",
    "multiple_edit_positions",
    "whole_generated_sequence",
    "undecided",
}
PROMPT_IR_SCHEMA_VERSION = "1.1"
KEYFRAME_ROLES = {"look_anchor", "shot_first_frame", "endpoint_frame"}
IMAGE_ARTIFACT_KINDS = {"shot_plate", "keyframe", "storyboard"}
IMAGE_ADAPTER_ROUTES = {"base_create", "edit"}
IMAGE_ADAPTER_ROLES = {"subordinate_image_prompt_adapter", "subordinate_image_edit_adapter"}
EXPECTED_IMAGE_ADAPTERS = {
    "midjourney_v8_2": {
        "role": "subordinate_image_prompt_adapter",
        "route": "base_create",
        "artifact_kinds": {"shot_plate", "keyframe"},
    },
    "gpt_image_2_5": {
        "role": "subordinate_image_prompt_adapter",
        "route": "base_create",
        "artifact_kinds": {"shot_plate", "keyframe", "storyboard"},
    },
    "gpt_image_2_5_edit": {
        "role": "subordinate_image_edit_adapter",
        "route": "edit",
        "artifact_kinds": {"shot_plate", "keyframe", "storyboard"},
    },
}
LOOK_FAMILIES = {
    "live_action_or_near_live_action",
    "stylized_3d",
    "two_dimensional",
    "mixed_media",
}
DEFAULT_REGISTRY = (
    Path(__file__).resolve().parent.parent
    / "references"
    / "runtime_profiles"
    / "adapter_registry.yaml"
)
DEFAULT_IMAGE_REGISTRY = (
    Path(__file__).resolve().parent.parent
    / "references"
    / "keyframe_profiles"
    / "adapter_registry.yaml"
)
OWNERSHIP_PROMPT_TERMS = (
    "target_model",
    "serialization_owner",
    "adapter_id",
    "compiler_instruction_sources",
    "framewright_adapter_seedance_2_0",
    "framewright_adapter_seedance_2_5",
    "framewright_adapter_minimax_h3",
    "framewright_adapter_kling_4_0",
    "framewright_adapter_kling_4_5_preview",
    "framewright_adapter_happywan",
)
PLATFORM_SERIALIZER_KEY_RE = re.compile(
    r"(?:platform|surface|provider|jimeng|libtv).*(?:dialect|serializ|owner)"
    r"|(?:dialect|serializ|owner).*(?:platform|surface|provider|jimeng|libtv)",
    re.IGNORECASE,
)


def issue(code: str, message: str, **context: Any) -> dict[str, Any]:
    result: dict[str, Any] = {"code": code, "message": message}
    if context:
        result["context"] = context
    return result


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        raise ValueError(f"missing YAML frontmatter: {path}")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise ValueError(f"frontmatter must be a mapping: {path}")
    return data, text


def validate_registry_data(document: Any, registry_path: Path) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict):
        return [issue("adapter_registry_invalid", "Adapter registry must be a mapping.")]
    sources = document.get("compiler_instruction_sources")
    if not isinstance(sources, list) or not sources or any(not isinstance(value, str) or not value for value in sources):
        errors.append(issue("compiler_source_registry_invalid", "Registry compiler instruction sources must be non-empty scalar paths."))
    optional_sources = document.get("optional_compiler_instruction_sources", [])
    if not isinstance(optional_sources, list) or any(not isinstance(value, str) or not value for value in optional_sources):
        errors.append(issue("optional_compiler_source_registry_invalid", "Optional compiler instruction sources must be a list of non-empty scalar paths."))
    targets = document.get("registered_targets")
    if not isinstance(targets, dict) or not targets:
        return errors + [issue("adapter_registry_targets_missing", "Adapter registry has no registered target mappings.")]

    owners: list[str] = []
    adapter_ids: list[str] = []
    package_root = registry_path.resolve().parents[2]
    all_sources = (sources if isinstance(sources, list) else []) + (optional_sources if isinstance(optional_sources, list) else [])
    if all_sources:
        for source in all_sources:
            if not isinstance(source, str) or not source:
                continue
            source_path = Path(source)
            try:
                package_relative = source_path.relative_to("skill/framewright")
            except ValueError:
                errors.append(issue("compiler_source_registry_path_invalid", "Registered sources must use the Framewright package prefix.", source=source))
                continue
            resolved_source = (package_root / package_relative).resolve()
            if (resolved_source != package_root and package_root not in resolved_source.parents) or not resolved_source.is_file():
                errors.append(issue("compiler_source_registry_path_invalid", "Registered compiler instruction source is missing or outside the Framewright package.", source=source))
    for target_model, record in targets.items():
        if not isinstance(target_model, str) or not target_model or not isinstance(record, dict):
            errors.append(issue("adapter_registry_record_invalid", "Every registered target requires a mapping.", target_model=target_model))
            continue
        owner = record.get("serialization_owner")
        if not isinstance(owner, str) or not owner:
            errors.append(issue("adapter_registry_owner_invalid", "Every target requires one scalar serialization owner.", target_model=target_model))
        else:
            owners.append(owner)
        adapter_id = record.get("adapter_id")
        profile = record.get("profile")
        if record.get("overflow_language_strategy") != "lossless_zh_payload":
            errors.append(issue("adapter_overflow_language_strategy_missing", "Every registered adapter must declare lossless Chinese payload re-serialization.", target_model=target_model))
        if "core_native_profile" in record:
            errors.append(issue("legacy_core_native_profile_forbidden", "Every target must use a formal adapter; Core Native profile records are forbidden.", target_model=target_model))
        if not isinstance(adapter_id, str) or not adapter_id:
            errors.append(issue("adapter_registry_id_invalid", "Every target requires one non-empty adapter ID.", target_model=target_model))
        else:
            adapter_ids.append(adapter_id)
        if not isinstance(profile, str) or not profile:
            errors.append(issue("adapter_registry_profile_invalid", "Every target requires one adapter profile path.", target_model=target_model))
        else:
            resolved = (registry_path.parent / profile).resolve()
            if package_root not in resolved.parents or not resolved.is_file():
                errors.append(issue("adapter_registry_profile_missing", "Registered adapter profile is missing or outside the Framewright package.", target_model=target_model, profile=profile))
    if len(owners) != len(set(owners)):
        errors.append(issue("adapter_registry_owner_duplicate", "Serialization owners must be unique across registered targets."))
    if len(adapter_ids) != len(set(adapter_ids)):
        errors.append(issue("adapter_registry_id_duplicate", "Adapter IDs must be unique across registered targets."))
    return errors


def load_adapter_registry(path: Path = DEFAULT_REGISTRY) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    try:
        document = load_yaml(path)
    except (OSError, yaml.YAMLError) as exc:
        return {}, [issue("adapter_registry_unreadable", str(exc), path=str(path))]
    errors = validate_registry_data(document, path)
    return document if isinstance(document, dict) else {}, errors


def validate_image_registry_data(document: Any, registry_path: Path) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict):
        return [issue("image_adapter_registry_invalid", "Image adapter registry must be a mapping.")]
    targets = document.get("registered_targets")
    if not isinstance(targets, dict) or not targets:
        return [issue("image_adapter_targets_missing", "Image adapter registry has no registered targets.")]
    expected_defaults = {
        "default_shot_plate_target": "midjourney_v8_2",
        "default_keyframe_target": "midjourney_v8_2",
        "default_storyboard_target": "gpt_image_2_5",
        "default_shot_plate_edit_target": "gpt_image_2_5_edit",
        "default_keyframe_edit_target": "gpt_image_2_5_edit",
        "default_storyboard_edit_target": "gpt_image_2_5_edit",
    }
    for field, expected in expected_defaults.items():
        if document.get(field) != expected:
            errors.append(issue("image_adapter_default_invalid", "Image adapter default does not match the current two-tool workflow.", field=field, expected=expected))
    if set(targets) != set(EXPECTED_IMAGE_ADAPTERS):
        errors.append(issue("image_adapter_target_set_invalid", "The active image registry must contain exactly Midjourney V8.2 create, GPT Image 2.5 create, and GPT Image 2.5 edit.", registered=sorted(targets)))
    ids: list[str] = []
    package_root = registry_path.resolve().parents[2]
    for target, expected_contract in EXPECTED_IMAGE_ADAPTERS.items():
        record = targets.get(target)
        if not isinstance(record, dict):
            errors.append(issue("image_adapter_record_missing", "Required image adapter record is missing.", target=target))
            continue
        adapter_id = record.get("adapter_id")
        profile = record.get("profile")
        if not isinstance(adapter_id, str) or not adapter_id:
            errors.append(issue("image_adapter_id_invalid", "Image adapter requires a non-empty adapter ID.", target=target))
        else:
            ids.append(adapter_id)
        role = record.get("profile_role")
        route = record.get("route")
        artifact_kinds = record.get("artifact_kinds")
        if role not in IMAGE_ADAPTER_ROLES or role != expected_contract["role"]:
            errors.append(issue("image_adapter_role_invalid", "Image adapter profile role does not match its registered function.", target=target))
        if route not in IMAGE_ADAPTER_ROUTES or route != expected_contract["route"]:
            errors.append(issue("image_adapter_route_invalid", "Image adapter route does not match its registered function.", target=target))
        if not isinstance(artifact_kinds, list) or set(artifact_kinds) != expected_contract["artifact_kinds"]:
            errors.append(issue("image_adapter_artifact_kinds_invalid", "Image adapter artifact kinds do not match the approved workflow.", target=target))
        if not isinstance(profile, str) or not profile:
            errors.append(issue("image_adapter_profile_invalid", "Image adapter requires a profile path.", target=target))
        else:
            resolved = (registry_path.parent / profile).resolve()
            if package_root not in resolved.parents or not resolved.is_file():
                errors.append(issue("image_adapter_profile_missing", "Registered image adapter profile is missing or outside the package.", target=target, profile=profile))
    if len(ids) != len(set(ids)):
        errors.append(issue("image_adapter_id_duplicate", "Image adapter IDs must be unique."))
    return errors


def load_image_adapter_registry(path: Path = DEFAULT_IMAGE_REGISTRY) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    try:
        document = load_yaml(path)
    except (OSError, yaml.YAMLError) as exc:
        return {}, [issue("image_adapter_registry_unreadable", str(exc), path=str(path))]
    errors = validate_image_registry_data(document, path)
    return document if isinstance(document, dict) else {}, errors


def registered_profile_source(profile: str) -> str:
    return f"skill/framewright/references/runtime_profiles/{profile}"


def ownership_validation_required(data: dict[str, Any]) -> bool:
    return data.get("artifact_stage") == "video_prompt" or any(
        key in data
        for key in (
            "target_model",
            "serialization_owner",
            "serialization_owners",
            "adapter_id",
            "compiler_instruction_sources",
            "adapter_profile_contract",
            "core_native_profile_contract",
            "seedance25",
            "minimax_h3",
            "kling40",
            "kling45_preview",
        )
    )


def find_platform_serializer_fields(value: Any, prefix: str = "") -> list[str]:
    matches: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            if PLATFORM_SERIALIZER_KEY_RE.search(str(key)):
                matches.append(path)
            matches.extend(find_platform_serializer_fields(child, path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            matches.extend(find_platform_serializer_fields(child, f"{prefix}[{index}]"))
    return matches


def validate_serialization_ownership(
    data: dict[str, Any],
    prompt: str,
    registry_path: Path = DEFAULT_REGISTRY,
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    registry, registry_errors = load_adapter_registry(registry_path)
    errors.extend(registry_errors)
    targets = registry.get("registered_targets", {}) if isinstance(registry, dict) else {}

    if "serialization_owners" in data:
        errors.append(issue("serialization_owner_plural_forbidden", "Use one scalar serialization_owner; plural owner lists are forbidden."))
    owner = data.get("serialization_owner")
    if owner is None:
        errors.append(issue("serialization_owner_missing", "Video Prompt validation requires one scalar serialization_owner."))
    elif not isinstance(owner, str):
        errors.append(issue("serialization_owner_not_scalar", "serialization_owner must be a scalar string."))
    elif not owner.strip():
        errors.append(issue("serialization_owner_empty", "serialization_owner must not be empty."))

    target_model = data.get("target_model")
    if target_model is None:
        errors.append(issue("target_model_missing", "Video Prompt validation requires a resolved target_model."))
    elif not isinstance(target_model, str) or not target_model.strip():
        errors.append(issue("target_model_invalid", "target_model must be a non-empty scalar string."))

    registered = targets.get(target_model) if isinstance(targets, dict) and isinstance(target_model, str) else None
    if target_model is not None and not isinstance(registered, dict):
        errors.append(issue("target_model_unregistered", "Target model is not registered for Framewright serialization.", target_model=target_model))
    if isinstance(owner, str) and owner and targets:
        owners = {
            record.get("serialization_owner")
            for record in targets.values()
            if isinstance(record, dict)
        }
        if owner not in owners:
            errors.append(issue("serialization_owner_unregistered", "Serialization owner is not registered for Framewright.", serialization_owner=owner))
    if isinstance(registered, dict) and isinstance(owner, str) and owner != registered.get("serialization_owner"):
        errors.append(issue("target_owner_mismatch", "Target model and serialization owner do not match the registry.", target_model=target_model, serialization_owner=owner))

    expected_adapter = registered.get("adapter_id") if isinstance(registered, dict) else None
    actual_adapter = data.get("adapter_id")
    if data.get("core_native_profile_contract") is not None:
        errors.append(issue("legacy_core_native_contract_forbidden", "Serialization may not claim a Core Native profile contract."))
    if actual_adapter is None:
        errors.append(issue("adapter_id_missing", "Every target serialization requires the registered adapter ID.", expected=expected_adapter))
    elif actual_adapter != expected_adapter:
        errors.append(issue("adapter_id_mismatch", "Adapter ID does not match the registered target and owner.", expected=expected_adapter, actual=actual_adapter))
    if expected_adapter in NATIVE_BINDING_ADAPTERS and "{{HANDLE}}" in prompt:
        errors.append(issue("generic_handle_forbidden", "The selected adapter requires native material mentions or labels instead of {{HANDLE}}."))
    contract_keys = {
        "seedance20": "seedance_2_0", "seedance25": "seedance_2_5", "minimax_h3": "minimax_h3",
        "kling40": "kling_4_0", "kling45_preview": "kling_4_5_preview", "happywan": "happywan",
    }
    contract = data.get("adapter_profile_contract")
    embedded = any(adapter == expected_adapter and isinstance(data.get(key), dict)
                   for key, adapter in contract_keys.items() if key in ("seedance25", "minimax_h3", "kling40"))
    if contract != expected_adapter and not embedded:
        errors.append(issue("adapter_profile_contract_missing", "Adapter owner requires its matching profile contract.", expected=expected_adapter))
    foreign_contract = ("adapter_profile_contract" in data and contract != expected_adapter) or any(
        key in data and adapter != expected_adapter for key, adapter in contract_keys.items()
    )
    if foreign_contract:
        errors.append(issue("adapter_profile_contract_mismatch", "A foreign adapter profile contract is present."))

    sources = data.get("compiler_instruction_sources")
    if not isinstance(sources, list) or not sources or any(not isinstance(value, str) or not value for value in sources):
        errors.append(issue("compiler_instruction_sources_invalid", "Compiler instruction sources must be a non-empty list of scalar paths."))
    else:
        base_sources = registry.get("compiler_instruction_sources", []) if isinstance(registry, dict) else []
        required_sources = set(base_sources if isinstance(base_sources, list) else [])
        allowed_sources = set(required_sources)
        optional_sources = registry.get("optional_compiler_instruction_sources", []) if isinstance(registry, dict) else []
        if isinstance(optional_sources, list):
            allowed_sources.update(value for value in optional_sources if isinstance(value, str))
        allowed_sources.add("skill/framewright/references/runtime_profiles/adapter_registry.yaml")
        profile = registered.get("profile") if isinstance(registered, dict) else None
        if isinstance(profile, str):
            profile_source = registered_profile_source(profile)
            required_sources.add(profile_source)
            allowed_sources.add(profile_source)
        missing_sources = sorted(required_sources - set(sources))
        foreign_sources = sorted(set(sources) - allowed_sources)
        if missing_sources:
            errors.append(issue("compiler_instruction_source_missing", "Required compiler instruction source is missing.", values=missing_sources))
        if foreign_sources:
            errors.append(issue("compiler_instruction_source_unregistered", "Compiler instruction source is not registered for this ownership route.", values=foreign_sources))

    platform_fields = sorted(set(find_platform_serializer_fields(data)))
    if platform_fields:
        errors.append(issue("platform_serializer_forbidden", "Platform or surface fields may not own or select Framewright serialization.", values=platform_fields))

    leaked = sorted(token for token in OWNERSHIP_PROMPT_TERMS if token.lower() in prompt.lower())
    if leaked:
        errors.append(issue("ownership_metadata_leak", "Clean prompt contains compiler ownership metadata.", values=leaked))
    return errors


def validate_prompt_text(
    text: str,
    character_limit: int = 10_000,
    native_bindings: list[str] | None = None,
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    lines = text.splitlines()
    mode_lines = [line.strip() for line in lines if MODE_RE.fullmatch(line.strip())]
    if mode_lines:
        errors.append(
            issue(
                "mode_metadata_leak",
                "Keep legacy Director Mode labels outside the clean prompt.",
                values=mode_lines,
            )
        )
    if len(text) > character_limit:
        errors.append(
            issue(
                "character_limit_exceeded",
                "Prompt exceeds the active character limit.",
                actual=len(text),
                limit=character_limit,
            )
        )
    unresolved = sorted(set(UNRESOLVED_RE.findall(text)))
    if unresolved:
        errors.append(
            issue("unresolved_placeholder", "Prompt contains unresolved instructional placeholders.", values=unresolved)
        )
    for token in FORBIDDEN_PROMPT_TERMS:
        if token.lower() in text.lower():
            errors.append(
                issue("workflow_language_in_prompt", "Assistant-facing workflow language entered the clean prompt.", token=token)
            )

    brace_placeholders = sorted(set(re.findall(r"\{\{[^{}]+\}\}", text)))
    invalid_braces = [value for value in brace_placeholders if value != "{{HANDLE}}"]
    if invalid_braces:
        errors.append(
            issue("invalid_handle_placeholder", "Only {{HANDLE}} is allowed as a generic unresolved handle.", values=invalid_braces)
        )
    if "{{HANDLE}}" in text:
        refs_match = re.search(r"(?:^|\n)REFS:?\s*\n(?P<body>.*?)(?=\n[A-Z][A-Z +/_-]*\n|\Z)", text, re.DOTALL)
        if refs_match is None or "{{HANDLE}}" not in refs_match.group("body"):
            errors.append(issue("handle_outside_refs", "{{HANDLE}} is allowed only inside the generic REFS block."))

    used_mentions = sorted(set(NATIVE_MENTION_RE.findall(text)))
    # The regex above captures types; use full matches for binding comparison.
    used_full = sorted(set(match.group(0) for match in NATIVE_MENTION_RE.finditer(text)))
    if native_bindings is not None:
        declared = sorted(set(native_bindings))
        missing = sorted(set(used_full) - set(declared))
        unused = sorted(set(declared) - set(used_full))
        if missing:
            errors.append(issue("native_mention_unmapped", "A native mention has no declared binding.", values=missing))
        if unused:
            errors.append(issue("native_binding_unused", "A declared native binding is unused.", values=unused))
    del used_mentions
    return errors


def validate_recorded_turns(sound: dict[str, Any], shot_ids: list[Any]) -> list[dict[str, Any]]:
    events = sound.get("vocal_events")
    if "recorded_dialogue" not in sound and not (
        isinstance(events, list) and any(isinstance(event, dict) and "source_turn" in event for event in events)
    ):
        return []
    recording = sound.get("recorded_dialogue")
    if not isinstance(recording, dict) or not isinstance(recording.get("material_key"), str) or not recording["material_key"].strip():
        return [issue("recorded_dialogue_missing", "Recorded dialogue needs an approved audio material and speaker order.")]
    speakers = recording.get("speaker_order")
    if (
        not isinstance(speakers, list) or not speakers
        or any(not isinstance(speaker, str) or not speaker.strip() or "\n" in speaker or "\r" in speaker for speaker in speakers)
        or not isinstance(events, list) or len(events) != len(speakers)
    ):
        return [issue("recorded_dialogue_turn_order", "Provide one vocal event for each approved speaker turn in the excerpt.")]

    errors: list[dict[str, Any]] = []
    for turn, (event, speaker) in enumerate(zip(events, speakers), start=1):
        if (
            not isinstance(event, dict) or type(event.get("source_turn")) is not int
            or event["source_turn"] != turn or event.get("speaker") != speaker
        ):
            errors.append(issue("recorded_dialogue_turn_order", "Vocal events must follow the approved order and characters.", turn=turn))
            continue
        if (
            event.get("event_type", "locked_dialogue") != "locked_dialogue"
            or type(event.get("allowed_count")) is not int or event["allowed_count"] != 1
            or any(key in event for key in ("exact_text", "nonlexical_description", "presentation"))
        ):
            errors.append(issue("recorded_dialogue_competing_event", "A recorded turn must occur once, without supplied words or an added vocal event.", turn=turn))
        parts = event.get("recording_parts")
        if not isinstance(parts, list) or not parts:
            errors.append(issue("recorded_dialogue_parts_missing", "A recorded turn must be assigned to at least one shot.", turn=turn))
            continue
        used_shots: set[str] = set()
        for part in parts:
            if not isinstance(part, dict):
                errors.append(issue("recorded_dialogue_part_invalid", "A recorded turn part needs shot and voice placement.", turn=turn))
                continue
            shot_id, placement, sync = part.get("shot_id"), part.get("placement"), part.get("lip_sync")
            if (
                not isinstance(shot_id, str) or not shot_id.strip() or shot_id not in shot_ids or shot_id in used_shots
                or placement not in ("on_screen", "off_screen") or not isinstance(sync, str)
                or sync not in VOCAL_PLACEMENT_SYNC[placement]
            ):
                errors.append(issue("recorded_dialogue_part_invalid", "Each recorded turn part needs a distinct active shot with compatible lip sync.", turn=turn))
                continue
            used_shots.add(shot_id)
    return errors


def legacy_scope(data: dict[str, Any]) -> bool:
    version = re.fullmatch(r"(\d+)\.(\d+)\.\d+", str(data.get("core_version", "")))
    return version is None or tuple(map(int, version.groups())) < (5, 2)


def validate_prompt_ir_data(document: Any) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict) or not isinstance(document.get("video_prompt_ir"), dict):
        return [issue("prompt_ir_root_missing", "Prompt IR must contain a video_prompt_ir mapping.")]
    prompt_ir = document["video_prompt_ir"]
    for key in PROMPT_IR_REQUIRED + (("scene_grammar",) if legacy_scope(prompt_ir) else ()):
        if key not in prompt_ir:
            errors.append(issue("prompt_ir_key_missing", "Required Prompt IR key is missing.", key=key))
    if prompt_ir.get("ir_schema_version") != PROMPT_IR_SCHEMA_VERSION:
        errors.append(issue("prompt_ir_schema_version_invalid", "Prompt IR schema version is unsupported.", expected=PROMPT_IR_SCHEMA_VERSION, actual=prompt_ir.get("ir_schema_version")))

    registry, registry_errors = load_adapter_registry()
    errors.extend(registry_errors)
    targets = registry.get("registered_targets", {}) if isinstance(registry, dict) else {}
    target = prompt_ir.get("target_model")
    if not isinstance(target, str) or target not in targets:
        errors.append(issue("prompt_ir_target_unregistered", "Prompt IR target must resolve to one registered adapter.", target_model=target))
    if prompt_ir.get("adapter_input_status") != "approved":
        errors.append(issue("prompt_ir_not_approved", "Adapter input status must be approved before serialization."))
    unresolved = prompt_ir.get("unresolved_material_decisions")
    if not isinstance(unresolved, list):
        errors.append(issue("prompt_ir_unresolved_invalid", "Unresolved material decisions must be a list."))
    elif unresolved:
        errors.append(issue("prompt_ir_unresolved_material", "Approved Prompt IR cannot contain unresolved material decisions."))
    if not prompt_ir.get("generation_unit"):
        errors.append(issue("prompt_ir_generation_unit_missing", "Prompt IR requires one active generation unit."))
    if prompt_ir.get("endpoint_purpose") not in ENDPOINT_PURPOSES:
        errors.append(issue("endpoint_purpose_invalid", "Prompt IR requires one supported endpoint purpose."))
    if prompt_ir.get("generation_strategy") not in GENERATION_STRATEGIES:
        errors.append(issue("prompt_ir_generation_strategy_invalid", "Prompt IR requires one supported generation strategy."))
    prompt_scope = prompt_ir.get("prompt_scope_shots")
    if not isinstance(prompt_scope, list) or not prompt_scope:
        errors.append(issue("prompt_ir_shot_scope_invalid", "Prompt IR requires a non-empty prompt shot scope."))
    allocation = prompt_ir.get("reference_allocation")
    if not isinstance(allocation, dict):
        errors.append(issue("prompt_ir_reference_allocation_invalid", "Prompt IR requires a reference-allocation mapping."))
    else:
        carried = set(allocation.get("keyframe_carried_properties", []) or [])
        separate = set(allocation.get("separate_reference_properties", []) or [])
        duplicated = carried & separate
        if duplicated:
            errors.append(issue("prompt_ir_reference_authority_duplicated", "Prompt IR duplicates properties between Keyframe and separate runtime references.", values=sorted(duplicated)))
    if prompt_ir.get("edit_use_relationship") is not None and prompt_ir.get("edit_use_relationship") not in GENERATION_EDIT_USES:
        errors.append(issue("prompt_ir_edit_use_invalid", "Prompt IR requires one supported generated-material editorial relationship."))

    performance = prompt_ir.get("performance_contract")
    if isinstance(performance, dict):
        beats = performance.get("beats", [])
        if not isinstance(beats, list) or any(not isinstance(beat, dict) or not beat.get("beat_id") for beat in beats):
            errors.append(issue("prompt_ir_performance_invalid", "Structured performance contract needs identified beats."))
    sound = prompt_ir.get("sound_contract")
    if isinstance(sound, dict):
        recording_errors = validate_recorded_turns(sound, prompt_scope if isinstance(prompt_scope, list) else [])
        errors.extend(recording_errors)
        if "recorded_dialogue" in sound and not recording_errors:
            material_key = sound["recorded_dialogue"]["material_key"]
            references = prompt_ir.get("active_references")
            matches = [
                reference for reference in references
                if isinstance(reference, dict) and reference.get("material_key") == material_key
            ] if isinstance(references, list) else []
            if len(matches) != 1 or matches[0].get("media_type") != "audio":
                errors.append(issue("recorded_dialogue_reference_inactive", "The dialogue recording must identify one admitted audio reference.", material_key=material_key))
        events = sound.get("vocal_events", [])
        if not isinstance(events, list):
            errors.append(issue("prompt_ir_vocal_events_invalid", "Structured sound contract needs a vocal-event list."))
        else:
            for event in events:
                if not isinstance(event, dict):
                    errors.append(issue("prompt_ir_vocal_event_invalid", "A vocal event must be a mapping."))
                    continue
                event_type = event.get("event_type", "locked_dialogue")
                if event_type not in VOCAL_EVENT_TYPES or (event_type != "locked_dialogue" and event.get("authorization_source") not in VOCAL_AUTH_SOURCES):
                    errors.append(issue("prompt_ir_vocal_event_unauthorized", "An added vocal event must declare a supported type and authorization source."))
                if event_type == "authorized_nonlexical" and (not event.get("nonlexical_description") or event.get("exact_text")):
                    errors.append(issue("prompt_ir_nonlexical_invalid", "A nonlexical event needs a description and no dialogue text."))

    scopes: dict[str, set[Any]] = {}
    for key in ("completed_beats", "current_beats", "reserved_future_beats"):
        values = prompt_ir.get(key)
        if not isinstance(values, list):
            errors.append(issue("prompt_ir_beat_scope_invalid", "Each Prompt IR beat scope must be a list.", key=key))
            scopes[key] = set()
        else:
            scopes[key] = set(values)
    overlap = (
        (scopes["completed_beats"] & scopes["current_beats"])
        | (scopes["completed_beats"] & scopes["reserved_future_beats"])
        | (scopes["current_beats"] & scopes["reserved_future_beats"])
    )
    if overlap:
        errors.append(issue("prompt_ir_beat_scope_overlap", "Prompt IR completed, current, and future beat scopes must be disjoint.", beats=sorted(overlap)))

    for forbidden_key in ("serialization_owner", "adapter_id", "native_ref", "ui_mode", "route", "prompt_headings"):
        if forbidden_key in prompt_ir:
            errors.append(issue("adapter_dialect_in_prompt_ir", "Model-neutral Prompt IR contains an adapter-owned field.", key=forbidden_key))
    return errors


def validate_language_compaction(
    data: Any,
    prompt: str,
    resolved_adapter: Any = None,
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(data, dict):
        return [issue("language_compaction_invalid", "Language compaction contract must be a mapping.")]

    limit = data.get("active_character_limit")
    source_count = data.get("source_character_count")
    if not isinstance(limit, int) or limit <= 0 or not isinstance(source_count, int):
        errors.append(issue("language_compaction_count_invalid", "Language compaction requires integer source count and active limit."))
    elif source_count <= limit:
        errors.append(issue("language_compaction_unnecessary", "Chinese overflow re-serialization activates only after the clean English candidate exceeds the active limit."))
    if data.get("source_language") != "en" or data.get("output_language") != "zh":
        errors.append(issue("language_compaction_route_invalid", "Overflow language route must re-serialize an English candidate as Chinese."))
    if data.get("strategy") != "lossless_zh_payload" or data.get("adapter_support_declared") is not True:
        errors.append(issue("language_compaction_strategy_invalid", "Selected adapter must declare the lossless Chinese payload strategy."))
    target_adapter = data.get("target_adapter")
    if target_adapter not in NATIVE_BINDING_ADAPTERS or (
        resolved_adapter is not None and target_adapter != resolved_adapter
    ):
        errors.append(issue("language_compaction_adapter_mismatch", "Language compaction target must match the one resolved adapter."))
    if not CJK_RE.search(prompt):
        errors.append(issue("language_compaction_chinese_missing", "A Chinese overflow candidate must contain Chinese natural-language payload."))
    if isinstance(limit, int) and len(prompt) > limit:
        errors.append(issue("language_compaction_still_over_limit", "Chinese overflow candidate still exceeds the active character limit.", actual=len(prompt), limit=limit))
    if data.get("output_character_count") != len(prompt):
        errors.append(issue("language_compaction_recount_mismatch", "Recorded Chinese candidate count does not match the final prompt.", actual=len(prompt), recorded=data.get("output_character_count")))
    if data.get("content_deletion_applied") is not False:
        errors.append(issue("language_compaction_content_deleted", "Lossless Chinese re-serialization may not delete active content."))

    before_anchors = data.get("semantic_anchor_ids_before")
    after_anchors = data.get("semantic_anchor_ids_after")
    if not isinstance(before_anchors, list) or not before_anchors or before_anchors != after_anchors:
        errors.append(issue("language_compaction_anchor_mismatch", "Semantic anchors must remain identical and ordered across language re-serialization."))
    before_literals = data.get("protected_literals_before")
    after_literals = data.get("protected_literals_after")
    if not isinstance(before_literals, list) or before_literals != after_literals:
        errors.append(issue("language_compaction_literal_mismatch", "Protected schema, binding, timing, name, and exact-text literals must remain byte-identical."))
    if data.get("schema_literals_preserved") is not True or data.get("exact_locked_text_preserved") is not True:
        errors.append(issue("language_compaction_protection_unverified", "Schema literals and exact locked text require explicit preservation checks."))
    if data.get("target_adapter") == "minimax_h3" and data.get("translated_scope") != "natural_language_values_only":
        errors.append(issue("h3_language_compaction_scope_invalid", "H3 Chinese compaction may translate natural-language values only."))
    return errors


def validate_state_data(
    document: Any,
    state_path: Path | None = None,
    check_locators: bool = False,
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict) or not isinstance(document.get("framewright_state"), dict):
        return [issue("state_root_missing", "State must contain a framewright_state mapping.")]
    state = document["framewright_state"]
    for key in STATE_REQUIRED + (("director_mode",) if legacy_scope(state) else ()):
        if key not in state:
            errors.append(issue("state_key_missing", "Required state key is missing.", key=key))

    active = state.get("active_artifacts", [])
    superseded = state.get("superseded_artifacts", [])
    if not isinstance(active, list) or not isinstance(superseded, list):
        errors.append(issue("artifact_collection_invalid", "Active and superseded artifacts must be lists."))
        return errors

    def validate_artifacts(items: list[Any], status: str) -> list[tuple[str, str, Any]]:
        identities: list[tuple[str, str, Any]] = []
        for index, artifact in enumerate(items):
            if not isinstance(artifact, dict):
                errors.append(issue("artifact_record_invalid", "Artifact record must be a mapping.", status=status, index=index))
                continue
            for key in ARTIFACT_REQUIRED:
                if artifact.get(key) in (None, ""):
                    errors.append(issue("artifact_key_missing", "Artifact record is incomplete.", status=status, index=index, key=key))
            change_class = artifact.get("change_class")
            if change_class not in CHANGE_CLASSES:
                errors.append(issue("change_class_invalid", "Artifact change_class is not approved.", value=change_class))
            identity = (
                str(artifact.get("artifact_id", "")),
                str(artifact.get("generation_unit", "")),
                artifact.get("revision"),
            )
            identities.append(identity)
            if check_locators and artifact.get("locator") and state_path is not None:
                locator = Path(str(artifact["locator"]))
                resolved = locator if locator.is_absolute() else state_path.parent / locator
                if not resolved.exists():
                    errors.append(issue("artifact_locator_missing", "Artifact locator does not exist.", locator=str(locator)))
        return identities

    active_ids = validate_artifacts(active, "active")
    superseded_ids = validate_artifacts(superseded, "superseded")
    active_keys = [(artifact_id, unit) for artifact_id, unit, _ in active_ids]
    if len(active_keys) != len(set(active_keys)):
        errors.append(issue("duplicate_active_revision", "More than one active revision exists for one artifact identity."))
    overlap = set(active_ids) & set(superseded_ids)
    if overlap:
        errors.append(issue("active_superseded_overlap", "The same artifact revision is both active and superseded.", values=sorted(overlap)))

    selected_takes = state.get("selected_generated_takes", []) or []
    if not isinstance(selected_takes, list):
        errors.append(issue("selected_takes_invalid", "Selected generated takes must be a list."))
        selected_takes = []
    canon_by_id: dict[str, dict[str, Any]] = {}
    for index, take in enumerate(selected_takes):
        if not isinstance(take, dict):
            errors.append(issue("selected_take_invalid", "Selected generated take must be a mapping.", index=index))
            continue
        if take.get("director_selected") is not True:
            errors.append(issue("take_not_director_selected", "Only a director-selected generated take may become continuity truth."))
        take_id = take.get("take_id")
        source_unit = take.get("source_generation_unit")
        if not isinstance(take_id, str) or not take_id or not isinstance(source_unit, str) or not source_unit:
            errors.append(issue("selected_take_identity_missing", "Continuity-canon take requires take ID and source generation unit.", index=index))
        if take.get("continuity_status") != "accepted":
            errors.append(issue("selected_take_not_accepted", "Continuity-canon take must have accepted continuity status.", take_id=take_id))
        provenance = take.get("observation_provenance")
        confidence = take.get("observation_confidence")
        confirmation = take.get("requires_confirmation")
        if provenance not in OBSERVATION_PROVENANCE or confidence not in OBSERVATION_CONFIDENCE or not isinstance(confirmation, bool):
            errors.append(issue("take_observation_contract_invalid", "Selected take requires valid provenance, confidence, and confirmation fields.", take_id=take_id))
        if provenance == "reported" and (confidence != "low" or confirmation is not True):
            errors.append(issue("reported_take_overclaimed", "Reported, uninspected take state must remain low-confidence and require confirmation.", take_id=take_id))
        actual_end_state = take.get("accepted_actual_end_state")
        if not isinstance(actual_end_state, dict) or not actual_end_state:
            errors.append(issue("accepted_end_state_missing", "Selected take requires a non-empty accepted actual end state.", take_id=take_id))
        completed = set(take.get("completed_beats", []) or [])
        reserved = set(take.get("reserved_future_beats", []) or [])
        if completed & reserved:
            errors.append(issue("selected_take_beat_overlap", "Selected take cannot complete and reserve the same beat.", take_id=take_id, beats=sorted(completed & reserved)))
        if isinstance(take_id, str) and take_id:
            canon_by_id[take_id] = take

    beat_scope = state.get("beat_scope")
    if beat_scope is not None and not isinstance(beat_scope, dict):
        errors.append(issue("beat_scope_invalid", "Beat scope must be a mapping when present."))
    elif isinstance(beat_scope, dict) and beat_scope:
        scopes: dict[str, set[Any]] = {}
        for key in ("completed", "current_unit", "reserved_future"):
            values = beat_scope.get(key)
            if not isinstance(values, list):
                errors.append(issue("beat_scope_invalid", "Each beat scope must be a list.", key=key))
                scopes[key] = set()
            else:
                scopes[key] = set(values)
        overlaps = (scopes["completed"] & scopes["current_unit"]) | (scopes["completed"] & scopes["reserved_future"]) | (scopes["current_unit"] & scopes["reserved_future"])
        if overlaps:
            errors.append(issue("beat_scope_overlap", "Completed, current-unit, and reserved-future beat scopes must be disjoint.", beats=sorted(overlaps)))

    continuations = state.get("continuation_contracts", []) or []
    if not isinstance(continuations, list):
        errors.append(issue("continuation_contracts_invalid", "Continuation contracts must be a list."))
        continuations = []
    for index, contract in enumerate(continuations):
        if not isinstance(contract, dict):
            errors.append(issue("continuation_contract_invalid", "Continuation contract must be a mapping.", index=index))
            continue
        contract_id = contract.get("continuation_id")
        continuation_type = contract.get("continuation_type")
        if not isinstance(contract_id, str) or not contract_id or continuation_type not in CONTINUATION_TYPES:
            errors.append(issue("continuation_identity_invalid", "Continuation requires an ID and supported type.", index=index))
        source_take_id = contract.get("source_take_id")
        source_take = canon_by_id.get(str(source_take_id))
        if source_take is None or source_take.get("director_selected") is not True or source_take.get("continuity_status") != "accepted":
            errors.append(issue("continuation_source_not_canon", "Continuation source must be the selected accepted continuity take.", source_take_id=source_take_id))
        elif contract.get("source_state") != source_take.get("accepted_actual_end_state"):
            errors.append(issue("continuation_source_state_mismatch", "Continuation source state must match the selected take's accepted actual end state.", source_take_id=source_take_id))
        if not isinstance(contract.get("planned_start_state"), dict) or contract.get("start_state_reconciled") is not True:
            errors.append(issue("continuation_start_unreconciled", "Continuation requires a planned start state reconciled to canon.", continuation_id=contract_id))
        if continuation_type == "seamless_extension":
            if contract.get("open_motion_state") is not True:
                errors.append(issue("seamless_open_motion_missing", "Seamless extension requires an open motion state.", continuation_id=contract_id))
            if contract.get("explicit_cut") is True or contract.get("camera_reset") is True:
                errors.append(issue("seamless_reset_forbidden", "Seamless extension forbids cuts and camera resets.", continuation_id=contract_id))
        if continuation_type == "next_shot" and contract.get("camera_reset") is True and contract.get("explicit_cut") is not True:
            errors.append(issue("next_shot_reset_requires_cut", "Next-shot camera reset requires an explicit cut.", continuation_id=contract_id))
    return errors


def validate_seedance20(data: Any) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(data, dict):
        return [issue("seedance20_contract_invalid", "Seedance 2.0 qualification data must be a mapping.")]

    focus = data.get("focus_hierarchy")
    if isinstance(focus, dict) and focus.get("required") is True:
        if not focus.get("focal_action") or not focus.get("background_motion"):
            errors.append(issue("seedance20_focus_hierarchy_incomplete", "Required focus hierarchy needs one focal action and simple persistent background motion."))
        if focus.get("fragile_contact") is True and focus.get("warning_issued") is not True:
            errors.append(issue("seedance20_fragile_contact_warning_missing", "Fragile multi-character contact requires an assistant-facing warning."))
    if isinstance(focus, dict) and focus.get("forced_exact_three_tiers") is True:
        errors.append(issue("seedance20_focus_quota_forbidden", "Seedance focus hierarchy may not force an exact three-tier quota."))

    source_look = data.get("source_look")
    if isinstance(source_look, dict) and source_look.get("adapter_owns_artistic_lock") is True:
        errors.append(issue("seedance20_source_look_authority_leak", "Artistic source-look locks remain Core-owned."))

    evidence = data.get("audio_lipsync_evidence")
    if isinstance(evidence, dict) and evidence.get("active_surface_verified") is not True and evidence.get("definite_claims"):
        errors.append(issue("seedance20_unverified_audio_claim", "Unverified Seedance audio or lip-sync facts must remain unknown."))

    overload = data.get("overload")
    if isinstance(overload, dict):
        active_systems = overload.get("active_systems", []) or []
        if len(active_systems) >= 4 and overload.get("warning_issued") is not True:
            errors.append(issue("seedance20_overload_warning_missing", "Competing fragile systems require an assistant-facing overload warning."))
        if overload.get("creative_simplification_applied") is True and overload.get("director_approved") is not True:
            errors.append(issue("seedance20_unapproved_simplification", "An overload warning does not authorize creative simplification."))
    return errors


def validate_seedance25(data: Any, prompt: str) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(data, dict):
        return [issue("seedance_contract_invalid", "Seedance 2.5 qualification data must be a mapping.")]

    route = data.get("route")
    if route not in SEEDANCE_ROUTES:
        errors.append(issue("seedance_route_invalid", "Seedance 2.5 route is missing or unsupported.", route=route))

    parameters = data.get("parameter_contract")
    if route in SEEDANCE_ROUTES and not isinstance(parameters, dict):
        errors.append(issue("parameter_contract_missing", "Seedance 2.5 route qualification requires parameter provenance."))
    if isinstance(parameters, dict) and route in SEEDANCE_ROUTES:
        duration = parameters.get("duration", {})
        aspect = parameters.get("aspect_ratio", {})
        expected: dict[str, tuple[set[str], set[str]]] = {
            "omni_reference": ({"user_settable"}, {"user_settable"}),
            "long_video": ({"user_settable"}, {"user_settable"}),
            "smart_edit": ({"platform_locked", "inherited_from_source"}, {"locked_to_source_video"}),
            "first_last_frames": ({"user_settable"}, {"locked_to_first_image"}),
            "extend": ({"user_settable"}, {"locked_to_source_video"}),
        }
        duration_allowed, aspect_allowed = expected[route]
        if not isinstance(duration, dict) or duration.get("provenance") not in duration_allowed:
            errors.append(issue("duration_provenance_invalid", "Duration provenance does not match the selected route.", route=route))
        if not isinstance(aspect, dict) or aspect.get("provenance") not in aspect_allowed:
            errors.append(issue("aspect_provenance_invalid", "Aspect-ratio provenance does not match the selected route.", route=route))
        if route == "smart_edit":
            if duration.get("surface_value") != -1:
                errors.append(issue("smart_edit_duration_lock_invalid", "Smart Edit surface duration must be locked with -1."))
            if aspect.get("surface_value") != "adaptive":
                errors.append(issue("source_aspect_lock_invalid", "Smart Edit aspect ratio must be locked to the source with adaptive."))
        if route in {"first_last_frames", "extend"} and aspect.get("surface_value") != "adaptive":
            errors.append(issue("source_aspect_lock_invalid", "The selected locked-aspect route requires adaptive."))
        if route == "first_last_frames" and data.get("endpoint_aspect_compatible") is not True:
            errors.append(issue("endpoint_aspect_mismatch", "First and last frame images must use the same aspect ratio."))

    materials = data.get("materials")
    if isinstance(materials, dict):
        images = int(materials.get("image_count", 0) or 0)
        videos = int(materials.get("video_count", 0) or 0)
        audio = int(materials.get("audio_count", 0) or 0)
        video_seconds = float(materials.get("video_combined_seconds", 0) or 0)
        audio_seconds = float(materials.get("audio_combined_seconds", 0) or 0)
        if images + videos + audio > 50 or images > 30 or videos > 10 or audio > 10 or video_seconds > 30 or audio_seconds > 30:
            errors.append(issue("material_hard_limit_exceeded", "Seedance 2.5 material count or combined duration exceeds a platform hard limit."))
        stable_exceeded = any(
            (
                int(materials.get("subject_image_count", 0) or 0) > 8,
                int(materials.get("subject_av_count", 0) or 0) > 5,
                float(materials.get("motion_reference_seconds", 0) or 0) > 10,
                float(materials.get("edit_source_seconds", 0) or 0) > 20,
                int(materials.get("edit_reference_image_count", 0) or 0) > 5,
                int(materials.get("storyboard_panel_count", 0) or 0) > 15,
            )
        )
        if stable_exceeded and data.get("stable_range_warning_present") is not True:
            errors.append(issue("stable_range_warning_missing", "A recommendation was exceeded without an assistant-facing stability warning."))
        if images + videos + audio > 0 and data.get("active_subset_mapped") is not True:
            errors.append(issue("active_subset_mapping_missing", "Admitted materials require an explicit active-subset mapping."))

    if route == "smart_edit":
        smart_edit = data.get("smart_edit")
        if not isinstance(smart_edit, dict) or smart_edit.get("sole_source_master") is not True or not smart_edit.get("edit_scope") or not smart_edit.get("content_to_preserve"):
            errors.append(issue("smart_edit_contract_incomplete", "Smart Edit requires one source master, bounded scope, and preservation contract."))
    if route == "long_video":
        stages = data.get("stages")
        if not isinstance(stages, list) or not stages or any(
            not isinstance(stage, dict) or not stage.get("entry_state") or not stage.get("end_state") or not stage.get("principal_change")
            for stage in stages
        ):
            errors.append(issue("long_video_stage_contract_incomplete", "Every Long Video stage requires entry state, one principal change, and end state."))
    if route == "first_last_frames":
        endpoints = data.get("endpoints")
        if not isinstance(endpoints, dict) or not endpoints.get("first_frame") or (
            endpoints.get("last_frame") and not endpoints.get("middle_motion_and_state_change")
        ):
            errors.append(issue("endpoint_authority_incomplete", "First/last route requires explicit endpoint authority and middle motion when both endpoints exist."))
    if route == "extend" and not isinstance(data.get("extension"), dict):
        errors.append(issue("extension_contract_missing", "Extend route requires direction, boundary owner, and trigger."))

    extension = data.get("extension")
    if isinstance(extension, dict):
        direction = extension.get("direction")
        if direction not in {"forward", "backward"}:
            errors.append(issue("extension_direction_invalid", "Extend requires forward or backward direction."))
        expected_boundary = "source_end" if direction == "forward" else "source_start"
        if extension.get("boundary_owner") != expected_boundary:
            errors.append(issue("extension_boundary_invalid", "Extension direction uses the wrong source boundary.", direction=direction))
        trigger = str(extension.get("trigger", "")).lower()
        if not any(token in trigger for token in ("extend", "continue")):
            errors.append(issue("extension_trigger_missing", "Extend requires an explicit extension trigger."))

    controls = data.get("controls", {})
    if isinstance(controls, dict):
        keyframes = controls.get("multi_keyframe")
        if isinstance(keyframes, dict):
            anchors = keyframes.get("ordered_anchors", [])
            if not isinstance(anchors, list) or len(anchors) < 2 or any(
                not isinstance(anchor, dict) or not anchor.get("native_ref") or not anchor.get("state") for anchor in anchors
            ):
                errors.append(issue("keyframe_order_or_state_missing", "Multi-keyframe control requires ordered anchors with state mappings."))
            if keyframes.get("cuts_implied") is not False:
                errors.append(issue("keyframe_cut_inferred", "Keyframe order must not imply cuts automatically."))
        coarse = controls.get("blockout_coarse")
        if isinstance(coarse, dict):
            allowed = set(coarse.get("allowed_authority", []) or [])
            denied = set(coarse.get("denied_authority", []) or [])
            if not {"action_paths", "blocking", "camera_path"}.issubset(allowed) or not {"identity", "final_surface", "final_style"}.issubset(denied):
                errors.append(issue("coarse_blockout_authority_invalid", "Coarse blockout authority is incomplete or leaks final appearance."))
        fine = controls.get("blockout_fine")
        if isinstance(fine, dict):
            allowed = set(fine.get("allowed_authority", []) or [])
            denied = set(fine.get("denied_authority", []) or [])
            if not {"structure", "blocking", "motion", "camera"}.issubset(allowed) or not {"identity", "temporary_material", "final_style"}.issubset(denied):
                errors.append(issue("fine_blockout_authority_invalid", "Fine blockout authority is incomplete or leaks temporary appearance."))
        transition = controls.get("seamless_transition")
        if isinstance(transition, dict):
            for key in ("before_material", "after_material", "trigger", "camera_path", "transformation_or_transition", "arrival_state", "audio_bridge"):
                if not transition.get(key):
                    errors.append(issue("seamless_transition_incomplete", "Seamless transition is missing an execution field.", key=key))
            if transition.get("pixel_identical_preservation_promised") is not False:
                errors.append(issue("pixel_identical_promise", "Seamless transition must not promise pixel-identical preservation."))

    timing = data.get("numeric_timing")
    if isinstance(timing, dict) and timing.get("active") is True:
        if timing.get("trigger_reason") not in {"long_video", "critical_moment", "synchronization", "technique_required"}:
            errors.append(issue("numeric_timing_unqualified", "Numeric timing lacks an approved trigger condition."))
        duration = float(timing.get("resolved_duration", 0) or 0)
        ranges = timing.get("ranges", [])
        previous_end = 0.0
        for index, item in enumerate(ranges if isinstance(ranges, list) else []):
            start = float(item.get("start", -1)) if isinstance(item, dict) else -1
            end = float(item.get("end", -1)) if isinstance(item, dict) else -1
            if start != previous_end or end <= start or end > duration:
                errors.append(issue("numeric_timing_range_invalid", "Numeric timing ranges must be consecutive, non-overlapping, and within duration.", index=index))
                break
            if item.get("critical") is True and not item.get("trigger"):
                errors.append(issue("critical_timing_trigger_missing", "A critical timed event requires a trigger.", index=index))
            if item.get("camera_critical") is True and not item.get("camera_instruction"):
                errors.append(issue("critical_camera_instruction_missing", "A production-critical timed camera event requires camera instruction.", index=index))
            if item.get("state_must_continue") is True and not item.get("continued_state"):
                errors.append(issue("continued_state_missing", "A timed event fails to preserve the state that must continue.", index=index))
            previous_end = end
        if previous_end != duration:
            errors.append(issue("numeric_timing_range_invalid", "Numeric timing ranges do not cover the resolved duration."))

    audio = data.get("audio")
    if isinstance(audio, dict):
        if audio.get("music_requested") is not True and audio.get("music") not in {None, "no_music", "preserve", "remove"}:
            errors.append(issue("unrequested_music", "Seedance syntax activated music without an explicit request."))
        if audio.get("dialogue_requested") is not True and re.search(r"\{[^{}]+\}", prompt):
            errors.append(issue("unrequested_dialogue_syntax", "Dialogue syntax appeared without an approved dialogue scope."))
        if audio.get("visible_text_requested") is not True and "■■" in prompt:
            errors.append(issue("unrequested_visible_text_syntax", "Visible-text syntax appeared without an approved scope."))
        if audio.get("syntax_evidence_grade") not in {None, "current_online", "snapshot_qualified"}:
            errors.append(issue("audio_syntax_evidence_invalid", "Special syntax has no valid evidence grade."))

    typography = data.get("typography_or_frame_accuracy")
    if isinstance(typography, dict) and typography.get("critical") is True:
        if typography.get("assistant_limitation_present") is not True or typography.get("recommended_route") not in {"prepared_asset", "locked_reference", "post_production"}:
            errors.append(issue("typography_limitation_missing", "Critical text or frame accuracy needs an assistant-facing limitation and reliable route."))

    compactness = data.get("compactness")
    if isinstance(compactness, dict):
        if compactness.get("character_count") != len(prompt):
            errors.append(issue("compactness_count_mismatch", "Recorded character count does not match the clean Prompt."))
        if not compactness.get("semantic_anchors"):
            errors.append(issue("compactness_anchors_missing", "Compactness qualification must preserve semantic anchors."))
        if compactness.get("assistant_facing_leakage") is True or compactness.get("inactive_blocks"):
            errors.append(issue("compactness_not_qualified", "Compactness qualification found leakage or inactive blocks."))
    return errors


def validate_minimax_h3(data: Any, prompt: str) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(data, dict):
        return [issue("h3_contract_invalid", "MiniMax H3 qualification data must be a mapping.")]

    if data.get("explicit_target_selection") is not True:
        errors.append(issue("h3_target_not_explicit", "MiniMax H3 adapter requires explicit target-model selection."))

    route = data.get("route")
    if route not in H3_ROUTES:
        errors.append(issue("h3_route_invalid", "MiniMax H3 route is missing or unsupported.", route=route))

    if len(prompt) > 7000:
        errors.append(issue("h3_prompt_limit_exceeded", "MiniMax H3 prompt exceeds 7,000 characters.", actual=len(prompt)))

    parameters = data.get("parameter_contract")
    if not isinstance(parameters, dict):
        errors.append(issue("h3_parameter_contract_missing", "MiniMax H3 requires duration, resolution, and aspect-ratio provenance."))
    else:
        duration = parameters.get("duration_seconds", {})
        resolution = parameters.get("resolution", {})
        aspect = parameters.get("aspect_ratio", {})
        duration_value = duration.get("resolved_value") if isinstance(duration, dict) else None
        if not isinstance(duration_value, int) or not 4 <= duration_value <= 15:
            errors.append(issue("h3_duration_invalid", "MiniMax H3 duration must be an integer from 4 through 15."))
        if not isinstance(resolution, dict) or resolution.get("resolved_value") not in {"768P", "2K"}:
            errors.append(issue("h3_resolution_invalid", "MiniMax H3 resolution must be 768P or 2K."))
        aspect_value = aspect.get("resolved_value") if isinstance(aspect, dict) else None
        concrete_ratios = {"21:9", "16:9", "4:3", "1:1", "3:4", "9:16"}
        if route == "t2va" and aspect_value not in concrete_ratios:
            errors.append(issue("h3_t2v_ratio_invalid", "H3 T2VA requires a concrete non-adaptive aspect ratio."))
        if route in {"i2va", "fl2va", "l2va"}:
            if not isinstance(aspect, dict) or aspect.get("provenance") != "locked_to_endpoint_image" or aspect_value != "adaptive":
                errors.append(issue("h3_endpoint_ratio_invalid", "H3 endpoint-image routes require an image-locked adaptive ratio."))
        if route == "ref2va" and aspect_value not in concrete_ratios | {"adaptive"}:
            errors.append(issue("h3_reference_ratio_invalid", "H3 Ref2VA ratio is unsupported."))

    bindings = data.get("input_bindings", []) or []
    if not isinstance(bindings, list):
        errors.append(issue("h3_bindings_invalid", "H3 input bindings must be a list."))
        bindings = []
    roles: list[str] = []
    labels: list[str] = []
    for index, binding in enumerate(bindings):
        if not isinstance(binding, dict):
            errors.append(issue("h3_binding_invalid", "H3 input binding must be a mapping.", index=index))
            continue
        role = binding.get("api_role")
        if role not in H3_API_ROLES:
            errors.append(issue("h3_api_role_invalid", "H3 input binding uses an unsupported API role.", index=index, role=role))
        else:
            roles.append(role)
        if not binding.get("material_key") or not binding.get("allowed_authority") or not binding.get("denied_authority"):
            errors.append(issue("h3_binding_authority_missing", "H3 input binding requires stable identity and limited authority.", index=index))
        for label in binding.get("model_labels", []) or []:
            if not H3_LABEL_RE.fullmatch(str(label)):
                errors.append(issue("h3_label_invalid", "H3 model label has invalid syntax.", index=index, label=label))
            else:
                labels.append(str(label))

    endpoint_roles = {"first_frame", "last_frame"} & set(roles)
    reference_roles = {"reference_image", "reference_video", "reference_audio"} & set(roles)
    if endpoint_roles and reference_roles:
        errors.append(issue("h3_role_family_conflict", "H3 endpoint roles and reference roles are mutually exclusive."))
    if route == "t2va" and roles:
        errors.append(issue("h3_t2v_material_present", "H3 T2VA must not contain media bindings."))
    if route == "i2va" and roles != ["first_frame"]:
        errors.append(issue("h3_i2v_role_invalid", "H3 I2VA requires exactly one first-frame binding."))
    if route == "l2va" and roles != ["last_frame"]:
        errors.append(issue("h3_l2v_role_invalid", "H3 L2VA requires exactly one last-frame binding."))
    if route == "fl2va" and sorted(roles) != ["first_frame", "last_frame"]:
        errors.append(issue("h3_fl2v_role_invalid", "H3 FL2VA requires exactly one first-frame and one last-frame binding."))
    if route == "fl2va" and data.get("endpoint_aspect_compatible") is not True:
        errors.append(issue("h3_endpoint_aspect_mismatch", "H3 FL2VA endpoint images must have compatible aspect ratios."))
    if route == "ref2va" and (not roles or any(role not in {"reference_image", "reference_video", "reference_audio"} for role in roles)):
        errors.append(issue("h3_ref_roles_invalid", "H3 Ref2VA requires one or more reference-role bindings only."))

    media = data.get("media_limits", {})
    if isinstance(media, dict):
        images = int(media.get("reference_image_count", 0) or 0)
        videos = int(media.get("reference_video_count", 0) or 0)
        audio = int(media.get("reference_audio_count", 0) or 0)
        video_seconds = float(media.get("reference_video_combined_seconds", 0) or 0)
        audio_seconds = float(media.get("reference_audio_combined_seconds", 0) or 0)
        request_mb = float(media.get("request_body_mb", 0) or 0)
        if images > 9 or videos > 3 or audio > 3 or images + videos + audio > 12 or video_seconds > 15 or audio_seconds > 15 or request_mb > 64:
            errors.append(issue("h3_material_hard_limit_exceeded", "MiniMax H3 reference count, duration, or request size exceeds a hard limit."))

    used_labels = sorted(set(match.group(0) for match in H3_LABEL_RE.finditer(prompt)))
    declared_labels = sorted(set(labels))
    if sorted(set(used_labels) - set(declared_labels)):
        errors.append(issue("h3_label_unmapped", "An H3 prompt label has no declared material binding.", values=sorted(set(used_labels) - set(declared_labels))))
    if sorted(set(declared_labels) - set(used_labels)):
        errors.append(issue("h3_binding_unused", "A declared H3 label is unused in the prompt.", values=sorted(set(declared_labels) - set(used_labels))))

    if route in {"t2va", "i2va", "fl2va", "l2va"}:
        required = ["integrated_multimodal_description:", "overall_soundscape:", "non_diegetic_music:"]
    else:
        required = ["subject_definitions:", "summary:", "retention_analysis:", "detailed_description:", "overall_soundscape:", "non_diegetic_music:"]
    positions = [prompt.find(field) for field in required]
    if any(position < 0 for position in positions) or positions != sorted(positions):
        errors.append(issue("h3_schema_invalid", "H3 prompt fields are missing or out of order.", route=route))

    relationships = data.get("relationships", {})
    if isinstance(relationships, dict):
        for value in relationships.get("visible", []) or []:
            if value not in H3_VISIBLE_RELATIONSHIPS:
                errors.append(issue("h3_visible_relationship_invalid", "H3 visible relationship marker is invalid.", value=value))
        for value in relationships.get("audio", []) or []:
            if value not in H3_AUDIO_RELATIONSHIPS:
                errors.append(issue("h3_audio_relationship_invalid", "H3 audio relationship marker is invalid.", value=value))

    timeline_field = "detailed_description:" if route == "ref2va" else "integrated_multimodal_description:"
    timeline_start = prompt.find(timeline_field)
    timeline_end = prompt.find("overall_soundscape:", timeline_start + len(timeline_field)) if timeline_start >= 0 else -1
    timeline_text = prompt[timeline_start:timeline_end] if timeline_start >= 0 and timeline_end > timeline_start else ""
    shot_matches = list(re.finditer(r"\[Shot\s+(\d+)\](?:\s+At\s+(\d{2}):(\d{2})\.(\d{3}),)?", timeline_text))
    if shot_matches:
        shot_numbers = [int(match.group(1)) for match in shot_matches]
        if shot_numbers != list(range(1, len(shot_numbers) + 1)):
            errors.append(issue("h3_shot_sequence_invalid", "H3 shot numbers must be consecutive from Shot 1."))
        if shot_matches[0].group(2) is not None:
            errors.append(issue("h3_shot1_timestamped", "H3 Shot 1 must not have a timestamp."))
        duration_limit = 15.0
        if isinstance(parameters, dict) and isinstance(parameters.get("duration_seconds"), dict):
            duration_limit = float(parameters["duration_seconds"].get("resolved_value", 15) or 15)
        previous = 0.0
        for match in shot_matches[1:]:
            if match.group(2) is None:
                errors.append(issue("h3_cut_timestamp_missing", "Every H3 shot after Shot 1 requires a cut timestamp."))
                break
            value = int(match.group(2)) * 60 + int(match.group(3)) + int(match.group(4)) / 1000
            if value <= previous or value >= duration_limit:
                errors.append(issue("h3_cut_timestamp_invalid", "H3 cut timestamps must increase and remain inside the duration."))
                break
            previous = value

    music_requested = data.get("music_requested") is True
    music_match = re.search(r"non_diegetic_music:\s*([^\n]*)", prompt)
    if not music_requested and (music_match is None or music_match.group(1).strip() != "N/A"):
        errors.append(issue("h3_default_no_music_missing", "H3 prompt must serialize non_diegetic_music: N/A unless music was explicitly requested."))

    enhancement = data.get("prompt_enhancement", "framewright_compile")
    if enhancement not in {"framewright_compile", "context_ir_opt_in"}:
        errors.append(issue("h3_prompt_enhancement_invalid", "H3 prompt-enhancement mode is unsupported."))
    if enhancement == "context_ir_opt_in" and data.get("context_ir_authorized") is not True:
        errors.append(issue("h3_context_ir_unauthorized", "H3 Context-IR requires separate explicit authorization."))
    return errors


def validate_source_review(data: dict[str, Any], camera_shots: list[str] | None = None) -> list[dict[str, Any]]:
    """Check supplied source obligations against shot-local final text, not artistic meaning."""
    entries = data.get("semantic_trace")
    required = bool(camera_shots) or data.get("source_review_required") is True
    if not required and not (
        isinstance(entries, list)
        and any(isinstance(entry, dict) and "requirement_type" in entry for entry in entries)
    ):
        return []  # Historical traces retain their original contract.
    errors: list[dict[str, Any]] = []
    if not isinstance(entries, list) or not entries:
        return [issue("source_review_missing", "Source review needs source-derived semantic trace entries.")]
    entries = [entry for entry in entries if not isinstance(entry, dict) or "requirement_type" in entry]
    if not entries:
        return [issue("source_review_missing", "Source review has no scoped source obligations.")]
    prompt = data.get("prompt")
    shots = data.get("prompt_shots")
    if not isinstance(prompt, str) or not isinstance(shots, dict) or not shots:
        return [issue("source_review_shots_missing", "Source review needs exact final-text shot or phase blocks.")]

    def text_value(value: Any) -> bool:
        return isinstance(value, str) and bool(value.strip())

    def id_list(value: Any) -> bool:
        return isinstance(value, list) and bool(value) and all(text_value(item) for item in value) and len(set(value)) == len(value)

    shot_positions: dict[str, int] = {}
    intervals: list[tuple[int, int]] = []
    for shot_id, block in shots.items():
        if not text_value(shot_id) or not text_value(block) or prompt.count(block) != 1:
            errors.append(issue("source_review_shot_invalid", "Each shot block must occur exactly once in the final prompt.", shot_id=shot_id))
            continue
        start = prompt.index(block)
        end = start + len(block)
        if any(start < other_end and other_start < end for other_start, other_end in intervals):
            errors.append(issue("source_review_shot_overlap", "Shot or phase evidence blocks may not overlap.", shot_id=shot_id))
        intervals.append((start, end))
        shot_positions[shot_id] = start

    roles_by_treatment = {
        "performance_transition": {
            "visible_transition": ("baseline", "transition", "result"),
            "ellipsis": ("baseline", "result"),
            "withheld": ("baseline", "result"),
        },
        "camera_return": {
            "continue": ("previous_frame", "return_start", "return_end"),
            "hold": ("previous_frame", "return_start"),
            "reset": ("previous_frame", "return_start"),
        },
        "camera_execution": {mode: ("mechanism", "screen_result") for mode in ("move", "hold")},
        "scoped_constraint": {"preserve": ("constraint",)},
        "reference_state": {"preserve": ("constraint",)},
    }
    reviewed_cameras: dict[str, str] = {}
    seen_ids: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append(issue("source_review_entry_invalid", "Source review entries must be mappings."))
            continue
        intent_id = entry.get("intent_id")
        if not text_value(intent_id) or intent_id in seen_ids:
            errors.append(issue("source_review_id_invalid", "Source review intent IDs must be nonempty and unique."))
        else:
            seen_ids.add(intent_id)
        if any(not text_value(entry.get(key)) for key in ("source_locator", "source_excerpt", "rationale")):
            errors.append(issue("source_review_provenance_missing", "Each obligation needs its source location, excerpt, and scoped rationale.", intent_id=intent_id))
        if entry.get("preservation_status") != "preserved":
            errors.append(issue("source_review_unresolved", "Resolve material source obligations before final validation.", intent_id=intent_id))
        scope, affected = entry.get("source_scope"), entry.get("affected_shots_or_phases")
        if not id_list(scope) or not id_list(affected) or not set(affected).issubset(scope) or not set(scope).issubset(shots):
            errors.append(issue("source_review_scope_invalid", "Affected shots must stay within the source scope and known final-text blocks.", intent_id=intent_id))
            continue
        requirement, treatment = entry.get("requirement_type"), entry.get("treatment")
        treatments = roles_by_treatment.get(requirement, {}) if isinstance(requirement, str) else {}
        roles = treatments.get(treatment) if isinstance(treatment, str) else None
        if roles is None:
            errors.append(issue("source_review_treatment_invalid", "Use a supported source-grounded treatment for this obligation.", intent_id=intent_id))
            continue
        evidence = entry.get("model_facing_carrier")
        if not isinstance(evidence, list) or not evidence:
            errors.append(issue("source_review_evidence_missing", "Source obligations need shot-local final-text evidence.", intent_id=intent_id))
            continue
        positions: dict[str, int] = {}
        ends: dict[str, int] = {}
        evidence_shots: dict[str, str] = {}
        covered_shots: set[str] = set()
        seen_roles: set[tuple[str, str]] = set()
        for carrier in evidence:
            if not isinstance(carrier, dict):
                errors.append(issue("source_review_evidence_invalid", "Evidence must name shot_id, role, and exact span.", intent_id=intent_id))
                continue
            shot_id, role, span = carrier.get("shot_id"), carrier.get("role"), carrier.get("span")
            if not text_value(shot_id) or shot_id not in affected or shot_id not in shot_positions:
                errors.append(issue("source_review_evidence_scope", "Evidence belongs outside the affected source scope.", intent_id=intent_id))
                continue
            if not text_value(role) or role not in roles or (role in positions and role != "constraint") or (shot_id, role) in seen_roles:
                errors.append(issue("source_review_evidence_role", "Each required role needs its own evidence record.", intent_id=intent_id))
                continue
            block = shots[shot_id]
            if not text_value(span) or block.count(span) != 1:
                errors.append(issue("source_review_span_missing", "Evidence must occur uniquely inside its specified final-text shot.", intent_id=intent_id, role=role))
                continue
            positions[role] = shot_positions[shot_id] + block.index(span)
            ends[role] = positions[role] + len(span)
            evidence_shots[role] = shot_id
            covered_shots.add(shot_id)
            seen_roles.add((shot_id, role))
        if any(role not in positions for role in roles):
            errors.append(issue("source_review_relation_missing", "A required source relation has no final-text carrier.", intent_id=intent_id))
        elif requirement == "camera_execution":
            if len(affected) != 1 or affected[0] in reviewed_cameras:
                errors.append(issue("camera_execution_scope", "Use one execution entry per camera shot or phase.", intent_id=intent_id))
            elif max(positions.values()) < min(ends.values()):
                errors.append(issue("camera_execution_overlap", "Quote separate camera mechanism and visible result spans.", intent_id=intent_id))
            else:
                reviewed_cameras[affected[0]] = treatment
        else:
            ordered = [positions[role] for role in roles]
            if len(set(ordered)) != len(ordered) or ordered != sorted(ordered):
                errors.append(issue("source_review_order_changed", "Final text collapsed or reordered the protected relation.", intent_id=intent_id))
            if requirement == "camera_return" and (
                evidence_shots["previous_frame"] == evidence_shots["return_start"]
                or (treatment == "continue" and evidence_shots["return_start"] != evidence_shots["return_end"])
            ):
                errors.append(issue("source_review_camera_shots", "A return must reference an earlier shot and keep its own start and end together.", intent_id=intent_id))
        if covered_shots != set(affected):
            errors.append(issue("source_review_affected_uncovered", "Every claimed affected shot needs localized evidence.", intent_id=intent_id))
    for request in camera_shots or ():
        shot_id, _, mode = request.rpartition("=")
        if not shot_id.strip() or mode not in {"move", "hold"}:
            errors.append(issue("camera_review_invalid", "Use SHOT_ID=move or SHOT_ID=hold."))
        elif reviewed_cameras.get(shot_id) != mode:
            errors.append(issue("camera_execution_missing", "Missing the approved camera treatment in the requested block.", shot_id=shot_id, expected=mode))
    return errors


def validate_kling40(data: Any, prompt: str) -> list[dict[str, Any]]:
    """Check declared web-entry facts; unknown measurements are not verified.

    This does not inspect uploaded pixels, infer a Kling tokenizer, or assess
    prompt semantics. Limits come from the 2026-10-14 official 4.0 guide.
    """
    if not isinstance(data, dict):
        return [issue("kling_contract_missing", "Kling 4.0 requires a current runtime qualification mapping.")]
    errors: list[dict[str, Any]] = []

    def reject(code: str, message: str, **context: Any) -> None:
        errors.append(issue("kling_" + code, message, **context))

    def number(value: Any) -> bool:
        return type(value) in (int, float) and float("-inf") < value < float("inf")

    if data.get("explicit_target_selection") is not True:
        reject("target_not_explicit", "Select Standard Kling 4.0 explicitly; Flash is not an alias.")
    entry, task = data.get("entry"), data.get("task")
    if not isinstance(entry, str) or entry not in {"omni_reference", "keyframes"}:
        reject("entry_invalid", "Choose exactly one verified Kling web entry.")
    if not isinstance(task, str) or task not in {"generate", "edit"} or (task == "edit" and entry != "omni_reference"):
        reject("task_invalid", "Video editing requires Omni Reference.")
    duration = data.get("duration_seconds")
    if type(duration) is not int or not 3 <= duration <= 30:
        reject("duration_invalid", "Standard 4.0 duration must be an integer from 3 through 30.")
    if not isinstance(data.get("resolution"), str) or data["resolution"] not in {"720p", "1080p", "4K"}:
        reject("resolution_invalid", "Unsupported Standard 4.0 resolution.")
    tokens = data.get("prompt_token_count")
    if tokens is not None and (type(tokens) is not int or not 0 < tokens <= 8000):
        reject("token_limit", "A supplied Kling token count must be between 1 and 8,000; characters are not tokens.")

    bindings = data.get("input_bindings")
    if not isinstance(bindings, list):
        reject("bindings_invalid", "Input bindings must be an explicit list, empty for text-only work.")
        bindings = []
    counts = {kind: 0 for kind in ("image", "video", "image_element", "video_element", "voice_profile")}
    mentions: list[str] = []
    primary = 0
    times: list[float] = []
    video_seconds = 0.0
    for index, binding in enumerate(bindings):
        if not isinstance(binding, dict):
            reject("binding_invalid", "Each binding must be a mapping.", index=index)
            continue
        kind, role = binding.get("kind"), binding.get("role")
        if not isinstance(kind, str) or kind not in counts:
            reject("input_kind_invalid", "Unsupported input kind; arbitrary audio is not a voice profile.", index=index)
            continue
        counts[kind] += 1
        if not all(binding.get(key) for key in ("material_key", "allowed_authority", "denied_authority")):
            reject("authority_missing", "Each input needs a stable identity and scoped authority.", index=index)
        mention = binding.get("native_mention")
        if not isinstance(mention, str) or not mention.startswith("@") or not mention.strip("@ "):
            reject("mention_invalid", "Bind the actual uploaded asset or selected voice-profile mention.", index=index)
        else:
            mentions.append(mention)
            if kind in {"image", "video"} and not re.fullmatch(r"@" + kind.title() + r"\s*[1-9]\d*", mention):
                reject("mention_kind", "Image/video mentions must match their actual media kind.", index=index)
            if mention not in prompt:
                reject("binding_unused", "Admitted input has no reference in the final prompt.", mention=mention)
        if entry == "keyframes":
            if kind != "image" or not isinstance(role, str) or role not in {"first_frame", "middle_frame", "last_frame"}:
                reject("entry_role_conflict", "Dedicated Keyframes accepts image-keyframe inputs only.", index=index)
            at = binding.get("time_seconds")
            if not number(at) or not number(duration) or not 0 <= at <= duration:
                reject("keyframe_time", "Keyframe time must lie within the output duration.", index=index)
            else:
                times.append(float(at))
                if (role == "first_frame" and at != 0) or (role == "last_frame" and at != duration) or (role == "middle_frame" and not 0 < at < duration):
                    reject("keyframe_role_time", "Keyframe role and timestamp disagree.", index=index)
        elif entry == "omni_reference":
            allowed = {"voice"} if kind == "voice_profile" else {"reference", "edit_base"} if kind == "video" else {"reference"}
            if not isinstance(role, str) or role not in allowed:
                reject("entry_role_conflict", "Omni reference roles cannot masquerade as dedicated timeline slots.", index=index)
        if role == "edit_base":
            primary += 1
        media_duration = binding.get("duration_seconds")
        if media_duration is not None:
            limits = {"video": (3, 30), "video_element": (3, 8), "voice_profile": (5, 30)}.get(kind)
            if limits and (not number(media_duration) or not limits[0] <= media_duration <= limits[1]):
                reject("media_duration", "Declared source duration is outside its input-kind limit.", index=index)
            if kind in {"video", "video_element"} and number(media_duration):
                video_seconds += media_duration
        size = binding.get("size_mb")
        size_limit = {"image": 30, "video": 300, "voice_profile": 50}.get(kind)
        if size is not None and size_limit is not None and (not number(size) or not 0 < size <= size_limit):
            reject("media_size", "Declared source size is outside its input-kind limit.", index=index)
        ratio = binding.get("aspect_ratio")
        if ratio is not None and kind in {"image", "video"} and (not number(ratio) or not 0.4 <= ratio <= 2.5):
            reject("media_aspect", "Declared input aspect must be within 2:5–5:2.", index=index)
    if len(mentions) != len(set(mentions)):
        reject("mention_duplicate", "Each uploaded mention must map to one binding.")
    used = {m.group(0) for m in re.finditer(r"@(?:Image|Video|Element)\s*[1-9]\d*", prompt)}
    if used - set(mentions):
        reject("mention_unmapped", "Final prompt refers to undeclared uploads.", values=sorted(used - set(mentions)))
    if len(times) != len(set(times)):
        reject("keyframe_time_conflict", "Two distinct keyframe inputs occupy the same instant.")
    if primary != (1 if task == "edit" else 0):
        reject("edit_base_count", "Edit requires exactly one primary video; generation has none.")
    video_count = counts["video"] + counts["video_element"]
    if video_count > 5 or video_seconds > 30:
        reject("video_pool_limit", "Reference, edit and element videos share five clips and thirty seconds.")
    if counts["image"] > 10 or counts["voice_profile"] > 3 or counts["video_element"] > 3 or counts["image_element"] + counts["video_element"] > 7 or len(bindings) > 15:
        reject("asset_limit", "The selected input set exceeds a per-kind or combined asset limit.")
    concrete = {"21:9", "16:9", "1:1", "9:16"}
    allowed_aspects = {"inherited"} if entry == "keyframes" and bindings else concrete | ({"Auto"} if entry == "omni_reference" else set())
    if not isinstance(data.get("aspect_ratio"), str) or data["aspect_ratio"] not in allowed_aspects:
        reject("aspect_invalid", "Omni uses a supported ratio/Auto; uploaded Keyframes inherit the first image ratio.")
    return errors


def recorded_turn_line(speaker: str, turn: int, part: dict[str, Any], first: bool, language: str) -> str:
    on_screen = part["placement"] == "on_screen"
    if language == "zh":
        action = "开始" if first else "继续"
        placement = "画内" if on_screen else "画外"
        sync = ""
        if on_screen:
            sync = "，口型同步" if part["lip_sync"] == "required" else "，嘴部不可见"
        return f"{speaker}在{placement}{action}录音第{turn}轮对白{sync}。"
    action = "starts" if first else "continues"
    placement = "off-screen"
    if on_screen:
        placement = "on screen with synced lips" if part["lip_sync"] == "required" else "on screen with their mouth out of view"
    return f"{speaker} {action} recorded turn {turn} {placement}."


def validate_recorded_dialogue_text(data: dict[str, Any], prompt: str) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    recording = data["recorded_dialogue"]
    seedance = data.get("seedance25")
    if data.get("adapter_id") != "seedance_2_5" or not isinstance(seedance, dict) or seedance.get("route") != "omni_reference":
        errors.append(issue("recorded_dialogue_route_unsupported", "This recorded dialogue contract is qualified for Seedance 2.5 Omni Reference."))

    native_ref, language = recording.get("native_ref"), recording.get("prompt_language")
    bindings = data.get("native_bindings")
    if (
        not isinstance(native_ref, str) or not re.fullmatch(r"@Audio [1-9][0-9]*", native_ref)
        or not isinstance(bindings, (list, dict)) or native_ref not in bindings
    ):
        errors.append(issue("recorded_dialogue_binding_missing", "Bind the recorded dialogue excerpt to its active native audio mention."))
    if not isinstance(language, str) or language not in RECORDED_AUDIO_ROLE:
        errors.append(issue("recorded_dialogue_language_unsupported", "The recorded turn instructions are qualified in Chinese and English."))
    if errors:
        return errors

    role = f"{native_ref}: {RECORDED_AUDIO_ROLE[language]}"
    lines = prompt.splitlines()
    roles = [line for line in lines if re.match(rf"^[ \t]*{re.escape(native_ref)}[ \t]*[:：]", line)]
    if roles != [role]:
        errors.append(issue("recorded_dialogue_authority_missing", "The audio role must uniquely assign wording, delivery, timing, and voices to the recording."))

    excluded_lines = data.get("excluded_script_lines", [])
    if not isinstance(excluded_lines, list) or any(not isinstance(line, str) or not line.strip() for line in excluded_lines):
        errors.append(issue("recorded_dialogue_script_check_invalid", "Excluded script evidence must be a list of known full written lines."))
    elif any(line.strip() in prompt for line in excluded_lines) or re.search(r"\{[^{}]+\}", prompt):
        errors.append(issue("recorded_dialogue_written_words", "The recorded dialogue prompt contains competing written speech."))

    shots = data["prompt_shots"]
    expected_lines = []
    previous_end = 0
    for event in data["vocal_events"]:
        for part_number, part in enumerate(event["recording_parts"]):
            shot_id = part["shot_id"]
            block = shots[shot_id]
            line = recorded_turn_line(event["speaker"], event["source_turn"], part, part_number == 0, language)
            expected_lines.append(line)
            if not isinstance(block, str) or not block or prompt.count(block) != 1 or block.splitlines().count(line) != 1:
                errors.append(issue("recorded_dialogue_shot_evidence", "Each turn part needs its exact start or continuation line in the assigned shot.", shot_id=shot_id))
                continue
            position = prompt.index(block) + block.index(line)
            if position < previous_end:
                errors.append(issue("recorded_dialogue_turn_order", "Recorded dialogue moves back to an earlier shot or turn.", shot_id=shot_id))
            previous_end = position + len(line)
    if [line for line in lines if RECORDED_TURN_RE.fullmatch(line)] != expected_lines:
        errors.append(issue("recorded_dialogue_turn_inventory", "Keep only the approved starts and continuations, in recorded order."))
    return errors


def vocal_event_matches_reaction(event: dict[str, Any], reaction: dict[str, Any]) -> bool:
    if reaction.get("speaker") is not None and event.get("speaker") != reaction["speaker"]:
        return False
    beat = reaction.get("beat_id")
    if "source_turn" not in event:
        return event.get("beat") == beat
    parts = event.get("recording_parts")
    return isinstance(parts, list) and any(
        isinstance(part, dict) and (part.get("shot_id") == beat or (part.get("beat") is not None and part["beat"] == beat))
        for part in parts
    )


def validate_kling45_preview(q: Any, prompt: str) -> list[dict[str, Any]]:
    """Qualify the Preview web workspace. Frame slots carry no Omni handles."""
    if not isinstance(q, dict):
        return [issue("kling45_contract_missing", "Supply the Kling 4.5 Preview web qualification.")]
    errors = []

    def reject(code: str, message: str, **context: Any) -> None:
        errors.append(issue("kling45_" + code, message, **context))

    fields = {"explicit_target_selection", "entry", "task", "duration_seconds",
              "resolution", "aspect_ratio", "input_bindings", "prompt_token_count"}
    if set(q) - fields:
        reject("unsupported_control", "Use only verified Preview web controls.")
    if q.get("explicit_target_selection") is not True:
        reject("target_not_explicit", "Select Kling 4.5 Preview explicitly.")
    if q.get("entry") != "keyframes" or q.get("task") != "generate":
        reject("entry_invalid", "Preview web supports generation in Keyframes only.")
    duration = q.get("duration_seconds")
    if type(duration) is not int or not 3 <= duration <= 45:
        reject("duration_invalid", "Select a whole number of seconds from 3 through 45.")
    if q.get("resolution") not in ("480p_draft", "1080p"):
        reject("resolution_invalid", "Select 480p Draft or 1080p.")
    if q.get("aspect_ratio") not in ("Auto", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"):
        reject("aspect_invalid", "Select a supported Preview web aspect ratio.")
    count = q.get("prompt_token_count")
    if count is not None and (type(count) is not int or not 1 <= count <= 16_000):
        reject("token_limit", "A measured Kling count must be between 1 and 16,000 tokens.")
    if re.search(r"@(?:Image|Video|Audio|Voice|Element|图片|图像|视频|音频|主体|声音)\s*\d+", prompt, re.I):
        reject("mention_invalid", "Preview web uses frame slots without numbered asset mentions.")

    bindings = q.get("input_bindings")
    if not isinstance(bindings, list) or len(bindings) > 2:
        reject("bindings_invalid", "Supply an ordered list of zero, one or two frame images.")
        return errors
    required = ("material_key", "allowed_authority", "denied_authority")
    allowed = {"kind", "role", "size_mb", "aspect_ratio", *required}
    for index, item in enumerate(bindings):
        role = ("first_frame", "last_frame")[index]
        if (not isinstance(item, dict) or item.get("kind") != "image"
                or item.get("role") != role or set(item) - allowed):
            reject("slot_invalid", "Bind only a first image followed by an optional last image.", index=index)
            continue
        if not all(isinstance(item.get(k), str) and item[k].strip() for k in required):
            reject("authority_missing", "Identify each frame and its scoped authority.", index=index)
        size, ratio = item.get("size_mb"), item.get("aspect_ratio")
        if size is not None and (type(size) not in (int, float) or not 0 < size <= 30):
            reject("media_size", "Each image must fit the 30 MB limit.", index=index)
        if ratio is not None and (type(ratio) not in (int, float) or not 0.4 <= ratio <= 2.5):
            reject("media_aspect", "Use an image width/height from 2:5 through 5:2.", index=index)
    return errors


def validate_happywan(q: Any) -> list[dict[str, Any]]:
    if not isinstance(q, dict):
        return [issue("happywan_contract_missing", "Supply the HappyWan qualification in the current trace.")]
    route = q.get("route")
    if route not in ("text", "first", "last", "first_last", "reference", "edit", "extend"):
        return [issue("happywan_route_invalid", "Specify the approved input route.")]
    roles = q.get("input_roles")
    frames = {"text": [], "first": ["first_frame"], "last": ["last_frame"], "first_last": ["first_frame", "last_frame"]}
    if not isinstance(roles, list) or any(not isinstance(v, str) for v in roles):
        return [issue("happywan_inputs_invalid", "List the role of each admitted input.")]
    errors = []
    if route in frames:
        valid = sorted(roles) == sorted(frames[route])
    else:
        caps = {"reference_image": 50, "reference_video": 10, "reference_audio": 10}
        valid = bool(roles) and all(v in caps for v in roles) and all(roles.count(v) <= n for v, n in caps.items())
        if route in ("edit", "extend"):
            valid = valid and "reference_video" in roles
    if not valid:
        errors.append(issue("happywan_inputs_invalid", "The declared media roles or counts do not fit the route."))
    seconds = q.get("duration_seconds")
    if route == "edit":
        if seconds != "source":
            errors.append(issue("happywan_edit_duration", "Whole-video edit uses source timing."))
    elif type(seconds) is not int or not 2 <= seconds <= 45:
        errors.append(issue("happywan_duration_invalid", "Declare the planned generation length in whole seconds, from 2 to 45."))
    return errors


def validate_compile_trace(data: dict[str, Any], camera_shots: list[str] | None = None) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    prompt = data.get("prompt")
    errors.extend(validate_source_review(data, camera_shots))
    if isinstance(prompt, str):
        errors.extend(
            validate_prompt_text(
                prompt,
                int(data.get("character_limit", max(len(prompt), 1) if data.get("adapter_id") in ("kling_4_0", "kling_4_5_preview") else 10_000)),
                data.get("native_bindings"),
            )
        )

    if ownership_validation_required(data):
        errors.extend(validate_serialization_ownership(data, prompt if isinstance(prompt, str) else ""))
    for field, code in (
        ("active_stages", "active_stage_count"),
        ("production_spines", "production_spine_count"),
        ("material_registries", "material_registry_count"),
    ):
        values = data.get(field)
        if values is not None and (not isinstance(values, list) or len(values) != 1):
            errors.append(issue(code, f"{field} must contain exactly one active owner."))
    # Old traces retain the legacy contract. New work uses scoped decisions.
    modes = data.get("director_modes")
    legacy = legacy_scope(data)
    if "director_modes" in data or legacy:
        if not isinstance(modes, list) or len(modes) != 1:
            errors.append(issue("director_mode_count", "A legacy mode list needs one entry."))
        elif modes[0] not in ("auteur", "apprentice", "screenwriter"):
            errors.append(issue("director_mode_invalid", "Unknown legacy Director Mode."))
    if legacy and data.get("conversation_mode_declared") is not True:
        errors.append(issue("director_mode_undeclared", "Legacy trace lacks its required declaration."))

    seedance = data.get("seedance25")
    if seedance is not None:
        errors.extend(validate_seedance25(seedance, prompt if isinstance(prompt, str) else ""))

    seedance20 = data.get("seedance20")
    if seedance20 is not None:
        errors.extend(validate_seedance20(seedance20))

    minimax_h3 = data.get("minimax_h3")
    if minimax_h3 is not None:
        errors.extend(validate_minimax_h3(minimax_h3, prompt if isinstance(prompt, str) else ""))

    if data.get("adapter_id") == "kling_4_0" or "kling40" in data:
        errors.extend(validate_kling40(data.get("kling40"), prompt if isinstance(prompt, str) else ""))

    if data.get("adapter_id") == "kling_4_5_preview" or "kling45_preview" in data:
        errors.extend(validate_kling45_preview(data.get("kling45_preview"), prompt if isinstance(prompt, str) else ""))
        if "recorded_dialogue" in data or data.get("native_bindings"):
            errors.append(issue("kling45_reference_invalid", "Preview web has no recorded voice or Omni input pool."))

    if data.get("adapter_id") == "happywan":
        errors.extend(validate_happywan(data.get("happywan")))

    language_compaction = data.get("language_compaction")
    if language_compaction is not None:
        errors.extend(
            validate_language_compaction(
                language_compaction,
                prompt if isinstance(prompt, str) else "",
                data.get("adapter_id"),
            )
        )

    for unit in data.get("split_units", []) or []:
        if not isinstance(unit, dict) or not unit.get("unit_label"):
            errors.append(issue("split_unit_invalid", "Split unit record must be a labeled mapping."))
            continue
        if not unit.get("start_state") or not unit.get("end_state"):
            errors.append(issue("split_state_missing", "Every approved split unit needs its own start and end state.", unit=unit.get("unit_label")))
        if unit.get("independently_executable") is not True:
            errors.append(issue("split_unit_not_executable", "Every approved split unit must be independently executable.", unit=unit.get("unit_label")))

    for intent in data.get("material_intents", []) or []:
        carriers = intent.get("carriers", []) if isinstance(intent, dict) else []
        if not carriers:
            errors.append(issue("observable_intent_orphan", "A material abstract intent has no observable carrier."))

    direction = data.get("directing_intention_contract")
    if direction is not None:
        if not isinstance(direction, dict) or not direction.get("statement") or not direction.get("source"):
            errors.append(issue("directing_intention_invalid", "Directing intention requires one functional statement and source."))
        else:
            lenses = direction.get("dramatic_lenses", []) or []
            if not isinstance(lenses, list) or any(value not in DRAMATIC_LENSES for value in lenses):
                errors.append(issue("dramatic_lens_invalid", "Dramatic lenses must be selective registered lenses."))
            if direction.get("non_narrative") is True and direction.get("psychology_forced") is True:
                errors.append(issue("non_narrative_psychology_forced", "Non-narrative work may not be forced into psychological story logic."))
            instruments = direction.get("instrument_coherence", {})
            if not isinstance(instruments, dict) or not instruments:
                errors.append(issue("instrument_coherence_missing", "Material directing intention requires an instrument-coherence review."))
            else:
                for instrument, record in instruments.items():
                    if not isinstance(record, dict) or record.get("relationship") not in INSTRUMENT_RELATIONSHIPS:
                        errors.append(issue("instrument_relationship_invalid", "Each active instrument must support, counterpoint, or remain neutral.", instrument=instrument))
                    elif record.get("relationship") == "counterpoint" and not record.get("function"):
                        errors.append(issue("instrument_counterpoint_unmotivated", "A counterpoint instrument requires a stated function.", instrument=instrument))

    for review in data.get("default_solution_review", []) or []:
        if not isinstance(review, dict) or any(
            not review.get(key)
            for key in ("tempting_default", "why_it_weakens_this_specific_scene", "chosen_replacement", "replacement_carrier")
        ):
            errors.append(issue("default_solution_review_incomplete", "A default review requires a scene-specific weakness and executable replacement."))
            continue
        if review.get("director_locked") is True and review.get("rejected") is True:
            errors.append(issue("auteur_locked_default_rejected", "A director-locked conventional choice may not be rejected merely as a default."))

    voice = data.get("directorial_voice_contract")
    if voice is not None:
        if not isinstance(voice, dict):
            errors.append(issue("directorial_voice_invalid", "Directorial voice must be a functional mapping."))
        else:
            dimensions = voice.get("functional_dimensions")
            if not isinstance(dimensions, dict) or not any(dimensions.values()):
                errors.append(issue("directorial_voice_empty", "Directorial voice requires at least one functional decision tendency."))
            if voice.get("preset_label_is_authority") is True:
                errors.append(issue("directorial_voice_preset_authority", "A descriptive preset label cannot own directorial voice."))
            if voice.get("named_living_director_imitation") is True:
                errors.append(issue("living_director_imitation_forbidden", "Directorial voice may not imitate a named living director."))

    expressive_arc = data.get("cross_generation_expressive_arc")
    if expressive_arc is not None:
        if not isinstance(expressive_arc, dict) or not isinstance(expressive_arc.get("generation_units"), list):
            errors.append(issue("expressive_arc_invalid", "Cross-generation expressive arc requires an ordered generation-unit list."))
        else:
            for deviation in expressive_arc.get("pattern_breaks", []) or []:
                if not isinstance(deviation, dict):
                    errors.append(issue("pattern_break_invalid", "Pattern break must be a mapping."))
                    continue
                if deviation.get("pattern_established") is not True or not deviation.get("function"):
                    errors.append(issue("pattern_break_unmotivated", "A pattern break requires an established pattern and material function."))
                if deviation.get("future_beat_leak") is True:
                    errors.append(issue("expressive_arc_future_leak", "Global expressive planning may not leak future beats into a local compile."))

    endpoint = data.get("endpoint_contract")
    if endpoint is not None:
        if not isinstance(endpoint, dict) or endpoint.get("purpose") not in ENDPOINT_PURPOSES or not endpoint.get("observable_end_state"):
            errors.append(issue("endpoint_contract_invalid", "Endpoint contract requires one supported purpose and observable end state."))
        else:
            purpose = endpoint["purpose"]
            if purpose == "extension_anchor" and not endpoint.get("open_carriers"):
                errors.append(issue("extension_anchor_closed", "Extension anchor requires at least one controlled open carrier."))
            if purpose == "loop_seam" and not endpoint.get("seam_matches"):
                errors.append(issue("loop_seam_unmatched", "Loop seam requires explicit visual or audio phase matches."))
            if purpose == "hero_hold" and endpoint.get("settled_readable") is not True:
                errors.append(issue("hero_hold_unreadable", "Hero hold must settle into a stable readable state."))
            if purpose == "edit_point" and endpoint.get("clean_visual_audio_boundary") is not True:
                errors.append(issue("edit_point_unclean", "Edit point requires a clean visual and audio boundary."))
            if purpose == "reveal_or_payoff" and endpoint.get("readability_hold") is not True:
                errors.append(issue("payoff_hold_missing", "Reveal or payoff endpoint requires a readability hold."))

    core_version = data.get("core_version")
    version_match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", core_version) if isinstance(core_version, str) else None
    current_performance_contract = version_match is not None and tuple(map(int, version_match.groups())) >= (4, 2, 0)
    for beat in data.get("performance_beats", []) or []:
        if not isinstance(beat, dict):
            errors.append(issue("performance_beat_invalid", "Performance beat must be a mapping."))
            continue
        carriers = beat.get("physical_carriers", []) or []
        if not isinstance(carriers, list):
            errors.append(issue("performance_carriers_invalid", "Performance carriers must be a list.", beat_id=beat.get("beat_id")))
            carriers = []
        if beat.get("material", True) is not False and not 1 <= len(carriers) <= 3:
            errors.append(
                issue("performance_carrier_density", "A material performance beat must keep one to three coordinated carrier groups.", beat_id=beat.get("beat_id"), count=len(carriers))
            )
        for carrier in carriers:
            if isinstance(carrier, str) and carrier.strip():
                continue
            if not isinstance(carrier, dict):
                errors.append(issue("performance_carrier_invalid", "A carrier must be a nonempty string or coordinated group.", beat_id=beat.get("beat_id")))
                continue
            elements = carrier.get("elements")
            if (
                not carrier.get("shared_function")
                or carrier.get("relation") not in {"sequential", "concurrent"}
                or not isinstance(elements, list)
                or not 1 <= len(elements) <= 5
                or any(not isinstance(value, str) or not value.strip() for value in elements)
                or len(set(elements)) != len(elements)
            ):
                errors.append(issue("performance_group_unbounded", "A coordinated carrier group needs one function, one temporal relation, and one to five distinct concrete elements.", beat_id=beat.get("beat_id")))
        if beat.get("shot_scale") and beat.get("carrier_legible") is not True:
            errors.append(issue("shot_scale_illegible", "A selected carrier is not legible at the committed shot scale.", beat_id=beat.get("beat_id")))
        if beat.get("exact_dialogue"):
            embodied = any(
                beat.get(key)
                for key in ("onset", "dialogue_delivery", "release_or_aftermath", "listener_response")
            )
            if not embodied:
                errors.append(issue("embodied_dialogue_missing", "Material dialogue has no executable performance causality.", beat_id=beat.get("beat_id")))
        if current_performance_contract and beat.get("material", True) is not False and isinstance(prompt, str):
            evidence = beat.get("prompt_evidence")
            required_roles = ["trigger"]
            if beat.get("interpretation_or_delay"):
                required_roles.append("transition")
            required_roles.append("response")
            if beat.get("release_or_aftermath") or beat.get("next_state"):
                required_roles.append("aftermath")
            if beat.get("secondary_motion"):
                required_roles.append("secondary_motion")
            if not isinstance(evidence, dict):
                errors.append(issue("performance_prompt_evidence_missing", "Material performance requires actual final-text evidence.", beat_id=beat.get("beat_id")))
            else:
                positions = []
                for role in required_roles:
                    span = evidence.get(role)
                    if not isinstance(span, str) or not span.strip() or span not in prompt:
                        errors.append(issue("performance_prompt_span_missing", "A protected performance relation is absent from the final prompt.", beat_id=beat.get("beat_id"), role=role))
                    else:
                        positions.append((role, prompt.index(span)))
                if len({position for _, position in positions}) != len(positions):
                    errors.append(issue("performance_prompt_spans_collapsed", "Distinct performance roles cannot all be claimed from one undifferentiated span.", beat_id=beat.get("beat_id")))
                if beat.get("timing_relation", "sequential") == "sequential" and positions != sorted(positions, key=lambda item: item[1]):
                    errors.append(issue("performance_prompt_order_changed", "The final prompt changed the protected performance order.", beat_id=beat.get("beat_id")))

    feasibility = data.get("feasibility")
    if isinstance(feasibility, dict):
        systems = feasibility.get("systems", {})
        if not isinstance(systems, dict) or not systems:
            errors.append(issue("feasibility_systems_missing", "Feasibility must assess relevant attention systems."))
        else:
            high_pressure = False
            for system_name, assessment in systems.items():
                if not isinstance(assessment, dict) or assessment.get("risk") not in RISKS or not assessment.get("reason"):
                    errors.append(issue("feasibility_assessment_invalid", "Each relevant system needs low/medium/high risk and a reason.", system=system_name))
                    continue
                high_pressure = high_pressure or assessment["risk"] in {"medium", "high"}
            if high_pressure and not feasibility.get("weakest_beat"):
                errors.append(issue("weakest_beat_missing", "Material feasibility risk must identify the weakest beat."))
            if high_pressure and not feasibility.get("competing_objectives"):
                errors.append(issue("competing_objectives_missing", "Material feasibility risk must identify competing objectives."))
            if feasibility.get("competing_objectives") and not feasibility.get("experience_priority_stack"):
                errors.append(issue("priority_stack_missing", "Competing objectives require a scene-local Experience Priority Stack."))

    for change in data.get("structural_changes", []) or []:
        if not isinstance(change, dict):
            continue
        if change.get("applied") is True:
            if not change.get("function_before") or not change.get("function_transfer"):
                errors.append(issue("structural_function_unaccounted", "Applied structural subtraction has no function transfer."))
            if change.get("user_approved") is not True:
                errors.append(issue("structural_change_unapproved", "Material deletion, merge, split, or loss was applied without director approval."))

    camera = data.get("camera_agency")
    if isinstance(camera, dict) and camera.get("required") is True:
        for key in ("operator_goal", "body_path", "lens_target", "viewer_attachment"):
            if not camera.get(key):
                errors.append(issue("camera_agency_incomplete", "Required embodied camera is missing an execution field.", key=key))
        if camera.get("body_path") == camera.get("lens_target") and camera.get("opposed_paths") is True:
            errors.append(issue("camera_path_conflated", "Operator body path was conflated with an opposed lens target."))

    handoff = data.get("motion_state_handoff")
    if isinstance(handoff, dict):
        if not handoff.get("camera_velocity_and_direction") or not handoff.get("subject_and_world_motion"):
            errors.append(issue("motion_handoff_incomplete", "A relevant cross-unit handoff lacks motion state."))
        source = handoff.get("selected_take_source")
        if source and handoff.get("director_selected_take") is not True:
            errors.append(issue("unselected_take_as_truth", "An unselected generated take became continuity truth."))
        opening = set(handoff.get("opening_only_constraints", []) or [])
        persistent = set(handoff.get("persistent_constraints", []) or [])
        forbidden_overlap = opening & persistent & set(handoff.get("must_not_persist", []) or [])
        if forbidden_overlap:
            errors.append(issue("opening_constraint_persisted", "An opening-only constraint was incorrectly made persistent.", values=sorted(forbidden_overlap)))

    for chain in data.get("physical_causality", []) or []:
        if not isinstance(chain, dict):
            errors.append(issue("physical_chain_invalid", "Physical causality entry must be a mapping."))
            continue
        if chain.get("production_critical") is True:
            for key in ("initial_state", "trigger", "contact", "release_or_lock", "rebound_or_settling", "aftermath"):
                if not chain.get(key):
                    errors.append(issue("physical_chain_incomplete", "A production-critical physical chain is incomplete.", key=key, object=chain.get("object_or_system")))
            if chain.get("mechanical_transformation") is True:
                if not chain.get("part_provenance") or not chain.get("load_bearing_state"):
                    errors.append(issue("transformation_topology_missing", "A critical mechanical transformation lacks provenance or load-bearing state.", object=chain.get("object_or_system")))

    for reference in data.get("reference_admission", []) or []:
        if not isinstance(reference, dict):
            continue
        if not reference.get("conditioning_risk") or not reference.get("practical_loss_if_withheld"):
            errors.append(issue("reference_risk_unassessed", "Runtime reference admission lacks conditioning risk or practical-loss analysis."))
        changed = reference.get("requested_strategy") and reference.get("strategy") != reference.get("requested_strategy")
        if reference.get("director_requested") is True and changed and reference.get("user_approved") is not True:
            errors.append(issue("requested_reference_changed_silently", "A director-requested runtime material strategy changed without approval."))

    prompt_text = prompt if isinstance(prompt, str) else ""
    vocal_events = data.get("vocal_events", []) or []
    shots = data.get("prompt_shots")
    recording_errors = validate_recorded_turns(data, list(shots) if isinstance(shots, dict) else [])
    errors.extend(recording_errors)
    if "recorded_dialogue" in data and not recording_errors:
        errors.extend(validate_recorded_dialogue_text(data, prompt_text))
    if not isinstance(vocal_events, list):
        errors.append(issue("vocal_events_invalid", "Vocal events must be a list."))
        vocal_events = []
    seen_events: set[str] = set()
    for event in vocal_events:
        if not isinstance(event, dict):
            errors.append(issue("vocal_event_invalid", "Vocal event must be a mapping."))
            continue
        event_id = str(event.get("event_id", ""))
        if not event_id or event_id in seen_events:
            errors.append(issue("vocal_event_duplicate", "Vocal event IDs must be unique.", event_id=event_id))
        seen_events.add(event_id)
        if "source_turn" in event:
            continue
        event_type = event.get("event_type", "locked_dialogue")
        if event_type not in VOCAL_EVENT_TYPES:
            errors.append(issue("vocal_event_type_invalid", "Vocal event type is unsupported.", event_id=event_id))
        required = ("speaker", "beat", "allowed_count")
        if event_type != "authorized_nonlexical":
            required += ("exact_text", "language")
        else:
            required += ("nonlexical_description",)
        for key in required:
            if event.get(key) in (None, ""):
                errors.append(issue("vocal_event_incomplete", "Vocal event is missing ownership data.", event_id=event_id, key=key))
        if event_type != "locked_dialogue" and event.get("authorization_source") not in VOCAL_AUTH_SOURCES:
            errors.append(issue("vocal_event_unauthorized", "An added vocal event needs a specific scope grant or recorded preference.", event_id=event_id))
        if event_type == "authorized_nonlexical" and event.get("exact_text"):
            errors.append(issue("nonlexical_event_has_words", "A nonlexical event must use a sound description rather than exact dialogue text.", event_id=event_id))
        exact_text = event.get("nonlexical_description") if event_type == "authorized_nonlexical" else event.get("exact_text")
        allowed = event.get("allowed_count")
        if not isinstance(allowed, int) or isinstance(allowed, bool) or allowed < 1:
            errors.append(issue("vocal_event_count_invalid", "A vocal event needs a positive integer count.", event_id=event_id))
        elif isinstance(exact_text, str) and exact_text and prompt_text.count(exact_text) != allowed:
            errors.append(issue("vocal_event_count_mismatch", "Vocal content count differs from its approved event count.", event_id=event_id, expected=allowed, actual=prompt_text.count(exact_text)))
        if current_performance_contract and isinstance(prompt, str):
            span = event.get("prompt_evidence")
            if not isinstance(span, str) or span not in prompt or not all(value in span for value in (str(event.get("speaker", "")), str(exact_text or ""))):
                errors.append(issue("vocal_event_prompt_evidence_missing", "Final-text vocal evidence must identify the speaker and exact event content.", event_id=event_id))
        presentation = event.get("presentation")
        presentations = presentation if isinstance(presentation, list) else [presentation] if presentation is not None else []
        if presentation is not None and len(presentations) != allowed:
            errors.append(issue("vocal_presentation_count_mismatch", "Provide one presentation record per approved occurrence of this vocal content.", event_id=event_id))
        for presentation in presentations:
            if not isinstance(presentation, dict):
                errors.append(issue("vocal_presentation_invalid", "Voice presentation must be a mapping.", event_id=event_id))
                continue
            placement, sync = presentation.get("placement"), presentation.get("lip_sync")
            if not isinstance(placement, str) or not isinstance(sync, str) or sync not in VOCAL_PLACEMENT_SYNC.get(placement, set()):
                errors.append(issue("vocal_presentation_conflict", "Voice placement and visible lip synchronization disagree.", event_id=event_id))
            shot_id, span = presentation.get("shot_id"), presentation.get("span")
            blocks = data.get("prompt_shots")
            block = blocks.get(shot_id) if isinstance(blocks, dict) and isinstance(shot_id, str) else None
            if (
                not isinstance(block, str) or not block.strip() or prompt_text.count(block) != 1
                or not isinstance(span, str) or not span.strip() or block.count(span) != 1
                or not all(value in span for value in (str(event.get("speaker", "")), str(exact_text or "")))
            ):
                errors.append(issue("vocal_presentation_evidence_missing", "Voice presentation needs speaker and event content together in its exact shot-local evidence span.", event_id=event_id))
    for reaction in data.get("silent_reaction_beats", []) or []:
        if not isinstance(reaction, dict):
            continue
        mode = reaction.get("mode", "strict_no_vocal")
        if mode not in {"strict_no_vocal", "no_dialogue"}:
            errors.append(issue("silence_mode_invalid", "Silent reaction mode is unsupported.", beat_id=reaction.get("beat_id")))
        matching = [event for event in vocal_events if isinstance(event, dict) and vocal_event_matches_reaction(event, reaction)]
        forbidden = mode == "strict_no_vocal" and matching or mode == "no_dialogue" and any(event.get("event_type", "locked_dialogue") != "authorized_nonlexical" for event in matching)
        if reaction.get("speech") or reaction.get("subtitle_or_visible_text") or forbidden:
            errors.append(issue("silence_ownership_violation", "A silent reaction acquired unauthorized voice, speech, or visible text.", beat_id=reaction.get("beat_id")))

    state = data.get("state")
    if state is not None:
        errors.extend(validate_state_data(state, check_locators=False))
    return errors


def valid_sampling_inputs(item: Any) -> bool:
    return (
        isinstance(item, dict)
        and isinstance(item.get("prompt_sha256"), str)
        and bool(re.fullmatch(r"[0-9a-f]{64}", item["prompt_sha256"]))
        and all(isinstance(item.get(k), str) and item[k].strip() for k in ("route", "model", "resolution"))
        and type(item.get("duration")) in (float, int) and 0 < item["duration"] < float("inf")
        and isinstance(item.get("references"), list)
        and all(isinstance(ref, str) and ref.strip() for ref in item["references"])
        and isinstance(item.get("settings"), dict)
        and all(item["settings"].get(k) not in (None, "") for k in ("sound", "aspect"))
    )


def validate_generation_evidence(document: Any) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict) or not isinstance(document.get("generation_evidence"), dict):
        return [issue("generation_evidence_invalid", "Generation evidence must contain a generation_evidence mapping.")]
    evidence = document["generation_evidence"]

    disposition = evidence.get("take_disposition")
    if not isinstance(disposition, str) or disposition not in TAKE_DISPOSITIONS:
        errors.append(issue("take_disposition_invalid", "Generation evidence requires one supported take disposition.", value=disposition))
    root_cause = evidence.get("root_cause_classification")
    if not isinstance(root_cause, str) or root_cause not in ROOT_CAUSE_CLASSES:
        errors.append(issue("root_cause_classification_invalid", "Generation evidence requires one supported root-cause class.", value=root_cause))

    budget = evidence.get("attempt_budget")
    remaining: int | None = None
    if not isinstance(budget, dict):
        errors.append(issue("attempt_budget_invalid", "Generation evidence requires an explicit finite attempt budget."))
    else:
        values: dict[str, int] = {}
        for key in ("authorized_attempts", "attempts_used", "attempts_remaining"):
            value = budget.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                errors.append(issue("attempt_budget_unbounded", "Attempt counts must be finite non-negative integers.", key=key, value=value))
            else:
                values[key] = value
        if len(values) == 3 and values["attempts_remaining"] != values["authorized_attempts"] - values["attempts_used"]:
            errors.append(issue("attempt_budget_inconsistent", "Remaining attempts must equal authorized attempts minus used attempts."))
        if not isinstance(budget.get("budget_unit"), str) or not budget.get("budget_unit"):
            errors.append(issue("attempt_budget_unit_missing", "Attempt budget must name its counting unit."))
        if not isinstance(budget.get("cost_known"), bool):
            errors.append(issue("cost_known_not_explicit", "Attempt budget must explicitly state whether cost is known."))
        remaining = values.get("attempts_remaining")

    exit_condition = evidence.get("exit_condition")
    if not isinstance(exit_condition, str) or not exit_condition.strip():
        errors.append(issue("exit_condition_missing", "Every take disposition requires a non-empty exit condition."))
    next_authorized = evidence.get("next_attempt_authorized")
    if not isinstance(next_authorized, bool):
        errors.append(issue("next_attempt_authorization_invalid", "Generation evidence must explicitly state whether another attempt is authorized."))
    unaffected_preserved = evidence.get("unaffected_contracts_preserved")
    if not isinstance(unaffected_preserved, bool):
        errors.append(issue("unaffected_contracts_invalid", "Generation evidence must explicitly state whether unaffected contracts were preserved."))

    if disposition == "retry":
        if next_authorized is not True:
            errors.append(issue("retry_not_authorized", "Retry disposition requires explicit next-attempt authorization."))
        if remaining is None or remaining <= 0:
            errors.append(issue("retry_budget_exhausted", "Retry disposition requires positive remaining attempt budget."))
        changed_variable = evidence.get("changed_variable")
        if not isinstance(changed_variable, str) or not changed_variable.strip():
            errors.append(issue("retry_changed_variable_invalid", "Retry must name exactly one changed variable."))
        elif changed_variable.strip() == "sampling_draw":
            pair = evidence.get("sampling_inputs")
            previous = pair.get("previous") if isinstance(pair, dict) else None
            planned = pair.get("planned") if isinstance(pair, dict) else None
            if not valid_sampling_inputs(previous) or not valid_sampling_inputs(planned):
                errors.append(issue("sampling_inputs_missing", "An unchanged draw needs both submitted and planned controls."))
            elif previous != planned:
                errors.append(issue("sampling_inputs_changed", "Changed controls cannot be described as a sampling-only retry."))
        if unaffected_preserved is not True:
            errors.append(issue("retry_contract_preservation_missing", "Retry must preserve every unaffected contract."))

    if disposition == "rewrite_or_split" and evidence.get("boundary_change_requested") is True:
        if evidence.get("director_boundary_change_approved") is not True:
            errors.append(issue("unapproved_boundary_change", "A rewrite or split may not change generation-unit boundaries without director approval."))
    if disposition == "do_not_generate" and (not isinstance(exit_condition, str) or not exit_condition.strip()):
        errors.append(issue("do_not_generate_exit_missing", "Do-not-generate disposition must explain why the generation loop ends."))
    return errors


def validate_look_development(document: Any) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict):
        return [issue("look_development_invalid", "Look Development contract must be a mapping.")]
    family = document.get("render_family")
    if family not in LOOK_FAMILIES:
        errors.append(issue("render_family_invalid", "Look Development requires one supported render family.", value=family))
    questions = document.get("intake_questions", [])
    if not isinstance(questions, list) or len(questions) > 5:
        errors.append(issue("look_intake_question_batch_invalid", "Look Development may ask no more than five current high-impact questions."))
    if document.get("material_only") is not True:
        errors.append(issue("look_intake_not_material", "Look Development questions must be limited to downstream-changing decisions."))
    resolved = document.get("resolved_dimensions")
    if not isinstance(resolved, dict) or not resolved:
        errors.append(issue("look_dimensions_missing", "Look Development requires at least one approved or authorized visible dimension."))
        resolved = {}
    if family == "live_action_or_near_live_action" and not any(
        key in resolved for key in ("light", "color", "lens_geometry", "camera_support_texture", "motion_rendering", "surface_finish")
    ):
        errors.append(issue("live_action_look_missing", "Live-action look requires at least one executable cinematography dimension."))
    if family == "two_dimensional" and not any(
        key in resolved for key in ("line_behavior", "fill_and_shading", "motion_cadence", "deformation", "parallax", "edge_treatment")
    ):
        errors.append(issue("two_dimensional_look_missing", "Two-dimensional look requires at least one executable drawing or animation dimension."))
    vfx = document.get("vfx")
    if isinstance(vfx, dict) and vfx.get("active") is True:
        for key in ("source", "material_behavior", "path", "interaction", "light_response", "dissipation", "residual_result"):
            if not vfx.get(key):
                errors.append(issue("vfx_contract_incomplete", "Active VFX lacks one visible behavior field.", key=key))
    return errors


def validate_generation_strategy(document: Any) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict):
        return [issue("generation_strategy_invalid", "Generation Strategy contract must be a mapping.")]
    strategy = document.get("strategy")
    shot_count = document.get("committed_shot_count")
    prompt_scope = document.get("prompt_scope_shots")
    if document.get("storyboard_preflight") not in {"storyboard_first", "proceed_without_storyboard"}:
        errors.append(issue("storyboard_preflight_missing", "Video generation routing requires a current Storyboard Preflight decision."))
    if strategy not in GENERATION_STRATEGIES:
        errors.append(issue("generation_strategy_unknown", "Generation Strategy is missing or unsupported.", value=strategy))
    if not isinstance(shot_count, int) or shot_count < 1:
        errors.append(issue("committed_shot_count_invalid", "Generation Strategy requires a positive committed shot count."))
        shot_count = 0
    if not isinstance(prompt_scope, list) or not prompt_scope:
        errors.append(issue("prompt_shot_scope_missing", "Generation Strategy requires a non-empty prompt shot scope."))
        prompt_scope = []
    if shot_count == 1 and strategy != "single_shot_continuous":
        errors.append(issue("single_shot_strategy_mismatch", "One committed shot must use the continuous single-shot route unless a new boundary is approved."))
    if shot_count > 1 and strategy == "single_shot_continuous":
        errors.append(issue("multi_shot_strategy_mismatch", "A multi-shot spine cannot use the continuous single-shot route."))
    if strategy == "shot_by_shot":
        active = document.get("active_shot_id")
        if not active or prompt_scope != [active]:
            errors.append(issue("shot_by_shot_scope_leak", "Shot-by-shot generation must contain exactly the active shot."))
        if document.get("full_storyboard_runtime_status") not in {"planning_only", "withheld_from_runtime"}:
            errors.append(issue("shot_by_shot_storyboard_attached", "Shot-by-shot generation withholds the full Storyboard by default."))
        neighboring = document.get("neighboring_context")
        if isinstance(neighboring, dict) and neighboring.get("serialized_neighboring_action") is not False:
            errors.append(issue("neighboring_shot_action_leak", "Neighboring shots may inform continuity and edit purpose but their action must not enter the current shot prompt."))
    if strategy == "edited_sequence_single_generation":
        if len(prompt_scope) != shot_count:
            errors.append(issue("edited_sequence_scope_incomplete", "Edited-sequence generation must cover every committed shot in the approved unit."))
        if document.get("keyframe_priority") not in {"optional", "low"}:
            errors.append(issue("edited_sequence_keyframe_overweighted", "Keyframes must remain optional or low-priority for an edited sequence."))
        if document.get("one_take_assumed") is True:
            errors.append(issue("edited_sequence_one_take_conflation", "An edited sequence may contain multiple cuts and must not be treated as a one-take synonym."))
    allocation = document.get("reference_allocation")
    if isinstance(allocation, dict):
        carried = set(allocation.get("keyframe_carried_properties", []) or [])
        separate = set(allocation.get("separate_reference_properties", []) or [])
        duplicated = carried & separate
        if duplicated:
            errors.append(issue("reference_authority_duplicated", "Properties already carried by the active Keyframe must not be duplicated through separate runtime references.", values=sorted(duplicated)))
    edit_use = document.get("edit_use_relationship")
    if edit_use is not None and edit_use not in GENERATION_EDIT_USES:
        errors.append(issue("generation_edit_use_invalid", "Generated-material editorial use is unsupported.", value=edit_use))
    multi = document.get("multi_keyframe")
    if isinstance(multi, dict) and multi.get("selected") is True:
        if strategy != "single_shot_continuous" or multi.get("cuts_implied") is not False:
            errors.append(issue("multi_keyframe_strategy_invalid", "Ordered multi-keyframes may not encode edited cuts."))
        if multi.get("support_evidence") != "official_documented_workflow":
            errors.append(issue("multi_keyframe_support_unverified", "Multi-keyframe recommendation requires explicit official workflow support for the selected target."))
        if multi.get("complexity") == "high":
            errors.append(issue("multi_keyframe_overconstrained", "High-complexity continuous choreography must not be controlled by adding more Keyframes."))
        anchors = multi.get("ordered_anchors")
        if not isinstance(anchors, list) or len(anchors) < 2:
            errors.append(issue("multi_keyframe_anchor_count_invalid", "Selected multi-keyframe control requires at least two ordered major-state anchors."))
    return errors


def validate_keyframe_ir(document: Any) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict) or not isinstance(document.get("keyframe_ir"), dict):
        return [issue("keyframe_ir_root_missing", "Keyframe IR must contain a keyframe_ir mapping.")]
    ir = document["keyframe_ir"]
    registry, registry_errors = load_image_adapter_registry()
    errors.extend(registry_errors)
    adapter_id = ir.get("adapter_id")
    targets = registry.get("registered_targets", {})
    record = targets.get(adapter_id) if isinstance(targets, dict) else None
    if not isinstance(record, dict):
        errors.append(issue("keyframe_adapter_unregistered", "Keyframe IR requires one registered image adapter.", adapter_id=adapter_id))
    elif "keyframe" not in record.get("artifact_kinds", []):
        errors.append(issue("image_adapter_artifact_kind_unsupported", "Selected adapter cannot create a Keyframe.", adapter_id=adapter_id))
    elif adapter_id != registry.get("default_keyframe_target") and ir.get("target_selected_by_director") is not True:
        errors.append(issue("keyframe_default_adapter_mismatch", "A non-default Keyframe creator requires explicit director selection."))
    strategy = ir.get("generation_strategy")
    blocks = ir.get("blocks")
    active_shot = ir.get("active_shot_id")
    if strategy not in GENERATION_STRATEGIES:
        errors.append(issue("keyframe_strategy_invalid", "Keyframe IR requires one supported Generation Strategy."))
    if not isinstance(blocks, list) or not blocks:
        return errors + [issue("keyframe_blocks_missing", "Keyframe IR requires at least one block.")]
    for index, block in enumerate(blocks):
        if not isinstance(block, dict):
            errors.append(issue("keyframe_block_invalid", "Keyframe block must be a mapping.", index=index))
            continue
        if block.get("role") not in KEYFRAME_ROLES:
            errors.append(issue("keyframe_role_invalid", "Keyframe block requires one production role.", index=index))
        if not block.get("supported_shot") or not block.get("frozen_instant") or not block.get("downstream_job"):
            errors.append(issue("keyframe_contract_incomplete", "Keyframe block requires shot scope, frozen instant, and downstream job.", index=index))
        if strategy == "shot_by_shot" and block.get("supported_shot") != active_shot:
            errors.append(issue("keyframe_cross_shot_leak", "Shot-by-shot Keyframe block references another shot.", index=index))
        prompt = str(block.get("prompt", ""))
        if re.search(r"\b(?:then|continues|begins to|ends up)\b", prompt, re.IGNORECASE):
            errors.append(issue("keyframe_temporal_sequence", "Keyframe prompt must depict one frozen instant.", index=index))
        if any(token in prompt for token in ("--oref", "--ow", "--cref", "--cw")):
            errors.append(issue("midjourney_v82_legacy_reference_parameter", "V8.2 Keyframe prompts may not contain V7-only Omni or legacy Character Reference parameters.", index=index))
    return errors


def validate_clean_master_edit(document: Any) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if not isinstance(document, dict) or not isinstance(document.get("clean_master_edit"), dict):
        return [issue("clean_master_edit_root_missing", "Image edit trace must contain a clean_master_edit mapping.")]
    edit = document["clean_master_edit"]
    if edit.get("adapter_id") != "gpt_image_2_5_edit":
        errors.append(issue("image_edit_adapter_invalid", "GPT Image 2.5 is the sole registered image editor."))
    if edit.get("artifact_kind") not in IMAGE_ARTIFACT_KINDS:
        errors.append(issue("image_edit_artifact_kind_invalid", "Image edit trace requires Storyboard, Shot Plate, or Keyframe artifact kind."))
    original = edit.get("original_master_id")
    if not original or edit.get("base_input_id") != original:
        errors.append(issue("image_edit_not_from_original", "Every GPT Image 2.5 attempt must return to the immutable original master."))
    if edit.get("based_on_previous_candidate") is not False:
        errors.append(issue("image_edit_candidate_stacking", "An edited candidate may not become the next attempt's pixel input."))
    if edit.get("automatic_retry") is not False or edit.get("attempt_authorized_by_user") is not True:
        errors.append(issue("image_edit_attempt_unauthorized", "Each GPT Image 2.5 attempt requires one explicit user edit instruction and forbids automatic retry."))
    spec = edit.get("cumulative_edit_spec")
    if not isinstance(spec, list) or not spec:
        errors.append(issue("image_edit_spec_missing", "GPT Image 2.5 attempt requires a non-empty cumulative semantic edit specification."))
    previous = edit.get("previous_candidate_ids", [])
    if isinstance(previous, list) and edit.get("base_input_id") in previous:
        errors.append(issue("image_edit_previous_candidate_reused", "A previous candidate is being reused as the edit base."))
    if edit.get("master_reset") is True and edit.get("master_reset_explicit_by_user") is not True:
        errors.append(issue("image_edit_master_reset_unauthorized", "An image master reset requires explicit user instruction."))
    return errors


def validate_fixture(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    data = load_yaml(path)
    if not isinstance(data, dict):
        return [issue("fixture_invalid", "Fixture must be a mapping.")], {}
    kind = data.get("kind")
    if kind == "compile_trace":
        errors = validate_compile_trace(data)
    elif kind == "prompt_ir":
        errors = validate_prompt_ir_data(data.get("document"))
    elif kind == "state":
        errors = validate_state_data(data.get("document"), check_locators=False)
    elif kind == "generation_evidence":
        errors = validate_generation_evidence(data.get("document"))
    elif kind == "look_development":
        errors = validate_look_development(data.get("document"))
    elif kind == "generation_strategy":
        errors = validate_generation_strategy(data.get("document"))
    elif kind == "keyframe_ir":
        errors = validate_keyframe_ir(data.get("document"))
    elif kind == "clean_master_edit":
        errors = validate_clean_master_edit(data.get("document"))
    elif kind == "prompt":
        errors = validate_prompt_text(
            str(data.get("prompt", "")),
            int(data.get("character_limit", 10_000)),
            data.get("native_bindings"),
        )
    else:
        errors = [issue("fixture_kind_invalid", "Fixture kind is not supported.", kind=kind)]
    return errors, data


def validate_core(
    core: Path,
    skill: Path,
    profiles: list[Path],
    image_profiles: list[Path],
    manifest: Path,
    registry: Path = DEFAULT_REGISTRY,
    image_registry: Path = DEFAULT_IMAGE_REGISTRY,
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    try:
        core_meta, core_text = frontmatter(core)
        skill_meta, skill_text = frontmatter(skill)
        loaded_profiles = [frontmatter(profile) for profile in profiles]
        loaded_image_profiles = [frontmatter(profile) for profile in image_profiles]
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return [issue("frontmatter_invalid", str(exc))]

    manifest_data = load_yaml(manifest)
    candidate_version = manifest_data.get("candidate_version") if isinstance(manifest_data, dict) else None
    if not isinstance(candidate_version, str) or not candidate_version:
        errors.append(issue("candidate_version_missing", "Protected-anchor manifest must declare candidate_version."))
    elif core_meta.get("version") != candidate_version:
        errors.append(issue("release_version_mismatch", "Framewright Core version must match the protected-anchor manifest candidate version.", expected=candidate_version, actual=core_meta.get("version")))
    if skill_meta.get("name") != "framewright" or not skill_meta.get("description"):
        errors.append(issue("skill_frontmatter_invalid", "Skill frontmatter name or description is invalid."))
    for profile, (profile_meta, _) in zip(profiles, loaded_profiles):
        if not profile_meta.get("profile_version") or profile_meta.get("profile_role") != "subordinate_video_prompt_adapter":
            errors.append(issue("profile_frontmatter_invalid", "Runtime profile version or role is missing.", profile=str(profile)))
        if profile_meta.get("overflow_language_strategy") != "lossless_zh_payload":
            errors.append(issue("profile_overflow_language_strategy_missing", "Runtime profile must declare lossless Chinese payload re-serialization.", profile=str(profile)))
    allowed_image_roles = IMAGE_ADAPTER_ROLES
    for profile, (profile_meta, _) in zip(image_profiles, loaded_image_profiles):
        if not profile_meta.get("profile_version") or profile_meta.get("profile_role") not in allowed_image_roles:
            errors.append(issue("image_profile_frontmatter_invalid", "Image profile version or role is missing.", profile=str(profile)))
        if profile_meta.get("adapter_id") in {"gpt_image_2_5", "gpt_image_2_5_edit"}:
            if profile_meta.get("default_model_id") != "gpt-image-2.5-sunburst" or profile_meta.get("speed_model_id") != "gpt-image-2.5-flare":
                errors.append(issue("gpt_image25_model_ids_invalid", "GPT Image 2.5 profiles must register Sunburst as the selectable fidelity default and Flare as the selectable speed option.", profile=str(profile)))

    documents = [("core", core_text), ("skill", skill_text)] + [
        (f"profile:{profile.name}", profile_text)
        for profile, (_, profile_text) in zip(profiles, loaded_profiles)
    ] + [
        (f"image-profile:{profile.name}", profile_text)
        for profile, (_, profile_text) in zip(image_profiles, loaded_image_profiles)
    ]
    for chapter in ("image-stages.md", "review.md"):
        path = core.parent / chapter
        if not path.is_file() or f"]({chapter})" not in core_text:
            errors.append(issue("core_chapter_missing", "Missing linked Core chapter.", chapter=chapter))
        else:
            documents.append((chapter, path.read_text(encoding="utf-8")))
    for name, text in documents:
        if len(re.findall(r"^```", text, re.MULTILINE)) % 2:
            errors.append(issue("markdown_fence_unbalanced", "Markdown fences are unbalanced.", file=name))

    anchors = manifest_data.get("protected_anchors", []) if isinstance(manifest_data, dict) else []
    for anchor in anchors:
        if not any(str(anchor) in text for _, text in documents):
            errors.append(issue("protected_anchor_missing", "A protected semantic anchor is missing.", anchor=anchor))
    registry_data, registry_errors = load_adapter_registry(registry)
    errors.extend(registry_errors)
    registered_profiles = {
        str(record.get("profile"))
        for record in registry_data.get("registered_targets", {}).values()
        if isinstance(record, dict) and record.get("profile")
    }
    supplied_profiles = {profile.name for profile in profiles}
    if supplied_profiles != registered_profiles:
        errors.append(
            issue(
                "registered_profile_set_mismatch",
                "Core validation must load exactly the adapter profiles declared by the registry.",
                registered=sorted(registered_profiles),
                supplied=sorted(supplied_profiles),
            )
        )
    image_registry_data, image_registry_errors = load_image_adapter_registry(image_registry)
    errors.extend(image_registry_errors)
    registered_image_profiles = {
        str(record.get("profile"))
        for record in image_registry_data.get("registered_targets", {}).values()
        if isinstance(record, dict) and record.get("profile")
    }
    supplied_image_profiles = {profile.name for profile in image_profiles}
    if supplied_image_profiles != registered_image_profiles:
        errors.append(
            issue(
                "registered_image_profile_set_mismatch",
                "Core validation must load exactly the image adapter profiles declared by the image registry.",
                registered=sorted(registered_image_profiles),
                supplied=sorted(supplied_image_profiles),
            )
        )
    image_records_by_profile = {
        str(record.get("profile")): record
        for record in image_registry_data.get("registered_targets", {}).values()
        if isinstance(record, dict) and record.get("profile")
    }
    for profile, (profile_meta, _) in zip(image_profiles, loaded_image_profiles):
        record = image_records_by_profile.get(profile.name)
        if not isinstance(record, dict):
            continue
        if (
            profile_meta.get("adapter_id") != record.get("adapter_id")
            or profile_meta.get("profile_role") != record.get("profile_role")
            or profile_meta.get("route") != record.get("route")
            or set(profile_meta.get("artifact_kinds", []) or []) != set(record.get("artifact_kinds", []) or [])
        ):
            errors.append(
                issue(
                    "image_profile_registry_contract_mismatch",
                    "Image profile frontmatter must match its registered adapter ID, role, route, and artifact kinds.",
                    profile=profile.name,
                )
            )
    return errors


def replay_local_edit(plan_path: Path) -> tuple[bytes | None, list[dict[str, Any]]]:
    """Replay the allowed literal substitutions on the pinned approved prompt."""
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_mapping)
    except (OSError, ValueError, RecursionError):
        return None, [issue("local_edit_plan_invalid", "Cannot read the local-edit plan as UTF-8 JSON.")]
    if not isinstance(plan, dict) or set(plan) != {"approved_prompt", "approved_sha256", "edits"}:
        return None, [issue("local_edit_plan_invalid", "Expected approved_prompt, approved_sha256, and edits.")]
    locator, digest, edits = plan["approved_prompt"], plan["approved_sha256"], plan["edits"]
    if not isinstance(locator, str) or not locator or not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
        return None, [issue("local_edit_plan_invalid", "Supply the approved prompt path and its lowercase SHA-256 digest.")]
    if not isinstance(edits, list) or not edits:
        return None, [issue("local_edit_plan_invalid", "Supply at least one local edit.")]
    try:
        baseline_bytes = (plan_path.parent / locator).read_bytes()
        baseline = baseline_bytes.decode("utf-8")
    except (OSError, ValueError):
        return None, [issue("local_edit_baseline_invalid", "Cannot read the approved UTF-8 prompt.")]
    if hashlib.sha256(baseline_bytes).hexdigest() != digest:
        return None, [issue("local_edit_baseline_mismatch", "The approved prompt bytes do not match the pinned SHA-256.")]

    parts: list[str] = []
    last_start = -1
    cursor = 0
    for index, edit in enumerate(edits, 1):
        if not isinstance(edit, dict) or set(edit) != {"start", "before", "after"}:
            return None, [issue("local_edit_plan_invalid", f"Edit {index} needs start, before, and after.")]
        start, before, after = edit["start"], edit["before"], edit["after"]
        if type(start) is not int or not isinstance(before, str) or not isinstance(after, str):
            return None, [issue("local_edit_plan_invalid", f"Edit {index} needs an integer start and literal strings.")]
        if start < cursor or start == last_start or start > len(baseline) or not baseline.startswith(before, start):
            return None, [issue("local_edit_scope_invalid", f"Edit {index} overlaps, is out of order, or does not match the approved location.")]
        if before == after:
            return None, [issue("local_edit_scope_invalid", f"Edit {index} makes no change.")]
        parts.extend((baseline[cursor:start], after))
        last_start = start
        cursor = start + len(before)
    parts.append(baseline[cursor:])
    try:
        expected = "".join(parts).encode("utf-8")
    except UnicodeEncodeError:
        return None, [issue("local_edit_plan_invalid", "Replacement text must be valid UTF-8.")]
    if expected == baseline_bytes:
        return None, [issue("local_edit_scope_invalid", "The edit plan makes no net change.")]
    return expected, []


def validate_local_edit(candidate: bytes, plan_path: Path) -> list[dict[str, Any]]:
    expected, errors = replay_local_edit(plan_path)
    if expected is None:
        return errors
    if candidate != expected:
        offset = next((i for i, (a, b) in enumerate(zip(candidate, expected)) if a != b), min(len(candidate), len(expected)))
        return [issue("local_edit_text_mismatch", f"The candidate differs from the approved prompt plus the declared edits at byte {offset}.")]
    return []


def read_prompt_for_validation(path: Path, local_edit: Path | None) -> tuple[str | None, list[dict[str, Any]]]:
    if local_edit is None:
        return path.read_text(encoding="utf-8"), []
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
    except (OSError, ValueError):
        return None, [issue("local_edit_candidate_invalid", "Cannot read the candidate UTF-8 prompt.")]
    # Existing semantic checks consume universal newlines; compare the same read as raw bytes.
    return text.replace("\r\n", "\n").replace("\r", "\n"), validate_local_edit(raw, local_edit)


def unique_json_mapping(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def validate_camera_baseline(trace: dict[str, Any], plan_path: Path) -> list[dict[str, Any]]:
    """Protect explicitly retained clauses on a broader recompile, independently of new evidence."""
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_mapping)
        if not isinstance(plan, dict) or not isinstance(plan.get("approved_prompt"), str):
            raise ValueError
        raw = (plan_path.parent / plan["approved_prompt"]).read_bytes()
        baseline = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except (OSError, ValueError, RecursionError):
        return [issue("camera_baseline_invalid", "Supply a readable retention plan and approved UTF-8 prompt.")]
    if plan.get("approved_sha256") != hashlib.sha256(raw).hexdigest():
        return [issue("camera_baseline_stale", "The approved camera source no longer matches its digest.")]
    clauses = plan.get("clauses")
    blocks = trace.get("prompt_shots")
    if not isinstance(clauses, dict) or not clauses or not isinstance(blocks, dict):
        return [issue("camera_baseline_invalid", "Supply retained clauses keyed by current shot ID and a shot trace.")]
    errors = []
    for shot, clause in clauses.items():
        block = blocks.get(shot)
        if not shot.strip() or not isinstance(clause, str) or not clause.strip() or baseline.count(clause) != 1:
            errors.append(issue("camera_baseline_clause", "Select a unique approved camera passage.", shot_id=shot))
        elif not isinstance(block, str) or block.count(clause) != 1:
            errors.append(issue("camera_baseline_lost", "Retained passage missing or duplicated in the intended shot.", shot_id=shot))
    return errors


def validate_libtv_handoff(text: str, target: str, packet_path: Path,
                           image_slots: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Compare an independently approved Seedance binding map to a supplied canvas packet."""
    if target not in {"seedance_2_0", "seedance_2_5"}:
        return [issue("libtv_target", "This check supports Seedance native mentions only.")]

    try:
        packet = json.loads(packet_path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_mapping)
    except (OSError, ValueError, RecursionError):
        return [issue("libtv_packet", "Provide readable UTF-8 JSON without duplicate keys.")]
    if not isinstance(packet, dict) or packet.get("target_model") != target:
        return [issue("libtv_target", "Handoff must match the selected target.")]
    if packet.get("clean_sha256") != hashlib.sha256(text.encode("utf-8")).hexdigest():
        return [issue("libtv_stale", "The approved clean prompt changed. Reconcile the handoff.")]
    bindings, connected = packet.get("bindings"), packet.get("connected")
    mentions = {m.group(): m[1].lower() for m in NATIVE_MENTION_RE.finditer(text)}
    if not mentions or not isinstance(bindings, dict) or set(bindings) != set(mentions):
        return [issue("libtv_mentions", "Bind every native mention and no unused slots.")]
    expected = {}
    for mention, kind in mentions.items():
        item = bindings[mention]
        if not isinstance(item, dict) or not isinstance(item.get("role"), str) or not item["role"].strip():
            return [issue("libtv_role", "Every slot needs its approved material role.", mention=mention)]
        node = item.get("node_id")
        if not isinstance(node, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", node) or node in expected:
            return [issue("libtv_node", "Provide distinct canvas node IDs for distinct slots.", mention=mention)]
        expected[node] = kind
    if connected != expected:
        return [issue("libtv_connections", "Connected input IDs and media types must match the approved slots.")]
    rendered = NATIVE_MENTION_RE.sub(lambda m: "{{Node " + bindings[m.group()]["node_id"] + "}}", text)
    if packet.get("promptText") != rendered:
        return [issue("libtv_transport", "Only the approved mention-to-node substitutions are allowed.")]
    if image_slots is not None:
        image_slots.update({k: v for k, v in bindings.items() if mentions[k] == "image"})
    return []


def validate_video_prompt_path(
    path: Path,
    target_model: str,
    serialization_owner: str,
    adapter_id: str | None,
    profile_contract: str | None,
    compiler_sources: list[str] | None,
    registry: Path = DEFAULT_REGISTRY,
    character_limit: int | None = None,
    trace_path: Path | None = None,
    source_review: bool = False,
    recorded_dialogue: bool = False,
    local_edit: Path | None = None,
    camera_review: list[str] | None = None,
    libtv_handoff: Path | None = None,
    camera_baseline: Path | None = None,
    slate_plan: Path | None = None,
    handoff: dict[str, Any] | None = None,
    direction: Path | None = None,
    draft_directory: Path | None = None,
) -> list[dict[str, Any]]:
    registry_data, registry_errors = load_adapter_registry(registry)
    errors = list(registry_errors)
    if errors:
        return errors
    targets = registry_data.get("registered_targets", {})
    record = targets.get(target_model) if isinstance(targets, dict) else None
    sources = compiler_sources
    if sources is None:
        sources = list(registry_data.get("compiler_instruction_sources", []) or [])
        if isinstance(record, dict) and isinstance(record.get("profile"), str):
            sources.append(registered_profile_source(record["profile"]))
    data: dict[str, Any] = {
        "artifact_stage": "video_prompt",
        "target_model": target_model,
        "serialization_owner": serialization_owner,
        "adapter_id": adapter_id,
        "adapter_profile_contract": profile_contract,
        "compiler_instruction_sources": sources,
    }
    text, local_errors = read_prompt_for_validation(path, local_edit)
    errors.extend(local_errors)
    if text is None:
        return errors
    if character_limit is None:
        token_budget = isinstance(record, dict) and record.get("prompt_budget_unit") == "tokens"
        character_limit = max(len(text), 1) if token_budget else 10_000
    if adapter_id == "happywan":
        character_limit = min(character_limit, 25_000)
        if trace_path is None:
            errors.append(issue("happywan_contract_missing", "HappyWan requires a current --trace."))
    errors.extend(validate_prompt_text(text, character_limit))
    errors.extend(validate_serialization_ownership(data, text, registry))
    image_slots = {} if libtv_handoff is not None and slate_plan is not None else None
    if libtv_handoff is not None:
        errors.extend(validate_libtv_handoff(text, target_model, libtv_handoff, image_slots))
    if camera_baseline is not None:
        source_review = True
    if slate_plan is not None and trace_path is None:
        errors.append(issue("slate_trace_missing", "A coordinated comparison requires a compiler trace."))
    if (source_review or camera_review) and trace_path is None:
        errors.append(issue("source_review_missing", "--source-review requires a current-scope --trace."))
    if recorded_dialogue and trace_path is None:
        errors.append(issue("recorded_dialogue_missing", "--recorded-dialogue requires a current-scope --trace."))
    if adapter_id == "kling_4_5_preview" and trace_path is None:
        errors.append(issue("kling45_contract_missing", "Preview requires --trace with kling45_preview qualification."))
    if adapter_id == "kling_4_0" and trace_path is None:
        errors.append(issue("kling_contract_missing", "Kling validation requires --trace with current kling40 qualification."))
    trace = None
    if trace_path is not None:
        try:
            if slate_plan is None:
                trace = load_yaml(trace_path)
            else:
                plan = json.loads(slate_plan.read_text(encoding="utf-8"), object_pairs_hook=unique_json_mapping)
                trace = json.loads(trace_path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_mapping)
                if not isinstance(plan, dict) or not isinstance(trace, dict):
                    raise ValueError("Invalid handoff documents")
                source_review = source_review or bool(plan.get("camera") or plan.get("constraints"))
        except (OSError, ValueError, yaml.YAMLError):
            if slate_plan is not None:
                return errors + [issue("slate_input_invalid", "Supply independent plan and trace JSON without duplicate keys.")]
            return errors + [issue("video_trace_invalid", "Supply a readable current-scope trace.")]
        trace_version = trace.get("core_version") if isinstance(trace, dict) else None
        current_core_path = Path(__file__).resolve().parent.parent / "references" / "framewright.md"
        current_core_version = frontmatter(current_core_path)[0].get("version")
        version_match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", trace_version) if isinstance(trace_version, str) else None
        if version_match is None or tuple(map(int, version_match.groups())) < (4, 2, 0) or trace_version != current_core_version or trace.get("prompt") != text:
            errors.append(issue("video_trace_mismatch", "A v4.2+ compile trace must carry the exact final prompt text and a v4.2+ Core version."))
        else:
            # Minimal traces inherit this invocation. Never accept two independently
            # valid but different routes, including during a local edit.
            conflicts = [key for key in data if key in trace and key != "compiler_instruction_sources"
                         and trace[key] != data[key]]
            if conflicts:
                errors.append(issue("video_trace_route_mismatch", "Trace and video command disagree.", fields=conflicts))
            owner_mismatch = any(trace.get(key) != data.get(key)
                                 for key in ("target_model", "serialization_owner", "adapter_id"))
            if adapter_id == "happywan" and owner_mismatch:
                errors.append(issue("happywan_trace_owner_mismatch", "HappyWan trace ownership must match the selected target."))
            if adapter_id == "kling_4_5_preview" and owner_mismatch:
                errors.append(issue("kling45_trace_owner_mismatch", "Preview trace ownership must match the selected target."))
            if adapter_id == "kling_4_0" and owner_mismatch:
                errors.append(issue("kling_trace_owner_mismatch", "Kling trace ownership must match the command's selected target."))
            if recorded_dialogue and "recorded_dialogue" not in trace:
                errors.append(issue("recorded_dialogue_missing", "The current trace must declare the approved recorded dialogue contract."))
            if "recorded_dialogue" in trace and owner_mismatch:
                errors.append(issue("recorded_dialogue_trace_owner_mismatch", "Recorded dialogue trace ownership must match the command's selected target."))
            if source_review:
                trace = {**trace, "source_review_required": True}
            errors.extend(validate_compile_trace({**data, **trace}, camera_review))
            if camera_baseline is not None:
                errors.extend(validate_camera_baseline(trace, camera_baseline))
            if slate_plan is not None and not errors:
                from slate_handoff import compare
                try:
                    result = compare(plan, trace, target_model, image_slots)
                    if handoff is not None:
                        handoff.update(result)
                except (ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
                    errors.append(issue("slate_mismatch", str(exc)))
    from direction import check as check_direction
    from direction_intake import verified
    try:
        directory = draft_directory or path.parent
        if direction is not None and direction.resolve() != (directory/"direction.json").resolve():
            raise ValueError("Use the current draft's direction.json")
        scope = None
        if slate_plan is not None and trace_path is not None and not errors:
            scope = plan["approved"]["payload"]["scope"]
        receipt, receipt_hash = verified(directory, scope)
        blocks = trace.get("prompt_shots") if isinstance(trace,dict) else None
        from gu_plan import compare as compare_gu
        booked=plan["approved"]["payload"]["seconds"] if scope is not None else None
        compare_gu(receipt,target_model,blocks,booked)
        for shot, reason in check_direction(text, receipt["rules"], blocks):
            errors.append(issue("direction_" + reason, "Check final wording in " + shot, shot_id=shot))
        if handoff is not None and not errors:
            handoff.update(direction_sha256=receipt_hash, direction_scope=receipt["scope"])
    except (OSError, ValueError, TypeError, KeyError, RecursionError, AttributeError, IndexError, ArithmeticError) as exc:
        errors.append(issue("invalid_direction", str(exc)))
    return errors


def validate_keyframe_prompt_path(
    path: Path,
    adapter_id: str,
    artifact_kind: str,
    registry: Path = DEFAULT_IMAGE_REGISTRY,
    local_edit: Path | None = None,
) -> list[dict[str, Any]]:
    registry_data, registry_errors = load_image_adapter_registry(registry)
    errors = list(registry_errors)
    if errors:
        return errors
    targets = registry_data.get("registered_targets", {})
    record = targets.get(adapter_id) if isinstance(targets, dict) else None
    if not isinstance(record, dict) or record.get("adapter_id") != adapter_id:
        errors.append(issue("image_adapter_unregistered", "Image prompt requires one registered image adapter.", adapter_id=adapter_id))
        return errors
    if artifact_kind not in IMAGE_ARTIFACT_KINDS:
        errors.append(issue("image_artifact_kind_invalid", "Image prompt requires one supported artifact kind.", artifact_kind=artifact_kind))
    elif artifact_kind not in record.get("artifact_kinds", []):
        errors.append(issue("image_adapter_artifact_kind_unsupported", "Selected image adapter does not support this artifact kind.", adapter_id=adapter_id, artifact_kind=artifact_kind))

    text, local_errors = read_prompt_for_validation(path, local_edit)
    errors.extend(local_errors)
    if text is None:
        return errors
    if not text.strip():
        errors.append(issue("image_prompt_empty", "Image prompt may not be empty."))
        return errors
    if record.get("route") == "edit":
        errors.append(issue("image_edit_prompt_requires_trace", "Image edit prompts require the clean-master edit validator rather than base-create prompt validation."))
    if adapter_id == "midjourney_v8_2":
        versions = re.findall(r"(?:^|\s)--v\s+([^\s]+)", text)
        if versions != ["8.2"] or re.search(r"(?:^|\s)--version(?:\s|$)", text):
            errors.append(issue("midjourney_v82_version_invalid", "Midjourney V8.2 prompts require exactly one --v 8.2 parameter."))
        if re.search(r"(?:^|\s)--(?:oref|ow|cref|cw|edit)(?:\s|$)", text, re.IGNORECASE):
            errors.append(issue("midjourney_v82_forbidden_parameter", "Midjourney V8.2 base-create prompts may not use V7-only references or the Edit Model route."))
    if adapter_id == "gpt_image_2_5" and re.search(r"(?:^|\s)--(?:v|version|ar|edit|oref|ow|cref|cw|sref|sw|iw)(?:\s|$)", text, re.IGNORECASE):
        errors.append(issue("gpt_image25_foreign_parameter", "GPT Image 2.5 prompts may not contain Midjourney parameters."))
    if artifact_kind in {"shot_plate", "keyframe"} and re.search(r"\b(?:then|continues|begins to|ends up)\b", text, re.IGNORECASE):
        errors.append(issue("image_temporal_sequence", "Shot Plate and Keyframe prompts must depict one frozen instant."))
    return errors


def emit(path: str, errors: list[dict[str, Any]], json_output: bool = False) -> int:
    status = "PASS" if not errors else "FAIL"
    if json_output:
        print(json.dumps({"path": path, "status": status, "errors": errors}, ensure_ascii=False, indent=2))
    else:
        print(f"{status}: {path}")
        for item in errors:
            print(f"  {item['code']}: {item['message']}")
    return 0 if not errors else 1


def run_regression(fixtures: Path, json_output: bool = False) -> int:
    results: list[dict[str, Any]] = []
    suite_errors = 0
    for path in sorted(fixtures.glob("*.yaml")):
        errors, data = validate_fixture(path)
        expected = data.get("expected", "pass")
        expected_codes = set(data.get("expected_errors", []) or [])
        actual_codes = {item["code"] for item in errors}
        passed = (expected == "pass" and not errors) or (
            expected == "fail" and bool(errors) and expected_codes.issubset(actual_codes)
        )
        if not passed:
            suite_errors += 1
        results.append(
            {
                "fixture": path.name,
                "expected": expected,
                "status": "PASS" if passed else "FAIL",
                "observed_errors": sorted(actual_codes),
            }
        )
    if not results:
        print(f"FAIL: no fixtures found in {fixtures}")
        return 1
    if json_output:
        print(json.dumps({"status": "PASS" if suite_errors == 0 else "FAIL", "results": results}, ensure_ascii=False, indent=2))
    else:
        for result in results:
            print(f"{result['status']}: {result['fixture']} (expected {result['expected']})")
        print(f"SUMMARY: {len(results) - suite_errors}/{len(results)} fixtures matched expectations")
    return 0 if suite_errors == 0 else 1


def validate_prompt_command(args: argparse.Namespace, path: Path) -> list[dict[str, Any]]:
    if args.command == "prompt":
        text, errors = read_prompt_for_validation(path, args.local_edit)
        if text is not None:
            errors.extend(validate_prompt_text(text, args.character_limit))
        return errors
    if args.command == "video-prompt":
        return validate_video_prompt_path(
            path, args.target_model, args.serialization_owner, args.adapter_id,
            args.profile_contract, args.compiler_source, args.registry, args.character_limit,
            args.trace, args.source_review, args.recorded_dialogue, args.local_edit,
            args.camera_review, args.libtv_handoff, args.camera_baseline,
            args.slate_plan, getattr(args, "handoff", None), args.direction, args.path.parent,
        )
    return validate_keyframe_prompt_path(
        path, args.adapter_id, args.artifact_kind, args.image_registry, args.local_edit,
    )


def build_local_edit(args: argparse.Namespace) -> list[dict[str, Any]]:
    content, errors = replay_local_edit(args.build_local_edit)
    if content is None:
        return errors
    try:
        with tempfile.TemporaryDirectory(prefix=".framewright-edit-", dir=args.path.parent) as folder:
            staged = Path(folder) / "prompt.txt"
            staged.write_bytes(content)
            errors = validate_prompt_command(args, staged)
            if errors:
                return errors
            # Publish the validated inode atomically, including when two builders race.
            os.link(staged, args.path)
    except FileExistsError:
        return [issue("local_edit_output_exists", "Choose a new output path for the revision.")]
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return [issue("local_edit_build_failed", f"Could not build and validate the revision: {exc}")]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    prompt_parser = subparsers.add_parser("prompt")
    prompt_parser.add_argument("path", type=Path)
    prompt_parser.add_argument("--character-limit", type=int, default=10_000)

    video_prompt_parser = subparsers.add_parser("video-prompt")
    video_prompt_parser.add_argument("path", type=Path)
    video_prompt_parser.add_argument("--target-model", required=True)
    video_prompt_parser.add_argument("--serialization-owner", required=True)
    video_prompt_parser.add_argument("--adapter-id")
    video_prompt_parser.add_argument("--profile-contract")
    video_prompt_parser.add_argument("--compiler-source", action="append")
    video_prompt_parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    video_prompt_parser.add_argument("--character-limit", type=int, help="Optional operator character budget; does not substitute for a model token limit.")
    video_prompt_parser.add_argument("--direction", type=Path, help="Optional explicit path to the required adjacent direction.json.")
    video_prompt_parser.add_argument("--trace", type=Path, help="Optional current-scope compile trace for final-text performance and vocal checks.")
    video_prompt_parser.add_argument("--source-review", action="store_true", help="Require source-bound, shot-local semantic evidence in --trace.")
    video_prompt_parser.add_argument("--camera-review", action="append", metavar="SHOT_ID=move|hold", help="Require a declared shot-local camera treatment in --trace. Repeat per essential shot.")
    video_prompt_parser.add_argument("--slate-plan", type=Path, help="Compare an independent approved take with --trace JSON. Offline only.")
    video_prompt_parser.add_argument("--camera-baseline", type=Path, help="Check specific retained camera clauses against the approved source and current shot trace.")
    video_prompt_parser.add_argument("--libtv-handoff", type=Path, help="Check a separate Seedance canvas JSON packet against the clean prompt.")
    video_prompt_parser.add_argument("--recorded-dialogue", action="store_true", help="Require the recorded dialogue contract and shot-local audio cues in --trace.")

    keyframe_prompt_parser = subparsers.add_parser("keyframe-prompt")
    keyframe_prompt_parser.add_argument("path", type=Path)
    keyframe_prompt_parser.add_argument("--adapter-id", default="midjourney_v8_2")
    keyframe_prompt_parser.add_argument("--artifact-kind", choices=sorted(IMAGE_ARTIFACT_KINDS), default="keyframe")
    keyframe_prompt_parser.add_argument("--image-registry", type=Path, default=DEFAULT_IMAGE_REGISTRY)
    for command in (prompt_parser, video_prompt_parser, keyframe_prompt_parser):
        edits = command.add_mutually_exclusive_group()
        edits.add_argument("--local-edit", metavar="PLAN.json", type=Path,
                           help="Require exact bytes from the approved prompt plus the declared local edits.")
        edits.add_argument("--build-local-edit", metavar="PLAN.json", type=Path,
                           help="Build and validate the revision from the plan; path must be a new output.")

    evidence_parser = subparsers.add_parser("generation-evidence", help="Check an assistant-facing take decision without generating.")
    evidence_parser.add_argument("path", type=Path)

    state_parser = subparsers.add_parser("state")
    state_parser.add_argument("path", type=Path)
    state_parser.add_argument("--check-locators", action="store_true")

    fixture_parser = subparsers.add_parser("fixture")
    fixture_parser.add_argument("path", type=Path)

    regression_parser = subparsers.add_parser("regression")
    regression_parser.add_argument("directory", type=Path)

    core_parser = subparsers.add_parser("core")
    core_parser.add_argument("--core", type=Path, required=True)
    core_parser.add_argument("--skill", type=Path, required=True)
    core_parser.add_argument("--profile", type=Path, required=True, action="append")
    core_parser.add_argument("--image-profile", type=Path, required=True, action="append")
    core_parser.add_argument("--manifest", type=Path, required=True)
    core_parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    core_parser.add_argument("--image-registry", type=Path, default=DEFAULT_IMAGE_REGISTRY)

    args = parser.parse_args()
    if args.command == "video-prompt" and args.slate_plan is not None:
        args.handoff = {}
        try:
            if args.build_local_edit is not None:
                raise ValueError("Build the local edit separately before comparing the saved candidate.")
            errors = validate_prompt_command(args, args.path)
        except (OSError, ValueError, TypeError, AttributeError, KeyError, IndexError, RecursionError) as exc:
            errors = [issue("slate_invalid", str(exc))]
        if not errors and "compiled" not in args.handoff:
            errors = [issue("slate_missing", "Missing compiler evidence.")]
        print(json.dumps({"status": "HOLD" if errors else "COMPILE_MATCH", "can_submit": False,
                          "errors": errors, **({} if errors else args.handoff)}, ensure_ascii=False))
        return int(bool(errors))
    if args.command in {"prompt", "video-prompt", "keyframe-prompt"}:
        if args.build_local_edit is not None:
            errors = build_local_edit(args)
        else:
            errors = validate_prompt_command(args, args.path)
        return emit(str(args.path), errors, args.json)
    if args.command == "generation-evidence":
        try:
            document = json.loads(args.path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_mapping)
        except (OSError, ValueError, RecursionError):
            return emit(str(args.path), [issue("generation_evidence_invalid", "Expected a UTF-8 JSON evidence record.")], args.json)
        return emit(str(args.path), validate_generation_evidence(document), args.json)
    if args.command == "state":
        return emit(str(args.path), validate_state_data(load_yaml(args.path), args.path, args.check_locators), args.json)
    if args.command == "fixture":
        errors, _ = validate_fixture(args.path)
        return emit(str(args.path), errors, args.json)
    if args.command == "regression":
        return run_regression(args.directory, args.json)
    if args.command == "core":
        return emit(
            str(args.core),
            validate_core(
                args.core,
                args.skill,
                args.profile,
                args.image_profile,
                args.manifest,
                args.registry,
                args.image_registry,
            ),
            args.json,
        )
    return 2


if __name__ == "__main__":
    sys.exit(main())
