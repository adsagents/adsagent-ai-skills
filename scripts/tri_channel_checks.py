"""Text, frontmatter, and public-safety checks for the tri-channel skill pack."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from skill_contract import markdown_references

PUBLIC_SAFETY_PATTERNS = {
    "private repository name": re.compile(
        r"kimlucky7/|\bsmartads\b|tiktok-adsagent|adsagent-marketing|grok-bot-box",
        re.IGNORECASE,
    ),
    "internal host or tooling": re.compile(
        r"ci-hel1|docs/internal|DEV_BOX|sync-vendored|release_local|deploy\.sh|wrangler",
    ),
    "risk-control number": re.compile(
        r"<=\s*\d+\s*(?:major units?|percent)|\b\d+-second cooldown",
        re.IGNORECASE,
    ),
}
PUBLIC_SAFETY_PATHS = (
    "skills",
    "docs",
    "contracts",
    "packaging",
    "submissions",
    ".github",
    "README.md",
    "AGENTS.md",
    "CHANGELOG.md",
    "SECURITY.md",
    "NOTICE.md",
    ".gitignore",
)
PUBLIC_SAFETY_SUFFIXES = {".md", ".json", ".yml", ".yaml", ".txt", ".py", ""}


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    sys.exit(1)


def iter_public_safety_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for relative in PUBLIC_SAFETY_PATHS:
        path = root / relative
        if path.is_dir():
            files.extend(
                item
                for item in sorted(path.rglob("*"))
                if item.is_file() and item.suffix in PUBLIC_SAFETY_SUFFIXES
            )
        elif path.is_file():
            files.append(path)
    own = Path(__file__).resolve()
    return [item for item in files if item.resolve() != own]


def assert_public_safe(root: Path) -> None:
    """Fail on private repository names, internal tooling, and risk-control numbers."""
    for path in iter_public_safety_files(root):
        text = path.read_text(encoding="utf-8")
        for label, pattern in PUBLIC_SAFETY_PATTERNS.items():
            match = pattern.search(text)
            if match:
                fail(
                    f"{path.relative_to(root)} contains {label}: "
                    f"{match.group(0)!r}"
                )


def parse_skill_frontmatter(path: Path, root: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        fail(f"{path.relative_to(root)} missing YAML frontmatter")
    try:
        _, frontmatter, _ = text.split("---\n", 2)
    except ValueError:
        fail(f"{path.relative_to(root)} has malformed YAML frontmatter")
    data: dict[str, str] = {}
    for line in frontmatter.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"')
    for key in ("name", "description"):
        if not data.get(key):
            fail(f"{path.relative_to(root)} missing frontmatter field {key}")
    unexpected = sorted(set(data) - {"name", "description"})
    if unexpected:
        fail(
            f"{path.relative_to(root)} has unsupported frontmatter fields: "
            f"{', '.join(unexpected)}"
        )
    if len(frontmatter.encode("utf-8")) > 1024:
        fail(f"{path.relative_to(root)} frontmatter exceeds 1024 bytes")
    if re.fullmatch(r"[a-z0-9-]+", data["name"]) is None:
        fail(f"{path.relative_to(root)} has invalid skill name")
    if not data["description"].startswith("Use when"):
        fail(f"{path.relative_to(root)} description must start with 'Use when'")
    return data


def check_skill_file(root: Path, skill: str, max_words: int, max_bytes: int) -> None:
    path = root / "skills" / skill / "SKILL.md"
    if not path.exists():
        fail(f"missing {path.relative_to(root)}")
    frontmatter = parse_skill_frontmatter(path, root)
    if frontmatter["name"] != skill:
        fail(f"{path.relative_to(root)} name is {frontmatter['name']}, expected {skill}")
    word_count = len(path.read_text(encoding="utf-8").split())
    if word_count > max_words:
        fail(
            f"{path.relative_to(root)} has {word_count} words; "
            f"maximum is {max_words}"
        )
    if path.stat().st_size > max_bytes:
        fail(
            f"{path.relative_to(root)} has {path.stat().st_size} bytes; "
            f"maximum is {max_bytes}"
        )
    if not markdown_references(path):
        fail(f"{path.relative_to(root)} has no progressive reference")


def _term_pattern(term: str) -> re.Pattern[str]:
    if term.isdigit():
        return re.compile(rf"(?<![0-9]){re.escape(term)}(?![0-9])")
    if re.fullmatch(r"[A-Za-z0-9_./:-]+", term):
        return re.compile(
            rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])"
        )
    return re.compile(re.escape(term))


def _assert_no_substring_terms(label: str, terms: list[str]) -> None:
    for left in terms:
        for right in terms:
            if left == right:
                continue
            if right.startswith(left):
                continue
            if f".{left}" in right or f"/{left}" in right:
                continue
            if f"({left})" in right or f"({left}," in right:
                continue
            if not _term_pattern(left).search(right):
                continue
            if right.startswith(f"{left}.") or right.startswith(f"{left}_"):
                continue
            fail(
                f"{label} term {left!r} is matched inside {right!r}; "
                "tighten the required term list"
            )


def assert_terms(label: str, text: str, terms: list[str]) -> None:
    _assert_no_substring_terms(label, terms)
    missing = [
        term for term in terms if not _term_pattern(term).search(text)
    ]
    if missing:
        fail(f"{label} missing terms: {', '.join(missing)}")


def assert_forbidden_terms_absent(label: str, text: str, terms: list[str]) -> None:
    matches = [
        term for term in terms if _term_pattern(term).search(text)
    ]
    if matches:
        fail(f"{label} has forbidden single-channel wording: {', '.join(matches)}")
