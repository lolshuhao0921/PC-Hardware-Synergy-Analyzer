
def recommend_monitor(fps_matches, resolution):

    # No measured benchmark: no recommendation
    if not fps_matches:
        return None

    # Find a benchmark containing average and 1% low FPS
    for result in fps_matches:

        try:
            avg = float(result["avg_fps"])
            low = float(result["low_fps"])
        except (ValueError, TypeError, KeyError):
            continue

        if not (avg > 0 and 0 < low <= avg):
            continue

        # Monitor refresh-rate options
        refresh_rates = [
            60, 75, 100, 120,
            144, 165, 180, 240
        ]

        # Conservative heuristic using 1% low FPS
        suitable = [
            hz for hz in refresh_rates
            if hz <= low
        ]

        if suitable:
            recommended_hz = max(suitable)

            message = (
                f"Based on measured {avg:.0f} average FPS "
                f"and {low:.0f} 1% low FPS at "
                f"{resolution}, a {recommended_hz}Hz "
                "monitor is a reasonable starting point."
            )
        else:
            recommended_hz = 60

            message = (
                "Performance falls below 60 FPS at the "
                "1% low. Consider reducing graphics "
                "settings or choosing a lower resolution."
            )

        return {
            "resolution": resolution,
            "refresh_rate": recommended_hz,
            "message": message
        }

    return None
