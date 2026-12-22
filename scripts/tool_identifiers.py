"""Names that look like public tools in the skill pack's text."""

from __future__ import annotations

import re


INLINE_CODE_IDENTIFIER_RE = re.compile(
    r"`([a-z][a-z0-9_]+)(?:\([^`]*)?`"
)
TOOL_PREFIXES = (
    "accounts_",
    "ads_",
    "adsets_",
    "assets_",
    "approval_",
    "campaigns_",
    "connections_",
    "copy_ad_",
    "creatives_",
    "diagnosis_",
    "entities_",
    "fb_users_",
    "google_ads_",
    "insights_",
    "interests_",
    "launch_",
    "mmp_insights_",
    "mmp_",
    "notifications_",
    "operations_",
    "optimization_",
    "overview_",
    "products_",
    "render_",
    "setup_",
    "support_",
    "tasks_",
    "templates_",
)
NON_TOOL_IDENTIFIERS = {
    "approval_ref",
    "ads_eligible",
    "ads_per_adset",
    # Diagnosis result codes, not tools.
    "diagnosis_in_progress",
    "diagnosis_not_found",
    "diagnosis_not_in_plan",
    "diagnosis_runs_exhausted",
    "insights_export",
    "insights_query_contract",
    "launch_readiness",
    "optimization_goal",
    "support_ref",
    "support_ref_complete",
    "support_refs",
    "support_reporting",
}
IDENTIFIER_RE = re.compile(r"(?<![A-Za-z0-9_])[a-z][a-z0-9]*_[a-z0-9_]*")


def tool_like_names(text: str) -> set[str]:
    """Return every tool-like name in free text, including "family_*" stems."""
    return {
        name
        for name in IDENTIFIER_RE.findall(text)
        if name.startswith(TOOL_PREFIXES)
        and name not in NON_TOOL_IDENTIFIERS
        and not name.endswith("_tool")
    }
