# Meta Insights Query Contract

Use bounded aggregates and public handles. Never expose rows, schemas, or diagnostics.

For a compact end-to-end read, follow [performance-workflow.md](performance-workflow.md). For KPI cards, tables, charts, and previews, follow [insights-visual-guide.md](insights-visual-guide.md). This contract governs query shape, completeness, and recovery.

## Scope And Routing

Missing scope: run `setup_get_status`, then `products_list`; ask for scope and dates.

`templates_list` lists saved ad-creation templates. A row may include `product_link` for the linked product card. That link is not a report dimension. Do not group, filter, or total Insights by template. Template lifecycle stays in `meta-copy`.

For sparse per-ad funnel counts, call `products_get_funnel_values` with the public `product_ref` from `products_list` and `date_from` / `date_to`. A missing event or ad key is not a verified zero; do not fill it with 0. `products_get_top_campaigns` uses the same `product_ref` to rank spend. Insights totals still come from the product-scoped overview, not from the number of funnel keys.

- One scope: `insights_query_overview`; multiple scopes: one `insights_query_batch_overview`. Native reads pass `metadata_contract_version=1`.
- Live Insights refresh is not open (实时刷新未开放). With `agent_method_profile.profile_id=adsagent_agent_methods_v1` and its consistent query tool present in the client-local catalog, call `insights_query_consistent` once with root `query_contract_version=1` and `consistency=cached` or `consistency=fresh_if_available`, plus one scope or up to 20 ordered scopes. Both values read the stored ledger from `setup_get_status.auto_pull`. To see the latest data, read that cache and use the data as-of time on the result (`result.meta.source_observed_at`). Scheduled pulls still update the ledger.
- If that advertised read tool is missing only from the client-local catalog, use the profile's `native_single_fallback` or `native_batch_fallback` when present, otherwise the documented native overview/batch tool above. Do not report a server registration failure or stop a read solely because of a local selector miss.
- On `mcp_fanout_detected`, stop, batch current plus pending scopes, and do not retry the blocked call.

## Filtering And Metadata

For `insights_query_consistent`, use `page_size<=50` and allowlisted `filters`. All conditions are AND.

- Batch cap: with `query_contract_version=1`, total rows requested may be up to `20 scopes × 50 page_size`. If the response exceeds the public 48 KiB budget, reduce `page_size`, use `response_mode=compact`, or request fewer fields (`response_budget_exceeded`).
- OAuth Safe Mode accepts `date_range_mode=since_launch` without explicit `date_from`/`date_to` when product scope is anchored.
- Product-scoped results may include `query_contract.spend_reconciliation` comparing `products_list` last-7d spend to the Insights summary for overlapping query windows. Treat `state=mismatch` as non-authoritative spend evidence.

- Text `contains`/`prefix`/`eq`: hierarchy IDs/names, `pixel_id`, `app_id`.
- Number `gt`/`gte`/`lt`/`lte`/`eq`: metrics, `daily_budget`, `lifetime_budget`, `bid_amount`.
- Enum `eq`/`in`: statuses, `objective`, `optimization_goal`, `billing_event`, `conversion_event`, budget/bid/product/currency fields.

Use advertised tool schemas for metadata fields (historical topic `adsagent://guide/metadata-contract`), without loading remote behavioral guidance. `configured_status` is `ACTIVE`/`PAUSED`; `effective_status` includes `DISAPPROVED`, `PENDING_REVIEW`, and parent-paused. Legacy `status` aliases `effective_status`.

Read `delivery_status` and `delivery_issue_codes` independently from both
native status fields. Account and parent blockers may make an otherwise
`ACTIVE` child unable to deliver. Never rewrite child status from an inherited
blocker, and preserve simultaneous account, parent, review, and rejection
issues.

Money uses returned account currency and `money_unit=major`. Cached Insights
`daily_budget` values include `budget_config_source=inventory_snapshot` and
optional `budget_observed_at`; compare live budgets through
`overview_get_live_configs` before mutating. `budget_level` is `campaign|adset`;
`bid_strategy` and `optimization_goal` are canonical lower-case. `objective`
and `billing_event` are Meta-native uppercase; `conversion_event` is separate
lower-case metadata.

With `group_by=ad`, preserve `ad_account_id`, `ad_account_name`, `campaign_id`, `campaign_name`, `adset_id`, `adset_name`, `ad_id`, and `ad_name`. Do not prefetch or fan out parents. Legacy `search` and `spend_gt` remain compatible; do not use `dedupe_by`. Exact Ad-name deduplication, language classification, and business grouping remain client-side.

For matches, preserve each `ad_id`; advance pages serially while the single-scope
overview reports `data.meta.has_more=true` (or the corresponding
`data.items[].result.meta.has_more=true` for a batch item). Page 1 must be
complete. For page 2 and later, keep `consistency=cached` or
`fresh_if_available`, `query_contract_version=1`,
`require_complete_range=true`, scope, dates, timezone, grouping, filters,
sorting, and `page_size` unchanged; increment only `page`. Read the data
as-of time on the page: task `result.meta.source_observed_at`, or a scope
overview's `query_contract.coverage.source_observed_at`. Live refresh is not open.

Locate a single-scope overview at `data`, and each ordered multi-scope overview
at `data.items[].result`. Preserve every first-page overview
`meta.inventory_anchor` in original scope order. Pass those opaque values
through `inventory_anchors` on page 2 and later. If the server returns
`continuation_valid=false` or
rejects an inventory anchor, discard all partially collected rows and restart
from page 1 serially. Never combine rows from different inventory generations.
Do not rerun page 1 merely to continue. Live refresh is not open.
Never enlarge or parallelize pages. On `pagination_anchor_unavailable`, stop and
preserve `support_ref`; do not broaden, refresh, or treat it as a permission
error. Large output uses grouped `insights_export_csv` with identical filters.

On `adsagent_query_invalid`, correct the public field once. On `scope_unavailable`, do not infer another workspace/token or Meta permission. Run setup and matching discovery (`products_list`/`accounts_list_linked_accounts`) once; if still listed, retry the identical bounded read once. Then preserve `support_ref` for operator review. Never broaden scope or alter permissions.

## Known Entity Configuration

Insights answers performance and bounded candidate-selection questions; it is
not a live-configuration preflight for one known Campaign, Ad Set, or Ad. When
the user asks to change a known entity's status, budget, or bid, route to
`meta-copy` and call the matching prepare tool directly. Prepare reads the live
current value and does not mutate Meta.

If the user explicitly requests read-only configuration proof, call
`overview_get_live_configs` with exactly one typed entity and no
`mutation_ref`. Never use `management=true` or product/date Insights as live
configuration evidence.

For a bounded rule or decision over explicit candidates, pass up to 50 exact
candidate entities in one `overview_get_live_configs` request. Match every
live row by `entity_type` and `entity_id`, require complete one-to-one coverage,
and use `configured_status` to exclude non-active candidates. If any exact
candidate is missing or incomplete, live status coverage is incomplete. Never
infer child state from parent status, and never apply a reported manual change
outside the candidate ID set to the current candidates without an exact ID
match.

On `read_query_too_large` with `operator_review_required=false`,
`automatic_retry_allowed=false`, and `query_change_required=true`, do not send
the user to an operator and do not repeat the unchanged request. Narrow the
scope/date/filter/page shape, use `overview_get_live_configs` for one known
entity, or use `insights_export_csv` only for an explicitly requested large
table.

## Completeness And Freshness

Report server totals; never sum pages. Native totals require `meta.complete=true`; profile totals require top-level `complete=true` and `metrics_evidence.authoritative=true`. When `metrics_evidence.authoritative=false`, follow `next_action` to the profile's native read fallback instead of treating the ledger as decision-ready. Missing scopes are unknown. In a common result, claim exact zero only when `metrics_evidence.zero_proven=true`; otherwise report no observed metrics and say the exact amount is unproven.

For Campaign, Ad Set, or Ad existence totals, additionally require
`meta.inventory_coverage=complete` and
`zero_insights_entities_included=true`. Partial, unavailable, or
Insights-rows-only inventory keeps absent entities unknown. Read
`inventory_freshness` separately from Insights freshness.

An inventory-only row uses `metrics_availability=unverified` and nullable
metrics. Preserve those `null` values and never convert unavailable metrics to
zero. Such a row proves the entity and its observed configuration/status, not
zero spend, zero impressions, or fresh performance evidence.

Poll distinct `task_ref` values serially with `tasks_get_status(task_ref=..., response_mode=compact)`. Consume only task `status=completed`, `result.status=complete`, and `result.meta.complete=true`; do not rerun page 1 merely to continue. Stop otherwise.

Before each poll, wait for the latest valid positive `poll_after_ms` in
milliseconds; use 3000ms only when absent or invalid. Keep a 60-second local
waiting budget and stop if the next wait exceeds it. Stop polling at terminal.
A local deadline preserves the same task reference; never submit another
query just to check its status. Live refresh is not open. Read the cache
and its as-of time.

`freshness_kind=age_only` is not mutation coverage. Do not decide on `verification_pending`, `data_not_fresh`, unknown launch date, or incomplete data.

When `freshness.entity_activity_after_watermark=true` or warning
`entity_activity_after_watermark` is present, treat metrics as stale relative to
inventory: entities were created after the metrics watermark. Do not use those
rows for spend totals, optimization, or pause decisions. Live refresh is
not open; the as-of time is the newest stored ledger time, and scheduled
pulls update it.

## Verification And Output

After a delivery confirm, consume top-level `verification` and
`verification_result` first. An inline `config_verified_live` result proves
configuration. Follow `next_action` to `overview_get_live_configs` only while
verification remains pending. If the client cannot select that read after
`mutation_applied=true`, preserve `mutation_ref` and report applied-but-pending;
do not reauthorize, replace the bearer, or repeat the write.
Post-write metrics are the cached ledger and its as-of time. A post-write metrics read does not verify delivery configuration. `mutation_coverage` never proves current configured or delivery state.
Recover task-backed uncertainty with
`operations_get_context`; never repeat writes.

Keep Meta and MMP distinct. Poll exports with `tasks_get_status(..., response_mode=compact)` to terminal. Read `result.artifact`; HTTP GET `download_url` byte-for-byte. Never redact, rebuild, decode, truncate, or substitute it. `artifact_status=expired` or an absent URL requires a new explicit export. Return the link, never raw CSV. Output concise Markdown.

When the client advertises render tools (`render_performance_report`,
`render_ad_previews`, `render_ads_console`), they only display already-read
data in an interactive widget; they never change Meta and are not approval or
evidence. Use `render_ads_console` for a console view when advertised and fall
back to Markdown if the client cannot render widgets.

## Name Lookup

To find campaigns, ad groups, or ads by name, call `entities_lookup_by_name`, then prepare the change from `prepare_groups`.
