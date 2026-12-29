"""Finds the leaf in a photo and measures how much of it is damaged, using colour only.

FIRST VERSION. It has not been measured on real leaf photos (stage 4 of the plan, experiment E6).
Known weak spots: a fully brown leaf is not recognised, grass or a green wall can pass as a leaf,
and shadows, yellow veins or several leaves in one photo can change the percentage.
"""
from dataclasses import dataclass

import cv2
import numpy as np

from .schemas import Severity

WORK_SIDE = 512

# OpenCV hue runs from 0 to 179. Plant green, including yellow-green, is roughly 25 to 95.
GREEN_LOW, GREEN_HIGH = (25, 40, 35), (95, 255, 255)
# Inside the leaf, healthy tissue is stricter: yellow halos around a spot count as damage.
HEALTHY_LOW, HEALTHY_HIGH = (31, 40, 35), (95, 255, 255)

MIN_LEAF_SHARE = 0.10  # the leaf must fill at least this much of the photo

# Placeholders until an agriculture expert confirms the scale for each crop (build spec, section 12).
EARLY_BELOW, SEVERE_ABOVE = 10.0, 30.0
SCALE_CONFIRMED = False


@dataclass
class LeafCheck:
    is_leaf: bool
    leaf: np.ndarray    # 1 where the leaf is, at most WORK_SIDE pixels wide or high
    damage: np.ndarray  # 1 where the leaf looks damaged


def _kernel(size: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))


def inspect(photo: np.ndarray) -> LeafCheck:
    h, w = photo.shape[:2]
    scale = min(1.0, WORK_SIDE / max(h, w))
    small = cv2.resize(photo, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(cv2.GaussianBlur(small, (5, 5), 0), cv2.COLOR_RGB2HSV)

    green = cv2.inRange(hsv, GREEN_LOW, GREEN_HIGH)
    green = cv2.morphologyEx(green, cv2.MORPH_OPEN, _kernel(5))

    # Join the green parts, keep the biggest one, and fill its holes, because spots leave holes in the green.
    joined = cv2.morphologyEx(green, cv2.MORPH_CLOSE, _kernel(25))
    leaf = np.zeros_like(joined)
    outlines, _ = cv2.findContours(joined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if outlines:
        cv2.drawContours(leaf, [max(outlines, key=cv2.contourArea)], -1, 1, cv2.FILLED)

    green_share = float((leaf & (green > 0)).mean())
    is_leaf = green_share >= MIN_LEAF_SHARE

    healthy = cv2.inRange(hsv, HEALTHY_LOW, HEALTHY_HIGH)
    # Ignore a thin border, where the leaf blends into the background.
    inner = cv2.erode(leaf, _kernel(7), borderType=cv2.BORDER_CONSTANT, borderValue=1)
    damage = ((inner > 0) & (healthy == 0)).astype(np.uint8)
    damage = cv2.morphologyEx(damage, cv2.MORPH_OPEN, _kernel(3))
    return LeafCheck(is_leaf, leaf, damage)


def severity(check: LeafCheck) -> Severity | None:
    """None means it couldn't be measured, and the app says so."""
    area = int(check.leaf.sum())
    if not check.is_leaf or area == 0:
        return None
    pct = round(100 * float(check.damage.sum()) / area, 1)
    level = "early" if pct < EARLY_BELOW else "moderate" if pct <= SEVERE_ABOVE else "severe"
    return Severity(level=level, lesion_area_pct=pct, scale_confirmed=SCALE_CONFIRMED)
