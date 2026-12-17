#!/usr/bin/env python3
"""
audit_manuscript_ai_style.py — v3 Strict Self-Audit
(Lexicons + Abstract Cap + Single-Author Voice + Hidden Tells + Placeholder & Privacy Guard)

Note: Optional environment variable AUDIT_FORBIDDEN_DOMAINS (comma-separated) can be set
locally to scan for accidental organizational domain leaks without hardcoding private
employer domains inside the public repository.
"""

from __future__ import annotations

import argparse
import os
import re
import statistics
import sys
from pathlib import Path
from typing import List

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]

PLACEHOLDER_PATTERNS = [
    r"replace-with-personal-email",
    r"example\.com",
    r"register(?:\s+free)?\s+at\s+https://orcid\.org",
    r"insert\s+(?:DOI\s+)?prior\s+to\s+submission",
    r"to\s+be\s+inserted\s+upon\s+preprint\s+release",
    r"Author\s+reminder:",
    r"\{\{AUTHOR_[A-Z_]+\}\}",
    r"\{\{PREPRINT_DOI\}\}",
    r"\{\{REPO_URL\}\}",
]


def strip_latex(tex: str) -> str:
    body = re.sub(r"\\begin\{table\*?\}.*?\\end\{table\*?\}", " ", tex, flags=re.S)
    body = re.sub(r"\\begin\{equation\*?\}.*?\\end\{equation\*?\}", " ", body, flags=re.S)
    body = re.sub(r"\\texttt\{[^}]*\}", " ", body)
    body = re.sub(r"``[^']*''", " ", body)
    body = re.sub(r"\\cite[a-z]*\{[^}]*\}", " ", body)
    body = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})?", " ", body)
    body = re.sub(r"[{}~%]", " ", body)
    return re.sub(r"\s+", " ", body).strip()


def scan_placeholders(texts: List[str]) -> List[str]:
    hits: List[str] = []
    combined = "\n".join(texts)
    for pat in PLACEHOLDER_PATTERNS:
        if re.search(pat, combined, flags=re.I):
            hits.append(pat)
    return hits


def scan_forbidden_domains(texts: List[str]) -> List[str]:
    raw = os.environ.get("AUDIT_FORBIDDEN_DOMAINS", "").strip()
    if not raw:
        return []
    domains = [d.strip().lower() for d in raw.split(",") if d.strip()]
    combined = "\n".join(texts).lower()
    return [d for d in domains if d in combined]


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Strict self-audit for Scientometrics manuscript.")
    parser.add_argument(
        "--allow-placeholders",
        action="store_true",
        help="Report unreplaced submission placeholders as warnings instead of failing the audit.",
    )
    args = parser.parse_args(argv)

    tex_path = REPO_ROOT / "manuscript" / "manuscript_scientometrics.tex"
    cover_path = REPO_ROOT / "manuscript" / "cover_letter_scientometrics.md"
    lex_path = REPO_ROOT / "config" / "lexicons.yaml"

    tex = tex_path.read_text(encoding="utf-8")
    cover = cover_path.read_text(encoding="utf-8") if cover_path.exists() else ""
    lex = yaml.safe_load(lex_path.read_text(encoding="utf-8"))

    # 1. Title check
    title_m = re.search(r"\\title\[?[^\]]*\]?\{([^}]+)\}", tex)
    title = title_m.group(1).strip() if title_m else ""
    has_colon_title = bool(re.search(lex["structural_patterns"]["two_part_title"], title))

    # 2. Abstract word count check (Scientometrics: 150-250 words)
    abs_m = re.search(r"\\abstract\{(.*?)\n\}", tex, re.S)
    abs_text = strip_latex(abs_m.group(1)) if abs_m else ""
    abs_words = len(abs_text.split())

    # 3. Dynamic forbidden domain & placeholder guards
    domain_hits = scan_forbidden_domains([tex, cover])
    placeholder_hits = scan_placeholders([tex, cover])

    # 4. Prose body checks
    m_start = re.search(r"\\maketitle", tex)
    m_end = re.search(r"\\backmatter", tex)
    body_tex = tex[m_start.end() : m_end.start()] if (m_start and m_end) else tex
    prose = strip_latex(body_tex)
    full_prose = abs_text + " " + prose
    words = re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)*", full_prose)

    focal_hits = {
        k: len(re.findall(pat, full_prose, re.I))
        for k, pat in lex["focal_ai_markers"].items()
        if re.findall(pat, full_prose, re.I)
    }
    cliche_hits = {
        k: len(re.findall(pat, full_prose, re.I))
        for k, pat in lex["cliche_implication_markers"].items()
        if re.findall(pat, full_prose, re.I)
    }

    banned_phrases = [
        "moreover", "furthermore", "additionally", "tapestry", "nuanced", "multifaceted",
        "foster", "landscape", "interplay", "imperative", "illuminating",
        "yet little is known", "at the same time", "meanwhile", "in this sense",
        "practical lesson is straightforward",
    ]
    tell_hits = {
        p: len(re.findall(rf"\b{re.escape(p)}\b", full_prose, re.I))
        for p in banned_phrases
        if re.findall(rf"\b{re.escape(p)}\b", full_prose, re.I)
    }

    we_our_hits = len(re.findall(r"\b(?:we|our|ours)\b", full_prose, re.I))

    sents = [s.strip() for s in re.split(r"[.!?]+", full_prose) if len(s.split()) >= 4]
    sent_lens = [len(s.split()) for s in sents]
    mean_len = statistics.mean(sent_lens) if sent_lens else 0.0
    sd_len = statistics.stdev(sent_lens) if len(sent_lens) > 1 else 0.0

    print("=== MANUSCRIPT v3 SELF-AUDIT REPORT ===")
    print(f"Title colon/dash: {has_colon_title} (target: False)")
    print(f"Abstract word count: {abs_words} (Scientometrics limit: 150-250)")
    print(f"Forbidden domain hits (AUDIT_FORBIDDEN_DOMAINS): {domain_hits} (target: [])")
    print(f"Unreplaced submission placeholders: {len(placeholder_hits)} (target: 0)")
    if placeholder_hits:
        print(f"  -> Matched patterns: {placeholder_hits}")
    print(f"First-person plural (we/our) in single-author prose: {we_our_hits} (target: 0)")
    print(f"Gen-1 focal AI hits: {focal_hits} (target: {{}})")
    print(f"Cliché implication hits: {cliche_hits} (target: {{}})")
    print(f"Hidden AI syntactic tell hits: {tell_hits} (target: {{}})")
    print(f"Total prose words: {len(words):,} | Sentence length: mean={mean_len:.1f}, SD={sd_len:.1f}")

    prose_ok = (
        (not has_colon_title)
        and (150 <= abs_words <= 250)
        and (not domain_hits)
        and (we_our_hits == 0)
        and (not focal_hits)
        and (not cliche_hits)
        and (not tell_hits)
    )
    ok = prose_ok and (args.allow_placeholders or not placeholder_hits)
    print(f"AUDIT STATUS: {'PASS' if ok else 'NEEDS REVISION'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
