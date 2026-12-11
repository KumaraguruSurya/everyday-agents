"""Plain maths: check offers, work out price per unit, rank cheapest first. No AI here."""

from .models import Offer
from .units import to_base


def check_offers(offers: list[Offer]) -> list[str]:
    """Return a list of problems. An empty list means the offers can be compared."""
    if len(offers) < 2:
        return ["Need at least 2 offers to compare"]

    problems = []
    base_units = set()
    for offer in offers:
        if offer.price <= 0:
            problems.append(f"{offer.name}: price must be more than 0")
        if offer.packs < 1:
            problems.append(f"{offer.name}: packs must be at least 1")
        try:
            _, base = to_base(offer.size, offer.unit)
            base_units.add(base)
        except ValueError as error:
            problems.append(f"{offer.name}: {error}")

    if len(base_units) > 1:
        problems.append(f"Can't compare different kinds of unit: {', '.join(sorted(base_units))}")
    return problems


def unit_price(offer: Offer) -> dict:
    """Price per 100 g, per 100 ml, or per piece."""
    amount, base = to_base(offer.size, offer.unit)
    total = amount * offer.packs
    per = 1 if base == "pcs" else 100
    label = "per piece" if base == "pcs" else f"per 100 {base}"
    return {
        "name": offer.name,
        "total_amount": total,
        "base_unit": base,
        "price": offer.price,
        "unit_price": round(offer.price / total * per, 4),
        "label": label,
    }


def compare(offers: list[Offer]) -> list[dict]:
    """Rank offers from cheapest to dearest per unit, with how much more each one costs."""
    results = sorted((unit_price(o) for o in offers), key=lambda r: r["unit_price"])
    cheapest = results[0]["unit_price"]
    for rank, result in enumerate(results, start=1):
        result["rank"] = rank
        result["percent_dearer"] = round((result["unit_price"] / cheapest - 1) * 100, 1)
    return results


def plain_summary(results: list[dict]) -> str:
    """A simple explanation written by code, used when no AI is available."""
    best, worst = results[0], results[-1]
    line = f"Cheapest: {best['name']} at ${best['unit_price']:.2f} {best['label']}."
    if len(results) > 1 and worst["percent_dearer"] > 0:
        line += f" {worst['name']} costs {worst['percent_dearer']}% more for the same amount."
    return line
