"""Does the model read the leaf, or the table under it?

    python -m src.background_test results/mango

Tests the trained model three times on the test photos: as they are, with the table painted plain grey, and with the
leaf painted plain grey. Only for photos of a leaf on a plain table, such as MangoLeafBD.
How to read it: if accuracy stays far above guessing when the leaf is hidden, the model has learned the tables. A drop
when the table is hidden points the same way, but grey areas are also new to the model, so don't rely on that alone.
The leaf's outline stays visible in both, so shape can still help, and thin stems may
stay visible.
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch
import yaml
from PIL import Image
from torch.utils.data import DataLoader

from .data import LeafDataset
from .evaluate import compute_metrics, predict
from .models import build_model
from .near_duplicates import leaf_mask
from .transforms import build_transforms
from .utils import save_json

GREY = 127


class Hide:
    """Paint the 'table' or the 'leaf' grey, before the model's own steps."""
    def __init__(self, what, then):
        self.what, self.then = what, then

    def __call__(self, im):
        rgb = np.array(im)
        leaf = leaf_mask(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        if self.what == "leaf":
            leaf = cv2.dilate(leaf, np.ones((9, 9), np.uint8))  # no green edge may stay visible
        leaf = leaf > 0
        rgb[leaf if self.what == "leaf" else ~leaf] = GREY
        return self.then(Image.fromarray(rgb))


def run_test(run):
    run = Path(run)
    cfg = yaml.safe_load((run / "config.yaml").read_text())
    index = json.loads((run / "class_index.json").read_text())
    device = "cuda" if torch.cuda.is_available() else "cpu"
    cfg["model"]["pretrained"] = False
    model = build_model(cfg, len(index)).to(device)
    model.load_state_dict(torch.load(run / "best.pt", map_location=device, weights_only=True))
    d = cfg["data"]
    df = pd.read_csv(d["split_csv"]); df = df[df.split == "test"]
    steps, out = build_transforms(False, d["image_size"], d["norm"]), {}
    for name, tf in (("as they are", steps), ("table hidden", Hide("table", steps)), ("leaf hidden", Hide("leaf", steps))):
        dl = DataLoader(LeafDataset(df, d["raw_dir"], index, tf), batch_size=d["batch_size"], num_workers=d["num_workers"])
        logits, y = predict(model, dl, device)
        out[name] = compute_metrics(y.tolist(), logits.argmax(1).tolist(), sorted(index, key=index.get))
        print(f"{name:13s} accuracy {out[name]['accuracy']:.1%}   macro F1 {out[name]['macro_f1']:.3f}")
    print(f"always guessing the largest class: {df.label.value_counts(normalize=True).max():.1%}")
    save_json(out, run / "background_test.json")
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("run")
    run_test(a.parse_args().run)
