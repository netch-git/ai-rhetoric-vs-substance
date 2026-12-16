"""Unit tests for `src/02_extract_features.py`."""

from __future__ import annotations

import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MOD_PATH = REPO_ROOT / "src" / "02_extract_features.py"

spec = importlib.util.spec_from_file_location("extract_features", MOD_PATH)
assert spec is not None and spec.loader is not None
extract_features = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = extract_features
spec.loader.exec_module(extract_features)


class TestExtractFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lexicons = extract_features.load_yaml(REPO_ROOT / "config" / "lexicons.yaml")
        cls.compiled = extract_features.compile_lexicons(cls.lexicons)

    def test_shannon_entropy(self) -> None:
        # Uniform distribution of 4 distinct tokens => log2(4) = 2.0
        self.assertAlmostEqual(extract_features.compute_shannon_entropy(["a", "b", "c", "d"]), 2.0, places=6)
        self.assertEqual(extract_features.compute_shannon_entropy(["a", "a", "a"]), 0.0)
        self.assertEqual(extract_features.compute_shannon_entropy([]), 0.0)

    def test_extract_text_features_all_categories(self) -> None:
        title = "Digital Transformation in Retail: A PLS-SEM Investigation"
        abstract = (
            "This study delves into the intricate interplay of leadership and performance. "
            "Using PLS-SEM in SmartPLS with bootstrapping, we test the mediating role of trust. "
            "Our findings offer theoretical and practical implications and shed new light on practice. "
            "It is clear that results are robust."
        )
        feats = extract_features.extract_text_features(title, abstract, self.compiled)

        self.assertTrue(feats["has_colon_title"])
        self.assertEqual(feats["title_word_count"], 7)
        self.assertTrue(feats["has_focal_ai"])
        self.assertTrue(feats["has_focal_delve"])
        self.assertTrue(feats["has_focal_intricate"])
        self.assertTrue(feats["has_secondary_ai"])
        self.assertTrue(feats["has_stat_template"])
        self.assertTrue(feats["has_cliche_implication"])
        self.assertTrue(feats["has_stat_and_cliche"])
        self.assertEqual(feats["copula_is_are_count"], 2)  # "is", "are"
        self.assertGreater(feats["copula_is_are_per_100w"], 0.0)
        self.assertEqual(feats["ai_style_template_score"], 5)
        self.assertGreater(feats["shannon_lexical_entropy"], 3.0)
        self.assertGreater(feats["long_word_ratio"], 0.0)

    def test_end_to_end_pipeline_excess_ratios_and_citation_proxies(self) -> None:
        raw_records = [
            # Baseline paper (2021-06) with no AI markers, ref_count=6
            {
                "work_id": "https://openalex.org/W1",
                "doi": "10.1000/w1",
                "title": "Simple Baseline Paper",
                "publication_date": "2021-06-10",
                "year_month": "2021-06",
                "group_name": "Biz_Mkt",
                "type": "article",
                "is_preprint": False,
                "primary_subfield_id": "subfields/1406",
                "source_id": "S1",
                "source_type": "journal",
                "cited_by_count": 10,
                "ref_count": 6,
                "author_count": 1,
                "abstract_text": "This paper is a baseline study of firm behavior and market demand.",
                "author_ids_json": json.dumps(["https://openalex.org/A1"]),
                "institution_rors_json": json.dumps(["https://ror.org/R1"]),
                "referenced_works_json": json.dumps([f"https://openalex.org/W9{i}" for i in range(6)]),
            },
            # Post-ChatGPT paper (2024-02) with focal AI marker, citing W1 (same author & ROR)
            {
                "work_id": "https://openalex.org/W2",
                "doi": "10.1000/w2",
                "title": "AI Marketing: A Mediation Study",
                "publication_date": "2024-02-15",
                "year_month": "2024-02",
                "group_name": "Biz_Mkt",
                "type": "article",
                "is_preprint": False,
                "primary_subfield_id": "subfields/1406",
                "source_id": "S1",
                "source_type": "journal",
                "cited_by_count": 2,
                "ref_count": 7,
                "author_count": 1,
                "abstract_text": (
                    "We delve into the mediating role using PLS-SEM and provide "
                    "theoretical and practical implications."
                ),
                "author_ids_json": json.dumps(["https://openalex.org/A1"]),
                "institution_rors_json": json.dumps(["https://ror.org/R1"]),
                "referenced_works_json": json.dumps(
                    ["https://openalex.org/W1"] + [f"https://openalex.org/W8{i}" for i in range(6)]
                ),
            },
            # Editorial noise (ref_count=3 <= 5) -> must be excluded from features_df
            {
                "work_id": "https://openalex.org/W3",
                "doi": "",
                "title": "Editorial Note",
                "publication_date": "2024-02-20",
                "year_month": "2024-02",
                "group_name": "Biz_Mkt",
                "type": "article",
                "is_preprint": False,
                "primary_subfield_id": "subfields/1406",
                "source_id": "S1",
                "source_type": "journal",
                "cited_by_count": 0,
                "ref_count": 3,
                "author_count": 1,
                "abstract_text": "Short editorial note.",
                "author_ids_json": json.dumps(["https://openalex.org/A2"]),
                "institution_rors_json": json.dumps([]),
                "referenced_works_json": json.dumps(["https://openalex.org/W1", "https://openalex.org/W2", "https://openalex.org/W99"]),
            },
        ]

        features_df, panel_df, edges = extract_features.run_feature_extraction(
            raw_records=raw_records,
            compiled_lexicons=self.compiled,
            min_referenced_works=5,
            baseline_start_ym="2021-01",
            baseline_end_ym="2022-12",
            collect_edges=True,
        )

        # W3 excluded by ref_count > 5
        self.assertEqual(len(features_df), 2)
        w2 = features_df.loc[features_df["work_id"] == "https://openalex.org/W2"].iloc[0]
        self.assertEqual(w2["in_corpus_ref_count"], 1)
        self.assertEqual(w2["in_corpus_self_cite_count"], 1)
        self.assertEqual(w2["in_corpus_same_inst_cite_count"], 1)
        self.assertAlmostEqual(w2["in_corpus_self_cite_rate"], 1.0)
        self.assertEqual(len(edges), 13)  # 6 from W1 + 7 from W2

        # Panel has 'all' and 'journal' strata
        self.assertTrue({"all", "journal"}.issubset(set(panel_df["stratum"].unique())))
        p_2024 = panel_df[(panel_df["stratum"] == "all") & (panel_df["year_month"] == "2024-02")].iloc[0]
        self.assertAlmostEqual(p_2024["has_focal_ai"], 1.0)
        self.assertAlmostEqual(p_2024["has_focal_ai_excess_diff"], 1.0)
        self.assertTrue(math.isnan(p_2024["has_focal_ai_excess_ratio"]))  # 0 baseline => NaN ratio


if __name__ == "__main__":
    unittest.main()
