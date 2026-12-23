
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "reference_modern_fps.json"


def normalize_cpu(name):
    text = " ".join(str(name).lower().split())
    return re.sub(r"^(amd|intel)\s+", "", text)


def normalize_gpu(name):
    text = " ".join(str(name).lower().split())
    return re.sub(r"^(nvidia|amd)\s+", "", text)


def load_records():
    if not DATA_PATH.is_file():
        raise FileNotFoundError(
            "reference_modern_fps.json not found."
        )

    with open(DATA_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    datasets = {
        str(item["id"]): item
        for item in data.get("datasets", [])
    }

    results = []

    for row in data.get("rows", []):
        resolution = row.get("resolution") or {}

        if isinstance(resolution, dict):
            resolution = resolution.get("id", "")

        dataset_id = str(row.get("dataset_id", ""))
        metadata = datasets.get(dataset_id, {})

        source = row.get("source") or {}
        source_url = row.get("source_url", "")

        if isinstance(source, dict):
            source_url = (
                source_url
                or source.get("page_url")
                or source.get("url")
                or ""
            )

        if not str(source_url).startswith(
            ("https://", "http://")
        ):
            source_url = ""

        results.append({
            "cpu": str(row.get("cpu") or ""),
            "gpu": str(row.get("gpu") or ""),
            "game": str(row.get("game") or ""),
            "resolution": str(resolution),
            "preset_id": str(row.get("preset_id") or ""),
            "avg_fps": row.get("avg_fps"),
            "low_fps": row.get("low_1pct_fps"),
            "dataset": metadata.get(
                "label", dataset_id
            ),
            "provider": metadata.get(
                "provider", dataset_id
            ),
            "source_url": source_url
        })

    return results


def get_fps_options():
    records = load_records()

    return {
        "games": sorted({
            r["game"] for r in records if r["game"]
        }),
        "resolutions": sorted({
            r["resolution"]
            for r in records if r["resolution"]
        }),
        "presets": sorted({
            r["preset_id"]
            for r in records if r["preset_id"]
        })
    }


def find_fps(cpu, gpu, game, resolution, preset):
    records = load_records()

    matches = []

    for row in records:
        if normalize_cpu(row["cpu"]) != normalize_cpu(cpu):
            continue

        if normalize_gpu(row["gpu"]) != normalize_gpu(gpu):
            continue

        if row["game"] != game:
            continue

        if row["resolution"] != resolution:
            continue

        if row["preset_id"] != preset:
            continue

        if row["avg_fps"] is None:
            continue

        matches.append(row)

    return matches
