"""Create the fixed 70/10/20 splits and load them.

    python -m src.data --raw data/raw/BananaLSD/OriginalSet --out data/splits/bananalsd.csv
Use the ORIGINAL images only: BananaLSD's augmented folder holds altered copies of the same photos.
"""
import argparse, json, random
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd
from PIL import Image
from torch.utils.data import Dataset
from .near_duplicates import group_images, sha256

EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
FRACTIONS = {"train": 0.7, "val": 0.1, "test": 0.2}


def scan(raw):
    raw = Path(raw)
    if not raw.is_dir():
        raise FileNotFoundError(f"{raw} not found. Download the dataset first (see README).")
    if any("augment" in p.lower() for p in raw.resolve().parts[-2:]):
        raise ValueError("Point --raw at the original images, not the augmented set.")
    items = []
    for c in sorted(d for d in raw.iterdir() if d.is_dir()):
        items += [(p.relative_to(raw).as_posix(), c.name) for p in c.rglob("*") if p.suffix.lower() in EXTS]
    items.sort()
    if len({l for _, l in items}) < 2:
        raise ValueError(f"Expected one folder per class with images in {raw}")
    return items


def _assign(groups, targets, rng):
    """Largest groups first, each to the bucket furthest below its target."""
    groups = sorted(groups); rng.shuffle(groups); groups.sort(key=len, reverse=True)
    n, filled, out = sum(map(len, groups)), dict.fromkeys(targets, 0), {}
    for g in groups:
        b = max(targets, key=lambda k: targets[k] * n - filled[k])
        filled[b] += len(g)
        out.update(dict.fromkeys(g, b))
    return out


def make_splits(labels, group_ids, seed=42, folds=5):
    members = defaultdict(list)
    for i, g in enumerate(group_ids):
        members[g].append(i)
    by_class = defaultdict(list)
    for m in members.values():
        by_class[min(Counter(labels[i] for i in m).items(), key=lambda kv: (-kv[1], kv[0]))[0]].append(m)
    split, fold = {}, {}
    for c in sorted(by_class):
        s = _assign(by_class[c], FRACTIONS, random.Random(f"{seed}-{c}"))
        split.update(s)
        rest = [m for m in by_class[c] if s[m[0]] != "test"]
        fold.update(_assign(rest, {k: 1 / folds for k in range(folds)}, random.Random(f"{seed}-cv-{c}")))
    n = len(labels)
    return [split[i] for i in range(n)], [fold.get(i, -1) for i in range(n)]


def check_splits(df):
    """Return a list of leak problems; empty means clean."""
    out = []
    for col, what in (("sha256", "identical file"), ("group", "same-leaf group")):
        for name, d in (("split", df), ("cv_fold", df[df.cv_fold >= 0])):
            bad = d.groupby(col)[name].nunique()
            out += [f"{what} {k} is in more than one {name}" for k in bad[bad > 1].index]
    if ((df.split == "test") != (df.cv_fold == -1)).any():
        out.append("test images must stay out of cross-validation")
    return out


def create(raw, out, seed=42, workers=4, burst_seconds=None, leaf_only=False):
    items = scan(raw)
    paths, labels = [Path(raw) / p for p, _ in items], [l for _, l in items]
    groups, hashes, pairs = group_images(paths, workers, burst_seconds, leaf_only)
    split, fold = make_splits(labels, groups, seed)
    names = [p for p, _ in items]
    df = pd.DataFrame({"path": names, "label": labels, "split": split, "cv_fold": fold,
                       "group": [names[g] for g in groups], "sha256": hashes})
    problems = check_splits(df)
    if problems:
        raise RuntimeError("\n".join(problems))
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, lineterminator="\n")
    pd.DataFrame([(names[i], names[j], m, k, round(s, 4)) for i, j, m, k, s in pairs],
                 columns=["path_a", "path_b", "method", "inliers", "score"]
                 ).to_csv(out.with_name(out.stem + "_near_duplicates.csv"), index=False, lineterminator="\n")
    with open(out.with_name(out.stem + "_class_index.json"), "w") as f:
        json.dump(class_index(df), f, indent=2)
    sizes, mixed = df.group.value_counts(), df.groupby("group").label.nunique()
    print(pd.crosstab(df.label, df.split, margins=True)[["train", "val", "test", "All"]])
    print(f"linked pairs: {len(pairs)} | groups with >1 image: {(sizes > 1).sum()} | largest group: {sizes.max()}"
          f" | groups with conflicting labels: {(mixed > 1).sum()}")
    return df


def class_index(df):
    return {c: i for i, c in enumerate(sorted(df.label.unique()))}


class LeafDataset(Dataset):
    def __init__(self, df, raw, index, transform):
        self.items = [(Path(raw) / p, index[l]) for p, l in zip(df.path, df.label)]
        self.transform = transform

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        p, y = self.items[i]
        with Image.open(p) as im:
            return self.transform(im.convert("RGB")), y


def verify_files(df, raw):
    """Fail if the images on disk differ from the ones the split was made from."""
    bad = [p for p, h in zip(df.path, df.sha256) if not (Path(raw) / p).is_file() or sha256(Path(raw) / p) != h]
    if bad:
        raise RuntimeError(f"{len(bad)} images missing or changed since the split was made, e.g. {bad[0]}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--raw", required=True); a.add_argument("--out", required=True)
    a.add_argument("--seed", type=int, default=42); a.add_argument("--workers", type=int, default=4)
    a.add_argument("--burst-seconds", type=float, help="keep photos taken this close together in one split (needs times in file names)")
    a.add_argument("--leaf-only", action="store_true", help="photos on a plain table: compare the leaves, not the table")
    a = a.parse_args()
    create(a.raw, a.out, a.seed, a.workers, a.burst_seconds, a.leaf_only)
