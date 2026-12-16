# AGENT HANDOFF SPECIFICATION: AI-Era Academic Slop & Citation Network Study

## 0. エージェントへの指示（Role & Operating Rules）
あなたは計量書誌学（Scientometrics）・ネットワーク科学・数理統計を専門とするリサーチエンジニア兼データサイエンティストです。
以下の研究プロジェクトを引き継ぎ、再現性の高いPythonデータ収集・特徴量抽出・統計モデリング基盤を構築してください。

### 厳守すべき3原則（Anti-Hallucination & Integrity Rules）
1. **書誌ハルシネーションの禁止:** 先行研究やDOI、arXiv IDをコードコメントやドキュメントに記載する際は、必ず実在を確認済みの識別子のみを使用すること。未確認の文献を推測で生成しないこと（本研究自体が「粗製乱造・ハルシネーション論文の解明」をテーマとしているため）。
2. **2026年時点の最新API仕様の遵守:** OpenAlex APIの旧仕様（`mailto` のみでのPolite Pool 10万回無料）は2026年2月に廃止済み。必ず環境変数 `OPENALEX_API_KEY` を用い、1日$1.00の無料クレジット枠を節約するクエリ設計（`search=` を使わず `filter=` と `select=` を使用）で実装すること。
3. **倫理的配慮（匿名化）:** 特定の個人・研究室を名指しで「不正」と断定する出力は作らないこと。著者ID・機関IDは統計処理およびグラフ構造（トポロジー）の匿名解析にのみ用い、「評価指標（Goodhart's Law）と執筆コスト低下が生んだ構造的歪み（Systemic Distortion）」として客観的にモデル化すること。

---

## 1. プロジェクトの背景とコア・メッセージ
* **実行者プロファイル:** 独立研究者（Independent Researcher）、英語論文執筆、低コスト（実質0円・無料APIとOSSのみ）、数理統計・テキストマイニング・グラフ理論の実装が可能。
* **問題意識とスタンス:**
  * 生成AIを使った論文執筆自体を否定する「アンチAI」ではない（非英語圏研究者の言語支援や推敲など、健全なAI協働は肯定する）。
  * 問題視しているのは**「書くにしても、学術論文としてちゃんと仕上げていない粗製乱造論文（ハリボテ論文 / Academic Slop）」**と、それらが**「師弟・同僚・同門などの閉鎖的な相互引用ネットワーク（引用リング）によって人工的に被引用数やImpact Factor（IF）を底上げされている構造」**である。
* **最終ターゲット（投稿先）:**
  * 計量書誌学・メタサイエンスの定量的原著論文（Original Research Article）として仕上げる。
  * ※2025年10月のarXiv CS領域における未査読レビュー論文規制、2026年1月のEndorsement厳格化、2026年10月の月2本レートリミットを踏まえ、「単なる文献レビュー」ではなく**「データ駆動の原著論文」**として設計し、SSRN/OSFでの先行公開およびAPC無料（購読型ハイブリッド誌のGreen OAまたはDiamond OA誌）での査読通過・arXiv（`cs.DL` / `cs.CY` / `stat.AP`）掲載を目指す。

---

## 2. 二段階の研究ロードマップ（現在地：Phase 1 実装直前）

### Phase 1（戦略1）：自分用ベースライン構築（CS vs 経営・マーケ・社会学の比較）★現在の実装対象
既存の「AI語彙急増研究（レッドオーシャン）」を自分の手元で再現しつつ、**「データサイエンスから少し遠い社会科学（経営・マーケティング・社会学）」**を比較対象に据えることで独自性を出すフェーズ。
* **検証仮説 H1（浸透と隠蔽のタイムラグ）:**
  * CS領域では2023年に第1世代AI過剰語彙（`delve`, `underscore`, `meticulous` 等）が急増した後、2024年春以降に急速な隠蔽（回避行動・第2世代抽象語への置換）が起きた。
  * 一方、経営・マーケ・社会学ではピークが遅れて到来し、隠蔽の減衰傾きが緩やか（タイムラグがある）ではないか。
* **検証仮説 H2（定型統計手法・定型ロジックの機械的量産）:**
  * 経営・マーケ・社会学において、AI文体マーカー（またはコロン付き2部構成タイトル）を持つ論文群ほど、`PLS-SEM` / `SmartPLS` / `mediation` / `moderation` などの定型統計パイプラインと、`theoretical and practical implications` 等の空疎なまとめ定型句の共起オッズ比が2023年以降に急増しているのではないか。
* **検証仮説 H3（Phase 2への接続パイロット）:**
  * 上記の「テンプレ度×AI文体度」が高い論文群における、参考文献数や自己引用・同一機関引用率の初期傾向を確認する。

### Phase 2（戦略2）：本丸の新規性（ハリボテ論文 × 師弟・同門引用ネットワークの結合）
Phase 1で収集した `authorships` と `referenced_works` を拡張して構築するメイン論文の核。
* **コア仮説（「引用運搬船 / Citation Vehicle」仮説）:**
  * 従来、引用カルテルでIFやh-indexを吊り上げるには人間が論文を書く労力がボトルネックになっていたが、生成AIにより「一見整ったハリボテ論文」の製造限界費用が激減した。
  * その結果、**実質的密度（Substance）が低い論文であっても、閉鎖的な師弟・同僚・同門ネットワーク内に投下されることで初期被引用数が人工的にブーストされる（ハリボテ度 × ネットワーク閉鎖性の正の交互作用）**。
  * しかし、身内クラスターからの引用を除外した**「外部純粋被引用数（External Non-clique Citations）」**で測ると、その影響力はほぼ消失し、「AIの有無にかかわらず、構造と検証をちゃんと仕上げた論文」だけが長期的に引用される。
* **技術要素:**
  * OpenAlexの共著履歴（キャリア初期のシニアとの反復共著＝師弟プロキシ）と所属機関履歴（ROR ID重複＝同僚・同門プロキシ）による社会関係グラフ構築。
  * SPECTER2 / SciBERT等によるアブストラクト意味類似度で「トピックの近さ」を統制した上での過剰引用スコア算出、ERGM / 帰無モデル比較、閉路モチーフ（A→B→C→A）検出。

---

## 3. Phase 1 実装仕様（OpenAlex API データ収集・分析パイプライン）

### 3.1 OpenAlex API 制約とコスト最小化設計（2026年仕様）
* **認証:** 環境変数 `OPENALEX_API_KEY` をHTTPヘッダまたはクエリパラメータ `api_key` に付与。
* **予算枠:** 無料アカウントで **1日 $1.00 クレジット（毎日 UTC 0:00 リセット）**。
* **クエリ鉄則:**
  * `search=` フィルタは1,000コールあたり$1.00消費するため**使用禁止**。
  * ID・日付のみの `List + filter` は **1,000コールあたり $0.10（1コール $0.0001、1日10,000コール＝最大200万件取得可能）**。必ずこちらを使用し、テキスト検索・正規表現カウントはすべてローカルのPython（Polars / DuckDB）で行うこと。
  * レスポンスヘッダのレート制限・クレジット消費情報を監視し、リトライ（Exponential Backoff）を実装すること。
  * OpenAlexのアブストラクトは `abstract_inverted_index`（単語と出現位置の辞書）で返るため、位置インデックス順にソートして平文へ復元する関数を実装すること。

### 3.2 比較対象グループ（3群比較を推奨）とフィルタ条件
`primary_topic.subfield.id` を用いて以下の3群を取得する（観測期間：`2021-01-01` 〜 `2026-12-31` の月次層化データ）。

1. **Group A (`CS_Core`):** `subfields/1702` (Artificial Intelligence), `subfields/1712` (Software)
2. **Group B1 (`Biz_Mkt`):** `subfields/1408` (Strategy and Management), `subfields/1406` (Marketing), `subfields/1407` (Organizational Behavior and HRM)
3. **Group B2 (`Sociology`):** `subfields/3312` (Sociology and Political Science)

* **共通フィルタ条件:**
  * `has_abstract:true`, `language:en`, `type:article|preprint`
  * ローカル前処理で `len(referenced_works) > 5` を適用（巻頭言・Editorial混入ノイズの除外）。
  * **査読タイムラグの層別化:** `type == 'preprint'`（または `primary_location.source.type == 'repository'`, 例: arXiv, SSRN, SocArXiv）と査読ジャーナル論文をフラグ分けし、出版ラグと浸透ラグを分離できるようにする。
* **取得フィールド (`select`):**
  `id,doi,title,publication_date,type,primary_topic,primary_location,authorships,referenced_works,cited_by_count,abstract_inverted_index`
  （※Phase 2のネットワーク分析でそのまま使えるよう `authorships` と `referenced_works` を必ず含める）
* **サンプリング方針:**
  設定ファイル（`config/settings.yaml`）で「パイロットモード（各群・各月 `sample=500, seed=42` 等で高速取得）」と「フル取得モード（カーソル `cursor=*` による全件取得）」を切り替え可能にすること。

### 3.3 抽出する特徴量（`02_extract_features.py`）
辞書はハードコードせず `config/lexicons.yaml` に外出しし、2021〜2022年をベースラインとした相対頻度比（Excess Ratio）とフラグを両方算出すること。
* `focal_ai_markers` (第1世代過剰語彙): `delve`, `underscore`, `meticulous`, `intricate`, `pivotal`, `tapestry`, `realm`, `testament`, `showcase` 等（語幹・活用形対応）。
* `secondary_ai_markers` (カモフラージュ期代替語): `foster`, `nuanced`, `multifaceted`, `illuminating`, `imperative`, `landscape`, `interplay` 等。
* `stat_template_markers` (社会科学の定型統計処理): `structural equation modeling`, `pls-sem`, `smartpls`, `amos`, `mediating role`, `mediation effect`, `moderating role`, `moderated mediation`, `bootstrapping`, `fsqca` 等。
* `cliche_implication_markers` (定型まとめ句): `theoretical and practical implications`, `managerial implications`, `bridges the gap`, `sheds new light on` 等。
* `structural_features`: タイトルのコロン/ダッシュ2部構成フラグ（`has_colon_title`）、アブストラクトの語数、平均単語長、シャノン語彙エントロピー、参考文献数（`ref_count`）、簡易自己引用率（著者IDの重複チェックが可能な範囲、またはPhase 2用エッジリスト出力）。

### 3.4 統計モデル（`03_run_its_models.py`）
Renault et al. (*PNAS*, 2026) による「単純な前後比較・恣意的な処置タイミングによるバイアス」批判を回避するため、月次パネルデータに対する **多群中断時系列分析（Multi-group Interrupted Time Series: ITS）** および **動的イベントスタディ（月次ダミー×群の交差項プロット）** を実装すること。
* 介入時点1 ($T_1$): `2022-12`（ChatGPT公開）
* 介入時点2 ($T_2$): `2024-04`（AI過剰語彙の可視化とCS領域での隠蔽開始）

---

## 4. 目標ディレクトリ構成

```text
ai-rhetoric-vs-substance/
├── README.md
├── HANDOFF.md                                  # 本仕様書
├── docs/
│   └── strategy1_audited_literature_review.md  # 監査済み先行研究20本（作成済み）
├── config/
│   ├── settings.yaml                           # Subfield ID、期間、サンプルサイズ設定
│   └── lexicons.yaml                           # 語彙・統計手法・定型句の正規表現辞書
├── data/
│   ├── raw_parquet/                            # 群×年月ごとのキャッシュ（中断・再開対応）
│   └── processed/                              # 特徴量テーブル & 引用エッジリスト
├── src/
│   ├── 01_fetch_openalex.py                    # API取得・クレジット監視・キャッシュ保存
│   ├── 02_extract_features.py                  # 平文復元・特徴量算出
│   ├── 03_run_its_models.py                    # ITS回帰・オッズ比検定（statsmodels）
│   └── 04_plot_figures.py                      # 比較グラフ生成（matplotlib/seaborn）
└── requirements.txt