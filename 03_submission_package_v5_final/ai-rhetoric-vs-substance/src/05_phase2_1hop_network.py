#!/usr/bin/env python3
"""
05_phase2_1hop_network.py — Complete Standalone Phase 2 Replication Pipeline

Fully reproducible CLI covering all five Phase 2 stages (no Colab dependency):
  --step select   : Select 1:1 matched cohort (500 High-Rhetoric vs 500 Control,
                    2023-2024, 1 <= cited_by_count <= 200, seed=42).
  --step fetch    : Retrieve 100% of 1-hop citing works (`filter=cites:`) and
                    2015-2026 focal author career histories (`filter=authorships.author.id:`)
                    using OpenAlex 2026 API (`OPENALEX_API_KEY`, strictly no `search=`).
  --step classify : Build anonymous career co-author/mentor/ROR graphs, classify
                    all 1-hop incoming citations into 5 mutually exclusive tiers,
                    and compute 128-dim TF-IDF SVD abstract cosine similarity.
  --step models   : Compute Table 4 matched comparisons (Mann-Whitney U) and
                    Table 5 regressions (OLS log(1+y) & PPML count models on full
                    and review-excluded samples with HC3 and pair-clustered SEs).
  --step plot     : Generate Figure 6 (`figures/fig6_phase2_citation_vehicle.png`, 300 DPI).
  --step all      : Run all five stages sequentially.

Usage:
  python3 src/05_phase2_1hop_network.py --step plot
  python3 src/05_phase2_1hop_network.py --step all
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import random
import re
import sys
import time
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

try:
    import polars as pl
except ImportError:
    pl = None  # type: ignore[assignment]

try:
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize
except ImportError:
    TruncatedSVD = None  # type: ignore[assignment]
    TfidfVectorizer = None  # type: ignore[assignment]
    normalize = None  # type: ignore[assignment]


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("phase2_network")

REVIEW_PATTERN = re.compile(
    r"\b(?:systematic\s+review|literature\s+review|scoping\s+review|review\s+of|"
    r"a\s+review|survey|meta[\-\s]analysis|bibliometric|overview|state\s+of\s+the\s+art)\b",
    re.IGNORECASE,
)


# ------------------------------------------------------------------------------
# I/O Helpers
# ------------------------------------------------------------------------------


def _read_parquet(path: Path) -> pd.DataFrame:
    if pl is not None:
        return pl.read_parquet(path).to_pandas()
    return pd.read_parquet(path)


def _write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if pl is not None:
        pl.from_pandas(df).write_parquet(path)
    else:
        df.to_parquet(path, index=False)


def _reconstruct_abstract(inv: Optional[Dict[str, List[int]]]) -> str:
    if not inv or not isinstance(inv, dict):
        return ""
    toks = [(int(p), str(w)) for w, ps in inv.items() if ps for p in ps]
    toks.sort(key=lambda x: x[0])
    return " ".join(w for _, w in toks)


def _compact_authorships(raw_auths: Any) -> Tuple[str, str, str]:
    aids, rors, compact = [], set(), []
    for au in raw_auths or []:
        author_obj = au.get("author") or {}
        aid = author_obj.get("id") or au.get("author_id")
        if aid:
            aids.append(aid)
        au_rors = []
        for inst in au.get("institutions") or []:
            r = inst.get("ror")
            if r:
                rors.add(r)
                au_rors.append(r)
        compact.append(
            {"author_id": aid, "author_position": au.get("author_position"), "ror_ids": au_rors}
        )
    return json.dumps(aids), json.dumps(sorted(rors)), json.dumps(compact)


# ------------------------------------------------------------------------------
# Step 1: Select 1:1 Matched Cohort
# ------------------------------------------------------------------------------


def select_matched_cohort(
    works_features_df: pd.DataFrame,
    raw_meta_df: pd.DataFrame,
    target_pairs_per_group: Optional[Dict[str, int]] = None,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Construct the 7-indicator standardized composite index (`slop_index`) within
    each discipline and match High-Rhetoric (>=85th pct, coded `high_slop`) 1:1
    with Control (<=30th pct) inside identical (group, quarter, subfield, preprint) cells.
    """
    if target_pairs_per_group is None:
        target_pairs_per_group = {"CS_Core": 170, "Biz_Mkt": 170, "Sociology": 160}

    cand = works_features_df[
        (works_features_df["year_month"] >= "2023-01")
        & (works_features_df["year_month"] <= "2024-12")
        & (works_features_df["cited_by_count"] >= 1)
        & (works_features_df["cited_by_count"] <= 200)
        & (works_features_df["abstract_word_count"] >= 50)
    ].merge(raw_meta_df, on="work_id", how="left")

    dt_s = pd.to_datetime(cand["year_month"] + "-01", errors="coerce")
    cand["year_quarter"] = dt_s.dt.year.astype("Int64").astype(str) + "Q" + dt_s.dt.quarter.astype("Int64").astype(str)
    cand = cand[cand["year_quarter"].str.contains(r"^\d{4}Q[1-4]$", na=False)].copy()
    cand["ref_per_abs_word"] = cand["ref_count"] / cand["abstract_word_count"].clip(lower=50)

    def _z(s: pd.Series) -> pd.Series:
        sd = s.std(ddof=0)
        return (s - s.mean()) / sd if sd > 0 else pd.Series(0.0, index=s.index)

    parts = []
    for _, gdf in cand.groupby("group_name"):
        g = gdf.copy()
        g["rhetoric_z"] = (
            _z(g["has_focal_ai"].astype(float))
            + _z(g["has_colon_title"].astype(float))
            + _z(g["has_cliche_implication"].astype(float))
            + _z(g["long_word_ratio"])
            - _z(g["copula_is_are_per_100w"])
        ) / 5.0
        g["low_substance_z"] = (-_z(g["shannon_lexical_entropy"]) + _z(g["ref_per_abs_word"])) / 2.0
        g["slop_index"] = g["rhetoric_z"] + g["low_substance_z"]
        q85 = g["slop_index"].quantile(0.85)
        q30 = g["slop_index"].quantile(0.30)
        g["cohort_cand"] = np.where(
            g["slop_index"] >= q85, "high_slop", np.where(g["slop_index"] <= q30, "control", "mid")
        )
        parts.append(g)

    cand = pd.concat(parts, ignore_index=True)
    rng = np.random.default_rng(seed)

    matched_rows: List[Dict[str, Any]] = []
    pair_id = 0
    for _, sub in cand[cand["cohort_cand"] != "mid"].groupby(
        ["group_name", "year_quarter", "primary_subfield_id", "is_preprint"]
    ):
        hi = sub[sub["cohort_cand"] == "high_slop"].sample(frac=1.0, random_state=seed)
        lo = sub[sub["cohort_cand"] == "control"].sample(frac=1.0, random_state=seed)
        for i in range(min(len(hi), len(lo))):
            pair_id += 1
            r_hi = hi.iloc[i].to_dict()
            r_lo = lo.iloc[i].to_dict()
            r_hi["pair_id"] = pair_id
            r_lo["pair_id"] = pair_id
            matched_rows.extend([r_hi, r_lo])

    matched_df = pd.DataFrame(matched_rows)
    if matched_df.empty:
        return matched_df

    selected_pids: List[int] = []
    for grp, n_target in target_pairs_per_group.items():
        pids = matched_df.loc[matched_df["group_name"] == grp, "pair_id"].unique()
        take = min(len(pids), n_target)
        if take > 0:
            selected_pids.extend(rng.choice(pids, size=take, replace=False).tolist())

    cohort_df = matched_df[matched_df["pair_id"].isin(selected_pids)].reset_index(drop=True)
    cohort_df["is_high_slop"] = (cohort_df["cohort_cand"] == "high_slop").astype(int)
    return cohort_df


# ------------------------------------------------------------------------------
# Step 2: Fetch Complete 1-Hop Citing Works & 2015-2026 Career Histories
# ------------------------------------------------------------------------------


def fetch_1hop_and_careers(
    cohort_df: pd.DataFrame,
    phase2_dir: Path,
    batch_size: int = 15,
    max_session_usd: float = 0.50,
) -> None:
    """Fetch 1-hop incoming citations and focal author histories via OpenAlex 2026 API."""
    api_key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Environment variable OPENALEX_API_KEY is required for `--step fetch`.")

    focal_work_ids = [str(w).split("/")[-1] for w in cohort_df["work_id"].tolist()]
    focal_author_ids_set = set()
    for raw_au in cohort_df["authorships_json"].tolist():
        for au in json.loads(raw_au or "[]"):
            aid = au.get("author_id")
            if aid and au.get("author_position") in ("first", "last"):
                focal_author_ids_set.add(str(aid).split("/")[-1])
    focal_author_ids = sorted(focal_author_ids_set)

    base_url = "https://api.openalex.org/works"
    cost_per_call = 0.0001
    state = {"calls": 0, "last_ts": 0.0}

    def oa_get(client: httpx.Client, params: Dict[str, Any]) -> Dict[str, Any]:
        if "search" in params or ".search:" in str(params.get("filter", "")).lower():
            raise ValueError("OpenAlex `search=` is prohibited ($1.00/1000 calls).")
        if (state["calls"] + 1) * cost_per_call > max_session_usd:
            raise RuntimeError(f"Safety budget ${max_session_usd:.2f} reached; re-run to resume.")
        req = dict(params)
        req["api_key"] = api_key
        req["per-page"] = 200
        for attempt in range(6):
            wait = 0.12 - (time.monotonic() - state["last_ts"])
            if wait > 0:
                time.sleep(wait)
            state["last_ts"] = time.monotonic()
            resp = client.get(base_url, params=req)
            state["calls"] += 1
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504):
                ra = resp.headers.get("retry-after")
                sleep_s = (
                    min(float(ra), 60.0)
                    if (ra and ra.isdigit())
                    else min(1.5 * (2**attempt) + random.uniform(0, 0.5), 60.0)
                )
                time.sleep(sleep_s)
                continue
            resp.raise_for_status()
        raise RuntimeError("Exhausted OpenAlex retries.")

    citing_dir = phase2_dir / "citing_batches"
    author_dir = phase2_dir / "author_history_batches"
    citing_dir.mkdir(parents=True, exist_ok=True)
    author_dir.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=30.0) as client:
        c_batches = [focal_work_ids[i : i + batch_size] for i in range(0, len(focal_work_ids), batch_size)]
        for bi, b_ids in enumerate(c_batches):
            out_p = citing_dir / f"batch_{bi:03d}.parquet"
            if out_p.exists():
                continue
            flt = f"cites:{'|'.join(b_ids)}"
            sel = "id,publication_date,type,primary_topic,authorships,referenced_works,cited_by_count,abstract_inverted_index"
            cursor: Optional[str] = "*"
            rows = []
            while cursor:
                data = oa_get(client, {"filter": flt, "select": sel, "cursor": cursor})
                res = data.get("results") or []
                for w in res:
                    a_j, r_j, au_j = _compact_authorships(w.get("authorships"))
                    pt = w.get("primary_topic") or {}
                    rows.append(
                        {
                            "citing_work_id": str(w.get("id") or ""),
                            "publication_date": str(w.get("publication_date") or ""),
                            "year_month": str(w.get("publication_date") or "")[:7],
                            "type": str(w.get("type") or ""),
                            "primary_topic_id": str(pt.get("id") or ""),
                            "cited_by_count": int(w.get("cited_by_count") or 0),
                            "abstract_text": _reconstruct_abstract(w.get("abstract_inverted_index")),
                            "author_ids_json": a_j,
                            "institution_rors_json": r_j,
                            "authorships_json": au_j,
                            "referenced_works_json": json.dumps([str(x) for x in (w.get("referenced_works") or []) if x]),
                        }
                    )
                nxt = (data.get("meta") or {}).get("next_cursor")
                if not res or not nxt:
                    break
                cursor = str(nxt)
            _write_parquet(pd.DataFrame(rows) if rows else pd.DataFrame(columns=["citing_work_id"]), out_p)

        a_batches = [focal_author_ids[i : i + batch_size] for i in range(0, len(focal_author_ids), batch_size)]
        for bi, b_aids in enumerate(a_batches):
            out_p = author_dir / f"batch_{bi:03d}.parquet"
            if out_p.exists():
                continue
            flt = f"authorships.author.id:{'|'.join(b_aids)},from_publication_date:2015-01-01,to_publication_date:2026-12-31"
            sel = "id,publication_date,authorships"
            cursor = "*"
            rows = []
            pages = 0
            while cursor and pages < 15:
                data = oa_get(client, {"filter": flt, "select": sel, "cursor": cursor})
                res = data.get("results") or []
                pages += 1
                for w in res:
                    a_j, r_j, au_j = _compact_authorships(w.get("authorships"))
                    rows.append(
                        {
                            "work_id": str(w.get("id") or ""),
                            "publication_date": str(w.get("publication_date") or ""),
                            "author_ids_json": a_j,
                            "institution_rors_json": r_j,
                            "authorships_json": au_j,
                        }
                    )
                nxt = (data.get("meta") or {}).get("next_cursor")
                if not res or not nxt:
                    break
                cursor = str(nxt)
            _write_parquet(pd.DataFrame(rows) if rows else pd.DataFrame(columns=["work_id"]), out_p)

        # Part 3: Fetch open_access status & exact title for the 1,000 focal works
        oa_cache = phase2_dir / "focal_1000_oa_meta_v2.parquet"
        if not oa_cache.exists():
            oa_batches = [focal_work_ids[i : i + 50] for i in range(0, len(focal_work_ids), 50)]
            oa_rows = []
            for b_ids in oa_batches:
                data = oa_get(
                    client,
                    {
                        "filter": f"openalex_id:{'|'.join(b_ids)}",
                        "select": "id,title,open_access,primary_location",
                    },
                )
                for w in data.get("results") or []:
                    oa = w.get("open_access") or {}
                    loc = w.get("primary_location") or {}
                    src = loc.get("source") or {}
                    oa_rows.append(
                        {
                            "work_id": str(w.get("id") or ""),
                            "api_title": str(w.get("title") or ""),
                            "is_oa": int(bool(oa.get("is_oa"))),
                            "oa_status": str(oa.get("oa_status") or "closed"),
                            "source_id": str(src.get("id") or "unknown"),
                        }
                    )
            _write_parquet(pd.DataFrame(oa_rows), oa_cache)

    logger.info("Phase 2 fetch complete (calls=%d, est=$%.4f).", state["calls"], state["calls"] * cost_per_call)


# ------------------------------------------------------------------------------
# Step 3: 5-Tier Social Classification & TF-IDF SVD Semantic Similarity
# ------------------------------------------------------------------------------


def classify_5tier_and_similarity(
    cohort_df: pd.DataFrame,
    citing_df: pd.DataFrame,
    hist_df: pd.DataFrame,
    svd_components: int = 128,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Classify 1-hop incoming edges into 5 mutually exclusive social tiers,
    compute career repeat-coauthor closure, and compute TF-IDF SVD cosine similarity.
    """
    coauthors: Dict[str, set] = defaultdict(set)
    coauthor_weights: Counter = Counter()
    author_all_rors: Dict[str, set] = defaultdict(set)
    author_work_count: Counter = Counter()
    first_last_counts: Counter = Counter()

    for _, row in hist_df.iterrows():
        aids = json.loads(row.get("author_ids_json") or "[]")
        authorships = json.loads(row.get("authorships_json") or "[]")
        uniq_aids = sorted(set(aids))
        for a in uniq_aids:
            author_work_count[a] += 1
        if 1 < len(uniq_aids) <= 40:
            for a, b in combinations(uniq_aids, 2):
                coauthors[a].add(b)
                coauthors[b].add(a)
                coauthor_weights[(a, b)] += 1
        fa, la = None, None
        for au in authorships:
            aid = au.get("author_id")
            if not aid:
                continue
            for r in au.get("ror_ids") or []:
                author_all_rors[aid].add(r)
            if au.get("author_position") == "first":
                fa = aid
            elif au.get("author_position") == "last":
                la = aid
        if fa and la and fa != la:
            first_last_counts[tuple(sorted((fa, la)))] += 1

    mentor_pairs = {p for p, c in first_last_counts.items() if c >= 2}
    author_repeat_ratio = {
        a: (sum(1 for b in nbrs if coauthor_weights[tuple(sorted((a, b)))] >= 2) / len(nbrs)) if nbrs else 0.0
        for a, nbrs in coauthors.items()
    }

    focal_set = set(cohort_df["work_id"].tolist())
    focal_meta: Dict[str, Dict[str, Any]] = {}
    for _, row in cohort_df.iterrows():
        wid = row["work_id"]
        aids = set(json.loads(row.get("author_ids_json") or "[]"))
        rors = set(json.loads(row.get("institution_rors_json") or "[]"))
        for a in aids:
            rors.update(author_all_rors.get(a, set()))
        focal_meta[wid] = {
            "authors": aids,
            "rors": rors,
            "year_month": str(row.get("year_month") or ""),
            "topic_id": str(row.get("primary_topic_id") or ""),
            "abstract": str(row.get("abstract_text") or ""),
            "closure": float(np.mean([author_repeat_ratio.get(a, 0.0) for a in aids])) if aids else 0.0,
            "career_pubs": float(np.mean([author_work_count.get(a, 1) for a in aids])) if aids else 1.0,
        }

    def _ym_m(ym: str) -> int:
        return (int(ym[:4]) * 12 + int(ym[5:7])) if (ym and len(ym) >= 7 and ym[:4].isdigit()) else -1

    edges: List[Dict[str, Any]] = []
    citing_abs_map: Dict[str, str] = {}
    for _, row in citing_df.iterrows():
        u = row["citing_work_id"]
        refs = set(json.loads(row.get("referenced_works_json") or "[]"))
        hits = refs & focal_set
        if not hits:
            continue
        citing_abs_map[u] = str(row.get("abstract_text") or "")
        au_u = set(json.loads(row.get("author_ids_json") or "[]"))
        ror_u = set(json.loads(row.get("institution_rors_json") or "[]"))
        for a in au_u:
            ror_u.update(author_all_rors.get(a, set()))
        m_u = _ym_m(str(row.get("year_month") or ""))

        for v in hits:
            fm = focal_meta[v]
            au_v, ror_v = fm["authors"], fm["rors"]
            if au_u and au_v and not au_u.isdisjoint(au_v):
                tier = "1_self_cite"
            elif any(tuple(sorted((a, b))) in mentor_pairs for a in au_u for b in au_v):
                tier = "2_mentor_mentee"
            elif any(not coauthors.get(a, set()).isdisjoint(au_v) for a in au_u):
                tier = "3_coauthor_clique"
            elif ror_u and ror_v and not ror_u.isdisjoint(ror_v):
                tier = "4_same_inst_alumni"
            else:
                tier = "5_external_non_clique"
            m_v = _ym_m(fm["year_month"])
            edges.append(
                {
                    "citing_work_id": u,
                    "cited_work_id": v,
                    "social_tier": tier,
                    "is_clique": int(tier != "5_external_non_clique"),
                    "lag_months": (m_u - m_v) if (m_u > 0 and m_v > 0) else np.nan,
                    "same_topic": int(bool(row.get("primary_topic_id")) and row.get("primary_topic_id") == fm["topic_id"]),
                }
            )

    edges_df = pd.DataFrame(edges)
    if not edges_df.empty and TfidfVectorizer is not None and TruncatedSVD is not None:
        all_ids = list(focal_set | set(citing_abs_map.keys()))
        id_to_i = {w: i for i, w in enumerate(all_ids)}
        texts = [focal_meta[w]["abstract"] if w in focal_meta else citing_abs_map.get(w, "") for w in all_ids]
        tfidf = TfidfVectorizer(max_features=25000, stop_words="english", min_df=1, sublinear_tf=True).fit_transform(texts)
        n_comp = max(1, min(svd_components, tfidf.shape[0] - 1, tfidf.shape[1] - 1))
        X = normalize(TruncatedSVD(n_components=n_comp, random_state=42).fit_transform(tfidf), norm="l2")
        edges_df["cos_sim"] = [
            float(np.dot(X[id_to_i[u]], X[id_to_i[v]]))
            for u, v in zip(edges_df["citing_work_id"], edges_df["cited_work_id"])
        ]
    elif not edges_df.empty:
        edges_df["cos_sim"] = 0.0

    author_meta_df = pd.DataFrame(
        [
            {"work_id": w, "author_closure": fm["closure"], "log_career_pubs": float(np.log1p(fm["career_pubs"]))}
            for w, fm in focal_meta.items()
        ]
    )
    return edges_df, author_meta_df


# ------------------------------------------------------------------------------
# Step 4: Table 4 Summary & Table 5 OLS / PPML / Pair-Clustered Regressions
# ------------------------------------------------------------------------------


def fit_phase2_models(
    cohort_df: pd.DataFrame,
    edges_df: pd.DataFrame,
    author_meta_df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Estimate Table 4 summary and Table 5 (OLS & PPML, Full & Review-Excluded, HC3 + Pair-Clustered SE)."""
    agg = (
        edges_df.groupby("cited_work_id")
        .agg(obs_total_cites=("is_clique", "count"), clique_cites=("is_clique", "sum"), mean_cos_sim=("cos_sim", "mean"))
        .reset_index()
        .rename(columns={"cited_work_id": "work_id"})
    )
    agg["external_cites"] = agg["obs_total_cites"] - agg["clique_cites"]
    agg["clique_share"] = agg["clique_cites"] / agg["obs_total_cites"].clip(lower=1)

    df = cohort_df.merge(agg, on="work_id", how="left").merge(author_meta_df, on="work_id", how="left")
    for col in ["obs_total_cites", "clique_cites", "external_cites"]:
        df[col] = df[col].fillna(0)
    df["clique_share"] = df["clique_share"].fillna(0.0)
    df["mean_cos_sim"] = df["mean_cos_sim"].fillna(df["mean_cos_sim"].median() if df["mean_cos_sim"].notna().any() else 0.0)
    df["author_closure"] = df["author_closure"].fillna(0.0)
    df["log_career_pubs"] = df["log_career_pubs"].fillna(0.0)
    df["preprint_int"] = df["is_preprint"].astype(int)
    df["log_clique"] = np.log1p(df["clique_cites"])
    df["log_external"] = np.log1p(df["external_cites"])

    # Prefer API-verified title when available (consistent with N=814 non-review sample)
    if "api_title" in df.columns:
        titles_s = df["api_title"].fillna(df["title"].fillna("") if "title" in df.columns else "")
    else:
        titles_s = df["title"].fillna("") if "title" in df.columns else pd.Series("", index=df.index)
    abs_s = df["abstract_text"].fillna("") if "abstract_text" in df.columns else pd.Series("", index=df.index)
    df["is_review_like"] = [bool(REVIEW_PATTERN.search(f"{t} {a}")) for t, a in zip(titles_s, abs_s)]

    # Open-access status and log reference count controls
    df["is_oa"] = df["is_oa"].fillna(0).astype(int) if "is_oa" in df.columns else 0
    df["log_ref_count"] = np.log1p(df["ref_count"].fillna(0)) if "ref_count" in df.columns else 0.0

    table4 = (
        df.groupby(["group_name", "cohort_cand"], as_index=False)[
            ["obs_total_cites", "clique_cites", "external_cites", "clique_share", "author_closure"]
        ]
        .mean()
    )
    table4["cohort_label"] = table4["cohort_cand"].map({"control": "Control", "high_slop": "High-Rhetoric"})

    rhs = (
        "is_high_slop * author_closure + is_oa + log_ref_count "
        "+ mean_cos_sim + log_career_pubs + C(group_name) + C(year_quarter) + preprint_int"
    )
    key_terms = ["is_high_slop", "author_closure", "is_high_slop:author_closure", "is_oa", "log_ref_count", "mean_cos_sim"]

    def _fit_suite(se_mode: str) -> pd.DataFrame:
        rows = []
        for spec_name, sub, is_ppml in [
            ("OLS log(1+y), Full", df, False),
            ("OLS log(1+y), Excl. Reviews", df[~df["is_review_like"]], False),
            ("PPML Counts, Full", df, True),
            ("PPML Counts, Excl. Reviews", df[~df["is_review_like"]], True),
        ]:
            if len(sub) < 10:
                continue
            fit_kw: Dict[str, Any] = (
                {"cov_type": "cluster", "cov_kwds": {"groups": sub["pair_id"]}}
                if (se_mode == "pair_cluster" and "pair_id" in sub.columns)
                else {"cov_type": "HC3"}
            )
            if is_ppml:
                mc = smf.glm(f"clique_cites ~ {rhs}", data=sub, family=sm.families.Poisson()).fit(**fit_kw)
                me = smf.glm(f"external_cites ~ {rhs}", data=sub, family=sm.families.Poisson()).fit(**fit_kw)
            else:
                mc = smf.ols(f"log_clique ~ {rhs}", data=sub).fit(**fit_kw)
                me = smf.ols(f"log_external ~ {rhs}", data=sub).fit(**fit_kw)
            for term in key_terms:
                if term in mc.params and term in me.params:
                    rows.append(
                        {
                            "specification": f"{spec_name} (N={len(sub)})",
                            "se_type": se_mode,
                            "term": term,
                            "clique_coef": float(mc.params[term]),
                            "clique_p": float(mc.pvalues[term]),
                            "external_coef": float(me.params[term]),
                            "external_p": float(me.pvalues[term]),
                        }
                    )

        sub_nr = df[~df["is_review_like"]]
        if len(sub_nr) >= 10 and "rhetoric_z" in sub_nr.columns and sub_nr["rhetoric_z"].notna().all():
            fit_kw_nr: Dict[str, Any] = (
                {"cov_type": "cluster", "cov_kwds": {"groups": sub_nr["pair_id"]}}
                if (se_mode == "pair_cluster" and "pair_id" in sub_nr.columns)
                else {"cov_type": "HC3"}
            )
            rhs_pure = (
                "rhetoric_z * author_closure + is_oa + log_ref_count "
                "+ mean_cos_sim + log_career_pubs + C(group_name) + C(year_quarter) + preprint_int"
            )
            mc_p = smf.glm(f"clique_cites ~ {rhs_pure}", data=sub_nr, family=sm.families.Poisson()).fit(**fit_kw_nr)
            me_p = smf.glm(f"external_cites ~ {rhs_pure}", data=sub_nr, family=sm.families.Poisson()).fit(**fit_kw_nr)
            for term in ["rhetoric_z", "rhetoric_z:author_closure"]:
                if term in mc_p.params and term in me_p.params:
                    rows.append(
                        {
                            "specification": f"PPML Counts, Excl. Reviews Continuous (N={len(sub_nr)})",
                            "se_type": se_mode,
                            "term": term,
                            "clique_coef": float(mc_p.params[term]),
                            "clique_p": float(mc_p.pvalues[term]),
                            "external_coef": float(me_p.params[term]),
                            "external_p": float(me_p.pvalues[term]),
                        }
                    )
        return pd.DataFrame(rows)

    table5_hc3 = _fit_suite("HC3")
    table5_cluster = _fit_suite("pair_cluster")
    return table4, table5_hc3, table5_cluster


# ------------------------------------------------------------------------------
# Step 5: Publication-Grade Figure 6 (Neutral "High-Rhetoric" Labels)
# ------------------------------------------------------------------------------


def plot_fig6_phase2_citation_vehicle(
    cohort_summary_df: pd.DataFrame,
    kinetics_df: pd.DataFrame,
    fig_dir: Path,
) -> Path:
    """Generate Figure 6 (300 DPI) using neutral 'High-Rhetoric' labels."""
    sns.set_theme(style="whitegrid", context="paper", font_scale=1.15)
    plt.rcParams.update(
        {"axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300, "savefig.bbox": "tight"}
    )

    fig, axes = plt.subplots(1, 2, figsize=(14.0, 5.4))
    ax = axes[0]
    groups = ["CS_Core", "Biz_Mkt", "Sociology"]
    group_labels = {"CS_Core": "CS Core", "Biz_Mkt": "Biz & Mkt", "Sociology": "Sociology"}
    x = np.arange(len(groups))
    w = 0.34

    max_bar = 0.0
    for offset, cohort_val, hatch, edge_lbl in [
        (-w / 2, "control", "", "Control"),
        (w / 2, "high_slop", "//", "High-Rhetoric"),
    ]:
        ext_vals, clq_vals = [], []
        for g in groups:
            row = cohort_summary_df[
                (cohort_summary_df["group_name"] == g) & (cohort_summary_df["cohort_cand"] == cohort_val)
            ]
            ext_vals.append(float(row["external_cites"].iloc[0]) if not row.empty else 0.0)
            clq_vals.append(float(row["clique_cites"].iloc[0]) if not row.empty else 0.0)
        if ext_vals:
            max_bar = max(max_bar, max(e + c for e, c in zip(ext_vals, clq_vals)))

        c_ext = "#0072B2" if cohort_val == "control" else "#D55E00"
        c_clq = "#56B4E9" if cohort_val == "control" else "#E69F00"
        ax.bar(x + offset, ext_vals, width=w, color=c_ext, hatch=hatch, edgecolor="white", label=f"{edge_lbl}: External")
        ax.bar(x + offset, clq_vals, width=w, bottom=ext_vals, color=c_clq, hatch=hatch, edgecolor="white", label=f"{edge_lbl}: Clique")

    ax.set_xticks(x)
    ax.set_xticklabels([group_labels[g] for g in groups])
    ax.set_ylabel("Mean 1-Hop Incoming Citations")
    ax.set_ylim(0, max(25.0, max_bar * 1.22))
    ax.set_title("A. Incoming Citations: External vs. Clique (N = 1,000 Matched)", fontweight="bold", pad=12)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.15),
        fontsize=8.8,
        frameon=False,
        ncol=2,
        columnspacing=1.2,
    )

    ax = axes[1]
    styles = {
        "control": ("Matched Control", "#0072B2", "o--"),
        "high_slop": ("High-Rhetoric Cohort", "#D55E00", "s-"),
    }
    for cohort_val, (lbl, col, fmt) in styles.items():
        sub = kinetics_df[kinetics_df["cohort_cand"] == cohort_val].sort_values("lag_bin")
        if not sub.empty:
            ax.plot(sub["lag_bin"].astype(str), sub["clique_pct"], fmt, color=col, linewidth=2.2, markersize=6.5, label=lbl)

    ax.set_xlabel("Citation Lag Window", labelpad=8)
    ax.set_ylabel("Clique Citation Share (%)")
    ax.set_title("B. Temporal Decay of Clique Share (Heneberg Kinetics)", fontweight="bold", pad=12)
    ax.set_ylim(0, 34)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.23),
        fontsize=9.2,
        frameon=False,
        ncol=2,
    )

    fig.suptitle(
        "Phase 2 Complete 1-Hop Network: External Attention vs. Clique Closure",
        y=0.96,
        fontsize=13,
        fontweight="bold",
    )
    fig.tight_layout(rect=[0.0, 0.08, 1.0, 0.90])

    fig_dir.mkdir(parents=True, exist_ok=True)
    out_path = fig_dir / "fig6_phase2_citation_vehicle.png"
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    logger.info("Saved Figure 6 -> %s", out_path)
    return out_path


# ------------------------------------------------------------------------------
# CLI Entrypoint
# ------------------------------------------------------------------------------


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Standalone Phase 2 1-hop citation network pipeline.")
    parser.add_argument(
        "--step",
        choices=["select", "fetch", "classify", "models", "plot", "all"],
        default="plot",
        help="Pipeline stage to execute (default: plot).",
    )
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw_parquet"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--phase2-dir", type=Path, default=Path("data/phase2"))
    parser.add_argument("--fig-dir", type=Path, default=Path("figures"))
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    steps = ["select", "fetch", "classify", "models", "plot"] if args.step == "all" else [args.step]
    p2 = args.phase2_dir
    p2.mkdir(parents=True, exist_ok=True)

    if "select" in steps:
        wf = _read_parquet(args.processed_dir / "works_features.parquet")
        raw_files = sorted(args.raw_dir.rglob("*.parquet"))
        raw_meta = pd.concat(
            [_read_parquet(f)[["work_id", "title", "abstract_text", "primary_topic_id", "author_ids_json", "institution_rors_json", "authorships_json"]] for f in raw_files],
            ignore_index=True,
        ).drop_duplicates("work_id")
        cohort_df = select_matched_cohort(wf, raw_meta)
        _write_parquet(cohort_df, p2 / "focal_cohort_1000.parquet")
        logger.info("Saved matched cohort (%d works) -> %s", len(cohort_df), p2 / "focal_cohort_1000.parquet")

    if "fetch" in steps:
        cohort_df = _read_parquet(p2 / "focal_cohort_1000.parquet")
        fetch_1hop_and_careers(cohort_df, p2)

    if "classify" in steps:
        cohort_df = _read_parquet(p2 / "focal_cohort_1000.parquet")
        c_files = sorted((p2 / "citing_batches").glob("*.parquet"))
        h_files = sorted((p2 / "author_history_batches").glob("*.parquet"))
        citing_df = pd.concat([_read_parquet(f) for f in c_files], ignore_index=True).drop_duplicates("citing_work_id")
        hist_df = pd.concat([_read_parquet(f) for f in h_files], ignore_index=True).drop_duplicates("work_id")
        edges_df, author_meta_df = classify_5tier_and_similarity(cohort_df, citing_df, hist_df)
        _write_parquet(edges_df, p2 / "complete_1hop_edges.parquet")
        _write_parquet(author_meta_df, p2 / "focal_author_closure.parquet")
        logger.info("Classified %d 1-hop edges.", len(edges_df))

    if "models" in steps:
        cohort_df = _read_parquet(p2 / "focal_cohort_1000.parquet")
        oa_p = p2 / "focal_1000_oa_meta_v2.parquet"
        if oa_p.exists():
            cohort_df = cohort_df.merge(_read_parquet(oa_p), on="work_id", how="left")
        edges_df = _read_parquet(p2 / "complete_1hop_edges.parquet")
        author_meta_df = _read_parquet(p2 / "focal_author_closure.parquet")
        t4, t5_hc3, t5_cl = fit_phase2_models(cohort_df, edges_df, author_meta_df)
        t4.to_csv(p2 / "table4_summary.csv", index=False)
        t5_hc3.to_csv(p2 / "table5_regressions.csv", index=False)
        t5_cl.to_csv(p2 / "table5_pair_clustered_robustness.csv", index=False)
        logger.info("Saved Table 4 and Table 5 (HC3 + Pair-Clustered SE) CSVs under %s", p2)

    if "plot" in steps:
        cohort_p = p2 / "focal_cohort_1000.parquet"
        edges_p = p2 / "complete_1hop_edges.parquet"
        if not cohort_p.exists() or not edges_p.exists():
            logger.error("Phase 2 Parquet files not found under %s. Run `--step all` first.", p2)
            return 1
        cohort = _read_parquet(cohort_p)
        edges = _read_parquet(edges_p)
        agg = (
            edges.groupby("cited_work_id")
            .agg(obs_total_cites=("is_clique", "count"), clique_cites=("is_clique", "sum"))
            .reset_index()
            .rename(columns={"cited_work_id": "work_id"})
        )
        agg["external_cites"] = agg["obs_total_cites"] - agg["clique_cites"]
        merged = cohort.merge(agg, on="work_id", how="left").fillna({"clique_cites": 0, "external_cites": 0})
        cohort_summary = merged.groupby(["group_name", "cohort_cand"], as_index=False)[["clique_cites", "external_cites"]].mean()
        e_m = edges.merge(cohort[["work_id", "cohort_cand"]], left_on="cited_work_id", right_on="work_id", how="left")
        e_m = e_m[e_m["lag_months"].notna() & (e_m["lag_months"] >= 0)].copy()
        e_m["lag_bin"] = pd.cut(e_m["lag_months"], bins=[-1, 12, 24, 999], labels=["0–12m", "13–24m", "25m+"])
        kinetics = e_m.groupby(["cohort_cand", "lag_bin"], observed=False, as_index=False).agg(
            clique_pct=("is_clique", lambda s: s.mean() * 100.0)
        )
        plot_fig6_phase2_citation_vehicle(cohort_summary, kinetics, args.fig_dir)

    return 0


if __name__ == "__main__":
    sys.exit(main())
