"""Download the leaf photos from their official pages and check them against the saved splits.

    python -m src.download banana mango

About 55 MB and 110 MB. BananaLSD is CC BY 4.0 and MangoLeafBD is CC BY-NC 3.0 (no commercial use); cite both.
"""
import argparse
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from .data import verify_files

# zip address, folder in the zip that holds one folder per class, where it goes, split file
SETS = {
    "banana": ("https://data.mendeley.com/public-api/zip/9tb7k297ff/download/1", "OriginalSet",
               "data/raw/BananaLSD/OriginalSet", "data/splits/bananalsd.csv"),
    "mango": ("https://data.mendeley.com/public-api/zip/hxsnvwty3r/download/1", "MangoLeafBD Dataset",
              "data/raw/MangoLeafBD", "data/splits/mangoleafbd.csv"),
}


def unpack(archive, folder, target):
    """Copy only <folder>/<class>/<photo> out of the zip."""
    n = 0
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            parts = info.filename.split("/")
            if info.is_dir() or len(parts) < 3 or parts[-3] != folder or ".." in parts:
                continue
            out = Path(target) / parts[-2] / parts[-1]
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst)
            n += 1
    return n


def get(crop):
    url, folder, target, split = SETS[crop]
    df = pd.read_csv(split)
    try:
        verify_files(df, target)
        print(f"{crop}: already here, {len(df)} photos checked")
        return
    except RuntimeError:
        pass
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "photos.zip"
        print(f"{crop}: downloading from {url}", flush=True)
        # Mendeley refuses Python's standard client name, so the request says what it is
        request = urllib.request.Request(url, headers={"User-Agent": "leaf-dataset-downloader/1.0"})
        with urllib.request.urlopen(request, timeout=60) as r, open(archive, "wb") as f:
            shutil.copyfileobj(r, f)
        unpack(archive, folder, target)
    verify_files(df, target)
    print(f"{crop}: {len(df)} photos in {target}, all the same as when the split was made")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("crops", nargs="+", choices=SETS)
    for c in a.parse_args().crops:
        get(c)
