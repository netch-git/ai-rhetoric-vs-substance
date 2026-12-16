#!/usr/bin/env python3
"""
02_extract_features.py — Phase 1 Feature Extraction, Excess Ratios & Citation Edge List

Reads monthly raw Parquet caches from `data/raw_parquet/*/*.parquet` and
externalized regex dictionaries from `config/lexicons.yaml`, then produces:
  1. `data/processed/works_features.parquet`:
       Document-level lexical, stylistic, structural, and H3 pilot citation features
       (after local `ref_count > min_referenced_works` editorial-noise filtering).
  2. `data/processed/monthly_panel.parquet` (+ `.csv`):
       Monthly panel aggregated by `(group_name, year_month, stratum)` where
       `stratum` in `{"all", "journal", "preprint"}`, including 2021-2022 baseline
       Excess Ratio (r) and Excess Difference (delta) per Kobak et al. (2025,
       DOI: 10.1126/sciadv.adt3813).
  3. `data/processed/citation_edges.parquet`:
       Anonymized directed citation edge list `(citing_work_id -> cited_work_id)`
       with in-corpus author-overlap (self-citation) and ROR-overlap
       (same-institution) flags ready for Phase 2 network modeling.

Audited Methodological Anchors (see `manuscript/references.bib`):
  - Kobak et al. (2025, DOI: 10.1126/sciadv.adt3813): Excess Vocabulary (r, delta)
  - Geng & Trotta (2024, arXiv:2404.08627; 2025, arXiv:2502.09606): Evasion & is/are copula drop
  - Cokyasar (2026, arXiv:2611.11174): Colon two-part titles & long-word (>=9 chars) ratio
  - Sebo et al. (2026, DOI: 10.5195/jmla.2026.2266): Title word length & colon structure
  - Lin et al. (2025, arXiv:2510.09686): Shannon lexical entropy

Usage:
  python src/02_extract_features.py
  python src/02_extract_features.py --config config/settings.yaml --skip-edges
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Pattern, Set, Tuple

import pandas as pd
import yaml

try:
    import polars as pl
except ImportError:
    pl = None  # type: ignore[assignment]

try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:
    pa = None  # type: ignore[assignment]
    pq = None  # type: ignore[assignment]


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("feature_extractor")


# ------------------------------------------------------------------------------
# Config & Lexicon Loading
# ------------------------------------------------------------------------------


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def compile_lexicons(lexicons: Dict[str, Any]) -> Dict[str, Any]:
    """Precompile all regex dictionaries from `config/lexicons.yaml`."""
    sections = [
        "focal_ai_markers",
        "secondary_ai_markers",
        "copula_control_markers",
        "stat_template_markers",
        "cliche_implication_markers",
    ]
    compiled: Dict[str, Any] = {}
    for sec in sections:
        compiled[sec] = {
            name: re.compile(pattern, re.IGNORECASE)
            for name, pattern in (lexicons.get(sec) or {}).items()
        }

    struct = lexicons.get("structural_patterns") or {}
    compiled["two_part_title"] = re.compile(struct.get("two_part_title", r"[:\u2014\u2013]|\s-\s"))
    compiled["word_token"] = re.compile(struct.get("word_token", r"[A-Za-z]+(?:-[A-Za-z]+)*"))
    compiled["long_word_min_chars"] = int(struct.get("long_word_min_chars", 9))
    return compiled


# ------------------------------------------------------------------------------
# Document-Level Text & Structural Feature Computation
# ------------------------------------------------------------------------------


def compute_shannon_entropy(tokens_lower: List[str]) -> float:
    """Compute Shannon lexical entropy H = -sum(p_i * log2(p_i)) over lowercased tokens."""
    n = len(tokens_lower)
    if n == 0:
        return 0.0
    counts = Counter(tokens_lower)
    entropy = 0.0
    for c in counts.values():
        p = c / n
        entropy -= p * math.log2(p)
    return entropy


def count_lexicon_hits(text: str, patterns: Dict[str, Pattern[str]]) -> Tuple[int, int, Dict[str, bool]]:
    """Return `(total_matches, unique_markers_matched, per_marker_bool_flags)`."""
    total_hits = 0
    unique_hits = 0
    flags: Dict[str, bool] = {}
    for name, pat in patterns.items():
        n = len(pat.findall(text))
        hit = n > 0
        flags[name] = hit
        if hit:
            total_hits += n
            unique_hits += 1
    return total_hits, unique_hits, flags


def extract_text_features(title: str, abstract_text: str, compiled: Dict[str, Any]) -> Dict[str, Any]:
    """Compute all lexical, template, copula, and structural features for one work."""
    title_str = title or ""
    abs_str = abstract_text or ""

    # Title features (Cokyasar 2026; Sebo et al. 2026)
    has_colon_title = bool(compiled["two_part_title"].search(title_str))
    title_tokens = compiled["word_token"].findall(title_str)
    title_word_count = len(title_tokens)

    # Abstract tokenization & structural features
    word_tokens = compiled["word_token"].findall(abs_str)
    abs_word_count = len(word_tokens)
    if abs_word_count > 0:
        min_long = compiled["long_word_min_chars"]
        total_chars = sum(len(w) for w in word_tokens)
        avg_word_length = total_chars / abs_word_count
        long_word_ratio = sum(1 for w in word_tokens if len(w) >= min_long) / abs_word_count
        shannon_entropy = compute_shannon_entropy([w.lower() for w in word_tokens])
    else:
        avg_word_length = 0.0
        long_word_ratio = 0.0
        shannon_entropy = 0.0

    # Lexical & template markers
    focal_hits, focal_uniq, focal_flags = count_lexicon_hits(abs_str, compiled["focal_ai_markers"])
    sec_hits, sec_uniq, _ = count_lexicon_hits(abs_str, compiled["secondary_ai_markers"])
    copula_hits, _, _ = count_lexicon_hits(abs_str, compiled["copula_control_markers"])
    stat_hits, stat_uniq, _ = count_lexicon_hits(abs_str, compiled["stat_template_markers"])
    cliche_hits, cliche_uniq, _ = count_lexicon_hits(abs_str, compiled["cliche_implication_markers"])

    copula_per_100w = (copula_hits / abs_word_count * 100.0) if abs_word_count > 0 else 0.0

    has_focal = focal_uniq > 0
    has_secondary = sec_uniq > 0
    has_stat = stat_uniq > 0
    has_cliche = cliche_uniq > 0

    # Composite H2/H3 indicators
    has_any_ai = has_focal or has_secondary
    has_stat_and_cliche = has_stat and has_cliche
    ai_style_template_score = (
        int(has_focal)
        + int(has_secondary)
        + int(has_colon_title)
        + int(has_stat)
        + int(has_cliche)
    )

    feats: Dict[str, Any] = {
        "has_colon_title": has_colon_title,
        "title_word_count": title_word_count,
        "abstract_word_count": abs_word_count,
        "avg_word_length": round(avg_word_length, 4),
        "long_word_ratio": round(long_word_ratio, 4),
        "shannon_lexical_entropy": round(shannon_entropy, 4),
        "focal_ai_hit_count": focal_hits,
        "focal_ai_unique_markers": focal_uniq,
        "has_focal_ai": has_focal,
        "secondary_ai_hit_count": sec_hits,
        "secondary_ai_unique_markers": sec_uniq,
        "has_secondary_ai": has_secondary,
        "copula_is_are_count": copula_hits,
        "copula_is_are_per_100w": round(copula_per_100w, 4),
        "stat_template_hit_count": stat_hits,
        "stat_template_unique_markers": stat_uniq,
        "has_stat_template": has_stat,
        "cliche_implication_hit_count": cliche_hits,
        "cliche_implication_unique_markers": cliche_uniq,
        "has_cliche_implication": has_cliche,
        "has_any_ai_marker": has_any_ai,
        "has_stat_and_cliche": has_stat_and_cliche,
        "ai_style_template_score": ai_style_template_score,
    }

    # Include per-term binary flags for Gen-1 focal AI markers (enables H1 delve vs meticulous plots)
    for term, hit in focal_flags.items():
        feats[f"has_focal_{term}"] = hit

    return feats


# ------------------------------------------------------------------------------
# H3 Pilot Citation Proxy & Phase 2 Edge List
# ------------------------------------------------------------------------------


def _parse_json_str_list(raw: Any) -> List[str]:
    if not raw:
        return []
    if isinstance(raw, list):
        return [str(x) for x in raw if x]
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(x) for x in parsed if x]
        except json.JSONDecodeError:
            return []
    return []


def build_corpus_author_inst_index(
    records: Iterable[Dict[str, Any]],
) -> Dict[str, Tuple[Set[str], Set[str]]]:
    """
    Build `work_id -> (author_id_set, institution_ror_set)` across all fetched works
    so in-corpus self-citations and same-institution citations can be resolved.
    """
    index: Dict[str, Tuple[Set[str], Set[str]]] = {}
    for row in records:
        wid = str(row.get("work_id") or "")
        if not wid:
            continue
        authors = set(_parse_json_str_list(row.get("author_ids_json")))
        rors = set(_parse_json_str_list(row.get("institution_rors_json")))
        if wid in index:
            index[wid][0].update(authors)
            index[wid][1].update(rors)
        else:
            index[wid] = (authors, rors)
    return index


def compute_citation_proxies_and_edges(
    work_id: str,
    group_name: str,
    year_month: str,
    author_ids: Set[str],
    institution_rors: Set[str],
    referenced_works: List[str],
    corpus_index: Dict[str, Tuple[Set[str], Set[str]]],
    collect_edges: bool = True,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Compute H3 pilot in-corpus self-citation and same-institution citation proxies,
    and optionally emit directed edges for Phase 2 network analysis.
    """
    in_corpus = 0
    self_cites = 0
    same_inst_cites = 0
    edges: List[Dict[str, Any]] = []

    for target_id in referenced_works:
        target_meta = corpus_index.get(target_id)
        is_in_corpus = target_meta is not None
        is_self = False
        is_same_inst = False

        if is_in_corpus:
            in_corpus += 1
            t_authors, t_rors = target_meta
            if author_ids and t_authors and not author_ids.isdisjoint(t_authors):
                is_self = True
                self_cites += 1
            if institution_rors and t_rors and not institution_rors.isdisjoint(t_rors):
                is_same_inst = True
                same_inst_cites += 1

        if collect_edges:
            edges.append(
                {
                    "citing_work_id": work_id,
                    "cited_work_id": target_id,
                    "citing_group": group_name,
                    "citing_year_month": year_month,
                    "is_in_corpus_target": is_in_corpus,
                    "is_author_self_cite": is_self,
                    "is_same_institution_cite": is_same_inst,
                }
            )

    summary = {
        "in_corpus_ref_count": in_corpus,
        "in_corpus_self_cite_count": self_cites,
        "in_corpus_same_inst_cite_count": same_inst_cites,
        "in_corpus_self_cite_rate": (self_cites / in_corpus) if in_corpus > 0 else None,
        "in_corpus_same_inst_cite_rate": (same_inst_cites / in_corpus) if in_corpus > 0 else None,
    }
    return summary, edges


# ------------------------------------------------------------------------------
# Monthly Panel & Excess Ratio Aggregation (Kobak et al. 2025)
# ------------------------------------------------------------------------------


def build_monthly_panel(
    features_df: pd.DataFrame,
    baseline_start_ym: str,
    baseline_end_ym: str,
) -> pd.DataFrame:
    """
    Aggregate document-level features into monthly panels for strata
    `{"all", "journal", "preprint"}` and compute 2021-2022 baseline
    Excess Ratio (r) and Excess Difference (delta).
    """
    if features_df.empty:
        return pd.DataFrame()

    # Columns to average per (group_name, year_month, stratum)
    rate_cols = [
        "has_focal_ai",
        "has_secondary_ai",
        "has_any_ai_marker",
        "has_stat_template",
        "has_cliche_implication",
        "has_stat_and_cliche",
        "has_colon_title",
        "copula_is_are_per_100w",
        "long_word_ratio",
        "shannon_lexical_entropy",
        "avg_word_length",
        "abstract_word_count",
        "title_word_count",
        "ref_count",
        "cited_by_count",
        "ai_style_template_score",
        "in_corpus_self_cite_rate",
        "in_corpus_same_inst_cite_rate",
    ]
    # Add individual Gen-1 focal marker flags if present
    focal_flag_cols = sorted(c for c in features_df.columns if c.startswith("has_focal_") and c != "has_focal_ai")
    metric_cols = [c for c in rate_cols + focal_flag_cols if c in features_df.columns]

    def _agg_stratum(sub: pd.DataFrame, stratum_label: str) -> pd.DataFrame:
        if sub.empty:
            return pd.DataFrame()
        grouped = sub.groupby(["group_name", "year_month"], as_index=False)
        agg_df = grouped[metric_cols].mean(numeric_only=True)
        counts = grouped["work_id"].count().rename(columns={"work_id": "n_works"})
        out = counts.merge(agg_df, on=["group_name", "year_month"], how="left")
        out["stratum"] = stratum_label
        return out

    strata_frames = [
        _agg_stratum(features_df, "all"),
        _agg_stratum(features_df[~features_df["is_preprint"]], "journal"),
        _agg_stratum(features_df[features_df["is_preprint"]], "preprint"),
    ]
    panel = pd.concat([f for f in strata_frames if not f.empty], ignore_index=True)

    # Compute 2021-2022 baseline per (group_name, stratum)
    excess_target_cols = [
        c
        for c in [
            "has_focal_ai",
            "has_secondary_ai",
            "has_any_ai_marker",
            "has_stat_template",
            "has_cliche_implication",
            "has_stat_and_cliche",
            "has_colon_title",
            "copula_is_are_per_100w",
            "long_word_ratio",
            "shannon_lexical_entropy",
        ]
        + focal_flag_cols
        if c in panel.columns
    ]

    baseline_mask = (panel["year_month"] >= baseline_start_ym) & (panel["year_month"] <= baseline_end_ym)
    baseline_df = (
        panel.loc[baseline_mask]
        .groupby(["group_name", "stratum"], as_index=False)[excess_target_cols]
        .mean(numeric_only=True)
    )
    baseline_df = baseline_df.rename(columns={c: f"{c}__baseline" for c in excess_target_cols})
    panel = panel.merge(baseline_df, on=["group_name", "stratum"], how="left")

    for c in excess_target_cols:
        base = panel[f"{c}__baseline"]
        panel[f"{c}_excess_diff"] = panel[c] - base
        panel[f"{c}_excess_ratio"] = panel[c] / base.where(base > 0)
        panel.drop(columns=[f"{c}__baseline"], inplace=True)

    panel = panel.sort_values(["stratum", "group_name", "year_month"]).reset_index(drop=True)
    return panel


# ------------------------------------------------------------------------------
# Parquet I/O Helpers (Polars preferred, PyArrow fallback)
# ------------------------------------------------------------------------------


def read_raw_parquets(raw_dir: Path, groups: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    files = sorted(raw_dir.rglob("*.parquet"))
    if groups:
        allowed = set(groups)
        files = [f for f in files if f.parent.name in allowed]
    if not files:
        raise FileNotFoundError(f"No Parquet files found under {raw_dir}")

    logger.info("Loading %d raw Parquet files from %s...", len(files), raw_dir)
    if pl is not None:
        df = pl.concat([pl.read_parquet(f) for f in files], how="vertical_relaxed")
        return df.to_dicts()
    if pq is not None:
        tables = [pq.read_table(f) for f in files]
        return pa.concat_tables(tables).to_pylist()
    raise RuntimeError("Neither `polars` nor `pyarrow` is installed. Run `pip install -r requirements.txt`.")


def write_parquet_df(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(".parquet.tmp")
    if pl is not None:
        pl.from_pandas(df).write_parquet(tmp_path)
        tmp_path.replace(output_path)
    elif pa is not None and pq is not None:
        pq.write_table(pa.Table.from_pandas(df, preserve_index=False), tmp_path)
        tmp_path.replace(output_path)
    else:
        raise RuntimeError("Neither `polars` nor `pyarrow` is installed. Run `pip install -r requirements.txt`.")


def write_parquet_records(records: List[Dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(".parquet.tmp")
    if pl is not None:
        pl.DataFrame(records).write_parquet(tmp_path)
        tmp_path.replace(output_path)
    elif pa is not None and pq is not None:
        pq.write_table(pa.Table.from_pylist(records), tmp_path)
        tmp_path.replace(output_path)
    else:
        raise RuntimeError("Neither `polars` nor `pyarrow` is installed. Run `pip install -r requirements.txt`.")


# ------------------------------------------------------------------------------
# Pipeline Execution & CLI
# ------------------------------------------------------------------------------


def run_feature_extraction(
    raw_records: List[Dict[str, Any]],
    compiled_lexicons: Dict[str, Any],
    min_referenced_works: int,
    baseline_start_ym: str,
    baseline_end_ym: str,
    collect_edges: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[Dict[str, Any]]]:
    """End-to-end in-memory feature extraction for testability and batch CLI use."""
    logger.info("Building in-corpus author/institution lookup index across %d raw works...", len(raw_records))
    corpus_index = build_corpus_author_inst_index(raw_records)

    seen_keys: Set[Tuple[str, str]] = set()
    feature_rows: List[Dict[str, Any]] = []
    all_edges: List[Dict[str, Any]] = []

    skipped_ref = 0
    skipped_abs = 0
    skipped_dup = 0

    for row in raw_records:
        work_id = str(row.get("work_id") or "")
        group_name = str(row.get("group_name") or "")
        key = (group_name, work_id)
        if key in seen_keys:
            skipped_dup += 1
            continue
        seen_keys.add(key)

        ref_count = int(row.get("ref_count") or 0)
        if ref_count <= min_referenced_works:
            skipped_ref += 1
            continue

        abstract_text = str(row.get("abstract_text") or "").strip()
        if not abstract_text:
            skipped_abs += 1
            continue

        title = str(row.get("title") or "")
        year_month = str(row.get("year_month") or "")

        text_feats = extract_text_features(title, abstract_text, compiled_lexicons)

        author_ids = set(_parse_json_str_list(row.get("author_ids_json")))
        inst_rors = set(_parse_json_str_list(row.get("institution_rors_json")))
        ref_works = _parse_json_str_list(row.get("referenced_works_json"))

        cite_feats, edges = compute_citation_proxies_and_edges(
            work_id=work_id,
            group_name=group_name,
            year_month=year_month,
            author_ids=author_ids,
            institution_rors=inst_rors,
            referenced_works=ref_works,
            corpus_index=corpus_index,
            collect_edges=collect_edges,
        )
        if collect_edges and edges:
            all_edges.extend(edges)

        feature_rows.append(
            {
                "work_id": work_id,
                "doi": str(row.get("doi") or ""),
                "publication_date": str(row.get("publication_date") or ""),
                "year_month": year_month,
                "group_name": group_name,
                "type": str(row.get("type") or ""),
                "is_preprint": bool(row.get("is_preprint")),
                "primary_subfield_id": str(row.get("primary_subfield_id") or ""),
                "source_id": str(row.get("source_id") or ""),
                "source_type": str(row.get("source_type") or ""),
                "cited_by_count": int(row.get("cited_by_count") or 0),
                "ref_count": ref_count,
                "author_count": int(row.get("author_count") or 0),
                **text_feats,
                **cite_feats,
            }
        )

    logger.info(
        "Retained %d works (excluded: ref_count<=%d: %d, empty_abstract: %d, duplicates: %d).",
        len(feature_rows),
        min_referenced_works,
        skipped_ref,
        skipped_abs,
        skipped_dup,
    )

    features_df = pd.DataFrame(feature_rows)
    monthly_panel_df = build_monthly_panel(features_df, baseline_start_ym, baseline_end_ym)
    return features_df, monthly_panel_df, all_edges


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract Phase 1 lexical/template/structural features, Excess Ratios, and Phase 2 citation edges."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/settings.yaml"),
        help="Path to settings.yaml (default: config/settings.yaml)",
    )
    parser.add_argument(
        "--groups",
        nargs="+",
        default=None,
        help="Optional subset of groups to process",
    )
    parser.add_argument(
        "--skip-edges",
        action="store_true",
        help="Skip exporting data/processed/citation_edges.parquet",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    settings = load_yaml(args.config)
    lexicons = load_yaml(Path(settings["paths"]["lexicons_file"]))
    compiled = compile_lexicons(lexicons)

    raw_dir = Path(settings["paths"]["raw_parquet_dir"])
    out_dir = Path(settings["paths"]["processed_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    min_refs = int(settings["preprocessing"].get("min_referenced_works", 5))
    baseline_start_ym = str(settings["date_range"]["baseline_start"])[:7]
    baseline_end_ym = str(settings["date_range"]["baseline_end"])[:7]

    raw_records = read_raw_parquets(raw_dir, groups=args.groups)
    features_df, monthly_panel_df, edges = run_feature_extraction(
        raw_records=raw_records,
        compiled_lexicons=compiled,
        min_referenced_works=min_refs,
        baseline_start_ym=baseline_start_ym,
        baseline_end_ym=baseline_end_ym,
        collect_edges=not args.skip_edges,
    )

    works_out = out_dir / "works_features.parquet"
    panel_pq_out = out_dir / "monthly_panel.parquet"
    panel_csv_out = out_dir / "monthly_panel.csv"

    write_parquet_df(features_df, works_out)
    write_parquet_df(monthly_panel_df, panel_pq_out)
    monthly_panel_df.to_csv(panel_csv_out, index=False)
    logger.info("Saved %d work feature rows -> %s", len(features_df), works_out)
    logger.info("Saved %d monthly panel rows -> %s (+ .csv)", len(monthly_panel_df), panel_pq_out)

    if not args.skip_edges:
        edges_out = out_dir / "citation_edges.parquet"
        write_parquet_records(edges, edges_out)
        logger.info("Saved %d directed citation edges -> %s", len(edges), edges_out)

    return 0


if __name__ == "__main__":
    sys.exit(main())
