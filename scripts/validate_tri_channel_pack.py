#!/usr/bin/env python3
"""Validate the AdsAgent tri-channel skill pack contract."""

from __future__ import annotations

import ast
from pathlib import Path

import tri_channel_checks as checks
import tri_channel_manifests as manifests
from skill_contract import (
    SkillContractError,
    read_skill_bundle,
)
from skill_required_terms import (
    APPROVALS_TERMS,
    DIAGNOSIS_TERMS,
    GOOGLE_CREATE_TERMS,
    GOOGLE_MANAGE_TERMS,
    GOOGLE_TERMS,
    ROUTER_TERMS,
    SCHEDULED_TASK_TERMS,
    TIKTOK_TERMS,
)
from skill_required_terms_meta import (
    META_COPY_TERMS,
    META_TERMS,
    META_UPDATE_TERMS,
)
from sync_shared_references import stale_copies
from tri_channel_checks import (
    PUBLIC_SAFETY_PATHS as PUBLIC_SAFETY_PATHS,
    PUBLIC_SAFETY_PATTERNS as PUBLIC_SAFETY_PATTERNS,
    PUBLIC_SAFETY_SUFFIXES as PUBLIC_SAFETY_SUFFIXES,
    _assert_no_substring_terms as _assert_no_substring_terms,
    _term_pattern as _term_pattern,
    assert_forbidden_terms_absent,
    assert_terms,
    fail,
)
from tri_channel_terms import (
    FORBIDDEN_REPO_TERMS,
    NOTIFICATIONS_TERMS,
    OUTPUT_CONTRACT_TERMS,
    README_TERMS,
    RELIABILITY_TERMS,
    REQUIRED_REPO_TERMS,
    SETUP_TERMS,
)
from validate_public_tool_manifests import (
    ManifestValidationError,
    validate_offline,
)

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.7.90"
MARKETPLACE_SOURCE = "./"
# Concatenated so the Cursor manifest is the only image reference in the tree.
CURSOR_LOGO_URL = "https://adsagent.md/static/favicon-192." + "png"

REQUIRED_SKILLS = {
    "adsagent-router",
    "adsagent-setup",
    "adsagent-notifications",
    "adsagent-reliability",
    "agent-scheduled-tasks",
    "meta-insights",
    "meta-copy",
    "google-ads-insights",
    "tiktok-insights",
    "google-ads-create",
    "google-ads-manage",
    "adsagent-approvals",
    "adsagent-diagnosis",
}
MAX_SKILL_WORDS = 180
MAX_SKILL_BYTES = 1_600


def iter_public_safety_files() -> list[Path]:
    return checks.iter_public_safety_files(ROOT)


def assert_public_safe() -> None:
    """Fail on private repository names, internal tooling, and risk-control numbers."""
    checks.assert_public_safe(ROOT)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def read_bundle(skill_name: str) -> str:
    try:
        text, _ = read_skill_bundle(ROOT, skill_name)
    except SkillContractError as exc:
        fail(str(exc))
    return text


def parse_skill_frontmatter(path: Path) -> dict[str, str]:
    return checks.parse_skill_frontmatter(path, ROOT)


def validate_retry_parser_reference(source: str) -> None:
    """Validate the documented parser structurally without executing Markdown."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        fail(f"retry-parser.md has invalid Python: {exc.msg}")

    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        fail("retry-parser.md must contain exactly one function")
    function = tree.body[0]
    if function.name != "retry_after_seconds" or function.decorator_list:
        fail("retry-parser.md has an unexpected function definition")
    if [arg.arg for arg in function.args.args] != ["payload", "headers"]:
        fail("retry-parser.md has an unexpected function signature")

    named_calls = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    if not named_calls <= {"float", "isinstance", "str"}:
        fail("retry-parser.md calls an unexpected function")

    attribute_calls = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    if not attribute_calls <= {"append", "get", "items", "lower"}:
        fail("retry-parser.md calls an unexpected method")
    forbidden_nodes = (
        ast.AsyncFunctionDef,
        ast.Await,
        ast.ClassDef,
        ast.Global,
        ast.Import,
        ast.ImportFrom,
        ast.Lambda,
        ast.Nonlocal,
        ast.With,
        ast.Yield,
        ast.YieldFrom,
    )
    if any(isinstance(node, forbidden_nodes) for node in ast.walk(tree)):
        fail("retry-parser.md contains a forbidden construct")

    string_literals = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    required_literals = {
        "data",
        "details",
        "error",
        "result",
        "structuredContent",
        "retry-after",
        "retry_after",
        "retry_after_seconds",
    }
    if not required_literals <= string_literals:
        fail("retry-parser.md is missing a required response field")

    if not any(
        isinstance(node, ast.Return)
        and isinstance(node.value, ast.Constant)
        and node.value.value is None
        for node in ast.walk(function)
    ):
        fail("retry-parser.md must return None when no delay is available")


def _check_manifests() -> None:
    manifests.check_version_references(read, VERSION)
    plugin, marketplace = manifests.check_plugin_manifests(read, VERSION, MARKETPLACE_SOURCE)
    manifests.check_release_manifest(read, VERSION)
    manifests.check_required_files(ROOT)
    mcp = manifests.check_mcp_config(ROOT)
    manifests.check_cursor_plugin(ROOT, VERSION, CURSOR_LOGO_URL, mcp)
    manifests.check_retired_files(ROOT)
    manifests.check_plugin_listing(plugin, marketplace, REQUIRED_SKILLS)


def _check_skills() -> None:
    stale = [copy.relative_to(ROOT).as_posix() for _, copy in stale_copies(ROOT)]
    if stale:
        fail(
            f"shared references are out of date: {', '.join(stale)}; "
            "run scripts/sync_shared_references.py"
        )

    for skill in sorted(REQUIRED_SKILLS):
        checks.check_skill_file(ROOT, skill, MAX_SKILL_WORDS, MAX_SKILL_BYTES)
        read_bundle(skill)

    assert_terms("adsagent-router", read_bundle("adsagent-router"), ROUTER_TERMS)
    assert_terms(
        "agent-scheduled-tasks",
        read_bundle("agent-scheduled-tasks"),
        SCHEDULED_TASK_TERMS,
    )
    assert_terms("meta-insights", read_bundle("meta-insights"), META_TERMS)
    assert_terms("meta-copy", read_bundle("meta-copy"), META_COPY_TERMS)
    assert_terms(
        "google-ads-insights",
        read_bundle("google-ads-insights"),
        GOOGLE_TERMS,
    )
    assert_terms("adsagent-approvals", read_bundle("adsagent-approvals"), APPROVALS_TERMS)
    assert_terms("adsagent-diagnosis", read_bundle("adsagent-diagnosis"), DIAGNOSIS_TERMS)
    assert_terms("google-ads-create", read_bundle("google-ads-create"), GOOGLE_CREATE_TERMS)
    assert_terms("google-ads-manage", read_bundle("google-ads-manage"), GOOGLE_MANAGE_TERMS)
    assert_terms("meta-copy update contract", read("skills/meta-copy/update-contract.md"), META_UPDATE_TERMS)
    assert_terms(
        "tiktok-insights",
        read_bundle("tiktok-insights"),
        TIKTOK_TERMS,
    )
    assert_terms("adsagent-setup", read_bundle("adsagent-setup"), SETUP_TERMS)
    assert_terms(
        "adsagent-notifications",
        read_bundle("adsagent-notifications"),
        NOTIFICATIONS_TERMS,
    )
    assert_terms("adsagent-reliability", read_bundle("adsagent-reliability"), RELIABILITY_TERMS)


def _check_retry_parser() -> None:
    retry_reference = read("skills/adsagent-reliability/retry-parser.md")
    try:
        code = retry_reference.split("```python\n", 1)[1].split("\n```", 1)[0]
    except IndexError:
        fail("retry-parser.md missing Python block")
    validate_retry_parser_reference(code)


def _check_readme(readme: str) -> None:
    assert_terms("README", readme, README_TERMS)
    stale_readme_terms = ["five skills", "five directories"]
    readme_lower = readme.lower()
    stale_matches = [term for term in stale_readme_terms if term in readme_lower]
    if stale_matches:
        fail(f"README has stale skill-count wording: {', '.join(stale_matches)}")
    if readme.count("Meta") > 3 and "Google" not in readme and "TikTok" not in readme:
        fail("README still reads as Meta scoped only")
    for stale_term in (
        "private skill pack",
        "private github staging repo",
        "safe to publish later",
        "git@github.com:adsagents/adsagent-ai-skills.git",
    ):
        if stale_term in readme_lower:
            fail(f"README contains stale public-release wording: {stale_term}")


def main() -> None:
    version = read("VERSION").strip()
    if version != VERSION:
        fail(f"VERSION is {version}, expected {VERSION}")

    _check_manifests()
    _check_skills()
    _check_retry_parser()

    repo_text = "\n".join(
        [read_bundle(skill) for skill in sorted(REQUIRED_SKILLS)]
        + [read("README.md"), read("docs/examples.md"), read("docs/output-contract.md")]
    )
    assert_terms("repository docs", repo_text, REQUIRED_REPO_TERMS)
    assert_forbidden_terms_absent("repository docs", repo_text, FORBIDDEN_REPO_TERMS)

    readme = read("README.md")
    _check_readme(readme)
    assert_terms("output contract", read("docs/output-contract.md"), OUTPUT_CONTRACT_TERMS)

    try:
        manifest_messages = validate_offline(root=ROOT)
    except ManifestValidationError as exc:
        fail(str(exc))
    for message in manifest_messages:
        print(message)

    assert_public_safe()

    for client in ("ChatGPT", "Claude", "Codex", "Cursor"):
        if client not in readme:
            fail(f"README must name supported client {client}")

    print("PASS: tri-channel skill pack contract satisfied")


if __name__ == "__main__":
    main()
