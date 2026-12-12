"""Carga expedientes de demostración en el tenant local.

Lee BOOTSTRAP_ADMIN_EMAIL y BOOTSTRAP_ADMIN_PASSWORD desde .env.
No imprime secretos. Si el código BT-2407 ya existe, no duplica filas.
"""

from __future__ import annotations

import os
import ssl
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("IXENTIA_BASE_URL", "https://localhost")


def load_env() -> None:
    env_file = ROOT / ".env"
    if not env_file.is_file():
        raise SystemExit("falta .env")
    for line in env_file.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith("#") or "=" not in text:
            continue
        key, value = text.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"'))


def main() -> None:
    load_env()
    email = os.environ.get("BOOTSTRAP_ADMIN_EMAIL", "")
    password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD", "")
    if not email or not password or password == "CHANGE_ME":
        raise SystemExit("credenciales de arranque no validas")
    ca = os.environ.get("IXENTIA_CA", "")
    context = ssl.create_default_context(cafile=ca) if ca else ssl.create_default_context()
    if hasattr(ssl, "VERIFY_X509_STRICT"):
        context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    with httpx.Client(base_url=BASE, verify=context, timeout=30.0, follow_redirects=False) as client:
        login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        if login.status_code != 200:
            raise SystemExit(f"acceso rechazado ({login.status_code})")
        csrf = client.cookies.get("csrf_token", "")
        client.headers["X-CSRF-Token"] = csrf
        existing = client.get("/api/v1/projects")
        existing.raise_for_status()
        codes = {item.get("code"): item.get("id") for item in existing.json()}
        if "BT-2407" in codes:
            print("El expediente BT-2407 ya está en la base.")
        else:
            office = create_project(
                client,
                code="BT-2407",
                name="Cuadro general oficinas Norte",
                region="Madrid",
            )
            shop = create_project(
                client,
                code="BT-2418",
                name="Reforma local comercial Chamberí",
                region="Madrid",
            )
            seed_office(client, office)
            seed_shop(client, shop)
            notice(client, "Expediente BT-2407 listo para revisión de calidad.")
            notice(client, "La simulación de fabricante no sustituye el cálculo firmado.")
            codes = {"BT-2407": office, "BT-2418": shop}
            print("Expedientes BT-2407 y BT-2418 guardados.")
        seed_validations(client, codes)
        seed_pem(client, codes)


OFFICE_PEM = {
    "C1": (1.5, 10),
    "C2": (2.5, 20),
    "C3": (4, 25),
    "C4": (6, 16),
    "C6": (2.5, 16),
}


def seed_pem(client: httpx.Client, codes: dict) -> None:
    project_id = codes.get("BT-2407")
    if not isinstance(project_id, str):
        return
    pem = client.get(f"/api/v1/projects/{project_id}/pem")
    pem.raise_for_status()
    data = pem.json()
    if data["project"]["pem_version"] != 1:
        print("El PEM de BT-2407 ya tiene cambios.")
        return
    version = 1
    for circuit_row in data["circuits"]:
        values = OFFICE_PEM.get(circuit_row["tag"])
        if values is None:
            continue
        for operation, value in zip(("set_circuit_section", "set_circuit_protection"), values, strict=True):
            response = client.post(
                f"/api/v1/projects/{project_id}/pem/operations",
                json={"base_version": version, "operation": operation, "target_id": circuit_row["id"], "value": value},
            )
            response.raise_for_status()
            version = response.json()["version"]
    print(f"PEM de BT-2407 en v{version}; C3 queda con 4 mm² y 25 A para que QA lo detecte.")


OFFICE_WORK = [
    ("requirements-engineer", "Extrae los requisitos ITC-BT de la memoria técnica del CGBT.", True),
    ("electrical-calculation", "Comprueba potencias e intensidades de C1 a C6.", True),
    ("cad-unifilar", "Revisa el unifilar del CGBT y del CS-P2.", True),
    ("measurement-engineer", "Mide longitudes de línea y aparamenta del CGBT.", True),
    ("budget-engineer", "Revisa las partidas del capítulo 02 de canalizaciones.", False),
]

SHOP_WORK = [
    ("requirements-engineer", "Revisa los requisitos del local comercial.", False),
]


def seed_validations(client: httpx.Client, codes: dict) -> None:
    current = client.get("/api/v1/agents/validations")
    current.raise_for_status()
    if current.json():
        print("La validación de agentes ya tiene datos.")
        return
    for code, work in (("BT-2407", OFFICE_WORK), ("BT-2418", SHOP_WORK)):
        project_id = codes.get(code)
        if not isinstance(project_id, str):
            continue
        for agent_id, prompt, verify in work:
            client.post(
                "/api/v1/agents/runs",
                json={"agent_id": agent_id, "prompt": prompt, "project_id": project_id},
            ).raise_for_status()
            if verify:
                client.post(
                    f"/api/v1/agents/validations/{project_id}/{agent_id}/review",
                    json={"decision": "approved", "comment": "Revisado en la demo."},
                ).raise_for_status()
    print("Validación de agentes guardada.")


def create_project(client: httpx.Client, *, code: str, name: str, region: str) -> str:
    response = client.post(
        "/api/v1/projects",
        json={"code": code, "name": name, "project_type": "bt", "country": "ES", "region": region},
    )
    response.raise_for_status()
    project_id = response.json()["id"]
    if not isinstance(project_id, str):
        raise SystemExit("respuesta de proyecto no valida")
    return project_id


def seed_office(client: httpx.Client, project_id: str) -> None:
    general = board(client, project_id, "CGBT", "Cuadro general de baja tensión", 400, 3)
    floor = board(client, project_id, "CS-P2", "Cuadro secundario planta 2", 400, 3)
    circuit(client, project_id, general, "C1", "Alumbrado de zonas comunes", 230, 1, 1800, 42)
    circuit(client, project_id, general, "C2", "Tomas de corriente de oficina", 230, 1, 4500, 35)
    circuit(client, project_id, general, "C3", "Climatización de planta", 400, 3, 12000, 28)
    circuit(client, project_id, general, "C4", "Alimentación del cuadro de planta 2", 400, 3, 8000, 18)
    circuit(client, project_id, floor, "C5", "Alumbrado de planta 2", 230, 1, 2200, 24)
    circuit(client, project_id, floor, "C6", "SAI de salas de reuniones", 230, 1, 3000, 16)
    equipment(client, project_id, "QF1", "Interruptor automático", "Schneider Electric", "NSX100F")
    equipment(client, project_id, "ID1", "Interruptor diferencial", "Schneider Electric", "iID 4P 40A")
    equipment(client, project_id, "QM1", "Magnetotérmico", "ABB", "S203-C16")
    deliverable(client, project_id, "UNI-01", "Unifilar del cuadro general")
    deliverable(client, project_id, "MEM-01", "Memoria técnica de baja tensión")
    deliverable(client, project_id, "PRE-01", "Medición y presupuesto")
    canals = requirement(client, project_id, "BT-17", "Canalizaciones fijadas y accesibles según ITC-BT-17.")
    requirement(client, project_id, "BT-19", "Caída de tensión máxima del 3 % en circuitos interiores.")
    requirement(client, project_id, "BT-24", "Protección diferencial de 30 mA en tomas de uso general.")
    client.post("/api/v1/approvals", json={"requirement_id": canals, "decision": "approved"}).raise_for_status()
    issue(
        client,
        project_id,
        "high",
        "La climatización C3 supera la potencia prevista en la acometida de compañía.",
    )
    issue(client, project_id, "medium", "Falta el plano de puesta a tierra del local de oficinas.")
    client.post(
        "/api/v1/changes",
        json={
            "project_id": project_id,
            "description": "Se añade el circuito de SAI en las salas de reuniones.",
            "old_revision": "A",
            "new_revision": "B",
        },
    ).raise_for_status()
    item(client, project_id, "01", "CGBT", "Cuadro general 400 V premontado", "ud", 1, 1850)
    item(client, project_id, "02", "RZ1-5G6", "Cable RZ1-K 5G6 libre de halógenos", "m", 42, 4.8)
    item(client, project_id, "02", "BAND-200", "Bandeja portacables de 200 mm", "m", 35, 12.4)
    item(client, project_id, "03", "CLIMA", "Acometida de climatización desde cuadro", "ud", 1, 640)
    item(client, project_id, "04", "ID-4P", "Diferencial 4P 40 A 30 mA", "ud", 1, 96.5)


def seed_shop(client: httpx.Client, project_id: str) -> None:
    main = board(client, project_id, "CG-LOC", "Cuadro del local comercial", 400, 3)
    circuit(client, project_id, main, "L1", "Alumbrado de venta", 230, 1, 1600, 22)
    circuit(client, project_id, main, "L2", "Fuerza de mostrador", 230, 1, 3500, 14)
    equipment(client, project_id, "QM-L1", "Magnetotérmico", "Hager", "MCB C10")
    deliverable(client, project_id, "UNI-02", "Unifilar del local")
    requirement(client, project_id, "BT-25", "Circuitos de alumbrado separados de la fuerza.")
    issue(client, project_id, "low", "Confirmar la altura de las luminarias del escaparate.")
    item(client, project_id, "01", "DL-18W", "Downlight LED 18 W", "ud", 16, 28.9)
    item(client, project_id, "02", "SCH-16", "Toma schuko empotrada", "ud", 12, 9.75)


def board(client: httpx.Client, project_id: str, tag: str, name: str, voltage: int, phases: int) -> str:
    response = client.post(
        f"/api/v1/projects/{project_id}/boards",
        json={"tag": tag, "name": name, "voltage_v": voltage, "phases": phases, "earthing_system": "TT"},
    )
    response.raise_for_status()
    return str(response.json()["id"])


def circuit(
    client: httpx.Client,
    project_id: str,
    board_id: str,
    tag: str,
    description: str,
    voltage: int,
    phases: int,
    power: int,
    length: int,
) -> None:
    client.post(
        f"/api/v1/projects/{project_id}/circuits",
        json={
            "board_id": board_id,
            "tag": tag,
            "description": description,
            "voltage_v": voltage,
            "phases": phases,
            "power_w": power,
            "length_m": length,
        },
    ).raise_for_status()


def equipment(client: httpx.Client, project_id: str, tag: str, asset_type: str, manufacturer: str, model: str) -> None:
    client.post(
        f"/api/v1/projects/{project_id}/equipment",
        json={"tag": tag, "asset_type": asset_type, "manufacturer": manufacturer, "model": model},
    ).raise_for_status()


def deliverable(client: httpx.Client, project_id: str, code: str, name: str) -> None:
    client.post(
        f"/api/v1/projects/{project_id}/deliverables",
        json={"code": code, "name": name, "discipline": "electrical"},
    ).raise_for_status()


def requirement(client: httpx.Client, project_id: str, code: str, description: str) -> str:
    response = client.post(
        "/api/v1/requirements",
        json={"project_id": project_id, "code": code, "description": description},
    )
    response.raise_for_status()
    return str(response.json()["id"])


def issue(client: httpx.Client, project_id: str, severity: str, description: str) -> None:
    client.post(
        "/api/v1/issues",
        json={"project_id": project_id, "severity": severity, "description": description},
    ).raise_for_status()


def item(
    client: httpx.Client,
    project_id: str,
    chapter: str,
    code: str,
    description: str,
    unit: str,
    quantity: float,
    price: float,
) -> None:
    amount = round(quantity * price, 2)
    client.post(
        "/api/v1/budgets/items",
        json={
            "project_id": project_id,
            "chapter": chapter,
            "code": code,
            "description": description,
            "unit": unit,
            "quantity": quantity,
            "unit_price": price,
            "amount": amount,
        },
    ).raise_for_status()


def notice(client: httpx.Client, message: str) -> None:
    client.post("/api/v1/notifications", json={"message": message}).raise_for_status()


if __name__ == "__main__":
    try:
        main()
    except httpx.HTTPError as exc:
        print(f"No se pudo guardar el expediente: {exc.__class__.__name__}", file=sys.stderr)
        raise SystemExit(1) from exc
