"""Premisas mínimas para arrancar un expediente de pública concurrencia.

Las demás familias no tienen lista y no se rellenan con esta. El texto del
usuario es un dato. De aquí no salen secciones, protecciones ni un
cumplimiento del REBT: solo lo que el usuario ha dicho, ya validado.
"""

from __future__ import annotations

import re

OCCUPANCY = frozenset({"comercio", "oficinas", "sanitario", "comercio_sanitario"})
_LIMITS = {"intent": 2000, "holder": 200, "author": 200, "place": 120, "use_note": 40, "building_use": 40}
_PHRASES = (
    ("venta de audífonos", "comercio", "venta de audífonos"),
    ("venta de audifonos", "comercio", "venta de audífonos"),
    ("local comercial", "comercio", ""),
    ("pública concurrencia", "publica concurrencia", ""),
    ("publica concurrencia", "publica concurrencia", ""),
)
_WORDS = (
    ("restaurante", "restaurante", ""),
    ("restauración", "restaurante", ""),
    ("restauracion", "restaurante", ""),
    ("cafetería", "cafeteria", ""),
    ("cafeteria", "cafeteria", ""),
    ("hostelería", "hosteleria", ""),
    ("hosteleria", "hosteleria", ""),
    ("audífonos", "comercio", "venta de audífonos"),
    ("audifonos", "comercio", "venta de audífonos"),
    ("óptica", "comercio", "óptica"),
    ("optica", "comercio", "óptica"),
    ("comercio", "comercio", ""),
    ("oficina", "oficinas", ""),
    ("oficinas", "oficinas", ""),
    ("hotel", "hosteleria", ""),
    ("tienda", "comercio", ""),
    ("bar", "bar", ""),
)
_LABELS = (
    ("referencia catastral", "cadastral_ref"),
    ("superficie útil", "area_m2"),
    ("superficie util", "area_m2"),
    ("atención al público", "public_area_m2"),
    ("atencion al publico", "public_area_m2"),
    ("simultaneidad", "simultaneity"),
    ("emplazamiento", "place"),
    ("iluminación", "lighting"),
    ("iluminacion", "lighting"),
    ("emergencias", "emergency"),
    ("coeficiente", "simultaneity"),
    ("descripción", "intent"),
    ("descripcion", "intent"),
    ("suministro", "supply"),
    ("superficie", "area_m2"),
    ("ingeniero", "author"),
    ("catastro", "cadastral_ref"),
    ("municipio", "place"),
    ("receptores", "loads"),
    ("lumínico", "lighting"),
    ("luminico", "lighting"),
    ("emergencia", "emergency"),
    ("trámite", "procedure"),
    ("tramite", "procedure"),
    ("público", "public_area_m2"),
    ("publico", "public_area_m2"),
    ("titular", "holder"),
    ("planos", "plans"),
    ("equipos", "loads"),
    ("objeto", "intent"),
    ("autor", "author"),
    ("uso", "building_use"),
)
_LOAD = re.compile(
    r"^(?:[-*]\s*)?(?P<name>.+?)\s+(?P<power>\d+(?:[.,]\d+)?)\s*(?P<unit>kW|W)\b(?:\s+(?P<length>\d+)\s*m)?\s*$",
    re.IGNORECASE,
)
_OBJETO = "Objeto: qué quiere el cliente, en una frase"
_TRAMITE = "Trámite: legalización o ejecución"
_USO = "Uso: bar, restaurante, cafetería, hotel, comercio, oficina u óptica (pública concurrencia)"
_TITULAR = "Titular: nombre del titular de la instalación"
_INGENIERO = "Ingeniero: nombre de quien firma el proyecto"
_CATASTRO = "Referencia catastral: de 7 a 30 letras o números"
_LUGAR = "Emplazamiento: municipio"
_SUMINISTRO = "Suministro: 230 V monofásico o 400 V trifásico, y tierra TT, TN o IT"
_SIMULT = "Simultaneidad: coeficiente entre 0 y 1, según cómo vayan a funcionar los equipos"
_AREA = "Superficie útil: metros cuadrados del local"
_PUBLICO = "Público: metros cuadrados de atención al público, sin pasillos ni servicios"
_LUZ = "Iluminación: sí o no, si arquitectura ya dio la distribución de luminarias"
_EMERG = "Emergencias: sí o no, si el alumbrado de emergencia ya está definido"
_PLANOS = "Planos: sí o no, si hay plano de planta con mecanismos y alumbrado"
_CARGAS = "Receptores: una línea por equipo, como «- horno 7000 W 12 m»"
_FASES = "Receptores: el suministro es monofásico y hay un equipo trifásico; unifica las fases"


def blank() -> dict:
    return {
        "intent": "",
        "procedure": "",
        "building_use": "",
        "use_note": "",
        "holder": "",
        "author": "",
        "cadastral_ref": "",
        "place": "",
        "voltage_v": None,
        "phases": None,
        "earthing": "",
        "simultaneity": None,
        "area_m2": None,
        "public_area_m2": None,
        "lighting": "",
        "emergency": "",
        "plans": "",
        "loads": [],
    }


def pending_lines(data: dict) -> list[str]:
    """Mismas frases que project-service. Un test compara las dos listas."""
    lines: list[str] = []
    if len(_plain(data.get("intent"), 2000)) < 10:
        lines.append(_OBJETO)
    if data.get("procedure") not in {"legalizacion", "ejecucion"}:
        lines.append(_TRAMITE)
    if len(_plain(data.get("building_use"), 40)) < 2:
        lines.append(_USO)
    if len(_plain(data.get("holder"), 200)) < 2:
        lines.append(_TITULAR)
    if len(_plain(data.get("author"), 200)) < 2:
        lines.append(_INGENIERO)
    if re.fullmatch(r"[A-Za-z0-9]{7,30}", _plain(data.get("cadastral_ref"), 30)) is None:
        lines.append(_CATASTRO)
    if len(_plain(data.get("place"), 120)) < 2:
        lines.append(_LUGAR)
    voltage = data.get("voltage_v")
    phases = data.get("phases")
    earth = str(data.get("earthing") or "")
    if voltage not in {230, 400} or phases not in {1, 3} or earth not in {"TT", "TN", "IT"}:
        lines.append(_SUMINISTRO)
    elif (voltage == 230 and phases != 1) or (voltage == 400 and phases != 3):
        lines.append(_SUMINISTRO)
    factor = data.get("simultaneity")
    if not isinstance(factor, (int, float)) or isinstance(factor, bool) or not 0 < float(factor) <= 1:
        lines.append(_SIMULT)
    area = data.get("area_m2")
    if not isinstance(area, (int, float)) or isinstance(area, bool) or not 0 < float(area) <= 100_000:
        lines.append(_AREA)
    use = _plain(data.get("building_use"), 40).lower()
    public = data.get("public_area_m2")
    if use in OCCUPANCY and (
        not isinstance(public, (int, float)) or isinstance(public, bool) or not 0 < float(public) <= 100_000
    ):
        lines.append(_PUBLICO)
    if data.get("lighting") not in {"si", "no"}:
        lines.append(_LUZ)
    if data.get("emergency") not in {"si", "no"}:
        lines.append(_EMERG)
    if data.get("plans") not in {"si", "no"}:
        lines.append(_PLANOS)
    loads = [item for item in data.get("loads") or [] if isinstance(item, dict)]
    if not loads:
        lines.append(_CARGAS)
    elif phases == 1 and any(int(item.get("phases") or 1) == 3 for item in loads):
        lines.append(_FASES)
    return lines


def ask_text(data: dict) -> str:
    pending = pending_lines(data)
    question = pending[0] if pending else "No queda ninguna premisa pendiente."
    known = _known(data)
    head = "Siguiente premisa. Pulsa un botón o escríbela."
    if known:
        head = "Ya anotado: " + "; ".join(known) + ".\n\n" + head
    foot = "No invento datos del local ni declaro que la instalación cumpla el REBT."
    return f"{head}\n\n{question}\n\n{foot}"


def choices_for(data: dict) -> list[str]:
    pending = pending_lines(data)
    if not pending:
        return []
    line = pending[0]
    if line == _TRAMITE:
        return ["Legalización", "Ejecución"]
    if line == _USO:
        return ["Bar", "Restaurante", "Cafetería", "Hotel", "Comercio", "Oficina", "Óptica"]
    if line == _SUMINISTRO:
        return [
            "230 V monofásico, tierra TT",
            "400 V trifásico, tierra TT",
            "400 V trifásico, tierra TN",
            "400 V trifásico, tierra IT",
        ]
    if line == _SIMULT:
        return ["0,6", "0,8", "1"]
    if line in {_LUZ, _EMERG, _PLANOS}:
        return ["Sí", "No"]
    return []


def absorb_answer(current: dict, text: str) -> dict:
    before = pending_lines(_clean(current))
    data = absorb(current, text)
    if before and pending_lines(data) == before:
        _apply_short(data, before[0], text)
    return _clean(data)


def started_text(data: dict) -> str:
    loads = data.get("loads") or []
    installed = sum(int(item.get("power_w") or 0) for item in loads)
    factor = float(data.get("simultaneity") or 0)
    contracted = round(installed * factor)
    procedure = "legalización" if data.get("procedure") == "legalizacion" else "ejecución"
    use = data.get("use_note") or data.get("building_use") or "el local"
    return (
        f"Premisas completas para la {procedure} de {use}. "
        f"{len(loads)} receptores, {_kw(installed)} kW instalados. "
        f"Con el coeficiente {_num(factor)} que has indicado, la cifra orientativa a contratar es {_kw(contracted)} kW. "
        "Ese coeficiente es un dato del encargo para la contratación; cada circuito se calcula con su potencia.\n\n"
        "He creado el cuadro general y los circuitos, sin sección ni protección. "
        "Los agentes siguen en este orden: requisitos, normativa, diseño, cálculo, unifilar, equipos, "
        "mediciones, presupuesto, documentación, QA, impacto e ingeniero jefe. "
        "Las secciones y las protecciones quedan como propuesta hasta que una persona las acepta. "
        "Esto no declara que la instalación cumpla el REBT.\n\n"
        "Para retocar el cálculo, el unifilar o el presupuesto, usa los atajos del chat."
    )


def document_lines(data: dict) -> list[str]:
    use = _plain(data.get("building_use"), 40) or "sin definir"
    if data.get("use_note"):
        use = f"{use} · {_plain(data.get('use_note'), 40)}"
    procedure = {"legalizacion": "legalización", "ejecucion": "ejecución"}.get(str(data.get("procedure") or ""), "sin definir")
    lines = [
        "## Premisas",
        "",
        "Datos del encargo. No declaran que la instalación cumpla el REBT.",
        "",
        f"- Objeto: {_plain(data.get('intent'), 400) or 'sin definir'}",
        f"- Trámite: {procedure}",
        f"- Uso: {use}",
        f"- Titular: {_plain(data.get('holder'), 200) or 'sin definir'}",
        f"- Ingeniero que firma: {_plain(data.get('author'), 200) or 'sin definir'}",
        f"- Referencia catastral: {_plain(data.get('cadastral_ref'), 30) or 'sin definir'}",
        f"- Emplazamiento: {_plain(data.get('place'), 120) or 'sin definir'}",
        f"- Suministro: {_supply_label(data)}",
        f"- Superficie útil: {_meters(data.get('area_m2'))}",
    ]
    if _plain(data.get("building_use"), 40).lower() in OCCUPANCY:
        lines.append(f"- Atención al público: {_meters(data.get('public_area_m2'))}")
    factor = data.get("simultaneity")
    lines.append(
        "- Coeficiente de simultaneidad indicado: "
        + (_num(float(factor)) if isinstance(factor, (int, float)) and not isinstance(factor, bool) else "sin definir")
    )
    lines.append(f"- Iluminación aportada: {_flag(data.get('lighting'))}")
    lines.append(f"- Alumbrado de emergencia definido: {_flag(data.get('emergency'))}")
    lines.append(f"- Planos de planta: {_flag(data.get('plans'))}")
    loads = [item for item in data.get("loads") or [] if isinstance(item, dict)]
    if loads:
        installed = sum(int(item.get("power_w") or 0) for item in loads)
        lines.append(f"- Potencia instalada: {_kw(installed)} kW, suma de los receptores indicados")
        if isinstance(factor, (int, float)) and not isinstance(factor, bool):
            lines.append(
                f"- Cifra orientativa a contratar: {_kw(round(installed * float(factor)))} kW, "
                "producto del coeficiente indicado; no es un resultado del REBT"
            )
        lines.append("- Receptores:")
        for item in loads[:40]:
            lines.append(
                f"  - {_plain(item.get('name'), 80)}: {int(item.get('power_w') or 0)} W, "
                f"{int(item.get('length_m') or 0)} m, {int(item.get('phases') or 1)} fases"
            )
    pending = data.get("pending")
    if not isinstance(pending, list):
        pending = pending_lines(data)
    if pending:
        lines.extend(["", "Pendiente de contestar:", ""])
        lines.extend(f"- { _plain(item, 200) }" for item in pending[:20])
    lines.append("")
    return lines


def started(data: dict) -> bool:
    if not isinstance(data, dict):
        return False
    return any(
        (
            _plain(data.get("intent"), 20),
            _plain(data.get("holder"), 20),
            _plain(data.get("author"), 20),
            _plain(data.get("procedure"), 20),
            _plain(data.get("cadastral_ref"), 20),
            _plain(data.get("place"), 20),
            data.get("voltage_v"),
            data.get("loads"),
            data.get("lighting"),
            data.get("area_m2"),
        )
    )


def from_stored(raw: object) -> dict:
    if not isinstance(raw, dict):
        return blank()
    return _clean(raw)


def absorb(current: dict, text: str) -> dict:
    data = _clean(current)
    new_loads: list[dict] = []
    found_loads = False
    collecting = False
    remainder: list[str] = []
    for raw_line in text.replace("\r\n", "\n").split("\n"):
        line = raw_line.strip()
        if not line:
            collecting = False
            continue
        key, value = _split_label(line)
        if key == "loads":
            collecting = True
            parsed = _load(value) if value else None
            if parsed:
                new_loads.append(parsed)
                found_loads = True
            continue
        if key:
            collecting = False
            _assign(data, key, value)
            continue
        parsed = _load(line)
        if collecting or (parsed and line.startswith(("-", "*"))):
            if parsed:
                new_loads.append(parsed)
                found_loads = True
            continue
        remainder.append(line)
    if found_loads:
        data["loads"] = new_loads[:40]
    _scan_loose(data, text)
    rest = _plain(" ".join(remainder), 2000)
    if len(rest) >= 10 and not data.get("intent"):
        data["intent"] = rest
    return _clean(data)


def payload(data: dict, apply: bool) -> dict:
    clean = _clean(data)
    body = {key: clean[key] for key in blank()}
    body["apply"] = apply
    return body


def _known(data: dict) -> list[str]:
    items: list[str] = []
    if data.get("procedure") == "legalizacion":
        items.append("legalización")
    elif data.get("procedure") == "ejecucion":
        items.append("ejecución")
    if data.get("building_use"):
        items.append(f"uso {_plain(data.get('use_note') or data.get('building_use'), 40)}")
    if data.get("holder"):
        items.append(f"titular {_plain(data.get('holder'), 60)}")
    if data.get("author"):
        items.append("ingeniero")
    if data.get("cadastral_ref"):
        items.append("referencia catastral")
    if data.get("place"):
        items.append(f"emplazamiento {_plain(data.get('place'), 40)}")
    if data.get("voltage_v") and data.get("phases") and data.get("earthing"):
        items.append(_supply_label(data))
    if data.get("loads"):
        items.append(f"{len(data['loads'])} receptores")
    return items


def _apply_short(data: dict, line: str, text: str) -> None:
    value = text.strip()
    if line == _OBJETO and len(_plain(value, 2000)) >= 10 and not data.get("intent"):
        data["intent"] = _plain(value, 2000)
    elif line == _TRAMITE and not data.get("procedure"):
        found = _procedure(value)
        if found:
            data["procedure"] = found
    elif line == _USO and not data.get("building_use"):
        use, note = _use(value)
        if use:
            data["building_use"] = use
            if note:
                data["use_note"] = note
    elif line == _TITULAR and len(_plain(value, 200)) >= 2 and not data.get("holder"):
        data["holder"] = _plain(value, 200)
    elif line == _INGENIERO and len(_plain(value, 200)) >= 2 and not data.get("author"):
        data["author"] = _plain(value, 200)
    elif line == _CATASTRO and not data.get("cadastral_ref"):
        token = _cadastral(value)
        if token:
            data["cadastral_ref"] = token
    elif line == _LUGAR and len(_plain(value, 120)) >= 2 and not data.get("place"):
        data["place"] = _plain(value, 120)
    elif line == _SUMINISTRO:
        _fill_supply(data, value, overwrite=True)
    elif line == _SIMULT and data.get("simultaneity") is None:
        factor = _factor(value)
        if factor is not None:
            data["simultaneity"] = factor
    elif line == _AREA and data.get("area_m2") is None:
        measure = _measure(value)
        if measure is not None:
            data["area_m2"] = measure
    elif line == _PUBLICO and data.get("public_area_m2") is None:
        measure = _measure(value)
        if measure is not None:
            data["public_area_m2"] = measure
    elif line == _LUZ and not data.get("lighting"):
        flag = _yesno(value)
        if flag:
            data["lighting"] = flag
    elif line == _EMERG and not data.get("emergency"):
        flag = _yesno(value)
        if flag:
            data["emergency"] = flag
    elif line == _PLANOS and not data.get("plans"):
        flag = _yesno(value)
        if flag:
            data["plans"] = flag
    elif line in {_CARGAS, _FASES}:
        parsed = _load(value)
        if parsed:
            data["loads"] = [parsed]


def _assign(data: dict, key: str, value: str) -> None:
    if key == "procedure":
        found = _procedure(value)
        if found:
            data["procedure"] = found
        return
    if key == "building_use":
        use, note = _use(value)
        if use:
            data["building_use"] = use
            if note:
                data["use_note"] = note
        return
    if key == "supply":
        _fill_supply(data, value, overwrite=True)
        return
    if key == "simultaneity":
        factor = _factor(value)
        if factor is not None:
            data["simultaneity"] = factor
        return
    if key in {"area_m2", "public_area_m2"}:
        measure = _measure(value)
        if measure is not None:
            data[key] = measure
        return
    if key in {"lighting", "emergency", "plans"}:
        flag = _yesno(value)
        if flag:
            data[key] = flag
        return
    if key == "cadastral_ref":
        token = _cadastral(value)
        if token:
            data[key] = token
        return
    text = _plain(value, _LIMITS.get(key, 200))
    if text:
        data[key] = text


def _scan_loose(data: dict, text: str) -> None:
    if not data.get("procedure"):
        found = _procedure(text)
        if found:
            data["procedure"] = found
    if not data.get("building_use"):
        use, note = _use(text)
        if use:
            data["building_use"] = use
            if note:
                data["use_note"] = note
    _fill_supply(data, text, overwrite=False)
    lower = text.lower()
    if data.get("simultaneity") is None and ("simultaneidad" in lower or "coeficiente" in lower):
        factor = _factor(text)
        if factor is not None:
            data["simultaneity"] = factor
    if data.get("area_m2") is None and "superficie" in lower:
        match = re.search(r"superficie(?:\s+útil|\s+util)?\s*:?\s*(\d+(?:[.,]\d+)?)", lower)
        if match:
            data["area_m2"] = _measure(match.group(1))
    if data.get("public_area_m2") is None and ("público" in lower or "publico" in lower):
        match = re.search(r"p[uú]blico\s*:?\s*(\d+(?:[.,]\d+)?)", lower)
        if match:
            data["public_area_m2"] = _measure(match.group(1))
    if not data.get("cadastral_ref"):
        match = re.search(r"referencia catastral\s*:?\s*([A-Za-z0-9]{7,30})", text, re.IGNORECASE)
        if match:
            data["cadastral_ref"] = match.group(1)
    for key, word in (("lighting", "iluminaci"), ("emergency", "emergencia"), ("plans", "plano")):
        if data.get(key):
            continue
        match = re.search(rf"{word}\w*\s*:?\s*(sí|si|no)\b", lower)
        if match and _yesno(match.group(1)):
            data[key] = _yesno(match.group(1))


def _fill_supply(data: dict, text: str, overwrite: bool) -> None:
    lower = text.lower()
    voltage = 400 if re.search(r"\b400\s*v\b", lower) else 230 if re.search(r"\b230\s*v\b", lower) else None
    phases = 3 if "trif" in lower else 1 if "monof" in lower else None
    earth_match = re.search(r"\b(TT|TN|IT)\b", text, re.IGNORECASE)
    earth = earth_match.group(1).upper() if earth_match else None
    if voltage and (overwrite or not data.get("voltage_v")):
        data["voltage_v"] = voltage
    if phases and (overwrite or not data.get("phases")):
        data["phases"] = phases
    if earth and (overwrite or not data.get("earthing")):
        data["earthing"] = earth


def _split_label(line: str) -> tuple[str, str]:
    lower = line.lower()
    for label, key in _LABELS:
        if lower == label or lower.startswith(label + ":") or lower.startswith(label + " "):
            rest = line[len(label) :].strip()
            if rest.startswith(":"):
                rest = rest[1:].strip()
            return key, rest
    return "", ""


def _procedure(value: str) -> str:
    lower = value.lower()
    legal = "legaliz" in lower
    execution = "ejecuci" in lower
    if legal and not execution:
        return "legalizacion"
    if execution and not legal:
        return "ejecucion"
    return ""


def _use(value: str) -> tuple[str, str]:
    lower = value.lower()
    for phrase, use, note in _PHRASES:
        if phrase in lower:
            return use, note
    for word, use, note in _WORDS:
        if re.search(rf"\b{re.escape(word)}\b", lower):
            return use, note
    return "", ""


def _load(line: str) -> dict | None:
    match = _LOAD.match(line.strip())
    if match is None or not match.group("length"):
        return None
    name = _plain(match.group("name").lstrip("-* "), 80)
    if len(name) < 1:
        return None
    power = float(match.group("power").replace(",", "."))
    if match.group("unit").lower() == "kw":
        power *= 1000
    watts = int(round(power))
    if not 1 <= watts <= 10_000_000:
        return None
    phases = 3 if re.search(r"trif", line, re.IGNORECASE) else 1
    return {"name": name, "power_w": watts, "length_m": int(match.group("length")), "phases": phases}


def _clean(data: dict) -> dict:
    out = blank()
    for key, limit in _LIMITS.items():
        out[key] = _plain(data.get(key), limit)
    token = _cadastral(str(data.get("cadastral_ref") or ""))
    out["cadastral_ref"] = token
    if data.get("procedure") in {"legalizacion", "ejecucion"}:
        out["procedure"] = data["procedure"]
    use, note = _use(str(data.get("building_use") or ""))
    if use:
        out["building_use"] = use
        out["use_note"] = _plain(data.get("use_note"), 40) or note
    elif _plain(data.get("building_use"), 40):
        out["building_use"] = _plain(data.get("building_use"), 40).lower()
        out["use_note"] = _plain(data.get("use_note"), 40)
    if data.get("voltage_v") in {230, 400}:
        out["voltage_v"] = int(data["voltage_v"])
    if data.get("phases") in {1, 3}:
        out["phases"] = int(data["phases"])
    if str(data.get("earthing") or "").upper() in {"TT", "TN", "IT"}:
        out["earthing"] = str(data["earthing"]).upper()
    factor = data.get("simultaneity")
    if isinstance(factor, (int, float)) and not isinstance(factor, bool) and 0 < float(factor) <= 1:
        out["simultaneity"] = round(float(factor), 3)
    for key in ("area_m2", "public_area_m2"):
        measure = data.get(key)
        if isinstance(measure, (int, float)) and not isinstance(measure, bool) and 0 < float(measure) <= 100_000:
            out[key] = round(float(measure), 2)
    for key in ("lighting", "emergency", "plans"):
        if data.get(key) in {"si", "no"}:
            out[key] = data[key]
    loads: list[dict] = []
    for item in data.get("loads") or []:
        if not isinstance(item, dict):
            continue
        name = _plain(item.get("name"), 80)
        try:
            power = int(item.get("power_w"))
            length = int(item.get("length_m"))
            phases = int(item.get("phases") or 1)
        except (TypeError, ValueError):
            continue
        if name and 1 <= power <= 10_000_000 and 1 <= length <= 100_000 and phases in {1, 3}:
            loads.append({"name": name, "power_w": power, "length_m": length, "phases": phases})
        if len(loads) == 40:
            break
    out["loads"] = loads
    return out


def _plain(value: object, limit: int) -> str:
    return " ".join(str(value or "").replace("#", " ").replace("`", " ").split())[:limit]


def _cadastral(value: str) -> str:
    match = re.search(r"[A-Za-z0-9]{7,30}", value.replace(" ", ""))
    return match.group(0) if match else ""


def _factor(value: str) -> float | None:
    match = re.search(r"\d+(?:[.,]\d+)?", value)
    if match is None:
        return None
    number = float(match.group(0).replace(",", "."))
    if 1 < number <= 100:
        number /= 100
    if 0 < number <= 1:
        return round(number, 3)
    return None


def _measure(value: str) -> float | None:
    match = re.search(r"\d+(?:[.,]\d+)?", value)
    if match is None:
        return None
    number = float(match.group(0).replace(",", "."))
    if 0 < number <= 100_000:
        return round(number, 2)
    return None


def _yesno(value: str) -> str:
    lower = value.lower()
    yes = re.search(r"\b(si|sí)\b", lower) is not None
    no = re.search(r"\bno\b", lower) is not None
    if yes and not no:
        return "si"
    if no and not yes:
        return "no"
    return ""


def _supply_label(data: dict) -> str:
    if data.get("voltage_v") not in {230, 400} or data.get("phases") not in {1, 3} or not data.get("earthing"):
        return "sin definir"
    phases = "monofásico" if data["phases"] == 1 else "trifásico"
    return f"{data['voltage_v']} V {phases}, tierra {data['earthing']}"


def _meters(value: object) -> str:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{_num(float(value))} m²"
    return "sin definir"


def _flag(value: object) -> str:
    if value == "si":
        return "sí"
    if value == "no":
        return "no"
    return "sin definir"


def _kw(watts: int) -> str:
    return _num(watts / 1000)


def _num(value: float) -> str:
    return f"{value:.2f}".replace(".", ",").replace(",00", "")
