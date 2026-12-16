# 査読結果通知および投稿前最終確認レター（第2回再監査報告）

**対象誌**: *Scientometrics* (Springer Nature)  
**論文題目**: Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences  
**対象原稿**: `manuscript_scientometrics_v2.docx`（改訂版 v2）  
**著者**: Koichi Yamane 殿  
**監査担当**: Reviewer #2（Carbon 最終ゲート監査）  
**日付**: 2026年12月16日  
**総合判定**: **Minor Revision（表の欠落2行補完および組版クリーンアップ後に投稿可能な水準 / Conditional GO）**  
**改訂後スコア**: **91 / 100**（前回 v1: 75 / 100 から +16点）

---

## 拝啓（総評）

Koichi Yamane 殿

改訂版原稿 `manuscript_scientometrics_v2.docx` を精読し、前回（第1回監査）で指摘した全9項目の修正状況ならびに新たに追加されたロバストネス検証（レビュー・サーベイ論文除外 $N=821$ および PPML カウント回帰）の実測値照合を実施いたしました。

結論から申し上げますと、本改訂は非常に水準が高く、前回 Major Revision の主因であった方法論上の懸念（ジャンル交絡および対数線形 OLS の歪み）、条件付き被引用の解釈範囲、数値表記の不統一、単著主語の統一、ならびに文体上の AI マーカー残存をほぼ完璧に解消しています。**Python パイプラインの再実行や追加データ取得は一切不要です。**

一方で、新たに組まれた **Table 5 における主効果2行の転記漏れ**、**Word（`.docx`）本文中に文字列として露出した生 LaTeX 数式コマンド**、および **周辺有意（$p = 0.0800$）となった交差項に対する本文表現の微調整** など、投稿ボタンを押す前に手元の原稿上で30分ほどで修正できる軽微な項目が残っております。

以下に全6項目の監査詳細と、OSF Preprints 公開および *Scientometrics* 本投稿に向けた最終チェックリストをご報告いたします。

---

## 1. 前回指摘9項目の解消確認（Resolution Matrix）

前回の指摘事項に対する v2 原稿での解消状況は以下の通りです。

| # | 前回指摘項目 | 判定 | v2 原稿での確認結果 |
| :--- | :--- | :---: | :--- |
| ① | 企業ドメインメールの除去 | **解消済** | 所属は `Independent Researcher, Japan`、連絡先は個人メール用プレースホルダへ置換され、企業ドメインの残存はゼロです。 |
| ② | Abstract 250語以内への適合 | **解消済** | 空白区切りで **225語**（ダッシュ分割でも232語）に収まっており、*Scientometrics* の250語上限を満たしています。 |
| ③ | 単著主語の徹底（`we` / `our` 排除） | **解消済** | 全文検査で一人称複数（`we`, `our`, `us`, `ours`）および一人称単数（`I`, `my`）の混入は **0件** です（`this study`・受動態・`the author` に完全統一）。 |
| ④ | `88%` → `82.9%` / `90%` と $p < 10^{-11}$ 統一 | **一部残存** | 旧数値 `88%` は完全撤去され、エッジ比率 `82.9%`（11,033 / 13,314）と純増寄与率 `90%`（7.21 / 8.01）が全箇所で正確に書き分けられています。ただし `.docx` 本文中に `10^{-11}` が生 LaTeX 文字列のまま露出しているため上付き整形が必要です。 |
| ⑤ | H3 3群結果の Section 3.2 移設 | **解消済** | Section 3.2 見出しに統合され、第2段落に3群すべての参考文献数（Biz_Mkt `48.79 vs. 23.54`、CS_Core `44.59 vs. 31.34`、Sociology `45.06 vs. 31.36`）が明記されました。 |
| ⑥ | Yakura et al. (2024) の APA 整形 | **一部残存** | 全7名の著者名展開と DOI 付与は完了しています。ただし `(v4, updated July 2026)` の注記と年号 `2024` の整合、および同文献リスト内の `Liang et al. (2024, 2025)` における APA 第7版省略規則違反（`... &`）が残っています。 |
| ⑦ | 隠れた AI 構文7箇所の解消 | **解消済** | 著者の地の文から第1・第2世代マーカー語彙（`delve`, `underscore`, `pivotal`, `crucial`, `nuanced`, `multifaceted`, `landscape`, `interplay` 等）が一掃され、測定辞書の定義箇所のみに限定されています。 |
| ⑧ | ゼロ切断の条件付き解釈と出版ラグ明記 | **解消済** | Section 2.1 に出版日ベースであることと査読期間・収録ラグが明記され、Phase 2 も Abstract・2.4・3.3・4 のすべてで `Conditional on receiving (at least one) citation(s)` と条件付き解釈が徹底されています。 |
| ⑨ | レビュー除外＋PPML ロバストネス反映 | **一部残存** | 実測値は正確に反映されていますが、**Table 5 の Excl. Reviews 2パネルで `author_closure` 主効果行が抜けており**、また `p = 0.0800` の交差項を本文で一律に null と断定している点のみ微修正が必要です。 |

---

## 2. Table 5 および本文の数値 100% 照合・検算結果

ご提示いただいた実測値（Cell 20 Ground-Truth）と v2 原稿の本文・Table 5 を全セル突合しました。**記載されている数値に転記ミスや丸め誤差は1箇所もありませんでした。** また、Table 1〜4 の内部整合性（Phase 1 総数 $29,301 + 24,330 + 23,318 = 76,949$、コピュラ減少率 $-36.8\%, -33.5\%, -23.9\%$、および Table 4 の群別平均から逆算した総エッジ数 $13,314$ 本）も端数なく一致しています。

ただし、Table 5 と本文の対応について以下の **3点** を修正してください。

### (1) Table 5 における `author_closure` 主効果2行の欠落（必須修正）
Table 5 では `Full (N=1,000)` の OLS・PPML 両パネルが4行構成（`is_high_slop`, `author_closure`, `high_slop × closure`, `mean_cos_sim`）であるのに対し、`Excl. Reviews (N=821)` の OLS・PPML 両パネルのみ `author_closure` の主効果行が脱落して3行になっています。交差項を含む回帰表で主効果行が抜けると定式化ミスを疑われるため、特に External が5%有意（$p = 0.0302$）である PPML を含め、以下の2行を必ず補完してください。

* **OLS, Excl. Reviews ($N=821$) の2行目に追加**:
  * `author_closure` | Clique: `+0.2892` ($p = 0.0957$) | External: `+0.3216` ($p = 0.1517$)
* **PPML, Excl. Reviews ($N=821$) の2行目に追加**:
  * `author_closure` | Clique: `+0.8553` ($p = 0.1774$) | External: `+0.6700` ($p = 0.0302$)

### (2) 本文で引用している交差項 $p$ 値の参照列の明示
* Section 3.3 第4段落の `"leaves the external citation advantage intact in OLS (β = +0.5258, p < 0.0001) with a null closure interaction (p = 0.9401)"` は、前半で **External 列** の主効果を引きながら、後半の括弧内で **Clique 列** の交差項 $p$ 値（`0.9401`；External 列は `0.2853`）を引いています。誤読を防ぐため `(clique interaction p = 0.9401; external p = 0.2853)` と列名を明記してください。
* Abstract 末尾の `"zero interaction with author closure (p = 0.7957)"` も OLS Full の Clique 列（External 列は `p = 0.4850`）を指しているため、`(clique p = 0.7957; external p = 0.4850)` または `(clique interaction p = 0.7957)` と明示することを推奨します。

### (3) PPML 乗数（$2.12\times$, $2.18\times$）の検算と評価点注記
* 検算結果：$e^{0.7515} = 2.1202 \approx 2.12\times$、$e^{0.7812} = 2.1841 \approx 2.18\times$ であり計算は正確です。
* 計量経済学上の補足として、`author_closure` が中心化されていない交差項モデルであるため、この乗数は厳密には **`author_closure = 0` で評価した条件付き乗数** です（標本平均 `author_closure ≈ 0.30` で評価しても、Full で $e^{0.7515 - 0.4809 \times 0.30} \approx 1.84\times$、Excl. Reviews で $e^{0.7812 - 0.8219 \times 0.30} \approx 1.71\times$ と頑健に大幅なプラスです）。Section 3.3 で `roughly 2.12× at zero closure` と一言添えておくと万全です。

---

## 3. 残存する「AI臭さ」および組版ノイズの再スキャン

語彙面の AI 臭さは完全に除去されていますが、句読法と Word 組版の面で以下の3点を整えると完成度が大きく向上します。

1. **Word（`.docx`）本文中の生 LaTeX 数式・ASCII 記号の露出（最優先）**
   * **該当箇所**:
     * Abstract・Section 3.1: `p < 10^{-11}`
     * Section 1・Section 2.4: `p^2`
     * Section 2.2: `H = -Σ p_i \log_2 p_i`
     * Section 2.3: `y_t = β0 + β1*t + β2*D1,t + ...`（アスタリスク `*` の残存）、`t \in \{0,\dots,71\}`、`D_{1,t}`、`(t - t_k)_+ = \max(0, t - t_k)`、`2× 2`（スペース不均衡）
     * Section 2.4: `(u \to v)`、`\log(1 + clique_cites)`
     * Section 3.2 見出し: `(H2--H3)`（ハイフン2連）
   * **修正方針**: `.docx` 原稿では LaTeX コマンドが自動コンパイルされないため、Word の数式オブジェクトまたは適切な上付き・下付き・数学記号・enダッシュ（`–`）へ置換してください。
2. **Section 4（Discussion）におけるペア型 Emダッシュ（`—...—`）の過密使用**
   * **該当箇所**: 全文で20箇所ある emダッシュのうち **12箇所が Section 4 に集中** しており、とくに第4段落では1段落内に4個連続しています。挿入句を emダッシュで挟む構文の多用は LLM 推敲文の典型的なリズムとして知られています。
   * **修正方針**: Section 4 第2段落の `Computer Science—where 30.2% of records are preprints—responded` や第4段落の `—and potentially by other LLM-assisted drafters—` などを丸括弧 `(...)` やカンマに置き換え、セクション内の emダッシュを半分程度に減らしてください。
3. **Section 4 冒頭の1文独立スローガン段落**
   * **該当箇所**: `"Stylistic diffusion and citation-network manipulation follow distinct dynamics in these data."`（11語のみの独立段落）。
   * **修正方針**: 章冒頭の抽象的な導入1文段落は機械的な印象を与えるため、削除して次段落（`"In Phase 1, the three-field comparison shows..."`）から直接始めるか、次段落の先頭文に結合してください。

---

## 4. 新たに生じた弱点・査読者が追加質問しそうなポイントと防御策

追加検証によって見えた以下の4点について、先回りして1文ずつ手当てしておくと査読通過率がさらに高まります。

1. **PPML（Excl. Reviews, $N=821$）における交差項 External `-0.8219 (p = 0.0800)` の解釈**
   * **懸念点**: 10%水準で周辺有意（$p = 0.0800$）に出ているにもかかわらず、Section 3.3 で `"the closure interaction remains null throughout"`、Section 4 で `"indistinguishable from zero across every specification"` と書くと、厳格な査読者から「$p = 0.080$ を無視している」と突っ込まれます。
   * **推奨修正**: `"non-significant at the 5% level across all specifications (all p ≥ 0.0800)"` と正確に記述したうえで、**点推定値の符号が負（`-0.8219`）である点**を強調してください。閉鎖的カルテル仮説が正しければ交差項は「正」になるはずですが、実際には「負」であるため、「閉鎖的な共著網を持たない著者ほど高レトリック文体による外部被引用の増加恩恵が大きい（高閉鎖性グループによる囲い込みとは逆方向である）」という強力な補強証拠になります。
2. **Table 4 `Biz_Mkt` における `Author Closure` の群間差（Control `0.171` vs. High-Slop `0.310`）**
   * **懸念点**: CS_Core と Sociology では両群の `Author Closure` が約 `0.26–0.31` で均衡していますが、`Biz_Mkt` のみ High-Slop 群の閉鎖性が Control 群の約1.8倍（`0.310 vs. 0.171`）になっています。
   * **推奨修正**: Section 3.3 に1文補い、「Biz_Mkt では高レトリック群の著者ほど過去の反復共著率が高いものの、Table 5 で `author_closure` を直接統制・交差させてもなお被引用の純増は仲間内ではなく外部から生じている」と述べておくと疑問を封じることができます。
3. **2026年12月16日抽出における最終月（2026-12）の部分月カバレッジ**
   * **懸念点**: データ抽出日が `December 16, 2026` であるため、72か月目の `2026-12` のみ月前半16日間の出版分からのサンプリングとなっています。
   * **推奨修正**: Section 2.1 末尾の `"late-2026 months may also reflect minor publisher indexing lags"` を `"late-2026 months (including partial-month coverage through December 16, 2026) may also reflect minor publisher indexing lags"` と補足してください。
4. **References における APA 第7版細則の統一（3件）**
   * `Liang et al. (2024)` と `Liang et al. (2025)`: 著者7名の後に `... & Zou, J. Y.` と省略されていますが、APA 第7版では **著者20名までは全員列挙** します（21名以上の場合も `&` を使わず `...` で最終著者につなぎます）。全著者名を展開してください。
   * `Siler (2026)`: `PNAS, 123.` のみ号数と論文番号（e-locator）が抜けています（同欄の `Renault 2026` や `Topaz 2026` と書式を揃えてください）。
   * `Yakura et al. (2024)`: 本文引用年を `2024` とする場合、末尾の `(v4, updated July 2026)` は年号不一致の疑問を招きやすいため、`arXiv preprint arXiv:2409.01754.` に留めるか版数表記を整理することを推奨します。

---

## 5. 改訂後 5 軸スコア推移と最終判定

| 評価軸（各20点満点） | 前回 v1 | 今回 v2 | 推移 | 講評 |
| :--- | :---: | :---: | :---: | :--- |
| 1. 独創性・計量書誌学的貢献 | 18 | **19** | +1 | 分野間普及ラグ（Phase 1）と完全1-hop被引用網（Phase 2）の架橋が極めて明快です。 |
| 2. 計量手法の厳密性・ロバストネス | 14 | **19** | +5 | レビュー除外（$N=821$）と PPML（HC3）の導入により計量面の弱点が解消されました。 |
| 3. 数値整合性・表組・再現性 | 14 | **17** | +3 | 実測値との不一致はゼロ。Table 5 の `author_closure` 2行補完のみで満点水準になります。 |
| 4. 解釈の節度・限界の明示 | 15 | **18** | +3 | ゼロ切断の条件付き解釈が徹底されています。`p = 0.0800` の表現精密化のみ残課題です。 |
| 5. 学術文体・組版・APA 準拠度 | 14 | **18** | +4 | 225語抄録・単著主語・AI語彙排除を達成。`.docx` の生 LaTeX 記法と APA 著者省略のみ要修正。 |
| **合計スコア / 判定** | **75 / 100**<br>*(Major Revision)* | **91 / 100**<br>*(Minor Revision)* | **+16** | **データ・分析は完成域。原稿上の軽微な手入れのみで本投稿可能です。** |

---

## 6. OSF Preprints → *Scientometrics* 投稿 Go / No-Go 最終チェックリスト

**最終ゲート判定**: **Conditional GO（条件付き GO）**

以下のチェックリストを上から順に反映し終えた時点で、再監査なしに OSF Preprints への公開および *Scientometrics*（Editorial Manager / SNAPP）への本投稿に進んで問題ありません。

- [ ] **プレースホルダ3箇所の差し替え**: ① タイトルページの個人 Email、② ORCID iD、③ Declarations（Code availability）の GitHub / Zenodo 永続 URL
- [ ] **Table 5 の欠落2行追加**: `OLS, Excl. Reviews (N=821)` と `PPML, Excl. Reviews (N=821)` にそれぞれ `author_closure` 主効果行を追加（全4パネル×4行＝16行構成に統一）
- [ ] **Section 3.3・Section 4 の交差項記述の調整**: 参照列（clique / external）を明記し、`"remains null throughout"` を `"remains non-significant at the 5% level across all models (all p ≥ 0.0800, with negative point estimates)"` の趣旨へ修正
- [ ] **`.docx` 生 LaTeX 記法の組版変換**: `10^{-11}`, `p^2`, `\log_2`, `\in \{0,\dots,71\}`, `D_{1,t}`, `\max`, `\to`, `\log`, `2× 2`, `(H2--H3)` を Word 数式または上付き・下付き・数学記号・enダッシュへ変換
- [ ] **References の APA 第7版整備**: `Liang et al. (2024, 2025)` の全著者展開、`Siler (2026)` の論文番号補完、`Yakura et al. (2024)` の版注記整理
- [ ] **Section 4 の文体仕上げ**: 冒頭1文段落の削除（または次段落への統合）、ペア型 emダッシュの半減、および Section 2.1 最終月（2026年12月16日までの部分月）の注記追加

本研究は、生成 AI 時代の学術文体変容と短期被引用インフレのメカニズム（「閉鎖的カルテル」ではなく「検索・推薦可視性を通じた外部からの浅い背景引用の獲得」）を大規模データと厳密なネットワーク設計で実証した意義深い貢献です。最終クリーンアップを経た本稿が *Scientometrics* にて高く評価されることを確信しております。

敬具

Reviewer #2