---
name: tiktok-insights
description: Use when reading or changing TikTok Ads, creatives, delivery, optimization, MMP, or support through AdsAgent.
---

# TikTok Ads

Follow [routing](connection-routing.md) and [data rules](data-boundary.md).

For connection blockers, use `adsagent-setup`. Template readiness is separate
from read access.

1. Run `setup_get_status` and check the available TikTok capabilities.
2. Follow the [reporting workflow](performance-workflow.md) for charts,
   comparisons, and exports. Keep the same snapshot, route, and continuation.
3. Use the [draft workflow](change-draft-workflow.md) and `adsagent-approvals`
   for delivery changes. Show accepted and excluded rows together. Get
   explicit approval, confirm once, and [verify the result](approval-status-workflow.md).
4. For direct actions such as `support_report_error` or `creatives_abandon_upload`,
   follow the advertised contract and the user's authorization.
5. Use TikTok object names. Give the next safe action and keep raw data private.

`templates_list` lists creation templates, not insights breakdowns.
Cards come from `products_list`.

Read [channel-contract.md](channel-contract.md) only for pagination, creative
readiness, QuickCreate/append, receipts, optimization, MMP, product cards, or
support.
