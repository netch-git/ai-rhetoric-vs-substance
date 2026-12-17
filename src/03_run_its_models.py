#!/usr/bin/env python3
"""
03_run_its_models.py — Phase 1 Statistical Modeling (Multi-Group ITS, Event Study, H2 OR, H3 Pilot)

Implements statistically rigorous Phase 1 tests on `data/processed/monthly_panel.parquet`
and `data/processed/works_features.parquet`:
  1. Multi-Group Interrupted Time Series (ITS) with Newey-West HAC standard errors
     at exogenous calendar intervention points T1 (2022-12, ChatGPT release) and
     T2 (2024-04, Gen-1 marker visibility & evasion onset).
     Exogenous calendar timing avoids the outcome-triggered treatment timing bias
     identified by Renault, Bergeaud, & Bosquet (PNAS, 2026, DOI: 10.1073/pnas.2618638123).
  2. Dynamic Event Study (Quarterly lead/lag dummies x Group, ref = 2022Q4).
  3. H2 Co-occurrence Odds Ratios (AI style / colon title x statistical template /
     cliche implications) by period & year, plus interaction logistic regression.
  4. H3 Pilot Stratification: Reference counts, in-corpus self-citation rate, and
     same-institution citation rate across `ai_style_template_score` tiers.

Outputs (under `data/processed/`):
  - `its_per_group_results.csv`
  - `its_multigroup_results.csv`
  - `event_study_results.csv`
  - `h2_odds_ratios.csv`
  - `h2_logit_results.csv`
  - `h3_pilot_summary.csv`
  - `phase1_model_report.json`

Usage:
  python src/03_run_its_models.py
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
import yaml
from scipy import stats

try:
    import polars as pl
except ImportError:
    pl = None  # type: ignore[assignment]

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None  # type: ignore[assignment]


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("its_models")


ITS_OUTCOMES = [
    "has_focal_ai",
    "has_focal_delve",
    "has_secondary_ai",
    "copula_is_are_per_100w",
    "has_colon_title",
    "has_stat_template",
    "has_stat_and_cliche",
]

EVENT_STUDY_OUTCOMES = [
    "has_focal_ai",
    "has_focal_delve",
    "has_secondary_ai",
    "copula_is_are_per_100w",
    "has_stat_template",
]


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def read_parquet_as_pandas(path: Path) -> pd.DataFrame:
    if pl is not None:
        return pl.read_parquet(path).to_pandas()
    if pq is not None:
        return pq.read_table(path).to_pandas()
    return pd.read_parquet(path)


def add_its_time_columns(df: pd.DataFrame, t1_ym: str, t2_ym: str) -> pd.DataFrame:
    """Add exogenous segmented time columns for Multi-Group ITS."""
    out = df.copy()
    all_yms = sorted(out["year_month"].unique())
    ym_to_idx = {ym: idx for idx, ym in enumerate(all_yms)}

    t1_idx = ym_to_idx.get(t1_ym)
    t2_idx = ym_to_idx.get(t2_ym)
    if t1_idx is None:
        # Fallback: first month >= t1_ym
        ge = [i for ym, i in ym_to_idx.items() if ym >= t1_ym]
        t1_idx = ge[0] if ge else len(all_yms)
    if t2_idx is None:
        ge = [i for ym, i in ym_to_idx.items() if ym >= t2_ym]
        t2_idx = ge[0] if ge else len(all_yms)

    out["t"] = out["year_month"].map(ym_to_idx).astype(float)
    out["post_t1"] = (out["t"] >= t1_idx).astype(float)
    out["time_since_t1"] = np.maximum(0.0, out["t"] - t1_idx)
    out["post_t2"] = (out["t"] >= t2_idx).astype(float)
    out["time_since_t2"] = np.maximum(0.0, out["t"] - t2_idx)

    # Quarter label for dynamic event study (e.g. "2022Q4")
    dt = pd.to_datetime(out["year_month"] + "-01")
    out["year"] = dt.dt.year
    out["quarter"] = dt.dt.year.astype(str) + "Q" + dt.dt.quarter.astype(str)
    return out


# ------------------------------------------------------------------------------
# 1. Per-Group & Pooled Multi-Group ITS (Newey-West HAC)
# ------------------------------------------------------------------------------


def fit_its_models(
    panel_df: pd.DataFrame,
    t1_ym: str,
    t2_ym: str,
    ref_group: str = "CS_Core",
    hac_lags: int = 3,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Fit per-group and pooled multi-group segmented ITS models."""
    per_group_rows: List[Dict[str, Any]] = []
    multigroup_rows: List[Dict[str, Any]] = []

    for stratum in ["all", "journal", "preprint"]:
        sub_s = panel_df[panel_df["stratum"] == stratum].copy()
        if sub_s.empty:
            continue
        sub_s = add_its_time_columns(sub_s, t1_ym=t1_ym, t2_ym=t2_ym)

        # (a) Per-group ITS
        for grp, gdf in sub_s.groupby("group_name"):
            gdf = gdf.sort_values("t")
            if len(gdf) < 12:
                continue
            maxlags = min(hac_lags, max(1, len(gdf) // 6))

            for outcome in ITS_OUTCOMES:
                if outcome not in gdf.columns or gdf[outcome].isna().all():
                    continue
                valid = gdf.dropna(subset=[outcome])
                if len(valid) < 12:
                    continue
                formula = f"{outcome} ~ t + post_t1 + time_since_t1 + post_t2 + time_since_t2"
                res = smf.ols(formula, data=valid).fit(
                    cov_type="HAC", cov_kwds={"maxlags": maxlags}
                )
                ci = res.conf_int()
                for term in res.params.index:
                    per_group_rows.append(
                        {
                            "stratum": stratum,
                            "group_name": grp,
                            "outcome": outcome,
                            "term": term,
                            "coef": float(res.params[term]),
                            "se_hac": float(res.bse[term]),
                            "p_value": float(res.pvalues[term]),
                            "ci_low": float(ci.loc[term, 0]),
                            "ci_high": float(ci.loc[term, 1]),
                            "r2": float(res.rsquared),
                            "n_months": int(res.nobs),
                        }
                    )

        # (b) Pooled Multi-Group ITS (CS_Core as reference group)
        groups_present = sorted(sub_s["group_name"].unique())
        if ref_group in groups_present and len(groups_present) >= 2:
            sub_s = sub_s.sort_values(["group_name", "t"])
            for outcome in ITS_OUTCOMES:
                if outcome not in sub_s.columns or sub_s[outcome].isna().all():
                    continue
                valid = sub_s.dropna(subset=[outcome])
                if len(valid) < 24:
                    continue
                formula = (
                    f"{outcome} ~ C(group_name, Treatment(reference='{ref_group}')) "
                    "* (t + post_t1 + time_since_t1 + post_t2 + time_since_t2)"
                )
                res = smf.ols(formula, data=valid).fit(cov_type="HC3")
                ci = res.conf_int()
                for term in res.params.index:
                    multigroup_rows.append(
                        {
                            "stratum": stratum,
                            "ref_group": ref_group,
                            "outcome": outcome,
                            "term": term,
                            "coef": float(res.params[term]),
                            "se_hc3": float(res.bse[term]),
                            "p_value": float(res.pvalues[term]),
                            "ci_low": float(ci.loc[term, 0]),
                            "ci_high": float(ci.loc[term, 1]),
                            "r2": float(res.rsquared),
                            "n_obs": int(res.nobs),
                        }
                    )

    return pd.DataFrame(per_group_rows), pd.DataFrame(multigroup_rows)


# ------------------------------------------------------------------------------
# 2. Dynamic Event Study (Quarterly Dummies relative to 2022Q4)
# ------------------------------------------------------------------------------


def fit_dynamic_event_study(
    panel_df: pd.DataFrame,
    ref_quarter: str = "2022Q4",
    stratum: str = "all",
) -> pd.DataFrame:
    """
    Estimate quarterly dynamic event-study coefficients relative to `ref_quarter`
    for each group independently (y ~ C(quarter, Treatment(ref_quarter))) using
    HC3 robust standard errors across monthly observations within each quarter.
    """
    sub = panel_df[panel_df["stratum"] == stratum].copy()
    if sub.empty:
        return pd.DataFrame()

    dt = pd.to_datetime(sub["year_month"] + "-01")
    sub["quarter"] = dt.dt.year.astype(str) + "Q" + dt.dt.quarter.astype(str)
    quarters_sorted = sorted(sub["quarter"].unique())
    if ref_quarter not in quarters_sorted:
        ref_quarter = quarters_sorted[0]

    q_to_rel = {q: idx - quarters_sorted.index(ref_quarter) for idx, q in enumerate(quarters_sorted)}

    rows: List[Dict[str, Any]] = []
    for grp, gdf in sub.groupby("group_name"):
        for outcome in EVENT_STUDY_OUTCOMES:
            if outcome not in gdf.columns or gdf[outcome].isna().all():
                continue
            valid = gdf.dropna(subset=[outcome])
            if valid["quarter"].nunique() < 3 or ref_quarter not in set(valid["quarter"]):
                continue

            formula = f"{outcome} ~ C(quarter, Treatment(reference='{ref_quarter}'))"
            res = smf.ols(formula, data=valid).fit(cov_type="HC3")
            ci = res.conf_int()

            # Reference quarter = 0 by construction
            rows.append(
                {
                    "stratum": stratum,
                    "group_name": grp,
                    "outcome": outcome,
                    "quarter": ref_quarter,
                    "rel_quarter": 0,
                    "coef": 0.0,
                    "se": 0.0,
                    "ci_low": 0.0,
                    "ci_high": 0.0,
                    "p_value": 1.0,
                }
            )
            prefix = f"C(quarter, Treatment(reference='{ref_quarter}'))[T."
            for term in res.params.index:
                if term.startswith(prefix) and term.endswith("]"):
                    q_label = term[len(prefix) : -1]
                    rows.append(
                        {
                            "stratum": stratum,
                            "group_name": grp,
                            "outcome": outcome,
                            "quarter": q_label,
                            "rel_quarter": q_to_rel.get(q_label, 0),
                            "coef": float(res.params[term]),
                            "se": float(res.bse[term]),
                            "ci_low": float(ci.loc[term, 0]),
                            "ci_high": float(ci.loc[term, 1]),
                            "p_value": float(res.pvalues[term]),
                        }
                    )

    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(["outcome", "group_name", "quarter"]).reset_index(drop=True)
    return out


# ------------------------------------------------------------------------------
# 3. H2 Co-occurrence Odds Ratios & Interaction Logit
# ------------------------------------------------------------------------------


def _compute_2x2_odds_ratio(x: pd.Series, y: pd.Series) -> Dict[str, Any]:
    """Compute Haldane-Anscombe corrected 2x2 Odds Ratio, 95% CI, and Fisher/Chi2 p-value."""
    xb = x.astype(bool)
    yb = y.astype(bool)
    a = int((xb & yb).sum())       # exposed & outcome
    b = int((xb & ~yb).sum())      # exposed & no outcome
    c = int((~xb & yb).sum())      # unexposed & outcome
    d = int((~xb & ~yb).sum())     # unexposed & no outcome

    # Haldane-Anscombe 0.5 correction only if any cell is 0
    if min(a, b, c, d) == 0:
        a_c, b_c, c_c, d_c = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    else:
        a_c, b_c, c_c, d_c = float(a), float(b), float(c), float(d)

    odds_ratio = (a_c * d_c) / (b_c * c_c)
    log_or = math.log(odds_ratio)
    se_log_or = math.sqrt(1.0 / a_c + 1.0 / b_c + 1.0 / c_c + 1.0 / d_c)
    ci_low = math.exp(log_or - 1.96 * se_log_or)
    ci_high = math.exp(log_or + 1.96 * se_log_or)

    _, p_val = stats.fisher_exact([[a, b], [c, d]])
    return {
        "n_total": a + b + c + d,
        "a_both": a,
        "b_x_only": b,
        "c_y_only": c,
        "d_neither": d,
        "odds_ratio": float(odds_ratio),
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "p_value": float(p_val),
    }


def add_period_label(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["year"] = out["year_month"].str.slice(0, 4).astype(int)
    out["period"] = np.where(
        out["year_month"] <= "2022-12",
        "1_Pre (2021-22)",
        np.where(
            out["year_month"] <= "2024-03",
            "2_Surge (2023-24Q1)",
            "3_PostEvasion (2024Q2-26)",
        ),
    )
    out["post_2023"] = (out["year_month"] >= "2023-01").astype(int)
    return out


def run_h2_cooccurrence_analysis(works_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Compute H2 co-occurrence Odds Ratios and post-2023 interaction logistic regressions."""
    df = add_period_label(works_df)
    pairs = [
        ("has_focal_ai", "has_stat_template"),
        ("has_focal_ai", "has_cliche_implication"),
        ("has_focal_ai", "has_stat_and_cliche"),
        ("has_colon_title", "has_stat_template"),
        ("has_colon_title", "has_stat_and_cliche"),
        ("has_any_ai_marker", "has_stat_and_cliche"),
    ]

    or_rows: List[Dict[str, Any]] = []
    # By (group_name, period)
    for (grp, per), sub in df.groupby(["group_name", "period"]):
        for x_col, y_col in pairs:
            res = _compute_2x2_odds_ratio(sub[x_col], sub[y_col])
            or_rows.append(
                {
                    "granularity": "period",
                    "group_name": grp,
                    "time_slice": per,
                    "exposure": x_col,
                    "outcome": y_col,
                    **res,
                }
            )

    # By (group_name, year) for plotting annual OR trajectories
    for (grp, yr), sub in df.groupby(["group_name", "year"]):
        for x_col, y_col in [
            ("has_focal_ai", "has_stat_template"),
            ("has_focal_ai", "has_stat_and_cliche"),
            ("has_colon_title", "has_stat_and_cliche"),
        ]:
            res = _compute_2x2_odds_ratio(sub[x_col], sub[y_col])
            or_rows.append(
                {
                    "granularity": "year",
                    "group_name": grp,
                    "time_slice": str(yr),
                    "exposure": x_col,
                    "outcome": y_col,
                    **res,
                }
            )

    # Interaction Logit for Biz_Mkt & Sociology (and CS_Core if sufficient positives)
    logit_rows: List[Dict[str, Any]] = []
    df["log_abs_words"] = np.log1p(df["abstract_word_count"].clip(lower=0))
    df["focal_ai_int"] = df["has_focal_ai"].astype(int)
    df["colon_title_int"] = df["has_colon_title"].astype(int)
    df["preprint_int"] = df["is_preprint"].astype(int)

    for grp, sub in df.groupby("group_name"):
        for outcome in ["has_stat_template", "has_stat_and_cliche"]:
            y_pos = int(sub[outcome].sum())
            if y_pos < 25 or len(sub) < 100:
                continue
            sub_m = sub.copy()
            sub_m["y_bin"] = sub_m[outcome].astype(int)
            formula = (
                "y_bin ~ focal_ai_int * post_2023 + colon_title_int * post_2023 "
                "+ preprint_int + log_abs_words"
            )
            try:
                model = smf.logit(formula, data=sub_m).fit(disp=False, maxiter=100)
                ci = model.conf_int()
                for term in model.params.index:
                    coef = float(model.params[term])
                    logit_rows.append(
                        {
                            "group_name": grp,
                            "outcome": outcome,
                            "term": term,
                            "log_odds": coef,
                            "odds_ratio": float(math.exp(coef)),
                            "se": float(model.bse[term]),
                            "p_value": float(model.pvalues[term]),
                            "or_ci_low": float(math.exp(ci.loc[term, 0])),
                            "or_ci_high": float(math.exp(ci.loc[term, 1])),
                            "n_obs": int(model.nobs),
                            "n_positive": y_pos,
                            "pseudo_r2": float(model.prsquared),
                        }
                    )
            except Exception as exc:
                logger.warning("Logit skipped for (%s, %s): %s", grp, outcome, exc)

    return pd.DataFrame(or_rows), pd.DataFrame(logit_rows)


# ------------------------------------------------------------------------------
# 4. H3 Pilot Stratification (Template x AI Style Score vs Citations / Entropy)
# ------------------------------------------------------------------------------


def run_h3_pilot_analysis(works_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize ref_count, self-citation, same-institution citation, and entropy by score tier."""
    df = add_period_label(works_df)
    df["score_tier"] = np.where(
        df["ai_style_template_score"] >= 3,
        "3+ (High)",
        df["ai_style_template_score"].astype(int).astype(str),
    )

    rows: List[Dict[str, Any]] = []
    for (grp, per, tier), sub in df.groupby(["group_name", "period", "score_tier"]):
        in_corp = sub[sub["in_corpus_ref_count"] > 0]
        rows.append(
            {
                "group_name": grp,
                "period": per,
                "score_tier": tier,
                "n_works": int(len(sub)),
                "mean_ref_count": float(sub["ref_count"].mean()),
                "median_ref_count": float(sub["ref_count"].median()),
                "mean_cited_by_count": float(sub["cited_by_count"].mean()),
                "mean_shannon_entropy": float(sub["shannon_lexical_entropy"].mean()),
                "mean_long_word_ratio": float(sub["long_word_ratio"].mean()),
                "n_with_in_corpus_refs": int(len(in_corp)),
                "mean_self_cite_rate": (
                    float(in_corp["in_corpus_self_cite_rate"].mean()) if len(in_corp) > 0 else np.nan
                ),
                "mean_same_inst_cite_rate": (
                    float(in_corp["in_corpus_same_inst_cite_rate"].mean()) if len(in_corp) > 0 else np.nan
                ),
            }
        )

    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(["group_name", "period", "score_tier"]).reset_index(drop=True)
    return out


# ------------------------------------------------------------------------------
# CLI Entrypoint
# ------------------------------------------------------------------------------


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Phase 1 Multi-Group ITS, Event Study, H2 OR, and H3 Pilot models.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/settings.yaml"),
        help="Path to settings.yaml",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    settings = load_yaml(args.config)
    proc_dir = Path(settings["paths"]["processed_dir"])
    interventions = settings["date_range"]["interventions"]
    t1_ym = str(interventions["t1_chatgpt_release"])
    t2_ym = str(interventions["t2_evasion_onset"])

    panel_df = read_parquet_as_pandas(proc_dir / "monthly_panel.parquet")
    works_df = read_parquet_as_pandas(proc_dir / "works_features.parquet")
    logger.info("Loaded monthly_panel (%d rows) and works_features (%d rows).", len(panel_df), len(works_df))

    its_per_group, its_multigroup = fit_its_models(panel_df, t1_ym=t1_ym, t2_ym=t2_ym)
    event_study = fit_dynamic_event_study(panel_df, ref_quarter="2022Q4", stratum="all")
    h2_or, h2_logit = run_h2_cooccurrence_analysis(works_df)
    h3_pilot = run_h3_pilot_analysis(works_df)

    its_per_group.to_csv(proc_dir / "its_per_group_results.csv", index=False)
    its_multigroup.to_csv(proc_dir / "its_multigroup_results.csv", index=False)
    event_study.to_csv(proc_dir / "event_study_results.csv", index=False)
    h2_or.to_csv(proc_dir / "h2_odds_ratios.csv", index=False)
    h2_logit.to_csv(proc_dir / "h2_logit_results.csv", index=False)
    h3_pilot.to_csv(proc_dir / "h3_pilot_summary.csv", index=False)

    report = {
        "interventions": {"t1": t1_ym, "t2": t2_ym},
        "n_works_analyzed": int(len(works_df)),
        "outputs": {
            "its_per_group_rows": int(len(its_per_group)),
            "its_multigroup_rows": int(len(its_multigroup)),
            "event_study_rows": int(len(event_study)),
            "h2_odds_ratios_rows": int(len(h2_or)),
            "h2_logit_rows": int(len(h2_logit)),
            "h3_pilot_rows": int(len(h3_pilot)),
        },
    }
    (proc_dir / "phase1_model_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    logger.info("Saved all Phase 1 statistical model outputs under %s", proc_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
