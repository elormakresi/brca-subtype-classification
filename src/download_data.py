"""Download TCGA BRCA expression and clinical data from UCSC Xena."""

from pathlib import Path
import urllib.request

BASE_URL = "https://tcga.xenahubs.net/download/"
FILES = {
    "TCGA.BRCA.sampleMap%2FHiSeqV2.gz": "HiSeqV2.gz",
    "TCGA.BRCA.sampleMap%2FHiSeqV2.json": "HiSeqV2.json",
    "TCGA.BRCA.sampleMap%2FBRCA_clinicalMatrix": "BRCA_clinicalMatrix.tsv",
    "TCGA.BRCA.sampleMap%2FBRCA_clinicalMatrix.json": "BRCA_clinicalMatrix.json",
}
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for remote_name, local_name in FILES.items():
        dest = RAW_DIR / local_name
        if dest.exists():
            print(f"Already downloaded: {local_name}")
            continue
        print(f"Downloading {local_name} ...")
        partial = dest.with_suffix(dest.suffix + ".part")
        urllib.request.urlretrieve(BASE_URL + remote_name, partial)
        partial.rename(dest)
        print(f"  saved {dest.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()