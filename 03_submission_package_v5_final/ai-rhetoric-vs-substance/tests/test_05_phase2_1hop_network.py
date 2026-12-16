"""Unit tests for standalone `src/05_phase2_1hop_network.py` (CLI, 5-tier, OLS/PPML/Pair-Clustered, Fig. 6)."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phase2_mod", REPO_ROOT / "src" / "05_phase2_1hop_network.py")
assert spec is not None and spec.loader is not None
p2_mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = p2_mod
spec.loader.exec_module(p2_mod)


class TestPhase2Network(unittest.TestCase):
    def test_cli_step_argument_parsing(self) -> None:
        args = p2_mod.parse_args(["--step", "plot"])
        self.assertEqual(args.step, "plot")
        args_all = p2_mod.parse_args(["--step", "all"])
        self.assertEqual(args_all.step, "all")

    def test_classify_5tier_models_and_fig6(self) -> None:
        rng = np.random.default_rng(123)
        # Build synthetic 30-work matched cohort (15 pairs across 3 groups)
        cohort_rows = []
        hist_rows = []
        citing_rows = []
        pid = 0
        for grp in ["CS_Core", "Biz_Mkt", "Sociology"]:
            for i in range(6):
                pid += 1
                qtr = "2023Q2" if i % 2 == 0 else "2024Q1"
                is_pp = bool(i % 3 == 0)
                for is_hi, label in [(0, "control"), (1, "high_slop")]:
                    wid = f"https://openalex.org/W_{grp}_{i}_{is_hi}"
                    a_first = f"https://openalex.org/A_{grp}_{i}_{is_hi}_1"
                    a_last = f"https://openalex.org/A_{grp}_{i}_{is_hi}_2"
                    a_other = f"https://openalex.org/A_{grp}_{i}_{is_hi}_3"
                    ror = f"https://ror.org/R_{grp}_{i}"
                    cohort_rows.append(
                        {
                            "work_id": wid,
                            "pair_id": pid,
                            "group_name": grp,
                            "year_month": "2023-06" if qtr == "2023Q2" else "2024-02",
                            "year_quarter": qtr,
                            "is_preprint": is_pp,
                            "cohort_cand": label,
                            "is_high_slop": is_hi,
                            "is_oa": int((i + is_hi) % 2 == 0),
                            "ref_count": int(20 + 30 * is_hi + i),
                            "rhetoric_z": float(1.5 if is_hi else -0.8) + 0.1 * i,
                            "title": "A Systematic Review of AI" if (i == 0 and is_hi == 1) else f"Empirical Study {i}",
                            "abstract_text": f"Machine learning empirical models {grp} study {i} citation network {is_hi}.",
                            "primary_topic_id": f"T_{grp}",
                            "author_ids_json": json.dumps([a_first, a_last]),
                            "institution_rors_json": json.dumps([ror]),
                            "authorships_json": json.dumps([
                                {"author_id": a_first, "author_position": "first", "ror_ids": [ror]},
                                {"author_id": a_last, "author_position": "last", "ror_ids": [ror]},
                            ]),
                        }
                    )
                    # Vary career co-authorship closure & output
                    n_rep = 2 if (i + is_hi) % 2 == 0 else 1
                    for k in range(n_rep):
                        hist_rows.append(
                            {
                                "work_id": f"H_{wid}_{k}",
                                "publication_date": f"2020-0{k+1}-01",
                                "author_ids_json": json.dumps([a_first, a_last]),
                                "institution_rors_json": json.dumps([ror]),
                                "authorships_json": json.dumps([
                                    {"author_id": a_first, "author_position": "first", "ror_ids": [ror]},
                                    {"author_id": a_last, "author_position": "last", "ror_ids": [ror]},
                                ]),
                            }
                        )
                    if i % 2 == 1:
                        hist_rows.append(
                            {
                                "work_id": f"H_{wid}_extra",
                                "publication_date": "2021-05-01",
                                "author_ids_json": json.dumps([a_first, a_other]),
                                "institution_rors_json": json.dumps([ror]),
                                "authorships_json": json.dumps([
                                    {"author_id": a_first, "author_position": "first", "ror_ids": [ror]},
                                    {"author_id": a_other, "author_position": "last", "ror_ids": [ror]},
                                ]),
                            }
                        )
                    # Self-cites (1 or 2) and external cites (2-6)
                    for sc in range(1 + ((i + is_hi) % 2)):
                        citing_rows.append(
                            {
                                "citing_work_id": f"C_self_{wid}_{sc}",
                                "year_month": "2024-05",
                                "primary_topic_id": f"T_{grp}",
                                "abstract_text": f"Machine learning empirical models {grp} study {i}.",
                                "author_ids_json": json.dumps([a_first]),
                                "institution_rors_json": json.dumps([ror]),
                                "referenced_works_json": json.dumps([wid]),
                            }
                        )
                    n_ext = int(rng.integers(3, 7)) if is_hi else int(rng.integers(1, 4))
                    for e in range(n_ext):
                        citing_rows.append(
                            {
                                "citing_work_id": f"C_ext_{wid}_{e}",
                                "year_month": f"2024-0{(e % 6) + 4}",
                                "primary_topic_id": f"T_{grp}",
                                "abstract_text": f"Broad external literature discussion topic {e} in {grp}.",
                                "author_ids_json": json.dumps([f"https://openalex.org/A_ext_{wid}_{e}"]),
                                "institution_rors_json": json.dumps([f"https://ror.org/R_ext_{e}"]),
                                "referenced_works_json": json.dumps([wid]),
                            }
                        )

        cohort_df = pd.DataFrame(cohort_rows)
        hist_df = pd.DataFrame(hist_rows)
        citing_df = pd.DataFrame(citing_rows)

        edges_df, author_meta_df = p2_mod.classify_5tier_and_similarity(cohort_df, citing_df, hist_df, svd_components=8)
        self.assertIn("1_self_cite", set(edges_df["social_tier"]))
        self.assertIn("5_external_non_clique", set(edges_df["social_tier"]))

        t4, t5_hc3, t5_cluster = p2_mod.fit_phase2_models(cohort_df, edges_df, author_meta_df)
        self.assertIn("High-Rhetoric", set(t4["cohort_label"]))
        self.assertFalse(t5_hc3.empty)
        self.assertFalse(t5_cluster.empty)
        self.assertIn("is_oa", set(t5_hc3["term"]))
        self.assertIn("log_ref_count", set(t5_hc3["term"]))
        self.assertIn("rhetoric_z", set(t5_hc3["term"]))

        with tempfile.TemporaryDirectory() as tmpdir:
            kinetics = pd.DataFrame([
                {"cohort_cand": "control", "lag_bin": "0–12m", "clique_pct": 25.0},
                {"cohort_cand": "control", "lag_bin": "13–24m", "clique_pct": 19.0},
                {"cohort_cand": "high_slop", "lag_bin": "0–12m", "clique_pct": 20.0},
                {"cohort_cand": "high_slop", "lag_bin": "13–24m", "clique_pct": 14.0},
            ])
            p6 = p2_mod.plot_fig6_phase2_citation_vehicle(t4, kinetics, Path(tmpdir))
            self.assertTrue(p6.exists() and p6.stat().st_size > 10_000)


if __name__ == "__main__":
    unittest.main()
