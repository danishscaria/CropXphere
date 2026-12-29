"""The trained disease model, with real Grad-CAM heat.

Copy a finished training run to `models/<crop>/`, for example `models/banana/`, with these files:
    config.yaml, class_index.json, best.pt      written by the training code
    temperature.json   {"temperature": 1.4}     so that 80% sure means right about 8 times in 10
    threshold.json     {"threshold": 0.7}       below this confidence the answer is "not sure"
The last two come from the validation photos: `python -m src.calibrate models/<crop> --split ... --raw ...`
Install its packages with `pip install -r api/requirements-model.txt`, and start the server again.
"""
import json
import logging
import re
from pathlib import Path

import numpy as np

from src.calibrate import fingerprint, softmax

from .model import Prediction

log = logging.getLogger("uvicorn.error")

UNTUNED_THRESHOLD = 0.60  # a guess, used only until threshold.json exists


def class_id(crop: str, folder_name: str) -> str:
    """'Bacterial Canker' in the mango photos is 'mango_bacterial_canker' everywhere else."""
    return f"{crop}_" + re.sub(r"[^a-z0-9]+", "_", folder_name.lower()).strip("_")


def _number(file: Path, key: str, low: float, high: float, weights: str) -> float | None:
    if not file.exists():
        return None
    content = json.loads(file.read_text(encoding="utf-8"))
    if content.get("weights_sha256", weights) != weights:
        log.warning("%s was measured on another best.pt, so it is not used. Run src.calibrate again", file)
        return None
    value = float(content[key])
    if not low < value <= high:
        raise ValueError(f"{file}: {key} must be over {low} and at most {high}, not {value}")
    return value


class CropModel:
    def __init__(self, crop: str, folder: Path):
        from src.gradcam import TrainedRun

        self.run = TrainedRun(folder)
        self.class_ids = [class_id(crop, name) for name in self.run.classes]
        weights = fingerprint(folder / "best.pt")
        temperature = _number(folder / "temperature.json", "temperature", 0, 100, weights)
        threshold = _number(folder / "threshold.json", "threshold", 0, 1, weights)
        self.tuned = temperature is not None and threshold is not None
        self.temperature, self.threshold = temperature or 1.0, threshold or UNTUNED_THRESHOLD
        if not self.tuned:
            log.warning("%s has no usable temperature.json and threshold.json, so its confidence is not reliable yet", folder)

    def predict(self, photo: np.ndarray) -> Prediction:
        logits, heat = self.run.explain(photo)
        shares = softmax(logits, self.temperature)
        return Prediction(dict(zip(self.class_ids, shares.tolist())), heat, self.threshold)


class Trained:
    """One model for each crop. Crops without a trained model are not offered in the app."""
    sample = False
    threshold = UNTUNED_THRESHOLD  # each prediction carries its own crop's threshold

    def __init__(self, folder: Path, crops: list[str]):
        self._models = {c: CropModel(c, folder / c) for c in crops}
        self.class_ids = {c: m.class_ids for c, m in self._models.items()}
        self.crops = set(crops)
        self.version = ", ".join(f"{c}{'' if m.tuned else ' (not calibrated)'}" for c, m in self._models.items())

    def predict(self, photo, class_ids, check, sample_answer=None) -> Prediction:
        crop = next(c for c, ids in self.class_ids.items() if set(ids) == set(class_ids))
        return self._models[crop].predict(photo)
