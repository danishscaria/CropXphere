import io
from dataclasses import replace

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api.main import create_app
from api.settings import ROOT, Settings

SAMPLES = ROOT / "web" / "src" / "samples"


@pytest.fixture
def settings(tmp_path):
    return replace(Settings(), database_url=f"sqlite:///{(tmp_path / 'log.db').as_posix()}", web_dir=tmp_path / "none")


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings), raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def leaf_photo():
    return (SAMPLES / "banana-leaf-spot.jpg").read_bytes()


def picture(array, fmt="JPEG", **options) -> bytes:
    out = io.BytesIO()
    Image.fromarray(np.asarray(array, np.uint8)).save(out, fmt, **options)
    return out.getvalue()


def send(client, photo, crop="banana", **form):
    return client.post("/predict", data={"crop": crop, **form}, files={"image": ("leaf.jpg", photo, "image/jpeg")})
