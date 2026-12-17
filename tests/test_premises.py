from agent_app.application.premises import absorb, absorb_answer, choices_for, pending_lines, payload

FULL = """
Objeto: Legalizar el bar que ya está montado
Trámite: legalización
Uso: bar
Titular: Titular de prueba
Ingeniero: Ingeniero de prueba
Referencia catastral: 1234567AB1234C0001
Emplazamiento: Madrid
Suministro: 400 V trifásico TT
Simultaneidad: 0,8
Superficie útil: 120
Iluminación: sí
Emergencias: no
Planos: sí
Receptores:
- horno 7000 W 12 m
- alumbrado 1500 W 18 m
"""


def test_a_short_request_keeps_the_missing_premises() -> None:
    data = absorb({}, "Quiero legalizar un bar que ya está montado")
    assert data["procedure"] == "legalizacion"
    assert data["building_use"] == "bar"
    assert "bar" in data["intent"]
    pending = pending_lines(data)
    assert any(line.startswith("Titular:") for line in pending)
    assert any(line.startswith("Receptores:") for line in pending)
    assert not any(line.startswith("Público:") for line in pending)
    assert payload(data, False)["apply"] is False


def test_a_complete_answer_does_not_invent_sections() -> None:
    data = absorb({}, FULL)
    assert pending_lines(data) == []
    assert data["loads"] == [
        {"name": "horno", "power_w": 7000, "length_m": 12, "phases": 1},
        {"name": "alumbrado", "power_w": 1500, "length_m": 18, "phases": 1},
    ]
    assert data["simultaneity"] == 0.8
    assert data["voltage_v"] == 400 and data["phases"] == 3 and data["earthing"] == "TT"
    assert "section" not in payload(data, True)


def test_an_optic_needs_the_public_area_and_a_mixed_procedure_is_not_guessed() -> None:
    optic = absorb({}, "Uso: óptica")
    assert optic["building_use"] == "comercio"
    assert optic["use_note"] == "óptica"
    assert any(line.startswith("Público:") for line in pending_lines(optic))
    mixed = absorb({}, "Sirve para legalización y para ejecución")
    assert mixed["procedure"] == ""


def test_a_follow_up_keeps_what_was_already_stored() -> None:
    first = absorb({}, "Quiero legalizar un bar")
    second = absorb(first, "Titular: Titular de prueba")
    assert second["procedure"] == "legalizacion"
    assert second["holder"] == "Titular de prueba"
    assert second["building_use"] == "bar"


def test_a_button_answer_fills_only_the_question_being_asked() -> None:
    data = absorb({}, "Encargo de las oficinas del norte")
    assert choices_for(data) == ["Legalización", "Ejecución"]
    data = absorb_answer(data, "Legalización")
    assert data["procedure"] == "legalizacion"
    assert choices_for(data) == []
    while pending_lines(data) and not pending_lines(data)[0].startswith("Iluminación:"):
        line = pending_lines(data)[0]
        if line.startswith("Titular:"):
            data = absorb_answer(data, "Titular de prueba")
        elif line.startswith("Ingeniero:"):
            data = absorb_answer(data, "Ingeniero de prueba")
        elif line.startswith("Referencia catastral:"):
            data = absorb_answer(data, "1234567AB1234C0001")
        elif line.startswith("Emplazamiento:"):
            data = absorb_answer(data, "Madrid")
        elif line.startswith("Suministro:"):
            data = absorb_answer(data, "400 V trifásico, tierra TT")
        elif line.startswith("Simultaneidad:"):
            data = absorb_answer(data, "0,8")
        elif line.startswith("Superficie"):
            data = absorb_answer(data, "120")
        elif line.startswith("Público:"):
            data = absorb_answer(data, "80")
        else:
            break
    assert pending_lines(data)[0].startswith("Iluminación:")
    assert choices_for(data) == ["Sí", "No"]
    data = absorb_answer(data, "Sí")
    assert data["lighting"] == "si"
