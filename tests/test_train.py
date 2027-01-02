import json
import pandas as pd, pytest, torch
import src.train as T
from src.config import load_config
from src.data import create
from .synthetic import make_dataset


def test_a_stopped_run_goes_on(tmp_path, monkeypatch):
    raw, split = tmp_path / "images", tmp_path / "s.csv"
    make_dataset(raw, per_class=10, copies=False); create(raw, split, workers=2)
    cfg = load_config("configs/hybrid.yaml", ["train.epochs=2", "model.pretrained=false", "data.num_workers=0", "data.image_size=224",
                                              "data.batch_size=8", f"data.raw_dir={raw}", f"data.split_csv={split}"])
    real, calls = T.run_epoch, []
    def cut_off(*a, **k):
        calls.append(1)
        if len(calls) == 3:                                    # the first step of epoch 2
            raise KeyboardInterrupt
        return real(*a, **k)
    monkeypatch.setattr(T, "run_epoch", cut_off)
    with pytest.raises(KeyboardInterrupt):
        T.train(cfg, "r", tmp_path)
    assert (tmp_path / "r/last.pt").exists() and not (tmp_path / "r/metrics.json").exists()
    with pytest.raises(FileExistsError):
        T.train(cfg, "r", tmp_path)
    m = T.train(cfg, "r", tmp_path, resume=True)
    assert [h["epoch"] for h in m["history"]] == [1, 2]
    assert not (tmp_path / "r/last.pt").exists()
    n = len(calls); T.train(cfg, "r", tmp_path, resume=True)
    assert len(calls) == n                                     # complete, so nothing runs
