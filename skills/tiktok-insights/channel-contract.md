# TikTok Channel Contract

## Start And Read

- Run `setup_get_status`; inspect capability names before advertiser discovery.
- With `agent_method_profile.profile_id=adsagent_agent_methods_v1` and its consistent query tool present in the client-local catalog, call `insights_query_consistent` once with `query_contract_version=1` and one `scope` or ordered `scopes`.
- If that advertised read tool is missing only from the client-local catalog, use its named native fallback when present, otherwise `insights_query_overview` or `insights_query_batch_overview`. Do not report a server registration failure solely from a local selector miss; never client-side fan out.
- Use `date_range_mode=since_launch` or `require_fresh` only when listed by `insights_query_contract.consistency_modes`. Require top-level `complete=true` for a profile result, or `meta.complete=true` for a native fallback, before trusting server summary/total; missing scopes are unknown.
- Poll returned `task_ref`; consume terminal `source_anchor`/`result.source_snapshot` directly and never rerun page 1.
- The opaque continuation is single-use. Preserve tenant, advertiser, authorization route, dates, grouping, filters, order, page size, and source snapshot. Never add Meta `min_as_of`. On `snapshot_expired` or replay rejection, restart identical page 1 serially.
- On 503 `dependency_unavailable` with no `task_ref`, honor `retry_after_seconds`/Retry-After and retry the identical bounded read once. For 429 fan-out, use one batch; immediate write success is not mutation verification or `config_verified_live`; age-only data is limited.

## Product Cards And Templates

- `products_list` returns TikTok product cards. Pass each public `product_ref` as `product_id` to `products_get_actions` and `products_get_top_campaigns`.
- `products_get_actions` lists MMP event-name candidates. It is not a dated funnel report. `products_get_top_campaigns` ranks that card's campaigns by spend.
- This channel does not advertise a product-health read or a funnel-values read. Do not call the Meta product tools for those questions. A missing count is unknown, not zero.
- `templates_list` lists saved ad-creation templates. Do not group, filter, or total insights by template. When a row includes `product_link`, that is the saved card link, not a breakdown.
- Overview and batch reads do not take `product_ref`. Do not add it.

## Creative And Create

- Pass country and language names as the user said them; the server resolves them. Ask the user to choose ambiguous places or a missing language mode. Interests, devices and carriers must come from search results, never guessed codes.
- Use `groups` to preserve the requested video and image grouping and creative selection. Creation is paused by default; request activation only when the user explicitly asks to start delivery. Show the whole prepared tree and partial-completion policy in one approval, then confirm once.
- Before confirmation, use advertised `campaigns_quick_create_revise` for supported name, schedule, activation or selection edits. Do not deny and recreate for those edits. Show the revised summary and obtain approval of the current digest. Changing budget or targeting requires a new prepare; revision retains the original expiry.
- On partial completion, show completed groups, failed groups, cleanup and unresolved results. By default complete groups follow the user's approved activation choice; keeping them paused or rolling back all new objects is a prepare-time choice. For a resolved failure that permits a new attempt, append missing groups to the same Campaign under fresh approval, preserving successes. Unknown results never permit replay.

- Use local `creative_id` only with `readiness.create_eligible=true`; inspect `readiness.reason_code`, `readiness.retryable`, and `readiness.next_action`.
- `creatives_list` also returns read-only Google Drive cloud files (`library_source=cloud`). Their `creative_id` is the `gdrive:` selection key and `readiness.status=prepared_on_use`; use it in `campaigns_quick_create` like any creative. `creatives_cloud_status` is read-only. `creatives_cloud_refresh` queues a refresh of connected cloud folders.
- Send 1..20 requested `verification_pending` IDs once to `creatives_reconcile`. `upload_failed` needs returned remediation and a new explicit upload. Use advertised `creatives_abandon_upload` to remove a cancelled pending attempt, not provider media.
- Give `campaigns_quick_create` one source. `append_mode=append-campaign` plus `target_campaign_id` creates ad group/ad; `append_mode=append-adgroup` plus `target_adgroup_id` creates ad only.
- For Smart+ image, the server verifies ownership and maps `creative_info.image_info[].web_uri`. Do not send a CDN image URL, synthesize `CAROUSEL_ADS`, or invent provider CTA, music, or identity IDs.
- Never supply both target IDs, guess names, use Meta `append-adset`, or replace prepared parents. Show sanitized parents, settings, count, expiry, and `call_to_action_configured`; get explicit approval. Confirm once.
- Use `task_ref` only for `tasks_get_status`. Use canonical `operation_ref` only for `operations_get` on the original route. `failed_proven` needs corrected input, new prepare, and fresh approval. Never replay; reconnect the MCP transport after Hosted schema release.

## Name Lookup

To find campaigns, ad groups, or ads by name, call `entities_lookup_by_name`, then prepare the change from `prepare_groups`. Name lookup is not enabled for every account: when `entities_lookup_by_name` is absent from the client-local catalog, ask the user for the exact ID instead of guessing a match from overview rows.

## Receipt Workflows

- Require `mutation_receipts=true` and exact advertised names: `delivery_prepare_tool`, `delivery_confirm_tool`, `operation_get_tool`, budget/bid, copy/clone/recreate prepares and confirms.
- Read `overview_get_live_configs`; keep configured/effective/operation status, budget, bid, currency, receipt, and metrics distinct. TikTok money is decimal advertiser-currency major units; bid is native `ad_group` scoped.
- `copy_ad_quick_copy`, `copy_ad_clone_structure`, and `campaigns_recreate_from_task` are same-advertiser only. One approval/task covers 1..20 grouped items with item receipts and disabled initial delivery. Reject cross-advertiser transfer, failed/partial/foreign sources, name matching, and uncertain replay.
- Same-kind delivery, budget or bid changes use one advertised batch, with accepted and excluded rows shown together. Use the confirmation tool named in the prepare result and the live schema for exact fields. Uncertain rows never replay; a separate proven-unsent tail follows `adsagent-approvals` only within the same digest and original expiry.
- Direct operations such as `creatives_abandon_upload` and `support_report_error` use their advertised authorization and result contract. Execute only within the user's request; do not seek an unadvertised prepare/confirm pair. Preserve the returned task, operation, or support reference and use only its advertised status/recovery tool; never replay an uncertain write.

## Optimization, MMP, Support

- With `agent_method_profile.optimization.available=true`, `optimization_evaluate` creates complete-evidence recommendations, not mutations. Read `notifications_list`; `optimization_prepare_action` starts a new approved management flow; never auto-confirm; notifications are in-app only.
- With `mmp_product_aggregate_reads.available=true`, use one `mmp_insights_get_product_event_today` or `mmp_insights_query_product_event_summary`. The server fixes `channel_pid=tiktokglobal_int`; never fan out. AppsFlyer `adset` is an adapter source field for native `ad_group`.
- When `support_reporting.mode=manual_only`, call `support_report_error` only on explicit intent with an existing `support_ref`; poll `support_get_report_status`. Never include prompts, tokens, advertiser IDs, bodies, provider responses, descriptions, or logs.

Return compact evidence and the next safe action, never raw JSON.
