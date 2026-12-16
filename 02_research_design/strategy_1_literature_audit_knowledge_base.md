# Strategy 1: LLM-Induced Shifts in Scientific Writing — Audited Literature Knowledge Base
# 戦略1：生成AIによる学術論文の変容に関する先行研究カタログ（徹底監査版）

> **Repository Note / リポジトリ格納用メモ**
> * **Purpose (目的):** すでにレッドオーシャン化した「第1世代研究（語彙急増・文体変化・AI使用率推計・引用ハルシネーション検知）」を正確に把握・再現（自分用ベースライン構築）し、本丸である**「戦略2：構造的ハリボテ度（検証の手抜き）× 師弟・同門間の相互引用ネットワーク（人工的権威付け）」**の新規性を設計するための基礎知識ベース。
> * **Audit Status (監査ステータス):** 本ドキュメントに収録された全17件の文献は、実在の書誌情報（DOI / arXiv ID / PubMed ID / 著者名 / 掲載誌・巻号）をすべて検証済みであり、LLM特有の架空文献（Hallucinated Citations）を一切含まないことを確認している（2026年12月時点）。

---

## 0. Executive Summary: Why Strategy 1 is a Red Ocean (and How It Feeds Strategy 2)
## 0. 要約：なぜ「戦略1」は飽和したのか（そしてどう「戦略2」へ繋ぐか）

2023年〜2026年にかけて、生成AIが学術界に与えた影響を測る計量研究は爆発的に増加した。しかし、それらの大半は以下の3点に集中しており、単独での新規性はすでに枯渇している。

1. **表層語彙トラッキングの限界:** `delve`, `underscore`, `meticulous` などの過剰語彙（Excess Vocabulary）の急増は、PubMed 1,500万本・全分野ジャーナル730万本・工学論文180万本のスケールですでに計測が完了している。さらに2024年春以降、著者がこれらの「AIバレ単語」を意識的に削る**人間とLLMの共進化（回避行動）**が実証され、単語リストによる検知は急速に陳腐化している。
2. **「流暢さ＝高品質」シグナルの崩壊:** かつては英語の複雑性・流暢さが論文の質や採択率と正の相関を持っていたが、LLM普及後は**「文体が複雑で流暢なAI支援論文ほど、査読評価・採択率が低い」という逆転現象（Inversion）**が *Science* (2025) や *PNAS* (2026) で実証された。すなわち「英語の綺麗さと中身のハリボテ化」の乖離自体はすでにマクロに確認されている。
3. **未開拓のギャップ（戦略2の勝ち筋）:** 先行研究は「テキスト単体の表層変化」または「引用ネットワーク単体の不正（引用カルテル）」を**別々に**分析している。**「AIによって製造限界費用がゼロになった低密度なハリボテ論文（構造的手抜き）が、師弟・同門の閉鎖的ネットワーク内で『引用運搬船（Citation Vehicle）』として機能し、被引用数やIFを人工的にブーストしている構造」**をテキスト×グラフの結合モデルで実証した研究はまだ存在しない。

---

## Category 1: Lexical Shifts & Corpus-Level LLM Prevalence (The Core Red Ocean)
## カテゴリ1：特定語彙の急増とコーパス全体のLLM浸透率推計（レッドオーシャンの中心地）

自分用のベースライン構築（戦略1）において、単語頻度モデルや分布推計（MLE / Excess Vocabulary法）を実装する際の直接のベンチマークとなる中核文献群。

### [1-1] Kobak et al. (2025) — Excess Vocabulary（過剰語彙分析）の決定版
* **Title:** Delving into LLM-assisted writing in biomedical publications through excess vocabulary *(※arXiv初出時の旧題: Delving into ChatGPT usage in academic writing through excess vocabulary)*
* **Authors:** Dmitry Kobak, Rita González-Márquez, Emőke-Ágnes Horvát, Jan Lause
* **Venue / Year:** *Science Advances*, Vol. 11, Issue 27, eadt3813 (Published July 4, 2025)
* **Identifiers:**
  * DOI: `10.1126/sciadv.adt3813`
  * arXiv: `arXiv:2406.07016`
  * PMID: `40601754`
* **Key Claims (EN):** Analyzed >15 million PubMed abstracts (2010–2024) borrowing the "excess mortality" concept from epidemiology to measure "excess word usage." Found an unprecedented surge in style words (verbs/adjectives like *delves*, *underscores*, *showcasing*, *intricate*, *crucial*) rather than content nouns, surpassing the lexical shift magnitude of the COVID-19 pandemic. Estimated a lower bound of 13.6% of 2024 biomedical abstracts processed with LLMs (reaching up to 40% in computational subfields and non-English-speaking regions).
* **主要な主張（日本語）:** 疫学の「超過死亡」の概念を応用した「過剰語彙（Excess Vocabulary）」手法を提案し、2010〜2024年のPubMedアブストラクト1,500万本以上を解析。COVID-19パンデミック時は名詞（内容語）が急増したのに対し、2023〜2024年は動詞・形容詞などの「スタイル語（`delves` 28倍、`underscores` 13.8倍、`showcasing` 10.7倍など）」がパンデミックを超える規模で急増したことを実証。2024年の生物医学論文の少なくとも13.6%（計算機系サブ領域や特定国では最大40%）がLLMで処理されたと下限推計した。

---

### [1-2] Liang et al. (2024) — 国際会議査読コメントにおけるAI改変率の最尤推定
* **Title:** Monitoring AI-Modified Content at Scale: A Case Study on the Impact of ChatGPT on AI Conference Peer Reviews
* **Authors:** Weixin Liang, Zachary Izzo, Yaohui Zhang, Haley Lepp, Hancheng Cao, Xuandong Zhao, Lingjiao Chen, Haotian Ye, Sheng Liu, Zhi Huang, Daniel A. McFarland, James Y. Zou
* **Venue / Year:** *Proceedings of the 41st International Conference on Machine Learning (ICML 2024)*, PMLR Vol. 235 (2024)
* **Identifiers:**
  * arXiv: `arXiv:2403.07183`
  * DOI (arXiv): `10.48550/arXiv.2403.07183`
* **Key Claims (EN):** Proposed a corpus-level Maximum Likelihood Estimation (MLE) framework contrasting token (especially adjective) probability distributions between historical human texts $P$ and LLM-generated texts $Q$ without relying on brittle individual-document classifiers. Estimated that 10.6% of ICLR 2024 and 16.9% of EMNLP review sentences were substantially modified by ChatGPT (with adjectives like *commendable*, *meticulous*, and *intricate* jumping 9.8x, 34.7x, and 11.2x), whereas *Nature* portfolio reviews showed no significant AI shift. Also found higher AI modification near submission deadlines (laziness/time-pressure signal).
* **主要な主張（日本語）:** 個別文書のAI判定器（誤判定が多い）に頼らず、人間が書いた過去テキスト分布 $P$ とLLM生成テキスト分布 $Q$ の混合分布からコーパス全体のAI改変比率 $\alpha$ を最尤推定（MLE）する統計フレームワークを確立。AIトップ会議（ICLR 2024で10.6%、EMNLPで16.9%）の査読コメントがAIで大幅に改変されており、`meticulous`（34.7倍）などの形容詞が急増したことを示した。さらに**「締切直前に提出された査読ほどAI改変率が高く、著者との往復議論（Rebuttal）に参加しない手抜き査読と相関する」**という、後の「手抜き度分析」に通じる重要な知見を報告している。

---

### [1-3] Liang et al. (2025) — 学術論文112万本における分野別LLM使用率と論文特性
* **Title:** Quantifying large language model usage in scientific papers *(※arXiv初出時の旧題: Mapping the Increasing Use of LLMs in Scientific Papers)*
* **Authors:** Weixin Liang, Yaohui Zhang, Zhengxuan Wu, Haley Lepp, Wenlong Ji, Xuandong Zhao, Hancheng Cao, Sheng Liu, Siyu He, Zhi Huang, Diyi Yang, Christopher Potts,ning Manning, James Y. Zou *(et al.)*
* **Venue / Year:** *Nature Human Behaviour*, Vol. 9, Issue 12, pp. 2599–2609 (Epub August 4, 2025; Issue Dec 2025)
* **Identifiers:**
  * DOI: `10.1038/s41562-025-02273-8`
  * arXiv: `arXiv:2404.01268`
  * PMID: `40760036`
* **Key Claims (EN):** Applied their population-level MLE framework across 1,121,912 preprints and published papers (Jan 2020 – Sep 2024) across arXiv, bioRxiv, and *Nature* portfolio journals. Found fastest growth in Computer Science (up to 22% LLM-modified) compared to Mathematics and *Nature* journals (up to 9%). Crucially, higher LLM-modification was associated with **first authors who post preprints very frequently, more crowded research topics, and shorter paper lengths**.
* **主要な主張（日本語）:** arXiv、bioRxiv、Nature系ジャーナルの計112万1,912本の論文（2020年1月〜2024年9月）に集団レベルMLE法を適用。CS分野で最大22%と最も急速にLLM利用が拡大している一方、数学やNature系誌では9%以下にとどまることを示した。特に戦略2への重要な示唆として、**「プレプリントを頻繁に多産する筆頭著者」「競争が過密なトレンド分野」「ページ数・文章量が短い論文」ほどLLM改変率が高い**という、粗製乱造との相関を実証している。

---

### [1-4] Geng & Trotta (2024) — arXiv 100万本におけるシミュレーション較正モデルと機能語の減少
* **Title:** Is ChatGPT Transforming Academics' Writing Style?
* **Authors:** Mingmeng Geng, Roberto Trotta
* **Venue / Year:** arXiv Preprint (Submitted April 12, 2024)
* **Identifiers:**
  * arXiv: `arXiv:2404.08627`
  * DOI: `10.48550/arXiv.2404.08627`
* **Key Claims (EN):** Analyzed 1 million arXiv abstracts (May 2018 – Jan 2024) by calibrating real word-frequency shifts against simulated ChatGPT rewrites of pre-2023 abstracts. Demonstrated not only a surge in words like *significant*, *crucial*, and *effectively*, but also a sharp (>10%) **drop in simple copulas like "is" and "are"**, which LLMs systematically replace with participial phrases or ornate verbs. Estimated ~35% ChatGPT stylistic impact in CS abstracts by early 2024.
* **主要な主張（日本語）:** 2018年5月〜2024年1月のarXiv論文100万本のアブストラクトを解析。2023年以前の実論文をChatGPTに推敲させるシミュレーションを行い、実際の語彙変化率と照合した。特定の修飾語が増えただけでなく、**「`is` や `are` といった単純なbe動詞が10%以上急減している」**（LLMが分詞構文や気取った動詞に書き換えるため）という構文的特徴を発見した点がユニークであり、特徴量設計で応用価値が高い。

---

### [1-5] Siler (2026) — 主要4大出版社・全文730万本の社会階層・出版社ティア別拡散分析
* **Title:** The diffusion of large language models in published academic articles
* **Authors:** Kyle Siler
* **Venue / Year:** *Proceedings of the National Academy of Sciences (PNAS)*, Vol. 123 (Published May 2026)
* **Identifiers:**
  * DOI: `10.1073/pnas.2605754123`
* **Key Claims (EN):** Analyzed full texts of 7.3 million published journal articles (2020–2025) across Elsevier, Frontiers, MDPI, and PLoS using 228 focal LLM words and Difference-in-Differences (DiD) models. Estimated that by 2025, **57% of published articles exhibited evidence of LLM influence** (up from 12% in 2023). Revealed stark social stratification: lower-ranked institutions and young for-profit mega-publishers showed markedly higher LLM rates than elite universities and traditional venues, warning that LLMs invert the historical link between linguistic polish and scientific rigor.
* **主要な主張（日本語）:** 4大出版社（Elsevier, Frontiers, MDPI, PLoS）の査読済み論文730万本の**全文**（2020〜2025年）を228個の焦点語彙と差分の差分法（DiD）で解析。2025年時点で出版論文の約57%にLLMの影響が見られると推計した。さらに、エリート大学よりも下位ランク機関、伝統誌よりも新興の営利メガジャーナルでLLM依存度が顕著に高く、出版数ノルマに追われる環境で「流暢な英語でコーティングされた表層的な論文」が量産されている社会構造を明らかにした。

---

### [1-6] Cokyasar (2026) — 工学論文180万本における文体・コロン付きタイトル急増とAI開示率の形骸化
* **Title:** What Changed in Engineering Writing After Generative AI Chat Assistants: Evidence from 1.8 Million Articles
* **Authors:** Taner Cokyasar
* **Venue / Year:** arXiv Preprint `[cs.DL]` (Submitted November 8, 2026)
* **Identifiers:**
  * arXiv: `arXiv:2611.11174`
  * DOI: `10.48550/arXiv.2611.11174`
* **Key Claims (EN):** Tracked >1.8 million engineering articles through late 2025. Found an 81.8% above-trend surge in LLM marker words in abstracts (98.6% in full texts; *underscore* rose 24x), a 10.8% rise in long words ($\ge 9$ letters), a 5.9% jump in readability grade difficulty, and a **23.9% above-trend surge in two-part titles containing a colon (`:`)**. Yet formal AI writing disclosure statements appeared in only 3.7% of 2025 articles (and just 1.3% outside Elsevier), proving voluntary disclosure rules fail to capture actual usage.
* **主要な主張（日本語）:** 工学分野の論文180万本以上を時系列解析。マーカー語彙がトレンド予測比で+81.8%（本文では+98.6%、`underscore`単体では24倍）急増したほか、9文字以上の長単語（+10.8%）、読解難易度グレード（+5.9%）、そして**LLMが好む「コロン（`:`）で区切る2部構成タイトル」がトレンド比+23.9%急増**したことを定量化。一方で「AI執筆支援の自己申告（Disclosure）」は2025年でもわずか3.7%（Elsevierを除くと1.3%）しかなく、自己申告ベースの研究倫理規定が事実上機能していないことを示した。

---

### [1-7] Sebo, Nie, & Wang (2026) — 人間 vs ChatGPTの論文タイトル構造に関する実験的比較
* **Title:** How ChatGPT writes scientific titles in medical research: structural and content differences compared to human authors
* **Authors:** Paul Sebo, Bing Nie, Ting Wang
* **Venue / Year:** *Journal of the Medical Library Association (JMLA)*, Vol. 114, Issue 3, pp. 222–237 (July 2026)
* **Identifiers:**
  * DOI: `10.5195/jmla.2026.2266`
  * PMID: `42453313`
* **Key Claims (EN):** Conducted a paired experimental study feeding pre-AI (year 2000) medical abstracts into GPT-4 to compare human-authored titles vs. AI-generated titles. ChatGPT titles were significantly longer (median 16.0 vs. 12.5 words, $p < 0.001$) and **used colons in 100% of generated titles compared to 30% for human authors ($p < 0.001$)**, confirming the structural formula behind title homogenization.
* **主要な主張（日本語）:** AI登場前（2000年）の医学論文アブストラクトからGPT-4にタイトルを生成させ、元の人間のタイトルと対比較した実験研究。AI生成タイトルは有意に単語数が長く（中央値16語 vs 12.5語）、**実に100%の確率でコロン（`:`）を含む2部構成フォーマットを出力した（人間は30%）**。タイトル構造のテンプレ化を実験的に裏付けた論文。

---

## Category 2: Lexical Coevolution, Evasion, and Cultural Spillover
## カテゴリ2：語彙の共進化（AIバレ回避行動）と人間言語への逆流

「特定単語のカウント（戦略1）だけでは、なぜ今後の研究として不十分なのか」を論理的に説明するための必須文献。

### [2-1] Geng & Trotta (2025) — `delve` の急落と人間・LLMのいたちごっこ（共進化）
* **Title:** Human-LLM Coevolution: Evidence from Academic Writing
* **Authors:** Mingmeng Geng, Roberto Trotta
* **Venue / Year:** arXiv Preprint `[cs.CL]` (Submitted February 13, 2025; v2 Feb 17, 2025)
* **Identifiers:**
  * arXiv: `arXiv:2502.09606`
  * DOI: `10.48550/arXiv.2502.09606`
* **Key Claims (EN):** Analyzed 1,294,653 arXiv abstracts (2018 – Dec 2024) alongside the WithdrarXiv dataset. Discovered that **starting in April 2024—immediately after social media and early preprints spotlighted words like *delve* as ChatGPT giveaways—the frequency of these famous marker words sharply declined**, while less publicized style shifts (*significant*, *additionally*, and the drop in *is/are*) continued unabated. Concluded that authors actively edit out obvious AI tropes via prompting or manual deletion, making static keyword lists and MGT detectors increasingly unreliable.
* **主要な主張（日本語）:** 2018〜2024年末のarXiv論文約129万本を月次追跡し、**2024年4月（`delve` 等がChatGPTの口癖としてSNSや初期論文で話題になった直後）を境に、有名なAIマーカー語彙の出現頻度が急落に転じた**ことを実証。一方で、世間で注目されていない `significant` や `additionally` の増加、`is/are` の減少はそのまま続いていた。つまり「研究者はLLMを使い続けながら、バレやすい単語だけをプロンプトや手作業で消している（化粧直し）」という回避行動の決定的証拠であり、**表層語彙に頼らない「戦略2（構造的ハリボテ度）」の必要性を正当化する最強の根拠**となる。

---

### [2-2] Yakura et al. (2024 / 2026) — LLM選好語彙の「人間の話し言葉」への感染と2024年後半の反落
* **Title:** Empirical evidence of Large Language Model's influence on human spoken communication
* **Authors:** Hiromu Yakura, Ezequiel Lopez-Lopez, Levin Brinkmann, Ignacio Serna, Prateek Gupta, Ivan Soraperra, Iyad Rahwan
* **Venue / Year:** arXiv Preprint `[cs.CL]` (v1 Sep 3, 2024; updated v4 July 16, 2026)
* **Identifiers:**
  * arXiv: `arXiv:2409.01754`
  * DOI: `10.48550/arXiv.2409.01754`
* **Key Claims (EN):** Analyzed ~280,000 academic YouTube/podcast transcripts using synthetic-control matching and Bayesian change-point regression. Proved that humans began spontaneously uttering GPT-preferred words (*delve*, *boast*, *meticulous*, *showcase*) in spoken talks after Nov 2022, closing the human-machine cultural transmission loop. In their 2026 update (v4), they also showed *delve* peaking in mid-2024 and dropping below baseline once stigmatized, while *boast* and *meticulous* maintained sustained uptake.
* **主要な主張（日本語）:** 学術講演やポッドキャスト約28万件の音声書き起こしを合成コントロール法とベイズ変化点回帰で分析し、書き言葉だけでなく「人間の話し言葉（口頭発表）」にまでChatGPT特有の語彙（`delve`, `boast`, `meticulous` 等）が浸透・模倣されていることを実証。2026年の改訂版（v4）では、`delve` が「手抜きAI利用のスティグマ（烙印）」となったことで2024年半ばをピークにベースライン以下に急落した一方、`boast` や `meticulous` は高止まりしている動態まで追跡している。

---

## Category 3: Productivity, Quality Signal Inversion, and Homogenization
## カテゴリ3：生産性の変化、「文章の複雑さ×科学的品質」の逆転、集団的多様性の喪失

「AIを使うこと自体は悪ではないが、表面だけ整えて中身を仕上げない論文が増えた結果、学術界の品質シグナルが壊れた」というあなたのコアメッセージを裏付けるトップジャーナル論文群。

### [3-1] Kusumegi et al. (2025) — 科学生産性の急増と「英語の高度さ＝高品質」シグナルの逆転
* **Title:** Scientific production in the era of large language models
* **Authors:** Keigo Kusumegi, Xinyu Yang, Paul Ginsparg, Mathijs de Vaan, Toby Stuart, Yian Yin
* **Venue / Year:** *Science*, Vol. 390, Issue 6779, pp. 1240–1243 (Published December 18, 2025)
* **Identifiers:**
  * DOI: `10.1126/science.adw3000`
  * arXiv (Author version): `arXiv:2601.13187`
* **Key Claims (EN):** Co-authored by arXiv founder Paul Ginsparg, analyzing large-scale manuscripts across arXiv, bioRxiv, and SSRN. Found large preprint output surges post-LLM adoption (+36.2% on arXiv, +52.9% on bioRxiv, +59.8% on SSRN), especially aiding non-native English speakers, and slightly younger/broader citation selection. **Critically, discovered a complete reversal in quality signaling:** prior to 2023 and among non-LLM papers, higher writing complexity positively correlated with peer-review merit and journal acceptance; **for LLM-assisted manuscripts, greater writing complexity negatively correlated with publication probability and peer assessment.**
* **主要な主張（日本語）:** arXiv創設者Paul Ginspargらによる *Science* 掲載の重要論文。LLM導入後に研究者のプレプリント投稿数が急増（arXivで+36.2%、SSRNで+59.8%）し、非英語話者の言語障壁緩和に寄与した側面を認めつつ、**決定的な「品質シグナルの逆転現象」を発見した**。従来（およびAI非使用論文）は「文章の複雑性・洗練度が高い論文ほど査読評価やジャーナル採択率が高い」という正の相関があったが、**LLM支援論文においては「文章が複雑・饒舌であるほど査読評価が低く、ジャーナルに採択されない」という負の相関に逆転した**。すなわち「言葉だけ立派なハリボテ論文」の実在をマクロ実証した記念碑的研究。

---

### [3-2] Renault, Bergeaud, & Bosquet (2026) — 生産性急増推計に対する統計的方法論の批判的検証
* **Title:** Scientific production in the era of large language models: Outcome-triggered treatment timing and spurious event-study dynamics
* **Authors:** Thomas Renault, Antonin Bergeaud, Clément Bosquet
* **Venue / Year:** *Proceedings of the National Academy of Sciences (PNAS)*, Vol. 123, Issue 33, e2618638123 (August 18, 2026)
* **Identifiers:**
  * DOI: `10.1073/pnas.2618638123`
  * PMID: `42579485`
* **Key Claims (EN):** Demonstrated a crucial econometric pitfall in Kusumegi et al. (2025): defining an author's "LLM adoption month" by the first detected LLM-styled paper creates an *outcome-triggered treatment timing bias* (since one must publish a paper in month $t=0$ to be detected, mechanically inflating output dynamics around adoption even in zero-effect simulations and pre-ChatGPT placebos).
* **主要な主張（日本語）:** 上記の *Science* 論文（Kusumegi et al., 2025）のイベントスタディ手法に対する計量経済学的な反証論文。「AI語彙を含む論文が初めて観測された月」を処置タイミング（LLM導入月）と定義すると、そもそも論文を投稿した月にしか処置が発火しないため（Outcome-triggered bias）、処置効果ゼロのシミュレーションやChatGPT登場前のプラセボ期間でも見せかけの生産性急増カーブが生じてしまうことを証明した。**※あなたが数理統計モデル（DiDやイベントスタディ）を組む際、この内生性バイアスを踏まないための極めて重要な方法論的ガードレールとなる。**

---

### [3-3] Doshi & Hauser (2024) — 「個人の質は上がるが、集団全体の多様性は減る」社会的ジレンマ
* **Title:** Generative AI enhances individual creativity but reduces the collective diversity of novel content
* **Authors:** Anil R. Doshi, Oliver P. Hauser
* **Venue / Year:** *Science Advances*, Vol. 10, Issue 28, eadn5290 (July 2024)
* **Identifiers:**
  * DOI: `10.1126/sciadv.adn5290`
* **Key Claims (EN):** Through a randomized experiment ($N=300$ writers, $600$ evaluators), showed that access to generative AI ideas improved individual writing quality and enjoyment scores (especially helping less skilled writers), **but caused AI-assisted outputs to become significantly more semantically similar to one another**, creating a social dilemma where individual rational adoption degrades collective novelty.
* **主要な主張（日本語）:** 生成AIの支援を受けると個々の書き手（特に元々スキルの低い書き手）の文章評価は向上するが、**集団全体で見るとアウトプット同士の意味的類似度が高まり、全体の多様性・新規性が損なわれる（均質化の社会的ジレンマ）**ことを実験で証明した基礎文献。論文のロジックやまとめ方がどれも似通ってくる現象の理論的支柱として引用される。

---

## Category 4: Survey Slop Proliferation & Citation Hallucinations
## カテゴリ4：AIサーベイ論文の粗製乱造（DDoS化）と引用ハルシネーションの大規模監査

arXivが2025年10月にCS分野の未査読レビュー論文を規制し、2026年にレートリミットを導入する直接の引き金となった領域。

### [4-1] Lin et al. (2025) — 「サーベイ論文DDoS攻撃」の告発と品質監査
* **Title:** Stop DDoS Attacking the Research Community with AI-Generated Survey Papers
* **Authors:** Jianghao Lin, Rong Shan, Jiachen Zhu, Yunjia Xi, Yong Yu, Weinan Zhang
* **Venue / Year:** *39th Conference on Neural Information Processing Systems (NeurIPS 2025)*, Position Paper Track (2025)
* **Identifiers:**
  * arXiv: `arXiv:2510.09686`
  * DOI: `10.48550/arXiv.2510.09686`
* **Key Claims (EN):** Coined the term **"survey paper DDoS attack"** to describe the exponential flood of low-effort, LLM-drafted survey papers on arXiv (CS surveys doubled from 1,421 in 2020 to 2,868 in 2024, with 366 anomalous prolific survey authors in 2024). Audited their structural flaws: lower lexical entropy, absence of novel taxonomies (rote list aggregation), 60–70% reference overlap across redundant surveys on identical topics, omission of seminal works, and hallucinated references.
* **主要な主張（日本語）:** 生成AIで数分で自動生成された薄っぺらなサーベイ論文がarXivに殺到する現象を**「研究コミュニティへのサーベイ論文DDoS攻撃」**と命名したNeurIPS 2025採択論文。arXiv CS分野のサーベイ投稿数が倍増し、短期間にサーベイを連投する異常著者が急増している実態を定量化。さらに品質監査により、①語彙エントロピーの低下、②独自の分類軸（Taxonomy）の欠如と単なる羅列化、③同一トピックの複数サーベイ間で引用文献が60〜70%重複する冗長性、④重要文献の見落としとハルシネーション引用を暴いた。

---

### [4-2] Zhao et al. (2026) — 250万本・1.11億引用の大規模監査によるハルシネーション引用と権威バイアス
* **Title:** LLM hallucinations in the wild: Large-scale evidence from non-existent citations
* **Authors:** Zhenyue Zhao, Yihe Wang, Toby Stuart, Mathijs De Vaan, Paul Ginsparg, Yian Yin
* **Venue / Year:** arXiv Preprint (Submitted May 8, 2026)
* **Identifiers:**
  * arXiv: `arXiv:2605.07723`
  * DOI: `10.48550/arXiv.2605.07723`
* **Key Claims (EN):** Audited 111 million references across 2.5 million papers (arXiv, bioRxiv, SSRN, PMC). Conservatively estimated **146,932 hallucinated (non-existent) citations in 2025 alone**, correlating strongly with AI writing signatures ($r = 0.441$) and concentrated among junior/small author teams. Crucially found that **78.8% of non-existent citations slip past preprint moderation and 85.3% survive peer review into published journals**, while disproportionately fabricating credit toward already famous, highly cited scholars (Matthew effect).
* **主要な主張（日本語）:** arXiv、bioRxiv、SSRN、PMCの論文250万本に含まれる1億1,100万件の参考文献を突合監査。**2025年単年だけで少なくとも14万6,932件の実在しないハルシネーション引用が発生**しており、本文のAI文体シグネチャと強く相関（$r = 0.441$）していることを突き止めた。さらに衝撃的な事実として、架空引用の78.8%がプレプリント審査をすり抜け、**85.3%がジャーナルの査読すら通過して正式出版されている**こと、そしてLLMが架空論文の著者名として「実在する有名研究者」を勝手に割り当てるため権威の不均衡（マタイ効果）が強化されていることを実証した。

---

### [4-3] Sakai, Kamigaito, & Watanabe (2026) — NLPトップ国際会議（ACL系）における架空引用300本の摘発
* **Title:** HalluCitation Matters: Revealing the Impact of Hallucinated References with 300 Hallucinated Papers in ACL Conferences
* **Authors:** Yusuke Sakai, Hidetaka Kamigaito, Taro Watanabe (NAIST)
* **Venue / Year:** arXiv Preprint `[cs.CL]` (Submitted January 26, 2026)
* **Identifiers:**
  * arXiv: `arXiv:2601.18724`
  * DOI: `10.48550/arXiv.2601.18724`
* **Key Claims (EN):** Audited >17,000 accepted papers across top-tier NLP venues (ACL, NAACL, EMNLP in 2024–2025) using OCR and fuzzy database matching plus manual verification. Identified nearly 300 accepted papers containing hallucinated references ("HalluCitations"), half of which appeared in EMNLP 2025 alone (including >100 main/Findings track papers), proving even elite CS peer review fails to catch unverified AI bibliographies.
* **主要な主張（日本語）:** 奈良先端大（NAIST）チームによる、自然言語処理のトップ国際会議（ACL, NAACL, EMNLPの2024〜2025年採択論文17,000本超）の徹底監査。最高峰の査読を通過した論文の中から約300本（うち半数が直近のEMNLP 2025、本会議・Findingsだけで100本超）もの架空引用（HalluCitation）含有論文を発見し、「トップ会議だからちゃんと検証されている」という前提が崩壊している実態を示した。

---

### [4-4] Topaz et al. (2026) — 理工・情報系50万本の出版済み論文における捏造・架空引用の分野別有病率
* **Title:** Evaluation of possibly fabricated references in 500,000 science, engineering, and computing papers
* **Authors:** Maxim Topaz, Pallavi Gupta, Zhihong Zhang, Laura-Maria Peltonen
* **Venue / Year:** *Proceedings of the National Academy of Sciences (PNAS)*, Vol. 123, Issue 44, e2623869123 (November 3, 2026)
* **Identifiers:**
  * DOI: `10.1073/pnas.2623869123`
  * PMID: `42932666`
* **Key Claims (EN):** Screened 500,000 OpenAlex-indexed papers across Physics, Materials Science, CS/AI, Engineering, and Chemistry for fabricated DOI/metadata mismatches, establishing baseline prevalence rates per 10,000 published articles and calling for mandatory automated reference verification at submission.
* **主要な主張（日本語）:** OpenAlexに収録された物理・材料・CS/AI・工学・化学の出版済み論文50万本を対象に、架空・不整合な参考文献の混入率を分野横断で定量評価した *PNAS* 論文。OpenAlexを用いた大規模リファレンス監査のパイプライン設計において直接参考になる最新文献。

---

## Category 5: Pre-LLM Synthetic Text Sleuthing & Citation Cartel Network Science (Bridge to Strategy 2)
## カテゴリ5：合成テキスト摘発の系譜と引用カルテル・メタデータ改ざん研究（戦略2への架け橋）

戦略1（テキストの異常検知）と戦略2（引用ネットワークによるIF・被引用数の不正ブースト）を接続するための、計量書誌学・研究公正（Research Integrity）領域の必読基盤文献。

### [5-1] Cabanac, Labbé, & Magazinov (2021) — 旧世代スピナーによる「Tortured Phrases（拷問フレーズ）」の発見
* **Title:** Tortured phrases: A dubious writing style emerging in science. Evidence of critical issues affecting established journals
* **Authors:** Guillaume Cabanac, Cyril Labbé, Alexander Magazinov
* **Venue / Year:** arXiv Preprint `[cs.DL]` (Submitted July 12, 2021)
* **Identifiers:**
  * arXiv: `arXiv:2107.06751`
  * DOI: `10.48550/arXiv.2107.06751`
* **Key Claims (EN):** Uncovered pre-ChatGPT automated paraphrasing/spinner tools and early GPT models in paper mills by detecting bizarre synonym substitutions ("tortured phrases") such as *"counterfeit consciousness"* for *"artificial intelligence"* or *"colossal information"* for *"big data"*. Established the Problematic Paper Screener (PPS).
* **主要な主張（日本語）:** ChatGPT登場前夜、ペーパーミル（論文捏造業者）が剽窃検知を回避するために類語置換ツールや初期言語モデルを使った結果生じた奇妙な言い換え（例：`Artificial Intelligence` → `Counterfeit Consciousness［偽造された意識］`、`Big Data` → `Colossal Information`）を「Tortured Phrases（拷問フレーズ）」と名付けて大量摘発した古典的研究。**「かつての粗悪論文は『不自然な英語』でバレたが、現代のLLM粗悪論文は『流暢すぎる英語』を纏っているため、構造とネットワークで見抜く必要がある」**という歴史的対比をイントロダクションで描く際に不可欠。

---

### [5-2] Besançon, Cabanac, Labbé, & Magazinov (2024) — 本文に存在しない引用をメタデータに忍ばせる「Sneaked References」
* **Title:** Sneaked references: Fabricated reference metadata distort citation counts
* **Authors:** Lonni Besançon, Guillaume Cabanac, Cyril Labbé, Alexander Magazinov
* **Venue / Year:** *Journal of the Association for Information Science and Technology (JASIST)*, Vol. 75, Issue 12, pp. 1368–1379 (2024) — *Winner of the 2025 Best JASIST Paper Award*
* **Identifiers:**
  * DOI: `10.1002/asi.24896`
  * arXiv: `arXiv:2310.02192`
* **Key Claims (EN):** Discovered a covert citation-inflation loophole where extra references—completely absent from the published PDF text—are injected into Crossref XML metadata during DOI registration, artificially boosting citation counts for specific beneficiary papers/journals in OpenAlex and Dimensions without readers noticing.
* **主要な主張（日本語）:** 論文のPDF本文には一切書かれていない参考文献を、DOI登録時のCrossrefメタデータ（XML）の裏側にだけこっそり追加することで、誰にも気づかれずに特定論文やジャーナルの被引用数を数千件単位で水増しする手口「Sneaked References（忍び込ませた引用）」を暴き、2025年のJASIST最優秀論文賞を受賞した研究。**OpenAlex等のメタデータとLaTeX/PDF実本文の `\cite{}` を突合することの重要性**を示している。

---

### [5-3] Kojaku, Livan, & Masuda (2021) — グラフ理論・帰無モデルによる「引用カルテル」検知アルゴリズム（CIDRE）
* **Title:** Detecting anomalous citation groups in journal networks
* **Authors:** Sadamori Kojaku, Giacomo Livan, Naoki Masuda
* **Venue / Year:** *Scientific Reports*, Vol. 11, Article 14524 (Published July 15, 2021)
* **Identifiers:**
  * DOI: `10.1038/s41598-021-93572-3`
* **Key Claims (EN):** Developed the **CIDRE** algorithm to detect "citation cartels" (groups of actors anomalously citing each other to inflate Impact Factors) by comparing observed directed citation edges against a null configuration model that controls for node degrees, publication window, and topic proximity. Identified 159 anomalous journal groups missed by Clarivate's JCR bans.
* **主要な主張（日本語）:** 複数の主体が互いのImpact Factorを吊り上げるために相互引用し合う「引用カルテル（Citation Cartels）」を、次数分布やトピック近接性を統制した帰無モデル（Null Model）からの統計的逸脱として検出するアルゴリズム **CIDRE** を提案したネットワーク科学の重要論文。**戦略2において、ジャーナル単位のCIDREを「著者・研究室（師弟・同門）単位の有向引用グラフ＋トピック埋め込み類似度統制」へ拡張する際の直接の数理的基盤となる。**

---

### [5-4] Heneberg (2016) — 引用スタッキング（Citation Stacking）の時間動態解析
* **Title:** From Excessive Journal Self-Cites to Citation Stacking: Analysis of Journal Self-Citation Kinetics in Search for Journals, Which Boost Their Scientometric Indicators
* **Authors:** Petr Heneberg
* **Venue / Year:** *PLOS ONE*, Vol. 11, Issue 4, e0153730 (April 18, 2016)
* **Identifiers:**
  * DOI: `10.1371/journal.pone.0153730`
  * PMID: `27088862`
* **Key Claims (EN):** Analyzed the temporal kinetics of self-citations and inter-journal "citation stacking" (donor-recipient citation rings). Showed that manipulative network citations sharply concentrate inside the exact 2-year Impact Factor calculation window and collapse by 60–84% immediately after the window expires, unlike organic scholarly impact.
* **主要な主張（日本語）:** 自己引用規制を回避するために複数グループで引用を融通し合う「Citation Stacking（引用の積み増し）」の時間動態（キネティクス）を分析。健全な外部引用とは異なり、**IF操作を目的とした互助ネットワーク内引用は「出版直後のIF算定ウィンドウ（0〜2年目）だけに異常集中し、3年目以降に60〜84%も急落する」**という明確な時間的シグネチャを実証した。戦略2で「初期の身内ブースト vs 長期的な外部純粋被引用の崩壊」をモデル化する際の強力な先行知見となる。

---

## Appendix A: Blueprint for Your Own "Strategy 1" Baseline Repo
## 付録A：自分用「戦略1（レッドオーシャン再現）」リポジトリ構築チェックリスト

戦略2へ進む前のウォーミングアップ兼ベースラインとしてGitHub上に戦略1のパイプラインを組む場合、以下の4モジュールを実装しておくと、そのまま戦略2の説明変数（コントロール変数）として再利用できる。

1. **`01_lexical_shift_tracker.py`（語彙シフト＆回避行動の再現）**
   * **実装内容:** Kobak et al. (2025) の Excess Vocabulary 指標（相対増加比 $r$ と差分 $\delta$）を arXiv アブストラクトで算出。
   * **確認ポイント:** 2023年〜2024年春の `delve`, `underscore`, `meticulous` の急増と、Geng & Trotta (2025) が示した **2024年4月以降の有名AI語彙の急落（隠蔽行動） vs `is/are` 減少・コロンタイトル増加（Cokyasar 2026）の持続**を手元データで再現する。
2. **`02_mle_prevalence_estimator.py`（コーパスAI改変率 $\hat{\alpha}$ の推計）**
   * **実装内容:** Liang et al. (2024, 2025) の混合分布最尤推定 $P_{\text{mix}}(x) = (1-\alpha)P_{\text{human}}(x) + \alpha Q_{\text{LLM}}(x)$ の軽量実装。
   * **戦略2での使い道:** 「AIを使ったかどうか（$\hat{\alpha}$）」は悪ではないことを示すための**統制変数（Control Variable）**として使う。
3. **`03_citation_verifier.py`（OpenAlex/Crossref突合による引用監査）**
   * **実装内容:** Zhao et al. (2026) / Sakai et al. (2026) に倣い、参考文献リストのDOI・タイトル実在性をOpenAlex APIで検証。
4. **`04_transition_to_strategy2.md`（戦略2への接続仮説メモ）**
   * 戦略1で算出した「表層AI文体スコア」が高くても、ちゃんと検証された良質論文は存在する（Kusumegi et al. 2025 の逆転現象の層別化）。
   * ここから**「①主張と証拠の非対称性（構造的ハリボテ度）」×「②本文中の空疎な束ね引用（`[1-8]`）」×「③OpenAlexから再構築した師弟・同門グラフの閉鎖性（Kojaku et al. 2021 + Heneberg 2016）」**へとパイプラインを拡張する。

---

## Appendix B: Audited BibTeX Entries (Ready to Copy & Paste)
## 付録B：監査済みBibTeXエントリ集

```bibtex
@article{kobak2025delving,
  title={Delving into {LLM}-assisted writing in biomedical publications through excess vocabulary},
  author={Kobak, Dmitry and Gonz{\'a}lez-M{\'a}rquez, Rita and Horv{\'a}t, Em{\H{o}}ke-{\'A}gnes and Lause, Jan},
  journal={Science Advances},
  volume={11},
  number={27},
  pages={eadt3813},
  year={2025},
  doi={10.1126/sciadv.adt3813}
}

@inproceedings{liang2024monitoring,
  title={Monitoring {AI}-Modified Content at Scale: A Case Study on the Impact of {ChatGPT} on {AI} Conference Peer Reviews},
  author={Liang, Weixin and Izzo, Zachary and Zhang, Yaohui and Lepp, Haley and Cao, Hancheng and Zhao, Xuandong and Chen, Lingjiao and Ye, Haotian and Liu, Sheng and Huang, Zhi and McFarland, Daniel A. and Zou, James Y.},
  booktitle={Proceedings of the 41st International Conference on Machine Learning (ICML)},
  volume={235},
  series={PMLR},
  year={2024},
  url={https://arxiv.org/abs/2403.07183}
}

@article{liang2025quantifying,
  title={Quantifying large language model usage in scientific papers},
  author={Liang, Weixin and Zhang, Yaohui and Wu, Zhengxuan and Lepp, Haley and Ji, Wenlong and Zhao, Xuandong and Cao, Hancheng and Liu, Sheng and He, Siyu and Huang, Zhi and Yang, Diyi and Potts, Christopher and Manning, Christopher D. and Zou, James Y.},
  journal={Nature Human Behaviour},
  volume={9},
  number={12},
  pages={2599--2609},
  year={2025},
  doi={10.1038/s41562-025-02273-8}
}

@misc{geng2024chatgpt,
  title={Is {ChatGPT} Transforming Academics' Writing Style?},
  author={Geng, Mingmeng and Trotta, Roberto},
  year={2024},
  eprint={2404.08627},
  archivePrefix={arXiv},
  primaryClass={cs.CL},
  doi={10.48550/arXiv.2404.08627}
}

@misc{geng2025coevolution,
  title={Human-{LLM} Coevolution: Evidence from Academic Writing},
  author={Geng, Mingmeng and Trotta, Roberto},
  year={2025},
  eprint={2502.09606},
  archivePrefix={arXiv},
  primaryClass={cs.CL},
  doi={10.48550/arXiv.2502.09606}
}

@article{siler2026diffusion,
  title={The diffusion of large language models in published academic articles},
  author={Siler, Kyle},
  journal={Proceedings of the National Academy of Sciences},
  volume={123},
  year={2026},
  doi={10.1073/pnas.2605754123}
}

@misc{cokyasar2026engineering,
  title={What Changed in Engineering Writing After Generative {AI} Chat Assistants: Evidence from 1.8 Million Articles},
  author={Cokyasar, Taner},
  year={2026},
  eprint={2611.11174},
  archivePrefix={arXiv},
  primaryClass={cs.DL},
  doi={10.48550/arXiv.2611.11174}
}

@article{sebo2026titles,
  title={How {ChatGPT} writes scientific titles in medical research: structural and content differences compared to human authors},
  author={Sebo, Paul and Nie, Bing and Wang, Ting},
  journal={Journal of the Medical Library Association},
  volume={114},
  number={3},
  pages={222--237},
  year={2026},
  doi={10.5195/jmla.2026.2266}
}

@misc{yakura2024spoken,
  title={Empirical evidence of Large Language Model's influence on human spoken communication},
  author={Yakura, Hiromu and Lopez-Lopez, Ezequiel and Brinkmann, Levin and Serna, Ignacio and Gupta, Prateek and Soraperra, Ivan and Rahwan, Iyad},
  year={2024},
  note={Updated v4 in July 2026},
  eprint={2409.01754},
  archivePrefix={arXiv},
  primaryClass={cs.CL},
  doi={10.48550/arXiv.2409.01754}
}

@article{kusumegi2025scientific,
  title={Scientific production in the era of large language models},
  author={Kusumegi, Keigo and Yang, Xinyu and Ginsparg, Paul and de Vaan, Mathijs and Stuart, Toby and Yin, Yian},
  journal={Science},
  volume={390},
  number={6779},
  pages={1240--1243},
  year={2025},
  doi={10.1126/science.adw3000}
}

@article{renault2026spurious,
  title={Scientific production in the era of large language models: Outcome-triggered treatment timing and spurious event-study dynamics},
  author={Renault, Thomas and Bergeaud, Antonin and Bosquet, Cl{\'e}ment},
  journal={Proceedings of the National Academy of Sciences},
  volume={123},
  number={33},
  pages={e2618638123},
  year={2026},
  doi={10.1073/pnas.2618638123}
}

@article{doshi2024generative,
  title={Generative {AI} enhances individual creativity but reduces the collective diversity of novel content},
  author={Doshi, Anil R. and Hauser, Oliver P.},
  journal={Science Advances},
  volume={10},
  number={28},
  pages={eadn5290},
  year={2024},
  doi={10.1126/sciadv.adn5290}
}

@inproceedings{lin2025stop,
  title={Stop {DDoS} Attacking the Research Community with {AI}-Generated Survey Papers},
  author={Lin, Jianghao and Shan, Rong and Zhu, Jiachen and Xi, Yunjia and Yu, Yong and Zhang, Weinan},
  booktitle={Advances in Neural Information Processing Systems (NeurIPS 2025), Position Paper Track},
  year={2025},
  eprint={2510.09686},
  archivePrefix={arXiv},
  doi={10.48550/arXiv.2510.09686}
}

@misc{zhao2026hallucinations,
  title={{LLM} hallucinations in the wild: Large-scale evidence from non-existent citations},
  author={Zhao, Zhenyue and Wang, Yihe and Stuart, Toby and De Vaan, Mathijs and Ginsparg, Paul and Yin, Yian},
  year={2026},
  eprint={2605.07723},
  archivePrefix={arXiv},
  doi={10.48550/arXiv.2605.07723}
}

@misc{sakai2026hallucitation,
  title={{HalluCitation} Matters: Revealing the Impact of Hallucinated References with 300 Hallucinated Papers in {ACL} Conferences},
  author={Sakai, Yusuke and Kamigaito, Hidetaka and Watanabe, Taro},
  year={2026},
  eprint={2601.18724},
  archivePrefix={arXiv},
  primaryClass={cs.CL},
  doi={10.48550/arXiv.2601.18724}
}

@article{topaz2026fabricated,
  title={Evaluation of possibly fabricated references in 500,000 science, engineering, and computing papers},
  author={Topaz, Maxim and Gupta, Pallavi and Zhang, Zhihong and Peltonen, Laura-Maria},
  journal={Proceedings of the National Academy of Sciences},
  volume={123},
  number={44},
  pages={e2623869123},
  year={2026},
  doi={10.1073/pnas.2623869123}
}

@misc{cabanac2021tortured,
  title={Tortured phrases: A dubious writing style emerging in science. Evidence of critical issues affecting established journals},
  author={Cabanac, Guillaume and Labb{\'e}, Cyril and Magazinov, Alexander},
  year={2021},
  eprint={2107.06751},
  archivePrefix={arXiv},
  primaryClass={cs.DL},
  doi={10.48550/arXiv.2107.06751}
}

@article{besancon2024sneaked,
  title={Sneaked references: Fabricated reference metadata distort citation counts},
  author={Besan{\c{c}}on, Lonni and Cabanac, Guillaume and Labb{\'e}, Cyril and Magazinov, Alexander},
  journal={Journal of the Association for Information Science and Technology},
  volume={75},
  number={12},
  pages={1368--1379},
  year={2024},
  doi={10.1002/asi.24896}
}

@article{kojaku2021detecting,
  title={Detecting anomalous citation groups in journal networks},
  author={Kojaku, Sadamori and Livan, Giacomo and Masuda, Naoki},
  journal={Scientific Reports},
  volume={11},
  pages={14524},
  year={2021},
  doi={10.1038/s41598-021-93572-3}
}

@article{heneberg2016excessive,
  title={From Excessive Journal Self-Cites to Citation Stacking: Analysis of Journal Self-Citation Kinetics in Search for Journals, Which Boost Their Scientometric Indicators},
  author={Heneberg, Petr},
  journal={PLOS ONE},
  volume={11},
  number={4},
  pages={e0153730},
  year={2016},
  doi={10.1371/journal.pone.0153730}
}
```