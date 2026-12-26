"""Find the Meta templates that a prompt acts on, and the text around them."""

from __future__ import annotations

import re

if not __package__:
    from meta_template_patterns import (
        _ACTION_COORDINATOR,
        _COMPOUND_TEMPLATE_MODIFIER,
        _COORDINATED_ACTION_START,
        _DIRECT_OBJECT_COORDINATOR,
        _META_TEMPLATE_ANALYTICS_CONTAINER,
        _META_TEMPLATE_ANALYTICS_NOUN,
        _META_TEMPLATE_ANALYTICS_SIGNAL,
        _META_TEMPLATE_DIRECT_OBJECT_BLOCKER,
        _META_TEMPLATE_LEADING_QUALIFIER,
        _META_TEMPLATE_LIFECYCLE_VERB,
        _META_TEMPLATE_POSSESSIVE_OF,
        _META_TEMPLATE_POST_QUALIFIER,
        _META_TEMPLATE_TOKEN,
        _NON_AD_TEMPLATE_MODIFIER,
    )
    from skill_routing_patterns import _CLAUSE_BREAK, _META_NAME, _TEMPLATE_TOOL
else:
    from .meta_template_patterns import (
        _ACTION_COORDINATOR,
        _COMPOUND_TEMPLATE_MODIFIER,
        _COORDINATED_ACTION_START,
        _DIRECT_OBJECT_COORDINATOR,
        _META_TEMPLATE_ANALYTICS_CONTAINER,
        _META_TEMPLATE_ANALYTICS_NOUN,
        _META_TEMPLATE_ANALYTICS_SIGNAL,
        _META_TEMPLATE_DIRECT_OBJECT_BLOCKER,
        _META_TEMPLATE_LEADING_QUALIFIER,
        _META_TEMPLATE_LIFECYCLE_VERB,
        _META_TEMPLATE_POSSESSIVE_OF,
        _META_TEMPLATE_POST_QUALIFIER,
        _META_TEMPLATE_TOKEN,
        _NON_AD_TEMPLATE_MODIFIER,
    )
    from .skill_routing_patterns import _CLAUSE_BREAK, _META_NAME, _TEMPLATE_TOOL


def _bounded_template_suffix(
    prompt: str,
    template: re.Match[str],
    limit: int = 120,
) -> str:
    suffix = prompt[template.end():template.end() + limit]
    ends = [
        match.start()
        for match in _CLAUSE_BREAK.finditer(suffix)
    ]
    for coordinator in _ACTION_COORDINATOR.finditer(suffix):
        coordinated = suffix[coordinator.start():]
        following = suffix[coordinator.end():]
        strong_boundary = re.search(
            r"\b(?:then|but|while|whereas)\b",
            coordinator.group(),
            re.IGNORECASE,
        )
        if (
            strong_boundary
            or _DIRECT_OBJECT_COORDINATOR.match(coordinated)
            or _COORDINATED_ACTION_START.match(following)
        ):
            ends.append(coordinator.start())
    return suffix[:min(ends)] if ends else suffix


def _bounded_action_clause(
    prompt: str,
    subject: re.Match[str],
) -> tuple[int, int]:
    before = prompt[:subject.start()]
    after = prompt[subject.end():]
    starts = [
        match.end()
        for pattern in (_CLAUSE_BREAK, _ACTION_COORDINATOR)
        for match in pattern.finditer(before)
    ]
    ends = [
        match.start()
        for pattern in (_CLAUSE_BREAK, _ACTION_COORDINATOR)
        if (match := pattern.search(after))
    ]
    start = max(starts) if starts else 0
    end = subject.end() + (min(ends) if ends else len(after))
    return start, end


def _has_meta_qualified_template_tool(prompt: str) -> bool:
    for tool in _TEMPLATE_TOOL.finditer(prompt):
        start, end = _bounded_action_clause(prompt, tool)
        clause = prompt[start:end]
        leading = prompt[max(0, start - 60):start]
        if (
            _META_NAME.search(clause)
            or _META_TEMPLATE_LEADING_QUALIFIER.search(leading)
        ):
            return True
    return False


def _has_direct_object_boundary(
    text: str,
    *,
    template_plural: bool = False,
) -> bool:
    if _DIRECT_OBJECT_COORDINATOR.search(text):
        return True
    for coordinator in _ACTION_COORDINATOR.finditer(text):
        following = text[coordinator.end():]
        if template_plural and _COMPOUND_TEMPLATE_MODIFIER.match(following):
            continue
        prior_object = text[:coordinator.start()]
        if (
            _META_TEMPLATE_ANALYTICS_SIGNAL.search(prior_object)
            or _META_TEMPLATE_ANALYTICS_NOUN.search(prior_object)
            or _META_TEMPLATE_ANALYTICS_CONTAINER.search(prior_object)
        ):
            return True
    return False


def _is_meta_qualified(
    prompt: str,
    verb: re.Match[str],
    template: re.Match[str],
) -> bool:
    prefix = prompt[verb.start():template.start()]
    if _META_NAME.search(prefix):
        return True
    leading = prompt[max(0, verb.start() - 60):verb.start()]
    if _META_TEMPLATE_LEADING_QUALIFIER.search(leading):
        return True
    suffix = _bounded_template_suffix(prompt, template)
    return bool(
        _META_TEMPLATE_POST_QUALIFIER.search(suffix)
        and not _NON_AD_TEMPLATE_MODIFIER.search(prefix)
        and not _NON_AD_TEMPLATE_MODIFIER.search(suffix)
    )


def _is_directly_governed(
    prompt: str,
    verb: re.Match[str],
    template: re.Match[str],
) -> bool:
    between = prompt[verb.end():template.start()]
    if (
        len(between) > 100
        or _CLAUSE_BREAK.search(between)
        or _has_direct_object_boundary(
            between,
            template_plural=template.group().endswith("s"),
        )
    ):
        return False
    if any(
        verb.end() <= later.start() < template.start()
        for later in _META_TEMPLATE_LIFECYCLE_VERB.finditer(prompt)
    ):
        return False
    normalized = re.sub(
        r"\b(?:meta|facebook|fb)\s+ads?\b",
        " ",
        between,
        flags=re.IGNORECASE,
    )
    normalized = _META_TEMPLATE_POSSESSIVE_OF.sub(" ", normalized)
    return not _META_TEMPLATE_DIRECT_OBJECT_BLOCKER.search(normalized)


def _direct_template_lifecycle_objects(
    prompt: str,
    verb_pattern: re.Pattern[str],
) -> tuple[re.Match[str], ...]:
    """Find templates directly governed by a lifecycle verb in one clause."""
    templates = tuple(_META_TEMPLATE_TOKEN.finditer(prompt))
    direct: list[re.Match[str]] = []
    for verb in verb_pattern.finditer(prompt):
        template = next(
            (item for item in templates if item.start() >= verb.end()),
            None,
        )
        if (
            template
            and _is_directly_governed(prompt, verb, template)
            and _is_meta_qualified(prompt, verb, template)
        ):
            direct.append(template)
    return tuple(direct)
