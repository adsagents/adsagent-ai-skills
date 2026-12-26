"""Render and edit the files that go inside an OpenAI plugin package."""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

if not __package__:
    from openai_package_checks import (
        PLUGIN_MANIFESTS, ROUTING_REFERENCE, Entries, PackageError, interface_block, parse_object,
    )
else:
    from .openai_package_checks import (
        PLUGIN_MANIFESTS, ROUTING_REFERENCE, Entries, PackageError, interface_block, parse_object,
    )


ICON_ENTRY = "assets/icon." + "png"
ICON_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# The name rule of the plugin.schema.json that the packaged manifest declares.
PLUGIN_NAME_RE = re.compile(r"(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?")
MAX_PLUGIN_NAME_LENGTH = 64
# The line every shared SKILL.md uses to link its two shared references.
SHARED_RULES_RE = re.compile(
    rb"Follow \[routing\]\((?:references/)?" + re.escape(ROUTING_REFERENCE.encode())
    + rb"\) and (\[data rules\]\([^)\s]+\)\.)"
)


def _json_bytes(payload: Any) -> bytes:
    return (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def render_skills(profile: dict[str, Any], server: tuple[str, str], root: Path) -> Entries:
    """Render packaged skills from the shared Markdown under skills/."""
    key, url = server
    entries: Entries = {}
    for skill in profile["skills"]:
        base = f"skills/{skill['name']}"
        body = (root / skill["body"]).read_text(encoding="utf-8")
        for reference in skill["references"]:
            name = PurePosixPath(reference).name
            body = body.replace(f"]({name})", f"](references/{name})")
            entries[f"{base}/references/{name}"] = (root / reference).read_bytes()
        header = f"---\nname: {skill['name']}\ndescription: {skill['description']}\n---\n\n"
        entries[f"{base}/SKILL.md"] = (header + body).encode("utf-8")
        # JSON strings are valid YAML double-quoted scalars.
        interface = ""
        if "display_name" in skill:
            interface = (
                "interface:\n"
                f"  display_name: {json.dumps(skill['display_name'])}\n"
                f"  short_description: {json.dumps(skill['dependency_description'])}\n"
                "policy:\n  allow_implicit_invocation: true\n"
            )
        entries[f"{base}/agents/openai.yaml"] = (
            interface + "dependencies:\n  tools:\n"
            '    - type: "mcp"\n'
            f"      value: {json.dumps(key)}\n"
            f"      description: {json.dumps(skill['dependency_description'])}\n"
            '      transport: "streamable_http"\n'
            f"      url: {json.dumps(url)}\n"
        ).encode("utf-8")
    return entries


def trim_connection_routing(entries: Entries, prefix: str = "") -> Entries:
    """Drop account-selection guidance, which does not apply to one OAuth connection.

    Only the shared reference and the shared line that links it are removed. The
    package check rejects any other multi-connection text instead of guessing.
    """
    trimmed: Entries = {}
    for name, data in entries.items():
        if name.startswith(f"{prefix}skills/") and name.endswith(".md"):
            if name.endswith(f"/{ROUTING_REFERENCE}"):
                continue
            data = SHARED_RULES_RE.sub(rb"Follow \1", data)
        trimmed[name] = data
    return trimmed


def attach_icon(entries: Entries, prefix: str, icon: Path) -> None:
    data = icon.read_bytes() if icon.is_file() else b""
    if not data.startswith(ICON_SIGNATURE):
        raise PackageError("--icon must name an existing PNG file")
    attached = False
    for name in PLUGIN_MANIFESTS:
        if prefix + name not in entries:
            continue
        manifest = parse_object(entries[prefix + name], name)
        interface = interface_block(manifest)
        if interface is not None:
            interface.update(composerIcon=f"./{ICON_ENTRY}", logo=f"./{ICON_ENTRY}")
            entries[prefix + name] = _json_bytes(manifest)
            attached = True
    if not attached:
        raise PackageError("no plugin manifest has an interface block for --icon")
    entries[prefix + ICON_ENTRY] = data


def override_plugin_name(entries: Entries, prefix: str, plugin_name: str) -> None:
    """Set one name in every plugin manifest of the package."""
    if len(plugin_name) > MAX_PLUGIN_NAME_LENGTH or not PLUGIN_NAME_RE.fullmatch(plugin_name):
        raise PackageError(
            "--plugin-name must use lowercase letters, digits, and single hyphens or dots "
            f"(1 to {MAX_PLUGIN_NAME_LENGTH} characters)"
        )
    for name in PLUGIN_MANIFESTS:
        if prefix + name in entries:
            manifest = parse_object(entries[prefix + name], name)
            manifest["name"] = plugin_name
            entries[prefix + name] = _json_bytes(manifest)
