# Breast Cancer Subtype Classification

Predicting PAM50 intrinsic subtypes (Luminal A, Luminal B, Basal-like, HER2-enriched) of breast tumors from gene expression, using classical machine learning on TCGA data.

## Key results

Single stratified 80/20 split (656 training, 165 test tumors):

| Model | Accuracy | Macro-F1 |
|---|---|---|
| Majority class (always LumA) | 0.515 | 0.170 |
| Logistic regression on 500 ANOVA-selected genes | **0.891** | **0.869** |

**Leakage check.** Selecting genes on all samples before splitting, a common mistake, barely changed the score on real labels (0.873 vs 0.869 macro-F1) because the subtype signal is strong. On randomly shuffled labels, where any honest model should score at chance, the same mistake doubled macro-F1 from 0.204 to 0.405. All feature selection here is therefore fitted inside a scikit-learn Pipeline on training data only.

Results come from one split; cross-validated estimates follow in later analyses.

### Interpretation with SHAP

SHAP values for XGBoost (balanced class weights) trained on the full training set, computed for the 165 test tumors.

![SHAP beeswarm plots](results/shap_beeswarm_basal_luma.png)

- **Basal predictions follow the textbook definition**: low expression of luminal genes (FOXA1, MLPH, XBP1) and high expression of basal-associated genes (FOXC1, BCL11A, ROPN1) push toward Basal. FOXA1 acts as a near-binary switch.
- **LumA has no single deciding gene.** Its top genes are proliferation genes with small individual effects, and most of the signal comes from hundreds of genes combined, consistent with proliferation being a distributed program and LumA vs LumB being the hardest boundary.
- **14 of the 50 most important genes are PAM50 genes** (1.1 expected by chance). SHAP credits only genes the model actually uses, so correlated genes (e.g. GRB7 alongside ERBB2) can receive little credit despite their biology.

### Label noise at the LumA/LumB boundary

![SHAP waterfall for a confident error](results/shap_waterfall_confident_error.png)

- The model's most confident error (TCGA-AR-A0U3-01: labeled LumA, predicted LumB at 99.6%) was driven by high ESR1 and high proliferation. Its model-free proliferation score is higher than 99% of training LumA tumors, and the **2012 TCGA PAM50 call for this tumor was Luminal B**. In all three confident LumA/LumB errors, the 2012 label agreed with the model.
- **The two PAM50 labelings agree on only 90.5% of tumors** (497 with both labels). Basal and Her2 labels are almost perfectly reproducible; 72% of disagreements are LumA vs LumB.
- On test tumors whose two labels agree, the model is 95% accurate; on tumors whose labels disagree, it matches each label half the time. **Model accuracy (89 to 93%) is close to the agreement between the two labelings themselves**, suggesting that much of the remaining error reflects label uncertainty rather than model failure.

### Evaluation in depth

Based on out-of-fold predictions for all 656 training tumors, for tuned L2 logistic regression (alpha = 1, 2,000 genes) and XGBoost.

![Confusion matrices](results/confusion_matrices_oof.png)

- **Most errors are LumA ↔ LumB** (70% of L2's errors), consistent with these subtypes lying on a proliferation continuum. LumB tumors were called LumA more often than the reverse (16% vs 5% for L2), a lean toward the larger class.
- **Basal-like tumors are almost never confused with luminal tumors** (2 of 1,312 predictions), reflecting their distinct expression program.
- **Same Her2 F1, opposite behavior**: XGBoost is cautious (precision 0.93, recall 0.78), L2 liberal (precision 0.83, recall 0.87). F1 alone (0.85 for both) hides this difference.
- **Balanced class weighting** raised LumB recall by 4 to 5 points in both models and Her2 recall by 7 points for XGBoost, at a cost of about 1 point of LumA recall (XGBoost macro-F1: 0.895 → 0.911).

![Reliability diagram](results/reliability_diagram.png)

- **All models are overconfident**, by 2 to 5 points on average. L2 was the most overconfident, especially for uncertain

### Cross-validated model comparison

All models were compared on the same stratified 5-fold split of the 656 training tumors.

| Model | CV macro-F1 (mean ± SD) | Test accuracy | Test macro-F1 |
|---|---|---|---|
| L2 logistic, all genes | 0.864 ± 0.012 | 0.921 | 0.906 |
| Random forest, all genes | 0.843 ± 0.036 | — | — |
| L2 logistic, 2,000 genes | 0.900 ± 0.035 | — | — |
| L2 logistic, nested-tuned (alpha = 1, 2,000 genes) | 0.890 ± 0.029 | 0.885 | 0.865 |
| XGBoost, 2,000 genes | 0.895 ± 0.020 | **0.933** | **0.910** |

![Cross-validated model comparison](results/model_comparison_cv.png)

- **Gene selection, not the algorithm, explained XGBoost's advantage over all-genes L2.** Given the same 2,000 ANOVA-selected genes, L2 logistic regression matched XGBoost (0.900 vs 0.895 CV macro-F1).
- **Nested cross-validation** (inner 3-fold tuning of gene count and penalty, outer 5-fold evaluation) gave an honest estimate of 0.890. Chosen gene counts varied across folds (500 to 5,000), indicating a flat optimum.
- **Fold-to-fold variation (±2 to 4 points) is larger than the differences between the best models.** XGBoost scored highest on the held-out test set (8 more tumors correct than tuned L2), but the models were tied in cross-validation, so the evidence that it is genuinely better is modest.
- Random forest was the weakest and least stable model (fold scores from 0.80 to 0.91).


### Regularization (all ~20,000 genes)

Regularization strength was chosen on a validation set carved from the training data, then the chosen models were refitted on the full training set and evaluated once on the same test set as above.

| Model | Genes used | Test accuracy | Test macro-F1 |
|---|---|---|---|
| L2, C = 0.01 | 20,229 | 0.921 | **0.906** |
| L1, C = 0.032 | 321 | 0.921 | 0.887 |

![L1 regularization path](results/l1_regularization.png)

- **Tuned L2 on all genes scored higher on the test set than the 500-gene baseline** (0.906 vs 0.869 macro-F1). That comparison changed both the regularization strength and the gene input, so it does not show which caused the difference; the cross-validation analysis below found that selecting genes tends to help rather than hurt.
- **A compact model costs little**: L1 kept 321 genes (1.6%) for 0.887 macro-F1, still above the baseline.
- **The selected genes reflect known biology**: 24 of the 50 PAM50 genes were among the 321 L1 genes, against 0.8 expected by chance. Top genes per subtype include FOXC1 (Basal), ERBB2, GRB7, and the co-amplified STARD3 (Her2), PGR and BCL2 (LumA), and cell-cycle genes (LumB).


### Survival analysis

Overall survival for 807 patients (120 deaths; median follow-up of censored patients 2.5 years). Event = death; time = days to death or last follow-up.

![Kaplan–Meier curves by subtype](results/km_by_subtype.png)

- **Survival differs by subtype** (log-rank p = 0.006). Estimated 5-year survival: LumA 87%, Basal 85%, LumB 77%, Her2 74%. Basal and LumA curves cross after about 8 years, consistent with early recurrence in basal-like tumors and late recurrence in luminal tumors; few patients remain at risk beyond 6 years.
- **Cox regression** (786 patients, 111 deaths): stage was the strongest predictor (Stage IV vs I: HR 9.4, 95% CI 4.1–21.5), followed by age (HR 1.48 per 10 years). **Her2 remained associated with worse survival after adjusting for age and stage** (HR 2.5, 95% CI 1.4–4.6, p = 0.003); LumB and Basal did not differ significantly from LumA.
- **Molecular variables did not improve prediction beyond age and stage.** Cross-validated C-index: age + stage 0.73; adding subtype or a proliferation score changed it by at most 0.005 (fold SD about 0.04), at two penalty strengths. A penalized Cox model on the 200 most variable genes reached 0.65 at best, with overfitting at weaker penalties and underfitting at stronger ones.
- An association (Her2's hazard ratio) and an improvement in prediction (C-index) answer different questions: a strong effect in a small group (64 of 786 patients) changes the ranking of few patient pairs.

### Unsupervised structure

PCA, k-means, and UMAP on all 1,097 primary tumors with expression data (2,000 most variable genes, standardized), including 23 Normal-like and 253 tumors without a PAM50 call. Labels were used only to interpret the results.

![PCA of tumors](results/pca_tumors.png)
![UMAP of tumors](results/umap_tumors.png)

- **The dominant structure is basal versus luminal.** PC1 (14.3% of variance) separates Basal tumors from all others, k-means silhouette is highest for k = 2, and UMAP shows two landmasses: a Basal island and one continuous luminal landmass.
- **LumA and LumB form a continuum, not discrete clusters.** With k = 4, k-means found one nearly pure Basal cluster (138 of 141 Basal tumors) and sliced the luminal tumors into three adjoining bands; agreement with PAM50 was modest (adjusted Rand index 0.38). Her2 tumors grouped with LumB rather than forming their own cluster.
- **Unlabeled tumors are an ordinary mix of subtypes**, spread across all clusters in proportions similar to labeled tumors, supporting that they simply lack a PAM50 call.
- Together with the classification errors and the PAM50 label disagreements above, this indicates that the LumA/LumB boundary is drawn through a continuum of proliferation rather than along a natural gap in the data.


## Data

TCGA Breast Cancer (BRCA) data from the [UCSC Xena](https://xenabrowser.net/) TCGA hub:

- **Expression:** `TCGA.BRCA.sampleMap/HiSeqV2` (Xena version 2017-10-13), Illumina HiSeq 2000 RNA-seq for 20,530 genes across 1,218 samples, as log2(x+1)-transformed RSEM normalized counts from the UNC TCGA genome characterization center
- **Clinical:** `TCGA.BRCA.sampleMap/BRCA_clinicalMatrix`, including the `PAM50Call_RNAseq` subtype labels

To download and build the analysis dataset:

    python src/download_data.py
    python src/make_dataset.py

### Filtering decisions

| Step | Samples |
|---|---|
| All clinical records | 1,247 |
| Primary tumors only | 1,101 |
| With a PAM50 label and expression data | 844 |
| Four main subtypes (Normal-like excluded) | **821** |

- **Normal tissue samples were excluded.** 95 of the 119 samples labeled "Normal" were healthy tissue rather than tumors, so including them would teach the model to separate tissue from cancer rather than to distinguish subtypes.
- **Normal-like tumors were excluded.** Only 23 remain, too few to train or evaluate reliably, and the subtype is thought to partly reflect normal tissue content.
- **253 tumors with expression data but no PAM50 label were excluded**, since there's no ground truth to train or evaluate on.
- **Each patient contributes one sample**, so random splits don't leak patients between training and test sets.

Final class sizes: LumA 421, LumB 192, Basal 141, Her2 67. The classes are imbalanced, which affects metric choice.

## Setup

    conda env create -f environment.yml
    conda activate brca-subtype

## Project structure

    data/        raw and processed data (not tracked by Git)
    notebooks/   exploration and analysis
    src/         download and dataset-building scripts
    tests/       tests
    results/     figures and tables

## Methods

- **Split:** stratified 80/20 train/test split with a fixed random seed; the test set is used only for final evaluation.
- **Metrics:** accuracy and macro-F1 (the unweighted mean of per-subtype F1), since the classes are imbalanced.
- **Pipeline:** removal of constant genes, selection of the 500 genes with the highest ANOVA F-statistic, standardization, and L2-regularized logistic regression, fitted end to end on training data.
- **Regularization:** L2, L1, and elastic net (l1_ratio = 0.5) logistic regression on all non-constant genes, with C chosen on a stratified 25% validation split of the training data.
- **Model comparison:** stratified 5-fold cross-validation on the training set with identical folds for every model; random forest (500 trees) and XGBoost (300 rounds, depth 3, learning rate 0.1) on ANOVA-selected genes; nested cross-validation for tuning; all gene selection fitted within training folds.
- **Software:** scikit-learn pinned to 1.10, where logistic regression's penalty is set with `alpha` (equivalent to 1/C in earlier versions).
- **Evaluation:** out-of-fold predictions from the same 5-fold split; per-class precision, recall, and F1; balanced class weighting; calibration assessed by log loss and reliability diagrams; paired comparison of models with McNemar's exact test.
- **Interpretation:** exact tree SHAP values (shap 0.54) on the selected genes; global importance as mean absolute SHAP per subtype; PAM50 enrichment against a chance baseline; a model-free proliferation score (mean of 11 PAM50 proliferation genes); comparison with the 2012 TCGA PAM50 calls (`PAM50_mRNA_nature2012`).
- **Survival:** Kaplan–Meier estimates and log-rank test; Cox proportional hazards regression with age and AJCC stage (lifelines 0.30); 5-fold cross-validated C-index stratified by event. A small L2 penalty (0.001 and 0.01, compared as a sensitivity analysis) was needed for convergence in one fold; reported hazard ratios are from the unpenalized full-data model.
- **Software:** pandas pinned to 2.3, as required by lifelines; the Week 3 baseline was re-run after the change and reproduced exactly.
- **Unsupervised analysis:** 2,000 most variable genes, standardized; PCA (scikit-learn); k-means (k = 2–8, 20 initializations) on the first 20 components, assessed with silhouette and adjusted Rand index; UMAP (umap-learn 0.6, n_neighbors = 15, min_dist = 0.3, legacy layout) for visualization only.

## Limitations and next steps

- Labels are PAM50 calls, which are themselves derived from expression, so the task partly measures how well models recover an existing expression-based classifier.
- Results apply to TCGA's patient population and sequencing protocol, and may not transfer to other cohorts without validation.
- PAM50 labels near the LumA/LumB boundary are not reproducible between labeling efforts (90.5% agreement), which limits achievable accuracy and makes small differences between models hard to interpret.
- Survival analyses use overall survival with short follow-up (median 2.5 years for censored patients) and few deaths, so late luminal recurrences are under-represented and subtype effects beyond Her2 cannot be resolved. The Basal–LumA curve crossing violates the proportional hazards assumption.

## Author

Jerry Elorm Akresi — [GitHub](https://github.com/elormakresi)
