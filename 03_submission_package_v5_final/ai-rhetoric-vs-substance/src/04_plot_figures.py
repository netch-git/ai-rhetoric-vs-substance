#!/usr/bin/env python3
"""
04_plot_figures.py — Phase 1 Publication-Grade Comparative Visualizations

Generates 5 figures under `figures/` (300 DPI PNG):
  1. `fig1_h1_lexical_and_copula.png`:
       2x2 monthly trajectories (with 3-month rolling mean) of Gen-1 focal AI
       markers, `delve`, Gen-2 secondary markers, and `is`/`are` copula rate
       across CS_Core, Biz_Mkt, and Sociology with T1 (2022-12) & T2 (2024-04).
  2. `fig2_event_study.png`:
       1x3 quarterly dynamic event-study coefficients (ref = 2022Q4) with 95% CIs.
  3. `fig3_h2_template_and_odds.png`:
       1x2 panel: (A) Monthly statistical template & template x cliche rates;
       (B) Annual co-occurrence Odds Ratios (with 95% CI) in Biz_Mkt & Sociology.
  4. `fig4_h3_citation_pilot.png`:
       1x3 panel: Reference count, in-corpus self-citation rate, and
       same-institution citation rate by `ai_style_template_score` tier (2023-2026).
  5. `fig5_preprint_vs_journal_lag.png`:
       1x2 panel: Preprint vs. peer-reviewed journal trajectories separating
       publication lag from adoption lag.

Usage:
  python src/04_plot_figures.py
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import yaml

try:
    import polars as pl
except ImportError:
    pl = None  # type: ignore[assignment]


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("plot_figures")


# Colorblind-safe Okabe-Ito palette
GROUP_COLORS: Dict[str, str] = {
    "CS_Core": "#0072B2",    # Blue
    "Biz_Mkt": "#D55E00",    # Vermillion
    "Sociology": "#009E73",  # Bluish green
}
GROUP_LABELS: Dict[str, str] = {
    "CS_Core": "CS Core (AI & Software)",
    "Biz_Mkt": "Business & Marketing",
    "Sociology": "Sociology & Pol. Sci.",
}


def setup_style() -> None:
    sns.set_theme(style="whitegrid", context="paper", font_scale=1.15)
    plt.rcParams.update(
        {
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 150,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
        }
    )


def load_yaml(path: Path) -> Dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def read_panel(proc_dir: Path) -> pd.DataFrame:
    pq_path = proc_dir / "monthly_panel.parquet"
    csv_path = proc_dir / "monthly_panel.csv"
    if csv_path.exists():
        df = pd.read_csv(csv_path)
    elif pl is not None and pq_path.exists():
        df = pl.read_parquet(pq_path).to_pandas()
    else:
        df = pd.read_parquet(pq_path)
    df["date"] = pd.to_datetime(df["year_month"] + "-01")
    return df


def _add_intervention_lines(ax: plt.Axes, t1_date: pd.Timestamp, t2_date: pd.Timestamp) -> None:
    ax.axvline(t1_date, color="#333333", linestyle="--", linewidth=1.1, alpha=0.8)
    ax.axvline(t2_date, color="#CC79A7", linestyle=":", linewidth=1.3, alpha=0.9)


def plot_fig1_h1_trajectories(
    panel: pd.DataFrame,
    fig_dir: Path,
    t1_ym: str,
    t2_ym: str,
) -> Path:
    sub = panel[panel["stratum"] == "all"].sort_values("date")
    t1_dt = pd.to_datetime(t1_ym + "-01")
    t2_dt = pd.to_datetime(t2_ym + "-01")

    specs = [
        ("has_focal_ai", "Gen-1 Focal AI Markers (%)", 100.0),
        ("has_focal_delve", "Keyword: 'delve' (%)", 100.0),
        ("has_secondary_ai", "Gen-2 / Camouflage AI Markers (%)", 100.0),
        ("copula_is_are_per_100w", "Simple Copulas 'is/are' (per 100 words)", 1.0),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), sharex=True)
    for ax, (col, title, scale) in zip(axes.flat, specs):
        if col not in sub.columns:
            continue
        for grp in ["CS_Core", "Biz_Mkt", "Sociology"]:
            gdf = sub[sub["group_name"] == grp].sort_values("date")
            if gdf.empty:
                continue
            y_raw = gdf[col] * scale
            y_roll = y_raw.rolling(3, min_periods=1, center=True).mean()
            color = GROUP_COLORS[grp]
            ax.plot(gdf["date"], y_raw, color=color, alpha=0.22, linewidth=1.0)
            ax.plot(gdf["date"], y_roll, color=color, linewidth=2.2, label=GROUP_LABELS[grp])

        _add_intervention_lines(ax, t1_dt, t2_dt)
        ax.set_title(title, fontweight="bold")
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # Annotate T1 / T2 on top-left panel
    ylim = axes[0, 0].get_ylim()
    axes[0, 0].text(t1_dt, ylim[1] * 0.94, " T1: ChatGPT", fontsize=8.5, color="#333333", va="top")
    axes[0, 0].text(t2_dt, ylim[1] * 0.94, " T2: Evasion", fontsize=8.5, color="#994F77", va="top")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.suptitle("H1: Cross-Disciplinary AI Lexical Adoption, Evasion & Copula Drop (2021–2026)", y=1.06, fontsize=13, fontweight="bold")
    fig.tight_layout()

    out = fig_dir / "fig1_h1_lexical_and_copula.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_fig2_event_study(es_df: pd.DataFrame, fig_dir: Path) -> Optional[Path]:
    if es_df.empty:
        return None
    specs = [
        ("has_focal_ai", "Gen-1 Focal AI Markers (pp vs 2022Q4)", 100.0),
        ("has_focal_delve", "'delve' Prevalence (pp vs 2022Q4)", 100.0),
        ("copula_is_are_per_100w", "'is/are' per 100w (diff vs 2022Q4)", 1.0),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharex=True)
    offsets = {"CS_Core": -0.18, "Biz_Mkt": 0.0, "Sociology": 0.18}

    for ax, (col, title, scale) in zip(axes, specs):
        sub = es_df[es_df["outcome"] == col]
        if sub.empty:
            continue
        ax.axhline(0.0, color="#555555", linewidth=0.9, linestyle="-")
        ax.axvline(0.0, color="#333333", linewidth=1.0, linestyle="--", alpha=0.7)
        ax.axvline(5.0, color="#CC79A7", linewidth=1.1, linestyle=":", alpha=0.85)  # 2024Q1->Q2

        for grp in ["CS_Core", "Biz_Mkt", "Sociology"]:
            gdf = sub[sub["group_name"] == grp].sort_values("rel_quarter")
            if gdf.empty:
                continue
            x = gdf["rel_quarter"].values + offsets[grp]
            y = gdf["coef"].values * scale
            yerr_low = np.maximum(0.0, (gdf["coef"].values - gdf["ci_low"].values) * scale)
            yerr_high = np.maximum(0.0, (gdf["ci_high"].values - gdf["coef"].values) * scale)
            ax.errorbar(
                x,
                y,
                yerr=[yerr_low, yerr_high],
                fmt="o-",
                markersize=3.5,
                linewidth=1.5,
                capsize=2,
                color=GROUP_COLORS[grp],
                label=GROUP_LABELS[grp],
                alpha=0.9,
            )

        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Quarters Relative to 2022Q4")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.05))
    fig.suptitle("Dynamic Event Study: Quarterly Shifts Relative to 2022Q4 (95% HC3 CI)", y=1.11, fontsize=13, fontweight="bold")
    fig.tight_layout()

    out = fig_dir / "fig2_event_study.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_fig3_h2_template_and_odds(
    panel: pd.DataFrame,
    h2_or: pd.DataFrame,
    fig_dir: Path,
    t1_ym: str,
    t2_ym: str,
) -> Path:
    sub = panel[panel["stratum"] == "all"].sort_values("date")
    t1_dt = pd.to_datetime(t1_ym + "-01")
    t2_dt = pd.to_datetime(t2_ym + "-01")

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8))

    # Panel A: Monthly stat_template & stat_x_cliche in Biz_Mkt & Sociology
    ax = axes[0]
    for grp in ["Biz_Mkt", "Sociology"]:
        gdf = sub[sub["group_name"] == grp].sort_values("date")
        if gdf.empty:
            continue
        c = GROUP_COLORS[grp]
        ax.plot(
            gdf["date"],
            (gdf["has_stat_template"] * 100.0).rolling(3, min_periods=1, center=True).mean(),
            color=c,
            linewidth=2.2,
            label=f"{GROUP_LABELS[grp]} — Stat Template (%)",
        )
        ax.plot(
            gdf["date"],
            (gdf["has_stat_and_cliche"] * 100.0).rolling(3, min_periods=1, center=True).mean(),
            color=c,
            linewidth=1.8,
            linestyle="--",
            label=f"{GROUP_LABELS[grp]} — Stat × Cliche (%)",
        )
    _add_intervention_lines(ax, t1_dt, t2_dt)
    ax.set_title("A. Social Science Template Pipeline Share (3m MA)", fontweight="bold")
    ax.set_ylabel("Share of Works (%)")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.legend(fontsize=8.5, frameon=False)

    # Panel B: Annual Co-occurrence Odds Ratios in Biz_Mkt
    ax = axes[1]
    yr_or = h2_or[
        (h2_or["granularity"] == "year")
        & (h2_or["group_name"] == "Biz_Mkt")
        & (h2_or["outcome"] == "has_stat_and_cliche")
    ].copy()
    ax.axhline(1.0, color="#555555", linestyle="--", linewidth=1.0)
    exp_styles = {
        "has_focal_ai": ("Gen-1 AI Marker × (Stat & Cliche)", "#D55E00", -0.1),
        "has_colon_title": ("Colon Title × (Stat & Cliche)", "#0072B2", 0.1),
    }
    for exp, (lbl, col, off) in exp_styles.items():
        edf = yr_or[yr_or["exposure"] == exp].sort_values("time_slice")
        if edf.empty:
            continue
        x = edf["time_slice"].astype(int).values + off
        y = edf["odds_ratio"].values
        yerr_l = np.maximum(0.0, y - edf["ci_low"].values)
        yerr_h = np.maximum(0.0, edf["ci_high"].values - y)
        ax.errorbar(x, y, yerr=[yerr_l, yerr_h], fmt="o-", color=col, capsize=3, linewidth=2.0, label=lbl)

    ax.set_title("B. Biz & Marketing Co-occurrence Odds Ratios (95% CI)", fontweight="bold")
    ax.set_ylabel("Odds Ratio (OR = 1: no association)")
    ax.set_xlabel("Publication Year")
    ax.legend(fontsize=8.5, frameon=False)

    fig.suptitle("H2: Mechanical Statistical Pipelines & Boilerplate Implications", y=1.03, fontsize=13, fontweight="bold")
    fig.tight_layout()
    out = fig_dir / "fig3_h2_template_and_odds.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_fig4_h3_pilot(h3_df: pd.DataFrame, fig_dir: Path) -> Optional[Path]:
    if h3_df.empty:
        return None
    post = h3_df[h3_df["period"] != "1_Pre (2021-22)"].copy()
    if post.empty:
        post = h3_df.copy()

    # Sample-size-weighted average across post periods per (group_name, score_tier)
    def _wmean(df: pd.DataFrame, val_col: str, weight_col: str) -> float:
        sub = df[[val_col]].copy()
        if weight_col in df.columns:
            sub["_w"] = pd.to_numeric(df[weight_col], errors="coerce").fillna(0.0)
        else:
            sub["_w"] = 1.0
        sub = sub.dropna(subset=[val_col])
        if sub.empty:
            return float("nan")
        w_sum = float(sub["_w"].sum())
        if w_sum > 0:
            return float((sub[val_col] * sub["_w"]).sum() / w_sum)
        return float(sub[val_col].mean())

    agg_rows = []
    for (grp, tier), gdf in post.groupby(["group_name", "score_tier"], observed=False):
        agg_rows.append(
            {
                "group_name": grp,
                "score_tier": tier,
                "mean_ref_count": _wmean(gdf, "mean_ref_count", "n_works"),
                "mean_self_cite_rate": _wmean(
                    gdf,
                    "mean_self_cite_rate",
                    "n_with_in_corpus_refs" if "n_with_in_corpus_refs" in gdf.columns else "n_works",
                ),
                "mean_same_inst_cite_rate": _wmean(
                    gdf,
                    "mean_same_inst_cite_rate",
                    "n_with_in_corpus_refs" if "n_with_in_corpus_refs" in gdf.columns else "n_works",
                ),
            }
        )
    agg = pd.DataFrame(agg_rows)
    tier_order = ["0", "1", "2", "3+ (High)"]
    agg["score_tier"] = pd.Categorical(agg["score_tier"], categories=tier_order, ordered=True)
    agg = agg.sort_values(["group_name", "score_tier"])

    specs = [
        ("mean_ref_count", "Mean Reference Count", 1.0),
        ("mean_self_cite_rate", "In-Corpus Self-Citation Rate (%)", 100.0),
        ("mean_same_inst_cite_rate", "Same-Institution (ROR) Cite Rate (%)", 100.0),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.5))
    for ax, (col, title, scale) in zip(axes, specs):
        for grp in ["CS_Core", "Biz_Mkt", "Sociology"]:
            gdf = agg[agg["group_name"] == grp].dropna(subset=[col])
            if gdf.empty:
                continue
            ax.plot(
                gdf["score_tier"].astype(str),
                gdf[col] * scale,
                marker="o",
                linewidth=2.0,
                color=GROUP_COLORS[grp],
                label=GROUP_LABELS[grp],
            )
        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("AI Style × Template Score Tier")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.06))
    fig.suptitle("H3 Pilot (2023–2026): Reference Volume & In-Corpus Citation Proxies by Score Tier", y=1.12, fontsize=13, fontweight="bold")
    fig.tight_layout()

    out = fig_dir / "fig4_h3_citation_pilot.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_fig5_preprint_vs_journal(
    panel: pd.DataFrame,
    fig_dir: Path,
    t1_ym: str,
    t2_ym: str,
) -> Path:
    t1_dt = pd.to_datetime(t1_ym + "-01")
    t2_dt = pd.to_datetime(t2_ym + "-01")

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.6), sharex=True)
    specs = [
        ("has_focal_ai", "Gen-1 Focal AI Markers (%) — Preprint vs Journal"),
        ("has_focal_delve", "'delve' (%) — Preprint vs Journal"),
    ]
    for ax, (col, title) in zip(axes, specs):
        for grp in ["CS_Core", "Biz_Mkt", "Sociology"]:
            c = GROUP_COLORS[grp]
            for stratum, ls, lbl_suffix in [("preprint", "-", "Preprint"), ("journal", "--", "Journal")]:
                gdf = panel[(panel["group_name"] == grp) & (panel["stratum"] == stratum)].sort_values("date")
                if len(gdf) < 6:
                    continue
                y = (gdf[col] * 100.0).rolling(3, min_periods=1, center=True).mean()
                ax.plot(gdf["date"], y, color=c, linestyle=ls, linewidth=1.9, label=f"{grp} ({lbl_suffix})")
        _add_intervention_lines(ax, t1_dt, t2_dt)
        ax.set_title(title, fontweight="bold")
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    axes[0].legend(fontsize=8, ncol=2, frameon=False)
    fig.suptitle("Publication Lag vs. Adoption Lag: Preprints (Solid) vs. Journals (Dashed)", y=1.03, fontsize=13, fontweight="bold")
    fig.tight_layout()

    out = fig_dir / "fig5_preprint_vs_journal_lag.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Phase 1 comparative figures.")
    parser.add_argument("--config", type=Path, default=Path("config/settings.yaml"))
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    settings = load_yaml(args.config)
    proc_dir = Path(settings["paths"]["processed_dir"])
    fig_dir = Path(settings["paths"].get("figures_dir", "figures"))
    fig_dir.mkdir(parents=True, exist_ok=True)

    t1_ym = str(settings["date_range"]["interventions"]["t1_chatgpt_release"])
    t2_ym = str(settings["date_range"]["interventions"]["t2_evasion_onset"])

    setup_style()
    panel = read_panel(proc_dir)
    es_path = proc_dir / "event_study_results.csv"
    h2_path = proc_dir / "h2_odds_ratios.csv"
    h3_path = proc_dir / "h3_pilot_summary.csv"

    es_df = pd.read_csv(es_path) if es_path.exists() else pd.DataFrame()
    h2_or = pd.read_csv(h2_path) if h2_path.exists() else pd.DataFrame()
    h3_df = pd.read_csv(h3_path) if h3_path.exists() else pd.DataFrame()

    saved: List[Path] = []
    saved.append(plot_fig1_h1_trajectories(panel, fig_dir, t1_ym, t2_ym))
    p2 = plot_fig2_event_study(es_df, fig_dir)
    if p2:
        saved.append(p2)
    saved.append(plot_fig3_h2_template_and_odds(panel, h2_or, fig_dir, t1_ym, t2_ym))
    p4 = plot_fig4_h3_pilot(h3_df, fig_dir)
    if p4:
        saved.append(p4)
    saved.append(plot_fig5_preprint_vs_journal(panel, fig_dir, t1_ym, t2_ym))

    for p in saved:
        logger.info("Saved figure -> %s", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
