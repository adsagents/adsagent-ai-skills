from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", ["performance-workflow.md", "insights-visual-guide.md"])
def test_product_cards_cover_every_ad_account(name: str) -> None:
    guidance = (ROOT / "skills/meta-insights" / name).read_text(encoding="utf-8")
    for rule in (
        "Call `products_list` first, then total by `product_ref` across every ad account",
        "`group_by=account` and no ad account filter",
        "Never let the first or any single ad account in a batch result, "
        "such as `insights_query_batch_overview`, stand for the whole product",
        "List every account with spend",
        "each account's currency",
        "never add amounts in different currencies",
    ):
        assert rule in guidance
