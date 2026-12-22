#!/usr/bin/env python3
"""Build and check an OpenAI plugin ZIP from this repository's shared skills.

Standalone package:
    build_openai_plugin_zip.py --channel meta --out plugin.zip [--icon FILE]

Update the skills inside a release ZIP downloaded from the developer portal:
    build_openai_plugin_zip.py --channel meta --merge-release-zip in.zip --out out.zip

Skill text comes from skills/. Only packaging metadata lives in packaging/openai/.
Nothing is written unless the finished archive passes every offline check.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

try:
    from openai_package_checks import (
        MAX_INPUT_BYTES, PLUGIN_MANIFESTS, ROOT, ROUTING_REFERENCE, Entries, PackageError,
        archive_prefix, interface_block, load_profile_tools, parse_object, read_object,
        validate_entries,
    )
    from validate_public_tool_manifests import ManifestValidationError
except ModuleNotFoundError:  # Imported as scripts.build_openai_plugin_zip.
    from scripts.openai_package_checks import (
        MAX_INPUT_BYTES, PLUGIN_MANIFESTS, ROOT, ROUTING_REFERENCE, Entries, PackageError,
        archive_prefix, interface_block, load_profile_tools, parse_object, read_object,
        validate_entries,
    )
    from scripts.validate_public_tool_manifests import ManifestValidationError


CHANNELS = ("meta",)
MCP_MANIFESTS = ("mcp.json", ".mcp.json")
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


def _server(raw: bytes, label: str) -> tuple[str, str]:
    """Return the key and URL of the single MCP server a package declares."""
    servers = parse_object(raw, label).get("mcpServers")
    if not isinstance(servers, dict) or len(servers) != 1:
        raise PackageError(f"{label} must declare exactly one MCP server")
    key, server = next(iter(servers.items()))
    url = server.get("url") if isinstance(server, dict) else None
    if not isinstance(url, str) or not url.startswith("https://"):
        raise PackageError(f"{label} server must use an https URL")
    return key, url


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
        entries[f"{base}/agents/openai.yaml"] = (
            "dependencies:\n  tools:\n"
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


def build_standalone(channel: str, root: Path = ROOT) -> Entries:
    source = root / "packaging" / "openai" / channel
    mcp = (source / "mcp.json").read_bytes()
    entries = {
        "plugin.json": (source / "plugin.json").read_bytes(),
        "mcp.json": mcp,
        "LICENSE": (root / "LICENSE").read_bytes(),
    }
    entries.update(
        render_skills(read_object(source / "profile.json"), _server(mcp, "mcp.json"), root)
    )
    return trim_connection_routing(entries)


def read_archive(raw: bytes) -> Entries:
    """Read a ZIP into memory, dropping desktop metadata and rejecting unsafe names."""
    entries: Entries = {}
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            files = [info for info in archive.infolist() if not info.is_dir()]
            if sum(info.file_size for info in files) > MAX_INPUT_BYTES:
                raise PackageError("archive exceeds the size limit")
            for info in files:
                name = info.filename
                if name.startswith("__MACOSX/") or name.endswith(".DS_Store"):
                    continue
                if name.startswith("/") or "\\" in name or ".." in name.split("/"):
                    raise PackageError(f"archive has an unsafe entry name: {name}")
                if name in entries:
                    raise PackageError(f"archive has a duplicate entry: {name}")
                entries[name] = archive.read(info)
    except zipfile.BadZipFile as exc:
        raise PackageError(f"not a readable ZIP archive: {exc}") from exc
    return entries


def merge_release(entries: Entries, channel: str, root: Path = ROOT) -> Entries:
    """Refresh skills and version, keeping the release's server, OAuth, and assets."""
    source = root / "packaging" / "openai" / channel
    profile = read_object(source / "profile.json")
    template = read_object(source / "plugin.json")
    prefix = archive_prefix(entries)
    present = [name for name in PLUGIN_MANIFESTS if prefix + name in entries]
    if not present:
        raise PackageError("release ZIP has no plugin manifest")
    server_name = next((name for name in MCP_MANIFESTS if prefix + name in entries), None)
    if server_name is None:
        raise PackageError("release ZIP has no MCP manifest")
    server = _server(entries[prefix + server_name], server_name)

    replaced = tuple(f"{prefix}skills/{skill['name']}/" for skill in profile["skills"])
    merged = {
        name: data for name, data in entries.items() if not name.startswith(replaced)
    }
    notes = template["extensions"]["com.openai"]["publication"]["release_notes"]
    for name in present:
        manifest = parse_object(merged[prefix + name], name)
        manifest["version"] = template["version"]
        if name.startswith(".codex-plugin/"):
            manifest.setdefault("skills", "./skills/")
        extension = (manifest.get("extensions") or {}).get("com.openai")
        if isinstance(extension, dict):
            extension.setdefault("publication", {})["release_notes"] = notes
        merged[prefix + name] = _json_bytes(manifest)
    for name, data in render_skills(profile, server, root).items():
        merged[prefix + name] = data
    return trim_connection_routing(merged, prefix)


def pack(entries: Entries) -> bytes:
    """Write a byte-reproducible ZIP."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, entries[name])
    return buffer.getvalue()


def build(args: argparse.Namespace) -> bytes:
    release: Path | None = args.merge_release_zip
    if release is None:
        entries = build_standalone(args.channel)
    else:
        if not release.is_file():
            raise PackageError(f"release ZIP does not exist: {release}")
        if args.out.resolve() == release.resolve():
            raise PackageError("--out must differ from --merge-release-zip")
        entries = merge_release(read_archive(release.read_bytes()), args.channel)
    if args.plugin_name is not None:
        override_plugin_name(entries, archive_prefix(entries), args.plugin_name)
    if args.icon is not None:
        attach_icon(entries, archive_prefix(entries), args.icon)
    live_tools = None
    if args.tool_manifest is not None:
        profile = read_object(ROOT / "packaging" / "openai" / args.channel / "profile.json")
        live_tools = load_profile_tools(args.tool_manifest, profile["tool_profile"])
    raw = pack(entries)
    validate_entries(read_archive(raw), args.channel, live_tools=live_tools)
    return raw


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and check an OpenAI plugin ZIP.")
    parser.add_argument("--channel", choices=CHANNELS, default="meta")
    parser.add_argument("--out", type=Path, required=True, metavar="ZIP")
    parser.add_argument("--merge-release-zip", type=Path, metavar="ZIP",
                        help="refresh the skills inside this downloaded release ZIP")
    parser.add_argument("--plugin-name", metavar="NAME",
                        help="replace the plugin name in the packaged manifests")
    parser.add_argument("--icon", type=Path, metavar="FILE", help="PNG icon to include")
    parser.add_argument("--tool-manifest", type=Path, metavar="JSON",
                        help="also check every tool against this generated tool reference")
    args = parser.parse_args(argv)
    try:
        raw = build(args)
        args.out.write_bytes(raw)
    except (PackageError, ManifestValidationError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    digest = hashlib.sha256(raw).hexdigest()
    print(f"PASS: wrote {args.out} ({len(raw)} bytes, sha256={digest})")
    if args.icon is None and args.merge_release_zip is None:
        print("NOTE: built without an icon; pass --icon to include one")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
