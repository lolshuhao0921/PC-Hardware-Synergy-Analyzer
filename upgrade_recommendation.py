
def recommend_upgrades(selected, comparison, conn):

    cpu_suggestions = []
    gpu_suggestions = []

    if not comparison or not comparison.get("baseline"):
        return {
            "cpu": [],
            "gpu": [],
            "message": "No benchmark available for upgrade analysis."
        }

    motherboard = selected["motherboard"]
    psu = selected["psu"]

    # 1. Find faster CPU alternatives
    for item in comparison.get("cpu_alternatives", []):

        if item["change_pct"] <= 0:
            continue

        cpu = conn.execute("""
            SELECT * FROM cpu
            WHERE LOWER(model) = LOWER(?)
        """, (item["model"],)).fetchone()

        if cpu is None:
            status = "Unverified"
            detail = (
                "This CPU is not in the hardware "
                "specifications database."
            )

        elif not cpu["socket"] or not motherboard["socket"]:
            status = "Unverified"
            detail = "CPU or motherboard socket is unknown."

        elif cpu["socket"].upper() != motherboard["socket"].upper():
            status = "Motherboard change required"
            detail = (
                f"CPU socket {cpu['socket']} does not "
                f"match motherboard socket "
                f"{motherboard['socket']}."
            )

        else:
            support = conn.execute("""
                SELECT minimum_bios
                FROM motherboard_cpu_support
                WHERE motherboard_id = ?
                AND cpu_id = ?
            """, (
                motherboard["motherboard_id"],
                cpu["cpu_id"]
            )).fetchone()

            if support is None:
                status = "BIOS support unverified"
                detail = (
                    "Sockets match, but exact CPU support "
                    "has not been verified."
                )

            else:
                status = "Listed as supported"
                bios = support["minimum_bios"]

                detail = (
                    f"CPU support is recorded. "
                    f"Minimum BIOS: {bios or 'Unknown'}. "
                    "Confirm installed BIOS and cooling."
                )

        cpu_suggestions.append({
            "model": item["model"],
            "avg_fps": item["avg_fps"],
            "gain": item["change_pct"],
            "status": status,
            "detail": detail
        })

    # 2. Find faster GPU alternatives
    for item in comparison.get("gpu_alternatives", []):

        if item["change_pct"] <= 0:
            continue

        gpu = conn.execute("""
            SELECT * FROM gpu
            WHERE LOWER(model) = LOWER(?)
        """, (item["model"],)).fetchone()

        if gpu is None:
            status = "Power requirements unverified"
            detail = (
                "Exact GPU specifications are not "
                "available in the hardware database."
            )

        else:
            required = gpu["recommended_psu_w"]
            available = psu["wattage_w"]

            if required is None or available is None:
                status = "PSU verification required"
                detail = (
                    "Insufficient information to "
                    "check PSU wattage."
                )

            elif available < required:
                status = "PSU upgrade recommended"
                detail = (
                    f"Selected PSU: {available}W. "
                    f"GPU reference system recommendation: "
                    f"{required}W."
                )

            else:
                status = "Preliminary wattage pass"
                detail = (
                    f"PSU wattage meets the stored "
                    f"{required}W reference recommendation. "
                    "Verify connectors, cable ratings "
                    "and complete system power requirements."
                )

        gpu_suggestions.append({
            "model": item["model"],
            "avg_fps": item["avg_fps"],
            "gain": item["change_pct"],
            "status": status,
            "detail": detail
        })

    # Show highest benchmark gains first
    cpu_suggestions.sort(
        key=lambda x: x["gain"], reverse=True
    )

    gpu_suggestions.sort(
        key=lambda x: x["gain"], reverse=True
    )

    if not cpu_suggestions and not gpu_suggestions:
        message = (
            "No faster alternatives were found in "
            "the available comparable benchmarks. "
            "This does not mean upgrades are impossible."
        )
    else:
        message = (
            "These are potential performance upgrades "
            "based on comparable benchmark results. "
            "Check compatibility, cost, cooling and "
            "power requirements before upgrading."
        )

    return {
        "cpu": cpu_suggestions[:3],
        "gpu": gpu_suggestions[:3],
        "message": message
    }
