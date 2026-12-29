"""Makes the confidence score honest, and finds the limit for "not sure".

A trained network is often too sure of itself: it may say 95% and be right 80% of the time. This step uses the
validation photos, which the network did not learn from, to find two numbers:

    temperature.json   Every score is divided by this number before it becomes a percentage. Over 1 makes the network
                       less sure, under 1 makes it more sure. It never changes which disease comes first.
    threshold.json     Below this confidence the app says "not sure" and names no disease. It is the lowest limit at
                       which the answers that are still given are right as often as --target asks.

    python -m src.calibrate models/banana --split data/splits/bananalsd.csv --raw data/raw/BananaLSD/OriginalSet

Both numbers come from the validation photos only. Add --test, once, for the numbers of the report: it measures the
same settings on the test photos and changes nothing. Everything measured is saved in calibration.json.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

LOW_T, HIGH_T = 0.05, 20.0
MIN_THRESHOLD = 0.50  # never name a disease that the model itself finds less likely than not
MIN_ANSWERED = 20     # fewer photos than this say too little about how often the model is right


def softmax(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    """Scores of any size to shares that add up to 1. The last axis holds the classes."""
    z = np.asarray(logits, np.float64) / temperature
    e = np.exp(z - z.max(-1, keepdims=True))
    return e / e.sum(-1, keepdims=True)


def _loss(logits: np.ndarray, labels: np.ndarray, temperature: float) -> float:
    """Average surprise at the true class (negative log-likelihood). It is lowest when the shares are honest."""
    z = logits / temperature
    z = z - z.max(1, keepdims=True)
    return float((np.log(np.exp(z).sum(1)) - z[np.arange(len(labels)), labels]).mean())


def fit_temperature(logits: np.ndarray, labels: np.ndarray) -> float:
    """The temperature with the lowest loss. The loss has a single valley, so the search can halve in on it."""
    logits = np.asarray(logits, np.float64)
    if (logits.argmax(1) == labels).all():
        raise ValueError("every validation photo was named correctly, so they can't show how sure the model should be; "
                         "use more or harder validation photos")
    low, high = np.log(LOW_T), np.log(HIGH_T)
    for _ in range(100):
        a, b = low + (high - low) / 3, high - (high - low) / 3
        if _loss(logits, labels, np.exp(a)) < _loss(logits, labels, np.exp(b)):
            high = b
        else:
            low = a
    t = float(np.exp((low + high) / 2))
    if t > HIGH_T * 0.99 or t < LOW_T * 1.01:
        raise ValueError(f"no sensible temperature between {LOW_T} and {HIGH_T}; the model's scores say almost nothing")
    return t


def reliability(confidence: np.ndarray, right: np.ndarray, bins: int = 10) -> tuple[float, list[dict]]:
    """How far confidence and accuracy are apart (ECE, 0 is perfect), and the table behind it."""
    group = np.clip(np.ceil(confidence * bins).astype(int) - 1, 0, bins - 1)
    ece, rows = 0.0, []
    for b in np.unique(group):
        inside = group == b
        said, was = float(confidence[inside].mean()), float(right[inside].mean())
        ece += inside.mean() * abs(said - was)
        rows.append({"from": b / bins, "to": (b + 1) / bins, "photos": int(inside.sum()),
                     "confidence": round(said, 4), "accuracy": round(was, 4)})
    return float(ece), rows


def at_threshold(confidence: np.ndarray, right: np.ndarray, threshold: float) -> dict:
    """What happens with this limit: the share of photos that get an answer, and how often that answer is right."""
    answered = confidence >= threshold
    return {"threshold": threshold, "answered": int(answered.sum()), "coverage": round(float(answered.mean()), 4),
            "accuracy": round(float(right[answered].mean()), 4) if answered.any() else None}


def choose_threshold(confidence: np.ndarray, right: np.ndarray, target: float) -> tuple[float, list[dict]]:
    """The lowest limit that reaches the target, so that as many photos as possible get an answer."""
    curve = [at_threshold(confidence, right, i / 100) for i in range(round(MIN_THRESHOLD * 100), 100)]
    for row in curve:
        if row["answered"] >= MIN_ANSWERED and right[confidence >= row["threshold"]].mean() >= target:
            return row["threshold"], curve
    raise ValueError(f"no limit makes the answers right {target:.0%} of the time on at least {MIN_ANSWERED} photos; "
                     "the model needs more training, or choose a lower --target")


def measure(logits: np.ndarray, labels: np.ndarray, temperature: float, threshold: float) -> dict:
    right = logits.argmax(1) == labels
    before, after = softmax(logits).max(1), softmax(logits, temperature).max(1)
    ece, table = reliability(after, right)
    return {"photos": len(labels), "accuracy": round(float(right.mean()), 4),
            "ece_before": round(reliability(before, right)[0], 4), "ece_after": round(ece, 4),
            "with_threshold": at_threshold(after, right, threshold), "reliability": table}


def fingerprint(weights: Path) -> str:
    """Ties the two files to the weights they were measured on, so that a newer best.pt can't use old numbers."""
    with weights.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_split(split_csv: Path, part: str) -> list[tuple[str, str]]:
    """(path, label) for every photo in one part of the split: train, val or test."""
    with split_csv.open(encoding="utf-8", newline="") as f:
        rows = [(r["path"], r["label"]) for r in csv.DictReader(f) if r["split"] == part]
    if not rows:
        raise ValueError(f"{split_csv} has no '{part}' photos")
    return rows


def scores_for(run, raw: Path, rows: list[tuple[str, str]]) -> tuple[np.ndarray, np.ndarray]:
    """The network's raw scores and the true classes. Uses the app's own steps, so both see a photo the same way."""
    from PIL import Image

    unknown = {label for _, label in rows} - set(run.classes)
    if unknown:
        raise ValueError(f"the model does not know these classes: {', '.join(sorted(unknown))}")
    logits = []
    for path, _ in rows:
        with Image.open(raw / path) as im:
            logits.append(run.scores(np.asarray(im.convert("RGB"))))
    return np.stack(logits), np.array([run.classes.index(label) for _, label in rows])


def calibrate(folder: Path, split_csv: Path, raw: Path, target: float = 0.95, test: bool = False) -> dict:
    from .gradcam import TrainedRun

    run = TrainedRun(folder)
    logits, labels = scores_for(run, raw, read_split(split_csv, "val"))
    temperature = round(fit_temperature(logits, labels), 4)
    confidence, right = softmax(logits, temperature).max(1), logits.argmax(1) == labels
    threshold, curve = choose_threshold(confidence, right, target)
    report = {"temperature": temperature, "threshold": threshold, "target": target,
              "validation": measure(logits, labels, temperature, threshold), "risk_coverage": curve}
    if test:
        report["test"] = measure(*scores_for(run, raw, read_split(split_csv, "test")), temperature, threshold)

    weights = fingerprint(folder / "best.pt")
    for name, content in (("calibration.json", report),
                          ("temperature.json", {"temperature": temperature, "weights_sha256": weights}),
                          ("threshold.json", {"threshold": threshold, "weights_sha256": weights})):
        (folder / name).write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    return report


def show(name: str, m: dict) -> None:
    kept = m["with_threshold"]
    print(f"\n{name}: {m['photos']} photos, {m['accuracy']:.1%} named correctly")
    print(f"  gap between confidence and accuracy (ECE): {m['ece_before']:.1%} before, {m['ece_after']:.1%} after")
    print(f"  with the limit: {kept['coverage']:.1%} of photos get an answer"
          + ("" if kept["accuracy"] is None else f", and {kept['accuracy']:.1%} of those answers are right"))
    print("  confidence   photos   app says   really right")
    for r in m["reliability"]:
        print(f"  {r['from']:>4.0%} - {r['to']:<4.0%} {r['photos']:>7}   {r['confidence']:>8.1%}   {r['accuracy']:>12.1%}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run", type=Path, help="folder with config.yaml, class_index.json and best.pt")
    p.add_argument("--split", type=Path, required=True, help="the split file that the model was trained with")
    p.add_argument("--raw", type=Path, required=True, help="folder with the original photos")
    p.add_argument("--target", type=float, default=0.95, help="how often a given answer should be right (default 0.95)")
    p.add_argument("--test", action="store_true", help="also measure on the test photos, for the report")
    a = p.parse_args()
    if not 0 < a.target <= 1:
        p.error("--target must be over 0 and at most 1")
    try:
        report = calibrate(a.run, a.split, a.raw, a.target, a.test)
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(f"Not calibrated: {e}")
    print(f"temperature {report['temperature']}, \"not sure\" below {report['threshold']:.0%}")
    show("Validation", report["validation"])
    if a.test:
        show("Test", report["test"])
    print("\nSaved in", a.run)


if __name__ == "__main__":
    main()
