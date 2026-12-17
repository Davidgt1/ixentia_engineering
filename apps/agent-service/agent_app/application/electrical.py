"""Estimación eléctrica preliminar. No sustituye a Caneco ni a un cálculo firmado."""

from __future__ import annotations

import math
from dataclasses import dataclass

COS_PHI = 0.9
GAMMA = {"Cu": 48.0, "Al": 30.0}
SECTIONS = (1.5, 2.5, 4.0, 6.0, 10.0, 16.0, 25.0, 35.0, 50.0, 70.0, 95.0, 120.0, 150.0, 185.0, 240.0)
PROTECTIONS = (6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 400, 630)
# Orientativo: cobre, aislamiento PVC, método B, dos conductores cargados, 40 ºC (ITC-BT-19, tabla 1).
# La admisible real depende del método de instalación; la confirma Caneco.
IZ_REFERENCE = {
    1.5: 15,
    2.5: 21,
    4.0: 27,
    6.0: 36,
    10.0: 50,
    16.0: 66,
    25.0: 84,
    35.0: 104,
    50.0: 125,
    70.0: 160,
    95.0: 194,
    120.0: 225,
    150.0: 260,
    185.0: 297,
    240.0: 350,
}
THREE_LOADED_FACTOR = 0.9
LIGHTING_WORDS = ("alumbrado", "iluminacion", "iluminación", "luminaria", "emergencia")
DWELLING_USES = {"vivienda", "viviendas", "residencial"}
PUBLIC_USES = {
    "publica_concurrencia",
    "pública concurrencia",
    "publica concurrencia",
    "sociocultural",
    "auditorio",
    "restauracion",
    "restauración",
    "restaurante",
    "bar",
    "cafeteria",
    "cafetería",
    "hosteleria",
    "hostelería",
}
OCCUPANCY_USES = {"comercial", "comercio", "comercio_sanitario", "oficinas", "sanitario"}
OCCUPANCY_M2_PER_PERSON = 0.8
OCCUPANCY_LIMIT = 50


@dataclass(frozen=True)
class CircuitCheck:
    circuit_id: str
    tag: str
    design_current_a: float
    suggested_protection_a: int | None
    protection_a: int | None
    section_mm2: float | None
    required_section_mm2: float | None
    iz_a: float | None
    voltage_drop_pct: float | None
    drop_limit_pct: float
    complete: bool


def design_current(power_w: float, voltage_v: float, phases: int) -> float:
    if power_w <= 0 or voltage_v <= 0:
        return 0.0
    if phases == 3:
        return power_w / (math.sqrt(3) * voltage_v * COS_PHI)
    return power_w / (voltage_v * COS_PHI)


def admissible_current(section_mm2: float, phases: int) -> float | None:
    base = IZ_REFERENCE.get(float(section_mm2))
    if base is None:
        return None
    return base * (THREE_LOADED_FACTOR if phases == 3 else 1.0)


def voltage_drop_pct(
    power_w: float, length_m: float, section_mm2: float, voltage_v: float, phases: int, conductor: str = "Cu"
) -> float:
    if power_w <= 0 or length_m <= 0 or section_mm2 <= 0 or voltage_v <= 0:
        return 0.0
    factor = 100.0 if phases == 3 else 200.0
    return factor * length_m * power_w / (GAMMA.get(conductor, GAMMA["Cu"]) * section_mm2 * voltage_v**2)


def drop_limit_pct(description: str, building_use: str) -> float:
    if building_use.strip().lower() in DWELLING_USES:
        return 3.0
    lowered = description.lower()
    if any(word in lowered for word in LIGHTING_WORDS):
        return 3.0
    return 5.0


def pick_protection(current_a: float) -> int | None:
    for value in PROTECTIONS:
        if value >= current_a:
            return value
    return None


def pick_section(
    protection_a: float, power_w: float, length_m: float, voltage_v: float, phases: int, limit_pct: float
) -> float | None:
    for section in SECTIONS:
        iz = admissible_current(section, phases)
        if iz is None or iz < protection_a:
            continue
        if voltage_drop_pct(power_w, length_m, section, voltage_v, phases) <= limit_pct:
            return section
    return None


def check_circuit(circuit: dict, building_use: str) -> CircuitCheck:
    power = float(circuit.get("power_w") or 0)
    length = float(circuit.get("length_m") or 0)
    voltage = float(circuit.get("voltage_v") or 0)
    phases = int(circuit.get("phases") or 1)
    section = circuit.get("section_mm2")
    protection = circuit.get("protection_a")
    limit = drop_limit_pct(str(circuit.get("description", "")), building_use)
    current = design_current(power, voltage, phases)
    suggested = pick_protection(current) if current > 0 else None
    basis = protection or suggested
    required = pick_section(basis, power, length, voltage, phases, limit) if basis and length > 0 else None
    drop = voltage_drop_pct(power, length, float(section), voltage, phases) if section and length > 0 else None
    return CircuitCheck(
        circuit_id=str(circuit.get("id", "")),
        tag=str(circuit.get("tag", "")),
        design_current_a=round(current, 2),
        suggested_protection_a=suggested,
        protection_a=protection,
        section_mm2=float(section) if section else None,
        required_section_mm2=required,
        iz_a=admissible_current(float(section), phases) if section else None,
        voltage_drop_pct=round(drop, 3) if drop is not None else None,
        drop_limit_pct=limit,
        complete=power > 0 and length > 0 and voltage > 0,
    )


def total_power_w(pem: dict) -> int:
    return sum(int(item.get("power_w") or 0) for item in pem.get("circuits", []))


def needs_project(building_use: str, total_w: int) -> tuple[bool, str]:
    use = building_use.strip().lower()
    if use in PUBLIC_USES:
        return True, "Local de pública concurrencia: necesita proyecto siempre (ITC-BT-04, 3.1; ITC-BT-28, 1)."
    if use == "unifamiliar":
        return total_w > 50_000, "Vivienda unifamiliar: proyecto si P > 50 kW (ITC-BT-04, 3.1)."
    return total_w > 100_000, "Proyecto si P > 100 kW por caja general de protección (ITC-BT-04, 3.1)."
