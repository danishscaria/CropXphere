from pathlib import Path
import cv2, numpy as np, pandas as pd, pytest
from sklearn.datasets import load_sample_images
from src.data import FRACTIONS, check_splits, class_index, create, scan, verify_files
from src.near_duplicates import burst_pairs, compare, describe
from .synthetic import make_dataset, warp

REAL = sorted(p for p in Path("data/splits").glob("*.csv") if "near_duplicates" not in p.name)


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    root = tmp_path_factory.mktemp("raw") / "images"
    truth = make_dataset(root, per_class=24)
    out = root.parent / "s.csv"
    return root, truth, out, create(root, out)


def test_altered_copies_share_a_split(made):
    _, truth, _, df = made
    assert check_splits(df) == []
    leaf = df.path.map(truth)
    assert (df.groupby(leaf).split.nunique() == 1).all()
    assert (df.groupby(leaf).group.nunique() == 1).all()


def test_different_leaves_are_not_merged(made):
    _, truth, _, df = made
    assert (df.path.map(truth).groupby(df.group).nunique() == 1).all()


def test_stratified_fractions(made):
    df = made[3]
    for _, d in df.groupby("label"):
        for s, f in FRACTIONS.items():
            assert abs((d.split == s).mean() - f) < 0.06


def test_reproducible(made):
    root, _, out, _ = made
    again = out.with_name("again.csv")
    create(root, again)
    assert again.read_bytes() == out.read_bytes()


def test_leaks_are_caught(made):
    df = made[3].copy()
    g = df.group.value_counts().index[0]
    i = df.index[df.group == g][0]
    df.loc[i, "split"] = "val" if df.loc[i, "split"] != "val" else "train"
    assert check_splits(df)


def test_changed_file_is_caught(made):
    root, _, _, df = made
    bad = df.copy(); bad.loc[0, "sha256"] = "0"
    verify_files(df, root)
    with pytest.raises(RuntimeError):
        verify_files(bad, root)


def test_class_index_sorted_and_augmented_refused(made, tmp_path):
    assert list(class_index(made[3])) == ["cordana", "healthy", "pestalotiopsis", "sigatoka"]
    (tmp_path / "AugmentedSet" / "a").mkdir(parents=True)
    with pytest.raises(ValueError):
        scan(tmp_path / "AugmentedSet")


def test_real_photographs(tmp_path):
    """Two real photos shipped with scikit-learn: altered crops link, separate regions do not."""
    crops = [im[y:y + 210, x:x + 210, ::-1].copy() for im in load_sample_images().images for y in (0, 215) for x in (0, 215, 430)]
    def d(im, name):
        p = tmp_path / f"{name}.png"; cv2.imwrite(str(p), im); return describe(p)
    base = [d(c, f"b{i}") for i, c in enumerate(crops)]
    hits = sum(bool(compare(d(warp(c, a, z, m), "w"), b)) for c, b in zip(crops, base)
               for a, z, m in [(90, 1, False), (180, 1, True), (20, 1.2, False), (-35, 1.4, False), (0, 1.5, True)])
    false = sum(bool(compare(base[i], base[j])) for i in range(len(base)) for j in range(i))
    print(f"found {hits}/{5 * len(crops)} altered copies, {false} false links")
    assert hits >= 0.95 * 5 * len(crops) and false == 0


@pytest.mark.skipif(not REAL, reason="no real dataset split committed yet")
@pytest.mark.parametrize("csv", REAL, ids=lambda p: p.stem)
def test_committed_splits_have_no_leaks(csv):
    assert check_splits(pd.read_csv(csv)) == []


def test_photos_taken_together_are_linked():
    """Names like those of MangoLeafBD. Another class or phone is another series."""
    names = ["a/IMG_20211011_140000 (Custom).jpg", "a/IMG_20211011_140009 - Copy (Custom).jpg", "a/IMG_20211011_140030 (Custom).jpg",
             "a/20211011_140001 (Custom).jpg", "b/IMG_20211011_140001 (Custom).jpg", "b/no-time.jpg"]
    assert [p[:2] for p in burst_pairs(names, 10)] == [(0, 1)]


def test_rotated_copy_of_an_oblong_photo(tmp_path):
    im = load_sample_images().images[0][:240, :320, ::-1].copy()
    def d(x, name):
        p = tmp_path / name; cv2.imwrite(str(p), x); return describe(p)
    assert compare(d(np.rot90(im).copy(), "r.png"), d(im, "o.png"))
    assert compare(d(warp(im, 40, 1.2), "w.png"), d(im, "o.png"))


def test_same_table_different_leaf(tmp_path):
    """One textured grey table, two leaves. Only the leaf may decide."""
    rng = np.random.default_rng(0)
    table = cv2.cvtColor(cv2.resize(rng.integers(150, 230, (120, 120), dtype=np.uint8), (240, 240)), cv2.COLOR_GRAY2BGR)
    def photo(seed, name, angle=0):
        r, leaf, mask = np.random.default_rng(seed), np.zeros_like(table), np.zeros((240, 240), np.uint8)
        cv2.ellipse(mask, (120, 120), (90, 40), 0, 0, 360, 255, -1)
        leaf[:] = (30, 120, 60)
        for x, y in r.integers(25, 215, (150, 2)):
            cv2.circle(leaf, (int(x), int(y)), int(r.integers(2, 6)), tuple(map(int, r.integers(0, 90, 3))), -1)
        im = table.copy(); m = warp(mask, angle) > 127; im[m] = warp(leaf, angle)[m]
        p = tmp_path / name; cv2.imwrite(str(p), im); return p
    a, b, again = photo(1, "a.png"), photo(2, "b.png"), photo(1, "a2.png", 50)
    assert compare(describe(a), describe(b))                            # the table alone links them
    assert not compare(describe(a, True), describe(b, True))
    assert compare(describe(a, True), describe(again, True))
