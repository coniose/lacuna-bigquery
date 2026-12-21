import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load(path: str | Path = ROOT / "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    private = [h.strip() for h in os.environ.get("BENCHMARK_HANDLES", "").split(",") if h.strip()]
    if private:  # the channels you compare with stay out of the repository
        cfg["benchmark_handles"] = private
    return cfg
