# Breast Cancer Subtype Classification

Predicting PAM50 intrinsic subtypes (Luminal A, Luminal B, Basal-like, HER2-enriched) of breast tumors from gene expression, using classical machine learning on TCGA data.

## Key results

In progress. This section will report held-out performance and the genes driving predictions.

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

In progress: baseline logistic regression, regularized models, tree ensembles, and interpretation with SHAP.

## Limitations and next steps

- Labels are PAM50 calls, which are themselves derived from expression, so the task partly measures how well models recover an existing expression-based classifier.
- Results apply to TCGA's patient population and sequencing protocol, and may not transfer to other cohorts without validation.

## Author

Jerry Elorm Akresi — [GitHub](https://github.com/elormakresi)