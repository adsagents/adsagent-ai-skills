# Check a Google Ads approval or result

“Did it go through?” authorizes a status check only. Use the original
connection, manager route, customer, and reference. Never use a similar
campaign name or the most recent task as proof of a match.

## Review the decision

1. For a combined plan, read `approval_plan_get` using its original reference.
   For a single draft, use its saved proposal. If more than one matches,
   show the customer, target, amount, and expiry for each and ask which one.
2. Show the exact before and after values, currency, affected campaigns,
   warnings, exclusions, and expiry. If anything has changed, stop and show a
   new proposal for fresh approval. Never transfer consent between drafts.
3. For a demo, test, or verification run, recheck every original customer
   with `google_ads_accounts_list` immediately before confirmation. This
   applies to single drafts and combined plans. Unless every customer is
   explicitly marked as a test account, leave the entire proposal
   unsubmitted and let it expire. Never switch customers to finish a test.
   A test account still requires explicit approval.
4. Only after explicit approval of one current, complete, unexpired draft,
   use the confirmation tool named in the prepare result once. Preserve
   the original reference, plan digest, and full reviewed changes exactly
   when requested. Use `approval_plan_confirm` only for a plan that names it.
   If the confirmation action is missing, stop.
5. On explicit cancellation, use `approval_plan_deny` for the exact combined
   plan. If a single draft has no cancellation action, leave it unsubmitted.
   Do not claim a draft was cancelled without a matching receipt.

## Verify the outcome

| Evidence | What to tell the advertiser | Next step |
| --- | --- | --- |
| Task accepted | Queued. Delivery is unverified. | Use `google_ads_task_get` for the original task or `tasks_get_status` when directed. Use `google_ads_tasks_list` to locate a missing reference, then verify the match. |
| Receipt available | Report the verified result for each requested item. | Use `google_ads_mutation_receipt_get`. Report rejected and pending items separately. |
| Timeout or missing result | The change may already have reached Google Ads. | Check the original receipt. Use `google_ads_mutation_reconcile` only for an exact readback on the same route. |
| Expired or declined before submission | The proposal can no longer be approved. | Prepare a replacement only if requested. Show it for a new decision. |

Never replay an uncertain change, recreate the draft, or switch tools to
try again. If verification remains ambiguous, give the user the support
reference and the last confirmed state. Keep credentials and raw errors out
of the reply. A later change in spend cannot prove this change succeeded.
