from __future__ import annotations

import json
import re
from pathlib import Path

from tests.contract_reader import read_contract


ROOT = Path(__file__).resolve().parents[1]


def _read(path: str) -> str:
    return read_contract(ROOT, path)


def test_default_status_rules_cover_quickcreate_copy_and_clone() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    plan = _read("skills/meta-copy/create-plan-contract.md")
    workflow = _read("skills/meta-copy/change-draft-workflow.md")

    for term in (
        'activation={"requested":"active"}',
        "legacy_single_active_default",
        "legacy_grouped_paused_default",
        "copy_status_active_activation_risk",
        'status_option="paused"',
        'status_option="inherit"',
        "creative_source.mode=template_source",
    ):
        assert term in contract, term

    assert 'activation={"requested":"active"}' in plan
    assert "regardless of" in plan and "`on_partial`" in plan
    assert 'activation={"requested":"active"}' in workflow
    assert "status_option" in workflow


def test_append_campaign_cbo_abo_bid_and_lifetime_budget_rules() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    plan = _read("skills/meta-copy/create-plan-contract.md")
    card = _read("skills/meta-copy/approval-card-guide.md")

    for term in (
        "create_input_conflict",
        "live read of the target Campaign",
        "execution.bid.strategy",
        "execution.bid.cap",
        "lowest_cost",
        "target_roas",
        "bid_constraints",
        "lifetime_budget",
        "budget period `lifetime`",
        "execution.end_time",
    ):
        assert term in contract, term

    assert "create_input_conflict" in plan
    assert "`lifetime`" in plan
    assert "`lifetime`" in card


def test_copy_append_allows_grouped_new_ads_and_blocks_campaign_append() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")

    assert "It cannot append into existing Campaigns or Ad Sets." not in contract
    for term in (
        "grouped_plan.mode=new_ads",
        "grouped_plan.campaigns[].adsets[]",
        "grouped_copy_append_not_supported",
        "is_adset_budget_sharing_enabled=false",
        "copy_ad_clone_structure",
    ):
        assert term in contract, term


def test_creative_replacement_parameters_and_steps_are_documented() -> None:
    update = _read("skills/meta-copy/update-contract.md")
    workflow = _read("skills/meta-copy/change-draft-workflow.md")

    for term in (
        "ads_replace_creative_prepare",
        "`ad_account_id`",
        "`ad_id`",
        "`creative_name`",
        "`ad_name`",
        "`creatives_list`",
        "defers media upload until confirmation",
        "operations_confirm_ad_creative_replace",
        "cannot replace creative media or change the Facebook Page",
    ):
        assert term in update, term

    assert "ads_replace_creative_prepare" in workflow
    assert "`creative_name`" in workflow


def test_web_cbo_abo_append_and_eu_dsa_json_examples_are_valid() -> None:
    contract = _read("skills/meta-copy/creation-and-copy-contract.md")
    blocks = re.findall(r"```json\n(.*?)```", contract, re.S)
    assert len(blocks) >= 9

    parsed = [json.loads(block) for block in blocks]
    requests = [item["request"] for item in parsed if "request" in item]

    assert any(
        req.get("destination", {}).get("type") == "web"
        and req.get("execution", {}).get("budget", {}).get("level") == "campaign"
        and req.get("execution", {}).get("bid", {}).get("strategy") == "lowest_cost"
        for req in requests
    )
    assert any(
        req.get("destination", {}).get("type") == "web"
        and req.get("execution", {}).get("budget", {}).get("level") == "adset"
        and req.get("execution", {}).get("bid") == {"strategy": "cost_cap", "cap": 12}
        and "append_mode" not in req
        for req in requests
    )
    assert any(
        req.get("destination", {}).get("type") == "web"
        and isinstance(req.get("groups"), list)
        and all("budget" in group and "creatives" in group for group in req["groups"])
        for req in requests
    )
    assert any(
        req.get("append_mode") == "append-campaign"
        and req.get("target_campaign_id")
        and req.get("execution", {}).get("bid") == {"strategy": "cost_cap", "cap": 12}
        for req in requests
    )
    assert any(
        req.get("request_mode") == "grouped"
        and req.get("grouped_plan", {}).get("mode") == "new_ads"
        for req in requests
    )
    assert any(
        req.get("compliance_payor")
        and req.get("compliance_beneficiary")
        and req.get("countries_override") == ["DE", "FR"]
        for req in requests
    )
    assert any(
        req.get("destination", {}).get("type") == "web"
        and req.get("targeting", {}).get("countries") == ["Germany", "France"]
        and "compliance_payor" not in req
        and "compliance_payor" not in req.get("overrides", {})
        for req in requests
    )
    assert "overrides.compliance_payor" not in contract
    assert "overrides.dsa_payor" not in contract
    assert "template.adset_params.compliance_payor" in contract
    assert "template.adset_params.compliance_beneficiary" in contract
