from typing import Any, Dict, List, Optional, Tuple

TH: Dict[str, Dict[str, float]] = {
    "energy": {"alert": 400, "block": 550},
    "co2": {"alert": 1000, "block": 1400},
    "temp": {"alert": 33, "block": 38},
    "noise": {"alert": 0.75, "block": 0.90},
}


def to_num(val: Any) -> Optional[float]:
    try:
        if val is None:
            return None
        n = float(val)
        if n != n:  # NaN check
            return None
        return n
    except Exception:
        return None


def evaluate_reading(payload: Dict[str, Any]) -> Tuple[str, List[str]]:
    """
    Returns: (status, reasons)
    status in {"NORMAL", "ALERT"}
    Admin decides BLOCKED separately.
    """
    reasons: List[str] = []
    alert = False

    energy_w = to_num(payload.get("energy_w")) or 0.0
    co2_ppm = to_num(payload.get("co2_ppm"))
    temp_c = to_num(payload.get("temp_c"))
    noise = to_num(payload.get("noise"))

    # Energy
    if energy_w >= TH["energy"]["alert"]:
        alert = True
        reasons.append(f"energy_w>={TH['energy']['alert']}")

    # CO2
    if co2_ppm is not None and co2_ppm >= TH["co2"]["alert"]:
        alert = True
        reasons.append(f"co2_ppm>={TH['co2']['alert']}")

    # Temperature
    if temp_c is not None and temp_c >= TH["temp"]["alert"]:
        alert = True
        reasons.append(f"temp_c>={TH['temp']['alert']}")

    # Noise
    if noise is not None and noise >= TH["noise"]["alert"]:
        alert = True
        reasons.append(f"noise>={TH['noise']['alert']}")

    if alert:
        return "ALERT", reasons

    return "NORMAL", []

# def evaluate_reading(payload: Dict[str, Any]) -> Tuple[str, List[str]]:
    """
    Returns: (status, reasons)
    status in {"NORMAL", "ALERT", "BLOCKED"}
    """
    reasons: List[str] = []
    blocked = False
    alert = False

    energy_w = to_num(payload.get("energy_w")) or 0.0
    co2_ppm = to_num(payload.get("co2_ppm"))
    temp_c = to_num(payload.get("temp_c"))
    noise = to_num(payload.get("noise"))

    # Energy
    if energy_w >= TH["energy"]["block"]:
        blocked = True
        reasons.append(f"energy_w>={TH['energy']['block']}")
    elif energy_w >= TH["energy"]["alert"]:
        alert = True
        reasons.append(f"energy_w>={TH['energy']['alert']}")

    # CO2
    if co2_ppm is not None:
        if co2_ppm >= TH["co2"]["block"]:
            blocked = True
            reasons.append(f"co2_ppm>={TH['co2']['block']}")
        elif co2_ppm >= TH["co2"]["alert"]:
            alert = True
            reasons.append(f"co2_ppm>={TH['co2']['alert']}")

    # Temperature
    if temp_c is not None:
        if temp_c >= TH["temp"]["block"]:
            blocked = True
            reasons.append(f"temp_c>={TH['temp']['block']}")
        elif temp_c >= TH["temp"]["alert"]:
            alert = True
            reasons.append(f"temp_c>={TH['temp']['alert']}")

    # Noise
    if noise is not None:
        if noise >= TH["noise"]["block"]:
            blocked = True
            reasons.append(f"noise>={TH['noise']['block']}")
        elif noise >= TH["noise"]["alert"]:
            alert = True
            reasons.append(f"noise>={TH['noise']['alert']}")

    if blocked:
        return "BLOCKED", reasons
    if alert:
        return "ALERT", reasons
    return "NORMAL", []