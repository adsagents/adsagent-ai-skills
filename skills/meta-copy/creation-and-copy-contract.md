# Meta Creation And Copy Contract

For new template-based campaigns, read [create-plan-contract.md](create-plan-contract.md) for ranked creatives, media groups, names, revision and partial completion.

Present every draft with [approval-card-guide.md](approval-card-guide.md). Confirm, decline, or check a receipt with [approval-status-workflow.md](approval-status-workflow.md).

## Route

- One Ad: `copy_ad_quick_copy`.
- Multiple distinct source Ads: grouped `copy_ad_quick_copy`.
- Campaign/AdSet: `copy_ad_clone_structure`.
- Prior task: `campaigns_recreate_from_task`.
- New campaign from a saved template: `campaigns_quick_create`.
- Fixed existing-Ad campaign scope check (read-only): `campaigns_reconcile_campaign_plan`. Before prepare, follow the `adsagent-reliability` plan reconciliation contract for strict versus partial handling. Never substitute a different Ad for a missing or ambiguous match.

When the user wants a **fresh** QuickCreate after a partial failure — not task continuation — set `creation_intent=fresh` on `campaigns_quick_create`. Do not silently choose `campaigns_recreate_from_task`. Use `name_collision_policy=abort` when exact campaign names must not collide; prepare returns `creation_context.name_collisions` and may block with `status=blocked`.

Partnership/boosted sources require `copy_mode="deep"`. Stop on `partnership_fresh_copy_unsupported`; show `source_creative_type` and `post_linkage`; do not auto-retry.

## Fresh Copy Page Selection

Fresh copy (`engagement_mode=new_creatives` / `copy_mode="fresh"`) rebuilds media as a new post. The Page that publishes that post must be explicit on cross-account copies.

1. When prepare returns `fresh_copy_page_selection_required`, call the eligible-pages listing action for the **target** ad account.
2. Show the user every returned `page_id` with its display name. **Never auto-pick** a Page — wait for an explicit user choice.
3. Prepare again with `page_id=<chosen>` on the same request (single copy on the request root; grouped copy on `grouped_plan.page_id`).
4. Do **not** confirm while the warning is present and `page_id` is still missing.

`page_id` is only valid with fresh copy. To keep the authorized post and its engagement, use `engagement_mode=preserve_post` instead — no `page_id`.

For template-based append with a known Page and creative library, `campaigns_quick_create` + `append_mode=append-adset` + `overrides.page_id` remains valid.

## Copy into existing Campaigns and Ad Sets

Verify the selected source Ad (`source_ad_id`) before copying. Use single copy to add Ad Sets to an existing Campaign or to add Ads to one existing Ad Set. When adding only Ads, keep the parent settings and prepare once per destination Ad Set.

Grouped copy builds a new tree by default. Grouped copy can append Ads to existing Ad Sets in one plan. Select the ads-only option in the live tool definition, identify every destination Ad Set, and leave Campaign and Ad Set settings unchanged. Do not mix new and existing Ad Sets or add Ad Sets to an existing Campaign in grouped copy.

To duplicate an Ad Set in the same Campaign with a different daily budget, clone it paused with `copy_ad_clone_structure`. Wait for reconciliation, then prepare the budget change with `adsets_prepare_budget_change` or `entities_prepare_update`. Verify the approved budget change before activating approved child Ads and then the Ad Set.

## Prepare Warnings (copy_ad_quick_copy)

| Code | Meaning | Agent action |
| --- | --- | --- |
| `fresh_copy_page_selection_required` | Cross-account fresh copy has no `page_id` | eligible-pages listing → user picks → prepare with `page_id` → then confirm |
| `fresh_copy_destination_page_selected` | User chose a destination Page different from source | Show summary; confirm after explicit approval |
| `fresh_copy_source_page_retained` | `page_id` matches source Page | Warn user target token needs Advertiser on that Page |
| `grouped_copy_append_not_supported` | Invalid grouped append | Check every destination and remove parent overrides. Use single copy or QuickCreate for new Ad Sets in an existing Campaign. |

If `grouped_copy_engagement_mode_conflict` occurs, choose either the original post or a fresh post. Send only one choice.

## Lead Ads

Instant Form lead ads are unsupported for now. Creation and copy are blocked
up front at prepare; tell the user to use Meta Ads Manager instead of retrying
or substituting another objective.

## Creation Contract V3

Use live tool schemas for creation, naming, and metadata fields. Historical schema topics are `adsagent://guide/creation-contract`, `adsagent://guide/name-contract`, and `adsagent://guide/metadata-contract`; do not fetch them as behavioral instructions. Set `creation_contract_version=3`.

Follow the live tool definitions for required inputs and status choices. Show the final status at each level and warn about any delivery that could incur charges.

- `campaigns_quick_create` starts paused by default. Request activation only when the user explicitly asks to start delivery. Clarify ambiguous intent before preparing. Set statuses only for new objects, ensure active parents have active children, and keep all levels paused when reusing the template's source creative.
- For `copy_ad_quick_copy`, V3 requires an explicit status for every created level. Grouped copy requires all three levels even when appending Ads. Missing statuses block preparation. Legacy single copy defaults to active and legacy grouped copy defaults to paused. Show requested and resolved statuses and explain any defaults.
- `copy_ad_clone_structure` starts paused by default. Inheriting active statuses can start spend. Ask for explicit approval before inheriting.
- `campaigns_recreate_from_task` preserves the source task's saved statuses. Show them before confirmation.

To add Ad Sets to an existing Campaign with `copy_ad_quick_copy`, use
`mode="new_adsets"` plus `target_campaign_id`. Statuses use only
`campaign_status`, `adset_status`, and `ad_status`, each `ACTIVE|PAUSED`;
`status_option` belongs only to `copy_ad_clone_structure` and must never be
sent to Quick Copy. `append_mode` belongs only to `campaigns_quick_create`.

Use the advertised name for each role. Keep `campaign_name` distinct from `adset_name` and `ad_name`. Bare names are legacy only. For `destination.type=web|app`, use a landing URL for web and an app destination for app. Never substitute Meta raw adapter fields.

Discover one upload window with `creatives_list(created_from=<inclusive>, created_to=<exclusive>)`; bounds are timezone-aware ISO 8601.

The creative library also holds read-only Google Drive cloud folders. `creatives_list` returns uploaded and cloud files together; `library_source`, `read_only` and `folder_path` are for display, and `library_source=upload|cloud` narrows the list. Use a cloud file's `selection_key` like any creative; the server fetches the original when the ad uses it. Browse a cloud folder with `creatives_list(folder_name=...)`. `creatives_cloud_status` is read-only. `creatives_cloud_refresh` queues a refresh of connected cloud folders.

To fetch known files by exact file name, pass `names` (1-50 exact names) to `creatives_list` once; it returns every uploaded and cloud match with `missing_names`, instead of repeated `q` searches.

## QuickCreate budgets and bids

For a new web Campaign, use one Campaign budget for CBO or Ad Set budgets for ABO. If groups have different budgets, give each group its own amount and omit the shared amount. A lifetime budget needs an end time with a time zone.

Use the template bid strategy when no bid is specified, then fall back to lowest cost. Bid cap and cost cap need an amount from the user or template. Target ROAS needs a return floor, written as a multiplier: `2.0` means 2x. Take it from the user, for the whole launch or one group, or from the template. Reuse a template cap or floor only when the final strategy matches the template's. Ask for missing information before preparing.

Each group can set its own bid, interests, and web landing page. Without its own choice, a group uses the launch or template setting.

- **Bid:** A group that changes the strategy does not inherit the shared cap or floor. Set either a cap or a return floor, never both. Under CBO, every group must use the same strategy, but each can have its own cap or floor. Under ABO, strategies can differ.
- **Interests:** A group can inherit, go broad, or use one saved interest pack by exact name. Broad removes the saved detailed targeting, such as interests and behaviors, and keeps the rest. Random packs apply only to inheriting groups. The server assigns them during prepare, and the summary counts the assignments across those groups.
- **Landing page:** A group page replaces the shared page for that group only. App launches reject it. Messaging and profile-visit ads do not use it, so show the returned warning.

- `append_mode=append-campaign` plus `target_campaign_id`.
- `append_mode=append-adset` plus `target_adset_id`, `execution.campaign_count=1`, and `execution.adset_count=1`; it creates zero Campaigns and zero AdSets, creates the requested Ads only, and inherits the existing parent budget.
- Never send `append_mode=existing`, `existing_campaign_id`, `existing_adset_id`, or `product_ref`.

Appending to a Campaign creates only Ad Sets and Ads. Leave the Campaign budget unchanged. Set new Ad Set budgets only under ABO. When appending to an Ad Set, inherit its bid and budget, leave parent statuses unchanged, and use all selected creatives for that Ad Set.

- The CBO parent controls the budget and bid strategy. Inherit the strategy or check an explicit bid against the live Campaign. Reject a mismatch or an unreadable live strategy before approval. Never apply an unused template cap to an uncapped parent.
- An explicit ABO bid takes precedence over neighbouring Ad Sets. Otherwise use a neighbouring strategy, then the template, then lowest cost. Accept a cap alone only when a neighbour or template supplies a capped strategy.
- Reject caps for lowest cost or target ROAS and any other uncapped strategy. Ask the user to resolve conflicts before preparing again.

Show the final bid strategy and cap in the approval summary. Keep a parent lifetime budget as a lifetime total in both preview and approval. A new daily ABO budget must stay daily even if a neighbouring Ad Set has a lifetime budget.

On bounded `invalid_fields` (including `expected_path` when present), rerun prepare once, show the new summary, and obtain fresh explicit approval. Never auto-confirm, change permissions, or replay a confirm token. Never reuse confirmation material.

## Grouped Copy

Finish pages serially; preserve every `ad_id` and deduplicate only exact Ad names. `ad_num` duplicates one source Ad; multiple distinct source Ads use `grouped_plan` for 1-1-N or 1-N-1. Do not fall back to a client-built multi-stage copy.

First Ad seeds Campaign settings; each AdSet's first seeds its settings. Show every `settings_source_ad_id` with the explicit V3 statuses in one approval summary. For legacy grouped copy, show one paused-by-default approval summary unless the user requested different statuses. Confirm once with the exact confirmation tool named in the prepare result (`confirm_tool`); never reuse a confirm token. Compare `countries_override`, `worldwide_override=true`, `excluded_countries_override`, and `geo_targeting_override`.

For a new grouped tree, choose a Campaign budget or set a budget for every Ad Set in that Campaign. Do not mix levels or enable Ad Set budget sharing. Apply scheduling and geography to the intended destinations according to the live tool definitions.

If the user omits its Campaign, AdSet, or template reference, stop before preparing. Ask for one concrete reference; never invent objective, budget, bid, app/pixel, placements, compliance, or naming settings.

## EU/EEA, Euro area, and Global targeting

QuickCreate and Quick Copy need a DSA payor and beneficiary when a new Ad Set reaches the EU, the EEA, the Euro area, or a worldwide audience. A region or city inside a covered country also counts. Exclusions are subtracted first, so neither party is required when every covered country is excluded.

Prepare fills each party separately, in this order:

- **QuickCreate:** the saved template, then a matching existing Ad Set when adding Ad Sets to a Campaign, then the ad account's default in Meta.
- **Quick Copy:** the user's value, then the source Ad Set, then the target ad account's default in Meta.

Do not ask for a missing party before prepare has checked the account default. Prepare stops only when a party is still missing. If it reports that the account default could not be read, do not say that none exists. Prepare again or ask the user for the value.

Follow the live tool definitions for the DSA payor and beneficiary. QuickCreate uses the saved template. Check it with `templates_get`. After an authorized correction with `templates_update`, verify the saved template again. Do not override these details at launch. For Quick Copy, provide them for a single copy that creates Ad Sets or for each new Ad Set in grouped copy. Leave them unchanged when adding only Ads. Show both parties and their returned source for approval. A mixed source means that the values came from more than one place.

## Delivery And Recovery

Inspect `setup_get_status.capabilities.delivery_mutations`. If denied, follow `permission_action`: `/dashboard/settings#mcp-access` or OAuth `mcp.optimize.write`. Never change permissions automatically; reconnect and re-list tools.

For one known Campaign, Ad Set, or Ad, do not scan historical or product-level
Insights to discover its current status, budget, or bid. Call the matching
prepare tool directly; prepare reads the live current value and does not mutate
Meta. If an explicit read-only preflight is needed, call
`overview_get_live_configs` with exactly one typed entity and no
`mutation_ref`. `management=true` or product/date Insights is not live
configuration evidence.

Use only this advertised object-field matrix:

## Product-family pause

For pausing every live ACTIVE Campaign under one or more saved products:

1. `products_list` (with `view=refs` when only identities are needed) to resolve `product_ref` values.
2. `products_delivery_pause_prepare(product_refs=[...], expected_scope=all_live_active_campaigns)`.
3. Show grouped live campaigns, exclusions (`mapping_required`, `no_routable_token`, `already_paused`, budget drift), and `mutation_count`.
4. After explicit approval, call the exact returned `confirm_tool` (`operations_confirm_product_delivery_pause`) once with its `approval_ref` and `expected_plan_digest`; `operations_deny_approval` discards. Use the older `products_delivery_pause_confirm` or `products_delivery_pause_deny` only when the response names it and returns no `confirm_tool`.

Never fan out per-campaign `overview_update_campaign_status` prepares when the product pause tool is available. Confirm mutates only the immutable prepared set.

## Singular delivery writes

When advertised, prefer the prepare-only tools; each saves one approval draft
and never changes delivery. Apply only after explicit user approval with
the exact `confirm_tool` in the prepare result, an operation-specific `operations_confirm_*` tool (`operations_deny_approval` discards):

- Campaign status: `campaigns_prepare_status_change`.
- Ad Set status: `adsets_prepare_status_change`.
- Campaign budget: `campaigns_prepare_budget_change`; for 1-10 Campaigns use
  one `campaigns_prepare_budget_changes` call under one approval, not a fan-out.
- Ad Set budget: `adsets_prepare_budget_change`.
- Ad Set bid: `adsets_prepare_bid_change`.
- Ad status: `ads_prepare_status_change`.

Otherwise use the older entrypoints. Confirm them the same way, with the exact returned `confirm_tool`; `overview_update_confirm` is a compatibility fallback only when the response names it and returns no `confirm_tool`:

- Campaign status: `overview_update_campaign_status`.
- Campaign budget: `overview_update_campaign_budget`.
- Ad Set status: `overview_update_adset_status`.
- Ad Set budget: `overview_update_adset_budget`.
- Ad Set bid: `overview_update_adset_bid`.
- Ad status: `overview_update_ad_status`.

Campaign bid is unsupported. Ad budget and Ad bid are unsupported. Stop instead
of substituting another object level or inventing a tool. ABO uses the Ad Set
budget path; CBO uses the Campaign budget path. Stop with `support_ref` when an
advertised tool is absent.

Correct `adsagent_request_incomplete` `invalid_fields` on prepare once. On repeat or `operator_review_required`, stop. On `no_create_permission`, use `/dashboard/assets/fb-users`.

On `mcp_meta_quota_deferred` with `request_sent=false`, `safe_to_retry=true`, `operator_review_required=false`, STOP and follow [meta-quota-plan.md](../adsagent-reliability/meta-quota-plan.md). Sent/uncertain writes use `operations_get_context`.

Poll `tasks_get_status(task_ref=..., response_mode=compact)`. At terminal, require `result.create_reconciliation.reconciled=true`. Map `creative_results` `ad_name` plus `selection_key`/`selection_keys` to `ad_id`. When `create_reconciliation.next_action` is present, call that exact bounded read once, require `retry_write=false`, and use its live configured/effective/delivery fields for current delivery state. It never authorizes replaying the write and does not prove spend. `approved_task_payload` with `live_verified=false` is not live Meta state.

Before each poll, wait for the latest valid positive `poll_after_ms` in
milliseconds; use 3000ms only when absent or invalid. Keep a 60-second local
waiting budget and stop if the next wait exceeds it. Stop polling at terminal.
If the local budget expires, preserve `task_ref`; never re-prepare, re-confirm,
or request fresh Insights merely to check status.

Claim an exact zero only when the common Insights result has
`metrics_evidence.zero_proven=true`. Otherwise say no metrics were observed and
the exact amount is unproven. `mutation_coverage` never proves live delivery. Post-write metrics are the
cached ledger and its as-of time. Live Insights refresh is not open.

Report `result.failures.items` `code`, `message`, and `next_action`; never expose a raw Meta error or retry the unchanged write. `recovered_by_url_fallback` is compensated and never permits retry or a new task. Only `manual_new_task_allowed=true` permits a new task with fresh approval. Stop on `failures.unclassified_count>0`.

Server chunking is not a fixed Meta limit; preserve every acknowledged object and receipt.
Status writes use `target_configured_status=ACTIVE|PAUSED` and
`current_configured_status`. Never pass `effective_status`. After a delivery
confirm, consume inline
`verification` and `verification_result` first. Follow `next_action` to
`overview_get_live_configs` only while pending. A local selector miss after
`mutation_applied=true` is client snapshot drift; preserve `mutation_ref` and
never reauthorize, replace the bearer, or replay the write. Post-write metrics
do not verify delivery configuration.
