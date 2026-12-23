
import json
from pathlib import Path
from flask import Blueprint, render_template, request

modern_fps_bp = Blueprint("modern_fps", __name__)

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "reference_modern_fps.json"

FIELDS = [
    "dataset_id",
    "cpu",
    "gpu",
    "game",
    "resolution",
    "preset_id"
]


@modern_fps_bp.route("/modern-fps")
def lookup():

    if not DATA_FILE.exists():
        return "Modern benchmark JSON not found.", 500

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        catalog = json.load(file)

    datasets = {
        d["id"]: d
        for d in catalog.get("datasets", [])
    }

    # Convert nested JSON into easy-to-use records
    records = []

    for row in catalog.get("rows", []):
        resolution = row.get("resolution") or {}

        if isinstance(resolution, dict):
            resolution = resolution.get("id", "")

        source = row.get("source") or {}
        test_date = row.get("test_date") or {}

        records.append({
            "dataset_id": row.get("dataset_id", ""),
            "cpu": row.get("cpu", ""),
            "gpu": row.get("gpu", ""),
            "game": row.get("game", ""),
            "resolution": resolution,
            "preset_id": row.get("preset_id", ""),
            "preset": row.get("preset", ""),
            "avg_fps": row.get("avg_fps"),
            "low_fps": row.get("low_1pct_fps"),
            "provider": row.get("provider_name", ""),
            "source_url": source.get("page_url", ""),
            "test_scene": row.get("test_scene", ""),
            "test_date": (
                test_date.get("label", "Unknown")
                if isinstance(test_date, dict)
                else str(test_date)
            ),
            "source_published": row.get(
                "source_published", ""
            )
        })

    # Dropdown values from actual data
    options = {
        field: sorted({
            str(row[field])
            for row in records
            if row.get(field)
        })
        for field in FIELDS
    }

    # User selections
    selected = {
        field: request.args.get(field, "")
        for field in FIELDS
    }

    complete = all(selected.values())

    # Only return an exact benchmark match
    matches = []

    if complete:
        matches = [
            row for row in records
            if all(
                str(row[field]) == selected[field]
                for field in FIELDS
            )
        ]

    return render_template(
        "modern_fps.html",
        options=options,
        selected=selected,
        complete=complete,
        matches=matches,
        datasets=datasets
    )
