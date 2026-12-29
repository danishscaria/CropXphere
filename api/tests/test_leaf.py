"""Leaf check and severity on drawn leaves. This shows that the code works, not how good it is on real photos."""
import cv2
import numpy as np
import pytest

from api import leaf

GREEN, BROWN, WALL = (80, 150, 70), (110, 65, 30), (215, 210, 200)


def drawn(damaged_share: float) -> np.ndarray:
    photo = np.full((600, 800, 3), WALL, np.uint8)
    cv2.ellipse(photo, (400, 300), (300, 200), 0, 0, 360, GREEN, -1)
    if damaged_share:
        k = damaged_share ** 0.5
        cv2.ellipse(photo, (400, 300), (round(300 * k), round(200 * k)), 0, 0, 360, BROWN, -1)
    return photo


@pytest.mark.parametrize("share, level", [(0, "early"), (0.05, "early"), (0.2, "moderate"), (0.45, "severe")])
def test_severity_is_close_to_the_drawn_damage(share, level):
    s = leaf.severity(leaf.inspect(drawn(share)))
    assert s.level == level and abs(s.lesion_area_pct - 100 * share) < 3


@pytest.mark.parametrize("colour", [WALL, BROWN, (0, 0, 0), (255, 255, 255), (225, 175, 150), (120, 170, 230)])
def test_plain_surfaces_are_not_leaves(colour):
    check = leaf.inspect(np.full((300, 400, 3), colour, np.uint8))
    assert not check.is_leaf and leaf.severity(check) is None


def test_dead_tissue_at_the_edge_of_the_leaf_counts():
    """The dead part cuts into the green from the leaf's edge, so it isn't a hole in the green."""
    photo = drawn(0)
    leaf_area = (photo == GREEN).all(axis=2)
    dead = np.zeros(leaf_area.shape, np.uint8)
    cv2.ellipse(dead, (400, 480), (110, 130), 0, 0, 360, 1, -1)
    dead = (dead > 0) & leaf_area
    photo[dead] = BROWN
    s = leaf.severity(leaf.inspect(photo))
    assert abs(s.lesion_area_pct - 100 * dead.sum() / leaf_area.sum()) < 3


def test_the_sheet_behind_a_curved_leaf_is_not_damage():
    photo = drawn(0)
    cv2.ellipse(photo, (400, 80), (260, 130), 0, 0, 360, WALL, -1)
    assert leaf.severity(leaf.inspect(photo)).lesion_area_pct < 3


def test_a_greyish_leaf_is_found_and_only_its_spot_is_damage():
    photo = np.full((400, 400, 3), (138, 146, 124), np.uint8)
    cv2.circle(photo, (200, 200), 60, (125, 85, 60), -1)
    s = leaf.severity(leaf.inspect(photo))
    assert s is not None and abs(s.lesion_area_pct - 7.1) < 2


def test_the_same_photo_gets_the_same_answer():
    photo = drawn(0.2)
    assert len({leaf.severity(leaf.inspect(photo)).lesion_area_pct for _ in range(3)}) == 1


def test_very_small_pictures_do_not_crash():
    leaf.inspect(np.full((1, 1, 3), GREEN, np.uint8))
