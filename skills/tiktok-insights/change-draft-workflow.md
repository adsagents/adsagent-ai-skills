# Prepare a TikTok Ads change

Separate a saved template, a campaign draft, and a live ad. Ask which one
the user wants to change if the request is unclear. Never launch an ad
because someone asked to edit its template.

## Check the advertiser and creative

1. Use `setup_get_status` and `assets_list_ad_accounts`. Match one advertiser
   by name and ID.
2. For an edit by name, use the account's name lookup if offered. Keep
   the target group it returns. If lookup is unavailable, incomplete, or
   does not give a unique match, ask for the exact ID. Even a single row
   in a performance report cannot identify the intended target. Only then
   read the verified target's settings with `overview_get_live_configs`
   when available.
3. Read the selected template with `templates_get`. Use `creatives_list`
   and `creatives_get` to check the selected media. Keep the user's video
   and image groups together. If a file is still processing, report its
   status and wait. If it failed, show the suggested fix before asking
   for a replacement. Never upload another copy to test the first one.
4. Confirm the destination, schedule, locations, languages, and initial
   delivery choice. Use the advertiser's currency in major units for
   amounts. Never guess a pixel, identity, bid, or daily budget. Direct
   users to the secure dashboard for Spark Ads codes or account credentials.

## Match the request

- **New launch.** Use `campaigns_quick_create` or
  `campaigns_quick_create_batch` for the requested scope. Start paused
  unless the user explicitly requests activation. For an addition to an
  existing campaign or ad group, verify one parent ID and show what will
  be added. Do not silently replace the parent.
- **Edit before approval.** Use `campaigns_quick_create_revise` for supported
  name, schedule, activation, or creative selection changes. The expiry stays
  the same. A different budget or targeting choice needs a new draft.
  Present the revised proposal and obtain fresh approval.
- **Existing delivery, budget, or bid.** Use only the exact prepare action
  available for that advertiser and level. A bid belongs to an ad group.
  If the action is unavailable, explain what the user can check in TikTok
  Ads Manager. Never substitute a campaign launch for an edit.
- **Several changes.** Prefer a single supported batch for similar edits.
  Use `approval_plan_prepare` for different kinds of validated drafts when
  offered. Keep a single campaign and its children in one proposal.

If a choice is missing, ask for that choice alone. If a spending limit
blocks a change, state the amount and currency, then ask for a different
target. Never split the request, change currencies, or switch advertisers
to get around a limit. Show the [approval summary](approval-card-guide.md)
and stop before confirmation.

## Saved templates

For an explicit template request, use `templates_list` and `templates_get`
to verify the workspace and exact template ID. Use `templates_create`,
`templates_update`, or `templates_delete` only for the action requested.
For a new test template, keep its returned ID for every later step.
Never delete a same-named template. Verify the result and explain that
the template action did not launch a campaign.
