"""Decide when a diagnosis prompt belongs to another skill."""

from __future__ import annotations

import re

if not __package__:
    from skill_routing_patterns import _CLAUSE_BREAK, _DIAGNOSIS, _SCHEDULED
else:
    from .skill_routing_patterns import _CLAUSE_BREAK, _DIAGNOSIS, _SCHEDULED


# A diagnosis yields only when another action is the request: a clause that
# opens with a recovery, setup, or notify imperative. Words in prerequisites
# or in the problem being diagnosed do not count. A recurring diagnosis never
# yields, so it reaches the skill that refuses recurring runs.
_DIAGNOSIS_RECURRENCE = re.compile(
    r"\bevery\s+(?:\d+\s+)?(?:hours?|days?|weeks?|months?|morning|night|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b|"
    r"\b(?:hourly|daily|nightly|weekly|biweekly|monthly|recurring)\b|"
    r"每天|每日|每周|每月|每小时|定期",
    re.IGNORECASE,
)
_CLAUSE_IMPERATIVE_PREFIX = (
    r"^\s*(?:(?:please|now|then|also)\s+)*(?:(?:help|let)\s+(?:me|us)\s+)?"
)
_DIAGNOSIS_DEFERRALS = (
    (
        re.compile(
            _CLAUSE_IMPERATIVE_PREFIX + r"(?:recover|retry|resume)\b|"
            r"^\s*(?:请)?(?:帮我)?(?:恢复|重试)",
            re.IGNORECASE,
        ),
        "adsagent-reliability",
    ),
    (
        re.compile(
            _CLAUSE_IMPERATIVE_PREFIX
            + r"(?:re)?(?:connect|install|set\s*up|authori[sz]e)\b|"
            r"^\s*(?:请)?(?:帮我)?(?:重新)?(?:连接|安装|授权)",
            re.IGNORECASE,
        ),
        "adsagent-setup",
    ),
    (
        re.compile(
            _CLAUSE_IMPERATIVE_PREFIX
            + r"(?:notify\s+(?:me|us)|send\s+(?:me|us)\s+an?\s+"
            r"(?:notification|email alert))\b|^\s*(?:请)?通知我",
            re.IGNORECASE,
        ),
        "adsagent-notifications",
    ),
)
_DIAGNOSIS_REQUEST_START = re.compile(
    _CLAUSE_IMPERATIVE_PREFIX
    + r"(?:run|start|launch|perform|do|give|get|show|open|view|read|list|"
    r"check|audit|diagnose)\b|"
    r"^\s*(?:请)?(?:帮我)?(?:运行|开始|做|查看|打开)",
    re.IGNORECASE,
)


def _diagnosis_deferral(prompt: str) -> str | None:
    """Return the skill a diagnosis prompt defers to, or None to keep it.

    Clauses are read in order; the first one that requests the diagnosis
    itself ends the scan, so a later "then notify me" does not take over.
    """
    if _SCHEDULED.search(prompt) or _DIAGNOSIS_RECURRENCE.search(prompt):
        return None
    for clause in _CLAUSE_BREAK.split(prompt):
        if _DIAGNOSIS.search(clause) and _DIAGNOSIS_REQUEST_START.search(clause):
            return None
        for pattern, skill in _DIAGNOSIS_DEFERRALS:
            if pattern.search(clause):
                return skill
    return None
