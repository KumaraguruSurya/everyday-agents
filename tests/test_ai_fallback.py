from datetime import date
from appointment.graph import ai_reader as appt_reader, build_graph as appt_graph
from unit_price.graph import ai_reader as price_reader, ai_explainer, build_graph as price_graph
from unit_price.pricing import plain_summary

class BrokenLLM:
    """Pretends to be an AI that always fails."""
    def with_structured_output(self, schema, method=None):
        return self
    def invoke(self, *args, **kwargs):
        raise RuntimeError("model returned nonsense")

def test_price_agent_gives_up_politely_when_ai_breaks():
    state = price_graph(price_reader(BrokenLLM()), ai_explainer(BrokenLLM())).invoke({"text": "x"})
    assert state["summary"].startswith("Sorry") and state["attempts"] == 2

def test_appointment_agent_gives_up_politely_when_ai_breaks():
    state = appt_graph(appt_reader(BrokenLLM(), date(2026, 12, 11))).invoke({"text": "x", "today": date(2026, 12, 11)})
    assert state["message"].startswith("Sorry")

def test_explainer_falls_back_to_plain_text():
    results = [{"name": "Big", "unit_price": 0.5, "label": "per 100 g", "percent_dearer": 0.0},
               {"name": "Small", "unit_price": 0.6, "label": "per 100 g", "percent_dearer": 20.0}]
    assert ai_explainer(BrokenLLM())(results) == plain_summary(results)
