# Supplementary Robustness & Reviewer Defense Notes

This note documents the pre-emptive sensitivity checks implemented in the replication package for *Scientometrics* peer review:

1. **Nine Phase 2 Regression Specifications & Pair-Clustered Standard Errors (`pair_id`, 500 matched clusters)**:
   - `src/05_phase2_1hop_network.py --step models` estimates both matched-pair cluster-robust standard errors (`cov_type="cluster", cov_kwds={"groups": df["pair_id"]}`) and HC3 heteroskedasticity-robust standard errors across OLS ($\log(1 + y)$), Poisson pseudo-maximum likelihood (PPML), and within-pair fixed-effect specifications ($N = 676$ complete non-review pairs).
   - Across the full matched cohort ($N = 1,000$) and the review/survey/meta-analysis-excluded cohort ($N = 821$, excluding 179 unified title/abstract matches), external non-clique citations drive $90.0\%$ of the net citation difference with no positive interaction between rhetoric and first/last-author career closure (`author_closure_fl`).

2. **Pure Surface-Rhetoric Decomposition, Six-Category OA Status, and Generative-AI Topic Controls**:
   - Replacing the composite cohort indicator with `surface_rhetoric_z` (five surface features containing zero reference-count or Shannon entropy input; empirical $\text{SD} = 0.6759$ in $N = 821$) or binary `is_pure_surface_high` isolates surface framing from bibliography expansion ($\log(1 + \text{ref\_count})$).
   - Jointly replacing binary `is_oa` with six-category `open_access.oa_status` fixed effects (`diamond`, `gold`, `hybrid`, `green`, `bronze`, `closed`) and controlling for generative-AI/LLM subject matter preserves the external surface-rhetoric premium ($+20.9\%$ per empirical SD, $p = 0.0235$; $+53.8\%$ binary, $p = 0.0312$) with zero clique-citation effect ($p = 0.9879$).

3. **Peer-Reviewed Journal-Only ITS & Partial Final-Month Sensitivity (`T = 71` through November 2026)**:
   - Re-estimating `src/03_run_its_models.py` strictly on peer-reviewed journal articles (excluding preprints) preserves the cross-disciplinary ordering of post-$T_1$ adoption (`CS_Core` $+1.04$, `Biz_Mkt` $+1.01$, `Sociology` $+0.58$ pp/mo) and post-$T_2$ reversal ($-1.61$, $-1.35$, $-0.84$ pp/mo; all $p < 0.0001$).
   - Excluding partial December 2026 (extracted December 16, 2026; retaining $T = 71$ complete months `2021-01` through `2026-11`) yields virtually identical post-$T_2$ focal AI marker slopes ($-1.6858$, $-1.3562$, and $-0.8545$ pp/mo; all $p < 0.0001$).

4. **Temporal Lag Accounting in Heneberg Kinetics (`audited_outputs/tables/phase2_heneberg_kinetics_audited.csv`)**:
   - The three non-negative post-publication citation lag bins (`0-12m`, `13-24m`, `25m+`) cover $n = 13,095$ incoming edges ($4,595$ Control + $8,500$ High-Rhetoric); the remaining $219$ edges ($1.64\%$ of $13,314$ total 1-hop edges) represent pre-publication citations to earlier preprint versions (negative publication-date lag).
