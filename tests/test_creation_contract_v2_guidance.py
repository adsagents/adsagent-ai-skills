from pathlib import Path
import unittest

from tests.contract_reader import read_contract


ROOT = Path(__file__).resolve().parents[1]


class CreationContractV3GuidanceTests(unittest.TestCase):
    def test_meta_copy_uses_live_definitions_for_single_and_grouped_copy(self) -> None:
        text = read_contract(ROOT, "skills/meta-copy/SKILL.md")
        for term in (
            "creation_contract_version=3",
            "live tool definitions",
            "Use single copy",
            "Grouped copy",
            "Use the advertised name for each role",
            "adsagent://guide/creation-contract",
            "adsagent://guide/name-contract",
        ):
            self.assertIn(term, text)
        self.assertNotIn('"name":', text)

    def test_recovery_is_prepare_only_and_bounded_to_one_correction(self) -> None:
        corpus = "\n".join(
            read_contract(ROOT, path)
            for path in (
                "skills/meta-copy/SKILL.md",
                "skills/adsagent-reliability/SKILL.md",
                "skills/adsagent-router/SKILL.md",
            )
        )
        self.assertIn("adsagent_request_incomplete", corpus)
        self.assertIn("invalid_fields", corpus)
        self.assertIn("prepare once", corpus)
        self.assertIn("Never reuse", corpus)
        self.assertIn("support_ref", corpus)

    def test_public_pack_does_not_expose_meta_adapter_raw_fields_as_inputs(self) -> None:
        text = read_contract(ROOT, "skills/meta-copy/SKILL.md")
        self.assertIn("Never substitute Meta raw", text)
        self.assertNotIn('"application_id":', text)
        self.assertNotIn('"object_store_url":', text)
        self.assertNotIn('"app_link":', text)


if __name__ == "__main__":
    unittest.main()
