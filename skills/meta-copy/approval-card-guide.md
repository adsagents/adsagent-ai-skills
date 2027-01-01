# Native Approval Card & Summary Guide (All Meta Change Families)

Follow these presentation and safety rules for every Meta prepare draft—whether rendered as a native interactive approval card (for example, in ChatGPT) or as a structured Markdown confirmation summary.

## Required Fields (Always Preserve Server Truth)

Never invent, round away, convert, or omit values returned by the AdsAgent prepare response:

- **Header:** AdsAgent + ad account name and ID + current proposal status badge.
- **Target object(s):** Exact campaign, ad set, ad, or product name(s) and ID(s), plus total affected item count.
- **Before vs. After change:**
  - **Budget & bid edits:** Show current amount, proposed amount, exact account **currency code** (never convert currencies), and signed delta + percentage (for example, `+USD 20.00 (+20.0%)` or `-USD 10.00 (-22.2%)`). If the server omitted currency, state that currency is missing rather than guessing `$` or `USD`.
  - **Status edits:** Show both old and new states with an arrow (for example, `Active → Paused` or `Paused → Active`).
  - **Existing ad edits (Page, creative, copy, URL):** Show the exact current value vs. proposed replacement (Page name/ID, creative reference, headline/body text, or destination URL) and note whether Meta will create a new creative binding.
  - **Create / copy / clone / recreate launches:** Show destination account, parent campaign/ad set, object count, initial delivery state (explicitly mark if starting `Paused` vs `Active`), daily or lifetime budget and amount, final bid strategy and cap or ROAS floor (as a multiplier, such as `2x`), and the DSA payor, beneficiary, and returned source for EU/EEA, Euro area, or Global targeting when applicable, **without** green/red change arrows because there is no prior budget. Clearly state that confirming queues creation in the connected Meta ad account and that ads may deliver and incur charges if approved settings allow delivery.
  - **Launches with several groups:** Show each group's own bid, interest choice (inherited, broad, or named pack), and web landing page when returned. Label the shared values that other groups use. For random interest packs, show the returned assignment counts.
- **Guardrails & metadata:** Any server risk warnings (such as Meta learning phase impact or excluded rows), expiration timestamp (`expires_at`), and the exact server `approval_ref`.

## Visual Status & Direction Semantics

Pair every color with a clear text label so meaning never relies on color alone:

- **Status indicators:**
  - Green dot + label: `Active`, `Approved`, `Verified`
  - Orange dot + label: `Paused` (including newly created campaigns starting paused)
  - Red dot + label: `Review rejected`, `Declined`, `Failed` (never confuse a policy/guard rejection with a user decline)
  - Neutral dot + label: `Pending approval`, `Queued`, `Expired`, `Pending verification`
- **Budget/bid direction:**
  - Increase: green upward indicator with `+` amount and percentage
  - Decrease: red downward indicator with `-` amount and percentage
  - Current amount and brand-new campaign budgets: neutral (no green/red direction styling)
- **Non-approvable drafts & hard guards:** If the draft is rejected, expired, blocked by `money_change_exceeds_guard` or `partnership_fresh_copy_unsupported`, or not confirmable (`confirmable=false`), show no Approve button. Never suggest splitting a guarded spend/budget change into smaller drafts to bypass the limit; explain the exact blocker and offer only valid server-supported alternatives.

## Action Button & Confirmation Handoff Rules

- Offer at most two primary actions on an approvable card: **Cancel** (secondary) and **Approve / Confirm** (primary, stating the exact action).
- When the user clicks **Approve** on a native card, the confirmation instruction submitted back into chat MUST preserve verbatim the server-returned:
  1. `approval_ref`
  2. `plan_digest`, passed as `expected_plan_digest` (exact `sha256:...` digest)
  3. Exact server-named `confirm_tool` from the prepare response (for example, `operations_confirm_adset_budget`, `operations_confirm_entity_update`, `operations_confirm_ad_creative_replace`, or `operations_confirm_campaign_create`). Never substitute a generic or retired tool name.
- **Queued is not Active:** After a launch confirmation, a queued response means the creation task was accepted into the queue, not that the ad is live yet. Report the returned `task_ref` and verify live status read-only.
- **No double submit:** Once submitted, never submit the same `approval_ref` a second time. If the outcome is uncertain, show read-only verification only.
