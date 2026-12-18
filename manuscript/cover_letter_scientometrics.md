# Cover Letter — *Scientometrics* (Springer Nature)

**Date:** December 19, 2026  
**To:** Editor-in-Chief, *Scientometrics*  
**From:** Koichi Yamane, Independent Researcher, Japan (ky.netch@gmail.com)  
**Subject:** Manuscript Submission — *Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences*

Dear Editor-in-Chief,

I am pleased to submit the original research article titled **"Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences"** for consideration in *Scientometrics*.

This manuscript addresses a central concern for quantitative science studies and research evaluation: whether short-horizon citation indicators (2–3 year windows used in journal impact factors and researcher assessments) remain valid signals of scientific substance in the era of large language models. While recent studies have tracked lexical shifts in biomedical and computational corpora, two questions vital to *Scientometrics* remain unresolved: (1) how adoption and post-2024 concealment lags unfold in non-computational social sciences where peer-review pipelines are longer and quantitative templates such as PLS-SEM are entrenched, and (2) whether stylistically formulaic manuscripts accumulate early citations via closed social cliques or via external search visibility.

Methodologically, the study addresses two major pitfalls in recent LLM scientometrics. First, to avoid the outcome-triggered treatment timing bias demonstrated by Renault et al. (2026), it estimates exogenous multi-group interrupted time series models across 76,949 OpenAlex works in Computer Science, Business and Marketing, and Sociology (2021–2026), alongside peer-reviewed journal-only models. Second, to overcome the $p^2$ subgraph sparsity of random bibliographic samples, it assembles a complete 1-hop incoming citation network (13,314 directed edges) and uncapped 2015–2026 career co-authorship histories (83,860 works) for 1,000 matched articles (500 pairs).

The results show clear cross-disciplinary diffusion and evasion lags alongside persistent syntactic copula decline across all three fields. Complete 1-hop network analysis refutes the naive closed-cartel hypothesis: conditional on entering the citation graph, High-Rhetoric articles receive nearly twice as many external citations as matched controls (mean 14.64 vs. 7.43; median 7.0 vs. 3.0; paired Wilcoxon $p = 1.03 \times 10^{-15}$), with external non-clique citers accounting for 82.9% of all incoming edges and 90.0% of the net citation gain, and no positive author-closure interaction across nine pair-clustered OLS, PPML, and within-pair fixed-effect specifications. Even after excluding 179 review and survey articles ($N = 821$) and jointly controlling for reference count, six-category open-access venue status, and generative-AI subject matter, pure surface rhetoric retains a statistically significant external citation premium ($+20.9\%$ per empirical standard deviation, $p = 0.0235$; $+53.8\%$ binary, $p = 0.0312$) with no effect on clique citations ($p = 0.9879$). These findings caution editors and evaluators that short-horizon citation counts can reward stylistic and bibliographic discoverability even without coordinated citation cartels.

**Required Editorial Declarations:**
- **Originality & Exclusivity:** This manuscript is original, has not been published previously, and is not under consideration by any other journal.
- **Preprint Disclosure:** A preprint version of this manuscript was submitted to MetaArXiv (OSF Preprints) on December 17, 2026, and is currently pending pre-moderation; a permanent DOI will be assigned upon moderator approval.
- **Publication Model:** I request publication under the **Subscription (traditional publishing / $0 APC)** model.
- **Open Science & Reproducibility:** All data derive from OpenAlex (CC0), and complete Python replication scripts, YAML lexicon configurations, audited output tables, unit tests, and date-fixed re-fetching via `src/01_fetch_openalex.py` (raw intermediate Parquet files are excluded from the repository) are openly archived at https://github.com/netch-git/ai-rhetoric-vs-substance (current release: `v0.9.0-pre-audit`, tag `v0.9.0`; formal `v1.0.0` release to follow preprint DOI assignment).
- **AI Use Transparency:** Research design, statistical verification, and primary-source reference verification were conducted by the author; LLM tools (Google Gemini) were used for Python pipeline scaffolding and English language editing, as disclosed in the Declarations section.

Thank you for your time and consideration. I look forward to your editorial response.

Sincerely,

**Koichi Yamane**  
Independent Researcher, Japan  
Email: ky.netch@gmail.com  
ORCID: https://orcid.org/0009-0007-8227-5727
