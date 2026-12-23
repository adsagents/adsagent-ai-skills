---
name: google-ads-manage
description: Use when changing an existing Google Ads campaign, budget, bidding, status, schedule, ad text, assets, conversions, experiment, or recommendation through AdsAgent.
---

# Google Ads Manage

Follow [routing](connection-routing.md) and [data rules](data-boundary.md).

Use `adsagent-setup` for access, `adsagent-approvals` for changes, and
`google-ads-create` for new campaigns.

1. Check the current state and identify the customer and target.
2. Batch similar edits for one customer when supported.
3. Use the [draft workflow](change-draft-workflow.md) to show accepted and
   excluded rows. Get explicit approval, then confirm once with the returned tool.
4. Location and language stay required whenever targeting is created or replaced.
5. In tests, confirm only on marked test accounts.

Read [manage-contract.md](manage-contract.md) for change types and limits.
Use [approval and status](approval-status-workflow.md) to verify a receipt.
