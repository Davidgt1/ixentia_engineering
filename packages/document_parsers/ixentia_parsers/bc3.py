"""Lectura estructural minima de BC3. No certifica FIEBDC."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Bc3Item:
    code: str
    unit: str
    description: str
    quantity: float
    price: float

    @property
    def amount(self) -> float:
        return round(self.quantity * self.price, 2)


@dataclass
class Bc3Document:
    version_line: str
    items: list[Bc3Item] = field(default_factory=list)
    full_validation: bool = False

    @property
    def total(self) -> float:
        return round(sum(item.amount for item in self.items), 2)


def parse_bc3(content: str) -> Bc3Document:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    version = next((line for line in lines if line.startswith("~V|")), "")
    if not version:
        raise ValueError("bc3 sin registro de version")
    items: list[Bc3Item] = []
    for line in lines:
        if not line.startswith("~D|"):
            continue
        parts = line.split("|")
        if len(parts) < 6:
            raise ValueError("partida bc3 incompleta")
        code = parts[1].split("\\")[-1]
        unit = parts[2]
        description = parts[3]
        quantity = float(parts[4] or 0)
        price = float(parts[5] or 0)
        items.append(Bc3Item(code, unit, description, quantity, price))
    return Bc3Document(version_line=version, items=items, full_validation=False)
