"""Print the results of finished runs as short text: python -m src.summary results/banana results/mango"""
import json
import sys
from pathlib import Path


def _read(file):
    return json.loads(file.read_text()) if file.exists() else None


def summary(run):
    run = Path(run)
    m = _read(run / "metrics.json")
    if m is None:
        return f"{run.name}: not finished"
    t, names = m["test"], sorted(_read(run / "class_index.json").items(), key=lambda kv: kv[1])
    biggest = max(map(sum, t["confusion_matrix"])) / t["n"]
    lines = [f"== {run.name} ==", f"code {m['git_hash'][:12]}, seed {m['seed']}, {m['device']}, {len(m['history'])} epochs, best {m['best_epoch']}",
             f"validation accuracy {m['best_val_acc']:.1%}",
             f"test accuracy {t['accuracy']:.1%} on {t['n']} photos, macro F1 {t['macro_f1']:.3f} (always guessing the largest class: {biggest:.1%})"]
    lines += [f"  {n}: found {t['per_class'][n]['recall']:.0%} of {t['per_class'][n]['support']:.0f}, right when named {t['per_class'][n]['precision']:.0%}" for n, _ in names]
    lines.append("confusion matrix (rows are the true class): " + json.dumps(t["confusion_matrix"]))
    if c := _read(run / "calibration.json"):
        lines.append(f"temperature {c['temperature']}, not sure below {c['threshold']:.0%}, validation {json.dumps(c['validation']['with_threshold'])}")
    else:
        lines.append("confidence score: not calibrated")
    if b := _read(run / "background_test.json"):
        lines.append("background test: " + ", ".join(f"{k} {v['accuracy']:.1%}" for k, v in b.items()))
    return "\n".join(lines)


if __name__ == "__main__":
    print("\n\n".join(map(summary, sys.argv[1:])))
