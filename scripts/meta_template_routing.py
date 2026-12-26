"""Choose between the Meta copy and insights skills for a Meta prompt."""

from __future__ import annotations

import re

if not __package__:
    from meta_template_objects import (
        _bounded_template_suffix,
        _direct_template_lifecycle_objects,
    )
    from meta_template_patterns import (
        _META_TEMPLATE_ANALYTICS,
        _META_TEMPLATE_ANALYTICS_COMPOUND_SUFFIX,
        _META_TEMPLATE_ANALYTICS_CONTAINER,
        _META_TEMPLATE_ANALYTICS_NOUN,
        _META_TEMPLATE_ANALYTICS_NOUN_SUFFIX,
        _META_TEMPLATE_ANALYTICS_RELATION_SUFFIX,
        _META_TEMPLATE_ANALYTICS_SIGNAL,
        _META_TEMPLATE_ANALYTICS_VISUAL_SUFFIX,
        _META_TEMPLATE_ANALYTICS_WINDOW,
        _META_TEMPLATE_CONFIGURATION_SUFFIX,
        _META_TEMPLATE_GENERIC_ANALYTICS_SUFFIX,
        _META_TEMPLATE_GROUPING_RELATION,
        _META_TEMPLATE_LIFECYCLE_VERB,
        _META_TEMPLATE_NAMING,
        _META_TEMPLATE_OPERATION,
        _META_TEMPLATE_RELATIONAL_CONTAINER,
        _META_TEMPLATE_RELATIVE_MARKER,
        _META_TEMPLATE_TERMINAL_ANALYTICS_SUFFIX,
        _META_TEMPLATE_TITLE_CASE_SUFFIX,
        _META_TEMPLATE_TOPIC,
        _META_TEMPLATE_UNAMBIGUOUS_LIFECYCLE_VERB,
    )
    from skill_routing_patterns import _META_WRITE
else:
    from .meta_template_objects import (
        _bounded_template_suffix,
        _direct_template_lifecycle_objects,
    )
    from .meta_template_patterns import (
        _META_TEMPLATE_ANALYTICS,
        _META_TEMPLATE_ANALYTICS_COMPOUND_SUFFIX,
        _META_TEMPLATE_ANALYTICS_CONTAINER,
        _META_TEMPLATE_ANALYTICS_NOUN,
        _META_TEMPLATE_ANALYTICS_NOUN_SUFFIX,
        _META_TEMPLATE_ANALYTICS_RELATION_SUFFIX,
        _META_TEMPLATE_ANALYTICS_SIGNAL,
        _META_TEMPLATE_ANALYTICS_VISUAL_SUFFIX,
        _META_TEMPLATE_ANALYTICS_WINDOW,
        _META_TEMPLATE_CONFIGURATION_SUFFIX,
        _META_TEMPLATE_GENERIC_ANALYTICS_SUFFIX,
        _META_TEMPLATE_GROUPING_RELATION,
        _META_TEMPLATE_LIFECYCLE_VERB,
        _META_TEMPLATE_NAMING,
        _META_TEMPLATE_OPERATION,
        _META_TEMPLATE_RELATIONAL_CONTAINER,
        _META_TEMPLATE_RELATIVE_MARKER,
        _META_TEMPLATE_TERMINAL_ANALYTICS_SUFFIX,
        _META_TEMPLATE_TITLE_CASE_SUFFIX,
        _META_TEMPLATE_TOPIC,
        _META_TEMPLATE_UNAMBIGUOUS_LIFECYCLE_VERB,
    )
    from .skill_routing_patterns import _META_WRITE


_ANALYTICS_OBJECT_SUFFIXES = (
    _META_TEMPLATE_ANALYTICS_COMPOUND_SUFFIX,
    _META_TEMPLATE_ANALYTICS_VISUAL_SUFFIX,
    _META_TEMPLATE_GENERIC_ANALYTICS_SUFFIX,
    _META_TEMPLATE_ANALYTICS_RELATION_SUFFIX,
)


def _any_suffix_matches(
    prompt: str,
    templates: tuple[re.Match[str], ...],
    *patterns: re.Pattern[str],
    limit: int = 120,
) -> bool:
    return any(
        pattern.search(_bounded_template_suffix(prompt, template, limit))
        for template in templates
        for pattern in patterns
    )


def _is_inside_analytics_container(prefix: str, suffix: str) -> bool:
    if (
        _META_TEMPLATE_ANALYTICS_CONTAINER.search(prefix)
        and _META_TEMPLATE_ANALYTICS_SIGNAL.search(suffix)
    ):
        return True
    return any(
        _META_TEMPLATE_RELATIVE_MARKER.search(prefix[container.end():])
        for pattern in (
            _META_TEMPLATE_RELATIONAL_CONTAINER,
            _META_TEMPLATE_ANALYTICS_NOUN,
        )
        for container in pattern.finditer(prefix)
    )


def _is_analytics_suffix(suffix: str, unambiguous_verb: bool) -> bool:
    if any(pattern.search(suffix) for pattern in _ANALYTICS_OBJECT_SUFFIXES):
        return True
    if _META_TEMPLATE_ANALYTICS_WINDOW.search(suffix) and (
        _META_TEMPLATE_ANALYTICS_SIGNAL.search(suffix)
        or _META_TEMPLATE_ANALYTICS_NOUN.search(suffix)
    ):
        return True
    if unambiguous_verb:
        return False
    return bool(
        _META_TEMPLATE_TERMINAL_ANALYTICS_SUFFIX.search(suffix)
        or (
            _META_TEMPLATE_ANALYTICS_NOUN_SUFFIX.search(suffix)
            and not _META_TEMPLATE_TITLE_CASE_SUFFIX.search(suffix)
        )
    )


def _has_template_dimension_analytics(
    prompt: str,
    direct_templates: tuple[re.Match[str], ...],
) -> tuple[bool, bool]:
    """Return whether analytics words contain a template or follow one."""
    indirect_container = False
    suffix_analytics = False
    lifecycle_verbs = tuple(_META_TEMPLATE_LIFECYCLE_VERB.finditer(prompt))
    unambiguous_verbs = {
        verb.start()
        for verb in _META_TEMPLATE_UNAMBIGUOUS_LIFECYCLE_VERB.finditer(prompt)
    }
    for template in direct_templates:
        governing = [
            verb
            for verb in lifecycle_verbs
            if verb.end() <= template.start()
        ]
        if not governing:
            continue
        verb = governing[-1]
        prefix = re.sub(
            r"\b(?:meta|facebook|fb)\s+ads?\b",
            " meta ",
            prompt[verb.end():template.start()],
            flags=re.IGNORECASE,
        )
        suffix = _bounded_template_suffix(prompt, template)
        if _is_inside_analytics_container(prefix, suffix):
            indirect_container = True
        if _is_analytics_suffix(suffix, verb.start() in unambiguous_verbs):
            suffix_analytics = True
    return indirect_container, suffix_analytics


def _has_template_grouping_dimension(
    prompt: str,
    direct_templates: tuple[re.Match[str], ...],
) -> bool:
    for relation in _META_TEMPLATE_GROUPING_RELATION.finditer(prompt):
        if any(
            template.end() <= relation.start()
            for template in direct_templates
        ):
            continue
        return True
    return False


def _direct_template_route(
    prompt: str,
    direct_templates: tuple[re.Match[str], ...],
) -> str | None:
    """Route by what the prompt does to its templates, or None if unclear."""
    unambiguous = _direct_template_lifecycle_objects(
        prompt,
        _META_TEMPLATE_UNAMBIGUOUS_LIFECYCLE_VERB,
    )
    indirect_analytics, suffix_analytics = _has_template_dimension_analytics(
        prompt,
        direct_templates,
    )
    if not indirect_analytics:
        if _any_suffix_matches(
            prompt, direct_templates, _META_TEMPLATE_NAMING, limit=80
        ):
            return "meta-copy"
        if (
            unambiguous
            and _any_suffix_matches(
                prompt, direct_templates, _META_TEMPLATE_TITLE_CASE_SUFFIX
            )
            and not _any_suffix_matches(
                prompt,
                direct_templates,
                *_ANALYTICS_OBJECT_SUFFIXES,
                _META_TEMPLATE_ANALYTICS_NOUN_SUFFIX,
            )
        ):
            return "meta-copy"
    if indirect_analytics or _has_template_grouping_dimension(
        prompt, direct_templates
    ):
        return "meta-insights"
    if _any_suffix_matches(
        prompt, direct_templates, _META_TEMPLATE_CONFIGURATION_SUFFIX
    ):
        return "meta-copy"
    if suffix_analytics:
        return "meta-insights"
    if unambiguous or direct_templates:
        return "meta-copy"
    return None


def _meta_route(prompt: str) -> str:
    """Route a Meta prompt that names no template tool."""
    direct_templates = _direct_template_lifecycle_objects(
        prompt,
        _META_TEMPLATE_LIFECYCLE_VERB,
    )
    route = _direct_template_route(prompt, direct_templates)
    if route:
        return route
    template_analytics = bool(
        _META_TEMPLATE_ANALYTICS.search(prompt)
        or _META_TEMPLATE_ANALYTICS_NOUN.search(prompt)
    )
    if _META_TEMPLATE_TOPIC.search(prompt) and (
        template_analytics
        or (
            _META_TEMPLATE_ANALYTICS_SIGNAL.search(prompt)
            and _META_TEMPLATE_ANALYTICS_WINDOW.search(prompt)
        )
    ):
        return "meta-insights"
    if _META_WRITE.search(prompt) or (
        _META_TEMPLATE_OPERATION.search(prompt) and not template_analytics
    ):
        return "meta-copy"
    return "meta-insights"
