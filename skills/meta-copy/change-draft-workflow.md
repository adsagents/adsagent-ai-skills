# Meta Change Draft & Approval Presentation

Use this workflow whenever the user asks to change Meta Ads delivery, edit an existing ad, or create, copy, clone, or recreate campaigns or ad sets. Prepare steps save a draft for review and **do not change live ad delivery**.

## Workflow

1. **Resolve exact scope before preparing:**
   - Identify the exact connected account, target campaign/ad set/ad ID (use `entities_lookup_by_name`, `overview_get_live_configs`, or `ads_get_copy` when needed), and requested parameters.
   - If multiple accounts or objects match a name, list the disambiguating names and IDs and ask the user which one they mean. Never guess.
   - Pass budget and bid amounts in the ad account's major currency unit (for example, `120` for USD 120.00, never `12000`). Never invent budgets, currencies, targeting, pixels, Pages, or statuses.
   - For cross-account copy or creation, list candidate Pages with `accounts_list_eligible_pages` and let the user pick `page_id` explicitly before preparing.
2. **Call the matching prepare tool (never skip prepare):**
   - **Budget, bid, or status changes:** Use the matching prepare tool advertised in the live catalog—such as `adsets_prepare_budget_change`, `adsets_prepare_bid_change`, `adsets_prepare_status_change`, `campaigns_prepare_budget_change`, `campaigns_prepare_budget_changes`, `campaigns_prepare_status_change`, `ads_prepare_status_change`, `products_delivery_pause_prepare`, or `entities_prepare_update`.
   - **Existing ad edits & diagnosis recommendations:** Use `entities_prepare_update` (`level=ad`) for text, link, CTA, and URL-tag edits. Use `ads_replace_creative_prepare` (`ad_account_id`, `ad_id`, exact uploaded library `creative_name`, optional `ad_name`; omitting `ad_name` renames the ad to `creative_name` and defers media upload until confirm), `ads_replace_page_prepare`, `ads_update_copy_prepare`, `ads_update_url_prepare`, or `diagnosis_prepare_recommendation` (for acting on a saved diagnosis report recommendation).
   - **Create, copy, clone, or recreate launches:** Rank proven reusable media with `creatives_top` when selecting winners, and reconcile fixed existing-Ad campaign plans with `campaigns_reconcile_campaign_plan` before prepare. Use `campaigns_quick_create` (defaults to `PAUSED`; pass `activation={"requested":"active"}` only when the user asks to start active, `creation_intent="fresh"` for net-new launches, and `campaigns_quick_create_revise` when revising a draft), `copy_ad_quick_copy`, `copy_ad_clone_structure`, or `campaigns_recreate_from_task`. On `campaigns_quick_create` `append-campaign`, a CBO parent owns the bid strategy and preserves its daily or lifetime budget period, an ABO parent lets explicit `execution.bid` override neighbouring Ad Sets, and non-cap strategies refuse a bid cap (`create_input_conflict`). For `copy_ad_quick_copy` v3, pass explicit `*_status` for every created level and never assume ACTIVE delivery; grouped copy also supports appending Ads into existing Ad Sets (`grouped_plan.mode=new_ads` with `target_adset_id` on every Ad Set and no overrides). For `copy_ad_clone_structure`, use `status_option` (`paused` default or `inherit`).
   - **Hard guardrail stops (never bypass):**
     - If the server returns `money_change_exceeds_guard`, **never** split the budget or bid change into smaller chunks to circumvent the limit. Report the exact guard message and let the user choose a lower target or adjust workspace limits.
     - If the server returns `partnership_fresh_copy_unsupported`, stop cleanly, explain the limitation, and present only the server-returned options instead of fabricating a workaround copy.
   - If the prepare response returns `needs_input`, ask the user for the exact missing fields and prepare again. Do not treat `needs_input` as an error.
3. **Present the approval summary clearly (native UI card when supported):**
   - Read [approval-card-guide.md](approval-card-guide.md) and follow its exact layout, status indicator, currency, and safety rules.
   - When the client supports native interactive UI (for example, ChatGPT Generative UI), render a clean interactive approval card with **Cancel** and **Approve** actions; otherwise present an equally complete structured summary in chat.
   - Explain the proposal in the user's conversation language while preserving exact account and object names, IDs, amounts, currency codes, time zones, and affected items.
4. **Stop and wait for explicit fresh consent:**
   - A request to preview, review, edit, or translate a proposal is **never** approval.
   - If the user changes any amount, target, account, or setting (for example, "change it to 130 instead"), prepare a brand-new draft. Old consent never carries over to new values.
   - If a draft is expired, rejected by policy/guards, truncated, or missing required fields such as currency, clearly explain why and do **not** offer approval.
   - When the user explicitly approves or declines, follow the Meta approval status workflow: confirm or deny once with the exact server-returned `confirm_tool`, `approval_ref`, and digest.
