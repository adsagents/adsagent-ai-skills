# Meta Insights Visual, Chart & Freshness Guide

Follow these presentation and data-integrity rules whenever rendering Meta Ads analytics—whether via native client charts/tables (for example, ChatGPT Generative UI), AdsAgent render tools, or structured Markdown.

## Choose the Right Visual & Render Tool

Pick the clearest visual for the user's question without re-querying data you already fetched:

- **Summary KPI strip + breakdown table:** Best for account/product overviews (`spend`, `impressions`, `clicks`, `CTR`, `CPC`, `results`, `cost per result`, `ROAS` when returned). Keep one currency per table; never sum amounts across different currencies.
- **Period-over-period comparison (e.g., last 7 days vs prior 7 days):** Show current window, prior window, absolute change, and percentage change side by side. Keep metric polarity clear (for spend/cost metrics, avoid misleading "good/bad" colors unless paired with results/CPA context).
- **Trend chart (daily / time series):** Use a line or bar chart when comparing multi-day trajectories or spotting spend spikes and CPA drift. Plot missing days as gaps—**never** plot missing days as `0`.
- **Built-in AdsAgent render tools (only when the client advertises them; use already-fetched data, never re-fetch just to render):**
  - `render_performance_report`: Render fetched performance rows into a structured visual report.
  - `render_ad_previews`: Render fetched ads as visual creative preview cards when the user asks to inspect ad creatives/copy.
  - `render_ads_console`: Show an interactive ads console view when browsing campaigns, ad sets, and ads together.

## Product KPI Cards Cover Every Ad Account

Before you draw a product KPI card or product summary:

1. Call `products_list` first, then total by `product_ref` across every ad account: query with `group_by=account` and no ad account filter.
2. Never let the first or any single ad account in a batch result, such as `insights_query_batch_overview`, stand for the whole product. A card for one account must carry that account's name, not only the product name.
3. List every account with spend on a multi-account card. Check each account's currency, show one subtotal per currency, and never add amounts in different currencies.

## Strict Data-Integrity & Freshness Callouts

Every report, table, or chart MUST preserve exact server truth:

1. **Always display scope metadata:** Account or product name, exact currency code, date range, account time zone, and server freshness timestamp.
2. **Incomplete windows & missing days:** If any days or accounts are missing, label them explicitly as `missing` / `incomplete`. Never substitute `0` for missing days, and never compute period-over-period percentage deltas against an incomplete window as if it were complete.
3. **`entity_activity_after_watermark` & `freshness_kind=age_only`:**
   - When the server flags `entity_activity_after_watermark=true`, explicitly tell the user that live ad delivery or edits happened *after* the cached snapshot watermark, so figures may lag recent changes.
   - When `freshness_kind` is `age_only`, report the snapshot age plainly without claiming full real-time parity.
4. **Zero-denominator math:** Compute `cost per result` as `total spend / total results` across the same complete window; if results are `0`, display `N/A` (never divide by zero or average per-row ratios).
5. **Read-only diagnosis reports:** When the user asks for an account/product audit, check `diagnosis_get_status` and `diagnosis_list_reports` first, then read existing reports with `diagnosis_get_report`. Never start a credit-consuming diagnosis run unless an advertised run tool is present and the user explicitly confirms credit usage.
