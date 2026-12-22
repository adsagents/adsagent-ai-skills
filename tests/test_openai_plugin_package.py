"""Tests for the OpenAI plugin package builder."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from scripts import build_openai_plugin_zip as builder
from scripts import openai_package_checks as checks
from scripts.tool_identifiers import tool_like_names


ROOT = Path(__file__).resolve().parents[1]
PROFILE = json.loads(
    (ROOT / "packaging/openai/meta/profile.json").read_text(encoding="utf-8")
)
SKILL_NAMES = {"meta-insights", "meta-change-draft", "meta-approval-status"}
INSIGHTS = "skills/meta-insights/SKILL.md"
ICON_BYTES = builder.ICON_SIGNATURE + b"test-icon"


def _read_zip(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def _write_zip(path: Path, entries: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return path


def _icon(tmp_path: Path) -> Path:
    path = tmp_path / "icon-file"
    path.write_bytes(ICON_BYTES)
    return path


def _tool_manifest(tmp_path: Path, tools: list[str]) -> Path:
    path = tmp_path / "tools.json"
    payload = {
        "profiles": [
            {"name": "another_profile", "tools": [{"name": "diagnosis_run"}]},
            {"name": PROFILE["tool_profile"], "tools": [{"name": n} for n in tools]},
        ]
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _release(prefix: str = "") -> dict[str, bytes]:
    """A downloaded release with its own server key, OAuth block, and old skill."""
    manifest = {
        "name": "adsagent",
        "version": "1.0.2",
        "extensions": {
            "com.openai": {
                "interface": {"displayName": "AdsAgent", "logo": "./assets/live-logo"},
                "review": {"note": "keep"},
            }
        },
    }
    mcp = {
        "mcpServers": {
            "live-key": {
                "url": "https://adsagent.md/mcp/v2",
                "extensions": {"com.openai": {"auth": {"type": "oauth"}}},
            }
        }
    }
    legacy = {"name": "adsagent", "version": "1.0.2"}
    entries = {
        "plugin.json": json.dumps(manifest).encode(),
        ".codex-plugin/plugin.json": json.dumps(legacy).encode(),
        "mcp.json": json.dumps(mcp).encode(),
        "assets/live-logo": b"\x89logo\xff",
        "skills/meta-insights/SKILL.md": b"old text",
        "skills/meta-insights/references/stale.md": b"stale",
    }
    return {prefix + name: data for name, data in entries.items()}


def _packaged_with(extra: str) -> dict[str, bytes]:
    entries = builder.build_standalone("meta")
    entries[INSIGHTS] += extra.encode()
    return entries


def test_standalone_package_uses_the_shared_skill_text(tmp_path: Path) -> None:
    out = tmp_path / "plugin.zip"

    assert builder.main(["--channel", "meta", "--out", str(out)]) == 0

    entries = _read_zip(out)
    assert {n.split("/")[1] for n in entries if n.startswith("skills/")} == SKILL_NAMES
    for skill in PROFILE["skills"]:
        text = entries[f"skills/{skill['name']}/SKILL.md"].decode()
        assert text.startswith(f"---\nname: {skill['name']}\ndescription: ")
        shared = (ROOT / skill["body"]).read_text(encoding="utf-8")
        assert text.split("---\n\n", 1)[1].replace("](references/", "](") == shared
        for reference in skill["references"]:
            packaged = f"skills/{skill['name']}/references/{Path(reference).name}"
            assert entries[packaged] == (ROOT / reference).read_bytes()
    dependency = entries["skills/meta-insights/agents/openai.yaml"].decode()
    assert 'value: "adsagent"' in dependency
    assert 'url: "https://adsagent.md/mcp/v2"' in dependency


def test_packaged_metadata_matches_the_published_listing(tmp_path: Path) -> None:
    out = tmp_path / "plugin.zip"

    assert builder.main(["--out", str(out)]) == 0

    packaged = _read_zip(out)["plugin.json"]
    assert packaged == (ROOT / "packaging/openai/meta/plugin.json").read_bytes()
    manifest = json.loads(packaged)
    interface = manifest["extensions"]["com.openai"]["interface"]
    description = (
        "AdsAgent helps advertising operators inspect Meta performance, manage reusable "
        "launch templates, prepare campaign changes, and execute explicitly confirmed Meta "
        "advertising actions through ChatGPT. OAuth connects to the operator's own AdsAgent "
        "workspace; advertising delivery changes require explicit confirmation, and "
        "workspace templates and settings can be edited directly at the user's request. "
        "AdsAgent never asks for health, payment-card, government-ID, or biometric data."
    )
    assert manifest["name"] == "app-6a6319975aa88191b9d07c955b85c35a"
    assert manifest["description"] == description
    assert manifest["homepage"] == "https://adsagent.md/"
    assert manifest["author"] == {
        "name": "Adsagents LLC",
        "email": "support@adsagent.md",
        "url": "https://adsagent.md/",
    }
    assert interface["developerName"] == "Adsagents LLC"
    assert interface["websiteURL"] == "https://adsagent.md/"
    assert interface["shortDescription"] == "Manage Meta ads safely"
    assert interface["longDescription"] == description
    assert interface["capabilities"] == []
    assert interface["defaultPrompt"] == [
        "Show Meta account-level performance for my selected product over the last 7 "
        "completed days.",
        "Diagnose why my selected Meta product is not delivering and recommend safe next "
        "steps.",
        "Prepare a paused Meta campaign from my template and creatives, then wait for my "
        "approval before creating it.",
    ]


@pytest.mark.parametrize("name", ["a", "adsagent-test-2", "adsagent.meta", "a" * 64])
def test_plugin_name_override_changes_only_the_name(tmp_path: Path, name: str) -> None:
    default, renamed = tmp_path / "default.zip", tmp_path / "renamed.zip"

    assert builder.main(["--out", str(default)]) == 0
    assert builder.main(["--out", str(renamed), "--plugin-name", name]) == 0

    before, after = _read_zip(default), _read_zip(renamed)
    expected = json.loads(before.pop("plugin.json"))
    expected["name"] = name
    assert json.loads(after.pop("plugin.json")) == expected
    assert after == before


@pytest.mark.parametrize("prefix", ["", "adsagent/"])
@pytest.mark.parametrize(
    ("args", "expected"), [([], "adsagent"), (["--plugin-name", "app-123"], "app-123")]
)
def test_merge_renames_every_manifest_only_when_asked(
    tmp_path: Path, prefix: str, args: list[str], expected: str
) -> None:
    source = _write_zip(tmp_path / "release.zip", _release(prefix))
    out = tmp_path / "merged.zip"

    assert builder.main(["--merge-release-zip", str(source), "--out", str(out), *args]) == 0

    entries = _read_zip(out)
    for name in checks.PLUGIN_MANIFESTS:
        assert json.loads(entries[prefix + name])["name"] == expected


@pytest.mark.parametrize(
    "name",
    ["", " ", "Ads", "ads agent", "ads_agent", "../ads", "-ads", "ads-", "a--b", "a..b",
     ".ads", "ads.", "ads\n", "a" * 65],
)
def test_invalid_plugin_name_is_rejected(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    out = tmp_path / "plugin.zip"

    assert builder.main(["--out", str(out), f"--plugin-name={name}"]) == 1
    assert "--plugin-name must use" in capsys.readouterr().err
    assert not out.exists()


def test_package_without_icon_declares_no_icon(tmp_path: Path) -> None:
    out = tmp_path / "plugin.zip"

    assert builder.main(["--out", str(out)]) == 0

    entries = _read_zip(out)
    interface = json.loads(entries["plugin.json"])["extensions"]["com.openai"]["interface"]
    assert not {"logo", "composerIcon"} & set(interface)
    assert not [name for name in entries if name.startswith("assets/")]


def test_icon_is_packaged_and_declared(tmp_path: Path) -> None:
    out = tmp_path / "plugin.zip"

    assert builder.main(["--out", str(out), "--icon", str(_icon(tmp_path))]) == 0

    entries = _read_zip(out)
    interface = json.loads(entries["plugin.json"])["extensions"]["com.openai"]["interface"]
    assert interface["logo"] == interface["composerIcon"] == f"./{builder.ICON_ENTRY}"
    assert entries[builder.ICON_ENTRY] == ICON_BYTES


def test_icon_must_be_a_png(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    fake = tmp_path / "icon-file"
    fake.write_text("not an image", encoding="utf-8")
    out = tmp_path / "plugin.zip"

    assert builder.main(["--out", str(out), "--icon", str(fake)]) == 1
    assert "PNG" in capsys.readouterr().err
    assert not out.exists()


def test_build_is_reproducible(tmp_path: Path) -> None:
    first, second = tmp_path / "a.zip", tmp_path / "b.zip"
    builder.main(["--out", str(first)])
    builder.main(["--out", str(second)])
    assert first.read_bytes() == second.read_bytes()


@pytest.mark.parametrize("prefix", ["", "adsagent/"])
def test_merge_refreshes_skills_and_keeps_release_settings(
    tmp_path: Path, prefix: str
) -> None:
    release = _release(prefix)
    source = _write_zip(tmp_path / "release.zip", {**release, "__MACOSX/x": b"junk"})
    before = source.read_bytes()
    out = tmp_path / "merged.zip"

    assert builder.main(["--merge-release-zip", str(source), "--out", str(out)]) == 0

    entries = _read_zip(out)
    version = json.loads((ROOT / "packaging/openai/meta/plugin.json").read_text())["version"]
    manifest = json.loads(entries[prefix + "plugin.json"])
    legacy = json.loads(entries[prefix + ".codex-plugin/plugin.json"])
    extension = manifest["extensions"]["com.openai"]
    assert manifest["version"] == legacy["version"] == version
    assert legacy["skills"] == "./skills/"
    assert extension["review"] == {"note": "keep"}
    assert extension["interface"]["logo"] == "./assets/live-logo"
    assert extension["publication"]["release_notes"]
    assert entries[prefix + "mcp.json"] == release[prefix + "mcp.json"]
    assert entries[prefix + "assets/live-logo"] == release[prefix + "assets/live-logo"]
    assert prefix + "skills/meta-insights/references/stale.md" not in entries
    assert "__MACOSX/x" not in entries
    for name in SKILL_NAMES:
        dependency = entries[f"{prefix}skills/{name}/agents/openai.yaml"].decode()
        assert 'value: "live-key"' in dependency
    assert source.read_bytes() == before


def test_merge_can_replace_the_icon(tmp_path: Path) -> None:
    source = _write_zip(tmp_path / "release.zip", _release("adsagent/"))
    out = tmp_path / "merged.zip"
    args = ["--merge-release-zip", str(source), "--out", str(out)]

    assert builder.main([*args, "--icon", str(_icon(tmp_path))]) == 0
    assert _read_zip(out)["adsagent/" + builder.ICON_ENTRY] == ICON_BYTES


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"mcp.json": None}, "no MCP manifest"),
        ({"plugin.json": None, ".codex-plugin/plugin.json": None}, "no plugin manifest"),
        ({"mcp.json": b'{"mcpServers": {}}'}, "exactly one MCP server"),
        ({"../escape.md": b"x"}, "unsafe entry name"),
        ({"assets/live-logo": None}, "logo is missing"),
        (
            {"mcp.json": b'{"mcpServers":{"g":{"url":"https://google.adsagent.md/mcp"}}}'},
            "cross-channel URL: google.adsagent.md",
        ),
        ({"skills/old/SKILL.md": b"`google_ads_accounts_list`"}, "cross-channel tool"),
        ({"skills/bad/SKILL.md": b"\xff\xfe"}, "not UTF-8"),
    ],
)
def test_merge_rejects_a_bad_release(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    change: dict[str, bytes | None],
    message: str,
) -> None:
    entries = {k: v for k, v in {**_release(), **change}.items() if v is not None}
    source = _write_zip(tmp_path / "release.zip", entries)
    out = tmp_path / "merged.zip"

    assert builder.main(["--merge-release-zip", str(source), "--out", str(out)]) == 1
    assert message in capsys.readouterr().err
    assert not out.exists()


@pytest.mark.parametrize("prefix", ["", "adsagent/"])
def test_merge_accepts_a_retained_skill_that_links_to_its_parent(
    tmp_path: Path, prefix: str
) -> None:
    retained = {
        f"{prefix}skills/retained/SKILL.md": b"[guide](references/guide.md)",
        f"{prefix}skills/retained/references/guide.md": b"[back](../SKILL.md#top)",
    }
    source = _write_zip(tmp_path / "release.zip", {**_release(prefix), **retained})
    out = tmp_path / "merged.zip"

    assert builder.main(["--merge-release-zip", str(source), "--out", str(out)]) == 0
    entries = _read_zip(out)
    assert {name: entries[name] for name in retained} == retained


@pytest.mark.parametrize("prefix", ["", "adsagent/"])
@pytest.mark.parametrize(
    "target", ["../../../etc/passwd", "../../../../etc/passwd", "/etc/passwd"]
)
def test_links_cannot_leave_the_package(prefix: str, target: str) -> None:
    entries = {
        prefix + name: data for name, data in builder.build_standalone("meta").items()
    }
    entries[f"{prefix}skills/retained/SKILL.md"] = f"[x]({target})".encode()

    with pytest.raises(checks.PackageError, match="link leaves the package"):
        checks.validate_entries(entries, "meta")


def test_merge_never_overwrites_its_input(tmp_path: Path) -> None:
    source = _write_zip(tmp_path / "release.zip", _release())
    before = source.read_bytes()

    assert builder.main(["--merge-release-zip", str(source), "--out", str(source)]) == 1
    assert source.read_bytes() == before


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ("Open https://google.adsagent.md/mcp.", "cross-channel URL: google.adsagent.md"),
        ("Open https://tiktok.adsagent.md/mcp.", "cross-channel URL: tiktok.adsagent.md"),
        ("Call `google_ads_accounts_list`.", "cross-channel tool: google_ads_accounts_list"),
        ("Call optimization_evaluate.", "cross-channel tool: optimization_evaluate"),
        ("Call `launch_confirm` or `campaigns_quick_create_confirm`.", "deprecated tool"),
        ("Call `diagnosis_run`.", "not in the packaging profile: diagnosis_run"),
        ("Call `approval_plan_prepare`.", "approval_plan_prepare"),
        ("Use the `approval_plan_*` tools.", "not in the packaging profile: approval_plan_"),
        ("Call `insights_query_invented`.", "insights_query_invented"),
        ("Read [more](references/absent.md).", "broken link"),
    ],
)
def test_offline_check_rejects_unsafe_skill_text(extra: str, message: str) -> None:
    with pytest.raises(checks.PackageError) as caught:
        checks.validate_entries(_packaged_with(extra), "meta")
    assert message in str(caught.value)


def test_size_limit_is_exclusive() -> None:
    entries = builder.build_standalone("meta")
    used = sum(len(data) for name, data in entries.items() if name.startswith("skills/"))
    room = checks.MAX_SKILLS_BYTES - used

    checks.validate_entries(_packaged_with("x" * (room - 1)), "meta")
    with pytest.raises(checks.PackageError, match="must be below 25600"):
        checks.validate_entries(_packaged_with("x" * room), "meta")


def test_supplied_tool_manifest_is_authoritative(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "plugin.zip"
    complete = _tool_manifest(tmp_path, PROFILE["tools"])
    assert builder.main(["--out", str(out), "--tool-manifest", str(complete)]) == 0
    out.unlink()

    missing = [name for name in PROFILE["tools"] if name != "creatives_top"]
    partial = _tool_manifest(tmp_path, missing)
    assert builder.main(["--out", str(out), "--tool-manifest", str(partial)]) == 1
    assert "creatives_top" in capsys.readouterr().err
    assert not out.exists()


def test_supplied_tool_manifest_cannot_widen_the_package() -> None:
    live = frozenset(PROFILE["tools"]) | {"google_ads_accounts_list", "diagnosis_run"}
    entries = _packaged_with("Call `google_ads_accounts_list` or `diagnosis_run`.")

    with pytest.raises(checks.PackageError) as caught:
        checks.validate_entries(entries, "meta", live_tools=live)
    assert "cross-channel tool: google_ads_accounts_list" in str(caught.value)
    assert "not in the packaging profile: diagnosis_run" in str(caught.value)


def test_tool_manifest_without_the_profile_fails(tmp_path: Path) -> None:
    path = tmp_path / "tools.json"
    path.write_text(json.dumps({"tools": [{"name": "creatives_top"}]}), encoding="utf-8")
    with pytest.raises(checks.PackageError, match="no usable profile"):
        checks.load_profile_tools(path, PROFILE["tool_profile"])


def test_profile_lists_only_tools_the_package_needs() -> None:
    entries = builder.build_standalone("meta")
    text = "\n".join(data.decode() for data in entries.values())
    contract = json.loads(
        (ROOT / "contracts/public-tool-references.json").read_text(encoding="utf-8")
    )
    meta = {tool["name"] for tool in contract["channels"]["meta"]["tools"]}

    # Published releases name templates_get in their review cases, not in a skill.
    assert set(PROFILE["tools"]) - tool_like_names(text) == {"templates_get"}
    assert set(PROFILE["tools"]) <= meta


def test_packaged_guides_keep_the_meta_guardrails() -> None:
    entries = builder.build_standalone("meta")
    text = "\n".join(
        data.decode() for name, data in entries.items() if name.endswith(".md")
    )
    for term in (
        "money_change_exceeds_guard",
        "partnership_fresh_copy_unsupported",
        "entity_activity_after_watermark",
        "freshness_kind",
        "campaigns_reconcile_campaign_plan",
        'creation_intent="fresh"',
        "Queued is not Active",
        "confirm_tool",
        "metrics_evidence.authoritative=true",
        "operations_get_context",
        "single-use `confirm_token`",
    ):
        assert term in text, term


def _native_skill(prefix: str, folder: str = "") -> dict[str, bytes]:
    """A retained copy of a native skill that ships both shared references."""
    base = f"{prefix}skills/retained/"
    line = f"Follow [routing]({folder}connection-routing.md) and [data rules]({folder}data-boundary.md)."
    return {
        f"{base}SKILL.md": f"# Retained\n\n{line}\n\n1. Read.\n".encode(),
        f"{base}{folder}connection-routing.md":
            (ROOT / "skills/connection-routing.md").read_bytes(),
        f"{base}{folder}data-boundary.md": (ROOT / "skills/data-boundary.md").read_bytes(),
    }


@pytest.mark.parametrize("prefix", ["", "adsagent/"])
@pytest.mark.parametrize("folder", ["", "references/"])
def test_merge_trims_multi_connection_guidance(
    tmp_path: Path, prefix: str, folder: str
) -> None:
    retained = _native_skill(prefix, folder)
    source = _write_zip(tmp_path / "release.zip", {**_release(prefix), **retained})
    out = tmp_path / "merged.zip"

    assert builder.main(["--merge-release-zip", str(source), "--out", str(out)]) == 0

    entries = _read_zip(out)
    base = f"{prefix}skills/retained/"
    boundary = f"{base}{folder}data-boundary.md"
    assert f"{base}{folder}connection-routing.md" not in entries
    assert entries[boundary] == retained[boundary]
    assert entries[f"{base}SKILL.md"].decode() == (
        f"# Retained\n\nFollow [data rules]({folder}data-boundary.md).\n\n1. Read.\n"
    )


def test_every_native_skill_line_is_trimmed_for_one_connection() -> None:
    """Fails when a skill rewords the shared line that the builder removes."""
    for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
        native = path.read_bytes()
        assert b"](connection-routing.md)" in native, path
        packaged = builder.trim_connection_routing({"skills/x/SKILL.md": native})
        text = packaged["skills/x/SKILL.md"]
        assert b"connection-routing" not in text, path
        assert b"Follow [data rules](data-boundary.md)." in text, path


def test_profile_may_list_the_routing_reference_without_packaging_it() -> None:
    profile = json.loads(json.dumps(PROFILE))
    profile["skills"][0]["references"].append("skills/meta-insights/connection-routing.md")
    rendered = builder.render_skills(profile, ("adsagent", "https://adsagent.md/mcp/v2"), ROOT)
    assert "skills/meta-insights/references/connection-routing.md" in rendered
    trimmed = builder.trim_connection_routing(rendered)
    assert not [name for name in trimmed if name.endswith("connection-routing.md")]


@pytest.mark.parametrize("prefix", ["", "adsagent/"])
@pytest.mark.parametrize(
    "extra",
    ["Send the bound `link_id`.", "Read connection-routing.md first.",
     "Use scripts/connection_routing_guard.py."],
)
def test_other_multi_connection_text_is_rejected(prefix: str, extra: str) -> None:
    entries = {prefix + name: data for name, data in _packaged_with(extra).items()}
    with pytest.raises(checks.PackageError, match="multi-connection guidance"):
        checks.validate_entries(entries, "meta")


def test_standalone_package_has_no_multi_connection_guidance() -> None:
    entries = builder.build_standalone("meta")
    checks.validate_entries(entries, "meta")
    for name, data in entries.items():
        if name.startswith("skills/"):
            for term in checks.MULTI_CONNECTION_TERMS:
                assert term not in name and term.encode() not in data, name
