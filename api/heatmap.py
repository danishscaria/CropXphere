"""Draws the heat layer: colours on a see-through background, stretched by the app over the whole photo."""
import base64

import cv2
import numpy as np

SIZE = 224


def to_png_base64(heat: np.ndarray) -> str:
    heat = np.clip(cv2.resize(heat.astype(np.float32), (SIZE, SIZE)), 0, 1)
    # Yellow where the model looked a little, red where it looked most.
    bgra = np.zeros((SIZE, SIZE, 4), np.uint8)
    bgra[..., 1] = (230 * (1 - heat)).astype(np.uint8)
    bgra[..., 2] = 240
    bgra[..., 3] = (190 * np.sqrt(heat)).astype(np.uint8)
    return base64.b64encode(cv2.imencode(".png", bgra)[1].tobytes()).decode()
