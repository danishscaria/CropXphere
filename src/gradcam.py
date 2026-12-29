"""Grad-CAM: shows which parts of a photo made the model choose a class.

The last layer of DenseNet121 describes the photo as a 7 x 7 grid with 1024 features in each square. Grad-CAM asks how
much each feature raises the score of the chosen class, and adds the features up with those weights. Squares that raise
the score are warm. The map is coarse (each square is 32 x 32 pixels), so it shows an area and not the edge of a spot.

    python -m src.gradcam results/<run_id> photo1.jpg photo2.jpg --out heatmaps.png
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
import yaml
from PIL import Image

from .models import HybridNet, build_model
from .transforms import build_transforms


def explain(model: HybridNet, x: torch.Tensor, target: int | None = None) -> tuple[torch.Tensor, np.ndarray | None]:
    """The model's scores (logits) for one photo, and the heat for class `target`, or for the top class.

    The heat is 7 x 7, from 0 to 1. It is None if no part of the photo raises the score.
    The gradient is only needed after the last DenseNet layer, so this takes little longer than a normal prediction.
    """
    if x.shape[0] != 1:
        raise ValueError("one photo at a time")
    model.eval()
    with torch.no_grad():
        grid = F.relu(model.backbone(x))
    with torch.enable_grad():
        grid.requires_grad_(True)
        logits = model.classify(grid)[0]
        target = int(logits.argmax()) if target is None else target
        slope, = torch.autograd.grad(logits[target], grid)
    heat = F.relu((slope.mean((2, 3), keepdim=True) * grid).sum(1))[0].detach()
    top = float(heat.max())
    return logits.detach(), (heat / top).cpu().numpy() if top > 0 else None


class TrainedRun:
    """A finished training run: a folder with config.yaml, class_index.json and best.pt."""

    def __init__(self, folder: Path):
        folder = Path(folder)
        self.config = yaml.safe_load((folder / "config.yaml").read_text(encoding="utf-8"))
        index = json.loads((folder / "class_index.json").read_text(encoding="utf-8"))
        self.classes = sorted(index, key=index.get)
        self.config["model"]["pretrained"] = False  # best.pt has every weight
        self.model = build_model(self.config, len(self.classes))
        self.model.load_state_dict(torch.load(folder / "best.pt", map_location="cpu", weights_only=True))
        self.model.eval()
        data = self.config["data"]
        self._prepare = build_transforms(False, data["image_size"], data["norm"])

    def scores(self, photo: np.ndarray) -> np.ndarray:
        """Only the scores (logits), without the heat."""
        with torch.no_grad():
            return self.model(self._prepare(Image.fromarray(photo))[None])[0].numpy()

    def explain(self, photo: np.ndarray, target: int | None = None) -> tuple[np.ndarray, np.ndarray | None]:
        """`photo` is height x width x 3 RGB numbers. It goes through the same steps as in testing."""
        logits, heat = explain(self.model, self._prepare(Image.fromarray(photo))[None], target)
        return logits.numpy(), heat


def draw(photo: np.ndarray, heat: np.ndarray | None, size: int = 448) -> np.ndarray:
    """The photo with the heat on top, for the report."""
    import cv2

    photo = cv2.resize(photo, (size, size), interpolation=cv2.INTER_AREA)
    if heat is None:
        return photo
    big = np.clip(cv2.resize(heat.astype(np.float32), (size, size), interpolation=cv2.INTER_CUBIC), 0, 1)
    colours = cv2.applyColorMap((255 * big).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1]
    return (0.55 * photo + 0.45 * colours).astype(np.uint8)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run", type=Path)
    p.add_argument("photos", nargs="+", type=Path)
    p.add_argument("--out", type=Path, default=Path("heatmaps.png"))
    a = p.parse_args()
    run, rows = TrainedRun(a.run), []
    for path in a.photos:
        photo = np.asarray(Image.open(path).convert("RGB"))
        logits, heat = run.explain(photo)
        best = int(logits.argmax())
        print(f"{path}: {run.classes[best]}" + ("" if heat is not None else " (nothing raised the score, so no heat)"))
        rows.append(np.hstack([draw(photo, None), draw(photo, heat)]))
    Image.fromarray(np.vstack(rows)).save(a.out)
    print("Saved", a.out)


if __name__ == "__main__":
    main()
