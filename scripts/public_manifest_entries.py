"""Normalize and index public tool manifest entries."""

from __future__ import annotations

from typing import Any


class ManifestValidationError(ValueError):
    """Raised for an invalid or drifting public tool manifest."""


def _normalize_tool_name(value: str) -> str:
    return value.rsplit("__", 1)[-1].strip()


def _string_set(value: Any, *, label: str) -> frozenset[str]:
    if value is None:
        return frozenset()
    values = [value] if isinstance(value, str) else value
    if not isinstance(values, list) or not all(
        isinstance(item, str) and item.strip() for item in values
    ):
        raise ManifestValidationError(
            f"{label} must be a string or a list of non-empty strings"
        )
    return frozenset(item.strip() for item in values)


def _entry_from_dict(current: dict[str, Any]) -> dict[str, Any]:
    name = current.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ManifestValidationError(
            "tool entry name must be a non-empty string"
        )
    gates = frozenset()
    for key in ("capability_gate", "capability_gates", "gate"):
        gates |= _string_set(
            current.get(key),
            label=f"{name}.{key}",
        )
    required_capabilities = frozenset()
    for key in ("required_capability", "required_capabilities"):
        required_capabilities |= _string_set(
            current.get(key),
            label=f"{name}.{key}",
        )
    return {
        "name": _normalize_tool_name(name),
        "capability_gates": gates,
        "required_capabilities": required_capabilities,
    }


def _entries(value: Any) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    if isinstance(value, str):
        result.append(
            {
                "name": _normalize_tool_name(value),
                "capability_gates": frozenset(),
                "required_capabilities": frozenset(),
            }
        )
        return result
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                result.append(
                    {
                        "name": _normalize_tool_name(item),
                        "capability_gates": frozenset(),
                        "required_capabilities": frozenset(),
                    }
                )
                continue
            if isinstance(item, dict):
                result.append(_entry_from_dict(item))
                continue
            raise ManifestValidationError(
                "tool list entries must be strings or objects"
            )
        return result
    if isinstance(value, dict):
        if "name" in value:
            return [_entry_from_dict(value)]
        raise ManifestValidationError(
            "unexpected tool container object; expected a list or tool entry"
        )
    raise ManifestValidationError("unsupported tool payload shape")


def _index_entries(
    entries: list[dict[str, Any]],
    *,
    label: str,
) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for entry in entries:
        name = entry["name"]
        if not name:
            continue
        previous = indexed.get(name)
        if previous is not None and previous != entry:
            raise ManifestValidationError(
                f"{label} contains conflicting duplicate tool: {name}"
            )
        indexed[name] = entry
    return indexed


def _merge_entry_indexes(
    tools: dict[str, dict[str, Any]],
    gated: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    merged = {name: dict(entry) for name, entry in tools.items()}
    for name, entry in gated.items():
        previous = merged.get(name)
        if previous is None:
            merged[name] = dict(entry)
            continue
        previous_capabilities = previous["required_capabilities"]
        next_capabilities = entry["required_capabilities"]
        if (
            previous_capabilities
            and next_capabilities
            and previous_capabilities != next_capabilities
        ):
            raise ManifestValidationError(
                "tools and capability-gated lists conflict for tool: "
                f"{name}"
            )
        previous["required_capabilities"] = (
            previous_capabilities | next_capabilities
        )
        previous["capability_gates"] = (
            previous["capability_gates"] | entry["capability_gates"]
        )
    return merged


def _manifest_entries(
    payload: Any,
) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, dict[str, Any]],
]:
    if isinstance(payload, list):
        raise ManifestValidationError(
            "list-rooted manifests are not supported; use an object root"
        )
    if not isinstance(payload, dict):
        raise ManifestValidationError("manifest root must be an object")

    tool_payload = None
    for key in ("tools", "public_tools", "tool_manifest"):
        if key in payload:
            tool_payload = payload[key]
            break
    if tool_payload is None:
        raise ManifestValidationError(
            "manifest must contain tools, public_tools, or tool_manifest"
        )

    tools = _index_entries(_entries(tool_payload), label="tools")
    gated: dict[str, dict[str, Any]] = {}
    for key in (
        "capability_gated_tools",
        "gated_tools",
        "call_only_tools",
    ):
        if key not in payload:
            continue
        indexed = _index_entries(_entries(payload[key]), label=key)
        for name, entry in indexed.items():
            previous = gated.get(name)
            if previous is not None and previous != entry:
                raise ManifestValidationError(
                    f"{key} contain conflicting duplicate tool: {name}"
                )
            gated[name] = entry
    return tools, gated
