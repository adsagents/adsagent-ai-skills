"""Bounded, public-safe diagnostics from rejected Meta template writes.

Values that look like credentials, serialized payloads, or opaque identifiers
are dropped and reported as incomplete. This module performs no network calls.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from math import isfinite
from typing import Any, Mapping, Sequence


MAX_PUBLIC_DIAGNOSTIC_ITEMS = 20
MAX_PUBLIC_DIAGNOSTIC_SCAN_ITEMS = 40
MAX_PUBLIC_DIAGNOSTIC_ITEM_LENGTH = 160
MAX_PUBLIC_SUPPORT_REF_LENGTH = 128

_JSON_CONTAINER_RE = re.compile(r"^\s*[\[{].*[\]}]\s*$", re.DOTALL)
_SENSITIVE_VALUE_RE = re.compile(
    r"(?:\bauthorization\b|\bbearer\s+\S+|"
    r"\b(?:access|refresh|id)[_-]?token\b\s*[:=]|"
    r"\b(?:client|app)[_-]?secret\b\s*[:=]|"
    r"\bpassword\b\s*[:=]|\bcookie\b\s*[:=]|"
    r"\b(?:raw[_-]?)?(?:args?|body|payload)\b\s*[:=])",
    re.IGNORECASE,
)
_TOKEN_SHAPE_RE = re.compile(
    r"(?:EAA[A-Za-z0-9]{24,}|"
    r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\."
    r"[A-Za-z0-9_-]{8,}|"
    r"AKIA[0-9A-Z]{16}|ya29\.[A-Za-z0-9_-]{16,}|"
    r"github_pat_[A-Za-z0-9_]{16,}|"
    r"(?:sk-(?:proj-)?|gh[pousr]_|xox[baprs]-)"
    r"[A-Za-z0-9_-]{16,})",
    re.IGNORECASE,
)
_PUBLIC_FIELD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.\[\]-]*$")
_OPAQUE_SCALAR_RE = re.compile(r"^[A-Za-z0-9_+/=-]{32,}$")
_SUPPORT_REF_RE = re.compile(
    r"^(?:merr_[A-Za-z0-9][A-Za-z0-9_-]{3,63}|"
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}-"
    r"[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12})$"
)


@dataclass(frozen=True)
class _BoundedPublicStrings:
    values: tuple[str, ...]
    complete: bool


def _diagnostic_containers(
    payload: Mapping[str, Any],
) -> tuple[Mapping[str, Any], ...]:
    containers: list[Mapping[str, Any]] = []
    seen: set[int] = set()
    structured = payload.get("structuredContent")
    if isinstance(structured, Mapping):
        details = structured.get("details")
        if isinstance(details, Mapping):
            containers.append(details)
            seen.add(id(details))
        containers.append(structured)
        seen.add(id(structured))
    details = payload.get("details")
    if isinstance(details, Mapping) and id(details) not in seen:
        containers.append(details)
        seen.add(id(details))
    if id(payload) not in seen:
        containers.append(payload)
    return tuple(containers)


def _declared_complete(
    payload: Mapping[str, Any],
    key: str,
) -> bool:
    for container in _diagnostic_containers(payload):
        if key in container and container.get(key) is not True:
            return False
    return True


def _scalar_summary(value: Any, *, max_length: int) -> tuple[str | None, bool]:
    if isinstance(value, str):
        text = value
    elif isinstance(value, bool):
        text = "true" if value else "false"
    elif isinstance(value, int):
        text = str(value)
    elif isinstance(value, float) and isfinite(value):
        text = str(value)
    else:
        return None, False

    if len(text) > max_length:
        return None, False
    text = " ".join(text.split())
    if not text:
        return None, False
    if (
        _JSON_CONTAINER_RE.fullmatch(text)
        or _SENSITIVE_VALUE_RE.search(text)
        or _TOKEN_SHAPE_RE.search(text)
    ):
        return None, False
    return text, True


def _unwrap_field_item(item: Any) -> tuple[Any, bool]:
    if not isinstance(item, Mapping):
        return item, True
    keys: set[Any] = set() if len(item) > 2 else set(item)
    issue = item.get("issue")
    shape_complete = (
        "field" in keys
        and keys.issubset({"field", "issue"})
        and (
            issue is None
            or (isinstance(issue, str) and issue in {"invalid", "missing"})
        )
    )
    return item.get("field"), shape_complete


def _public_field(item: Any) -> tuple[str | None, bool]:
    field, shape_complete = _unwrap_field_item(item)
    if not isinstance(field, str):
        return None, False
    summary, complete = _scalar_summary(
        field,
        max_length=MAX_PUBLIC_DIAGNOSTIC_ITEM_LENGTH,
    )
    if (
        summary is None
        or _PUBLIC_FIELD_RE.fullmatch(summary) is None
        or _OPAQUE_SCALAR_RE.fullmatch(summary)
    ):
        return None, False
    return summary, complete and shape_complete


def _public_fields(value: Any) -> _BoundedPublicStrings:
    if value is None:
        return _BoundedPublicStrings((), True)
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        return _BoundedPublicStrings((), False)

    values: list[str] = []
    seen: set[str] = set()
    complete = len(value) <= MAX_PUBLIC_DIAGNOSTIC_SCAN_ITEMS
    scan_count = min(len(value), MAX_PUBLIC_DIAGNOSTIC_SCAN_ITEMS)
    for index in range(scan_count):
        summary, item_complete = _public_field(value[index])
        if not item_complete:
            complete = False
        if summary is None or summary in seen:
            continue
        seen.add(summary)
        if len(values) >= MAX_PUBLIC_DIAGNOSTIC_ITEMS:
            complete = False
            continue
        values.append(summary)
    return _BoundedPublicStrings(tuple(values), complete)


def _public_fields_from_payload(
    payload: Mapping[str, Any],
    key: str,
) -> _BoundedPublicStrings:
    values: list[str] = []
    seen: set[str] = set()
    complete = True
    for container in _diagnostic_containers(payload):
        if key not in container:
            continue
        bounded = _public_fields(container.get(key))
        if not bounded.complete:
            complete = False
        for value in bounded.values:
            if value in seen:
                continue
            seen.add(value)
            if len(values) >= MAX_PUBLIC_DIAGNOSTIC_ITEMS:
                complete = False
                continue
            values.append(value)
    return _BoundedPublicStrings(tuple(values), complete)


def _public_support_ref(value: Any) -> tuple[str | None, bool]:
    if value is None:
        return None, True
    summary, complete = _scalar_summary(
        value,
        max_length=MAX_PUBLIC_SUPPORT_REF_LENGTH,
    )
    if (
        summary is None
        or not complete
        or _SUPPORT_REF_RE.fullmatch(summary) is None
    ):
        return None, False
    return summary, True


def _public_support_ref_from_payload(
    payload: Mapping[str, Any],
) -> tuple[str | None, bool]:
    values: list[str] = []
    complete = True
    for container in _diagnostic_containers(payload):
        if "support_ref" not in container:
            continue
        value, value_complete = _public_support_ref(
            container.get("support_ref")
        )
        if not value_complete:
            complete = False
        if value is not None and value not in values:
            values.append(value)
    if len(values) > 1:
        return None, False
    return (values[0] if values else None), complete
