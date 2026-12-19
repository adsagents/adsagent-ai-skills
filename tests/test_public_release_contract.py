from __future__ import annotations

import ast
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.contract_reader import read_contract


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from scripts import validate_tri_channel_pack


def _call_is_remote_client(node: ast.Call) -> bool:
    """True when a subprocess call's argv starts with git or curl."""
    func = node.func
    if isinstance(func, ast.Attribute):
        name = func.attr
    elif isinstance(func, ast.Name):
        name = func.id
    else:
        name = ""
    if name not in {"run", "Popen", "call", "check_call", "check_output"}:
        return False
    if not node.args or not isinstance(node.args[0], (ast.List, ast.Tuple)):
        return False
    constants = [
        elt.value
        for elt in node.args[0].elts
        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
    ]
    if not constants:
        return False
    return Path(constants[0]).name in {"git", "curl"}


def _joined(*parts: str) -> str:
    return "".join(parts)


def _banned_environment_fragments() -> tuple[str, ...]:
    """Fragments directory review treats as process-environment access.

    Pieces stay split in this source so the check does not contain the
    assembled spellings.
    """
    env_name = _joined("env", "iron")
    return (
        _joined("os.", env_name),
        _joined("get", "env"),
        _joined(env_name, ".get"),
        _joined(env_name, "["),
        _joined("put", "env"),
        _joined("set", "env"),
    )


def _python_reads_process_environment(tree: ast.AST) -> bool:
    env_name = _joined("env", "iron")
    names = {
        env_name,
        _joined("get", "env"),
        _joined("put", "env"),
        _joined("set", "env"),
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in names:
            return True
        if isinstance(node, ast.Name) and node.id in names:
            return True
        if (
            isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Attribute)
            and node.value.attr == env_name
        ):
            return True
    return False


class PublicReleaseContractTests(unittest.TestCase):
    def _read(self, relative_path: str) -> str:
        return read_contract(ROOT, relative_path)

    def test_submission_copy_paste_version_matches_package(self) -> None:
        version = self._read("VERSION").strip()
        submission = self._read("submissions/claude-plugin-directory/SUBMIT.md")

        self.assertIn(
            f"| Version | See root `VERSION` (currently `{version}`) |",
            submission,
        )

    def test_validator_rejects_stale_current_version_references(self) -> None:
        read = validate_tri_channel_pack.read
        version = self._read("VERSION").strip()
        for stale_path in (
            "README.md",
            "submissions/claude-plugin-directory/SUBMIT.md",
        ):
            with self.subTest(path=stale_path):
                def stale_read(path: str) -> str:
                    text = read(path)
                    if path == stale_path:
                        return text.replace(version, "0.0.0")
                    return text

                with patch.object(validate_tri_channel_pack, "read", stale_read):
                    with self.assertRaises(SystemExit):
                        validate_tri_channel_pack.main()

    def test_public_surfaces_do_not_describe_an_unpublished_private_pack(self) -> None:
        text = "\n".join(
            self._read(path)
            for path in (
                "README.md",
                ".claude-plugin/marketplace.json",
                "docs/safety.md",
            )
        ).lower()

        for stale_term in (
            "private skill pack",
            "private github staging repo",
            "safe to publish later",
        ):
            self.assertNotIn(stale_term, text)

    def test_published_json_examples_parse_and_enable_plugins_by_name(self) -> None:
        import re

        sources = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
        blocks = 0
        for source in sources:
            text = source.read_text(encoding="utf-8")
            for match in re.finditer(r"```json\n(.*?)```", text, re.S):
                blocks += 1
                with self.subTest(path=source.relative_to(ROOT).as_posix()):
                    payload = json.loads(match.group(1))
                    if isinstance(payload, dict) and "enabledPlugins" in payload:
                        self.assertEqual(
                            payload["enabledPlugins"], {"adsagent@adsagent": True}
                        )
        self.assertGreater(blocks, 0)
        self.assertIn('"enabledPlugins": {"adsagent@adsagent": true}', self._read("README.md"))

    def test_codex_public_install_uses_anonymous_https_clone(self) -> None:
        readme = self._read("README.md")

        self.assertIn(
            "codex plugin marketplace add adsagents/adsagent-ai-skills",
            readme,
        )
        self.assertIn(
            "codex plugin add adsagent@adsagent",
            readme,
        )
        self.assertIn(
            "git clone https://github.com/adsagents/adsagent-ai-skills.git",
            readme,
        )
        self.assertNotIn("git@github.com:adsagents/adsagent-ai-skills.git", readme)

    def test_validator_never_executes_documentation_code(self) -> None:
        tree = ast.parse(self._read("scripts/validate_tri_channel_pack.py"))
        called_names = {
            node.func.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }

        self.assertNotIn("exec", called_names)
        self.assertNotIn("eval", called_names)

    def test_validation_helpers_have_no_network_or_process_capability(self) -> None:
        imported_roots: set[str] = set()
        for path in (
            "scripts/skill_contract.py",
            "scripts/skill_routing_contract.py",
            "scripts/validate_public_tool_manifests.py",
        ):
            tree = ast.parse(self._read(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported_roots.update(
                        alias.name.split(".", 1)[0]
                        for alias in node.names
                    )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported_roots.add(node.module.split(".", 1)[0])

        self.assertTrue(
            imported_roots.isdisjoint(
                {
                    "httpx",
                    "requests",
                    "socket",
                    "subprocess",
                    "urllib",
                }
            )
        )

    def test_validation_workflow_pins_third_party_actions(self) -> None:
        workflow = self._read(".github/workflows/validate.yml")

        self.assertIn(
            "actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
            workflow,
        )
        self.assertIn(
            "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065",
            workflow,
        )
        self.assertNotIn("actions/checkout@v", workflow)
        self.assertNotIn("actions/setup-python@v", workflow)

    def test_root_mcp_json_declares_oauth_http_servers_without_bearer(self) -> None:
        mcp = json.loads(self._read(".mcp.json"))
        servers = mcp.get("mcpServers", {})
        self.assertEqual(set(servers), {"meta", "google", "tiktok"})
        for name, config in servers.items():
            self.assertEqual(config.get("type"), "http", name)
            self.assertIn("url", config, name)
            self.assertNotIn("headers", config, name)
            self.assertNotIn("Authorization", json.dumps(config), name)

    def test_cursor_mcp_json_matches_claude_mcp_contract(self) -> None:
        claude_mcp = json.loads(self._read(".mcp.json"))
        cursor_mcp = json.loads(self._read("mcp.json"))
        self.assertEqual(cursor_mcp, claude_mcp)

    def test_validator_rejects_missing_or_wrong_privacy_policy(self) -> None:
        read = validate_tri_channel_pack.read
        for privacy_url in (None, "https://example.com/privacy"):
            with self.subTest(privacy_url=privacy_url):
                def missing_policy(path: str) -> str:
                    text = read(path)
                    if path == ".claude-plugin/plugin.json":
                        manifest = json.loads(text)
                        manifest.pop("privacyPolicyUrl", None)
                        if privacy_url is not None:
                            manifest["privacyPolicyUrl"] = privacy_url
                        return json.dumps(manifest)
                    return text

                with patch.object(validate_tri_channel_pack, "read", missing_policy):
                    with self.assertRaises(SystemExit):
                        validate_tri_channel_pack.main()

    def test_cursor_plugin_manifest_declares_skills_and_mcp(self) -> None:
        manifest = json.loads(self._read(".cursor-plugin/plugin.json"))
        self.assertEqual(manifest.get("name"), "adsagent")
        self.assertEqual(manifest.get("mcpServers"), "./mcp.json")
        self.assertEqual(manifest.get("skills"), "./skills/")
        self.assertEqual(
            manifest.get("logo"),
            validate_tri_channel_pack.CURSOR_LOGO_URL,
        )
        self.assertTrue(
            str(manifest.get("logo", "")).startswith("https://adsagent.md/")
        )
        self.assertFalse((ROOT / "assets" / ("logo." + "png")).exists())
        self.assertFalse((ROOT / "plugin").exists())
        marketplace = json.loads(self._read(".claude-plugin/marketplace.json"))
        self.assertEqual(marketplace["plugins"][0]["source"], "./")
        self.assertEqual(
            manifest.get("version"),
            self._read("VERSION").strip(),
        )

    def test_release_files_do_not_hardcode_local_checkout_paths(self) -> None:
        text_parts: list[str] = []
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            if ".git" in path.parts:
                continue
            if ".pytest_cache" in path.parts or "__pycache__" in path.parts:
                continue
            if path.name == ".DS_Store":
                continue
            try:
                text_parts.append(path.read_text(encoding="utf-8"))
            except UnicodeDecodeError:
                continue
        text = "\n".join(text_parts)

        self.assertNotIn("/" + "Users/", text)
        self.assertNotIn("/private" + "/tmp/", text)

    def test_update_reminder_has_no_network_or_process_capability(self) -> None:
        tree = ast.parse(self._read("scripts/update_reminder.py"))
        imported_roots: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_roots.update(
                    alias.name.split(".", 1)[0] for alias in node.names
                )
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_roots.add(node.module.split(".", 1)[0])

        self.assertTrue(
            imported_roots.isdisjoint(
                {"httpx", "requests", "socket", "subprocess", "urllib"}
            )
        )

    def test_release_manifest_is_bounded_and_matches_public_identity(self) -> None:
        manifest = json.loads(self._read("release-manifest.json"))
        version = self._read("VERSION").strip()

        self.assertEqual(
            manifest,
            {
                "schema_version": 1,
                "package": "adsagent-ai-skills",
                "repository": "adsagents/adsagent-ai-skills",
                "version": version,
                "tag": f"v{version}",
                "release_url": (
                    "https://github.com/adsagents/adsagent-ai-skills/releases/tag/"
                    f"v{version}"
                ),
            },
        )
        self.assertLess(
            len(json.dumps(manifest, separators=(",", ":")).encode("utf-8")),
            512,
        )

    def test_quickcreate_confirmation_and_permission_contract_is_documented(self) -> None:
        text = "\n".join(
            self._read(path)
            for path in (
                "skills/meta-copy/SKILL.md",
                "skills/adsagent-reliability/SKILL.md",
                "docs/output-contract.md",
                "docs/examples.md",
                "docs/faq.md",
            )
        )

        for term in (
            "15 minutes",
            "single-use",
            "expires_at",
            "confirm_token_invalid",
            "no_create_permission",
            "/dashboard/assets/fb-users",
            "response_mode=compact",
            "Never enable or modify customer permissions automatically",
        ):
            self.assertIn(term, text)

    def test_mit_license_file_is_present(self) -> None:
        license_text = self._read("LICENSE")

        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 adsagents LLC", license_text)
        self.assertIn("Permission is hereby granted, free of charge", license_text)
        self.assertNotIn("All rights reserved", license_text)

    def test_python_files_do_not_import_network_clients_or_run_git(self) -> None:
        banned_roots = {"urllib", "requests", "httpx", "socket", "http"}
        allowed_subprocess = {
            Path("scripts/probe_skill_pack_mcp_stdio.py"),
            Path("tests/test_cloud_agent_setup.py"),
        }
        offenders: list[str] = []
        for path in ROOT.rglob("*.py"):
            if any(
                part in {".git", "__pycache__", ".pytest_cache"} for part in path.parts
            ):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            imported: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported.update(
                        alias.name.split(".", 1)[0] for alias in node.names
                    )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".", 1)[0])
                if isinstance(node, ast.Call) and _call_is_remote_client(node):
                    offenders.append(f"{path.relative_to(ROOT)} runs git or curl")
            rel = path.relative_to(ROOT)
            banned_hit = imported & banned_roots
            if banned_hit:
                offenders.append(f"{rel} imports {sorted(banned_hit)}")
            if "subprocess" in imported and rel not in allowed_subprocess:
                offenders.append(f"{rel} imports subprocess")
        self.assertEqual(offenders, [])

    def test_release_tag_checker_is_not_in_this_repository(self) -> None:
        script_name = "validate_release_manifest_" + "tag.py"
        self.assertFalse((ROOT / "scripts" / script_name).exists())
        self.assertFalse(
            (ROOT / "tests" / ("test_release_manifest_" + "tag.py")).exists()
        )
        workflow = self._read(".github/workflows/validate.yml")
        self.assertNotIn("release-manifest-" + "tag", workflow)
        self.assertNotIn(script_name, workflow)
        self.assertIn("python -m pytest -q", workflow)

    def test_repository_does_not_forward_credential_environment(self) -> None:
        banned = tuple(fragment.casefold() for fragment in _banned_environment_fragments())
        token_name = "ADSAGENT_DRIFT_GITHUB_" + "TOKEN"
        asset_suffixes = {
            "." + ext
            for ext in (
                "png",
                "jpg",
                "jpeg",
                "gif",
                "webp",
                "ico",
                "ttf",
                "otf",
                "woff",
                "woff2",
            )
        }
        offenders: list[str] = []
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts:
                continue
            if path.suffix.lower() in asset_suffixes:
                offenders.append(f"image or font file {path.relative_to(ROOT)}")
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            folded = text.casefold()
            if token_name in text or any(fragment in folded for fragment in banned):
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [])

    def test_python_sources_do_not_read_process_environment(self) -> None:
        offenders: list[str] = []
        for path in ROOT.rglob("*.py"):
            if any(
                part in {".git", "__pycache__", ".pytest_cache"} for part in path.parts
            ):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            if _python_reads_process_environment(tree):
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [])

    def test_plugin_manifests_declare_mit_license(self) -> None:
        for path in (
            ".claude-plugin/plugin.json",
            ".cursor-plugin/plugin.json",
        ):
            manifest = json.loads(self._read(path))
            self.assertEqual(manifest.get("license"), "MIT", path)

    def test_official_identity_and_mit_license_notice_are_present(self) -> None:
        public_text = "\n".join(
            self._read(path)
            for path in (
                "README.md",
                "SECURITY.md",
                "LICENSE",
                "NOTICE.md",
                ".claude-plugin/plugin.json",
                ".claude-plugin/marketplace.json",
                ".cursor-plugin/plugin.json",
            )
        )

        for term in (
            "https://adsagent.md",
            "support@adsagent.md",
            "https://github.com/adsagents/adsagent-ai-skills",
            "adsagents LLC",
            "MIT License",
        ):
            self.assertIn(term, public_text)
        self.assertNotIn("published as private product documentation", public_text)
        self.assertNotIn("All rights reserved", public_text)
        self.assertNotIn("LicenseRef-AdsAgent-Proprietary", public_text)


if __name__ == "__main__":
    unittest.main()
