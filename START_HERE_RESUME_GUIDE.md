# 別PC再開ガイド — *Scientometrics* 投稿プロジェクト一式（2026-12-16 確定版）

**論文タイトル**: *Generative AI Writing Style and Citation Dynamics Across Computer Science and the Social Sciences*
**著者**: Koichi Yamane (Independent Researcher, Japan)
**投稿先**: OSF Preprints / SSRN ($0) → *Scientometrics* (Springer Nature, Subscription / $0 APC)

---

## フォルダ構成

1. `01_notebook/`
   - `01_run_pilot_colab-20セル.ipynb`: Phase 1・Phase 2・Cell 20 ロバストネス（PPML / レビュー除外 N=821）まで完走した最終版 Colab ノートブック。
   - **マイドライブ自動フォールバック対応済み**: Cell 1 が共有ドライブへのアクセス可否を自動判定し、共有ドライブに入れないPC・個人Googleアカウントの場合は自動で `/content/drive/MyDrive/ai-rhetoric-vs-substance/` 配下に全必要ディレクトリ（`config`, `src`, `tests`, `data/raw_parquet`, `data/processed`, `data/phase2`, `figures`, `manuscript` 等）を生成し、マイドライブ直下の移行ZIP／v5 ZIP からコード類を自動展開します。
2. `02_research_design/`
   - `HANDOFF.md`: 研究設計・仮説・全体アーキテクチャ設計書
   - `strategy_1_literature_audit_knowledge_base.md`: 一次出典監査済み文献ベース（20件）
   - `2_scientometrics.md`: Carbon 再監査フィードバック記録
3. `03_submission_package_v5_final/ai-rhetoric-vs-substance/`
   - **GitHub 公開 & *Scientometrics* 投稿用の最終決定版リポジトリ（v5_final・監査全PASS済）**
   - `manuscript/manuscript_scientometrics.docx`（Word 提出用・ゼロLaTeX・Fig.1〜6参照&キャプション完備）
   - `manuscript/manuscript_scientometrics.tex`（Springer Nature `sn-jnl` LaTeX 版）
   - `manuscript/references.bib`（20件1:1照合済 BibTeX）
   - `manuscript/cover_letter_scientometrics.md`（*Scientometrics* 編集長向けカバーレター）
   - `scripts/apply_submission_metadata.py`（メール・ORCID・GitHub URL・プレプリントDOI一括注入CLI）
   - `src/01..05` + `audit_manuscript_ai_style.py`（v3厳格監査）+ `tests/`（13/13 PASS）+ `docs/robustness_notes.md`
4. `04_figures_300dpi/`
   - 投稿用 300 DPI 図表全6枚（`fig1`〜`fig6`、Figure 6 は文字重複ゼロ検証済・`High-Rhetoric` 表記統一済）
5. `05_processed_summary_tables/`
   - Phase 1 の集計済み結果 CSV / JSON 一式（表・図の再確認用）

---

## 別PCでの残り3ステップ（投稿完了まで）

1. **ORCID 無料登録 & 公開リポジトリ作成**
   - `https://orcid.org/` で ORCID iD を取得（無料・約2分）
   - `03_submission_package_v5_final/ai-rhetoric-vs-substance/` を GitHub へ公開（任意で Zenodo 連携して DOI 取得）
2. **4項目のメタデータを 1 コマンドで一括反映 & 厳格監査**
   ```bash
   cd 03_submission_package_v5_final/ai-rhetoric-vs-substance
   python3 scripts/apply_submission_metadata.py \
     --email "your.personal@example.org" \
     --orcid "0000-0000-0000-0000" \
     --repo-url "https://github.com/your-handle/ai-rhetoric-vs-substance" \
     --preprint-doi "https://doi.org/10.31235/osf.io/xxxxx"
   python3 src/audit_manuscript_ai_style.py
   ```
   `AUDIT STATUS: PASS`（終了コード 0）を確認。
3. **OSF Preprints 公開 → *Scientometrics*（Editorial Manager）へ投稿**
   - 本文（`.docx` または `.tex` + `references.bib`）、`04_figures_300dpi/` の図6枚、カバーレターをアップロード。
   - 採択時の MyPublication では必ず **Subscription / Traditional publishing（$0 APC）** を選択してください。
