from __future__ import annotations

import re
from pathlib import Path

from tests.contract_reader import read_contract


ROOT = Path(__file__).resolve().parents[1]


def _read(path: str) -> str:
    return read_contract(ROOT, path)


def test_delivery_defaults_and_explicit_activation() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    plan = " ".join(_read("skills/meta-copy/create-plan-contract.md").split())

    for rule in (
        "`campaigns_quick_create` starts paused by default",
        "only when the user explicitly asks to start delivery",
        "V3 requires an explicit status for every created level",
        "Legacy single copy defaults to active",
        "legacy grouped copy defaults to paused",
        "`copy_ad_clone_structure` starts paused by default",
        "Inheriting active statuses can start spend",
        "`campaigns_recreate_from_task` preserves the source task's saved statuses",
    ):
        assert rule in contract
    assert "Creation is paused by default" in plan
    assert "partial failure does not pause or roll back" in plan


def test_append_bids_and_budget_period_reach_approval() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    for rule in (
        "The CBO parent controls the budget and bid strategy",
        "Reject a mismatch or an unreadable live strategy before approval",
        "An explicit ABO bid takes precedence over neighbouring Ad Sets",
        "Reject caps for lowest cost or target ROAS",
        "Keep a parent lifetime budget as a lifetime total",
        "A lifetime budget needs an end time with a time zone",
    ):
        assert rule in contract
    for guide in ("create-plan-contract", "approval-card-guide"):
        text = _read(f"skills/meta-copy/{guide}.md")
        assert "daily or lifetime" in text
        assert "bid strategy and cap" in text


def test_grouped_copy_can_append_ads_only_to_existing_ad_sets() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    assert "Grouped copy can append Ads to existing Ad Sets" in contract
    assert "Do not mix new and existing Ad Sets" in contract
    assert "leave Campaign and Ad Set settings unchanged" in contract
    assert "Use single copy to add Ad Sets to an existing Campaign" in contract
    assert "It cannot append into existing Campaigns or Ad Sets." not in contract


def test_text_and_link_edits_are_separate_from_media_replacement() -> None:
    for guide in ("update-contract", "change-draft-workflow"):
        text = _read(f"skills/meta-copy/{guide}.md")
        assert "`entities_prepare_update` for text and link edits" in text
        assert "`ads_replace_creative_prepare` for media swaps" in text
        assert "`ads_replace_page_prepare`" in text
    update = _read("skills/meta-copy/update-contract.md")
    assert "exact uploaded file name" in update
    assert "Upload waits for confirmation" in update
    assert "keeps the same Ad" in update


def test_dsa_responsibility_follows_the_live_tool_definition() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    assert "EU/EEA" in contract
    assert "DSA payor and beneficiary" in contract
    assert "QuickCreate uses the saved template" in contract
    assert "each new Ad Set in grouped copy" in contract
    assert "live tool definitions" in contract


def test_group_choices_and_roas_multiplier_reach_approval() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    for rule in (
        "`2.0` means 2x",
        "Each group can set its own bid, interests, and web landing page",
        "does not inherit the shared cap or floor",
        "Under CBO, every group must use the same strategy",
        "Random packs apply only to inheriting groups",
        "App launches reject it",
    ):
        assert rule in contract
    assert "Target ROAS needs a return floor on the template" not in contract

    plan = " ".join(_read("skills/meta-copy/create-plan-contract.md").split())
    assert "each group can have its own bid, interest choice" in plan
    assert "assignment counts across the inheriting groups" in plan
    for path in ("skills/meta-copy/approval-card-guide.md", "docs/output-contract.md"):
        text = _read(path)
        assert "each group's own bid, interest choice" in text, path
        assert "web landing page" in text, path
        assert "assignment counts" in text, path


def test_dsa_covers_global_targeting_and_account_defaults() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    for rule in (
        "## EU/EEA, Euro area, and Global targeting",
        "neither party is required when every covered country is excluded",
        "then the ad account's default in Meta",
        "then the source Ad Set, then the target ad account's default in Meta",
        "Prepare stops only when a party is still missing",
        "do not say that none exists",
        "Show both parties and their returned source for approval",
    ):
        assert rule in contract
    for path in (
        "skills/meta-copy/approval-card-guide.md",
        "docs/examples.md",
        "docs/faq.md",
        "docs/output-contract.md",
    ):
        text = _read(path)
        assert "EU/EEA, Euro area, or Global targeting" in text, path
        paragraph = next(line for line in text.splitlines() if "Euro area, or Global" in line)
        assert "payor" in paragraph and "beneficiary" in paragraph and "source" in paragraph, path


def test_public_launch_guides_exclude_json_requests_and_parameter_inventories() -> None:
    launch_key = re.compile(
        r'"(?:creation_contract_version|request_mode|grouped_plan|execution|'
        r'creative_source|activation|source_ad_id|append_mode)"\s*:'
    )
    for path in (
        "skills/meta-copy/SKILL.md",
        "docs/examples.md",
        "docs/faq.md",
        "docs/output-contract.md",
        "CHANGELOG.md",
    ):
        text = _read(path)
        assert not launch_key.search(text), path
        for detail in (
            "grouped_plan.campaigns[]",
            "execution.bid.",
            "template.adset_params.",
            "`ad_account_id`, `ad_id`, `creative_name`",
            "| Goal | Tool | Shape |",
        ):
            assert detail not in text, (path, detail)

    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    assert not re.search(r'\{\s*"[^"]+"\s*:', contract)
