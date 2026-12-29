"""Saves the server's own answers to the sample pictures, for the one-file preview that runs without a server.

    python -m api.make_samples

Run it after changing the answer format or the advice file. A test fails if you forget.
"""
import json
import tempfile
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from .main import create_app
from .model import StandIn
from .settings import ROOT, Settings

FOLDER = ROOT / "web" / "src" / "samples"


def answers() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        settings = replace(Settings(), database_url=f"sqlite:///{Path(tmp).as_posix()}/samples.db")
        with TestClient(create_app(settings, StandIn())) as client:
            result = {"classes": client.get("/classes").json(), "answers": {}}
            for s in json.loads((FOLDER / "samples.json").read_text(encoding="utf-8")):
                form = {"crop": s["crop"]} | ({"sample_answer": s["sample_answer"]} if s["sample_answer"] else {})
                photo = (FOLDER / s["image"]).read_bytes()
                response = client.post("/predict", data=form, files={"image": photo})
                response.raise_for_status()
                result["answers"][s["key"]] = response.json()
    return result


if __name__ == "__main__":
    text = json.dumps(answers(), ensure_ascii=False, indent=1) + "\n"
    (FOLDER / "answers.json").write_text(text, encoding="utf-8")
    print("Saved", FOLDER / "answers.json")
