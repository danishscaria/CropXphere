"""python -m src.train --config configs/hybrid.yaml [--run-id NAME] [--set train.epochs=3 ...]

Progress is saved after every epoch in <out>/<run-id>/last.pt. If training was cut off, give the same command with
--resume: it goes on after the last finished epoch, and does nothing if the run was already complete.
"""
import argparse, json, math, os, time
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import torch, yaml
from torch import nn
from torch.utils.data import DataLoader, WeightedRandomSampler
from .config import load_config
from .data import LeafDataset, check_splits, class_index, verify_files
from .evaluate import evaluate_run
from .models import build_model, count_params
from .transforms import build_transforms
from .utils import git_hash, save_json, seed_worker, set_seed


def make_loaders(cfg, df, index):
    d, t = cfg["data"], cfg["train"]
    g = torch.Generator().manual_seed(cfg["seed"])
    out = {}
    for split in ("train", "val"):
        sub, train = df[df.split == split], split == "train"
        ds = LeafDataset(sub, d["raw_dir"], index, build_transforms(train, d["image_size"], d["norm"], d["augment"]))
        sampler = None
        if train and t["weighted_sampler"]:
            w = 1.0 / sub.label.map(sub.label.value_counts())
            sampler = WeightedRandomSampler(torch.tensor(w.to_numpy()), len(sub), generator=g)
        out[split] = DataLoader(ds, batch_size=d["batch_size"], shuffle=train and sampler is None, sampler=sampler,
                                num_workers=d["num_workers"], worker_init_fn=seed_worker, generator=g,
                                pin_memory=torch.cuda.is_available())
    return out


def run_epoch(model, loader, loss_fn, device, opt=None, scaler=None, amp=False, accum=1):
    train = opt is not None
    model.train(train)
    total = correct = n = 0
    with torch.set_grad_enabled(train):
        for i, (x, y) in enumerate(loader):
            x, y = x.to(device), y.to(device)
            with torch.autocast(device, enabled=amp):
                out = model(x); loss = loss_fn(out, y)
            if not torch.isfinite(loss):
                raise RuntimeError("loss is not finite")
            if train:
                start = i - i % accum
                scaler.scale(loss / min(accum, len(loader) - start)).backward()
                if (i + 1) % accum == 0 or i + 1 == len(loader):
                    scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True)
            total += loss.item() * len(y); correct += (out.argmax(1) == y).sum().item(); n += len(y)
    return total / n, correct / n


def save_atomic(obj, path):
    """A stop halfway through saving must not leave a broken file."""
    tmp = path.with_suffix(".tmp")
    torch.save(obj, tmp); os.replace(tmp, path)


def train(cfg, run_id, out="results", resume=False):
    run = Path(out) / run_id
    if resume and (run / "metrics.json").exists():
        print(f"{run} is already complete")
        return json.loads((run / "metrics.json").read_text())
    last = run / "last.pt"
    if run.exists() and not resume:
        raise FileExistsError(f"{run} exists. Use --resume to go on with it, or another --run-id")
    if last.exists() and yaml.safe_load((run / "config.yaml").read_text()) != cfg:
        raise ValueError(f"{run} was started with other settings. Use another --run-id")
    run.mkdir(parents=True, exist_ok=True)
    set_seed(cfg["seed"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    d, t = cfg["data"], cfg["train"]
    df = pd.read_csv(d["split_csv"])
    if problems := check_splits(df):
        raise RuntimeError("split leaks:\n" + "\n".join(problems))
    verify_files(df, d["raw_dir"])
    index = class_index(df)
    (run / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False)); save_json(index, run / "class_index.json")
    loaders = make_loaders(cfg, df, index)
    model = build_model(cfg, len(index)).to(device)
    total, trainable = count_params(model)
    print(f"device={device} params={total:,} trainable={trainable:,} train={len(loaders['train'].dataset)} val={len(loaders['val'].dataset)}")
    back = [p for n, p in model.named_parameters() if p.requires_grad and n.startswith("backbone.")]
    rest = [p for n, p in model.named_parameters() if p.requires_grad and not n.startswith("backbone.")]
    opt = torch.optim.AdamW([{"params": back, "lr": t["lr_backbone"]}, {"params": rest, "lr": t["lr_head"]}],
                            weight_decay=t["weight_decay"])
    sched = {"cosine": lambda: torch.optim.lr_scheduler.CosineAnnealingLR(opt, t["epochs"]), "constant": lambda: None}[t["scheduler"]]()
    amp = t["amp"] and device == "cuda"
    scaler = torch.amp.GradScaler(device, enabled=amp)
    loss_fn = nn.CrossEntropyLoss(label_smoothing=t["label_smoothing"])
    hist, best, best_epoch = [], -math.inf, 0
    if last.exists():
        # The shuffling differs from a run without a stop, so the numbers can differ slightly too.
        state = torch.load(last, map_location=device, weights_only=True)
        model.load_state_dict(state["model"]); opt.load_state_dict(state["opt"]); scaler.load_state_dict(state["scaler"])
        if sched:
            sched.load_state_dict(state["sched"])
        hist, best, best_epoch = state["hist"], state["best"], state["best_epoch"]
        set_seed(cfg["seed"] + len(hist))
        print(f"going on after epoch {len(hist)}")
    for ep in range(len(hist) + 1, t["epochs"] + 1):
        if t["early_stop_patience"] and hist and hist[-1]["epoch"] - best_epoch >= t["early_stop_patience"]:
            print("early stop"); break
        t0 = time.time()
        tl, ta = run_epoch(model, loaders["train"], loss_fn, device, opt, scaler, amp, t["accum_steps"])
        vl, va = run_epoch(model, loaders["val"], loss_fn, device, amp=amp)
        if sched:
            sched.step()
        hist.append({"epoch": ep, "train_loss": tl, "train_acc": ta, "val_loss": vl, "val_acc": va, "seconds": round(time.time() - t0, 1)})
        print(" ".join(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}" for k, v in hist[-1].items()), flush=True)
        if va > best:
            best, best_epoch = va, ep
            save_atomic(model.state_dict(), run / "best.pt")
        save_atomic({"model": model.state_dict(), "opt": opt.state_dict(), "scaler": scaler.state_dict(),
                     "sched": sched.state_dict() if sched else None, "hist": hist, "best": best, "best_epoch": best_epoch}, last)
    h = pd.DataFrame(hist)
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    for a, k in zip(ax, ("loss", "acc")):
        a.plot(h.epoch, h[f"train_{k}"], marker="o", label="train"); a.plot(h.epoch, h[f"val_{k}"], marker="o", label="val")
        a.set_xlabel("epoch"); a.set_ylabel(k); a.legend()
    fig.tight_layout(); fig.savefig(run / "curves.png", dpi=150); plt.close(fig)
    metrics = {"run_id": run_id, "git_hash": git_hash(), "seed": cfg["seed"], "device": device, "params_total": total,
               "params_trainable": trainable, "best_epoch": best_epoch, "best_val_acc": best, "history": hist, "test": evaluate_run(run)}
    save_json(metrics, run / "metrics.json")
    last.unlink(missing_ok=True)
    print(f"test accuracy={metrics['test']['accuracy']:.4f} macro_f1={metrics['test']['macro_f1']:.4f} -> {run}")
    return metrics


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config", required=True); a.add_argument("--run-id"); a.add_argument("--set", nargs="*", default=[])
    a.add_argument("--out", default="results"); a.add_argument("--resume", action="store_true")
    a = a.parse_args()
    train(load_config(a.config, a.set), a.run_id or f"{Path(a.config).stem}_{time.strftime('%Y%m%d_%H%M%S')}", a.out, a.resume)
