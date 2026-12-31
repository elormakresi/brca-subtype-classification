# Breast Cancer Subtypes from Gene Expression (TCGA BRCA)

Using classical machine learning, interpretation, survival analysis, and unsupervised learning on TCGA breast tumors, I learnt how to predict PAM50 intrinsic subtypes (Luminal A, Luminal B, Basal-like, HER2-enriched) from RNA-seq, I also explain what the models learn, testing how far the labels themselves can be trusted, and asking what expression adds to clinical prognosis.

## Summary of findings

- **Subtypes can be predicted from expression with a macro-F1 of about 0.89** (nested cross-validation, 0.890 ± 0.029). Regularized logistic regression on 2,000 selected genes matched XGBoost; differences between the best models were smaller than fold-to-fold variation.
- **Most remaining errors sit on the LumA/LumB boundary, and so does most label uncertainty.** Two independent PAM50 labelings of the same tumors agree on only 90.5%, close to model accuracy; where the labelings agree, the model is 95% accurate. The model's most confident "error" was labeled Luminal B by the original 2012 TCGA analysis.
- **The data's own structure explains why.** Without labels, PCA, clustering, and UMAP all find one clear boundary (basal versus luminal) and a continuum through the luminal tumors.
- **The models learned recognizable biology.** SHAP and L1 selection recover PAM50 genes at 13 to 30 times chance levels: FOXA1/FOXC1 for Basal, the ERBB2 amplicon for Her2, proliferation for LumA versus LumB.
- **Expression adds little to clinical survival prediction in this cohort.** Stage and age give a cross-validated C-index of 0.73; adding subtype or a proliferation score does not improve it, although Her2 tumors carry 2.5 times the hazard of LumA after adjustment.
- **Evaluation was designed to avoid fooling ourselves**: leakage-safe pipelines, a test set used only for pre-registered final models, nested cross-validation, control experiments, McNemar tests, and a from-scratch reproduction of the results.

## Results at a glance

| Question | Result |
|---|---|
| Subtype classification, honest estimate | Macro-F1 0.890 ± 0.029 (nested 5-fold CV) |
| Subtype classification, held-out test set (165 tumors) | Macro-F1 0.865 to 0.910 across final models; accuracy 0.885 to 0.933 |
| Majority-class baseline | Macro-F1 0.170, accuracy 0.515 |
| Agreement between two PAM50 labelings | 90.5% (497 tumors) |
| Survival, age + stage | C-index 0.73 (cross-validated) |
| Survival, 200 genes alone | C-index 0.65 at best |

## Analyses

Each analysis has its own notebook in `notebooks/`.

### 1. Data and filtering (`01_explore_data.ipynb`)

TCGA BRCA RNA-seq and clinical data from the [UCSC Xena](https://xenabrowser.net/) TCGA hub.

| Step | Samples |
|---|---|
| All clinical records | 1,247 |
| Primary tumors only | 1,101 |
| With a PAM50 label and expression data | 844 |
| Four main subtypes (Normal-like excluded) | **821** |

- **Normal tissue samples were excluded.** 95 of the 119 samples labeled "Normal" were healthy tissue rather than tumors, so including them would teach a model to separate tissue from cancer rather than to distinguish subtypes.
- **Normal-like tumors were excluded** from classification (only 23, and the subtype is thought to partly reflect normal tissue content). **253 tumors with expression but no PAM50 label** were excluded from supervised analyses and included in the unsupervised analysis.
- **Each patient contributes one sample**, so random splits do not leak patients between training and test sets.
- Final class sizes: LumA 421, LumB 192, Basal 141, Her2 67.

### 2. Baseline and leakage (`02_baseline_model.ipynb`)

Single stratified 80/20 split (656 training, 165 test tumors), the same test set used throughout.

| Model | Accuracy | Macro-F1 |
|---|---|---|
| Majority class (always LumA) | 0.515 | 0.170 |
| Logistic regression on 500 ANOVA-selected genes | **0.891** | **0.869** |

- **Leakage check.** Selecting genes on all samples before splitting barely changed the score on real labels (0.873 vs 0.869 macro-F1), because the subtype signal is strong. On randomly shuffled labels, where an honest model scores at chance, the same mistake doubled macro-F1 from 0.204 to 0.405. All feature selection is therefore fitted inside a scikit-learn Pipeline on training data only.

### 3. Regularization on all genes (`03_regularization.ipynb`)

L2, L1, and elastic-net logistic regression on all ~20,000 genes, with strength chosen on a validation split of the training data; chosen models refitted on the full training set and evaluated once on the test set.

| Model | Genes used | Test accuracy | Test macro-F1 |
|---|---|---|---|
| L2, C = 0.01 (alpha = 100) | 20,229 | 0.921 | 0.906 |
| L1, C = 0.032 | 321 | 0.921 | 0.887 |

![L1 regularization path](results/l1_regularization.png)

- **A compact model costs little**: L1 kept 321 genes (1.6%) for 0.887 macro-F1.
- **The selected genes reflect known biology**: 24 of the 50 PAM50 genes were among the 321 L1 genes, against 0.8 expected by chance. Top genes per subtype include FOXC1 (Basal), ERBB2, GRB7, and the co-amplified STARD3 (Her2), PGR and BCL2 (LumA), and cell-cycle genes (LumB).
- The tuned L2 model scored higher on the test set than the 500-gene baseline, but that comparison changed both regularization and gene input at once; the cross-validated comparison below shows that gene selection tends to help rather than hurt.

### 4. Cross-validated model comparison (`04_tree_models.ipynb`)

All models compared on the same stratified 5-fold split of the 656 training tumors.

| Model | CV macro-F1 (mean ± SD) | Test accuracy | Test macro-F1 |
|---|---|---|---|
| L2 logistic, all genes | 0.864 ± 0.012 | 0.921 | 0.906 |
| Random forest, all genes | 0.843 ± 0.036 | — | — |
| L2 logistic, 2,000 genes | 0.900 ± 0.035 | — | — |
| L2 logistic, nested-tuned (alpha = 1, 2,000 genes) | 0.890 ± 0.029 | 0.885 | 0.865 |
| XGBoost, 2,000 genes | 0.895 ± 0.020 | **0.933** | **0.910** |

![Cross-validated model comparison](results/model_comparison_cv.png)

- **Gene selection, not the algorithm, explained XGBoost's advantage over all-genes L2.** Given the same 2,000 ANOVA-selected genes, L2 logistic regression matched XGBoost (0.900 vs 0.895).
- **Nested cross-validation** (inner 3-fold tuning of gene count and penalty, outer 5-fold evaluation) gave an honest estimate of 0.890. Chosen gene counts varied across folds (500 to 5,000), indicating a flat optimum.
- **Fold-to-fold variation (±2 to 4 points) is larger than the differences between the best models.** Random forest was the weakest and least stable model.

### 5. Evaluation in depth (`05_evaluation.ipynb`)

Out-of-fold predictions for all 656 training tumors, for tuned L2 logistic regression (alpha = 1, 2,000 genes) and XGBoost.

![Confusion matrices](results/confusion_matrices_oof.png)

- **Most errors are LumA ↔ LumB** (70% of L2's errors). LumB tumors were called LumA more often than the reverse (16% vs 5% for L2), a lean toward the larger class.
- **Basal-like tumors are almost never confused with luminal tumors** (2 of 1,312 predictions).
- **Same Her2 F1, opposite behavior**: XGBoost is cautious (precision 0.93, recall 0.78), L2 liberal (precision 0.83, recall 0.87). F1 alone (0.85 for both) hides this.
- **Balanced class weighting** raised LumB recall by 4 to 5 points in both models and Her2 recall by 7 points for XGBoost, at a cost of about 1 point of LumA recall (XGBoost macro-F1: 0.895 → 0.911).

![Reliability diagram](results/reliability_diagram.png)

- **All models are overconfident**, by 2 to 5 points on average. L2 was the most overconfident, especially for uncertain predictions (about 70% stated confidence, 56% correct); XGBoost with balanced weights was the best calibrated (log loss 0.217). Predictions below about 90% confidence are mostly LumA/LumB borderline cases and should be treated as uncertain.
- **XGBoost's test-set advantage was not confirmed.** McNemar's test on the test set gave p = 0.039 (10 vs 2 discordant tumors), but on the 656 out-of-fold predictions the disagreements split evenly (22 vs 24, p = 0.88). The two models perform equivalently.

### 6. Interpretation and label noise (`06_shap.ipynb`)

SHAP values for XGBoost (balanced class weights) trained on the full training set, computed for the 165 test tumors.

![SHAP beeswarm plots](results/shap_beeswarm_basal_luma.png)

- **Basal predictions follow the textbook definition**: low expression of luminal genes (FOXA1, MLPH, XBP1) and high expression of basal-associated genes (FOXC1, BCL11A, ROPN1). FOXA1 acts as a near-binary switch.
- **LumA has no single deciding gene.** Its top genes are proliferation genes with small individual effects, and most of the signal comes from hundreds of genes combined.
- **14 of the 50 most important genes are PAM50 genes** (1.1 expected by chance). SHAP credits only genes the model actually uses, so correlated genes (e.g. GRB7 alongside ERBB2) can receive little credit despite their biology.

![SHAP waterfall for a confident error](results/shap_waterfall_confident_error.png)

- **The most confident error may be a label problem.** TCGA-AR-A0U3-01 (labeled LumA, predicted LumB at 99.6%) was driven by high ESR1 and high proliferation. Its model-free proliferation score is higher than 99% of training LumA tumors, and the 2012 TCGA PAM50 call was Luminal B. In all three confident LumA/LumB errors, the 2012 label agreed with the model.
- **The two PAM50 labelings agree on only 90.5% of tumors** (497 with both). Basal and Her2 labels are almost perfectly reproducible; 72% of disagreements are LumA vs LumB.
- On test tumors whose two labels agree, the model is 95% accurate; where they disagree, it matches each label half the time. **Model accuracy is close to the agreement between the labelings themselves**, suggesting much of the remaining error reflects label uncertainty rather than model failure.

### 7. Survival analysis (`07_survival.ipynb`)

Overall survival for 807 patients (120 deaths; median follow-up of censored patients 2.5 years).

![Kaplan–Meier curves by subtype](results/km_by_subtype.png)

- **Survival differs by subtype** (log-rank p = 0.006). Estimated 5-year survival: LumA 87%, Basal 85%, LumB 77%, Her2 74%. Basal and LumA curves cross after about 8 years, consistent with early recurrence in basal-like tumors and late recurrence in luminal tumors.
- **Cox regression** (786 patients, 111 deaths): stage was the strongest predictor (Stage IV vs I: HR 9.4, 95% CI 4.1–21.5), followed by age (HR 1.48 per 10 years). **Her2 remained associated with worse survival after adjusting for age and stage** (HR 2.5, 95% CI 1.4–4.6, p = 0.003).
- **Molecular variables did not improve prediction beyond age and stage.** Cross-validated C-index: age + stage 0.73; adding subtype or a proliferation score changed it by at most 0.005 (fold SD about 0.04). A penalized Cox model on the 200 most variable genes reached 0.65 at best.
- An association (Her2's hazard ratio) and an improvement in prediction (C-index) answer different questions: a strong effect in a small group (64 of 786 patients) changes the ranking of few patient pairs.

### 8. Unsupervised structure (`08_unsupervised.ipynb`)

PCA, k-means, and UMAP on all 1,097 primary tumors with expression data, including 23 Normal-like and 253 unlabeled tumors. Labels were used only to interpret the results.

![PCA of tumors](results/pca_tumors.png)
![UMAP of tumors](results/umap_tumors.png)

- **The dominant structure is basal versus luminal.** PC1 (14.3% of variance) separates Basal tumors from all others, silhouette is highest for k = 2, and UMAP shows two landmasses: a Basal island and one continuous luminal landmass.
- **LumA and LumB form a continuum, not discrete clusters.** With k = 4, k-means found one nearly pure Basal cluster (138 of 141 Basal tumors) and sliced the luminal tumors into three adjoining bands (adjusted Rand index with PAM50: 0.38). Her2 tumors grouped with LumB.
- **Unlabeled tumors are an ordinary mix of subtypes**, spread across clusters in proportions similar to labeled tumors.

## Reproducing the analysis

    conda env create -f environment.yml
    conda activate brca-subtype
    python src/download_data.py
    python src/make_dataset.py

Then run the notebooks in order. `environment.yml` pins scikit-learn 1.10 and pandas 2.3; `environment.lock.yml` records the exact version of every package used (macOS, Apple Silicon). Notebooks 03 and 04 contain long-running cells (up to about 15 minutes).

**Verified from scratch** (2026-12-31): a fresh clone, a new environment built from `environment.yml`, the two data scripts, and the baseline notebook executed with `jupyter nbconvert --execute` reproduced the reported results exactly. `python src/check_notebooks.py` checks that every notebook code cell is valid Python.

## Project structure

    data/            raw and processed data (not tracked by Git; rebuilt by the scripts)
    notebooks/       01–08, one per analysis above
    results/         figures shown in this README
    src/
      download_data.py     downloads expression and clinical data from UCSC Xena
      make_dataset.py      builds the 821-tumor analysis dataset
      check_notebooks.py   reports notebook code cells that are not valid Python
    environment.yml        conda environment (key versions pinned)
    environment.lock.yml   exact package versions used

## Methods

- **Data:** `TCGA.BRCA.sampleMap/HiSeqV2` (Xena version 2017-10-13), Illumina HiSeq 2000 RNA-seq for 20,530 genes, as log2(x+1)-transformed RSEM normalized counts; `TCGA.BRCA.sampleMap/BRCA_clinicalMatrix` with `PAM50Call_RNAseq` labels.
- **Evaluation design:** stratified 80/20 train/test split with a fixed seed; the test set used only for final models chosen beforehand. Accuracy and macro-F1 (classes are imbalanced).
- **Classification:** leakage-safe scikit-learn Pipelines (constant-gene removal, ANOVA gene selection, standardization); L2, L1, and elastic-net logistic regression; random forest (500 trees); XGBoost (300 rounds, depth 3, learning rate 0.1); stratified 5-fold cross-validation with identical folds for every model; nested cross-validation for tuning; balanced class weighting.
- **Evaluation in depth:** out-of-fold predictions; per-class precision, recall, and F1; calibration by log loss and reliability diagrams; McNemar's exact test for paired model comparison.
- **Interpretation:** exact tree SHAP values (shap 0.54); PAM50 enrichment against a chance baseline; a model-free proliferation score (mean of 11 PAM50 proliferation genes); comparison with the 2012 TCGA PAM50 calls (`PAM50_mRNA_nature2012`).
- **Survival:** Kaplan–Meier estimates and log-rank test; Cox proportional hazards regression with age and AJCC stage (lifelines 0.30); cross-validated C-index stratified by event, with a small L2 penalty for convergence compared at two strengths; hazard ratios reported from the unpenalized model.
- **Unsupervised:** 2,000 most variable genes, standardized; PCA; k-means (k = 2–8) on the first 20 components with silhouette and adjusted Rand index; UMAP (umap-learn 0.6) for visualization only.
- **Software:** scikit-learn 1.10 (logistic regression penalty set with `alpha`, equivalent to 1/C in earlier versions); pandas 2.3, as required by lifelines (the baseline notebook was re-run after this change and reproduced exactly).

## Limitations and next steps

- Labels are PAM50 calls, themselves derived from expression, so classification partly measures how well models recover an existing expression-based classifier.
- PAM50 labels near the LumA/LumB boundary are not reproducible between labeling efforts, which limits achievable accuracy and makes small differences between models hard to interpret.
- Results apply to TCGA's patient population and sequencing protocol and have not been validated in an independent cohort.
- Survival analyses use overall survival with short follow-up and few deaths, so late luminal recurrences are under-represented; the Basal–LumA curve crossing violates the proportional hazards assumption.
- Next steps: validation in an independent cohort (e.g. METABRIC), an ensemble of the logistic and XGBoost models (which disagree on 7% of tumors), and probability recalibration.

## Author

Jerry Elorm Akresi — [GitHub](https://github.com/elormakresi)
