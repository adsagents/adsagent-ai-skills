# Meta Approval Review, Confirmation & Receipt Verification

Use this workflow when the user asks to inspect a pending approval, explicitly approves or declines a prepared Meta change, or asks whether an earlier change, upload, or creation task succeeded.

## 1. Review an Existing Approval (Read-Only)

- Call `operations_get_approval` with the exact `approval_ref` (use `cursor` when paging large QuickCreate plans).
- Reading an approval **never** approves or executes it. Show the complete reviewed summary (account, target, amounts, currency, expiration, and whether `confirmable=true`) before accepting any decision.
- If the user says "approve that" when multiple drafts exist or none is uniquely identified, list the candidate `approval_ref` summaries and ask which exact proposal they mean.

## 2. Confirm or Decline After Explicit Fresh Consent

- **Confirm once using the server-named tool:**
  - Proceed **only** when the user has given fresh, explicit approval for one unique, unexpired, confirmable (`confirmable=true`) proposal.
  - Call the **exact `confirm_tool`** named by the prepare or `operations_get_approval` response. Current responses name an operation-specific tool:
    - Budget, bid, status, pause: `operations_confirm_campaign_budget`, `operations_confirm_campaign_budgets`, `operations_confirm_campaign_status`, `operations_confirm_adset_budget`, `operations_confirm_adset_bid`, `operations_confirm_adset_status`, `operations_confirm_ad_status`, `operations_confirm_ad_statuses`, `operations_confirm_entity_update`, or `operations_confirm_product_delivery_pause`.
    - Existing ad edits: `operations_confirm_ad_page_replace`, `operations_confirm_ad_creative_replace`, `operations_confirm_ad_copy_update`, or `operations_confirm_ad_url_update`.
    - Launches: `operations_confirm_campaign_create`, `operations_confirm_ad_copy`, `operations_confirm_ad_grouped_copy`, `operations_confirm_structure_clone`, or `operations_confirm_campaign_recreate`. Use `launch_confirm` only when the response names it.
  - This list helps you recognize the name; it never replaces the returned `confirm_tool`. If the response names no confirmation tool, do not confirm.
  - If the response has no `confirm_tool` but its `next_action` names a confirmation tool, call that tool with only the fields its live schema accepts, such as a returned single-use `confirm_token`.
  - Otherwise, pass verbatim the exact `approval_ref`, and pass the returned `plan_digest` as `expected_plan_digest` (plus any displayed values the live schema requires). Never invent, alter, or copy digests from an older draft.
  - For launches, confirming queues the approved creation draft in the connected Meta ad account, where ads may deliver and incur charges if approved settings allow delivery. A queued receipt is not proof that delivery is active yet.
- **Decline:** When the user explicitly cancels or declines, call `operations_deny_approval` (or the exact server-named deny tool) for that exact `approval_ref`. If denial is unauthorized or fails, tell the user you stopped without executing and do not claim the draft was invalidated.

## 3. Check Outcomes & Handle Uncertain Results (Never Replay)

- Consume any inline `verification_result` returned by the confirmation first, then follow the advertised read-only `next_action` while pending.
- **Operation or upload receipt:** Call `operations_get` with **either** `mutation_ref` **or** `upload_ref`—**never both in the same call** and never pass an `approval_ref` to `operations_get`. For upload totals, check the returned text summary.
- **Asynchronous creation/copy task:** Call `tasks_get_status` (or `tasks_get_create_detail`) with the exact `task_ref`.
- **Task-backed write still unverified (`meta_write_verification_pending` or `verification_ambiguous`):** Call read-only `operations_get_context` with the original `task_ref` to reconcile the receipts.
- **Uncertain or timed-out writes (`outcome unknown`):**
  - **NEVER** call confirm again, switch to another write tool, or create a duplicate draft—even if the user says "it hung, try submitting again."
  - Check only the original `approval_ref`, `mutation_ref`, or `task_ref` read-only. Clearly distinguish **Queued / Submitted**, **Verified live**, **Confirmed not executed**, **Declined / Expired**, and **Pending verification (outcome unknown)**.
  - If the user asks to check status ("did that go through?"), perform read-only lookups only.
