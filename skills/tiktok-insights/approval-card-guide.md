# Review a TikTok Ads proposal

Use a native approval card if supported. Otherwise show the same information
as a compact table. Lead with the proposal state, advertiser name and ID,
approval reference, and expiry in the advertiser's time zone.

## Show what will change

For an existing campaign, show the exact target names and IDs, the number
of affected items, and one row per change. For example, a budget review
might include the following rows.

| Ad group | Current daily budget | Proposed | Change | Decision |
| --- | ---: | ---: | ---: | --- |
| Prospecting | USD 80 | USD 100 | +USD 20 (+25%) | Included |
| Returning visitors | USD 50 | Unchanged | None | Excluded, access missing |

“Only Prospecting would change. Returning visitors will keep its current
budget. Check access to that ad group separately.”

- Show exact decimal amounts in the advertiser's currency. Keep daily and
  lifetime budgets separate. Preserve the bid unit. Omit a percentage if
  the current amount is zero. Label direction in words or signs, even in color.
- For a status edit, show the configured state before and after. Enabling
  an ad can allow spend. A paused parent or a rejected creative can still
  prevent delivery. Never promise that an enabled ad will run.
- For a launch, show **New**, the destination, parent, campaign, ad group
  and ad counts, creative selections, schedule, initial budget, and **Paused**
  or **Active**. Omit change percentages. Explain what happens to completed
  groups if another group fails. Activating a campaign may incur charges.

## Offer only valid actions

Use the user's language while preserving exact names and amounts. Include
warnings and every excluded row with its reason. If all rows are excluded,
the listing is incomplete, a currency is missing, or approval has expired,
explain what must be fixed. Show no approval action.

For a complete, unexpired proposal that allows confirmation, offer **Cancel**
and one specific action such as **Approve creation of two paused ad groups**.
Bind it to the displayed proposal and wait. A preview, translation, or edit
does not authorize submission. A new version needs a new decision.
