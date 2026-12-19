from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

from skill_pack_mcp.pack import (
    DOCS_ONLY_NOTICE,
    HOSTED_OAUTH_NOTICE,
    PackError,
    get_hosted_mcp_urls,
    get_pack_readme,
    get_skill,
    list_skills,
)

ROOT = Path(__file__).resolve().parents[1]


def test_root_argument_selects_the_pack_directory(tmp_path: Path) -> None:
    from skill_pack_mcp import pack

    assert pack.package_root() == ROOT
    assert pack.resolve_root(None) == ROOT
    assert pack.resolve_root("  ") == ROOT
    assert pack.resolve_root(str(tmp_path)) == tmp_path.resolve()
    previous = pack._root_override
    pack.set_root_override(str(tmp_path))
    try:
        assert pack.default_root() == tmp_path.resolve()
    finally:
        pack.set_root_override(previous)
    entry = (ROOT / "skill_pack_mcp" / "__main__.py").read_text(encoding="utf-8")
    assert "--root" in entry
    assert entry.index("set_root_override") < entry.index("skill_pack_mcp.server")


def test_list_skills_reads_frontmatter_without_network() -> None:
    payload = list_skills(ROOT)
    ids = [row["id"] for row in payload["skills"]]
    assert payload["notice"] == DOCS_ONLY_NOTICE
    assert "adsagent-router" in ids
    assert "meta-insights" in ids
    assert "google-ads-insights" in ids
    assert "tiktok-insights" in ids
    by_id = {row["id"]: row for row in payload["skills"]}
    assert "connecting" in by_id["adsagent-setup"]["description"].lower()
    assert by_id["meta-insights"]["title"]


def test_get_skill_returns_skill_md_and_named_reference() -> None:
    payload = get_skill(
        ROOT, "meta-insights", references=["query-contract.md"]
    )
    paths = [item["path"] for item in payload["files"]]
    assert paths[0] == "SKILL.md"
    assert "query-contract.md" in paths
    skill_md = payload["files"][0]["content"]
    assert skill_md.startswith("---\n")
    assert "name: meta-insights" in skill_md
    assert payload["notice"] == DOCS_ONLY_NOTICE


def test_get_skill_rejects_unknown_and_escaping_paths() -> None:
    with pytest.raises(PackError, match="unknown skill_id"):
        get_skill(ROOT, "not-a-real-skill")
    with pytest.raises(PackError, match="skill_id"):
        get_skill(ROOT, "../secrets")
    with pytest.raises(PackError, match="references"):
        get_skill(ROOT, "meta-insights", references=["../../README.md"])
    with pytest.raises(PackError, match="references"):
        get_skill(ROOT, "meta-insights", references=["/etc/passwd"])


def test_stdio_probe_timeout_terminates_child(capsys: pytest.CaptureFixture[str]) -> None:
    from scripts.probe_skill_pack_mcp_stdio import probe

    command = [
        sys.executable,
        "-c",
        "import sys, time; print('child stalled', file=sys.stderr, flush=True); time.sleep(60)",
    ]
    with pytest.raises(TimeoutError):
        probe(command, timeout=0.1)
    assert "child stalled" in capsys.readouterr().err


def test_stdio_probe_kills_child_that_ignores_terminate() -> None:
    import time

    from scripts.probe_skill_pack_mcp_stdio import probe

    child = (
        "import signal, sys, time\n"
        "def late(*_):\n"
        "    sys.stdout.write('late\\n'); sys.stdout.flush()\n"
        "signal.signal(signal.SIGTERM, late)\n"
        "print('ready', file=sys.stderr, flush=True)\n"
        "time.sleep(60)\n"
    )
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        probe([sys.executable, "-c", child], timeout=0.5)
    assert time.monotonic() - started < 15


def test_stdio_probe_keeps_only_a_bounded_stderr_tail() -> None:
    import io

    from scripts.probe_skill_pack_mcp_stdio import STDERR_TAIL_BYTES, _drain

    noise = b"x" * (3 * STDERR_TAIL_BYTES) + b"final error"
    sink = bytearray()
    _drain(io.BytesIO(noise), sink)
    assert len(sink) == STDERR_TAIL_BYTES
    assert sink.endswith(b"final error")


def test_get_hosted_mcp_urls_matches_public_mcp_json() -> None:
    payload = get_hosted_mcp_urls(ROOT)
    declared = json.loads((ROOT / "mcp.json").read_text(encoding="utf-8"))
    urls = {row["id"]: row["url"] for row in payload["servers"]}
    assert urls["meta"] == declared["mcpServers"]["meta"]["url"]
    assert urls["google"] == declared["mcpServers"]["google"]["url"]
    assert urls["tiktok"] == declared["mcpServers"]["tiktok"]["url"]
    assert "OAuth" in payload["oauth"]
    assert payload["oauth"] == HOSTED_OAUTH_NOTICE
    assert "does not proxy" in payload["oauth"]


def test_get_pack_readme_returns_version_and_identity_excerpt() -> None:
    payload = get_pack_readme(ROOT)
    assert payload["version"] == (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert payload["server"] == "AdsAgent Skill Pack (docs)"
    assert "What This Is Not" in payload["readme_excerpt"]
    assert "## Included Skills" not in payload["readme_excerpt"]


def test_server_module_is_docs_only_stdio() -> None:
    tree = ast.parse((ROOT / "skill_pack_mcp" / "server.py").read_text(encoding="utf-8"))
    tool_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.decorator_list:
            for decorator in node.decorator_list:
                if (
                    isinstance(decorator, ast.Call)
                    and isinstance(decorator.func, ast.Attribute)
                    and decorator.func.attr == "tool"
                ):
                    tool_names.add(node.name)
    assert tool_names == {
        "list_skills",
        "get_skill",
        "get_hosted_mcp_urls",
        "get_pack_readme",
    }
    source = (ROOT / "skill_pack_mcp" / "server.py").read_text(encoding="utf-8")
    assert 'transport="stdio"' in source
    assert "Skill folder name under skills/" in source
    assert "skill-local .md filenames" in source
    assert "AdsAgent Skill Pack (docs)" in (
        ROOT / "skill_pack_mcp" / "__init__.py"
    ).read_text(encoding="utf-8")
    for forbidden in (
        "insights_query",
        "campaigns_quick_create",
        "Authorization",
        "ADSAGENT_TOKEN",
        "META_ACCESS_TOKEN",
    ):
        assert forbidden not in source


def test_dockerfile_is_stdio_docs_image_without_secrets() -> None:
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert text.startswith("# AdsAgent Skill Pack (docs) MCP")
    assert "FROM python:3.12-slim-bookworm" in text
    assert "USER app" in text
    assert 'CMD ["python", "-m", "skill_pack_mcp", "--root", "/app"]' in text
    assert "SKILL_PACK_ROOT" not in text
    assert ".env" not in text
    assert "TOKEN" not in text
    assert "SECRET" not in text
    assert "contracts" not in text


def test_honest_surfaces_say_image_is_not_hosted_backend() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    security = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
    glama = (ROOT / "docs" / "glama-release.md").read_text(encoding="utf-8")
    combined = "\n".join([readme, notice, security, glama]).lower()
    assert "skill pack (docs)" in combined
    assert "not the hosted" in combined
    assert "oauth" in combined
    glama_json = json.loads((ROOT / "glama.json").read_text(encoding="utf-8"))
    assert glama_json["maintainers"] == ["kimlucky7"]
    assert set(glama_json) <= {"$schema", "maintainers"}


@pytest.mark.parametrize(
    "skill_id",
    [path.parent.name for path in sorted((ROOT / "skills").glob("*/SKILL.md"))],
)
def test_each_skill_serves_its_packaged_data_boundary(skill_id: str) -> None:
    from scripts.skill_contract import markdown_references

    skill_md = ROOT / "skills" / skill_id / "SKILL.md"
    references = markdown_references(skill_md)
    assert "data-boundary.md" in references
    payload = get_skill(ROOT, skill_id, references=["data-boundary.md"])
    returned = {item["path"]: item["content"] for item in payload["files"]}
    assert returned["data-boundary.md"] == (
        ROOT / "skills" / "data-boundary.md"
    ).read_text(encoding="utf-8")
