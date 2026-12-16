# Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences

Replication package for:
**Koichi Yamane** (Independent Researcher, Japan). *Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences* (2026).

## Overview

This repository provides a reproducible, low-cost (free OpenAlex API + open-source Python) scientometric pipeline investigating:
1. **Phase 1 (Cross-disciplinary Baseline, $N = 76,949$ works, 2021–2026)**: Monthly stratified comparison of Computer Science (`CS_Core`), Business & Marketing (`Biz_Mkt`), and Sociology (`Sociology`) using Multi-Group Interrupted Time Series (Newey-West HAC), Quarterly Event Studies, and Co-occurrence Odds Ratios.
2. **Phase 2 (Complete 1-Hop Citation Network, $N = 1,000$ matched works, $13,314$ incoming citation edges, $83,860$ career-history works)**: Matched-pair evaluation of high-rhetoric (`high_slop`) vs. control articles separating closed-clique citations (self, mentor-mentee, co-author, same-institution/alumni) from external non-clique citations while controlling for abstract semantic similarity.

## Repository Structure

```text
ai-rhetoric-vs-substance/
├── CITATION.cff
├── LICENSE
├── README.md
├── requirements.txt
├── config/
│   ├── settings.yaml              # OpenAlex subfields, date range, pilot/full toggle
│   └── lexicons.yaml              # Externalized regex dictionaries (audited literature)
├── docs/
│   └── robustness_notes.md        # Pair-Clustered SE & 71-month sensitivity notes
├── scripts/
│   └── apply_submission_metadata.py # Stdlib CLI to inject email/ORCID/URL/DOI pre-submission
├── src/
│   ├── 01_fetch_openalex.py       # OpenAlex 2026 API fetcher (filter+select only, no search=)
│   ├── 02_extract_features.py     # Lexical, copula, template, structural features & Excess Ratios
│   ├── 03_run_its_models.py       # Multi-Group ITS (HAC), Event Study, H2 OR/Logit, H3 Pilot
│   ├── 04_plot_figures.py         # Phase 1 publication figures (Fig. 1–5, 300 DPI)
│   ├── 05_phase2_1hop_network.py  # Standalone Phase 2 CLI (select/fetch/classify/models/plot)
│   └── audit_manuscript_ai_style.py # Self-audit (lexicons, abstract cap, single-author voice, placeholders)
├── manuscript/
│   ├── manuscript_scientometrics.tex
│   ├── manuscript_scientometrics.docx
│   ├── references.bib
│   └── cover_letter_scientometrics.md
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

# 3. Phase 2 complete 1-hop citation network (~$0.05-$0.15)
python3 src/05_phase2_1hop_network.py --step all

# 4. Run unit tests
python3 -m unittest discover -s tests -v

# 5. Inject submission metadata (email, ORCID, GitHub/Zenodo URL, preprint DOI) & run strict audit
python3 scripts/apply_submission_metadata.py \
  --email "your.personal@example.org" \
  --orcid "0000-0000-0000-0000" \
  --repo-url "https://github.com/your-handle/ai-rhetoric-vs-substance" \
  --preprint-doi "https://doi.org/10.31235/osf.io/xxxxx"
python3 src/audit_manuscript_ai_style.py
```

## Data & Ethics Notice

All bibliographic metadata are retrieved from OpenAlex (CC0). Author and institution (ROR) identifiers are used strictly for anonymous graph-topology statistics; no individual scholar or research group is named or accused of misconduct.
