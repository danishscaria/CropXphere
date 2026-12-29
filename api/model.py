"""The model that names the disease.

`StandIn` makes answers up, so everything around it can be built and tested before training.
As soon as a trained model is in the `models` folder, `trained.py` takes its place.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np

from .leaf import LeafCheck


@dataclass
class Prediction:
    scores: dict[str, float]  # class id -> calibrated confidence, only for the chosen crop's classes
    heat: np.ndarray | None   # 0 to 1, any size, covering the whole photo
    threshold: float | None = None  # this crop's own limit, if it differs from the model's


class Model(Protocol):
    version: str
    sample: bool      # True puts the "made up" label on every answer
    threshold: float  # below this confidence the answer is "not sure"
    crops: set[str] | None  # the crops it was trained on, or None for all

    def predict(self, photo: np.ndarray, class_ids: list[str], check: LeafCheck,
                sample_answer: str | None) -> Prediction: ...


class StandIn:
    version = "stand-in"
    sample = True
    crops = None
    threshold = 0.60  # made up too; the real one comes from validation photos

    # The same made-up answer for every photo of a crop. Changing it from photo to photo would look like a diagnosis.
    DEFAULTS = {"banana_sigatoka": 0.88, "mango_anthracnose": 0.91}

    def predict(self, photo, class_ids, check, sample_answer=None):
        if sample_answer == "uncertain":
            top, confidence = class_ids[0], 0.46
        elif sample_answer in class_ids:
            top, confidence = sample_answer, 0.90
        else:
            top = next((c for c in class_ids if c in self.DEFAULTS), class_ids[0])
            confidence = self.DEFAULTS.get(top, 0.90)

        others = [c for c in class_ids if c != top]
        weights = [0.5 ** (i + 1) for i in range(len(others))]
        scores = {top: confidence}
        scores.update({c: (1 - confidence) * w / sum(weights) for c, w in zip(others, weights)})

        # Not a real heatmap: it only marks the damaged spots, to try out the display.
        heat = cv2.GaussianBlur(check.damage.astype(np.float32), (0, 0), 12)
        return Prediction(scores, heat / heat.max() if heat.max() > 0 else None)


def load_model(folder: Path) -> Model:
    crops = sorted(p.parent.name for p in folder.glob("*/best.pt"))
    if not crops:
        return StandIn()
    from .trained import Trained  # needs PyTorch, which the stand-in doesn't

    return Trained(folder, crops)
