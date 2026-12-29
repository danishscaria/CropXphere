"""The four answers, every error, the log, and the rules that keep farmers safe."""
import json
from dataclasses import replace

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api import make_samples
from api.main import create_app
from api.model import StandIn
from api.photo import MAX_BYTES

from .conftest import SAMPLES, picture, send


def test_health_and_classes(client):
    assert client.get("/health").json() == {"status": "ok", "model_version": "stand-in", "sample": True}
    body = client.get("/classes").json()
    assert body["sample"] is True
    assert {c["id"]: len(c["classes"]) for c in body["crops"]} == {"banana": 4, "mango": 8}


def test_disease_found(client, leaf_photo):
    r = send(client, leaf_photo)
    body = r.json()
    assert (r.status_code, body["status"], body["sample"]) == (200, "ok", True)
    assert body["disease"]["id"] == "banana_sigatoka"
    assert body["severity"]["level"] == "early" and body["severity"]["scale_confirmed"] is False
    assert len(body["top3"]) == 3 and body["gradcam_image"] and body["advice"]["safety"]


def test_a_tap_on_the_leaf_is_accepted_and_a_bad_one_is_not(client, leaf_photo):
    assert send(client, leaf_photo, leaf_x="0.5", leaf_y="0.5").json()["leaf_image"]
    for bad in ({"leaf_x": "0.5"}, {"leaf_x": "0.5", "leaf_y": "1.5"}, {"leaf_x": "nan", "leaf_y": "0.5"}):
        r = send(client, leaf_photo, **bad)
        assert (r.status_code, r.json()["error"]["code"]) == (422, "invalid_point")


def test_healthy_leaf_has_no_severity_heatmap_or_advice(client, leaf_photo):
    body = send(client, leaf_photo, sample_answer="banana_healthy").json()
    assert body["status"] == "ok" and body["disease"]["is_healthy"]
    assert body["severity"] is body["gradcam_image"] is body["advice"] is None


def test_not_sure_sends_no_guess(client, leaf_photo):
    r = send(client, leaf_photo, crop="mango", sample_answer="uncertain")
    body = r.json()
    assert body["status"] == "uncertain" and body["confidence"] < 0.6
    assert body["disease"] is body["severity"] is body["gradcam_image"] is body["advice"] is None
    assert body["top3"] == [] and "mango_" not in r.text


def test_not_a_leaf(client):
    body = send(client, (SAMPLES / "not-a-leaf.jpg").read_bytes()).json()
    assert body["status"] == "not_a_leaf"
    assert body["disease"] is body["confidence"] is body["advice"] is None and body["top3"] == []


def test_only_the_chosen_crop_is_considered(client, leaf_photo):
    body = send(client, leaf_photo, crop="mango", sample_answer="banana_cordana").json()
    assert all(c["id"].startswith("mango_") for c in body["top3"])


def test_sample_answer_is_ignored_by_a_real_model(settings, leaf_photo):
    seen = []

    class Real(StandIn):
        version, sample = "real-1", False

        def predict(self, photo, class_ids, check, sample_answer=None):
            seen.append(sample_answer)
            return super().predict(photo, class_ids, check, sample_answer)

    with TestClient(create_app(settings, Real())) as c:
        body = send(c, leaf_photo, sample_answer="banana_healthy").json()
    assert seen == [None] and body["disease"]["id"] == "banana_sigatoka" and body["sample"] is False


GIF = picture(np.zeros((9, 9, 3)), "GIF")


@pytest.mark.parametrize("photo, status, code", [
    (b"", 400, "invalid_image"),
    (b"this is not a picture", 400, "invalid_image"),
    ((SAMPLES / "healthy-leaf.jpg").read_bytes()[:3000], 400, "invalid_image"),
    (GIF, 415, "unsupported_type"),
    (b"x" * (MAX_BYTES + 1), 413, "file_too_large"),
    (b"x" * (MAX_BYTES + 200_000), 413, "file_too_large"),
    (picture(np.zeros((8000, 8000, 3)), "PNG"), 413, "file_too_large"),
])
def test_bad_photos(client, photo, status, code):
    r = send(client, photo)
    assert (r.status_code, r.json()["error"]["code"]) == (status, code)


def test_bad_forms(client, leaf_photo):
    r = send(client, leaf_photo, crop="tomato")
    assert (r.status_code, r.json()["error"]["code"]) == (422, "unknown_crop")
    r = client.post("/predict", files={"image": leaf_photo})
    assert (r.status_code, r.json()["error"]["code"]) == (422, "unknown_crop")
    r = client.post("/predict", data={"crop": "banana"})
    assert (r.status_code, r.json()["error"]["code"]) == (400, "invalid_image")


def test_a_crash_has_the_same_error_format(settings, leaf_photo):
    class Broken(StandIn):
        def predict(self, *_):
            raise RuntimeError("secret detail")

    with TestClient(create_app(settings, Broken()), raise_server_exceptions=False) as c:
        r = send(c, leaf_photo)
    assert (r.status_code, r.json()["error"]["code"]) == (500, "server_error") and "secret" not in r.text


def test_every_check_is_logged_and_errors_are_not(client, leaf_photo):
    send(client, leaf_photo)
    send(client, leaf_photo, crop="mango", sample_answer="uncertain")
    send(client, b"broken")
    unsure, found = client.app.state.db.latest()
    assert (found.crop, found.disease, found.status, found.severity_level) == ("banana", "banana_sigatoka", "ok", "early")
    assert (unsure.status, unsure.disease) == ("uncertain", None)
    assert found.image_hash == unsure.image_hash and len(found.image_hash) == 64


def test_the_farmer_gets_an_answer_even_if_the_log_fails(client, leaf_photo):
    client.app.state.db.close()
    client.app.state.db.add = None
    assert send(client, leaf_photo).json()["status"] == "ok"


def test_the_log_is_not_reachable_from_outside(client):
    assert client.get("/history").status_code == 404


def test_sideways_photo_is_turned_upright(client):
    wide = Image.open(SAMPLES / "banana-leaf-spot.jpg").crop((0, 100, 640, 500))
    exif = Image.Exif()
    exif[0x0112] = 6
    from api.photo import read_photo
    assert read_photo(picture(np.asarray(wide), exif=exif)).shape == (640, 400, 3)


def test_web_app_and_api_share_one_address(settings, tmp_path):
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "index.html").write_text("the app")
    with TestClient(create_app(replace(settings, web_dir=tmp_path / "web"))) as c:
        assert c.get("/").text == "the app" and c.get("/health").json()["status"] == "ok"


def test_saved_samples_match_the_server():
    saved = json.loads((SAMPLES / "answers.json").read_text(encoding="utf-8"))
    now = make_samples.answers()
    for body in [*saved["answers"].values(), *now["answers"].values()]:
        body.pop("gradcam_image")  # its exact bytes may differ between computers
    assert saved == now, "Run: python -m api.make_samples"
