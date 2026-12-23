import math

from fps_service import (
    load_records,
    normalize_cpu,
    normalize_gpu
)


def valid_fps(value):
    try:
        fps = float(value)
        if math.isfinite(fps) and fps > 0:
            return fps
    except (TypeError, ValueError):
        pass

    return None


def analyze_bottleneck(fps_matches):

    # A benchmark is required for comparison
    if not fps_matches:
        return {
            "baseline": None,
            "cpu_alternatives": [],
            "gpu_alternatives": [],
            "message": (
                "No matching benchmark is available. "
                "CPU/GPU performance comparison cannot "
                "be calculated."
            )
        }

    baseline = fps_matches[0]
    baseline_fps = valid_fps(
        baseline.get("avg_fps")
    )

    if baseline_fps is None:
        return {
            "baseline": None,
            "cpu_alternatives": [],
            "gpu_alternatives": [],
            "message": "Valid baseline FPS is unavailable."
        }

    cpu_alternatives = []
    gpu_alternatives = []

    # Compare only within the same source dataset,
    # game, resolution and graphics preset.
    for record in load_records():

        if record["dataset"] != baseline["dataset"]:
            continue

        if record["game"] != baseline["game"]:
            continue

        if record["resolution"] != baseline["resolution"]:
            continue

        if record["preset_id"] != baseline["preset_id"]:
            continue

        alternative_fps = valid_fps(
            record.get("avg_fps")
        )

        if alternative_fps is None:
            continue

        same_cpu = (
            normalize_cpu(record["cpu"])
            == normalize_cpu(baseline["cpu"])
        )

        same_gpu = (
            normalize_gpu(record["gpu"])
            == normalize_gpu(baseline["gpu"])
        )

        # Only one component may change
        if same_cpu == same_gpu:
            continue

        fps_difference = (
            alternative_fps - baseline_fps
        )

        percent_change = (
            fps_difference / baseline_fps
        ) * 100

        if same_gpu:
            cpu_alternatives.append({
                "model": record["cpu"],
                "avg_fps": alternative_fps,
                "change_pct": percent_change
            })

        elif same_cpu:
            gpu_alternatives.append({
                "model": record["gpu"],
                "avg_fps": alternative_fps,
                "change_pct": percent_change
            })

    # Remove duplicate model comparisons
    def unique_models(items):
        unique = {}

        for item in items:
            key = item["model"].lower()

            if key not in unique:
                unique[key] = item

        return sorted(
            unique.values(),
            key=lambda item: item["avg_fps"],
            reverse=True
        )

    cpu_alternatives = unique_models(
        cpu_alternatives
    )

    gpu_alternatives = unique_models(
        gpu_alternatives
    )

    if cpu_alternatives and gpu_alternatives:
        message = (
            "Both CPU and GPU comparisons are available. "
            "The FPS differences show how performance "
            "changes with alternative components. "
            "They do not establish an exact bottleneck."
        )

    elif cpu_alternatives:
        message = (
            "CPU comparisons are available, but GPU "
            "comparisons are insufficient for a complete "
            "bottleneck assessment."
        )

    elif gpu_alternatives:
        message = (
            "GPU comparisons are available, but CPU "
            "comparisons are insufficient for a complete "
            "bottleneck assessment."
        )

    else:
        message = (
            "No comparable alternative configurations "
            "are available for these settings."
        )

    return {
        "baseline": baseline_fps,
        "cpu_alternatives": cpu_alternatives[:5],
        "gpu_alternatives": gpu_alternatives[:5],
        "message": message
    }
