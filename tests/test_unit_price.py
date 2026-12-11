import pytest

from unit_price.graph import build_graph
from unit_price.models import Offer
from unit_price.pricing import check_offers, compare, plain_summary, unit_price
from unit_price.units import normalise_unit, to_base


# ---------- units ----------

def test_kg_converts_to_grams():
    assert to_base(1.5, "kg") == (1500, "g")


def test_litre_aliases_are_understood():
    assert normalise_unit("Litre") == "l"
    assert to_base(2, "liters") == (2000, "ml")


def test_unknown_unit_is_rejected():
    with pytest.raises(ValueError):
        to_base(1, "cups")


def test_zero_amount_is_rejected():
    with pytest.raises(ValueError):
        to_base(0, "g")


# ---------- pricing ----------

def test_price_per_100g():
    result = unit_price(Offer(name="Rice", size=2, unit="kg", packs=1, price=5.00))
    assert result["unit_price"] == 0.25
    assert result["label"] == "per 100 g"


def test_multi_buy_counts_every_pack():
    # "3 for $5, 200 g each" = 600 g for $5
    result = unit_price(Offer(name="Biscuits", size=200, unit="g", packs=3, price=5.00))
    assert result["total_amount"] == 600
    assert result["unit_price"] == pytest.approx(0.8333, abs=0.001)


def test_pieces_are_priced_per_piece():
    result = unit_price(Offer(name="Eggs", size=10, unit="pcs", packs=1, price=3.50))
    assert result["unit_price"] == 0.35
    assert result["label"] == "per piece"


def test_compare_ranks_cheapest_first():
    offers = [
        Offer(name="Small", size=500, unit="g", packs=1, price=3.00),   # 0.60 per 100 g
        Offer(name="Big", size=1, unit="kg", packs=1, price=5.00),      # 0.50 per 100 g
    ]
    results = compare(offers)
    assert [r["name"] for r in results] == ["Big", "Small"]
    assert results[0]["rank"] == 1
    assert results[1]["percent_dearer"] == 20.0


def test_check_finds_mixed_units():
    offers = [Offer(name="Juice", size=1, unit="l", price=3), Offer(name="Sugar", size=1, unit="kg", price=2)]
    assert any("different kinds of unit" in p for p in check_offers(offers))


def test_check_finds_bad_price_and_unit():
    offers = [Offer(name="A", size=1, unit="kg", price=0), Offer(name="B", size=1, unit="cups", price=2)]
    problems = check_offers(offers)
    assert any("price must be more than 0" in p for p in problems)
    assert any("Unknown unit" in p for p in problems)


def test_check_needs_two_offers():
    assert check_offers([Offer(name="Only", size=1, unit="kg", price=2)]) == ["Need at least 2 offers to compare"]


def test_plain_summary_names_the_cheapest():
    results = compare([Offer(name="Small", size=500, unit="g", price=3), Offer(name="Big", size=1, unit="kg", price=5)])
    assert plain_summary(results).startswith("Cheapest: Big")


# ---------- the agent graph, with a fake AI ----------

GOOD = [Offer(name="Small", size=500, unit="g", price=3), Offer(name="Big", size=1, unit="kg", price=5)]
BAD = [Offer(name="Small", size=500, unit="cups", price=3), Offer(name="Big", size=1, unit="kg", price=5)]


def test_graph_happy_path():
    graph = build_graph(reader=lambda text, problems: GOOD, explainer=plain_summary)
    state = graph.invoke({"text": "anything"})
    assert state["results"][0]["name"] == "Big"
    assert state["summary"].startswith("Cheapest: Big")
    assert state["attempts"] == 1


def test_graph_retries_and_tells_the_reader_what_was_wrong():
    seen_problems = []

    def reader(text, problems):
        seen_problems.append(problems)
        return BAD if len(seen_problems) == 1 else GOOD

    state = build_graph(reader=reader, explainer=plain_summary).invoke({"text": "anything"})
    assert state["attempts"] == 2
    assert any("Unknown unit" in p for p in seen_problems[1])  # second try was told the problem
    assert state["results"][0]["name"] == "Big"


def test_graph_gives_up_after_max_attempts():
    state = build_graph(reader=lambda text, problems: BAD, explainer=plain_summary).invoke({"text": "anything"})
    assert state["attempts"] == 2
    assert "results" not in state
    assert state["summary"].startswith("Sorry")
    assert state["steps"][-1].startswith("give up")
