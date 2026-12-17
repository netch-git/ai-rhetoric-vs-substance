# Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences

Replication package and submission archive for:
**Koichi Yamane** (Independent Researcher, Japan; ORCID: [0009-0007-8227-5727](https://orcid.org/0009-0007-8227-5727)). *Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences* (2026).

## Overview

This repository provides a fully reproducible, low-cost (free OpenAlex API + open-source Python) scientometric pipeline investigating:
1. **Phase 1 (Cross-disciplinary Baseline, $N = 76,949$ works, 2021–2026)**: Monthly stratified comparison of Computer Science (`CS_Core`), Business & Marketing (`Biz_Mkt`), and Sociology (`Sociology`) using exogenous Multi-Group Interrupted Time Series (Newey–West HAC, `pp/mo`), Quarterly Event Studies, and Haldane–Anscombe Co-occurrence Odds Ratios.
2. **Phase 2 (Complete 1-Hop Citation Network, $N = 1,000$ matched works, $13,314$ incoming citation edges, $83,860$ untruncated 2015–2026 career-history works)**: Matched-pair evaluation of High-Rhetoric vs. Control articles separating closed-clique citations (self, mentor–mentee, co-author, same-institution/alumni) from external non-clique citations using unbiased first/last-author closure, matched-pair clustered standard errors (`pair_id`), open-access / reference-count / team-size controls, review exclusion ($N = 821$), and pure surface-rhetoric PPML models.

## Repository Structure

```text
ai-rhetoric-vs-substance/
├── .gitignore
├── CITATION.cff
├── LICENSE
├── README.md
├── requirements.txt
├── audited_outputs/
│   ├── figures/                   # 6 publication-ready 300 DPI audited figures (Fig. 1–6)
│   └── tables/                    # 8 audited CSV summary tables (Table 1–5 & sensitivity checks)
├── config/
│   ├── settings.yaml              # OpenAlex subfields, date range, pilot/full toggle
│   └── lexicons.yaml              # Externalized regex dictionaries (12/12/2/13/8 verified patterns)
├── docs/
│   └── robustness_notes.md        # Pair-clustered SE & 71-month sensitivity notes
├── manuscript/
│   ├── manuscript_scientometrics.tex   # Springer Nature sn-jnl LaTeX source
│   ├── manuscript_scientometrics.docx  # Submission-ready Word manuscript (APA 7th)
│   ├── manuscript_preprint.pdf         # Preprint PDF
│   ├── references.bib                  # 20 primary-source verified BibTeX entries
│   └── cover_letter_scientometrics.md  # Cover letter for Scientometrics Editor-in-Chief
├── notebooks/
│   └── 04_run_full_audited_pipeline_colab.ipynb # Sanitized end-to-end Google Colab replication notebook
├── scripts/
│   └── apply_submission_metadata.py    # Stdlib CLI for updating author metadata if needed
├── src/
│   ├── 01_fetch_openalex.py            # OpenAlex 2026 API fetcher (filter+select only, no search=)
│   ├── 02_extract_features.py          # Lexical, copula, template, structural features & Excess Ratios
│   ├── 03_run_its_models.py            # Multi-Group ITS (HAC), Event Study, H2 OR/Logit, H3 Pilot
│   ├── 04_plot_figures.py              # Phase 1 publication figures (Fig. 1–5, 300 DPI)
│   ├── 05_phase2_1hop_network.py       # Standalone Phase 2 CLI (select/fetch/classify/models/plot)
│   └── audit_manuscript_ai_style.py    # Strict self-audit (lexicons, abstract cap, voice, placeholders)
└── tests/
    ├── test_01_fetch_openalex.py
    ├── test_02_extract_features.py
    ├── test_03_04_models_and_plots.py
    └── test_05_phase2_1hop_network.py
```

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1. Obtain a free OpenAlex API key ($1.00/day credit) at https://openalex.org/settings/api
export OPENALEX_API_KEY="your_key_here"

# 2. Phase 1 pipeline (~$0.065 in pilot mode)
python3 src/01_fetch_openalex.py
python3 src/02_extract_features.py
python3 src/03_run_its_models.py
python3 src/04_plot_figures.py

# 3. Phase 2 complete 1-hop citation network (~$0.05–$0.15)
python3 src/05_phase2_1hop_network.py --step all

# 4. Run unit tests & strict manuscript self-audit
python3 -m unittest discover -s tests -v
python3 src/audit_manuscript_ai_style.py
```

## Exact Numerical Reproduction (Frozen CC0 Snapshot)

Because the live OpenAlex API updates continuously as citation counts grow and records are merged, re-querying the live API on a later date will return slightly different counts than the December 16, 2026 pull. Because OpenAlex metadata are released under **CC0 (Public Domain)**, the frozen December 16, 2026 processed Parquet snapshot files required for exact numerical reproduction of Tables 1–5 and Figures 1–6 without an API key can be attached to GitHub Release `v1.1.0` (or Zenodo):
- `data/processed/works_features.parquet` (Phase 1, $N = 76,949$)
- `data/phase2/focal_cohort_1000_audited.parquet` (Phase 2, $N = 1,000$ matched focal articles)
- `data/phase2/focal_1000_oa_meta_v2.parquet` (open-access & venue metadata)
- `data/phase2/complete_1hop_edges_audited.parquet` (13,314 classified 1-hop edges)

## Data & Ethics Notice

All bibliographic metadata are retrieved from OpenAlex (CC0). Author and institution (ROR) identifiers are used strictly for anonymous graph-topology statistics; no individual scholar or research group is named or accused of misconduct.
