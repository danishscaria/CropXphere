"""Cuts the leaf out of a photo with MobileSAM, a ready-made model that finds the outline of a thing from points on it.

It doesn't know what a leaf is, so `leaf.py` chooses the points and still checks that the result is green.
The two model files come from https://github.com/ChaoningZhang/MobileSAM (Apache License 2.0, see mobile_sam/LICENSE).
"""
import logging
import threading
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

log = logging.getLogger("uvicorn.error")

FOLDER = Path(__file__).resolve().parent / "mobile_sam"
SIDE = 1024  # the size the model was made for
STEADY = 0.9       # an outline that hardly moves when the model is made a little stricter or looser can be trusted
HOLDS_POINTS = 0.8  # the right outline has at least this share of the points inside it
MOSTLY_PLANT = 0.6  # a larger outline is also right if at least this much of what it adds has a plant's colours
MEAN, STD = np.float32([123.675, 116.28, 103.53]), np.float32([58.395, 57.12, 57.375])


class MobileSam:
    def __init__(self, folder: Path):
        import onnxruntime

        options = onnxruntime.SessionOptions()
        options.enable_cpu_mem_arena = False  # give memory back after each photo
        self._encoder, self._decoder = (
            onnxruntime.InferenceSession(str(folder / f), options, providers=["CPUExecutionProvider"])
            for f in ("encoder.onnx", "decoder.onnx")
        )
        self._one_at_a_time = threading.Lock()  # each photo needs a lot of memory

    def cut_out(self, photo: np.ndarray, points: np.ndarray, plant: np.ndarray) -> np.ndarray:
        """1 inside the outline, in the size of `plant`, which is True where the photo has the colours of a leaf, healthy or not.

        `points` are x, y pairs on the leaf, from 0 to 1 across and down the photo.
        """
        h, w = photo.shape[:2]
        scale = SIDE / max(h, w)
        nh, nw = max(1, round(h * scale)), max(1, round(w * scale))
        page = np.zeros((SIDE, SIDE, 3), np.float32)
        page[:nh, :nw] = (cv2.resize(photo, (nw, nh), interpolation=cv2.INTER_LINEAR) - MEAN) / STD
        with self._one_at_a_time:
            features = self._encoder.run(None, {"photo": page.transpose(2, 0, 1)[None]})[0]
            masks, _ = self._decoder.run(None, {"features": features, "points": np.float32(points * [nw, nh])[None]})
        # Above 0 is inside. The photo fills only part of the square page.
        ph, pw = plant.shape
        masks = [cv2.resize(cv2.resize(m, (SIDE, SIDE))[:nh, :nw], (pw, ph)) for m in masks]
        where = (points * [pw, ph]).astype(int)
        return _pick(masks, where, plant).astype(np.uint8)


def _pick(masks: list[np.ndarray], points: np.ndarray, plant: np.ndarray) -> np.ndarray:
    """The model answers with a spot, a part and the whole thing. Pick the whole leaf, but not the sheet behind it."""
    masks = sorted(masks, key=lambda m: (m > 0).sum())
    steady = [(m > 1).sum() / max(1, (m > -1).sum()) for m in masks]
    holds = [(m[points[:, 1], points[:, 0]] > 0).mean() for m in masks]
    good = [i for i, s in enumerate(steady) if s >= STEADY and holds[i] >= HOLDS_POINTS]
    best = good[-1] if good else int(np.argmax(steady))
    if len(points) == 1:
        return masks[best] > 0  # the farmer pointed at one leaf, so don't add its neighbours
    for i in range(best + 1, len(masks)):
        added = (masks[i] > 0) & (masks[best] <= 0)
        if added.any() and plant[added].mean() >= MOSTLY_PLANT:
            best = i
    return masks[best] > 0


@lru_cache(1)
def load() -> MobileSam | None:
    """None means it can't run here, and leaf.py then uses its simpler method."""
    try:
        return MobileSam(FOLDER)
    except Exception:
        log.exception("MobileSAM could not be loaded, so leaves are cut out by colour only")
        return None
