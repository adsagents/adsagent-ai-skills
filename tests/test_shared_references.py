"""Tests for the shared skill reference sync."""

from __future__ import annotations

import importlib
import shutil
from pathlib import Path

import pytest

from scripts import sync_shared_references as sync


ROOT = Path(__file__).resolve().parents[1]
COPIES = [
    path.parent.relative_to(ROOT) / name
    for path in sorted((ROOT / "skills").glob("*/SKILL.md"))
    for name in sync.SHARED_REFERENCES
]


@pytest.fixture
def pack(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / "skills", tmp_path / "skills")
    return tmp_path


def _files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted((root / "skills").rglob("*")) if path.is_file()
    }


def test_repository_copies_match_their_sources() -> None:
    assert sync.main(["--check"]) == 0


@pytest.mark.parametrize("copy", COPIES, ids=str)
def test_check_reports_any_changed_copy_and_sync_repairs_it(
    pack: Path, copy: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    original = _files(pack)
    (pack / copy).write_bytes((pack / copy).read_bytes() + b"drift\n")
    drifted = _files(pack)

    assert sync.main(["--check"], root=pack) == 1
    assert copy.as_posix() in capsys.readouterr().err
    assert _files(pack) == drifted

    assert sync.main([], root=pack) == 0
    assert _files(pack) == original


def test_missing_copy_is_reported_and_restored(pack: Path) -> None:
    copy = pack / COPIES[0]
    copy.unlink()
    assert sync.main(["--check"], root=pack) == 1
    assert sync.main([], root=pack) == 0
    assert copy.read_bytes() == (ROOT / COPIES[0]).read_bytes()


def test_symlink_is_replaced_without_changing_its_target(pack: Path) -> None:
    copy = pack / COPIES[0]
    target = pack / "elsewhere.md"
    target.write_bytes(b"unrelated")
    copy.unlink()
    copy.symlink_to(target)

    assert sync.main(["--check"], root=pack) == 1
    assert sync.main([], root=pack) == 0
    assert not copy.is_symlink()
    assert copy.read_bytes() == (ROOT / COPIES[0]).read_bytes()
    assert target.read_bytes() == b"unrelated"


def test_source_edit_reaches_every_skill(pack: Path) -> None:
    name = sync.SHARED_REFERENCES[0]
    (pack / "skills" / name).write_bytes(b"# New text\n")

    assert sync.main(["--check"], root=pack) == 1
    assert sync.main([], root=pack) == 0
    copies = list((pack / "skills").glob(f"*/{name}"))
    assert len(copies) == len(COPIES) // len(sync.SHARED_REFERENCES)
    assert {path.read_bytes() for path in copies} == {b"# New text\n"}


def test_missing_source_fails_without_writing(pack: Path) -> None:
    (pack / "skills" / sync.SHARED_REFERENCES[-1]).unlink()
    before = _files(pack)
    assert sync.main([], root=pack) == 1
    assert _files(pack) == before


def test_pack_validator_rejects_a_changed_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    pack = tmp_path / "pack"
    shutil.copytree(
        ROOT, pack,
        ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"),
    )
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    validator = importlib.import_module("validate_tri_channel_pack")
    monkeypatch.setattr(validator, "ROOT", pack)
    validator.main()

    copy = COPIES[-1]
    (pack / copy).write_text("changed\n", encoding="utf-8")
    capsys.readouterr()
    with pytest.raises(SystemExit) as caught:
        validator.main()
    assert caught.value.code != 0
    output = capsys.readouterr()
    assert copy.as_posix() in f"{output.out}{output.err}{caught.value.code}"
