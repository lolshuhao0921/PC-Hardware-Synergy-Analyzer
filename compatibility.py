from power_analysis import analyze_psu_power

def analyze_build(selected, conn):

    cpu = selected["cpu"]
    gpu = selected["gpu"]
    motherboard = selected["motherboard"]
    psu = selected["psu"]

    results = {}

    # 1. CPU and motherboard compatibility
    cpu_socket = (cpu["socket"] or "").strip().upper()
    board_socket = (
        motherboard["socket"] or ""
    ).strip().upper()

    if not cpu_socket or not board_socket:
        results["motherboard"] = {
            "status": "Unverified",
            "message": "CPU or motherboard socket data is missing."
        }

    elif cpu_socket != board_socket:
        results["motherboard"] = {
            "status": "Incompatible",
            "message": (
                f"CPU socket {cpu_socket} does not match "
                f"motherboard socket {board_socket}."
            )
        }

    else:
        # Check exact CPU support, not just socket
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
            results["motherboard"] = {
                "status": "Unverified",
                "message": (
                    f"Both use {cpu_socket}, but exact CPU "
                    "support and BIOS requirements have "
                    "not been verified."
                )
            }
        else:
            bios = support["minimum_bios"]

            message = (
                "This CPU is listed as supported by the "
                "motherboard manufacturer. "
            )

            if bios:
                message += (
                    f"Reported minimum BIOS: {bios}. "
                    "Check the installed BIOS version and "
                    "confirm the requirement on the "
                    "manufacturer's official support page."
                )
            else:
                message += (
                    "The minimum required BIOS version "
                    "has not yet been recorded."
                )

            results["motherboard"] = {
                "status": "Supported - BIOS check required",
                "message": message
            }

    # 2. Advanced PSU and GPU power analysis
            results["psu"] = analyze_psu_power(
                gpu,
                psu,
                conn
            )
    
    # 3. RAM and motherboard compatibility
    ram = selected.get("ram")

    if ram is None:
        results["ram"] = {
            "status": "Unverified",
            "message": "No RAM configuration selected."
        }

    else:
        ram_type = str(
            ram.get("ram_type") or ""
        ).strip().upper()

        board_ram_type = str(
            motherboard.get("ram_type") or ""
        ).strip().upper()

        if not ram_type or not board_ram_type:
            results["ram"] = {
                "status": "Unverified",
                "message": "RAM type information is missing."
            }

        elif ram_type != board_ram_type:
            results["ram"] = {
                "status": "Incompatible",
                "message": (
                    f"Selected RAM uses {ram_type}, "
                    f"but the motherboard requires "
                    f"{board_ram_type}."
                )
            }

        else:
            results["ram"] = {
                "status": "Preliminary type match",
                "message": (
                    f"RAM type {ram_type} matches "
                    "the motherboard. Actual memory "
                    "speed, capacity, module support "
                    "and stability still require "
                    "verification."
                )
            }

    
    # PSU and GPU power compatibility
    results["psu"] = analyze_psu_power(
        selected["gpu"],
        selected["psu"],
        conn
    )
    
    # Storage and motherboard compatibility
    storage = selected.get("storage")

    if storage is None:
        results["storage"] = {
            "status": "Unverified",
            "message": "No storage device selected."
        }

    else:
        interface = storage.get("interface")
        pcie_gen = storage.get("pcie_gen")

        support = conn.execute("""
            SELECT slots, max_pcie_gen
            FROM motherboard_storage_support
            WHERE motherboard_id = ?
              AND interface = ?
        """, (
            motherboard["motherboard_id"],
            interface
        )).fetchone()

        if support is None:
            results["storage"] = {
                "status": "Unverified",
                "message": (
                    "Storage interface support has not "
                    "been verified for this motherboard."
                )
            }

        elif (
            interface == "NVME_M2"
            and pcie_gen is not None
            and support["max_pcie_gen"] is not None
            and pcie_gen > support["max_pcie_gen"]
        ):
            results["storage"] = {
                "status": "Preliminary match - speed limited",
                "message": (
                    f"The SSD uses PCIe {pcie_gen}.0, "
                    f"but the motherboard supports up to "
                    f"PCIe {support['max_pcie_gen']}.0 "
                    "on its listed M.2 slots. "
                    "Confirm device backward compatibility "
                    "and available slots."
                )
            }

        else:
            results["storage"] = {
                "status": "Preliminary interface match",
                "message": (
                    f"The motherboard has "
                    f"{support['slots']} listed ports/slots "
                    f"for {interface}. "
                    "Verify available connections, "
                    "physical clearance and required cables."
                )
            }

    return results