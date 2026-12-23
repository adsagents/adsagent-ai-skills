"""Offline checks for a finished OpenAI plugin package."""

from __future__ import annotations

import json
import posixpath
import re
from pathlib import Path, PurePosixPath
from typing import Any

if not __package__:
    from tool_identifiers import tool_like_names
    from validate_public_tool_manifests import (
        ManifestValidationError, load_deprecated_tools, validate_manifest_channel,
    )
else:
    from .tool_identifiers import tool_like_names
    from .validate_public_tool_manifests import (
        ManifestValidationError, load_deprecated_tools, validate_manifest_channel,
    )


ROOT = Path(__file__).resolve().parents[1]
MAX_SKILLS_BYTES = 25 * 1024  # The packaged skills must stay below this size.
MAX_INPUT_BYTES = 20_000_000
PLUGIN_MANIFESTS = ("plugin.json", ".codex-plugin/plugin.json")
MCP_MANIFESTS = ("mcp.json", ".mcp.json")
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".txt"}
LINK_RE = re.compile(r"\]\(<?([^)\s>]+)")
ROUTING_REFERENCE = "connection-routing.md"
# The package has one OAuth connection, so its skills must not teach selecting one.
MULTI_CONNECTION_TERMS = (ROUTING_REFERENCE, "connection_routing_guard", "link_id")

Entries = dict[str, bytes]


class PackageError(ValueError):
    """Raised when a package cannot be built or fails an offline check."""


def parse_object(raw: bytes, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PackageError(f"{label} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise PackageError(f"{label} must be a JSON object")
    return payload


def read_object(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise PackageError(f"file does not exist: {path.name}")
    return parse_object(path.read_bytes(), path.name)


def _channel_auth(channel: str, root: Path) -> dict[str, Any]:
    template = read_object(root / "packaging" / "openai" / channel / "mcp.json")
    (server,) = template["mcpServers"].values()
    return server["extensions"]["com.openai"]["auth"]


def _oauth_server(manifest: dict[str, Any], label: str, url: str) -> tuple[str, dict[str, Any]]:
    servers = manifest.get("mcpServers")
    if not isinstance(servers, dict) or len(servers) != 1:
        raise PackageError(f"{label} must declare exactly one MCP server")
    key, server = next(iter(servers.items()))
    actual = server.get("url") if isinstance(server, dict) else None
    if not key or not isinstance(actual, str) or not actual.startswith("https://"):
        raise PackageError(f"{label} must name an HTTPS server")
    if actual != url:
        host = actual.split("/")[2].split("@")[-1]
        raise PackageError(f"cross-channel URL: {host}")
    if server.get("type") != "streamable-http" or "headers" in server:
        raise PackageError(f"{label} must use streamable HTTP without custom headers")
    try:
        auth = server["extensions"]["com.openai"]["auth"]
    except (KeyError, TypeError) as exc:
        raise PackageError(f"{label} has no OpenAI auth settings") from exc
    if not isinstance(auth, dict) or auth.get("type") != "oauth":
        raise PackageError(f"{label} must use OAuth")
    return key, auth


def _matches_oauth(auth: dict[str, Any], expected: dict[str, Any]) -> bool:
    scopes = auth.get("baseScopes")
    if not isinstance(scopes, list) or not all(isinstance(scope, str) for scope in scopes):
        return False
    return (
        set(scopes) == set(expected["baseScopes"])
        and {**auth, "baseScopes": expected["baseScopes"]} == expected
    )


def package_server(
    entries: Entries, prefix: str, channel: str, root: Path, *, add_missing_resource: bool = False,
) -> tuple[str, str]:
    """Bind the skill dependencies and OAuth resource to one public channel."""
    url = read_object(root / "mcp.json")["mcpServers"][channel]["url"]
    key = None
    for name in MCP_MANIFESTS:
        if prefix + name not in entries:
            continue
        manifest = parse_object(entries[prefix + name], name)
        server_key, auth = _oauth_server(manifest, name, url)
        if key is not None and key != server_key:
            raise PackageError("MCP manifests disagree on the server name")
        key = server_key
        if add_missing_resource and "resource" not in auth:
            auth["resource"] = url
            updated = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
            entries[prefix + name] = updated.encode()
        if auth.get("resource") != url:
            raise PackageError(f"{name} OAuth resource must match the {channel} MCP URL")
        if not _matches_oauth(auth, _channel_auth(channel, root)):
            raise PackageError(f"{name} OAuth settings do not match the public {channel} configuration")
    if key is None:
        raise PackageError("release ZIP has no MCP manifest")
    return key, url


def _available_tools(tools: list[Any], channel: str, *, named: bool) -> frozenset[str]:
    granted = set(_channel_auth(channel, ROOT)["baseScopes"])
    names = set()
    for tool in tools:
        if named and isinstance(tool, str) and tool:
            names.add(tool)
            continue
        if not isinstance(tool, dict) or not isinstance(tool.get("name"), str) or not tool["name"]:
            raise PackageError("invalid public tool entry")
        if tool.get("advertised_by_default", named or channel == "google") is not True:
            continue
        scopes = tool.get("required_oauth_scopes", [])
        if not isinstance(scopes, list) or not all(isinstance(s, str) for s in scopes):
            raise PackageError("invalid OAuth scopes in tool manifest")
        if set(scopes) <= granted:
            names.add(tool["name"])
    return frozenset(names)


def load_profile_tools(path: Path, profile_name: str, channel: str = "meta") -> frozenset[str]:
    """Read a named profile or the channel's public tool manifest."""
    if path.is_file() and path.stat().st_size > MAX_INPUT_BYTES:
        raise PackageError("tool manifest exceeds the size limit")
    payload = read_object(path)
    try:
        declared = validate_manifest_channel(payload, channel)
    except ManifestValidationError as exc:
        raise PackageError(str(exc)) from exc
    named = "profiles" in payload
    tools = None
    if named:
        profiles = payload["profiles"]
        for profile in profiles if isinstance(profiles, list) else []:
            if isinstance(profile, dict) and profile.get("name") == profile_name:
                tools = profile.get("tools")
                break
    elif channel in {"google", "tiktok"} and declared:
        if payload.get("manifest_version") == 1:
            tools = payload.get("tools")
    if isinstance(tools, list) and tools:
        return _available_tools(tools, channel, named=named)
    raise PackageError(f"tool manifest has no usable profile named {profile_name}")


def interface_block(manifest: dict[str, Any]) -> dict[str, Any] | None:
    """Return the OpenAI interface block from either supported manifest layout."""
    extension = (manifest.get("extensions") or {}).get("com.openai")
    holder = extension if isinstance(extension, dict) else manifest
    interface = holder.get("interface")
    return interface if isinstance(interface, dict) else None


def archive_prefix(entries: Entries) -> str:
    """Return the single wrapper directory of an archive, or an empty string."""
    tops = {name.split("/", 1)[0] for name in entries}
    if len(tops) == 1 and all("/" in name for name in entries):
        top = next(iter(tops))
        if top != ".codex-plugin":
            return f"{top}/"
    return ""


def _package_texts(entries: Entries) -> list[str]:
    """Decode every text file; only files without a text suffix may be binary."""
    texts: list[str] = []
    for name, data in sorted(entries.items()):
        try:
            texts.append(data.decode("utf-8"))
        except UnicodeDecodeError as exc:
            if PurePosixPath(name).suffix.lower() in TEXT_SUFFIXES:
                raise PackageError(f"{name} is not UTF-8 text") from exc
    return texts


def _cross_channel_urls(text: str, channel: str, root: Path) -> list[str]:
    servers = read_object(root / "mcp.json")["mcpServers"]
    # The Meta host also serves OAuth and listing pages for all three channels.
    hosts = {
        server["url"].split("/")[2] + ("/mcp" if key == "meta" else "")
        for key, server in servers.items() if key != channel
    }
    return [
        f"cross-channel URL: {host}" for host in sorted(hosts)
        if re.search(r"(?<![\w.-])" + re.escape(host), text, re.IGNORECASE)
    ]


def _check_tools(
    text: str, channel: str, profile: dict[str, Any],
    live_tools: frozenset[str] | None, root: Path,
) -> list[str]:
    contract = read_object(root / "contracts" / "public-tool-references.json")["channels"]
    names = {
        key: {tool["name"] for tool in value["tools"]} for key, value in contract.items()
    }
    foreign = set().union(*(names[key] for key in names if key != channel)) - names[channel]
    deprecated = set(load_deprecated_tools(root))
    listed = set(profile["tools"])

    used = tool_like_names(text)
    leaked = {name for name in used if name in foreign}
    retired = used & deprecated
    # "family_*" wording is fine only when the profile offers part of that family.
    unknown = {
        name for name in used - listed - leaked - retired
        if not (name.endswith("_") and any(tool.startswith(name) for tool in listed))
    }
    problems = [f"cross-channel tool: {name}" for name in sorted(leaked)]
    problems += [f"deprecated tool: {name}" for name in sorted(retired)]
    problems += [
        f"tool is not in the packaging profile: {name}" for name in sorted(unknown)
    ]
    if live_tools is not None:
        problems += [
            f"tool is not in {profile['tool_profile']}: {name}"
            for name in sorted(listed - live_tools)
        ]
    return problems


def _check_links(entries: Entries, prefix: str) -> list[str]:
    """Report skill links that leave the package or name a missing Markdown file."""
    problems: list[str] = []
    for name, data in entries.items():
        if not name.startswith(f"{prefix}skills/") or not name.endswith(".md"):
            continue
        for link in LINK_RE.findall(data.decode("utf-8")):
            target = link.split("#", 1)[0]
            if not target or "://" in target or target.startswith("mailto:"):
                continue
            linked = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
            if linked.startswith(("/", "..")) or not linked.startswith(prefix):
                problems.append(f"link leaves the package in {name}: {link}")
            elif target.endswith(".md") and linked not in entries:
                problems.append(f"broken link in {name}: {link}")
    return problems


def _check_single_connection(entries: Entries, prefix: str) -> list[str]:
    return [
        f"multi-connection guidance in {name}: {term}"
        for name, data in sorted(entries.items())
        if name.startswith(f"{prefix}skills/") and name.endswith(".md")
        for term in MULTI_CONNECTION_TERMS
        if name.endswith(f"/{term}") or term in data.decode("utf-8")
    ]


def _check_files(entries: Entries, prefix: str, profile: dict[str, Any]) -> list[str]:
    problems = [
        f"missing skill: {skill['name']}" for skill in profile["skills"]
        if f"{prefix}skills/{skill['name']}/SKILL.md" not in entries
    ]
    size = sum(
        len(data) for name, data in entries.items() if name.startswith(f"{prefix}skills/")
    )
    if size >= MAX_SKILLS_BYTES:
        problems.append(f"skills use {size} bytes; must be below {MAX_SKILLS_BYTES}")
    problems += _check_links(entries, prefix)
    problems += _check_single_connection(entries, prefix)
    for name in PLUGIN_MANIFESTS:
        if prefix + name not in entries:
            continue
        interface = interface_block(parse_object(entries[prefix + name], name)) or {}
        for key in ("composerIcon", "logo"):
            asset = interface.get(key)
            if isinstance(asset, str) and "://" not in asset:
                if prefix + asset.removeprefix("./") not in entries:
                    problems.append(f"{name} {key} is missing from the archive: {asset}")
    return problems


def validate_entries(
    entries: Entries, channel: str, *,
    live_tools: frozenset[str] | None = None, root: Path = ROOT,
) -> None:
    """Raise PackageError listing every offline problem in a finished package."""
    profile = read_object(root / "packaging" / "openai" / channel / "profile.json")
    prefix = archive_prefix(entries)
    package_server(entries, prefix, channel, root)
    text = "\n".join(_package_texts(entries))
    problems = _check_files(entries, prefix, profile)
    problems += _cross_channel_urls(text, channel, root)
    problems += _check_tools(text, channel, profile, live_tools, root)
    if problems:
        raise PackageError("; ".join(problems))
