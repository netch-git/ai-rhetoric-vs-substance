"""Unit tests for `src/03_run_its_models.py` and `src/04_plot_figures.py`."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_mod(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


its_mod = _load_mod("its_models_test", "src/03_run_its_models.py")
plot_mod = _load_mod("plot_figures_test", "src/04_plot_figures.py")


def _make_synthetic_panel() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    yms = pd.date_range("2021-01-01", "2026-12-01", freq="MS").strftime("%Y-%m").tolist()
    rows = []
    for stratum in ["all", "journal", "preprint"]:
        for grp, base_focal in [("CS_Core", 0.05), ("Biz_Mkt", 0.04), ("Sociology", 0.05)]:
            for idx, ym in enumerate(yms):
                post1 = 1.0 if ym >= "2022-12" else 0.0
                post2 = 1.0 if ym >= "2024-04" else 0.0
                focal = base_focal + 0.08 * post1 + (0.04 if grp != "CS_Core" else 0.01) * post2 + rng.normal(0, 0.005)
                delve = 0.002 + 0.01 * post1 - (0.004 if grp == "CS_Core" else 0.001) * post2 + rng.normal(0, 0.001)
                rows.append(
                    {
                        "group_name": grp,
                        "year_month": ym,
                        "stratum": stratum,
                        "n_works": 400,
                        "has_focal_ai": max(0.0, focal),
                        "has_focal_delve": max(0.0, delve),
                        "has_secondary_ai": 0.35 + 0.12 * post1 + 0.08 * post2 + rng.normal(0, 0.01),
                        "copula_is_are_per_100w": 1.8 - 0.25 * post1 - 0.35 * post2 + rng.normal(0, 0.03),
                        "has_colon_title": 0.30 + 0.05 * post1 + 0.06 * post2,
                        "has_stat_template": (0.16 if grp == "Biz_Mkt" else 0.02) + 0.05 * post2,
                        "has_stat_and_cliche": (0.03 if grp == "Biz_Mkt" else 0.003) + 0.015 * post2,
                    }
                )
    return pd.DataFrame(rows)


def _make_synthetic_works() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    yms = ["2021-06", "2022-06", "2023-06", "2024-06", "2025-06", "2026-06"]
    rows = []
    for grp in ["CS_Core", "Biz_Mkt", "Sociology"]:
        for ym in yms:
            post = ym >= "2023-01"
            for i in range(60):
                focal = bool(rng.random() < (0.15 if post else 0.05))
                colon = bool(rng.random() < 0.40)
                p_stat = (0.30 if (grp == "Biz_Mkt" and focal and post) else 0.15 if grp == "Biz_Mkt" else 0.04)
                stat = bool(rng.random() < p_stat)
                cliche = bool(rng.random() < (0.40 if stat else 0.05))
                score = int(focal) + int(colon) + int(stat) + int(cliche)
                rows.append(
                    {
                        "work_id": f"W_{grp}_{ym}_{i}",
                        "year_month": ym,
                        "group_name": grp,
                        "is_preprint": bool(rng.random() < 0.2),
                        "abstract_word_count": int(rng.integers(100, 250)),
                        "ref_count": int(rng.integers(10, 60)),
                        "cited_by_count": int(rng.integers(0, 20)),
                        "shannon_lexical_entropy": float(rng.uniform(5.5, 6.8)),
                        "long_word_ratio": float(rng.uniform(0.15, 0.30)),
                        "has_focal_ai": focal,
                        "has_secondary_ai": bool(rng.random() < 0.45),
                        "has_any_ai_marker": focal or bool(rng.random() < 0.45),
                        "has_colon_title": colon,
                        "has_stat_template": stat,
                        "has_cliche_implication": cliche,
                        "has_stat_and_cliche": stat and cliche,
                        "ai_style_template_score": score,
                        "in_corpus_ref_count": int(rng.integers(0, 4)),
                        "in_corpus_self_cite_rate": float(rng.uniform(0.0, 0.3)),
                        "in_corpus_same_inst_cite_rate": float(rng.uniform(0.0, 0.4)),
                    }
                )
    return pd.DataFrame(rows)


class TestModelsAndPlots(unittest.TestCase):
    def test_its_event_study_h2_h3_and_plotting(self) -> None:
        panel = _make_synthetic_panel()
        works = _make_synthetic_works()

        its_pg, its_mg = its_mod.fit_its_models(panel, t1_ym="2022-12", t2_ym="2024-04")
        self.assertFalse(its_pg.empty)
        self.assertFalse(its_mg.empty)
        self.assertIn("time_since_t2", set(its_pg["term"]))

        es = its_mod.fit_dynamic_event_study(panel, ref_quarter="2022Q4", stratum="all")
        self.assertFalse(es.empty)
        self.assertIn(0, set(es["rel_quarter"]))

        h2_or, h2_logit = its_mod.run_h2_cooccurrence_analysis(works)
        self.assertFalse(h2_or.empty)
        self.assertFalse(h2_logit.empty)

        h3 = its_mod.run_h3_pilot_analysis(works)
        self.assertFalse(h3.empty)

        with tempfile.TemporaryDirectory() as tmpdir:
            fig_dir = Path(tmpdir)
            panel["date"] = pd.to_datetime(panel["year_month"] + "-01")
            plot_mod.setup_style()
            p1 = plot_mod.plot_fig1_h1_trajectories(panel, fig_dir, "2022-12", "2024-04")
            p2 = plot_mod.plot_fig2_event_study(es, fig_dir)
            p3 = plot_mod.plot_fig3_h2_template_and_odds(panel, h2_or, fig_dir, "2022-12", "2024-04")
            p4 = plot_mod.plot_fig4_h3_pilot(h3, fig_dir)
            p5 = plot_mod.plot_fig5_preprint_vs_journal(panel, fig_dir, "2022-12", "2024-04")

            for p in [p1, p2, p3, p4, p5]:
                self.assertIsNotNone(p)
                assert p is not None
                self.assertTrue(p.exists() and p.stat().st_size > 10_000)


if __name__ == "__main__":
    unittest.main()
