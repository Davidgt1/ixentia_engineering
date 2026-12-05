"""Datos ficticios del proyecto BT demo. No llama a la red salvo que se indique una base URL."""

DEMO = {
    "code": "BT-DEMO",
    "name": "Cuadro demo",
    "bc3": "~V|Ixentia|FIEBDC-3/2020|demo|\n~D|CAP01\\PART01|ud|Punto de luz ficticio|10|12.50|2026|0|\n",
    "note": "Proyecto inventado. No es una instalacion real.",
}


if __name__ == "__main__":
    print(DEMO["code"], DEMO["name"])
