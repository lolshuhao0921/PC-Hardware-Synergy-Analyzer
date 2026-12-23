def analyze_psu_power(gpu, psu, conn):

    warnings = []
    reviews = []
    information = []

    # 1. Compare PSU capacity with reference recommendation
    psu_watts = psu["wattage_w"]
    recommended = gpu["recommended_psu_w"]

    if psu_watts is None or recommended is None:
        reviews.append(
            "System PSU wattage requirements are incomplete."
        )
    elif psu_watts < recommended:
        warnings.append(
            f"The selected {psu_watts}W PSU is below "
            f"the GPU's {recommended}W reference "
            "system recommendation."
        )
    else:
        information.append(
            f"The {psu_watts}W PSU meets the stored "
            f"{recommended}W reference recommendation."
        )

    # 2. Retrieve structured GPU power requirements
    gpu_req = conn.execute("""
        SELECT * FROM gpu_power_requirement
        WHERE gpu_id = ?
    """, (gpu["gpu_id"],)).fetchone()

    # 3. Retrieve structured PSU connector specifications
    psu_spec = conn.execute("""
        SELECT * FROM psu_connector_spec
        WHERE psu_id = ?
    """, (psu["psu_id"],)).fetchone()

    if gpu_req is None:
        reviews.append(
            "GPU connector requirements have not "
            "been verified."
        )

    elif psu_spec is None:
        reviews.append(
            "PSU cable specifications are not "
            "available for this model."
        )

    elif gpu_req["connector_type"] == "pcie_16pin":

        count = psu_spec["native_connector_count"]
        cable_watts = psu_spec["native_cable_w"]

        if (
            psu_spec["connector_type"] != "pcie_16pin"
            or count is None
            or count < 1
        ):
            reviews.append(
                "A suitable native 16-pin connector "
                "has not been verified. An approved "
                "adapter may be possible but requires "
                "separate verification."
            )

        elif cable_watts is None:
            reviews.append(
                "The native 16-pin cable power rating "
                "is unknown."
            )

        else:
            minimum = gpu_req["min_native_cable_w"]
            reference = gpu_req["reference_cable_w"]

            information.append(
                f"PSU native 16-pin cable: "
                f"{cable_watts}W rated."
            )

            if minimum is not None:
                if cable_watts < minimum:
                    warnings.append(
                        f"Cable rating is below the "
                        f"GPU's listed {minimum}W "
                        "setup minimum."
                    )
                else:
                    information.append(
                        f"The cable meets the listed "
                        f"{minimum}W setup minimum."
                    )

            if (
                reference is not None
                and cable_watts < reference
            ):
                reviews.append(
                    f"The GPU reference specification "
                    f"also lists a {reference}W cable "
                    "option. Confirm the exact card "
                    "and supported power configuration."
                )

        if psu_spec["reference_sku"]:
            reviews.append(
                "The PSU cable information applies "
                f"to SKU {psu_spec['reference_sku']}. "
                "Confirm the user's exact PSU version."
            )

    else:
        reviews.append(
            "This GPU connector type requires "
            "additional validation rules."
        )

    # 4. Determine the overall preliminary result
    if warnings:
        status = "Warning"
    elif reviews:
        status = "Review required"
    else:
        status = "Preliminary pass"

    message = " ".join(
        warnings + information + reviews
    )

    message += (
        " Final compatibility also depends on "
        "the complete PC configuration and "
        "manufacturer instructions."
    )

    return {
        "status": status,
        "message": message
    }
