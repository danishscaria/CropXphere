"""Finds the leaf in a photo and measures how much of it is damaged.

MobileSAM cuts out the leaf (cutout.py). If it can't run, a simpler method with colour and GrabCut takes over.
Damage is marked by colour. Checked by eye, but not yet measured against damage marked by hand (experiment E6).
Known weak spots: a very grey or fully brown leaf can be rejected, while grass or a plain olive-grey surface can pass.
A dark midrib counts as damage, and a damaged spot on the edge of the leaf can be cut off.
"""
import logging
from dataclasses import dataclass

import cv2
import numpy as np

from . import cutout
from .schemas import Severity

log = logging.getLogger("uvicorn.error")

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

GRID = (0.3, 0.5, 0.7)
PART_SHARE = 0.10            # a green part this large, compared with the biggest, belongs to the leaf
MIN_BACKGROUND_SHARE = 0.02  # with less than this around the leaf, there is no background to learn from
MIN_LEAF_SHARE = 0.05   # the leaf must fill at least this much of the photo
MIN_GREEN_SHARE = 0.05  # and at least this much of the leaf must still be green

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


def _tidy(leaf: np.ndarray) -> np.ndarray:
    """Drops loose specks and fills holes, because a hole inside the leaf is a spot that looked like background."""
    outlines, _ = cv2.findContours(leaf, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    biggest = max((cv2.contourArea(o) for o in outlines), default=0)
    tidy = np.zeros_like(leaf)
    cv2.drawContours(tidy, [o for o in outlines if cv2.contourArea(o) >= PART_SHARE * biggest], -1, 1, cv2.FILLED)
    return tidy


def _by_colour(small: np.ndarray, green: np.ndarray) -> np.ndarray:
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

    return _tidy(found)


def _plant_colours(hsv: np.ndarray, green: np.ndarray) -> np.ndarray:
    """True where the photo is green, yellow, brown or nearly black, so also on dead tissue. Paper and sky are not."""
    hue, colour, light = cv2.split(hsv)
    dead = ((hue < 40) | (hue > 150)) & (colour >= 40) & (light >= 20)
    return (green > 0) | dead | (light < 60)


def _points(plant: np.ndarray) -> np.ndarray:
    """Nine points around the middle of the photo, without those on something that can't be a leaf."""
    grid = np.array([(x, y) for y in GRID for x in GRID])
    h, w = plant.shape
    keep = np.array([plant[int(y * h), int(x * w)] for x, y in grid])
    return grid[keep] if keep.any() else grid


def _is_leaf(leaf: np.ndarray, green: np.ndarray) -> bool:
    return leaf.mean() >= MIN_LEAF_SHARE and (green[leaf > 0] > 0).mean() >= MIN_GREEN_SHARE


def _whole_leaf(photo: np.ndarray, small: np.ndarray, green: np.ndarray, plant: np.ndarray,
                tap: tuple[float, float] | None) -> np.ndarray:
    if (green > 0).mean() < MIN_LEAF_SHARE * MIN_GREEN_SHARE:
        return np.zeros_like(green)  # not enough green for a leaf, whatever its outline
    if sam := cutout.load():
        try:
            leaf = sam.cut_out(photo, np.array([tap]) if tap else _points(plant), plant)
            # Smooth ragged edges and small bites, but don't let the edge of the photo eat into the leaf.
            leaf = cv2.morphologyEx(leaf, cv2.MORPH_OPEN, _kernel(3), borderType=cv2.BORDER_REPLICATE)
            leaf = _tidy(cv2.morphologyEx(leaf, cv2.MORPH_CLOSE, _kernel(15), borderType=cv2.BORDER_REPLICATE))
            if tap:  # the farmer pointed at one leaf, so leave out any that lie apart from it
                h, w = leaf.shape
                _, pieces = cv2.connectedComponents(leaf)
                leaf &= (pieces == pieces[int(tap[1] * h), int(tap[0] * w)]).astype(np.uint8)
            # Nothing but paper or sky means that the background was cut out instead of the leaf.
            if leaf.mean() >= MIN_LEAF_SHARE and plant[leaf > 0].mean() >= 0.1:
                return leaf
        except Exception:
            log.exception("MobileSAM failed on this photo, so its leaf is cut out by colour only")
    return _by_colour(small, green)


def inspect(photo: np.ndarray, tap: tuple[float, float] | None = None) -> LeafCheck:
    """`tap` is a point on the leaf, from 0 to 1 across and down the photo, if the farmer has shown it."""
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
    leaf = _whole_leaf(photo, small, green, _plant_colours(hsv, green), tap)
    is_leaf = bool(leaf.any()) and _is_leaf(leaf, green)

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
