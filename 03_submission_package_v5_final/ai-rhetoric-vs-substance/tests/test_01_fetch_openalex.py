"""Unit tests for Phase 1 Step 1 config files and `src/01_fetch_openalex.py`."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
FETCH_MOD_PATH = REPO_ROOT / "src" / "01_fetch_openalex.py"

spec = importlib.util.spec_from_file_location("fetch_openalex", FETCH_MOD_PATH)
assert spec is not None and spec.loader is not None
fetch_openalex = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = fetch_openalex
spec.loader.exec_module(fetch_openalex)


class TestConfigFiles(unittest.TestCase):
    def test_settings_yaml_structure_and_pilot_default(self) -> None:
        settings = fetch_openalex.load_settings(REPO_ROOT / "config" / "settings.yaml")
        self.assertEqual(settings["execution"]["mode"], "pilot")
        self.assertEqual(settings["execution"]["pilot"]["sample_per_group_month"], 500)
        self.assertEqual(settings["execution"]["pilot"]["seed"], 42)
        self.assertEqual(set(settings["groups"].keys()), {"CS_Core", "Biz_Mkt", "Sociology"})
        self.assertIn("authorships", settings["openalex"]["select_fields"])
        self.assertIn("referenced_works", settings["openalex"]["select_fields"])
        self.assertIn("abstract_inverted_index", settings["openalex"]["select_fields"])

    def test_lexicons_yaml_regex_compilation(self) -> None:
        with (REPO_ROOT / "config" / "lexicons.yaml").open("r", encoding="utf-8") as fh:
            lex = yaml.safe_load(fh)

        expected_sections = [
            "focal_ai_markers",
            "secondary_ai_markers",
            "copula_control_markers",
            "stat_template_markers",
            "cliche_implication_markers",
        ]
        for section in expected_sections:
            self.assertIn(section, lex)
            self.assertGreater(len(lex[section]), 0)
            for name, pattern in lex[section].items():
                compiled = re.compile(pattern, re.IGNORECASE)
                self.assertIsNotNone(compiled, f"Failed to compile {section}.{name}")

        # Sanity checks on key markers (compiled with re.IGNORECASE per lexicons.yaml)
        self.assertIsNotNone(re.search(lex["focal_ai_markers"]["delve"], "This paper delves into...", re.IGNORECASE))
        self.assertIsNotNone(re.search(lex["stat_template_markers"]["pls_sem"], "Using PLS-SEM with SmartPLS", re.IGNORECASE))
        self.assertIsNotNone(re.search(lex["structural_patterns"]["two_part_title"], "AI in Marketing: A Study", re.IGNORECASE))


class TestFetchOpenAlexHelpers(unittest.TestCase):
    def test_iter_year_months_span(self) -> None:
        months = fetch_openalex.iter_year_months("2021-01-01", "2026-12-31")
        self.assertEqual(len(months), 72)
        self.assertEqual(months[0], ("2021-01", "2021-01-01", "2021-01-31"))
        # 2024 is a leap year
        feb_2024 = [m for m in months if m[0] == "2024-02"][0]
        self.assertEqual(feb_2024, ("2024-02", "2024-02-01", "2024-02-29"))
        self.assertEqual(months[-1], ("2026-12", "2026-12-01", "2026-12-31"))

    def test_reconstruct_abstract(self) -> None:
        inv = {"This": [0], "study": [1], "delves": [2], "into": [3], "AI": [4], "and": [5], "AI": [4, 6]}
        # Explicit unambiguous inverted index
        inv2 = {"This": [0], "study": [1], "delves": [2], "into": [3], "AI": [4, 6], "and": [5]}
        self.assertEqual(fetch_openalex.reconstruct_abstract(inv2), "This study delves into AI and AI")
        self.assertEqual(fetch_openalex.reconstruct_abstract(None), "")
        self.assertEqual(fetch_openalex.reconstruct_abstract({}), "")

    def test_no_search_param_guardrail(self) -> None:
        with self.assertRaises(ValueError):
            fetch_openalex.assert_no_search_param({"search": "delve"})
        with self.assertRaises(ValueError):
            fetch_openalex.assert_no_search_param({"filter": "title.search:delve"})
        # Valid filter passes
        fetch_openalex.assert_no_search_param(
            {"filter": "primary_topic.subfield.id:subfields/1702,has_abstract:true"}
        )

    def test_flatten_work_record_and_preprint_flag(self) -> None:
        sample_work = {
            "id": "https://openalex.org/W1234567890",
            "doi": "https://doi.org/10.1234/example",
            "title": "Sample Study: A Two-Part Title",
            "publication_date": "2024-05-15",
            "type": "article",
            "primary_topic": {
                "id": "https://openalex.org/T1",
                "display_name": "Topic A",
                "subfield": {"id": "https://openalex.org/subfields/1702", "display_name": "AI"},
            },
            "primary_location": {
                "source": {"id": "https://openalex.org/S1", "display_name": "arXiv", "type": "repository"}
            },
            "authorships": [
                {
                    "author": {"id": "https://openalex.org/A1"},
                    "author_position": "first",
                    "institutions": [{"id": "https://openalex.org/I1", "ror": "https://ror.org/01234"}],
                }
            ],
            "referenced_works": [f"https://openalex.org/W{i}" for i in range(8)],
            "cited_by_count": 3,
            "abstract_inverted_index": {"We": [0], "evaluate": [1], "models.": [2]},
        }
        row = fetch_openalex.flatten_work_record(
            work=sample_work,
            group_name="CS_Core",
            year_month="2024-05",
            preprint_types=["preprint"],
            repository_source_types=["repository"],
        )
        self.assertTrue(row["is_preprint"])
        self.assertEqual(row["ref_count"], 8)
        self.assertEqual(row["abstract_text"], "We evaluate models.")
        self.assertEqual(json.loads(row["author_ids_json"]), ["https://openalex.org/A1"])
        self.assertEqual(json.loads(row["institution_rors_json"]), ["https://ror.org/01234"])

    def test_dry_run_cli_succeeds(self) -> None:
        exit_code = fetch_openalex.main(["--config", str(REPO_ROOT / "config" / "settings.yaml"), "--dry-run"])
        self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
