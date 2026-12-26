"""Plugin, marketplace, release, and MCP manifest checks for the skill pack."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tri_channel_checks import fail

Reader = Callable[[str], str]


def check_version_references(read: Reader, version: str) -> None:
    """Fail when a public document names another contract version."""
    current_version_references = {
        "README.md": f"Current contract version: `{version}`.",
        "submissions/claude-plugin-directory/SUBMIT.md": (
            f"| Version | See root `VERSION` (currently `{version}`) |"
        ),
    }
    for path, expected_reference in current_version_references.items():
        if expected_reference not in read(path):
            fail(f"{path} current version does not match VERSION")


def check_plugin_manifests(
    read: Reader, version: str, marketplace_source: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Check the plugin and marketplace manifests and return both."""
    plugin = json.loads(read(".claude-plugin/plugin.json"))
    marketplace = json.loads(read(".claude-plugin/marketplace.json"))
    if plugin.get("privacyPolicyUrl") != "https://adsagent.md/privacy":
        fail("plugin.json must link the hosted AdsAgent privacy policy")
    if plugin.get("version") != version:
        fail(f"plugin.json version is {plugin.get('version')}, expected {version}")
    if marketplace.get("metadata", {}).get("version") != version:
        fail("marketplace metadata version mismatch")
    marketplace_plugins = marketplace.get("plugins", [])
    if len(marketplace_plugins) != 1:
        fail("marketplace must list exactly the adsagent plugin")
    marketplace_plugin = marketplace_plugins[0]
    if marketplace_plugin.get("name") != "adsagent":
        fail("marketplace plugin name must stay adsagent")
    if marketplace_plugin.get("source") != marketplace_source:
        fail(f"marketplace plugin source must be {marketplace_source}")
    if marketplace_plugin.get("version") != version:
        fail("marketplace plugin version mismatch")
    return plugin, marketplace


def check_release_manifest(read: Reader, version: str) -> None:
    """Fail unless the release manifest is exactly the public release identity."""
    release_manifest = json.loads(read("release-manifest.json"))
    expected_release_manifest = {
        "schema_version": 1,
        "package": "adsagent-ai-skills",
        "repository": "adsagents/adsagent-ai-skills",
        "version": version,
        "tag": f"v{version}",
        "release_url": (
            "https://github.com/adsagents/adsagent-ai-skills/releases/tag/"
            f"v{version}"
        ),
    }
    if release_manifest != expected_release_manifest:
        fail("release-manifest.json does not match the public release identity")


def check_required_files(root: Path) -> None:
    """Fail when a file every release ships is missing."""
    reminder_helper = root / "scripts" / "update_reminder.py"
    if not reminder_helper.exists():
        fail("missing scripts/update_reminder.py")
    if not (root / "NOTICE.md").exists():
        fail("missing NOTICE.md")


def check_mcp_config(root: Path) -> dict[str, Any]:
    """Check the hosted MCP servers in .mcp.json and return the config."""
    mcp_path = root / ".mcp.json"
    if not mcp_path.exists():
        fail("missing .mcp.json")
    mcp = json.loads(mcp_path.read_text(encoding="utf-8"))
    mcp_servers = mcp.get("mcpServers", {})
    expected_mcp = {
        "meta": {"type": "http", "url": "https://adsagent.md/mcp/v2"},
        "google": {"type": "http", "url": "https://google.adsagent.md/mcp"},
        "tiktok": {"type": "http", "url": "https://tiktok.adsagent.md/mcp"},
    }
    if mcp_servers != expected_mcp:
        fail(".mcp.json does not match the public OAuth HTTP MCP contract")
    for name, config in mcp_servers.items():
        if "headers" in config or "Authorization" in json.dumps(config):
            fail(f".mcp.json server {name} must not embed bearer headers")
    return mcp


def check_cursor_plugin(root: Path, version: str, logo_url: str, mcp: dict[str, Any]) -> None:
    """Check the Cursor manifest and its copy of the MCP config."""
    cursor_plugin_path = root / ".cursor-plugin" / "plugin.json"
    if not cursor_plugin_path.exists():
        fail("missing .cursor-plugin/plugin.json")
    cursor_plugin = json.loads(cursor_plugin_path.read_text(encoding="utf-8"))
    if cursor_plugin.get("name") != "adsagent":
        fail(".cursor-plugin/plugin.json name must be adsagent")
    if cursor_plugin.get("version") != version:
        fail(
            ".cursor-plugin/plugin.json version is "
            f"{cursor_plugin.get('version')}, expected {version}"
        )
    if cursor_plugin.get("mcpServers") != "./mcp.json":
        fail(".cursor-plugin/plugin.json must set mcpServers to ./mcp.json")

    mcp_public_path = root / "mcp.json"
    if not mcp_public_path.exists():
        fail("missing mcp.json")
    mcp_public = json.loads(mcp_public_path.read_text(encoding="utf-8"))
    if mcp_public != mcp:
        fail("mcp.json must match .mcp.json")

    if cursor_plugin.get("logo") != logo_url:
        fail(
            ".cursor-plugin/plugin.json logo must be the public AdsAgent image "
            f"URL {logo_url}"
        )


def check_retired_files(root: Path) -> None:
    """Fail when a file that was moved out of this repository is back."""
    if (root / "assets" / ("logo." + "png")).exists():
        fail("repository must not ship the old Cursor logo file")
    if (root / "plugin").exists():
        fail("plugin/ must not exist; directory review scans the repository root")
    if (root / "scripts" / ("check_drift." + "py")).exists():
        fail("the drift checker must not live in this repository")
    if (root / "scripts" / ("validate_release_manifest_" + "tag.py")).exists():
        fail("the release-tag checker must not live in this repository")
    if (root / "scripts" / ("sync_claude_plugin_tree." + "py")).exists():
        fail("the generated plugin tree sync must not live in this repository")


def check_plugin_listing(
    plugin: dict[str, Any], marketplace: dict[str, Any], required_skills: set[str]
) -> None:
    """Check the manifest names and that the plugin lists every required skill."""
    if plugin.get("name") != "adsagent":
        fail("plugin.json name must be adsagent")
    if marketplace.get("name") != "adsagent":
        fail("marketplace.json name must be adsagent")

    listed_skills = {Path(entry).name for entry in plugin.get("skills", [])}
    missing_listed = sorted(required_skills - listed_skills)
    if missing_listed:
        fail(f"plugin.json missing skills: {', '.join(missing_listed)}")
