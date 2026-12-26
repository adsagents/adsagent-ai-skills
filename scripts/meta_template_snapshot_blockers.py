"""Blocking rules for saved Meta template snapshot evidence.

Each function reports the reasons in a fixed order, because the decision
reason joins them verbatim. Only an exact ``True`` or ``False`` counts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .meta_template_snapshot_guard import TemplateSnapshotEvidence


def _persistence_blockers(evidence: TemplateSnapshotEvidence) -> list[str]:
    """Return why the saved template is not an authoritative snapshot."""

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
    return blockers


def _binding_blockers(evidence: TemplateSnapshotEvidence) -> list[str]:
    """Return why QuickCreate is not bound to the persisted snapshot."""

    blockers: list[str] = []
    if evidence.fresh_read_immediately_before_prepare is not True:
        blockers.append("fresh pre-prepare read missing")
    if evidence.prepare_bound_to_revision is not True:
        blockers.append("prepare is not bound to snapshot revision")
    if evidence.confirmation_token_bound_to_revision is not True:
        blockers.append("confirmation token is not bound to snapshot revision")
    return blockers
