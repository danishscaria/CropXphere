"""The confidence score. The scores here are drawn from known odds, so the right answers are known too."""
import csv
import json
from dataclasses import replace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from src.calibrate import (at_threshold, calibrate, choose_threshold, fit_temperature, measure, reliability, softmax)

from .conftest import SAMPLES, send


def drawn(n=20000, too_sure=2.5, seed=0):
    """Honest odds for 4 classes, true classes drawn from those odds, and scores that exaggerate them."""
    rng = np.random.default_rng(seed)
    honest = rng.normal(0, 1.5, (n, 4))
    labels = (softmax(honest).cumsum(1) < rng.random((n, 1))).sum(1)
    return honest * too_sure, labels


def test_softmax():
    shares = softmax(np.array([[1000.0, 0.0], [0.0, 0.0]]))
    assert shares.tolist() == [[1, 0], [0.5, 0.5]]
    assert softmax(np.array([2.0, 0.0]), 2)[0] == pytest.approx(np.e / (np.e + 1))


@pytest.mark.parametrize("too_sure", [0.5, 1.0, 2.5])
def test_finds_how_much_the_scores_exaggerate(too_sure):
    logits, labels = drawn(too_sure=too_sure)
    assert fit_temperature(logits, labels) == pytest.approx(too_sure, rel=0.05)


def test_temperature_makes_confidence_honest_on_new_photos():
    t = fit_temperature(*drawn(seed=1))
    m = measure(*drawn(seed=2), t, 0.5)
    assert m["ece_before"] > 0.1 and m["ece_after"] < 0.02
    logits = drawn(seed=2)[0]
    assert (softmax(logits, t).argmax(1) == logits.argmax(1)).all()


def test_refuses_when_validation_says_nothing():
    labels = np.array([0, 1] * 20)
    with pytest.raises(ValueError, match="named correctly"):
        fit_temperature(np.eye(2)[labels], labels)
    with pytest.raises(ValueError, match="almost nothing"):
        fit_temperature(np.eye(2)[1 - labels], labels)


def test_reliability_by_hand():
    ece, rows = reliability(np.array([0.9, 0.9, 0.6, 1.0]), np.array([True, False, True, True]))
    assert [(r["photos"], r["accuracy"]) for r in rows] == [(1, 1), (2, 0.5), (1, 1)]
    assert ece == pytest.approx((0.4 + 2 * 0.4 + 0) / 4)


def test_threshold_is_the_lowest_that_reaches_the_target():
    confidence = np.repeat([0.55, 0.75, 0.95], 40)
    right = np.concatenate([np.arange(40) < k for k in (20, 34, 40)])
    threshold, curve = choose_threshold(confidence, right, 0.9)
    assert threshold == 0.56  # 74 of 80 right; with the 0.55 photos it is 94 of 120
    assert at_threshold(confidence, right, threshold) == {
        "threshold": 0.56, "answered": 80, "coverage": 0.6667, "accuracy": 0.925}
    assert curve[0]["threshold"] == 0.5
    with pytest.raises(ValueError, match="more training"):
        choose_threshold(confidence, np.zeros(120, bool), 0.9)
    with pytest.raises(ValueError, match="at least 20"):
        choose_threshold(np.full(10, 0.9), np.ones(10, bool), 0.9)


def test_from_photos_to_the_app(settings, tmp_path, leaf_photo, monkeypatch):
    """Calibrate a network with random weights, then let the server use the result."""
    torch = pytest.importorskip("torch", reason="needs api/requirements-model.txt")
    yaml = pytest.importorskip("yaml")
    from src.gradcam import TrainedRun
    from src.models import HybridNet

    run = tmp_path / "models" / "banana"
    run.mkdir(parents=True)
    torch.save(HybridNet(4, pretrained=False).state_dict(), run / "best.pt")
    (run / "config.yaml").write_text(yaml.safe_dump(
        {"data": {"image_size": 224, "norm": "imagenet"}, "model": {"backbone": "densenet121", "pretrained": True}}))
    names = ["cordana", "healthy", "pestalotiopsis", "sigatoka"]
    (run / "class_index.json").write_text(json.dumps({n: i for i, n in enumerate(names)}))

    # The network is random, so its scores are replaced by drawn ones. Files, split and server are the real ones.
    logits, labels = drawn(400)
    queue = iter(logits)
    monkeypatch.setattr(TrainedRun, "scores", lambda self, photo: next(queue))
    split = tmp_path / "split.csv"
    with split.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "label", "split"])
        w.writerow(["must-not-be-read.jpg", "healthy", "train"])
        w.writerows(["banana-leaf-spot.jpg", names[y], "val" if i < 300 else "test"] for i, y in enumerate(labels))

    report = calibrate(run, split, SAMPLES, 0.9, test=True)
    assert (report["validation"]["photos"], report["test"]["photos"]) == (300, 100)
    assert report["validation"]["with_threshold"]["accuracy"] >= 0.9

    answers = {"sure": [0, 0, 0, 40.0], "unsure": [0, 0, 0, 1.0]}
    for kind, status in (("sure", "ok"), ("unsure", "uncertain")):
        scores = np.array(answers[kind])
        monkeypatch.setattr(TrainedRun, "explain", lambda self, photo, s=scores: (s, None))
        from api.main import create_app
        with TestClient(create_app(replace(settings, model_dir=run.parent))) as c:
            assert c.get("/health").json()["model_version"] == "banana"
            body = send(c, leaf_photo).json()
        assert body["status"] == status
        assert body["confidence"] == pytest.approx(softmax(scores, report["temperature"]).max(), abs=1e-4)

    # A newer best.pt must not use the old numbers.
    torch.save(HybridNet(4, pretrained=False).state_dict(), run / "best.pt")
    with TestClient(create_app(replace(settings, model_dir=run.parent))) as c:
        assert c.get("/health").json()["model_version"] == "banana (not calibrated)"
