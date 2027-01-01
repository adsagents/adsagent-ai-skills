# FAQ

## Is the Glama / Docker image the AdsAgent ads MCP?

No. Glama Build → Make Release for this repository deploys **AdsAgent Skill Pack (docs)**: a stdio MCP that lists and reads public `skills/` Markdown plus the hosted URLs from `mcp.json`. It does not implement Meta, Google Ads, or TikTok ads tools and does not proxy OAuth. Production ads MCP remains the hosted HTTP endpoints; clients must authenticate there. See [docs/glama-release.md](glama-release.md).

## Does this repo include the AdsAgent MCP server config?

**Claude plugin installs:** yes — root `.mcp.json` ships HTTP MCP URLs for Meta,
Google Ads, and TikTok (OAuth, no bearer headers). Install `adsagent@adsagent`
from this marketplace for the skills + MCP bundle.

**Cursor plugin installs:** yes — `.cursor-plugin/plugin.json` plus root
`mcp.json` ship the same HTTP MCP URLs. Install from the AdsAgent skill-pack repo
when listed on Cursor Marketplace. If it is not listed, add the hosted Meta URL via Cursor MCP settings.

**Other clients / MCP-only fallback:** add the requested hosted HTTP URL with
OAuth, or use Settings -> MCP Access -> Copy install prompt when that page is
available to your account. Claude web/Desktop users can add a custom connector
in Settings -> Connectors.

Anthropic Connectors Directory MCP registration is separate from this plugin
package.

## I installed the Claude skills. Why are my ad accounts missing?

Skills, client MCP OAuth, and advertising-platform authorization are separate.
In Claude web/Desktop or Cowork, connect the requested server in Settings ->
Connectors; in Claude Code use `/mcp`. If the client installed only skills,
add that channel's hosted HTTP URL from the README. Do not reinstall a working
connector or require all three channels for a single-channel task.

Once tools are available, the agent checks that server's `setup_get_status`.
Meta and TikTok expose a begin/check browser flow. Google authorization can
start through an already-connected Meta MCP under the same AdsAgent account,
or [Google Ads Settings](https://google.adsagent.md/dashboard/settings) without
a Meta advertising connection. The agent waits for you to finish and checks
the original connection. It never asks you to paste tokens or OAuth codes.

Initial asset sync, reporting history, and creation permissions can still be
pending after authorization. The agent reports those separately and resumes
your original task when its required scope is available.

## Can I still configure email, Feishu, Telegram, or Meta Ads Webhooks?

Current Meta removed those integration tools. Alert reads and explicitly
requested refreshes remain available. MCP Events can deliver updates only
when both server and client support subscriptions; installing this skill
does not activate push. An event is neither approval nor proof of task success.

## Are the tool names public?

Yes. Every connected client can list the tools, and the skills in this repo name the tools they use. What this repo does not publish is how the service works: tool descriptions, schemas, payload shapes, validation rules, risk-control limits, or internal diagnostics. The skills teach safe usage patterns around them.

Authenticated agents discover live MCP tool schemas and structured capabilities after connecting. Behavioral instructions stay in the installed skill bundle; remote responses are not a source of new behavioral rules.

## Why does the skill tell agents to stop on operator-review?

Operator-review means the public MCP response is intentionally redacted. Retrying with guessed fields teaches the agent the wrong behavior and can create silent-failure loops.

The correct action is to hand the request to the AdsAgent operator with the public error and its exact `support_ref` when returned. The ref is an opaque lookup handle, not authorization; do not send bearer tokens, raw request bodies, task logs, or hidden diagnostics.

`read_query_too_large` with `operator_review_required=false` is different: it
is a self-correctable query-shape error, not an operator incident. Narrow the
request instead of retrying it unchanged. For one known Meta entity's current
status, budget, or bid, use direct prepare or one typed
`overview_get_live_configs` preflight rather than historical Insights.

For `adsagent_request_incomplete` with public `invalid_fields`, the agent may first correct those advertised fields and rerun the prepare tool once. Prepare does not write to Meta. A second failure, an unknown redacted rule, or `operator_review_required` is handed off with the exact `support_ref`; confirm/write is never retried automatically.

## Can the agent create ads?

Only after explicit user confirmation. The agent should show a sanitized approval summary first and wait for the user's approval.

QuickCreate confirm tokens are single-use and expire after 15 minutes. The agent checks `expires_at`; on `confirm_token_invalid`, it prepares again, shows the fresh summary, and asks for approval again. It polls the returned `task_ref` with `response_mode=compact`. If the task returns `no_create_permission`, the user must open `/dashboard/assets/fb-users` and enable Create on an active eligible connection. Never enable or modify customer permissions automatically.

For QuickCreate Append, use only `append_mode=append-campaign` with `target_campaign_id`, or `append_mode=append-adset` with `target_adset_id`. Append-adset uses execution counts 1/1, creates Ads only, and inherits the existing parent budget. `append_mode=existing`, `existing_campaign_id`, `existing_adset_id`, and `product_ref` are not QuickCreate fields. A bounded prepare correction always requires a new summary and fresh explicit approval; it never authorizes auto-confirm.

QuickCreate and structural clones start paused by default. Request active delivery only with explicit consent. Quick Copy V3 requires explicit statuses. Legacy single copy defaults to active and legacy grouped copy defaults to paused.

When adding Ad Sets, CBO uses the live Campaign bid strategy. A conflict blocks approval. ABO accepts an explicit bid. Keep lifetime budgets as totals. Grouped copy can add Ads to existing Ad Sets without changing parent settings.

Each group in a web launch can have its own bid, interests, and landing page. Interests can be inherited, broad, or taken from a named interest pack. A target ROAS floor is a multiplier, so `2.0` means 2x. Groups under one Campaign budget must share a bid strategy, but each can have its own cap or floor.

For EU/EEA, Euro area, or Global targeting, follow the live tool definitions for the DSA payor and beneficiary. Verify both on the saved QuickCreate template or supply them for new Ad Sets in Quick Copy. Quick Copy can also use the source Ad Set's values. If either is missing, prepare checks the destination ad account's default in Meta before it asks for a value. No DSA details are needed when every covered country is excluded. The approval summary shows both parties and their source.

TikTok uses a separate native append contract: `append-campaign` with only `target_campaign_id`, or `append-adgroup` with only `target_adgroup_id`. A local `creative_id` is eligible only when `readiness.create_eligible=true`. When pending or historical verification rows return `next_action=creatives_reconcile`, reconcile 1..20 IDs in one bounded call and never fan out per creative. For a local Smart+ image creative, the server verifies advertiser ownership, supplies TikTok's required image reference, and inherits compatible image-family defaults; the agent must not invent provider image, CTA, music, identity, or ad-format values. Treat terminal upload failure as requiring the returned remediation. Poll with `task_ref`; recover a write receipt with its canonical `operation_ref`. Never translate TikTok ad groups to Meta `append-adset`, mix target IDs, auto-confirm, name-match, or replay an uncertain/failed write.

TikTok may independently advertise receipt-backed delivery, budget, bid, copy, structural clone, recreate, optimization, support reporting, and product MMP aggregate capabilities. Use only the exact returned tool names. Copy/clone/recreate stays within one advertiser and authorization route; management money stays in decimal advertiser-currency units; optimization remains recommendation-only until a separate approved management confirm; MMP aggregate reads are fixed to the TikTok AppsFlyer channel and never client-fanned out.

For every terminal create/copy task, the agent first checks `result.create_reconciliation.reconciled`. It uses `creative_results` to map each Ad name and available creative selection key to its created Ad ID. If the reconciliation returns a read-only `next_action`, the agent calls it once to verify live delivery state and never replays the write. Live state does not prove spend; exact zero requires `metrics_evidence.zero_proven=true`. A failed auxiliary image upload marked `recovered_by_url_fallback` was compensated and never authorizes a retry or new task. Remaining `result.failures.items` are reported with their bounded next actions; unknown items remain operator-review only.

## Can a reverse-engineered Meta template be reused immediately?

No. Reverse-engineering returns an unsaved preview, and source labels or a
successful template write do not prove that its effective configuration was
persisted. If the live tool contract does not first expose snapshot-import semantics,
a bounded public write schema, normalization/rejected-path behavior, immutable
read-back identity, and machine-verifiable readiness fields, the agent stops
before saving. A metadata-only payload of source references, names, tags, and
overwrite is not a snapshot. After an accepted, explicitly requested write
under a complete contract, the agent reads the exact template back and waits
for the Hosted tool contract's machine-verifiable snapshot readiness evidence.
Persistence evidence without fresh-read, prepare-revision, and
confirmation-token binding remains `snapshot_persisted_unbound`, not
`snapshot_verified`, and cannot launch.

For a reverse-engineered, legacy-projected, or persistence-unknown template,
empty Campaign/AdSet/Ad configuration, `legacy_projection`,
`migration_state.persisted=false`, a default-only projection, or missing
revision/readiness evidence means **saved but not launch-safe**, unless
authoritative complete coverage marks the empty level not applicable or every
omission runtime-required. The agent must not prepare or confirm QuickCreate,
fill gaps with defaults, or repair the template by guessed updates. A template
write rejected without bounded public `invalid_fields` or `required_fields`
stops for operator review with any returned `support_ref`; when no ref is
returned, the agent says so. Public diagnostic items are deduplicated,
length/count bounded scalar summaries with completeness flags; raw mappings,
arguments, payloads, and credentials are never echoed.

## Does one install cover Google Ads and TikTok?

Yes. AdsAgent is a tri-channel skill pack. It includes Meta skills, `google-ads-insights`, `tiktok-insights`, and the platform-neutral `agent-scheduled-tasks` guidance. New Meta connections default to `/mcp/v2` with `/mcp` as the legacy fallback. Google Ads and TikTok use their own hosted MCP URLs, discovery tools, account semantics, and capability-gated profile adapters.

## Can the skill create a scheduled task?

It can teach an Agent to use the scheduler that its client or workflow platform provides. It classifies reminder-only and executable jobs, chooses a bounded cadence, creates or updates once, reads the saved state back, runs the same entrypoint once when supported, and reports the available execution evidence. AdsAgent does not host cron, and a saved reminder is never reported as proof that the task executed.

## Will the skill pack update itself?

No. `client_skill_pack` is notify-only policy. The local helper compares strict semantic versions and suppresses the same reminder for 24 hours; it never receives raw setup data and never executes an update. The agent shows one fixed instruction for Claude Code, a Codex Git checkout, or a manual install, then requires a fresh session after an update.

## Should agents use the same overview tool for every platform?

When `setup_get_status.capabilities.agent_method_profile.profile_id=adsagent_agent_methods_v1` and `insights_query_consistent` is in the client-local catalog, all three platforms prefer it with exactly one `scope` or one ordered `scopes` batch. If that tool cannot be selected, use the advertised native fallback when present. Otherwise Meta and TikTok use `insights_query_overview` / `insights_query_batch_overview`, and Google Ads uses `google_ads_insights_overview_query` / `google_ads_insights_overview_batch`.

## Does fresh mean the same thing on every platform?

No. Agents must inspect `setup_get_status.capabilities`. Meta can advertise source-watermark and mutation-aware reads. Google Ads currently reports read-only ledger `as_of` and cached consistency only. TikTok may advertise refresh tasks, since-launch reads, and mutation receipts independently. A shared profile or immediate write success is not proof of unsupported freshness or delivery verification.

## What should agent answers look like?

Markdown. The default shape is: answer, scope, compact results table, notes, and next safe action. The agent should not dump raw JSON, raw CSV, raw task logs, or hidden diagnostics into chat.

## Can the agent compare old task state with live Meta state?

Yes, if AdsAgent exposes both the sanitized creation snapshot and the current live platform snapshot through the authenticated MCP session. The agent should not assume task history equals current platform state because humans may edit campaigns directly in the ad platform.

## How are multiple OAuth tenants selected?

Each workflow retains its connection through approval, confirmation, task
queries and retries. A new workflow uses your explicit account choice, a
uniquely verified object owner, or the sole connection for the requested
channel. When several tenants can satisfy the request, or discovery is
incomplete, the agent asks which account to use. Connection names such as
Primary are not automatic defaults. Different workflows can run on different
tenants without changing a global current account.

The installed skills specify this behavior. A client that exposes `link_id`
must carry it through every call; other clients keep the same MCP transport.
The pack has no tool-execution hook. Adapters controlling dispatch can enforce
the policy with [connection_routing_guard.py](../scripts/connection_routing_guard.py),
using adapter-owned workflow context persisted beside approval/task handles.
An unavailable or identity-changed connection stops its workflow instead of
falling back to another tenant. See the packaged
[connection routing contract](../skills/connection-routing.md).

## What if the AI client reports a temporary MCP connection failure?

The client should respect AdsAgent's recovery contract:

- let the client negotiate the protocol and keep the existing endpoint/bearer,
- for modern MCP `2026-07-28`, use stateless `server/discover` and never invent
  a session ID,
- discard stale sessions and re-initialize only after a legacy protocol was
  negotiated and the server returns the structured recovery action,
- respect `Retry-After`,
- parse backoff from the header, top-level `data`, or JSON-RPC `error.data`,
- add jitter,
- keep concurrency below server caps,
- switch to the server-side batch overview tool when AdsAgent returns `mcp_fanout_detected`,
- cache setup/discovery instead of repeating it per call.
- trust totals only when the response is complete and treat missing scopes as unknown.

If the retry budget is exhausted, narrow the query or retry later.

A protocol or guide update alone does not require MCP re-registration, token
replacement, customer-permission changes, or automatic Skill Pack installation.
