"""Compare a service manifest's tools with the public reference contract."""

from __future__ import annotations

from typing import Any

try:
    from public_manifest_entries import ManifestValidationError, _string_set
except ModuleNotFoundError:  # Imported as scripts.public_manifest_comparison.
    from scripts.public_manifest_entries import ManifestValidationError, _string_set


def validate_manifest_channel(payload: dict[str, Any], channel: str) -> bool:
    """Reject conflicting declarations and report whether the channel was specified."""
    aliases = {"google_ads": "google", "google-ads": "google"}
    declarations = [payload[key] for key in ("platform", "channel") if key in payload]
    for value in declarations:
        normalized = str(value).lower()
        if aliases.get(normalized, normalized) != channel:
            raise ManifestValidationError(f"{channel}: manifest declares channel {value}")
    return bool(declarations)


def _expected_values(
    reference: dict[str, Any],
    singular: str,
    plural: str,
) -> frozenset[str]:
    name = reference["name"]
    return _string_set(
        reference.get(singular),
        label=f"{name}.expected_{singular}",
    ) | _string_set(
        reference.get(plural),
        label=f"{name}.expected_{plural}",
    )


def _unproven(
    name: str,
    expected: frozenset[str],
    actual: frozenset[str],
) -> list[str]:
    unproven = expected - actual
    if not unproven:
        return []
    rendered = ",".join(sorted(actual)) or "<absent>"
    return [f"{name} ({rendered} does not prove {','.join(sorted(unproven))})"]


def _validate_references_available(
    channel: str,
    references: list[dict[str, Any]],
    available_tools: dict[str, dict[str, Any]],
) -> None:
    """Report every missing tool and unproven gate or capability in one error."""
    missing: list[str] = []
    gate_mismatches: list[str] = []
    capability_mismatches: list[str] = []
    for reference in references:
        name = reference["name"]
        expected_gates = _expected_values(
            reference, "capability_gate", "capability_gates"
        )
        expected_capabilities = _expected_values(
            reference, "required_capability", "required_capabilities"
        )
        actual = available_tools.get(name)
        if actual is None:
            missing.append(name)
            continue
        gate_mismatches += _unproven(
            name, expected_gates, actual["capability_gates"]
        )
        capability_mismatches += _unproven(
            name, expected_capabilities, actual["required_capabilities"]
        )

    details = [
        f"{label}: " + ", ".join(sorted(problems))
        for label, problems in (
            ("missing tools", missing),
            ("capability gate mismatch", gate_mismatches),
            ("required capability mismatch", capability_mismatches),
        )
        if problems
    ]
    if details:
        raise ManifestValidationError(f"{channel}: {'; '.join(details)}")
