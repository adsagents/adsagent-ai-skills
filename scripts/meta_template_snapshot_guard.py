"""Executable fail-closed model for reverse-engineered Meta templates.

This module performs no network calls and never constructs a Hosted payload.
It gives the public skill-pack contract deterministic acceptance states.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

if not __package__:
    from meta_template_write_diagnostics import (
        MAX_PUBLIC_DIAGNOSTIC_ITEM_LENGTH, MAX_PUBLIC_DIAGNOSTIC_ITEMS,
        MAX_PUBLIC_DIAGNOSTIC_SCAN_ITEMS, MAX_PUBLIC_SUPPORT_REF_LENGTH,
        _BoundedPublicStrings, _JSON_CONTAINER_RE, _OPAQUE_SCALAR_RE, _PUBLIC_FIELD_RE,
        _SENSITIVE_VALUE_RE, _SUPPORT_REF_RE, _TOKEN_SHAPE_RE,
        _declared_complete, _diagnostic_containers, _public_fields,
        _public_fields_from_payload, _public_support_ref,
        _public_support_ref_from_payload, _scalar_summary,
    )
else:
    from .meta_template_write_diagnostics import (
        MAX_PUBLIC_DIAGNOSTIC_ITEM_LENGTH, MAX_PUBLIC_DIAGNOSTIC_ITEMS,
        MAX_PUBLIC_DIAGNOSTIC_SCAN_ITEMS, MAX_PUBLIC_SUPPORT_REF_LENGTH,
        _BoundedPublicStrings, _JSON_CONTAINER_RE, _OPAQUE_SCALAR_RE, _PUBLIC_FIELD_RE,
        _SENSITIVE_VALUE_RE, _SUPPORT_REF_RE, _TOKEN_SHAPE_RE,
        _declared_complete, _diagnostic_containers, _public_fields,
        _public_fields_from_payload, _public_support_ref,
        _public_support_ref_from_payload, _scalar_summary,
    )


@dataclass(frozen=True)
class TemplateGuideContract:
    snapshot_import_semantics: bool
    bounded_write_schema: bool
    normalization_and_rejected_paths: bool
    immutable_readback_identity: bool
    machine_verifiable_readiness: bool

    @property
    def allows_reverse_engineered_write(self) -> bool:
        return all(
            value is True
            for value in (
                self.snapshot_import_semantics,
                self.bounded_write_schema,
                self.normalization_and_rejected_paths,
                self.immutable_readback_identity,
                self.machine_verifiable_readiness,
            )
        )


@dataclass(frozen=True)
class TemplateSnapshotEvidence:
    exact_template_name: bool
    write_bound_revision_matches: bool
    campaign_config_accounted_for: bool
    adset_config_accounted_for: bool
    ad_config_accounted_for: bool
    rejected_paths_complete: bool
    launch_critical_coverage_complete: bool
    machine_verifiable_readiness: bool
    persisted: bool | None
    fresh_read_immediately_before_prepare: bool
    prepare_bound_to_revision: bool
    confirmation_token_bound_to_revision: bool
    legacy_projection: bool = False
    default_only_projection: bool = False
    unaccounted_empty_levels: tuple[str, ...] = ()


@dataclass(frozen=True)
class TemplateSnapshotDecision:
    state: str
    quick_create_allowed: bool
    reason: str


@dataclass(frozen=True)
class TemplateWriteRejection:
    state: str
    automatic_retry_allowed: bool
    invalid_fields: tuple[str, ...]
    required_fields: tuple[str, ...]
    support_ref: str | None
    invalid_fields_complete: bool = True
    required_fields_complete: bool = True
    support_ref_complete: bool = True
    diagnostics_complete: bool = True


def evaluate_snapshot(
    evidence: TemplateSnapshotEvidence,
) -> TemplateSnapshotDecision:
    """Return the launch state for an affected saved template."""

    if evidence.exact_template_name is not True:
        return TemplateSnapshotDecision(
            state="write_accepted_unverified",
            quick_create_allowed=False,
            reason="exact template read-back missing",
        )
    if evidence.write_bound_revision_matches is not True:
        return TemplateSnapshotDecision(
            state="write_accepted_unverified",
            quick_create_allowed=False,
            reason="read-back is not bound to the accepted write",
        )

    blockers: list[str] = []
    if evidence.persisted is not True:
        blockers.append("persistence not authoritative")
    if evidence.legacy_projection is not False:
        blockers.append("legacy projection")
    if evidence.default_only_projection is not False:
        blockers.append("default-only projection")
    if (
        not isinstance(evidence.unaccounted_empty_levels, tuple)
        or evidence.unaccounted_empty_levels
    ):
        blockers.append("unaccounted empty config")
    if not all(
        value is True
        for value in (
            evidence.campaign_config_accounted_for,
            evidence.adset_config_accounted_for,
            evidence.ad_config_accounted_for,
        )
    ):
        blockers.append("configuration levels not fully accounted for")
    if evidence.rejected_paths_complete is not True:
        blockers.append("rejected-path report incomplete")
    if evidence.launch_critical_coverage_complete is not True:
        blockers.append("launch-critical coverage incomplete")
    if evidence.machine_verifiable_readiness is not True:
        blockers.append("readiness evidence missing")

    if blockers:
        return TemplateSnapshotDecision(
            state="saved_unverified",
            quick_create_allowed=False,
            reason="; ".join(blockers),
        )

    binding_blockers: list[str] = []
    if evidence.fresh_read_immediately_before_prepare is not True:
        binding_blockers.append("fresh pre-prepare read missing")
    if evidence.prepare_bound_to_revision is not True:
        binding_blockers.append("prepare is not bound to snapshot revision")
    if evidence.confirmation_token_bound_to_revision is not True:
        binding_blockers.append(
            "confirmation token is not bound to snapshot revision"
        )
    if binding_blockers:
        return TemplateSnapshotDecision(
            state="snapshot_persisted_unbound",
            quick_create_allowed=False,
            reason="; ".join(binding_blockers),
        )

    return TemplateSnapshotDecision(
        state="snapshot_verified",
        quick_create_allowed=True,
        reason="authoritative snapshot and QuickCreate binding complete",
    )


def classify_template_write_rejection(
    payload: Mapping[str, Any],
) -> TemplateWriteRejection:
    """Classify a rejected template write without authorizing a replay."""

    invalid_fields = _public_fields_from_payload(
        payload,
        "invalid_fields",
    )
    required_fields = _public_fields_from_payload(
        payload,
        "required_fields",
    )
    support_ref, support_ref_complete = _public_support_ref_from_payload(
        payload
    )
    invalid_fields_complete = (
        invalid_fields.complete
        and _declared_complete(
            payload,
            "invalid_fields_complete",
        )
    )
    required_fields_complete = (
        required_fields.complete
        and _declared_complete(
            payload,
            "required_fields_complete",
        )
    )
    support_ref_complete = (
        support_ref_complete
        and _declared_complete(
            payload,
            "support_ref_complete",
        )
    )
    diagnostics_complete = all(
        (
            invalid_fields_complete,
            required_fields_complete,
            support_ref_complete,
            _declared_complete(payload, "diagnostics_complete"),
        )
    )
    return TemplateWriteRejection(
        state="operator_handoff",
        automatic_retry_allowed=False,
        invalid_fields=invalid_fields.values,
        required_fields=required_fields.values,
        support_ref=support_ref,
        invalid_fields_complete=invalid_fields_complete,
        required_fields_complete=required_fields_complete,
        support_ref_complete=support_ref_complete,
        diagnostics_complete=diagnostics_complete,
    )


__all__ = [
    "TemplateGuideContract",
    "TemplateSnapshotDecision",
    "TemplateSnapshotEvidence",
    "TemplateWriteRejection",
    "MAX_PUBLIC_DIAGNOSTIC_ITEM_LENGTH",
    "MAX_PUBLIC_DIAGNOSTIC_ITEMS",
    "MAX_PUBLIC_SUPPORT_REF_LENGTH",
    "classify_template_write_rejection",
    "evaluate_snapshot",
]
