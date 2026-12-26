"""Deterministic acceptance model for AdsAgent skill activation intent."""

from __future__ import annotations

if not __package__:
    from diagnosis_routing import _diagnosis_deferral
    from google_routing import _google_route
    from meta_template_objects import _has_meta_qualified_template_tool
    from meta_template_patterns import _META_TEMPLATE_OPERATION
    from meta_template_routing import _meta_route
    from skill_routing_patterns import (
        _ADSAGENT,
        _DIAGNOSIS,
        _GOOGLE,
        _META,
        _META_NAME,
        _NOTIFICATIONS,
        _RELIABILITY,
        _SCHEDULED,
        _SETUP,
        _STALE_SESSION,
        _TEMPLATE_TOOL,
        _TIKTOK,
    )
else:
    from .diagnosis_routing import _diagnosis_deferral
    from .google_routing import _google_route
    from .meta_template_objects import _has_meta_qualified_template_tool
    from .meta_template_patterns import _META_TEMPLATE_OPERATION
    from .meta_template_routing import _meta_route
    from .skill_routing_patterns import (
        _ADSAGENT,
        _DIAGNOSIS,
        _GOOGLE,
        _META,
        _META_NAME,
        _NOTIFICATIONS,
        _RELIABILITY,
        _SCHEDULED,
        _SETUP,
        _STALE_SESSION,
        _TEMPLATE_TOOL,
        _TIKTOK,
    )


def _workflow_route(prompt: str) -> str | None:
    # Diagnosis wins over scheduling and channel routes: a request to put
    # a diagnosis on a schedule must land on the skill that refuses it.
    if _DIAGNOSIS.search(prompt):
        return _diagnosis_deferral(prompt) or "adsagent-diagnosis"
    if _SCHEDULED.search(prompt):
        return "agent-scheduled-tasks"
    if _NOTIFICATIONS.search(prompt):
        return "adsagent-notifications"
    if _RELIABILITY.search(prompt) or (
        _ADSAGENT.search(prompt) and _STALE_SESSION.search(prompt)
    ):
        return "adsagent-reliability"
    if _SETUP.search(prompt):
        return "adsagent-setup"
    return None


def _named_channels(prompt: str, template_tool: bool) -> list[str]:
    channel_matches = (
        (
            "meta",
            _META.search(prompt)
            or (template_tool and _META_NAME.search(prompt)),
        ),
        ("google", _GOOGLE.search(prompt)),
        ("tiktok", _TIKTOK.search(prompt)),
    )
    return [name for name, matched in channel_matches if matched]


def _channel_route(prompt: str) -> str | None:
    template_tool = bool(_TEMPLATE_TOOL.search(prompt))
    named_channels = _named_channels(prompt, template_tool)
    if len(named_channels) > 1:
        return "adsagent-router"
    if named_channels == ["meta"]:
        if not template_tool:
            return _meta_route(prompt)
        if _has_meta_qualified_template_tool(prompt):
            return "meta-copy"
        return "adsagent-router"
    if named_channels == ["google"]:
        return _google_route(prompt)
    if named_channels == ["tiktok"]:
        return "tiktok-insights"
    if (
        template_tool
        or _META_TEMPLATE_OPERATION.search(prompt)
        or _ADSAGENT.search(prompt)
    ):
        return "adsagent-router"
    return None


def expected_skill_activation(prompt: str) -> tuple[str, ...]:
    """Return the single initial skill expected for an acceptance fixture."""
    skill = _workflow_route(prompt) or _channel_route(prompt)
    return (skill,) if skill else ()
