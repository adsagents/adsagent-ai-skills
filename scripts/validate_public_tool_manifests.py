#!/usr/bin/env python3
"""Validate public skill references against the reference contract and service manifests."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from public_manifest_entries import (
        ManifestValidationError,
        _entries as _entries,
        _entry_from_dict as _entry_from_dict,
        _index_entries as _index_entries,
        _manifest_entries,
        _merge_entry_indexes,
        _normalize_tool_name as _normalize_tool_name,
        _string_set,
    )
    from skill_contract import SkillContractError, read_skill_bundle
    from tool_identifiers import INLINE_CODE_IDENTIFIER_RE, NON_TOOL_IDENTIFIERS, TOOL_PREFIXES
except ModuleNotFoundError:  # Imported as scripts.validate_public_tool_manifests.
    from scripts.public_manifest_entries import (
        ManifestValidationError,
        _entries as _entries,
        _entry_from_dict as _entry_from_dict,
        _index_entries as _index_entries,
        _manifest_entries,
        _merge_entry_indexes,
        _normalize_tool_name as _normalize_tool_name,
        _string_set,
    )
    from scripts.skill_contract import SkillContractError, read_skill_bundle
    from scripts.tool_identifiers import (
        INLINE_CODE_IDENTIFIER_RE, NON_TOOL_IDENTIFIERS, TOOL_PREFIXES,
    )


ROOT = Path(__file__).resolve().parents[1]
CHANNELS = ("meta", "google", "tiktok")
DEPRECATED_TOOLS_PATH = ROOT / "contracts" / "deprecated-tools.json"
MAX_MANIFEST_BYTES = 2_000_000
MAX_MANIFEST_DEPTH = 32

CHANNEL_SKILL_MAP = {
    "meta-copy": "meta",
    "meta-insights": "meta",
    "google-ads-insights": "google",
    "google-ads-create": "google",
    "google-ads-manage": "google",
    "tiktok-insights": "tiktok",
}


def _assert_registered_names_use_known_prefixes(names: set[str]) -> None:
    unknown = sorted(
        name for name in names if not name.startswith(TOOL_PREFIXES)
    )
    if unknown:
        raise ManifestValidationError(
            "registered tools use unknown prefix families: "
            + ", ".join(unknown)
        )


def _load_json(path: Path) -> Any:
    if not path.is_file():
        raise ManifestValidationError(f"manifest does not exist: {path}")
    if path.stat().st_size > MAX_MANIFEST_BYTES:
        raise ManifestValidationError(f"manifest exceeds size limit: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ManifestValidationError(f"invalid manifest {path}: {exc}") from exc


def _load_reference_contract(root: Path) -> dict[str, Any]:
    payload = _load_json(root / "contracts/public-tool-references.json")
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise ManifestValidationError("unsupported tool reference contract")
    channels = payload.get("channels")
    if not isinstance(channels, dict):
        raise ManifestValidationError("tool reference contract has no channels")
    if set(channels) != set(CHANNELS):
        raise ManifestValidationError(
            "tool reference contract must define exactly meta, google, tiktok"
        )
    return channels


def documented_tool_names(
    text: str,
    *,
    prefixes: tuple[str, ...] | None = None,
) -> set[str]:
    """Extract callable-looking public tool names from inline code."""
    active_prefixes = prefixes or TOOL_PREFIXES
    return {
        name
        for name in INLINE_CODE_IDENTIFIER_RE.findall(text)
        if name.startswith(active_prefixes)
        and name not in NON_TOOL_IDENTIFIERS
        and not name.endswith("_tool")
    }


def _collect_documentation_sources(root: Path) -> list[tuple[str, str]]:
    sources: list[tuple[str, str]] = []
    skills_root = root / "skills"
    if skills_root.is_dir():
        for skill_dir in sorted(skills_root.iterdir()):
            if not skill_dir.is_dir():
                continue
            try:
                text, _ = read_skill_bundle(root, skill_dir.name)
            except SkillContractError as exc:
                raise ManifestValidationError(str(exc)) from exc
            sources.append((skill_dir.name, text))
    for relative in ("README.md",):
        path = root / relative
        if path.is_file():
            sources.append((relative, path.read_text(encoding="utf-8")))
    docs_root = root / "docs"
    if docs_root.is_dir():
        for path in sorted(docs_root.glob("*.md")):
            sources.append(
                (str(path.relative_to(root)), path.read_text(encoding="utf-8"))
            )
    return sources


def validate_documented_tool_names(
    text: str,
    registered_names: set[str],
    *,
    prefixes: tuple[str, ...] | None = None,
) -> None:
    unregistered = sorted(
        documented_tool_names(text, prefixes=prefixes) - registered_names
    )
    if unregistered:
        raise ManifestValidationError(
            "skill references unregistered tools: "
            + ", ".join(unregistered)
        )


def validate_reference_contract(root: Path = ROOT) -> None:
    channels = _load_reference_contract(root)
    registered_names: set[str] = set()
    channel_names: dict[str, set[str]] = {}
    for channel, contract in channels.items():
        if channel not in CHANNELS or not isinstance(contract, dict):
            raise ManifestValidationError(f"invalid channel contract: {channel}")
        bundles = contract.get("skill_bundles")
        references = contract.get("tools")
        if not isinstance(bundles, list) or not isinstance(references, list):
            raise ManifestValidationError(
                f"{channel} contract must define skill_bundles and tools"
            )
        names: set[str] = set()
        for reference in references:
            if not isinstance(reference, dict) or not isinstance(
                reference.get("name"), str
            ):
                raise ManifestValidationError(
                    f"{channel} has malformed tool reference"
                )
            name = reference["name"]
            if name in names:
                raise ManifestValidationError(
                    f"{channel} has duplicate tool reference: {name}"
                )
            names.add(name)
            registered_names.add(name)
        channel_names[channel] = names
        bundle_text = ""
        for skill_name in bundles:
            try:
                text, _ = read_skill_bundle(root, str(skill_name))
            except SkillContractError as exc:
                raise ManifestValidationError(str(exc)) from exc
            bundle_text += "\n" + text
        for reference in references:
            name = reference["name"]
            if re.search(
                rf"(?<![a-z0-9_]){re.escape(name)}(?![a-z0-9_])",
                bundle_text,
            ) is None:
                raise ManifestValidationError(
                    f"{channel} tool reference is not documented: {name}"
                )

    _assert_registered_names_use_known_prefixes(registered_names)

    for label, text in _collect_documentation_sources(root):
        channel = CHANNEL_SKILL_MAP.get(label)
        allowed = channel_names[channel] if channel else registered_names
        validate_documented_tool_names(text, allowed)


def validate_manifest_channel(payload: dict[str, Any], channel: str) -> bool:
    """Reject conflicting declarations and report whether the channel was specified."""
    aliases = {"google_ads": "google", "google-ads": "google"}
    declarations = [payload[key] for key in ("platform", "channel") if key in payload]
    for value in declarations:
        normalized = str(value).lower()
        if aliases.get(normalized, normalized) != channel:
            raise ManifestValidationError(f"{channel}: manifest declares channel {value}")
    return bool(declarations)


def validate_manifest(
    channel: str,
    manifest_path: Path,
    *,
    root: Path = ROOT,
) -> None:
    channels = _load_reference_contract(root)
    contract = channels[channel]
    payload = _load_json(manifest_path)
    if isinstance(payload, dict):
        if payload.get("manifest_version") != 1:
            raise ManifestValidationError(
                f"{channel}: unsupported manifest version"
            )
        validate_manifest_channel(payload, channel)
    tools, gated_tools = _manifest_entries(payload)
    available_tools = _merge_entry_indexes(tools, gated_tools)
    if (
        isinstance(payload, dict)
        and isinstance(payload.get("tool_count"), int)
        and payload["tool_count"] != len(tools)
    ):
        raise ManifestValidationError(
            f"{channel}: tool_count does not match tools"
        )

    missing: list[str] = []
    gate_mismatches: list[str] = []
    capability_mismatches: list[str] = []
    for reference in contract["tools"]:
        name = reference["name"]
        expected_gates = _string_set(
            reference.get("capability_gate"),
            label=f"{name}.expected_capability_gate",
        ) | _string_set(
            reference.get("capability_gates"),
            label=f"{name}.expected_capability_gates",
        )
        expected_capabilities = _string_set(
            reference.get("required_capability"),
            label=f"{name}.expected_required_capability",
        ) | _string_set(
            reference.get("required_capabilities"),
            label=f"{name}.expected_required_capabilities",
        )
        actual = available_tools.get(name)
        if actual is None:
            missing.append(name)
            continue
        actual_gates = actual["capability_gates"]
        unproven_gates = expected_gates - actual_gates
        if unproven_gates:
            rendered = ",".join(sorted(actual_gates)) or "<absent>"
            gate_mismatches.append(
                f"{name} ({rendered} does not prove "
                f"{','.join(sorted(unproven_gates))})"
            )
        actual_capabilities = actual["required_capabilities"]
        unproven_capabilities = (
            expected_capabilities - actual_capabilities
        )
        if unproven_capabilities:
            rendered = (
                ",".join(sorted(actual_capabilities)) or "<absent>"
            )
            capability_mismatches.append(
                f"{name} ({rendered} does not prove "
                f"{','.join(sorted(unproven_capabilities))})"
            )

    if missing or gate_mismatches or capability_mismatches:
        details = []
        if missing:
            details.append("missing tools: " + ", ".join(sorted(missing)))
        if gate_mismatches:
            details.append(
                "capability gate mismatch: "
                + ", ".join(sorted(gate_mismatches))
            )
        if capability_mismatches:
            details.append(
                "required capability mismatch: "
                + ", ".join(sorted(capability_mismatches))
            )
        raise ManifestValidationError(f"{channel}: {'; '.join(details)}")


def validate_optional_manifests(
    paths: dict[str, Path] | None = None,
    *,
    root: Path = ROOT,
    require_all: bool = False,
) -> tuple[str, ...]:
    validate_reference_contract(root)
    selected = {} if paths is None else paths
    messages: list[str] = []
    for channel in CHANNELS:
        path = selected.get(channel)
        if path is None:
            if require_all:
                raise ManifestValidationError(
                    f"manifest missing channel: {channel}"
                )
            messages.append(f"SKIP: {channel} public tool manifest not provided")
            continue
        validate_manifest(channel, path, root=root)
        messages.append(f"PASS: {channel} public tool manifest")
    return tuple(messages)


def load_deprecated_tools(root: Path = ROOT) -> dict[str, dict[str, str]]:
    """Names of tools the services have deprecated; skills must not reference them."""
    payload = _load_json(root / "contracts" / "deprecated-tools.json")
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise ManifestValidationError("unsupported deprecated tool list")
    tools = payload.get("tools")
    if not isinstance(tools, dict):
        raise ManifestValidationError("deprecated tool list has no tools")
    for name, entry in tools.items():
        if not isinstance(entry, dict) or not isinstance(
            entry.get("channel"), str
        ):
            raise ManifestValidationError(
                f"deprecated tool entry is malformed: {name}"
            )
    return tools


def validate_no_deprecated_references(root: Path = ROOT) -> None:
    deprecated = load_deprecated_tools(root)
    offenders: list[str] = []
    for label, text in _collect_documentation_sources(root):
        for name in sorted(deprecated):
            if re.search(
                rf"(?<![a-z0-9_]){re.escape(name)}(?![a-z0-9_])", text
            ):
                offenders.append(f"{label}: {name}")
    if offenders:
        raise ManifestValidationError(
            "skills or docs reference deprecated tools: "
            + "; ".join(offenders)
        )


def validate_offline(root: Path = ROOT) -> tuple[str, ...]:
    """Checks that need no service artifact; safe to block CI on."""
    validate_reference_contract(root)
    validate_no_deprecated_references(root)
    return ("PASS: tool reference contract and deprecated-tool list",)


def _parse_manifest_args(values: list[str]) -> dict[str, Path]:
    parsed: dict[str, Path] = {}
    for value in values:
        if "=" not in value:
            raise ManifestValidationError(
                "--manifest must use CHANNEL=PATH"
            )
        channel, raw_path = value.split("=", 1)
        if channel not in CHANNELS:
            raise ManifestValidationError(f"unsupported channel: {channel}")
        if channel in parsed:
            raise ManifestValidationError(
                f"duplicate manifest for channel: {channel}"
            )
        parsed[channel] = Path(raw_path).expanduser()
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate skill tool references. With no --manifest, runs only the "
            "offline checks. Repeat --manifest CHANNEL=PATH to compare a local "
            "service manifest. Live drift comparison runs outside this "
            "repository. Paths come from these arguments."
        )
    )
    parser.add_argument(
        "--manifest",
        action="append",
        default=[],
        metavar="CHANNEL=PATH",
    )
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="skip channels without a manifest instead of failing",
    )
    args = parser.parse_args()
    try:
        explicit_paths = (
            _parse_manifest_args(args.manifest) if args.manifest else {}
        )
        messages = list(validate_offline())
        if explicit_paths:
            messages.extend(
                validate_optional_manifests(
                    explicit_paths,
                    require_all=not args.allow_missing,
                )
            )
        for message in messages:
            print(message)
    except ManifestValidationError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
