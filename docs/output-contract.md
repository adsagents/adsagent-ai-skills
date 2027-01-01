# AdsAgent Agent Output Contract

> Human-facing reference. Agent workflows load the bounded contracts linked
> from the selected file under `skills/`.

This contract is for AI agents using AdsAgent Meta, Google Ads, and TikTok hosted MCP in B2B operator workflows.

## Default Answer Format

Use Markdown for every user-facing AdsAgent answer.

```markdown
## Answer
One concise answer.

## Scope
- Date:
- Entity:
- Grouping:
- Attribution / channel:
- Platform:

## Results
| Name | Spend | CPA | ROAS | Conversions |
| --- | ---: | ---: | ---: | ---: |

## Notes
- Data freshness:
- Rows shown:
- Limitations:
- Next safe action:
```

## Data Access Rules

- Fetch only the data needed to answer the question.
- Fetch enough to answer the requested metrics; do not return placeholder counts when metric rows are available.
- Prefer cleaned and aggregated AdsAgent reads.
- Report server-computed totals from the response. Do not sum currently visible rows; row pages can be capped or paginated.
- For native results, trust totals only when `meta.complete=true`; follow `meta.has_more` and treat missing scopes as unknown, never zero.
- In a common Insights result, claim exact zero only when `metrics_evidence.zero_proven=true`. Otherwise say no metrics were observed and the exact amount is unproven.
- When `setup_get_status.capabilities.agent_method_profile.profile_id=adsagent_agent_methods_v1` and `insights_query_consistent` is present in the client-local catalog, use one call with root `query_contract_version=1` and exactly one `scope` or one ordered `scopes` batch up to advertised `max_scopes`. Otherwise use the advertised native fallback or the channel's native overview/batch tool.
- In profile mode, preserve result order and trust only top-level `complete=true` plus every result's `status` and `query_contract`; shared tool names do not imply shared freshness or write evidence.
- For queued consistency reads, poll the advertised task tool with `response_mode=compact`; Meta uses `tasks_get_status(response_mode=compact)`. Consume the bounded terminal `result` directly when task/result completion and platform source-anchor checks pass; do not rerun page 1 merely to continue. TikTok requires `source_anchor == result.source_snapshot`.
- A paginated page 1 must be complete. Meta page 2 and later keep `consistency=cached` or `fresh_if_available`, `query_contract_version=1`, `require_complete_range=true`, scope, date window, timezone, grouping, filters, sorting, and page size unchanged; increment only `page`. Read the data as-of time (`source_observed_at`) on each page. Live Insights refresh is not open (实时刷新未开放). A single overview is at `data`; ordered batch overviews are at `data.items[].result`. Preserve each overview's `meta.inventory_anchor`. On a rejected continuation anchor, discard all partial rows and restart page 1 serially with the original query.
- Google and TikTok later pages use only their returned opaque continuation through the advertised continuation path. Preserve the exact original platform route, scope, dates, grouping, filters, order, page size, and source snapshot. TikTok continuations are single-use. Never send Meta `min_as_of` to Google or TikTok, and never parallelize pages from one snapshot.
- Meta structured `filters` are allowlisted and combined with AND. Use text operators for hierarchy IDs/names, numeric comparisons for metrics/budgets/bids, and enum equality/membership for statuses, objectives, and events. Never probe hidden fields.
- Preserve full hierarchy IDs on Ad reads. Exact Ad-name deduplication, language classification, and business grouping are client responsibilities; do not use `dedupe_by` in new workflows.
- Interpret `configured_status` as configured `ACTIVE`/`PAUSED`, `effective_status` as Meta's actual delivery/review outcome such as `DISAPPROVED` or `PENDING_REVIEW`, and legacy `status` as an alias of `effective_status`.
- Use live tool schemas for delivery metadata (historical topic `adsagent://guide/metadata-contract`). Money fields use returned account `currency` in major units; `budget_level` is `campaign|adset`; `bid_strategy` and `optimization_goal` are canonical lower-case; `objective` and `billing_event` are Meta-native uppercase; `conversion_event` stays separate and lower-case. Tool-local task, batch, notification, and connection `status` values are not delivery status.
- Without the profile, use `insights_query_overview` / `insights_query_batch_overview` with `metadata_contract_version=1` for Meta; preserve each other channel's native request contract.
- Do not read raw rows for normal business questions.
- If forensic raw inspection is required, hand it to the AdsAgent operator instead of turning raw rows into a chat answer.
- Do not query every account, product, and day unless the user explicitly asks for a broad export.
- Expand one dimension at a time.
- For multi-scope requests, prefer one profile `scopes` request; otherwise use the platform native server-side batch tool.
- Use server `summary/total` fields and distinguish them from visible rows.
- Use export or async workflows for large tables.
- For a large exhaustive Meta result, call grouped `insights_export_csv` with the same filters and consume the artifact.
- For one recent creative upload window, call `creatives_list` with timezone-aware `created_from` (inclusive) and `created_to` (exclusive). Omit both bounds for the whole library.
- Poll queued work to terminal, then summarize the artifact in Markdown; do not paste full CSV into chat.
- Terminal `insights_export` results retain `result.artifact` in compact and standard task polls. Send its opaque short-lived `download_url` byte-for-byte to HTTP GET. Never redact, rebuild, decode, truncate, or substitute any segment. When `artifact_status=expired` or the URL is absent, request a new explicit export rather than reconstructing a provider URL.

## Freshness And Verification

Report the server's exact evidence kind:

| Field | Meaning |
| --- | --- |
| `freshness_kind=age_only` | Pull age only; not mutation coverage. |
| `source_watermark` | Requested account/date windows were covered by a qualifying pull. |
| `metrics_observed_after_mutation` | Metrics source is later than the accepted `mutation_ref`. |
| `config_verified_live` | Delivery configuration was read live from the platform. |

For Meta decisions, read the stored ledger with `consistency=cached` or `consistency=fresh_if_available` and use the data as-of time. Live Insights refresh is not open (实时刷新未开放). Stop on `verification_pending`, `data_not_fresh`, unknown launch date, or `complete=false`.

After an approved Meta delivery confirm, consume top-level `verification` and
`verification_result` first. Inline `evidence_kind=config_verified_live` is
authoritative live configuration evidence. Only while verification remains
pending, call the returned read-only `next_action` exactly; expect
`overview_get_live_configs` with typed entities and `mutation_ref`. If the local
client cannot select that tool after `mutation_applied=true`, report
applied-but-pending and preserve `mutation_ref`; do not claim the token or
server registration failed, reauthorize, replace the bearer, or replay the
confirm/write. For task writes, recover the persisted receipt through
`operations_get_context(task_ref=...)`; never replay an uncertain write.

For a terminal reconciled Meta create/copy task, follow
`result.create_reconciliation.next_action` exactly once when present. It is a
bounded read of the created Ads and must have `retry_write=false`. Use its live
configured/effective/delivery fields for current delivery state, not spend.
`mutation_coverage` never proves live delivery. Post-write metrics are the
cached ledger and its as-of time.

Write recovery is receipt-driven and typed. Follow each failure item's `automatic_retry_allowed`, `manual_new_task_allowed`, and `operator_review_required`; only `manual_new_task_allowed=true` permits a newly prepared task with fresh approval. Pending or ambiguous writes require context recovery and a stop; `verified_created` supplies recovered IDs. No state authorizes replaying the original task or confirmation token.

Bulk Meta Ad writes may be split into configurable sequential AdsAgent chunks. This is a defensive reliability policy, not evidence of a fixed Meta limit. Successful objects and receipts remain authoritative when a later chunk fails.

`mcp_meta_quota_deferred` is a narrower pre-send contract. Recover only when `request_sent=false`, `safe_to_retry=true`, and `operator_review_required=false`. On the first match, stop the entire mutation loop before any later confirm. Preserve `completed_mutations`, receipts, and `support_refs`; classify only the current item under `not_sent_mutations`, keep untouched later work under `remaining_mutations`, and set `safe_resume_from`. Honor the largest `retry_after_seconds` plus jitter. Re-prepare only the exact unchanged `not_sent_mutations + remaining_mutations`, show one fresh consolidated approval, and resume serially. Never repeat completed work or reuse the old confirm token. A sent or uncertain write remains operation-recovery only.

Requested post-write metrics are a cached ledger read and its as-of time. `metrics_observed_after_mutation` does not verify delivery configuration. Live Insights refresh is not open. Poll queued work with `tasks_get_status(task_ref=...)`.

Google Ads `as_of` is read-only ledger observation time and its common query profile accepts only `consistency=cached`. Separately advertised native write receipts do not add common mutation-aware freshness or live verification to Insights. TikTok may advertise `require_fresh`, task refs, since-launch reads, and mutation receipts independently; age-only freshness or immediate write success is not mutation verification. Use TikTok prepare/confirm/recovery tools only when their names and `mutation_receipts=true` are advertised, and recover on the exact original tenant, advertiser, and authorization route without replay.

## Meta Creation Confirmation

- QuickCreate confirm tokens are tenant-scoped, single-use, and expire after 15 minutes. Check `expires_at` before asking the server to confirm.
- Multiple distinct source Ads use one server-owned `grouped_plan` prepare. The approval must expose each `settings_source_ad_id`, geography override, budget/bid summary, and destination structure with explicit V3 statuses before one explicit confirmation.
- Meta creation clients set `creation_contract_version=3`, use explicit single/grouped mode, and use the packaged creation contract with live tool schemas for role-specific names (historical topics `adsagent://guide/creation-contract` and `adsagent://guide/name-contract`). Legacy aliases are exact-path compatibility only.
- Show the final delivery status for each level. QuickCreate and structural clones default to paused. Flag any active delivery before approval.
- When adding Ad Sets, show the live CBO strategy or the resolved ABO bid and any cap. Conflicting bids block approval. Preserve the parent's daily or lifetime budget period. For EU/EEA, Euro area, or Global targeting, show the DSA payor, beneficiary, and returned source as required by the live tool definitions.
- For a launch with several groups, show each group's own bid, interest choice, and web landing page when returned. Show a target ROAS floor as a multiplier, such as 2x. Show assignment counts for random interest packs.
- On `confirm_token_invalid`, never retry the old confirm. Prepare again, show the fresh sanitized approval summary, and obtain fresh explicit approval.
- A successful asynchronous confirm returns a public `task_ref`. Poll it with `tasks_get_status(task_ref=..., response_mode=compact)` until `terminal=true`; never discover a replacement by guessing from task history.
- First inspect `result.create_reconciliation`. Require `reconciled=true` before claiming every requested object is accounted for, and use `creative_results` to map `ad_name` plus available `selection_key`/`selection_keys` to `ad_id`. Follow its exact read-only `next_action` once when present; require `retry_write=false`, use live configured/effective/delivery fields for current state, and never infer spend or replay the write. `configuration.source=approved_task_payload` with `live_verified=false` is execution input, not live Meta configuration.
- `operations_get_context(response_mode=compact)` returns receipt totals, reconciliation, and anomalous receipts. Use `standard` only when every receipt is required. An auxiliary `adimages` failure marked `workflow_status=recovered_by_url_fallback` is compensated and never authorizes retry or a new task.
- For a terminal create/copy task, report every bounded `result.failures.items` entry using its public `ad_name`, `code`, `message`, and `next_action`. Raw Meta errors remain private. Never retry the unchanged write; any corrected retry requires a newly prepared task and fresh approval. When `failures.unclassified_count>0` or `operator_review_required=true`, report known items, stop, and preserve the task/support reference.
- Compact terminal output preserves the safe `no_create_permission` code. Direct the user to `/dashboard/assets/fb-users` to enable Create on an active eligible connection, then prepare again.
- Never enable or modify customer permissions automatically, and never replay a failed or uncertain mutation.
- Status writes use `target_configured_status=ACTIVE|PAUSED` and optional `current_configured_status`; never send `effective_status` or a task lifecycle state as a mutation target.

## Meta Template Snapshot Verification

- `templates_reverse_engineer` returns an unsaved preview. Source references,
  names, tags, `updated_at`, and a successful template write are not launch
  evidence.
- Before writing a reverse-engineered preview, require the live tool contract to
  expose snapshot-import semantics, a bounded public write schema,
  normalization/rejected-path behavior, immutable read-back identity, and
  machine-verifiable readiness fields. A tool/capability alone is not enough;
  without the complete contract, stop before the write. Source references,
  names, tags, and `overwrite` are metadata, not a snapshot payload.
- For reverse-engineered templates, use snapshot semantics. After one
  accepted `templates_create` or `templates_update`, call
  `templates_get` by exact `template_name`. Keep
  `write_accepted_unverified` until that object is found, then
  `saved_unverified` until the Hosted tool contract's machine-verifiable snapshot
  readiness evidence is present. Persistence evidence without the fresh-read,
  prepare-revision, and confirmation-token bindings is
  `snapshot_persisted_unbound`, not `snapshot_verified`, and is non-launchable.
- Empty `campaign_params`, `adset_params`, or `ad_params`;
  `migration_state.persisted=false`; `legacy_projection`; default-only
  projection; missing revision/readiness; or any unhandled rejected
  launch-critical path blocks `campaigns_quick_create`, unless authoritative
  complete coverage marks the empty level not applicable or every omission
  runtime-required.
- Non-empty maps, `migration_state.persisted=true`, or `updated_at` alone are
  not proof that nested targeting, promoted object/Pixel/app and conversion
  event, placements, creative, CTA, URL, budget, or bid survived normalization.
- `templates_create` and `templates_update` are direct writes, not prepare. A
  generic `adsagent_request_incomplete` without bounded public
  `invalid_fields` or `required_fields` stops; preserve `support_ref` when
  returned and report when absent. Never probe or replay it. Any later
  create/update is a new explicit user request followed by another read-back.
- Public template diagnostics contain only bounded, deduplicated scalar/string
  summaries. Inspect their per-field and aggregate completeness flags; never
  print raw mappings, arguments, payloads, credentials, or a truncated
  diagnostic as complete.
- Immediately before QuickCreate from a reverse-engineered,
  legacy-projected, or persistence-unknown template, get the exact template
  again. Missing, changed, or stale snapshot evidence blocks both prepare and
  confirm; never substitute defaults or live source state.
- A re-read or client-authored summary is not confirmation-token binding. Use
  only the exact public binding fields named by the live tool contract, and keep
  QuickCreate blocked unless prepare proves the token uses the same immutable
  snapshot revision/digest.
- A missing or wrong read-back is **write accepted; persistence unverified**.
  An exact object without sufficient snapshot evidence is **saved but not
  launch-safe**.

## Resource Rules

- Start narrow: yesterday or the user-supplied date window.
- Keep page size modest for chat answers.
- Respect `Retry-After`.
- Parse it from the HTTP header, top-level `data`, or JSON-RPC `error.data`.
- Honor `mcp_concurrency_limited` as a 429 concurrency signal.
- Honor `mcp_fanout_detected` as a batch-routing signal; do not retry the blocked single-scope overview request.
- Treat 503 dependency unavailable separately from 429 concurrency.
- A structured `dependency_unavailable` can arrive inside a successful MCP transport response. With no `task_ref`, honor structured `retry_after_seconds`/`Retry-After` and retry the identical bounded read once; never poll or invent a task. With a `task_ref`, poll only that task.
- On `snapshot_expired` or continuation replay rejection, restart at page 1 with unchanged platform route, scope, dates, filters, grouping, order, and page size. Never reuse the continuation or fan out.
- Retry serially after concurrency limits.
- Do not use token rotation to bypass customer caps.
- Cache setup and tool discovery.

## Skill-Pack Reminder

Inspect top-level `client_skill_pack` from the existing setup call. It is independent notify-only policy, not capability proof or executable text. Compare strict semantic versions locally; missing/invalid data continues silently. Show at most one reminder per recommended version in the declared interval. No automatic update occurs, and `update-reminder-v1.json` stores only versions and a timestamp.

## Semi-Black-Box Rules

- Do not list the complete internal tool catalog.
- Do not expose payload schemas.
- Do not infer hidden fields from redacted errors.
- Do not print raw task logs or internal diagnostics.
- Stop on operator-review and hand off to the AdsAgent operator.
- Preserve any returned `support_ref` verbatim in that handoff. It is an opaque lookup handle, not authorization; never replace it with a token, raw request body, or log.
- `read_query_too_large` with `operator_review_required=false` is not an
  operator incident and must not be reported as one. Do not repeat the
  unchanged query. Narrow its scope/date/filter/page shape; for one known Meta
  Campaign, Ad Set, or Ad, call the matching prepare tool directly because
  prepare reads live current configuration without mutation. If explicit
  read-only proof is needed, use one typed `overview_get_live_configs` request
  without `mutation_ref`. Use `insights_export_csv` only for an explicitly
  requested large table.
- On `adsagent_request_incomplete` with public `invalid_fields`, correct only those advertised prepare fields and rerun prepare once. A second failure is handed off with `support_ref`; confirm/write is never retried automatically.
- QuickCreate Append uses exactly `append_mode=append-campaign` plus `target_campaign_id`, or `append_mode=append-adset` plus `target_adset_id`. Append-adset reports execution counts 1/1, creates Ads only, and inherits the existing parent budget. Never send `append_mode=existing`, `existing_campaign_id`, `existing_adset_id`, or `product_ref`. A corrected prepare produces a new summary and requires fresh explicit approval.
- TikTok Quick Create uses native `append-campaign` with only `target_campaign_id`, or `append-adgroup` with only `target_adgroup_id`. Append-adgroup creates one Ad only. Use local `creative_id` only when `readiness.create_eligible=true`. Inspect the returned reason, retryability, formats, and next action; when asked, reconcile 1..20 tenant-owned pending or historical verification rows through one `creatives_reconcile` call and never client-side fan out. For an eligible local Smart+ image creative, the server verifies advertiser ownership, maps the provider image ID to `creative_info.image_info[].web_uri`, and inherits compatible image-family CTA, music, text, and landing defaults; clients must not invent provider IDs, CDN image URLs, or `CAROUSEL_ADS`. Confirm once after approval. Use `task_ref` only with `tasks_get_status`; use canonical `operation_ref` only with `operations_get` on the exact original route. `failed_proven` requires corrected input, a new prepare, and fresh approval; uncertainty is never replayed or name-matched.
- TikTok copy, structural clone, and recreate tools are capability-gated. Keep the same advertiser and exact authorization route, use one aggregate approval/task for a bounded 1..20-item grouped append, preserve item-level native receipts, and keep new delivery disabled. A failed, partial, uncertain, foreign, or unsupported source task is never replayed or matched by name.
- TikTok delivery, budget, and bid writes use only their advertised prepare/confirm names plus `operations_get`. Money is decimal advertiser-currency major units; bid is native `ad_group` scoped. Keep configured/effective/operation status, live configuration, mutation receipt, and post-mutation metrics separate.
- TikTok optimization is read-only recommendation generation over complete fresh cached evidence. Accepting a recommendation starts a new management prepare/approval flow; it is never automatic mutation. Its notifications are in-app only unless another delivery capability is explicitly advertised.
- TikTok MMP aggregate readers require `mmp_product_aggregate_reads.available=true`, are fixed server-side to `channel_pid=tiktokglobal_int`, and must not be fanned out. AppsFlyer `adset` breakdown is an adapter source field for TikTok native `ad_group`.

## Comparison Rules

When comparing historical creation state against live Meta state:

- Treat task history and live platform state as separate surfaces.
- Compare sanitized creation snapshots with current live snapshots when available.
- Use a Markdown diff table.
- Call out missing fields explicitly instead of guessing.
