"""The model that names the disease.

`StandIn` makes answers up, so everything around it can be built and tested before training.
To plug in the trained model, write a class with the same attributes and `predict` method, and
return it from `load_model`. Nothing else on the server or in the web app has to change.
"""
from dataclasses import dataclass
from typing import Protocol

import cv2
import numpy as np

from .leaf import LeafCheck


@dataclass
class Prediction:
    scores: dict[str, float]  # class id -> calibrated confidence, only for the chosen crop's classes
    heat: np.ndarray | None   # 0 to 1, any size, covering the whole photo


class Model(Protocol):
    version: str
    sample: bool      # True puts the "made up" label on every answer
    threshold: float  # below this confidence the answer is "not sure"

    def predict(self, photo: np.ndarray, class_ids: list[str], check: LeafCheck,
                sample_answer: str | None) -> Prediction: ...


class StandIn:
    version = "stand-in"
    sample = True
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


def load_model() -> Model:
    return StandIn()
