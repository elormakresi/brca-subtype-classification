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


### Regularization (all ~20,000 genes)

Regularization strength was chosen on a validation set carved from the training data, then the chosen models were refitted on the full training set and evaluated once on the same test set as above.

| Model | Genes used | Test accuracy | Test macro-F1 |
|---|---|---|---|
| L2, C = 0.01 | 20,229 | 0.921 | **0.906** |
| L1, C = 0.032 | 321 | 0.921 | 0.887 |

![L1 regularization path](results/l1_regularization.png)

- **Stronger regularization than the default improved performance**: tuned L2 on all genes beat the 500-gene baseline (0.906 vs 0.869 macro-F1).
- **A compact model costs little**: L1 kept 321 genes (1.6%) for 0.887 macro-F1, still above the baseline.
- **The selected genes reflect known biology**: 24 of the 50 PAM50 genes were among the 321 L1 genes, against 0.8 expected by chance. Top genes per subtype include FOXC1 (Basal), ERBB2, GRB7, and the co-amplified STARD3 (Her2), PGR and BCL2 (LumA), and cell-cycle genes (LumB).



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
- **Planned:** tree ensembles, cross-validation, calibration, and interpretation with SHAP.

## Limitations and next steps

- Labels are PAM50 calls, which are themselves derived from expression, so the task partly measures how well models recover an existing expression-based classifier.
- Results apply to TCGA's patient population and sequencing protocol, and may not transfer to other cohorts without validation.

## Author

Jerry Elorm Akresi — [GitHub](https://github.com/elormakresi)
