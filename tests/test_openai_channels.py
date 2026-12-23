"""Verify the ZIPs clients install, including their OAuth resource boundaries."""

import json
import re
import zipfile
from pathlib import Path

import pytest

from scripts import build_openai_plugin_zip as builder
from scripts import openai_package_checks as checks
from scripts.tool_identifiers import IDENTIFIER_RE, tool_like_names


CHANNELS = {
    "meta": ("adsagent", "https://adsagent.md/mcp/v2", "AdsAgent", "1.1.0"),
    "google": ("adsagent-google-ads", "https://google.adsagent.md/mcp", "AdsAgent for Google Ads", "1.0.0"),
    "tiktok": ("adsagent-tiktok-ads", "https://tiktok.adsagent.md/mcp", "AdsAgent for TikTok Ads", "1.0.0"),
}
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("channel", CHANNELS)
def test_channel_zip(tmp_path: Path, channel: str) -> None:
    key, url, display_name, version = CHANNELS[channel]
    out = tmp_path / "plugin.zip"
    args = ["--channel", channel, "--out", str(out)]
    assert builder.main(args) == 0
    first = out.read_bytes()
    assert builder.main(args) == 0
    assert out.read_bytes() == first
    with zipfile.ZipFile(out) as archive:
        assert archive.testzip() is None
        files = {path: archive.read(path).decode() for path in archive.namelist()}

    plugin = json.loads(files["plugin.json"])
    assert plugin["name"] == ("app-6a6319975aa88191b9d07c955b85c35a" if channel == "meta" else key)
    assert plugin["version"] == version
    assert plugin["repository"] == "https://github.com/adsagents/adsagent-ai-skills"
    assert plugin["author"]["email"] == "support@adsagent.md"
    assert plugin["license"] == "MIT"
    assert "MIT License" in files["LICENSE"]
    extension = plugin["extensions"]["com.openai"]
    interface = extension["interface"]
    assert interface["displayName"] == display_name
    assert interface["longDescription"] == plugin["description"]
    assert len(interface["defaultPrompt"]) == 3
    assert not {"logo", "composerIcon"} & interface.keys()
    assert extension["publication"]["release_notes"]
    cases = extension["review"]["test_cases"]
    assert len(cases["positive"]) == 5 and len(cases["negative"]) == 3

    servers = json.loads(files["mcp.json"])["mcpServers"]
    assert set(servers) == {key}
    assert servers[key]["type"] == "streamable-http"
    assert servers[key]["url"] == url
    assert servers[key]["extensions"]["com.openai"]["auth"] == {
        "type": "oauth",
        "authorizationUrl": "https://adsagent.md/oauth/authorize",
        "tokenUrl": "https://adsagent.md/oauth/token",
        "registrationUrl": "https://adsagent.md/oauth/register",
        "resource": url,
        "client": {"mode": "dcr"},
        "baseScopes": ["mcp", "mcp.optimize.write"],
    }
    expected = {"plugin.json", "mcp.json", "LICENSE"}
    for role, reference in (
        ("insights", "insights-visual-guide.md"),
        ("change-draft", "approval-card-guide.md"),
        ("approval-status", None),
    ):
        base = f"skills/{channel}-{role}"
        expected.update({f"{base}/SKILL.md", f"{base}/agents/openai.yaml"})
        body = files[f"{base}/SKILL.md"]
        assert body.startswith(f"---\nname: {channel}-{role}\ndescription: ")
        if reference:
            expected.add(f"{base}/references/{reference}")
            assert f"](references/{reference})" in body
        agent = files[f"{base}/agents/openai.yaml"]
        assert f'value: "{key}"' in agent and f'url: "{url}"' in agent
        assert 'transport: "streamable_http"' in agent
        if channel != "meta":
            assert 'display_name: "' in agent and 'short_description: "' in agent
            assert "allow_implicit_invocation: true" in agent
    assert files.keys() == expected


@pytest.mark.parametrize("channel", CHANNELS)
def test_only_public_content_ships(channel: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from validate_tri_channel_pack import PUBLIC_SAFETY_PATTERNS

    entries = builder.build_standalone(channel)
    text = "\n".join(f"{name}\n{data.decode()}" for name, data in entries.items())
    for rule in PUBLIC_SAFETY_PATTERNS.values():
        assert not rule.search(text)
    assert not re.search(r'(?<![:/\w])/(?:[\w.-]+/)+|file://|[A-Za-z]:\\', text)
    assert not re.search(r'\b(?:[a-z]+-adsagent|adsagent-(?!ai-skills|google-ads|tiktok-ads)[a-z-]+)\b', text)
    assert set(re.findall(r'https?://([^/\s"]+)', text)) == {
        "agent-plugins.org", "adsagent.md", "github.com", CHANNELS[channel][1].split("/")[2],
    }
    assert not re.search(r"(?i)\b(?:authorization|client_secret|access_token)\s*[\"']?\s*:", text)
    assert set(re.findall(r"[\w.+-]+@[\w.-]+", text)) == {"support@adsagent.md"}
    for term in checks.MULTI_CONNECTION_TERMS:
        assert term not in text


@pytest.mark.parametrize("channel", ["google", "tiktok"])
def test_tool_profile_matches_the_shared_guides_and_review_examples(channel: str) -> None:
    source = ROOT / "packaging" / "openai" / channel
    profile = json.loads((source / "profile.json").read_bytes())
    entries = builder.build_standalone(channel)
    for skill in profile["skills"]:
        base = f"skills/{skill['name']}"
        body = entries[f"{base}/SKILL.md"].decode().split("---\n\n", 1)[1]
        assert body.replace("](references/", "](") == (ROOT / skill["body"]).read_text()
        for path in skill["references"]:
            assert entries[f"{base}/references/{Path(path).name}"] == (ROOT / path).read_bytes()
    tools = set(profile["tools"])
    markdown = "\n".join(data.decode() for path, data in entries.items() if path.endswith(".md"))
    assert set(IDENTIFIER_RE.findall(markdown)) == tools
    assert tools == tool_like_names("\n".join(data.decode() for data in entries.values()))
    contract = json.loads((ROOT / "contracts/public-tool-references.json").read_bytes())
    assert tools <= {row["name"] for row in contract["channels"][channel]["tools"]}
    cases = json.loads(entries["plugin.json"])["extensions"]["com.openai"]["review"]["test_cases"]
    for case in cases["positive"]:
        assert {name.strip() for name in case["tools_triggered"].split(",")} <= tools


def test_saved_google_proposals_check_test_accounts_before_confirmation() -> None:
    entries = builder.build_standalone("google")
    body = entries["skills/google-approval-status/SKILL.md"].decode()
    before_confirm, confirm, _ = body.partition("`approval_plan_confirm`")
    assert confirm and "`google_ads_accounts_list`" in before_confirm
    assert "single drafts and combined plans" in before_confirm
    assert "marked as a test account" in before_confirm and "unsubmitted" in before_confirm


def test_tiktok_draft_resolves_the_target_before_reading_settings() -> None:
    entries = builder.build_standalone("tiktok")
    body = entries["skills/tiktok-change-draft/SKILL.md"].decode()
    resolve, read, _ = body.partition("`overview_get_live_configs`")
    assert read and "name lookup" in resolve and "exact ID" in resolve


@pytest.mark.parametrize("channel", ["google", "tiktok"])
def test_overview_guides_require_complete_results(channel: str) -> None:
    entries = builder.build_standalone(channel)
    body = entries[f"skills/{channel}-insights/SKILL.md"].decode()
    assert "`meta.complete=true`" in body and "incomplete" in body


@pytest.mark.parametrize("channel", CHANNELS)
@pytest.mark.parametrize("resource", [None, "https://example.org/mcp"])
def test_missing_or_foreign_resource_is_rejected(channel: str, resource: str | None) -> None:
    entries = builder.build_standalone(channel)
    payload = json.loads(entries["mcp.json"])
    server = payload["mcpServers"][CHANNELS[channel][0]]
    auth = server["extensions"]["com.openai"]["auth"]
    if resource is None:
        del auth["resource"]
    else:
        auth["resource"] = resource
    entries["mcp.json"] = json.dumps(payload).encode()
    with pytest.raises(checks.PackageError, match="resource"):
        checks.validate_entries(entries, channel)


@pytest.mark.parametrize("channel", ["google", "tiktok"])
def test_shared_oauth_host_does_not_allow_the_meta_endpoint(channel: str) -> None:
    entries = builder.build_standalone(channel)
    checks.validate_entries(entries, channel)
    entries[f"skills/{channel}-insights/SKILL.md"] += b"Open https://adsagent.md/mcp/v2"
    with pytest.raises(checks.PackageError, match="cross-channel URL"):
        checks.validate_entries(entries, channel)


@pytest.mark.parametrize("channel", CHANNELS)
@pytest.mark.parametrize("prefix", ["", "wrapped/"])
def test_merge_binds_legacy_oauth_to_the_same_server(tmp_path: Path, channel: str, prefix: str) -> None:
    key, url, *_ = CHANNELS[channel]
    entries = builder.build_standalone(channel)
    mcp = json.loads(entries.pop("mcp.json"))
    server = mcp["mcpServers"].pop(key)
    del server["extensions"]["com.openai"]["auth"]["resource"]
    mcp["mcpServers"]["custom-key"] = server
    entries[".mcp.json"] = json.dumps(mcp).encode()
    entries = {prefix + name: data for name, data in entries.items()}
    release, out = tmp_path / "release.zip", tmp_path / "out.zip"
    release.write_bytes(builder.pack(entries))
    args = ["--channel", channel, "--merge-release-zip", str(release), "--out", str(out)]
    assert builder.main(args) == 0
    result = builder.read_archive(out.read_bytes())
    assert result[prefix + "mcp.json"] == result[prefix + ".mcp.json"]
    merged = json.loads(result[prefix + "mcp.json"])["mcpServers"]["custom-key"]
    assert merged["extensions"]["com.openai"]["auth"]["resource"] == url
    assert b'value: "custom-key"' in result[f"{prefix}skills/{channel}-insights/agents/openai.yaml"]
    assert release.read_bytes() == builder.pack(entries)


@pytest.mark.parametrize(("channel", "key", "value"), [
    ("google", "platform", "google"),
    ("google", "channel", "google_ads"),
    ("google", "platform", "google-ads"),
    ("tiktok", "platform", "tiktok"),
    ("tiktok", "channel", "tiktok"),
])
def test_public_manifest_excludes_hidden_or_unavailable_tools(
    tmp_path: Path, channel: str, key: str, value: str, capsys: pytest.CaptureFixture[str],
) -> None:
    profile = json.loads((ROOT / "packaging/openai" / channel / "profile.json").read_bytes())
    tools = [{"name": name, "required_oauth_scopes": ["mcp"]} for name in profile["tools"]]
    if channel == "tiktok":
        for tool in tools:
            tool["advertised_by_default"] = True
    manifest = {key: value, "manifest_version": 1, "tools": tools}
    path, out = tmp_path / "tools.json", tmp_path / "plugin.zip"
    args = ["--channel", channel, "--out", str(out), "--tool-manifest", str(path)]
    path.write_text(json.dumps(manifest))
    assert builder.main(args) == 0
    out.unlink()

    tools[0]["required_oauth_scopes"] = ["mcp", "extra"]
    tools[1]["advertised_by_default"] = False
    path.write_text(json.dumps(manifest))
    assert builder.main(args) == 1
    error = capsys.readouterr().err
    assert tools[0]["name"] in error and tools[1]["name"] in error
    assert not out.exists()


@pytest.mark.parametrize("channel", ["google", "tiktok"])
@pytest.mark.parametrize("key", ["platform", "channel", "both"])
def test_named_profile_must_match_the_selected_channel(tmp_path: Path, channel: str, key: str) -> None:
    payload = {
        "profiles": [{"name": "default", "tools": ["setup_get_status"]}],
    }
    if key == "both":
        payload.update(platform=channel, channel="meta")
    else:
        payload[key] = "meta"
    path = tmp_path / "tools.json"
    path.write_text(json.dumps(payload))
    with pytest.raises(checks.PackageError, match=channel):
        checks.load_profile_tools(path, "default", channel)


@pytest.mark.parametrize("channel", CHANNELS)
def test_merge_checks_both_server_manifests_before_writing(tmp_path: Path, channel: str) -> None:
    entries = builder.build_standalone(channel)
    second = json.loads(entries["mcp.json"])
    server = second["mcpServers"][CHANNELS[channel][0]]
    server["extensions"]["com.openai"]["auth"]["resource"] = "https://example.org/mcp"
    entries[".mcp.json"] = json.dumps(second).encode()
    release, out = tmp_path / "release.zip", tmp_path / "out.zip"
    release.write_bytes(builder.pack(entries))
    args = ["--channel", channel, "--merge-release-zip", str(release), "--out", str(out)]
    assert builder.main(args) == 1
    assert not out.exists()


@pytest.mark.parametrize("field", ["authorizationUrl", "registrationUrl", "tokenUrl"])
def test_release_cannot_redirect_oauth(field: str) -> None:
    entries = builder.build_standalone("google")
    payload = json.loads(entries["mcp.json"])
    server = payload["mcpServers"][CHANNELS["google"][0]]
    server["extensions"]["com.openai"]["auth"][field] = "https://example.org/oauth"
    entries["mcp.json"] = json.dumps(payload).encode()
    with pytest.raises(checks.PackageError, match="OAuth"):
        builder.merge_release(entries, "google")


@pytest.mark.parametrize("channel", CHANNELS)
def test_release_preserves_equivalent_oauth_scopes(channel: str) -> None:
    entries = builder.build_standalone(channel)
    payload = json.loads(entries["mcp.json"])
    server = payload["mcpServers"][CHANNELS[channel][0]]
    server["extensions"]["com.openai"]["auth"]["baseScopes"].reverse()
    entries["mcp.json"] = json.dumps(payload).encode()
    assert builder.merge_release(entries, channel)["mcp.json"] == entries["mcp.json"]


@pytest.mark.parametrize("scopes", [None, "mcp", ["mcp"], ["mcp", "mcp.optimize.write", "extra"], [{}]])
def test_release_rejects_changed_or_malformed_scopes(scopes: object) -> None:
    entries = builder.build_standalone("tiktok")
    payload = json.loads(entries["mcp.json"])
    server = payload["mcpServers"][CHANNELS["tiktok"][0]]
    server["extensions"]["com.openai"]["auth"]["baseScopes"] = scopes
    entries["mcp.json"] = json.dumps(payload).encode()
    with pytest.raises(checks.PackageError, match="OAuth"):
        builder.merge_release(entries, "tiktok")
