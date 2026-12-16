#!/usr/bin/env python3
"""
01_fetch_openalex.py — Phase 1 OpenAlex API Data Collection Pipeline (2026 Spec)

Strictly enforces the 2026 OpenAlex API rules & cost-minimization constraints:
  1. Requires `OPENALEX_API_KEY` environment variable (legacy mailto-only polite
     pool was deprecated in Feb 2026).
  2. PROHIBITS `search=` ($1.00 / 1,000 calls). Uses `filter=` + `select=` only
     ($0.10 / 1,000 calls = $0.0001 / call).
  3. Supports Pilot Mode (`sample=500, seed=42` per group-month) and Full Mode
     (`cursor=*` deep pagination), switchable via `config/settings.yaml` or CLI.
  4. Monitors rate-limit / credit headers, enforces a local daily budget guard
     below $1.00/day, applies exponential backoff on 429/5xx, and caches each
     (group, YYYY-MM) partition to `data/raw_parquet/` for seamless resume.
  5. Reconstructs `abstract_inverted_index` into plain text and preserves
     anonymized `authorships` (OpenAlex Author IDs & ROR IDs) and
     `referenced_works` for Phase 2 citation-network modeling.

Usage:
  # Dry run (no API key or network needed; prints query plan & cost estimate)
  python src/01_fetch_openalex.py --dry-run

  # Pilot run (default mode in config/settings.yaml)
  export OPENALEX_API_KEY="your_key_here"
  python src/01_fetch_openalex.py

  # Override mode or restrict to specific group / month range
  python src/01_fetch_openalex.py --mode pilot --groups CS_Core --start-month 2023-01 --end-month 2023-03
"""

from __future__ import annotations

import argparse
import calendar
import json
import logging
import os
import random
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import httpx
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
logger = logging.getLogger("openalex_fetcher")


# ------------------------------------------------------------------------------
# Core Helpers
# ------------------------------------------------------------------------------


def load_settings(config_path: Path) -> Dict[str, Any]:
    """Load YAML configuration from `config/settings.yaml`."""
    with config_path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def iter_year_months(start_date_str: str, end_date_str: str) -> List[Tuple[str, str, str]]:
    """
    Generate `(year_month, first_day, last_day)` tuples inclusive between
    `start_date_str` and `end_date_str` (accepts YYYY-MM or YYYY-MM-DD).
    """
    def _parse_ym(s: str) -> Tuple[int, int]:
        parts = s.strip().split("-")
        return int(parts[0]), int(parts[1])

    y, m = _parse_ym(start_date_str)
    end_y, end_m = _parse_ym(end_date_str)
    if (y, m) > (end_y, end_m):
        raise ValueError(f"start_date ({start_date_str}) must be <= end_date ({end_date_str})")

    months: List[Tuple[str, str, str]] = []
    while (y, m) <= (end_y, end_m):
        last_day = calendar.monthrange(y, m)[1]
        ym = f"{y:04d}-{m:02d}"
        months.append((ym, f"{ym}-01", f"{ym}-{last_day:02d}"))
        if m == 12:
            y += 1
            m = 1
        else:
            m += 1
    return months


def reconstruct_abstract(inverted_index: Optional[Dict[str, List[int]]]) -> str:
    """
    Reconstruct plain-text abstract from OpenAlex `abstract_inverted_index`.

    OpenAlex stores abstracts as `{word: [pos_0, pos_1, ...]}`. Sorting by
    position index restores the original token order.
    """
    if not inverted_index or not isinstance(inverted_index, dict):
        return ""

    positioned_tokens: List[Tuple[int, str]] = []
    for word, positions in inverted_index.items():
        if not positions:
            continue
        for pos in positions:
            positioned_tokens.append((int(pos), str(word)))

    if not positioned_tokens:
        return ""

    positioned_tokens.sort(key=lambda item: item[0])
    return " ".join(token for _, token in positioned_tokens)


def build_filter_string(
    subfields: List[str],
    from_date: str,
    to_date: str,
    common_filters: Dict[str, str],
) -> str:
    """Construct OpenAlex `filter=` parameter without ever using `search=`."""
    if not subfields:
        raise ValueError("At least one OpenAlex subfield ID is required.")

    subfield_clause = "|".join(subfields)
    parts = [
        f"primary_topic.subfield.id:{subfield_clause}",
        f"from_publication_date:{from_date}",
        f"to_publication_date:{to_date}",
    ]
    for key, val in common_filters.items():
        if "search" in key.lower():
            raise ValueError(
                f"Prohibited filter key '{key}': OpenAlex `search` filters "
                "cost $1.00/1,000 calls and are disabled by project policy."
            )
        parts.append(f"{key}:{val}")

    return ",".join(parts)


def assert_no_search_param(params: Dict[str, Any]) -> None:
    """Hard guardrail preventing accidental `$1.00/1000 calls` search queries."""
    for key in params:
        if key.lower() == "search" or key.lower().endswith(".search"):
            raise ValueError(
                "OpenAlex `search=` parameter is strictly prohibited. "
                "Use `filter=` + `select=` only and run text matching locally."
            )
    filter_val = str(params.get("filter", ""))
    if ".search:" in filter_val.lower() or "default.search:" in filter_val.lower():
        raise ValueError(
            "OpenAlex `.search:` filter operator is strictly prohibited. "
            "Use ID/date filters only and run regex matching locally."
        )


def flatten_work_record(
    work: Dict[str, Any],
    group_name: str,
    year_month: str,
    preprint_types: Iterable[str],
    repository_source_types: Iterable[str],
) -> Dict[str, Any]:
    """
    Flatten an OpenAlex Work JSON object into a schema-stable row suitable for
    Parquet storage, retaining Phase 1 text/metadata and Phase 2 anonymized
    author/institution/citation IDs.
    """
    primary_topic = work.get("primary_topic") or {}
    subfield = primary_topic.get("subfield") or {}
    primary_location = work.get("primary_location") or {}
    source = primary_location.get("source") or {}

    work_type = str(work.get("type") or "")
    source_type = str(source.get("type") or "")
    is_preprint = (
        work_type in set(preprint_types)
        or source_type in set(repository_source_types)
    )

    # Extract anonymized author IDs & ROR institution IDs for Phase 2 network analysis
    raw_authorships = work.get("authorships") or []
    compact_authorships: List[Dict[str, Any]] = []
    author_ids: List[str] = []
    institution_rors: List[str] = []

    for auth in raw_authorships:
        if not isinstance(auth, dict):
            continue
        author_obj = auth.get("author") or {}
        author_id = author_obj.get("id")
        if author_id:
            author_ids.append(str(author_id))

        inst_ids: List[str] = []
        ror_ids: List[str] = []
        for inst in auth.get("institutions") or []:
            if not isinstance(inst, dict):
                continue
            if inst.get("id"):
                inst_ids.append(str(inst["id"]))
            if inst.get("ror"):
                ror = str(inst["ror"])
                ror_ids.append(ror)
                institution_rors.append(ror)

        compact_authorships.append(
            {
                "author_id": author_id,
                "author_position": auth.get("author_position"),
                "institution_ids": inst_ids,
                "ror_ids": ror_ids,
            }
        )

    referenced_works = [str(r) for r in (work.get("referenced_works") or []) if r]
    abstract_text = reconstruct_abstract(work.get("abstract_inverted_index"))

    return {
        "work_id": str(work.get("id") or ""),
        "doi": str(work.get("doi") or ""),
        "title": str(work.get("title") or ""),
        "publication_date": str(work.get("publication_date") or ""),
        "year_month": year_month,
        "group_name": group_name,
        "type": work_type,
        "is_preprint": bool(is_preprint),
        "primary_subfield_id": str(subfield.get("id") or ""),
        "primary_subfield_name": str(subfield.get("display_name") or ""),
        "primary_topic_id": str(primary_topic.get("id") or ""),
        "primary_topic_name": str(primary_topic.get("display_name") or ""),
        "source_id": str(source.get("id") or ""),
        "source_name": str(source.get("display_name") or ""),
        "source_type": source_type,
        "cited_by_count": int(work.get("cited_by_count") or 0),
        "ref_count": len(referenced_works),
        "author_count": len(author_ids),
        "abstract_text": abstract_text,
        "author_ids_json": json.dumps(author_ids, ensure_ascii=False),
        "institution_rors_json": json.dumps(sorted(set(institution_rors)), ensure_ascii=False),
        "authorships_json": json.dumps(compact_authorships, ensure_ascii=False),
        "referenced_works_json": json.dumps(referenced_works, ensure_ascii=False),
    }


def write_parquet(rows: List[Dict[str, Any]], output_path: Path) -> None:
    """Write flattened rows to Parquet using Polars (preferred) or PyArrow."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(".parquet.tmp")

    # Ensure deterministic schema even when a month has 0 records
    if not rows:
        schema_cols = {
            "work_id": [],
            "doi": [],
            "title": [],
            "publication_date": [],
            "year_month": [],
            "group_name": [],
            "type": [],
            "is_preprint": [],
            "primary_subfield_id": [],
            "primary_subfield_name": [],
            "primary_topic_id": [],
            "primary_topic_name": [],
            "source_id": [],
            "source_name": [],
            "source_type": [],
            "cited_by_count": [],
            "ref_count": [],
            "author_count": [],
            "abstract_text": [],
            "author_ids_json": [],
            "institution_rors_json": [],
            "authorships_json": [],
            "referenced_works_json": [],
        }
        if pl is not None:
            df = pl.DataFrame(
                schema_cols,
                schema={
                    k: (
                        pl.Boolean
                        if k == "is_preprint"
                        else pl.Int64
                        if k in {"cited_by_count", "ref_count", "author_count"}
                        else pl.Utf8
                    )
                    for k in schema_cols
                },
            )
            df.write_parquet(tmp_path)
            tmp_path.replace(output_path)
            return
        if pa is not None and pq is not None:
            arrays = {
                k: pa.array(
                    [],
                    type=(
                        pa.bool_()
                        if k == "is_preprint"
                        else pa.int64()
                        if k in {"cited_by_count", "ref_count", "author_count"}
                        else pa.string()
                    ),
                )
                for k in schema_cols
            }
            pq.write_table(pa.table(arrays), tmp_path)
            tmp_path.replace(output_path)
            return
        raise RuntimeError(
            "Neither `polars` nor `pyarrow` is installed. "
            "Run `pip install -r requirements.txt` first."
        )

    if pl is not None:
        df = pl.DataFrame(rows)
        df.write_parquet(tmp_path)
        tmp_path.replace(output_path)
    elif pa is not None and pq is not None:
        table = pa.Table.from_pylist(rows)
        pq.write_table(table, tmp_path)
        tmp_path.replace(output_path)
    else:
        raise RuntimeError(
            "Neither `polars` nor `pyarrow` is installed. "
            "Run `pip install -r requirements.txt` first."
        )


# ------------------------------------------------------------------------------
# Credit-Aware OpenAlex HTTP Client
# ------------------------------------------------------------------------------


@dataclass
class BudgetTracker:
    cost_per_call_usd: float
    max_daily_budget_usd: float
    calls_made: int = 0

    @property
    def estimated_spend_usd(self) -> float:
        return self.calls_made * self.cost_per_call_usd

    def can_make_call(self) -> bool:
        return (self.calls_made + 1) * self.cost_per_call_usd <= self.max_daily_budget_usd

    def record_call(self) -> None:
        self.calls_made += 1


class OpenAlexClient:
    """OpenAlex 2026 API client with credit guardrails and exponential backoff."""

    def __init__(self, settings: Dict[str, Any], api_key: str) -> None:
        oa_cfg = settings["openalex"]
        self.base_url: str = oa_cfg["base_url"]
        self.api_key: str = api_key
        self.per_page: int = int(oa_cfg.get("per_page", 200))
        self.select_str: str = ",".join(oa_cfg["select_fields"])
        self.max_retries: int = int(oa_cfg.get("max_retries", 5))
        self.backoff_base: float = float(oa_cfg.get("backoff_base_seconds", 1.5))
        self.backoff_max: float = float(oa_cfg.get("backoff_max_seconds", 60.0))
        self.min_interval: float = float(oa_cfg.get("min_request_interval_seconds", 0.12))
        self.budget = BudgetTracker(
            cost_per_call_usd=float(oa_cfg.get("estimated_cost_per_call_usd", 0.0001)),
            max_daily_budget_usd=float(oa_cfg.get("max_daily_budget_usd", 0.90)),
        )
        self._last_request_ts: float = 0.0
        self._client = httpx.Client(
            timeout=float(oa_cfg.get("timeout_seconds", 30)),
            headers={"User-Agent": "ai-rhetoric-vs-substance/1.0 (OpenAlex 2026 Research Pipeline)"},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "OpenAlexClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _log_rate_headers(self, headers: httpx.Headers) -> None:
        interesting = {
            k: v
            for k, v in headers.items()
            if any(tok in k.lower() for tok in ("ratelimit", "credit", "quota", "retry-after"))
        }
        if interesting and self.budget.calls_made % 25 == 1:
            logger.info("OpenAlex rate/credit headers: %s", interesting)

    def get_page(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single GET request with strict guardrails and backoff."""
        assert_no_search_param(params)
        if not self.budget.can_make_call():
            raise RuntimeError(
                f"Daily safety budget reached (${self.budget.estimated_spend_usd:.4f} / "
                f"${self.budget.max_daily_budget_usd:.2f}). "
                "Stopping cleanly; re-run after UTC 00:00 reset to resume from cached months."
            )

        req_params = dict(params)
        req_params["api_key"] = self.api_key
        req_params["select"] = self.select_str
        req_params["per-page"] = self.per_page

        for attempt in range(self.max_retries + 1):
            # Polite pacing
            elapsed = time.monotonic() - self._last_request_ts
            if elapsed < self.min_interval:
                time.sleep(self.min_interval - elapsed)

            try:
                self._last_request_ts = time.monotonic()
                resp = self._client.get(self.base_url, params=req_params)
                self.budget.record_call()
                self._log_rate_headers(resp.headers)

                if resp.status_code == 200:
                    return resp.json()

                if resp.status_code in {429, 500, 502, 503, 504}:
                    retry_after = resp.headers.get("retry-after")
                    if retry_after and retry_after.isdigit():
                        sleep_s = min(float(retry_after), self.backoff_max)
                    else:
                        sleep_s = min(
                            self.backoff_base * (2**attempt) + random.uniform(0, 0.5),
                            self.backoff_max,
                        )
                    logger.warning(
                        "HTTP %d from OpenAlex (attempt %d/%d). Sleeping %.2fs...",
                        resp.status_code,
                        attempt + 1,
                        self.max_retries,
                        sleep_s,
                    )
                    if attempt < self.max_retries:
                        time.sleep(sleep_s)
                        continue

                # Non-retryable HTTP error (e.g., 401/403 invalid API key or 400 bad filter)
                raise httpx.HTTPStatusError(
                    f"OpenAlex API returned HTTP {resp.status_code}: {resp.text[:300]}",
                    request=resp.request,
                    response=resp,
                )

            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                if attempt >= self.max_retries:
                    raise
                sleep_s = min(
                    self.backoff_base * (2**attempt) + random.uniform(0, 0.5),
                    self.backoff_max,
                )
                logger.warning(
                    "Network/timeout error (%s) on attempt %d/%d. Sleeping %.2fs...",
                    exc,
                    attempt + 1,
                    self.max_retries,
                    sleep_s,
                )
                time.sleep(sleep_s)

        raise RuntimeError("Exhausted retries without receiving HTTP 200 from OpenAlex.")

    def fetch_group_month(
        self,
        group_name: str,
        subfields: List[str],
        year_month: str,
        from_date: str,
        to_date: str,
        common_filters: Dict[str, str],
        mode: str,
        pilot_cfg: Dict[str, Any],
        full_cfg: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Fetch all works for a single (group, YYYY-MM) slice."""
        filter_str = build_filter_string(subfields, from_date, to_date, common_filters)
        works: List[Dict[str, Any]] = []

        if mode == "pilot":
            sample_n = int(pilot_cfg["sample_per_group_month"])
            seed = int(pilot_cfg["seed"])
            max_pages = (sample_n + self.per_page - 1) // self.per_page

            for page_idx in range(1, max_pages + 1):
                data = self.get_page(
                    {
                        "filter": filter_str,
                        "sample": sample_n,
                        "seed": seed,
                        "page": page_idx,
                    }
                )
                batch = data.get("results") or []
                works.extend(batch)
                if len(batch) < self.per_page or len(works) >= sample_n:
                    break
            return works[:sample_n]

        if mode == "full":
            cursor: Optional[str] = str(full_cfg.get("cursor_start", "*"))
            max_pages_opt = full_cfg.get("max_pages_per_group_month")
            pages_fetched = 0

            while cursor:
                data = self.get_page({"filter": filter_str, "cursor": cursor})
                batch = data.get("results") or []
                works.extend(batch)
                pages_fetched += 1

                next_cursor = (data.get("meta") or {}).get("next_cursor")
                if not batch or not next_cursor:
                    break
                if max_pages_opt is not None and pages_fetched >= int(max_pages_opt):
                    break
                cursor = str(next_cursor)

            return works

        raise ValueError(f"Unsupported execution mode '{mode}'. Expected 'pilot' or 'full'.")


# ------------------------------------------------------------------------------
# CLI Entrypoint
# ------------------------------------------------------------------------------


def estimate_pilot_cost(num_groups: int, num_months: int, sample_n: int, per_page: int, cost_per_call: float) -> Tuple[int, float]:
    pages_per_slice = (sample_n + per_page - 1) // per_page
    est_calls = num_groups * num_months * pages_per_slice
    return est_calls, est_calls * cost_per_call


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch OpenAlex works by (group, YYYY-MM) into Parquet cache (2026 API spec)."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/settings.yaml"),
        help="Path to settings.yaml (default: config/settings.yaml)",
    )
    parser.add_argument(
        "--mode",
        choices=["pilot", "full"],
        default=None,
        help="Override execution.mode from settings.yaml",
    )
    parser.add_argument(
        "--groups",
        nargs="+",
        default=None,
        help="Subset of groups to fetch (e.g., CS_Core Biz_Mkt)",
    )
    parser.add_argument(
        "--start-month",
        default=None,
        help="Override start month (YYYY-MM or YYYY-MM-DD)",
    )
    parser.add_argument(
        "--end-month",
        default=None,
        help="Override end month (YYYY-MM or YYYY-MM-DD)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-fetch and overwrite existing Parquet cache files",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate config and print query plan + credit cost estimate without calling OpenAlex",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    settings = load_settings(args.config)

    mode = args.mode or settings["execution"]["mode"]
    all_groups: Dict[str, Any] = settings["groups"]
    target_groups = args.groups or list(all_groups.keys())
    for g in target_groups:
        if g not in all_groups:
            raise ValueError(f"Unknown group '{g}'. Available: {list(all_groups.keys())}")

    start_str = args.start_month or settings["date_range"]["start_date"]
    end_str = args.end_month or settings["date_range"]["end_date"]
    months = iter_year_months(start_str, end_str)

    raw_dir = Path(settings["paths"]["raw_parquet_dir"])
    oa_cfg = settings["openalex"]
    common_filters = settings["common_filters"]
    preprint_types = settings["preprocessing"]["preprint_types"]
    repo_source_types = settings["preprocessing"]["repository_source_types"]

    if args.dry_run:
        logger.info("=== DRY RUN (No network requests will be made) ===")
        logger.info("Mode: %s | Groups: %s | Months: %d (%s .. %s)", mode, target_groups, len(months), months[0][0], months[-1][0])
        sample_filter = build_filter_string(
            all_groups[target_groups[0]]["subfields"],
            months[0][1],
            months[0][2],
            common_filters,
        )
        logger.info("Sample filter (%s, %s): %s", target_groups[0], months[0][0], sample_filter)
        logger.info("Select fields: %s", ",".join(oa_cfg["select_fields"]))
        if mode == "pilot":
            est_calls, est_usd = estimate_pilot_cost(
                len(target_groups),
                len(months),
                int(settings["execution"]["pilot"]["sample_per_group_month"]),
                int(oa_cfg["per_page"]),
                float(oa_cfg["estimated_cost_per_call_usd"]),
            )
            logger.info(
                "Estimated max API calls (pilot): %d calls (~$%.4f USD; daily free credit = $1.00)",
                est_calls,
                est_usd,
            )
        else:
            logger.info("Full mode selected (`cursor=*`); daily safety stop set to $%.2f USD.", float(oa_cfg["max_daily_budget_usd"]))
        return 0

    api_key_env = oa_cfg.get("api_key_env", "OPENALEX_API_KEY")
    api_key = os.environ.get(api_key_env, "").strip()
    if not api_key:
        logger.error(
            "Environment variable `%s` is not set.\n"
            "OpenAlex requires an API key as of Feb 2026 (free $1.00/day credit).\n"
            "See README.md for setup instructions, or run with `--dry-run` to inspect the query plan.",
            api_key_env,
        )
        return 1

    total_written = 0
    total_skipped = 0

    with OpenAlexClient(settings, api_key=api_key) as client:
        for group_name in target_groups:
            subfields = all_groups[group_name]["subfields"]
            for ym, from_d, to_d in months:
                out_path = raw_dir / group_name / f"{ym}.parquet"
                if out_path.exists() and not args.force:
                    total_skipped += 1
                    continue

                logger.info("Fetching %s | %s (%s mode)...", group_name, ym, mode)
                works = client.fetch_group_month(
                    group_name=group_name,
                    subfields=subfields,
                    year_month=ym,
                    from_date=from_d,
                    to_date=to_d,
                    common_filters=common_filters,
                    mode=mode,
                    pilot_cfg=settings["execution"]["pilot"],
                    full_cfg=settings["execution"]["full"],
                )
                rows = [
                    flatten_work_record(
                        work=w,
                        group_name=group_name,
                        year_month=ym,
                        preprint_types=preprint_types,
                        repository_source_types=repo_source_types,
                    )
                    for w in works
                ]
                write_parquet(rows, out_path)
                total_written += 1
                logger.info(
                    "Saved %d records -> %s (session calls=%d, est=$%.4f)",
                    len(rows),
                    out_path,
                    client.budget.calls_made,
                    client.budget.estimated_spend_usd,
                )

    logger.info(
        "Done. Partitions written: %d | Skipped (cached): %d",
        total_written,
        total_skipped,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
