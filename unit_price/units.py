"""Turn any pack size into a base unit (g, ml or pieces) so packs can be compared."""

# unit name -> (base unit, how many base units it is)
UNITS = {
    "g": ("g", 1),
    "kg": ("g", 1000),
    "ml": ("ml", 1),
    "l": ("ml", 1000),
    "pcs": ("pcs", 1),
}

# Other ways people write the same unit
ALIASES = {
    "gram": "g", "grams": "g",
    "kilogram": "kg", "kilograms": "kg",
    "litre": "l", "liter": "l", "litres": "l", "liters": "l",
    "millilitre": "ml", "milliliter": "ml",
    "pc": "pcs", "piece": "pcs", "pieces": "pcs", "each": "pcs", "pack": "pcs",
}


def normalise_unit(unit: str) -> str:
    """Return the standard unit name, e.g. 'Litre' -> 'l'."""
    key = unit.strip().lower()
    key = ALIASES.get(key, key)
    if key not in UNITS:
        raise ValueError(f"Unknown unit '{unit}'. Use one of: {', '.join(UNITS)}")
    return key


def to_base(amount: float, unit: str) -> tuple[float, str]:
    """Convert an amount to its base unit, e.g. (1.5, 'kg') -> (1500.0, 'g')."""
    if amount <= 0:
        raise ValueError("Amount must be more than 0")
    base, factor = UNITS[normalise_unit(unit)]
    return amount * factor, base
