# Meta Update Contract

For changing existing Meta Campaigns, Ad Sets, or Ads. Approval, `needs_input`, amount-guard, and recovery rules are in `adsagent-approvals`; this file only names the Meta tools and limits. For a compact end-to-end draft, follow [change-draft-workflow.md](change-draft-workflow.md).

## Unified Update

When advertised, prefer `entities_prepare_update`: one approval covers several entities of the same level (Campaign, Ad Set, or Ad; the schema states the limit). It handles status, name, budget, bid, schedule, spend cap, targeting, and frequency. For Ads (`level=ad`) it also edits creative text and link fields (title, body, description, link, caption, call to action, URL tags), including per-card carousel fields and candidate lists for flexible or multi-asset ads, sent without non-creative fields. It cannot replace creative media or change the Facebook Page.

- The live schema is the authority for allowed fields; never invent a field or a level.
- A batch may include accepted and excluded rows. Show both, including exclusion reasons; one rejected row does not erase the accepted rows. If every row is rejected, `needs_input` creates no approval.
- Confirm once with the exact confirmation tool named in the prepare result, normally `operations_confirm_entity_update`. The service reads fields back after the write; consume `verification_result` first.
- Use the per-level prepare tools in [creation-and-copy-contract.md](creation-and-copy-contract.md) only when this tool is not advertised or the level is not covered.

## Reading And Changing Ad Copy, Creative Media, And Page

- **Ad copy and destination URL**: before editing Ad text, read the current copy with `ads_get_copy` and show before and after. Prefer `entities_prepare_update` (`level=ad`). When `entities_prepare_update` does not cover the call, use `ads_update_copy_prepare` (`ad_account_id`, `ad_id`, plus at least one of `body`, `title`, or `description`; omit or pass null to preserve a field, pass `""` to clear it) or `ads_update_url_prepare` (`ad_account_id`, `ad_id`, `destination_url`).
- **In-place creative media replacement (`ads_replace_creative_prepare`)**:
  1. Call `creatives_list` to find the exact uploaded library file name (`creative_name`). Ambiguous or missing file names fail prepare; ask the user to disambiguate instead of guessing.
  2. Call `ads_replace_creative_prepare` with `ad_account_id`, `ad_id`, `creative_name`, and optional `ad_name`. Omitting `ad_name` renames the Ad to `creative_name`; pass `ad_name` to keep or set another name.
  3. The tool keeps the same `ad_id`, existing copy, CTA, Page, `url_tags`, and enhancement settings, supports uploaded image and video files (including cross-type image and video swaps when supported), performs no Meta write during prepare, and defers media upload until confirmation.
  4. Show the before and after summary (ad name, creative, media kind, and Meta re-review impact), wait for explicit fresh approval, and confirm once with the exact confirmation tool named in the prepare result (normally `operations_confirm_ad_creative_replace`).
- **In-place Page replacement (`ads_replace_page_prepare`)**: list candidate Pages with `accounts_list_eligible_pages`, pass `ad_account_id`, `ad_id`, `page_id`, and optional `ad_name` (also supports same-page creative rebuild for eligible delivery issues), and confirm once with the exact confirmation tool named in the prepare result (normally `operations_confirm_ad_page_replace`).
- Every prepare-only remediation tool (`ads_update_copy_prepare`, `ads_replace_creative_prepare`, `ads_replace_page_prepare`, `ads_update_url_prepare`) is confirmed once with the exact confirmation tool named in the prepare result or its `next_action`, normally an `operations_confirm_*` tool (`operations_confirm_ad_copy_update`, `operations_confirm_ad_creative_replace`, `operations_confirm_ad_page_replace`, or `operations_confirm_ad_url_update`).

## Dry Run And Amount Guard

Prepare may ask Meta for a dry run (`validate_only`). A batch retains a rejected row as an exclusion; a rejected legacy single-use prepare creates no draft. A changed value needs fresh approval.

A budget or bid change refused with `money_change_exceeds_guard` is final for that request. Report the reason, never retry the same amount, never split it into smaller steps or move it to another level, and ask the user for a different amount or to contact support. Never state a limit.

## Unknown Results

If a confirm result is unclear, call `operations_get` with the exact reference. Never replay confirm and never prepare the same change again to "try again".

For a batch, that replay prohibition applies to the uncertain row. A separate proven-unsent tail follows the same-digest, original-expiry recovery in `adsagent-approvals` when advertised.
