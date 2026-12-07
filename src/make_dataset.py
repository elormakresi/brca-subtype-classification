"""Build the analysis-ready dataset: primary tumors with a PAM50 subtype label."""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

# Normal-like excluded: only 23 tumors, and the subtype likely reflects normal tissue content
SUBTYPES = ["LumA", "LumB", "Basal", "Her2"]


def main():
    clinical = pd.read_csv(RAW / "BRCA_clinicalMatrix.tsv", sep="\t", index_col="sampleID")
    expr = pd.read_csv(RAW / "HiSeqV2.gz", sep="\t", index_col=0)

    keep = (
        (clinical["sample_type"] == "Primary Tumor")
        & clinical["PAM50Call_RNAseq"].isin(SUBTYPES)
        & clinical.index.isin(expr.columns)
    )
    samples = clinical.index[keep]

    X = expr[samples].T  # rows = samples, columns = genes
    X.index.name = "sample"
    X.columns.name = "gene"

    y = clinical.loc[samples, ["PAM50Call_RNAseq", "_PATIENT"]]
    y = y.rename(columns={"PAM50Call_RNAseq": "subtype", "_PATIENT": "patient"})
    y.index.name = "sample"

    assert X.index.equals(y.index), "Expression and labels are misaligned"
    assert X.columns.is_unique, "Duplicate gene names in expression matrix"

    PROCESSED.mkdir(parents=True, exist_ok=True)
        # Stored genes x samples: Parquet reads 821 columns much faster than 20,530
    X.T.to_parquet(PROCESSED / "expression_genes_by_samples.parquet")
    y.to_parquet(PROCESSED / "labels.parquet")

    print(f"Saved {X.shape[0]} samples x {X.shape[1]} genes")
    print(y["subtype"].value_counts().to_string())


if __name__ == "__main__":
    main()
