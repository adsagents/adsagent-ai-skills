# Show what changed in Google Ads

Lead with the result and the size of the change. Put the customer name and
ID, currency, dates, account time zone, last update, and coverage beside it.
Mark anything the report omits as unknown. Reuse the rows already in hand.

## Pick a visual for the decision

- **Overview.** Show cost, conversions, and cost per conversion together.
  Add clicks, conversion value, or return on ad spend when they answer the
  question. Keep each currency in its own table.
- **Trend.** Plot dates on the horizontal axis. Use bars for daily cost and
  a separate line chart for cost per conversion. Align the dates. Label the
  axes with units and leave a gap for every missing day. If only totals are
  available, show a table instead of drawing a daily trend.
- **Campaign comparison.** Rank a short table by the requested metric. Include
  cost and conversion volume beside each rate. Identify the campaigns shown
  and whether the rest are omitted. Use text labels even when color is available.

Use a native chart when supported. A compact Markdown table works in any chat.
For example, two complete weeks for one customer might show the following.

| Metric | Prior week | Latest week | Change | Change (%) |
| --- | ---: | ---: | ---: | ---: |
| Cost (USD) | 1,000 | 1,200 | +200 | +20% |
| Conversions | 40 | 60 | +20 | +50% |
| Cost per conversion (USD) | 25 | 20 | -5 | -20% |

“Spend rose 20%, but conversions rose 50%. Each conversion cost USD 5 less.
Check which campaigns supplied the extra conversions before changing budgets.”

## Check the comparison

1. Compare like periods with the same conversion actions, attribution rules,
   filters, and time zone. Flag recent conversions that may still arrive.
   For a partial period, list the missing dates and withhold the full-period
   change. Offer to compare two complete windows.
2. Divide only amounts explicitly marked as micros by 1,000,000 for display.
   For example, 125,500,000 micros in a USD account is USD 125.50.
   Leave amounts already in account currency alone. Preserve fractional conversions.
3. Divide total cost by total conversions for the same complete window.
   Never average campaign rates. With zero conversions, show **N/A** for
   cost per conversion. With a zero baseline, show the absolute change and
   **N/A** for the percentage. A missing value is never zero.
