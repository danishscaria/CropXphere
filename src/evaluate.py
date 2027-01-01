"""Test-set metrics for a finished run: python -m src.evaluate results/<run_id>"""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import torch, yaml
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from torch.utils.data import DataLoader
from .data import LeafDataset
from .models import build_model
from .transforms import build_transforms


@torch.no_grad()
def predict(model, loader, device):
    model.eval(); logits, ys = [], []
    for x, y in loader:
        logits.append(model(x.to(device)).float().cpu()); ys.append(y)
    return torch.cat(logits), torch.cat(ys)


def compute_metrics(y, pred, names):
    ids = list(range(len(names)))
    p, r, f, _ = precision_recall_fscore_support(y, pred, labels=ids, average="macro", zero_division=0)
    return {"n": len(y), "accuracy": accuracy_score(y, pred), "macro_precision": p, "macro_recall": r, "macro_f1": f,
            "per_class": classification_report(y, pred, labels=ids, target_names=names, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y, pred, labels=ids).tolist()}


def evaluate_run(run, split="test"):
    run = Path(run)
    cfg = yaml.safe_load((run / "config.yaml").read_text())
    index = json.loads((run / "class_index.json").read_text())
    device = "cuda" if torch.cuda.is_available() else "cpu"
    cfg["model"]["pretrained"] = False                         # the checkpoint supplies every weight
    model = build_model(cfg, len(index)).to(device)
    model.load_state_dict(torch.load(run / "best.pt", map_location=device, weights_only=True))
    d = cfg["data"]
    df = pd.read_csv(d["split_csv"]); df = df[df.split == split]
    dl = DataLoader(LeafDataset(df, d["raw_dir"], index, build_transforms(False, d["image_size"], d["norm"])),
                    batch_size=d["batch_size"], num_workers=d["num_workers"])
    logits, y = predict(model, dl, device)
    names = sorted(index, key=index.get)
    m = compute_metrics(y.tolist(), logits.argmax(1).tolist(), names)
    cm = m["confusion_matrix"]
    fig, ax = plt.subplots(figsize=(6, 5)); ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(names)), names, rotation=45, ha="right"); ax.set_yticks(range(len(names)), names)
    for i, row in enumerate(cm):
        for j, v in enumerate(row):
            ax.text(j, i, v, ha="center", va="center", color="white" if v > max(map(max, cm)) / 2 else "black")
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); fig.tight_layout(); fig.savefig(run / "confusion.png", dpi=150); plt.close(fig)
    return m


if __name__ == "__main__":
    print(json.dumps(evaluate_run(sys.argv[1]), indent=2))
