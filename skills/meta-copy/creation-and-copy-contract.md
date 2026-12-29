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

## Append To Existing Campaigns And Ad Sets

Grouped copy creates a new destination tree by default. It also supports appending Ads into existing Ad Sets through `grouped_plan.mode=new_ads` with `target_adset_id` on every `grouped_plan.campaigns[].adsets[]` item. Grouped copy cannot append Ad Sets into existing Campaigns (`target_campaign_id` inside `grouped_plan.campaigns[]` fails with `grouped_copy_append_not_supported`), cannot mix new and existing Ad Sets, and forbids Campaign or Ad Set overrides when appending (`adset_name`, budget or bid overrides, `is_adset_budget_sharing_enabled`, geo overrides, `start_time`, `compliance_payor`, and `compliance_beneficiary`; `campaign_name` is optional when appending).

| Goal | Tool | Shape |
| --- | --- | --- |
| Add ads to one existing Ad Set | `copy_ad_quick_copy` | `request_mode=single`, `mode=new_ads`, `target_adset_id` on request root, `campaign_count=1`, `adset_count=1`, explicit `ad_status` (v3); omit `target_campaign_id`, budget, bid, `start_time`, and compliance overrides |
| Add distinct source ads to existing Ad Sets | `copy_ad_quick_copy` | `request_mode=grouped`, `grouped_plan.mode=new_ads`, `target_adset_id` on every `grouped_plan.campaigns[].adsets[]`, no campaign or ad set overrides, explicit `campaign_status`, `adset_status`, and `ad_status` on outer request (v3) |
| Add Ad Sets to an existing Campaign | `copy_ad_quick_copy` | `request_mode=single`, `mode="new_adsets"`, `target_campaign_id` on request root, `campaign_count=1`, explicit `adset_status` and `ad_status` (v3); omit `target_adset_id` and `target_campaign_name` |
| Clone an existing Campaign or Ad Set 1:1 (same account) | `copy_ad_clone_structure` | `ad_account_id`, one of `source_campaign_id` or `source_adset_id`, optional `copies` (1-10, default 1), `status_option` (`paused` default or `inherit`), `engagement_mode` (`preserve_post` default or `new_creatives`) |
| Add ads via saved template and explicit Page | `campaigns_quick_create` | `append_mode=append-adset`, `target_adset_id`, `execution.campaign_count=1`, `execution.adset_count=1`, optional `overrides.page_id` |
| Multiple new campaigns or ad sets from distinct sources | `copy_ad_quick_copy` | `request_mode=grouped`, `grouped_plan` tree without `mode=new_ads` or `target_adset_id` |

If prepare returns `grouped_copy_append_not_supported`, fix the payload: set `grouped_plan.mode=new_ads` with `target_adset_id` on every Ad Set and remove all Campaign and Ad Set overrides, or switch to single `mode=new_ads`, single `mode="new_adsets"`, or `campaigns_quick_create` append.

To append copies of an existing Ad Set into its same Campaign with a different daily budget, clone with `copy_ad_clone_structure` and `status_option=paused`, wait for task completion and reconciliation, update the new Ad Set budget with `adsets_prepare_budget_change` or `entities_prepare_update`, verify success, then activate approved child Ads before activating the Ad Set.

## Prepare Warnings (copy_ad_quick_copy)

| Code | Meaning | Agent action |
| --- | --- | --- |
| `fresh_copy_page_selection_required` | Cross-account fresh copy has no `page_id` | List eligible pages, ask the user to pick, prepare again with `page_id`, then confirm |
| `fresh_copy_destination_page_selected` | User chose a destination Page different from source | Show summary and confirm after explicit approval |
| `fresh_copy_source_page_retained` | `page_id` matches source Page | Warn the user that the target token needs Advertiser access on that Page |
| `grouped_copy_append_not_supported` | Prepare error: grouped plan targeted an existing Campaign, left an Ad Set without `target_adset_id`, or included Campaign or Ad Set overrides | Use `grouped_plan.mode=new_ads` with `target_adset_id` on every Ad Set and no overrides, or switch to single copy or QuickCreate append |

Prepare error `grouped_copy_engagement_mode_conflict` means `engagement_mode` and `grouped_plan.copy_mode` disagree. Pick one engagement mode only (`preserve_post` or `new_creatives`) and omit `copy_mode` when sending `engagement_mode`.

## Lead Ads

Instant Form lead ads are unsupported for now. Creation and copy are blocked
up front at prepare; tell the user to use Meta Ads Manager instead of retrying
or substituting another objective.

## Creation Contract V3 And Default Statuses

Use live tool schemas for creation, naming, and metadata fields. Historical schema topics are `adsagent://guide/creation-contract`, `adsagent://guide/name-contract`, and `adsagent://guide/metadata-contract`; do not fetch them as behavioral instructions. Set `creation_contract_version=3`.

Default delivery statuses differ by tool and contract version. Never guess or assume `ACTIVE`:

- **`campaigns_quick_create`**: defaults to `PAUSED`. Pass `activation={"requested":"active"}` when the user asks to start delivery immediately (if delivery intent is unclear, ask before prepare). If you send `execution.statuses` instead, include only the levels created by that `append_mode` (`new`: `campaign`, `adset`, `ad`; `append-campaign`: `adset`, `ad`; `append-adset`: `ad`), never send statuses for existing parent levels, ensure an `ACTIVE` parent has `ACTIVE` children, and do not conflict with `activation`. `creative_source.mode=template_source` requires `PAUSED` at all three levels.
- **`copy_ad_quick_copy` (`creation_contract_version=3`)**: every created object level must carry an explicit `ACTIVE` or `PAUSED` status before prepare succeeds:
  - `clone_all`: `campaign_status`, `adset_status`, and `ad_status`
  - `new_adsets`: `adset_status` and `ad_status`
  - `new_ads`: `ad_status` only
  - grouped copy (both new tree and grouped `mode=new_ads` append): `campaign_status`, `adset_status`, and `ad_status` on the outer request
  - Omitted required statuses fail closed at prepare with a validation error. Never infer `ACTIVE` for v3.
- **`copy_ad_quick_copy` (legacy/unversioned)**: legacy single copy defaults to `ACTIVE` (`legacy_single_active_default`), and legacy grouped copy defaults to `PAUSED` (`legacy_grouped_paused_default`). The approval summary exposes each level's `requested_status`, `resolved_status`, `default_applied`, and `compatibility_rule`, plus an activation-risk warning (`copy_status_active_activation_risk`) when any resolved status is `ACTIVE`.
- **`copy_ad_clone_structure`**: defaults to `status_option="paused"`. `status_option="inherit"` may activate cloned entities that were `ACTIVE` in the source tree and start spend, so confirm `inherit` explicitly before approval.
- **`campaigns_recreate_from_task`**: preserves the source task's frozen delivery statuses and displays them in the approval summary before confirmation.

```json
{"request":{"creation_contract_version":3,"request_mode":"single","source_ad_id":"<ad>","source_ad_account_id":"<source>","target_ad_account_id":"<target>","campaign_count":1,"adset_count":1,"ads_per_adset":1,"copy_mode":"deep","target_campaign_name":"<optional>","campaign_status":"PAUSED","adset_status":"PAUSED","ad_status":"PAUSED"}}
```

To add Ad Sets to an existing Campaign with `copy_ad_quick_copy`, use
`mode="new_adsets"` plus `target_campaign_id`. Statuses use only
`campaign_status`, `adset_status`, and `ad_status`, each `ACTIVE|PAUSED`;
`status_option` belongs only to `copy_ad_clone_structure` and must never be
sent to Quick Copy. `append_mode` belongs only to `campaigns_quick_create`.

```json
{"request":{"creation_contract_version":3,"request_mode":"single","source_ad_id":"<ad>","source_ad_account_id":"<source>","target_ad_account_id":"<target>","mode":"new_adsets","campaign_count":1,"adset_count":2,"ads_per_adset":1,"copy_mode":"fresh","target_campaign_id":"<campaign>","adset_status":"ACTIVE","ad_status":"ACTIVE"}}
```

```json
{"request":{"creation_contract_version":3,"request_mode":"grouped","campaign_status":"PAUSED","adset_status":"PAUSED","ad_status":"PAUSED","grouped_plan":{"source_ad_account_id":"<source>","target_ad_account_id":"<target>","copy_mode":"deep","campaigns":[{"campaign_name":"<campaign>","adsets":[{"adset_name":"<optional>","ads":[{"source_ad_id":"<ad>","ad_name":"<optional>"}]}]}]}}}
```

Grouped append of distinct source Ads into existing Ad Sets sets `mode` to `new_ads` inside `grouped_plan`, provides `target_adset_id` on every Ad Set, and omits Campaign and Ad Set overrides:

```json
{"request":{"creation_contract_version":3,"request_mode":"grouped","campaign_status":"PAUSED","adset_status":"PAUSED","ad_status":"PAUSED","grouped_plan":{"source_ad_account_id":"<source>","target_ad_account_id":"<target>","mode":"new_ads","engagement_mode":"preserve_post","campaigns":[{"adsets":[{"target_adset_id":"<adset_1>","ads":[{"source_ad_id":"<ad_1>"}]},{"target_adset_id":"<adset_2>","ads":[{"source_ad_id":"<ad_2>"}]}]}]}}}
```

Use explicit `campaign_name`, `adset_name`, `ad_name`, `template_name`, `new_template_name`, `folder_name`, and `interest_pack_name`; bare `name` is legacy-only. QuickCreate sends typed `execution`, one `creative_source`, and `destination.type=web|app`: web requires `web_url`; app requires `app_id`, `store_url`, or `deep_link` and forbids `web_url`. Never substitute Meta raw adapter fields.

Discover one upload window with `creatives_list(created_from=<inclusive>, created_to=<exclusive>)`; bounds are timezone-aware ISO 8601.

The creative library also holds read-only Google Drive cloud folders. `creatives_list` returns uploaded and cloud files together; `library_source`, `read_only` and `folder_path` are for display, and `library_source=upload|cloud` narrows the list. Use a cloud file's `selection_key` like any creative; the server fetches the original when the ad uses it. Browse a cloud folder with `creatives_list(folder_name=...)`. `creatives_cloud_status` is read-only. `creatives_cloud_refresh` queues a refresh of connected cloud folders.

To fetch known files by exact file name, pass `names` (1-50 exact names) to `creatives_list` once; it returns every uploaded and cloud match with `missing_names`, instead of repeated `q` searches.

## Append, Budget, And Bid Rules (QuickCreate)

- `append_mode=append-campaign` plus `target_campaign_id` creates Ad Sets and Ads only (`execution.campaign_count=1`). It cannot change Campaign budget (`execution.budget.level="campaign"` is rejected), and setting an Ad Set budget (`execution.budget.level="adset"`) requires an ABO parent Campaign.
- `append_mode=append-adset` plus `target_adset_id`, `execution.campaign_count=1`, and `execution.adset_count=1`; it creates zero Campaigns and zero AdSets, creates the requested Ads only, and inherits the existing parent budget and bid. It rejects `execution.budget`, `execution.bid`, `groups[].budget`, and parent-level `execution.statuses`, and accepts `creative_distribution=all_per_adset` only.
- Never send `append_mode=existing`, `existing_campaign_id`, `existing_adset_id`, or `product_ref`.
- Never place QuickCreate counts at the request root (`campaign_count`, `adset_count`) or Copy-only fields (`ads_per_adset`) under `execution`.

### Bid Settlement And Parent Lifetime Budgets

QuickCreate settles bid strategy and bid cap once at prepare so the approval summary and the Meta request match:

- **New Campaign (`append_mode=new`)**: omitting `execution.bid` uses the template's bid strategy, then `lowest_cost`. `bid_cap` and `cost_cap` require `execution.bid.cap` or a template bid amount; otherwise prepare returns `needs_input` (`bid_amount`). `target_roas` requires a ROAS floor (`bid_constraints`) on the template; otherwise prepare returns `needs_input` (`bid_constraints`). A `lifetime` budget requires a timezone-qualified `execution.end_time`.
- **Append to a CBO Campaign (`append_mode=append-campaign`)**: the parent Campaign owns the budget and bid strategy. When `execution.bid` is supplied, prepare checks it against a live read of the target Campaign rather than cached Insights. `execution.bid.strategy` must match the live parent's strategy. A mismatch, an unreadable parent strategy, or passing `execution.bid.cap` on a `lowest_cost` or `target_roas` parent fails at prepare with `create_input_conflict` naming the conflicting field, and no approval is created. Omitting `execution.bid` inherits the parent strategy without sending an unused template bid amount to a no-cap parent.
- **Append to an ABO Campaign (`append_mode=append-campaign`)**: an explicit `execution.bid` (`cost_cap`, `bid_cap`, `lowest_cost`, or `target_roas`) wins over neighbouring Ad Sets and carries into both the approval summary and Meta request. Omitting `execution.bid` inherits an existing neighbouring Ad Set's strategy, then the template's, then `lowest_cost`. Passing `execution.bid.cap` alone chooses a capped strategy (`bid_cap` or `cost_cap`) from the neighbour or template if one exists; otherwise prepare refuses with `create_input_conflict`.
- **No-cap conflict refusal**: supplying `execution.bid.cap` (or `execution.bid_cap`) with `lowest_cost`, `target_roas`, or any strategy that does not accept a cap fails at prepare with `create_input_conflict` naming the conflicting field. Ask the user which bid they want before preparing again.
- **Parent lifetime budget preservation**: when an existing parent Campaign or Ad Set uses a `lifetime` budget, parent preview returns `lifetime_budget` and the create plan and approval summary preserve budget period `lifetime` instead of reporting `daily`. On ABO append, requesting a `daily` budget does not inherit a neighbouring Ad Set's `lifetime_budget`.

| Misplaced path | Use instead |
| --- | --- |
| `request.campaign_count` | `request.execution.campaign_count` |
| `request.adset_count` | `request.execution.adset_count` |
| `request.execution.append_mode` | `request.append_mode` |
| `request.execution.ads_per_adset` | remove; belongs to `copy_ad_quick_copy` only |

On bounded `invalid_fields` (including `expected_path` when present), rerun prepare once, show the new summary, and obtain fresh explicit approval. Never auto-confirm, change permissions, or replay a confirm token. Never reuse confirmation material.

## Grouped Copy

Finish pages serially; preserve every `ad_id` and deduplicate only exact Ad names. `ad_num` duplicates one source Ad; multiple distinct source Ads use `grouped_plan` for 1-1-N or 1-N-1. Do not fall back to a client-built multi-stage copy.

First Ad seeds Campaign settings; each AdSet's first seeds its settings. Show one paused-by-default approval summary with every `settings_source_ad_id`. Confirm once with the exact confirmation tool named in the prepare result (`confirm_tool`); never reuse a confirm token. Compare `countries_override`, `worldwide_override=true`, `excluded_countries_override`, and `geo_targeting_override`.

For new-tree grouped copy, put CBO `budget_mode="custom"` and `custom_budget` on `grouped_plan.campaigns[]`, or ABO `budget_mode="custom"` and `custom_budget` on every `grouped_plan.campaigns[].adsets[]` in that campaign. Never set both on one campaign, never leave an ABO Ad Set on `inherit`, and never place budget, geo, `start_time`, or compliance overrides on the request root alongside `grouped_plan`. ABO campaigns may pass `is_adset_budget_sharing_enabled=false` (`true` is rejected). Put scheduled `start_time`, `compliance_payor`, and `compliance_beneficiary` on `grouped_plan.campaigns[].adsets[]`.

If the user omits its Campaign, AdSet, or template reference, stop before preparing. Ask for one concrete reference; never invent objective, budget, bid, app/pixel, placements, compliance, or naming settings.

## Web CBO, ABO, Append, And EU DSA Examples

Use only real advertised tool and parameter names. Always confirm the displayed summary with the exact returned `confirm_tool` (`operations_confirm_campaign_create` for QuickCreate, `operations_confirm_ad_copy` or `operations_confirm_ad_grouped_copy` for Quick Copy).

### Web CBO Launch (`campaigns_quick_create`)

For a lifetime CBO budget, set `execution.budget.type` to `"lifetime"` and supply a timezone-qualified `execution.end_time`.

```json
{"request":{"creation_contract_version":3,"ad_account_id":"act_<account_id>","template_name":"<web_template_name>","execution":{"campaign_count":1,"adset_count":2,"budget":{"level":"campaign","type":"daily","amount":100},"bid":{"strategy":"lowest_cost"}},"activation":{"requested":"paused"},"creative_source":{"mode":"creative","creative_names":["<creative_1>","<creative_2>"]},"destination":{"type":"web","web_url":"https://example.com/offer"},"targeting":{"countries":["United States"],"languages":["English"]}}}
```

### Web ABO Launch (`campaigns_quick_create`)

Shared Ad Set budget with an explicit Cost Cap bid:

```json
{"request":{"creation_contract_version":3,"ad_account_id":"act_<account_id>","template_name":"<web_template_name>","execution":{"campaign_count":1,"adset_count":2,"budget":{"level":"adset","type":"daily","amount":50},"bid":{"strategy":"cost_cap","cap":12}},"activation":{"requested":"paused"},"creative_source":{"mode":"creative","creative_names":["<creative_1>","<creative_2>"]},"destination":{"type":"web","web_url":"https://example.com/offer"},"targeting":{"countries":["United States"],"languages":["English"]}}}
```

Per-Ad-Set grouped ABO budgets omit shared `execution.budget` amounts and set `budget` on every group (pass `selection_key` values in `groups[].creatives`):

```json
{"request":{"creation_contract_version":3,"ad_account_id":"act_<account_id>","template_name":"<web_template_name>","groups":[{"key":"video_us","creatives":["<selection_key_1>"],"budget":50},{"key":"image_us","creatives":["<selection_key_2>"],"budget":30}],"activation":{"requested":"paused"},"destination":{"type":"web","web_url":"https://example.com/offer"},"targeting":{"countries":["United States"],"languages":["English"]}}}
```

### Web Append To Existing Campaign (`campaigns_quick_create`)

Append one Ad Set to an existing ABO Campaign with an explicit Cost Cap bid (for a CBO parent Campaign, omit `execution.budget`, and either omit `execution.bid` to inherit the live parent strategy or match the live parent's capped strategy with `cap`):

```json
{"request":{"creation_contract_version":3,"ad_account_id":"act_<account_id>","template_name":"<web_template_name>","append_mode":"append-campaign","target_campaign_id":"<campaign_id>","execution":{"campaign_count":1,"adset_count":1,"budget":{"level":"adset","type":"daily","amount":50},"bid":{"strategy":"cost_cap","cap":12}},"activation":{"requested":"paused"},"creative_source":{"mode":"creative","creative_names":["<creative_1>"]},"destination":{"type":"web","web_url":"https://example.com/offer"}}}
```

### Web EU/EEA DSA Launch

- **`campaigns_quick_create`**: EU/EEA targeting requires `compliance_payor` and `compliance_beneficiary` on the saved template's `adset_params` (QuickCreate does not accept DSA override fields on the prepare request; missing fields return `needs_input` pointing to `template.adset_params.compliance_payor` and `template.adset_params.compliance_beneficiary`). Inspect the template with `templates_get` first, update `adset_params` via `templates_update` under `mcp.templates.write` and read back with `templates_get` when missing, then prepare QuickCreate with EU targeting and confirm the displayed Payor and Beneficiary in the approval summary:

```json
{"request":{"creation_contract_version":3,"ad_account_id":"act_<account_id>","template_name":"<eu_dsa_web_template_name>","execution":{"campaign_count":1,"adset_count":1,"budget":{"level":"campaign","type":"daily","amount":80},"bid":{"strategy":"lowest_cost"}},"activation":{"requested":"paused"},"creative_source":{"mode":"creative","creative_names":["<creative_1>"]},"destination":{"type":"web","web_url":"https://example.com/eu"},"targeting":{"countries":["Germany","France"],"languages":["German","French"]}}}
```

- **`copy_ad_quick_copy`**: single `clone_all` or `mode="new_adsets"` accepts `compliance_payor` and `compliance_beneficiary` on `request`; grouped new-tree copy accepts them on each `grouped_plan.campaigns[].adsets[]` (omit them on `mode=new_ads` append):

```json
{"request":{"creation_contract_version":3,"request_mode":"single","source_ad_id":"<ad>","source_ad_account_id":"<source>","target_ad_account_id":"<target>","campaign_count":1,"adset_count":1,"ads_per_adset":1,"engagement_mode":"preserve_post","countries_override":["DE","FR"],"compliance_payor":"<legal_payer_name>","compliance_beneficiary":"<legal_beneficiary_name>","campaign_status":"PAUSED","adset_status":"PAUSED","ad_status":"PAUSED"}}
```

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
