"""Group images that show the same leaf, even if one copy is rotated, zoomed, shifted or mirrored.

1. Identical files share a SHA-256.
2. SIFT keypoints are matched for every image pair (as-is and mirrored). A rotation+zoom+shift is fitted
   with RANSAC, then one image is warped onto the other and the overlap must agree pixel-wise.
3. Low-texture images with few keypoints fall back to thumbnail correlation over the 8 right-angle/mirror poses.
4. Optional: photos of one class taken within `burst_seconds` of each other, by the time in the file name.
With `leaf_only` (photos of one leaf on a plain table), steps 2 and 3 look at the leaf and ignore the table. Without it, different
leaves photographed on the same table get linked. Leave it off for close-ups in the field, where the mask has no meaning.
Linked images are joined with union-find, so a whole group always lands in one split.

Limits: two photos of one leaf from very different angles can be missed, and unrelated leaves on an
identical background can be joined. Review the pairs file by eye before trusting a real dataset.
"""
import hashlib
import os
import re
import multiprocessing as mp
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
import cv2
import numpy as np

SIZE, MAX_KP = 256, 250
RATIO, MIN_MATCHES, MIN_INLIERS, MIN_NCC, MIN_OVERLAP = 0.75, 8, 8, 0.60, 0.15
THUMB_NCC, FEW_KP = 0.97, 30
# With leaf_only the table can't cause a match, so the pixels may agree less: light and angle change between photos.
# On MangoLeafBD this linked 0 of 28,672 pairs of leaves with different diseases, and 93% of 600 pairs of one leaf.
LEAF_INLIERS, LEAF_NCC = 10, 0.20


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_gray(path, leaf_only=False):
    """Longest side becomes SIZE. The shape is kept, or a rotated copy of an oblong photo would look stretched."""
    img = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR if leaf_only else cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"unreadable image: {path}")
    f = SIZE / max(img.shape)
    img = cv2.resize(img, (round(img.shape[1] * f), round(img.shape[0] * f)), interpolation=cv2.INTER_AREA)
    return (cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), leaf_mask(img)) if leaf_only else (img, np.full(img.shape, 255, np.uint8))


def leaf_mask(bgr):
    """255 where the photo is yellower and darker than a plain white, grey or blue table."""
    lab = cv2.cvtColor(cv2.GaussianBlur(bgr, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    f = cv2.normalize(1.5 * lab[..., 2] - 0.5 * lab[..., 0], None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    m = cv2.threshold(f, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))


def _sift(gray, mask):
    kp, d = cv2.SIFT_create(nfeatures=MAX_KP, contrastThreshold=0.003).detectAndCompute(gray, mask)
    if d is None:
        return np.zeros((0, 2), np.float32), np.zeros((0, 128), np.float32)
    d = np.sqrt(d / (d.sum(1, keepdims=True) + 1e-7))          # RootSIFT, unit length
    return np.float32([k.pt for k in kp])[:MAX_KP], d.astype(np.float32)[:MAX_KP]


def _unit(a):
    a = a.astype(np.float32).ravel(); a -= a.mean()
    return a / (np.linalg.norm(a) + 1e-7)


def describe(path, leaf_only=False):
    g, m = load_gray(path, leaf_only)
    th = cv2.resize(np.where(m > 0, g, 255).astype(np.uint8), (32, 32), interpolation=cv2.INTER_AREA)
    poses = np.stack([_unit(np.rot90(t, k)) for t in (th, th[:, ::-1]) for k in range(4)])
    return {"gray": g, "mask": m, "kp": _sift(g, m), "kp_m": _sift(g[:, ::-1].copy(), m[:, ::-1].copy()), "poses": poses}


def _verify(pa, da, ga, ma, pb, db, gb, mb):
    if len(da) < MIN_MATCHES or len(db) < 2:
        return None
    sim = da @ db.T
    top2 = np.argpartition(-sim, 1, axis=1)[:, :2]
    rows = np.arange(len(da))[:, None]
    s = sim[rows, top2]
    order = np.argsort(-s, axis=1)
    best = top2[rows, order][:, 0]
    dist = np.sqrt(np.maximum(0, 2 - 2 * s[rows, order]))
    ok = np.where((dist[:, 0] < RATIO * dist[:, 1]) & (sim.argmax(0)[best] == rows[:, 0]))[0]
    if len(ok) < MIN_MATCHES:
        return None
    min_inliers, min_ncc = (MIN_INLIERS, MIN_NCC) if mb.all() else (LEAF_INLIERS, LEAF_NCC)
    cv2.setRNGSeed(0)
    M, inl = cv2.estimateAffinePartial2D(pa[ok], pb[best[ok]], method=cv2.RANSAC, ransacReprojThreshold=3.0)
    if M is None or int(inl.sum()) < min_inliers or not 0.3 < np.hypot(M[0, 0], M[1, 0]) < 3.3:
        return None
    size = gb.shape[::-1]
    moved = cv2.warpAffine(ma, M, size, flags=cv2.INTER_NEAREST) > 0
    mask = moved & (mb > 0)
    smaller = mask.size if mb.all() else min(moved.sum(), (mb > 0).sum())   # whole photo, or the smaller leaf
    if mask.sum() < max(300, MIN_OVERLAP * smaller):
        return None
    ncc = float(_unit(cv2.warpAffine(ga, M, size)[mask]) @ _unit(gb[mask]))
    return (int(inl.sum()), ncc) if ncc >= min_ncc else None


def compare(a, b):
    """Return (method, inliers, score) when two described images show the same leaf, else None."""
    for kp, step, name in ((a["kp"], 1, "keypoints"), (a["kp_m"], -1, "keypoints_mirrored")):
        r = _verify(*kp, a["gray"][:, ::step], a["mask"][:, ::step], *b["kp"], b["gray"], b["mask"])
        if r:
            return (name, *r)
    if min(len(a["kp"][0]), len(b["kp"][0])) < FEW_KP:
        s = float((a["poses"] @ b["poses"][0]).max())
        if s >= THUMB_NCC:
            return ("thumbnail", 0, s)
    return None


# A pair can only pass if enough of its keypoints look alike. Testing that for many photos in one matrix product
# is far cheaper than comparing pairs one by one. Every pair linked in BananaLSD has 8 keypoints above 0.928.
SCREEN, BLOCK = 0.92, 64
_S = None


class _Store:
    """All descriptions in files that the worker processes share, so memory does not grow with their number."""
    def __init__(self, folder):
        load = lambda n: np.load(f"{folder}/{n}.npy", mmap_mode="r")
        self.gray, self.mask, self.shape, self.n, self.nm = load("gray"), load("mask"), load("shape"), load("n"), load("nm")
        self.pts, self.des, self.ptsm, self.desm, self.poses = load("pts"), load("des"), load("ptsm"), load("desm"), load("poses")

    def item(self, i):
        (h, w), n, m = self.shape[i], self.n[i], self.nm[i]
        return {"gray": np.array(self.gray[i, :h, :w]), "mask": np.array(self.mask[i, :h, :w]), "kp": (np.array(self.pts[i, :n]), np.array(self.des[i, :n])),
                "kp_m": (np.array(self.ptsm[i, :m]), np.array(self.desm[i, :m])), "poses": np.array(self.poses[i])}


def _save(desc, folder):
    n = len(desc)
    out = {"gray": np.zeros((n, SIZE, SIZE), np.uint8), "mask": np.zeros((n, SIZE, SIZE), np.uint8), "shape": np.array([d["gray"].shape for d in desc]),
           "n": np.array([len(d["kp"][0]) for d in desc]), "nm": np.array([len(d["kp_m"][0]) for d in desc]),
           "poses": np.stack([d["poses"] for d in desc])}
    for key, name in (("kp", ""), ("kp_m", "m")):
        out["pts" + name], out["des" + name] = np.zeros((n, MAX_KP, 2), np.float32), np.zeros((n, MAX_KP, 128), np.float32)
        for i, d in enumerate(desc):
            k = len(d[key][0]); out["pts" + name][i, :k], out["des" + name][i, :k] = d[key]
    for i, d in enumerate(desc):
        h, w = d["gray"].shape; out["gray"][i, :h, :w], out["mask"][i, :h, :w] = d["gray"], d["mask"]
    for k, v in out.items():
        np.save(f"{folder}/{k}.npy", v)


def _init(folder):
    global _S
    _S = _Store(folder); cv2.setNumThreads(1)


def _row(i):
    a, found, total = _S.item(i), [], len(_S.n)
    for start in range(i + 1, total, BLOCK):
        stop = min(start + BLOCK, total)
        des = _S.des[start:stop].reshape(-1, 128).T
        alike = np.zeros(stop - start, int)
        for d in (a["kp"][1], a["kp_m"][1]):
            if len(d) >= MIN_MATCHES:
                best = (d @ des).reshape(len(d), stop - start, MAX_KP).max(2)
                alike = np.maximum(alike, (best >= SCREEN).sum(0))
        few = np.minimum(_S.n[start:stop], len(a["kp"][0])) < FEW_KP
        thumb = few & ((a["poses"] @ _S.poses[start:stop, 0].T).max(0) >= THUMB_NCC)
        for j in np.where((alike >= MIN_MATCHES) | thumb)[0]:
            if r := compare(a, _S.item(start + j)):
                found.append((i, int(start + j), *r))
    return found


def find_pairs(paths, workers=4, leaf_only=False):
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(name, "1")                       # one thread per worker, or they fight over the processor
    ctx = mp.get_context("spawn")                              # fork can deadlock with OpenCV threads
    with ProcessPoolExecutor(workers, ctx, initializer=cv2.setNumThreads, initargs=(1,)) as ex:
        desc = list(ex.map(describe, paths, [leaf_only] * len(paths), chunksize=16))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        _save(desc, folder); del desc
        with ProcessPoolExecutor(workers, ctx, initializer=_init, initargs=(folder,)) as ex:
            return sorted(p for row in ex.map(_row, range(len(paths)), chunksize=4) for p in row)


def burst_pairs(paths, seconds):
    """Link each photo to the next one from the same folder and phone if it was taken at most `seconds` later."""
    series = defaultdict(list)
    for i, p in enumerate(map(Path, paths)):
        if m := re.match(r"(\D*)(\d{8}_\d{6})", p.stem):
            series[p.parent, m[1]].append((datetime.strptime(m[2], "%Y%m%d_%H%M%S"), i))
    out = []
    for photos in series.values():
        photos.sort()
        for (t, i), (u, j) in zip(photos, photos[1:]):
            if (gap := (u - t).total_seconds()) <= seconds:
                out.append((min(i, j), max(i, j), "same_moment", 0, gap))
    return sorted(out)


def group_images(paths, workers=4, burst_seconds=None, leaf_only=False):
    """Return (group id per path, file hashes, linked pairs). Group id = smallest index in the group."""
    paths = [str(p) for p in paths]
    hashes, parent = [sha256(p) for p in paths], list(range(len(paths)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i

    def union(i, j):
        a, b = sorted((find(i), find(j))); parent[b] = a

    first = {}
    for i, h in enumerate(hashes):
        union(first.setdefault(h, i), i)
    pairs = find_pairs(paths, workers, leaf_only)
    if burst_seconds is not None:
        pairs += burst_pairs(paths, burst_seconds)
    for p in pairs:
        union(p[0], p[1])
    return [find(i) for i in range(len(paths))], hashes, pairs
