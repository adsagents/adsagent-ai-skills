from __future__ import annotations

import unittest
from pathlib import Path

from tests.contract_reader import read_contract


ROOT = Path(__file__).resolve().parents[1]


class AgentMethodProfileGuidanceTests(unittest.TestCase):
    def _read(self, relative_path: str) -> str:
        return read_contract(ROOT, relative_path)

    def test_all_platform_guidance_prefers_profile_when_advertised(self) -> None:
        paths = (
            "skills/meta-insights/SKILL.md",
            "skills/google-ads-insights/SKILL.md",
            "skills/tiktok-insights/SKILL.md",
            "skills/adsagent-router/SKILL.md",
            "skills/adsagent-reliability/SKILL.md",
        )
        for path in paths:
            text = self._read(path)
            self.assertIn("adsagent_agent_methods_v1", text, path)
            self.assertIn("insights_query_consistent", text, path)
            self.assertIn("query_contract_version=1", text, path)

    def test_google_guidance_keeps_ledger_only_limits(self) -> None:
        text = self._read("skills/google-ads-insights/SKILL.md")
        for term in (
            "consistency=cached",
            "read-only ledger",
            "does not advertise require_fresh",
            "google_ads_insights_overview_query",
            "google_ads_insights_overview_batch",
        ):
            self.assertIn(term, text)

    def test_tiktok_guidance_is_capability_gated(self) -> None:
        text = self._read("skills/tiktok-insights/SKILL.md")
        for term in (
            "insights_query_contract.consistency_modes",
            "date_range_mode=since_launch",
            "mutation_receipts=true",
            "delivery_prepare_tool",
            "delivery_confirm_tool",
            "operation_get_tool",
            "insights_query_overview",
            "insights_query_batch_overview",
        ):
            self.assertIn(term, text)
        self.assertNotIn("Keep native task IDs until TikTok", text)
        self.assertNotIn("does not advertise require_fresh", text)

    def test_profile_does_not_claim_cross_platform_evidence_parity(self) -> None:
        text = "\n".join(
            self._read(path)
            for path in (
                "skills/adsagent-router/SKILL.md",
                "skills/adsagent-reliability/SKILL.md",
                "skills/google-ads-insights/SKILL.md",
                "skills/tiktok-insights/SKILL.md",
                "docs/output-contract.md",
            )
        )
        self.assertIn("shared profile", text.lower())
        self.assertIn("config_verified_live", text)
        self.assertIn("cached read-only ledger", text)

    def test_client_local_catalog_miss_uses_native_read_fallback(self) -> None:
        paths = (
            "skills/meta-insights/SKILL.md",
            "skills/google-ads-insights/SKILL.md",
            "skills/tiktok-insights/SKILL.md",
            "skills/adsagent-router/SKILL.md",
            "skills/adsagent-reliability/SKILL.md",
        )
        combined = "\n".join(self._read(path) for path in paths)

        self.assertIn("client-local catalog", combined)
        self.assertIn("native_single_fallback", combined)
        self.assertIn("native_batch_fallback", combined)
        self.assertIn("server registration failure", combined)
        self.assertIn("google_ads_insights_overview_query", combined)
        self.assertIn("google_ads_insights_overview_batch", combined)
        self.assertIn("insights_query_overview", combined)
        self.assertIn("insights_query_batch_overview", combined)
        self.assertIn("never authorizes reauthentication or write replay", combined)

    def test_google_and_tiktok_recovery_matches_hosted_contract(self) -> None:
        google = self._read("skills/google-ads-insights/SKILL.md")
        tiktok = self._read("skills/tiktok-insights/SKILL.md")
        reliability = self._read("skills/adsagent-reliability/SKILL.md")

        for term in (
            "snapshot_expired",
            "restart at page 1",
            "same customer, dates, grouping, filters, and order",
        ):
            self.assertIn(term, google)
        for term in (
            "dependency_unavailable",
            "no `task_ref`",
            "retry the identical bounded read once",
            "source_anchor",
            "result.source_snapshot",
            "never rerun page 1",
        ):
            self.assertIn(term, tiktok)
        for term in (
            "structured tool error",
            "identical bounded read once",
            "snapshot_expired",
            "Do not reuse the continuation",
        ):
            self.assertIn(term, reliability)

    def test_meta_candidate_filtering_is_bounded_and_exhaustive_reads_are_serial(self) -> None:
        text = self._read("skills/meta-insights/SKILL.md")
        for term in (
            "page_size<=50",
            "allowlisted `filters`",
            "All conditions are AND",
            "search",
            "spend_gt",
            "campaign_id",
            "campaign_name",
            "Do not prefetch or fan out parents",
            "preserve each `ad_id`",
            "data.meta.has_more=true",
            "实时刷新未开放",
            "result.meta.source_observed_at",
            "Exact Ad-name deduplication",
            "language classification",
            "business grouping",
            "configured_status",
            "effective_status",
            "DISAPPROVED",
            "PENDING_REVIEW",
            "daily_budget",
            "lifetime_budget",
            "billing_event",
            "conversion_event",
            "insights_export_csv",
            "scope_unavailable",
            "do not infer another workspace/token",
            "accounts_list_linked_accounts",
            "retry the identical bounded read once",
            "preserve `support_ref` for operator review",
            "adsagent_query_invalid",
            "products_list",
        ):
            self.assertIn(term, text)
        self.assertIn("Never enlarge or parallelize pages", text)
        self.assertNotIn("dedupe_by=name", text)

    def test_meta_filter_guidance_keeps_business_logic_client_side(self) -> None:
        text = "\n".join(
            self._read(path)
            for path in (
                "skills/meta-insights/SKILL.md",
                "docs/examples.md",
                "docs/output-contract.md",
            )
        )
        for term in (
            "contains",
            "prefix",
            "gte",
            "lte",
            "configured_status",
            "effective_status",
            "ad_account_id",
            "adset_id",
            "ad_id",
            "objective",
            "optimization_goal",
            "pixel_id",
            "app_id",
            "grouped `insights_export_csv`",
        ):
            self.assertIn(term, text)
        self.assertIn("do not use `dedupe_by` in new workflows", text)
        self.assertNotIn("dedupe_by=name", text)

    def test_meta_completed_refresh_uses_terminal_result_without_page_one_requery(self) -> None:
        text = "\n".join(
            self._read(path)
            for path in (
                "skills/meta-insights/SKILL.md",
                "skills/adsagent-reliability/SKILL.md",
                "docs/output-contract.md",
            )
        )
        for term in (
            "tasks_get_status(response_mode=compact)",
            "result.status=complete",
            "result.meta.complete=true",
            "never rerun page 1",
            "result.meta.source_observed_at",
            "实时刷新未开放",
        ):
            self.assertIn(term, text)

    def test_name_lookup_prepares_from_returned_groups(self) -> None:
        sentence = (
            "To find campaigns, ad groups, or ads by name, call "
            "`entities_lookup_by_name`, then prepare the change from "
            "`prepare_groups`."
        )
        for path in (
            "skills/meta-insights/query-contract.md",
            "skills/tiktok-insights/channel-contract.md",
        ):
            self.assertIn(sentence, self._read(path), path)
        gated_fallback = (
            "when `entities_lookup_by_name` is absent from the client-local "
            "catalog, ask the user for the exact ID instead of guessing a match "
            "from overview rows."
        )
        self.assertIn(
            gated_fallback,
            self._read("skills/tiktok-insights/channel-contract.md"),
        )

    def test_google_name_search_uses_a_published_tool(self) -> None:
        text = self._read("skills/google-ads-insights/query-contract.md")
        self.assertNotIn("entities_lookup_by_name", text)
        self.assertIn(
            "`search` filter of `google_ads_insights_overview_query`", text
        )
        self.assertIn("ask the user for the exact ID instead of guessing", text)

    def test_error_handoff_uses_only_opaque_support_ref(self) -> None:
        text = "\n".join(
            self._read(path)
            for path in (
                "skills/adsagent-router/SKILL.md",
                "skills/adsagent-reliability/SKILL.md",
                "docs/output-contract.md",
                "docs/faq.md",
            )
        )
        for term in (
            "support_ref",
            "not authorization",
            "verbatim",
            "raw request",
        ):
            self.assertIn(term, text)


if __name__ == "__main__":
    unittest.main()
