"""Drawn leaf-like images for checking code. They are NOT disease data and prove nothing about accuracy."""
from pathlib import Path
import cv2
import numpy as np

CLASSES = ["cordana", "healthy", "pestalotiopsis", "sigatoka"]


def leaf(rng, cls, size=224):
    img = np.full((size, size, 3), rng.integers(60, 170, 3), np.uint8)
    noise = cv2.resize(rng.integers(0, 60, (28, 28, 3), dtype=np.uint8), (size, size))
    img = cv2.add(img, noise)
    c, ang = (int(size / 2 + rng.integers(-15, 15)), int(size / 2 + rng.integers(-15, 15))), int(rng.integers(0, 180))
    mask = np.zeros((size, size), np.uint8)
    cv2.ellipse(mask, c, (int(rng.integers(80, 105)), int(rng.integers(45, 70))), ang, 0, 360, 255, -1)
    body = cv2.add(np.full_like(img, (40, int(rng.integers(110, 170)), 50)), noise // 2)
    for _ in range(14):
        p, q = rng.integers(0, size, 2), rng.integers(0, size, 2)
        cv2.line(body, tuple(map(int, p)), tuple(map(int, q)), (60, 190, 90), 1)
    n = {"healthy": 0, "cordana": 5, "pestalotiopsis": 14, "sigatoka": 30}[cls]
    r = {"healthy": 1, "cordana": 16, "pestalotiopsis": 8, "sigatoka": 4}[cls]
    ys, xs = np.nonzero(mask)
    for k in rng.integers(0, len(ys), n):
        ax = (int(r * rng.uniform(.7, 1.4)), int(r * rng.uniform(.5, 1)))
        cv2.ellipse(body, (int(xs[k]), int(ys[k])), ax, int(rng.integers(0, 180)), 0, 360, (30, 70, 120), -1)
    img[mask > 0] = body[mask > 0]
    return img


def warp(img, angle=0, zoom=1.0, mirror=False):
    if mirror:
        img = img[:, ::-1].copy()
    h, w = img.shape[:2]
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((w / 2, h / 2), angle, zoom), (w, h), borderMode=cv2.BORDER_REFLECT)


def make_dataset(root, per_class=40, seed=0, copies=True):
    """Every fourth leaf also gets altered copies. Returns {relative path: true leaf id}."""
    rng, truth = np.random.default_rng(seed), {}
    for cls in CLASSES:
        (Path(root) / cls).mkdir(parents=True, exist_ok=True)
        for i in range(per_class):
            base = leaf(rng, cls)
            versions = [base]
            if copies and i % 4 == 0:
                versions += [warp(base, 90), warp(base, 25, 1.3), warp(base, -10, 1.15, True)]
            for v, im in enumerate(versions):
                rel = f"{cls}/{i:03d}_{v}.jpg"
                cv2.imwrite(str(Path(root) / rel), im, [cv2.IMWRITE_JPEG_QUALITY, 90])
                truth[rel] = f"{cls}-{i}"
    return truth
