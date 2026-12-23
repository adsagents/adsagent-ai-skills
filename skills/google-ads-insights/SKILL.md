---
name: google-ads-insights
description: Use when reading or analyzing Google Ads accounts, Search, PMax, spend, conversions, campaigns, keywords, or assets through AdsAgent.
---

# Google Ads Insights

Follow [routing](connection-routing.md) and [data rules](data-boundary.md).

Use `adsagent-setup` for connection issues.

1. Check Google Ads capabilities with `setup_get_status`.
2. Select an enabled non-manager customer or an ordered batch of named
   customers. Never attribute spend to an MCC.
3. Use one cached aggregate query. Never fan out by customer, date, or page.
4. Keep the same route, snapshot, and continuation. Check coverage.
5. Show the answer, `as_of`, and the next check. Missing data stays unknown.
   Use the [reporting workflow](performance-workflow.md) for charts, comparisons,
   billing checks, and exports.

`google_ads_templates_list` lists creation templates, not insights breakdowns.
Cards use `google_ads_product_cards_list`.

See the [query contract](query-contract.md) for routing, pagination,
retries, fallbacks, product cards, and freshness.
