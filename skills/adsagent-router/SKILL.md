---
name: adsagent-router
description: Use when an AdsAgent request is ambiguous, spans channels, or needs an OAuth tenant choice.
---

# AdsAgent Router

Apply [routing](connection-routing.md) and [data rules](data-boundary.md).
Reuse identical copies in context from this installed pack for this task.
Reload if unsure. Recheck live connections and capabilities per workflow.

Load what each step needs:

- Connection/readiness: `adsagent-setup`
- Transport/retry/partial/queued failure: `adsagent-reliability`
- Meta performance/inventory: `meta-insights`. Known-entity status/budget/bid,
  create/copy or template lifecycle: `meta-copy`. Templates are creation
  objects, never insights breakdowns.
- Google Ads: `google-ads-insights` (read), `google-ads-create`, `google-ads-manage`
- TikTok: `tiktok-insights`
- Prepare/confirm writes, `needs_input`, amount refusal: `adsagent-approvals`
- Deep diagnosis/audit/account health: `adsagent-diagnosis`
- Notification integration: `adsagent-notifications`
- Agent-owned schedules/automation: `agent-scheduled-tasks`

Read [routing-contract.md](routing-contract.md) only for ambiguity,
cross-channel plans or Meta read/write decisions. Resolve ambiguity with
one question. Ask the channel for unqualified template lifecycle requests.
Run channels serially with their own capability and evidence contracts.
