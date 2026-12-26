"""Filter the current connection catalog by binding, selection and ownership."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Sequence

if TYPE_CHECKING:
    from .connection_routing_guard import Connection, RouteError


def _bound_candidates(
    resource: str, available: tuple[Connection, ...], bound: Connection | None,
    error: type[RouteError],
) -> tuple[Connection, ...]:
    if bound is None:
        return available
    if bound.resource != resource:
        raise error("resource_mismatch")
    matches = tuple(c for c in available if c.link_id == bound.link_id)
    if not matches:
        raise error("connection_unavailable")
    if matches[0] != bound:
        raise error("profile_mismatch")
    return (bound,)


def _owned_candidates(
    resource: str, available: tuple[Connection, ...], candidates: tuple[Connection, ...],
    ownership_candidates: Sequence[Connection], ownership_complete: bool,
    error: type[RouteError],
) -> tuple[Connection, ...]:
    if not ownership_complete:
        raise error("ownership_incomplete")
    owners = set(ownership_candidates)
    if any(c.resource != resource for c in owners):
        raise error("resource_mismatch")
    if not owners.issubset(set(available)):
        raise error("connection_unavailable")
    candidates = tuple(c for c in candidates if c in owners)
    if not candidates:
        raise error("scope_not_found")
    return candidates


def select_connection(
    resource: str, connections: Sequence[Connection], *,
    bound: Connection | None, requested_link_id: str | None, requested_profile_id: str | None,
    ownership_candidates: Sequence[Connection] | None, ownership_complete: bool,
    text: Callable[[Any], str], error: type[RouteError],
) -> Connection:
    text(resource)
    available = tuple(c for c in connections if c.resource == resource)
    if len({c.link_id for c in available}) != len(available):
        raise error("invalid_connection_catalog")
    if not available:
        raise error("connection_unavailable")

    candidates = _bound_candidates(resource, available, bound, error)
    if requested_link_id is not None:
        text(requested_link_id)
        candidates = tuple(c for c in candidates if c.link_id == requested_link_id)
    if requested_profile_id is not None:
        text(requested_profile_id)
        candidates = tuple(c for c in candidates if c.profile_id == requested_profile_id)
    if not candidates:
        raise error("connection_mismatch")

    if ownership_candidates is not None:
        candidates = _owned_candidates(
            resource, available, candidates, ownership_candidates, ownership_complete, error,
        )

    if len(candidates) != 1:
        raise error("connection_selection_required", candidates)
    return candidates[0]
