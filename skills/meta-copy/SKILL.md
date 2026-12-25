---
name: meta-copy
description: Use when preparing a Meta Ads creation, copy, template write, budget, status, targeting, or delivery change; not analysis-only reads.
---

# Meta Copy

Follow [routing](connection-routing.md) and [data rules](data-boundary.md).

Setup: `adsagent-setup`. Approvals and errors: `adsagent-approvals`.

1. Inspect `capabilities.delivery_mutations` and exact object level. Templates need
   `capabilities.template_mutations.allowed=true` (`mcp.templates.write`). Without Resources, use
   `inline_contract` only if the live contract makes the guide optional.
2. Resolve source, destination, parent, names, and creatives. Quick Copy uses `*_status`, never `status_option`/`append_mode`. Never invent campaign,
   AdSet, template, budget, pixel/app, or compliance. For cross-account fresh
   copy, list eligible Pages, ask the user to pick `page_id`, then reprepare.
3. For writes, skip Insights preflight: prepare reads live config. Show summary and await fresh approval. Templates use
   snapshot contract.
4. Confirm one card per turn; read each result first, and stop on quota deferral. Consume inline `verification_result` first; follow read-only
   `next_action` while pending. Never replay or switch level, route, mode, or
   permissions.
5. Reconcile tasks. Follow reconciled create/copy `next_action` once.

Read [creation-and-copy-contract.md](creation-and-copy-contract.md) for
creation, copy, delivery, or recovery; [update-contract.md](update-contract.md) for
existing entities or Ad copy; [templates](template-persistence-contract.md).
