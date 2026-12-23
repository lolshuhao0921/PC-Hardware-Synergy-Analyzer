
def summarize_build(analysis):

    if not analysis:
        return None

    checks = {
        "motherboard": "CPU and Motherboard",
        "psu": "Power Supply",
        "ram": "RAM",
        "storage": "Storage"
    }

    details = []
    incompatible = []
    warnings = []

    for key, label in checks.items():

        result = analysis.get(key)

        if not isinstance(result, dict):
            status = "Unverified"
            message = "Compatibility check is unavailable."
        else:
            status = str(
                result.get("status", "Unverified")
            )
            message = str(
                result.get("message", "")
            )

        details.append({
            "component": label,
            "status": status,
            "message": message
        })

        status_lower = status.lower()

        if "incompatible" in status_lower:
            incompatible.append(label)

        elif any(word in status_lower for word in [
            "warning",
            "unverified",
            "review",
            "bios"
        ]):
            warnings.append(label)

    if incompatible:
        overall_status = "Incompatible"
        blocked = True

        message = (
            "The selected configuration contains "
            "incompatible components: "
            + ", ".join(incompatible)
            + ". Resolve these problems before "
            "using this PC configuration."
        )

    elif warnings:
        overall_status = "Review Required"
        blocked = False

        message = (
            "No incompatible components were identified, "
            "but some requirements still need verification: "
            + ", ".join(warnings)
            + "."
        )

    else:
        overall_status = "Preliminary Match"
        blocked = False

        message = (
            "No known incompatibilities were detected. "
            "Full compatibility is not guaranteed. "
            "Verify BIOS, RAM support, power connectors, "
            "storage connections and physical clearance."
        )

    return {
        "status": overall_status,
        "blocked": blocked,
        "message": message,
        "details": details
    }
