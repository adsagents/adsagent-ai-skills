# Changelog

## Unreleased

- Explain per-group bids, interests, and landing pages for Meta web launches,
  target ROAS floors as multipliers, and random interest pack counts.
- Extend Meta DSA guidance to Euro area and Global targeting. Cover exclusions,
  ad account defaults, and the source shown for approval.
- Clarify Meta launch and copy defaults, grouped append, CBO and ABO bids,
  lifetime budgets, EU/EEA disclosures, and in-place media changes. Use live
  tool definitions for inputs.
- Total Meta product KPI cards by `product_ref` across every ad account, list
  each account with spend, and never let one account stand for the product.
- Locate repeated routing references before reading the matching skills.
- Reuse identical routing and data rules within a task while checking each workflow separately.
- Guide `meta-copy` to confirm approved cards one per turn, reading each result before sending the next, and stop on the first quota deferral.
- Build separate OpenAI plugin ZIPs for Meta, Google Ads, and TikTok Ads.
  Bind each OAuth resource to its channel's MCP URL and check it on import.
- Add Google Ads and TikTok Ads guides for performance charts, approval
  summaries, and checking uncertain changes without submitting them again.
- Route AdsAgent stale session errors directly to the reliability skill.

## 0.7.90 - 2026-12-22

- Align the OpenAI Meta plugin metadata with its published listing, and add
  `--plugin-name` to `scripts/build_openai_plugin_zip.py`.

## 0.7.89 - 2026-12-22

Align tool references with the published services and add an OpenAI plugin
package built from the shared skills.

- Check `diagnosis_*`, `render_*`, and `launch_*` references, and register the
  ten tools that the earlier check skipped.
- Google Ads has no name-lookup tool. Name searches now use the `search` filter
  of `google_ads_insights_overview_query`.
- Deep diagnosis supports the Meta and TikTok connectors only. The contract also
  covers connections that can read reports but cannot start a run.
- Meta confirmations use the exact `confirm_tool` in the prepare result, normally
  an operation-specific `operations_confirm_*` tool. `overview_update_confirm` and
  `products_delivery_pause_confirm` remain compatibility fallbacks.
- Match the capability gates of eleven TikTok tools to the published manifest.
- Add shared Meta workflows, an approval card guide, and a chart and freshness
  guide. Claude, Cursor, and ChatGPT use the same files.
- Add `packaging/openai/meta` and `scripts/build_openai_plugin_zip.py`. The script
  builds a standalone ZIP or refreshes a downloaded release ZIP. It rejects
  cross-channel references, deprecated or unavailable tools, broken links, and
  skills of 25 KB or more.

Keep one editable source for each shared skill reference.

- `scripts/sync_shared_references.py` copies `connection-routing.md` and
  `data-boundary.md` from `skills/` into every skill folder. Its `--check` mode
  and the pack validator fail when a copy is missing, changed, or a symlink.
- The OpenAI package builder removes the connection-selection guide and its link,
  because that package has one OAuth connection. It rejects other
  multi-connection text. The Claude, Cursor, and Codex skills are unchanged.

Resolve historical Codex review findings still present in the current pack:
route a diagnosis request to setup, recovery, or notifications only when that
is the requested action, and keep scheduled diagnoses on the refusing skill;
stop a stalled docs MCP probe at its timeout, even when the child ignores
terminate, while keeping only a bounded stderr tail; and exercise unsafe
reference rejection. Coordinated plural template
modifiers keep the router contract's order-independent `meta-copy` route.

Clarify native read completeness and stale client-catalog fallback, scheduled
write read-back, required template guides, supported copy fields and statuses,
fresh-copy Page selection, optional docs MCP dependencies, and Cursor/Claude
installation examples.

Keep QuickCreate `target_*` placement in the field table. TikTok name lookup is
not enabled for every account: when `entities_lookup_by_name` is absent from
the client-local catalog, ask for the exact ID instead of guessing. A test now
parses every published JSON example and pins `enabledPlugins` to an object.

## 0.7.88 - 2026-10-23

Meta `products_list` accepts an optional `view=refs` that returns only product
identities and spend sort fields, up to 100 per page. The default view is
unchanged. Pages share a short-lived snapshot. If the server rejects a
continuation, discard prior pages and restart without a cursor.

Confirmation guidance follows the live schema for displayed approval values
and copies them exactly from the approved summary. Approval handles do not
describe the whole confirmation payload.

Creative ranking guidance respects the tool's advertised time window.

## 0.7.87 - 2026-10-21

Version 0.7.87 points cloud-folder refresh at `creatives_cloud_refresh`.

`creatives_cloud_status` is read-only and does not queue work. Calling
`creatives_cloud_refresh` queues a refresh of connected cloud folders on
Meta, Google Ads, and TikTok. `creatives_refresh_cloud` still answers until
2026-11-18; its replacement is now `creatives_cloud_refresh`.

## 0.7.86 - 2026-10-20

Version 0.7.86 moves the release-tag check out of this repository.

Directory review scans the whole tree. The check that asks GitHub whether
the release tag is published now runs in adsagent-ops
(`bin/check-skillpack-release-tag`) before a skill-pack pull request is
merged. This repository no longer starts git or requests the GitHub
release page.

## 0.7.85 - 2026-10-20

Version 0.7.85 teaches exact-name creative lookup: pass `names` (1-50 exact
file names) to `creatives_list` once to get every uploaded and cloud match
with `missing_names`, instead of repeated `q` searches.

## 0.7.84 - 2026-10-19

Version 0.7.84 teaches named country and language targeting, grouped creation
with one approval, read-only Drive cloud folders in the creative library, and
closed Meta Insights live refresh.

Meta Insights live refresh is not open. Agents read the stored ledger with
`consistency=cached` or `consistency=fresh_if_available` and use the data
as-of time. The skill no longer tells agents to send a strict refresh,
`min_as_of`, or `after_mutation_ref`.

- Creative library guidance covers read-only Google Drive cloud folders on all
  three channels: `creatives_list` returns uploaded and cloud files together,
  a cloud file's `selection_key` is used like any creative, and
  `creatives_cloud_bind` returns the one-time link to connect a folder (up to
  10). `creatives_list_cloud` and `creatives_refresh_cloud` are deprecated
  until 2026-11-18.

- Use country and language names for creation. Keep requested media groups in one approval, revise supported draft choices, and append missing groups after a resolved partial result. Meta creative rankings use cached evidence with visible freshness and coverage.

## 0.7.83 - 2026-10-19

Version 0.7.83 removes process-environment reads from this repository.

Directory review scans every file. The skill-pack root, update-reminder
cache directory, and public manifest paths are arguments. The docs MCP
image starts with `python -m skill_pack_mcp --root /app`. The stdio probe
gives its child a fixed literal environment. The release-tag check is
unchanged: git still uses a fixed PATH and `GIT_TERMINAL_PROMPT=0`.

## 0.7.82 - 2026-10-19

Version 0.7.82 keeps the release-tag check from reading the process environment.

`scripts/validate_release_manifest_tag.py` starts git with a fixed PATH and
`GIT_TERMINAL_PROMPT=0`. It does not copy parent variables. Tag lookup and the
GitHub release page stay anonymous requests to the public repository.

## 0.7.81 - 2026-10-19

Version 0.7.81 keeps one skill tree at the repository root.

Directory review scans the whole repository, so the generated plugin tree is
gone and the marketplace source is `./` again. Claude, Cursor, Codex, and
Glama read that root. The Cursor logo is the public image on adsagent.md,
and this repository no longer ships that image file. Credential environment
reads and the in-repo drift checker are removed. Drift comparison runs
outside this repository and still does not block a pack release.

## 0.7.80 - 2026-10-19

Version 0.7.80 points name lookup at `entities_lookup_by_name` and
`prepare_groups`.

Each channel skill finds campaigns, ad groups, and ads by name with
`entities_lookup_by_name`, then prepares from `prepare_groups`.

Claude plugin directory review scans `plugin/`. That directory is generated
from `skills/`, `.mcp.json`, and `.claude-plugin/plugin.json`. The marketplace
entry `adsagent` keeps the name `adsagent` and sets `source` to `./plugin`.

## 0.7.79 - 2026-10-18

Version 0.7.79 prefers one same-kind batch approval for multiple entities.
Keep exclusions visible and distinguish frozen uncertain rows from resumable
unsent rows. Advertised batch continuation retains the original agreement;
legacy quota recovery still requires fresh approval. Exact fields come from
the live schema. Atomic and legacy approvals retain their existing contracts.

Version history for the AdsAgent tri-channel skill pack.
The GitHub repo stays `adsagent-ai-skills`; Claude plugin slug is `adsagent`.

## 0.7.78 - 2026-10-18

Version 0.7.78 corrects product-card and template guidance.

Insights skills treat templates as saved ad-creation objects. Product-card
queries name registered channel tools. Meta funnel counts distinguish missing
values from zero. Google and TikTok guidance does not advertise funnel reads.

## 0.7.77 - 2026-10-18

Version 0.7.77 adds deep diagnosis guidance and the published-tag release check.

The release-manifest tag check
(`scripts/validate_release_manifest_tag.py`) passes only when the referenced
tag is published on origin, the tagged tree carries that version, and the
GitHub release behind `release_url` exists. A local-only tag or a tag on the
wrong commit no longer passes.

New cross-channel `adsagent-diagnosis` skill for the
user-triggered deep diagnosis. It teaches when to call the `diagnosis_*`
tools (user request or clear 诊断 / 体检 / 审计 / 账户检查 intent, never
on a schedule), the status-confirm-run flow that spends the window's one
run, how to explain a structured report without inventing numbers, and
how to route recommendations through the same-channel prepare and
approval path. Router, routing contract, deterministic routing model,
and validator register the new skill.

## 0.7.76

Version 0.7.76 is the stage 1 safety release:

- Meta: removed the two deprecated confirmation tools from guidance. Every confirm
  now uses the tool named in the prepare result's `next_action`. Added the unified
  update tool, ad copy read and edit, dry-run (`validate_only`) rejections, amount
  guard, and `needs_input` handling.
- New skills: `google-ads-create`, `google-ads-manage` (location and language are
  required; real writes only on test accounts in test flows) and the cross-channel
  `adsagent-approvals`.
- Public-safety cleanup: removed risk-control numbers, private repository names and
  commit numbers, and internal workflow text; `docs/safety.md` now says tool names
  are public. The README lists ChatGPT, Claude, Codex, and Cursor.
- Replaced the frozen tool-manifest snapshots and provenance lock with a warn-only
  drift check against the services' current public tool-name manifests.
  Only warnings were tolerated in CI: exit 1 from `block-removed` mode failed
  the job. That check no longer lives in this repository.
- The approval contract now covers approval-backed writes only; direct operations
  such as TikTok `creatives_abandon_upload` and `support_report_error` keep their
  own contract. The routing contract classifies Google prompts by object and read
  intent, and new write tools record their expected capability in the drift
  reference.

Version 0.7.75 names the prepare-only Meta delivery tools for Ad Set budget
(`adsets_prepare_budget_change`), Ad Set bid (`adsets_prepare_bid_change`) and
Ad status (`ads_prepare_status_change`) alongside the existing campaign and
Ad Set status prepares; the older `overview_update_*` entrypoints remain
callable for cached clients. Confirmation guidance now names the
operation-specific confirmation tool from `next_action` instead of the
retired generic approval executor. The Meta public manifest pin refreshes to
guide `2026-10-14.3`; Google (`2026-10-04.1`) and TikTok (`2026-10-07.1`) pins
are unchanged.

Version 0.7.74 binds multi-tenant OAuth workflows to their selected client
connection through prepare, approval, confirm, task polling, continuation and
permitted retry. New flows select an explicitly chosen account, a uniquely
verified object owner, or the sole available connection; ambiguous or incomplete
ownership needs an account choice. Every skill ships the routing contract, and
scheduled runs retain each channel's connection. A stdlib client-adapter guard
validates routing and restorable handle context without dispatching tools or
handling credentials. Hosted clients must integrate the guard to enforce it.

Version 0.7.73 declares the hosted privacy policy in the Claude plugin manifest
and replaces the general product devbox bootstrap with repository-local Python
validation setup. Cloud images must provide uv; the bundled setup no longer
downloads and executes shell installers, installs unused shims, or changes
shell profiles and system links. Directory review notes explain the OAuth-only
MCP configuration and the retained display-only Cursor logo.

Version 0.7.72 guides agents to retain a model-visible support reference and
report repeated failures or disputed data under the channel's consent policy.
Reporting remains observational, idempotent, and free of conversation text,
raw parameters, credentials and provider responses. It never authorizes replay.

Version 0.7.71 guides installed Claude users through only the requested channel:
client MCP OAuth, provider authorization, account discovery, and initial sync
remain distinct, with a return to the original task. Meta and TikTok prefer
their advertised begin/check flow and wait for human completion; Google uses
an available Meta connection or its own website without requiring a Meta ad
account. OAuth credentials stay bound to each hosted resource. Current public
manifests from all three services replace the August snapshots. Retired Meta
notification configuration is replaced by alert/MCP Events guidance, and
Google's cached query limits no longer imply that all native writes are absent.
Pins are refreshed to Meta `2026-10-08.2`, Google `2026-10-04.1` (113 tools),
and TikTok `2026-10-07.1`. Meta guidance now covers unsupported lead-ad
creation/copy, prepare-only status and budget tools confirmed through
operations approvals, and the `render_ads_console` widget.

Version 0.7.70 keeps behavioral instructions inside the installed bundle,
limits remote responses to task data and tool/capability contracts, and makes
privacy, support, and channel-specific effects explicit for Claude Directory
Bundle submissions. Scheduled-task guidance is scoped to AdsAgent workflows.

Version 0.7.69 aligns the setup entrypoint with bundled plugin OAuth and keeps
the dashboard install prompt as the non-plugin fallback. TikTok guidance
distinguishes approval-backed ad changes from advertised direct operations.
Notification status checks stay read-only; an explicitly requested or already
authorized scan discloses alert changes and possible external delivery.

Version 0.7.67 honors task polling delays and a bounded local waiting budget,
preserving the task reference instead of resubmitting work. The retry reference
now reads structured MCP and JSON-RPC error envelopes and selects the largest
finite positive delay across applicable fields. Parsing a delay does not
authorize write replay or bypass approval.

Version 0.7.66 adds a Cursor plugin manifest (`.cursor-plugin/plugin.json`) plus
root `mcp.json` for Cursor Marketplace submission, alongside the existing Claude
plugin bundle (`.claude-plugin/` + `.mcp.json`). Both MCP files declare the same
OAuth HTTP endpoints without bearer headers.
Version 0.7.64 adds a narrow Anthropic Claude plugin directory mirroring
exception to LICENSE.md so the community marketplace can pin commit SHAs
without treating the pack as open source. Connectors Directory MCP listings
remain URL-only and unchanged.
Version 0.7.63 bundles hosted MCP connection metadata with the Claude plugin.
Install `adsagent@adsagent` from this marketplace to get skills plus root
`.mcp.json` HTTP endpoints (Meta, Google Ads, TikTok) without pasting dashboard
install prompts. Anthropic Connectors Directory registration remains a separate
MCP-only path and is not this plugin package.
Version 0.7.62 completes Meta Phase 5 direct-write `mutation_ref` guidance
(templates, interests, products, permissions, MMP, setup, notifications,
tasks) and pins the Meta manifest to prod `1ffa06f7` (guide `2026-08-14.13`).
It builds on 0.7.59 Phase 6 durable-ref adoption: prefer
`operations_confirm_approval` with `approval_ref` and `expected_plan_digest`,
recover lost context via `operations_get_approval` /
`operations_get(mutation_ref|upload_ref=...)`, and treat legacy `confirm_token`
tools as compatibility-only.

AdsAgent helps operators analyze ad performance across Meta, Google Ads, and TikTok, compare safe platform state where supported, and prepare safer ad workflows. This repository teaches AI agents how to use AdsAgent responsibly without exposing internal tool catalogs, payload schemas, validation internals, or backend implementation details.

The operating model is B2B and resource-aware:

- answer operators in Markdown,
- fetch only the data needed for the user's question,
- prefer cleaned and aggregated reads,
- do not read raw rows in normal agent conversations,
- summarize before expanding,
- preserve server stability by respecting AdsAgent MCP retry and concurrency contracts.

Version 0.7.4 adds `agent-scheduled-tasks`, which teaches agents to distinguish reminder-only jobs from auditable execution, create deterministic schedules, read them back, run them once, and report execution proof honestly. It does not add an AdsAgent-hosted scheduler or bypass platform capabilities. Agents reuse top-level `client_skill_pack` from `setup_get_status`; they never run a separate version poll or automatic update.

Version 0.7.5 makes Meta partnership-copy behavior explicit: partnership and boosted-post ads use deep copy, unsupported fresh mode stops before approval, and cross-account eligibility failures are never retried automatically.

Version 0.7.6 keeps Meta candidate selection server-side with bounded pages, spend thresholds, deterministic name deduplication, and self-correctable public query validation.

Version 0.7.7 keeps Meta filtering server-side while making exhaustive Ad reads lossless: agents retain every `ad_id`, paginate serially with an unchanged filter, and aggregate duplicate Ad names only after all requested pages arrive.

Version 0.7.8 teaches agents to preserve an opaque MCP `support_ref` for unresolved error handoff without exposing tokens or raw payloads. It also separates Meta `scope_unavailable` from Meta creation permission.

Version 0.7.9 makes completed Meta consistency tasks terminal evidence: agents consume the bounded task result directly instead of querying page 1 again, and later pages use a fixed source watermark through `min_as_of` so a long read stays on one snapshot.

Version 0.7.10 adds safe grouped Meta copy guidance: one seed per target Campaign, remaining distinct Ads appended only after the target AdSet exists, explicit country or worldwide-minus-country targeting frozen in approvals, and a hard stop when the requested settings reference is missing.

Version 0.7.11 adds bounded Meta structured filtering across hierarchy names and IDs, performance metrics, configured/effective delivery status, budgets, objectives, events, Pixel, and App metadata. Conditions are server-side AND filters; exact Ad-name deduplication, language classification, and business grouping remain client responsibilities, while large exhaustive results use a grouped export artifact.

Version 0.7.12 routes multiple distinct Meta source Ads through one server-owned `grouped_plan` prepare. Agents verify the explicit settings-source order, geography, budget, bid, and paused-by-default structure in one approval, then consume the returned single-use confirmation token exactly once. Existing single-Ad, structure-clone, and recreate workflows remain compatible.

Version 0.7.13 corrects Meta scope recovery: `scope_unavailable` alone does not prove another workspace/token. Agents run bounded setup and matching discovery once, retry the identical read once only when the scope remains listed, then preserve `support_ref` for operator review without changing customer permissions.

Version 0.7.14 aligns Meta creation with the hosted v2 contract: canonical single/grouped copy examples, path-scoped legacy compatibility, typed QuickCreate launch fields, and one safe prepare-only correction for public `invalid_fields`. Confirm/write calls remain approval-gated and are never retried automatically.

Version 0.7.15 aligns the Hosted onboarding prompt with that Meta v2 creation contract: read the bounded creation resource, use canonical single/grouped fields, correct public `invalid_fields` on prepare at most once, preserve `support_ref` on repeat failure, and poll the returned `task_ref`.

Version 0.7.16 removes public name-role ambiguity. New creation clients read both bounded contract resources and use explicit `campaign_name`, `adset_name`, `ad_name`, `template_name`, `new_template_name`, `folder_name`, and `interest_pack_name` fields. Exact-path legacy `name` inputs remain compatible, but agents never emit them for new requests or move them across object roles.

Version 0.7.17 adds the bounded Meta metadata contract. Agents keep configured delivery state, effective delivery outcome, write targets, task lifecycle, money units, budget ownership, bid strategy, optimization goal, and source evidence in distinct roles. New status mutations emit `target_configured_status`; legacy `status` remains accepted only by the exact hosted mutation tools.

Version 0.7.18 aligns Google and TikTok recovery with their optimized Hosted MCP paths. Agents handle structured dependency failures without inventing tasks, consume verified terminal results without rerunning page 1, and restart expired Google snapshots from an unchanged first-page request.

Version 0.7.19 pins exhaustive Meta pagination to one completed cached snapshot and distinguishes confirmed rejection from uncertain write outcomes. Agents continue page 2 and later with the first-page source anchor, never replay an uncertain write, and only start a fresh task with fresh approval after the server proves the prior write was rejected or not created.

Version 0.7.20 makes Google and TikTok continuation rules platform-specific. Agents keep the original scope, route, ordering, page size, and source snapshot bound to each opaque continuation; they never apply Meta `min_as_of` to another channel. Expired or replayed continuations restart the identical first page, while uncertain writes remain receipt-recovery only when the hosted capability profile advertises those tools.

Version 0.7.21 makes terminal Meta create/copy failures actionable without exposing raw diagnostics. Agents report each bounded `result.failures.items` entry, follow its public `next_action`, never retry the unchanged write, and hand off only unclassified items or explicit operator-review states.

Version 0.7.22 makes Meta export delivery lossless across MCP clients. Terminal `insights_export` polls retain `result.artifact`; agents send its opaque short-lived `download_url` byte-for-byte to HTTP GET and never redact, rebuild, decode, truncate, or substitute it. Expired or missing links require a newly requested export.

Version 0.7.23 distinguishes local pre-send Meta quota admission from uncertain writes. Agents recover only from the strict `mcp_meta_quota_deferred` contract, preserve completed batch receipts, wait for `retry_after_seconds`, and re-prepare the exact same entity/value with fresh approval. They never reuse a confirm token or replay a sent/uncertain write.

Version 0.7.24 publishes the canonical Meta QuickCreate Append contract. Agents use `append_mode=append-campaign` with `target_campaign_id`, or `append_mode=append-adset` with `target_adset_id`; append-adset creates only Ads and inherits the existing parent budget. Unsupported legacy fields receive bounded `invalid_fields`, which may be corrected on prepare once before a new summary and fresh explicit approval.

Version 0.7.25 makes partial Meta Ad-create recovery receipt-driven. Agents report each bounded failed Ad and follow its returned retry flags, preserve already-created Ads, and prepare a new task only when `manual_new_task_allowed=true`. AdsAgent may split bulk Ad writes into configurable sequential chunks as a defensive reliability policy; the chunk size is not evidence of a fixed Meta platform limit.

Version 0.7.26 added TikTok-native Quick Create append guidance and the original single-row creatives_confirm_upload readiness step, which version 0.7.28 supersedes with bounded batch reconciliation. Agents distinguish `append-campaign` from `append-adgroup`; every append remains prepare-first, explicitly confirmed once, and receipt-recovered on the exact original route.

Version 0.7.27 adds a plan-level circuit breaker for strict pre-send Meta quota admission. On the first qualifying `mcp_meta_quota_deferred`, agents stop all later confirms, preserve completed/current/remaining partitions, wait for the largest `retry_after_seconds` plus jitter, and re-prepare only the unchanged remainder under one fresh consolidated approval. They never reuse a confirm token or replay completed, sent, or uncertain work.

Version 0.7.28 adds TikTok creative readiness recovery. Agents inspect the server's normalized readiness reason, retryability, supported formats, eligibility, and next action; reconcile 1..20 tenant-owned pending or historical verification rows in one bounded server call; never fan out per creative; and treat terminal upload failure as requiring the returned remediation before Quick Create or append.

Version 0.7.29 aligns TikTok Quick Create task receipts. Agents poll the returned opaque `ttask_*`, keep the internal `task_id` as legacy compatibility only, recover historical UUIDs that were mislabeled as `task_ref`, consume bounded terminal created-object and failure receipts, and never replay an uncertain or failed write.

Version 0.7.30 closes the TikTok Smart+ image-append contract. Agents use `task_ref` only for task polling and `operation_ref` only for `operations_get`; for eligible local image creatives, the server verifies advertiser ownership, maps the provider image reference to TikTok's Smart+ wire field, and inherits compatible image-family defaults without asking the agent to invent provider IDs or replay a failed write.

Version 0.7.31 adds controlled notification integration guidance. Agents can inspect masked email, Feishu, Telegram, and Meta Ads Webhooks state, then use prepare, sanitized review, explicit approval, and single-use confirm. Test notifications send exactly one real message only after approval; uncertain Meta subscription results are reconciled by read, never by replay.

Version 0.7.32 clarifies that credential-taking notification integration tools are operator-scoped. Agents use them only when advertised; OAuth Safe Mode keeps them hidden, and agents never solicit integration credentials in chat when the tools are absent.

Version 0.7.33 publishes the notification monitoring contract. Agents distinguish six event-driven Meta Ads Webhook fields from eight cached asset-health checks, report default recharge/token/cooldown thresholds, use the runtime capability map as truth, and never present Webhooks as continuous spend reporting or an Insights replacement.

Version 0.7.34 aligns TikTok's capability-gated management and reuse workflows. Agents use receipt-backed delivery, budget, bid, same-advertiser copy/clone/recreate, complete-evidence optimization recommendations, in-app notifications, manual support reporting, upload abandonment, and TikTok-channel product MMP aggregates only when Hosted setup advertises them. Every write remains prepare/review/explicit-confirm with exact-route recovery; uncertain operations are never replayed.

Version 0.7.34 also publishes a machine-readable release manifest used by all three Hosted MCP services. Meta, Google Ads, and TikTok can refresh the recommended client version from the same immutable tagged release without adding a GitHub request to customer MCP calls; invalid, untagged, or downgraded manifests are ignored.

Version 0.7.35 restores explicit Meta delivery-management discovery. Agents inspect `capabilities.delivery_mutations`, stop for the advertised human permission action when access is disabled, reconnect after access changes, and use distinct confirmation-gated ABO AdSet and CBO Campaign budget paths without substituting budget levels.

Version 0.7.36 reconciles terminal Meta QuickCreate tasks before recovery. Agents require requested-to-created accounting, map Ad names and available creative selection keys to created Ad IDs, treat URL-fallback image-upload failures as compensated rather than retryable, send explicit web/app destination types, and discover recent uploads with a bounded inclusive/exclusive time window.

Version 0.7.37 narrows Skill activation and adds progressive disclosure. A clear single-channel request activates only its specialized Skill; the router is reserved for ambiguous or cross-channel requests. Each `SKILL.md` now contains the decision path and links to bounded references for detailed contracts. Release CI validates documented tool names, required capabilities, and capability gates against pinned public Meta, Google Ads, and TikTok service manifests.

Version 0.7.38 adds the cached Meta product-health contract. Agents keep
connection, account, Page, delivery, and reporting health separate; inspect
coverage and truncation before conclusions; preserve unavailable values as
`null`; and never infer deliverability from a readable connection or Insights
alone.

Version 0.7.39 adds Meta current-entity inventory guidance. Agents distinguish
zero Insights from zero activity, require complete inventory coverage for
entity-existence totals, preserve inherited delivery blockers without
rewriting native status, and pin every paginated read to its first-page
inventory generation.

Version 0.7.47 makes Meta delivery confirmation self-contained across clients
with cached per-conversation tool catalogs. Agents consume inline
`verification_result` first and call a returned live-read `next_action` only
while pending. A local selector miss after `mutation_applied=true` is client
snapshot drift, never a reason to reauthorize, replace the bearer, or replay
the accepted write.

Version 0.7.48 makes Meta template creative-distribution updates deterministic.
Agents use the existing `templates_update` tool with flat `template_name` and
`creative_distribution` fields, never invent a separate distribution tool,
and always read the exact template back before QuickCreate. Hosted also accepts
an exact-mask, revision-bound compatibility patch without silently broadening
or replaying the update.

Version 0.7.49 keeps reads available when a long-lived client has an older
local tool catalog. When setup advertises an Agent Method Profile but its
consistent read tool is absent only from the client selector, agents use the
profile's named native overview/batch fallback (or the documented channel
fallback), preserve native completeness semantics, and do not misreport a
server registration failure. Applied writes remain receipt-bound and are never
replayed.

Version 0.7.54 treats an exact missing template selector as a normal bounded
read result. Agents may continue an already explicitly approved create, while
the same missing result after a write still means persistence is unverified and
must never trigger replay.

Version 0.7.55 separates post-create delivery evidence from spend evidence.
Reconciled Meta create/copy tasks expose one bounded read-only live-config
action for their created Ads; agents execute it once without replaying the
write. Exact zero metrics require `metrics_evidence.zero_proven=true`, while
`mutation_coverage` remains limited to metrics reads using
`after_mutation_ref`.

Version 0.7.57 pins Meta Quick Copy fields to their owning tools. Existing
Campaign expansion uses `mode=new_adsets` with `target_campaign_id` and the
`campaign_status`/`adset_status`/`ad_status` fields; `status_option` remains
structural-clone-only and `append_mode` remains QuickCreate-only.

Version 0.7.53 keeps saved-template workflows available in clients that expose
tools but not MCP Resources. Agents use the request-scoped
`template_mutations.inline_contract`; when `guide_resource_required=false`, an
`Unknown resource` result for the optional template catalog does not block the
guarded write or masquerade as server tool-registration drift.

Version 0.7.52 uses the request-scoped template capability block from
`setup_get_status` before saved-template writes. Agents can distinguish an
authorized `mcp.templates.write` grant from a tool name appearing elsewhere,
then perform the existing exact-name read-back without broadening permissions.

Version 0.7.51 correlates scheduled Meta candidate delivery state by exact
`entity_type` and `entity_id`. Agents read up to 50 explicit candidates in one
bounded live-config batch, require complete one-to-one coverage, and never let
a parent status or an out-of-scope manual change alter the candidate decision.

Version 0.7.50 keeps scheduled Meta workflows safe when a long-lived Work
conversation receives only part of the hosted tool catalog. A matching prepare
remains the live preflight, confirm-side inline verification is consumed first,
and pending recovery uses the profile's native operation fallback. A missing
optional selector before mutation no longer disables read-only rule evaluation;
an unreconciled applied write remains receipt-bound and makes later runs
read-only rather than being replayed.

Version 0.7.46 aligns all three channels with the MCP 2026-07-28 dual-era
contract. Agents keep product endpoints/profiles separate from negotiated
protocol revisions, let the client choose the supported revision, use
stateless `server/discover` for modern connections, and limit session recovery
to negotiated legacy clients. A protocol or guide update alone never requires
MCP re-registration, bearer replacement, customer-permission changes, or an
automatic Skill Pack update.

Version 0.7.45 allows arbitrary natural-language modifiers on direct Meta
template objects while keeping reports, dashboards, charts, and analyses that
describe template performance with `meta-insights`. The router distinguishes a
direct template object from an indirect template dimension introduced by
relations such as `by`, `about`, `showing`, or `using`, instead of maintaining
adjective or entity-name whitelists. Direct lifecycle overrides are limited to
the same Meta-qualified clause, so unrelated email or document templates do
not capture a Meta performance request.

Version 0.7.44 restricts Meta template lifecycle routing to requests whose
verb operates directly on the template object, so analytics reports that
mention templates remain with `meta-insights`. It also makes the exact
server-owned source-import mode the only source-reference-only template-write
exception; all other provenance-only payloads remain non-snapshot writes.

Version 0.7.43 aligns Meta template lifecycle routing and delivery writes with
the current Hosted contract. Explicit template open, reverse-engineer, and
read-back requests route to `meta-copy` even when a template name contains
analytics words. Agents use `templates_list` only for bounded screening and
exact-name `templates_get` before QuickCreate. Manual complete-map templates
may retain an account binding without claiming source-AdSet provenance, and
unsupported object-field writes stop instead of substituting another level.

Version 0.7.42 separates one-entity live configuration checks from historical
Insights. Known Campaign, Ad Set, and Ad status/budget/bid changes call prepare
directly because prepare reads current Meta state without mutating it; optional
read-only preflight uses one typed `overview_get_live_configs` request.
`read_query_too_large` is self-correctable and no longer becomes a false
operator handoff.

Version 0.7.41 synchronizes the Meta `2026-07-27.8` manifest. Bounded
`templates_list` rows now report the same persisted v1 migration state as
`templates_get` without loading full configuration envelopes. Agents still use
the exact-name detail read before QuickCreate prepare.

Version 0.7.40 adds a fail-closed Meta template snapshot contract. A
reverse-engineered result remains an unsaved preview; saving is blocked unless
Hosted first exposes a verifiable snapshot-write contract, every accepted
template write requires exact-name read-back, and affected-template
QuickCreate stays blocked until Hosted returns machine-verifiable persistence,
normalization, revision, rejected-path, and launch-readiness evidence. Generic
template validation without bounded public fields stops for operator review.
This is a client-side safety mitigation; it does not claim that Hosted
persistence or validation has been repaired. Persistence-only verification is
non-launchable until QuickCreate binding is complete, template diagnostics are
bounded and sanitized with completeness flags, and explicit Meta template
list/view/delete/rename requests route through `meta-copy`.
