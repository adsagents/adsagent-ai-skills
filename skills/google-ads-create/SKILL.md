---
name: google-ads-create
description: Use when creating a Google Ads campaign (Search, PMax, Display, Shopping, Demand Gen, App), ad group, responsive search ad, or keyword.
---

# Google Ads Create

Follow [routing](connection-routing.md) and [data rules](data-boundary.md).

Use `adsagent-setup` for access and `adsagent-approvals` for changes.

1. Check `setup_get_status` and select a usable customer.
2. Check `google_ads_creation_capabilities_get` for that customer. Reuse
   valid results until access, customer, or connection changes.
3. Location and language are required. Pass the user's country and language
   names so the server resolves them. Never create a worldwide campaign.
   For `needs_input`, ask for the missing choice and prepare again.
4. Prepare a paused launch. Show the customer, campaign type, item counts,
   targeting, daily budget, currency, start date, and expiry.
   Wait for explicit approval, then confirm once.
5. In tests, confirm only on marked test accounts.

See [create-contract.md](create-contract.md) for tools, assets, and limits.
