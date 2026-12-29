# CropXphere

A farmer picks a crop, takes a leaf photo, and sees the likely disease, how much of the leaf is affected, and treatment advice, in English or Malayalam. Final year project.

**The disease model is not trained yet.** A stand-in model makes the disease, confidence and heatmap up, and the app says so on every screen. Everything around it is real: photo checks, leaf check, severity measurement, advice rules, database and screens.

## Run it

You need [Python 3.13](https://www.python.org/downloads/) and [Node.js 22.12 or newer](https://nodejs.org).

On Windows, in this folder:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r api/requirements.txt
python start.py
```

On Linux or macOS, the second line is `source .venv/bin/activate`.

Then open http://localhost:8000. Next time, only the `activate` and `python start.py` lines are needed.

**On a phone:** connect it to the same Wi-Fi, find the computer's address with `ipconfig`, and open `http://<that address>:8000`. If it doesn't load, allow Python through the Windows firewall. Installing the app on the home screen needs an `https` address, so that works only once it is online.

## How it fits together

```
phone or browser  ->  FastAPI server (api/)  ->  leaf check -> model -> severity -> advice
   web/                    |                                                          |
                           +-> SQLite database: one row per check, no photo           +-> kb/knowledge_base.json
```

| Folder | What is in it |
|---|---|
| `web/` | The app the farmer sees (React). See [web/README.md](web/README.md) |
| `api/` | The server (FastAPI) and the database |
| `kb/` | The advice file and its checker |
| `src/` | The disease model and Grad-CAM. The rest of the training code is still to come |
| `docs/` | [The format](docs/api-contract.md) the app and server use to talk |

## Useful commands

| Command | What it does |
|---|---|
| `python -m api.log` | Shows the last 20 checks in the database |
| `python -m api.log --csv log.csv` | Saves every check for a spreadsheet |
| `python -m kb.validate` | Checks the advice file. The server won't start if this fails |
| `python -m kb.validate --release` | Also lists every disease that still needs reviewed advice |
| `python -m pytest api` | Tests the server |
| `cd web`, then `npm test` | Tests the app |
| `python -m api.make_samples` | Updates the saved sample answers after changing the format or the advice file |

While the server runs, http://localhost:8000/docs lets you try each address by hand.

## Add the trained model

1. Copy the finished training run (`config.yaml`, `class_index.json`, `best.pt`) to `models/banana/`, or `models/mango/` for mango.
2. Run `pip install -r api/requirements-model.txt`.
3. Set up the confidence score with the validation photos: `python -m src.calibrate models/banana --split data/splits/bananalsd.csv --raw data/raw/BananaLSD/OriginalSet`. It writes `temperature.json` and `threshold.json` (see below). Without them the server still runs, but warns that the confidence isn't reliable.
4. Start the server again.

The sample notice disappears, the heatmap becomes real Grad-CAM, and only crops with a trained model are offered. The Docker image needs the same packages and a `COPY models/ models/` line.

To make heatmaps for the report: `python -m src.gradcam models/banana photo1.jpg photo2.jpg --out heatmaps.png`.

## How the confidence score works

1. The network gives every disease of the crop a raw score.
2. The scores are divided by the **temperature** and turned into percentages that add up to 100% (softmax). The highest one is the confidence.
3. If the confidence is below the **threshold**, the app says "not sure" and names no disease.

`src/calibrate.py` finds both numbers on the validation photos. The temperature makes the percentages honest: of all answers given with 80%, about 8 in 10 should be right. The threshold is the lowest limit at which 95% of the answers still given are right (`--target` changes that). If no limit gets there, it stops and writes nothing.

`calibration.json` keeps the measurements for the report: the gap between confidence and accuracy (ECE) before and after, the table behind it, and how the threshold trades answers for accuracy. Add `--test` once at the end to measure the same settings on the test photos. The confidence covers only diseases the model knows: a disease it never saw can still get a high percentage.

## Add reviewed advice

Edit `kb/knowledge_base.json`. For each disease, fill in the options, then `source` (name, edition, page or link) and `review` (the expert's name and the date). Copy doses exactly from the source. Use `null` for anything you don't have.

The server refuses to start if a chemical or dose has no full source and named reviewer.

## Put it online

The `Dockerfile` packs everything into one container that any Docker host can run. Free hosts usually erase local files when they sleep, so the SQLite log is lost there. Set `CROPX_DATABASE_URL` to use a hosted database, and install its driver.

| Setting | What it changes |
|---|---|
| `CROPX_DATABASE_URL` | Where checks are logged. Default: `api/data/cropxphere.db` |
| `CROPX_KNOWLEDGE_BASE` | Which advice file is used |
| `CROPX_WEB_DIR` | Which built web app is delivered |
| `CROPX_ALLOWED_ORIGINS` | Other addresses that may call the server, separated by commas |

## Known limits

- The leaf is cut out by [MobileSAM](https://github.com/ChaoningZhang/MobileSAM), and damage is marked by colour. Both were checked by eye, but damage was **not measured against leaves marked by hand**. Grass, trees or a plain olive-grey surface can pass as a leaf, and a very grey, fully brown or almost fully diseased leaf can be rejected.
- With MobileSAM the server needs about 500 MB of memory, and about a second for each photo without a GPU. If it can't run, the server logs it and uses a simpler colour method.
- The severity bands are placeholders until an expert confirms them.
- There is no limit on how often one person can send photos. Add one before sharing the address widely.
