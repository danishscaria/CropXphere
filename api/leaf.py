"""Finds the leaf in a photo and measures how much of it is damaged, using colour only.

Checked by eye on banana photos, but not yet measured against leaves marked by hand (experiment E6).
Known weak spots: background that lies close to the leaf, or another leaf behind it, can be counted as leaf. Large dead
areas at the edge of the photo can still be missed. A very grey or fully brown leaf can be rejected, while grass or a
plain olive-grey surface can pass. A dark midrib counts as damage.
"""
from dataclasses import dataclass

import cv2
import numpy as np

from .schemas import Severity

WORK_SIDE = 512

# OpenCV hue runs from 0 to 179. Plant green, including yellow-green, is roughly 25 to 95.
GREEN_LOW, GREEN_HIGH = (25, 40, 35), (95, 255, 255)
# Many real leaves look almost grey. This paler green is used only when there is too little clear green, because a
# cream wall or sheet of paper is also slightly green. PALE_REDNESS keeps most of those out.
PALE_LOW, PALE_HIGH = (25, 15, 35), (100, 255, 200)
PALE_REDNESS = -3
CLEAR_GREEN_SHARE = 0.25
# How much less green than the rest of the leaf a part must be to count as damage. This is on the a* scale of the
# Lab colour space, where green is negative and red is positive.
DAMAGE_STEP, DAMAGE_FRACTION = 8.0, 0.65

PART_SHARE = 0.10            # a green part this large, compared with the biggest, belongs to the leaf
MIN_BACKGROUND_SHARE = 0.02  # with less than this around the leaf, there is no background to learn from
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


def _whole_leaf(small: np.ndarray, green: np.ndarray) -> np.ndarray:
    """1 where the leaf is, including its dead and yellow parts.

    Green only shows roughly where the leaf is. A line drawn tightly around the green parts also takes in the dead
    tissue between them. GrabCut then compares colours with the area outside that line, and removes background.
    """
    leaf = np.zeros_like(green)
    joined = cv2.morphologyEx(green, cv2.MORPH_CLOSE, _kernel(25))
    outlines, _ = cv2.findContours(joined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not outlines:
        return leaf
    # Dead tissue can split one leaf into several green parts, so keep every part that is large enough.
    biggest = max(cv2.contourArea(o) for o in outlines)
    parts = [o for o in outlines if cv2.contourArea(o) >= PART_SHARE * biggest]
    cv2.fillPoly(leaf, [cv2.convexHull(np.vstack(parts))], 1)

    outside = cv2.dilate(leaf, _kernel(9)) == 0
    if outside.mean() < MIN_BACKGROUND_SHARE:
        return leaf  # the leaf fills the photo, so there is no background to compare with

    guess = np.full(leaf.shape, cv2.GC_PR_FGD, np.uint8)
    guess[leaf == 0] = cv2.GC_PR_BGD
    guess[outside] = cv2.GC_BGD
    guess[(leaf > 0) & (cv2.erode(green, _kernel(5)) > 0)] = cv2.GC_FGD
    cv2.setRNGSeed(0)  # the same photo must always get the same answer
    cv2.grabCut(cv2.cvtColor(small, cv2.COLOR_RGB2BGR), guess, None, np.zeros((1, 65)), np.zeros((1, 65)),
                3, cv2.GC_INIT_WITH_MASK)
    found = np.isin(guess, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)

    # Spots can look like the background. A hole inside the leaf is a spot, so fill it.
    outlines, _ = cv2.findContours(found, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    keep = [o for o in outlines if cv2.contourArea(o) >= PART_SHARE * biggest]
    leaf[:] = 0
    cv2.drawContours(leaf, keep, -1, 1, cv2.FILLED)
    return leaf


def inspect(photo: np.ndarray) -> LeafCheck:
    h, w = photo.shape[:2]
    scale = min(1.0, WORK_SIDE / max(h, w))
    small = cv2.resize(photo, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)
    blurred = cv2.GaussianBlur(small, (5, 5), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_RGB2HSV)

    # How red each part is, from about -50 (bright green) to 50 (red).
    redness = cv2.cvtColor(blurred, cv2.COLOR_RGB2LAB)[..., 1].astype(np.float32) - 128

    green = cv2.morphologyEx(cv2.inRange(hsv, GREEN_LOW, GREEN_HIGH), cv2.MORPH_OPEN, _kernel(5))
    if (green > 0).mean() < CLEAR_GREEN_SHARE:
        pale = cv2.inRange(hsv, PALE_LOW, PALE_HIGH)
        pale[redness > PALE_REDNESS] = 0
        green = cv2.morphologyEx(green | pale, cv2.MORPH_OPEN, _kernel(5))
    leaf = _whole_leaf(small, green)

    green_share = float((leaf & (green > 0)).mean())
    is_leaf = green_share >= MIN_LEAF_SHARE

    # Compare each part with the leaf's own green, because the same leaf looks grey in shade and bright in the sun.
    # Yellow halos around a spot count as damage.
    own = min(0.0, float(np.percentile(redness[leaf > 0], 25))) if leaf.any() else 0.0
    limit = own + max(DAMAGE_STEP, DAMAGE_FRACTION * -own)
    # Ignore a thin border, where the leaf blends into the background.
    inner = cv2.erode(leaf, _kernel(7), borderType=cv2.BORDER_CONSTANT, borderValue=1)
    damage = ((inner > 0) & (redness > limit)).astype(np.uint8)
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
