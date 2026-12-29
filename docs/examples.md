# Example Prompts

These examples are safe natural-language prompts. They intentionally do not disclose complete MCP schemas or internal payload shapes.

## Setup

```text
I installed AdsAgent in Claude. Help me connect Google Ads, complete any missing browser authorization, and continue my campaign report for yesterday. Keep the same account and date scope after setup.
```

```text
Keep my existing AdsAgent hosted endpoint and bearer. Let the MCP client
negotiate the protocol: use stateless server/discover for MCP 2026-07-28 and
legacy initialize only when the client negotiated a supported legacy revision.
Do not invent protocol/session headers, re-register, replace tokens, or change
permissions solely because the guide version changed.
```

```text
After setup, inspect top-level client_skill_pack once. Compare it with my installed adsagent-ai-skills package-root VERSION using the packaged reminder helper. Never auto-update; show only the fixed instruction for my detected install method, then tell me to start a fresh session after any update.
```

```text
Check whether my AdsAgent account is ready to analyze Meta, Google Ads, and TikTok ads.
```

## Meta Insights

```text
Use AdsAgent to list my product cards, tell me how many products I have, show a short bounded list of product names, and ask which product's today data I want to inspect.
Answer in Markdown and do not read raw rows.
```

```text
Find the top campaigns for this product over the last 3 days. Start grouped by campaign, then ask me before expanding to adset or ad rows.
```

```text
Show campaign-level spend, revenue, CPA, and ROAS for yesterday. If the result is too large, export it instead of making many parallel calls.
```

```text
Before making a Meta budget decision, check setup_get_status.capabilities. If adsagent_agent_methods_v1 is advertised, send one query_contract_version=1 request and trust only top-level complete=true. Otherwise preserve the native flow. Stop on verification_pending, data_not_fresh, unknown launch date, or incomplete results.
```

```text
Before changing a Meta budget, inspect capabilities.delivery_mutations. If denied, follow permission_action and wait for the user; never change permissions. After reconnect, use overview_update_adset_budget for ABO or overview_update_campaign_budget for CBO, and confirm with the tool the prepare result names in next_action. Never substitute budget levels.
```

```text
If a Meta cached read queues work, poll tasks_get_status with response_mode=compact. On a complete terminal result, use that result directly and do not rerun page 1 merely to continue. For later pages preserve every filter and read source_observed_at as the data as-of time. Live Insights refresh is not open (实时刷新未开放).
```

```text
For an exhaustive Meta result, require a complete first page. Continue page 2 and later serially with consistency=cached, query_contract_version=1, require_complete_range=true, and the identical scope/window/timezone/grouping/filters/sort/page_size. Do not rerun page 1 merely to continue. Live Insights refresh is not open (实时刷新未开放). If the server rejects the continuation anchor, discard all partial rows and restart page 1 serially with the original query.
```

```text
After I approve this Meta delivery change, consume inline verification and verification_result first. If config_verified_live is present, report the verified result without a second tool call. Only while verification remains pending, call the returned next_action exactly; expect overview_get_live_configs with typed entities and mutation_ref. If the local client cannot select that read after mutation_applied=true, preserve mutation_ref and report applied-but-pending; do not reauthorize, replace the bearer, or repeat the write. Use operations_get_context if interrupted. If I also ask for post-write metrics, read the cached ledger and its as-of time; that does not verify delivery configuration.
```

```text
If a Meta task write returns meta_write_verification_pending, call operations_get_context with that task_ref and do not retry. Use recovered IDs on verified_created. For every failed Ad, follow automatic_retry_allowed, manual_new_task_allowed, and operator_review_required. Only manual_new_task_allowed=true permits a newly prepared task with fresh approval; never reuse the original task or confirm token. Stop for operator review on verification_ambiguous.

When AdsAgent returns partial success from a bulk Ad create, preserve all acknowledged Ads and report each failed ad_name. Server chunking is configurable and defensive, not evidence of a fixed Meta limit; never recreate successful Ads when preparing only eligible failed items.

If a Meta confirm returns `mcp_meta_quota_deferred` with `request_sent=false`, `safe_to_retry=true`, and `operator_review_required=false`, the write was not sent. Stop the whole mutation loop immediately and do not confirm later items during the blocked window. Preserve prior receipts, mark only the current item not sent, keep later items remaining, honor the largest `retry_after_seconds` plus jitter, then re-prepare only the unchanged remainder and request one fresh consolidated approval. Never repeat completed work or reuse the confirm token. Any sent or uncertain result follows operation recovery instead.
```

```text
Compare yesterday's spend and CPA for these three product_refs. Use one batch overview request, require meta.complete=true, and report missing scopes as unknown; do not run one overview request per product.
```

```text
Find every Ad whose Campaign name contains "partnership" and spend is greater than 200 in this product for the last 7 days. Use group_by=ad and one server-side AND filters plan. Use the advertised metadata field schemas. Return full account, Campaign, AdSet, and Ad IDs/names plus configured_status, effective_status, daily_budget, lifetime_budget, currency, money_unit, budget_level, bid_strategy, objective, optimization_goal, billing_event, conversion_event, pixel_id, and app_id. Keep page_size<=50 and paginate serially on one source anchor. Preserve every ad_id; after retrieval, deduplicate exact ad_name values and classify language in the client. If the complete table is large, use grouped insights_export_csv with the identical filters and return its artifact.
```

```text
For this product, tell me today's AppsFlyer paid count and revenue. Keep Meta ad metrics and MMP metrics separate.
Use the cleaned product-scoped MMP summary. Do not use per-ad funnel visualization for aggregate totals.
```

## Google Ads Insights

```text
Use AdsAgent Google Ads MCP. Run setup_get_status, inspect agent_method_profile, then google_ads_accounts_list. Pick an enabled non-manager customer. When the profile is advertised and insights_query_consistent is in the client-local catalog, use one query_contract_version=1 request with consistency=cached; otherwise use the advertised native fallback or native overview tool.
```

```text
Compare these Google Ads customers over the last 7 days. Prefer one insights_query_consistent scopes request when adsagent_agent_methods_v1 is advertised and the tool is in the client-local catalog; otherwise use the advertised native fallback or google_ads_insights_overview_batch. Do not fan out one request per customer or sum visible rows.
```

```text
Report Google Ads as_of as read-only ledger observation time. Do not claim Meta-style require_fresh or mutation verification.
```

```text
For this PMax campaign, summarize asset and campaign performance only after confirming the customer ID is owned by the authenticated user.
```

## TikTok Insights

```text
Use AdsAgent TikTok MCP. Run setup_get_status, discover my TikTok advertisers, then ask which advertiser's yesterday data I want to inspect.
```

```text
For these TikTok advertisers, inspect agent_method_profile. Prefer one query_contract_version=1 insights_query_consistent scopes request when advertised and present in the client-local catalog; otherwise use the advertised native fallback or insights_query_batch_overview. Preserve result order and report server totals and completeness.
```

```text
If TikTok returns 429 or 503, follow Retry-After and the AdsAgent reliability skill instead of retrying in parallel.
```

```text
If TikTok returns structured dependency_unavailable without task_ref, honor retry_after_seconds and retry the identical bounded read once. If it returns task_ref, poll only that task. At terminal completion consume the result directly only when source_anchor equals result.source_snapshot; never rerun page 1.
```

```text
For TikTok page 2 and later, use the returned opaque single-use continuation with the unchanged tenant, advertiser, authorization route, dates, grouping, filters, order, page size, and source snapshot. Never add Meta min_as_of. If the continuation is replayed or expires, restart the identical page 1 serially.
```

```text
Use TikTok require_fresh, since_launch, task_ref polling, and delivery receipts only when each capability is advertised. An age-only result or immediate write success is not mutation verification, and a TikTok receipt is not Meta config_verified_live evidence.
```

```text
If TikTok advertises mutation_receipts=true plus delivery prepare, confirm, and operation-get tools, prepare first, confirm once after approval, and recover uncertain outcomes with operation-get. Never replay the write.

Before TikTok Quick Create, inspect readiness.status, reason_code, retryable, supported_ad_formats, create_eligible, and next_action. If one or more pending or historical verification rows ask for creatives_reconcile, send 1..20 IDs in one call and never fan out per creative. Treat upload_failed as terminal for that upload attempt and follow its returned remediation. Continue only when readiness.create_eligible=true. To append one ad group and ad, use append_mode=append-campaign with only target_campaign_id. To append one ad, use append_mode=append-adgroup with only target_adgroup_id. For an eligible local Smart+ image creative, do not supply CDN image URLs, CAROUSEL_ADS, or provider CTA/music/identity IDs; let the server verify and map the creative and inherit image-family defaults. Show the resolved parents, inherited settings, and call_to_action_configured, obtain explicit approval, and confirm once. Poll only with task_ref; recover uncertainty through operations_get(operation_ref=...) on the original route. A failed_proven task requires corrected input, a new prepare, and fresh approval, never replay.

When TikTok advertises copy receipts, prepare same-advertiser copies with copy_ad_quick_copy, structural clones with copy_ad_clone_structure, or owned successful-task recreation with campaigns_recreate_from_task. For grouped append, send one bounded 1..20-item server plan, show every source and destination parent plus disabled initial delivery, approve once, and consume item-level receipts. Never transfer unsupported media across advertisers, guess a parent by name, or replay a failed, partial, or uncertain source task.

For TikTok status, budget, or bid changes, use only the exact tools advertised in agent_method_profile. Keep decimal advertiser-currency budget/bid values and native ad_group roles; never send Meta cents. Read overview_get_live_configs when advertised, prepare first, show before/requested summaries, confirm once after approval, and recover an uncertain operation on its exact original authorization route.

Use TikTok optimization only when agent_method_profile.optimization.available=true. optimization_evaluate produces read-only recommendations from complete fresh cached evidence. An accepted recommendation must still produce a new management prepare summary and explicit approval; never auto-confirm. Treat notifications as in-app only unless setup advertises another delivery capability.

For TikTok product MMP totals, require capabilities.mmp_product_aggregate_reads.available=true and use one mmp_insights_get_product_event_today or mmp_insights_query_product_event_summary call. The server fixes channel_pid=tiktokglobal_int. Keep MMP count/unique/revenue separate from delivery metrics and treat AppsFlyer adset as an adapter field for native ad_group.
```

## Google Ads Insights

```text
For Google Ads page 2 and later, use the returned opaque continuation with the unchanged customer, login-customer route, dates, grouping, filters, order, page size, and source snapshot. Never add Meta min_as_of. On snapshot_expired or replay rejection, restart the identical page 1 serially.
```

```text
Treat Google Ads Insights as a cached read-only ledger. Native write capabilities are separate: use only their advertised prepare, approval, confirm, and receipt contracts. Do not infer mutation-aware freshness or live configuration verification from a native write receipt.
```

## Meta Copy And Comparison

```text
Compare the ad created on May 16 with the live version today. Tell me what targeting changed.
Return a Markdown diff table. Do not expose raw task logs.
```

```text
Prepare a copy of this winning ad into the target account with 5 adsets and a $50 daily campaign budget. Show me the approval summary before creating anything.
```

```text
After the bounded Ad read is complete, preserve each source ad_id and ad_account_id, deduplicate exact Ad names, and group the remaining Ads by my explicit language rules. For multiple distinct source Ads, use one copy_ad_quick_copy grouped_plan prepare. Show the paused-by-default structure, every settings_source_ad_id, budget, bid, and geo_targeting_override. Do not confirm until I explicitly approve; then use the returned token once and poll its task_ref to terminal.

For that grouped prepare, use creation_contract_version=3 and request_mode=grouped. Each destination Campaign uses campaigns[].campaign_name; each optional AdSet name uses adsets[].adset_name; each source selector uses ads[].source_ad_id; optional target Ad names use ads[].ad_name. Use the advertised naming fields and never emit bare name for a new request. If prepare returns adsagent_request_incomplete with invalid_fields, correct only those public fields and retry prepare once, never confirm automatically.
```

```text
For QuickCreate, check expires_at and confirm the single-use token within 15 minutes only after I approve the displayed summary. If confirm_token_invalid is returned, prepare again, show the fresh summary, and ask me again. Poll the returned task_ref with response_mode=compact. On no_create_permission, send me to /dashboard/assets/fb-users; never enable or modify customer permissions automatically.

Append new AdSets and Ads to an existing Campaign with `append_mode=append-campaign` and `target_campaign_id`. For a CBO parent, omit Campaign budget and match the live parent bid strategy (or omit `execution.bid` to inherit); parent lifetime budgets stay `lifetime` in preview and approval summaries. For an ABO parent, explicit `execution.bid` overrides neighbouring Ad Sets; `bid_cap` and `cost_cap` require a cap, while `lowest_cost` and `target_roas` refuse a cap with `create_input_conflict`. Append Ads to an existing AdSet with `append_mode=append-adset`, `target_adset_id`, `execution.campaign_count=1`, and `execution.adset_count=1`; this creates no Campaign or AdSet and inherits the existing parent budget. Never send `append_mode=existing`, `existing_campaign_id`, `existing_adset_id`, or `product_ref` to QuickCreate. If prepare returns bounded `invalid_fields`, correct only those fields once, show the new summary, and obtain fresh explicit approval before confirm.

For a Web CBO launch, set `destination.type=web` with `web_url` and `execution.budget.level=campaign` (add timezone-qualified `execution.end_time` for `lifetime`). For a Web ABO launch, use `execution.budget.level=adset` or per-group `groups[].budget` without shared amounts. QuickCreate defaults to PAUSED; pass `activation={"requested":"active"}` only when I explicitly ask to start delivery. For EU/EEA targeting in QuickCreate, verify `compliance_payor` and `compliance_beneficiary` on the saved template with `templates_get` (or save them via `templates_update`) before preparing. For in-place media replacement on an existing Ad, look up the exact uploaded file name with `creatives_list`, prepare with `ads_replace_creative_prepare` (`ad_account_id`, `ad_id`, `creative_name`, optional `ad_name`), and confirm once with the returned `confirm_tool`.

Always send `destination.type=web|app`: web uses `web_url`; app uses at least one of `app_id`, `store_url`, or `deep_link` and no `web_url`. To select this upload batch, call `creatives_list` with timezone-aware `created_from` (inclusive) and `created_to` (exclusive). At terminal status, require `result.create_reconciliation.reconciled=true` and report each `ad_name` plus available `selection_key`/`selection_keys` and `ad_id`. If `create_reconciliation.next_action` is present, call that exact bounded read once with `retry_write=false`; use the live delivery fields for current status, never to infer spend or replay the write. Claim exact zero only when `metrics_evidence.zero_proven=true`; otherwise report no observed metrics and say the exact amount is unproven. Treat `recovered_by_url_fallback` as compensated, not a reason to recreate.
```

```text
Find the latest successful copy task for this ad, then compare the creation snapshot with current Meta state.
```

```text
Reverse-engineer this Meta AdSet into a reusable template. Treat the result as
an unsaved preview. Show the template identity and source, then wait for my
explicit request before saving. Before any save, require the live Hosted tool contract
to expose snapshot-import semantics, its bounded public write schema,
normalization/rejected-path behavior, immutable read-back identity, and
machine-verifiable readiness fields. A tool name or write capability alone is
not enough; if that contract is absent, stop before writing. Never send a
metadata-only payload made from source references, names, tags, and overwrite.

After one accepted create/update under that contract, use
write_accepted_unverified until the exact template_name is found, then
saved_unverified until the Hosted template response contract returns machine-verifiable
snapshot readiness for the write-bound immutable revision/digest and accounts
for campaign_params, adset_params, ad_params, normalization, and an explicitly
complete rejected-path report. If persistence is verified but the fresh-read,
prepare-revision, or confirmation-token binding is missing, use
snapshot_persisted_unbound, never snapshot_verified, and do not launch.

If exact read-back is missing or wrong, report "write accepted; persistence
unverified." If the intended object exists but its config maps are empty
without authoritative not-applicable/runtime-required coverage, or it is
legacy_projection, persisted=false, default-only, missing readiness/revision,
or otherwise drops targeting, Pixel/app/event, placements,
creative/copy/CTA/URL, budget, or bid, report "saved but not launch-safe" and
do not call campaigns_quick_create. A response with
code=adsagent_request_incomplete and category=template_request_incomplete but
without public invalid_fields or required_fields is an operator handoff, not
permission to guess fields, overwrite, or retry.
```

```text
List or view my saved Meta Ads templates with templates_list or templates_get.
Delete an exact named Meta template only when I explicitly request it, using
templates_delete. Rename an exact Meta template through templates_update and
read the new exact name back; never delete and recreate it. If I do not name a
channel, ask whether I mean Meta, Google Ads, or TikTok before choosing a
specialized skill or tool.
```

## Output Discipline

```text
When using AdsAgent, first decide the smallest data scope needed: date, entity, grouping, and row budget. Use aggregated/cleaned reads first. Return Markdown only.
```

## Agent Scheduled Tasks

```text
Create a daily 09:30 reminder in Asia/Kuala_Lumpur in this existing thread. Treat it as reminder-only, read the saved schedule back, and do not claim it executed until the scheduler exposes a run record.
```

```text
Create a daily AdsAgent monitoring task for this product_ref. Use a versioned rule, server-side batch, complete coverage, bounded retry, and an append-only run log. Read the schedule back and run the same entrypoint once now. Do not change delivery unless the hosted MCP advertises every required prepare, confirm, receipt, and read-back capability.
```

## Meta Durable Refs (Phase 6)

```text
After setup_get_status, if capabilities.mutation_lifecycle is advertised, persist approval_ref and plan_digest from every prepare. After I explicitly approve, confirm with the operation-specific confirmation tool named in next_action, using approval_ref and expected_plan_digest — never rebuild the write JSON from chat memory. If I lose the chat turn, recover with operations_get_approval(approval_ref=...) or operations_get(mutation_ref=...) exactly; legacy confirm_token tools are compatibility-only, not primary recovery.
```

```text
When a creative library delete, folder rename, or upload returns mutation_ref or upload_ref and the MCP response is lost, call operations_get with that exact ref before retrying. Do not repeat the write until the receipt state is known.
```

```text
When a direct config write (templates_create, products_save_funnel_events, mmp_connect, fb_users_update_permissions, notifications_ack, or tasks_cancel) returns mutation_ref and the response is lost, recover with operations_get(mutation_ref=...) before any retry. Never reconstruct the write payload from chat memory.
```

## Failure Handling

```text
If AdsAgent returns a concurrency limit, wait according to Retry-After and retry with backoff instead of surfacing the first error to me.
```

```text
If AdsAgent returns operator-review, stop and give me a handoff for the AdsAgent operator. Do not retry with guessed payload changes.
```
