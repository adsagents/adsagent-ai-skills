#!/usr/bin/env python3
"""Build and check an OpenAI plugin ZIP from this repository's shared skills.

Standalone package:
    build_openai_plugin_zip.py --channel {meta,google,tiktok} --out plugin.zip [--icon FILE]

Update the skills inside a release ZIP downloaded from the developer portal:
    build_openai_plugin_zip.py --channel meta --merge-release-zip in.zip --out out.zip

Skill text comes from skills/. Only packaging metadata lives in packaging/openai/.
Nothing is written unless the finished archive passes every offline check.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import sys
import zipfile
from pathlib import Path

# This module also exposes the constants and helpers of openai_package_content.
if not __package__:
    from openai_package_checks import (
        MAX_INPUT_BYTES, PLUGIN_MANIFESTS, ROOT, ROUTING_REFERENCE, Entries, PackageError,
        archive_prefix, interface_block, load_profile_tools, package_server, parse_object,
        read_object, validate_entries,
    )
    from openai_package_content import (
        ICON_ENTRY, ICON_SIGNATURE, MAX_PLUGIN_NAME_LENGTH, PLUGIN_NAME_RE, SHARED_RULES_RE,
        _json_bytes, attach_icon, override_plugin_name, render_skills, trim_connection_routing,
    )
    from validate_public_tool_manifests import CHANNELS, ManifestValidationError
else:
    from .openai_package_checks import (
        MAX_INPUT_BYTES, PLUGIN_MANIFESTS, ROOT, ROUTING_REFERENCE, Entries, PackageError,
        archive_prefix, interface_block, load_profile_tools, package_server, parse_object,
        read_object, validate_entries,
    )
    from .openai_package_content import (
        ICON_ENTRY, ICON_SIGNATURE, MAX_PLUGIN_NAME_LENGTH, PLUGIN_NAME_RE, SHARED_RULES_RE,
        _json_bytes, attach_icon, override_plugin_name, render_skills, trim_connection_routing,
    )
    from .validate_public_tool_manifests import CHANNELS, ManifestValidationError


def build_standalone(channel: str, root: Path = ROOT) -> Entries:
    source = root / "packaging" / "openai" / channel
    mcp = (source / "mcp.json").read_bytes()
    entries = {
        "plugin.json": (source / "plugin.json").read_bytes(),
        "mcp.json": mcp,
        "LICENSE": (root / "LICENSE").read_bytes(),
    }
    server = package_server(entries, "", channel, root)
    entries.update(render_skills(read_object(source / "profile.json"), server, root))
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
    replaced = tuple(f"{prefix}skills/{skill['name']}/" for skill in profile["skills"])
    merged = {
        name: data for name, data in entries.items() if not name.startswith(replaced)
    }
    server = package_server(merged, prefix, channel, root, add_missing_resource=True)
    if "plugin.json" in present and prefix + "mcp.json" not in merged:
        merged[prefix + "mcp.json"] = merged[prefix + ".mcp.json"]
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
        live_tools = load_profile_tools(args.tool_manifest, profile["tool_profile"], args.channel)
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
