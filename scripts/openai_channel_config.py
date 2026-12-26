"""Public channel settings that an OpenAI plugin package must match."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

if not __package__:
    from validate_public_tool_manifests import ManifestValidationError, validate_manifest_channel
else:
    from .validate_public_tool_manifests import ManifestValidationError, validate_manifest_channel


ROOT = Path(__file__).resolve().parents[1]
MAX_INPUT_BYTES = 20_000_000
MCP_MANIFESTS = ("mcp.json", ".mcp.json")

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
