"""Draws see-through layers that the app stretches over the whole photo: where the model looked, and the leaf found."""
import base64

import cv2
import numpy as np

SIZE = 224


def to_png_base64(heat: np.ndarray) -> str:
    # Cubic turns the model's coarse 7 x 7 squares into smooth areas.
    heat = np.clip(cv2.resize(heat.astype(np.float32), (SIZE, SIZE), interpolation=cv2.INTER_CUBIC), 0, 1)
    # Yellow where the model looked a little, red where it looked most.
    bgra = np.zeros((SIZE, SIZE, 4), np.uint8)
    bgra[..., 1] = (230 * (1 - heat)).astype(np.uint8)
    bgra[..., 2] = 240
    bgra[..., 3] = (190 * np.sqrt(heat)).astype(np.uint8)
    return _png(bgra)


def leaf_layer(leaf: np.ndarray, damage: np.ndarray) -> str:
    """Dark over everything that isn't the leaf, pink over the damage."""
    bgra = np.zeros((*leaf.shape, 4), np.uint8)
    bgra[leaf == 0] = (30, 20, 20, 205)
    bgra[damage > 0] = (200, 0, 255, 150)
    return _png(bgra)


def _png(bgra: np.ndarray) -> str:
    return base64.b64encode(cv2.imencode(".png", bgra)[1].tobytes()).decode()
