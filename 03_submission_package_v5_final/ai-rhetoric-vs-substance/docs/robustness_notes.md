# Supplementary Robustness & Reviewer Defense Notes

This note documents two pre-emptive sensitivity checks recommended for *Scientometrics* peer review:

1. **Pair-Clustered Standard Errors (`pair_id`, 500 matched clusters)**:
   - `src/05_phase2_1hop_network.py --step models` automatically estimates both HC3 heteroskedasticity-robust standard errors (`data/phase2/table5_regressions.csv`) and matched-pair cluster-robust standard errors (`cov_type="cluster", cov_kwds={"groups": df["pair_id"]}` → `data/phase2/table5_pair_clustered_robustness.csv`) across all four specifications (OLS & PPML × Full $N=1,000$ & Review-Excluded $N=821$).

2. **Partial Final-Month Sensitivity (Excluding December 2026)**:
   - Because raw OpenAlex records were extracted on December 16, 2026, month 72 (`2026-12`) reflects partial-month coverage. Re-running `src/03_run_its_models.py` on the 71 complete months (`2021-01` through `2026-11`) provides an immediate check that Table 2's $\beta_3$ ($T_1$) and $\beta_5$ ($T_2$) slope signs and significance levels remain invariant to partial-month truncation.
