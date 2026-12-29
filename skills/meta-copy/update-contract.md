# Meta Update Contract

For changing existing Meta Campaigns, Ad Sets, or Ads. Approval, `needs_input`, amount-guard, and recovery rules are in `adsagent-approvals`; this file only names the Meta tools and limits. For a compact end-to-end draft, follow [change-draft-workflow.md](change-draft-workflow.md).

## Unified Update

When advertised, prefer `entities_prepare_update` for changes at one level per approval. Keep Ad text and link edits separate from other changes. Check the live tool definitions for supported edits, including carousel cards and flexible ads. Media and Page changes need separate drafts.

- The live schema is the authority for allowed fields; never invent a field or a level.
- A batch may include accepted and excluded rows. Show both, including exclusion reasons; one rejected row does not erase the accepted rows. If every row is rejected, `needs_input` creates no approval.
- Confirm once with the exact confirmation tool named in the prepare result, normally `operations_confirm_entity_update`. The service reads fields back after the write; consume `verification_result` first.
- Use the per-level prepare tools in [creation-and-copy-contract.md](creation-and-copy-contract.md) only when this tool is not advertised or the level is not covered.

## Change Ad copy, media, or Page

- Read the current copy with `ads_get_copy` and show the proposed changes. Prefer `entities_prepare_update` for text and link edits, including calls to action and URL tags. For unsupported edits, use `ads_update_copy_prepare` or `ads_update_url_prepare`. For copy edits, omit unchanged text and use an empty string only to clear it.
- Use `ads_replace_creative_prepare` for media swaps. Find the exact uploaded file name with `creatives_list`. Ask if the match is missing or ambiguous. Check that the requested image or video swap is supported, especially when switching types. The swap keeps the same Ad, copy, call to action, Page, URL tags, and enhancement settings. Specify the Ad name to keep it or choose another. Otherwise the file name becomes the Ad name. Show the name, media type, and possible Meta review before approval. Preparation makes no change on Meta. Upload waits for confirmation.
- For a Page change, list eligible Pages with `accounts_list_eligible_pages`. Use `ads_replace_page_prepare` for the chosen Page or an eligible rebuild on the same Page.

After fresh approval, confirm once with the exact confirmation tool named in the prepare result or its `next_action`. For a media swap this is normally `operations_confirm_ad_creative_replace`.

## Dry Run And Amount Guard

Prepare may ask Meta for a dry run (`validate_only`). A batch retains a rejected row as an exclusion; a rejected legacy single-use prepare creates no draft. A changed value needs fresh approval.

A budget or bid change refused with `money_change_exceeds_guard` is final for that request. Report the reason, never retry the same amount, never split it into smaller steps or move it to another level, and ask the user for a different amount or to contact support. Never state a limit.

## Unknown Results

If a confirm result is unclear, call `operations_get` with the exact reference. Never replay confirm and never prepare the same change again to "try again".

For a batch, that replay prohibition applies to the uncertain row. A separate proven-unsent tail follows the same-digest, original-expiry recovery in `adsagent-approvals` when advertised.
