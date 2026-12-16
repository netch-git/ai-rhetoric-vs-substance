# Cover Letter — *Scientometrics* (Springer Nature)

**Date:** December 16, 2026
**To:** Editor-in-Chief, *Scientometrics*
**From:** Koichi Yamane, Independent Researcher, Japan (ky.netch@gmail.com)
**Subject:** Manuscript Submission — *Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences*

Dear Editor-in-Chief,

I am pleased to submit the original research article titled **"Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences"** for consideration in *Scientometrics*.

This manuscript directly addresses a core concern for quantitative science studies and research evaluation: whether short-horizon citation indicators (2–3 year windows used in journal impact factors and researcher assessments) remain valid signals of scientific substance in the era of large language models. While recent studies have tracked lexical shifts in biomedical and computational corpora, two questions central to *Scientometrics* remain unresolved: (1) how adoption and post-2024 concealment lags unfold in non-computational social sciences where peer-review pipelines are longer and quantitative templates such as PLS-SEM are entrenched, and (2) whether stylistically formulaic, low-entropy manuscripts accumulate early citations via closed social cliques or via external search visibility.

Methodologically, the study resolves two major pitfalls in recent LLM scientometrics. First, to avoid the outcome-triggered treatment timing bias demonstrated by Renault et al. (2026), it estimates exogenous multi-group interrupted time series models across 76,949 OpenAlex articles in Computer Science, Business and Marketing, and Sociology (2021–2026). Second, to overcome the $p^2$ subgraph sparsity of random bibliographic samples, it assembles a complete 1-hop incoming citation network (13,314 directed edges) and 2015–2026 career co-authorship histories (83,860 works) for 1,000 matched articles.

The results demonstrate clear cross-disciplinary diffusion and evasion lags alongside persistent syntactic copula decline across all three fields. Crucially, complete 1-hop network analysis refutes the naive closed-cartel hypothesis: conditional on receiving citations, High-Rhetoric articles receive roughly twice as many citations as matched controls, yet external non-clique citers account for 82.9% of all incoming edges and 90% of the mean citation surplus, with no positive closure interaction—a finding that holds under Poisson pseudo-maximum likelihood (PPML) count models (+51.7% to +71.3% external premium), after controlling for open-access status and reference count, after excluding 186 review and survey articles ($N = 814$), and when substituting continuous surface-rhetoric scores ($p = 0.0014$). These results caution editors and research evaluators that short-horizon citation counts can reward stylistic discoverability even without coordinated citation cartels.

**Required Editorial Declarations:**
- **Originality & Exclusivity:** This manuscript is original, has not been published previously, and is not under consideration by any other journal.
- **Preprint Disclosure:** A preprint version of this manuscript has been posted at {{PREPRINT_DOI}} in accordance with Springer Nature's preprint sharing policy.
- **Publication Model:** I request publication under the **Subscription (traditional publishing / $0 APC)** model.
- **Open Science & Reproducibility:** All data derive from OpenAlex (CC0), and complete Python replication scripts, YAML lexicon configurations, and unit tests are openly archived at https://github.com/netch-git/ai-rhetoric-vs-substance.
- **AI Use Transparency:** All research design, statistical verification, and primary-source reference verification were conducted by the author; LLM tools (Google Gemini) were used for Python pipeline scaffolding and English language editing, as disclosed in the manuscript's Declarations section.

Thank you for your time and consideration. I look forward to your editorial response.

Sincerely,

**Koichi Yamane**
Independent Researcher, Japan
Email: ky.netch@gmail.com
ORCID: https://orcid.org/0009-0007-8227-5727
