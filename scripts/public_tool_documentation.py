"""Find public tool names in the skill pack's text and check them."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

try:
    from public_manifest_entries import ManifestValidationError
    from skill_contract import SkillContractError, read_skill_bundle
    from tool_identifiers import INLINE_CODE_IDENTIFIER_RE, NON_TOOL_IDENTIFIERS, TOOL_PREFIXES
except ModuleNotFoundError:  # Imported as scripts.public_tool_documentation.
    from scripts.public_manifest_entries import ManifestValidationError
    from scripts.skill_contract import SkillContractError, read_skill_bundle
    from scripts.tool_identifiers import (
        INLINE_CODE_IDENTIFIER_RE, NON_TOOL_IDENTIFIERS, TOOL_PREFIXES,
    )


def _assert_registered_names_use_known_prefixes(names: set[str]) -> None:
    unknown = sorted(
        name for name in names if not name.startswith(TOOL_PREFIXES)
    )
    if unknown:
        raise ManifestValidationError(
            "registered tools use unknown prefix families: "
            + ", ".join(unknown)
        )


def documented_tool_names(
    text: str,
    *,
    prefixes: tuple[str, ...] | None = None,
) -> set[str]:
    """Extract callable-looking public tool names from inline code."""
    active_prefixes = prefixes or TOOL_PREFIXES
    return {
        name
        for name in INLINE_CODE_IDENTIFIER_RE.findall(text)
        if name.startswith(active_prefixes)
        and name not in NON_TOOL_IDENTIFIERS
        and not name.endswith("_tool")
    }


def validate_documented_tool_names(
    text: str,
    registered_names: set[str],
    *,
    prefixes: tuple[str, ...] | None = None,
) -> None:
    unregistered = sorted(
        documented_tool_names(text, prefixes=prefixes) - registered_names
    )
    if unregistered:
        raise ManifestValidationError(
            "skill references unregistered tools: "
            + ", ".join(unregistered)
        )


def _mentions_tool(name: str, text: str) -> bool:
    return re.search(
        rf"(?<![a-z0-9_]){re.escape(name)}(?![a-z0-9_])", text
    ) is not None


def _read_bundle_text(root: Path, skill_name: str) -> str:
    try:
        text, _ = read_skill_bundle(root, skill_name)
    except SkillContractError as exc:
        raise ManifestValidationError(str(exc)) from exc
    return text


def _collect_documentation_sources(root: Path) -> list[tuple[str, str]]:
    sources: list[tuple[str, str]] = []
    skills_root = root / "skills"
    if skills_root.is_dir():
        for skill_dir in sorted(skills_root.iterdir()):
            if skill_dir.is_dir():
                sources.append(
                    (skill_dir.name, _read_bundle_text(root, skill_dir.name))
                )
    for relative in ("README.md",):
        path = root / relative
        if path.is_file():
            sources.append((relative, path.read_text(encoding="utf-8")))
    docs_root = root / "docs"
    if docs_root.is_dir():
        for path in sorted(docs_root.glob("*.md")):
            sources.append(
                (str(path.relative_to(root)), path.read_text(encoding="utf-8"))
            )
    return sources


def _reference_names(channel: str, references: list[Any]) -> set[str]:
    names: set[str] = set()
    for reference in references:
        if not isinstance(reference, dict) or not isinstance(
            reference.get("name"), str
        ):
            raise ManifestValidationError(
                f"{channel} has malformed tool reference"
            )
        name = reference["name"]
        if name in names:
            raise ManifestValidationError(
                f"{channel} has duplicate tool reference: {name}"
            )
        names.add(name)
    return names


def _validate_channel_references(
    root: Path,
    channel: str,
    contract: dict[str, Any],
) -> set[str]:
    """Return the channel's tool names after checking its skills mention each one."""
    bundles = contract.get("skill_bundles")
    references = contract.get("tools")
    if not isinstance(bundles, list) or not isinstance(references, list):
        raise ManifestValidationError(
            f"{channel} contract must define skill_bundles and tools"
        )
    names = _reference_names(channel, references)
    bundle_text = "".join(
        "\n" + _read_bundle_text(root, str(skill_name)) for skill_name in bundles
    )
    for reference in references:
        name = reference["name"]
        if not _mentions_tool(name, bundle_text):
            raise ManifestValidationError(
                f"{channel} tool reference is not documented: {name}"
            )
    return names
