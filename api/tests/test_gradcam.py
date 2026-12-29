"""Grad-CAM, and the server with a trained model. The weights here are random: this tests the code, not a diagnosis."""
import base64
import json
from dataclasses import replace

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

torch = pytest.importorskip("torch", reason="needs api/requirements-model.txt")
yaml = pytest.importorskip("yaml")

from api.main import create_app  # noqa: E402
from api.trained import class_id  # noqa: E402
from src.gradcam import TrainedRun, explain  # noqa: E402
from src.models import HybridNet  # noqa: E402

from .conftest import send  # noqa: E402

BANANA = {"cordana": 0, "healthy": 1, "pestalotiopsis": 2, "sigatoka": 3}


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    folder = tmp_path_factory.mktemp("models")
    run = folder / "banana"
    run.mkdir()
    torch.manual_seed(0)
    net = HybridNet(4, pretrained=False)
    # Make sigatoka the clear winner, so the answer isn't "not sure".
    with torch.no_grad():
        net.classifier[-1].bias[:] = torch.tensor([0.0, 0.0, 0.0, 8.0])
    torch.save(net.state_dict(), run / "best.pt")
    (run / "config.yaml").write_text(yaml.safe_dump(
        {"data": {"image_size": 224, "norm": "imagenet"}, "model": {"backbone": "densenet121", "pretrained": True}}))
    (run / "class_index.json").write_text(json.dumps(BANANA))
    (run / "temperature.json").write_text('{"temperature": 1.5}')
    (run / "threshold.json").write_text('{"threshold": 0.7}')
    return folder


@pytest.mark.parametrize("head", ["single_token_vit", "mlp_control", "none"])
def test_explaining_does_not_change_the_prediction(head):
    net = HybridNet(4, head=head, pretrained=False).eval()
    x = torch.randn(1, 3, 224, 224)
    logits, heat = explain(net, x)
    with torch.no_grad():
        assert torch.allclose(logits, net(x)[0], atol=1e-5)
    assert heat is None or (heat.shape == (7, 7) and heat.min() >= 0 and heat.max() == pytest.approx(1))
    assert all(p.grad is None for p in net.parameters())


def test_heat_is_where_the_evidence_is():
    """A network whose class 0 is raised by one feature, which is present in one square only."""
    class OneFeature(torch.nn.Module):
        def backbone(self, x):
            grid = torch.zeros(1, 1024, 7, 7)
            grid[0, 5, 2, 4], grid[0, 9, 6, 0] = 3.0, 3.0
            return grid

        def classify(self, f):
            seen = f.mean((2, 3))
            return torch.stack([seen[:, 5] - seen[:, 9], seen[:, 9], -seen[:, 5] - seen[:, 9]], 1)

    x = torch.zeros(1, 3, 224, 224)
    for target, square in ((0, (2, 4)), (1, (6, 0))):
        heat = explain(OneFeature(), x, target)[1]
        assert np.unravel_index(heat.argmax(), heat.shape) == square and np.count_nonzero(heat) == 1
    assert explain(OneFeature(), x, 2)[1] is None  # nothing in the photo speaks for class 2


def test_matches_the_grad_cam_library():
    library = pytest.importorskip("pytorch_grad_cam", reason="optional: pip install grad-cam")
    from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

    torch.manual_seed(1)
    net = HybridNet(4, pretrained=False, freeze_until=None).eval()
    x = torch.randn(1, 3, 224, 224)

    class Grid(torch.nn.Module):  # the library needs the layer's output as a module of its own
        def __init__(self):
            super().__init__()
            self.net, self.relu = net, torch.nn.ReLU()

        def forward(self, x):
            return self.net.classify(self.relu(self.net.backbone(x)))

    wrapped, compared = Grid(), 0
    with library.GradCAM(model=wrapped, target_layers=[wrapped.relu]) as cam:
        for target in range(4):
            ours = explain(net, x, target)[1]
            if ours is None:
                continue
            theirs = cam(input_tensor=x, targets=[ClassifierOutputTarget(target)])[0]
            big = cv2.resize(ours, (224, 224))
            assert np.abs((big - big.min()) / (big.max() - big.min()) - (theirs - theirs.min()) / np.ptp(theirs)).max() < 0.02
            compared += 1
    assert compared


def test_the_server_uses_the_trained_model(settings, models, leaf_photo):
    with TestClient(create_app(replace(settings, model_dir=models))) as c:
        assert c.get("/health").json() == {"status": "ok", "model_version": "banana", "sample": False}
        assert [x["id"] for x in c.get("/classes").json()["crops"]] == ["banana"]
        body = send(c, leaf_photo, sample_answer="banana_healthy").json()
        assert (body["status"], body["disease"]["id"], body["sample"]) == ("ok", "banana_sigatoka", False)
        photo = cv2.cvtColor(cv2.imdecode(np.frombuffer(leaf_photo, np.uint8), 1), cv2.COLOR_BGR2RGB)
        heat = TrainedRun(models / "banana").explain(photo)[1]
        assert (body["gradcam_image"] is None) == (heat is None)
        if heat is not None:
            png = cv2.imdecode(np.frombuffer(base64.b64decode(body["gradcam_image"]), np.uint8), cv2.IMREAD_UNCHANGED)
            assert png.shape == (224, 224, 4) and png[..., 3].max() > 100
        assert send(c, leaf_photo, crop="mango").json()["error"]["code"] == "unknown_crop"


def test_a_model_with_other_classes_stops_the_server(settings, models, tmp_path):
    run = tmp_path / "models" / "banana"
    run.mkdir(parents=True)
    for f in ("config.yaml", "best.pt"):
        (run / f).write_bytes((models / "banana" / f).read_bytes())
    (run / "class_index.json").write_text(json.dumps({"cordana": 0, "healthy": 1, "panama": 2, "sigatoka": 3}))
    with pytest.raises(RuntimeError, match="panama"):
        create_app(replace(settings, model_dir=run.parent))


def test_class_names():
    assert class_id("mango", "Bacterial Canker") == "mango_bacterial_canker"
