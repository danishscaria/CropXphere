import json, random, subprocess
import numpy as np
import torch


def set_seed(seed):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def seed_worker(_):
    s = torch.initial_seed() % 2**32
    random.seed(s); np.random.seed(s)


def git_hash():
    try:
        h = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
        return h + ("-dirty" if dirty else "")
    except Exception:
        return "uncommitted"


def save_json(obj, path):
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
